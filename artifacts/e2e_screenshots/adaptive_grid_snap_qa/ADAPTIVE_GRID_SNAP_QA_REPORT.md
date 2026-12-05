# Adaptive Grid & Snap QA

Date: 2026-11-28  
Surface: visible Chrome through Playwright CDP, rebuilt frontend `index-CHA64fub.js`

## Verdict

A blocking product defect was found: fixed **7 cells/beat** produces fractional tick positions because parts of PianoRoll still use `ppq / gridDivision` directly instead of the shared rounded `gridStepTicks`. The UI transiently creates the note, but backend project save fails with 500 because `start_ticks` is fractional, so the note disappears from the persisted project.

Exact backend validation evidence:

```text
tracks.0.notes.4.start_ticks
Input should be a valid integer, got 1508.5714285714284
```

## Passing evidence

- Fixed 5: raw tick `1000 → 960` exactly.
- Fixed 16: raw tick `2000 → 2010` exactly.
- Snap off: raw tick `2517 → 2517` exactly, no 120/division quantization.
- Ctrl bypass in fixed 5: raw tick `2700 → 2700` exactly.
- Auto-medium at zoom 360px/beat: raw `500 → 510`, matching effective division 16/step 30.
- Auto-wide at zoom 360px/beat: raw `600 → 600`, matching effective division 8/step 60.
- Auto-medium at zoom 32px/beat: raw `500 → 480`, matching effective division 1/step 480.
- Grid mode/division persisted in localStorage (`auto-medium`, manual division `5`).
- Tempo point creation in fixed 5 quantized raw ~1000 to exact `960`.
- Grid lines visibly adapted without obvious rendering pathologies in the captured piano view.

## Defect / failure evidence

- Fixed 7 is broken. Expected step is rounded shared step `69` ticks and raw `1500` should snap to `1518`, but the frontend generated fractional `1508.5714285714284` (`ppq/7` unrounded behavior), causing project PUT 500.
- This is not merely a validation strictness issue: the implementation claim says shared snapping is used, and shared `gridStepTicks` rounds the step.

## Incomplete / not proven

Because the fixed-7 defect repeatedly corrupted saving and the run focused on isolating it, these remain untested or inconclusive:

- arrangement clip drag/trim/drop exact regression
- warp marker snapping regression
- automation point dragging/pasting exact regression (the initial automation attempt used brush creation, which is intentionally freehand and therefore was not valid evidence)
- paste paths generally
- arrangement-level snap-off regression

## Harness notes

- The first run accidentally used the row-height slider rather than zoom slider; corrected runs used the real zoom control.
- Auto zoomed-in tests must use small tick positions because high zoom greatly reduces visible tick range.

## Artifacts

- `ADAPTIVE_GRID_SNAP_QA_REPORT.md`
- `piano_core_results.json`
- `results.json` (includes earlier harness/contaminated attempts)
- `01_piano_adaptive_results.png`
- `02_surfaces_layout.png`
