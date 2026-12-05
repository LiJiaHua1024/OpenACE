# Warp Marker Snap/Selection Tie-Fix Retest

Date: 2026-11-28  
Surface: visible Chrome through Python Playwright CDP, backend `127.0.0.1:8787`  
Grid: project BPM 120, PPQ 480, current UI grid division **8** (`snapGrid=60` ticks)  
Primary project: `project_7facaed1eb38` / `clip_03cc1758bf50`  
Crop regression project: `project_d0b99b684b59` / `clip_16c5ef9a5691`

## Verdict

The core marker snapping/selection implementation, including the exact half-grid tie fix, passes at the actual current grid division. However, the nonzero unwarped source-offset crop regression exposed a real post-first-proxy defect: the backend does not rebase `offset_ticks` from combined unwarped-trim+output-crop into independent output-crop units when the first proxy is rendered. Subsequent snapping then uses the wrong graph-origin phase and crop preservation corrupts duration.

## Pass evidence

- Exact half-grid interior drag now snaps upward exactly:
  - target `2.0833333333333335`
  - absolute position `2100` ticks
  - expected upward grid `2100` ticks
  - exact match.
- Ctrl/⌘ bypass works: target `2.1533332486602843`, not on the 60-tick lattice.
- Endpoint drag snaps exactly: absolute modulo `60` is effectively zero.
- Neighbor constraints:
  - right clamp `3.958333` <= limit `3.979`
  - independent fresh left clamp exactly `2.021`.
- Single-marker slide:
  - normal drag slide `0.083333`, lattice-aligned within rounding
  - Ctrl drag slide `0.143333`, deliberately unsnapped.
- Quantitative zoomed correctness at `1.3x`:
  - nominal `+0.1s` drag from target `2.0` snapped to `2.083333`
  - absolute modulo `60 = 0`, correct for the zoomed coordinate scale.
- Input-focus Delete noninterference:
  - Delete while editor input focused left marker count and render path unchanged.
- Selection regression:
  - single click produced one gold marker
  - Ctrl-click toggle produced two gold markers.
- Reload and playback completed; playback started without watchdog.
- Console errors and failed network responses: none in the snap/selection project.

## Defect: nonzero unwarped source-offset crop regression

Setup:

1. Trimmed unwarped clip start by a deliberately non-grid-aligned nominal `0.3s`:
   - actual `(start, offset, duration) = (389, 289, 7391)` ticks.
2. Enabled warp. Snapshot correctly preserved nonzero unwarped source state:
   - snapshot offset `289`
   - snapshot duration `7391`.
3. Added an independent output crop before first proxy render:
   - `(639, 539, 7141)`
   - here `offset=539` still means unwarped trim `289` + independent crop `250` because the path is still the unwarped source.
4. Dragged the endpoint. The pre-proxy frontend snap math was correct:
   - true graph origin should be `639 - 250 = 389` ticks
   - endpoint target `7.907291666666667`
   - `389 + target*960 = 7980`, exactly on the 60-tick lattice.

Failure after first proxy render:

- Backend left `offset_ticks=539` instead of rebasing it to the independent output crop `250` ticks.
- Correct expected output crop offset: `539 - 289 = 250` ticks.
- Because the proxy path differs from the snapshot path, frontend now interprets all `539` ticks as output crop and derives stale graph origin `100` rather than true `389`.
- A subsequent post-proxy interior drag landed exactly on the stale-origin lattice:
  - target `3.5208333333333335`
  - stale origin `100`: modulo `60 = 0`
  - correct origin `389`: modulo `60 = 49`
- Crop duration was corrupted by a mere interior insertion that should not change the graph end:
  - before `(639, 539, 7341)`
  - after `(639, 539, 7052)`
  - duration error `-289` ticks, exactly the unrebased unwarped trim amount.

This `-289` tick duration error is strong quantitative evidence that the unwarped media trim is leaking into output-crop math after first proxy rendering.

## Harness notes

- The prior `2100` tick “halfway” concern was a harness interpretation error: it assumed grid division 4 (`120` ticks), while the actual current UI grid division was 8 (`60` ticks), where `2100` is exactly on-grid.
- One attempted neighbor-left drag initially hit the adjacent marker because a prior right drag moved the marker within a few screen pixels of its neighbor. The valid fresh leftward test passed exactly.
- Zoomed testing must locate markers semantically because endpoints can be outside the zoomed viewport and DOM indexes shift.

## Artifacts

- `results.json`
- `01_half_grid_snap.png`
- `02_zoomed_snap.png`
- `03_selection_gold.png`
- `04_nonzero_offset_crop_snap.png`
- `05_postproxy_wrong_snap_phase.png`
- `neighbor_debug.png`

## Backend crop-offset fix retest addendum

After restarting the backend with the fix, the exact prior nonzero-offset scenario passes:

- unwarped trim `(389,289,7391)`; snapshot offset `289`
- preproxy combined state `(639,539,7141)`, where independent output crop is `250`
- first proxy rewrote state to `(639,250,7341)` — pure output crop exactly `250`
- interior insertion preserved `(639,250,7341)` exactly; prior `-289` duration error is gone
- subsequent snap target `3.5322916666666666` was exactly on the correct graph-origin lattice:
  - correct origin `389`: modulo `60 = 0`
  - stale origin `100`: modulo `60 = 11`

Zero-offset regression also passes when compared to its actual quantized preproxy crop: `(341,241,7639)` remained unchanged across interior insertion, and subsequent snapping remained lattice-correct. The zero-case nominal `.25s` drag quantized to `241` ticks rather than exactly `250`, so the meaningful regression assertion is exact preservation/rebasing of that actual crop, not hardcoded `250`.

Detailed machine results: `crop_offset_fix_results.json`.
