# Task337 Continuous Pitch QC Report

## Verdict

No remaining defects in the tested scope.

## Scope and method

Independent visible production-browser and backend/docs QC of the uncommitted task337 tree. The fixture backend ran on port 9078; browser evidence used cache-busted Chrome sessions. Direct probes verified the dual representation contract: portable MIDI stepped integer-note approximation versus custom-driver neural continuous q_pitch sidecar/render input. Heavyweight synthesis was not rerun; the supplied real MIDI-DDSP probe artifacts were inspected and quantitatively cross-checked.

## Key evidence

- Browser dropdown options are plain `Glissando` and `Scoop`; only `Arp-fall (stepped)` retains stepped labeling.
- Initial truth copy was exact for that audit checkpoint: `MIDI-DDSP open render · continuous glissando/scoop + stepped arp-fall via custom driver · no Growl/Split-tones/ACE parity`; the final postcopy delta section below records the shipped vibrato-inclusive wording.
- Assignments persisted after reload; undo/redo and copy/paste/duplicate propagation passed.
- Continuous mode keeps glissando/scoop as whole written notes; portable export remains stepped; arp-fall remains stepped in both modes.
- Captured custom-driver render MIDI sequence was `[60,63,64,65,64,63,62]`, proving neural glissando/scoop were not pre-stepped while arp-fall remained stepped.
- Sidecar exactness passed for kind/from/to/timing/order, including multi-clip/multi-lane ordering and vibrato interaction.
- First-note and too-short fallbacks are neutral; stock CLI fails loudly only when continuous pitch is actually authored.
- Pure q_pitch contour and rest non-contamination probes passed exactly.
- Conversion strips new articulations/vibrato; growl/split-tones controlled 422 responses leave state unchanged.
- Real-F0 artifact is internally consistent: applied 60→63 contour, 70 transition frames, final exactly 63; measured early/mid glide deltas -2.459/-0.964 semitones versus baseline, then post/end deltas only -0.051/-0.030.
- Documentation consistently describes dual portable-stepped versus neural-continuous semantics and does not claim ACE parity.

## Assertion results

- PASS — `browser_editing`
- PASS — `backend_dual_semantics:continuous_glissando_whole`
- PASS — `backend_dual_semantics:continuous_scoop_whole`
- PASS — `backend_dual_semantics:continuous_arp_remains_stepped`
- PASS — `backend_dual_semantics:portable_glissando_stepped`
- PASS — `backend_dual_semantics:portable_scoop_stepped`
- PASS — `backend_dual_semantics:portable_arp_stepped`
- PASS — `backend_dual_semantics:sidecar_part_count_and_order`
- PASS — `backend_dual_semantics:sidecar_glissando_exact`
- PASS — `backend_dual_semantics:sidecar_scoop_exact`
- PASS — `backend_dual_semantics:sidecar_arp_has_no_continuous`
- PASS — `backend_dual_semantics:sidecar_vibrato_on_all_segments`
- PASS — `backend_dual_semantics:portable_export_stepped_sequence`
- PASS — `backend_dual_semantics:portable_export_monophonic`
- PASS — `backend_dual_semantics:multi_lane_part_count`
- PASS — `backend_dual_semantics:multi_lane_cross_clip_glissando_exact`
- PASS — `backend_dual_semantics:multi_lane_ordering`
- PASS — `backend_dual_semantics:first_note_glissando_neutral_sidecar`
- PASS — `backend_dual_semantics:short_scoop_neutral_sidecar`
- PASS — `backend_dual_semantics:short_glissando_neutral_sidecar`
- PASS — `backend_dual_semantics:fallbacks_single_whole_notes`
- PASS — `backend_dual_semantics:continuous_curve_exact_shape`
- PASS — `backend_dual_semantics:q_pitch_exact_note_rows`
- PASS — `backend_dual_semantics:q_pitch_rest_noncontamination`
- PASS — `backend_dual_semantics:q_pitch_note_exact_values`
- PASS — `backend_dual_semantics:stock_fails_loud_for_continuous`
- PASS — `backend_dual_semantics:stock_neutral_first_note_not_rejected`
- PASS — `backend_dual_semantics:conversion_strips_new_articulations`
- PASS — `backend_dual_semantics:conversion_strips_vibrato`
- PASS — `custom_driver_payload:custom_render_midi_keeps_glissando_whole`
- PASS — `custom_driver_payload:custom_render_midi_arp_stepped`
- PASS — `custom_driver_payload:custom_sidecar_exact`
- PASS — `custom_driver_payload:vibrato_interaction_all_specs`
- PASS — `custom_driver_payload:fake_driver_completed`
- PASS — `api_validation:growl_422`
- PASS — `api_validation:split_422`
- PASS — `api_validation:state_uncorrupted`
- PASS — `layout_health:wide_truth_visible`
- PASS — `layout_health:narrow_editor_no_overflow`
- PASS — `layout_health:narrow_toolbar_no_overflow`
- PASS — `layout_health:narrow_articulation_visible`
- PASS — `layout_health:final_console_clean`
- PASS — `layout_health:final_requests_clean`
- PASS — `docs_audit:readme_dual_semantics`
- PASS — `docs_audit:readme_no_false_parity`
- PASS — `docs_audit:known_issues_dual_semantics`
- PASS — `docs_audit:parity_matrix_dual_semantics`
- PASS — `docs_audit:matrix_real_probe_documented`
- PASS — `docs_audit:ui_exact_truth_copy`
- PASS — `docs_audit:ui_labels_updated`
- PASS — `docs_audit:no_stale_ui_stepped_labels`
- PASS — `docs_audit:no_false_growl_split_parity_claim`
- PASS — `browser:plain_glissando_scoop_labels`
- PASS — `browser:arp_stepped_label`
- PASS — `browser:truth_copy_exact`
- PASS — `browser:assignments_persist_reload`
- PASS — `browser:undo_redo_assignment`
- PASS — `browser:copy_paste_duplicate`
- PASS — `browser:final_baseline_clean`
- PASS — `browser:no_console_page_bad_response`
- PASS — `real_probe:contour_applied_exact`
- PASS — `real_probe:f0_glide_consistent`

## Screenshots

- `01_assignments_labels.png` — visible assignments and canvas labels.
- `02_canvas_labels_crop.png` — close inspection of `Gli`/`Sco`/`Arp` labels.
- `03_reload_persistence.png` — state after reload.
- `04_narrow_layout.png` / `06_narrow760_layout.png` — narrow layouts.
- `05_articulation_dropdown_open.png` — plain Glissando/Scoop and stepped Arp-fall labels.
- `07_final_health.png` — final clean reload.
- `08_wide_truth_layout.png` — visible truth copy at wide width.
- `real_continuous_pitch_f0.png` — supplied real MIDI-DDSP control-f0 evidence.

## Harness notes

Initial harness expectations for lane assignment and fake-stock audio were corrected after inspecting deterministic lane-partition semantics; those were probe-setup issues, not implementation defects. No implementation files were edited.

## Postcopy truth-copy delta

Focused post-QC verification passed. At 1400px the exact visible copy is `MIDI-DDSP open render · continuous glissando/scoop + per-note vibrato via custom driver · stepped arp-fall input transform · no Growl/Split-tones/ACE parity`; dropdown labels remain plain Glissando/Scoop plus `Arp-fall (stepped)`; document/editor/toolbar horizontal overflow is zero at both 1400px and 760px; final console/network health is clean. Evidence: `postcopy_results.json`, `postcopy_01_wide1400_truth.png`, `postcopy_02_narrow760_layout.png`, `postcopy_03_final_health.png`.
