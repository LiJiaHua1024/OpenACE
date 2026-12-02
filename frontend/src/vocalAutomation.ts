import type { Track, VocalAutomation } from './types'

export function emptyVocalAutomation(): VocalAutomation {
  return { pitch_cents: [], dynamic: [], air: [], falsetto: [], tension: [], energy: [], volume: [], pan: [] }
}

export const CLIP_VOCAL_CONTROL_LANES = ["pitch_cents", "dynamic", "air", "falsetto", "tension", "energy"] as const

export function vocalAutomationTarget(track: Track, clipId?: string): VocalAutomation {
  const clip = clipId ? (track.vocal_clips || []).find(item => item.id === clipId) : undefined
  if (!clip) return track.automation
  if (!clip.automation) clip.automation = emptyVocalAutomation()
  return clip.automation
}

export function vocalAutomationTargetForLane(track: Track, clipId: string | undefined, lane: keyof VocalAutomation): VocalAutomation {
  if (lane === 'volume' || lane === 'pan') return track.automation
  return vocalAutomationTarget(track, clipId)
}
