# Task325 independent-mix delta QC

Focused independent verification of the mono/stereo widening and overlap peak-scaling delta. No implementation files were modified.

## Requested delta result

Passed.

Controlled overlapping clip probe with a mono first clip and stereo overlapping clip:

```json
{
  "channels": 2,
  "overlap_peak": 0.9799998998641968,
  "post_mono_left": 0.4899998903274536,
  "post_mono_right": 0.4899998903274536,
  "schema_v2_in_source": true,
  "passed": true
}
```

- Overlap peak matches the assembled-render `0.98` scaling behavior.
- After overlap, the mono-only tail exists equally in both stereo channels; no silent right channel.
- Cache schema source is `independent-vocal-mix-v2`.

Existing fresh-independent flow regression:

- Rendered F0 returned `fresh-independent-clip-f0`.
- Vocal2BGM/instrument/extract/cover buttons were enabled with `input: fresh independent vocal clips`.
- Visible Vocal2BGM click completed using `vocal_independent_mixes/independent-vocal-mix-ff319122919c7c0126302e32.wav`.
- Final layout overflow was exactly `0`.

## Confirmed defect discovered during flow-health check

### TASK325-QC3 — concurrent first rendered-F0 extraction can corrupt/race the non-atomic F0 cache read/write path (medium, intermittent)

A normal browser load plus my API probe produced one HTTP 500 on `/rendered-f0`. A controlled concurrency probe reproduced it:

- Six concurrent first-extraction rounds produced distributions including `{"200": 5, "500": 1}` and `{"500": 2, "200": 4}`.
- Eight-way repro captured exact response: HTTP 500 `{"detail":"rendered F0 cache is unreadable"}`.
- Browser-only first extraction returned 200, so this is specifically an intermittent concurrent first-cache population race, not deterministic independent-F0 failure.

Likely mechanism: `write_f0_json` writes the target JSON directly and `rendered_f0` treats mere existence as valid, so another request can read a partially written file. The independent-mix WAV itself is atomically replaced; the F0 JSON cache is not similarly protected/locked.

Evidence: `f0_race_probe.json`, `f0_race_500_evidence.json`, `mix_delta_browser_results.json`.
