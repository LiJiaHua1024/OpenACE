# Task327 defect-fix retest

Independent fixture-backend/visible-browser retest. No implementation files were modified.

## Result: both prior defects fixed; no confirmed defects

### Linear/step/constant envelope equivalence

The prior failing probe now passes. With legacy tension points `960→0.2` and `3840→0.8`, the second clip `2880..3360` localizes to boundary anchors:

- local tick `0`: `0.6000000000000001`
- local tick `480`: `0.7000000000000002`

Sampled values at local ticks `0,120,240,360,479` match the effective whole-track envelope within `1.2e-16`. The clip-owned exact-start dynamic override also continues correctly from localized `(0,0.9)` to right boundary `(480,0.85)` within the same tolerance. Step air/energy and before-first constant behavior remain exact.

### Hash/freshness scenario

After visible clip-local rendering, editing one lyric, rerendering with cache reuse, and disabling the second clip:

- backend `/rendered-f0`: HTTP 200, `fresh-independent-clip-f0`
- compiled frontend active clip hash: `fc297a98b454b265`
- backend provenance: `fc297a98b454b265`
- compiled `hasFreshIndependentVocalRender`: `true`
- visible label: `input: fresh independent vocal clips`
- Vocal2BGM/instrument/extract/cover: all enabled
- same state persists after reload

### Regression coverage

- Crossing legacy automation renders `clip_local` with per-clip cache paths.
- Editing only the second lyric reused the first clip cache exactly; second path changed and revision `1→2`.
- Visible undo/redo survived render adoption: `呀` then `喂`.
- Canonical numeric half-up serialization matches expected JS values `117.700195313`, `113.364257813`.
- Duplicate same-tick legacy tension points still render `whole_track` without per-clip provenance.
- Narrow/final horizontal overflow `0`; no console errors, page errors, bad responses, or non-media request failures.

Harness note: the first automated Node hash probe path was double-substituted by the retest harness; the corrected probe output is recorded in the results JSON and independently agrees with the visible UI state.
