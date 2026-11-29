import { useEffect, useRef, useState } from 'react'
import { barTicks as musicalBarTicks, bpmAt, isBeatStart, isMeasureStart, normalizedTempoMap } from '../tempo'
import { zoomTimelineAt } from '../timelineZoom'
import type { Project, TimelineState } from '../types'
import { gridStepTicks, snapTicksToStep } from '../types'

const HEIGHT = 54
const LABEL_WIDTH = 64
const MIN_BPM = 30
const MAX_BPM = 300

interface Props {
  project: Project
  timeline: TimelineState
  playheadTicks: number
  onTimelineChange(timeline: TimelineState): void
  beginTransaction(): void
  endTransaction(): void
  updateProject(mutator: (project: Project) => void, transient?: boolean): void
}

interface DragState {
  originalTick: number
  originalBpm: number
  originalCurve: 'step' | 'linear'
  startX: number
  startY: number
  anchor: boolean
}

function clampBpm(value: number) {
  return Math.max(MIN_BPM, Math.min(MAX_BPM, Math.round(value * 10) / 10))
}

function sortedPositivePoints(project: Project) {
  return (project.tempo_map || [])
    .filter(point => point.ticks > 0 && point.bpm > 0)
    .map(point => ({ ticks: Math.round(point.ticks), bpm: point.bpm, curve: point.curve || 'step' as const }))
    .sort((a, b) => a.ticks - b.ticks)
}

function writePositivePoints(project: Project, points: { ticks: number; bpm: number; curve?: 'step' | 'linear' }[]) {
  const deduped = new Map<number, { ticks: number; bpm: number; curve: 'step' | 'linear' }>()
  for (const point of points) {
    if (point.ticks > 0 && point.bpm > 0) deduped.set(Math.round(point.ticks), { ticks: Math.round(point.ticks), bpm: clampBpm(point.bpm), curve: point.curve || 'step' })
  }
  project.tempo_map = Array.from(deduped.values()).sort((a, b) => a.ticks - b.ticks)
}

export default function TempoLane(props: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const dragRef = useRef<DragState | null>(null)
  const clipboardRef = useRef<{ deltaTicks: number; bpm: number; curve: 'step' | 'linear' }[]>([])
  const [clipboardVersion, setClipboardVersion] = useState(0)
  const [selectedTicks, setSelectedTicks] = useState<number[]>([])
  const selectionAnchorRef = useRef<number | null>(null)
  const ppq = props.project.ppq
  const scrollTicks = props.timeline.scrollTicks
  const pxPerBeat = props.timeline.pxPerBeat
  const xForTick = (ticks: number) => LABEL_WIDTH + ((ticks - scrollTicks) / ppq) * pxPerBeat
  const tickForX = (x: number) => Math.max(0, scrollTicks + ((x - LABEL_WIDTH) / pxPerBeat) * ppq)
  const grid = gridStepTicks(props.timeline, ppq, false) ?? Math.max(1, Math.round(ppq / 4))
  const musicalSnapStep = gridStepTicks(props.timeline, ppq, true)
  const minimumPointStep = musicalSnapStep ?? 1
  const snap = (value: number) => snapTicksToStep(value, musicalSnapStep)

  const points = normalizedTempoMap(props.project)
  const bpms = points.map(point => point.bpm)
  let minimum = Math.min(...bpms)
  let maximum = Math.max(...bpms)
  if (maximum - minimum < 20) {
    const center = (maximum + minimum) / 2
    minimum = center - 10
    maximum = center + 10
  } else {
    const padding = (maximum - minimum) * 0.18
    minimum -= padding
    maximum += padding
  }
  minimum = Math.max(20, minimum)
  maximum = Math.min(320, maximum)
  const yForBpm = (bpm: number) => 8 + (maximum - bpm) / Math.max(1, maximum - minimum) * (HEIGHT - 18)
  const bpmForY = (y: number) => clampBpm(maximum - ((y - 8) / (HEIGHT - 18)) * Math.max(1, maximum - minimum))

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const parent = canvas.parentElement!
    const draw = () => {
      const rect = parent.getBoundingClientRect()
      const dpr = window.devicePixelRatio || 1
      canvas.width = Math.max(1, Math.floor(rect.width * dpr))
      canvas.height = Math.max(1, Math.floor(HEIGHT * dpr))
      canvas.style.width = `${rect.width}px`
      canvas.style.height = `${HEIGHT}px`
      const ctx = canvas.getContext('2d')
      if (!ctx) return
      ctx.save(); ctx.scale(dpr, dpr)
      const width = rect.width
      ctx.fillStyle = '#0e111a'; ctx.fillRect(0, 0, width, HEIGHT)
      const visibleEnd = scrollTicks + ((width - LABEL_WIDTH) / pxPerBeat) * ppq + ppq
      const barTicks = musicalBarTicks(props.project, scrollTicks)
      for (let t = Math.floor(scrollTicks / grid) * grid; t < visibleEnd; t += grid) {
        const x = xForTick(t)
        ctx.strokeStyle = isMeasureStart(props.project, t) ? '#3c4563' : isBeatStart(props.project, t) ? '#283046' : '#202638'
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, HEIGHT); ctx.stroke()
      }
      ctx.strokeStyle = '#4b5575'
      ctx.beginPath(); ctx.moveTo(0, HEIGHT - .5); ctx.lineTo(width, HEIGHT - .5); ctx.stroke()

      const start = Math.max(0, scrollTicks - ppq)
      const end = visibleEnd
      ctx.strokeStyle = '#ffbe55'
      ctx.lineWidth = 1.8
      ctx.beginPath()
      const boundaries = [start, ...points.map(point => point.ticks).filter(tick => tick > start && tick < end), end]
      for (let index = 0; index < boundaries.length - 1; index++) {
        const segmentStart = boundaries[index]
        const segmentEnd = boundaries[index + 1]
        const steps = Math.max(2, Math.ceil((segmentEnd - segmentStart) / Math.max(1, ppq / 8)))
        for (let step = 0; step <= steps; step++) {
          const tick = segmentStart + (segmentEnd - segmentStart) * step / steps
          const x = xForTick(tick)
          const y = yForBpm(bpmAt(props.project, Math.min(tick, segmentEnd - 0.001)))
          if (index === 0 && step === 0) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        }
      }
      ctx.stroke()
      ctx.lineWidth = 1

      for (const point of points) {
        const x = xForTick(point.ticks)
        if (x < LABEL_WIDTH - 8 || x > width + 8) continue
        const y = yForBpm(point.bpm)
        const selected = selectedTicks.includes(point.ticks)
        ctx.fillStyle = point.ticks === 0 ? '#71dcff' : '#ffbe55'
        ctx.strokeStyle = selected ? '#ffffff' : '#161a26'
        ctx.beginPath(); ctx.arc(x, y, selected ? 5.5 : 4.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke()
        ctx.fillStyle = selected ? '#ffffff' : '#ffd58a'
        ctx.font = '9px Inter'
        ctx.fillText(`${point.bpm.toFixed(1)}`, x + 7, y + 3)
      }

      const playheadX = xForTick(props.playheadTicks)
      if (playheadX >= LABEL_WIDTH && playheadX < width) {
        ctx.strokeStyle = '#ff4f78'
        ctx.lineWidth = 1.4
        ctx.beginPath(); ctx.moveTo(playheadX, 0); ctx.lineTo(playheadX, HEIGHT); ctx.stroke()
        ctx.lineWidth = 1
      }

      ctx.fillStyle = '#151927'; ctx.fillRect(0, 0, LABEL_WIDTH, HEIGHT)
      ctx.strokeStyle = '#333b54'; ctx.beginPath(); ctx.moveTo(LABEL_WIDTH - .5, 0); ctx.lineTo(LABEL_WIDTH - .5, HEIGHT); ctx.stroke()
      ctx.fillStyle = '#aeb7d4'; ctx.font = '10px Inter'; ctx.fillText('TEMPO', 9, 18)
      ctx.fillStyle = '#6f7b9d'; ctx.font = '8px Inter'; ctx.fillText(`${props.project.bpm.toFixed(1)} BPM`, 8, 34)
      ctx.restore()
    }
    draw()
    const observer = new ResizeObserver(draw)
    observer.observe(parent)
    return () => observer.disconnect()
  }, [props.project, props.playheadTicks, scrollTicks, pxPerBeat, selectedTicks, ppq, grid, points, minimum, maximum])

  function pointer(event: React.PointerEvent) {
    const rect = canvasRef.current!.getBoundingClientRect()
    return { x: event.clientX - rect.left, y: event.clientY - rect.top }
  }

  function pointHit(x: number, y: number) {
    let best: { ticks: number; bpm: number; curve: 'step' | 'linear'; distance: number } | null = null
    for (const point of normalizedTempoMap(props.project)) {
      const distance = Math.hypot(xForTick(point.ticks) - x, yForBpm(point.bpm) - y)
      if (distance <= 9 && (!best || distance < best.distance)) best = { ticks: point.ticks, bpm: point.bpm, curve: point.curve || 'step', distance }
    }
    return best
  }

  function upsertPoint(project: Project, originalTick: number | null, ticks: number, bpm: number, curve?: 'step' | 'linear') {
    const prior = sortedPositivePoints(project).find(point => point.ticks === (originalTick ?? ticks))
    const next = sortedPositivePoints(project).filter(point => point.ticks !== originalTick && point.ticks !== ticks)
    next.push({ ticks, bpm: clampBpm(bpm), curve: curve || prior?.curve || 'step' })
    writePositivePoints(project, next)
  }

  function onPointerDown(event: React.PointerEvent) {
    const pos = pointer(event)
    if (pos.x < LABEL_WIDTH) return
    const hit = pointHit(pos.x, pos.y)
    if (event.button === 2) {
      if (hit && hit.ticks > 0) {
        const targets = selectedTicks.includes(hit.ticks)
          ? selectedTicks.filter(tick => tick > 0)
          : [hit.ticks]
        props.updateProject(project => {
          writePositivePoints(project, sortedPositivePoints(project).filter(point => !targets.includes(point.ticks)))
        }, false)
        setSelectedTicks([])
        selectionAnchorRef.current = null
      }
      return
    }
    if (event.button !== 0) return

    if (hit && hit.ticks > 0 && (event.ctrlKey || event.metaKey)) {
      setSelectedTicks(current => {
        const without = current.filter(tick => tick !== hit.ticks)
        return current.includes(hit.ticks) ? without : [...without, hit.ticks]
      })
      selectionAnchorRef.current = hit.ticks
      return
    }
    if (hit && hit.ticks > 0 && event.shiftKey) {
      const anchor = selectionAnchorRef.current ?? selectedTicks[selectedTicks.length - 1] ?? hit.ticks
      const low = Math.min(anchor, hit.ticks)
      const high = Math.max(anchor, hit.ticks)
      const range = sortedPositivePoints(props.project)
        .map(point => point.ticks)
        .filter(tick => tick >= low && tick <= high)
      setSelectedTicks([...range.filter(tick => tick !== hit.ticks), hit.ticks])
      return
    }

    props.beginTransaction()
    if (hit) {
      dragRef.current = { originalTick: hit.ticks, originalBpm: hit.bpm, originalCurve: hit.curve, startX: pos.x, startY: pos.y, anchor: hit.ticks === 0 }
      setSelectedTicks([hit.ticks])
      selectionAnchorRef.current = hit.ticks
    } else {
      const ticks = Math.max(minimumPointStep, snap(tickForX(pos.x)))
      const bpm = clampBpm(bpmForY(pos.y))
      props.updateProject(project => upsertPoint(project, null, ticks, bpm), true)
      dragRef.current = { originalTick: ticks, originalBpm: bpm, originalCurve: 'step', startX: pos.x, startY: pos.y, anchor: false }
      setSelectedTicks([ticks])
      selectionAnchorRef.current = ticks
    }
    canvasRef.current?.setPointerCapture(event.pointerId)
  }

  function onPointerMove(event: React.PointerEvent) {
    const pos = pointer(event)
    const drag = dragRef.current
    if (!drag) {
      if (canvasRef.current) canvasRef.current.style.cursor = pointHit(pos.x, pos.y) ? 'grab' : pos.x >= LABEL_WIDTH ? 'copy' : 'default'
      return
    }
    if (canvasRef.current) canvasRef.current.style.cursor = 'grabbing'
    const deltaTicks = ((pos.x - drag.startX) / pxPerBeat) * ppq
    const deltaBpm = -(pos.y - drag.startY) * 0.45
    const nextBpm = clampBpm(drag.originalBpm + deltaBpm)
    props.updateProject(project => {
      if (drag.anchor) {
        project.bpm = nextBpm
        writePositivePoints(project, sortedPositivePoints(project))
      } else {
        const ticks = Math.max(minimumPointStep, snap(drag.originalTick + deltaTicks))
        upsertPoint(project, drag.originalTick, ticks, nextBpm, drag.originalCurve)
        setSelectedTicks([ticks])
        selectionAnchorRef.current = ticks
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

  const selectedTick = selectedTicks.length ? selectedTicks[selectedTicks.length - 1] : null
  const positiveSelectedPoints = sortedPositivePoints(props.project).filter(point => selectedTicks.includes(point.ticks))
  const selectedPoint = selectedTick === 0
    ? { ticks: 0, bpm: props.project.bpm }
    : sortedPositivePoints(props.project).find(point => point.ticks === selectedTick) || null

  function copySelectedPoints() {
    if (!positiveSelectedPoints.length) return
    const baseTick = positiveSelectedPoints[0].ticks
    clipboardRef.current = positiveSelectedPoints.map(point => ({
      deltaTicks: point.ticks - baseTick,
      bpm: point.bpm,
      curve: (point as any).curve || 'step',
    }))
    setClipboardVersion(version => version + 1)
  }

  function pasteCopiedPoints() {
    const clipboard = clipboardRef.current
    if (!clipboard.length) return
    const baseTargetTick = Math.max(minimumPointStep, snap(props.playheadTicks))
    const pasted = clipboard.map(item => ({
      ticks: Math.max(minimumPointStep, baseTargetTick + item.deltaTicks),
      bpm: clampBpm(item.bpm),
      curve: item.curve,
    }))
    const pastedTicks = pasted.map(point => point.ticks)
    props.updateProject(project => {
      const next = sortedPositivePoints(project).filter(point => !pastedTicks.includes(point.ticks))
      next.push(...pasted)
      writePositivePoints(project, next)
    }, false)
    setSelectedTicks(pastedTicks)
    selectionAnchorRef.current = pastedTicks[pastedTicks.length - 1] ?? null
  }

  function editSelectedCurve(curve: 'step' | 'linear') {
    if (!selectedPoint || selectedPoint.ticks === 0) return
    props.updateProject(project => {
      upsertPoint(project, selectedPoint.ticks, selectedPoint.ticks, selectedPoint.bpm, curve)
    }, false)
  }

  function editSelected(ticks: number, bpm: number) {
    if (!selectedPoint) return
    const originalTick = selectedPoint.ticks
    const nextTick = Math.max(minimumPointStep, snap(ticks))
    props.updateProject(project => {
      if (selectedPoint.ticks === 0) {
        project.bpm = clampBpm(bpm)
      } else {
        upsertPoint(project, selectedPoint.ticks, nextTick, clampBpm(bpm))
      }
    }, false)
    if (originalTick !== 0) {
      setSelectedTicks(current => current.map(tick => tick === originalTick ? nextTick : tick))
      selectionAnchorRef.current = nextTick
    }
  }

  function deleteSelectedPoints() {
    if (!positiveSelectedPoints.length) return
    const targets = positiveSelectedPoints.map(point => point.ticks)
    props.updateProject(project => {
      writePositivePoints(project, sortedPositivePoints(project).filter(point => !targets.includes(point.ticks)))
    }, false)
    setSelectedTicks([])
    selectionAnchorRef.current = null
  }

  function onWheel(event: React.WheelEvent) {
    if (event.ctrlKey || event.metaKey) {
      const rect = event.currentTarget.getBoundingClientRect()
      props.onTimelineChange(zoomTimelineAt(props.timeline, event.clientX - rect.left, LABEL_WIDTH, event.deltaY > 0 ? .9 : 1.1, props.project.ppq))
    } else {
      props.onTimelineChange({ ...props.timeline, scrollTicks: Math.max(0, scrollTicks + event.deltaY * 2 + event.deltaX * 2) })
    }
  }

  const laneWidth = canvasRef.current?.parentElement?.clientWidth || 800
  const editorOnLeft = selectedPoint ? xForTick(selectedPoint.ticks) > laneWidth / 2 : false

  return (
    <div className="tempo-lane" onContextMenu={event => event.preventDefault()}>
      <canvas ref={canvasRef} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onWheel={onWheel} />
      {selectedPoint && (
        <div className={`tempo-editor ${editorOnLeft ? 'left' : ''}`}>
          <label>Tick
            <input
              type="number"
              min={selectedPoint.ticks === 0 ? 0 : minimumPointStep}
              step={minimumPointStep}
              value={selectedPoint.ticks}
              disabled={selectedPoint.ticks === 0}
              onChange={event => editSelected(Number(event.target.value) || selectedPoint.ticks, selectedPoint.bpm)}
            />
          </label>
          <label>BPM
            <input
              type="number"
              min={MIN_BPM}
              max={MAX_BPM}
              step="0.1"
              value={selectedPoint.bpm}
              onChange={event => editSelected(selectedPoint.ticks, Number(event.target.value) || selectedPoint.bpm)}
            />
          </label>
          {selectedPoint.ticks > 0 && (
            <label>Curve
              <select value={(selectedPoint as any).curve || 'step'} onChange={event => editSelectedCurve(event.target.value as 'step' | 'linear')}>
                <option value="step">step</option>
                <option value="linear">linear ramp</option>
              </select>
            </label>
          )}
          {positiveSelectedPoints.length > 1 && <div className="tempo-selection-count">{positiveSelectedPoints.length} selected</div>}
          {positiveSelectedPoints.length > 0 && <button onClick={copySelectedPoints}>Copy{positiveSelectedPoints.length > 1 ? ` ${positiveSelectedPoints.length}` : ''}</button>}
          {positiveSelectedPoints.length > 0 && <button disabled={!clipboardRef.current.length} onClick={pasteCopiedPoints}>Paste at playhead</button>}
          {positiveSelectedPoints.length > 0 && <button onClick={deleteSelectedPoints}>Delete{positiveSelectedPoints.length > 1 ? ` ${positiveSelectedPoints.length}` : ''}</button>}
        </div>
      )}
    </div>
  )
}
