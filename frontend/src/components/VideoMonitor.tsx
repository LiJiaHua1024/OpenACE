import { useEffect, useRef, useState } from 'react'
import type { Project } from '../types'
import { ticksToSeconds } from '../tempo'
import { renderFileUrl } from '../api'
import { videoClipTiming } from '../video'

interface Props {
  project: Project
  playing: boolean
  playheadTicks: number
  onClose(): void
}

export default function VideoMonitor(props: Props) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const [blocked, setBlocked] = useState(false)
  const clip = props.project.video_track?.clip
  const src = clip ? renderFileUrl(clip.path) : null

  useEffect(() => {
    const video = videoRef.current
    if (!video || !clip || !src) return
    let raf = 0
    const sync = () => {
      const timing = videoClipTiming(props.project)
      if (timing) {
        const timelineSeconds = ticksToSeconds(props.project, props.playheadTicks)
        const local = timelineSeconds - timing.startSeconds
        const sourceDuration = clip.duration_seconds || timing.durationSeconds
        const inside = local >= 0 && local < Math.min(timing.durationSeconds, sourceDuration)
        video.volume = 0
        video.muted = true
        if (inside) {
          if (Math.abs(video.currentTime - local) > 0.12) {
            try { video.currentTime = Math.max(0, Math.min(local, clip.duration_seconds || local)) } catch {}
          }
          if (props.playing && video.paused) {
            video.play().then(() => setBlocked(false)).catch(() => setBlocked(true))
          } else if (!props.playing && !video.paused) {
            video.pause()
          }
        } else if (!video.paused) video.pause()
      }
      raf = requestAnimationFrame(sync)
    }
    raf = requestAnimationFrame(sync)
    return () => cancelAnimationFrame(raf)
  }, [props.project, props.playing, props.playheadTicks, clip?.id, src])

  if (!clip) return null
  return (
    <div className="video-monitor-shell">
      <div className="video-monitor">
        <div className="video-monitor-title">
          <strong>{clip.label || 'Video monitor'}</strong>
          <span>{clip.width}×{clip.height} · {clip.audio_detached ? 'embedded audio detached' : clip.has_audio ? 'embedded audio' : 'no embedded audio'}</span>
          <button aria-label="Close video monitor" onClick={props.onClose}>×</button>
        </div>
        {src ? <video ref={videoRef} src={src} playsInline preload="auto" controls={false} /> : <div className="inline-error">Video media is outside the served uploads store</div>}
        {blocked && <button className="video-audio-unblock" onClick={() => videoRef.current?.play().then(() => setBlocked(false)).catch(() => setBlocked(true))}>Enable video playback</button>}
        <div className="video-monitor-hint">Timeline-synchronized visual preview. {clip.audio_detached ? 'Embedded audio is detached; the separated clip owns playback.' : 'Embedded audio is mixed through the transport engine.'} Reattach/export-inclusion semantics undocumented in ACE are not faked.</div>
      </div>
    </div>
  )
}
