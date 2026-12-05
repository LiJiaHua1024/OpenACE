import { memo } from 'react'
import {
  AudioWaveform,
  Film,
  Layers,
  Library,
  Mic,
  Music2,
  Piano,
  SlidersVertical,
  Sparkles,
  Wand2,
} from 'lucide-react'

export type StudioDrawerTab = 'voice' | 'lyrics' | 'ai' | 'library' | 'jobs' | 'export'

interface Props {
  studioDrawerTab: StudioDrawerTab | null
  clipEditorOpen: boolean
  mixerOpen: boolean
  videoTrackVisible: boolean
  onAddTrack(type: 'vocal' | 'accompaniment' | 'audio' | 'midi' | 'ai_instrument'): void
  onToggleStudioTab(tab: StudioDrawerTab): void
  onToggleClipEditor(): void
  onToggleMixer(): void
  onToggleVideo(): void
}

/**
 * Clean-room floating glass capsule dock anchored at the bottom of the arrangement workspace.
 */
function StudioDock(props: Props) {
  return (
    <div className="oa-studio-dock-layer" aria-label="Studio floating dock">
      <div className="oa-studio-dock-capsule oa-studio-dock-center">
        <button
          type="button"
          className="oa-dock-icon-btn"
          title="Add Vocal track"
          aria-label="Add Vocal track"
          onClick={() => props.onAddTrack('vocal')}
        >
          <Mic size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="oa-dock-icon-btn"
          title="Add MIDI track"
          aria-label="Add MIDI track"
          onClick={() => props.onAddTrack('midi')}
        >
          <Music2 size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="oa-dock-icon-btn"
          title="Add Audio/BGM track"
          aria-label="Add Audio track"
          onClick={() => props.onAddTrack('accompaniment')}
        >
          <AudioWaveform size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className={`oa-dock-icon-btn ${props.studioDrawerTab === 'ai' ? 'active' : ''}`}
          title="AI Tools (Vocal2BGM, Repaint, Sound, Speech)"
          aria-label="AI Tools"
          onClick={() => props.onToggleStudioTab('ai')}
        >
          <Sparkles size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className={`oa-dock-icon-btn ${props.studioDrawerTab === 'library' ? 'active' : ''}`}
          title="Sample & Media Library"
          aria-label="Sample & Media Library"
          onClick={() => props.onToggleStudioTab('library')}
        >
          <Library size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>

        <span className="oa-dock-sep" aria-hidden="true" />

        <button
          type="button"
          className={`oa-dock-icon-btn ${props.studioDrawerTab === 'voice' ? 'active' : ''}`}
          title="Voice & Vocal Render"
          aria-label="Voice & Render"
          onClick={() => props.onToggleStudioTab('voice')}
        >
          <Wand2 size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className={`oa-dock-icon-btn ${props.clipEditorOpen ? 'active' : ''}`}
          title="Clip Editor (Shift+Tab)"
          aria-label="Toggle Clip Editor"
          onClick={props.onToggleClipEditor}
        >
          <Piano size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>
      </div>

      <div className="oa-studio-dock-capsule oa-studio-dock-right">
        <button
          type="button"
          className={`oa-dock-icon-btn ${props.mixerOpen ? 'active' : ''}`}
          title="Mixer (M)"
          aria-label="Dock Mixer"
          onClick={props.onToggleMixer}
        >
          <SlidersVertical size={15} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <button
          type="button"
          className={`oa-dock-icon-btn ${props.videoTrackVisible ? 'active' : ''}`}
          title="Video Track"
          aria-label="Dock Video Track"
          onClick={props.onToggleVideo}
        >
          <Film size={15} strokeWidth={1.75} aria-hidden="true" />
        </button>
        <span className="oa-dock-sep" aria-hidden="true" />
        <button
          type="button"
          className={`oa-dock-pill ${props.studioDrawerTab !== null ? 'active' : ''}`}
          title="Open/close Studio Inspector drawer"
          aria-label="Toggle Studio Drawer"
          onClick={() => props.onToggleStudioTab(props.studioDrawerTab || 'voice')}
        >
          <Layers size={14} strokeWidth={1.8} aria-hidden="true" />
          <span>Studio</span>
        </button>
      </div>
    </div>
  )
}

export default memo(StudioDock)
