# Task332 Breath Reporting Truthfulness QC Report

Date: 2026-12-03  
Branch/worktree: `devin/1795696369-dynamic-expression`, uncommitted task332 working tree  
Backend: fixture mode `OPENACE_CI_SYNTH_FIXTURE=1`, fresh data dir `/tmp/openace-task332-data`, port 9074  
Browser: visible production frontend through Chrome CDP  
Scope: orchestration/message/provenance/cache truthfulness only. **No real neural/model quality is claimed.**

## Verdict

No confirmed defects. Task332's breath outcome propagation is independently verified in clip-local and whole-track paths: inactive disabled-clip breaths are silent in reporting, donor-available too-short events are distinguished from donor failure, Dynamic plus donor failure are both reported, mixed applied+skipped events include the skipped count, v2 cache metadata reuse works, visible job text exactly matches API text, and diagnostic/provenance wording remains truthful without neural breath claims.

## Scenario evidence

| Scenario | Result | Exact evidence |
|---|---:|---|
| Normal gap breath, first render | Pass | `completed with 1 real-donor breath overlay(s); clip-local 2 clip(s), 0 cache reuse(s)` |
| Gap intensity edit / v2 cache reuse | Pass | same two `vocal-clip-v2` paths; `2 cache reuse(s)`; overlay RMS rose `0.0362111321 → 0.0651800389` (ratio `1.8000000000` approximately) |
| v2 cache metadata schema | Pass | metadata contains `breath_applied`, `breath_skipped`, `breath_donor_available`; cache filenames are `vocal-clip-v2-*` |
| Breath inside disabled clip | Pass | job exactly `completed; clip-local 1 clip(s), 1 cache reuse(s)`; no donor failure, no skip text, no overlay claim |
| Donor-available 1-tick active breath | Pass | job exactly `completed; breath events out-of-range/too-short, no synthetic noise inserted; clip-local 2 clip(s), 2 cache reuse(s)`; no donor-unavailable text; measured would-be overlay RMS `0.0` |
| Dynamic + active breath + no usable donor | Pass | job exactly `completed with Dynamic post-processing; breath donor unavailable, no synthetic noise inserted; clip-local 2 clip(s), 0 cache reuse(s)`; gap RMS `0.0` proves no synthetic noise |
| Mixed one applied + one too-short breath, clip-local | Pass | `completed with 1 real-donor breath overlay(s); 1 out-of-range/too-short breath event(s) skipped; clip-local 2 clip(s), 2 cache reuse(s)` |
| Mixed one applied + one too-short breath, whole-track fallback | Pass | mode `whole_track`; `completed with 1 real-donor breath overlay(s); 1 out-of-range/too-short breath event(s) skipped` |
| Visible render-job UI | Pass | visible newest-job text exactly matched the corresponding API job message in every scenario checked |
| Diagnostic/provenance wording | Pass | diagnostic crop shows real donor-noise overlays as post-render DSP, not neural conditioning; donor-unavailable/no-synthetic and out-of-range/too-short wording is truthful; Dynamic described as post-processing |
| Reload persistence | Pass | reload continued to show latest truthful render-job message and project render state |
| Layout/console/network health | Pass | horizontal overflow `0`; final clean reload had no console errors, page errors, bad responses, or non-media request failures |
| Exact-neural claim scan | Pass | no exact-neural/neural breath synthesis overclaim found |

## Quantitative highlights

- Normal gap overlay RMS: `0.03621113207308432`.
- Intensity-1.8 overlay RMS: `0.06518003885522575`.
- Ratio: approximately `1.8`.
- No-donor gap RMS: exactly `0.0`.
- Short-breath would-be overlay RMS: exactly `0.0`.
- Whole-track mixed render duration: `3.693125s` under the forced non-divisible curved-tempo fallback.

## Harness note

One initial harness attempt incorrectly sent JSON `null` for `voice_id`; the API correctly requires omission for an absent voice. The harness was corrected by omitting the key. This was not an implementation defect and no implementation file was modified.

## Artifact index

- `task332_results.json` — full job/API/UI/audio/cache/assertion data.
- `quantitative_breath_reporting.json` — concise quantitative evidence.
- `claim_inspection.json` — wording/overclaim scan.
- `noise_reference.wav` — controlled noise-bearing donor reference.
- `render_gap_initial.wav`, `render_gap_intensity.wav` — normal/cache-reuse renders.
- `render_inactive_disabled.wav` — inactive disabled-clip control.
- `render_short_breath.wav` — donor-available too-short control.
- `render_dynamic_no_donor.wav` — Dynamic plus no-donor control.
- `render_mixed_applied_skipped.wav`, `render_wholetrack_mixed.wav` — mixed skip-count controls.
- Key UI screenshots: `01_gap_initial_job_visible.png`, `03_inactive_disabled_breath_job_visible.png`, `04_short_breath_job_visible.png`, `05_dynamic_no_donor_job_visible.png`, `07_mixed_applied_skipped_job_visible.png`, `08_wholetrack_mixed_job_visible.png`, `09_final_clean.png`.
- Diagnostic/provenance crops: `short_breath_diagnostic_provenance_crop.png`, `dynamic_no_donor_diagnostic_provenance_crop.png`, `mixed_applied_skipped_diagnostic_provenance_crop.png`, `wholetrack_mixed_diagnostic_provenance_crop.png`.
- Recording: `/home/ubuntu/screencasts/task332-breath-reporting-qc/task332-breath-reporting-qc-edited.mp4`.
