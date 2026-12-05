import { chordPitchClasses, expandedChordEvents } from './chords'
import { scalePitchClasses } from './scales'
import type { Project } from './types'

export function foldPitchClassesForMode(
  project: Project,
  mode: string,
  scaleRoot: number,
  scaleType: string,
  visibleStartTicks?: number,
  visibleEndTicks?: number,
): Set<number> | null {
  if (mode === 'scale') return new Set(scalePitchClasses(scaleRoot, scaleType))
  if (mode !== 'chord') return null
  const classes = new Set<number>()
  for (const event of expandedChordEvents(project)) {
    const eventEnd = event.startTicks + event.durationTicks
    if (visibleStartTicks !== undefined && visibleEndTicks !== undefined && (event.startTicks >= visibleEndTicks || eventEnd <= visibleStartTicks)) continue
    for (const pc of chordPitchClasses(event.chord)) classes.add(pc)
  }
  return classes.size ? classes : null
}

export function pitchesForFoldClasses(pitchClasses: Set<number>, minPitch: number, maxPitch: number): number[] {
  const pitches: number[] = []
  for (let pitch = maxPitch; pitch >= minPitch; pitch--) {
    if (pitchClasses.has(((pitch % 12) + 12) % 12)) pitches.push(pitch)
  }
  return pitches
}
