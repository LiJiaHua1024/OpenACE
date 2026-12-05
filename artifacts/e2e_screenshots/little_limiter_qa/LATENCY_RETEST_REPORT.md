# Little Limiter Latency Regression Retest

Focused retest of the optimized limiter worklet, sample-quantized compensation latency, and FX truth-note layout in cache-busted visible production Chrome. No product code modified.

## Result

**PASS — all focused regression checks passed. Console/network clean.**

## Independent OfflineAudioContext DSP at 44.1kHz

- Quiet gain-0 transparency: exact max diff `0`
- First input nonzero sample `1`, first output nonzero sample `222`
- Delay exactly `221 samples = 5.011337868480726ms`
- Hot gain `12dB`, ceiling `-6dB`:
  - output peak `0.5011872053146362`
  - linear ceiling `0.5011872336272722`
  - excess `-2.831263601343892e-08`
- Release persistence:
  - baseline probe RMS `0.14075213958828323`
  - early probe RMS `0.07560155100053109`
  - late probe RMS `0.09696598547222919`
  - early/late ratio `0.7796708364520586`

This validates that the ceiling-comparison optimization did not change DSP semantics.

## Real-app playback compensation latency

- Actual app `AudioContext.sampleRate`: `44100`
- JS `Math.round(44100 * 0.005) / 44100`: `221/44100 = 0.005011337868480726s`
- Measured unlimited-track compensation DelayNode: `0.00501133780926466s`
- Difference: `5.921606607839358e-11s` — within floating precision
- Exactly one `openace-limiter` worklet
- Exactly one compensation DelayNode total; wiring showed it on the unlimited chain (`gain → delay → gain`), not the limited chain (`gain → openace-limiter → gain`)

Harness note: the first evaluation mistakenly used Python `round()`, whose banker rounding produced 220 samples. The correct JavaScript `Math.round(220.5)` is 221; after correcting that harness error, the implementation matches exactly.

## FX truth note layout

- Normal drawer `241/241` client/scroll width; truth note `221/221`
- Narrow drawer `191/191` client/scroll width; truth note `171/171`
- Text includes `nominal 5ms lookahead (quantized to whole samples) with exact delay compensation`
- Truth note is fully within the drawer and readable when scrolled into view at narrow width

![Truth note narrow](latency_retest_truth_note_scrolled.png)

## Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Recording: `/home/ubuntu/screencasts/little-limiter-latency-retest/little-limiter-latency-retest-edited.mp4`
- Results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/latency_retest_results.json`
- Screenshots: `latency_retest_truth_normal.png`, `latency_retest_truth_narrow.png`, `latency_retest_truth_note_scrolled.png`
