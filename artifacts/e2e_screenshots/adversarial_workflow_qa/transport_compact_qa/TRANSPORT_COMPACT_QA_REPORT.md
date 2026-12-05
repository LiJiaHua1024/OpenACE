# Transport Compact Layout QA

## Verdict

**FAIL — the compact-layout fix is incomplete.**

At exact `1272×837`, geometry and click behavior now pass: every direct transport child is inside the viewport, horizontal overflow is zero, and abbreviated controls perform real actions. However, visual inspection exposed a remaining compact-label defect: several original labels are still rendered at nonzero font size in addition to their `data-short` pseudo-label, producing duplicated/garbled text such as `LpLo`, `FlwF`, `MetM`, and `KeysKey`.

The normal `1400×900` regression also fails: full-label transport content still extends beyond the viewport.

## Exact 1272×837 measurements

- Horizontal overflow: `scrollWidth - clientWidth = 0`
- Direct children beyond viewport: `0`
- Direct-child overlaps: `0`
- Time-signature right edge: `1114.484px`
- Import MIDI right edge: `1169px`
- Import USTX right edge: `1217px`
- Import Audio right edge: `1265px`
- All are `<=1272px`

## Compact visual-label defect

Computed styles show original text is not fully hidden:

| control | short label | computed original font size | width |
|---|---|---:|---:|
| Loop | `Lp` | `10px` | `30px` |
| Follow | `Flw` | `10px` | `30px` |
| Metro | `Met` | `10px` | `30px` |
| Keys | `Keys` | `9px` | `40px` |

Because the pseudo-label is also rendered, the visible result is duplicated/garbled rather than a truthful compact abbreviation. See `zoom_compact_1272_initial.png`.

## Click/action verification at 1272×837

All passed:

- Loop, Follow, Metro, Mix, Keys toggle state changed
- Project manager opened
- New project created a different project id
- Time signature changed backend state to `3/4`
- MIDI, USTX, and Audio controls opened file choosers; valid files were supplied
- Console errors: `0`
- Failed network responses: `0`

## 1400×900 regression failure

Clean full-label measurement at `1400×900`:

- horizontal overflow: `184px`
- time-signature right edge: `1401.266px`
- Import MIDI right edge: `1459.109px`
- Import USTX right edge: `1516.953px`
- Import audio right edge: `1574.797px`

Thus the compact breakpoint/full-label regression is still wrong at 1400px: full labels are shown but do not fit.

## Evidence

- `compact_1272_initial.png`
- `zoom_compact_1272_initial.png`
- `compact_project_manager_open.png`
- `compact_1272_after_clicks.png`
- `normal_1400_full_labels.png`
- `normal_1400_clean_full_labels.png`
- `zoom_normal_1400_clean_full_labels.png`
- `results.json`
- Recording: `/home/ubuntu/screencasts/transport-compact-qa/transport-compact-qa-edited.mp4`
