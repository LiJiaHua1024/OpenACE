export const SCALE_INTERVALS: Record<string, number[]> = {
  major: [0, 2, 4, 5, 7, 9, 11],
  minor: [0, 2, 3, 5, 7, 8, 10],
}

export const SCALE_ROOT_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

export function scalePitchClasses(root: number, scaleType: string): number[] {
  const intervals = SCALE_INTERVALS[scaleType] || SCALE_INTERVALS.major
  return Array.from(new Set(intervals.map(interval => (root + interval) % 12))).sort((a, b) => a - b)
}
