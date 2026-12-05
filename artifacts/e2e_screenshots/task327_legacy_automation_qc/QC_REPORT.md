# Task327 legacy cross-boundary Vocal Control QC

Independent fixture-backend/visible-browser QC. No implementation files were modified.

## Confirmed defects

### TASK327-QC1 — linear legacy envelopes are flattened inside clips when endpoints lie outside the clip (high)

The new localization inserts only a carried **start** anchor. When both surrounding legacy points are outside the clip (the normal post-migration case, because in-clip legacy points are migrated into clip ownership), no later point exists inside the localized clip. The localized envelope therefore becomes constant at the start value instead of continuing the original linear slope.

Measured production-project probe for second clip `2880..3360`, legacy tension points `960→0.2` and `3840→0.8`:

| local tick | localized | effective envelope | delta |
|---:|---:|---:|---:|
| 0 | 0.6 | 0.6 | 0 |
| 120 | 0.6 | 0.625 | -0.025 |
| 240 | 0.6 | 0.650 | -0.050 |
| 479 | 0.6 | 0.699792 | -0.099792 |

The same flattening affects the clip-owned exact-start dynamic case after the override point: localized remains `0.9`, while the effective envelope falls toward the later legacy endpoint (delta about `0.0499` by local tick 479). Step envelopes and before-first/after-last constant cases matched exactly in the same probe.

Impact: the render is marked clip-local and cache/fingerprinted as if exact, but the actual clip-local automation input is not equivalent to whole-track effective automation for linearly changing legacy envelopes.

### TASK327-QC2 — frontend/backend per-clip hash mismatch for generated boundary anchors (medium)

After disabling the second clip, backend `/rendered-f0` returned HTTP 200 with `fresh-independent-clip-f0`, but the browser still showed `input: selected vocal render` and all four generation buttons remained disabled after reload.

Compiled frontend/backend hash comparison for the active first clip:

- frontend: `e01d68395e30aec7`
- backend: `9f5a3a7fe497fc49`

Canonical payload comparison shows the difference: backend-created boundary anchors serialize `absolute_pitch:null`, while frontend-created anchors omit that key. Example backend anchor:

```json
{"absolute_pitch":null,"curve":"step","ticks":0,"value":0.3}
```

versus frontend:

```json
{"curve":"step","ticks":0,"value":0.3}
```

Impact: even where independent backend provenance is valid, the frontend falsely treats curved/legacy clip-local provenance as stale and blocks generation inputs.

## Passing coverage

- Legacy automation crossing clip boundaries rendered through visible `Render vocal` in `clip_local` mode with per-clip cache paths/fingerprints.
- Editing only the second lyric rerendered only that clip: first cache path unchanged, second path changed, second revision `1→2`.
- Visible undo/redo survived render adoption: undo restored `呀`, redo restored `喂`.
- Clip-owned exact-start override existed at localized tick zero with value `0.9` (but see TASK327-QC1 for post-start slope flattening).
- Canonical numeric half-up serialization passed for the regression values: `117.700195313`, `113.364257813`.
- Duplicate same-tick legacy tension points conservatively rendered `whole_track` with no per-clip provenance.
- Narrow overflow `0`; final clean reload had no console errors, page errors, bad responses, or non-media request failures.

## Harness notes

Script-only core probes were used for envelope/numeric equivalence and canonical payload diagnosis; browser-visible evidence covers rendering, edit/cache behavior, controls, reload, narrow layout, and health. Fixture audio validates orchestration/input semantics only, not model quality.
