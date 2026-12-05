import type { Project, VideoTrackState } from './types'
import { tickDurationSeconds, ticksToSeconds } from './tempo'

export function videoTrack(project: Project): VideoTrackState {
  if (!project.video_track) project.video_track = { visible: false, mute: false, solo: false, volume: 0.8, clip: null }
  return project.video_track
}

export function anySoloActive(project: Project): boolean {
  return project.tracks.some(track => track.solo) || Boolean(project.video_track?.solo)
}

export function videoAudioAudible(project: Project): boolean {
  const state = project.video_track
  if (!state?.clip || state.mute || state.clip.audio_detached) return false
  return !anySoloActive(project) || Boolean(state.solo)
}

export function videoClipTiming(project: Project) {
  const clip = project.video_track?.clip
  if (!clip) return null
  const startSeconds = ticksToSeconds(project, clip.start_ticks)
  const durationSeconds = tickDurationSeconds(project, clip.start_ticks, clip.duration_ticks)
  const fadeInSeconds = tickDurationSeconds(project, clip.start_ticks, clip.fade_in_ticks || 0)
  const fadeOutStartTicks = clip.start_ticks + clip.duration_ticks - (clip.fade_out_ticks || 0)
  const fadeOutSeconds = tickDurationSeconds(project, fadeOutStartTicks, clip.fade_out_ticks || 0)
  return { clip, startSeconds, durationSeconds, fadeInSeconds, fadeOutSeconds }
}

export function videoGainAt(project: Project, timelineSeconds: number): number {
  const timing = videoClipTiming(project)
  const state = project.video_track
  if (!timing || !state) return 0
  const local = timelineSeconds - timing.startSeconds
  if (local < 0 || local >= timing.durationSeconds) return 0
  let envelope = 1
  if (timing.fadeInSeconds > 0 && local < timing.fadeInSeconds) envelope *= Math.max(0, local / timing.fadeInSeconds)
  const beforeEnd = timing.durationSeconds - local
  if (timing.fadeOutSeconds > 0 && beforeEnd < timing.fadeOutSeconds) envelope *= Math.max(0, beforeEnd / timing.fadeOutSeconds)
  return envelope * state.volume * Math.pow(10, (timing.clip.gain_db || 0) / 20)
}
