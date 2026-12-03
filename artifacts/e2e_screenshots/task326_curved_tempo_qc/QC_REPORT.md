# Task326 curved-tempo clip-local rendering QC

Independent fixture-backend/visible-browser QC. No implementation files were modified.

## Confirmed defect

### TASK326-QC1 — frontend expanded-curved hash does not match backend, so fresh curved independent provenance is falsely treated as stale (medium)

Evidence:

- Backend clip-local render and backend independent rendered-F0 both work in the curved disabled-clip state: `/rendered-f0` returned HTTP 200 with `source=fresh-independent-clip-f0`.
- In the same state after a clean reload, the frontend still showed `input: selected vocal render`; Vocal2BGM, instrument-layer, extract-stem, and cover were all disabled.
- Direct execution of the compiled frontend hash logic against the saved project produced active clip hash `b8c1e63bea9a47b7`, while backend provenance was `c1480434366f5d0d`.
- Likely root cause: JavaScript `toFixed(9)` and Python `f"{value:.9f}"` round exact half-decimal float strings differently for expanded curve BPMs. Examples: Python canonical `117.700195312` versus JavaScript `117.700195313`.

Impact: divisible curved clip-local rendering itself works, but curved independent playback/generation freshness is inconsistent across backend/frontend. Users are incorrectly asked to rerender and cannot access independent generation inputs.

## Passing coverage

- Divisible curved span 1920 rendered clip-locally: `completed; clip-local 2 clip(s), 0 cache reuse(s)`, `vocal_render_mode=clip_local`.
- Exact arrangement timing passed: expected second onset `3.133054s`, measured `3.134958s`, delta `+0.001904s`.
- Editing only the second lyric rerendered with `clip-local 2 clip(s), 1 cache reuse(s)`; first cache path unchanged, second path changed and revision incremented.
- Visible undo/redo survived render adoption: undo restored `呀`, redo restored `喂`.
- Reload retained clip-local provenance.
- Non-divisible curved span 480 still used whole-track fallback: final message plain `completed`, `vocal_render_mode=whole_track`, no per-clip provenance.
- Narrow layout overflow exactly `0`; final clean reload had no console/page/network failures.

Harness note: an early `/api/jobs` abort was caused by double-navigation setup; final clean single reload was error-free.
