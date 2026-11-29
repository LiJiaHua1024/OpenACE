# Warp movement undo-fix retest

Scope: focused retest of the uncommitted frontend undo-ancestry/signature fix. Backend restarted, frontend cache-busted, fresh duplicated nonlinear-tempo project `project_ad33fa3b2353`. Real visible-Chrome arrangement drags were used; no implementation was modified.

Fixture: base 120 BPM with a step tempo point at tick 960 = 60 BPM; active-warp clip initially at tick 0, duration 1920 ticks, end warp marker `source_seconds=3`, `target_seconds=3`, `target_ticks=1920`, proxy length 3 seconds.

## Result

All requested acceptance checks passed. The prior post-autosave undo defect did not reproduce.

## Assertions

- PASS — immediate undo regression: after a real drag, Undo was enabled before autosave and immediate Ctrl+Z restored the tick-zero state.
- PASS — post-autosave move: after the debounced save/server echo, backend `start_ticks` was exactly 960.
- PASS — warp retargeting after move: end marker stayed at `target_ticks=1920` while `target_seconds` became exactly `4.0`.
- PASS — proxy re-render after move: proxy path changed and duration became exactly 4.0 seconds.
- PASS — critical undo acceptance: Undo remained enabled after autosave/server echo.
- PASS — post-echo Ctrl+Z restored clip position to tick 0.
- PASS — undo reversal re-rendered/retargeted back to `target_seconds=3.0` and a 3.0-second proxy.
- PASS — Redo was enabled after undo; Ctrl+Shift+Z restored tick 960.
- PASS — redo retargeting restored `target_seconds=4.0` and a 4.0-second proxy while `target_ticks=1920` stayed stable.
- PASS — `duration_ticks` stayed exactly 1920 throughout.
- PASS — frozen unwarped source span stayed unchanged.
- PASS — playback smoke completed without errors.
- PASS — reload persistence: redone tick-960 / 4-second proxy state survived reload.
- PASS — console/network: zero console errors and zero failed network responses.

## Key evidence

- `undo_fix_moved_after_echo.png` — clip at tick 960 after save/server echo with Undo still enabled.
- `undo_fix_after_undo.png` — clip restored to tick 0 after post-echo Ctrl+Z.
- `undo_fix_after_redo.png` — clip restored to tick 960 after redo.
- `undo_fix_reload.png` — persisted reloaded state.
- `undo_fix_results.json` — exact backend positions, markers, proxy paths/durations, control states, console/network capture.
