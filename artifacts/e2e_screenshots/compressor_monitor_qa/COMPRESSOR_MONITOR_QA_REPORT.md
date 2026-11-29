# Compressor Monitor QA Report — task 218

Tested current uncommitted production build in visible Chrome against the fixture-backed backend. No product code was modified. Audio testing used a generated loud sustained 440 Hz stereo fixture tone; input monitoring used Chrome fake microphone capture. This validates WebAudio/UI behavior only and makes no real-model quality claim.

## Defect found

**Minor visual defect — threshold-line numeric label is completely clipped.** The DOM contains the intended label (example `-18.0`, 18.859×10 px), but it is positioned entirely outside the input meter lane while the lane uses `overflow:hidden`; measured visible intersection area is `0px²`. The horizontal blue threshold line itself is visible and draggable, and the slider below shows the value, so this is cosmetic rather than function-blocking.

Evidence: `threshold_label_measurement.json`, `zoom_active_monitor.png`, `zoom_narrow_monitor.png`.

## Results

- PASS — normal/narrow layout: monitor width `205px` at 1400px viewport and `155px` at 1024px viewport; both 24×88px lanes positive-size; zero monitored-element overflow in either layout. Narrow screenshot visually shows both lanes/readouts usable without overlap.
- PASS — inactive before playback: input exactly `-∞`, GR exactly `-0.0dB`, both fills scaleY `0`; no fake motion.
- PASS — truthful loud playback: generated tone peak about `-1.94dBFS`; monitor showed input `-1.9dB`. At threshold `-42`, ratio `4`, attack `10ms`, release `150ms`, makeup `+3dB`, knee `12`, UI GR `-25.0dB`; actual `DynamicsCompressor.reduction` `-25.038dB`, closely matching semantics.
- PASS — exact playback node: threshold `-42`, ratio `4`, attack `0.010s`, release `0.150s`, knee `12`; exactly one compressor node during simple playback.
- PASS — stop cleanup: after stopping, input returned to `-∞`, GR `-0.0dB`, fills zero. Restart created exactly one compressor node, no duplicate stale playback node values.
- PASS — real downward/upward threshold drag during playback: down drag produced project/slider exactly `-48.0dB`; up drag produced exactly `-24.0dB`; screenshots captured while mouse was held. Rebuilt node after the upward drag was exactly threshold `-24`, ratio `4`, attack `0.010s`, release `0.150s`, knee `12`.
- PASS — undo/redo/reload: Ctrl+Z changed `-24 → -42` (pre-drag state), Ctrl+Y restored `-24`; backend JSON and post-reload state persisted `-24`.
- PASS — bypass/deactivate/re-enable: active meter initially `-1.9dB / -11.7dB GR`; bypass and deactivate both returned monitor to `-∞ / -0.0dB`; clean controlled reproduction confirmed re-enable restored live input/reduction.
- PASS — delete/re-add: deleting removed the monitor; adding a new Little Comp during playback restored live metering (`-1.9dB` input, `-6.9dB` GR at default `-18dB` threshold); stopping afterward returned to inactive.
- PASS — input monitoring: fake microphone chain created a live stream and compressor node (`threshold -18`, ratio `3`, attack `0.012s`, release `0.180s`, knee `12`); meter showed `-7.2dB` input and `-3.4dB` GR.
- PASS — master independence: corrected zero-start playback showed master meter `-2.3dB / -10.3dB GR` and track meter `-1.9dB / -11.7dB GR`; instrumentation showed two independent nodes, master `-30/2` reduction `-10.287dB` and track `-24/4` reduction `-11.721dB`.
- PASS — console/network health in the main instrumented pass: zero console errors and zero failed network responses.

## Harness corrections / caveats

- An initial re-enable false negative and initial zero-reduction master readings were caused by playback position reaching the end of the originally 4-second fixture. I regenerated a 15-second fixture, reset the playhead with the dedicated Stop control, and re-ran focused tests; clean reproductions passed.
- The main task-217 range-control precision technique (native input setter plus React events) was used only for exact slider setup. Threshold-line dragging, playback, bypass/deactivate/delete/re-add, input monitoring, master FX opening, reload, undo/redo, and stop/restart were real browser/UI interactions.
- Monitor/input gain-reduction meter absence was not treated as a defect per instruction; this test covered the implemented per-compressor input and GR monitor.

## Key artifacts

- Recording: `/home/ubuntu/screencasts/compressor-monitor-qa/compressor-monitor-qa-edited.mp4`
- Main results: `artifacts/e2e_screenshots/compressor_monitor_qa/results.json`
- Focused rebuild/undo/state results: `artifacts/e2e_screenshots/compressor_monitor_qa/focused_results.json`
- Re-add results: `artifacts/e2e_screenshots/compressor_monitor_qa/readd_results.json`
- Corrected master results: `artifacts/e2e_screenshots/compressor_monitor_qa/master_corrected_results.json`
- Threshold clipping measurement: `artifacts/e2e_screenshots/compressor_monitor_qa/threshold_label_measurement.json`
- Key screenshots: `03_playback_meter_active.png`, `10_focused_threshold_drag_held.png`, `15_readd_live_monitor_restored.png`, `16_master_meter_active_corrected.png`, `zoom_active_monitor.png`, `zoom_narrow_monitor.png`
