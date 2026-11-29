# Tempo Track Pre-Commit Browser QA

Visible production Chrome, production backend on `127.0.0.1:8787`, cache-busted built frontend. Existing arrangement fixture project was used so lane/arrangement alignment could be checked with real clips. No implementation files were modified.

## Verdict

**No concrete product defects found.**

Console errors: `0`; failed network responses: `0`.

## Exact interaction evidence

- Lane docking/order: tempo `y=58`, signature `y=113`, arrangement `y=167`; widths all `572px` in the tested layout.
- Click-created positive points exact:
  - tick `960`, BPM `140.0`, curve `linear`, `curve_mid_bpm=null`
  - tick `1920`, BPM `100.0`, curve `linear`, `curve_mid_bpm=null`
- Horizontal drag snapping: first point dragged right became exactly tick `1200`.
- Ctrl bypass snap: fresh drag became exactly tick `1264` (not a 120-tick grid multiple).
- Adjacent constraint:
  - normal far-right drag clamped exactly to tick `1800` before neighbor `1920`
  - Ctrl far-right drag clamped exactly to tick `1919`, still without crossing neighbor `1920`
- Double-click positive point deleted tick `1920`; double-clicking tick zero did not mutate project BPM (`120.0`).
- Right-click menu appeared correctly; typed BPM edit persisted exactly `95.0`; menu Delete removed the selected positive point.
- Linear midpoint curve handle drag wrote real `curve_mid_bpm=173.0` on endpoint tick `1920`; double-click reset it to `null`.
- Tempo Brush wrote dense real points: count `2 → 59`, dense spacing 30 ticks, all positive points `curve=linear`; one Ctrl+Z restored count to `2`, proving brush transaction grouping.
- Reload persistence exact: both points `[960@140 linear, 1920@100 linear]` survived reload unchanged.
- Display range popover:
  - min `50` committed by Enter
  - max `200` committed by blur
  - Auto removed both manual metadata keys
- Shared scroll/zoom: tempo and arrangement canvas pixel hashes both changed after normal wheel scrolling; arrangement changed again after Ctrl+wheel zoom.
- Shared playhead: corrected screenshot-pixel scan found the same peak columns `905/906` in tempo, signature, and arrangement.
- Signature regression after lane reordering: adding at the second measure boundary created zero-based `bar=1`; editing it persisted exactly `3/4`. Arrangement canvas remained interactive and pixel hash changed after clip/track click.

## Visual inspection

Reviewed high-resolution screenshots for lane docking, context menu, curved segment, dense brush stroke, display-range popover, and final signature/arrangement state. No overlapping critical controls, dead controls, corrupted rendering, or rough illegible UI was observed. The display-range popover intentionally overlays upward from the compact lane but remained readable and usable.

## Artifacts

- Recording: `/home/ubuntu/screencasts/tempo-track-precommit-qa/tempo-track-precommit-qa-edited.mp4`
- Results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/tempo_track_qa/results.json`
- Screenshots:
  - `01_lanes_docked.png`
  - `02_created_points.png`
  - `03_tempo_context_menu.png`
  - `04_curve_handle_dragged.png`
  - `05_tempo_brush_dense.png`
  - `06_display_range_popover.png`
  - `07_final_tempo_signature_arrangement.png`
