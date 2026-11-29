# Little Limiter QA Report

Tested current uncommitted OpenACE in visible production Chrome against the restarted local production backend, using a generated hot stereo sine fixture and fake microphone input. No product code was modified. Project `project_cb3f79acb11b`; full measurements in `results.json`.

## Result

**One real defect remains: narrow mixer FX drawer horizontal overflow. All limiter DSP, compensation, integration, monitoring, input-monitor, master-independence, and export checks passed. Console/network were clean.**

## Confirmed defect: narrow FX drawer horizontal overflow

At 1024×768:

- drawer `clientWidth=191`, `scrollWidth=197`
- `.mixer-fx-chain` `clientWidth=171`, `scrollWidth=187`
- `.fx-chip` `clientWidth=169`, `scrollWidth=186`
- `.fx-chip-head` `clientWidth=155`, `scrollWidth=179`
- limiter band `clientWidth=155`, `scrollWidth=165`

The limiter controls mostly remained visible, but the drawer genuinely scrolls horizontally, violating the no-overflow acceptance criterion. Normal width had `241/241` and zero overflow.

![Narrow overflow](zoom_narrow_overflow.png)

## Passed evidence

### UI controls, wiring, persistence, undo/reload, reorder

- `+ Limiter` present and added a real `little_limiter` effect.
- Exact controls found: Gain `0–24`, Ceiling `-12–0`, Attack `0.1–30ms`, Release `10–1000ms`.
- UI edits persisted exactly: Gain `12dB`, Ceiling `-6dB`, Attack `5ms`, Release `200ms`.
- Isolated undo/redo for Release passed `200 ↔ 400ms`; reload persisted the edited settings.
- Reorder with EQ passed exactly: `eq3 → little_limiter`.
- Bypass/deactivate removed the track limiter worklet; unbypass/reactivate restored it; delete removed it; re-add restored exactly one limiter in a fresh playback graph.

### Playback graph and truthful monitor

Playback with one limited and one unlimited track:

- exactly one `openace-limiter` AudioWorkletNode on the track chains
- processor options exactly `gain_db=12`, `ceiling_db=-6`, `attack_ms=5`, `release_ms=200`, `lookahead_ms=5`
- exactly one compensation DelayNode, delay `0.004999999888s`
- no second 5ms delay on the limited track
- wiring evidence: limited chain `gain → openace-limiter → analyser` and `openace-limiter → gain`; unlimited chain `gain → delay → gain`
- worklet meter reached `reductionDb=5.602214dB`, `outputPeak=0.50118723` (the `-6dB` ceiling)
- canvas hash changed during playback; visible monitor showed animated output/GR history

![Playback monitor](zoom_playback_limiter_monitor.png)

### Master independence and input monitoring

- Track + master limiter playback produced exactly two `openace-limiter` worklets.
- Master limiter did not add track compensation: still exactly one `0.005s` track DelayNode.
- Input monitor on limited track: exactly one limiter worklet and no compensation delay.
- Input monitor on unlimited track: zero limiter worklets and exactly one `0.005s` compensation DelayNode.

### Independent OfflineAudioContext DSP

Using `/limiter-worklet.js` from the app origin:

- quiet gain-0 transparency exact: max diff `0`
- measured delay `221 samples = 5.011337868ms` at 44.1kHz
- hot gain `12dB`, ceiling `-6dB`: output peak `0.5011872053` versus ceiling `0.5011872336`; excess `-2.831e-08`
- release persistence: probe RMS early `0.0756016`, late `0.0969660`, baseline `0.140752`; early/late `0.77967`, proving reduction persisted and recovered rather than reopening immediately

### Backend stem export truth

Range export `0–1920` ticks through `/api/projects/{id}/export/stems`:

- limited stem peak `0.5011872053` at 48kHz, within ceiling `0.5011872336`
- unlimited stem peak `0.2399940491`
- limited/unlimited peak ratio about `2.088`
- files saved as `01_Limited_Hot.wav`, `02_Unlimited_Hot.wav`, and `export_stems.zip`

### Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Recording: `/home/ubuntu/screencasts/little-limiter-qa/little-limiter-qa-edited.mp4`
- Results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/results.json`
- Screenshots/WAVs/ZIP: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/`

## Narrow-layout fix retest update

The narrow overflow defect was retested after the CSS fix and now passes: drawer `191/191`, chain `171/171`, chip `169/169`, head `155/155`, and limiter band `155/155` client/scroll width at 1024×768. Controls remained visible/keyboard-usable and console/network stayed clean. See `FIX_RETEST_REPORT.md`.

## Latency regression retest update

Focused post-QA regression retest passed: optimized OfflineAudioContext DSP unchanged, playback compensation matched exact `221/44100` sample-quantized latency within `5.92e-11s`, and the updated truth note fit normal/narrow layouts. See `LATENCY_RETEST_REPORT.md`.

## Dynamic input-monitor compensation retest update

Focused project-wide monitor rebuild retest passed: active monitor compensation matched exact quantized latency, disappeared after the other track limiter was bypassed with direct source-to-gain rebuild evidence, then reappeared correctly after unbypass. See `DYNAMIC_COMP_RETEST_REPORT.md`.
