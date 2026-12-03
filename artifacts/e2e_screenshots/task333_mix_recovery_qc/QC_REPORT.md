# Task333 independent vocal mix recovery QC

## Verdict

No confirmed defects. Fixture-mode testing validates orchestration, cache integrity, recovery control flow, source selection, messages, and browser state only; it does not validate real model/audio quality.

## Coverage and evidence

- `initial_vocal_render_independent`: passed
- `initial_generation_uses_checksummed_mix`: passed
- `missing_cache_rebuilt_exact`: passed
- `corrupt_payload_rebuilt_exact`: passed
- `missing_sidecar_rebuilt_exact`: passed
- `restart_recovery_genuine_interrupted_jobs`: passed
- `changed_input_refuses_without_substitution`: passed
- `changed_input_failure_visible`: passed
- `undo_redo_regression`: passed
- `independent_f0_regression`: passed
- `assembled_fallback_generation_source`: passed
- `cache_hygiene`: passed
- `reload_final_health`: passed

## Key quantitative facts

- Baseline independent mix: `875f9bde879fe944c023a40698dc1edccd95c8378551a51d2ee15c43e0d43ff2`, 144044 bytes; sidecar exactly matched.
- missing_wav: genuine durable `queued` job `job_cc08c72c934a` restarted, completed, rebuilt `875f9bde879fe944c023a40698dc1edccd95c8378551a51d2ee15c43e0d43ff2` / 144044 bytes; exact=True.
- corrupt_payload_valid_header: genuine durable `queued` job `job_34971f8ba53b` restarted, completed, rebuilt `875f9bde879fe944c023a40698dc1edccd95c8378551a51d2ee15c43e0d43ff2` / 144044 bytes; exact=True.
- missing_sidecar: genuine durable `queued` job `job_809ee7354561` restarted, completed, rebuilt `875f9bde879fe944c023a40698dc1edccd95c8378551a51d2ee15c43e0d43ff2` / 144044 bytes; exact=True.
- Changed input refusal: `independent vocal mix cache is missing/corrupt and current clip inputs cannot rebuild the original job input unchanged; recreate the generation job`; original source retained; prior output mtime unchanged (`1796310509.1215394` both before/after).
- Cache hygiene: invalid=[]; temporary leaks=[].
- Final health: overflow=0; console/page/network errors empty.

## Caveats

- The changed-input refusal used a completed original-input job whose durable row was manually marked running after a controlled input edit/render and backend stop. Missing/corrupt/sidecar scenarios used genuinely interrupted queued jobs created immediately before SIGKILLing the backend.
- The fixture vocal waveform does not encode lyric semantics, so the rebuilt changed-input mix bytes can coincidentally hash the same while its content-addressed filename correctly differs; the filename identity is the intended guard.
- Only Vocal2BGM was exercised end-to-end in the browser. Code inspection confirms the same recovery wrapper is shared by Vocal2BGM/repaint/text2music/instrument-layer/extract/cover before `run_music_generation`.

## Artifacts

- `task333_results.json` — full API/browser evidence and assertions.
- `quantitative_cache_recovery.json` — extracted hash/status evidence.
- `07_changed_input_failure_visible.png` — visible recreate-job failure.
- `09_assembled_fallback_generation.png` — assembled fallback generation evidence.
- `10_final_reload.png` — final reload health.
