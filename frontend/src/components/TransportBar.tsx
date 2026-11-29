import { useEffect, useRef, useState } from 'react'
import { importAudioClip } from '../api'
import type { Project } from '../types'
import { beatUnitTicks, ticksToSeconds } from '../tempo'

interface ProjectSummary { id: string; title: string; bpm?: number; track_count?: number; updated_at?: number; pinned?: boolean; tags?: string[]; folders?: string[] }
interface Props {
  project: Project
  projects: ProjectSummary[]
  playing: boolean
  playheadTicks: number
  loopEnabled?: boolean
  followPlayback?: boolean
  metronomeEnabled?: boolean
  canUndo: boolean
  canRedo: boolean
  onPlayToggle(): void
  onStop(): void
  onSeek(ticks: number): void
  onLoopToggle?(): void
  onFollowToggle?(): void
  onMetronomeToggle?(): void
  onTitleChange(title: string): void
  onBpmChange(bpm: number): void
  onTimeSignatureChange(numerator: number, denominator: number): void
  onUndo(): void
  onRedo(): void
  onImportMidi(file: File): void
  onImportUstx(file: File): void
  onImportAudio(file: File): void
  importingAudio?: boolean
  recordingTrackId?: string
  recordingTrackType?: string
  recordingInputDeviceId?: string
  onAudioInputRefresh?(): void
  midiRecording?: boolean
  onMidiRecordToggle?(): void
  virtualKeyboardActive?: boolean
  virtualKeyboardOctave?: number
  virtualKeyboardVelocity?: number
  onVirtualKeyboardToggle?(): void
  mixerOpen?: boolean
  onMixerToggle?(): void
  saveState: 'saved' | 'saving' | 'error'
  saveError: string
  onRetrySave(): void
  onOpenProject(projectId: string): void
  onNewProject(): void
  onDuplicateProject(projectId?: string): void
  onDeleteProject(projectId?: string): void
  onUpdateProjectOrganization(projectId: string, patch: { pinned?: boolean; tags?: string[]; folders?: string[] }): void
}


async function withTimeout<T>(promise: Promise<T>, milliseconds: number, label: string): Promise<T> {
  let timeoutId = 0
  const timeout = new Promise<T>((_resolve, reject) => {
    timeoutId = window.setTimeout(() => reject(new Error(`${label} timed out`)), milliseconds)
  })
  try {
    return await Promise.race([promise, timeout])
  } finally {
    window.clearTimeout(timeoutId)
  }
}

function encodeWav(buffer: AudioBuffer): Blob {
  const channels = Math.min(2, buffer.numberOfChannels || 1)
  const sampleRate = Math.max(8000, Math.round(buffer.sampleRate || 44100))
  const frames = buffer.length
  const bytesPerSample = 2
  const dataSize = frames * channels * bytesPerSample
  const output = new ArrayBuffer(44 + dataSize)
  const view = new DataView(output)
  const writeText = (offset: number, text: string) => { for (let index = 0; index < text.length; index++) view.setUint8(offset + index, text.charCodeAt(index)) }
  writeText(0, 'RIFF')
  view.setUint32(4, 36 + dataSize, true)
  writeText(8, 'WAVE')
  writeText(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, channels, true)
  view.setUint32(24, sampleRate, true)
  view.setUint32(28, sampleRate * channels * bytesPerSample, true)
  view.setUint16(32, channels * bytesPerSample, true)
  view.setUint16(34, 16, true)
  writeText(36, 'data')
  view.setUint32(40, dataSize, true)
  const channelData = Array.from({ length: channels }, (_item, index) => buffer.getChannelData(index))
  let offset = 44
  for (let frame = 0; frame < frames; frame++) {
    for (let channel = 0; channel < channels; channel++) {
      const sample = Math.max(-1, Math.min(1, channelData[channel][frame] || 0))
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true)
      offset += 2
    }
  }
  return new Blob([output], { type: 'audio/wav' })
}

function formatTime(project: Project, ticks: number) {
  const seconds = ticksToSeconds(project, ticks)
  const m = Math.floor(seconds / 60)
  const s = seconds - m * 60
  return `${String(m).padStart(2, '0')}:${s.toFixed(2).padStart(5, '0')}`
}

export default function TransportBar(props: Props) {
  const [managerOpen, setManagerOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [tagEditor, setTagEditor] = useState<{ projectId: string; value: string } | null>(null)
  const [folderEditor, setFolderEditor] = useState<{ projectId: string; value: string } | null>(null)
  const [folderFilter, setFolderFilter] = useState('')
  const [recording, setRecording] = useState(false)
  const [recordBusy, setRecordBusy] = useState(false)
  const [recordError, setRecordError] = useState('')
  const [recordElapsed, setRecordElapsed] = useState(0)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const recordStreamRef = useRef<MediaStream | null>(null)
  const recordStartedAtRef = useRef(0)
  const allFolders = Array.from(new Set(props.projects.flatMap(item => item.folders || []))).sort((a, b) => a.localeCompare(b))
  async function finishRecording(blob: Blob, startTicks: number, targetTrackId?: string) {
    setRecordBusy(true)
    setRecordError('')
    try {
      if (!blob.size) throw new Error('recording contained no audio data')
      const encoded = await blob.arrayBuffer()
      const AudioContextClass = window.AudioContext || (window as any).webkitAudioContext
      const decoder = new AudioContextClass() as AudioContext
      try {
        const decoded = await withTimeout(decoder.decodeAudioData(encoded.slice(0)), 5000, 'Recording decode')
        if (!decoded.length || decoded.duration < 0.05) throw new Error('recording is too short or empty')
        const wav = encodeWav(decoded)
        const stamp = new Date().toISOString().replace(/[:.]/g, '-')
        const file = new File([wav], `recording-${stamp}.wav`, { type: 'audio/wav' })
        await withTimeout(importAudioClip(props.project.id, file, startTicks, targetTrackId), 10000, 'Recording import')
      } finally {
        void decoder.close().catch(() => {})
      }
    } catch (error: any) {
      setRecordError(error?.message || String(error))
    } finally {
      setRecordBusy(false)
    }
  }

  async function startRecording() {
    setRecordError('')
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setRecordError('This browser does not expose microphone recording.')
      return
    }
    setRecordBusy(true)
    try {
      const audioConstraints: MediaTrackConstraints = { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      if (props.recordingInputDeviceId) audioConstraints.deviceId = { exact: props.recordingInputDeviceId }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints })
      props.onAudioInputRefresh?.()
      recordStreamRef.current = stream
      const mimeType = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'].find(candidate => MediaRecorder.isTypeSupported(candidate))
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      const chunks: Blob[] = []
      const startTicks = Math.max(0, Math.round(props.playheadTicks))
      const targetTrackId = props.recordingTrackId
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data) }
      recorder.onstop = () => {
        stream.getTracks().forEach(track => track.stop())
        recordStreamRef.current = null
        recorderRef.current = null
        void finishRecording(new Blob(chunks, { type: recorder.mimeType || mimeType || 'audio/webm' }), startTicks, targetTrackId)
      }
      recorderRef.current = recorder
      recordStartedAtRef.current = performance.now()
      setRecordElapsed(0)
      recorder.start(250)
      setRecording(true)
      setRecordBusy(false)
      if (!props.playing) props.onPlayToggle()
    } catch (error: any) {
      recordStreamRef.current?.getTracks().forEach(track => track.stop())
      recordStreamRef.current = null
      recorderRef.current = null
      setRecording(false)
      setRecordBusy(false)
      setRecordError(error?.message || String(error))
    }
  }

  function stopRecording() {
    const recorder = recorderRef.current
    if (!recorder || recorder.state === 'inactive') return
    setRecording(false)
    setRecordBusy(true)
    recorder.stop()
  }

  function stopRecordingAndPlayback() {
    const midiActive = Boolean(props.midiRecording)
    if (!recording && !midiActive) return
    if (recording) stopRecording()
    if (midiActive) props.onMidiRecordToggle?.()
    if (props.playing) props.onPlayToggle()
  }

  function toggleRecording() {
    if (recordBusy) return
    if (props.recordingTrackType === 'vocal') {
      const wasRecording = Boolean(props.midiRecording)
      props.onMidiRecordToggle?.()
      if (wasRecording && props.playing) props.onPlayToggle()
      else if (!wasRecording && !props.playing) props.onPlayToggle()
      return
    }
    recording ? stopRecordingAndPlayback() : void startRecording()
  }

  const anyRecording = recording || Boolean(props.midiRecording)

  useEffect(() => {
    if (!recording) return
    const timer = window.setInterval(() => setRecordElapsed((performance.now() - recordStartedAtRef.current) / 1000), 200)
    return () => window.clearInterval(timer)
  }, [recording])

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (target?.closest('input, textarea, select, [contenteditable="true"]')) return
      if (event.code === 'Space' && anyRecording) {
        event.preventDefault()
        event.stopImmediatePropagation()
        stopRecordingAndPlayback()
        return
      }
      if (!event.ctrlKey && !event.metaKey && !event.altKey && event.key.toLowerCase() === 'r') {
        event.preventDefault()
        toggleRecording()
      }
    }
    window.addEventListener('keydown', onKey, true)
    return () => window.removeEventListener('keydown', onKey, true)
  })

  useEffect(() => () => {
    recorderRef.current?.state !== 'inactive' && recorderRef.current?.stop()
    recordStreamRef.current?.getTracks().forEach(track => track.stop())
  }, [])

  useEffect(() => {
    if (!managerOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setManagerOpen(false)
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [managerOpen])
  const visibleProjects = props.projects.filter(item => {
    const query = search.trim().toLowerCase()
    const matchesFolder = !folderFilter || (item.folders || []).includes(folderFilter)
    return matchesFolder && (!query || item.title.toLowerCase().includes(query) || (item.tags || []).some(tag => tag.toLowerCase().includes(query)) || (item.folders || []).some(folder => folder.toLowerCase().includes(query)))
  })
  const unitTicks = beatUnitTicks(props.project)
  const numerator = props.project.time_signature.numerator
  const bars = Math.floor(props.playheadTicks / (unitTicks * numerator)) + 1
  const beatIndex = Math.floor(props.playheadTicks / unitTicks)
  const beats = beatIndex % numerator + 1
  const subdivisions = Math.floor((props.playheadTicks % unitTicks) / (unitTicks / 4)) + 1
  return (
    <header className="transport-bar">
      <div className="brand"><span className="brand-mark">OA</span><span>OpenACE Studio</span><span className="local-badge">LOCAL</span></div>
      <select className="project-select" value={props.project.id} onChange={e => props.onOpenProject(e.target.value)} title="Open project">
        {props.projects.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}
      </select>
      <button className="new-project" onClick={props.onNewProject} title="New project">＋ New</button>
      <button className={`icon-button project-action ${managerOpen ? 'active' : ''}`} onClick={() => setManagerOpen(open => !open)} title="Project manager">Projects</button>
      {managerOpen && (
        <>
          <div className="project-manager-backdrop" onClick={() => setManagerOpen(false)} />
          <div className="project-manager-popover">
          <input className="project-manager-search" autoFocus placeholder="Search projects…" value={search} onChange={event => setSearch(event.target.value)} />
          <select className="project-folder-filter" value={folderFilter} onChange={event => setFolderFilter(event.target.value)} title="Filter by folder">
            <option value="">All folders</option>
            {allFolders.map(folder => <option key={folder} value={folder}>{folder}</option>)}
          </select>
          <div className="project-manager-list">
            {visibleProjects.map(item => (
                <div className={`project-manager-row ${item.id === props.project.id ? 'current' : ''}`} key={item.id}>
                  <button className="project-open-button" onClick={() => { props.onOpenProject(item.id); setManagerOpen(false) }}>
                    <strong>{item.pinned ? '★ ' : ''}{item.title}</strong>
                    <span>{item.updated_at ? new Date(item.updated_at * 1000).toLocaleDateString() : 'recent'} · {item.track_count ?? '?'} tracks · {item.bpm ?? props.project.bpm} BPM{(item.tags || []).length ? ' · ' + (item.tags || []).map(tag => `#${tag}`).join(' ') : ''}{(item.folders || []).length ? ' · ' + (item.folders || []).map(folder => `▸${folder}`).join(' ') : ''}</span>
                  </button>
                  <button className={item.pinned ? 'pin active' : 'pin'} title={item.pinned ? 'Unpin project' : 'Pin project'} onClick={() => props.onUpdateProjectOrganization(item.id, { pinned: !item.pinned })}>{item.pinned ? '★' : '☆'}</button>
                  <button className={tagEditor?.projectId === item.id ? 'active' : ''} title="Edit tags" onClick={() => setTagEditor(tagEditor?.projectId === item.id ? null : { projectId: item.id, value: (item.tags || []).join(', ') })}>Tags</button>
                  <button className={folderEditor?.projectId === item.id ? 'active' : ''} title="Edit folders" onClick={() => setFolderEditor(folderEditor?.projectId === item.id ? null : { projectId: item.id, value: (item.folders || []).join(', ') })}>Folders</button>
                  <button onClick={() => { props.onDuplicateProject(item.id); setManagerOpen(false) }}>Copy</button>
                  <button className="danger" onClick={() => props.onDeleteProject(item.id)}>Delete</button>
                  {tagEditor?.projectId === item.id && (
                    <div className="project-tag-editor">
                      <input
                        autoFocus
                        value={tagEditor.value}
                        placeholder="comma-separated tags"
                        onChange={event => setTagEditor({ projectId: item.id, value: event.target.value })}
                        onKeyDown={event => {
                          if (event.key === 'Escape') setTagEditor(null)
                          if (event.key === 'Enter') {
                            props.onUpdateProjectOrganization(item.id, { tags: tagEditor.value.split(',').map(tag => tag.trim()).filter(Boolean) })
                            setTagEditor(null)
                          }
                        }}
                      />
                      <button onClick={() => {
                        props.onUpdateProjectOrganization(item.id, { tags: tagEditor.value.split(',').map(tag => tag.trim()).filter(Boolean) })
                        setTagEditor(null)
                      }}>Save</button>
                    </div>
                  )}
                  {folderEditor?.projectId === item.id && (
                    <div className="project-tag-editor project-folder-editor">
                      <input
                        autoFocus
                        value={folderEditor.value}
                        placeholder="comma-separated folders"
                        onChange={event => setFolderEditor({ projectId: item.id, value: event.target.value })}
                        onKeyDown={event => {
                          if (event.key === 'Escape') setFolderEditor(null)
                          if (event.key === 'Enter') {
                            props.onUpdateProjectOrganization(item.id, { folders: folderEditor.value.split(',').map(folder => folder.trim()).filter(Boolean) })
                            setFolderEditor(null)
                          }
                        }}
                      />
                      <button onClick={() => {
                        props.onUpdateProjectOrganization(item.id, { folders: folderEditor.value.split(',').map(folder => folder.trim()).filter(Boolean) })
                        setFolderEditor(null)
                      }}>Save</button>
                    </div>
                  )}
                </div>
              ))}
            {!visibleProjects.length && <div className="empty-state">No projects</div>}
          </div>
          </div>
        </>
      )}
      <input className="title-input" value={props.project.title} onChange={e => props.onTitleChange(e.target.value)} />
      <div className="transport-controls">
        <button className="icon-button" title="Undo Ctrl+Z" disabled={!props.canUndo} onClick={props.onUndo}>↶</button>
        <button className="icon-button" title="Redo Ctrl+Y" disabled={!props.canRedo} onClick={props.onRedo}>↷</button>
        <button className="icon-button" title="Stop" onClick={props.onStop}>■</button>
        <button className={props.loopEnabled ? 'icon-button loop-toggle active' : 'icon-button loop-toggle'} title="Loop playback" onClick={props.onLoopToggle}>Loop</button>
        <button className={props.followPlayback ? 'icon-button loop-toggle active' : 'icon-button loop-toggle'} title="Follow playhead during playback" onClick={props.onFollowToggle}>Follow</button>
        <button className={props.metronomeEnabled ? 'icon-button loop-toggle active' : 'icon-button loop-toggle'} title="Metronome clicks during playback" onClick={props.onMetronomeToggle}>Metro</button>
        <button className={`icon-button record-toggle ${anyRecording ? 'active' : ''}`} disabled={recordBusy} title={recordError || (anyRecording ? `Stop recording and playback — R/Space` : props.recordingTrackType === 'vocal' ? 'Record MIDI at the playhead — R' : 'Record microphone audio at the playhead — R')} onClick={toggleRecording}>{recordBusy ? 'Saving…' : props.midiRecording ? '● MIDI' : recording ? `● ${recordElapsed.toFixed(1)}s` : '● Rec'}</button>
        <button className={`icon-button mixer-toggle ${props.mixerOpen ? 'active' : ''}`} title="Open/collapse mixer — M" onClick={props.onMixerToggle}>Mix</button>
        <button className={`icon-button virtual-midi-toggle ${props.virtualKeyboardActive ? 'active' : ''}`} title={`Virtual MIDI keyboard — / (octave ${(props.virtualKeyboardOctave || 0) >= 0 ? '+' : ''}${props.virtualKeyboardOctave || 0}, velocity ${props.virtualKeyboardVelocity || 96})`} onClick={props.onVirtualKeyboardToggle}>{props.virtualKeyboardActive ? `Keys ${(props.virtualKeyboardOctave || 0) >= 0 ? '+' : ''}${props.virtualKeyboardOctave || 0}·v${props.virtualKeyboardVelocity || 96}` : 'Keys'}</button>
        <button className={`play-button ${props.playing ? 'playing' : ''}`} title="Space" onClick={props.onPlayToggle}>{props.playing ? '❚❚' : '▶'}</button>
      </div>
      {recordError && <button className="record-error" title={recordError} onClick={() => setRecordError('')}>Record failed</button>}
      <button className={`save-state ${props.saveState}`} title={props.saveError || (props.saveState === 'saved' ? 'Project saved locally' : props.saveState === 'saving' ? 'Saving project…' : 'Save failed; click to retry')} onClick={props.saveState === 'error' ? props.onRetrySave : undefined}>{props.saveState === 'saved' ? 'Saved' : props.saveState === 'saving' ? 'Saving…' : 'Save failed — retry'}</button>
      <div className="position-readout">
        <strong>{bars}.{beats}.{subdivisions}</strong>
        <span>{formatTime(props.project, props.playheadTicks)}</span>
      </div>
      <label className="tempo-box">BPM
        <input type="number" min="30" max="300" step="0.1" value={props.project.bpm} onChange={e => props.onBpmChange(Number(e.target.value) || props.project.bpm)} />
      </label>
      <select
        className="time-signature-select"
        title="Time signature"
        value={`${props.project.time_signature.numerator}/${props.project.time_signature.denominator}`}
        onChange={event => {
          const [numerator, denominator] = event.target.value.split('/').map(Number)
          props.onTimeSignatureChange(numerator, denominator)
        }}
      >
        {['2/4', '3/4', '4/4', '5/4', '6/8', '7/8', '9/8', '12/8'].map(value => <option key={value} value={value}>{value}</option>)}
      </select>
      <label className="import-midi" data-short="MIDI" title="Import MIDI project">Import MIDI
        <input type="file" accept=".mid,.midi" onChange={e => e.target.files?.[0] && props.onImportMidi(e.target.files[0])} />
      </label>
      <label className="import-midi" data-short="USTX" title="Import OpenUtau project">Import USTX
        <input type="file" accept=".ustx,.zip" onChange={e => e.target.files?.[0] && props.onImportUstx(e.target.files[0])} />
      </label>
      <label className={`import-midi ${props.importingAudio ? 'importing' : ''}`} data-short="Audio" title="Import/transcribe audio">{props.importingAudio ? 'Transcribing audio…' : 'Import audio'}
        <input type="file" accept="audio/*,.wav,.mp3,.flac" disabled={props.importingAudio} onChange={e => e.target.files?.[0] && props.onImportAudio(e.target.files[0])} />
      </label>
    </header>
  )
}
