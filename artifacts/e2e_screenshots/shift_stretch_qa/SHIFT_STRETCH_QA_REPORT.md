# Shift-Stretch QA

Date: 2026-11-28

## Defects found

### 1. Transient Shift-stretch preview is saved to the server while the mouse is still held

Repro:

1. Hold Shift and drag the right edge of an arrangement audio clip shorter.
2. Keep the mouse button held for about one second.
3. Read the project through the API before releasing.

Observed while still holding: server-side clip duration was already the transient preview `2880` ticks instead of original `3840`; path/history were still unchanged. The server log also shows ordinary project `PUT`s before the later process request. Returning the edge to the original position and releasing correctly restored final state, but the preview had still been written to the server during the gesture, contrary to the requested no-accidental-preview-save behavior.

Evidence: `shift_cancel_results.json`, `01_cancel_preview_held.png`, `02_after_cancel.png`.

### 2. A real time-stretch processing failure is silent to the user

Fault injection: during a real Shift-drag, the source WAV was made unreadable before release and then restored. The backend returned a real 500 from the process endpoint. Final clip state correctly remained unchanged (`4800` ticks, same path, one prior history item), but no error was visible in the arrangement. Opening the dedicated panel did not show the error either; the open path clears the latent error state. The user receives no actionable feedback that the stretch failed.

Evidence: `shift_failure_results.json`, `14_after_induced_stretch_failure.png`, `15_latent_failure_error_in_panel.png`.

## Concise pass evidence

- Shift-drag shorter by exactly 64px at 32px/beat baked `3840 → 2880` ticks.
- Exact history: `operation=time_stretch`, `tempo_factor=1.333333333`, `visible_seconds=4`.
- Shorter output media exact `72000` samples / `3.0s` at 24kHz; original source SHA unchanged.
- Dedicated panel updated to `3.000s` and rendered 120 waveform bars.
- Undo after shorter stretch restored exact original path, `3840` ticks, and empty history.
- Shift-drag longer baked `3840 → 4800` ticks.
- Exact history: `operation=time_stretch`, `tempo_factor=0.8`, `visible_seconds=4`.
- Longer output media exact `120000` samples / `5.0s`; original source SHA unchanged.
- Reload persisted longer output path, `4800` ticks, and processing history.
- Ordinary unmodified right-edge drag trimmed `4800 → 4320` ticks without changing path/history.
- Ordinary re-extension beyond the 5s processed source clamped back to `4800` ticks; no time-stretch history added.
- Cancelled Shift-drag final state matched baseline exactly.
- Final normal reload: console `[]`, page errors `[]`, failed responses `[]`, backend log clean apart from the intentionally induced fault-injection traceback, layout exact `1280/1280`.

## Artifact index

- `shift_cancel_results.json`
- `shift_shorter_results.json`
- `shift_longer_results.json`
- `shift_trim_results.json`
- `shift_failure_results.json`
- `shift_final_clean.json`
- `shorter_3s_time_stretch.wav`
- `longer_5s_time_stretch.wav`
- Screenshots `01_cancel_preview_held.png` through `16_final_clean_runtime.png`
