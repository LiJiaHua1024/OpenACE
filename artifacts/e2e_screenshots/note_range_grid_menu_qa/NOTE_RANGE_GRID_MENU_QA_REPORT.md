# Note Range Selection + Arrangement Grid Menu QA

Tested in visible Chrome with real mouse clicks/drags against the local backend. Implementation not modified.

## Defect

**Clip right-click menu has a layout overflow/clipping defect.** The new `Grid & Snap` row is present and functional, but in the clip context menu the select is visibly cut off at the bottom edge of the fixed-height menu. The blank-area menu renders correctly. See `03_arrangement_clip_grid_menu.png` versus `02_arrangement_blank_grid_menu.png`. This violates the requested “without … layout overflow” criterion even though the control remains partly usable.

## Passing evidence

- Forward range: plain click `n1`, Shift-click `n4`, Delete removed exactly `n1,n2,n3,n4`; Undo restored all.
- Backward range: plain click `n5`, Shift-click `n2`, Delete removed exactly `n2,n3,n4,n5`; Undo restored all.
- Re-anchor: plain click `n2`, Shift-click `n4` selected exactly `n2,n3,n4`.
- Marquee anchor reset: after anchoring on `n5`, a plain marquee reset the anchor; Shift-clicking `n3` selected exactly `n1,n2,n3`, not `n3,n4,n5`.
- Group move: range `n2-n4` moved together exactly `+120` ticks each; `n1/n5` unchanged.
- Shift additive marquee regression: adding `n5` to existing `n2-n4` selection deleted exactly `n2,n3,n4,n5` on probe; Undo restored all. Ctrl additive note selection is not applicable because PianoRoll has no Ctrl-additive note-selection semantics.
- Blank arrangement menu Grid & Snap select changed shared state to fixed 5, remained open, updated piano toolbar immediately, and wrote localStorage `fixed/5`.
- Fixed behavior through arrangement menu: media drop raw target `1000` landed exactly at `960` for fixed 5.
- Clip arrangement menu select changed shared state to Snap off, remained open, and updated piano toolbar/localStorage immediately.
- Snap-off behavior through arrangement menu: exact-pixel media drop target `1200` landed exactly at `1200`.
- Reload persistence: Snap off persisted in piano select/localStorage and both clips persisted.
- Console errors: none. Failed network responses: none.

## Harness note

The first additive-marquee probe ended before `n5` due an incorrect harness rectangle; correcting the rectangle produced the exact expected selection. Not a product failure.

## Not covered

Backend overlapping-MIDI import behavior was not separately browser-tested in this run; the requested browser-QA scope focused on note range selection and arrangement Grid & Snap UI.

## Artifacts

- `results.json`
- `01_range_group_move.png`
- `02_arrangement_blank_grid_menu.png`
- `03_arrangement_clip_grid_menu.png` — defect evidence
- `04_arrangement_menu_reload.png`
