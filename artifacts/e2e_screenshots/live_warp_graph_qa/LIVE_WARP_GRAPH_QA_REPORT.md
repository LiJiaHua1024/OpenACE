# Live warp graph preview QA

Scope: uncommitted live warp graph preview, tested in visible Chrome with real held mouse drags. Backend restarted; frontend cache-busted. Fixture `project_2b4f4b8332bd` used a generated 4-second click/transient WAV with beats every 0.5s and downbeats at 0/2s. Warp was enabled with an interior marker. No implementation was modified.

## Defects found

### 1. FAIL — warp-marker undo creates inconsistent hybrid project state

A clean reproduction was performed after reset:

1. Interior marker base target was `2.0s`.
2. Marker was dragged right and backend render completed at `2.375s`.
3. Undo was enabled before Ctrl+Z.
4. After Ctrl+Z and server echo, the interior marker remained at `target_seconds=2.375`, `target_ticks=2280` instead of returning to `2.0`.
5. At the same time, backend beat/downbeat data and the last warp processing history represented the pre-drag identity target `2.0s` (`beats=[0,0.5,1,1.5,2,...]`). Thus the project was not merely “undo failed”; it became internally inconsistent: marker geometry says one warp, rendered/remapped analysis says another.
6. Undo was disabled afterward. Redo remained available in the interior-marker repro, but in the earlier end-extension attempt the server echo also cleared both undo and redo and the end marker vanished offscreen.

Evidence: `undo_interior_marker_failed.png`, `undo_end_extension_failed.png`, `results.json.undo_interior_marker_repro`.

Likely mechanism from code inspection, not a proven diagnosis: whole-project undo PUTs pass through tempo-following warp retargeting, which uses the current server marker `target_ticks` as the durable reference and can overwrite intentionally undone marker ticks even when tempo geometry did not change.

### 2. FAIL — beat suggestions do not follow single-marker slide preview or committed slide state

- During positive slide preview, peaks/beat/downbeat lines moved right, but `.warp-beat-suggestion` positions remained exactly unchanged at `[12.5,25,37.5,50,62.5,75,87.5]%`.
- During Ctrl+negative-slide preview, beat lines moved left while suggestions again remained exactly unchanged.
- After release/reload with committed `warp_slide_seconds=0.375`, actual beat lines were at `[9.375,21.875,34.375,...]%` while suggestions stayed at `[12.5,25,37.5,...]%`, visibly misaligned from the rendered transients/beat lines.

Evidence: `slide_after_release.png`, `slide_drag_negative_ctrl_held.png`, `reload_editor.png`, `results.json.single_marker_slide`.

## Passing assertions

- PASS — interior-marker held-drag preview: `.warp-live-graph-peak` count was exactly 180 in left/neutral/right held states.
- PASS — static flex peaks were hidden while dragging (`staticCount=0`) and returned after release (`180` static, `0` live).
- PASS — live peak X positions were monotonic in every held-drag state.
- PASS — interior-marker positions moved directionally and consistently: mean live peaks `45.31 / 50.00 / 54.69` for left/neutral/right; high-transient mean `44.73 / 51.07 / 57.41`.
- PASS — beat, downbeat, and suggestion positions tracked the interior drag. Example downbeat marker position: `50.0003 / 59.3753 / 68.7504` for left/neutral/right; zero downbeat stayed fixed at `0`.
- PASS — backend Rubber Band render still completed after interior release: target became `2.75s`, `target_ticks=2640`, path changed, output duration remained `4.0s`.
- PASS — end-marker extension preview: 168 live peaks remained visible, monotonic, with static peaks hidden; late beats/suggestions shifted right consistently and repeatably.
- PASS — end-marker backend render: end target `4.0 → 4.375s`, `duration_ticks 3840 → 4200`, proxy media duration `4.375s`, path changed.
- PASS — single-marker positive slide backend render: slide `0.375s`, slide ticks `360`, output duration stayed `4.0s`, path changed; static peaks returned.
- PASS — Ctrl+negative slide preview: live peaks/beats/downbeats shifted left and remained monotonic; 147 live peaks were visible because some content moved outside the viewport.
- PASS — playback smoke and reload persistence for the committed positive-slide state: slide `0.375`, duration `3840` ticks, proxy duration `4.0s`, static peaks restored after reload.
- PASS — console/network clean: zero console errors and zero failed network responses.

## Limitations / truthful caveats

- End-marker extension cannot visually extend beyond the editor viewport: the end handle is clamped at `100%` because the editor cannot zoom out beyond the 4-second source duration. The live graph still previews compression/stretching inside the viewport and backend render is correct, but the extended region itself is not visible during the drag.
- Negative slide handle is likewise clamped at `0%` in the viewport. With normal snapping at project start, dragging left did not produce a negative target; holding Ctrl/Cmd to disable snapping did produce a negative slide preview.
- Live peak counts below 180 during end extension/slide are expected viewport clipping, not missing rendering: positions outside the visible range are not rendered.

## Key artifacts

- `interior_drag_left_held.png`, `interior_drag_neutral_held.png`, `interior_drag_right_held.png` — real held-drag interior preview states.
- `interior_after_release.png` — static waveform restored after backend render.
- `end_drag_extended_held.png`, `end_after_release.png` — end extension preview/result.
- `slide_drag_right_held.png`, `slide_drag_negative_ctrl_held.png`, `slide_after_release.png` — single-marker slide evidence.
- `undo_interior_marker_failed.png`, `undo_end_extension_failed.png` — undo defect evidence.
- `reload_editor.png` — reload persistence and visible suggestion/beat mismatch.
- `results.json` — exact DOM positions/counts and backend state.
