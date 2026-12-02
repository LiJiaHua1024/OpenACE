# Task302 Vocal Range / Durable Clip QC

Date: 2026-11-26
Scope: independent visible-production-browser QC of uncommitted task302 durable vocal clip copy/paste, split/delete, horizontal range move, vertical cross-lane range move, undo/redo, reload persistence, visual arrangement state, and console health.

## Summary

**Result: PASS. No defects found in the tested scope.**

All tested operations were performed through the visible browser UI using arrangement marquee/range menus or top-strip range drags. Projects were backend-seeded fixtures containing durable vocal clips; backend state was used as an independent correctness oracle after each UI mutation.

## Environment

- Backend: fixture production server on port `9047`
- Browser: visible Chrome over CDP `29229`, viewport `1400x900`
- Fixture projects:
  - Copy/paste: `project_46ac2d8afb75`
  - Split: `project_12c844b59e29`
  - Delete: `project_739b46aeeba7`
  - Horizontal: `project_99eabd5981c1`
  - Vertical: `project_ec5b75706a1e`
- Recording: `/home/ubuntu/screencasts/task302-vocal-range-qc/task302-vocal-range-qc-edited.mp4`

## Assertions

### 1. Partial copy/paste creates a truthful new shell

**Passed.**

Selected `600–1200` from source shell `240–1680`, copied via `Copy selected part`, pasted at tick `2400` through `Paste copied part at cursor`.

Backend result:

- Original shell `clip_source` remained `240+1440` with original notes/membership.
- Exactly one new note appeared at `2400+90`.
- Exactly one new shell `vocalclip_f5dafb14c6bc` appeared at `2400+90`.
- New note membership was the new shell, not `clip_source`.
- No overlapping shells or orphan note memberships.

Evidence: `01_copy_initial.png`, `02_copy_range_selected.png`, `03_copy_range_menu.png`, `04_paste_menu.png`, `05_after_paste.png`, `copy_results.json`.

### 2. Split/delete partial shell ranges produce correct non-overlapping shells

**Passed.**

For range `600–1200` containing the entire middle note but only part of the durable shell:

- Split produced shells `(240,360)`, `(600,600)`, `(1200,480)` and preserved all three notes with truthful distinct memberships.
- Delete produced shells `(240,360)`, `(1200,480)`; the middle note was removed and no overlap/orphan membership remained.

Evidence: `06_split_range.png`, `06_split_after.png`, `07_delete_range.png`, `07_delete_after.png`, `splitdelete_results.json`.

### 3. Split/delete ranges that cut through note bodies avoid hidden/dead artifacts

**Passed.**

Reset fixture used `note_2` at `720+180`, then selected `600–840`, ending inside that note:

- Split created note pieces `720+120` and `840+60`; total notes became four, with shells `(240,360)`, `(600,240)`, `(840,840)`.
- Delete removed the covered `720–840` portion and retained only the truthful continuation tail `840+60`; total notes became three, with shells `(240,360)`, `(840,840)`.
- No zero-duration/dead notes, overlaps, stale memberships, or orphan notes appeared.

Evidence: `20_split_notebody_range.png`, `20_split_notebody_after.png`, `21_delete_notebody_range.png`, `21_delete_notebody_after.png`, `notebody_results.json`.

### 4. Horizontal range drag rejects durable-boundary collision visibly without mutation

**Passed.**

From selected `600–1200`, dragged the top strip by `+240` ticks. This would have overlapped the stationary right shell piece after boundary splitting.

- UI visibly displayed `vocal range move destination overlaps an existing vocal clip`.
- Backend remained exactly the original single shell `240+1440` and original note positions/memberships.

Evidence: `10_horizontal_collision_rejected.png`, `horizontal_results.json`.

### 5. Horizontal range drag moves covered shell piece and notes; undo/redo restore shells

**Passed.**

After the rejected collision, dragged selected `600–1200` by `+1080` ticks:

- Source shell pieces remained `(240,360)` and `(1200,480)`.
- Covered middle shell moved exactly once to `(1680,600)`.
- `note_2` moved `720+90` to `1800+90` and membership followed the moved shell.
- No shell overlap or orphan membership.
- Ctrl+Z restored exact original shell/notes/membership.
- Ctrl+Shift+Z restored exact moved shell/notes/membership.

Evidence: `08_horizontal_initial.png`, `09_horizontal_selected.png`, `11_horizontal_valid_move.png`, `12_horizontal_undo.png`, `13_horizontal_redo.png`, `horizontal_results.json`.

### 6. Vertical cross-vocal-lane range drag transfers exactly once and persists

**Passed.**

Selected `600–1200` on Vocal A and dragged vertically to Vocal B:

- Vocal A retained outer shell pieces `(240,360)` and `(1200,480)`.
- Vocal B received exactly one middle shell `(600,600)`.
- `note_2` existed exactly once, on Vocal B at `720+90`, assigned to the transferred shell.
- No duplicates, overlaps, or orphan memberships.
- Ctrl+Z restored the exact original single-shell Vocal A state and empty Vocal B.
- Ctrl+Shift+Z restored the exact transfer.
- Browser reload preserved the redo state exactly.

Evidence: `14_vertical_initial.png`, `15_vertical_selected.png`, `16_vertical_transfer.png`, `17_vertical_undo.png`, `18_vertical_redo.png`, `19_vertical_reloaded.png`, `vertical_results.json`.

### 7. Visual arrangement frames/selection and console health

**Passed.**

Manual screenshot inspection found truthful clip boundaries/counts, visible range/menu affordances, correct lane coloring on vertical transfer, visible collision error text, and no obvious frame/selection corruption. Very narrow shells can be too small for a full text label, but their frame remains visible; this is expected width clipping rather than false data.

Console contained no errors. Only repeated browser-generated MidiSysEx permission warnings appeared; these are environmental permission notices, not application errors.

## Defects

None found in the tested scope.

## Notes / limitations

- This QC targeted durable vocal clip range membership and arrangement behavior, not audio render quality.
- Fixture note/clip initial state was backend-seeded by design, but every tested editing operation was driven through the visible browser UI.
