# Transport Compact Layout QA — Retest 2

## Verdict

**PASS for the requested transport-layout scope.** The second fix resolves both prior defects: compact labels are now visually clean, and the normal 1400px layout fits without overflow.

## Exact geometry

### 1272×837 compact viewport

- Horizontal overflow: `0px`
- Direct children beyond viewport: `0`
- Direct-child overlaps: `0`
- Time-signature right edge: `1059.656px`, width `48px`
- Import MIDI right edge: `1169px`, width `42px`
- Import USTX right edge: `1217px`, width `42px`
- Import Audio right edge: `1265px`, width `42px`

Compact label computed styles:

| control | original font size | pseudo label | width |
|---|---:|---|---:|
| Loop | `0px` | `Lp` | `30px` |
| Follow | `0px` | `Flw` | `30px` |
| Metro | `0px` | `Met` | `30px` |
| Mix | `0px` | `Mix` | `30px` |
| Keys | `0px` | `Keys` | `40px` |
| MIDI/USTX/Audio imports | `0px` | exact short labels | `42px` each |

Visual crop confirms no duplicated/garbled labels.

### 1400×900 normal viewport

- Horizontal overflow: `0px`
- Direct children beyond viewport: `0`
- Direct-child overlaps: `0`
- Time-signature right edge: `1249px`, width `50px`
- Import MIDI right edge: `1297px`, width `42px`
- Import USTX right edge: `1345px`, width `42px`
- Import Audio right edge: `1393px`, width `42px`

Main controls keep full labels at 1400px: Loop, Follow, Metro, Mix, Keys. Imports are compact as permitted.

## Interaction verification on a fresh clean project

All passed:

- Loop/Follow/Metro/Mix/Keys state toggles changed
- Project manager opened
- New project creation worked
- Time signature selection persisted to backend as `3/4`
- MIDI/USTX/Audio labels opened file choosers and accepted valid files
- Console errors: `0`
- Failed network responses: `0`

## Secondary observation outside the layout fix

The previously created adversarial workflow project currently fails an unchanged backend PUT with `422 {"detail":"note '你' has no vowel phoneme"}`. This caused an initial time-signature probe on that pre-existing project to fail, but the same control passes cleanly on a fresh project. This appears unrelated to the transport CSS fix and should be triaged separately if unexpected.

## Evidence

- Recording: `/home/ubuntu/screencasts/transport-compact-qa-retest2/transport-compact-qa-retest2-edited.mp4`
- Measurements: `results_retest2.json`
- Clean interaction results: `clean_clicks_retest2.json`
- `retest2_compact_1272_clean.png`
- `retest2_zoom_compact_1272.png`
- `retest2_normal_1400_clean.png`
- `retest2_zoom_normal_1400.png`
- `retest2_clean_project_manager.png`
- `retest2_clean_after_clicks.png`
