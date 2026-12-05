# Warp-Aware Trim Integration QA

Real-browser adversarial QA after rebuilding frontend and explicitly restarting the correct backend.

## Defects / red flags

- **Warp marker editing after output cropping produced repeated HTTP 422 failures.** Three UI-driven warp POSTs failed; browser console/network captured the 422s. Endpoint target remained `8.0`, endpoint/graph-end-following behavior did not occur, and clean-console/network requirement failed.
- **Interior-marker coverage was incomplete/uncertain.** By the attempted edit stage only two endpoint markers were visible/present, so the intended nonidentity interior-marker preservation path was not fully exercised. This may be partly setup/race-related, but the visible UI outcome means the requested interior re-render coverage cannot be claimed.

## Passing/qualified evidence

- Unwarped trim regression: inward/outward start/end drags worked; observed arithmetic was within 1–2 ticks of expected pixel quantization, and two Undo actions restored exact original state.
- Active warp trim flags are visible (`1` start, `1` end).
- Zero-click on a trim flag was exactly no-op.
- Warped trim drags:
  - start inward `0.5s` produced `(481,481,7199)` versus ideal `(480,480,7200)` — within one tick/input quantization
  - start outward exactly `(240,240,7440)`
  - end inward `(240,240,6959)` versus ideal `(240,240,6960)` — within one tick/input quantization
  - end outward exactly `(240,240,7200)`
- Dimming elements appeared on both sides; flags aligned at `3.12501%` and `96.8753%` in the final cropped view.
- Undo/redo of the final end trim worked; reload preserved `(240,240,7200)` exactly.
- Rendered proxy graph remained full `8.0s` while independent crop stayed `(240,240,7200)` across the attempted render/edit path.
- Disable restored unwarped original media path, cropped offset `240`, duration `7440`.
- One playback attempt started without watchdog.
- Layout normal.

## Not fully tested

- Exact interior-marker crop survival.
- Fixed-crop behavior across successful endpoint-marker drags.
- Graph-end-following behavior across successful endpoint-marker drags.
- Slide/set-as-clip-start interactions.
These were blocked/invalidate by the repeated UI-driven 422 failures and uncertain interior-marker setup state.

## Artifacts

- `warp_trim_results.json`
- screenshots `01`–`06` in this directory
