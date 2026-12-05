# Warp Group Drag Browser QA

## Verdict

Core multi-selected warp-marker group dragging passed quantitatively for non-adjacent and adjacent selections, including live preview, commit, neighbor clamping, implicit-end interaction, undo/redo, reload, click/single/snap/slide regressions, and clean console/network. However, final playback smoke on the corrected group-warped state was not clean: the transport could enter `playing`, but the readout stalled around `00:00.02` rather than advancing normally. This is a red flag requiring follow-up; it is reported separately from the group-drag evidence.

Harness note: the first adjacent-selection attempt reused an existing single selection, so Ctrl-click toggled the first marker off and only one marker moved. This was a harness selection error, not a product defect. The corrected run explicitly established the first selection with a plain click before Ctrl-clicking the adjacent marker.

## Exact evidence

Baseline chain after recreation:

`0→0`, `0.742788→0.742788`, `1.5→1.5`, `2.25→2.25`, `3→3`

### Non-adjacent selected markers

Selected interior markers at sources `0.742788` and `2.25`, leaving `1.5` unselected. Dragged the source-`2.25` marker far right with Ctrl snap bypass.

Backend result:

`0→0`, `0.742788→1.479`, `1.5→1.5`, `2.25→2.986212`, `3→3.736212`

- both selected markers moved exactly `+0.736212s`
- unselected middle stayed exactly `1.5s`
- implicit end followed the dragged last interior marker by exactly `+0.736212s`
- selected spacing preserved exactly
- clamp left exactly about `0.021s` before unselected middle (`1.479` vs `1.5`)
- live held preview titles showed the same group/end targets before release
- undo restored exact baseline; redo restored exact post-drag chain; second undo restored baseline

### Adjacent selected markers

Correctly selected adjacent interior markers at sources `0.742788` and `1.5`; dragged source-`1.5` marker right with Ctrl.

Backend result:

`0→0`, `0.742788→1.03125`, `1.5→1.788462`, `2.25→2.25`, `3→3`

- both selected adjacent markers moved exactly `+0.288462s`
- unselected third marker and implicit end stayed fixed because the last interior marker was not dragged
- relative spacing/order preserved
- cache-busted reload matched exact post-drag backend state

### Single/click/snap/slide regressions

- Zero-write click: backend marker chain exactly unchanged.
- Ctrl bypass single drag: only first interior moved to `0.959135s`, a non-grid value.
- Equivalent non-Ctrl drag: only first interior moved to exactly `1.0s`, demonstrating project-grid snapping.
- Endpoint-only slide regression: reset chain `0→0`, `3→3`; lone start-marker drag set `warp_slide_seconds=0.216346` while marker source/target identity remained unchanged.

### Playback red flag

Before resetting markers during an intermediate invalid-selection state, playback entered `playing` and reached `00:00.95`. In the final corrected valid adjacent-group state, playback behavior was inconsistent: one click did not enter playing; repeated Space toggles did enter `playing`, but the readout remained approximately `00:00.02` instead of advancing. Console and network remained clean. This needs investigation and prevents declaring full end-to-end success.

### Console/network

Zero console errors. Zero failed network responses.

## Key artifacts

- `setup_three_interior.png`
- `nonadjacent_selection.png`
- `nonadjacent_group_drag_held.png`
- `nonadjacent_group_after.png`
- `single_ctrl_drag_held.png`
- `single_snap_drag_held.png`
- `adjacent_selection_corrected.png`
- `adjacent_group_drag_held_corrected.png`
- `adjacent_group_after_corrected.png`
- `adjacent_group_reload_corrected.png`
- `single_marker_slide_after.png`
- `playback_space_probe.png`
- `results.json`

## Playback follow-up addendum

Reproduced on the exact corrected group-warped clip in a cache-busted session. After explicit Play gesture, transport advanced cleanly: about `00:00.34` at 0.3s, `00:01.01` at 0.9s, `00:01.97` at 1.8s. True mid-clip seek to `00:02.00` followed by playback advanced to `00:02.53` and `00:03.74` (passing clip end). A fresh unwarped baseline copy behaved equivalently (`00:00.33`, `00:01.03`, `00:02.03`). A transient AudioContext probe reached `running` and advanced `0.522s` over 0.5s. No console/network errors. Conclusion: the earlier stall was intermittent browser/audio-startup behavior, not evidence of a group-drag product regression.
