# De-Esser threshold binding retest

Focused retest in current uncommitted production build. No product code modified.

Result: **PASS — defect fixed.**

- Initial De-Esser backend threshold `-42.0dB`; visible label exactly `-42.0`.
- Line position ratio from lane top `0.67276`; expected for `-42dB` approximately `0.700`, within tolerance and far from the old fallback `-18dB` position. Post-fix visual review confirms correct lower placement.
- One real small drag moved from the visible `-42` line to exact backend `-47.0dB`; label/position updated to `-47.0` (`ratioTop 0.75426`). No jump toward `-18`.
- Undo restored backend/label exactly `-42.0`.
- Little Compressor regression: own threshold `-24.0` label and correct position (`ratioTop 0.37962`).
- Console errors `0`; failed network responses `0`.

Artifacts: `results.json`, `01_deesser_line_before.png`, `02_small_drag_held.png`, `03_deesser_line_after_drag.png`, `04_compressor_regression.png`, zoom crops. Recording: `/home/ubuntu/screencasts/deesser-threshold-retest/deesser-threshold-retest-edited.mp4`.
