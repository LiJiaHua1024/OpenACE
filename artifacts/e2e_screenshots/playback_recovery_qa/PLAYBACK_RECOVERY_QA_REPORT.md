# Playback Output-Clock Auto-Recovery QA

## Verdict

Core watchdog/auto-recovery behavior passes, including the persistent-freeze negative case. **Cancellation is incomplete:** project switching cancels the pending retry, but the visible Stop control does not. A project switch also leaves the stale “rebuilding” error visible even though recovery was canceled.

All media was fixture-backed existing rendered audio; this test says nothing about model quality.

## Instrumentation

Before reload, `BaseAudioContext.prototype.currentTime` was monkeypatched so every real `AudioContext` clock could be frozen at its first observed value and later unfrozen. The patched constructor recorded context creation/close events. DOM samples recorded playhead, playing state, error text, context clocks/states every 20ms.

## 1. Frozen clock, controlled unfreeze — PASS

- Playback became active `494ms` after the single manual Play click.
- Watchdog fired `806.9ms` after playback became active.
- No fake pre-stall playhead progression: maximum pre-stall time `0.00s`.
- First output close: `1.169s` after click.
- Exactly one replacement context creation: `1.386s` after click (`~217ms` after close, including the intended ~180ms recovery delay plus scheduling).
- Controlled unfreeze: `1.510s` after click.
- Transient rebuilding error cleared: `1.510s` after click.
- Playhead progression resumed: first `>0.08s` sample at `1.552s` after click.
- Final state without a second press: playing, readout `00:03.68`.

Evidence: `retest_01_transient_rebuilding.png`, `retest_02_recovered_playing.png`.

## 2. Persistent freeze — PASS

- Playback became active `583ms` after click.
- First watchdog fired `787.7ms` after playback became active.
- First close `1.321s` after click; exactly one recovery create `1.530s` after click.
- Recovered/frozen context closed again `2.368s` after click.
- Explicit stalled-again error appeared at `2.452s` after click.
- Exactly one automatic retry: one create after first close; no endless restart loop.
- Final state: stopped, playhead frozen at `00:00.00`, explicit error:
  `Audio output clock stalled again after automatic recovery; playback was stopped instead of pretending transport time was advancing. Press Play to try a new output engine.`

Evidence: `retest_03_persistent_stalled_again.png`.

## 3. Cancellation — FAIL / partial

### Project switching — PASS with instrumentation caveat

A real Playwright `select_option` took too long to fit the 180ms pending window, so the final project-switch cancellation check used an instrumented DOM change event on the visible project selector:

- Error detected `1.120s` after Play.
- Instrumented project switch dispatched `31.6ms` after the error and `114ms` before the recovery timer deadline.
- No replacement `AudioContext` was created after dispatch.
- Playback remained stopped in the switched project.

Evidence: `cancel_project_switch_instrumented.png`, `switch_instrumented_results.json`.

**Secondary defect:** the switched project still displays the stale transient error `Audio output clock stalled; rebuilding the audio engine once automatically…` even though rebuilding was canceled.

### Stop during pending recovery — FAIL

Using the visible Stop button:

- Stop was clicked `38.4ms` after the rebuilding error appeared and about `97ms` before the recovery timer deadline.
- Despite that, a replacement `AudioContext` was created `148.4ms` after the Stop click.
- This proves the pending automatic recovery still fired after Stop.

This is a real cancellation defect. The exact “manual pause” case is structurally ambiguous in the current UI because the watchdog sets `playing=false` before the pending window, so the transport no longer exposes a pause state during most of that window. The play-toggle cancellation branch exists in code, but a real user mostly sees Stop/play rather than pause while recovery is pending.

Evidence: `retest_04_stop_pending.png`, `cancel_transport_toggle_300ms.png`, `cancel_results.json`.

## 4. Normal playback and loop regression — PASS

- Unfrozen playback first progressed `617ms` after Play.
- Playback remained active and reached roughly `00:01.26` in the final regression screenshot.
- Loop toggle on/off class states changed correctly.
- Controlled clean run had zero console errors and zero failed network responses.

Note: an earlier pass inherited a `409` from opening the older adversarial vocal project before the dedicated fixture project was selected. The final fixture-only cancellation run had zero console/network errors; this 409 was not part of the playback recovery path.

## Artifact index

- `results_corrected.json` — main scenario timings/events/checks
- `cancel_results.json` — visible-control cancellation probe
- `switch_instrumented_results.json` — exact project-switch cancellation proof
- `retest_01_transient_rebuilding.png`
- `retest_02_recovered_playing.png`
- `retest_03_persistent_stalled_again.png`
- `retest_04_stop_pending.png`
- `cancel_project_switch_instrumented.png`
- `retest_06_normal_playback.png`
- Recording: `/home/ubuntu/screencasts/playback-recovery-qa/playback-recovery-qa-edited.mp4`
