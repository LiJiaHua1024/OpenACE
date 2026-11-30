import { useEffect, useRef, useState } from 'react'
import type { LoudnessReading, Project, Track } from '../types'
import LevelMeter from './LevelMeter'
import LoudnessMeter from './LoudnessMeter'
import { vocalRenderIsStale } from '../renderFingerprint'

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

export default function TrackList(props: Props) {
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

  const orderedSelection = (ids: string[] = selectedTrackIds) => props.project.tracks.filter(track => ids.includes(track.id)).map(track => track.id)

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
  })

  useEffect(() => {
    props.onSelectionChange?.(selectionAnchorRef.current || props.selectedTrackId)
  })

  useEffect(() => {
    if (!menu) return
    const close = () => setMenu(null)
    const key = (event: KeyboardEvent) => { if (event.key === 'Escape') close() }
    window.addEventListener('pointerdown', close)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('pointerdown', close)
      window.removeEventListener('keydown', key)
    }
  }, [menu])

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

  function selectTrack(event: React.MouseEvent, trackId: string) {
    if (event.shiftKey) event.preventDefault()
    const anchorId = selectionAnchorRef.current || props.selectedTrackId
    if (event.shiftKey && anchorId && anchorId !== trackId) {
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

  const menuTrack = menu ? props.project.tracks.find(track => track.id === menu.trackId) : undefined
  const menuIndex = menuTrack ? props.project.tracks.findIndex(track => track.id === menuTrack.id) : -1
  const menuSelection = menuTrack ? selectionForMenu(menuTrack.id) : []
  const menuWidth = 196
  const menuHeight = 344
  const menuLeft = menu ? Math.max(6, Math.min(menu.x, window.innerWidth - menuWidth - 6)) : 0
  const menuTop = menu ? Math.max(6, Math.min(menu.y, window.innerHeight - menuHeight - 6)) : 0

  return (
    <aside className="track-list">
      <div className="panel-title-row">
        <div className="panel-title">Tracks</div>
        <button className={`tiny-button ${props.globalTracksVisible === false ? '' : 'active'}`} title="Show/hide Tempo and Signature tracks" onClick={props.onGlobalTracksToggle}>BPM/SIG</button>
        <button className={`tiny-button ${props.chordTrackVisible === false ? '' : 'active'}`} title="Show/hide Chord Track" onClick={props.onChordTrackToggle}>Chord</button>
        <button className={`tiny-button ${props.videoTrackVisible === false ? '' : 'active'}`} title="Show/hide Video Track" onClick={props.onVideoTrackToggle}>Video</button>
        <button className="tiny-button" onClick={() => props.onAddTrack('vocal')}>+ Vocal</button>
        <button className="tiny-button" onClick={() => props.onAddTrack('accompaniment')}>+ BGM</button>
        <button className="tiny-button" title="Create a non-source General MIDI track" onClick={() => props.onAddTrack('midi')}>+ MIDI</button>
        <button className="tiny-button" title="Create an open MIDI-DDSP AI instrument track (not ACE proprietary parity)" onClick={() => props.onAddTrack('ai_instrument')}>+ AI</button>
      </div>
      <div className="tracks-scroll">
        {props.project.tracks.map(track => (
          <div
            key={track.id}
            data-track-id={track.id}
            className={`track-card ${orderedSelection().includes(track.id) ? 'multi-selected' : ''} ${track.id === props.selectedTrackId ? 'selected' : ''}`}
            onClick={event => selectTrack(event, track.id)}
            onContextMenu={event => openMenu(event, track.id)}
          >
            <div className="track-color" style={{ background: track.color }} />
            <div className="track-main">
              <div className="track-title-row">
                {track.id === (selectionAnchorRef.current || props.selectedTrackId) && <span className="record-arm-dot" title="First selected track is armed for recording" />}
                <input ref={element => { nameInputs.current[track.id] = element }} className="track-name" value={track.name} onClick={e => e.stopPropagation()} onChange={e => props.onPatchTrack(track.id, { name: e.target.value })} />
                <button className="track-menu-button" title="Track operations" onClick={event => openMenu(event, track.id)}>⋯</button>
              </div>
              <div className="track-meta">{track.type === 'midi' || track.type === 'ai_instrument' ? `${track.type} · ${(track.midi_clips || []).length} clips · ${(track.midi_clips || []).reduce((count, clip) => count + (clip.notes || []).length, 0)} notes` : (track.type === 'vocal' ? `${track.type} · ${track.language} · ${track.notes.length} notes` : `${track.type} · ${(track.clips || []).length} clips`)} {vocalRenderIsStale(props.project, track) && <span className="stale-render-badge" title="Notes/expression/tempo/voice changed after this render">stale render</span>}</div>
              {props.getTrackLevel && <LevelMeter compact getLevel={() => props.getTrackLevel!(track.id)} />}
              <div className="track-controls" onClick={e => e.stopPropagation()}>
                <button className={track.mute ? 'toggle active' : 'toggle'} onClick={() => props.onPatchTrack(track.id, { mute: !track.mute })}>M</button>
                <button className={track.solo ? 'toggle active solo' : 'toggle solo'} title="Solo — Ctrl/⌘ click for additive multi-solo" onClick={event => props.onSoloTrack ? props.onSoloTrack(track.id, event.ctrlKey || event.metaKey) : props.onPatchTrack(track.id, { solo: !track.solo })}>S</button>
                <input title="Volume" type="range" min="0" max="1" step="0.01" value={track.volume} onChange={e => props.onPatchTrack(track.id, { volume: Number(e.target.value) })} />
                <input title="Pan" type="range" min="-1" max="1" step="0.01" value={track.pan} onChange={e => props.onPatchTrack(track.id, { pan: Number(e.target.value) })} />
              </div>
              {track.type === 'vocal' && (
                <details className="host-interop" onClick={e => e.stopPropagation()}>
                  <summary>OpenUtau host</summary>
                  <input
                    aria-label="OpenUtau singer id"
                    placeholder="singer id (optional)"
                    value={track.openutau_singer || ''}
                    onChange={e => props.onPatchTrack(track.id, { openutau_singer: e.target.value })}
                  />
                  <input
                    aria-label="OpenUtau phonemizer id"
                    placeholder="phonemizer id (optional)"
                    value={track.openutau_phonemizer || ''}
                    onChange={e => props.onPatchTrack(track.id, { openutau_phonemizer: e.target.value })}
                  />
                </details>
              )}
            </div>
          </div>
        ))}
      </div>
      {props.getMasterLevel && (
        <div className="master-meter-row">
          <span>Master</span>
          <LevelMeter getLevel={props.getMasterLevel} />
        </div>
      )}
      {props.getLoudness && props.onResetLoudness && <LoudnessMeter getReading={props.getLoudness} onReset={props.onResetLoudness} />}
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
            <h3>Create vocal doubles</h3>
            <p className="hint">Creates editable humanized vocal tracks. ACE does not document exact count, panning, or random distributions; OpenACE uses deterministic ±50%/±75% pan placement as an explicit interpretation.</p>
            <label>
              <span>Double tracks</span>
              <input aria-label="Double track count" type="number" min="1" max="4" value={doublesCount} onChange={event => setDoublesCount(Math.max(1, Math.min(4, Number(event.target.value) || 1)))} />
            </label>
            <label>
              <span>Similarity {doublesSimilarity.toFixed(1)}%</span>
              <input aria-label="Doubles similarity" type="range" min="50" max="100" step="0.5" value={doublesSimilarity} onChange={event => setDoublesSimilarity(Number(event.target.value))} />
            </label>
            <label className="checkbox-row">
              <input type="checkbox" checked={doublesRandomPitch} onChange={event => setDoublesRandomPitch(event.target.checked)} />
              Randomize user-drawn pitch
            </label>
            <p className="hint">Humanizes note position/duration and consonant durations while preserving first-vowel anchors. VoiceMix randomization is not exposed because OpenACE has no upstream voice-blending interface.</p>
            {doublesError && <div className="error-text">{doublesError}</div>}
            <div className="dialog-actions">
              <button disabled={doublesBusy} onClick={() => setDoublesTrackId(null)}>Cancel</button>
              <button className="primary" disabled={doublesBusy} onClick={() => void submitDoubles()}>{doublesBusy ? 'Creating…' : 'Create doubles'}</button>
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}
