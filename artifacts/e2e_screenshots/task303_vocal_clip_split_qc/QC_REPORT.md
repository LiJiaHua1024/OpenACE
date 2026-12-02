# Task303 whole durable vocal clip split QC

Result: PASS for tested scope; no implementation defects found.

Visible production-browser test, fixture project `project_c56ce8c9ffc0`, port `9048`, viewport 1400x900 plus 1100px menu check.

- Note-crossing split at tick 840: clip `240+1440` became first `clip_source` `240+600` and fresh shell `840+840`; note `720+180` became `720+120` in first shell plus continuation `840+60`, lyric `-`, technique `continuation`, in second shell. No overlaps/orphans.
- Undo restored exact original shell/note/membership; redo reapplied exact split; reload preserved redo state.
- Empty-space split at tick 1200 produced shells `240+960` and `1200+480`; original note `720+180` remained whole in first shell.
- Exact-start boundary split at tick 240 was rejected visibly with `vocal clip split position must be inside the clip`; state unchanged. Outside the clip, the context menu did not offer `Split at cursor`.
- Context menu visible/within viewport at 1400 and 1100; at 1100 correct clip-body menu measured x=466,width=204, fully inside, with `Split at cursor` present.
- No app runtime console errors. One Chrome network-console error `422 Unprocessable Entity` was produced only by the intentional invalid boundary-split API rejection; this is expected HTTP error noise, not corruption.

Evidence: `results.json`, screenshots `01_initial.png` through `09_menu_1100.png`; recording `/home/ubuntu/screencasts/task303-vocal-split-qc/task303-vocal-split-qc-edited.mp4`.
