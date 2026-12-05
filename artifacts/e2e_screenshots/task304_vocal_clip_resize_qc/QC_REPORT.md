# Task304 durable vocal clip resize QC

Result: PASS for tested scope; no implementation defects found.

Visible production-browser QC on port `9049`, project `project_f7c4116815b6`, fixture clip `clip_main` `240+1440` containing note `480+720`, blocker `1920+240`, empty clip `2400+240`.

- Left-edge shrink `240→600`: shell `600+1080`; note destructively trimmed to `600+600`, lyric `-`, continuation technique, membership `clip_main`.
- Ctrl+Z restored exact original shell/note/membership; Ctrl+Shift+Z reapplied exact trim; reload preserved redo state.
- Right-edge shrink `1680→960`: shell `240+720`; note trimmed to `480+480`, original lyric, membership intact.
- Right expansion into clear space: shell `240+1560` ending `1800`; note unchanged.
- Left expansion into clear space: shell `120+1560` ending `1680`; note unchanged.
- Overlap expansion toward blocker rejected visibly (`vocal clip resize destination overlaps an existing vocal clip`) and backend/preview state rolled back exactly.
- Extreme right-edge inward drag clamped to minimum grid duration `120` (`240+120`); covered note was explicitly removed, consistent with destructive no-hidden-state semantics.
- Empty clip left-edge resize worked: `2400+240` became `2520+120`, no notes/orphans.
- Edge hover cursor verified as actual `ew-resize` on the arrangement canvas.
- 1400px and 1100px visual inspection passed; document overflow at 1100 was `0`.
- No overlapping durable shells or orphan note memberships in any final mutation state.
- No application runtime console errors. One Chrome network-console 422 appeared only from the intentional collision rejection.

Primary evidence: `results.json`, screenshots `00_initial.png` through `11_layout_1100.png`; recording `/home/ubuntu/screencasts/task304-vocal-resize-qc/task304-vocal-resize-qc-edited.mp4`.
