# Task326 second hash-fix retest

Independent fixture-backend/visible-browser retest. No implementation files were modified.

## Result: TASK326-QC1 fixed; no confirmed defects

Focused curved disabled-clip scenario now passes end to end:

- Visible `Render vocal` completed in `clip_local` mode with per-clip provenance.
- After disabling the second clip, compiled frontend hash exactly matched backend provenance for the active clip: `b8c1e63bea9a47b7` == `b8c1e63bea9a47b7`.
- Compiled `hasFreshIndependentVocalRender` returned `true`.
- Backend `/rendered-f0` returned HTTP 200 with `source=fresh-independent-clip-f0`.
- UI label was exactly `input: fresh independent vocal clips`.
- Vocal2BGM, instrument-layer, extract-stem, and cover were all enabled.
- After reload, clip-local mode persisted and the same label/button enabled state remained.
- Warning copy correctly described fresh independent clip renders.
- Non-divisible curved span 480 still rendered `whole_track` with no per-clip provenance.
- Final health: horizontal overflow `0`; no console errors, page errors, bad responses, or non-media request failures.

No defects were confirmed in this focused retest.
