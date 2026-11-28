# Manual Clip BPM QA

Date: 2026-11-28
Surface: visible Chrome/Playwright, production frontend rebuilt, fixture backend restarted
Viewport: `1280x800`

## Result

No product defects found.

## Pass evidence

- BPM row was visible in the fixed arrangement context menu at initial open with the rest of the audio editor controls; menu scrollTop `0`.
- Valid decimal manual BPM `123.456` was accepted; arrangement badge visibly showed `123.5 BPM` and the value persisted after reload.
- Playback smoke completed after setting BPM; clip duration remained exact `2304` ticks and media file/path were unchanged.
- Valid edit to `98.765` was accepted and persisted as the prior value for validation tests.
- Invalid inputs all showed actionable error `BPM must be blank/cleared or a finite value between 30 and 300` and preserved `98.765`:
  - blank Set
  - `29.999`
  - `300.001`
  - typed `abc`/NaN-like text. Chrome's number input refused the text and left the field empty (`typed_value=""`), then Set still produced the same actionable validation error.
- Clear ultimately produced `analyzed_bpm=null`; redo after undo also exact `null`; final reload remained `null` and clip badge disappeared.
- Undo/redo was sensible: undo after clear restored `98.765`; redo cleared to `null`.
- Final duration exact `2304` ticks, unchanged from initial clip duration.
- Runtime clean: console `[]`, failed network responses `[]`, layout exact `1280/1280`, backend log scan clean.

## Harness note

The first automation pass crashed only because Playwright `fill('abc')` rejects input `type=number`. The test was resumed using real keyboard typing; this was a harness limitation, not a product defect.

## Artifacts

- Recording: `/home/ubuntu/screencasts/manual-clip-bpm-qa/manual-clip-bpm-qa-edited.mp4`
- Results: `manual_bpm_results.json`
- Screenshots: `01_initial_menu_bpm_row.png` through `08_final_no_bpm.png`
