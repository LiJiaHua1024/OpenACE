# Compressor threshold-label retest

Focused retest of the single task-218 visual defect in the current uncommitted production build. No product code modified.

Result: **PASS**.

- Normal 1400px viewport: label `-24.0`, `19.6875×9px`, fully inside input lane, visible intersection `177.1875px²` (was `0px²`), GR-lane overlap `0px²`.
- Narrow 1024px viewport: same visible intersection `177.1875px²`, fully inside lane, GR-lane overlap `0px²`.
- Visual review: compact dark label is legible in both normal and narrow zoomed screenshots and does not materially overlap GR lane/readouts.
- One real held drag moved threshold from `-24.0` to exactly `-30.0`; label updated to `-30.0`, lane/line moved, backend project threshold exactly `-30.0`.
- Console errors: `0`; failed network responses: `0`.

Artifacts:
- `results.json`
- `01_normal_label.png`, `01_normal_label_zoom.png`
- `02_drag_held.png`
- `03_narrow_label.png`, `03_narrow_label_zoom.png`
- Recording: `/home/ubuntu/screencasts/compressor-label-retest/compressor-label-retest-edited.mp4`
