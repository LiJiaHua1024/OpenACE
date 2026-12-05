# Task331 Gap-Breath Clip-Local Rendering QC Report

Date: 2026-12-03  
Branch/worktree: `devin/1795696369-dynamic-expression`, uncommitted task331 working tree  
Backend: fixture mode `OPENACE_CI_SYNTH_FIXTURE=1`, port 9074, fresh data dir `/tmp/openace-task331-data`  
Browser: visible production frontend through Chrome CDP  
Scope: orchestration/cache/timing/UI/provenance only. **No real neural/model/audio quality is claimed.**

## Verdict

Core task331 behavior is independently verified and passes: active breaths in gaps no longer force whole-track fallback, are applied once after clip assembly at exact project-tempo time, do not invalidate neural clip caches, and conservatively prevent per-clip-only independent substitution. In-shell breath ownership, selective invalidation, simultaneous in-shell+gap separation, undo/reload, and final browser health also pass.

One edge-case defect remains when disabling the downstream clip turns the former gap breath into a trailing event outside the assembled output span.

## Confirmed defect

### TASK331-QC1 — trailing outside-shell breath is omitted and falsely reported as donor-unavailable

**Severity:** medium if task331 intends every active outside-shell breath to be applied exactly once; low if trailing events outside the rendered active-note span are intentionally unsupported, because the job message is still misleading.

**Repro:**

1. Use two separated clips with a reference WAV containing real noise/aspiration.
2. Put a breath in the inter-clip gap at tick 1200 (expected 1.5–2.0s under the step tempo map).
3. Render successfully once; overlay is present.
4. Disable the downstream second clip.
5. Render again through the visible UI.

**Observed:**

- Completed as `clip-local 1 clip(s), 1 cache reuse(s)`.
- Output duration is only 1.0s because the remaining active first clip ends before the breath.
- The breath at 1.5–2.0s is not present.
- Job message says: `completed; breath donor unavailable, no synthetic noise inserted; clip-local 1 clip(s), 1 cache reuse(s)`.
- The donor is demonstrably available: the same reference produced exact overlays in the immediately preceding/following renders.

**Why this matters:** either the output should be extended/otherwise represent the active outside-shell breath, or the message should truthfully say the event was skipped because it lies outside the assembled render span. The current message incorrectly attributes the omission to donor availability.

**Control case:** disabling the upstream first clip instead leaves the downstream active clip in the arrangement, so the output buffer spans the gap. In that case the same breath is applied correctly at 1.5–2.0s while the disabled first clip is silent.

## Test project

- Reference: generated 2s WAV with real broadband noise in 0.15–0.75s, uploaded through `/api/voices`.
- Clips: tick 0–480 and tick 1920–2400.
- Tempo map: step 120 BPM at tick 0, then 60 BPM at tick 960.
- Gap breath: tick 1200, duration 240. Expected project-time span: **1.5–2.0s**.
- This intentionally tests original project timing across a tempo change and nonzero arrangement positions.

## Assertion results

| Assertion | Result | Evidence |
|---|---:|---|
| Gap breath renders clip-locally rather than whole-track fallback | Pass | `completed with 1 real-donor breath overlay(s); clip-local 2 clip(s), 0 cache reuse(s)` |
| Overlay uses original project timing under tempo map | Pass | first nonzero gap sample 1.5000417s, last 1.9999167s; expected 1.5–2.0s |
| Overlay is confined to the breath region | Pass | pre-control RMS 1.25–1.45s = 0; post-control RMS 2.02–2.20s = 0 |
| Intensity-only edit does not invalidate neural clip inputs/caches | Pass | both cache paths/fingerprints unchanged; `2 cache reuse(s)` |
| Intensity-only edit audibly changes only the overlay | Pass | overlay RMS ratio 1.800000079; diff RMS outside overlay exactly 0 |
| Unrendered breath edit blocks downstream generation consumers | Pass | after intensity edit, Vocal2BGM/instrument/extract/cover all disabled with stale-render warning |
| After render, controls are enabled but still use assembled output | Pass | all enabled; label exactly `input: selected vocal render` |
| Backend/frontend conservatively reject independent substitution for gap breath | Pass | compiled `hasFreshIndependentVocalRender=false`; backend independent sources `None` |
| Moving breath into first shell invalidates only host clip input | Pass | first path/fingerprint changed; second path/fingerprint unchanged; `1 cache reuse(s)` |
| In-shell breath is baked once, not reapplied as outside overlay | Pass | assembled/clip-cache RMS ratio exactly 1.0 in the measured window |
| Simultaneous copied in-shell + gap breaths are each applied once | Pass | message `2 real-donor breath overlay(s)`; in-shell ratio exactly 1.0; gap overlay RMS nonzero |
| In-shell ownership restores independent substitution when no gap breath remains | Pass | control case: compiled hash true, backend independent count 2, label `fresh independent vocal clips` |
| Moving breath back to gap restores conservative assembled-source behavior | Pass | original unchanged-input caches truthfully reused; output bit-identical to initial gap render |
| Undo/redo survives visible editing | Pass | lyric sequence `你→好`; undo `你`, redo `好`, final restored `你` |
| Disabled upstream clip: gap overlay remains and disabled clip audio is omitted | Pass | first region RMS 0; overlay RMS 0.03537; second active clip RMS 0.22331 |
| Disabled downstream clip / trailing outside-span edge | **Fail** | TASK331-QC1 above |
| Reload persistence | Pass | clip-local mode, breath state, disabled state, selected-assembled label persisted |
| Narrow/final layout health | Pass | horizontal overflow exactly 0 at narrow and final widths |
| Console/network health | Pass | final clean reload: no console errors, page errors, bad responses, or non-media request failures |
| Exact-neural overclaim inspection | Pass | no exact-neural/neural-breath parity claims found; docs/comments/UI describe post-render donor-noise DSP |

## Quantitative highlights

- Initial intensity 1.0 overlay RMS (1.55–1.95s): `0.035374583`.
- Intensity 1.8 overlay RMS: `0.063674252`.
- Ratio: `1.800000079425145`.
- Intensity diff outside overlay: RMS exactly `0.0` both before and after the breath.
- Moving the breath back out produced a bit-identical output to the initial equal-input render: SHA256 both `017cb3e3f82f772b932f837e3b6e8965d24b98752f06ca2d442afbf2190d5d34`.
- In-shell no-double-count ratio: exactly `1.0`.
- Simultaneous in-shell+gap render message: `completed with 2 real-donor breath overlay(s); clip-local 2 clip(s), 1 cache reuse(s)`.

## Artifact index

- `task331_results.json` — full jobs, UI states, hashes, provenance paths, assertions.
- `quantitative_overlay_analysis.json` — timing, intensity, bit-identity, and localized-diff measurements.
- `claim_inspection.json` — exact-neural/claim scan.
- `noise_reference.wav` — controlled noise-bearing reference.
- `render_gap_intensity1.wav`, `render_gap_intensity1p8.wav`, `render_back_gap.wav` — main quantitative renders.
- `render_in_shell.wav`, `first_clip_in_shell.wav` — no-double-count comparison.
- `render_simultaneous_breaths.wav`, `first_clip_simultaneous.wav` — copied simultaneous-breath comparison.
- `render_disabled_first.wav`, `render_disabled_second.wav` — disabled-clip controls/edge case.
- Key screenshots: `02_gap_initial_clip_local.png`, `04_in_shell_single_application.png`, `11_disabled_first_gap_overlay.png`, `13_simultaneous_breaths.png`, `08_narrow.png`, `14_final_current_clean.png`.
- Recording: `/home/ubuntu/screencasts/task331-gap-breath-qc/task331-gap-breath-qc-edited.mp4`.
