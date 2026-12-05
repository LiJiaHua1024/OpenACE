import { memo, useEffect, useRef, useState } from 'react'
import { AudioWaveform, Heart, Info, Layers, Menu, Mic, MoreHorizontal, Music2, Plus, SlidersVertical, Sparkles, Volume2, VolumeX, X } from 'lucide-react'
import { api } from '../api'
import type { LoudnessReading, Project, Track, VoiceLibraryState, VoiceProfile } from '../types'
import { vocalRenderIsStale } from '../renderFingerprint'
import { DawCheckbox, DawSelect, DawSlider } from './daw'

interface Props {
  project: Project
  selectedTrackId?: string
  onSelect(trackId: string): void
  onSelectionChange?(firstTrackId?: string): void
  onAddTrack(type: 'vocal' | 'accompaniment' | 'audio' | 'midi' | 'ai_instrument', afterTrackId?: string): void
  onPatchTrack(trackId: string, patch: Partial<Track>): void
  onCreateVocalDoubles?(trackId: string, options: { count: number; similarity: number; randomize_user_pitch: boolean }): Promise<void>
  updateProject(mutator: (project: Project) => void, transient?: boolean): void
  getTrackLevel?(trackId: string): number
  getMasterLevel?(): number
  getLoudness?(): LoudnessReading
  onResetLoudness?(): void
  onSoloTrack?(trackId: string, additive: boolean): void
  globalTracksVisible?: boolean
  onGlobalTracksToggle?(): void
  chordTrackVisible?: boolean
  onChordTrackToggle?(): void
  videoTrackVisible?: boolean
  onVideoTrackToggle?(): void
  onOpenMixer?(): void
  voicePlacementVoiceId?: string
  onVoicePlacementChange?(voice: { id: string; name: string; path: string } | null): void
}

interface MenuState {
  trackId: string
  x: number
  y: number
}

const TRACK_COLORS = ['#7c5cff', '#2fb996', '#e6a23c', '#e45c7a', '#46a3ff', '#9b7e46']

function uid(prefix: string) {
  return `${prefix}_${crypto.randomUUID().slice(0, 12)}`
}

function cloneTrackModel(track: Track, copiedName = false): Track {
  const copy = JSON.parse(JSON.stringify(track)) as Track
  copy.id = uid('track')
  if (copiedName) copy.name = `${track.name} copy`
  copy.notes = copy.notes.map(note => ({ ...note, id: uid('note') }))
  copy.clips = copy.clips.map(clip => ({
    ...clip,
    id: uid('clip'),
    warp_markers: (clip.warp_markers || []).map(marker => ({ ...marker, id: uid('warp') })),
  }))
  copy.breaths = copy.breaths.map((breath: any) => ({ ...breath, id: uid('br') }))
  copy.effects = (copy.effects || []).map(effect => ({ ...effect, id: uid('fx') }))
  copy.created_by_job_id = null
  copy.render_path = null
  copy.render_revision = 0
  copy.render_fingerprint = null
  copy.clips = copy.clips.map(clip => ({ ...clip, created_by_job_id: null, updated_by_job_id: null }))
  return copy
}

function TrackList(props: Props) {
  const [menu, setMenu] = useState<MenuState | null>(null)
  const [doublesTrackId, setDoublesTrackId] = useState<string | null>(null)
  const [doublesCount, setDoublesCount] = useState(2)
  const [doublesSimilarity, setDoublesSimilarity] = useState(87.5)
  const [doublesRandomPitch, setDoublesRandomPitch] = useState(false)
  const [doublesBusy, setDoublesBusy] = useState(false)
  const [doublesError, setDoublesError] = useState<string>('')
  const [selectedTrackIds, setSelectedTrackIds] = useState<string[]>([])
  const nameInputs = useRef<Record<string, HTMLInputElement | null>>({})
  const trackClipboardRef = useRef<Track[]>([])
  const selectionAnchorRef = useRef<string | undefined>(undefined)
  const asideRef = useRef<HTMLElement | null>(null)
  const scrollRef = useRef<HTMLDivElement | null>(null)
  const laneInnerRef = useRef<HTMLDivElement | null>(null)
  const [laneTopPadding, setLaneTopPadding] = useState(0)
  const [laneViewportHeight, setLaneViewportHeight] = useState(0)
  const [voiceLibraryOpen, setVoiceLibraryOpen] = useState(false)
  const [voices, setVoices] = useState<VoiceProfile[]>([])
  const [voiceLibraryError, setVoiceLibraryError] = useState('')
  const [voiceLibraryState, setVoiceLibraryState] = useState<VoiceLibraryState | null>(null)
  const [voiceLibraryTab, setVoiceLibraryTab] = useState<'all' | 'premade' | 'custom' | 'likes' | 'recent'>('all')
  const [voiceLibraryQuery, setVoiceLibraryQuery] = useState('')
  const [voiceLanguageFilter, setVoiceLanguageFilter] = useState('all')
  const [voiceQualityFilter, setVoiceQualityFilter] = useState('all')
  const [voiceInfoId, setVoiceInfoId] = useState<string | null>(null)
  const [lanesMenuOpen, setLanesMenuOpen] = useState(false)
  const [addMenuOpen, setAddMenuOpen] = useState(false)

  const orderedSelection = (ids: string[] = selectedTrackIds) => props.project.tracks.filter(track => ids.includes(track.id)).map(track => track.id)

  useEffect(() => {
    const updateLaneGeometry = () => {
      const scroll = scrollRef.current
      const arrangement = document.querySelector('.arrangement-view')
      if (!scroll || !arrangement) return
      const arrangementRect = arrangement.getBoundingClientRect()
      const scrollRect = scroll.getBoundingClientRect()
      const desiredPadding = arrangementRect.top + 24 - scrollRect.top
      const padding = Math.max(0, Math.round(desiredPadding))
      setLaneTopPadding(padding)
      setLaneViewportHeight(Math.max(120, Math.round(padding + arrangementRect.height - 24)))
    }
    updateLaneGeometry()
    window.addEventListener('resize', updateLaneGeometry)
    const arrangement = document.querySelector('.arrangement-view')
    const observer = arrangement ? new ResizeObserver(updateLaneGeometry) : null
    if (arrangement && observer) observer.observe(arrangement)
    if (scrollRef.current && observer) observer.observe(scrollRef.current)
    return () => {
      window.removeEventListener('resize', updateLaneGeometry)
      observer?.disconnect()
    }
  }, [props.globalTracksVisible, props.chordTrackVisible, props.videoTrackVisible, props.project.tracks.length])

  useEffect(() => {
    const scroll = scrollRef.current
    const inner = laneInnerRef.current
    const arrangement = document.querySelector('.arrangement-view') as HTMLElement | null
    if (!scroll || !inner || !arrangement) return
    const syncLaneTransform = () => {
      inner.style.transform = `translateY(${-arrangement.scrollTop}px)`
    }
    const forwardWheel = (event: WheelEvent) => {
      event.preventDefault()
      arrangement.scrollTop += event.deltaY
    }
    syncLaneTransform()
    arrangement.addEventListener('scroll', syncLaneTransform, { passive: true })
    scroll.addEventListener('wheel', forwardWheel, { passive: false })
    return () => {
      arrangement.removeEventListener('scroll', syncLaneTransform)
      scroll.removeEventListener('wheel', forwardWheel)
    }
  }, [])

  useEffect(() => {
    const validIds = new Set(props.project.tracks.map(track => track.id))
    setSelectedTrackIds(previous => {
      let next = previous.filter(id => validIds.has(id))
      if (props.selectedTrackId && validIds.has(props.selectedTrackId) && !next.includes(props.selectedTrackId)) {
        next = [props.selectedTrackId]
        selectionAnchorRef.current = props.selectedTrackId
      }
      if (!next.length && props.selectedTrackId && validIds.has(props.selectedTrackId)) {
        next = [props.selectedTrackId]
        selectionAnchorRef.current = props.selectedTrackId
      }
      return next.join('|') === previous.join('|') ? previous : next
    })
  }, [props.project.tracks, props.selectedTrackId])

  useEffect(() => {
    props.onSelectionChange?.(selectionAnchorRef.current || props.selectedTrackId)
  }, [props.selectedTrackId])

  useEffect(() => {
    if (!menu && !lanesMenuOpen && !addMenuOpen) return
    const close = () => {
      setMenu(null)
      setLanesMenuOpen(false)
      setAddMenuOpen(false)
    }
    const key = (event: KeyboardEvent) => { if (event.key === 'Escape') close() }
    window.addEventListener('pointerdown', close)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('pointerdown', close)
      window.removeEventListener('keydown', key)
    }
  }, [menu, lanesMenuOpen, addMenuOpen])


  useEffect(() => {
    if (!voiceLibraryOpen) return
    let cancelled = false
    const refresh = () => {
      api.voiceLibrary()
        .then(payload => { if (!cancelled) { setVoices(payload.voices); setVoiceLibraryState(payload); setVoiceLibraryError('') } })
        .catch(error => { if (!cancelled) setVoiceLibraryError(error?.message || String(error)) })
    }
    refresh()
    const events = new EventSource('/api/events')
    events.addEventListener('voice_library', refresh)
    return () => { cancelled = true; events.close() }
  }, [voiceLibraryOpen])

  function voiceDropPayload(event: React.DragEvent): VoiceProfile | null {
    const raw = event.dataTransfer.getData('application/x-openace-voice')
    if (!raw) return null
    try { return JSON.parse(raw) as VoiceProfile } catch { return null }
  }

  function applyVoiceLibraryPayload(payload: VoiceLibraryState) {
    setVoices(payload.voices)
    setVoiceLibraryState(payload)
    setVoiceLibraryError('')
  }

  function markVoiceUsed(voiceId: string) {
    api.recordVoiceUse(voiceId).then(applyVoiceLibraryPayload).catch(() => {})
  }

  function toggleVoiceLike(event: React.MouseEvent, voice: VoiceProfile) {
    event.preventDefault()
    event.stopPropagation()
    const liked = !(voiceLibraryState?.likes || []).includes(voice.id)
    api.setVoiceLike(voice.id, liked).then(applyVoiceLibraryPayload).catch(error => setVoiceLibraryError(error?.message || String(error)))
  }

  function toggleVoiceInfo(event: React.MouseEvent, voice: VoiceProfile) {
    event.preventDefault()
    event.stopPropagation()
    setVoiceInfoId(current => current === voice.id ? null : voice.id)
  }

  function replaceTrackVoice(event: React.DragEvent, track: Track) {
    const voice = voiceDropPayload(event)
    if (!voice || track.type !== 'vocal') return
    event.preventDefault()
    event.stopPropagation()
    props.updateProject(project => {
      const target = project.tracks.find(item => item.id === track.id)
      if (!target || target.type !== 'vocal') return
      target.voice_id = voice.id
      target.reference_voice_path = voice.path
    }, false)
    markVoiceUsed(voice.id)
    props.onSelect(track.id)
  }

  function focusTrackName(trackId: string) {
    const input = nameInputs.current[trackId]
    if (!input) return
    input.focus()
    input.select()
    setMenu(null)
  }

  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return
      const keyName = event.key.toLowerCase()
      if (keyName === 't') {
        event.preventDefault()
        event.stopPropagation()
        props.onAddTrack('audio', props.selectedTrackId)
      } else if (keyName === 'r' && props.selectedTrackId) {
        event.preventDefault()
        event.stopPropagation()
        focusTrackName(props.selectedTrackId)
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })

  function applyTrackSelection(trackId: string, shiftKey = false) {
    const anchorId = selectionAnchorRef.current || props.selectedTrackId
    if (shiftKey && anchorId && anchorId !== trackId) {
      const anchorIndex = props.project.tracks.findIndex(track => track.id === anchorId)
      const targetIndex = props.project.tracks.findIndex(track => track.id === trackId)
      if (anchorIndex >= 0 && targetIndex >= 0) {
        const [from, to] = anchorIndex < targetIndex ? [anchorIndex, targetIndex] : [targetIndex, anchorIndex]
        setSelectedTrackIds(props.project.tracks.slice(from, to + 1).map(track => track.id))
      }
    } else {
      selectionAnchorRef.current = trackId
      setSelectedTrackIds([trackId])
    }
    props.onSelect(trackId)
  }

  function selectTrack(event: React.MouseEvent, trackId: string) {
    if (event.shiftKey) event.preventDefault()
    applyTrackSelection(trackId, event.shiftKey)
  }

  function openMenu(event: React.MouseEvent, trackId: string) {
    event.preventDefault()
    event.stopPropagation()
    if (!orderedSelection().includes(trackId)) setSelectedTrackIds([trackId])
    props.onSelect(trackId)
    setMenu({ trackId, x: event.clientX, y: event.clientY })
  }

  function selectionForMenu(menuTrackId: string) {
    const ordered = orderedSelection()
    return ordered.includes(menuTrackId) ? ordered : [menuTrackId]
  }

  function copyTracks(ids: string[]) {
    const ordered = orderedSelection(ids)
    trackClipboardRef.current = props.project.tracks.filter(track => ordered.includes(track.id)).map(track => JSON.parse(JSON.stringify(track)) as Track)
    setMenu(null)
  }

  function cutTracks(ids: string[]) {
    const ordered = orderedSelection(ids)
    trackClipboardRef.current = props.project.tracks.filter(track => ordered.includes(track.id)).map(track => JSON.parse(JSON.stringify(track)) as Track)
    deleteTracks(ordered, false)
    setMenu(null)
  }

  function pasteTracksBelow(targetTrackId: string) {
    if (!trackClipboardRef.current.length) return
    const pastedIds: string[] = []
    props.updateProject(project => {
      const index = project.tracks.findIndex(track => track.id === targetTrackId)
      if (index < 0) return
      const pasted = trackClipboardRef.current.map(track => cloneTrackModel(track, false))
      pastedIds.push(...pasted.map(track => track.id))
      project.tracks.splice(index + 1, 0, ...pasted)
    }, false)
    if (pastedIds.length) {
      selectionAnchorRef.current = pastedIds[0]
      setSelectedTrackIds(pastedIds)
      props.onSelect(pastedIds[pastedIds.length - 1])
    }
    setMenu(null)
  }

  function duplicateTracks(ids: string[]) {
    const ordered = orderedSelection(ids)
    const duplicatedIds: string[] = []
    props.updateProject(project => {
      const sourceTracks = project.tracks.filter(track => ordered.includes(track.id))
      if (!sourceTracks.length) return
      const copies = sourceTracks.map(track => cloneTrackModel(track, true))
      duplicatedIds.push(...copies.map(track => track.id))
      const lastIndex = Math.max(...sourceTracks.map(source => project.tracks.findIndex(track => track.id === source.id)))
      project.tracks.splice(lastIndex + 1, 0, ...copies)
    }, false)
    if (duplicatedIds.length) {
      selectionAnchorRef.current = duplicatedIds[0]
      setSelectedTrackIds(duplicatedIds)
      props.onSelect(duplicatedIds[duplicatedIds.length - 1])
    }
    setMenu(null)
  }

  function moveTrack(trackId: string, direction: -1 | 1) {
    props.updateProject(project => {
      const index = project.tracks.findIndex(track => track.id === trackId)
      const target = index + direction
      if (index < 0 || target < 0 || target >= project.tracks.length) return
      const [track] = project.tracks.splice(index, 1)
      project.tracks.splice(target, 0, track)
    }, false)
    setMenu(null)
  }

  function deleteTracks(ids: string[], closeMenu = true) {
    const ordered = orderedSelection(ids)
    const firstIndex = props.project.tracks.findIndex(track => track.id === ordered[0])
    const fallback = props.project.tracks.find((track, index) => index >= firstIndex && !ordered.includes(track.id)) || [...props.project.tracks].reverse().find(track => !ordered.includes(track.id))
    props.updateProject(project => {
      project.tracks = project.tracks.filter(track => !ordered.includes(track.id))
    }, false)
    if (props.selectedTrackId && ordered.includes(props.selectedTrackId) && fallback) props.onSelect(fallback.id)
    selectionAnchorRef.current = fallback?.id
    setSelectedTrackIds(fallback ? [fallback.id] : [])
    if (closeMenu) setMenu(null)
  }

  function setTrackColor(ids: string[], color: string) {
    const ordered = orderedSelection(ids)
    props.updateProject(project => {
      for (const track of project.tracks) if (ordered.includes(track.id)) track.color = color
    }, false)
    setMenu(null)
  }


  function openDoublesPanel(trackId: string) {
    setDoublesTrackId(trackId)
    setDoublesCount(2)
    setDoublesSimilarity(87.5)
    setDoublesRandomPitch(false)
    setDoublesError('')
    setMenu(null)
  }

  async function submitDoubles() {
    if (!doublesTrackId || !props.onCreateVocalDoubles || doublesBusy) return
    setDoublesBusy(true)
    setDoublesError('')
    try {
      await props.onCreateVocalDoubles(doublesTrackId, {
        count: doublesCount,
        similarity: doublesSimilarity,
        randomize_user_pitch: doublesRandomPitch,
      })
      setDoublesTrackId(null)
    } catch (error: any) {
      setDoublesError(error?.message || String(error))
    } finally {
      setDoublesBusy(false)
    }
  }

  const premadeVoices = voices.filter(voice => voice.origin === 'premade-open-demo')
  const customVoices = voices.filter(voice => voice.origin !== 'premade-open-demo')
  const voiceLikes = new Set(voiceLibraryState?.likes || [])
  const voiceRecentRank = new Map((voiceLibraryState?.recent || []).map((item, index) => [item.voice_id, index]))
  const voiceLanguages = Array.from(new Set(voices.map(voice => voice.native_language || 'unknown'))).sort()
  const normalizedVoiceQuery = voiceLibraryQuery.trim().toLowerCase()
  const visibleLibraryVoices = voices.filter(voice => {
    if (voiceLibraryTab === 'premade' && voice.origin !== 'premade-open-demo') return false
    if (voiceLibraryTab === 'custom' && voice.origin === 'premade-open-demo') return false
    if (voiceLibraryTab === 'likes' && !voiceLikes.has(voice.id)) return false
    if (voiceLibraryTab === 'recent' && !voiceRecentRank.has(voice.id)) return false
    if (voiceLanguageFilter !== 'all' && (voice.native_language || 'unknown') !== voiceLanguageFilter) return false
    if (voiceQualityFilter === 'clean' && voice.quality_warnings.length) return false
    if (voiceQualityFilter === 'warnings' && !voice.quality_warnings.length) return false
    if (normalizedVoiceQuery) {
      const haystack = `${voice.name} ${voice.id} ${voice.origin || 'custom'} ${voice.native_language || 'unknown'} ${(voice.tags || []).join(' ')} ${voice.license_label || ''}`.toLowerCase()
      if (!haystack.includes(normalizedVoiceQuery)) return false
    }
    return true
  }).sort((a, b) => voiceLibraryTab === 'recent' ? (voiceRecentRank.get(a.id) ?? 999) - (voiceRecentRank.get(b.id) ?? 999) : 0)

  function renderVoiceLibraryCard(voice: VoiceProfile) {
    const provenance = voice.license_label ? ` · ${voice.license_label}` : ''
    const liked = voiceLikes.has(voice.id)
    const infoOpen = voiceInfoId === voice.id
    return (
      <div key={voice.id} className={`voice-library-card${props.voicePlacementVoiceId === voice.id ? ' armed' : ''}${voice.origin === 'premade-open-demo' ? ' premade' : ''}`} draggable title={`${voice.duration_seconds.toFixed(1)}s · ${voice.sample_rate}Hz${provenance}${voice.quality_warnings.length ? ` · ${voice.quality_warnings.join('; ')}` : ''}`} onDragStart={event => {
        event.dataTransfer.setData('application/x-openace-voice', JSON.stringify(voice))
        event.dataTransfer.effectAllowed = 'copy'
      }} onClick={() => props.onVoicePlacementChange?.(props.voicePlacementVoiceId === voice.id ? null : { id: voice.id, name: voice.name, path: voice.path })}>
        <div className="voice-library-card-title">
          <b>{voice.name}</b>
          <span className="voice-card-tools">
            <button type="button" aria-label={`${liked ? 'Unlike' : 'Like'} ${voice.name}`} className={liked ? 'voice-like active' : 'voice-like'} title={liked ? 'Unlike voice' : 'Like voice'} onClick={event => toggleVoiceLike(event, voice)}>
              <Heart size={11} fill={liked ? 'currentColor' : 'none'} aria-hidden="true" />
            </button>
            <button type="button" aria-label={`${infoOpen ? 'Hide' : 'Show'} info for ${voice.name}`} className={infoOpen ? 'voice-info-toggle active' : 'voice-info-toggle'} title="Voice info" onClick={event => toggleVoiceInfo(event, voice)}>
              <Info size={11} aria-hidden="true" />
            </button>
          </span>
        </div>
        <span>{voice.duration_seconds.toFixed(1)}s · {voice.channels}ch{voice.native_language ? ` · ${voice.native_language}` : ''}{voice.quality_warnings.length ? ` · ${voice.quality_warnings.length} warning${voice.quality_warnings.length === 1 ? '' : 's'}` : ''}</span>
        {voice.license_label && <em>Apache-2.0 demo · info for full provenance</em>}
        {infoOpen && (
          <div className="voice-library-info">
            <div>{voice.origin === 'premade-open-demo' ? 'Built-in open demo' : 'Custom zero-shot'} · {(voice.sample_rate / 1000).toFixed(1)}kHz · {(voice.size_bytes / 1024).toFixed(0)}KB</div>
            <div>peak {voice.peak_level.toFixed(2)} · RMS {voice.rms_dbfs.toFixed(1)}dB · voiced {voice.voiced_seconds.toFixed(1)}s</div>
            {voice.license_label && <div className="voice-info-license">{voice.license_label}</div>}
            {(voice.tags || []).length > 0 && <div>tags {(voice.tags || []).join(', ')}</div>}
            {voice.source_voice_id && <div>trimmed from {voice.source_voice_id} at {voice.trim_start_seconds?.toFixed(2)}–{voice.trim_end_seconds?.toFixed(2)}s</div>}
            {voice.quality_warnings.length ? voice.quality_warnings.map((warning, index) => <div key={index} className="voice-info-warning">{warning}</div>) : <div>No measured quality warnings.</div>}
          </div>
        )}
      </div>
    )
  }

  const menuTrack = menu ? props.project.tracks.find(track => track.id === menu.trackId) : undefined
  const menuIndex = menuTrack ? props.project.tracks.findIndex(track => track.id === menuTrack.id) : -1
  const menuSelection = menuTrack ? selectionForMenu(menuTrack.id) : []
  const menuWidth = 220
  const menuHeight = 470
  const menuLeft = menu ? Math.max(6, Math.min(menu.x, window.innerWidth - menuWidth - 6)) : 0
  const menuTop = menu ? Math.max(6, Math.min(menu.y, window.innerHeight - menuHeight - 6)) : 0

  const showRailToggles = laneTopPadding >= 68

  return (
    <aside ref={asideRef} className="track-list v2-track-rail">
      <div className="panel-title-row v2-rail-head">
        <button
          type="button"
          className={`v2-rail-icon-btn ${lanesMenuOpen ? 'active' : ''}`}
          title="Global lanes & Voice Library"
          aria-label="Track lanes menu"
          onPointerDown={event => event.stopPropagation()}
          onClick={event => {
            event.stopPropagation()
            setAddMenuOpen(false)
            setLanesMenuOpen(open => !open)
          }}
        >
          <Menu size={13} strokeWidth={1.9} aria-hidden="true" />
        </button>
        {!showRailToggles && (
          <button
            type="button"
            className={`v2-rail-icon-btn voice-library-toggle ${voiceLibraryOpen ? 'active' : ''}`}
            title="Open the local zero-shot Voice Library; drag voices onto vocal tracks or the canvas"
            aria-label="Voices"
            onClick={() => setVoiceLibraryOpen(open => !open)}
          >
            <Mic size={12} strokeWidth={1.9} aria-hidden="true" />
          </button>
        )}
        <button
          type="button"
          className={`v2-rail-icon-btn ${addMenuOpen ? 'active' : ''}`}
          title="Add track"
          aria-label="Add track"
          onPointerDown={event => event.stopPropagation()}
          onClick={event => {
            event.stopPropagation()
            setLanesMenuOpen(false)
            setAddMenuOpen(open => !open)
          }}
        >
          <Plus size={13} strokeWidth={2} aria-hidden="true" />
        </button>
      </div>
      {lanesMenuOpen && (
        <div className="rail-menu-popover" role="menu" aria-label="Track lanes options" onPointerDown={event => event.stopPropagation()}>
          <button
            type="button"
            className={`rail-menu-item ${props.globalTracksVisible === false ? '' : 'active'}`}
            title="Show/hide Tempo and Signature tracks"
            onClick={() => { props.onGlobalTracksToggle?.(); setLanesMenuOpen(false) }}
          >
            <span>BPM/SIG</span>
            <em>{props.globalTracksVisible === false ? 'Hidden' : 'Shown'}</em>
          </button>
          <button
            type="button"
            className={`rail-menu-item ${props.chordTrackVisible === false ? '' : 'active'}`}
            title="Show/hide Chord Track"
            onClick={() => { props.onChordTrackToggle?.(); setLanesMenuOpen(false) }}
          >
            <span>Chord</span>
            <em>{props.chordTrackVisible === false ? 'Hidden' : 'Shown'}</em>
          </button>
          <button
            type="button"
            className={`rail-menu-item ${props.videoTrackVisible === false ? '' : 'active'}`}
            title="Show/hide Video Track"
            onClick={() => { props.onVideoTrackToggle?.(); setLanesMenuOpen(false) }}
          >
            <span>Video</span>
            <em>{props.videoTrackVisible === false ? 'Hidden' : 'Shown'}</em>
          </button>
          <button
            type="button"
            className={`rail-menu-item ${voiceLibraryOpen ? 'active' : ''}`}
            title="Open the local zero-shot Voice Library"
            onClick={() => { setVoiceLibraryOpen(open => !open); setLanesMenuOpen(false) }}
          >
            <span>Voices</span>
            <em>{voiceLibraryOpen ? 'Open' : 'Library'}</em>
          </button>
        </div>
      )}
      {addMenuOpen && (
        <div className="rail-menu-popover" role="menu" aria-label="Add track" onPointerDown={event => event.stopPropagation()}>
          <button type="button" className="rail-menu-item" onClick={() => { props.onAddTrack('vocal'); setAddMenuOpen(false) }}>
            <Mic size={13} aria-hidden="true" />
            <span>+ Vocal</span>
          </button>
          <button type="button" className="rail-menu-item" onClick={() => { props.onAddTrack('accompaniment'); setAddMenuOpen(false) }}>
            <AudioWaveform size={13} aria-hidden="true" />
            <span>+ BGM</span>
          </button>
          <button type="button" className="rail-menu-item" title="Create a non-source General MIDI track" onClick={() => { props.onAddTrack('midi'); setAddMenuOpen(false) }}>
            <Music2 size={13} aria-hidden="true" />
            <span>+ MIDI</span>
          </button>
          <button type="button" className="rail-menu-item" title="Create an open MIDI-DDSP AI instrument track (not ACE proprietary parity)" onClick={() => { props.onAddTrack('ai_instrument'); setAddMenuOpen(false) }}>
            <Sparkles size={13} aria-hidden="true" />
            <span>+ AI</span>
          </button>
        </div>
      )}
      <div ref={scrollRef} className="tracks-scroll" style={{ paddingTop: laneTopPadding, height: laneViewportHeight || undefined }}>
        {showRailToggles && (
          <div className="rail-global-toggles">
            <button
              type="button"
              className="rail-square-btn"
              title="Open Mixer (M)"
              aria-label="Open Mixer"
              onClick={() => props.onOpenMixer?.()}
            >
              <SlidersVertical size={12} aria-hidden="true" />
            </button>
            <button
              type="button"
              className={`rail-square-btn ${props.globalTracksVisible === false ? '' : 'active'}`}
              title="Show/hide Tempo and Signature tracks"
              onClick={props.onGlobalTracksToggle}
            >
              <span>BPM</span>
            </button>
            <button
              type="button"
              className={`rail-square-btn ${props.chordTrackVisible === false ? '' : 'active'}`}
              title="Show/hide Chord Track"
              onClick={props.onChordTrackToggle}
            >
              <Layers size={12} aria-hidden="true" />
            </button>
            <button
              type="button"
              className={`rail-square-btn voice-library-toggle ${voiceLibraryOpen ? 'active' : ''}`}
              title="Open the local zero-shot Voice Library; drag voices onto vocal tracks or the canvas"
              onClick={() => setVoiceLibraryOpen(open => !open)}
            >
              <Mic size={12} aria-hidden="true" />
            </button>
          </div>
        )}
        <div ref={laneInnerRef} className="tracks-lane-inner">
        {props.project.tracks.map((track, trackIndex) => (
          <div
            key={track.id}
            data-track-id={track.id}
            className={`track-card ${orderedSelection().includes(track.id) ? 'multi-selected' : ''} ${track.id === props.selectedTrackId ? 'selected' : ''}`}
            onClick={event => selectTrack(event, track.id)}
            onContextMenu={event => openMenu(event, track.id)}
            onDragOver={event => { if (track.type === 'vocal' && event.dataTransfer.types.includes('application/x-openace-voice')) { event.preventDefault(); event.dataTransfer.dropEffect = 'copy' } }}
            onDrop={event => replaceTrackVoice(event, track)}
          >
            <div className="track-corner-index" style={{ background: track.color }} title={`Track ${trackIndex + 1}`}>
              <span>{trackIndex + 1}</span>
            </div>
            <div className="track-avatar-wrap">
              {track.type === 'vocal' ? (
                <button
                  type="button"
                  className="track-avatar-badge track-type-icon type-vocal track-voice-entry"
                  style={{ borderColor: track.color }}
                  title="Open Voice Library for this vocal track"
                  onClick={event => { event.stopPropagation(); setVoiceLibraryOpen(true) }}
                >
                  <Mic size={13} strokeWidth={1.85} aria-hidden="true" />
                </button>
              ) : (
                <span
                  className={`track-avatar-badge track-type-icon type-${track.type}`}
                  style={{ borderColor: track.color }}
                  title={`${track.type} track`}
                >
                  {track.type === 'midi' ? (
                    <Music2 size={13} strokeWidth={1.85} aria-hidden="true" />
                  ) : track.type === 'ai_instrument' ? (
                    <Sparkles size={13} strokeWidth={1.85} aria-hidden="true" />
                  ) : (
                    <AudioWaveform size={13} strokeWidth={1.85} aria-hidden="true" />
                  )}
                </span>
              )}
              {track.id === (selectionAnchorRef.current || props.selectedTrackId) && (
                <span className="record-arm-dot" title="First selected track is armed for recording" />
              )}
              {vocalRenderIsStale(props.project, track) && (
                <span className="stale-render-badge v2-stale-dot" title="Notes/expression/tempo/voice changed after this render" />
              )}
            </div>
            <input
              ref={element => { nameInputs.current[track.id] = element }}
              className="track-name"
              aria-label={`Track ${trackIndex + 1} name`}
              value={track.name}
              onMouseDown={e => { if (e.button !== 0) return; e.preventDefault(); e.stopPropagation(); applyTrackSelection(track.id, e.shiftKey) }}
              onClick={e => e.stopPropagation()}
              onChange={e => props.onPatchTrack(track.id, { name: e.target.value })}
            />
            <div className="track-quick-actions" onClick={event => event.stopPropagation()}>
              <button
                type="button"
                className={track.mute ? 'track-mute active' : 'track-mute'}
                title={track.mute ? 'Unmute track' : 'Mute track'}
                onClick={event => { event.stopPropagation(); props.onPatchTrack(track.id, { mute: !track.mute }) }}
              >
                {track.mute ? <VolumeX size={10} aria-hidden="true" /> : <Volume2 size={10} aria-hidden="true" />}
              </button>
              <button
                type="button"
                className={track.solo ? 'track-solo active' : 'track-solo'}
                title="Solo — Ctrl/⌘ click for additive multi-solo"
                onClick={event => { event.stopPropagation(); props.onSoloTrack ? props.onSoloTrack(track.id, event.ctrlKey || event.metaKey) : props.onPatchTrack(track.id, { solo: !track.solo }) }}
              >S</button>
              <button
                type="button"
                className="track-fx"
                title="Open mixer for track effects and level control"
                onClick={event => { event.stopPropagation(); props.onOpenMixer?.() }}
              >FX</button>
              <button
                type="button"
                className="track-menu-button"
                title="Track operations"
                aria-label="Track operations"
                onClick={event => openMenu(event, track.id)}
              >
                <MoreHorizontal size={11} aria-hidden="true" />
              </button>
            </div>
          </div>
        ))}
        </div>
      </div>
      {voiceLibraryOpen && (
        <div className="voice-library-popover" onClick={event => event.stopPropagation()}>
          <div className="voice-library-head">
            <strong>Voice Library</strong>
            <span>local</span>
            <button type="button" aria-label="Close voice library" onClick={() => { setVoiceLibraryOpen(false); props.onVoicePlacementChange?.(null) }}>
              <X size={13} aria-hidden="true" />
            </button>
          </div>
          <div className="voice-library-controls">
            <input aria-label="Search voices" placeholder="Search voices" value={voiceLibraryQuery} onChange={event => setVoiceLibraryQuery(event.target.value)} />
            <DawSelect
              compact
              ariaLabel="Voice language filter"
              value={voiceLanguageFilter}
              onChange={setVoiceLanguageFilter}
              options={[
                { value: 'all', label: 'All languages' },
                ...voiceLanguages.map(language => ({ value: language, label: language === 'unknown' ? 'Unknown language' : language })),
              ]}
            />
            <DawSelect
              compact
              ariaLabel="Voice quality filter"
              value={voiceQualityFilter}
              onChange={setVoiceQualityFilter}
              options={[
                { value: 'all', label: 'All quality' },
                { value: 'clean', label: 'No warnings' },
                { value: 'warnings', label: 'Has warnings' },
              ]}
            />
          </div>
          <div className="voice-library-tabs" role="tablist" aria-label="Voice sources">
            {([
              ['all', 'All', `All voices (${voices.length})`],
              ['premade', 'Demo', `Pre-made open demos (${premadeVoices.length})`],
              ['custom', 'User', `Custom zero-shot (${customVoices.length})`],
              ['likes', '♥', `Likes (${voiceLikes.size})`],
              ['recent', 'Rec', 'Recent voice use'],
            ] as const).map(([tab, label, fullLabel]) => (
              <button key={tab} data-voice-tab={tab} role="tab" aria-selected={voiceLibraryTab === tab} title={fullLabel} className={voiceLibraryTab === tab ? 'active' : ''} onClick={() => setVoiceLibraryTab(tab)}>{label}</button>
            ))}
          </div>
          {voiceLibraryError && <div className="error-text">{voiceLibraryError}</div>}
          {!voiceLibraryError && !visibleLibraryVoices.length && (
            <div className="voice-library-empty">{normalizedVoiceQuery || voiceLanguageFilter !== 'all' || voiceQualityFilter !== 'all' ? 'No voices match the truthful local metadata filters.' : voiceLibraryTab === 'likes' ? 'No liked voices yet. Use the heart on a real voice card.' : voiceLibraryTab === 'recent' ? 'No recent voice use yet. Assign or place a voice in a project.' : voiceLibraryTab === 'premade' ? 'Bundled open demo references are missing; reinstall OpenACE resources.' : voiceLibraryTab === 'custom' ? 'No custom reference voices yet. Upload or trim one in the vocal inspector, then drag it onto the canvas.' : 'No voices available.'}</div>
          )}
          {visibleLibraryVoices.map(renderVoiceLibraryCard)}
          <div className="voice-library-note">Click a voice to arm placement, then click a vocal lane or empty canvas. Drag onto canvas/lane for the same result, or onto a vocal track header to replace its voice. Likes/Recent are local usage metadata recorded only after real assignment or placement. Bundled entries are Apache-2.0 SoulX demo references, not ACE Studio proprietary premade voices. Cloned/community/blended/cloud sources and unavailable ACE singer attributes are absent and not faked.</div>
        </div>
      )}
      {menu && menuTrack && (
        <div
          className="track-context-menu"
          style={{ left: menuLeft, top: menuTop, width: menuWidth }}
          onPointerDown={event => event.stopPropagation()}
          onContextMenu={event => event.preventDefault()}
        >
          {menuSelection.length > 1 && <div className="track-selection-count">{menuSelection.length} tracks selected</div>}
          <button onClick={() => focusTrackName(menuTrack.id)}>Rename track</button>
          <button onClick={() => copyTracks(menuSelection)}>{menuSelection.length > 1 ? `Copy ${menuSelection.length} tracks` : 'Copy track'}</button>
          <button onClick={() => cutTracks(menuSelection)}>{menuSelection.length > 1 ? `Cut ${menuSelection.length} tracks` : 'Cut track'}</button>
          <button disabled={!trackClipboardRef.current.length} onClick={() => pasteTracksBelow(menuTrack.id)}>Paste tracks below</button>
          <button onClick={() => duplicateTracks(menuSelection)}>{menuSelection.length > 1 ? `Duplicate ${menuSelection.length} tracks` : 'Duplicate track'}</button>
          <button disabled={menuSelection.length !== 1 || menuTrack.type !== 'vocal' || !menuTrack.notes.length || !props.onCreateVocalDoubles} title={menuTrack.type !== 'vocal' ? 'Vocal doubles require a vocal track' : !menuTrack.notes.length ? 'Vocal doubles require notes' : 'Create editable humanized vocal-double tracks'} onClick={() => openDoublesPanel(menuTrack.id)}>Create vocal doubles</button>
          <button disabled={menuSelection.length !== 1 || menuIndex <= 0} title={menuSelection.length !== 1 ? 'Move one track at a time' : undefined} onClick={() => moveTrack(menuTrack.id, -1)}>Move up</button>
          <button disabled={menuSelection.length !== 1 || menuIndex < 0 || menuIndex >= props.project.tracks.length - 1} title={menuSelection.length !== 1 ? 'Move one track at a time' : undefined} onClick={() => moveTrack(menuTrack.id, 1)}>Move down</button>
          <div className="track-menu-mixing" onClick={event => event.stopPropagation()}>
            <label>
              <span>Volume</span>
              <DawSlider ariaLabel="Track volume" min={0} max={1} step={0.01} defaultValue={0.8} value={menuTrack.volume} onChange={val => props.onPatchTrack(menuTrack.id, { volume: val })} />
            </label>
            <label>
              <span>Pan</span>
              <DawSlider ariaLabel="Track pan" min={-1} max={1} step={0.01} defaultValue={0} bipolar value={menuTrack.pan} onChange={val => props.onPatchTrack(menuTrack.id, { pan: val })} />
            </label>
          </div>
          {menuTrack.type === 'vocal' && (
            <div className="track-menu-host" onClick={event => event.stopPropagation()}>
              <span>OpenUtau host</span>
              <input aria-label="OpenUtau singer id" placeholder="singer id (optional)" value={menuTrack.openutau_singer || ''} onChange={event => props.onPatchTrack(menuTrack.id, { openutau_singer: event.target.value })} />
              <input aria-label="OpenUtau phonemizer id" placeholder="phonemizer id (optional)" value={menuTrack.openutau_phonemizer || ''} onChange={event => props.onPatchTrack(menuTrack.id, { openutau_phonemizer: event.target.value })} />
            </div>
          )}
          <div className="track-color-row">
            {TRACK_COLORS.map(color => (
              <button
                key={color}
                className={`track-color-swatch ${menuTrack.color === color ? 'active' : ''}`}
                style={{ background: color }}
                title={`Color ${color}`}
                onClick={() => setTrackColor(menuSelection, color)}
              />
            ))}
          </div>
          <button className="danger" onClick={() => deleteTracks(menuSelection)}>{menuSelection.length > 1 ? `Delete ${menuSelection.length} tracks` : 'Delete track'}</button>
        </div>
      )}
      {doublesTrackId && (
        <div className="modal-backdrop" onClick={() => !doublesBusy && setDoublesTrackId(null)}>
          <div className="doubles-dialog" onClick={event => event.stopPropagation()}>
            <div className="doubles-head">
              <h3>Create vocal doubles</h3>
              <button type="button" className="popover-close" aria-label="Close vocal doubles" disabled={doublesBusy} onClick={() => setDoublesTrackId(null)}>
                <X size={13} aria-hidden="true" />
              </button>
            </div>
            <p className="hint">Creates editable humanized vocal tracks. ACE does not document exact count, panning, or random distributions; OpenACE uses deterministic ±50%/±75% pan placement as an explicit interpretation.</p>
            <div className="doubles-field">
              <span className="doubles-field-label">Double tracks</span>
              <input aria-label="Double track count" type="number" min="1" max="4" value={doublesCount} onChange={event => setDoublesCount(Math.max(1, Math.min(4, Number(event.target.value) || 1)))} />
            </div>
            <div className="doubles-field">
              <span className="doubles-field-label">Similarity {doublesSimilarity.toFixed(1)}%</span>
              <DawSlider ariaLabel="Doubles similarity" min={50} max={100} step={0.5} defaultValue={87.5} value={doublesSimilarity} onChange={setDoublesSimilarity} />
            </div>
            <div className="doubles-field">
              <span className="doubles-field-label">Variation</span>
              <DawCheckbox checked={doublesRandomPitch} onChange={setDoublesRandomPitch} label="Randomize user-drawn pitch" />
            </div>
            <p className="hint">Humanizes note position/duration and consonant durations while preserving first-vowel anchors. VoiceMix randomization is not exposed because OpenACE has no upstream voice-blending interface.</p>
            {doublesError && <div className="error-text">{doublesError}</div>}
            <div className="dialog-actions">
              <button type="button" disabled={doublesBusy} onClick={() => setDoublesTrackId(null)}>Cancel</button>
              <button type="button" className="primary" disabled={doublesBusy} onClick={() => void submitDoubles()}>{doublesBusy ? 'Creating…' : 'Create doubles'}</button>
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}

export default memo(TrackList, (prev, next) =>
  prev.project === next.project
  && prev.selectedTrackId === next.selectedTrackId
  && prev.globalTracksVisible === next.globalTracksVisible
  && prev.chordTrackVisible === next.chordTrackVisible
  && prev.videoTrackVisible === next.videoTrackVisible
  && prev.voicePlacementVoiceId === next.voicePlacementVoiceId,
)
