# Warp Ctrl/Cmd+I QA

## Critical defect

**Ctrl+I uses a stale playhead value after the Audio Clip Editor is open.**

Repro:
1. Open editor while playhead is at 2s.
2. Move arrangement playhead to 3s.
3. Press Ctrl+I.

Expected: marker inverse-mapped at 3s. Actual: marker inserted at **2s** (`source=2.0`, `target=2.0`). In the first repro, opening the editor at playhead 0 and then moving to 2s inserted nothing. This is consistent with the key handler closing over the playhead value from editor-open time rather than current `props.playheadTicks`.

## Passing regression evidence

- Static case where playhead was already 2s before opening editor: Ctrl+I inserted source/target `2.0s`, backend rendered and marker persisted.
- Input-focus guard: Ctrl+I inside numeric input left marker count unchanged.
- Undo/redo: insertion count `3 → undo 2 → redo 3`.
- Reload: marker count remained `3` after reload.
- Delete regression: after precise marker selection (`.warp-marker selected`), Delete removed the interior marker; backend returned to endpoint-only markers.
- Console/network: clean.

## Incomplete

- Cropped output-crop math and true outside-crop no-op were not meaningfully completed because the stale-playhead defect invalidates current-playhead positioning. One outside attempt was also harness-inconclusive because the click lay outside the visible arrangement canvas.
