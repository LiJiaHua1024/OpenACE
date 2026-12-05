# Task338 scaled curved-tempo QC report

## Verdict

No remaining defects in the tested scope.

## Scope and method

Independent visible production-browser/backend/docs QC of the uncommitted task338 tree. A fixture production backend ran on port 9080 with a cache-busted visible Chrome session. Direct backend probes tested scaling decisions, local/global tempo algebra, note/breath/automation invariance, fixture render/cache behavior, arrangement/master timing, and fallback regressions. The frontend TypeScript fingerprint mirror was compiled separately and compared exactly against backend fingerprints.

## Key quantitative evidence

- Browser-seeded 480-tick curved span: first clip scale **64** (`ppq 30720`); later clips at/after the expired curve scale **1**.
- Scaling decision matrix: fractional 480 span `64`; divisible 1920 span `1`; plain linear `1`; step `1`; expired fractional curve at clip start 480 `1`.
- Crossing-curve maximum local/global time difference: **6.347e-13s**.
- Crossing-curve maximum BPM difference: **5.000e-10**.
- Local inverse maximum error: **1.330e-11 scaled ticks**.
- Expected second arrangement/master onset under curved tempo: **2.583263606s**; pre-onset gap remained silent and post-onset region was nonzero in both assembled render and master export.
- Frontend/backend clip fingerprints matched exactly for the scaled first clip and unscaled later clips.

## Browser evidence

- First visible fixture render: `clip-local 3 clip(s), 0 cache reuse(s)`.
- Editing only the third lyric then rerendering: `clip-local 3 clip(s), 2 cache reuse(s)`.
- First two clip paths/fingerprints reused; edited third changed.
- Undo restored the original lyric and original clip provenance because render provenance does not consume user-edit undo; reload persisted provenance.
- After the first render there was no stale-render badge solely from scaling. The later badge after undo was assembled-track-stale semantics while independent clips were fresh; the Render panel truthfully said playback/export and generation inputs use fresh independent clip renders.
- Narrow 760px document/arrangement overflow measured zero; render control remained visible.
- Final console/page/network health was clean.

## Assertion results

- PASS — `backend:fractional_first_clip_scales64`
- PASS — `backend:expired_curve_later_clips_unscaled`
- PASS — `backend:scaled_notes_exact`
- PASS — `backend:scaled_timing_exact_inside_outside_curve`
- PASS — `backend:scaled_bpm_exact_inside_outside_curve`
- PASS — `backend:scaled_inverse_ticks_exact`
- PASS — `backend:crossing_clip_scale64`
- PASS — `backend:expired_curve_unscaled`
- PASS — `backend:expired_curve_unscaled_timing_exact`
- PASS — `backend:note_durations_scaled_and_time_invariant`
- PASS — `backend:breath_positions_durations_time_invariant`
- PASS — `backend:automation_envelope_semantics_invariant`
- PASS — `backend:scaling_decision_matrix_exact`
- PASS — `backend:duplicate_automation_fallback_remains`
- PASS — `backend:initial_melisma_fallback_remains`
- PASS — `backend:fractional_fixture_clip_local_render_completed`
- PASS — `backend:fractional_render_inputs_scaled_first_unscaled_later`
- PASS — `backend:independent_sources_fresh_despite_scaling`
- PASS — `backend:fractional_cache_reuse_unchanged_scaled_clip`
- PASS — `backend:arrangement_second_clip_timing_exact`
- PASS — `backend:master_export_independent_clip_timing_exact`
- PASS — `backend:integer_divisible_curved_tempo_unscaled_regression`
- PASS — `backend:plain_linear_tempo_regression_exact`
- PASS — `backend:step_tempo_regression_exact`
- PASS — `browser:first_render_clip_local`
- PASS — `browser:render_provenance_present`
- PASS — `browser:no_stale_badge_after_render`
- PASS — `browser:second_render_cache_reuse`
- PASS — `browser:unchanged_clip_paths_reused`
- PASS — `browser:undo_restores_lyric`
- PASS — `browser:reload_provenance_persists`
- PASS — `browser:narrow_no_document_overflow`
- PASS — `browser:console_network_clean`
- PASS — `frontend_hash:scaled_first_exact`
- PASS — `frontend_hash:unscaled_second_exact`
- PASS — `frontend_hash:unscaled_third_exact`
- PASS — `frontend_hash:all_exact`
- PASS — `frontend_hash:pre_render_freshness_false`
- PASS — `frontend_freshness:all_clip_hashes_exact`
- PASS — `frontend_freshness:independent_fresh_true`
- PASS — `fallback_service:duplicate_whole_track_fallback`
- PASS — `fallback_service:melisma_whole_track_fallback`
- PASS — `docs:readme_public_64_piece_semantics`
- PASS — `docs:readme_timing_invariant`
- PASS — `docs:known_issues_fractional_no_fallback`
- PASS — `docs:parity_no_ace_curve_parity`
- PASS — `docs:docs_no_false_ace_curve_claim`
- PASS — `docs:fallbacks_truthfully_documented`

## Harness notes

An initial duplicate-automation service probe placed duplicate points inside the owning clip shell, so project integrity migration correctly coalesced them before render; that was a probe setup mistake. Repeating with duplicate legacy points outside the clip shell verified the intended whole-track fallback. The MIDI permission prompt appeared once in Chrome and was dismissed visibly; it did not affect backend/render results.

## Main artifacts

- `task338_backend_probe.json`
- `task338_browser_results.json`
- `task338_frontend_hash_probe.json`
- `task338_frontend_freshness_probe.json`
- `task338_fallback_service_probe.json`
- `task338_docs_audit.json`
- `01_initial_fractional_curved_tempo.png` through `08_independent_fresh_generation_hint.png`
