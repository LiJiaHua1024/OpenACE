# Task-208 Per-Track Audio Input Selection QA

## Verdict

All requested checks passed in visible Chrome against the restarted backend and cache-busted production frontend. No product defect was confirmed.

Environment note: initial recording attempts were harness/environment-blocked by microphone permission state plus leaked fake-media probe streams in the reused Chrome instance. After a clean Chrome relaunch with the same fake media capture device, the unchanged production code passed system-default, exact-device, unavailable-device, persistence, layout, and console/network checks.

## Quantitative evidence

### Enumeration and selectors

- Vocal strip input selector count: `0`
- BGM strip selector counts: `1`, `1`
- Options: `['System default', 'Fake USB Mic', 'Microphone 2']`
- Checks: `{'vocal_no_selector': True, 'two_bgm_selectors': True, 'labels_and_fallback': True}`

### Per-track persistence / undo / reload

- Independent selection metadata: `{'track_1968180e-0a3': 'fake-mic-1', 'track_eebf02b3-3ef': 'fake-mic-2'}`
- Undo metadata: `{'track_1968180e-0a3': 'fake-mic-1'}`
- Redo metadata: `{'track_1968180e-0a3': 'fake-mic-1', 'track_eebf02b3-3ef': 'fake-mic-2'}`
- Reload metadata: `{'track_1968180e-0a3': 'fake-mic-1', 'track_eebf02b3-3ef': 'fake-mic-2'}`
- Checks: `{'independent_exact': True, 'undo_removes_second': True, 'redo_restores': True, 'reload_persists': True}`

### System default recording

- Captured constraints: `{'audio': {'echoCancellation': True, 'noiseSuppression': True, 'autoGainControl': True}}`
- Enum count before/after permission refresh: `1 -> 2`
- Clip start/duration: `0` / `1037` ticks
- WAV analysis: `{'sr': 44100, 'channels': 1, 'duration': 1.0799773242630386, 'max': 0.450958251953125, 'finite': True}`
- Checks: `{'deviceId_omitted': True, 'core_constraints': True, 'valid_audio': True, 'labels_refreshed_after_permission': True}`

### Exact fake input recording

- Captured constraints: `{'audio': {'echoCancellation': True, 'noiseSuppression': True, 'autoGainControl': True, 'deviceId': {'exact': 'fake-mic-1'}}}`
- Clip start/duration: `378` / `922` ticks
- WAV analysis: `{'sr': 44100, 'channels': 1, 'duration': 0.9599773242630385, 'max': 0.450958251953125, 'finite': True}`
- Checks: `{'exact_deviceId': True, 'core_constraints': True, 'valid_audio': True}`

### Unavailable input behavior

- Options after device removal: `['System default', 'Microphone 1', 'Unavailable input']`
- Selected persisted missing value: `fake-mic-1`
- Latest captured constraint: `{'audio': {'echoCancellation': True, 'noiseSuppression': True, 'autoGainControl': True, 'deviceId': {'exact': 'fake-mic-1'}}}`
- Visible error: `Record failed`; visible `True`; box `{'x': 913.671875, 'y': 47, 'width': 78.328125, 'height': 22}`
- Clips before/after failed recording: `2 -> 2`
- Record button after failure: `● Rec`, disabled `False`
- Restored options after devicechange: `['System default', 'Fake USB Mic', 'Microphone 2']`
- Checks: `{'unavailable_option_explicit': True, 'devicechange_enumerated': True, 'rejection_exact_missing_device': True, 'visible_bounded_error': True, 'no_clip_created': True, 'no_stuck_mic_button': True, 'restores_labels': True, 'layout_normal_no_select_clipping': True, 'layout_narrow_no_select_clipping': True}`

### Layout / cleanliness

- Normal input select widths: scroll/client `[(146, 146), (146, 146)]`
- Narrow input select widths: scroll/client `[(146, 146), (146, 146)]`
- Console errors: `0`
- Failed network responses: `0`

## Artifact index

- `input_selection_two_tracks.png` — labeled/fallback per-track selectors
- `input_selection_reload.png` — persisted selections after reload
- `recording_system_default_clip.png` — system-default recording result
- `recording_fake_input_clip.png` — exact fake-device recording result
- `unavailable_input_visible_error.png` — explicit unavailable input and bounded visible failure
- `mixer_input_layout_normal.png`, `mixer_input_layout_narrow.png` — layout checks
- `results.json` — complete machine-readable measurements
