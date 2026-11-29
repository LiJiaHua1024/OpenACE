# EQ Gain Layout Fix Retest Addendum

## Verdict

**PASS — the narrow FX-drawer gain-layout defect is fixed at the requested viewport.**

All requested runtime assertions passed at exact `1024×768`, and the normal `1400×900` regression also passed. The live input-monitor EQ chain still rebuilt and matched the edited active EQ.

## Exact measurements

### 1024×768

- Drawer width: `203px`; inner client width: `191px`
- Low gain range: `77.59375 × 16px`
- Mid gain range: `77.59375 × 16px`
- High gain range: `77.59375 × 16px`
- dB readouts: exactly `42px` wide
- Frequency inputs: `70px` wide and enabled
- Q input: `70px` wide and enabled
- Controls outside drawer: `0`
- Leaf-control overlaps: `0`
- Horizontal overflow: none (`scrollWidth 191`, `clientWidth 191`)

Real mouse interaction on mid gain:

- before drag: `0.0dB`
- positive 8px drag: `+6.2dB`
- result: gain increased in the correct direction
- double-click after drag: exactly `0.0dB`

Frequency/Q interaction:

- mid frequency edited to `1300Hz`
- mid Q edited to `1.4`
- project JSON persisted both exactly

### 1400×900 regression

- Drawer width: `253px`; inner client width: `241px`
- Low/mid/high gain ranges: `127.59375px` wide
- dB readouts: exactly `42px`
- no overlap or overflow

### Live input-monitor chain regression

Monitoring was enabled before inserting/editing the EQ. Adding the EQ produced the expected rebuild delta:

- `+3` biquads
- `+4` connects
- `+1` disconnect
- zero additional `getUserMedia` calls

After the frequency/Q edit, the newest live chain was exactly:

| node | type | frequency | gain | Q |
|---|---|---:|---:|---:|
| 33 | lowshelf | 200Hz | 0dB | 1 |
| 34 | peaking | 1300Hz | 0dB | 1.4 |
| 35 | highshelf | 6000Hz | 0dB | 1 |

Console errors: `0`; failed network responses: `0`.

## Caveat / implementation inconsistency

Runtime behavior now passes because wrapping gives the ranges enough flex-basis width. However, computed `min-width` still reports `0px`: the older later rule `.fx-gain-row input[type="range"] { min-width: 0; }` overrides the new `min-width: 72px` rule. This did not cause a runtime failure in the tested layouts, but it is inconsistent with the stated fix and leaves the behavior dependent on flex wrapping rather than an enforced minimum.

## Evidence files

- `layoutfix_1024_before_drag.png`
- `layoutfix_1024_after_positive_drag.png`
- `layoutfix_1024_after_doubleclick_reset.png`
- `layoutfix_1024_final.png`
- `layoutfix_1400_regression.png`
- `results.json`
