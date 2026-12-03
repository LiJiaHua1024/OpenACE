# Task336 articulation-depth QC

## Verdict

No remaining defects in the tested scope. Visible production-browser editing/persistence checks and direct backend/export probes passed. Fixture mode was used only for server orchestration; articulation evidence here is deterministic MIDI-performance data, not a real model-quality claim.

## Assertions

- `dropdown_visible_options_enabled_behavior`: passed — dropdown exists, is disabled with no selection, enables on note selection, and exposes `Glissando (stepped)`, `Scoop (stepped)`, `Arp-fall (stepped)`.
- `truth_copy_exact_and_no_growl_split`: passed — exact copy: `MIDI-DDSP open render · bounded stepped articulation transforms + vibrato via custom driver · no Growl/Split-tones/ACE parity`; no Growl/Split-tones options.
- `ui_assignments_persist_reload`: passed — `general/glissando/scoop/arp-fall` persisted in API after reload.
- `undo_redo_articulation_assignment`: passed — undo reverted arp-fall to smart; redo restored arp-fall.
- `copy_paste_duplicate_preserve_articulation`: passed — paste created a second scoop; duplicate created scoop at tick 1200.
- `copy_paste_duplicate_undo_redo`: passed for both operations.
- `canvas_labels_visible_no_overlap`: passed — visually inspected `Gli`, `Sco`, `Arp` labels in normal and narrow screenshots.
- `narrow_layout_no_overlap_overflow`: passed — document/editor overflow 0 at 900px and 760px; controls remain visible. The editor toolbar wraps taller at 760px but remains readable/usable.
- `backend_exact_step_sequences`: passed — upward glissando `[60,61,62,63]`, downward `[65,64,63,62]`, scoop `[62,63,64]`, arp-fall `[65,64,63,62]`.
- `duration_nonoverlap_caps`: passed — each 960-tick probe preserved exact span/duration, contiguous monophonic non-overlap, and onset/tail caps.
- `first_and_short_neutral_fallbacks`: passed — first-note glissando and 96-tick glissando/scoop/arp-fall remain single unchanged notes.
- `exported_midi_exact_monophonic`: passed — exported note-ons exactly `[60,60,61,62,63,62,63,64,65,64,63,62]`; zero positive-time overlaps.
- `general_midi_conversion_strips_new_articulations`: passed — glissando/scoop/arp-fall all become smart and vibrato is removed.
- `vibrato_custom_driver_truth_regression`: passed — vibrato override applies to every stepped segment, absent lane is not faked, stock CLI path fails loudly with custom-driver guidance.
- `invalid_articulation_rejection`: passed — `growl` and `split-tones` PUTs return controlled 422 and do not corrupt project state.
- `final_console_network_layout_health`: passed — no console/page errors, bad responses, unexpected request failures, or document/editor overflow.

## Key quantitative evidence

- Glissando 1s probe: exact pieces `[60:90, 61:89, 62:90, 63:691]` ticks, total 960; target begins 269 ticks after onset, matching the confirmed `min(0.28s, 45%)` cap.
- Scoop 1s probe: `[62:86, 63:87, 64:787]`, total 960.
- Arp-fall 1s probe: `[65:749, 64:70, 63:71, 62:70]`, total 960.
- Long 2s glissando target start offset: 269 ticks (~0.28s, 14.0% of that longer note), confirming seconds-cap behavior rather than a 28%-of-duration interpretation.
- Narrow metrics: 900px editor overflow 0; 760px editor overflow 0, toolbar 340/340 client/scroll width, articulation control visible.

## Harness notes

- The editor auto-frames pitch rows, so initial fixed pitch-row click coordinates were harness-incorrect. Final UI evidence used the visible velocity-lane selection path and a clean project; this was not an implementation defect.
- `/api/events` aborts during reloads were expected navigation noise; final clean reload had no request failures.

## Artifacts

- `task336_results.json` — merged assertions and raw evidence references.
- `task336_browser_raw.json` — browser interaction/persistence results.
- `task336_backend_probe.json` — exact performance-segment/export/conversion/validation probes.
- `quantitative_articulation_evidence.json` — extracted quantitative evidence.
- `task336_stepped_performance.mid` — exported MIDI artifact.
- Screenshots: `01_assignments_labels.png`, `02_canvas_labels_crop.png`, `03_reload_persistence.png`, `04_narrow_layout.png`, `05_articulation_dropdown_open.png`, `06_narrow760_layout.png`, `07_final_health.png`.
