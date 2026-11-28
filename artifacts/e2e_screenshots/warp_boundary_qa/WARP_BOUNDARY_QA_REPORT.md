# Boundary-Changing Warp QA

Real-browser QA on a fresh analyzed transient-rich click clip after rebuilding/cache-busting the frontend and restarting the fixture backend.

## Result

No blocking functional defect was found. One minor endpoint-usability concern remains: the end marker at the right edge is half-clipped and its effective hit target is narrow. `elementFromPoint` showed only roughly four inside pixels/pseudo-element area (`dx=-3..0`) hit the marker; one pixel farther right hit the waveform/editor instead. The marker is visually understandable as a cyan diamond/line and dragging works, but the edge hit target is easy to miss.

## Passing evidence

- Real UI Analyze BPM produced transient/downbeat metadata; Warp enabled successfully.
- Added interior identity marker at source/target `4.0s`.
- Dragged end marker shorter: target `8.0 → 6.0s`; arrangement duration exact `7680 → 5760` ticks; proxy exact `144000` samples / `6.0s`.
- Dragged end marker longer beyond the panel edge: target `6.0 → 9.0s`; duration exact `5760 → 8640` ticks; proxy exact `216000` samples / `9.0s`.
- Input span remained complete unwarped `0 → 8s`; only output endpoint target changed.
- Piecewise transient mapping measured correctly:
  - shorter expected `[1.216, 3.221333, 4.6133335, 5.6053335]`; measured errors `[-15.9ms, -21.2ms, +0.5ms, +9.8ms]`, amplitudes `[0.800, 0.800, 0.379, 0.363]`
  - longer expected `[1.216, 3.221333, 5.53333375, 8.01333375]`; measured errors `[-15.9ms, -21.2ms, -40.6ms, -20.2ms]`, amplitudes `[0.800, 0.800, 0.606, 0.622]`
- No rounding drift: output lengths exactly matched endpoint target seconds at 24kHz. Long-output final silence is expected because the source click content ends before the input endpoint.
- Undo restored the shorter `5760`-tick state; redo restored exact longer path/markers/`8640` ticks.
- Reload persisted exact long-warp path/duration/markers.
- Playback once produced no watchdog/error and the exact current proxy was requested under `/uploads/`.
- Disable restored exact original unwarped path and `7680` ticks while preserving markers.
- Re-enable + Reset active returned endpoint markers `0→0`, `8→8`, exact `7680` ticks / `8.0s`, while remaining an active warped proxy.
- Sync to Project after reset still worked, producing expected downbeat markers `1.216→1.5`, `3.221333→3.5`, `5.226667→5.5`, `7.210667→7.5`, endpoint `8→8`, with no error.
- Console errors and failed network responses empty; backend scan clean. Layout normal (`panel 720x300`, controls `694x79`), no overflow.

## Harness note

The first automated drag aimed at the geometric center/right edge and did not hit the marker. This exposed the narrow-hit-target usability concern above; using the visible inside portion of the marker then worked consistently.

## Artifacts

- `warp_boundary_results.json`
- `01_analyzed.png` through `11_sync_after_boundary_reset.png`
