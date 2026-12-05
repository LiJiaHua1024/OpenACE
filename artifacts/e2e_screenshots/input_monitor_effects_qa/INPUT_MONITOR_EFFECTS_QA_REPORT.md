# Input Monitoring + EQ3 Live Chain QA Report

## Verdict

**FAIL — live monitor-chain rebuild is broken when track inserts change while input monitoring remains active.**

The monitor graph is created correctly when monitoring is started after an EQ already exists, and no-EQ monitoring correctly uses a direct source→gain path. However, adding/editing/bypassing/deactivating/reordering/deleting EQ3 inserts while monitoring is active does not rebuild the live WebAudio graph. Project JSON updates correctly, no additional `getUserMedia` call occurs, and the stream remains live, but the audible monitor chain remains stale until monitoring is toggled off/on.

## Quantitative evidence

### 1. Exact input constraints

Captured constraint for routed monitoring:

```json
{"audio":{"echoCancellation":false,"noiseSuppression":false,"autoGainControl":false,"deviceId":{"exact":"fake-mic-1"}}}
```

### 2. No-EQ direct regression

With no track effects:

- biquad count: `0`
- connect count: `4`
- direct `MediaStreamSource → gain` connection: present
- result: **PASS**

### 3. Creation-time EQ chain

After an exact EQ3 chip was present and monitoring was restarted, created filters were exactly:

| node | type | frequency | gain | Q |
|---|---|---:|---:|---:|
| 10 | lowshelf | 200 Hz | 0 dB | 1 |
| 11 | peaking | 1000 Hz | +8 dB | 1 |
| 12 | highshelf | 6000 Hz | 0 dB | 1 |

Series checks:

- source→lowshelf: `true`
- lowshelf→peaking: `true`
- peaking→highshelf: `true`
- highshelf→gain: `true`
- downstream gain→panner→analyser→destination: present
- result: **PASS for fresh monitor start**

### 4. Live edit while monitoring stays active — defect proof

Before adding the EQ while monitoring was already active:

- constraints count: `1`
- biquad count: `0`
- connect count: `4`
- disconnect count: `0`

After adding/editing the EQ in project state to exactly `1000 Hz / +8.0 dB / Q 1.0`:

- constraints count: `1` — no extra `getUserMedia`, as desired
- biquad count: `0` — **unchanged, defective**
- connect count: `4` — **unchanged, defective**
- disconnect count: `0` — **unchanged, defective**
- project JSON correctly contained active/unbypassed EQ3 at `1000 Hz / +8.0 dB / Q 1.0`

Thus the live monitor graph remained the old direct no-EQ graph even though the project insert chain changed.

### 5. Other live operations

The broader run showed the same stale-graph behavior for:

- frequency/gain/Q edit: `rebuilt_exact=false`
- bypass: `bypass_direct=false`
- unbypass: `unbypass_rebuild=false`
- reorder/add second EQ: expected six filters, observed three old filters; `six_filters=false`
- deactivate/delete all: project effects became `[]`, but the old biquad chain remained connected; `delete_all_direct=false`

For these operations, stream state stayed live and no additional getUserMedia call occurred.

### 6. Mixer semantics

Measured monitor gain/pan values:

- track volume/pan edit: graph gain `0.81`, pan `0.01`
- mute: graph gain `0`
- master volume `0`: project master `0`, graph gain `0`
- master volume `2` while track volume `0.81`: graph gain `1.62` (`0.81 × 2`)
- track volume `2` while master `2`: graph gain `4` (`2 × 2`)

Result: **PASS**. One scripted boolean for master restore was false only because the assertion compared against project state after a later track-volume edit; the raw measured values above are exactly correct.

### 7. Cleanup

- toggle off: button inactive, stream `active=false`, audio track `readyState=ended`
- input-route change while active: monitor inactive, old stream ended
- observed stop count: `2`
- result: **PASS**

### 8. Console/network

- console errors: `0`
- failed network responses: `0`
- result: **PASS**

## Additional visual/layout observation

The EQ gain range controls render extremely narrow/zero-width inside the docked FX drawer in this layout (the mid gain range had a zero-width bounding box in DOM inspection), making precise visual adjustment poor even though keyboard interaction can still change values. This is secondary to the chain-rebuild defect.

## Evidence files

- `no_eq_direct_monitor.png`
- `effect_edit_while_monitoring_no_rebuild.png`
- `effect_chain_after_monitor_restart.png`
- `monitor_eq_initial_chain.png`
- `monitor_two_eq_reordered.png`
- `monitor_effects_removed_direct.png`
- `monitor_cleanup_reroute.png`
- `master_volume_monitor_semantics.png`
- `final_monitor_off_cleanup.png`
- `results.json`
