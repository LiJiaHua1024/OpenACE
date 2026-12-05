# Little Limiter Dynamic Input-Monitor Compensation Retest

Focused browser regression test of project-wide input-monitor effect rebuild signatures. Visible cache-busted production Chrome, fake USB microphone monitoring on the unlimited track. No product code modified.

## Result

**PASS — all focused checks passed. Console/network clean.**

## Exact measurements

AudioContext sample rate: `44100` Hz  
Expected sample-quantized latency: `round(44100 * 0.005) / 44100 = 221 / 44100 = 0.005011337868480726s` (`5.011337868480726ms`)

### Initial state: other track has active limiter

- Compensation DelayNodes on monitored unlimited chain: `1`
- Measured delay: `0.00501133780926466s`
- Difference from exact expected: `5.921606607839358e-11s`
- Monitored-chain `openace-limiter` worklets: `0`
- Wiring: `MediaStreamAudioSourceNode → delay → gain`

### While monitoring remains active: bypass other track's limiter

- Backend state after bypass: limiter `[active=true, bypassed=true]`
- Rebuild evidence: exactly `1` new graph connection, direct `MediaStreamAudioSourceNode → gain`
- New compensation DelayNodes: `0`
- Monitored-chain `openace-limiter` worklets: `0`
- Monitoring remained active: `true`

This proves the stale 5ms compensation delay was removed rather than retained.

### While monitoring remains active: unbypass other track's limiter

- Backend state after unbypass: limiter `[active=true, bypassed=false]`
- Rebuild evidence: new chain wiring `MediaStreamAudioSourceNode → delay → gain`
- New compensation DelayNodes: `1`
- Measured delay: `0.00501133780926466s`
- Difference from exact expected: `5.921606607839358e-11s`
- Monitored-chain `openace-limiter` worklets: `0`
- Monitoring remained active: `true`

## Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Results: `dynamic_comp_retest_results.json`
- Screenshots: `dynamic_comp_retest_initial.png`, `dynamic_comp_retest_bypassed.png`, `dynamic_comp_retest_restored.png`
- Recording: `/home/ubuntu/screencasts/little-limiter-dynamic-comp-retest/little-limiter-dynamic-comp-retest-edited.mp4`

![Restored monitor compensation](dynamic_comp_retest_restored.png)
