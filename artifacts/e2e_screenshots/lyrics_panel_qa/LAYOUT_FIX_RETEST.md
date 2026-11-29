# Lyrics panel layout-fix focused retest

Visible-Chrome retest after rebuilding the frontend, using the same real viewport (`innerHeight=661`) and the same Japanese-warning reproduction.

## Result: original clipping defect is NOT fixed

The new styles are present (`box-sizing: border-box`, `max-height: 561px`, `overflow-y: auto`, `overscroll-behavior: contain`), but they do not solve the viewport clipping because the panel is still absolutely positioned inside the piano-roll at viewport `top=372`. The warning-expanded panel is only `311px` high, far below the `561px` max-height, so the max-height never engages:

- viewport height: `661`
- warning panel: `top=372`, `bottom=683`, `height=311`
- overflow beyond viewport: **22px**
- Apply/Cancel: `bottom=670`, still clipped by **9px**

The scrolling mechanism itself technically engages after enlarging the textarea through its real resize handle (`scrollHeight=569`, `clientHeight=559`, wheel changed `scrollTop` `0 → 10`). However the constrained panel then spans viewport `372 → 933`, and Apply/Cancel remain at `894 → 920`, completely outside the visible viewport. Thus scrolling exists but cannot make the actions visible in this layout.

## Checks

- **PASS — normal panel layout:** normal panel `372 → 651`, inside `661px` viewport; buttons `612 → 638` fully visible.
- **FAIL — Japanese-warning panel:** still `372 → 683`; Apply/Cancel `644 → 670`; viewport `661`.
- **PASS with caveat — internal scrolling:** real textarea resize + mouse wheel produced `scrollTop 0 → 10`, but the panel/actions remain offscreen, so this does not make the warning state usable.
- **PASS — behavioral smoke:** Ctrl+E prefill exact `- _`; simple `甲乙` apply produced exact lyrics `前/甲/乙/后/尾`.
- **PASS — console/network:** zero console errors and zero failed network responses.

## Artifacts

- Recording: `/home/ubuntu/screencasts/lyrics-panel-layout-fix-retest/lyrics-panel-layout-fix-retest-edited.mp4`
- Machine results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/lyrics_panel_qa/layout_fix_retest_results.json`
- Screenshots:
  - `retest_01_normal_panel.png`
  - `retest_02_japanese_warning_geometry.png`
  - `retest_03_panel_scrolling.png`
  - `retest_04_behavior_smoke.png`
