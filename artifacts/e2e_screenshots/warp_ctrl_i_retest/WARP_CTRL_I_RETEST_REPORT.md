# Warp Ctrl/Cmd+I Retest

## Result: fixed

The exact stale-playhead failure no longer reproduces.

- Opened uncropped editor with playhead at 2s, moved playhead after opening, pressed Ctrl+I: insertion occurred at the **current** 2.5s position, not stale 2s.
- A second post-open move to 3.5s also inserted correctly at source/target `3.5s`.
- Cropped output-crop fixture: playhead at arrangement 2s inside visible crop inserted target `2.0s` with inverse-mapped source `1.777777778s`, matching the custom warp segment.
- True outside-crop case at arrangement 3.5s: marker count stayed unchanged (`4 → 4`).

## Regression results

- Input-focus guard: count stayed `4` when Ctrl+I was pressed inside a numeric input.
- Undo/redo: second insertion count `4 → undo 3 → redo 4`.
- Reload persistence: count remained `4` after reload.
- Delete regression: precisely selected interior marker was deleted, count `4 → 3`.
- Console/network: clean, zero errors/failures.

No defect found in this retest.
