# Shift-Stretch Fix Retest

Date: 2026-11-28

## Result

The two prior functional defects are fixed in this retest. No new functional product defect was found.

Residual implementation concern: cancellation still caused a timestamp-only project save (`updated_at` advanced) even though duration/path/history remained exactly at baseline. No transient preview duration ever reached the server, so this did not fail the stated acceptance behavior, but it means cancel is not completely write-free.

## Prior defect retest evidence

### Transient preview server save: fixed

- Baseline server duration/path/history: `3840` ticks, original upload, empty history.
- While Shift-drag preview was visibly shorter and mouse remained held for 1.1s, server still read exactly `3840` ticks, original path, empty history, unchanged baseline `updated_at`.
- After returning to original length and releasing, final server duration/path/history remained original/empty.
- Evidence: `shiftfix_cancel.json`, `fix_01_preview_never_saved_held.png`, `fix_02_after_cancel_no_server_write.png`.

### Silent processing failure: fixed

- Real fault injection made the source WAV unreadable during a Shift-drag; backend returned process `500`.
- Clip state remained unchanged: original path, `3840` ticks, empty history.
- Fixed red toast appeared while panel was closed: text `Internal Server Error`, position `fixed`, z-index `70`.
- Opening the panel preserved the same visible error inside the panel instead of clearing it.
- Evidence: `shiftfix_failure.json`, `fix_03_failure_toast_visible.png`, `fix_04_failure_error_preserved_in_panel.png`.

## Successful regression evidence

- Shift-drag shorter baked `3840 → 2880` ticks.
- Exact history `time_stretch`, factor `1.333333333`; output exact `72000` samples / `3.0s` at 24kHz.
- Panel updated exactly to `3.000s` and rendered 120 waveform bars.
- Undo restored exact original upload path, `3840` ticks, empty history.
- Shift-drag longer baked `3840 → 4800` ticks.
- Exact history `time_stretch`, factor `0.8`; output exact `120000` samples / `5.0s`.
- Reload persisted longer path, `4800` ticks, and history.
- Ordinary trim regression: unmodified right-edge drag trimmed `4800 → 4320`; over-extension clamped back to source-length `4800`; path/history unchanged.
- Source SHA remained unchanged after both baked operations.
- Successful-flow console/page errors/failed responses: `[]`; layout exact `1280/1280`. Backend log had no new errors after the intentional fault-injection traceback.

## New artifact files

- `shiftfix_cancel.json`
- `shiftfix_failure.json`
- `shiftfix_success.json`
- `fix_shorter_3s_time_stretch.wav`
- `fix_longer_5s_time_stretch.wav`
- `fix_01_preview_never_saved_held.png` through `fix_13_final_trim_runtime.png`
