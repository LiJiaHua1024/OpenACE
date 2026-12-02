import { useEffect, useRef, useState } from 'react'
import { SCALE_ROOT_NAMES } from '../scales'

interface Props {
  enabled: boolean
  mode: string
  root: number
  scaleType: string
  onToggleEnabled(): void
  onModeChange(value: string): void
  onRootChange(value: number): void
  onScaleTypeChange(value: string): void
  foldEnabled?: boolean
  foldDisabled?: boolean
  foldDisabledTitle?: string
  onToggleFold?(): void
}

export default function ScaleKeyControls(props: Props) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open) return
    const close = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    window.addEventListener('pointerdown', close)
    return () => window.removeEventListener('pointerdown', close)
  }, [open])

  const label = props.mode === 'chord' ? 'Chord' : `${SCALE_ROOT_NAMES[props.root] || 'C'} ${props.scaleType === 'minor' ? 'Minor' : 'Major'}`
  return (
    <div className="scale-key-controls" ref={rootRef}>
      <button type="button" aria-label="Scale background" className={props.enabled ? 'scale-key-toggle active' : 'scale-key-toggle'} title="Toggle scale/chord background highlighting" onClick={props.onToggleEnabled}>{label}</button>
      <button type="button" aria-label="Scale background settings" className={open ? 'scale-settings-toggle active' : 'scale-settings-toggle'} title="Open scale/chord background settings" onClick={() => setOpen(current => !current)}>{open ? '▾' : '▸'}</button>
      {open && (
        <div className="scale-settings-popover">
          <label>View
            <select aria-label="Scale mode" value={props.mode} onChange={event => props.onModeChange(event.target.value)}>
              <option value="scale">Scale</option>
              <option value="chord">Chord</option>
            </select>
          </label>
          {props.mode === 'scale' && (
            <>
              <label>Key
                <select aria-label="Scale root" value={props.root} onChange={event => props.onRootChange(Number(event.target.value))}>
                  {SCALE_ROOT_NAMES.map((name, index) => <option key={name} value={index}>{name}</option>)}
                </select>
              </label>
              <label>Scale
                <select aria-label="Scale type" value={props.scaleType} onChange={event => props.onScaleTypeChange(event.target.value)}>
                  <option value="major">Major</option>
                  <option value="minor">Natural minor</option>
                </select>
              </label>
            </>
          )}
          {props.onToggleFold && (
            <label className="scale-fold-row" title={props.foldDisabled ? props.foldDisabledTitle || 'Folding is unavailable' : 'Compress visible rows to the active scale/chord pitch classes'}>Fold
              <input aria-label="Fold scale rows" type="checkbox" checked={!!props.foldEnabled} disabled={!!props.foldDisabled} onChange={props.onToggleFold} />
            </label>
          )}
        </div>
      )}
    </div>
  )
}
