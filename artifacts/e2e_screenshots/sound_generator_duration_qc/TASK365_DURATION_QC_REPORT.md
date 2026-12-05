# Task365 Sound Generator exact-selection-duration micro-QC

Verdict: **no defect found in the exact duration-correction scope.** I did not modify implementation or git.

## Evidence summary

- Direct postprocess matrix: passed for 1.2s short and 4.0s long generated/reference-conditioned inputs fitted to 3.0s.
  - Neutral, loudness-only, +12st/x0.5, and -12st/x2 all produced exactly 72,000 frames at 24kHz.
  - Final 20 ms remained real nonzero audio in every case; no digital silence padding was detected.
  - Exact-duration +12st control also produced exactly 72,000 frames with nonzero head/tail.
- Loop seam/corruption probe: passed.
  - Neutral short-input loop matched exact input tiling with max difference `1.18e-07`.
  - `loop_seam_waveform.png` shows a continuous phase-aligned seam for the integer-cycle probe signal.
  - Long-input neutral trim matched the first 3.0s with max difference `1.18e-07`.
- End-to-end fixture service matrix: passed.
  - Short reference neutral and +12st/x0.5: exactly 72,000 frames, clip duration exactly 2880 ticks at 120 BPM.
  - Long reference neutral and -12st/x2: exactly 72,000 frames, clip duration exactly 2880 ticks.
  - Clip start remained exact at 960 ticks.
- Text2music regression: passed. Standalone text2music remained exactly 72,000 frames / 3.0s.
- Validation: passed. Too-short, too-long, and negative-start selections all raised `ValueError` loudly.
- Recovery: passed. Interrupted 3s reference-conditioned job with original reference deleted recovered and completed with exactly 72,000 frames and 2880 ticks while preserving +12st/x0.5.
- UI/CLI/docs truthfulness spot check: passed. No remaining Sound Generator claim that output merely approximates or inherits reference duration was found; README now states exact selection fitting.
- Independent focused regressions: passed.
  - `tests/test_sound_generator.py`: rc0, 4/4.
  - `tests/test_sound_generator_e2e.py`: rc0, 1/1.

## Files

- `t365_duration_postprocess_matrix.json`
- `t365_duration_service_probe.json`
- `loop_seam_waveform.png`
- `t365_duration_focused_backend.log`
- `t365_duration_focused_browser.log`
