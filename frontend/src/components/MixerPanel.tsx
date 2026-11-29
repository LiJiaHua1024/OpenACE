import type { Project, Track } from '../types'
import { projectMasterVolume } from '../types'
import LevelMeter from './LevelMeter'

interface Props {
  project: Project
  selectedTrackId?: string
  onSelect(trackId: string): void
  onPatchTrack(trackId: string, patch: Partial<Track>): void
  onMasterVolume(volume: number): void
  onSoloTrack(trackId: string, additive: boolean): void
  getTrackLevel?(trackId: string): number
  getMasterLevel?(): number
  audioInputDevices?: MediaDeviceInfo[]
  audioInputForTrack?(trackId: string): string
  onAudioInputChange?(trackId: string, deviceId: string): void
  inputMonitorActive?(trackId: string): boolean
  inputMonitorError?(trackId: string): string
  onInputMonitorToggle?(trackId: string): void
}

function volumeDb(volume: number): string {
  if (volume <= 0.0001) return '-∞ dB'
  const db = 20 * Math.log10(volume)
  return `${db >= 0 ? '+' : ''}${db.toFixed(1)} dB`
}

export default function MixerPanel(props: Props) {
  return (
    <aside className="mixer-panel" aria-label="Mixer">
      <div className="panel-title-row">
        <div className="panel-title">Mixer</div>
        <span className="mixer-shortcut-hint">M</span>
      </div>
      {props.getMasterLevel && (
        <div className="mixer-master-strip">
          <div className="mixer-strip-title">Master</div>
          <div className="mixer-fader-row">
            <input
              className="mixer-fader"
              aria-label="Master volume"
              title="Master fader — drag vertically; double-click resets to 0 dB"
              type="range"
              min="0"
              max="2"
              step="0.01"
              value={projectMasterVolume(props.project)}
              onChange={event => props.onMasterVolume(Number(event.target.value))}
              onDoubleClick={() => props.onMasterVolume(1)}
            />
            <div className="mixer-db-readout">{volumeDb(projectMasterVolume(props.project))}</div>
          </div>
          <LevelMeter getLevel={props.getMasterLevel} />
        </div>
      )}
      <div className="mixer-strips">
        {props.project.tracks.map(track => (
          <div
            key={track.id}
            className={`mixer-strip ${track.id === props.selectedTrackId ? 'selected' : ''}`}
            onClick={() => props.onSelect(track.id)}
          >
            <div className="mixer-strip-head">
              <span className="mixer-track-color" style={{ background: track.color }} />
              {track.id === props.selectedTrackId && <span className="record-arm-dot" title="Selected track is armed for recording" />}
              <span className="mixer-strip-name" title={track.name}>{track.name}</span>
            </div>
            <div className="mixer-fader-row" onClick={event => event.stopPropagation()}>
              <input
                className="mixer-fader"
                aria-label={`${track.name} volume`}
                title="Track fader — drag vertically; double-click resets to 0 dB"
                type="range"
                min="0"
                max="2"
                step="0.01"
                value={track.volume}
                onChange={event => props.onPatchTrack(track.id, { volume: Number(event.target.value) })}
                onDoubleClick={() => props.onPatchTrack(track.id, { volume: 1 })}
              />
              <div className="mixer-db-readout">{volumeDb(track.volume)}</div>
            </div>
            <div className="mixer-pan-row" onClick={event => event.stopPropagation()}>
              <span>L</span>
              <input
                aria-label={`${track.name} pan`}
                title="Pan — double-click resets to center"
                type="range"
                min="-1"
                max="1"
                step="0.01"
                value={track.pan}
                onChange={event => props.onPatchTrack(track.id, { pan: Number(event.target.value) })}
                onDoubleClick={() => props.onPatchTrack(track.id, { pan: 0 })}
              />
              <span>R</span>
            </div>
            {track.type !== 'vocal' && props.onAudioInputChange && (
              <label className="mixer-input-row" onClick={event => event.stopPropagation()}>
                <span>Input</span>
                <select
                  aria-label={`${track.name} audio input`}
                  value={props.audioInputForTrack?.(track.id) || ''}
                  onChange={event => props.onAudioInputChange!(track.id, event.target.value)}
                >
                  <option value="">System default</option>
                  {(props.audioInputDevices || []).map((device, index) => <option key={device.deviceId} value={device.deviceId}>{device.label || `Microphone ${index + 1}`}</option>)}
                  {props.audioInputForTrack?.(track.id) && !(props.audioInputDevices || []).some(device => device.deviceId === props.audioInputForTrack?.(track.id)) && (
                    <option value={props.audioInputForTrack(track.id)}>Unavailable input</option>
                  )}
                </select>
              </label>
            )}
            <div className="mixer-buttons" onClick={event => event.stopPropagation()}>
              <button className={track.mute ? 'toggle active' : 'toggle'} title="Mute" onClick={() => props.onPatchTrack(track.id, { mute: !track.mute })}>M</button>
              <button className={track.solo ? 'toggle active solo' : 'toggle solo'} title="Solo — Ctrl/⌘ click for additive multi-solo" onClick={event => props.onSoloTrack(track.id, event.ctrlKey || event.metaKey)}>S</button>
              {track.type !== 'vocal' && props.onInputMonitorToggle && (
                <button
                  className={props.inputMonitorActive?.(track.id) ? 'toggle active monitor' : 'toggle monitor'}
                  title="Input monitoring — off by default; enable only with headphones to avoid feedback"
                  onClick={() => props.onInputMonitorToggle!(track.id)}
                >In</button>
              )}
            </div>
            {props.inputMonitorError?.(track.id) && <div className="mixer-monitor-error">{props.inputMonitorError(track.id)}</div>}
            {props.getTrackLevel && <LevelMeter compact getLevel={() => props.getTrackLevel!(track.id)} />}
          </div>
        ))}
      </div>
    </aside>
  )
}
