# Trim-Flag Click-Drift Focused Retest

The original no-op click defect is fixed, but a small residual drag precision/coordinate defect remains.

## Fixed

- Simple click on start flag: exact zero mutation after 1.2s; clip fields and `updated_at` unchanged.
- Simple click on end flag: exact zero mutation after 1.2s; clip fields and `updated_at` unchanged.
- Console/network clean.

## Residual defect

Small real drags still land about one screen pixel off:

- Dragging end left by exactly 24 screen px at full 8s view should trim about `266` ticks.
- Actual trim was `275` ticks (`6950 → 6675`), an error of `+9` ticks (~9.4ms).
- A separate nominally 0.25s drag produced `6700` instead of exact expected `6710` ticks.
- The end flag's visual center measured around `891.844px` while its true full-view trim position was about `892.721px`, a roughly `0.88px` coordinate mismatch. The drag inherits approximately that offset.

Undo did restore the complete drag in one transaction. Thus the interaction is functional, but precision is not yet exact enough for sample/tick-critical audio trimming.

## Artifacts

- `click_drift_retest_results.json`
- `drag_precision.json`
- screenshots in this directory
