# Single-Marker Warp Slide QA

Real-browser adversarial QA after rebuilding the frontend and restarting the fixture backend, using the transient-rich click fixture.

## Defects / red flags

- **Negative slide hides the only slide-capable start marker.** After sliding to `-0.501445s`, only one marker remained visible (the end marker at `100%`); the start marker was offscreen/hidden. A user cannot grab the lone start control again to slide back without Undo/Reset/API.
- **Negative slide does not materialize a pin when the first interior constraint is added.** Positive `+1.0s` slide correctly materialized `1.0→1.0`, but a supporting backend probe at `-0.5s` added the first interior marker and left only `0→0, 2→2, 8→8`; no signed pin at `-0.5` was preserved/materialized. This appears inconsistent with the unqualified “pin at slide position” contract.

## Passing evidence

Positive slide:

- UI drag produced `warp_slide_seconds=1.00289` (pixel quantization).
- Duration stayed exact `7680` ticks; proxy exact `8.0s`.
- Leading exposed edge was exactly silent (`max=0.0`).
- First transient expected `1.203098s`, measured `1.203083s` (`-0.015ms` error).
- Transient spacing remained `0.5s` within ±42µs, proving no pitch/time-stretch.
- Start marker visual position `12.5362%`, matching slide ratio `1.00289/8`.

Negative slide:

- UI drag produced `warp_slide_seconds=-0.501445`.
- Duration stayed exact `7680` ticks; proxy exact `8.0s`.
- First surviving transient expected `0.198763s`, measured `0.198750s` (`-0.013ms` error).
- Transient spacing remained `0.5s` within ±42µs.
- Trailing exposed edge was exactly silent (`max=0.0`).

Regression evidence:

- Undo restored positive state exactly; Redo restored negative state exactly.
- Reload persisted negative slide/path/duration exactly.
- After returning to positive slide, double-clicking to add the first interior marker materialized exact pin `1.0→1.0`; project JSON had four markers and slide metadata persisted.
- Further dragging the start endpoint was a no-op once the chain had interior constraints.
- Endpoint drag still worked sanely and changed duration truthfully; pin and slide metadata persisted.
- API and CLI multi-marker slide both rejected with `single-marker slide is only available before additional warp constraints are added`, with no mutation.
- Reset cleared slide to `0` and restored exactly two endpoint markers.
- One playback attempt started without watchdog.
- Console/failed network empty; backend scan clean; layout normal.

## Artifacts

- `warp_slide_results.json`
- `01_endpoint_only_warp.png` through `07_final_layout.png`
