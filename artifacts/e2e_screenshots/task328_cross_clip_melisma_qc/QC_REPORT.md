# Task328 cross-clip initial-melisma QC

Independent fixture-backend/visible-browser QC. No implementation files were modified.

## Result: no confirmed defects

### Main cross-clip scenario

A project was built through production APIs with `你(0..960)` plus independent `呀`, then split at tick 480 so the second durable clip starts with `-`. Visible `Render vocal` completed:

`completed with Air post-processing; clip-local 3 clip(s), 0 cache reuse(s)`

Clip starts/provenance were `[0,480,1920]`; mode was `clip_local`.

### Seed-sensitive invalidation and cache isolation

- Visible lyric edit `你→好` completed with `clip-local 3 clip(s), 1 cache reuse(s)`.
- First source clip path changed.
- Dependent `-` clip path changed.
- Independent third clip path remained exactly unchanged.
- A second adversarial source mutation, changing only the source note language override through production project JSON, again changed first+dependent paths/fingerprints while the independent third path/fingerprint remained unchanged.

### Hash/freshness

After disabling the unrelated third clip:

- backend `/rendered-f0`: HTTP 200, `fresh-independent-clip-f0`
- active first clip frontend/backend hash: `b9ab656d9ebdc919` == `b9ab656d9ebdc919`
- active dependent `-` clip frontend/backend hash: `62a7ccde945842e2` == `62a7ccde945842e2`
- compiled `hasFreshIndependentVocalRender`: `true`
- UI label: `input: fresh independent vocal clips`
- Vocal2BGM/instrument/extract/cover all enabled before and after reload

### SoulX symbolic metadata probe

Script-only direct metadata construction confirms the seeded continuation clip emits upstream type `3` with the carried source lyric/token:

- type: `3`
- text: `你`
- phoneme token: `zh_ni3`

The same local clip without a seed errors loudly: `melisma continuation '-' cannot appear before a sung lyric note`.

### Fallback/regression/health

- Disabled-source case: when the preceding source clip is disabled, the dependent `-` render conservatively uses `whole_track` with no per-clip provenance.
- Direct creation/PUT of a truly leading initial `-` is validation-blocked with 422 before rendering, so there is no browser-renderable active project state for that exact invalid score through normal production APIs.
- Crossing legacy step automation remained exact in all three clip-local inputs.
- Undo/redo survived render adoption: undo restored `你`, redo restored `好`.
- Narrow/final horizontal overflow `0`; no console errors, page errors, bad responses, or non-media request failures.

### Claim inspection

No neural-exactness overstatement found. Core comments explicitly describe the seed as symbolic score input, not undocumented neural cross-clip context; render provenance states cross-clip/neural boundary internals remain undocumented. Fixture audio validates orchestration/cache/metadata wiring only, not real model quality.
