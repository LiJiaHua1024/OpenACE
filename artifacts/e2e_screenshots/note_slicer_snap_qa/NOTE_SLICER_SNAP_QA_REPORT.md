# Note Slicer and Snap-Bypass QA

Date: 2026-11-28  
Surface: visible Chrome through Playwright CDP, frontend rebuilt (`index-Wo2y0X9q.js`)  
Project: `project_a3480a1970d8` / vocal track `track_2da70dd25576`  
Grid: BPM 120, PPQ 480, division 4 (`step=120` ticks), horizontal scroll nonzero/non-grid (`200` ticks)

## Verdict

No product defect was confirmed in the covered flows. Exact slicer, Ctrl/⌘ off-grid editing, normal snapping, multi-note duration arrows, undo, persistence, and input-focus immunity all passed after correcting harness coordinate/phoneme-timing mistakes.

## Evidence

- Invalid consonant-boundary slice at tick `960` showed `Split must land inside a sustained vowel` and left the source note unchanged.
- Snapped slice near tick `850` quantized exactly to `840`:
  - pieces `[480/360]` and `[840/600]`
  - second lyric `-` with continuation behavior.
- One Ctrl+Z restored the original single `480/960` note.
- Ctrl off-grid slice at exact tick `900` produced `[480/420]` and `[900/540]`.
- Ctrl brush creation at tick `2500` was exact (`start=2500`, duration `120`).
- Normal brush creation at nominal tick `2800` snapped to `2760`.
- Ctrl move by `37` ticks changed start exactly `2500 → 2537`.
- Normal move by nominal `80` ticks snapped to a `120`-tick delta: `2537 → 2657`.
- Ctrl resize extended duration exactly `120 → 161` (+41 ticks) on an isolated note.
- Normal resize by nominal `80` ticks snapped exactly to +120: `161 → 281`.
- Multi-note Shift+Right duration behavior:
  - first adjacent note remained clamped at `240` because the next note begins there
  - second note extended `240 → 360`.
- One undo restored both durations to `240`.
- Repeated Shift+Left clamped both durations at minimum grid length `120`.
- Plain ArrowRight moved both selected notes +120 ticks; Shift+Up raised both by one octave.
- Pressing `x` inside the lyric editor did not activate the slicer.
- Reload persisted six final notes including the off-grid split at tick `900`.
- Piano roll/layout remained visible; console errors and failed network responses were empty.

## Harness notes

- Initial slicer clicks missed because pitch 60 was below the clickable note lane in the current viewport; the split fixture was moved to pitch 66.
- Initial consonant-boundary position was musically miscomputed: at 120 BPM/PPQ480, 240 ticks is 250 ms, not 500 ms. Correct invalid boundary was relative 480 ticks/500 ms.
- An initial Ctrl-resize attempt on pitch 70 was constrained by the following note because overlap resolution truncates notes across time regardless of pitch. The exact resize evidence uses an isolated note.

## Artifacts

- `results.json`
- `01_invalid_consonant.png`
- `02_snapped_split.png`
- `03_offgrid_split.png`
- `04_brush_move_resize.png`
- `05_shift_arrows.png`
- `06_final_layout.png`
