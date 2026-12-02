# Task301 Vocal Clip Ops QC

Tested in a visible production-build browser against a fresh fixture server on port `9045`, using backend state verification plus screenshot inspection. Branch/worktree: current uncommitted `devin/1795696369-dynamic-expression`.

## Result

**FAIL — one collision defect remains.** Nonempty clip horizontal move/undo, vertical transfer, note-collision rejection, editor ownership, empty-clip movement, context menu, color persistence, reload persistence, layout, and console checks passed. However, empty-clip collision validation does not reject overlap with another durable clip.

## Defect: empty clips can overlap durable clips and the invalid overlap persists

**Repro state:** Vocal A contained empty `clip_emptyblock` at `1440–1680` ticks and empty `clip_empty` at `1680–1920` ticks.

**Repro action:** drag the body of `clip_empty` from viewport coordinate approximately `(690,222)` to `(634,222)` at 1400×900, a `-240` tick move exactly onto `clip_emptyblock`.

**Expected:** move is rejected; `clip_empty` remains at `1680–1920` because it would overlap an existing durable clip.

**Actual backend:** `clip_empty` moved to `1440–1680`, exactly overlapping `clip_emptyblock` at `1440–1680`. The invalid overlap autosaved and survived reload. Because the two clips exactly overlap, a later body click at the overlapped position selected/moved the other clip, making the overlapping state especially confusing.

Evidence:
- `05_empty_clip_collision_attempt.png`
- `06_empty_clip_move.png`
- `11_reload_final.png`
- `results.json`

## Passing checks

- Horizontal move: `clip_h` moved `240 → 480`; member `note_h` moved `360 → 600`, preserving the same `+240` delta. Ctrl+Z restored `240/360`; repeating the move saved correctly.
- Vertical transfer: `clip_h` moved from Vocal A to Vocal B with the same clip id; `note_h` moved with it exactly once. No duplicated clips/notes, no orphan `clip_id`s, no monophonic overlaps.
- Editor ownership after vertical transfer: the transferred note remained visible/editable in the active vocal editor; scan `341` painted-note pixels.
- Note collision rejection: dragging `clip_v` from Vocal A into the same-time blocker note/clip on Vocal B left both clip and note unchanged in Vocal A; no monophonic overlap violations.
- Empty clips can move in a clean fixture: `clip_empty_clean` moved `960 → 1200` horizontally, then transferred to Vocal B with the same id exactly once.
- Context menu: visible and usable at 1400×900 and 1100×900; `Open vocal editor` works; menu bounds stayed inside viewport.
- Clip color: `#e6a23c` visibly applied to `clip_v`, saved in backend, and survived reload.
- Reload persistence: final clip positions, vertical ownership, and color persisted exactly.
- Console errors: none.

## Key screenshots

- Initial fixture: `01_initial_fixture.png`
- Horizontal move: `02_horizontal_move.png`
- Vertical transfer/editor ownership: `03_vertical_transfer.png`
- Note collision rejection: `04_collision_attempt.png`
- Empty-overlap defect: `05_empty_clip_collision_attempt.png`
- Context menu: `07_context_menu_1400.png`, `10_context_menu_1100.png`
- Color: `09_clip_color_orange.png`
- Reload: `11_reload_final.png`
- Clean empty move: `13_empty_horizontal_move.png`, `14_empty_vertical_transfer.png`


## Collision-fix retest addendum

**Current retest result: PASS.** Using the exact prior failing fixture and coordinates, dragging `clip_empty` from `(690,222)` to `(634,222)` no longer moves it into `clip_emptyblock`; backend state remains `clip_emptyblock=1440` and `clip_empty=1680`. A clean subsequent `+240` tick drag moved `clip_empty` to `1920`, and the nonempty smoke move preserved the clip/note delta (`clip_h` `240→480`, `note_h` `360→600`). No console errors or remaining defects were observed in this focused retest.

Retest evidence: `retest_01_initial_exact_fixture.png`, `retest_02_empty_collision_rejected.png`, `retest_03_clean_empty_move.png`, `retest_04_nonempty_move_smoke.png`, `collision_retest_results.json`.


## Final interaction-zone retest addendum

**Current final-zone result: PASS.** Top-strip dragging still moves clips horizontally and vertically, including correct member-note transfer. The prior empty-overlap repro is rejected from the top strip. Lower-body dragging does not move the clip; it visibly draws a dashed marquee/range selection while leaving backend clip state unchanged. Context menu and `#e6a23c` color selection still work. No console errors or remaining defects were observed.

Evidence: `finalzone_02_top_horizontal.png`, `finalzone_03_top_vertical.png`, `finalzone_04_empty_overlap_rejected.png`, `finalzone_05b_lower_body_marquee_diagonal_held.png`, `finalzone_05b_marquee_crop.png`, `finalzone_07_context_menu.png`, `finalzone_08_color.png`, `finalzone_results.json`.
