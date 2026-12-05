import type { SVGProps } from 'react'

/** Minimal geometric metronome pyramid glyph aligned to Lucide 1.8 stroke weight. */
export function MetronomeIcon({ size = 14, ...rest }: SVGProps<SVGSVGElement> & { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...rest}>
      <path d="M5 14h6l-1.3-10.5a.8.8 0 0 0-.8-.7H7.1a.8.8 0 0 0-.8.7L5 14Z" />
      <path d="M8 11 12.2 3.8" />
      <circle cx="10.8" cy="6.2" r="1" fill="currentColor" stroke="none" />
    </svg>
  )
}

/** Custom geometric vocal pitch-curve glyph for Phase 3 Piano Roll / toolbars. */
export function PitchCurveIcon({ size = 14, ...rest }: SVGProps<SVGSVGElement> & { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true" {...rest}>
      <path d="M2 11.5C4.5 11.5 5.2 4.5 8 4.5c2.8 0 3.3 5 6 5" />
      <circle cx="8" cy="4.5" r="1.2" fill="currentColor" stroke="none" />
    </svg>
  )
}

/** Custom geometric vibrato wave glyph for vocal expression controls. */
export function VibratoIcon({ size = 14, ...rest }: SVGProps<SVGSVGElement> & { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true" {...rest}>
      <path d="M1.5 8c1.1-3 2.2-3 3.25 0s2.15 3 3.25 0 2.15-3 3.25 0 2.15 3 3.25 0" />
    </svg>
  )
}

/** Custom phoneme bracket glyph for vocal syllable/phoneme editing. */
export function PhonemeIcon({ size = 14, ...rest }: SVGProps<SVGSVGElement> & { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...rest}>
      <path d="M5 3H3v10h2M11 3h2v10h-2" />
      <circle cx="8" cy="8" r="1.4" fill="currentColor" stroke="none" />
    </svg>
  )
}
