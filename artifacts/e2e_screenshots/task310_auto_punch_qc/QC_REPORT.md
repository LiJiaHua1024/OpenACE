# Task310 automatic audio punch recording QC

## Confirmed defect

### TASK310-D1 — Recording preferences popover is invisible and not truly usable (high severity)

Visible screenshot inspection showed that clicking `Rec⚙` creates the preferences popover in the DOM but does not display it. The popover bounds were `x=562.5,y=57,w=265,h=362.7`, while the transport bar itself is only 50px high. Computed transport overflow is `overflow-x:auto; overflow-y:auto`; because horizontal scrolling is enabled, the vertically absolutely positioned popover is clipped. In addition, `document.elementFromPoint()` inside the supposed popover hit `recording-prefs-backdrop`, not the popover/control. A real mouse click at the Auto punch checkbox center closed the popover through the backdrop and left `openace_record_auto_punch` unchanged.

Consequence: a real user cannot visibly discover or operate the Auto punch preference through the intended UI. The functional punch tests below were still executed after setting/toggling the preference through DOM/browser state, but that does not mitigate the user-facing access defect.

Evidence:
- `11_recording_prefs_visual.png`
- `12_prefs_invisible_after_real_click.png`

## Functional punch results

All functional assertions passed once Auto punch was enabled through browser state:

- Preference persistence: passed. `openace_record_auto_punch` remained `on` across reload and the checkbox state read back as checked.
- Missing loop range: passed. Exact validation error `Automatic punch recording requires a valid loop range`; zero `getUserMedia` calls; recording did not start.
- Inverted invalid loop range `3840→1920`: passed with the same exact validation error; zero `getUserMedia` calls.
- Playhead after punch-out: passed. At 4.37s, exact validation error `Move the playhead before the punch-out locator to use automatic punch recording`; zero `getUserMedia` calls.
- Main loop-enabled punch `1920–3840` at 120 BPM: passed. Capture started at 0.01s, before punch-in; elapsed capture display reached 3.2s before automatic stop.
- Automatic punch-out: passed. Capture stopped while playback remained active; transport continued moving from 3.44s to 3.68s after looping.
- Imported punch clip: passed. Clip start exactly `1920`; real WAV duration `1.95998s` at 44.1kHz mono. The roughly 4s capture produced a roughly 2s file, proving pre-punch audio was excluded.
- Manual early stop: passed. Capture and playback both stopped. Because this stop occurred before punch-in, the UI truthfully reported `recording stopped before the punch-in range` in the error tooltip.
- Latency compensation ordering: passed with instrumentation. A 100ms setting trimmed exactly 4410 frames at 44.1kHz before punch cropping, and the crop frames matched the imported WAV. Output still started at tick `1920`. The fake-microphone output was 1.68s because the encoded fake capture itself was shorter than the ideal timer duration plus trim; this is noted as test-environment timing variance, not a defect.
- Console/page/network: passed in validation, main, and latency probes; zero console errors, zero page errors, zero network 4xx/5xx.
- Document overflow: passed (`0`), but the preferences clipping defect above is a layout defect.

## Key artifacts

- `main_results.json`
- `validation_results.json`
- `latency_results.json`
- `main_punch.wav`
- `latency_punch.wav`
- `07_capture_stopped_playback_continues.png`
- `09_imported_punch_clip.png`
- `10_manual_early_stop.png`
- `13_latency_compensated_punch.png`
