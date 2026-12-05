# Task298 Scale Folding Independent QC

Visible production-browser QC used a fresh backend on port 9038, a unique cache-busting query, Chrome/Playwright, backend geometry, canvas pixel probes, oscillator instrumentation, and direct screenshot inspection.

## Result

One exact requirement mismatch remains: after creating B4 (MIDI 71) on folded row 8, one non-shift ArrowDown produced A4 (MIDI 69), not the literally requested E4 (MIDI 64). A4 is the next descending C-major scale degree; E4 is four scale degrees lower. All other requested folding, persistence, rendering, scope, layout, and regression checks passed.

## Key evidence

- Folded B4 creation: `(1200,60,71,96)`.
- One ArrowDown: `(1200,60,69,96)` — pitch 69/A4.
- One-row vertical drag: `(1200,60,67,96)` — A4 down to G4.
- Injected notes backend-preserved while folded: `(0,480,72,99)`, `(480,480,73,99)`, `(1200,60,67,96)`.
- Folded C5 note pixel `[105,183,255,255]`; C# unfolded-position pixel `[27,39,61,255]`.
- Folded velocity blue-pixel counts: C5 `1300`, C# `0`.
- Unfolded velocity blue-pixel counts: C5 `1300`, C# `1300`; backend pitches `[67,72,73]`.
- Persistence across reload: off stored `off`/unchecked; on stored `on`/checked.
- Chord mode fold control count `0`; vocal scale-mode fold control count `0`; AI fold control visible/enabled.
- Brush regression `(1440,360,70,96)`; Modulation controller anchors `6`; marquee enabled copy.
- No console errors; document and transport overflow `0` at 1400 and 1100 px.
