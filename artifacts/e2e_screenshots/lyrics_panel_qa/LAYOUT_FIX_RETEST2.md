# Lyrics panel fixed-position layout retest

Visible-Chrome focused retest after rebuilding the frontend, using the same real viewport (`innerHeight=661`) and the same Japanese-warning/textarea-resize reproduction.

## Result: clipping defect fixed

The panel is now truly viewport-relative. Quantitative geometry:

- Normal panel: `top=88`, `bottom=367`, within viewport `661`; Apply/Cancel `328 → 354` fully visible.
- Japanese-warning panel: `top=88`, `bottom=399`, within viewport `661`; Apply/Cancel `360 → 386` fully visible.
- Textarea-expanded panel: capped exactly at max height `561`, spanning `88 → 649`, within viewport `661`.
- Expanded panel scrolling: real textarea resize + mouse wheel changed `scrollTop` `0 → 10`; after scrolling Apply/Cancel moved from `620 → 646` to `610 → 636`, remaining fully visible.
- Computed styles confirmed: `position` is now viewport-fixed behavior in effect, `box-sizing: border-box`, `max-height: 561px`, `overflow-y: auto`, `overscroll-behavior: contain`.

## Checks

- **PASS — normal layout:** panel and action buttons fully inside viewport.
- **PASS — Japanese-warning layout:** warning-expanded panel and action buttons fully inside viewport; original 22px clipping is gone.
- **PASS — textarea-expanded scrolling:** panel caps at viewport-safe height, internal wheel scrolling works, and actions remain visible.
- **PASS — behavioral smoke:** Ctrl+E prefill exact `- _`; applying `甲乙` produced exact backend lyrics `前/甲/乙/后/尾`.
- **PASS — console/network:** zero console errors and zero failed network responses.

## Artifacts

- Recording: `/home/ubuntu/screencasts/lyrics-panel-layout-fix-retest2/lyrics-panel-layout-fix-retest2-edited.mp4`
- Machine results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/lyrics_panel_qa/layout_fix_retest2_results.json`
- Screenshots:
  - `retest2_01_normal_panel.png`
  - `retest2_02_japanese_warning_geometry.png`
  - `retest2_03_panel_scrolling.png`
  - `retest2_04_behavior_smoke.png`
