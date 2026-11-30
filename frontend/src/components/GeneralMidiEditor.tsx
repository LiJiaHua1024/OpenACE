import { useEffect, useRef, useState } from 'react'
import type { MidiClip, MidiNote, Project, TimelineState, Track } from '../types'
import { gridStepTicks, snapTicksToStep } from '../types'
import { ticksForBar, barForTick, beatUnitTicks, signatureAtTick } from '../tempo'
import { zoomTimelineAt } from '../timelineZoom'

const KEY_WIDTH = 58
const RULER_HEIGHT = 26
const VELOCITY_HEIGHT = 52
const MIN_PITCH = 21
const MAX_PITCH = 108

interface Props {
  project: Project
  track: Track
  clip?: MidiClip
  playheadTicks: number
  timeline: TimelineState
  onSeek(ticks: number): void
  onTimelineChange(timeline: TimelineState): void
  beginTransaction(): void
  endTransaction(): void
  updateProject(mutator: (project: Project) => void, transient?: boolean): void
  onCreateClip(trackId: string, ticks: number): void
}

type Tool = 'select' | 'pencil' | 'erase'

interface DragState {
  mode: 'move' | 'resize' | 'velocity'
  noteId: string
  startX: number
  startY: number
  originalStart: number
  originalDuration: number
  originalPitch: number
  originalVelocity: number
}

function blackKey(pitch: number) {
  return [1, 3, 6, 8, 10].includes(pitch % 12)
}

function noteName(pitch: number) {
  const names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
  return `${names[pitch % 12]}${Math.floor(pitch / 12) - 1}`
}

function hasOverlap(notes: MidiNote[], clipDuration: number) {
  let activeEnd = -1
  const ordered = notes
    .filter(note => note.start_ticks < clipDuration)
    .slice()
    .sort((a, b) => (a.start_ticks - b.start_ticks) || ((a.start_ticks + a.duration_ticks) - (b.start_ticks + b.duration_ticks)))
  for (const note of ordered) {
    if (note.start_ticks < activeEnd) return true
    activeEnd = Math.max(activeEnd, note.start_ticks + note.duration_ticks)
  }
  return false
}

export default function GeneralMidiEditor(props: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const [tool, setTool] = useState<Tool>('pencil')
  const [selectedNoteId, setSelectedNoteId] = useState('')
  const [topPitch, setTopPitch] = useState(84)
  const dragRef = useRef<DragState | null>(null)
  const ppq = props.project.ppq
  const clip = props.clip
  const notes = clip?.notes || []
  const aiOverlap = props.track.type === 'ai_instrument' && !!clip && hasOverlap(notes, clip.duration_ticks)
  const snapStep = gridStepTicks(props.timeline, ppq, false) ?? Math.max(1, Math.round(ppq / 4))
  const musicalStep = gridStepTicks(props.timeline, ppq, true)

  const absoluteX = (absoluteTicks: number) => KEY_WIDTH + ((absoluteTicks - props.timeline.scrollTicks) / ppq) * props.timeline.pxPerBeat
  const xForLocal = (ticks: number) => clip ? absoluteX(clip.start_ticks + ticks) : 0
  const localTickForX = (x: number) => {
    if (!clip) return 0
    const absolute = props.timeline.scrollTicks + ((x - KEY_WIDTH) / props.timeline.pxPerBeat) * ppq
    return absolute - clip.start_ticks
  }
  const yForPitch = (pitch: number, rowHeight: number) => RULER_HEIGHT + (topPitch - pitch) * rowHeight
  const pitchForY = (y: number, rowHeight: number) => Math.max(MIN_PITCH, Math.min(MAX_PITCH, topPitch - Math.floor((y - RULER_HEIGHT) / rowHeight)))

  function mutateClip(mutator: (clip: MidiClip) => void, transient = false) {
    if (!clip) return
    props.updateProject(project => {
      const track = project.tracks.find(item => item.id === props.track.id)
      const mutable = track?.midi_clips?.find(item => item.id === clip.id)
      if (mutable) mutator(mutable)
    }, transient)
  }

  function visibleNotes() {
    if (!clip) return [] as MidiNote[]
    return notes.filter(note => note.start_ticks < clip.duration_ticks)
  }

  useEffect(() => {
    const canvas = canvasRef.current
    const parent = canvas?.parentElement
    if (!canvas || !parent) return
    const draw = () => {
      const rect = parent.getBoundingClientRect()
      const width = Math.max(320, Math.floor(rect.width))
      const height = Math.max(220, Math.floor(rect.height))
      const dpr = window.devicePixelRatio || 1
      canvas.width = width * dpr
      canvas.height = height * dpr
      canvas.style.width = `${width}px`
      canvas.style.height = `${height}px`
      const ctx = canvas.getContext('2d')!
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.fillStyle = '#0b0f18'
      ctx.fillRect(0, 0, width, height)
      const noteAreaBottom = height - VELOCITY_HEIGHT
      const rowHeight = 12
      const visibleRows = Math.max(1, Math.floor((noteAreaBottom - RULER_HEIGHT) / rowHeight))
      ctx.fillStyle = '#111722'
      ctx.fillRect(0, 0, width, RULER_HEIGHT)
      ctx.fillStyle = '#0d1420'
      ctx.fillRect(0, RULER_HEIGHT, KEY_WIDTH, noteAreaBottom - RULER_HEIGHT)
      if (!clip) {
        ctx.fillStyle = '#8fa0c5'
        ctx.font = '13px Inter'
        ctx.fillText(props.track.type === 'ai_instrument' ? 'No AI instrument clip selected' : 'No General MIDI clip selected', KEY_WIDTH + 30, 92)
        return
      }
      const clipStartX = absoluteX(clip.start_ticks)
      const clipEndX = absoluteX(clip.start_ticks + clip.duration_ticks)
      ctx.fillStyle = '#5aa7ff10'
      ctx.fillRect(Math.max(KEY_WIDTH, clipStartX), RULER_HEIGHT, Math.max(0, Math.min(width, clipEndX) - Math.max(KEY_WIDTH, clipStartX)), noteAreaBottom - RULER_HEIGHT)
      ctx.strokeStyle = '#5aa7ff66'
      ctx.beginPath(); ctx.moveTo(clipStartX, RULER_HEIGHT); ctx.lineTo(clipStartX, noteAreaBottom); ctx.moveTo(clipEndX, RULER_HEIGHT); ctx.lineTo(clipEndX, noteAreaBottom); ctx.stroke()
      for (let row = 0; row <= visibleRows; row++) {
        const pitch = topPitch - row
        if (pitch < MIN_PITCH) break
        const y = RULER_HEIGHT + row * rowHeight
        ctx.fillStyle = blackKey(pitch) ? '#101522' : '#151b2a'
        ctx.fillRect(KEY_WIDTH, y, width - KEY_WIDTH, rowHeight)
        ctx.strokeStyle = '#242c40'
        ctx.beginPath(); ctx.moveTo(KEY_WIDTH, y); ctx.lineTo(width, y); ctx.stroke()
        ctx.fillStyle = blackKey(pitch) ? '#0a0d14' : '#f4f6fb'
        ctx.fillRect(0, y, KEY_WIDTH - 1, rowHeight)
        ctx.fillStyle = blackKey(pitch) ? '#dfe5f4' : '#111827'
        ctx.font = '9px Inter'
        if (pitch % 12 === 0 || rowHeight >= 12) ctx.fillText(noteName(pitch), 5, y + rowHeight - 3)
      }
      const startBar = barForTick(props.project, Math.max(0, props.timeline.scrollTicks))
      const endTick = props.timeline.scrollTicks + ((width - KEY_WIDTH) / props.timeline.pxPerBeat) * ppq
      ctx.font = '9px Inter'
      for (let bar = startBar; ticksForBar(props.project, bar) < endTick + ppq * 4; bar++) {
        const barTick = ticksForBar(props.project, bar)
        const x = absoluteX(barTick)
        ctx.strokeStyle = '#46516d'
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, noteAreaBottom); ctx.stroke()
        ctx.fillStyle = '#93a0c3'
        if (x >= KEY_WIDTH - 2) ctx.fillText(String(bar + 1), x + 4, 16)
        const signature = signatureAtTick(props.project, barTick)
        const beatUnit = beatUnitTicks(props.project, barTick)
        for (let beat = 1; beat < signature.numerator; beat++) {
          const bx = absoluteX(barTick + beat * beatUnit)
          if (bx < x + 3 || bx > width) continue
          ctx.strokeStyle = '#293147'
          ctx.beginPath(); ctx.moveTo(bx, RULER_HEIGHT); ctx.lineTo(bx, noteAreaBottom); ctx.stroke()
        }
      }
      ctx.strokeStyle = '#313a52'
      ctx.beginPath(); ctx.moveTo(KEY_WIDTH, noteAreaBottom + .5); ctx.lineTo(width, noteAreaBottom + .5); ctx.stroke()
      for (const note of visibleNotes()) {
        const x1 = xForLocal(note.start_ticks)
        const end = Math.min(note.start_ticks + note.duration_ticks, clip.duration_ticks)
        const x2 = xForLocal(end)
        if (x2 < KEY_WIDTH || x1 > width) continue
        const y = yForPitch(note.pitch, rowHeight)
        if (y + rowHeight < RULER_HEIGHT || y > noteAreaBottom) continue
        const selected = note.id === selectedNoteId
        ctx.fillStyle = selected ? '#ffd166' : '#69b7ff'
        ctx.beginPath(); ctx.roundRect(Math.max(KEY_WIDTH, x1), y + 1.5, Math.max(3, x2 - x1), rowHeight - 3, 2.5); ctx.fill()
        ctx.strokeStyle = selected ? '#fff3c2' : '#b9ddff'
        ctx.stroke()
        ctx.fillStyle = '#07101ed8'
        ctx.fillRect(x2 - 3, y + 2, 3, rowHeight - 4)
        const vx1 = x1
        const vx2 = x2
        const velocityHeight = (note.velocity / 127) * (VELOCITY_HEIGHT - 13)
        ctx.fillStyle = selected ? '#ffd166' : '#69b7ff99'
        ctx.fillRect(Math.max(KEY_WIDTH, vx1), height - velocityHeight - 5, Math.max(3, vx2 - vx1), velocityHeight)
      }
      ctx.fillStyle = '#8fa0c5'
      ctx.font = '9px Inter'
      ctx.fillText('Velocity', 7, height - VELOCITY_HEIGHT + 13)
      const playheadX = absoluteX(props.playheadTicks)
      if (playheadX >= KEY_WIDTH && playheadX < width) {
        ctx.strokeStyle = '#ff4f78'
        ctx.beginPath(); ctx.moveTo(playheadX, 0); ctx.lineTo(playheadX, height); ctx.stroke()
      }
      if (clip.disabled) {
        ctx.fillStyle = '#05070b90'
        ctx.fillRect(KEY_WIDTH, RULER_HEIGHT, width - KEY_WIDTH, noteAreaBottom - RULER_HEIGHT)
        ctx.fillStyle = '#c1c8d9'
        ctx.font = '12px Inter'
        ctx.fillText('Clip disabled — editable but silent', KEY_WIDTH + 22, RULER_HEIGHT + 30)
      }
    }
    draw()
    const observer = new ResizeObserver(draw)
    observer.observe(parent)
    return () => observer.disconnect()
  }, [props.project, props.timeline, props.playheadTicks, clip, notes, selectedNoteId, topPitch])

  function point(event: React.PointerEvent) {
    const rect = canvasRef.current!.getBoundingClientRect()
    return { x: event.clientX - rect.left, y: event.clientY - rect.top, width: rect.width, height: rect.height }
  }

  function hitNote(x: number, y: number, height: number) {
    if (!clip) return null
    const noteAreaBottom = height - VELOCITY_HEIGHT
    const rowHeight = 12
    for (const note of [...visibleNotes()].reverse()) {
      const x1 = xForLocal(note.start_ticks)
      const x2 = xForLocal(Math.min(note.start_ticks + note.duration_ticks, clip.duration_ticks))
      const ny = yForPitch(note.pitch, rowHeight)
      if (x >= x1 && x <= x2 && y >= ny && y <= ny + rowHeight) return { note, edge: Math.abs(x - x2) <= 5 ? 'right' as const : 'body' as const }
    }
    return null
  }

  function hitVelocityNote(x: number) {
    if (!clip) return null
    for (const note of [...visibleNotes()].reverse()) {
      const x1 = xForLocal(note.start_ticks)
      const x2 = xForLocal(Math.min(note.start_ticks + note.duration_ticks, clip.duration_ticks))
      if (x >= x1 && x <= x2) return note
    }
    return null
  }

  function onPointerDown(event: React.PointerEvent) {
    if (!clip) return
    const pos = point(event)
    if (pos.x < KEY_WIDTH) return
    canvasRef.current?.setPointerCapture(event.pointerId)
    if (pos.y >= pos.height - VELOCITY_HEIGHT) {
      const note = hitVelocityNote(pos.x)
      if (!note) return
      setSelectedNoteId(note.id)
      props.beginTransaction()
      dragRef.current = { mode: 'velocity', noteId: note.id, startX: pos.x, startY: pos.y, originalStart: note.start_ticks, originalDuration: note.duration_ticks, originalPitch: note.pitch, originalVelocity: note.velocity }
      return
    }
    const hit = hitNote(pos.x, pos.y, pos.height)
    if (hit) {
      setSelectedNoteId(hit.note.id)
      if (tool === 'erase') {
        mutateClip(mutable => { mutable.notes = mutable.notes.filter(note => note.id !== hit.note.id) }, false)
        setSelectedNoteId('')
        return
      }
      props.beginTransaction()
      dragRef.current = { mode: hit.edge === 'right' ? 'resize' : 'move', noteId: hit.note.id, startX: pos.x, startY: pos.y, originalStart: hit.note.start_ticks, originalDuration: hit.note.duration_ticks, originalPitch: hit.note.pitch, originalVelocity: hit.note.velocity }
      return
    }
    if (pos.y < RULER_HEIGHT) {
      props.onSeek(Math.max(0, Math.round(clip.start_ticks + localTickForX(pos.x))))
      return
    }
    if (tool !== 'pencil') return
    const rowHeight = 12
    const rawTick = localTickForX(pos.x)
    const start = Math.max(0, Math.min(clip.duration_ticks - 1, snapTicksToStep(rawTick, musicalStep)))
    const duration = Math.max(1, Math.min(snapStep, clip.duration_ticks - start))
    if (duration <= 0) return
    const pitch = pitchForY(pos.y, rowHeight)
    const id = `midinote_${crypto.randomUUID().slice(0, 12)}`
    mutateClip(mutable => {
      mutable.notes.push({ id, start_ticks: start, duration_ticks: duration, pitch, velocity: 96 })
      mutable.notes.sort((a, b) => a.start_ticks - b.start_ticks || a.pitch - b.pitch)
    }, false)
    setSelectedNoteId(id)
  }

  function onPointerMove(event: React.PointerEvent) {
    const drag = dragRef.current
    if (!drag || !clip) return
    const pos = point(event)
    const deltaTicks = musicalStep === null ? Math.round(((pos.x - drag.startX) / props.timeline.pxPerBeat) * ppq) : Math.round((((pos.x - drag.startX) / props.timeline.pxPerBeat) * ppq) / musicalStep) * musicalStep
    mutateClip(mutable => {
      const note = mutable.notes.find(item => item.id === drag.noteId)
      if (!note) return
      if (drag.mode === 'move') {
        const rowHeight = 12
        const pitchDelta = Math.round((drag.startY - pos.y) / rowHeight)
        note.start_ticks = Math.max(0, Math.min(clip.duration_ticks - 1, drag.originalStart + deltaTicks))
        note.duration_ticks = Math.max(1, Math.min(drag.originalDuration, clip.duration_ticks - note.start_ticks))
        note.pitch = Math.max(MIN_PITCH, Math.min(MAX_PITCH, drag.originalPitch + pitchDelta))
      } else if (drag.mode === 'resize') {
        note.duration_ticks = Math.max(1, Math.min(drag.originalDuration + deltaTicks, clip.duration_ticks - note.start_ticks))
      } else {
        note.velocity = Math.max(1, Math.min(127, drag.originalVelocity + Math.round((drag.startY - pos.y) * 1.5)))
      }
    }, true)
  }

  function onPointerUp(event: React.PointerEvent) {
    if (dragRef.current) {
      dragRef.current = null
      props.endTransaction()
    }
    canvasRef.current?.releasePointerCapture(event.pointerId)
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (target?.closest('input,textarea,select,[contenteditable="true"]')) return
      if ((event.key === 'Delete' || event.key === 'Backspace') && selectedNoteId) {
        event.preventDefault()
        mutateClip(mutable => { mutable.notes = mutable.notes.filter(note => note.id !== selectedNoteId) }, false)
        setSelectedNoteId('')
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [selectedNoteId, clip?.id])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const onWheel = (event: WheelEvent) => {
      const rect = canvas.getBoundingClientRect()
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault()
        props.onTimelineChange(zoomTimelineAt(props.timeline, event.clientX - rect.left, KEY_WIDTH, event.deltaY > 0 ? .9 : 1.1, ppq))
      } else if (event.shiftKey || Math.abs(event.deltaX) > Math.abs(event.deltaY)) {
        event.preventDefault()
        props.onTimelineChange({ ...props.timeline, scrollTicks: Math.max(0, props.timeline.scrollTicks + event.deltaX + event.deltaY) })
      } else {
        event.preventDefault()
        const rows = 18
        setTopPitch(current => Math.max(60, Math.min(MAX_PITCH, current + (event.deltaY > 0 ? -Math.ceil(rows / 3) : Math.ceil(rows / 3)))))
      }
    }
    canvas.addEventListener('wheel', onWheel, { passive: false })
    return () => canvas.removeEventListener('wheel', onWheel)
  }, [props.timeline, ppq])

  function duplicateClip() {
    if (!clip) return
    const sourceId = clip.id
    props.updateProject(project => {
      const track = project.tracks.find(item => item.id === props.track.id)
      const source = track?.midi_clips?.find(item => item.id === sourceId)
      if (!track || !source) return
      const copy = JSON.parse(JSON.stringify(source)) as typeof source
      copy.id = `midiclip_${crypto.randomUUID().slice(0, 12)}`
      copy.start_ticks = source.start_ticks + source.duration_ticks
      copy.notes = copy.notes.map(note => ({ ...note, id: `midinote_${crypto.randomUUID().slice(0, 12)}` }))
      track.midi_clips = [...(track.midi_clips || []), copy].sort((a, b) => a.start_ticks - b.start_ticks)
    }, false)
  }

  function splitClipAtPlayhead() {
    if (!clip) return
    const sourceId = clip.id
    const splitTicks = Math.max(0, Math.round(props.playheadTicks))
    props.updateProject(project => {
      const track = project.tracks.find(item => item.id === props.track.id)
      const source = track?.midi_clips?.find(item => item.id === sourceId)
      if (!track || !source) return
      const end = source.start_ticks + source.duration_ticks
      if (splitTicks <= source.start_ticks || splitTicks >= end) return
      const leftDuration = splitTicks - source.start_ticks
      const rightDuration = end - splitTicks
      const visible = source.notes.flatMap(note => {
        const start = Math.max(0, note.start_ticks)
        const noteEnd = Math.min(source.duration_ticks, note.start_ticks + note.duration_ticks)
        return noteEnd > start ? [{ ...note, start_ticks: start, duration_ticks: noteEnd - start }] : []
      })
      const rightNotes = visible.flatMap(note => {
        const noteEnd = note.start_ticks + note.duration_ticks
        if (noteEnd <= leftDuration) return []
        const start = Math.max(0, note.start_ticks - leftDuration)
        const noteRightEnd = noteEnd - leftDuration
        return [{ ...note, id: `midinote_${crypto.randomUUID().slice(0, 12)}`, start_ticks: start, duration_ticks: noteRightEnd - start }]
      })
      source.notes = visible.flatMap(note => {
        const noteEnd = note.start_ticks + note.duration_ticks
        if (note.start_ticks >= leftDuration) return []
        return [{ ...note, id: `midinote_${crypto.randomUUID().slice(0, 12)}`, duration_ticks: Math.min(noteEnd, leftDuration) - note.start_ticks }]
      })
      source.duration_ticks = leftDuration
      const right = JSON.parse(JSON.stringify(source)) as typeof source
      right.id = `midiclip_${crypto.randomUUID().slice(0, 12)}`
      right.start_ticks = splitTicks
      right.duration_ticks = rightDuration
      right.notes = rightNotes
      track.midi_clips = [...(track.midi_clips || []), right].sort((a, b) => a.start_ticks - b.start_ticks)
    }, false)
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (target?.closest('input, textarea, select, [contenteditable="true"]') || !clip) return
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'e') {
        event.preventDefault(); splitClipAtPlayhead()
      } else if (!event.ctrlKey && !event.metaKey && !event.altKey && event.key === '0') {
        event.preventDefault(); mutateClip(mutable => { mutable.disabled = !mutable.disabled }, false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  return (
    <div className="general-midi-editor">
      <div className="piano-toolbar general-midi-toolbar">
        <span className="midi-editor-title">{props.track.type === 'ai_instrument' ? 'AI instrument' : 'General MIDI'} {clip ? `— ${clip.name}` : ''}</span>
        {(['select', 'pencil', 'erase'] as Tool[]).map(item => <button key={item} className={tool === item ? 'active' : ''} onClick={() => setTool(item)}>{item}</button>)}
        {!clip && <button className="primary" onClick={() => props.onCreateClip(props.track.id, props.playheadTicks)}>Create clip at playhead</button>}
        {clip && <input aria-label="MIDI clip name" value={clip.name} onChange={event => mutateClip(mutable => { mutable.name = event.target.value }, false)} />}
        {clip && <button onClick={() => mutateClip(mutable => { mutable.disabled = !mutable.disabled }, false)}>{clip.disabled ? 'Enable' : 'Disable'}</button>}
        {clip && <button title="Delete selected note" disabled={!selectedNoteId} onClick={() => { mutateClip(mutable => { mutable.notes = mutable.notes.filter(note => note.id !== selectedNoteId) }, false); setSelectedNoteId('') }}>Delete note</button>}
        {clip && <button title="Split clip at playhead" onClick={splitClipAtPlayhead}>Split</button>}
        {clip && <button title="Duplicate clip immediately after its end" onClick={duplicateClip}>Duplicate</button>}
        {clip && <button title="Delete this clip" onClick={() => props.updateProject(project => { const track = project.tracks.find(item => item.id === props.track.id); if (track) track.midi_clips = (track.midi_clips || []).filter(item => item.id !== clip.id) }, false)}>Delete clip</button>}
        <span className={`midi-editor-truth ${aiOverlap ? 'overlap-warning' : ''}`}>{props.track.type === 'ai_instrument' ? `${aiOverlap ? 'Overlapping notes — render will fail · ' : ''}MIDI-DDSP monophonic open render · no ACE proprietary parity` : 'OpenACE piano approximation · clip-local polyphonic MIDI · no vocal lyrics/phonemes'}</span>
      </div>
      <div className="general-midi-canvas-wrap">
        <canvas ref={canvasRef} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} />
      </div>
    </div>
  )
}
