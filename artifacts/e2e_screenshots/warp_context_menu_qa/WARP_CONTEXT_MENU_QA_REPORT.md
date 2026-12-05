# Warp Context Menu / Beat Suggestion QA

Real-browser adversarial QA after rebuilding/cache-busting the frontend and restarting the fixture backend.

## Defects / concerns

- **Endpoint protection defect:** right-clicking the end marker opens a menu that still contains `Delete warp marker` (`delete_count=1`). The backend removal path would protect the endpoint, but the UI incorrectly offers deletion for a protected endpoint. Interior-only delete actions should not be shown on endpoints.
- **Minor visual-density concern:** 16 persistent green beat-suggestion rings are shown at once, including positions that already have markers. They are small and understandable, but dense in the zoomed view and visually compete with warp markers/downbeats.

## Passing evidence

- Double-click creation no longer snaps to beats. Near beat `0.725333s`, a click intended at `0.75s` created `source=target=0.739884s` (within one screen-pixel quantization, and clearly not snapped); far click created `source=target=2.497110s` for intended `2.5s`.
- After dragging the far marker to target `2.998555s`, a zoomed/panned double-click inverse-mapped exactly through piecewise warp math: target `1.490064` ↔ source `1.323518`, matching the calculated inverse exactly.
- Beat suggestion insertion was exact: source `3.221333` mapped to target `3.6567840107668066`, matching piecewise warp math exactly. Re-clicking the same suggestion was a no-op (no duplicate/path churn).
- Right-click waveform menu appeared at the cursor without layout overflow; exact-position Insert created target `4.391039` and inverse source `4.029204`, matching math exactly.
- Menu dismissal by clicking elsewhere worked with zero marker mutation.
- Right-clicking an interior marker showed Delete; using it removed exactly that marker.
- Render/duration regression passed: proxy remained exact `8.0s` / `7680` ticks after editing.
- Reset all through the menu restored endpoint-only markers `0→0`, `8→8`.
- Undo restored the complete pre-reset six-marker state; reload persisted path/markers exactly.
- Console and failed network lists empty; backend scan clean; panel/menu layout remained usable.

## Harness note

The first quantitative script reached context insertion but then timed out because the endpoint was outside the zoomed viewport. The endpoint/delete/reset portion was continued after zooming out. Early operation evidence is preserved in processing history/screenshots; this was a harness issue, not a product failure.

## Artifacts

- `warp_context_continue_results.json`
- numbered screenshots in this directory
