# Warp Trim Slide / Set-Start Interaction Retest

## Result

No defect found in the covered interactions. Outside-crop Set-as-clip-start was not covered.

## Evidence

- With independent output crop `(481,481,6718)`, single-marker slide succeeded without corrupting crop.
- Slide `0.877268s`; proxy graph remained exact `8.0s`; crop remained exactly `(481,481,6718)`.
- First transient expected `1.077476s`, measured `1.077333s` (`-0.143ms`), confirming translation rather than corruption.
- Slide undo/redo/reload preserved slide, crop, and path exactly.
- After reset and nonidentity warp setup, UI Set as clip start inside the visible crop succeeded at target `1.739367s`.
- Backend math consistent: cut source `1.159578s`, arrangement start fixed, signed previous start marker preserved negative, new start marker `0→0` present.
- Output crop behaved consistently with fixed graph-end semantics: `(481,481,6718)` became `(481,481,5529)` as the rebased graph end shrank to `6.260633s` and the fixed crop end was clamped to available graph.
- Unwarped source snapshot rebased exactly to offset `1113` ticks (~`1.159s`) and duration `6567` ticks (~`6.840s`).
- Undo restored prior arrangement/marker state; reload preserved set-start markers/path/duration exactly.
- Console/network clean.

Harness note: final script cleanup used the wrong variable for `stop`, after all test evidence had been produced; harness-only.
