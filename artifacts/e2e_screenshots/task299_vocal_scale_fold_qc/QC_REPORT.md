# Task299 Vocal Scale Folding Independent QC

Visible production-browser QC used fresh backends/projects, cache-busted Chrome sessions, backend geometry, canvas pixel probes, oscillator frequency instrumentation, and direct screenshot inspection.

## Final result after row-hit retest: PASS

The initially reported folded-row hit-testing defect is fixed in the rebuilt production frontend.

### Original defect, now resolved

Before the fix, exact row-center creation on folded row 4 produced B4 (MIDI 71) instead of C5 (MIDI 72). After the floor-based full-row-band hit-testing fix:

- Upper-half row 4 creation at y94: `(960,60,72,"",90)` — C5.
- Exact-center row 4 creation at y97.5: `(1200,60,72,"",90)` — C5.
- Lower-half row 4 creation at y102: `(1440,60,72,"",90)` — C5.
- Lower-half Brush creation: `(1800,480,72,"",90)` — C5.

Oscillator frequency evidence confirms key audition hit-testing:

- y97.5: `523.2511306011972` Hz — C5.
- y102: `523.2511306011972` Hz — C5.
- y104.9, still inside row 4: `523.2511306011972` Hz — C5.
- y105.1, just inside the next row: `493.8833012561241` Hz — B4.
- row-5 center y112.5: `493.8833012561241` Hz — B4.

No adjacent-row overlap or visibly wrong boundary behavior was observed. The exact boundary convention is that y105.1 belongs to the next lower row, which matches floor-based full-band hit-testing.

## Passing regression evidence

- Compressed C-major vocal rows render correctly.
- ArrowDown scale-degree movement: lower-half-created C5 `(1440,60,72)` became B4 `(1440,60,71)`.
- Pitch brush continuous folded automation wrote `[ -53, -68, -82, -96, -121, -150, -178, -207 ]` cents in the retest.
- Velocity editing changed the long note velocity `90 → 91` in the quick retest drag.
- Injected non-overlapping out-of-scale C#5 remained backend-preserved while folded.
- Folded C#5 visual/velocity hiding: bright row scan `0`, velocity scan `0`.
- Unfold restored backend pitch `73`, C#5 note pixel `[79,70,178,255]`, and velocity scan `20`.
- No console errors occurred in the retest.

## Earlier full-run evidence still applicable

- Upper row-4 creation produced C5; ArrowDown produced B4; one-row vertical drag produced A4.
- Shift+ArrowDown remained an exact semitone octave: pitch 71 → 59.
- Pitch anchors rendered and dragged; fixed brush wrote target-pitch points; vibrato, melisma, slicer, velocity, lyric editing, speaker gating, reload persistence, GM coexistence, chord-mode exclusion, and 1400/1100px layouts passed.
- Rendered-f0-specific interpolation remains untested because no rendered vocal f0 job existed in the fixture project.


## Final hidden-selection interaction QC: PASS

Fresh visible-browser evidence:

- Injected out-of-scale C#5 `(480,60,73,99)` was manually selected while unfolded.
- After enabling Scale Fold, the toolbar selection indicator disappeared: hidden selection was pruned.
- Upper/center/lower folded row-4 creation all produced C5 `(960/1200/1440,60,72,90)`.
- ArrowDown moved center C5 to B4 `(1200,60,71,90)`; one-row drag moved it to A4 `(1200,60,69,90)`; hidden C#5 remained `(480,60,73,99)`.
- Folded hidden scan remained clean: row bright pixels `0`, velocity bright pixels `0`.
- Ctrl+A showed exactly `4 selected` although backend had 5 notes, proving only visible folded notes were selected.
- Delete removed the 4 visible notes and left exactly `(480,60,73,99)`.
- Unfolding still preserved/restored C#5; backend `csharp_present=true`.
- Pitch brush values `[-53,-70,-87,-107,-140,-173,-207]`; speaker frequencies were C5 `523.2511306011972` then B4 `493.8833012561241`.
- No console errors occurred.
