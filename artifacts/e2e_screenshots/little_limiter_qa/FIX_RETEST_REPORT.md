# Little Limiter Narrow-Layout Fix Retest

Focused retest of the narrow FX-drawer overflow defect in the current uncommitted production build. Cache-busted visible Chrome, project `project_cb3f79acb11b`. No product code modified.

## Result

**PASS — the horizontal overflow defect is fixed. No regression was found in the focused scope.**

## Exact container measurements

| element | normal client/scroll | narrow client/scroll |
|---|---:|---:|
| drawer | `241/241` | `191/191` |
| chain | `221/221` | `171/171` |
| chip | `219/219` | `169/169` |
| chip head | `205/205` | `155/155` |
| limiter band | `205/205` | `155/155` |

Horizontal overflow is therefore exactly `0px` for drawer/chain/chip/head/limiter band at both widths.

## Controls and add row

- Normal limiter range widths: `123px` for all four controls.
- Narrow limiter range widths: `73px` for all four controls.
- All Gain/Ceiling/Attack/Release rows visible with zero row-level overflow.
- All six add buttons visible at both widths (`107px` normal, `82px` narrow).
- Keyboard usability at narrow passed exactly: Ceiling `-0.3 → -0.4 → -0.3`, with backend JSON matching both states.
- The chip title is intentionally truncated at narrow width (`L…`); this does not create container overflow. The Release label's intrinsic text width is visible in the screenshot and likewise does not create row/container overflow.

## Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Recording: `/home/ubuntu/screencasts/little-limiter-layout-retest/little-limiter-layout-retest-edited.mp4`
- Results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/fix_retest_results.json`
- Screenshots:
  - `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/fix_retest_normal.png`
  - `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/fix_retest_narrow.png`
  - `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/little_limiter_qa/fix_retest_controls_usable.png`
