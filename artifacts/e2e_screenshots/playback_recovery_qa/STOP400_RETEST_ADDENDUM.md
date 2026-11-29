# Playback Stop Cancellation Retest — 400ms Recovery Delay

## Verdict

**PASS.** The exact previously failing Stop-in-pending-window case is fixed in the current uncommitted revision.

Bundle verification: page used `assets/index-DTQQxQKi.js`, matching the current production build.

## Stop before deadline

Exact timestamps in page `performance.now()` milliseconds:

- Initial source start: `2672.3` on original context `id=2`
- Original output close/watchdog invalidation: `3429.3`
- Rebuilding error first detected by fast polling: `3473.9`
- Stop click: `3513.1`
  - `39.2ms` after detected error
  - `83.8ms` after output close
  - `316.2ms` before the nominal 400ms recovery deadline at `3829.3`
- Replacement `AudioContext` creates after close: `0`
- Replacement `AudioBufferSourceNode.start` events after close: `0`
- Evidence of multiple recovery timeouts: none; no recovery context/source appeared at all
- Final state: stopped at `00:00.00`, error cleared

## Controlled unfreeze auto-recovery regression

- Initial recovery-test context created: `6547.7` (`id=3`)
- Initial source start: `6626.7`
- Watchdog close: `7387.7`
- Controlled unfreeze: `7751.7`
- Exactly one replacement context created: `7792.1` (`id=4`), `404.4ms` after close
- Replacement source start: `7876.2`
- Final state: playing at `00:02.25`, no error

## Normal playback regression

- Unfrozen playback source started normally.
- Final state: playing at `00:01.96`, no error.

## Health

- Console errors: `0`
- Failed network responses: `0`

## Evidence

- `stop400_results.json`
- `stop400_before_deadline.png`
- `stop400_recovery_regression.png`
- `stop400_normal_playback.png`
- Recording: `/home/ubuntu/screencasts/playback-stop-cancel-400ms-retest/playback-stop-cancel-400ms-retest-edited.mp4`
