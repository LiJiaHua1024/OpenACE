# Input Monitoring Browser QA Report

Branch: `devin/1795696369-dynamic-expression`  
Project: `project_2186ceeb0548`  
Environment: visible production Chrome with controlled fake audioinput enumeration/getUserMedia instrumentation delegating to Chrome fake media capture.

## Verdict

No confirmed product defect in the input-monitoring implementation. All requested behavior passed. One harness mistake occurred during the first recording attempt: the vocal track was still selected, so pressing Rec started MIDI recording and produced the expected empty-MIDI toast. After selecting the audio track and repeating the test, real microphone recording while monitoring passed. This was not treated as a product defect.

## Quantitative results

### Initial state and default monitoring

- `In` initially inactive on audio strip: PASS
- vocal strip has no `In`: PASS
- audio/accompaniment strip has `In`: PASS
- first click activated monitor with no visible error: PASS
- captured default constraint exactly:
  ```json
  {"audio":{"echoCancellation":false,"noiseSuppression":false,"autoGainControl":false}}
  ```
- second click made button inactive: PASS
- fake stream track reached `readyState: "ended"`: PASS
- wrapped `MediaStreamTrack.stop()` was observed: PASS

### Routed input and route changes

- selecting `fake-mic-1` then enabling monitoring captured exactly:
  ```json
  {"audio":{"echoCancellation":false,"noiseSuppression":false,"autoGainControl":false,"deviceId":{"exact":"fake-mic-1"}}}
  ```
- changing the input selector while monitoring was active made the monitor inactive and ended the prior stream: PASS
- this proves it did not silently continue using the old input.

### Unavailable input

- after removing `fake-mic-1`, selector explicitly contained `Unavailable input`: PASS
- clicking `In` attempted the stored exact id rather than silently using another input: PASS
- visible per-strip error: `Requested device not found`
- button remained inactive: PASS
- stream count delta `0`; no leaked active stream: PASS
- narrow-width error/select/In button all remained inside the strip: PASS

### Mixer graph semantics

Instrumented page-level node creation observed the monitor graph's final gain/pan nodes; no product code was modified.

| Condition | Observed monitor gain/pan | Result |
|---|---:|---|
| Baseline track volume 0.8, master 1 | gain `0.8000000119` | PASS |
| Track mute | gain `0` | PASS |
| Unmute | gain `0.8000000119` | PASS |
| Master volume 0 | gain `0` | PASS |
| Master volume 1 | gain `0.8000000119` | PASS |
| Pan dragged right | pan `0.5` | PASS |
| Track volume dragged | gain `1.4199999571`, backend volume `1.42` | PASS |

### Reload safety

- monitor active before reload; after reload `In` inactive: PASS
- post-reload instrumentation recorded zero `getUserMedia` calls: PASS
- therefore reload did not auto-open the microphone.

### Recording while monitoring

- selected audio track; record button title was `Record microphone audio at the playhead — R`: PASS
- recording started while input monitor stayed active: PASS
- recording stopped without deadlock or duplicate obvious error: PASS
- monitor remained active afterward: PASS
- project clips increased `1 → 2`: PASS
- recording constraint was independently captured once: PASS
- resulting WAV: 1 channel, `44100 Hz`, `1.74 s`, finite, max `0.441498`, RMS `0.268764`: PASS

### Layout regression

- normal `1400x900`: no strip horizontal overflow; input selector/In controls inside strips: PASS
- narrow `1000x700`: no strip horizontal overflow; input selector/In/error controls inside strips: PASS
- vocal strip has no `In`: PASS

### Console/network

- console errors: `0`
- failed network responses: `0`

## Key evidence files

- `baseline_monitor_off.png`
- `monitor_default_active.png`
- `monitor_fake_input_active.png`
- `monitor_unavailable_error.png`
- `monitor_muted_gain_zero.png`
- `monitor_volume_pan_live.png`
- `reload_monitor_not_auto_open.png`
- `recording_audio_while_monitoring.png`
- `recording_after_stop_monitoring.png`
- `layout_normal.png`
- `layout_narrow.png`
- `layout_narrow_unavailable_error.png`
- `results.json`
