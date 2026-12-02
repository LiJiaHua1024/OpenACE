# Task305 stale rendered-f0 retest

Result: PASS. Prior stale-render console-noise finding is fixed.

Reproduced prior scenario in visible production browser: rendered both active clips, deactivated clip2 through the real context menu, reloaded/revisited the stale vocal track.

- Stale warning remains visible.
- During stale reload there were zero `rendered-f0` requests.
- No `409` responses occurred in any phase.
- No console errors occurred.
- Fresh-render regression: after rendering active-only input, `rendered-f0` requests returned `200` repeatedly.
- Render exclusion regression remains correct: both-active RMS note1/note2 `0.21717/0.21717`; disabled-state RMS note1/note2 `0.21717/0.0`.

Artifacts: `results.json`, screenshots `00_render_both.png`, `01_deactivated.png`, `02_stale_reload.png`, `03_fresh_disabled_render.png`; recording `/home/ubuntu/screencasts/task305-stale-f0-retest/task305-stale-f0-retest-edited.mp4`.
