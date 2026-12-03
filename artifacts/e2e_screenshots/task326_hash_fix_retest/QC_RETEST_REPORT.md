# Task326 hash-fix retest

Independent fixture-backend/visible-browser retest. No implementation files were modified.

## Result: TASK326-QC1 is not fixed

The same curved disabled-clip scenario still mismatches:

- compiled frontend hash: `b8c1e63bea9a47b7`
- backend provenance/spec hash: `c1480434366f5d0d`
- compiled `hasFreshIndependentVocalRender`: `false`
- backend `/rendered-f0`: HTTP 200, `fresh-independent-clip-f0`
- visible UI after render and after reload: `input: selected vocal render`; Vocal2BGM/instrument/extract/cover all disabled

This was not stale frontend cache or a stale server: the served production bundle contains the new `.toFixed(9)` expansion quantization, and the running backend imports the updated `openace/core/vocal_rendering.py`.

## Root-cause evidence

The quantization appears behaviorally ineffective because both sides already serialize with 9 decimals, but Python and JavaScript round exact half-decimal values differently:

| ticks | backend canonical | frontend canonical |
|---:|---:|---:|
| 30 | `117.700195312` | `117.700195313` |
| 90 | `113.364257812` | `113.364257813` |
| 150 | `109.379882812` | `109.379882813` |
| 210 | `105.747070312` | `105.747070313` |

Thus converting the raw curve value through each side's own 9-decimal representation before hashing does not make the canonical serialized values agree.

## Passing regression checks

- Visible `Render vocal` click completed in `clip_local` mode with per-clip fingerprints.
- Backend rendered-F0 remained HTTP 200 / `fresh-independent-clip-f0`.
- Non-divisible curved span 480 still rendered `whole_track` with no per-clip provenance.
- Final clean reload: horizontal overflow `0`; no console errors, page errors, bad responses, or non-media request failures.

Harness note: the first automated Node probe passed the wrong `process.argv` index; the corrected probe output is stored in the results JSON and matches the UI failure independently.
