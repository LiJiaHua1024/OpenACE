# Audio Clip Editor Trim Flags QA

Real-browser adversarial QA after rebuilding/cache-busting the frontend and restarting the fixture backend.

## Defect

- **A simple no-drag click on a trim flag is not write-free and drifts the trim.** After disabling warp, the unwarped clip was exactly `start=720`, `offset=240`, `duration=6960`. One pointerdown/up on the visual center of the end flag, with no movement, changed duration to `6950` (`-10` ticks, about 10.4ms) after the deferred save. The same effect appeared in the main sequence as an `-8` tick drift. Dragging itself is internally accurate, but the initial pointerdown requantizes the trim position instead of treating a no-move click as a no-op.

## Passing evidence

- Initially trimmed clip (`offset 960`, visible source `1–6s`) showed the **full 8s source waveform**, not just the audible segment.
- Full-view dimming/flags were exact: start flag/dim `6.25002%` for source `0.5s` in the continuation state and end flag/dim `87.5002%` for source `7.0s`; after final trims they were `3.12501%` and `93.7503%` for source `0.25–7.5s`.
- Every real drag was transient-write-free while held: server clip arithmetic and `updated_at` remained unchanged during preview, then changed once after release.
- Drag arithmetic was exact once the pre-existing click drift is accounted for:
  - start inward `0.5→1.5s`: `960/480/6232 → 1920/1440/5272` (`start/offset/duration` ticks)
  - start outward `1.5→0.25s`: `1920/1440/5272 → 720/240/6472`
  - end inward to `6.0s`: duration `6472 → 5520`, start/offset unchanged
  - end outward to `7.5s`: duration `5520 → 6960`, start/offset unchanged
- Undo reverted the complete end-outward drag in one transaction (`6960 → 5520`); redo restored `6960` exactly.
- Reload persisted project trim arithmetic exactly; arrangement visually reflected the moved/resized clip.
- Zoomed/panned absolute-source alignment remained correct: beat positions max error about `0.062%` of panel width; visible start flag error about `0.062%`, subpixel-level. End flag correctly disappeared when outside the zoomed viewport.
- Playback started with no error banner; exact original media `upload_2dbf573a27ad_sync_offbar_clicks.wav` was fetched by the clip/media pipeline.
- Enabling warp hid both trim flags (`0` start/end flag nodes), avoiding fake warp-trim behavior.
- Warp/zoom regression passed: Ctrl-wheel zoom remained usable and an endpoint drag changed target `7.25 → 6.796875s` with exact proxy duration `6.796875s` and zero target/audio error.
- Console and failed-network lists were empty; backend scan clean; layout normal.

## Harness note

The first quantitative script completed trim/undo/reload visually but then hit a harness variable-name error before serializing results. A continuation run repeated the trim gestures quantitatively; this duplication is visible in the recording. This was not a product failure.

## Artifacts

- `trim_flags_results.json`
- `simple_click_drift_repro.json`
- `playback_test.json`
- numbered screenshots in this directory
