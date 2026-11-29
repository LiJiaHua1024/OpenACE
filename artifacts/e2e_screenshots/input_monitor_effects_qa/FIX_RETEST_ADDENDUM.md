# Input Monitoring + EQ3 Fix Retest Addendum

## Verdict

**PASS for the task-215 root-cause fix.** Live input-monitor chains now rebuild correctly while the same monitor stream remains active.

**Separate FAIL remains for responsive FX layout.** At `1024×768`, EQ gain sliders collapse to `0px` width and a real mouse drag jumps the value incorrectly to `-24 dB`. At `1400×900`, the same controls are cramped but usable (`50px` wide; drag changes value in the correct direction).

## Exact rebuild evidence

The test began with monitoring active and no effects:

- `getUserMedia` count: `1`
- biquads: `0`
- connects: `4`
- direct `MediaStreamSource → gain`: `true`
- stream: `live`

All subsequent operations kept the same stream live and added zero extra `getUserMedia` calls.

| operation | Δ biquads | Δ connects | Δ disconnects | result |
|---|---:|---:|---:|---|
| add first EQ | +3 | +4 | +1 | PASS — default chain created |
| edit mid frequency to 1200Hz | +3 | +4 | +4 | PASS — peaking `1200Hz / 0dB / Q0.9` exact |
| edit mid Q to 1.3 | +3 | +4 | +4 | PASS — peaking `1200Hz / 0dB / Q1.3` exact |
| edit mid gain to +8dB | +3 | +4 | +4 | PASS — peaking `1200Hz / +8dB / Q1.3` exact |
| bypass | 0 | +1 | +4 | PASS — final connect direct source→gain |
| unbypass | +3 | +4 | +1 | PASS — exact active chain restored |
| deactivate | 0 | +1 | +4 | PASS — final connect direct source→gain |
| reactivate | +3 | +4 | +1 | PASS — exact active chain restored |
| add second EQ | +6 | +7 | +4 | PASS — two serial EQ chains created |
| edit second gain to +6dB | +6 | +7 | +7 | PASS — peaking order `+8dB, +6dB` before reorder |
| move second EQ earlier | +6 | +7 | +7 | PASS — peaking order `+6dB, +8dB`; project JSON same order |
| delete one EQ | +3 | +4 | +7 | PASS — one-chain live rebuild |
| delete final EQ | 0 | +1 | +4 | PASS — final connect direct source→gain |

Final state after delete-all:

- project effects: `[]`
- final connect: `MediaStreamSource id1 → gain id2`
- stream: `live`
- total `getUserMedia` count: still `1`
- console errors: `0`
- failed network responses: `0`

The disconnect counts are expected: single-effect rebuilds disconnect source plus three old effect nodes; two-effect rebuilds disconnect source plus six old effect nodes. When bypassed/deactivated, the prior graph has no effect nodes, so reactivation only disconnects the direct source connection.

Exact serialized connect evidence after reorder was `source1 → node36 → node37 → node38 → node39 → node40 → node41 → gain2`. Nodes 36/39 were lowshelves, 37/40 were peaking filters (`+6dB` then `+8dB`), and 38/41 were highshelves, proving both series connectivity and effect order. After deleting one effect the chain was `source1 → node42 → node43 → node44 → gain2`; after deleting all effects it was `source1 → gain2`.

## Layout investigation

Measured mid-gain range geometry:

| viewport | drawer width | gain range width | real drag result | interpretation |
|---|---:|---:|---|---|
| `1400×900` | `253px` | `50px` | `0 → +24dB` after +18px drag | cramped/sensitive but directionally usable |
| `1024×768` | `203px` | `0px` | `0 → -24dB` after +18px drag | real responsive layout defect |

At `1024×768`, the visible control is effectively only a knob/value with no horizontal track. A positive real drag jumped to the minimum rather than increasing. This is not merely cramped; it is a genuine narrow-width layout defect.

## Evidence files

- `retest_no_eq_direct.png`
- `retest_eq_edited_live_chain.png`
- `retest_two_eq_before_reorder.png`
- `retest_two_eq_reordered_live_chain.png`
- `retest_delete_all_direct.png`
- `retest_gain_width_1400x900.png`
- `retest_gain_width_1024x768.png`
- `retest_final_monitor_off.png`
- `results.json`
