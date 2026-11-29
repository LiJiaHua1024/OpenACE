# Warp Editor Coordinate Fix QA

Tested in visible Chrome against the restarted local backend, using a 4s transient-click fixture. The primary clip was an active-warp rendered proxy cropped to a shorter visible output span, so editor waveform duration differed from visible clip duration. Interactions were performed through the real editor UI; backend state was polled after renders.

## Results

- **PASS — cropped zoom/pan interior drag:** at approximately `1.03–2.97s` view (`2.1×`), Ctrl-dragging the interior marker right by exactly 10% of the waveform width moved the held preview from `62.84%` to `72.89%`; backend target became `2.445635798s`, matching the expected `+~0.195s` cursor delta.
- **PASS — cropped zoom/pan double-click insertion:** double-click at waveform x `50%` inserted a marker at target `1.999988805s` and displayed it exactly at x `50%`.
- **PASS — cropped zoom/pan context insertion:** right-click at x `25%` and choosing **Insert warp marker** inserted target `1.508559025s`, displayed at x `24.7596%` in the same coordinate system.
- **PASS — end-marker render:** Ctrl-dragging the end marker left by 10% at 1× produced held target `3.598s`; backend rendered a proxy of duration `3.598083s` with end target `3.598079319s`.
- **PASS — uncropped regression:** in the ordinary uncropped fixture, x `50%` insertion landed exactly at `2.0s`; Ctrl-drag right by 10% produced target `2.401909343s` and stable x `60.0481%`.
- **PASS — console/network:** zero console errors and zero failed network responses.

No defect was proven in the coordinate fix.

## Key artifacts

- `prepared_cropped.png`
- `zoomed_panned_corrected.png`
- `interior_drag_held.png`
- `doubleclick_inserted.png`
- `context_menu_open.png`
- `context_inserted.png`
- `end_drag_held.png`
- `end_drag_after.png`
- `uncropped_insert.png`
- `uncropped_drag.png`
- `results.json`
