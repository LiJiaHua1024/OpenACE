# Task305 disabled-span stale-render gate QC

Result: PASS; no defects found in tested scope.

Visible production-browser QC on port `9051`, project `project_81675b2e74d5`, two separated clips/notes. A both-active fixture render was created, clip2 was deactivated through the real context menu, and no re-render was performed before playback/export verification.

## Playback instrumentation

Live WebAudio instrumentation monkey-patched `AudioParam.linearRampToValueAtTime`, `setValueAtTime`, and `AudioContext.createBufferSource` before pressing Play.

Initial disabled-span playback created one buffer source and scheduled clear click-free gate automation. Relevant ordered calls around the disabled clip span (`1680–2640` ticks = `1.75–2.75s` at 120bpm) included:

- ramp to `1` at clock `1.76522` (just before mute)
- ramp to `0.0001` at `1.77322`
- ramp to `0.0001` at `1.78122`
- ramp to `0.0001` at `2.76522`
- ramp to `1` at `2.77322`

These are exactly consistent with 8ms boundary ramps and near-zero gain inside the disabled span. Reactivating clip2 while playback was active increased buffer-source creation count `1 → 2`, proving the playback graph rebuilt during playback; no additional low-gain mute ramps were scheduled after reactivation.

Instrumentation boundary: this proves scheduled WebAudio automation/source reconstruction, not audibly recorded output through the OS audio device.

## Master export without re-rendering

Direct real backend `/export/wav` artifacts were analyzed with soundfile:

- Disabled-state export using stale both-active whole-track render:
  - active note1 RMS `0.18770`
  - disabled note2 RMS exactly `0.0`
- After reactivation, still without re-rendering:
  - note1 RMS `0.18770`
  - note2 RMS `0.18770`

## Other checks

- Loudness meter and pause-state UI showed normal playback running.
- Disabled clip visually grayed; stale warning remained before reactivation.
- No console errors.
- 1100px document overflow `0`; visual layout clean.

Artifacts: `results.json`, `export_disabled.wav`, `export_restored.wav`, screenshots `00_render_both.png` through `04_layout_1100.png`; recording `/home/ubuntu/screencasts/task305-disabled-gate-qc/task305-disabled-gate-qc-edited.mp4`.
