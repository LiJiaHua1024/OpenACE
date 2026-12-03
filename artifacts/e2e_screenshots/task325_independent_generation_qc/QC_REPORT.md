# Task325 independent vocal generation inputs QC

Independent fixture-backend/visible-browser QC of the rolling worktree. No implementation or git files were modified. Fixture mode validates orchestration, source resolution, cache behavior, exact arrangement positions, and UI gating only — not neural model quality.

## Confirmed defects

### TASK325-QC1 — shared generation operations are backend-capable but remain unreachable from the selected-vocal UI in fresh-independent state (medium)

Repro:
1. Render separated clip-local vocal clips.
2. Disable one clip without rerendering.
3. Observe `input: fresh independent vocal clips`; Vocal2BGM is enabled.
4. In the same state, `Generate instrument layer`, `Extract stem`, and `Generate cover` are disabled.

Measured DOM state:

```json
{
  "vocal2bgm_enabled": true,
  "instrument_enabled": false,
  "extract_enabled": false,
  "cover_enabled": false,
  "label": "input: fresh independent vocal clips"
}
```

Yet direct API calls for all three shared operations succeeded and their completed jobs used the same `vocal_independent_mixes/independent-vocal-mix-...wav` source. The arrangement screenshot shows the API-generated instrument/extract/cover output lanes while the corresponding buttons remain greyed out. Cause visible in `RenderPanel.tsx`: these buttons still use `(usesSelectedVocalRender && staleRender)` without the `!independentVocalFresh` exception applied to Vocal2BGM.

Evidence: `09_shared_buttons_independent_state.png`.

### TASK325-QC2 — stale-render warning is materially false for fresh-independent playback/export (minor truthfulness)

In the disabled-clip/fresh-independent state, the visible warning says:

> Playback/export still use the old render until you render again.

That is false for the architecture under test: playback/export use fresh independent clip sources, and the music panel simultaneously labels the input `fresh independent vocal clips`. This copy can pressure users into an unnecessary rerender, contradicting the new auto-render/source behavior.

Evidence: `10_final_clean_independent.png` plus `final_health.json` label state.

## Passing coverage

- Clip-local render/provenance: passed — two clips, `vocal_render_mode=clip_local`.
- Disable-without-rerender: passed — SVS job count stayed `1`; auto-render did not queue another render.
- Vocal2BGM UI: passed — enabled with exact label `input: fresh independent vocal clips`.
- Vocal2BGM job: passed — completed; `source_audio` was a durable `vocal_independent_mixes/independent-vocal-mix-...wav`; no extra SVS render.
- Shared backend/API source resolution: passed after correcting my invalid probe name — instrument-layer (`strings`), extract-stem, and cover completed with independent-mix sources.
- Independent mix after disabling: passed — Vocal2BGM source was nonzero and about 1.0s, matching only the active first clip rather than the 4s full two-clip mix.
- Rendered F0: passed — HTTP 200, `source=fresh-independent-clip-f0`; repeated request reused the same `.f0.json` cache without rewriting it.
- Stale fallback: passed — after editing a lyric, Vocal2BGM UI disabled with stale title; API returned controlled 422; rendered-F0 returned controlled 409.
- Reload persistence: passed — mode/provenance/stale state persisted.
- Narrow layout: passed — 900px horizontal overflow exactly `0`; dense but no overlap.
- Final health: passed — no console errors, page errors, bad HTTP responses, or non-media request failures; overflow exactly `0`. One `/renders/` media preload abort appeared, but server logs show 200/304 and existing OpenACE tests treat these as benign media teardown.
- Exact tempo positioning: passed, script-only — step tempo 120→60 at tick 1920 produced silence at 3.10–3.80s and energy at 4.02–4.40s.
- Overlap summing: passed, script-only defensive probe — overlapping independent sources summed to approximately `0.4` versus `0.2` in non-overlap regions.
- Cache key behavior: passed, script-only — identical inputs reused the same path; changing input bytes or arrangement start produced distinct content-addressed names.
- Job recovery inspection: passed with caveat — mix is materialized synchronously before job persistence/enqueue, and recovery reuses the durable stored `source_audio` path. This is sound while the cache remains durable; recovery does not rebuild a missing/corrupted independent mix.

## Harness corrections

- Chrome had exited before the first browser attempt; it was relaunched.
- The first localStorage write ran on `about:blank` and was corrected by first opening the app origin.
- My first instrument-layer API probe used invalid track name `violin`; valid upstream name `strings` passed.
- My first mix-duration assertion accidentally inspected the older pre-disable cache file rather than the actual Vocal2BGM source; the actual source was correct at about 1.0s.
