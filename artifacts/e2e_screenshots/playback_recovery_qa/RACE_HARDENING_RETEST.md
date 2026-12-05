# Playback Recovery Race-Hardening Retest

**FAIL — actual recovery graph still starts after Stop.**

- Stop clicked `47.5ms` after rebuilding error, `83.3ms` before nominal deadline.
- Final UI stayed stopped at `00:00.00` and transient error cleared.
- However replacement `AudioContext id 3` was created at `3587.9ms`, and an `AudioBufferSourceNode.start` event occurred on that replacement context at `3678.2ms`. This is not harmless prewarm: it proves a real recovery source graph started after cancellation.
- Project switch: pass, zero replacement contexts, no stale error.
- Controlled unfreeze regression: pass, exactly one rebuild, source started on replacement context, playback reached `00:02.08` after one manual Play.
- Console/network: zero errors.

Evidence: `race_retest_results.json`, `race_stop_pending.png`, `race_project_switch.png`, `race_recovery.png`.
