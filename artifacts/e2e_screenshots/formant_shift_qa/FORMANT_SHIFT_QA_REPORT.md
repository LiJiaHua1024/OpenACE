# Formant Shift QA

Date: 2026-11-28

## Result

No product defects found in the independent formant-shift delta.

## Concise evidence

- Dedicated panel opened by double-click; `Formant ±st` control visible with the other editor controls.
- Applying `+4st` showed exact busy text `Shifting…`.
- Clip path changed to a new baked output: `/home/ubuntu/repos/OpenACE/data/uploads/clipproc_c3c557525211_formant_shift.wav`.
- Processing history exact: operation `formant_shift`, semitones `4.0`, pitch `preserved`, method `spectral-envelope`, source offset `0.0`, visible duration `4.0`.
- Original source media SHA remained unchanged: `a4b97611ae41b52406fb9ee7a9c6dc6e6a5e92c0cd79184ecaaafcdec004461e`.
- Duration unchanged exactly: `3840` ticks / `4.0s` / `96000` samples before and after.
- Quantitative independent-formant evidence:
  - spectral centroid rose from `1532.06 Hz` to `1902.33 Hz` (`1.242x`)
  - measured pitch stayed stable: `220.018 Hz` before vs `220.020 Hz` after
- Playback: first attempt hit the known transient startup watchdog after `0.01s`; retry played continuously from `00:00.00` to `00:01.32` with the transport in playing state. No backend error occurred.
- Invalid `0` and `12.5` both showed exact visible error `Enter a nonzero formant shift within ±12 semitones`; path and history remained unchanged.
- Undo restored exact original source path and empty history; redo restored the formant output; reload persisted the formant output/history/duration.
- Pitch-control regression passed: +2st busy text `Pitching…`, new `pitch_shift` history, duration unchanged, measured pitch rose from `220.020 Hz` to `246.975 Hz`; undo returned exactly to the formant output.
- Final runtime clean: console `[]`, page errors `[]`, failed network responses `[]`, layout exact `1280/1280`; backend log scan clean.

## Files

- `formant_stage1_results.json` — formant application, quantitative metrics, playback initial attempt, validation
- `formant_stage2_results.json` — playback retry, undo/redo/reload, pitch regression
- `formant_source.wav`, `formant_plus4_output.wav`, `pitch_plus2_regression_output.wav`
- Screenshots `01_formant_panel_open.png` through `09_final_runtime.png`
