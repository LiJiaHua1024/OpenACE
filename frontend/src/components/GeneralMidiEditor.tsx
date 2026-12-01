import { useEffect, useRef, useState } from 'react'
import type { MidiClip, MidiControlPoint, MidiNote, Project, TimelineState, Track } from '../types'
import { cloneMidiControllerCurves, gridStepTicks, midiControllerValueAt, sliceMidiControllerCurves, snapTicksToStep } from '../types'
import { ticksForBar, barForTick, beatUnitTicks, signatureAtTick } from '../tempo'
import { zoomTimelineAt } from '../timelineZoom'

const KEY_WIDTH = 58
const RULER_HEIGHT = 26
const VELOCITY_HEIGHT = 78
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
  updateProject(mutator: (project: Project) => void, transient?: boolean, skipSave?: boolean, undoKey?: string): void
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

interface ControlDragState {
  mode: 'point' | 'draw'
  key: string
  pointId?: string
  lastTick?: number
  startX?: number
  startY?: number
  originalPoints?: { id: string; tick: number; value: number }[]
}

interface ControlMarqueeState {
  startX: number
  startY: number
  currentX: number
  currentY: number
  additive: boolean
  baseIds: string[]
}

interface ControlClipboardItem {
  tick: number
  value: number
}

type LaneKey = 'velocity' | 'pitch_bend' | 'cc1' | 'other'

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
  const controlDragRef = useRef<ControlDragState | null>(null)
  const controlMarqueeRef = useRef<ControlMarqueeState | null>(null)
  const controlClipboardRef = useRef<{ key: string; points: ControlClipboardItem[]; spanTicks: number } | null>(null)
  const [controlMarquee, setControlMarquee] = useState<ControlMarqueeState | null>(null)
  const [selectedControlIds, setSelectedControlIds] = useState<string[]>([])
  const [, setControlClipboardVersion] = useState(0)
  const [laneKey, setLaneKey] = useState<LaneKey>('velocity')
  const [otherController, setOtherController] = useState(64)
  const ppq = props.project.ppq
  const clip = props.clip
  const notes = clip?.notes || []
  const aiOverlap = props.track.type === 'ai_instrument' && !!clip && hasOverlap(notes, clip.duration_ticks)
  const snapStep = gridStepTicks(props.timeline, ppq, false) ?? Math.max(1, Math.round(ppq / 4))
  const musicalStep = gridStepTicks(props.timeline, ppq, true)
  const framedClipRef = useRef('')

  useEffect(() => {
    if (!clip || framedClipRef.current === clip.id) return
    framedClipRef.current = clip.id
    if (!notes.length) return
    const pitches = notes.map(note => note.pitch)
    const minPitch = Math.min(...pitches)
    const maxPitch = Math.max(...pitches)
    const height = canvasRef.current?.parentElement?.getBoundingClientRect().height || 320
    const rows = Math.max(6, Math.floor((height - VELOCITY_HEIGHT - RULER_HEIGHT) / 12))
    setTopPitch(current => {
      const bottomPitch = current - rows + 1
      if (minPitch >= bottomPitch && maxPitch <= current) return current
      const span = maxPitch - minPitch + 1
      const centeredTop = Math.round((minPitch + maxPitch) / 2 + (rows - 1) / 2)
      const margin = Math.max(2, Math.floor((rows - span) / 2))
      return Math.max(MIN_PITCH + rows - 1, Math.min(MAX_PITCH, span < rows ? maxPitch + margin : centeredTop))
    })
  }, [clip?.id])

  const activeControlKey = laneKey === 'other' ? `cc${otherController}` : laneKey

  useEffect(() => {
    setSelectedControlIds([])
    setControlMarquee(null)
    controlMarqueeRef.current = null
  }, [activeControlKey, clip?.id])

  const absoluteX = (absoluteTicks: number) => KEY_WIDTH + ((absoluteTicks - props.timeline.scrollTicks) / ppq) * props.timeline.pxPerBeat
  const xForLocal = (ticks: number) => clip ? absoluteX(clip.start_ticks + ticks) : 0
  const localTickForX = (x: number) => {
    if (!clip) return 0
    const absolute = props.timeline.scrollTicks + ((x - KEY_WIDTH) / props.timeline.pxPerBeat) * ppq
    return absolute - clip.start_ticks
  }
  const yForPitch = (pitch: number, rowHeight: number) => RULER_HEIGHT + (topPitch - pitch) * rowHeight
  const pitchForY = (y: number, rowHeight: number) => Math.max(MIN_PITCH, Math.min(MAX_PITCH, topPitch - Math.floor((y - RULER_HEIGHT) / rowHeight)))

  function mutateClip(mutator: (clip: MidiClip) => void, transient = false, undoKey?: string) {
    if (!clip) return
    props.updateProject(project => {
      const track = project.tracks.find(item => item.id === props.track.id)
      const mutable = track?.midi_clips?.find(item => item.id === clip.id)
      if (mutable) mutator(mutable)
    }, transient, false, undoKey)
  }

  function visibleNotes() {
    if (!clip) return [] as MidiNote[]
    return notes.filter(note => note.start_ticks < clip.duration_ticks)
  }

  function controlPoints(key = activeControlKey) {
    return (clip?.controller_curves?.[key] || []).slice().sort((a, b) => a.tick - b.tick || a.id.localeCompare(b.id))
  }

  function controlRange(key = activeControlKey) {
    return key === 'pitch_bend' ? { low: -8192, high: 8191, center: true } : { low: 0, high: 127, center: false }
  }

  function yForControlValue(value: number, height: number, key = activeControlKey) {
    const range = controlRange(key)
    const top = height - VELOCITY_HEIGHT + 7
    const bottom = height - 8
    return bottom - ((value - range.low) / (range.high - range.low)) * (bottom - top)
  }

  function controlValueForY(y: number, height: number, key = activeControlKey) {
    const range = controlRange(key)
    const top = height - VELOCITY_HEIGHT + 7
    const bottom = height - 8
    const ratio = Math.max(0, Math.min(1, (bottom - y) / Math.max(1, bottom - top)))
    return Math.round(range.low + ratio * (range.high - range.low))
  }

  function controlValueDeltaForPixels(dy: number, height: number, key = activeControlKey) {
    const range = controlRange(key)
    const top = height - VELOCITY_HEIGHT + 7
    const bottom = height - 8
    return Math.round((dy / Math.max(1, bottom - top)) * (range.high - range.low))
  }

  function mutateControlCurve(key: string, mutator: (points: MidiControlPoint[]) => void, transient = false) {
    mutateClip(mutable => {
      mutable.controller_curves ||= {}
      const points = (mutable.controller_curves[key] || []).map(point => ({ ...point }))
      mutator(points)
      points.sort((a, b) => a.tick - b.tick || a.id.localeCompare(b.id))
      if (points.length) mutable.controller_curves[key] = points
      else delete mutable.controller_curves[key]
    }, transient, transient ? undefined : `midi-controller-${crypto.randomUUID()}`)
  }

  function upsertControlPoint(key: string, tick: number, value: number, transient = true) {
    if (!clip) return
    const clampedTick = Math.max(0, Math.min(clip.duration_ticks, Math.round(tick)))
    mutateControlCurve(key, points => {
      const existing = points.find(point => point.tick === clampedTick)
      if (existing) existing.value = value
      else points.push({ id: `midicc_${crypto.randomUUID().replace(/-/g, '').slice(0, 12)}`, tick: clampedTick, value })
    }, transient)
  }

  function controlIdsInMarquee(marquee: ControlMarqueeState, height: number, key = activeControlKey) {
    if (!clip) return [] as string[]
    const left = Math.min(marquee.startX, marquee.currentX)
    const right = Math.max(marquee.startX, marquee.currentX)
    const top = Math.min(marquee.startY, marquee.currentY)
    const bottom = Math.max(marquee.startY, marquee.currentY)
    return controlPoints(key).filter(point => {
      const px = xForLocal(point.tick)
      const py = yForControlValue(point.value, height, key)
      return px >= left && px <= right && py >= top && py <= bottom
    }).map(point => point.id)
  }

  function displayedControlSelection(height: number) {
    if (!controlMarquee) return selectedControlIds
    const marqueeIds = controlIdsInMarquee(controlMarquee, height)
    return [...new Set([...controlMarquee.baseIds, ...marqueeIds])]
  }

  function copySelectedControlPoints() {
    if (!clip || laneKey === 'velocity') return false
    const selected = controlPoints().filter(point => selectedControlIds.includes(point.id))
    if (!selected.length) return false
    const minimum = Math.min(...selected.map(point => point.tick))
    const maximum = Math.max(...selected.map(point => point.tick))
    controlClipboardRef.current = {
      key: activeControlKey,
      points: selected.map(point => ({ tick: point.tick - minimum, value: point.value })),
      spanTicks: maximum - minimum,
    }
    setControlClipboardVersion(version => version + 1)
    return true
  }

  function controllerPasteProblem() {
    const clipboard = controlClipboardRef.current
    if (!clipboard) return 'copy controller anchors first'
    if (!clip) return 'open a MIDI clip first'
    if (laneKey === 'velocity') return 'switch to a controller lane'
    if (clipboard.key !== activeControlKey) return 'switch to the copied controller lane before pasting'
    const localPlayhead = Math.round(props.playheadTicks - clip.start_ticks)
    if (localPlayhead < 0 || localPlayhead > clip.duration_ticks) return 'move the playhead inside this clip before pasting controller anchors'
    if (localPlayhead + clipboard.spanTicks > clip.duration_ticks) return 'copied controller range does not fit inside this clip at the playhead'
    return null
  }

  function pasteCopiedControlPoints() {
    const problem = controllerPasteProblem()
    const clipboard = controlClipboardRef.current
    if (problem || !clipboard || !clip) return false
    const start = Math.round(props.playheadTicks - clip.start_ticks)
    const end = start + clipboard.spanTicks
    const pasted = clipboard.points.map(point => ({
      id: `midicc_${crypto.randomUUID().replace(/-/g, '').slice(0, 12)}`,
      tick: start + point.tick,
      value: point.value,
    }))
    mutateControlCurve(clipboard.key, points => {
      const kept = points.filter(point => point.tick < start || point.tick > end)
      points.splice(0, points.length, ...kept, ...pasted)
    }, false)
    setSelectedControlIds(pasted.map(point => point.id))
    return true
  }

  function deleteSelectedControlPoints() {
    if (!clip || laneKey === 'velocity' || !selectedControlIds.length) return false
    const ids = new Set(selectedControlIds)
    mutateControlCurve(activeControlKey, points => {
      const kept = points.filter(point => !ids.has(point.id))
      points.splice(0, points.length, ...kept)
    }, false)
    setSelectedControlIds([])
    return true
  }

  function hitControlPoint(x: number, y: number, height: number) {
    if (!clip) return null
    return controlPoints().find(point => {
      const px = xForLocal(point.tick)
      const py = yForControlValue(point.value, height)
      return Math.abs(px - x) <= 7 && Math.abs(py - y) <= 8
    }) || null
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
      ctx.fillStyle = '#0a0e15'
      ctx.fillRect(KEY_WIDTH, noteAreaBottom, width - KEY_WIDTH, height - noteAreaBottom)
      ctx.fillStyle = '#0d1420'
      ctx.fillRect(0, noteAreaBottom, KEY_WIDTH, height - noteAreaBottom)
      ctx.strokeStyle = '#313a52'
      ctx.beginPath(); ctx.moveTo(KEY_WIDTH, noteAreaBottom + .5); ctx.lineTo(width, noteAreaBottom + .5); ctx.stroke()
      for (const note of visibleNotes()) {
        const x1 = xForLocal(note.start_ticks)
        const end = Math.min(note.start_ticks + note.duration_ticks, clip.duration_ticks)
        const x2 = xForLocal(end)
        if (x2 < KEY_WIDTH || x1 > width) continue
        const y = yForPitch(note.pitch, rowHeight)
        const selected = note.id === selectedNoteId
        const pitchRowVisible = y + rowHeight >= RULER_HEIGHT && y <= noteAreaBottom
        if (pitchRowVisible) {
          ctx.fillStyle = selected ? '#ffd166' : '#69b7ff'
          ctx.beginPath(); ctx.roundRect(Math.max(KEY_WIDTH, x1), y + 1.5, Math.max(3, x2 - x1), rowHeight - 3, 2.5); ctx.fill()
          ctx.strokeStyle = selected ? '#fff3c2' : '#b9ddff'
          ctx.stroke()
          ctx.fillStyle = '#07101ed8'
          ctx.fillRect(x2 - 3, y + 2, 3, rowHeight - 4)
        }
        if (laneKey === 'velocity') {
          const vx1 = x1
          const vx2 = x2
          const velocityHeight = (note.velocity / 127) * (VELOCITY_HEIGHT - 13)
          ctx.fillStyle = selected ? '#ffd166' : '#69b7ff99'
          ctx.fillRect(Math.max(KEY_WIDTH, vx1), height - velocityHeight - 5, Math.max(3, vx2 - vx1), velocityHeight)
        }
      }
      if (laneKey !== 'velocity') {
        const key = activeControlKey
        const points = controlPoints(key)
        const laneTop = height - VELOCITY_HEIGHT + 7
        const laneBottom = height - 8
        ctx.strokeStyle = '#38415a'
        ctx.beginPath(); ctx.moveTo(KEY_WIDTH, laneTop); ctx.lineTo(width, laneTop); ctx.moveTo(KEY_WIDTH, laneBottom); ctx.lineTo(width, laneBottom); ctx.stroke()
        const defaultY = yForControlValue(0, height, key)
        ctx.strokeStyle = '#6d7896aa'
        ctx.setLineDash([4, 4])
        ctx.beginPath(); ctx.moveTo(KEY_WIDTH, defaultY); ctx.lineTo(width, defaultY); ctx.stroke()
        ctx.setLineDash([])
        if (points.length) {
          ctx.strokeStyle = '#8be9c9'
          ctx.lineWidth = 1.8
          ctx.beginPath()
          points.forEach((point, index) => {
            const px = xForLocal(point.tick)
            const py = yForControlValue(point.value, height, key)
            if (index === 0) ctx.moveTo(px, py)
            else ctx.lineTo(px, py)
          })
          ctx.stroke()
          ctx.lineWidth = 1
          if (tool !== 'pencil') {
            const selectedIds = new Set(displayedControlSelection(height))
            for (const point of points) {
              const px = xForLocal(point.tick)
              const py = yForControlValue(point.value, height, key)
              if (px < KEY_WIDTH - 5 || px > width + 5) continue
              const selected = selectedIds.has(point.id)
              ctx.fillStyle = selected ? '#ffd166' : '#d8fff2'
              ctx.beginPath(); ctx.arc(px, py, selected ? 4.2 : 3.2, 0, Math.PI * 2); ctx.fill()
              ctx.strokeStyle = selected ? '#fff3c2' : '#134d3d'; ctx.stroke()
            }
          }
        }
      }
      ctx.fillStyle = '#8fa0c5'
      ctx.font = '9px Inter'
      const laneLabel = laneKey === 'velocity' ? 'Velocity' : laneKey === 'pitch_bend' ? 'Pitch Bend' : laneKey === 'cc1' ? 'Modulation' : `CC ${otherController}`
      ctx.fillText(laneLabel, 7, height - VELOCITY_HEIGHT + 13)
      if (controlMarquee) {
        const left = Math.min(controlMarquee.startX, controlMarquee.currentX)
        const right = Math.max(controlMarquee.startX, controlMarquee.currentX)
        const top = Math.min(controlMarquee.startY, controlMarquee.currentY)
        const bottom = Math.max(controlMarquee.startY, controlMarquee.currentY)
        ctx.fillStyle = '#5aa7ff22'
        ctx.fillRect(left, top, right - left, bottom - top)
        ctx.strokeStyle = '#8fc4ff'
        ctx.setLineDash([4, 3])
        ctx.strokeRect(left + .5, top + .5, right - left, bottom - top)
        ctx.setLineDash([])
      }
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
  }, [props.project, props.timeline, props.playheadTicks, clip, notes, selectedNoteId, selectedControlIds, controlMarquee, topPitch, laneKey, otherController, tool])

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
      if (laneKey === 'velocity') {
        const note = hitVelocityNote(pos.x)
        if (!note) return
        setSelectedNoteId(note.id)
        props.beginTransaction()
        dragRef.current = { mode: 'velocity', noteId: note.id, startX: pos.x, startY: pos.y, originalStart: note.start_ticks, originalDuration: note.duration_ticks, originalPitch: note.pitch, originalVelocity: note.velocity }
        return
      }
      const key = activeControlKey
      const tick = Math.max(0, Math.min(clip.duration_ticks, Math.round(localTickForX(pos.x))))
      const value = controlValueForY(pos.y, pos.height, key)
      const hitPoint = hitControlPoint(pos.x, pos.y, pos.height)
      if (tool === 'erase') {
        if (hitPoint) mutateControlCurve(key, points => {
          const index = points.findIndex(point => point.id === hitPoint.id)
          if (index >= 0) points.splice(index, 1)
        }, false)
        return
      }
      if (tool === 'pencil') {
        props.beginTransaction()
        controlDragRef.current = { mode: 'draw', key, lastTick: tick }
        upsertControlPoint(key, tick, value, true)
        return
      }
      if (hitPoint) {
        const dragIds = selectedControlIds.includes(hitPoint.id) ? selectedControlIds : [hitPoint.id]
        if (!selectedControlIds.includes(hitPoint.id)) setSelectedControlIds([hitPoint.id])
        const originalPoints = controlPoints(key)
          .filter(point => dragIds.includes(point.id))
          .map(point => ({ id: point.id, tick: point.tick, value: point.value }))
        props.beginTransaction()
        controlDragRef.current = { mode: 'point', key, pointId: hitPoint.id, startX: pos.x, startY: pos.y, originalPoints }
      } else if (tool === 'select') {
        const additive = event.ctrlKey || event.metaKey
        const marquee = { startX: pos.x, startY: pos.y, currentX: pos.x, currentY: pos.y, additive, baseIds: additive ? selectedControlIds : [] }
        controlMarqueeRef.current = marquee
        setControlMarquee(marquee)
      }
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
    const marquee = controlMarqueeRef.current
    if (marquee) {
      const pos = point(event)
      const next = { ...marquee, currentX: pos.x, currentY: pos.y }
      controlMarqueeRef.current = next
      setControlMarquee(next)
      return
    }
    const controlDrag = controlDragRef.current
    if (controlDrag && clip) {
      const pos = point(event)
      const tick = Math.max(0, Math.min(clip.duration_ticks, Math.round(localTickForX(pos.x))))
      const value = controlValueForY(pos.y, pos.height, controlDrag.key)
      if (controlDrag.mode === 'draw') {
        if (controlDrag.lastTick === undefined || Math.abs(tick - controlDrag.lastTick) >= 6 || tick === 0 || tick === clip.duration_ticks) {
          upsertControlPoint(controlDrag.key, tick, value, true)
          controlDrag.lastTick = tick
        }
      } else if (controlDrag.pointId) {
        const originals = controlDrag.originalPoints || []
        const range = controlRange(controlDrag.key)
        if (originals.length > 1 && controlDrag.startX !== undefined && controlDrag.startY !== undefined) {
          const rawDeltaTicks = Math.round(((pos.x - controlDrag.startX) / props.timeline.pxPerBeat) * ppq)
          const rawDeltaValue = controlValueDeltaForPixels(controlDrag.startY - pos.y, pos.height, controlDrag.key)
          const minimumTick = Math.min(...originals.map(point => point.tick))
          const maximumTick = Math.max(...originals.map(point => point.tick))
          const minimumValue = Math.min(...originals.map(point => point.value))
          const maximumValue = Math.max(...originals.map(point => point.value))
          const deltaTicks = Math.max(-minimumTick, Math.min(clip.duration_ticks - maximumTick, rawDeltaTicks))
          const deltaValue = Math.max(range.low - minimumValue, Math.min(range.high - maximumValue, rawDeltaValue))
          mutateControlCurve(controlDrag.key, points => {
            for (const original of originals) {
              const point = points.find(item => item.id === original.id)
              if (!point) continue
              point.tick = original.tick + deltaTicks
              point.value = original.value + deltaValue
            }
          }, true)
        } else {
          mutateControlCurve(controlDrag.key, points => {
            const point = points.find(item => item.id === controlDrag.pointId)
            if (point) {
              point.tick = tick
              point.value = value
            }
          }, true)
        }
      }
      return
    }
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
    const marquee = controlMarqueeRef.current
    if (marquee) {
      const pos = point(event)
      const finalMarquee = { ...marquee, currentX: pos.x, currentY: pos.y }
      const moved = Math.hypot(finalMarquee.currentX - finalMarquee.startX, finalMarquee.currentY - finalMarquee.startY) > 3
      if (moved) {
        const marqueeIds = controlIdsInMarquee(finalMarquee, pos.height)
        setSelectedControlIds([...new Set([...finalMarquee.baseIds, ...marqueeIds])])
      } else if (!finalMarquee.additive) {
        setSelectedControlIds([])
      }
      controlMarqueeRef.current = null
      setControlMarquee(null)
      canvasRef.current?.releasePointerCapture(event.pointerId)
      return
    }
    if (controlDragRef.current) {
      controlDragRef.current = null
      props.endTransaction()
    }
    if (dragRef.current) {
      dragRef.current = null
      props.endTransaction()
    }
    canvasRef.current?.releasePointerCapture(event.pointerId)
  }

  function onDoubleClick(event: React.MouseEvent) {
    if (!clip || laneKey === 'velocity') return
    const rect = canvasRef.current!.getBoundingClientRect()
    const x = event.clientX - rect.left
    const y = event.clientY - rect.top
    if (x < KEY_WIDTH || y < rect.height - VELOCITY_HEIGHT) return
    const key = activeControlKey
    const hitPoint = hitControlPoint(x, y, rect.height)
    if (hitPoint) {
      mutateControlCurve(key, points => {
        const index = points.findIndex(point => point.id === hitPoint.id)
        if (index >= 0) points.splice(index, 1)
      }, false)
      return
    }
    const tick = Math.max(0, Math.min(clip.duration_ticks, Math.round(localTickForX(x))))
    const value = controlValueForY(y, rect.height, key)
    upsertControlPoint(key, tick, value, false)
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (target?.closest('input,textarea,select,[contenteditable="true"]')) return
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'c' && laneKey !== 'velocity' && selectedControlIds.length) {
        event.preventDefault()
        copySelectedControlPoints()
        return
      }
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'v' && laneKey !== 'velocity' && controlClipboardRef.current) {
        event.preventDefault()
        pasteCopiedControlPoints()
        return
      }
      if ((event.key === 'Delete' || event.key === 'Backspace') && laneKey !== 'velocity' && selectedControlIds.length) {
        event.preventDefault()
        deleteSelectedControlPoints()
        return
      }
      if ((event.key === 'Delete' || event.key === 'Backspace') && selectedNoteId) {
        event.preventDefault()
        mutateClip(mutable => { mutable.notes = mutable.notes.filter(note => note.id !== selectedNoteId) }, false)
        setSelectedNoteId('')
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [selectedNoteId, selectedControlIds, laneKey, activeControlKey, clip?.id, props.playheadTicks])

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
      copy.controller_curves = cloneMidiControllerCurves(copy.controller_curves)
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
      const leftCurves = sliceMidiControllerCurves(source.controller_curves, 0, leftDuration)
      const rightCurves = sliceMidiControllerCurves(source.controller_curves, leftDuration, source.duration_ticks)
      source.notes = visible.flatMap(note => {
        const noteEnd = note.start_ticks + note.duration_ticks
        if (note.start_ticks >= leftDuration) return []
        return [{ ...note, id: `midinote_${crypto.randomUUID().slice(0, 12)}`, duration_ticks: Math.min(noteEnd, leftDuration) - note.start_ticks }]
      })
      source.controller_curves = leftCurves
      source.duration_ticks = leftDuration
      const right = JSON.parse(JSON.stringify(source)) as typeof source
      right.id = `midiclip_${crypto.randomUUID().slice(0, 12)}`
      right.start_ticks = splitTicks
      right.duration_ticks = rightDuration
      right.notes = rightNotes
      right.controller_curves = rightCurves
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
        <select aria-label="MIDI controller lane" value={laneKey} onChange={event => setLaneKey(event.target.value as LaneKey)}>
          <option value="velocity">Velocity</option>
          <option value="pitch_bend">Pitch Bend</option>
          <option value="cc1">Modulation</option>
          <option value="other">Other CC</option>
        </select>
        {laneKey === 'other' && <input aria-label="Other MIDI CC" type="number" min={0} max={127} value={otherController} onChange={event => {
          const value = Math.max(0, Math.min(127, Math.round(Number(event.target.value) || 0)))
          if (value !== 1) setOtherController(value)
        }} />}
        {clip && laneKey !== 'velocity' && <button title="Copy selected controller anchors (Ctrl/⌘+C)" disabled={!selectedControlIds.length} onClick={() => copySelectedControlPoints()}>Copy anchors</button>}
        {clip && laneKey !== 'velocity' && <button title={controllerPasteProblem() || 'Paste copied anchors at the playhead, replacing existing anchors in the pasted span (Ctrl/⌘+V)'} disabled={Boolean(controllerPasteProblem())} onClick={() => pasteCopiedControlPoints()}>Paste anchors</button>}
        {clip && laneKey !== 'velocity' && <button title="Delete selected controller anchors" disabled={!selectedControlIds.length} onClick={() => deleteSelectedControlPoints()}>Delete anchors</button>}
        {!clip && <button className="primary" onClick={() => props.onCreateClip(props.track.id, props.playheadTicks)}>Create clip at playhead</button>}
        {clip && <input aria-label="MIDI clip name" value={clip.name} onChange={event => mutateClip(mutable => { mutable.name = event.target.value }, false)} />}
        {clip && <button onClick={() => mutateClip(mutable => { mutable.disabled = !mutable.disabled }, false)}>{clip.disabled ? 'Enable' : 'Disable'}</button>}
        {clip && <button title="Delete selected note" disabled={!selectedNoteId} onClick={() => { mutateClip(mutable => { mutable.notes = mutable.notes.filter(note => note.id !== selectedNoteId) }, false); setSelectedNoteId('') }}>Delete note</button>}
        {clip && <button title="Split clip at playhead" onClick={splitClipAtPlayhead}>Split</button>}
        {clip && <button title="Duplicate clip immediately after its end" onClick={duplicateClip}>Duplicate</button>}
        {clip && <button title="Delete this clip" onClick={() => props.updateProject(project => { const track = project.tracks.find(item => item.id === props.track.id); if (track) track.midi_clips = (track.midi_clips || []).filter(item => item.id !== clip.id) }, false)}>Delete clip</button>}
        <span className="midi-editor-truth">{props.track.type === 'ai_instrument' ? `${aiOverlap ? 'Overlaps render as independent monophonic voice lanes · ' : ''}MIDI-DDSP open render · no ACE proprietary parity` : 'OpenACE piano approximation · clip-local polyphonic MIDI · no vocal lyrics/phonemes'}</span>
      </div>
      <div className="general-midi-canvas-wrap">
        <canvas ref={canvasRef} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onDoubleClick={onDoubleClick} />
      </div>
    </div>
  )
}
