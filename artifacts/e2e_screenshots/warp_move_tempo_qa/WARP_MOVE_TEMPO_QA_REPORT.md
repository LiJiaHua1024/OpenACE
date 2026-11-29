# Warp movement tempo-retargeting QA

Scope: uncommitted backend warp movement retargeting, tested in visible Chrome through real arrangement clip drags. Fresh deterministic project `project_2db6bead7d8f`: base 120 BPM, tempo point at tick 960 = 60 BPM, 3-second active-warp audio clip at tick 0 / duration 1920 ticks.

## Defect found

**FAIL — undo does not survive the autosave/server roundtrip.**

- Immediately after a real arrangement drag, the Undo toolbar button is enabled and immediate Ctrl+Z works before the debounced autosave.
- After waiting for autosave, Ctrl+Z no longer restores the prior position and both Undo/Redo controls are disabled.
- Confirmed with focus verification: `document.activeElement` was `BODY`, so this was not an input-focus harness artifact.
- Evidence: `undo_probe.png` shows the clip back at tick 0 with Undo disabled; `results.json.undo_focus_probe` and `undo_immediate_probe`.
- Likely mechanism from inspection, not a proven code diagnosis: the server-normalized project echo contains backend-retargeted warp state whose semantic signature is absent from `undoAncestry`, causing the project-updated handler to clear undo history.

## Passing assertions

- PASS — real browser drag moved the clip exactly to backend `start_ticks=960`.
- PASS — active warp end marker preserved musical target: `target_ticks=1920` remained stable.
- PASS — end marker output seconds retargeted from `3.0` to `4.0` after moving into the 60 BPM region.
- PASS — media proxy was re-rendered: duration changed `3.0s → 4.0s` and path changed to `clipproc_2686797ed89c_warp.wav`.
- PASS — dragging back to tick 0 reversed the warp: `target_seconds=3.0`, proxy duration `3.0s`, new reverse proxy path.
- PASS — `duration_ticks` stayed exactly `1920` in both positions.
- PASS — frozen unwarped source span stayed unchanged (`source_offset_seconds=0`, `visible_seconds=3`, offset/duration/fades unchanged).
- PASS — reload persistence: backend state remained tick 0 with `target_ticks=1920` after reload.
- PASS — playback smoke: transport toggled without errors.
- PASS — no duplicate clips/tracks observed during the tested flow.
- PASS — console/network clean during the primary run: zero console errors and zero failed responses.

## Screenshots

- `before.png` — initial clip at tick 0, 3-second proxy.
- `moved_960.png` — clip visibly moved across the tick-960 tempo boundary.
- `returned_0.png` — clip dragged back to tick 0.
- `reload.png` — reloaded final state.
- `undo_probe.png` — post-autosave undo-disabled defect evidence.
- `undo_immediate_probe.png` — immediate pre-save undo probe.

## Data

Full exact backend/media values and probe results are in `results.json`.
