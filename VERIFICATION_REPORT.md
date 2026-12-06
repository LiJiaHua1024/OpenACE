# OpenACE Verification Report

## 2026-12-06 NVIDIA Tesla T4 real-GPU acceptance

**Verdict: PASS.** Real local SoulX-Singer, ACE-Step 1.5, Piper, faster-whisper, and Demucs inference were exercised on a physical NVIDIA Tesla T4 (`sm_75`, 15,360 MiB, driver 580.196.07). Fixture synthesis was explicitly unset for every real acceptance run; no sine/noise placeholder output was used as evidence. A manual-review false negative in ACE `text2music` was subsequently root-caused, fixed on the real engine path, and revalidated with DC/sub-20Hz gates. Detailed audio and images are packaged in `docs/gpu_verification_t4/`.

Runtime: Python 3.12.16, torch 2.10.0+cu128, torchaudio 2.10.0+cu128, CUDA 12.8, transformers 4.57.6, numpy 1.26.4, faster-whisper 1.2.1, demucs 4.1.0.

### Baseline full-chain probe

| path | result | peak VRAM | time | objective output |
|---|---:|---:|---:|---|
| SoulX `render_score` | PASS | 3.48 GB | 25.75s | 4.25s, peak 0.245, -26.01 LUFS, -12.2 dBTP |
| SoulX `convert_voice` | PASS | 3.74 GB | 39.82s | 4.25s, peak 0.177, -27.32 LUFS, -15.04 dBTP |
| ACE `vocal_to_bgm` | PASS | 10.30 GB | 33.14s | 4.25s, finite, -1.0 dBTP |
| ACE layer/extract/cover/repaint | PASS | 10.27–10.30 GB | 31.84–32.91s each | exact expected short durations, finite, -1.0 dBTP normalization |
| ACE `text_to_music` | PASS | 10.12 GB | 34.05s | 3.0s requested duration honored, finite, -1.0 dBTP |
| Demucs `separate` | PASS | 1.55 GB | 6.05s | real vocal/accompaniment stems |

The baseline rows above are the initial smoke probe; ACE musical-quality and DC conclusions are superseded by the remediated comprehensive matrix below.

### Comprehensive machine-ear matrix

| area | result | key objective evidence |
|---|---:|---|
| SVS zh/en/yue/mixed/mixed-yue/melisma/pitch-envelope/unison/clip-local | PASS 9/9 | zh/en/yue coverage 100%; onset 20–40ms; pitch median error 0c (pitch-envelope 8c); zh ASR 7/8, en ASR 5/8; clip-local gap duration 7.25s without false dead-silence failure |
| SVC preserve/auto/+3 | PASS 3/3 | +3 measured shift 295.0c inside 240–360c; preserve/input correlation -0.0225 < 0.95 |
| ACE vocal2bgm/instrument/extract/cover/repaint/text2music | PASS 6/6 | finite non-clipped; all DC/sub-20Hz gates pass; repaint outside correlation 1.000, inside correlation 0.008; text2music is an 8s listenable fixed output |
| Piper real TTS | PASS | 1.96s, peak 0.891, -15.78 LUFS, -1.0 dBTP |
| Demucs real mixture separation | PASS | vocal peak 0.234/-23.48 LUFS; accompaniment peak 0.235/-21.64 LUFS |
| HTTP server chain | PASS | project→clip-local SVS→vocal2bgm+parallel text2music→time-selected instrument layer/music enhancer→WAV/MP4 export; WAV -14.11 LUFS, -1.30 dBTP; HTTP text2music DC 0.000552/sub20Hz 0.000278; observations `['completed/completed', 'completed/running', 'running/queued']`; diagnostics `{'render_path': '/home/ubuntu/repos/OpenACE/artifacts/gpu_comprehensive/http_data/renders/project_769ab5cd283d/job_fba112bb4d2c/vocal.wav', 'vocal_render_mode': 'clip_local', 'render_fingerprint_present': True, 'diagnostic_exists': True, 'metrics_exists': True}` |

Machine gates across the matrix: zero NaN/Inf, peak ≥0.02, integrated loudness above -40 LUFS, true peak at or below -0.3 dBTP, clipped ratio below 0.001, duration contracts honored, no abnormal >1.5s internal active-region silence, `max_abs_dc_offset <= 0.05`, `dc_energy_ratio <= 0.05`, `sub20hz_energy_ratio <= 0.15`, and `ac_rms >= 0.01`. The zh/en/yue/pitch-envelope X-ray PNGs were visually inspected and copied into the listening package.


### ACE text2music DC remediation

Manual review of the original listening package caught a real false negative: `08_text2music_or_cover.mp3` was not music but DC offset plus low-level noise. The old gates missed it because upstream peak normalization hid the DC peak and K-weighted LUFS removes DC. The root cause was an OpenACE adapter contract violation: short user durations such as 4s were passed directly to upstream `text2music`, although ACE-Step documents a 10–600s generation-duration range; controlled T4 experiments showed the same settings collapse at 4s but produce normal harmonic/rhythmic audio at 10s. `ACEStepEngine.text_to_music` now generates at the upstream-safe minimum of 10s and then fits the real output back to the requested duration. A second adapter issue was also corrected: base-only `complete`/`lego`/`extract` tasks now use the documented base-model schedule (`inference_steps=32`, `shift=1.0`) instead of turbo-style defaults, while turbo tasks keep `8`/`3.0`.

Columns are `LUFS / peak / max_abs_dc_offset / dc_energy_ratio / sub20hz_energy_ratio`:

| ACE task | before | after |
|---|---:|---:|
| `vocal2bgm` | -13.63 / 0.81808 / 0.001651 / 0.000099 / 0.000387 | -8.04 / 0.89127 / 0.001874 / 0.000014 / 0.000596 |
| `instrument_layer` | -21.68 / 0.89127 / 0.001295 / 0.000287 / 0.000727 | -19.77 / 0.83353 / 0.001340 / 0.000376 / 0.002947 |
| `extract_stem` | -12.12 / 0.89127 / 0.000350 / 0.000003 / 0.000071 | -19.66 / 0.89127 / 0.000507 / 0.000027 / 0.025749 |
| `cover` | -16.28 / 0.89127 / 0.000675 / 0.000033 / 0.000411 | -13.06 / 0.89127 / 0.000982 / 0.000049 / 0.000534 |
| `repaint` | -13.25 / 0.89127 / 0.000746 / 0.000018 / 0.000201 | -10.21 / 0.89127 / 0.001169 / 0.000015 / 0.000811 |
| `text2music` | -25.59 / 0.89127 / 0.647935 / 0.985370 / 0.997280 | -16.93 / 0.89127 / 0.000826 / 0.000029 / 0.000543 |

`instrument_layer` was specifically rechecked and had no DC-offset defect before or after the remediation. The fixed 8s text2music MP3 and spectrogram are in `docs/gpu_verification_t4/`.

### Regression and limits

- Required fixture regression command exited 0: `OPENACE_CI_SYNTH_FIXTURE=1 pytest tests/test_gpu_acceptance_contract.py tests/test_soulx_cli_contract.py tests/test_acoustic_invariants.py tests/test_vram_lock.py tests/test_acestep_duration_contract.py tests/test_acestep_hardware_adapter.py tests/test_bootstrap_hardware_requirements.py` — 87 tests passed.
- Optional legacy MIDI-DDSP is a documented limitation, not a silent pass: legacy `crepe`/setuptools/packaging incompatibility remained after the allowed two install attempts.
- NeMo Parakeet full ASR-extra installation conflicts with the OpenACE NumPy 1.x dependency set. English reference preprocessing now uses a real local faster-whisper timestamp fallback; this is documented rather than represented as exact NeMo parity.
- Short acceptance clips prove end-to-end numerical/acoustic correctness on T4, not long-form musical taste or certified production loudness.


## Historical CPU-only baseline (superseded for real GPU quality)

Date: 2026-11-26
Environment used for that older baseline: CPU-only Linux sandbox; therefore all end-to-end orchestration audio used the explicitly labeled `OPENACE_CI_SYNTH_FIXTURE=1` fixture. **No claim of real neural output quality is made from this sandbox.** Real GPU acceptance is delegated to `scripts/verify_local_gpu.py` on a 12GB NVIDIA machine.

## Executive verdict

OpenACE is no longer a mock/MVP shell: it has a real local project model, strict acoustic invariant enforcement, a functional multi-canvas DAW-style browser workstation, real SoulX-Singer/ACE-Step subprocess adapters, working fixture-orchestrated render jobs, clip-aware playback/export, dynamic lyric MP4 generation, project-format exporters, MCP stdio/HTTP protocol tests, and MCP→SSE browser synchronization.

It is **not yet truthful to claim 100% commercial ACE Studio parity**. At that older checkpoint the largest blockers included absent physical GPU validation; the 2026-12-06 T4 section above now supplies that validation. Remaining blockers are shallow expression-curve engine conditioning, missing advanced piano-roll/arrangement editing depth, long-form human musical-quality validation, and unvalidated commercial-host project compatibility. These are tracked honestly in `PARITY_MATRIX.md` and `KNOWN_ISSUES.md`.

## Automated test evidence

Commands run in `/home/ubuntu/repos/OpenACE`:

```bash
.venv/bin/python -m compileall -q openace scripts
cd frontend && npm run build
.venv/bin/pytest -q
.venv/bin/pip check
```

Results:

- Python compile: passed.
- Frontend TypeScript + Vite production build: passed.
- Test suite: **19 tests passed**.
- Dependency consistency: `pip check` reported no broken requirements.
- Console regression check in Chrome: no passive-wheel errors and no application console errors after favicon fix.

Representative coverage:

- transposition preserves every adjacent semitone interval and does not fold/clamp octaves;
- F0 sanitization masks 0Hz/unvoiced frames and corrects isolated octave artifacts without destroying deliberate leaps;
- vowels anchor exactly at note starts and consonants occupy the 40–90ms preonset zone;
- unknown lyrics raise errors rather than becoming “la”;
- pitch automation is serialized into SoulX target F0 metadata;
- SoulX preprocess uses the upstream `-m preprocess.pipeline` module entrypoint;
- explicit fixture refuses to run unless `OPENACE_CI_SYNTH_FIXTURE=1`;
- ACE-Step Vocal2BGM uses the upstream `complete` task rather than an incorrect cover task;
- MIDI+LRC roundtrip preserves Unicode lyrics;
- `.ustx`, `.svp`, `.vpr` exporters emit structural project data;
- MP4 lyric video export completes and its duration matches the input audio within 0.15s;
- MCP stdio initialization/tool invocation works against a real MCP client;
- MCP streamable HTTP initialization/tool listing works against a real MCP client.

## Browser/end-to-end evidence

Primary screenshot index: `artifacts/e2e_screenshots/`

Key current screenshots:

- `14_synced_timeline.png` — arrangement, piano roll and automation share synchronized zoom/scroll.
- `15_responsive_transpose_synced.png` — responsive transport no longer clips Import audio; transpose controls visible.
- `16_repaint_range_transpose.png` — Alt-drag yellow repaint region on arrangement plus transpose controls.
- `testing_agent/01_new_project_layout.png` — independent QA initial/new-project layout.
- `testing_agent/03_lyrics_phonemes.png` — lyric edit and phoneme lane.
- `testing_agent/04_zoom_synchronized.png` — zoom synchronization.
- `testing_agent/05_automation_pitch.png`, `06_automation_air.png`, `07_automation_tension.png` — automation brush editing.
- `testing_agent/08_uploaded_reference_and_source.png` — reference/source upload slots.
- `testing_agent/09_vocal_render_completed.png` — fixture vocal render completion and diagnostics.
- `testing_agent/12_bgm_repaint_svc_completed.png` — fixture Vocal2BGM/repaint/SVC job completion.
- `testing_agent/13_playback_moving.png` — transport playback position advancing.
- `testing_agent/14_export_panel.png` — export center.

Independent QA recording:

- `/home/ubuntu/screencasts/rec-e487d0a3-36a4-4faa-9f16-b86846a32985/rec-e487d0a3-36a4-4faa-9f16-b86846a32985-edited.mp4`

## Independent QA defects found and fixed in this iteration

| Defect found by browser QA | Current verification |
|---|---|
| Vocal2BGM and repaint created overlapping accompaniment clips, causing arrangement/playback/export inconsistency | Repaint now replaces the prior generated accompaniment clip; playback schedules every clip; master export deduplicates current render path and clip path. |
| No transpose/翻调 control in UI | Transpose −12/−1/+1/+12 controls added; uniform shift preserves intervals. |
| MCP edits did not propagate to the open browser UI | MCP now persists then publishes to the local FastAPI SSE bus. Browser verification showed the visible note count changing 4→5 without manual reload. |
| Repaint was numeric-only, no box selection | Alt-drag arrangement region selection added and synchronized with numeric Start/End fields. |
| MP4 showed raw LRC tags and duration mismatch | Export now writes timed ASS subtitles, burns them through ffmpeg/libass, and explicitly clamps duration to the audio duration; regression test passes. |
| Transport clipped `Import audio`; New button text overflowed | Responsive transport CSS verified at 1272×837; both controls fit. |
| Arrangement labels were covered by clips | Redundant row labels removed; track identity remains in the dedicated track list/order/color strip. |
| Ctrl+wheel zoom emitted passive-listener console errors | `preventDefault` removed from React wheel handlers; repeat zoom produced no console errors. |
| Missing favicon caused a console 404 | SVG favicon added; subsequent browser check had no application console errors. |

## MCP/SSE verification details

1. Launched FastAPI workstation server with `OPENACE_CI_SYNTH_FIXTURE=1`.
2. Opened production frontend in Chrome/Playwright.
3. Posted the exact project payload shape used by the MCP loopback notifier to `/api/internal/project-updated`.
4. Browser track metadata changed from `4 notes` to `5 notes` without manual project switching/reload.
5. MCP stdio and streamable HTTP tests independently passed real client protocol initialization and tool invocation/listing.

## Audio/import verification details

- Uploaded an existing rendered WAV through `/api/import/audio`.
- API returned HTTP 200 and a new editable project containing four stable monophonic extracted notes.
- The endpoint returns HTTP 422 when no stable pitch contour exists rather than fabricating notes.

## Real GPU acceptance procedure

On a local 12GB NVIDIA machine:

```bash
git pull
python3 -m venv .venv
.venv/bin/pip install -e '.[gpu]'
python scripts/verify_local_gpu.py --hf-endpoint https://hf-mirror.com  # optional mirror
```

Expected artifacts:

- upstream source clones under `external/`;
- public model weights under `models/`;
- real SoulX inference smoke output;
- real ACE-Step inference smoke output;
- machine-readable `artifacts/local_gpu/report.json`.

This script intentionally removes `OPENACE_CI_SYNTH_FIXTURE` from child environments and is not a fixture test.

## Explicit non-claims / limitations

- No physical GPU inference was performed in this sandbox.
- No commercial ACE Studio proprietary assets, vocals, UI assets, or API keys are bundled.
- `.ustx`/`.svp`/`.vpr` files have structural tests but have not been opened in their licensed target applications.
- Automation lanes other than Pitch are not yet engine-conditioned.
- MP4 is synchronized lyric video, not polished commercial karaoke motion graphics.


## Final independent regression QA after defect fixes

A second persistent testing-agent run re-tested the production UI in real Chrome/Playwright at exactly 1272×837. Results are stored in `artifacts/e2e_screenshots/final_qa/`; recording: `/home/ubuntu/screencasts/rec-627854b9-e979-4b13-af47-06fbc93aab5c/rec-627854b9-e979-4b13-af47-06fbc93aab5c-edited.mp4`.

Passed in that run:

- transport fit at 1272×837, favicon/network/console health;
- piano-roll creation, Mandarin lyrics/phonemes, pitch/air/tension automation;
- transpose +1/-1 visible and correct;
- fixture vocal render, Vocal2BGM, repaint replacement (one accompaniment clip), playback URLs;
- all seven export formats;
- fresh MP4 duration within frame quantization and correctly timed Chinese ASS subtitles after installing host CJK font;
- MCP `add_note` live-updated the open browser from 3 to 4 notes through SSE.

That run exposed one remaining visualization bug: Alt-drag updated numeric repaint times but the yellow region was not drawn. This has now been fixed and specifically re-verified: the arrangement canvas contains 946 yellow-range pixels after Alt-drag, numeric fields display editor-friendly rounded values (`1.63`, `2.48`), and no console errors occurred (`artifacts/e2e_screenshots/17_repaint_range_visible_fixed.png`).

## Iteration 2 — piano-roll professional editing depth

Branch focus: marquee/multi-select, clipboard editing, velocity lane, quantization, and context-menu operations.

Implemented and verified:

- Select-tool marquee rectangle selects multiple notes on canvas.
- Shift-click additive selection and multi-note move/resize share one transaction.
- Multi-note pitch movement applies one uniform delta to every selected note, preserving adjacent semitone intervals exactly while constraining the whole gesture to the editable pitch range.
- Ctrl+C/Ctrl+V/Ctrl+D copy, paste at playhead, and duplicate selected notes; the toolbar and right-click menu expose the same operations.
- Q/Quant button quantizes selected notes (or all notes when nothing is selected) to the active grid.
- Bottom velocity lane edits per-note velocity by dragging; velocities persist and are exported through MIDI/VPR paths.
- Right-click context menu exposes Copy/Paste/Duplicate/Quantize/Delete.
- Repaint overlay no longer pollutes arrangement by default; it appears only after an explicit nonzero region is drawn or entered.
- Toolbar density/polish adjusted so edit controls fit without clipped hint text.

Automated regression added: `tests/test_piano_roll_e2e.py` launches an isolated FastAPI server and drives system Chrome through Playwright. It verifies three-note creation, marquee selection of two notes, clipboard paste/duplicate producing seven notes, velocity-lane editing below velocity 20, context-menu visibility, and zero browser console errors.

Current full-suite result after this iteration: **20 tests passed**; frontend production build passed; backend compile passed.

Independent adversarial QA then verified the feature in visible Chrome at exact 1400×900 with a 1272×837 responsive glance (`artifacts/e2e_screenshots/piano_depth_qa/`). It confirmed marquee visuals, clipboard/duplicate persistence, undo/redo, multi-select movement, velocity persistence, context-menu operations, repaint overlay behavior, toolbar fit, and zero console/network failures. QA exposed one real defect: negative horizontal multi-note movement was swallowed because the grid-snapping helper clamped negative deltas to zero. This was fixed by separating absolute-position snapping (`snap`) from signed gesture snapping (`snapDelta`), and the automated Chrome regression now explicitly verifies that moving two selected notes later/up then earlier/down restores their exact start ticks and pitches. A final independent targeted real-Chrome recheck (`artifacts/e2e_screenshots/piano_depth_qa/final_recheck/`) confirmed exact restoration `(840,61)/(1440,63) → (360,60)/(960,62)` with no console or network failures.

## Iteration 3 — arrangement waveform truth and independent clip movement

Branch focus: remove fake waveform visualization and make arrangement editing semantics match playback/export.

Implemented and verified:

- Audio clips now decode their real render files in the browser and draw measured waveform peaks; placeholder occupancy stripes were removed.
- Audio clips drag independently rather than moving the entire track.
- Contiguous vocal notes drag as grouped musical phrases while preserving relative spacing.
- Signed drag deltas work in both directions and clamp only at the timeline boundary.
- Playback/master export already consume `clip.start_ticks`, so arrangement clip movement is reflected in the actual audio path rather than being a visual-only operation.
- New isolated-server real-Chrome regression `tests/test_arrangement_e2e.py` generates asymmetric test-only fixture audio, verifies decoded waveform pixels inside the clip interior, and verifies clip dragging `0 → 480 → 0` ticks with backend persistence and no browser console errors.

Independent arrangement QA initially exposed a real live-playback scheduling defect: a clip moved later in the timeline rendered/exported correctly but started immediately in WebAudio playback. `App.tsx` now schedules future clips with an AudioContext delay while positive seeks still start immediately at the correct intra-clip offset. The regression test instruments `AudioBufferSourceNode.start` and verifies a 480-tick clip delay schedules `when-now≈0.5s` with `offset=0`.

Final independent real-Chrome recheck passed: decoded varying waveform remained visible; clip drag persisted `0→480→0`; future playback measured `when-now=0.500s`, `offset=0`; positive seek measured `offset=0.5`; contiguous vocal phrase movement remained exact; repaint Alt-drag remained intact; zero console/network failures. Focused evidence is indexed in `artifacts/e2e_screenshots/arrangement_qa/`.

Validation after the fix: frontend production build passed; Python compile passed; full automated suite reached 21 passed.

## Iteration 4 — arrangement trim/split with source-time correctness

Branch focus: turn arrangement clips from movable render-file references into editable timeline segments.

Implemented and verified:

- `AudioClip.offset_ticks` now represents the source-file insertion point; `duration_ticks` is the visible timeline segment length.
- Left/right edge dragging trims or re-extends clips within source bounds. Left trims move `start_ticks`, `offset_ticks`, and `duration_ticks` together so source-time continuity is preserved.
- Right-click `Split at cursor` creates contiguous non-overlapping clips whose offsets remain sample-accurate in tick time.
- WebAudio playback honors timeline delay, source offset, and segment duration. A rapid duplicate-start race is guarded while buffers decode.
- Master WAV export slices the same source offset/duration rather than always rendering the entire file.
- Waveform rendering remaps to the visible segment rather than compressing the whole source into every trimmed clip.
- `tests/test_arrangement_e2e.py` verifies trim `(480,480,960)`, split into `(480,480,480)+(960,960,480)`, and playback delay/offset/duration `(0.5,0.5,0.5)` plus `(1.0,1.0,0.5)`.
- `tests/test_interop.py::test_master_export_honors_clip_source_offset_and_duration` verifies backend export slicing.

Independent visible-Chrome QA passed: trim cursor/handles, waveform remapping (quiet/loud spans match source regions), split menu, contiguous clips, undo/redo, outward re-extension, positive seek, master export placement, and zero console/network errors. Evidence is indexed in `artifacts/e2e_screenshots/arrangement_trim_qa/`.
Validation after iteration 4: frontend production build passed; Python compile passed; full automated suite reached 22 passed.


## Iteration 5 — truthful Dynamic expression post-processing

Branch focus: make the Dynamic lane affect rendered audio without falsely claiming unsupported neural conditioning.

Implemented and verified:

- `openace/core/expression.py` interpolates Dynamic automation in project time and applies it as post-render gain: neutral `0.5`, ±6 dB range, vectorized sample-rate interpolation, and uniform peak protection above `0.98`.
- Vocal render output is rewritten after processing; diagnostics and completed jobs explicitly label `Dynamic lane gain post-processing (not neural conditioning)`.
- Empty lanes remain transparent AI/auto mode.
- The normalized automation lane neutral guide now represents value `0.5` instead of an arbitrary visual position.
- Unit tests verify interpolation, relative gain, transparent empty lanes, and clipping protection.
- Explicit fixture integration proves a rendered two-note vocal becomes measurably louder across a rising curve and that job provenance remains visible.

Independent visible-Chrome QA drew exact endpoints `(0,0.0)` and `(960,1.0)`, rendered fixture audio, and measured first/second note RMS `0.17056 → 0.34032` (`2.00×`) with peak `0.726`, no clipping, working playback, and zero console/network errors. QA initially exposed that the final job message dropped the Dynamic provenance; this was fixed and covered by regression assertion. Evidence is indexed in `artifacts/e2e_screenshots/dynamic_expression_qa/`.
Validation after iteration 5: frontend production build passed; Python compile passed; full automated suite reached 26 passed.


## Iteration 6 — durable render-job recovery

`RenderService` atomically persists job records in `data/renders/jobs.json` on every state publication. Iteration 6 initially converted interrupted queued/running jobs into explicit failures to avoid silent loss or misleading perpetual-running state. Iteration 21 supersedes that fallback with automatic requeue for jobs whose original inputs are durable; legacy jobs missing required inputs still fail loudly.

## Iteration 7 — phoneme placeholder validation enforcement

Manual and generated phoneme inventories now both pass through `validate_phoneme_inventory`; a manually supplied literal placeholder `la` is rejected instead of slipping through editing/persistence. Regression coverage verifies `ensure_note_phonemes` raises `PhonemeError` for that forbidden placeholder.

## Iteration 8 — per-note vibrato editing consumed by SoulX F0

Implemented and verified:

- Piano-roll note bodies draw a parameter-driven vibrato indication when `note.vibrato` exists.
- Toolbar/context-menu vibrato editor supports enable/disable, start ratio, depth cents, rate Hz, and phase. Changes are transactional, so one undo restores the prior state.
- `tests/test_acoustic_invariants.py` now proves vibrato changes SoulX target F0 metadata rather than remaining editor-only data.
- `tests/test_piano_roll_e2e.py` opens the real context menu in Chrome, enables vibrato, edits depth to `80¢`, verifies backend persistence, and verifies Ctrl+Z removes it as one transaction.

Browser QA evidence:

- Initial real-Chrome QA (`artifacts/e2e_screenshots/vibrato_qa/`) verified exact UI/backend persistence (`start_ratio=0.6`, `depth_cents=80`, `frequency_hz=6.2`, `phase=1.43`), one-step undo/redo, note-body indication, and zero console/network failures. It exposed a low-note context-menu popover overflow into the automation lane.
- The overflow was fixed by clamping editor placement inside the piano-roll wrap. Focused revalidation (`artifacts/e2e_screenshots/vibrato_qa_clamp/`) measured the low-note popup fully inside the wrap with bottom `623` vs wrap bottom `643`, controls still usable, toolbar placement correct, and zero console/network failures.

## Iteration 9 — per-note pitch handles and continuous F0 interpolation

Implemented and verified:

- Added the piano-roll `∿` pitch-handle tool (`P`). Clicking a note creates a handle, dragging moves it, and Alt+click deletes it. Handles and linear pitch segments are drawn directly on note bodies.
- Replaced exact-frame-only `note.pitch_curve` consumption with continuous linear interpolation shared by the SoulX metadata builder and diagnostic target-F0 curve.
- `tests/test_acoustic_invariants.py` proves a `0→100¢` pitch-handle ramp is interpolated into both SoulX target F0 and diagnostic target F0 at intermediate frames.
- `tests/test_piano_roll_e2e.py` creates two handles in real Chrome, verifies positive/negative cent persistence, drags an existing handle lower, Alt-click deletes it, and verifies backend state.

Browser QA evidence:

- Real-Chrome QA (`artifacts/e2e_screenshots/pitch_handles_qa/`) verified toolbar/`P` activation, exact signed handle persistence, crossing drags with sorted output, Alt-click deletion, disk persistence, undo/redo, green segment rendering, and zero console/network failures.
- QA found no blocking defect. It flagged cramped default-row handles and missing numeric precision feedback; follow-up polish enlarged handles slightly, renamed the toolbar control to `∿ Pitch`, and added a live `offset ms · ±cents` readout while dragging.

## Iteration 10 — arrangement clip fades and clip gain

Implemented and verified:

- `AudioClip` now persists `fade_in_ticks`/`fade_out_ticks`; arrangement top-corner handles drag linear fades, waveform peaks are attenuated by the fade envelope, and split redistributes fades so internal cut edges do not acquire unintended fades.
- WebAudio playback schedules real `AudioParam` gain ramps for clip fades; `gain_db` is now also honored in monitor playback instead of remaining dead model data.
- Master WAV export applies the same linear fade envelopes to source slices and honors `gain_db` in clip mixing.
- `tests/test_interop.py` verifies exported fade-in/fade-out shape; `tests/test_arrangement_e2e.py` drags both fade handles in real Chrome, verifies persistence, observes at least two audio-param ramp calls during playback, and verifies split fade redistribution.

Browser QA evidence:

- Real-Chrome QA (`artifacts/e2e_screenshots/arrangement_fades_qa/`) verified fade persistence/direction, waveform attenuation, body/trim/fade zone separation, split redistribution, and real AudioParam ramps. It exposed two defects: visible inner fade endpoints were not hit-testable, and outward trim could restore `2399` rather than `2400` ticks due floored decode duration.
- Fixes made endpoint dragging authoritative, enlarged handles, rounded decoded source-end ticks, and exposed numeric clip gain in the clip context menu. Focused recheck (`artifacts/e2e_screenshots/arrangement_fades_fix_qa/`) verified endpoint dragging without clip movement, exact `2400`-tick restoration, and stepped gain persistence; it exposed direct `-6` typing coercion.
- The gain input is now uncontrolled while typing and commits only complete numeric input, preserving negative signs. The arrangement regression covers endpoint dragging and `-6 dB` persistence.

## Iteration 11 — diagnostic target pitch consistency

The diagnostic target-F0 curve now includes the track-level pitch automation envelope in addition to per-note pitch handles and vibrato, matching the SoulX metadata path. Regression coverage verifies the automated target differs by the expected interpolated cents at intermediate frames.

## Iteration 12 — Air lane high-frequency DSP

The Air automation lane now affects rendered vocals as explicitly labeled post-render DSP rather than remaining editor-only data. The implementation extracts the 3 kHz+ residue already present in the rendered vocal and reinforces or attenuates it according to the lane; it does not inject synthetic noise or pretend SoulX has neural Air conditioning. Unit coverage verifies high-frequency content increases across a rising Air envelope and empty lanes remain transparent; fixture-render integration verifies the lane reaches the job pipeline and final provenance message.

## Iteration 13 — manual phoneme override and sequence-correct timing

Manual note phonemes can now be edited from the piano-roll context menu as space-separated symbols, timed by the backend, validated against empty/placeholder/no-vowel input, and reset to automatic lyric-derived phonemes. Phoneme timing is now sequence-correct: only pre-vowel consonants receive negative beat-preonset offsets, while post-vowel consonants remain after the beat-anchored vowel. Real-browser regression covers override persistence/reset and English coda placement; backend callers pass exact project-tempo note durations.

## Iteration 14 — cross-track clipboard regression proof

Real-browser regression now proves note clipboard state survives switching to a newly created vocal track and pastes the copied note into that track. This closes the cross-track clipboard gap; large-project sustained-performance profiling remains open.

## Iteration 15 — draggable beat-anchored phoneme boundaries

Implemented and verified:

- Phoneme lane rendering now positions segments by real `start_ms`/`duration_ms` relative to the beat-anchored note start, including negative pre-vowel consonants, and scales with the shared piano-roll zoom.
- Internal boundaries, first-consonant onset, and final end expose visible drag handles. The first-vowel 0ms anchor is locked; drags move contiguous neighbor boundaries transactionally with positive-duration constraints and a live millisecond readout.
- Backend validation rejects positive/nonpositive durations, gaps, overlaps, and first-vowel starts not anchored at 0ms. Generated timing now caps multi-coda allocation so short notes still end exactly at note duration rather than overrunning it.
- `tests/test_acoustic_invariants.py` covers invalid manual timing and short multi-coda exact end timing; `tests/test_piano_roll_e2e.py` drags a real English `sing` vowel/coda boundary in Chrome, verifies backend contiguity/persistence, and verifies Ctrl+Z restoration.

Browser QA evidence:

- The first independent QA run exposed a stale-backend false positive (`s/ŋ/ɪ` ordering from an old server process). After restarting from the current working tree, focused visible-Chrome QA in `artifacts/e2e_screenshots/phoneme_boundaries_qa/` passed: correct `s(-45,45), ɪ(0,1055), ŋ(1055,70)` layout, internal/onset/end dragging, persistence, exact undo/redo, col-resize hit zones, no accidental breath creation, and no console errors.
- Key evidence: `rerun_01_phonemes_before.png`, `rerun_05_after_three_drags.png`, `PHONEME_BOUNDARIES_RERUN_REPORT.md`, and `phoneme_rerun_results.json`.

Validation after iteration 15: frontend production build passed; full automated suite reached 39 passed.

## Iteration 16 — Energy/Tension expression DSP

Implemented and verified:

- Energy automation now affects rendered vocals as explicitly labeled post-render harmonic-density DSP. Positive values add harmonics through parallel soft saturation of the actual vocal; negative values blend toward a softened low-passed version. Peak protection prevents clipping.
- Tension automation now reinforces or attenuates the 0.9–5.5 kHz articulation/presence band extracted from the actual vocal. It is distinct from Air's breathy 3 kHz+ residue and explicitly labeled as non-neural DSP.
- RenderService applies Energy/Tension after Dynamic/Air, rewrites the WAV when any lane is active, and exposes lane names in final job messages plus explicit provenance in `diagnostic.png`.
- Unit coverage proves positive Energy increases harmonic density, positive Tension increases presence-band level, and empty lanes remain transparent. Fixture integration verifies the completed job message.

Browser/audio QA evidence:

- Independent visible-Chrome QA in `artifacts/e2e_screenshots/expression_energy_tension_qa/` restarted a current fixture backend, drew exact neutral→high Energy/Tension curves, rendered, verified undo/redo/reload persistence, job text `completed with Energy/Tension post-processing`, diagnostic non-neural provenance, playback, and zero console/network errors.
- Isolated positive late-window measurements versus neutral: Energy-only total RMS `2.109×` and 0.9–5.5k RMS `3.394×`; Tension-only total RMS `1.020×` and 0.9–5.5k RMS `1.202×`; combined total RMS `2.149×` and 0.9–5.5k RMS `4.677×`. Negative curves reduced the late presence band to `0.799×` without clipping.
- Key evidence: `06_energy_tension_job_card.png`, `evidence_isolated_audio_comparison.png`, `evidence_diagnostic_provenance_crop.png`, `ENERGY_TENSION_QA_REPORT.md`, and `energy_tension_results.json`.

Validation after iteration 16: frontend production build passed; full automated suite reached 43 passed.

## Iteration 17 — Falsetto spectral-tilt DSP

Implemented and verified:

- Falsetto automation now affects rendered vocals as explicitly labeled post-render spectral-tilt DSP. Positive values thin the ≤650 Hz chest-resonance band and reinforce existing >2.2 kHz vocal residue; negative values create a chestier/pressed tilt. It intentionally does not shift F0 and injects no synthetic noise.
- RenderService applies Falsetto after the other expression lanes, exposes it in job messages, and writes `Falsetto lane spectral-tilt DSP (not neural conditioning)` into diagnostic provenance.
- Unit coverage proves positive tilt decreases low/high spectral ratio without moving the dominant pitch, negative tilt increases chest ratio, and empty lanes remain transparent. Fixture integration verifies the completed job message.

Browser/audio QA evidence:

- Independent visible-Chrome QA in `artifacts/e2e_screenshots/expression_falsetto_qa/` restarted a current fixture backend, drew exact neutral→high Falsetto curves, verified undo/redo/reload persistence, job text `completed with Falsetto post-processing`, diagnostic non-neural provenance, playback, and zero console/network errors.
- Positive measured late-window chest band fell to `0.802×` and upper/chest tilt rose to `1.148×`; negative chest band rose to `1.177×` and upper/chest tilt fell to `0.911×`. Dominant F0 remained exactly `260.87 Hz` in neutral, positive, and negative renders.
- Fixture limitation is explicitly recorded: the CI fixture has almost no pre-existing >2.2 kHz residue, so absolute upper-residue reinforcement is not meaningfully measurable in fixture mode even though directional tilt is verified.
- Key evidence: `05_falsetto_job_card.png`, `evidence_falsetto_audio_analysis.png`, `evidence_diagnostic_provenance_crop.png`, `FALSETTO_QA_REPORT.md`, and `falsetto_results.json`.

Validation after iteration 17: frontend production build passed; full automated suite reached 47 passed.

## Iteration 18 — automatic arrangement crossfades

Implemented and verified:

- Overlapping clips on the same arrangement track now receive automatic equal-power crossfades. Earlier/outgoing clips use cosine-shaped attenuation and later/incoming clips use complementary sine-shaped gain; no clip metadata mutation or manual fade overwrite is required.
- Master WAV export applies the same overlap envelopes vectorized at audio rate. Regression coverage verifies exact boundary/midpoint gains and exported overlap energy shape.
- WebAudio playback composes manual fades, clip gain, and automatic crossfades into scheduled `AudioParam` automation with 12-point equal-power approximations per overlap.
- Arrangement waveforms attenuate according to automatic crossfade gain. Cyan overlap shading, complementary curves, and a compact `XF` badge visualize the automatic region without overwriting manual fades.

Browser/audio QA evidence:

- Independent visible-Chrome QA in `artifacts/e2e_screenshots/arrangement_crossfade_qa/` used real UI drags to create overlap and verified cyan shading confined to x `231–288`, correct outgoing/incoming curve direction, undo/redo removal/restoration, trim following, 26 scheduled AudioParam ramps, manual fade composition, playback, and zero console/network errors.
- Export measurement: overlap/outside broadband RMS `0.997×` versus simple summing reference `~1.414×`; outgoing low-band cosine correlation `0.99988`; incoming high-band sine correlation `0.99962`.
- Initial QA found the long `auto xfade` label crowded the clip label. It was replaced with a compact `XF` badge; focused recheck (`evidence_xf_badge_zoom.png`) confirmed clear separation and understandable curves.
- Key evidence: `evidence_crossfade_visual_states.png`, `evidence_crossfade_export_analysis.png`, `evidence_xf_badge_zoom.png`, `ARRANGEMENT_CROSSFADE_QA_REPORT.md`, `XF_BADGE_RECHECK_ADDENDUM.md`, and `crossfade_results.json`.

Validation after iteration 18: frontend production build passed; full automated suite reached 49 passed.

## Iteration 19 — arrangement clip context operations

Implemented and verified:

- Arrangement clip context menus now support Copy, Paste at cursor, Duplicate, Delete, Split at cursor, and numeric gain. Empty arrangement space exposes Paste at cursor when the internal clip clipboard is populated.
- Pasted clips preserve path, label, source offset, visible duration, manual fades, and gain. Paste works across audio-capable tracks at snapped cursor position; Duplicate inserts immediately after the source clip. All mutations participate in normal undo/redo.
- Menus are compact two-column grids with inline gain editing and measured-position clamping inside the 132px arrangement strip.

Browser QA evidence:

- Independent visible-Chrome QA in `artifacts/e2e_screenshots/arrangement_clip_ops_qa/` verified copy is non-mutating, same-track and cross-track paste at tick `2400`/`2760`, exact preservation of `offset_ticks=240`, `duration_ticks=960`, `fade_in=120`, `fade_out=120`, `gain_db=-6`, duplicate insertion at `960`, delete/undo/redo, crossfade behavior after dragging a duplicate into overlap, playback, WAV export, and zero console/network errors.
- Initial QA found the full menu overflowed into the piano roll and sidebar. Two focused rechecks diagnosed a CSS specificity failure and then a residual 2px clamp error. The final implementation uses the measured 130px full-menu height with 1px top/bottom containment inside the 132px strip; empty menus retain 4px margins.
- Key evidence: `evidence_clip_ops_montage.png`, `evidence_menu_overflow_recheck_montage.png`, `evidence_menu_overflow_recheck2_montage.png`, `ARRANGEMENT_CLIP_OPS_QA_REPORT.md`, both menu addenda, and `clip_ops_results.json`.

Validation after iteration 19: frontend production build passed; arrangement browser regression passed; full automated suite remains 49 passed.

## Iteration 20 — large-project piano-roll performance architecture

Implemented and verified:

- The piano-roll static scene and moving playhead are now separate stacked canvases. Playback no longer repaints thousands of notes/grid rows every frame; the overlay is pointer-transparent and the static canvas remains interactive.
- Canvas backing stores in PianoRoll, ArrangementView, and AutomationLane resize only when dimensions actually change. Per-note gradients are cached.
- Dense views use honest level-of-detail rendering: when more than 220 notes are visible, unreadable overlapping labels/strokes are elided and solid fills replace gradients. Sparse projects retain full labels, phonemes, gradients, strokes, vibrato, and pitch-handle detail.
- `tests/test_performance_e2e.py` seeds 3000 dense overlapping notes, continuously scrolls within the dense region at 1400×900@2x, and asserts at least 55 FPS with p95 frame time ≤22ms.

Performance evidence:

- Automated regression evidence in `artifacts/e2e_screenshots/performance_large_project/performance_metrics.json`: playback `60.002 FPS`, p95 `16.7ms`; continuous dense scrolling `60.002 FPS`, p95 `16.7ms` with 3000 notes at 1400×900@2x.
- Independent visible-Chrome QA in `artifacts/e2e_screenshots/piano_performance_qa/` verified sparse labels/phonemes/gradients/handles, selection/marquee/move/zoom/scroll/static redraw, playhead alignment, dense LOD rendering, dense click/drag/undo, playback `59.34 FPS` p95 `16.8ms`, continuous dense scrolling `60.00 FPS` p95 `16.7ms`, and zero console/network errors.
- Key evidence: `dense_project_dpr2.png`, `performance_metrics.json`, `01_sparse_initial.png`, `14_dense_playhead_late.png`, `PIANO_PERFORMANCE_QA_REPORT.md`, and `piano_performance_results.json`.

Validation after iteration 20: frontend production build passed; performance regression passed; full automated suite reached 50 passed.

## Iteration 21 — automatic render-job requeue after restart

Implemented and verified:

- `RenderJob` now durably stores source audio, reference voice, caption, and repaint interval inputs required to reconstruct music/SVC work. SVS jobs are recoverable from project/track identity alone.
- FastAPI startup scans persisted queued/running jobs. Recoverable jobs are reset to `queued`, marked `requeued after backend restart`, and rerun serially through the same render service. Legacy jobs lacking required inputs become explicit failures instead of silently disappearing.
- CLI, MCP, and HTTP job creation all persist the same recovery inputs.
- Backend regressions prove: interrupted SVS jobs requeue and complete through `recovery_coro`; repaint source/caption/start/end survive a service restart; unrecoverable legacy music jobs fail loudly; duplicate in-process recovery scans do not schedule the same job twice.
- End-to-end restart proof launched the real FastAPI service with `OPENACE_CI_SYNTH_FIXTURE=1`, created a project/note/job, killed the backend, restored the job to a simulated power-loss running state in `jobs.json`, restarted the backend on the same data directory, and observed the job automatically complete with real output and diagnostic files. Evidence: `artifacts/e2e_screenshots/render_recovery_proof.json`.

Validation after iteration 21: frontend production build passed; Python compile passed; full automated suite reached 53 passed, including the real FastAPI restart/requeue regression.

## Iteration 22 — track-level context operations

Implemented and verified:

- Track cards now provide both right-click and visible `⋯` entry points to a real context menu: duplicate, move up/down, six color swatches, and delete.
- Duplicate performs a deep copy with fresh track/note/clip/breath IDs, inserts immediately after the source, and selects the copy. Delete/reorder/color are undoable project operations persisted through the existing project API.
- Menu geometry clamps inside narrow and short viewports; Escape/outside click close it. Zero-track deletion is safe and undoable rather than crashing the workstation.
- `tests/test_track_operations_e2e.py` verifies exact backend persistence for duplicate content/fresh note IDs, reorder, color, delete, undo/redo, menu close behavior, and zero console errors. Evidence: `artifacts/e2e_screenshots/track_operations/`.
- Independent visible-Chrome QA in `artifacts/e2e_screenshots/track_operations_qa/` verified top/bottom/narrow clamping, duplicate fresh IDs/selection, arrangement color propagation, delete/undo/redo, reload persistence, single-track delete-all recovery, and rename/mute/solo/volume/pan/add-track regressions with zero console/network failures.

Validation after iteration 22: frontend production build passed; Python compile passed; full automated suite reached 54 passed.

## Iteration 23 — standards-compliant WAV master loudness

Implemented and verified:

- Replaced approximate master normalization with a ffmpeg-validated export pipeline. OpenACE first applies transparent constant-gain normalization when true-peak headroom permits; when linear gain cannot satisfy both targets it falls back to two-pass ffmpeg `loudnorm` using measured input statistics.
- Export validation independently measures the final WAV with ffmpeg EBU R128 loudness/true-peak statistics. Compliant output must be within ±0.3 LU of `-14.0 LUFS` and strictly below `-1.0 dBTP`; otherwise export raises a loud error rather than silently shipping a false master. Silence remains a explicit no-signal bypass because integrated loudness is undefined.
- Regression coverage now proves both a sustained musical mix and peaky material whose linear normalization cannot fit under the true-peak ceiling. Existing clip offset/fade/crossfade tests continue to pass with oscillating program material rather than physically impossible constant-DC loudness fixtures.
- Evidence in `artifacts/loudness_validation.json`: musical input `-20.44 LUFS/-15.21 dBTP` exported as `-13.95 LUFS/-8.77 dBTP`; peaky input `-19.72 LUFS/-1.05 dBTP` exported through the dynamic fallback as `-14.11 LUFS/-1.10 dBTP`.
- ffmpeg is now explicitly documented as a required local runtime dependency for standards-compliant WAV/MP4 export.

Validation after iteration 23: frontend production build passed; Python compile passed; full automated suite reached 56 passed.

## Iteration 24 — local ASR lyrics in audio import

Implemented and verified:

- `/api/import/audio` now combines librosa/pYIN monophonic transcription with local faster-whisper word-level timestamps. The endpoint runs both CPU-heavy stages in worker threads, stores the detected language on the imported track, and assigns each ASR word once to the note with maximum temporal overlap or a near onset within 300ms.
- Import fails loudly when ASR produces no timestamped words or none can be aligned. Unaligned notes remain visually blank; the piano roll no longer draws em-dash pseudo-lyrics for empty notes. No `la`, `啦`, hyphen, or fabricated placeholder is inserted.
- The TransportBar import control now shows `Transcribing audio…` and disables the file input while ASR/pitch extraction is in progress.
- Unit/API regressions cover Chinese concatenation, English spacing, near-onset tolerance, per-word single assignment, successful endpoint persistence, and loud failure when words cannot align.
- Real validation with the tiny faster-whisper model against the local SoulX example vocal produced 13 timestamped words, 44 extracted notes, 13 aligned words, 11 lyric-bearing notes, language `en`, and zero placeholder lyrics. Committed evidence redacts lyric text: `artifacts/asr_import_validation.json`.
- Independent visible-Chrome QA uploaded the real MP3 through the browser. It verified the busy state, English track metadata, 44 rendered notes, visible real lyric text, zero white-text pixels on sampled empty-lyric notes after the em-dash fix, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/asr_import/fix_04_after_import_settled.png`, `ASR_IMPORT_FIX_RECHECK_REPORT.md`, `asr_import_fix_results.json`, and the recheck montage.

Validation after iteration 24: frontend production build passed; Python compile passed; full automated suite reached 60 passed.

## Iteration 25 — OpenUtau 0.10 USTX contract correction

Implemented and verified:

- Cloned and inspected the actual OpenUtau source (`external/OpenUtau`, validation reference only) instead of guessing the file format. Corrected `.ustx` export to the current 0.10 contract: no serialized top-level `resolution` because OpenUtau marks it `YamlIgnore` and fixes it at 480, exact serialized `UNote` keys, and mandatory two-point default pitch data because OpenUtau validation indexes `pitch.data[0]`.
- Fixed real unit mismatches: pitch-handle cents now convert to OpenUtau 0.1-semitone `y` units; OpenACE vibrato start ratio converts to OpenUtau end-weighted vibrato length, frequency to millisecond period, depth/phase within OpenUtau ranges; linear track volume converts to OpenUtau's -24..+12 dB fader scale; pan converts from -1..1 to -100..100; hex colors map to nearest named OpenUtau palette color; the phonemizer id is the real `OpenUtau.Core.DefaultPhonemizer`.
- Automation now uses OpenUtau curve schema (`abbr`, `xs`, `ys`). Dynamic maps from normalized ±6dB to OpenUtau `dyn` decibel×10 units and pitch deviation maps directly to `pitd` cents. Voice parts include beat-aligned durations.
- Manual phoneme symbols remain overrides, but OpenACE millisecond offsets are no longer falsely written into OpenUtau's tick-delta `offset` field.
- Source-derived regressions cover exact note shape/default pitch points, unit conversions, vibrato conversion, curve schema, phoneme override shape, color/phonemizer/track units, non-480 PPQ scaling into OpenUtau’s fixed resolution, and beat-aligned part duration.
- Independent visible-Chrome QA clicked the real USTX export control, verified the browser download/backend HTTP 200, UI health, parsed `ustx_version=0.10`, exact note keys, pitch/vibrato/curve/track conversions, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/ustx_contract/`, especially `USTX_CONTRACT_QA_REPORT.md`, `ustx_contract_export.ustx`, and `02_workstation_after_ustx_click.png`.

Validation after iteration 25: frontend production build passed; Python compile passed; full automated suite reached 62 passed.

## Iteration 26 — Synthesizer V SVP contract correction

Implemented and verified:

- Corrected `.svp` export using OpenUtau's real SVP importer as a source reference. Vocal groups now have deterministic UUIDs and `mainRef` carries matching `groupID`, blick offsets, database name, and voice defaults instead of hiding voice metadata in an ignored group field.
- Fixed vibrato time units: `tF0VbrStart` is now seconds within the note rather than incorrectly writing OpenACE's ratio directly.
- Pitch, Dynamic, Tension, and Air automation now export as flattened blick/value curves: pitchDelta in semitones, loudness in dB, tension/breathiness centered into -1..1. Timing remains scaled through the 705600000-blicks-per-quarter contract.
- Source-derived regressions cover group/reference identity, database/voice shape, vibrato depth/frequency/start seconds, and exact flattened automation values.
- Independent visible-Chrome QA clicked the real SVP export control, verified browser download/backend HTTP 200, UI health, matching group/mainRef IDs, correct vibrato/automation values, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/svp_contract/`.

Validation after iteration 26: frontend production build passed; Python compile passed; full automated suite reached 63 passed.

## Iteration 27 — USTX arrangement wave parts

Implemented and verified:

- `.ustx` export no longer silently drops arrangement audio clips. Each clip becomes a real OpenUtau `wave_parts` entry with measured `file_duration_ms`, a path relative to the exported project, fixed-480 tick-scaled `position`, source-offset `skip`, computed `trim`, and scaled `fadein`/`fadeout`.
- The trim calculation follows OpenUtau's actual `UWavePart.UpdateDuration` semantics so the host derives exactly the OpenACE clip duration from full source duration minus skip/trim. Missing/unmeasurable audio fails loudly instead of writing a false part.
- No invalid schema extensions or fake per-clip gain fields are emitted; per-clip gain remains a documented interoperability limitation because UWavePart has no such field.
- Regression coverage proves non-zero start/offset/duration/fades, measured duration, relative path, exact derived duration, and absence of invalid extra keys.
- Independent visible-Chrome QA clicked the real USTX export control and verified HTTP 200, UI health, exact wave-part schema, `position=480`, `skip=240`, `trim=240`, derived duration 480, fades, relative path, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/ustx_wave_parts/`.

Validation after iteration 27: frontend production build passed; Python compile passed; full automated suite reached 64 passed.

## Iteration 28 — Bidirectional USTX project import

Implemented and verified:

- Added a source-derived OpenUtau 0.10 importer covering project name, tempo/time signature, track color/type/mute/solo/volume/pan, voice notes and lyrics, intentional pitch curves, vibrato, phoneme overrides, dyn/pitd automation, and wave clips.
- Importer follows inverse source semantics: OpenUtau pitch `y` units are converted back to cents; vibrato end-weighted `length` becomes OpenACE `start_ratio`; `period` becomes frequency; `dyn` decibel×10 becomes normalized automation; wave `skip/trim` reconstructs source offset and visible duration.
- Mandatory untouched OpenUtau two-point pitch serializer defaults are not mistaken for user automation. Missing or malformed USTX structure fails loudly. Internal USTX project names are preserved rather than replaced by upload filenames.
- The transport bar now exposes a working visible **Import USTX** control wired through `/api/import/ustx`, React project state, undo history reset, and SSE-compatible persistence.
- Regression coverage round-trips notes, Chinese lyrics, user pitch curves, vibrato, phoneme override, dyn/pitd automation, track units, wave timing/fades/path/label, and the HTTP endpoint.
- Independent visible-Chrome QA imported a full Chinese USTX fixture through the real file chooser and verified HTTP 200, internal title `USTX 导入验证`, notes/lyrics, 100 BPM, 3/4, track units/color/type, pitch/vibrato/phoneme/automation restoration, wave timing/fades/path/label, UI health, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/ustx_import/`.
- Browser single-file upload cannot access arbitrary sibling media beside the original USTX; unresolved external relative wave media is now explicitly documented instead of silently fabricated.

Validation after iteration 28: frontend production build passed; Python compile passed; full automated suite reached 66 passed.

## Iteration 29 — Validated Cantonese lyric frontend

Implemented and verified:

- Added `pycantonese` as a real dependency and implemented validated tone-bearing Jyutping extraction for Cantonese Han lyrics. Unsupported non-CJK characters and pronunciationless characters fail loudly; no syllable fallback exists.
- Cantonese editor phonemes now decompose onset, nucleus, and coda into explicit IPA-like tokens, including syllabic nasals `m̩`/`ŋ̩`. First vowels remain beat-anchored and post-vowel codas remain after the beat.
- SoulX score metadata now emits exact `yue_<jyutping>` phones validated against the real SoulX phone set, canonical language `Cantonese`, and Cantonese reference preprocessing instead of the previous deliberate unsupported-language error.
- Regression coverage verifies exact `我愛你` Jyutping/tokens, syllabic `唔`, loud rejection of invalid input, exact `yue_ngo5/yue_oi3/yue_nei5` phone validation, and canonical metadata language.
- Independent visible-Chrome QA selected Cantonese, drew notes, entered `我/愛/你/唔`, verified exact phoneme sequences `ŋ ɔː`, `ɔː i`, `n ɛː i`, `m̩`, inspected the phoneme editor/lane, completed fixture rendering, and verified invalid `abc` lyrics produce a clear 422 without overwriting backend lyrics. Evidence: `artifacts/e2e_screenshots/cantonese_frontend/`.
- Japanese remains deliberately unavailable for score rendering because the current SoulX phone set has no Japanese inventory; partial romaji parsing is not misrepresented as engine support.

Validation after iteration 29: frontend production build passed; Python compile passed; full automated suite reached 69 passed.

## Iteration 30 — Packaged USTX media import

Implemented and verified:

- `.ustx` import now also accepts secure zip packages containing exactly one `.ustx` plus bundled relative audio media. Extraction rejects absolute paths, `..` traversal, and symlinks; packages are extracted persistently under `data/uploads/ustx_packages/` so imported clips do not point at deleted temp files.
- Regression coverage verifies exact wave timing/fades/label restoration from bundled `media.wav`, persistent existing media paths, and loud HTTP 422 rejection of path traversal.
- Independent visible-Chrome QA imported a zip through the real file chooser and verified HTTP 200, project open, visible `Hook` arrangement clip, exact start/offset/duration/fades, persistent bundled media, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/ustx_zip_import/`.

Validation after iteration 30: frontend production build passed; Python compile passed; full automated suite reached 71 passed.

## Iteration 31 — Project duplicate/delete management

Implemented and verified: persistent project duplication with fresh project id/` Copy` title; confirmed deletion with fallback to first or new project; visible transport controls use legible `Copy`/`×` labels after QA caught an unsupported glyph. Backend regression covers duplicate identity/title, deletion, and 404. Independent visible-Chrome QA verified duplicate creation/selector/backend persistence, confirmation, fallback, disappearance, fixed glyph legibility, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/project_operations/`.

Validation after iteration 31: frontend production build passed; Python compile passed; full automated suite reached 72 passed.

## Iteration 32 — tempo-map-aware timing and MIDI interoperability

Implemented and verified:

- Replaced constant base-BPM conversion with piecewise tempo-map integration/inversion in the core project model. `Project.bpm` remains the canonical tick-zero editing tempo while positive-tick points automate later tempo changes.
- MIDI export now writes time signature first, then every tempo point with correct delta times; MIDI import merges `set_tempo` events across tracks, reconstructs `tempo_map`, and preserves note/lyric positions. LRC times are generated through the same piecewise conversion.
- SoulX score metadata, target F0 construction, diagnostics, pitch automation lookup, all five expression DSP lanes, master clip source offsets/durations/fades, automatic crossfades, and USTX wave timing now use tempo-aware timeline conversion. Expression automation remains linear in musical ticks while DSP sample positions invert seconds back through the tempo map.
- USTX/SVP/VPR export now serializes complete tempo points in their host-specific units; USTX export/import anchors wave file duration through inverse tempo conversion.
- Frontend transport formatting, waveform source mapping, repaint range conversion, note-duration/phoneme overlay calculations, WebAudio clip scheduling, fades, and playhead progression use the shared TypeScript piecewise tempo converter.
- Regression coverage in `tests/test_tempo_map.py` proves exact conversion across a 120→60 BPM boundary, inverse conversion, MIDI tempo export/import (including the standard 120 BPM default before a late first tempo event), LRC timestamps, SoulX duration metadata, USTX/SVP/VPR tempo serialization, tick-domain expression interpolation, and tempo-aware clip interval conversion.
- Independent visible-Chrome QA generated/imported a real MIDI fixture through the file chooser. It verified HTTP 200, backend tempo points exactly `[0:120, 960:60]`, notes/lyrics, tick 1440 transport reading `1.4.1 / 00:02.00` rather than constant-BPM `00:01.50`, live playback progression into the slower section, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/tempo_map/`, especially `TEMPO_MAP_QA_REPORT.md` and `03_seek_1440_piecewise_time.png`.

Validation after iteration 32: frontend production build passed; Python compile passed; full automated suite reached 79 passed.

## Iteration 33 — honest audible breath events

Implemented and verified:

- Added `openace/core/breath.py`, an explicitly honest post-render processor. SoulX exposes no neural breath conditioning, so OpenACE never synthesizes white noise and calls it a breath. The processor extracts broad-band aperiodic aspiration that already exists in the uploaded reference voice (preferred) or rendered vocal, high-passes/time-fits that real donor noise, and overlays it at breath markers with tempo-aware positions and clipping protection. If no usable real donor exists, the render reports that no synthetic noise was inserted.
- Integrated breath processing into vocal rendering before expression-lane DSP. Job messages distinguish real-donor overlays from donor-unavailable no-ops, and diagnostics carry provenance text stating that breath overlays are post-render DSP rather than neural conditioning.
- Upgraded the Breath & Phoneme lane from mostly decorative markers to zoom-correct editable blocks: empty-click add, horizontal drag move, edge resize with grid snapping, and right-click delete, all undo-safe through existing project transactions.
- Regression coverage proves donor extraction rejects a pure tone, extracts broad-band noise, places overlays exactly in timeline silence, follows a piecewise tempo map, honestly no-ops without real donor noise, and completes a fixture render with `1 real-donor breath overlay(s)`.
- Independent visible-Chrome QA generated an aspiration-bearing reference fixture, uploaded it through the real file chooser, drew a note, added/moved/resized a breath with backend persistence, rendered, and analyzed output audio. The exact 0.625–0.875s breath interval had RMS `0.03393` while surrounding silence was exactly `0.0`; high-band energy was about `3445×` the harmonic fixture floor. Diagnostic provenance visibly states real donor-noise post-render DSP; right-click deletion and console/network health passed. Evidence: `artifacts/e2e_screenshots/breath_events/`, especially `BREATH_EVENTS_QA_REPORT.md` and `audio_analysis.png`.

Validation after iteration 33: frontend production build passed; Python compile passed; full automated suite reached 84 passed.

## Iteration 34 — visual tempo-map editing lane

Implemented and verified:

- Added a dedicated `TempoLane` between arrangement and piano roll. It shares horizontal scroll/zoom with the other editors, draws the piecewise step-tempo curve and markers against the musical grid, shows the playhead, and keeps tick-zero BPM visually distinct from later tempo points.
- Users can create snapped positive-tick tempo points by clicking the lane, drag them horizontally/vertically to edit position and BPM, vertically drag the tick-zero anchor to edit base project BPM, right-click delete positive-tick points, and use a compact numeric editor for exact tick/BPM values. Edits persist through `Project.tempo_map` and are undo/redo-safe.
- `TempoPoint` schema now rejects negative tick positions and nonpositive BPM. Canonical semantics remain explicit: `Project.bpm` is the tick-zero tempo while positive-tick `tempo_map` entries automate later changes.
- Regression coverage now includes invalid tempo-point schema rejection in addition to the 79 passing tempo/interoperability tests from iteration 32.
- Independent visible-Chrome QA verified lane alignment/professional visibility, empty creation, horizontal/vertical drag persistence, exact numeric `{tick:960,bpm:60}` editing, transport tick 1440 reading `1.4.1 / 00:02.00`, undo/redo, panel delete, tick-zero BPM editing to 125 with tick 480 reading `00:00.48`, wheel scroll/Ctrl+zoom synchronization, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/tempo_editing/`, especially `TEMPO_EDITING_QA_REPORT.md` and `04_numeric_exact_960_60.png`.

Validation after iteration 34: frontend production build passed; Python compile passed; full automated suite reached 85 passed.

## Iteration 35 — SVC conversion arrangement integration

Implemented and verified:

- SVC conversion output is no longer only a standalone job-card file. Successful conversion now creates a dedicated `SVC — <source stem>` audio track with the converted wav as a normal arrangement clip at tick zero, so existing waveform rendering, playback, drag/trim/split/fades/gain, persistence, and master export all apply without special-case frontend code.
- Each conversion keeps its own track for non-destructive comparison instead of silently stacking alternatives on the score-rendered vocal track. `project.metadata['svc_conversions']` records job id, track id, source audio, reference voice, and output path.
- The backend publishes the updated arrangement over SSE when conversion completes; the job message explicitly says the result was added to the arrangement. Diagnostics now select the first vocal track that actually has notes and gracefully render a no-notes state instead of crashing on an empty stem plot.
- Backend regression verifies converted clip path/placement/duration/label, render path deduplication semantics, provenance metadata, diagnostic creation, and repeated conversions as independent comparison tracks.
- Independent visible-Chrome QA generated real local source/reference WAVs, uploaded both through the UI, ran conversion, verified no-reload track appearance, visible waveform clip, healthy playback interaction, drag `0→120` and trim `1152→1032` persistence, master export energy at the edited `0.125–1.2s` placement, diagnostic generation, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/svc_arrangement/`, especially `SVC_ARRANGEMENT_QA_REPORT.md`, `02_svc_track_no_reload.png`, and `master_export_analysis.png`.

Validation after iteration 35: frontend production build passed; Python compile passed; full automated suite reached 86 passed.

## Iteration 36 — breath intensity and timbre shaping

Implemented and verified:

- `Breath` events now carry backward-compatible `intensity` (0–200%) and `timbre` (`soft`/`natural`/`strong`) fields with schema validation. Existing projects without these fields load with natural 100% defaults.
- Rendering remains honest donor processing: intensity scales the real extracted aspiration overlay, while timbre spectrally shapes that same donor (soft damps the brittle top octave; strong emphasizes existing broad-band hiss and cuts rumble). No synthetic noise or neural-conditioning claim was added.
- The Breath & Phoneme lane visually encodes intensity/timbre, shows per-breath percentages and a small intensity meter, and exposes a compact selected-breath inspector with slider/timbre controls. The inspector is overlaid inside the automation canvas so it does not push `Add all breaths` under the right panel at narrow widths.
- Backend regressions prove zero intensity is silent, 150%/50% scaling is approximately 3×, spectral ratio ordering is soft < natural < strong, and invalid intensity/timbre values are rejected.
- Independent visible-Chrome QA verified exact slider persistence at 0/50/150%, undo/redo, timbre persistence, add-all defaults, move/resize/delete interactions, inspector disappearance after delete, four successful honest renders, measured RMS ratio `2.99999989×`, spectral ratios soft `0.41265` < natural `2.66856` < strong `5.91521`, and zero console/network errors. A targeted second pass verified real-mouse `Add all breaths` hit-testing and the unobstructed compact inspector layout. Evidence: `artifacts/e2e_screenshots/breath_shaping/`, especially `BREATH_SHAPING_QA_REPORT.md`, `quantitative_breath_analysis.png`, and `layout_recheck_final_strong.png`.

Validation after iteration 36: frontend production build passed; Python compile passed; full automated suite reached 89 passed.

## Iteration 37 — persistent zero-shot voice library

Implemented and verified:

- Added a persistent reference-voice library backed by `data/voices/voices.json` and copied audio files. Uploads are validated as readable audio, reject unsupported/corrupt/too-short files, and persist name, exact path, duration, sample rate, channel count, size, and creation time.
- Added list/upload/rename/delete API. Safe deletion returns HTTP 409 while a voice is in use; explicit `unassign=true` deletion first clears matching `voice_id`/path references across saved projects, persists and publishes those projects, then removes the voice file and metadata.
- Reworked the Voice panel around the library: users can assign a saved voice from a select, upload new references directly into the library, see selected voice name/duration/sample rate, rename through a prompt, and delete with explicit unassign confirmation. Track patches persist both `voice_id` and `reference_voice_path` for engine-compatible rendering. Backend voice create/rename/delete publishes `voice_library` SSE events and the open panel refreshes external/API changes without reload.
- Core regressions cover metadata persistence, rename, delete, sanitization, corrupt audio rejection, unsupported suffix rejection, and too-short audio rejection.
- Independent visible-Chrome QA verified visible upload metadata (`1.2s`, 44.1kHz, mono), exact assignment persistence across reload, rename to `Studio Voice Alpha`, HTTP 409 safe deletion while in use, confirmed deletion with no-reload assignment clearing, second-voice reassignment, successful render with a library voice, compact unobstructed 1272×837 layout, external API create/rename/delete live-refresh through SSE without stale entries, and zero final console/network errors. Evidence: `artifacts/e2e_screenshots/voice_library/`, especially `VOICE_LIBRARY_QA_REPORT.md` and `08_exact_1272x837_layout.png`.

Validation after iteration 37: frontend production build passed; Python compile passed; full automated suite reached 91 passed.

## Iteration 38 — agent-native editing expansion

Implemented and verified:

- Added shared validated editing operations for batch note creation, note update/delete, expression-lane replacement, breath upsert/delete, audio-clip upsert/delete, tempo-map replacement, voice assignment, and MIDI project import. Operations validate phoneme/beat invariants, automation ranges, breath schema, existing media paths, and positive tempo values before persistence.
- Exposed these operations as MCP tools: `batch_add_notes`, `update_note`, `delete_note`, `set_expression_lane`, `upsert_breath`, `delete_breath`, `upsert_audio_clip`, `delete_audio_clip`, `set_tempo_map`, `assign_voice`, and `import_midi_project`; MCP project export now also supports WAV master export.
- Exposed equivalent atomic CLI commands with inline-or-file JSON payloads and best-effort loopback SSE publication, so external agents can edit a running workstation without manual reload.
- Updated `skills/openace/SKILL.md` with accurate command syntax, JSON payload semantics, MCP editing tool names, validation constraints, and anti-fake rules.
- Regressions prove editing validation and persistence directly, MCP stdio tool invocation end-to-end, and CLI subprocess persistence for notes/expression/breath/clips/tempo/voice assignment.
- Independent visible-Chrome QA drove external `openace-tool` edits against the running backend data directory and verified no-reload SSE appearance of batch notes, dynamic curve, strong 180% breath, real arrangement waveform clip, live 120→60 tempo step, correct tick-1440 transport `1.1 / 00:02.00`, and external pitch revision `64→69`; no console/network errors. Evidence: `artifacts/e2e_screenshots/agent_editing/`, especially `AGENT_EDITING_QA_REPORT.md` and `09_final_clean_state.png`.

Validation after iteration 38: frontend production build passed; Python compile passed; full automated suite reached 95 passed.

## Iteration 39 — local stem separation and dry/wet remix

Implemented and verified:

- Added a production `DemucsStemSeparator` that runs local open-source Demucs `htdemucs` through `python -m demucs --two-stems vocals`, validates expected non-empty stems, and fails loudly with installation guidance if the optional runtime is absent. No production fallback or synthetic separation exists; only the explicitly labeled CI fixture uses deterministic frequency splitting for orchestration tests.
- Added durable `RenderMode.SEPARATE` jobs with restart recovery, API/CLI/MCP entry points (`/render/separate`, `openace-tool separate`, `separate_stems`), frontend **Separate vocal/instrumental** control, diagnostic output, and `demucs` in the optional `gpu` dependency set.
- Successful separation creates independent `Separated vocal — <source>` and `Separated instrumental — <source>` audio tracks/clips at tick zero. Existing mute/solo/volume/pan/clip gain, waveform editing, drag/trim/split, playback, and loudness master export therefore provide the dry/wet remix workflow without special-case code. `project.metadata['stem_separations']` records job/source/track/output provenance.
- `scripts/verify_local_gpu.py` now includes a default Demucs acceptance stage after serialized SoulX/ACE-Step verification: it mixes short portions of the real outputs and validates the production separation path, with `--skip-separation` available for constrained runs.
- Backend regression verifies fixture-labeled stem content, exact durations/paths, arrangement tracks, metadata, and diagnostic creation. Independent visible-Chrome QA verified upload/job completion, no-reload appearance of both waveform tracks, metadata, vocal mute persistence, quantitative master high/low spectral ratio dropping `0.74930 → 0.000114` after vocal mute, clip drag `0→120` and trim `1920→1680`, CLI/MCP entry-point visibility, professional 1272×837 layout, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/stem_separation/`, especially `STEM_SEPARATION_QA_REPORT.md` and `04_final_layout.png`.

Validation after iteration 39: frontend production build passed; Python compile passed; full automated suite reached 96 passed.

## Iteration 40 — editable denominator-aware time signatures

Implemented and verified:

- Transport now exposes common time signatures (`2/4` through compound `12/8`) and persists validated numerator/denominator pairs. Schema rejects non-positive numerators and non-power-of-two denominators.
- Arrangement, piano roll, automation, and tempo grids now derive bar spacing from `numerator * ppq * 4 / denominator` instead of hard-coding four quarter notes per bar. The transport readout counts denominator beat units, so 6/8 correctly exposes six eighth-note beats per bar.
- Serialization regression verifies the same signature reaches MIDI meta events, USTX `beat_per_bar`/`beat_unit`, SVP meter, and VPR master-track time signatures.
- Independent visible-Chrome QA at exact 1272×837 verified default 4/4, visible switch to 6/8, backend persistence, consistently narrowed arrangement/piano/automation/tempo grids with quantitative 448px→336px evidence, transport tick 1440 reading bar `2.1`, reload persistence, undo/redo, and zero console or meaningful network errors. Evidence: `artifacts/e2e_screenshots/time_signature/`.

Validation after iteration 40: targeted time-signature tests passed; full automated suite reached 98 passed after final regression.

## Iteration 41 — dedicated lyric correction workflow

Implemented and verified:

- Added a compact right-panel **Lyric correction** workflow for vocal tracks with accurate total/missing counts, bar·pitch positions, per-note editable rows, missing-state styling, and regenerated phoneme feedback.
- Batch paste supports continuous CJK one-character-per-note correction while whitespace-separated chunks can force multi-letter/romanized syllables onto one note. Count mismatches fail atomically with an explicit error rather than partially overwriting lyrics.
- Lyric commits clear stale phonemes, use normal project persistence/undo, and let backend validation regenerate language-correct timed phonemes. Per-row edits commit on blur/Enter without creating one undo item per keystroke.
- Independent visible-Chrome QA verified continuous CJK batch mapping (`春风笑靥` → four per-note lyrics), mismatch atomicity, regenerated Mandarin phonemes, reload persistence, per-note correction (`猫` → `m au`), independent undo/redo for row and batch edits, compact 1272×837 layout, and zero console/meaningful network errors. Evidence: `artifacts/e2e_screenshots/lyric_correction/`.
- Fixed the incidental CLI robustness defect found by QA: long inline JSON no longer crashes in `Path.exists()` with `Errno 36`; regression coverage proves >4096-byte inline JSON parses as payload rather than a path.

Validation after iteration 41: frontend production build passed; Python compile passed; full automated suite passed (99 collected tests).

## Iteration 42 — agent-native project operations and audio import

Implemented and verified:

- Refactored real monophonic audio + faster-whisper lyric alignment into shared `project_from_audio` semantics used by the FastAPI importer, CLI, and MCP rather than divergent copies. Total ASR/pitch-alignment failure still fails loudly; no placeholder lyric path exists.
- Added CLI `import-audio`, `duplicate-project`, and `delete-project`; MCP `import_audio_project`, `duplicate_project`, and `delete_project`. Project duplication receives a fresh project id and persisted copy.
- Completed best-effort loopback SSE notification for CLI/MCP project creation/import/duplication, deletion, simple mutations, and render-produced arrangement updates. The workstation project selector now incorporates externally created/imported/duplicated projects without reload and handles external deletion by switching to a remaining/new project; a reentrancy guard prevents local UI delete from creating duplicate fallback projects.
- Regressions cover shared audio-import semantics, CLI long-inline JSON, CLI duplicate/delete persistence, MCP tool exposure, MCP duplicate/delete roundtrip, and existing ASR endpoint behavior.
- Independent visible-Chrome QA drove the real CLI against the same data directory: external create/duplicate appeared live, external deletion removed the selected duplicate and switched the workspace without duplicate fallback creation, local UI delete remained exactly-once, and real `import-audio` using the existing cached faster-whisper tiny model created/opened a project live with 4 notes and 3 nonempty ASR-derived lyrics. No console/network errors. Evidence: `artifacts/e2e_screenshots/agent_project_ops/`.


Additional hardening during final regression: dense-project performance exposed that rendering thousands of lyric-correction rows as DOM nodes would not scale. The lyric list is now virtualized (fixed-height windowing) so only the visible rows mount while large projects remain editable by scrolling. A separate stale Chrome renderer consuming sustained CPU was identified as environmental noise and terminated; the 3000-note 1400×900@2x performance regression then passed again. Browser adversarial recheck also caught stale virtual scroll state after project/track switching; scroll state now resets on project/track/note-count changes, and the exact blank-viewport repro passed with only 15 mounted rows for 1200 notes.

Validation after iteration 42: frontend production build passed; Python compile passed; full automated suite passed (101 collected tests).

## Iteration 43 — direct arrangement audio clip import

Implemented and verified:

- Added `POST /api/projects/{id}/clips/import` for first-class audio import: multipart media is persisted under uploads, validated/measured with SoundFile, converted from seconds through the project tempo map, inserted at the requested playhead tick, and placed on an existing or newly created audio track. Corrupt audio is rejected and temporary media removed.
- Uploaded media is now statically served through `/uploads`; frontend media URL resolution supports both renders and uploads, so imported clips produce real waveform peaks and browser playback rather than remaining in `analyzing waveform…`.
- RenderPanel exposes **Import audio as clip at playhead** using current transport position. Backend regression covers measured duration conversion, persistence, invalid-audio rejection, and static uploaded-byte serving.
- Independent visible-Chrome QA verified nonzero-playhead import, live no-reload `Audio — clipimport` track creation, exact 1.0s→960-tick conversion at 120 BPM/480 PPQ, canvas position/width within 1–2px, drag/trim/reload persistence, corrupt-file rejection, and quantitative master-export inclusion (`RMS before=0.0`, inside=`0.17629`). Initial QA caught the missing uploaded-media URL path; after the fix, waveform bright pixels improved from 38/3 interior to 790/332 interior, uploaded WAV playback loaded and advanced the playhead, and reload retained the waveform. Evidence: `artifacts/e2e_screenshots/audio_clip_import/`.

Validation after iteration 43: frontend production build passed; Python compile passed; full automated suite passed (103 collected tests).

## Iteration 44 — arrangement media import hardening

Implemented and verified:

- Direct clip import now targets the currently selected audio/accompaniment track; selecting a vocal track intentionally falls back to a new audio track. The backend rejects explicit vocal-track targets rather than corrupting note-track semantics.
- Generic `/api/upload` now writes unique persistent filenames instead of silently overwriting same-name media that may already be referenced by clips/jobs.
- Regression covers vocal-target rejection and upload-name uniqueness. Independent visible-Chrome QA verified insertion into an existing selected audio track without duplicate track creation, vocal-selection fallback to a separate `Audio — vocaltarget` track, clean layout, and zero console/network errors. Evidence: `artifacts/e2e_screenshots/audio_clip_import/target_semantics.png`.

Validation after iteration 44: frontend production build passed; Python compile passed; full automated suite passed (104 collected tests).

## Iteration 45 — full adversarial creative-loop audit

Executed the complete user-required browser loop in real visible Chrome at exact 1272×837 against the fixture backend: new project → piano-roll note draw/drag/zoom/lyrics/phonemes → pitch/air/tension curves → reference voice upload → vocal render + Vocal2BGM → Alt-drag repaint region and repaint → SVC conversion → playback → WAV/MP4/MID/LRC/USTX/SVP/VPR export → MCP mutation with live SSE update.

Passed highlights:

- Exact transport fit, note editing/transposition/zoom, lyric correction and phoneme regeneration, 13 automation points in each tested lane, persistent reference voice `voice_9d0507989312`.
- Vocal render, Vocal2BGM arrangement integration, numeric/visible repaint region `0.32→1.09`, repaint replacement clip, and SVC arrangement integration.
- Playback advanced with expected media URLs loaded; MCP `add_note` updated the open UI live from 2→3 notes without reload.
- All seven export controls produced nonzero files. Structural validation: WAV 3.125s/48kHz/stereo, MP4 3.125s/1920×1080 plus audio, valid format-1 MIDI with notes, timed LRC, parseable USTX/SVP/VPR with expected lead notes/phonemes.
- No console errors, warnings, or unexpected network failures.

The audit confirmed one implementation defect: the piano editor toolbar overflowed by 50px and truncated the selection readout. Responsive toolbar repair initially reduced overflow to 13px, then reached exact zero (`scrollWidth=clientWidth=714`) with full `1 selected` visible and controls still usable. Evidence: `artifacts/e2e_screenshots/full_adversarial_audit/`, especially `FULL_ADVERSARIAL_AUDIT_REPORT.md`, `SCREENSHOT_INDEX.md`, and `toolbar_fix2_zoom.png`.

The audit's “key/scale-aware transpose” note is not treated as a confirmed ACE-parity blocker: the requested cover/翻调 mode was exercised through the implemented SVC conversion workflow, and interval-preserving semitone transposition already exists. No evidence was produced that ACE Studio requires a separate key/scale transposition mode for the user's stated loop.

## Iteration 46 — karaoke dynamic lyric video

Implemented and verified:

- MP4 export now renders a professional gradient studio backdrop instead of a flat color field, with persistent project-title and OpenACE brand cards.
- Contiguous lyric notes are grouped into karaoke phrases and each note contributes an exact ASS `\kf` sweep duration. Sung lyrics become high-contrast amber while unfilled lyrics remain neutral; fades are applied within the event duration rather than extending media length.
- Regression now validates generated ASS karaoke tags/title/branding, exact ffprobe duration, and quantitative burned-frame pixels: at 0.6s the first syllable had 576 amber pixels versus 131 in the partially sweeping second syllable, with 482 neutral unfilled pixels in the second syllable. Evidence artifact: `artifacts/e2e_screenshots/karaoke_video/`.

Validation after iteration 46: frontend production build passed; Python compile passed; full automated suite passed (104 collected tests).

## Iteration 47 — SVC arrangement lyric display

Implemented and verified:

- `AudioClip` now persists `transcribed_lyrics` as real timed words. After SoulX-Singer-SVC conversion, the output audio itself is transcribed with local faster-whisper word timestamps; resulting words are stored on the arrangement clip and provenance records language, word count, or the explicit ASR failure. Missing ASR never invents or substitutes placeholder lyrics and does not invalidate an otherwise real conversion.
- Arrangement audio clips draw the timed lyric words along the bottom of the clip, mapped from source seconds through the project tempo map. Trimming uses the clip source offset/duration so fully outside words disappear while boundary-overlapping words remain clamped visibly at the clip edge.
- Backend regression verifies persisted word timings, language/count provenance, and explicit ASR-failure behavior. Independent visible-Chrome QA verified source-time x positions within about 0.7px, reload persistence, left/right trim visibility, exact 1272×837 layout, and zero app console errors. Initial QA caught a real left-boundary defect (`are` spanning `0.45–0.8s` disappeared after a 0.5s trim); after repair, focused regression passed with `are` visible at x `180.5–191`, `you` absent, and later words unchanged. Evidence: `artifacts/e2e_screenshots/svc_lyrics/`, especially `SVC_LYRICS_QA_REPORT.md` and `boundary_fix_left_trim_zoom.png`.
- Harness limitation recorded: the long-running Chrome instance rendered CJK canvas glyphs as narrow tofu despite installed fonts, so QA used ASCII words for reliable pixel evidence. This is a test-environment font limitation, not a lyric-data substitution path.

Validation after iteration 47: frontend production build passed; Python compile passed; full automated suite passed (105 collected tests).

## Iteration 48 — SVC lyric correction editing

Implemented and verified:

- The right panel now exposes an **SVC clip lyrics** editor for audio clips carrying real ASR word timings. Users can correct word text and exact start/end seconds, add a genuinely entered word through a prompt (no fabricated placeholder), delete words, and receive atomic validation when end time is not after start time.
- Edits flow through normal project persistence/undo state. The arrangement canvas remaps corrected timing through the project tempo map, so moving a word changes its visual x position and survives reload.
- Independent visible-Chrome QA at exact 1272×837 verified text edit persistence, start-time movement, reload, visible undo/redo, real-word add/delete, invalid-time atomic rejection, compact layout, and zero app console errors. Evidence: `artifacts/e2e_screenshots/svc_lyric_editing/`, especially `SVC_LYRIC_EDITING_QA_REPORT.md` and `02_edited_word_time_canvas.png`.

Validation after iteration 48: frontend production build passed; Python compile passed; full automated suite passed (105 collected tests).

## Iteration 49 — sample-accurate playback transport and media caching

Implemented and verified:

- Playback now uses a shared AudioContext instead of constructing/closing a context on every transport start. Fetch plus `decodeAudioData` work is cached per media URL and failed decodes evict themselves honestly.
- Transport progression is driven by the audio-context clock when audio exists, with a silent-project performance-clock fallback. Fractional source offsets/durations continue to be passed to WebAudio scheduling while fade/crossfade gain automation remains sample-timeline oriented.
- Independent visible-Chrome QA verified continuous playback, playhead/wall-clock agreement within about 0.04s over 2.3s, repeated stop/start with exactly one media fetch, exactly one decode, one AudioContext constructor, trimmed/faded/overlapping clips scheduling without errors, no layout overflow, and no console/network failures. Evidence: `artifacts/e2e_screenshots/playback_cache/`.

Validation after iteration 49: frontend production build passed; browser playback QA passed. Backend code was unchanged; the immediately preceding full automated suite remained green at 105 collected tests.

## Iteration 50 — expressive audio-to-MIDI pitch curves

Implemented and verified:

- `audio_to_midi_notes` now preserves measured unvoiced-masked pyin microtonal movement as editable `Note.pitch_curve` points instead of discarding it during semitone quantization. Points use real frame deviations in cents, a small median window suppresses isolated octave artifacts, and sparse 30ms/3-cent downsampling avoids bloating projects.
- Regression proves a measured rising curve retains multiple pitch handles without a fabricated octave spike and that the extracted curve raises target diagnostic/engine F0 within the note without crossing the next semitone. Existing USTX pitch-curve export/import and piano-roll pitch-handle editing consume the same data model.
- Focused browser QA confirmed visible continuous microtonal curve and multiple handles. Interaction coverage was incomplete because scripted hit testing did not mutate state and reload hit an SSE `networkidle` harness timeout; no implementation defect was confirmed, and pitch-handle edit/delete behavior itself was already covered by earlier piano-roll end-to-end evidence. Evidence: `artifacts/e2e_screenshots/audio_pitch_curve/`.

Validation after iteration 50: targeted ASR/pitch regression passed; full automated suite passed (107 collected tests).

## Iteration 51 — ramp-shaped tempo transitions

Implemented and verified:

- `TempoPoint.curve` now supports validated `step` and `linear` modes. A linear point ramps into its BPM across the preceding segment. Backend and frontend timing use the exact logarithmic integral/inverse of reciprocal linear BPM, so musical ticks and seconds remain bidirectionally consistent rather than approximated by fixed tempo chunks.
- Tempo lane draws sloped ramps, exposes a Curve selector for positive-tick points, and preserves curve type across creation, dragging, undo/redo, and reload. The floating editor now moves to the opposite side of right-side endpoints after browser QA caught it covering the endpoint hit target.
- MIDI/USTX/SVP/VPR exporters densify ramp segments into stepped tempo events with exact endpoints. This is intentionally documented as a lossy interchange approximation because those host formats do not carry OpenACE's continuous ramp metadata; no fake native-roundtrip claim is made.
- Backend regression verifies exact midpoint BPM/time/inverse roundtrip, dense 90 BPM midpoint export at tick 480 of a 120→60 ramp, endpoint fidelity, schema rejection of unknown curves, and preservation of existing step behavior. Independent visible-Chrome QA verified flat-vs-sloped pixels, drag/undo/redo/reload persistence, measurably different transport progression (`step 1.2` vs `linear 2.1` after ~1.7s), clean layout, and the overlay repair (`1920/180 → 2040/174.8` direct drag stayed linear). Evidence: `artifacts/e2e_screenshots/tempo_ramps/`.

Validation after iteration 51: frontend production build passed; tempo-map suite passed; full automated suite passed (110 collected tests).

## Iteration 52 — recent project manager

Implemented and verified:

- Transport now consolidates project operations into a professional **Projects** popover while preserving exact 1272×837 toolbar fit. The popover lists recent projects in backend order with updated date, track count, and BPM metadata; search filters titles; click-outside closes the panel.
- Project rows support opening arbitrary projects, duplicating arbitrary non-current projects into editable copies, and deleting non-current projects without disrupting the open workspace. Current-project deletion retains the exactly-once fallback behavior.
- The shared playback AudioContext is no longer closed during project switching, preserving the playback-cache architecture while sources/transport still stop correctly.
- Independent visible-Chrome QA verified metadata rows, search, open/copy/delete flows, current fallback stability with zero accidental create posts, click-outside close, zero toolbar/body overflow, and zero final console/network failures. Evidence: `artifacts/e2e_screenshots/project_manager/`.

Validation after iteration 52: frontend production build passed; browser QA passed. Backend behavior was unchanged apart from existing list metadata consumption; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 53 — arrangement multi-clip selection

Implemented and verified:

- Arrangement clips now support DAW-style selection: click select with a bright outline, Ctrl/Cmd additive toggling across tracks, and rubber-band marquee selection including additive Ctrl marquees.
- Dragging any selected clip moves the entire selected group by one quantized horizontal delta, preserving relative spacing and track membership with collective zero-time clamping. Trim/fade handles still operate only on their target clip rather than accidentally group-moving.
- Context operations operate on the selected group when invoked from a selected clip: copy/paste preserves spacing and original tracks, duplicate shifts the group by its full span, delete removes the group, and undo/redo restore exact clip identity/state.
- Independent visible-Chrome QA verified all of the above quantitatively: group drag `(480,1920,960)→(720,2160,1200)`, zero clamp `(0,1440,480)`, duplicate span shift `2280`, paste `2520/3000/3840`, exact-ID undo/redo, clean 1272×837 layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/arrangement_multiselect/`.

Validation after iteration 53: frontend production build passed; browser QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 54 — live playback reconstruction

Implemented and verified:

- Playback scheduling is now factored around a reusable graph builder. While transport is running, arrangement-affecting edits are fingerprinted (clip paths/timing/trim/fades/gain plus track volume/pan/mute/solo/render media and tempo), debounced through a persistent 120ms reconstruction timer, and rescheduled at the current audio-clock position instead of requiring manual stop/play.
- Reconstruction preserves transport continuity: it accounts for decode/scheduling latency when computing source offsets, reuses cached decoded media, stops old sources before starting replacements, and does not reset or jump the playhead. Initial playback still waits for decode before anchoring its clock, so startup latency does not make playback begin ahead.
- First adversarial QA exposed a real defect: same-snapshot transient/SSE project renders cleared the reconstruction timeout before it fired, so clip drags and undo/redo left stale audio. The timer is now independent of effect cleanup and only rescheduled when the audio fingerprint actually changes.
- Regression QA in visible Chrome verified drag rebuild (`1920→2040` ticks, timer `126.8ms`), left trim rebuild (`offset 0→120`, timer `126.9ms`), undo/redo rebuild (`166.3/163.3ms`), exactly one rebuild for three rapid edits, zero unexpected playhead jumps, correct initial `0.5s` clip offset and `1.0s` future scheduling, one decode across repeated reconstructions, clean 1272×837 layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/live_playback_reconstruction/`.

Validation after iteration 54: frontend production build passed; browser regression QA passed. Backend behavior was unchanged; full automated suite is being rerun before commit.

## Iteration 55 — live track and master metering

Implemented and verified:

- Playback now uses explicit per-track bus nodes: clip fade/gain chains feed a shared track input, track volume and stereo pan are applied once per track, and each track passes through a real `AnalyserNode` into a summed master analyser. This preserves the previous audible routing while making metering quantitative rather than decorative.
- Track cards render compact live meters and the track sidebar includes a Master meter. Meters use requestAnimationFrame smoothing with fast attack/exponential decay and a stable callback ref, so normal playhead re-renders do not reset or flicker them.
- Independent visible-Chrome QA verified nonzero animated levels for two audible tracks, exact zero for an empty track, correct summed master ratios, volume reduction (`0.8→0.05` lowering track/master), mute and solo semantics, pause/stop decay to zero, restart recovery, continued live reconstruction after clip drag, unchanged decode caching, and clean 1272×837 layout with zero console/network failures. Evidence: `artifacts/e2e_screenshots/live_metering/`.
- Non-blocking cleanup debt observed by instrumentation: internally caught `source.stop()` calls can target already-ended/never-started sources. They do not surface in console or affect audio/metering; a future graph-hygiene pass can track source lifetimes more precisely.

Validation after iteration 55: frontend production build passed; browser metering QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 56 — vertical cross-track clip dragging

Implemented and verified:

- Arrangement clip dragging is now truly two-dimensional. Vertical pointer motion moves clips across compatible audio/accompaniment lanes while skipping vocal lanes; simultaneous horizontal motion remains quantized. Multi-clip groups use collective lane clamping, preserving relative vertical spacing instead of squashing clips at arrangement boundaries.
- Held-drag state now follows clips after their first lane migration, so reversing direction before mouseup returns to the original lane and further horizontal adjustment remains live. Selection identities are remapped to the destination lanes on pointerup, preserving copy/delete/undo behavior.
- Arrangement height now grows with track count so all lanes are visible; context-menu clamping uses that dynamic height. Browser regression verified four full lanes, fourth-lane editing, reversal/horizontal path correction, top/bottom group clamps, paste spacing, exact-ID undo, live playback reconstruction (`202.6ms`), menu clamp exactly `166-130-1=35`, clean layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/vertical_clip_drag/`.

Validation after iteration 56: frontend production build passed; browser regression QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 57 — tempo point copy/paste

Implemented and verified:

- Positive-tick tempo points now expose Copy and Paste-at-playhead actions in the tempo editor. Paste snaps to the musical grid, upserts the target tick without duplicates, preserves BPM plus step/linear curve metadata, selects the pasted point, and persists through undo/redo/reload.
- Independent visible-Chrome QA verified step paste `480/150→240/150`, linear replacement `720/130 step→720/90 linear` with no duplicate, visible ramp/schema preservation, exact undo/redo restoration, reload persistence, clean lane layout, and zero console/HTTP failures. Evidence: `artifacts/e2e_screenshots/tempo_copy_paste/`.

Validation after iteration 57: frontend production build passed; browser QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 58 — large-arrangement vertical scrolling

Implemented and verified:

- Arrangement content now keeps full dynamic height inside a capped 210px viewport, so projects with many tracks no longer squeeze the piano roll. Plain wheel natively scrolls lanes; Ctrl+wheel zooms horizontally without vertical scrolling; Shift+wheel/horizontal deltas move the shared timeline; lane names are drawn in the arrangement label column for orientation while scrolled.
- Browser QA initially caught Ctrl+wheel double-scrolling and passive-listener console errors. The implementation now uses a native non-passive canvas wheel listener. Final visible-Chrome regression verified correct large/small heights, bottom-lane clip drag/context/copy/delete/undo at scrolled coordinates, wheel isolation, bottom lane names, small-project preservation, clean layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/arrangement_vertical_scroll/`.

Validation after iteration 58: frontend production build passed; browser regression QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green at 110 collected tests.

## Iteration 59 — MIDI channel/program interoperability

Implemented and verified:

- Tracks now carry optional validated `midi_channel`/`midi_program` metadata. MIDI export writes channel-scoped note events and program changes; automatic channel assignment skips the percussion channel and remains deterministic for multi-track projects.
- MIDI import now groups notes by channel, preventing same-pitch cross-channel collisions, splits mixed-channel source tracks into truthful channel-labeled OpenACE tracks, and roundtrips channel/program metadata.
- Regression coverage verifies channel 4/program 52 export+roundtrip and a mixed-channel same-pitch fixture splitting into two tracks with correct independent durations (`240/480` ticks).

Validation after iteration 59: targeted MIDI interoperability tests passed; frontend production build passed. Full suite follows before commit.

## Iteration 60 — multi-track karaoke collision handling

Implemented and verified:

- MP4 karaoke export now assigns overlapping lyric phrases to collision-aware vertical ASS lanes. Lane 0 retains the prior bottom-center typography; higher lanes use progressively smaller fonts and larger bottom margins, while non-overlapping phrases reuse lower lanes rather than wasting vertical space.
- Regression coverage verifies generated `Lyrics`/`LyricsLane1` styles, distinct `96/172` margins, and correct per-phrase dialogue style assignment. A real rendered 1920×1080 frame at an overlapping timestamp visually shows simultaneous lead and harmony lyrics on separated lines without collision. Evidence: `artifacts/e2e_screenshots/karaoke_multitrack/overlap_frame.png` and `layered.ass`.

Validation after iteration 60: targeted karaoke/MP4 interoperability tests passed; visual frame inspection passed. Full suite follows before commit.

## Iteration 61 — sticky arrangement ruler

Implemented and verified:

- The arrangement bar ruler now remains visible at the viewport top while vertically scrolling large arrangements. Bar labels/background render as a sticky overlay above lane content, and pointer hit-testing treats the sticky band as ruler so clicking seeks rather than selecting or dragging the underlying lane.
- Visible-Chrome QA verified correct large-project sticky rendering and seek behavior, bottom-lane orientation names, unchanged small-project height/no-scroll behavior, preserved Ctrl/Shift/plain wheel isolation, clean layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/sticky_arrangement_ruler/`.

Validation after iteration 61: frontend production build passed; browser QA passed. Backend behavior was unchanged; the immediately preceding full automated suite remained green.

## Iteration 62 — project pinning and tag organization

Implemented and verified:

- Project metadata now supports persistent pinned state and normalized lightweight tags (comma-entry friendly, deduplicated, max 12, 32 characters per tag). Project lists sort pinned projects first, then newest `updated_at`; organization edits intentionally do not rewrite project modification time.
- FastAPI exposes `PATCH /api/projects/{id}/organization`; CLI exposes `organize-project`; MCP exposes `organize_project`. All three write through the same normalized metadata semantics and publish SSE updates. Duplicates retain tags but are intentionally unpinned.
- The Projects popover now shows pin state/tags, supports pin/unpin, inline comma-separated tag editing with Enter/Save/Escape, title-or-tag search isolation, and preserves open/copy/delete/current-delete fallback behavior.
- Independent visible-Chrome QA verified three-project ordering, pin/unpin reordering, normalization/max-12/32-character rules, reload and SSE persistence, search isolation, duplicate semantics, normal project operations, exact 1272×837 layout without overflow, and zero console/unexpected network failures. Evidence: `artifacts/e2e_screenshots/project_pin_tags/`.

Validation after iteration 62: frontend production build passed; targeted API/CLI/MCP tests passed; browser QA passed; full automated suite passed with 116 tests collected.

## Iteration 63 — serialized render queue and cross-process VRAM exclusion

Implemented and verified:

- Server-triggered vocal, Vocal2BGM, repaint, separation, and SVC jobs no longer launch independent concurrent `BackgroundTasks`. They enter one process-wide FIFO asyncio worker, so heavy model stages execute one at a time and unexpected runner failure marks only that job failed without blocking later queued work.
- Backend restart recovery now requeues durable interrupted jobs into the same worker instead of using a separate recovery path. CLI single-job synchronous behavior remains unchanged.
- `VRAMManager` now waits instead of overlapping in-process reservations and holds an `openace-vram.lock` cross-process file lock for the entire engine subprocess lifetime. Independent OpenACE server/CLI processes therefore serialize cooperating heavy-engine launches instead of merely detecting collisions after the fact; the production Demucs separator now participates in the same reservation.
- Automated regression proves FIFO serialization, failure isolation, in-process non-overlap, and independent-process lock ordering. Browser/API QA with a fixture-only 0.8s delay proved two rapid waves in exact FIFO order: second jobs transitioned from queued to running only after first completion; continuous polling never saw more than one running job. Evidence: `artifacts/e2e_screenshots/render_queue/`.

Validation after iteration 63: targeted queue/VRAM tests passed; browser/API QA passed with zero console/unexpected network failures. Full automated suite passed with 120 tests collected.

## Iteration 64 — stale vocal render detection

Implemented and verified:

- Vocal renders now store a deterministic 64-bit input fingerprint covering musical render inputs: notes/lyrics/phonemes/pitch curves/vibrato/techniques, all expression lanes, breath events, normalized tempo map/PPQ, language, and voice assignment/reference path. Note and breath IDs are deliberately excluded so identical musical content does not become falsely stale.
- Backend and browser use matching canonical JSON/FNV-1a implementations. Fresh browser-rendered audio produced no stale indicator, proving cross-language hash parity in the real app; backend regression proves stability, sensitivity, and exact canonical-vector behavior.
- Track cards now expose an amber `stale render` badge and the render panel explains that playback/export still use the old render until rendering again. Legacy renders without fingerprints are conservatively marked stale rather than silently trusted.
- Independent visible-Chrome QA verified fresh-clean state, pitch/lyric/automation/breath/tempo/voice edits, exact undo clearing, reload persistence, rerender clearing, irrelevant mixer/name/color edits remaining clean, legacy missing-fingerprint behavior, playback/export truthfulness, clean 1272×837 layout, and zero console/unexpected network failures. Evidence: `artifacts/e2e_screenshots/stale_render_detection/`.

Validation after iteration 64: frontend production build passed; targeted fingerprint/render tests passed; browser QA passed. Full automated suite passed with 123 tests collected.

## Iteration 65 — loop playback region

Implemented and verified:

- Transport now includes a non-dead Loop control and `L` shortcut. With no existing range it creates an enabled current-bar loop; with a range it toggles loop playback without destroying the region.
- Dragging horizontally on the arrangement ruler creates a sixteenth-note-snapped loop range with a minimum musical length, while plain ruler clicks still seek. The arrangement draws a cyan loop band/label independently from the orange repaint region and remains compatible with sticky-ruler vertical scrolling.
- Playback restart is phase-correct: when the audio clock crosses loop end, the next source graph starts at `loop.start + overshoot modulo span`, preventing cumulative musical drift rather than snapping late back to the exact boundary. Loop state is currently session transport state, not project-persistent metadata.
- Independent visible-Chrome QA verified default current-bar creation, keyboard toggling, snapped ruler drag, two-plus cycles, mean measured interval `0.5025s` for a `0.5s` loop with population stdev `0.0052s`, nonzero phase-correct source offsets, loop-off continuation, pause/stop/seek behavior, repaint separation, sticky scrolling regression, clean exact layout, and zero console/unexpected network failures. Evidence: `artifacts/e2e_screenshots/loop_playback/`.

Validation after iteration 65: frontend production build passed; independent browser/API instrumentation QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 66 — multi-point tempo selection and clipboard editing

Implemented and verified:

- Positive-tick tempo points now support Ctrl/Cmd additive selection and toggle, Shift inclusive range selection, visible white multi-selection with the clicked point as primary, multi-copy preserving relative spacing/BPM/step-linear curve, paste at the snapped playhead with deterministic collision replacement, group delete through the editor or right-click, undo/redo, and reload persistence.
- The tempo editor no longer floats over the graph. It is normal-flow in a dedicated strip below the fixed 54px lane, expanding only while a point is selected; the canvas remains exactly 54px and dense tempo points stay clickable.
- Independent visible-Chrome QA reproduced the prior overlay defect scenario and confirmed tick `960` now hit-tests canvas rather than the editor, with zero spinner mutation. A dense 13-point fixture had zero covered centers. All 19 matrix checks passed, including exact `0/+240/+480` spacing, `step/linear/step` preservation, collision replacement, undo/redo/reload, group/right-click deletion, drag/numeric/curve regressions, zero-anchor behavior, layout, console, HTTP, and network. Evidence: `artifacts/e2e_screenshots/tempo_multiselect_dedicated/`.

Validation after iteration 66: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 67 — automation range clipboard editing

Implemented and verified:

- Expression automation lanes now support Shift-drag range selection snapped to musical sixteenths (`ppq/4`), cyan range visualization, and compact Copy/Paste/Delete controls inside the reserved left gutter rather than overflowing the dense header.
- Copy captures the exact ordered interior automation points plus linearly interpolated values at both selection boundaries. Interior point spacing, values, and curve metadata are preserved; pasted boundary points are explicit linear anchors. Paste is same-lane-only, targets the snapped playhead, replaces existing target-range points deterministically, and remains repeatable without duplicates. Delete removes points in the selected range. Pitch ±100 values paste exactly; dynamic clipboard does not expose Paste in Air.
- Independent visible-Chrome QA verified exact snapped `480–960` selection from an off-grid drag, step-curve preservation, interpolated boundary values, collision replacement, repeated paste, delete, undo/redo/reload, lane-mismatch prevention, brush/line/erase regressions, breath/phoneme isolation, reserved-gutter layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/automation_range_fixed/`.

Validation after iteration 67: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 68 — per-project loop playback persistence

Implemented and verified:

- Loop range/enabled state is now stored in `project.metadata.playback_loop`, restored on boot/open/reload/SSE/project fallback, copied naturally with project duplication, isolated for new projects, and applied consistently after undo/redo without creating loop-only undo entries.
- Loop metadata updates are transient project writes and do not trigger playback graph reconstruction; `playbackAudioSnapshot` remains limited to actual audio-routing/media state.
- Independent visible-Chrome QA verified exact backend metadata `{start:0,end:480,enabled:true}`, enabled/disabled reload persistence, project isolation/switch-back/duplication/fallback behavior, SSE off/on application, note undo/redo independence, continued loop cycling (`mean 0.5021s`, stdev `0.0127s` for a `0.5s` loop), no metadata-only audio graph rebuild, exact layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/loop_persistence/`.

Validation after iteration 68: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 69 — piano-roll loop visualization

Implemented and verified:

- The persistent loop range now renders inside the piano roll as the same cyan enabled/subdued disabled band across piano and velocity lanes, with ruler label and boundaries behind editable notes. It shares exact tick alignment with arrangement through zoom/scroll and reloads from project metadata.
- Independent visible-Chrome QA verified exact x/width alignment before and after scroll/zoom, enabled/disabled alpha distinction, note selection/dragging over the band, marquee/ruler seek/velocity regressions, continued loop playback, reload persistence, clean new projects, exact layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/piano_loop_visual/`.

Validation after iteration 69: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 70 — live playback seeking

Implemented and verified:

- Ruler/transport seeks during playback now stop the current source graph and reschedule audio from the exact target tick instead of moving only the visual playhead. Paused seeking remains visual until playback starts.
- Initial QA produced a duplicate-source hypothesis, then exact project/clip inspection plus controlled single-clip recheck retracted it as measurement contamination. Corrected visible-Chrome proof used a tempo-map project: initial playback exactly one source; forward/backward live seeks exactly one replacement start/stop; paused piano seek then play correct; overlapping two-clip fixture correctly schedules one source per independent clip; playhead/audio clock agreement errors `-0.01346s` and `-0.01606s`; console/network clean. Evidence: `artifacts/e2e_screenshots/live_seek/`.

Validation after iteration 70: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 71 — project folder organization

Implemented and verified:

- Project metadata now supports normalized custom folders (trim/dedupe/max8/48 characters) alongside pinning and tags. List summaries expose folders; organization PATCH accepts list or comma-string input; duplication copies folders while unpinned; CLI `--folders` and MCP `organize_project(..., folders=...)` share the same normalization.
- The Projects popover now displays folder annotations, provides comma-separated inline folder editing, searches folder names, and includes an All-folders/filter select. Filtered empty states truthfully show `No projects`; SSE updates rows and folder filters while the popover remains open.
- Independent visible-Chrome QA at exact 1272×837 verified assignment/removal, normalization, filtering, search, reload/SSE persistence, duplicate/pin ordering/open/copy/delete fallback, CLI/MCP behavior, empty-state fixes, layout bounds, and clean console/network. Evidence: `artifacts/e2e_screenshots/project_folders/`.

Validation after iteration 71: frontend production build passed; focused backend/CLI/MCP tests passed; independent browser QA passed; full automated suite result is recorded with iteration 72 below.

## Iteration 72 — truthful piano-roll note splitting

Implemented and verified:

- Notes can be split from the piano-roll context menu at the exact right-click position, at the playhead from context/toolbar, or with Ctrl+E. Splitting preserves adjacency/duration, rescales first-note vibrato start ratio, continues second-note vibrato phase by elapsed real time, interpolates pitch handles exactly at the boundary, and marks the continuation lyric `-` with a `continuation` technique.
- Timed phonemes are split truthfully: the second note restarts the sustained vowel at beat anchor 0ms and shifts coda consonants contiguously. Splits inside consonant-only tails are explicitly rejected rather than fabricating a vowel. Backend endpoint, CLI `split-note`, and MCP `split_note` share the same validated core operation.
- Browser integration deduplicates SSE/response state, supports undo/redo/reload persistence, marks prior renders stale, compresses the dense toolbar without clipping, and surfaces readable validation errors as an in-editor overlay.
- Independent visible-Chrome QA at exact 1272×837 verified Chinese sustained-vowel splitting, exact phoneme/pitch/vibrato math, context/toolbar/Ctrl+E chains without duplicate notes, undo/redo/reload, invalid-position immutability, English `cat` tail rejection, CLI/MCP behavior, exact toolbar geometry, and clean console/network. Evidence: `artifacts/e2e_screenshots/note_split/`.

Validation after iteration 72: frontend production build passed; focused backend/endpoint/CLI tests passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 73 — piano-roll keyboard nudging

Implemented and verified:

- Selected piano-roll notes now support arrow-key editing: Left/Right moves by the current grid step with collective zero clamping; Up/Down transposes by semitone; Shift+Up/Down transposes by octave. Multi-note groups clamp collectively at pitch boundaries, preserving exact adjacent intervals rather than squashing or octave-folding individual notes.
- Nudging is transaction-based, undo/redo-safe, reload-persistent, and does not interfere with lyric text-input caret movement.
- Independent visible-Chrome QA at exact 1272×837 verified exact grid movement, horizontal spacing, zero clamp, semitone/octave shifts, upper/lower collective clamps with exact `+2,-5` interval preservation, lyric-input isolation, Grid-select/form-control isolation, undo/redo/reload, toolbar geometry, and clean console/network. Evidence: `artifacts/e2e_screenshots/keyboard_nudge/`.

Validation after iteration 73: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 74 — arrangement clip ripple delete

Implemented and verified:

- Arrangement audio clips now expose `Ripple delete` in the context menu. The operation deletes the clicked clip or active multi-selection, merges contiguous/overlapping selected intervals independently per track, and shifts later clips on each affected track left by the exact union duration without double-counting overlaps. Earlier clips and unselected tracks remain unchanged.
- The operation is transaction-based, selection-aware, multi-track independent, undo/redo-safe, and reload-persistent. Context-menu geometry was adjusted and re-measured for top, bottom, and one-row arrangements.
- Independent visible-Chrome QA at exact 1272×837 with real uploaded audio clips verified exact single/contiguous/overlapping/multi-track ripple math, sync preservation, undo/redo/reload, menu containment, and clean console/network. Evidence: `artifacts/e2e_screenshots/ripple_delete/`.

Validation after iteration 74: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 75 — note velocity render integration

Implemented and verified:

- The piano-roll velocity lane is no longer a dead editor parameter. Because SoulX-Singer does not consume velocity as neural articulation conditioning, vocal renders now apply explicit per-note post-render gain: velocity 90 is transparent, 127 reaches +6 dB, and 1 reaches -18 dB. Gain spans use exact tempo-aware note boundaries and approximately 4 ms smoothing to avoid clicks.
- Render provenance, job messaging, and diagnostics now honestly label this as `post-render gain`, not neural conditioning. Existing note fingerprints already include velocity, so velocity edits correctly mark prior renders stale.
- Quantitative tests cover exact high/low velocity ratios, default-90 transparency, and click-safe transitions. Independent visible-Chrome QA at exact 1272×837 verified real velocity-lane editing at approximately 60 FPS, baseline RMS ratio exactly `1.0`, edited `[127,30]` RMS ratio `8.0675477` vs theoretical `8.0675483`, smooth boundary waveform, stale/render/playback behavior, diagnostic provenance, and clean console/network. Evidence: `artifacts/e2e_screenshots/velocity_render/`.

Validation after iteration 75: focused automated tests passed; independent browser/audio QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 76 — playback media preloading and output warmup

Implemented and verified:

- Render/upload media is now preloaded shortly after project/media changes and decoded once through a shared OfflineAudioContext, while playback reuses the exact decoded buffer object in the real output AudioContext. Normal project edits do not cause fetch/decode storms, and newly rendered media is preloaded exactly once.
- The real playback AudioContext is pre-created where autoplay policy permits and resumed/warmed after the first pointer/key interaction. This removes user-visible startup latency in realistic workflows without weakening audio-clock transport synchronization.
- Independent visible-Chrome QA at exact 1272×837 verified exactly one initial fetch/decode, exact buffer reuse, no duplicate edit-triggered decode work, render-output preloading, realistic first-play source start `0.8ms`/playhead update `24.6ms`/clock lag `-0.0027s`, warm restart `0.3ms`, accurate seek and loop behavior, and clean console/network. A direct cold play as the very first browser gesture still pays the intrinsic ~1.8–2.1s Chrome/audio-device output initialization cost in this sandbox; this is documented honestly and is not a cache miss. Evidence: `artifacts/e2e_screenshots/playback_preload/`.

Validation after iteration 76: frontend production build passed; independent browser/audio QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 77 — media bin audio library

Implemented and verified:

- Uploaded/imported audio files are now centrally indexed in a media bin with truthful duration, sample-rate, channel, validity, size, and modification metadata. Invalid audio is visibly labeled and cannot be placed as a clip.
- The browser media bin supports search, native audio audition, add-at-playhead arrangement placement on a new measured audio track, SSE refreshes after upload/import/delete, and safe deletion: files referenced by arrangement clips return a readable HTTP409 explanation and remain on disk, while unused/invalid files can be deleted without reload.
- Independent visible-Chrome QA at exact 1272×837 verified no-reload SSE appearance, truthful 2s/48kHz metadata, playback audition progress, exact tick960 placement and arrangement playback, used/unused deletion semantics, long-filename containment/ellipsizing, clickable controls, and sticky immediate error visibility. Evidence: `artifacts/e2e_screenshots/media_bin/`.

Validation after iteration 77: frontend production build passed; media-bin backend regressions passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 78 — media-bin drag/drop arrangement placement

Implemented and verified:

- Valid media-bin rows can be dragged directly into the arrangement. Drops snap to beats by default, Alt preserves exact nonsnapped ticks, audio/accompaniment lanes are reused when targeted, vocal lanes are never corrupted, and otherwise a new measured audio track is created. A cyan insertion indicator follows normal drag positions and clears after drop or leaving the arrangement.
- Independent visible-Chrome QA at exact 1272×837 used real native HTML5 drag gestures. It verified exact beat snap raw600→480, existing audio lane raw2520→2400, accompaniment half-beat tie raw1200→1440, exact Alt tick600 placement, vocal-lane fallback, invalid rows not draggable, playback of the dropped 2s clip, search/audition/add/delete regressions, clean layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/media_drag_drop/`.
- Three focused reproduction/fix attempts improved normal diagonal indicator persistence and leave/drop clearing, but the indicator can still vanish on one narrow Alt lower-diagonal drag path even though placement remains exact. Per the 3-strike escape rule this minor visual-feedback limitation is documented in `KNOWN_ISSUES.md` rather than blocking the correct workflow.

Validation after iteration 78: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 79 — agent media-library operations

Implemented and verified:

- Media-bin operations are now agent-native: CLI exposes `list-media`, `place-media-clip`, and safe `delete-media`; MCP exposes equivalent `list_media_files`, `place_media`, and `delete_media` tools. Placement reuses the same measured audio-clip semantics as the browser, deletion is blocked while arrangement clips reference the file, project edits emit SSE, and media deletion emits best-effort media-library SSE through the local loopback endpoint.
- Regression coverage proves MCP listing/placement/in-use-delete/delete semantics and subprocess CLI listing/project placement/in-use-delete/delete behavior with isolated data directories. `skills/openace/SKILL.md` now documents the atomic media commands.

Validation after iteration 79: targeted media-agent tests passed; frontend production build was already green for this branch state; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 80 — cross-track ripple delete

Implemented and verified:

- Arrangement clip menus now expose cross-track ripple delete. Selected/right-clicked clips define merged contiguous/overlapping intervals; selected clips are removed and downstream clips, vocal notes, breaths, and automation points on every track shift by the exact merged ripple amount, preserving downstream cross-track synchronization without double-counting. Earlier and overlapping unselected material remains unchanged because this is clip-driven ripple semantics rather than destructive arbitrary time-range cutting.
- Independent visible-Chrome QA at exact 1272×837 verified bottom-row menu containment, exact single ripple/undo/Ctrl+Y redo, verified white multi-selection, exact merge of intervals `960–1440`/`1200–1680`/`1440–1920` into `960–1920`, exact 960-tick downstream shifts, unchanged inside material, undo/redo/reload persistence, and clean console/network. Evidence: `artifacts/e2e_screenshots/cross_track_ripple/`.

Validation after iteration 80: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 81 — customizable karaoke typography and scenes

Implemented and verified:

- MP4 karaoke export now reads per-project `karaoke_style` metadata with validated/clamped font size and lane spacing, custom sung/unsung lyric colors, midnight/ember/forest/monochrome animated gradient themes, background-motion toggle, and independent title/brand visibility. Backend regressions prove exact ASS typography/colors, multi-lane custom spacing, hidden title/brand events, and invalid-metadata clamping.
- RenderPanel now exposes persistent karaoke style controls. Independent visible-Chrome QA at exact 1272×837 verified clean layout, editing, undo/redo/reload persistence, MP4/WAV downloads, exact ASS font/color output, boundary clamping, truthful red/green lyric pixels, ember-vs-forest scene differences, conditional title/brand pixels, quantitative motion differences (`0.0028` off vs `5.5988` on), and clean console/network. Evidence: `artifacts/e2e_screenshots/karaoke_style/`.

Validation after iteration 81: targeted exporter regressions passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 82 — real OpenUtau host validation

Implemented and verified:

- Downloaded and launched the official Linux x64 OpenUtau `v0.1.576.0` release in the visible session desktop. An OpenACE-exported vocal `.ustx` opened directly: arrangement track/part loaded, and double-clicking the part showed both Chinese lyric notes (`你`, `好`) at distinct pitch rows with visible pitch/deviation and dynamics curves. An audio `.ustx` also opened directly and showed the wave part at the expected arrangement position with its source filename label.
- Real host inspection exposed a genuine interoperability defect: OpenACE incorrectly serialized its internal `zero-shot-reference` voice id as an OpenUtau singer id, causing `[Missing] zero-shot-reference`. The exporter now emits an empty singer reference so OpenUtau truthfully shows `Select Singer`; the OpenACE voice id remains only in round-trip diagnostics. A regression test locks this behavior.
- Evidence: `artifacts/e2e_screenshots/openutau_host_validation/`. OpenUtau synthesis/playback remains unvalidated because no singer voicebank is installed in this sandbox; this is explicitly not claimed.

Validation after iteration 82: targeted USTX regression passed; frontend production build remained green; real host visual validation passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 83 — real engine invocation contract audit

Implemented and verified:

- Statically audited the actual upstream SoulX-Singer `cli/inference.py`, `preprocess/pipeline.py`, `soulxsinger/utils/data_processor.py`, upstream example metadata, ACE-Step `cli.py`, `acestep/inference.py`, and checkpoint downloader contract without needing GPU execution. Invocation modes, checkpoint filenames, preprocess arguments, `complete`/`repaint` task fields, and 20 ms score-F0 hop assumptions were checked against source rather than guessed.
- Found and fixed a genuine SVS contract defect: OpenACE note splitting uses lyric `-` for vowel/melisma continuation, but the SoulX adapter previously fed that literal hyphen into lyric pronunciation lookup, causing real split-note projects to fail before inference. The adapter now follows the upstream MIDI/metadata convention: continuation entries reuse the source sung lyric/token and emit `note_type=3`; leading continuation without a source note fails loudly.
- Mirrored ACE-Step's own model-downloader contract by synchronizing authoritative checkpoint Python code from `acestep/models/base` and `acestep/models/turbo` into downloaded `acestep-v15-base`/`acestep-v15-turbo` checkpoint directories after bootstrap. A temp-tree regression test proves exact file replacement while excluding `__init__.py`.
- `scripts/verify_local_gpu.py` now preflights required SoulX/SVC/RMVPE/ACE-Step base files with sizes plus CUDA free/total memory, writes that evidence to `artifacts/local_gpu/report.json`, fails before model launch when bootstrap artifacts are missing, and warns when the visible GPU is below the 12GB acceptance target.

Validation after iteration 83: focused melisma/bootstrap-code-sync regressions passed; Python compilation passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0). No real GPU inference is claimed.

## Iteration 84 — real OpenUtau SVP importer validation

Implemented and verified:

- Exported a representative SVP fixture and opened it in the official visible OpenUtau Linux x64 v0.1.576 host both by direct file launch and File > Open. The first host pass exposed a genuine exporter defect: OpenACE divided pitch cents by 100 even though SVP `pitchDelta` is cents, reducing an intended +80 cent deviation to 0.8 cents.
- Fixed the exporter to write pitch cents directly and to emit an empty singer database instead of the meaningless internal `zero-shot-reference` id. Regression tests now lock cents-valued `pitchDelta` and empty unmapped database output.
- Revalidated the fixed SVP in the same real host. Clean host-saved USTX round-trip pitch-deviation samples are exactly `0/50/80/50/0` cents at ticks `0/240/480/720/960`; notes remain exactly `你` C4 `0+480` and `好` D4 `480+480`; vibrato length/period/depth and loudness automation remain correct. The singer now truthfully shows generic `[Missing]`/Select Phonemizer rather than `[Missing] zero-shot-reference`.
- Evidence: `artifacts/e2e_screenshots/openutau_svp_validation/`, including `HOST_VALIDATION.md`, fixed parse summary, input copies, and host-saved round-trip USTX. This validates OpenUtau's SVP importer only; it is not Synthesizer V validation. Remaining host/format limitations: OpenUtau retains an empty default Track1, does not preserve mixer gain/pan/color, and the SVP fixture carries no project-title field.

Validation after iteration 84: focused SVP regressions passed; real host revalidation passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 85 — arrangement time-range ripple delete

Implemented and verified:

- Alt-dragged arrangement time ranges are now destructive ripple-edit ranges, not only repaint selections. `Ripple delete time range` cuts the exact musical tick range across every track and shifts downstream material left once while preserving cross-track synchronization.
- Backend/core semantics are truthful rather than visual-only: vocal notes crossing range boundaries reuse the validated vowel-continuation note splitter and reject impossible consonant-only continuations; audio clips overlapping the range are trimmed/split with exact source offsets; notes, breaths, automation points, and positive-tick tempo points inside the range are removed while downstream material shifts. Automation receives the end-of-range interpolated value at the new boundary rather than silently dropping curve shape.
- Browser QA at exact 1272×837 verified a 480–960 range: long `你` note `0+960 → 0+480`, downstream `好` `1440 → 960`, inside breath removed, downstream breath shifted, crossing clip `240+1200 offset0` split into `240+240 offset0` plus generated `480+480 offset720`, fully inside accompaniment removed, overlapping/downstream accompaniment clips cut/shifted exactly, reload persistence exact, zero-length range safe, playback clean.
- Initial QA exposed two integration defects: undo captured the post-delete state because backend SSE could arrive before history recording, and the tall bottom-row clip menu overflowed a 132px arrangement viewport. Both were fixed and independently retested: Ctrl+Z now restores canonical pre-delete notes/clips/breaths/automation exactly, Ctrl+Y reapplies exact post-delete state, and the menu is contained/scrollable at `204×128` with all actions reachable. Long ripple labels were then widened to full menu columns.
- Evidence: `artifacts/e2e_screenshots/time_range_ripple/`.

Validation after iteration 85: focused core regressions passed; frontend production build passed; independent browser QA and defect retests passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 86 — agent-native time-range ripple editing

Implemented and verified:

- The destructive time-range ripple operation is now exposed as an atomic agent operation rather than being browser-only: CLI `ripple-delete-range <project> <start_ticks> <end_ticks>` and MCP `ripple_delete_range(project_id, start_ticks, end_ticks)` share the same validated core implementation as the server/UI, persist through the canonical project store, and use the existing best-effort SSE notification path.
- Subprocess CLI regression proves exact persistence for boundary-split vocal notes and source-offset-split audio clips; direct MCP regression proves exact downstream note movement and loud invalid-range failure. `skills/openace/SKILL.md` now documents the command, MCP tool, tick semantics, and destructive-editing caution.

Validation after iteration 86: focused CLI/MCP ripple regressions passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 87 — piano-roll note audition preview

Implemented and verified:

- Piano-roll editing now has an ACE-like editor-only note audition preview. Creating a note, clicking/selecting an existing note, and vertically dragging pitch trigger short triangle-wave WebAudio tones at exact MIDI frequency; the control is explicitly labeled as editor audition, not vocal synthesis. A persistent `♪ Audition` toolbar toggle survives reload and fully suppresses new preview nodes when off.
- Real-browser AudioContext/OscillatorNode instrumentation verified exact frequencies (`pitch62=293.6648Hz`, `pitch64=329.6276Hz`, controlled drag ending `pitch67=391.9954Hz`), toggle persistence, toggle-off suppression, undo/redo, playback, and clean console/network.
- Initial QA exposed excessive oscillator pileup on very fast pitch drags. The audition throttle now applies globally rather than only per-pitch; retest reduced a fast pitch67→75 drag from 9 overlapping oscillators to 2 spaced 100.7ms, while controlled drags still audition correct ascending frequencies. Leading-edge throttling can skip transient intermediate/final pitches during extremely fast gestures; this is intentional preview behavior, not synthesis timing.
- Evidence: `artifacts/e2e_screenshots/note_audition/`.

Validation after iteration 87: frontend production build passed; independent browser audio-instrumentation QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 88 — zero-shot reference voice quality guidance

Implemented and verified:

- Voice-library uploads now persist truthful local quality measurements in addition to duration/sample-rate metadata: peak level, clipping ratio, RMS dBFS, 20ms-frame silence ratio, usable voiced seconds, and conservative actionable warnings for very short/long, mostly silent, clipped, very low-level, or low-sample-rate references. These are guidance signals only; they do not claim to predict neural output quality.
- RenderPanel now exposes native reference audition playback through a secure `/api/voices/{id}/audio` endpoint, a compact metrics line, and amber warnings before rendering. Valid but suboptimal references upload/assign without hard failure; corrupt or truly too-short audio still rejects loudly.
- Independent visible-Chrome QA at exact 1272×837 verified a clean 3s reference (`peak 0.40002`, RMS `-10.97dBFS`, voiced `3.0s`, no warnings), native audio progression, exact warnings for short/clipped/silent fixtures, unchanged rejection of too-short/corrupt input, rename/delete/unassign/reload/SSE regressions, and contained panel layout.
- QA exposed raw JSON upload errors; RenderPanel now uses the existing readable-detail extractor. Retest showed exact plain errors `reference voice is too short` and `reference voice is not readable audio` with all functional regressions still passing.
- Evidence: `artifacts/e2e_screenshots/voice_quality/`.

Validation after iteration 88: focused voice-library tests passed; frontend production build passed; independent browser QA and UX retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 89 — automatic lyric entry for newly drawn notes

Implemented and verified:

- Pencil-created notes now open the existing focused inline lyric editor automatically when the pointer is released, centered over the newly resized note. This removes the lyricless-note/double-click workflow break without assigning any fake default lyric.
- Independent visible-Chrome QA at exact 1272×837 verified exact editor placement, repeated creation, Enter and blur commits (`你`, `好`, `啦` with correct phonemes), Escape cancellation without corruption, no accidental editor during existing-note move/resize, undo/redo, reload persistence, and marquee/copy/paste regressions.
- Evidence: `artifacts/e2e_screenshots/note_auto_lyric/`.

Validation after iteration 89: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 90 — monophonic vocal-note overlap integrity

Implemented and verified:

- Overlapping vocal notes are now treated as invalid musical input instead of silently corrupting cumulative SoulX timing. Backend validation rejects overlapping notes loudly for workstation, CLI, MCP, and import paths; exact end=start legato remains valid.
- Piano-roll editing resolves collisions deterministically at transaction boundaries: move/resize gestures, paste, quantize, and horizontal nudges trim earlier notes to the next onset and remove zero-length remnants. Lyrics/phonemes stay attached to the surviving trimmed note; no fake overlap crossfade or hidden timing shift is invented.
- Independent visible-Chrome QA at exact 1272×837 verified exact legato acceptance, creation/move/resize/paste/nudge collision resolution, lyric/phoneme preservation, paste survivor selection, undo/redo exactness, reload/backend non-overlap persistence, zero save 422s, and clean console/network. Quantize shares the same resolver but a collision-specific browser scenario was not constructed.
- Evidence: `artifacts/e2e_screenshots/note_overlap/`.

Validation after iteration 90: focused backend overlap tests passed; frontend production build passed; independent browser QA passed with the stated quantize caveat; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 91 — zero-shot reference trimming workflow

Implemented and verified:

- Reference voices can now be trimmed into exact sample-based WAV copies from the Voice panel while preserving the original upload. Copies persist lineage (`source_voice_id`, trim range), are reanalyzed for duration/quality metrics, publish through SSE, and are automatically assigned to the current vocal track.
- Backend validation rejects negative/reversed/tiny/out-of-duration ranges loudly without library growth; the endpoint serves only library-owned audio paths.
- Independent visible-Chrome QA at exact 1272×837 verified a 5s source trimmed to exactly 72,000 frames/1.5s at 48kHz, automatic selection/assignment, correct quality warning, native audition duration/progress, unchanged original, reload persistence, readable invalid-range errors, rename/delete regressions, contained layout, and clean console/network apart from intentional 422s.
- Evidence: `artifacts/e2e_screenshots/voice_trim/`.

Validation after iteration 91: focused voice-library trim tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 92 — musically useful ±600-cent pitch editing

Implemented and verified:

- Pitch automation and per-note pitch handles now support ±600 cents instead of the previous ±100/120-cent toy range. Backend validation accepts the full six-semitone range and rejects only values beyond it.
- Per-note pitch curves are now drawn in absolute piano-pitch space rather than being squashed inside the source note rectangle, so deliberate slides visibly cross multiple rows; inverse mouse mapping is continuous-pitch based and quantitatively exact.
- Independent visible-Chrome QA at exact 1272×837 verified exact ±100/±200/±600-cent positive and negative mappings, multi-row rendering, point drag/delete, automation top/middle/bottom exact `+600/0/-600`, undo/redo, reload persistence, note-audition frequency, lyric/phoneme preservation, monophonic overlap regression, and clean console/network.
- Evidence: `artifacts/e2e_screenshots/extended_pitch/`.

Validation after iteration 92: focused editing tests passed; frontend production build passed; independent browser QA passed. The first full run exposed one stale piano-roll E2E coordinate expectation after the intentional absolute-pitch mapping change; the test was corrected and the final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 93 — piano-roll left-edge note resizing

Implemented and verified:

- Vocal notes can now resize from either edge. Left-edge drags preserve the note end anchor, clamp collectively at tick zero and one-grid minimum duration, and work for multi-selection without collapsing relative spacing; right-edge behavior remains unchanged.
- Existing attachment data (lyrics, phonemes, vibrato, pitch curves) stays attached because resizing edits timing rather than replacing note identity. Collision resolution still trims overlaps deterministically on release.
- Independent visible-Chrome QA at exact 1272×837 verified exact single/multi tick math, zero/minimum clamps, fixed-end anchoring, collision resolution, lyric/phoneme preservation, auto-lyric/move/copy regressions, undo/redo, reload persistence, and clean console/network.
- Evidence: `artifacts/e2e_screenshots/note_left_resize/`.

Validation after iteration 93: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 94 — media-bin tags and folder organization

Implemented and verified: durable sidecar-backed media tags/folders with validation, partial PATCH preservation, SSE/list integration, folder filtering, metadata-aware search, chips, prompt editing, safe in-use deletion protection, and automatic metadata cleanup after file deletion. Browser QA verified upload/listing/chips/filter/search/reload/long-label rejection/clearing, drag-created arrangement clip, context-delete clip removal, fresh-file metadata assignment, UI deletion, and sidecar cleanup. Evidence: `artifacts/e2e_screenshots/media_organization/`.

Validation after iteration 94: focused media-bin tests passed; frontend production build passed; independent browser QA and focused retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 95 — autosave status and failure recovery

Implemented and verified: unified project persistence now exposes saving/saved/error state, readable failure detail, click-to-retry recovery, race-safe latest-save handling, and undo/redo failure surfacing instead of swallowed save errors. Browser QA verified normal and rapid-edit transitions, induced PUT failure, blocked retry, undo/redo failure visibility, successful retry persistence, reload state, contained transport layout, and clean console/network apart from intentional aborts. Evidence: `artifacts/e2e_screenshots/autosave_status/`.

Validation after iteration 95: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests`, exit 0).

## Iteration 96 — render job cancellation

Implemented and verified: render jobs now expose honest queued/running cancellation through API, UI, CLI, and MCP. Queued jobs become durably canceled before engine start; running jobs use a cross-thread cancellation token that terminates local engine subprocess process groups, raises `JobCancelled`, avoids adopting canceled output into tracks, and keeps the serialized FIFO queue alive for later renders. SoulX, ACE-Step, Demucs, and explicit CI fixture orchestration all share the same cancellation-aware subprocess boundary. Browser QA with an 8s delayed fixture verified queued cancellation in 0.545s, running cancellation in 0.532s, no output/track adoption, successful later render recovery, hidden cancel controls on completed jobs, reload persistence, exact 409 repeat-cancel semantics, and clean console/network. Evidence: `artifacts/e2e_screenshots/render_cancellation/`.

Validation after iteration 96: focused cancellation/API/CLI tests passed; MCP stdio and streamable-HTTP tool tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 97 — real Demucs CPU separation validation

Implemented and verified: the optional production Demucs runtime (`demucs 4.1.0`, CPU torch) was installed in the validation environment and exercised without `OPENACE_CI_SYNTH_FIXTURE`. A direct adapter integration test proved real `htdemucs` invocation produces distinct nonzero same-length stereo vocal/accompaniment stems. Visible-browser production QA uploaded a 2s mixture, completed a non-fixture Demucs job in 6.38s, created separated tracks live, showed distinct waveforms and truthful `Demucs htdemucs local stem separation` provenance, passed playback/mute/reload persistence, and remained console/network clean. This validates CPU orchestration/runtime only; it does not claim perceptual musical separation quality or GPU behavior. Evidence: `artifacts/e2e_screenshots/demucs_real_cpu/` and `tests/test_real_demucs_integration.py` with `OPENACE_RUN_REAL_DEMUCS=1`.

Validation after iteration 97: real Demucs integration test passed; independent production browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 98 — truthful render job progress

Implemented and verified: render jobs no longer sit silently at 5% until completion. Engine adapters and RenderService now publish honest coarse stage checkpoints—never interpolated fake smooth progress—for fixture/SoulX/ACE-Step/Demucs/SVC execution, post-processing, arrangement integration, and diagnostic writing. Progress callbacks are marshaled safely back onto the asyncio loop, remain cancellation-aware, persist through durable job state, and update the browser over SSE. The jobs panel now shows percent text, live elapsed/queued time, and FIFO queue position. Browser QA with an 8s fixture verified exact coarse transitions `12% → 84% → 92% → 100%`, increasing elapsed time, FIFO `#1`, correct queue advancement, cancellation regression, reload persistence, contained layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/render_progress/`.

Validation after iteration 98: focused render progress/cancellation tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 99 — click-free live playback reconstruction

Implemented and verified: live arrangement/mixer edits no longer hard-stop the entire audible graph before decoding replacements. Each source now routes through an independent transition gain; reconstruction fades the old graph out and the replacement graph in with 90ms audio-clock 17-point equal-power curves, while manual clip fades/crossfades remain on separate automation gain nodes. Old sources stop only after the fade and obsolete master analyser/graph connections are cleaned up. Rapid edits remain generation-safe, while pause/stop/seek/loop keep their intentional hard-stop or rescheduling behavior. Browser instrumentation verified five rapid edits produced exactly five paired curves, old sources stopped 120ms in the future rather than immediately, transport advanced smoothly, no runaway stale-source accumulation occurred, manual fade/crossfade ramps stayed correct, analyser level never collapsed to zero (minimum about 0.055 then recovered), seek rescheduled ramps, and loop restarts continued after live edits. Evidence: `artifacts/e2e_screenshots/playback_rebuild_crossfade/`. Perceptual clicklessness cannot be proven in the silent sandbox; evidence is scheduling/analyser-level.

Validation after iteration 99: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 100 — truthful live loudness metering

Implemented and verified: the master bus now includes a persistent zero-gain AudioWorklet loudness tap rather than a fake VU/LUFS label. The processor applies published 48 kHz K-weighting shelf/high-pass constants, maintains real 400ms momentary and 3s short-term windows, reports sample-rate honesty (`LUFS` only at exactly 48 kHz host rate, otherwise `LUFS≈`), and preserves rolling history/maxima across live playback reconstruction. The first browser QA exposed a real defect—metering froze after mute/pause because the worklet was torn down with the playback graph. The monitor architecture was corrected: the processor/sink persist, each playback master input is a detachable feed, old feeds disconnect after crossfades, muted playback still creates a zero-input master graph, stop disconnects the feed immediately, and Reset now clears internal filter/window state through the worklet port rather than merely clearing UI text. Controlled steady-tone retest verified stable baseline loudness, volume-down reduction, live-rebuild continuity, momentary decay to about -104/-108 on silence, short-term decay to -112.7, mute/unmute recovery, truthful reset, sidebar-contained layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/loudness_meter/`.

Validation after iteration 100: frontend production build passed; independent browser QA plus focused defect retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Zero-gain sink inaudibility is implementation-level evidence only; certified integrated loudness is not claimed.

## Iteration 101 — real OpenUtau voicebank synthesis validation

Validated real host synthesis rather than only visual project loading. A temporary noncommercial Eugene/友人 Japanese CVVC voicebank was installed outside the repository solely for validation; no voicebank source files or voicebank-derived rendered audio are committed. The OpenACE-generated USTX used CVVC-safe romaji notes and was patched only for the host test with the installed singer id and OpenUtau's Japanese presamp phonemizer. Official OpenUtau 0.1.576 showed singer `友人`, `JA VCV & CVVC`, and `WORLDLINE-R`; logs confirm `Attach singer to track: 友人`, `Phonemized`, `Part rendered.`, and `StartPlayback at 00:00:00`. The rendered cache was measured as nonzero 4.85s 44.1kHz mono audio (RMS 0.2017, peak 0.7327), closely matching eight quarter notes at 100 BPM. Evidence: `artifacts/e2e_screenshots/openutau_voicebank_synth/`; the rendered WAV itself is deliberately excluded for licensing safety.

Validation after iteration 101: no production code changed after the immediately preceding full suite (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); host evidence is GUI/log/WAV-measurement based. Perceptual playback quality remains environment-limited and unclaimed.

## Iteration 102 — explicit OpenUtau host singer mapping

Implemented explicit optional per-track `openutau_singer` / `openutau_phonemizer` interop metadata. Empty values preserve the safe previous `Select Singer` export behavior; populated values export exact host ids while the independent OpenACE zero-shot voice id remains in the voice-part comment. USTX import now round-trips host metadata instead of incorrectly treating an OpenUtau singer as an OpenACE voice id. Browser QA verified expandable vocal-track controls, reload persistence, toolbar undo/redo, unchanged OpenACE voice/reference/render state, exact exported USTX values, contained layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/openutau_host_mapping/`.

Validation after iteration 102: frontend production build passed; focused interop tests passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 103 — OpenUtau host save roundtrip and snap-first repair

Validated official OpenUtau 0.1.576 Ctrl+S roundtrip using the CVVC-safe Eugene validation project. The host saved/re-rendered/played the project; OpenACE import preserved all 8 note positions/durations/pitches/lyrics, 100 BPM tempo map, singer `友人`, phonemizer `OpenUtau.Plugin.Builtin.JapanesePresampPhonemizer`, and independent `voice_id: zero-shot-reference`. Evidence: `artifacts/e2e_screenshots/openutau_save_roundtrip/`. The host validation exposed a real semantic defect: automatic OpenUtau snap-first transition anchors were imported as frozen user pitch automation. Fixed by storing `pitch_snap_first`, stripping generated first anchors on import, and regenerating the first anchor from the current contiguous previous-note pitch on export; regression coverage proves editing the preceding pitch changes the regenerated transition rather than reusing stale automation. Re-importing the host-saved artifact now produces empty user pitch curves for all eight notes while preserving host mapping. No voicebank or voicebank-derived audio is committed.

Validation after iteration 103: frontend production build passed; focused interop suite passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 104 — debounced automatic vocal rendering and race-safe render completion

Implemented an explicit opt-in automatic vocal render workflow rather than pretending ACE Studio-style background refresh is instant. The RenderPanel persists `Auto render edits` locally, waits 1.5s after edits settle, scans vocal tracks with deterministic render fingerprints, enqueues stale or never-rendered tracks through the normal FIFO render queue, suppresses duplicates while a matching job is active, and remembers canceled/failed attempts so they do not retry forever until musical input changes. Manual render uses the same input attempt fingerprint. Browser QA verified preference persistence, no spurious non-stale jobs, exactly one debounced job after rapid edits, no parallel job during an active render, cancellation without infinite retry, new-input retry after cancellation, manual render regression, contained layout, and clean console/network.

The first adversarial QA exposed a critical backend race: render completion saved the stale project snapshot loaded before inference and overwrote concurrent user edits. Render completion paths now re-read the latest persisted project and merge only job-generated outputs. Vocal completion stores the fingerprint of the original render input snapshot, so mid-render edits truthfully remain stale and trigger follow-up work; deleting the target vocal track before completion fails loudly rather than resurrecting it. Music generation, stem separation, and SVC completion also merge newly generated tracks/clips into the latest project, and repaint replaces only the accompaniment clip id captured when the job started rather than an unrelated clip the user may have created meanwhile. A deterministic regression test proves mid-render lyric edits survive completion and the render fingerprint differs from the changed current input. Focused browser retest verified the edit `萨 → 呢` survived, stale badge appeared, exactly one automatic follow-up `job_ed35460f4173` queued, follow-up completion cleared staleness (`fp == hash == 8b3ff71f9430eba5`), rapid-edit debounce/cancel/manual regressions passed, and console/network stayed clean. Evidence: `artifacts/e2e_screenshots/auto_render/`, especially `14_fix_followup_queued.png` and `15_fix_followup_completed.png`.

Validation after iteration 104: deterministic concurrent-edit regression test passed; frontend production build passed; independent browser QA and focused retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Failure-retry semantics distinct from cancellation remain untested because no controlled failure fixture exists without further code changes.

## Iteration 105 — conflict-safe project persistence

Hardened whole-project persistence against the remaining autosave/render race. Job-created tracks and clips now carry explicit `created_by_job_id` provenance. `PUT /api/projects/{id}` validates the incoming project, then conservatively merges unacknowledged render output from the current server state: existing tracks keep authoritative render path/revision/fingerprint because those fields are not user-editable; fresh job-created tracks/clips survive stale autosaves only when the payload predates job completion; repaint output path/duration/label merge onto the same clip without losing user position/gain/fade edits; once the client demonstrably knew about generated output, deletion is honored. Focused API regressions cover vocal metadata preservation, generated SVC-track preservation, aware deletion, and repaint merge semantics. Visible-browser QA replayed a real pre-completion whole-project payload after render completion: both user lyrics and completed render output survived, fingerprint/input hash remained truthfully different, exactly one automatic follow-up queued and cleared staleness, and manual title edit/save/undo/redo/reload stayed clean. Evidence: `artifacts/e2e_screenshots/conflict_safe_save/`.

Validation after iteration 105: focused conflict-safe API tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Browser QA did not separately exercise fresh job-created track or repaint merge paths; those are API-regression-covered. General multi-client collaborative musical-edit merging remains out of scope.

## Iteration 106 — automatic render failure retry semantics

Added an explicitly environment-gated CI-only vocal failure hook (`OPENACE_CI_FIXTURE_FAIL_VOCAL_FILE`) inside the existing fixture engine; it is never active in production or ordinary fixture runs. Browser QA verified the honest failure contract that cancellation testing could not cover: the first stale automatic render failed once with visible exact error `explicit CI vocal render failure requested`, unchanged input produced zero retries after ~4.5s, the FIFO queue remained usable, editing lyrics permitted exactly one new automatic attempt, removing the failure trigger allowed that retry to complete and clear staleness, and manual render completed successfully. Evidence: `artifacts/e2e_screenshots/auto_render_failure/`.

Validation after iteration 106: frontend production build passed in the previous unchanged frontend state; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 107 — undo/redo transaction hardening

Hardened workstation history for dense editing. Rapid direct non-transient edits are time-coalesced into coherent undo entries rather than flooding history; continuous drag transactions retain exact single-gesture semantics. SSE/project reconciliation now uses semantic ancestry signatures that ignore derived render metadata and backend-generated phoneme timing while treating unknown external musical/arrangement edits as history-invalidating rather than silently allowing undo to revert them. Browser QA initially exposed two real defects: title edits were transient/non-undoable, and backend rephonemization made lyric echoes look external. Both were fixed. Corrected retest verified rapid title and lyric edits each form exact coalesced undo/redo steps, volume/fader coalescing, note-drag and pitch-automation drag exactness, render completion preserving usable history, external API edits conservatively invalidating history, reload persistence, and clean console/network. Evidence: `artifacts/e2e_screenshots/undo_hardening/`.

Validation after iteration 107: frontend production build passed; independent browser QA plus focused defect retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 108 — arrangement clip slip editing

Implemented standard DAW slip editing for arrangement clips. Shift+dragging a single audio/accompaniment clip now changes `offset_ticks` while preserving `start_ticks` and `duration_ticks`; movement is snapped consistently with existing clip editing, clamps at zero and at source-end minus clip duration when decoded waveform duration is known, and uses stable original-drag anchors so variable slips do not drift. Normal drags, edge trims, and multi-selection moves keep their prior semantics. Visible-browser QA on a real decoded fixture verified fixed-boundary waveform phase shift, exact offset `0 → 240`, playback scheduling at source offset `0.25s`, left clamp `0`, right clamp `960` for the 2s source, exact single-transaction undo/redo, reload persistence, multi-selection regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/clip_slip_editing/`.

Validation after iteration 108: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Playback correctness is instrumentation-level; no perceptual audio claim is made.

## Iteration 109 — per-track stem export

Implemented production stem export through UI/API/CLI/MCP. `export_stems_zip` renders each audible track separately using the same tempo-aware source offsets/slip positions, fades, automatic same-track crossfades, clip gain, and track volume semantics as the master, then packages PCM24 WAV stems plus a truthful `stems_manifest.json`; individual stems are deliberately not loudness-normalized. Master export was also corrected to honor standard solo semantics rather than only mute. Browser QA downloaded valid zips and Python sample analysis verified distinct non-silent Lead/Harmony stems, exact reconstruction within PCM24 tolerance, mute/solo filtering in stems and master, automatic-crossfade envelope correctness, tempo-aware slipped offsets, master-WAV regression, CLI and real stdio MCP export, clean layout/console/network. QA exposed uncompressed working directories left beside zips; this was fixed with a cleaned temporary workspace and regression-tested. Evidence: `artifacts/e2e_screenshots/stem_export/`.

Validation after iteration 109: focused stem export tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 110 — playback-aligned export panning

Corrected master/stem export to apply the actual WebAudio `StereoPannerNode` algorithm for mono and stereo sources, so exported audio matches workstation playback rather than ignoring track pan. Center-panned stereo remains unchanged; hard-panned stereo correctly sums/crossfeeds channels per the WebAudio specification. Browser export QA verified hard-left stems with zero right-channel energy, hard-right stems with zero left-channel energy, unchanged non-silent center stereo, master channels correlated with the correct panned sources at approximately 1.0, correct zip/manifest shape, no temporary stem-directory residue, and clean console/network/layout. Evidence: `artifacts/e2e_screenshots/export_panning/`.

Validation after iteration 110: focused stem/pan exporter tests passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 111 — exact linear-ramp inversion for expression DSP

Fixed a core timing defect in the vectorized seconds→ticks conversion used by Dynamic/Air/Energy/Tension/Falsetto post-render DSP. The old vectorized inverse treated every segment as constant BPM, so expression automation sample positions drifted from authored musical ticks inside linear tempo ramps. It now mirrors `Project.seconds_to_ticks_float` exactly, including logarithmic inversion of reciprocal-BPM linear ramp segments, step segments, negative pre-zero positions, boundaries, and after-end positions. Regression coverage compares 2000 vectorized probes against the scalar exact implementation with maximum error below `1e-7` ticks and proves the old constant-rate approximation materially diverges inside the ramp. Existing expression DSP tests remain green.

Validation after iteration 111: focused inversion regression and full expression test module passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). No browser UI behavior changed.

## Iteration 112 — track volume and pan automation

Implemented absolute time-varying track volume/pan automation rather than only static mixer controls. `VocalAutomation` now carries `volume` and `pan` envelopes on every track; the automation surface exposes editable Volume and Pan lanes with musical-tick brush/line editing, selection copy/paste/delete, undo/redo, dense-gesture coalescing, and reload persistence. Playback includes these lanes in its audio snapshot and schedules exact AudioParam automation onto per-track gain/pan buses, subdividing musical segments so ramped tempo timing remains truthful. Master/stem export evaluates the same envelopes at exact timeline sample positions using the fixed seconds→ticks inverse and applies time-varying WebAudio stereo-panner semantics. Automation values are absolute overrides when present, and volume/pan lanes are deliberately excluded from vocal render fingerprints because they are post-render mix controls. Browser QA verified exact persisted fades/pan sweeps, dense brush coalescing, undo/redo/reload, clean playback with measured energy drop `2.69×` and left-to-right stereo dominance reversal, no render-staleness regression, valid STEMS export matching the automation shape, and clean console/network. Evidence: `artifacts/e2e_screenshots/mix_automation/`.

Validation after iteration 112: focused stem-export and render-fingerprint tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 113 — compressed and lossless master codecs

Implemented MP3, FLAC, and OGG distribution exports through UI/API/CLI/MCP. Each format first runs the same standards-compliant stereo master pipeline as WAV, then encodes through ffmpeg: MP3 `libmp3lame` at 320 kbps, lossless FLAC compression level 8, and OGG Vorbis quality 6. Encoder failure or empty output fails loudly. Unit coverage validates real codec names, durations, non-silent FLAC decode, and master-pipeline invocation; visible-browser QA verified the new export buttons, clean three-column layout, successful MP3/FLAC/OGG downloads, WAV/STEMS regressions, ffprobe metadata (`mp3` 48kHz stereo 320kbps 2.04s, `flac` 2.00s, `vorbis` 2.00s), and clean console/network. Evidence: `artifacts/e2e_screenshots/codec_export/`.

Validation after iteration 113: focused codec-export tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 114 — shared musical snap grid

Lifted the formerly piano-roll-local grid control into shared timeline state and persisted it in browser local storage. Arrangement clip/note/fade/trim/slip dragging, loop-range creation, clip split/paste/duplicate snapping, visual subdivision density, automation range/breath/paste snapping, and tempo-point editing now honor the same 1/4, 1/8, 1/16, or 1/32 resolution. Browser QA verified exact backend tick evidence across the snapping matrix, reload persistence, automation/tempo sharing, undo/redo, and clean console/network. Adversarial QA exposed two real defects: arrangement subdivision lines did not redraw immediately because the draw effect missed the snap dependency, and newly created notes lost undo after backend echo because optional `pitch_snap_first` differed from the normalized backend default. Both were fixed and focused retest passed with immediate 28px→112px→14px visual spacing changes, exact created-note undo/redo after save echo, and clip snapping regression. Evidence: `artifacts/e2e_screenshots/shared_snap_grid/` and `artifacts/e2e_screenshots/shared_snap_grid_retest/`.

Validation after iteration 114: frontend production build passed; independent browser QA plus defect retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 115 — undo ancestry default normalization

Hardened undo/redo semantic ancestry against backend model normalization. Locally created objects often omit optional fields that FastAPI/pydantic returns explicitly (`null`, empty strings, empty arrays, zero defaults); the signature canonicalizer now supplies those schema defaults for tracks, automation envelopes, clips, breaths, and notes before comparison. Browser retest first exposed a deeper key-order sensitivity: appended normalized keys serialized in a different order than backend schema keys even when values matched. The signature now uses key-sorted canonical JSON rather than insertion-order `JSON.stringify`. Focused browser verification passed exact add-track undo/redo after save/SSE echo, including identical backend-normalized restored fields, plus note, breath, and clip regressions. Evidence: `artifacts/e2e_screenshots/undo_default_normalization/` and `artifacts/e2e_screenshots/undo_track_keyorder_retest/`.

Validation after iteration 115: frontend production build passed; independent browser QA plus focused retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 116 — direct automation point dragging

Implemented standard direct manipulation of existing automation points across non-breath lanes. With the Brush tool, points can now be hit-tested and dragged in musical time/value instead of only overwritten by brush strokes; movement honors the shared snap grid, lane-specific ranges including bipolar pitch/pan clamps, transient single-transaction undo semantics, and overlap deduplication. Right-click deletes a point without creating stray points on empty canvas, while Line/Erase/Shift-range behavior remains intact. Browser QA verified exact backend tick/value movement (`960/0.3 → 1260/0.6`), one-step undo/redo, reload persistence, pan clamping exactly to ±1, right-click deletion undo, erase and range-selection regressions, and clean console/network/layout. Evidence: `artifacts/e2e_screenshots/automation_point_drag/`.

Validation after iteration 116: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 117 — global workflow audit defect fixes

A broad adversarial workstation audit verified core creation/editing/render/export flows but found seven implementable UX/state defects. Fixed and browser-retested: current project now persists across reload instead of opening the first pinned project; transport no longer clips at 1600px (`max right=1588`); Ctrl+Shift+Z redoes while Ctrl+Z/Ctrl+Y regressions remain exact; newly added tracks become selected; Escape fully closes the project manager; media drags honor the shared 1/32 grid (`raw≈330 → 360`) while Alt preserves raw fine placement (`330`); Media Bin “Add at playhead” reuses the selected non-vocal track instead of creating duplicates. Evidence: `artifacts/e2e_screenshots/global_workflow_audit/` and `artifacts/e2e_screenshots/global_audit_fixes/`.

Validation after iteration 117: frontend production build passed; independent browser audit/fix retest passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 118 — complete editor grid alignment

Closed remaining hardcoded sixteenth-note editor behavior after the shared-grid audit. Piano-roll and automation visual subdivision density now follow the same selected grid as arrangement editing, redraw immediately when the selector changes, and piano-roll ruler seeking snaps with the selected resolution. Browser QA verified raw seek ≈1170 landing exactly on tick 960 at 1/4 and tick 1200 at 1/32, immediate 112px/14px subdivision spacing changes in both piano and automation surfaces, exact note-drag regression (`480→420` at 1/32) with undo, and clean console/network. Evidence: `artifacts/e2e_screenshots/grid_alignment/`.

Validation after iteration 118: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 119 — triplet musical grid resolutions

Added shared eighth-note and sixteenth-note triplet snapping to the workstation grid selector. Because grid division is shared across piano roll, arrangement, automation, tempo editing, and ruler seeking, `1/8T` now produces exact 160-tick steps and `1/16T` exact 80-tick steps at PPQ 480 rather than approximating them visually. Browser QA verified selector labels/persistence, exact ruler seeks (`1120` at 1/8T, `1200` at 1/16T), arrangement clip moves (`+160`/`+80`), piano note creation (`2560/160` and `2480/80`), immediate triplet visual subdivision spacing in piano/automation, undo/reload regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/triplet_grid/`.

Validation after iteration 119: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 120 — continuous lyric entry

Implemented vocal-editor-style continuous lyric entry. The lyric editor now commits with Tab and moves focus to the next time-sorted note, Shift+Tab moves backward, Enter still commits/closes, Escape cancels, and normal blur commits; a guard prevents the programmatic focus transition from double-committing the old editor. Browser QA verified exact forward chain `啊/吗/呜` across three notes without duplicate commits, clean boundary close, Shift+Tab editing, Enter/Escape/blur regressions, exact undo/redo, and clean console/network. Invalid ASCII lyrics on a Mandarin track correctly failed backend validation rather than being silently accepted. Evidence: `artifacts/e2e_screenshots/continuous_lyrics/`.

Validation after iteration 120: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 121 — batch lyric distribution

Added a professional batch lyric editor to the piano roll. It targets the time-sorted selection when notes are selected, otherwise the whole track; distributes Mandarin/Cantonese text one CJK character per note while skipping punctuation consistently with the backend phonemizer; treats whitespace-separated English words as tokens; and preserves `-` melisma continuation tokens. The editor exposes live token/target counts, mismatch warnings, Escape cancellation, Ctrl+Enter/Apply, and a single undoable transaction that clears derived phonemes for strict revalidation.

Browser adversarial QA initially exposed a real defect: the frontend correctly preserved `-`, but backend validation rejected standalone melisma continuations. This is now fixed truthfully: validation derives a continuation note as a single sustained vowel copied from the nearest preceding sung lyric, while orphan `-` remains invalid and produces a visible save error. Retest verified `你好，- → 你/好/-`, correct `au` continuation phoneme, exact undo/redo, Mandarin punctuation skipping, selected-subset targeting, mismatch behavior, continuous-Tab regression, and no unrelated console/network failures. English whitespace tokenization was implemented but remains visually untested because no safe English browser fixture was available in the focused pass. Evidence: `artifacts/e2e_screenshots/batch_lyrics/`.

Validation after iteration 121: focused acoustic/CLI tests passed; independent browser QA passed after defect fix; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 122 — volume/pan automation editing semantics

Completed shared editing semantics for the previously browser-only volume/pan automation lanes. Core automation operations now accept `volume` and `pan` through the same CLI/MCP-compatible lane API with correct ranges (`volume` 0–1, `pan` −1–1), and destructive time-range ripple deletion now processes those lanes instead of silently leaving them unshifted. Regression tests cover lane validation and exact ripple behavior. Browser QA verified authored interior points, removal inside the deleted range, exact interpolated boundary anchors, downstream one-time shifting, undo/redo, reload persistence, playback regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/mix_automation_ripple/`.

Validation after iteration 122: focused ripple/CLI tests passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 123 — playback follow scrolling

Added a persistent Follow transport control (default on). During playback, when the playhead leaves the visible shared musical viewport, the timeline page-scrolls so the playhead reappears near the left rather than continuously jittering every frame. Browser QA quantitatively verified paging, stable scroll while playback advanced, synchronized arrangement/tempo/piano playhead alignment, Follow-off behavior, immediate re-enable paging, reload persistence, exact manual seek, loop regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/playback_follow/`.

Validation after iteration 123: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 124 — tempo-aware metronome playback

Added a persistent playback-only metronome transport control. Clicks are WebAudio oscillators scheduled directly against the audio clock using denominator-aware beat units, accented downbeats from the project time signature, and exact piecewise tempo-map timing; they are never included in master export. Scheduling uses a lookahead interval with generation/session invalidation, tracks future oscillator/gain nodes so seek/stop/rebuild cancellation disconnects them before they can sound, restarts cleanly across loop and live playback reconstruction, and can be toggled on during playback without a transport restart.

Initial adversarial WebAudio instrumentation caught three real defects: an 11.61ms clock-origin jump after the first lookahead batch, stale seek clicks, and duplicate loop/rebuild click storms. These were fixed by moving metronome arming after graph construction, removing the duplicate play-toggle clock overwrite, recalculating continuous rebuild offsets after async setup, adding session invalidation, and cancellation-aware node tracking. Retest verified constant 120 BPM intervals exactly 0.5s with zero residual, clean seek/rebuild grids, no audible duplicates or click storms, correct 3/4 accents, exact 120→130 BPM spacing, immediate toggle behavior, persistence, byte-identical Metro-on/off WAV exports, Follow regression, and clean console/network. Residual measurement: loop-boundary audio restart still stretches by about 35ms because transport looping itself is reactive rather than sample-accurate lookahead; this is now explicitly registered as a separate P1 gap rather than hidden. Evidence: `artifacts/e2e_screenshots/metronome/`.

Validation after iteration 124: frontend production build passed; independent quantitative browser QA passed after defect fixes; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 125 — sample-accurate lookahead looping

Replaced reactive loop restart with professional lookahead scheduling. While playback approaches a loop boundary, OpenACE now prepares the next iteration through the normal decode/graph path, schedules replacement sources and loop-epoch metronome clicks at the exact future AudioContext boundary clock, and gives outgoing sources exact boundary stop times. Pending graphs remain isolated until boundary commit, so current meters/audio are not replaced early; seek, stop, loop disable/range change, or an edit rebuild discards pending sources and future clicks safely. Deferred loop scheduling does not consume the playback generation, allowing user edits to invalidate obsolete loop graphs. Metronome scheduling was refactored into epoch-aware overlapping sessions so clicks remain correct across arbitrary loop ranges and tempo maps.

Initial quantitative browser QA proved exact core behavior but exposed an intermittent mute/edit race at the boundary. Rebuilds now defer in short steps while a loop commit is pending or imminent, then reanchor after the commit. Retest passed 5/5 boundary rebuild attempts: boundary downbeat preserved, every click interval exactly 500ms, zero phase shift/duplicates/storms, rebuild-source creation after exact commit, and normal mid-loop rebuilds not endlessly deferred. Broader QA verified 0.0ms outgoing-stop/replacement-start deviation at repeated boundaries, exact non-bar and piecewise 120→130 BPM looping, pending seek/disable invalidation, Follow/playhead/loop-band regressions, and clean console/network. Evidence: `artifacts/e2e_screenshots/lookahead_loop/`.

Validation after iteration 125: frontend production build passed; independent quantitative browser QA passed after race fix; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 126 — live base tempo and meter rebuild

Fixed a live-playback correctness gap: playback snapshot invalidation previously watched `tempo_map` but not the base transport BPM or time signature, so projects using the BPM control could fail to rebuild until manual restart. Playback invalidation now includes both. Because changing tempo makes the new project's inverse tick conversion invalid for audio already in flight, the transport now also tracks the project tempo map associated with the current audio epoch; rebuild position is computed with the pre-edit timing project and only then reanchored to the edited project.

Quantitative browser QA verified automatic 120→90 and 90→130 BPM rebuilds with exact 666.667ms/461.538ms metronome spacing, monotonic musical-position continuity without inverse-conversion jumps, automatic 4/4→3/4 accent rebuild with exact beat/accent spacing, zero click/source/rebuild storms, and clean loop/seek/Follow regressions. Evidence: `artifacts/e2e_screenshots/live_tempo_rebuild/`.

Validation after iteration 126: frontend production build passed; independent quantitative browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 127 — cursor-anchored timeline zoom

Implemented shared cursor-anchored horizontal zoom math across arrangement, piano roll, tempo lane, and automation lane. Ctrl/Cmd+wheel now preserves the musical point under the cursor using correct gutter compensation rather than jumping the viewport; automation lane also gained wheel zoom/scroll and shared-timeline control. Browser QA made 24 quantitative measurements across all four surfaces, x positions, and zoom directions: maximum error was only 4.547e-13 ticks. Rapid alternating zoom showed zero drift/NaN/flicker, clamps were exact at 32/360 px-per-beat, scroll never went negative, all modifier scroll regressions passed, and playback/Follow remained correct. Evidence: `artifacts/e2e_screenshots/anchored_zoom/`.

Validation after iteration 127: frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 128 — truthful SoulX F0/melody control contract

Static upstream-contract audit exposed a P0 semantic defect: OpenACE generated a detailed target F0 contour containing vibrato and pitch-cents automation, but launched SoulX-Singer in `score` control mode, where upstream code ignores target F0 and uses only quantized note pitches. It also passed `--auto_shift`, which can transpose the entire target toward the reference singer's median pitch. The adapter and local-GPU acceptance script now use upstream `melody` control, so the generated continuous F0 contour is the real neural conditioning input while note/phoneme timing still comes from target metadata; `--auto_shift` is removed and pitch shift remains explicit zero, preserving absolute written pitch and exact adjacent intervals. SVC likewise no longer auto-transposes source melody toward the reference range. Contract tests capture the generated CLI and verify melody control/no auto-shift for SVS and no auto-shift for SVC.

Validation after iteration 128: focused SoulX CLI-contract and acoustic-invariant tests passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical GPU output quality remains unvalidated because local GPU access has not been approved/connected.

## Iteration 129 — MIDI continuous pitch expression interoperability

MIDI export now writes RPN pitch-bend sensitivity (±6 semitones, matching OpenACE's pitch lane) plus dense 14-bit pitchwheel events derived from vibrato, per-note pitch handles, track pitch automation, and the piecewise tempo map; channels reset to center at note boundaries and plain exports remain clean. MIDI import now decodes RPN sensitivity and pitchwheel events back into `pitch_cents` automation rather than dropping expressive pitch. Focused tests verify continuous non-zero bends, exact boundary reset, roundtrip automation near authored values, and no spurious automation for plain notes; tempo-map MIDI regression tests remain green. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 130 — English batch lyrics validation and toolbar layout repair

Independent browser QA validated English whitespace batch lyric distribution end-to-end: exact six-word/six-note assignment, non-prefix selection targeting, mismatch warning/partial assignment, melisma vowel continuation, undo/redo/reload, continuous Tab regression, exact backend English phonemes, and clean console/network. It exposed a narrow-viewport toolbar defect where the Lyrics button was partially obscured. Edit actions now precede secondary zoom/row controls and the toolbar scrolls horizontally without compressing controls, keeping critical editing actions reachable. Evidence: `artifacts/e2e_screenshots/english_batch_lyrics/`. Frontend build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 131 — comprehensive creative-loop acceptance repairs

Ran the broad adversarial browser creative loop in fixture mode: project creation, piano-roll drawing/dragging/resizing/zoom/lyrics/phonemes, pitch/air/tension curves, reference-voice upload/analysis, vocal render, Vocal2BGM, FIFO render queueing, Alt-drag repaint, exact transpose/rejection behavior, all exposed export formats, playback instrumentation, and MCP/SSE live editing. The broad pass proved the main workflow end-to-end while exposing three concrete defects:

1. At exactly 1280px the transport's Import USTX/Import audio controls overflowed off-screen.
2. Generated accompaniment/SVC tracks with `render_path` but no vocal fingerprint were falsely labeled `STALE RENDER`.
3. Repaint clips retained only original Vocal2BGM `created_by_job_id`, leaving no provenance for the job that produced the current repainted audio.

Fixes now compact transport import controls below 1350px without clipping or overflow (verified exact `scrollWidth=clientWidth=1280` and rightmost edge x=1273), restrict vocal stale detection to vocal tracks while preserving true vocal stale behavior, preserve original clip creation provenance, and record repaint `updated_by_job_id` through render completion and conflict-safe autosave merging. Regression evidence: `artifacts/e2e_screenshots/full_creative_loop/`, `artifacts/e2e_screenshots/transport_stale_fix/`. Focused repaint/conflict tests passed; independent browser retest passed with clean console/network; frontend production build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 132 — persistent SoulX preprocessing cache

Added a production cache for the expensive analysis stages that previously repeated on every render/conversion. SoulX zero-shot reference metadata is now reused across repeated score renders when the reference audio content, lyric language, inference device, upstream source revision, and cache schema are unchanged; SoulX-SVC F0 extraction uses the same content/device/revision-keyed mechanism. Cache keys hash audio bytes rather than trusting paths/mtimes, and artifacts are copied into `external/.cache/soulx` (or `OPENACE_SOULX_CACHE`) through a same-directory temporary file plus atomic replace, avoiding partial cache reads. Cached metadata/F0 artifacts are structurally validated before reuse; corrupt entries are recomputed, and cache-write failures are best-effort/nonfatal so rendering still uses the fresh temporary artifact. This is an orchestration/performance optimization only: target score metadata, model invocation, acoustic conditioning, and output validation semantics are unchanged.

Focused regression coverage proves repeated reference preprocessing hits the persistent cache, language/content changes invalidate it, SVC F0 artifacts are reused/invalidated correctly, corrupt cache entries are recomputed, read-only cache failure falls back to fresh artifacts, and two complete mocked `render_score` invocations run preprocessing once while still running inference twice. Validation: focused SoulX cache/CLI-contract tests passed; frontend production build not required because no frontend files changed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 133 — production-adapter GPU acceptance and context-free memory preflight

Hardened the required local 12GB acceptance path in three ways. First, `scripts/verify_local_gpu.py` no longer proves only upstream's bundled SoulX example: it now constructs a real OpenACE project/track with two Mandarin notes, copies the public reference prompt into the artifact area, and calls production `SoulXSingerEngine.render_score` on CUDA. A physical run therefore validates OpenACE's note/phoneme/F0 metadata construction, strict beat anchoring, reference preprocessing, persistent preprocessing cache integration, melody-control CLI construction, VRAM scheduling, and output placement exactly as workstation renders use them. The same acceptance then feeds that real vocal into production `ACEStepEngine.vocal_to_bgm`, proving OpenACE's ACE-Step `complete`/Vocal2BGM configuration, VRAM scheduling, cross-engine audio compatibility, and output collection instead of a hand-written upstream-only text-to-music config. Second, GPU memory queries now prefer `nvidia-smi`/NVML through `query_nvidia_gpu` instead of initializing CUDA in the parent verifier/scheduler merely to measure free memory; torch remains only a fallback for hosts without `nvidia-smi`. Cache cleanup is also conditional on CUDA already being initialized in the orchestrator, because unconditional `empty_cache()` would itself lazy-initialize the parent even though the heavy models run in subprocesses. This closes a real 12GB-risk defect where the orchestrator itself could keep a CUDA context resident while trying to prove subprocess memory isolation.

Validation: the exact acceptance note metadata was built successfully against the real SoulX phoneset (`time [0,1250]`, validated `zh_ni3/zh_hao3`, type-1 trailing spacer, 63 F0 frames); focused NVML parsing/preference tests, parent-CUDA non-initialization tests, and GPU-acceptance contract tests passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical GPU inference remains pending because this sandbox has no NVIDIA device.


## Iteration 134 — SoulX preprocessing serialized inside VRAM reservations

Closed a cross-process 12GB-safety hole in the production SoulX adapter. Previously `render_score` ran reference-voice preprocessing, and `convert_voice` ran both reference/source F0 extraction passes, before entering the cross-process VRAM reservation. Those preprocessing stages can themselves load CUDA-heavy upstream models, so two cooperating OpenACE processes could still overlap preprocess CUDA memory with another process's SoulX/ACE-Step/Demucs inference despite the existing lock. One reservation now covers the entire CUDA-heavy SoulX stage: reference preprocessing plus score inference for SVS, and both F0 extraction passes plus conversion inference for SVC. Progress text was adjusted so waiting for the VRAM slot is reported before acquisition and no fake “waiting” message appears after work has already begun.

Focused regression coverage records acquire/preprocess/inference/release ordering for both SVS and SVC, proving preprocessing and inference share one reservation with no nested acquisition. Validation: focused SoulX CLI-contract and VRAM-lock tests passed (13 tests); full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical-GPU overlap behavior still requires local-machine telemetry validation, but cooperating-process serialization is now structurally correct.


## Iteration 135 — beat-anchored preonset timing in production SoulX metadata

Closed a real acoustic-chain mismatch: the editor/internal phoneme model already represented first vowels at 0ms with 40–90ms negative consonant preonsets, but the production SoulX score metadata previously ignored those timings and started syllable tokens exactly at symbolic note onsets. The metadata builder now treats symbolic note onset as the first-vowel anchor. It adds a fixed 100ms score pre-roll so consonants can begin before project time zero, shifts normal syllable/word tokens earlier by the validated preonset, consumes preceding silence first or shortens an adjacent sustained tail without overlapping the flattened stream, keeps type-3 melisma continuations exactly on their symbolic onset, preserves note-end alignment, and offsets target F0/automation lookup by the same pre-roll. `SoulXSingerEngine.render_score` trims exactly 100ms from the generated 24kHz wav before downstream expression DSP/diagnostics/playback, so project-time alignment is preserved rather than merely shifting the rendered audio late.

Regression coverage proves project-relative preonset positions (`-45ms` at project zero or `beat - 45ms` after preceding silence), exact melisma continuation boundaries, adjacent-note tail stealing across a tempo-map boundary, pre-roll-aware voiced F0 alignment, and exact trimming of the first 2400 samples from a valid 24kHz mocked engine output. Focused acoustic/tempo/CLI-contract tests passed. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Important honesty boundary: upstream SoulX accepts syllable/word token durations, not exact sub-phoneme boundary times, so this is a metadata-level approximation of the acoustic invariant rather than proof that the neural vocoder places every vowel exactly on the beat; physical rendered-audio onset measurement remains required on the GPU host.


## Iteration 136 — manual phoneme overrides connected to real SoulX tokens

Closed a truthfulness gap in the pronunciation editor: manual `note.phonemes` previously affected validation/timing but production metadata re-derived pronunciation only from lyric text, so a user-visible override could be silently ignored by the render. The adapter now distinguishes symbol overrides from validation-materialized automatic phonemes. English custom symbols are normalized from supported IPA or CMU/ARPAbet forms into validated grouped `en_*` SoulX tokens. Exact upstream `zh_*`/`yue_*` syllable-token overrides are written directly and receive inferred onset-consonant preonset timing where applicable. Granular Mandarin/Cantonese sub-syllable overrides that upstream cannot represent now fail loudly with an explicit syllable-level-token explanation instead of pretending they shaped synthesis. Unknown lyrics can still be rescued by a valid manual override because automatic lyric derivation is only required on the canonical path.

Regression coverage proves a custom English `s/i/ŋ` override renders as `en_S-IY0-NG`, an exact `zh_ni4` override replaces canonical `zh_ni3` while preserving a `-45ms` onset position, and an unrepresentable Mandarin `m/i` override raises loudly. Focused acoustic and SoulX CLI-contract tests passed. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 137 — stage-wise GPU memory telemetry in local acceptance

The required physical-machine verifier now records evidence for the 12GB memory-isolation claim rather than relying only on preflight/post hoc inference. `scripts/verify_local_gpu.py` wraps production SoulX rendering, ACE-Step Vocal2BGM, and Demucs separation in a lightweight `nvidia-smi`/NVML sampler. Each stage report includes sampler identity, sample count, elapsed seconds, minimum free memory, maximum used memory, and the first peak-growth events. Sampling does not import torch or initialize CUDA in the verifier parent, preserving the subprocess memory-isolation property it is measuring.

Static acceptance contracts prove all three heavyweight stages start telemetry and write memory summaries, that NVML querying is used, and that no parent cache-emptying path exists in the verifier. Focused GPU-acceptance contract tests passed. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); physical peak values still require the user's NVIDIA host.


## Iteration 138 — production SoulX-SVC exercised in GPU acceptance

Closed an acceptance-coverage defect: the verifier preflighted `model-svc.pt` but never used it, so a broken SVC CLI/checkpoint contract could still pass. After the production SVS render, the script now converts that real vocal through `SoulXSingerEngine.convert_voice` using the public reference voice, records truthful adapter progress and NVML memory telemetry, validates a nonempty output, includes the converted wav in loudness/true-peak inspection, and prints it as a required listening artifact. This remains stage-wise serialized rather than co-resident with ACE-Step or Demucs.

Focused contract coverage proves the production `convert_voice` call, report step, audio inspection inclusion, telemetry start, and memory summary are present. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); physical SVC quality still requires the NVIDIA host.


## Iteration 139 — production ACE-Step repaint exercised in GPU acceptance

Closed the remaining one-sided ACE-Step acceptance gap: the verifier already exercised production Vocal2BGM/`complete`, but interval regeneration could still be broken while acceptance passed. The script now repaints a real 2–4s interval from the newly generated accompaniment through production `ACEStepEngine.repaint`, records truthful progress and NVML memory telemetry, validates nonempty output, includes it in loudness/true-peak inspection, and prints it as a listening artifact. This keeps synthesis stages sequential for the 12GB budget.

Focused contract coverage proves the production repaint call, `task_type: repaint`, report/audio-inspection inclusion, telemetry start, and memory summary. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); physical repaint quality still requires the NVIDIA host.


## Iteration 140 — rendered vocal onset/transition measurement in GPU acceptance

The physical acceptance path now inspects the actual SoulX output instead of treating file existence as acoustic proof. A reusable diagnostic helper extracts F0 with librosa/pyin, rejects isolated noise by requiring sustained voiced frames, reports the first voiced onset against symbolic project time zero, and estimates the C4→D4 transition around the exact 0.5s second-note boundary using the geometric mean pitch threshold. `report.json` includes measured/expected times, millisecond errors, voiced-region count, and an explicit frame-level precision limitation. Acceptance hard-fails only when sustained voicing or the pitch transition is impossible to measure; it does not fabricate sample-accurate onset precision from noisy pyin frames.

Focused tests cover sustained onset detection, exact/noisy pitch-transition crossing, and static verifier integration. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); real numerical accuracy still requires the NVIDIA host.


## Iteration 141 — diagnostics no longer fabricate zero beat offsets

Closed a serious evidence-integrity defect: every render diagnostic previously called `beat_offsets_ms` without measured rendered onsets, and the helper returned zeros, producing a perfect 0ms stem plot that looked like measured acoustic confirmation but was only symbolic input validation. The helper now returns NaN when rendered onset measurements do not exist. Diagnostic panels draw symbolic vowel-anchor positions and explicitly state “Rendered onset measurement unavailable; zero error is not fabricated”; if real per-note measurements are later supplied, finite measured offsets still render as before. GPU acceptance retains its separate frame-level sustained-onset/pitch-transition measurements.

Regression coverage proves unmeasured offsets are NaN and a supplied 0.52s onset against a 0.5s anchor yields +20ms. Focused acoustic tests passed. Validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 142 — clip-aware repaint timeline/source integration

Closed a core arrangement-integration defect rather than merely restyling repaint. Previously the UI passed arrangement-timeline seconds directly into ACE-Step even when the accompaniment clip started away from zero or referenced a nonzero source offset, and completion replaced the last clip on the first accompaniment track rather than the actual source clip. Repaint jobs now capture the exact arrangement `clip_id` at creation, clamp the drawn region to that clip's visible span, convert the intersection into source-file seconds using clip start plus tempo-aware `offset_ticks`, persist both arrangement and source intervals durably for recovery, and execute ACE-Step with the source-relative interval. Completion searches the whole current project for the captured clip, fails loudly if the user deleted it, and preserves arrangement start/duration/offset/fades/gain/original creation provenance while replacing only media path, label, and `updated_by_job_id`. Vocal2BGM behavior is unchanged. CLI/MCP/API expose optional exact `clip_id`; the browser no longer requires manually re-selecting source audio and shows the resolved target clip.

Focused regressions prove exact mapping for a 120BPM clip at arrangement 1–3s with 0.5s source offset (`1.25–2.25s` → source `0.75–1.75s`), source-interval-only fixture audio mutation, preservation of trim/fade/gain/provenance, explicit multi-clip targeting, non-intersection rejection, and durable recovery fields. Independent visible-Chrome QA used a moved/trimmed target plus same-source and other-source decoys: Alt-drag arrangement `0.75–2.25s` resolved target clip and exact backend source interval `0.5–1.75s`; output was bit-identical outside that interval (`max diff 0.0`) and matched the 220Hz fixture inside it; only the intended clip gained repaint provenance; playback scheduled `offset=0.5`, `duration=2`; disabled miss state, target hint, console, and network were clean. Validation: focused repaint/conflict regressions passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Evidence: `artifacts/e2e_screenshots/repaint_clip_aware/`, especially `03_repaint_target_hint_exact_range.png` and `07_repaint_waveform_interval_analysis.png`. Physical ACE-Step repaint quality still requires the NVIDIA host.

## Iteration 143 — truthful boundary for zero-shot voice mixing

Audited upstream SoulX-Singer internals instead of inventing a singer-mixing feature. Inference selects only `prompt_meta_list[0]`, converts the single prompt waveform into prompt mel/feature conditioning (`pt_mel` / decoder prompt inputs), and exposes no addressable speaker-embedding tensor, weighted multi-prompt interface, or documented interpolation contract. Therefore ACE-style weighted voice mixing cannot currently be implemented truthfully through the upstream zero-shot interface; blending raw reference audio would only create a noisy composite prompt, not embedding-level voice mixing. `PARITY_MATRIX.md` and `KNOWN_ISSUES.md` now state this architectural boundary explicitly, and OpenACE intentionally does not expose a fake mixing control. No production behavior changed.


## Iteration 144 — project-aware Vocal2BGM input, trimming, and alignment

Closed a major workflow/architecture gap: Vocal2BGM no longer depends exclusively on a manually uploaded arbitrary file or blindly drops generated accompaniment at arrangement zero. A selected vocal track with a fresh fingerprint-matched render can drive generation directly; stale or legacy unfingerprinted renders are rejected with actionable HTTP 422 detail rather than silently arranging old audio. If the input source exists as an arrangement clip, OpenACE resolves the exact clip (or requires explicit `clip_id` when duplicate source paths are ambiguous), converts tempo-aware `offset_ticks` into source seconds, materializes a real PCM excerpt containing exactly the visible trimmed segment, passes measured input duration to ACE-Step `complete`, and integrates output at the source clip's current arrangement position so pre-completion clip movement remains coherent. Arbitrary unanchored uploads still work explicitly at zero. Integration already measures actual output waveform length for clip duration. CLI/MCP expose optional track/clip identity; the verifier now passes measured vocal duration rather than a hard-coded 10 seconds.

Focused regressions prove selected-render input, exact 0.5–2.5s excerpt extraction for a 1s/2s/0.5s-offset clip, measured 2s generation duration, accompaniment alignment/follow-through after clip movement, duplicate-source rejection, stale-render rejection, and actionable 422 API errors. Independent visible-Chrome QA verified no-upload selected-render generation, stale disable/re-enable, exact bit-identical excerpt content (`max error 0.0`), correct duration/placement, queued-before-completion clip movement to tick 1920, arbitrary-upload fallback, repaint/playback regressions, clean console/network, and clean layout. Evidence: `artifacts/e2e_screenshots/vocal2bgm_project_aware/`. Validation: focused tests passed; frontend production build passed; independent browser QA passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). At that historical checkpoint real ACE-Step musical quality remained pending physical GPU validation; see the 2026-12-06 T4 section above for the subsequent real-GPU acceptance.


## Iteration 145 — project-aware SVC conversion input, trimming, and alignment

Closed the same arrangement-integration defect class in SVC that had already been fixed for Vocal2BGM. SVC jobs now resolve arrangement clips through `clip_id` or exact unique path matching, materialize the clip's visible trimmed source segment, convert that truthful segment rather than the whole file, and integrate the output at the source clip's completion-time arrangement position instead of always at zero. Duplicate same-path sources without `clip_id` are rejected with actionable validation (HTTP 422 through the API) instead of arbitrary guessing, while arbitrary unanchored uploads retain explicit fallback semantics. CLI and MCP expose `--clip-id`/`clip_id`. The frontend now treats arrangement clip selection as source context: importing an audio file as a clip immediately selects it, clicking clips updates the conversion/Vocal2BGM input context, explicit selection disambiguates duplicate paths, and the SVC button explains when a reference-carrying vocal track must be reselected instead of silently appearing dead.

Validation: fixture regression tests prove exact `0.5–2.5s` excerpt extraction, bit-level equality with the controlled source interval, completion-time output alignment after a mid-running move, duplicate rejection, and actionable API validation. Focused suites passed (`tests/test_fixture_pipeline.py`, `tests/test_conflict_safe_project_save.py`, exit 0); frontend production build passed. Independent visible-Chrome QA verified immediate imported-clip source selection, exact 48,000-sample/2s bit-identical excerpts, fixture conversion output within PCM16 quantization, true mid-running move integration from tick 480 to tick 960, explicit duplicate disambiguation (`1.0–1.5s` at tick 48), unanchored-upload fallback at zero, transcribed correction lane interaction, Vocal2BGM regression, playback scheduling, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/svc_project_clip_qa/SVC_PROJECT_CLIP_QA_REPORT.md`, `artifacts/e2e_screenshots/svc_project_clip_qa/SVC_ACTIONABLE_ERROR_RECHECK_ADDENDUM.md`, and recordings `/home/ubuntu/screencasts/svc-project-clip-qa/svc-project-clip-qa-edited.mp4` plus `/home/ubuntu/screencasts/svc-actionable-error-recheck/svc-actionable-error-recheck-edited.mp4`. Final validation: full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 146 — project-aware stem separation input, trimming, and stem alignment

Closed the final visible instance of the arbitrary-input/zero-alignment defect class in local music-media processing. Demucs/stem-separation jobs now resolve arrangement clips through `clip_id` or exact unique path matching, materialize the visible trimmed source segment before separation, reject duplicate source paths without explicit disambiguation through actionable HTTP 422 validation, and integrate both separated vocal and instrumental stems at the source clip's completion-time arrangement position. Arbitrary unanchored uploads retain explicit zero-aligned fallback behavior. API/CLI/MCP expose `clip_id`, and the frontend passes the same selection-driven clip context introduced for Vocal2BGM/SVC.

Focused regressions prove exact `0.5–2.5s` excerpt extraction, bit-level equality with the controlled input interval, source movement during separation, both stems integrating at moved tick 1440 with two-second durations, duplicate rejection, and actionable API validation. Independent visible-Chrome QA verified exact bit-identical excerpts, both output stem durations/placements, queued-before-completion movement following, explicit duplicate disambiguation (`1.0–1.5s` at tick 48), unanchored-upload fallback at zero, reload persistence, playback positions, no Vocal2BGM/SVC regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/separation_project_clip_qa/SEPARATION_PROJECT_CLIP_QA_REPORT.md` and recording `/home/ubuntu/screencasts/separation-project-clip-qa/separation-project-clip-qa-edited.mp4`. Validation: focused tests passed (`tests/test_fixture_pipeline.py`, `tests/test_conflict_safe_project_save.py`, exit 0); frontend production build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 147 — mixed Mandarin/English lyrics in one vocal track

Implemented truthful mixed-language score support rather than forcing users to split common Mandarin/English songs across tracks. `mixed` mode segments Han and Latin lyric units, derives strict timed phonemes for each unit, emits SoulX metadata containing structurally mixed `zh_*` syllable tokens and grouped `en_*` word tokens, chooses dominant Mandarin/English prompt metadata by lyric-unit count, and infers preonset from upstream token prefix rather than assuming one track-wide phone family. The work also exposed and fixed a real English adapter defect: consonants such as `HH` were incorrectly stress-suffixed (`en_HH0`) even though only vowels carry CMU stress digits in the SoulX phoneset. Automatic Cantonese detection remains intentionally absent because Han orthography is ambiguous; Japanese remains loudly unsupported because the upstream phone inventory lacks Japanese. Batch lyric application is now genuinely atomic: mismatched counts disable click and Ctrl+Enter instead of partial assignment, and Japanese in mixed mode is visibly warned client-side while backend validation remains an independent hard failure.

Validation: focused acoustic/SoulX contract tests passed (39 tests), frontend production build passed, and independent visible-Chrome QA verified exact `你 hello 世界 world` distribution to `你/hello/世/界/world`, coherent mixed phonemes, fixture render completion, playback, pure Mandarin/English regressions, visible Japanese/count-mismatch rejection, blocked Ctrl+Enter bypass, and clean console/network. Evidence: `artifacts/e2e_screenshots/mixed_language_qa/` plus recordings `/home/ubuntu/screencasts/mixed-language-qa/`, `/home/ubuntu/screencasts/mixed-language-recheck/`, and `/home/ubuntu/screencasts/mixed-language-final-recheck/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical GPU mixed-language output quality remains unvalidated.


## Iteration 148 — fresh global creative-loop audit after arrangement/language hardening

Ran a new independent visible-Chrome audit across the current integrated workflow rather than assuming focused regressions were sufficient. The pass covered project creation, transport layout, piano-roll editing, transposition, automation drawing, uploads, fixture vocal rendering, Vocal2BGM, SVC, selection-aware separation, Alt-drag repaint, mixed Mandarin/English lyrics, reload persistence, direct WebAudio scheduling, MCP/SSE live update, and every export format. No new product defect was found. Four red-looking broad-harness results were investigated and explicitly classified as harness artifacts using geometry/backend/WebAudio evidence rather than being hidden. Export spot checks validated nonzero WAV/MP4/MP3/FLAC/OGG/MIDI/LRC/USTX/SVP/VPR/stems ZIP downloads, valid H.264/AAC MP4 structure, seven-stem ZIP contents, and structurally valid MIDI/LRC.

Evidence: `artifacts/e2e_screenshots/global_audit_current/GLOBAL_AUDIT_CURRENT_REPORT.md` and recording `/home/ubuntu/screencasts/global-audit-current/global-audit-current-edited.mp4`. This audit does not close physical-GPU validation, Japanese support, neural-expression conditioning, or commercial-host validation gaps.


## Iteration 149 — explicit mixed Cantonese/English lyrics

Extended mixed-language support without pretending Cantonese can be auto-detected from Han orthography. Explicit `mixed-yue` mode segments Han and Latin units, validates Cantonese Jyutping plus English CMU timed phonemes, emits structurally mixed `yue_*`/`en_*` SoulX tokens, chooses dominant Cantonese/English metadata, and supports exact upstream-token manual overrides. Focused acoustic tests passed. Independent visible-Chrome QA verified four-note creation, exact `我 hello 你 world` assignment, coherent Cantonese/English phonemes (`我 → ŋ ɔː`, `hello → h ə l oʊ`, `你 → n ɛː i`, `world → w ɝ l d`), supporting grouped SoulX tokens, fixture render completion, exact 2.875s output playback, pure Cantonese regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/mixed_yue_language_qa/MIXED_YUE_LANGUAGE_QA_REPORT.md` and recording `/home/ubuntu/screencasts/mixed-yue-language-qa/mixed-yue-language-qa-edited.mp4`. Validation: frontend production build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical GPU quality remains unvalidated.


## Iteration 150 — editable vocal score extraction from SVC conversions

Closed a core hot-song workflow gap: SVC output is no longer only immutable arrangement audio. After conversion, OpenACE analyzes the converted waveform with the existing truthful monophonic pitch transcriber, aligns the same ASR word evidence to extracted notes, shifts those notes to the source clip's completion-time arrangement position, and creates an editable `SVC score` vocal track assigned to the conversion reference voice. Unsupported notes remain blank, extraction failure is explicit in provenance, and static audio/correction-lane behavior remains intact. Han+Latin evidence selects mixed mode so extracted mixed lyrics do not immediately fail validation.

Validation: focused fixture tests passed, including mocked editable extraction proving exact clip-aligned note placement, reference assignment, lyric assignment, and provenance. Independent visible-Chrome QA verified a nonzero source clip at tick 480, exact clip-aware SVC input `0.0–3.0s`, immediate no-reload editable track creation, explicit `editable_note_count=3`/`editable_score_error=null`, first note exactly at tick 480, truthful single-word `You` extraction without fabricated lyrics, correct reference voice, visible low-note piano-roll editing, manual render, transpose-induced stale state, post-edit render, static conversion/correction-lane regression, reload persistence, playback scheduling, and clean final console/network. Evidence: `artifacts/e2e_screenshots/svc_editable_score_qa/SVC_EDITABLE_SCORE_QA_REPORT.md` and recording `/home/ubuntu/screencasts/svc-editable-score-qa/svc-editable-score-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). One pre-reload long-lived-page playback measurement did not advance despite scheduled sources, but post-reload repeated playback passed; this is tracked as a playback anomaly rather than hidden.


## Iteration 151 — playback startup and audio-clock failure hardening

Investigated the rare long-lived-page anomaly in which sources had been scheduled but transport did not advance until reload. The exact browser/device root cause could not be proven after the fact, but the implementation had concrete resilience gaps: playback entered `playing` even if graph scheduling failed, the `starting` guard was not protected by `try/finally`, AudioContext resume was fire-and-forget, and a frozen output clock had no failure path. Hardened all four: startup now waits for a running AudioContext with a bounded timeout, scheduling failure prevents fake playback and shows an actionable error, `starting` always resets, the RAF transport detects a clock frozen for more than 750ms, stops rather than fabricating progress, invalidates/closes poisoned output state, and successful playback clears only playback-specific errors.

Validation: production build passed. Independent visible-Chrome QA verified normal play/pause/replay/stop/seek/loop/live-edit rebuild, then runtime-simulated both a frozen `AudioContext.currentTime` and hung `AudioContext.resume`. Frozen playback stopped at 866ms/894ms with the exact actionable error and no fake transport progress; hung resume errored at 1651ms, never entered playing, and did not stick the starting guard. Restoring normal behavior rebuilt the audio engine and playback advanced in both paths. A focused recheck confirmed the recovered playback automatically cleared the stale audio error without clicking it, while source/bundle inspection confirmed non-audio errors are preserved. Console/network were clean. Evidence: `artifacts/e2e_screenshots/playback_startup_hardening_qa/PLAYBACK_STARTUP_HARDENING_QA_REPORT.md`, `PLAYBACK_ERROR_CLEAR_RECHECK_ADDENDUM.md`, and recordings under `/home/ubuntu/screencasts/playback-startup-hardening-qa/` and `/home/ubuntu/screencasts/playback-error-clear-recheck/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 152 — musical range export

Implemented full/loop-range export for WAV/MP3/FLAC/OGG/stem ZIP through UI/API/CLI/MCP. Ranges are musical tick pairs converted through the piecewise tempo map, sliced after mix automation on the absolute timeline, and padded with truthful trailing silence; invalid/reversed ranges and non-audio formats are rejected loudly. The Export panel can reuse the saved playback-loop range while project-interchange/video exports remain full-length, and invalid loop state automatically resets to Full.

Validation: focused exporter tests passed, production build passed. Independent visible-Chrome QA on a 90 BPM project verified persisted nonzero loop ticks 960–1920, correct href/query scoping, exact 1.333333s WAV/FLAC/stem durations, waveform correlation 0.999999999999954 against the corresponding full-export slice, trailing-silence padding, actionable HTTP 422 validation, MP4/MIDI range rejection, CLI WAV/stems parity, full-export regression, automatic Full reset in no-loop projects, and clean console/network. Evidence: `artifacts/e2e_screenshots/range_export_qa/RANGE_EXPORT_QA_REPORT.md` plus recheck addendum. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Interim audit — post-range global creative-loop recheck

A fresh adversarial visible-Chrome audit after playback hardening and range export found no new reproducible product defects across project creation, piano-roll lyrics/phonemes/automation, reference upload, fixture render, Vocal2BGM, repaint, SVC, playback, loop/metronome, all export formats, range export, arrangement import, separation, media bin, project manager, and MCP/SSE live update. Quantitative evidence included exact transpose roundtrip, 13 automation points per edited lane, loop wraps `1.89→1.27s` and `1.68→1.08s`, 16 metronome oscillator starts, exact 1s range WAV/FLAC/OGG exports, exact separation clip/source metadata, and clean console/network. Two red harness results were investigated as test artifacts rather than product defects. Evidence: `artifacts/e2e_screenshots/global_audit_postrange/GLOBAL_AUDIT_POSTRANGE_REPORT.md`.


## Iteration 153 — contiguous vocal note merging

Implemented truthful contiguous note merging across UI, API, CLI, and MCP. Merging preserves different written pitches as exact cent offsets in the merged per-note pitch curve rather than flattening melody, concatenates lyrics, regenerates coherent continuous phoneme timing for distinct syllables, and coalesces split `-` continuation chains back into one sustained vowel. Cases one note cannot represent truthfully—gaps/overlaps, custom phoneme overrides, differing velocity or pitch-snap behavior, duplicate ids, and independent vibrato-bearing spans—are rejected loudly without mutation. Split continuation chains instead reconstruct continuous vibrato; this exposed and fixed a real phase-continuity bug in split itself, because vibrato phase is note-local oscillator phase rather than activation-relative phase.

Validation: focused core/API tests passed, production build passed. Independent visible-Chrome QA merged three distinct-pitch contiguous notes into one `你好吗` note of exactly 1440 ticks, verified coherent `n i x au m a` phonemes, exact pitch-step preservation (`20c → 270c → 110c`), undo/redo, reload persistence, split→merge restoration of a 1000ms sustained `啊` vowel, exact nonzero-phase vibrato restoration (`ratio=0.25, depth=42c, frequency=6.1Hz, phase=0.35`) after split/merge with undo/redo/reload, actionable no-mutation failures for gaps/velocity/custom phonemes/independent vibrato, CLI smoke, and clean console/network. Evidence: `artifacts/e2e_screenshots/merge_notes_qa/MERGE_NOTES_QA_REPORT.md` and recording `/home/ubuntu/screencasts/merge-notes-qa/merge-notes-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 154 — agent-native persistent reference voices

### Implemented

- Added shared `openace/core/voice_operations.py` cleanup logic so API, CLI, and MCP use the same truthful voice-deletion semantics rather than diverging.
- Added CLI atoms: `list-voices`, `import-voice`, `trim-voice`, `rename-voice`, and `delete-voice [--unassign]`.
- Added MCP tools: `list_voices`, `import_voice`, `trim_voice`, `rename_voice`, and `delete_voice`.
- Added the loopback `/api/internal/voice-library-updated` SSE bridge so external CLI/MCP voice-library changes refresh an open workstation without reload.
- Reworked server-side voice deletion to use the shared project-reference scan/cleanup path. Active assignments still reject by default; explicit unassignment durably clears `voice_id`/`reference_voice_path` before deleting the library voice.

### Verification

Focused unit/integration regression passed for persistent cleanup semantics and direct CLI/MCP atom behavior. Visible-Chrome adversarial QA used the real `.venv/bin/openace-tool` CLI while the reference panel remained open: real 2.5s WAV import appeared without reload in effectively 14ms; assignment preserved exact backend `voice_id`/path through undo/redo; CLI trim created an exact 1.5s source-linked profile and appeared in effectively 10ms; CLI rename appeared in effectively 10ms; deleting while assigned failed actionably without mutation; `--unassign` deletion cleared the option, visible selection, and backend assignment live; reload persistence held; unsupported `.txt` input failed actionably; console/network were clean. Evidence: `artifacts/e2e_screenshots/voice_library_atoms_qa/`.

## Iteration 155 — truthful SVC key/transposition and atomic project persistence

### Implemented

- Added upstream-backed SVC key/transposition modes: preserve source key, automatic reference/source median-F0 matching, or explicit integer manual semitone shift within ±24.
- Plumbed `pitch_shift`/`auto_shift` through the browser, API, durable render jobs, CLI, MCP, SoulX subprocess flags, fixture conversion DSP, conversion provenance, and restart-compatible job payloads.
- Conflicting automatic+manual nonzero requests and out-of-range shifts now fail loudly with actionable validation instead of ambiguous upstream override behavior.
- Fixture conversion now performs real measurable pitch-shift DSP for manual mode and computes automatic shifts from measured source/reference median F0; it remains explicitly fixture-labeled test audio.
- Fixed the browser-discovered torn project-read race by making `Project.save()` write a unique fsynced temporary file and atomically replace the project JSON, so concurrent readers cannot observe partial writes.

### Verification

Unit/adapter regression proves exact upstream `cli.inference_svc` construction: manual `-3` emits `--pitch_shift -3` without `--auto_shift`; automatic mode emits `--pitch_shift 0 --auto_shift`; default preserve remains shift zero without auto. Focused service tests cover durable job fields and validation. Fixture DSP tests measure real spectral pitch movement rather than merely checking parameters.

Visible-Chrome fixture QA verified the controls and negative-value typing, then measured preserve `+0.0008` semitones, manual `-3` as `-2.9936` semitones, automatic reference-key matching as `-21.9819` semitones, CLI `+2` as `+2.0047`, and MCP `+1` as `+0.9966`; conversion clips/provenance/reload/live external updates all passed, and invalid API/CLI combinations rejected actionably. QA initially exposed a concurrent project-read HTTP 500 caused by non-atomic JSON writes. After the atomic-save fix, a stress recheck completed three SVC conversions while 1598/1598 aggressive project polls returned valid HTTP 200 JSON, with zero console/network failures. A final production-bundle recheck also verified the job card visibly reports exact key mode (`key: -3 semitones`) without overflow. Evidence: `artifacts/e2e_screenshots/svc_transpose_qa/`.

## Iteration 156 — final creative-loop acceptance defect closure

Ran the full required adversarial workflow on committed `b415982`: visible project creation, piano-roll draw/drag/resize/zoom, lyrics/phonemes, pitch/Air/Tension curves, reference upload, vocal render, Vocal2BGM, arrangement repaint, preserve/auto/manual SVC modes, playback, all 11 browser export formats, reload persistence, 1272×837 and 1920×1080 layouts, plus a second end-to-end workflow driven through a real MCP stdio client. The audit found exactly two product defects rather than harness noise: immediate note-creation undo was swallowed while the auto-open lyric editor was active, and MCP/CLI export atoms lacked MP4 despite valid browser MP4 export.

Fixed both. Lyric blur commit now no-ops when unchanged so it cannot push a timestamp-only duplicate undo state; empty lyric-editor Ctrl+Z/Ctrl+Shift+Z routes to global undo/redo while nonempty text retains normal input undo; project saves cancel superseded pending autosaves and serialize in-flight writes so stale autosaves cannot resurrect undone edits; orphaned lyric editors close when their note disappears. CLI and MCP now export karaoke MP4 through the same real master+ffmpeg lyric-video pipeline as the browser.

Validation: focused visible-Chrome regression verified first-toolbar-click and first-Ctrl+Z note deletion, five rapid create/undo cycles with no accumulation/resurrection, committed lyric undo/redo, nonempty text-editor undo semantics, clean console/network, actual MCP MP4 export (`135075` bytes, valid `ftyp`, 2.5s), and actual CLI MP4 export (`77794` bytes, valid `ftyp`, 2.5s). Focused unit regression covers CLI/MCP MP4 atom dispatch. Evidence: `artifacts/e2e_screenshots/final_creative_loop/`, `artifacts/e2e_screenshots/final_acceptance_fixes/`, and `artifacts/e2e_screenshots/final_undo_fix_verify/`. Production frontend build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Final clean-revision acceptance — fixture CPU orchestration passed

The complete required creative loop was rerun on clean committed revision `5a6c92c` with implementation frozen. Visible-browser and real-MCP acceptance passed project creation, note draw/drag/resize/zoom, lyrics/phonemes, pitch/Air/Tension curves, reference upload, vocal render, Vocal2BGM, repaint range/replacement, preserve/auto/manual `-3` SVC, playback, reload persistence, exact 1272×837/1920×1080 layouts, all 11 browser exports, and a real MCP end-to-end workflow including all 11 exports. Hard regressions stayed fixed: first toolbar Undo and empty-editor Ctrl+Z immediately reached zero notes, no orphaned lyric editor remained, rapid create/undo cycles did not accumulate or resurrect notes, and MCP/CLI MP4 outputs were valid nonzero `ftyp` videos. Console/network were clean. Evidence: `artifacts/e2e_screenshots/final_acceptance_clean/` and recording `/home/ubuntu/screencasts/final-clean-acceptance/final-clean-acceptance-edited.mp4`. Fixture CPU mode validates orchestration/data flow/UI/export wiring and measurable fixture DSP, but not production SoulX/ACE-Step timbre; physical GPU validation then remained the primary external acceptance gap; the 2026-12-06 T4 section above supersedes that gap.

## Iteration 157 — local GPU acceptance verifier hardening

Audited the one-command physical-GPU verifier and fixed two acceptance-blocking truthfulness gaps before any real GPU run: the SVS fixture phrase was only about one second while repaint unconditionally targeted `2.0–4.0s`, so a valid render could fail for reasons unrelated to ACE-Step; and output checks accepted any nonempty WAV even if digitally silent. The verifier now renders an eight-note multilingual-scale Mandarin phrase, derives the repaint interval from the actual accompaniment duration with explicit too-short failure, and rejects silent/ultra-short outputs using measured peak/duration before loudness reporting. `py_compile` and focused GPU-acceptance contract tests passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Physical NVIDIA execution remains external because this sandbox has no GPU.


## Iteration 158 — karaoke typography and scene deepening

Expanded MP4 karaoke styling beyond basic color/theme controls: lyric font family, top/center/bottom position, bold, outline, shadow, letter spacing, per-lane font step, and clean/animated-texture/studio-grid background effects now persist per project and are consumed by real ASS/ffmpeg rendering. Unusual font text is sanitized for ASS syntax without breaking export; fontconfig substitution remains explicitly host-dependent rather than misrepresented.

Validation: focused exporter regression passed, including real texture/grid ffmpeg exports and exact ASS typography/alignment evidence. Independent visible-Chrome QA verified all 16 controls at 1272×837, exact persistence/reload, unusual comma/unicode font robustness, valid h264+AAC MP4s, exact top/center/bottom ASS alignments `8/5/2` with visibly distinct burned positions, texture/grid/clean frame differences, exact overlapping-lane step/spacing (`72/marginV96` and `63/marginV184`), and clean console/network/backend. Evidence: `artifacts/e2e_screenshots/karaoke_typography_qa/`. Production frontend build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 159 — agent-native track management atoms

Closed an agent-operation breadth gap: CLI and MCP now share validated track update, duplicate, reorder, and delete atoms. Track patches cover name/color/language/mute/solo/volume/pan/MIDI channel/program/OpenUtau host mapping, reject unknown/out-of-range fields, and roll back without partial mutation. Duplicates receive fresh track/note/breath/clip ids and intentionally do not copy render provenance, so copied vocals cannot pretend their inherited audio is fresh. Deletion removes only project track objects, never user media files. External atoms persist and publish SSE updates for live workstation synchronization.

Validation: focused unit/direct CLI+MCP tests passed. Independent visible-Chrome QA kept the workstation open while real CLI/MCP stdio operations executed: exact mixer/name/color/language/MIDI/OpenUtau updates appeared live, invalid volume rejected actionably with no mutation, duplicate/reorder/delete synchronized without reload, duplicate render provenance was truthfully empty while the source retained stale-render state, reverse CLI/MCP coverage passed, reload persistence held, and console/network/backend were clean. Evidence: `artifacts/e2e_screenshots/track_agent_atoms_qa/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 160 — ACE-style freehand user-pitch brush

Implemented a commercial-style continuous user-pitch brush in the piano roll. The `🖌 Pitch` tool draws in absolute piano-pitch space across one or more notes, converts each sample into cents relative to the written note under it, clamps to the truthful ±600-cent range, and rewrites the entire swept project-time automation range rather than merely appending points. Non-monotonic/backtracking strokes therefore remove stale interior automation while preserving outside points exactly; every stroke is one undoable transaction. The existing per-note pitch tool is now explicitly labeled `∿ Anchor`, and the white continuous user-pitch curve is visible in both brush and anchor modes.

The browser QA initially exposed that the explicit CI fixture oscillator consumed only written note pitch even though production target-F0 construction already consumed automation. Closed that test fidelity gap honestly: the fixture renderer now phase-continuously consumes per-note pitch anchors, vibrato, and project-time `pitch_cents` automation as instantaneous F0. It remains clearly artificial CI-only audio, but measurable fixture output now validates the same control chain rather than hiding it.

Validation: production frontend build passed. Independent visible-Chrome QA verified exact across-two-note relative conversion (`+100¢` on pitch 65 and `-200¢` on pitch 68 for absolute pitch 66), sorted/unique backend points, a non-monotonic/backtracking path `250 → 1380 → 580 → 1380`, exact rewritten range `[250,1380]` with 8 outside points preserved and 9 interior points replaced, one-stroke undo/redo, reload persistence, white-curve display, exact readout, unchanged anchor/pencil/select/velocity regressions, 1272 layout, clean console/network/backend, render-fingerprint response `4f2ba87c1a2708f7 → 91c0c0f70a648a2f`, and production target-F0 changes in 51/101 frames. Evidence: `artifacts/e2e_screenshots/pitch_brush_qa/` and recording `/home/ubuntu/screencasts/pitch-brush-qa/pitch-brush-qa-edited.mp4`. Focused fixture regression measures +600 cents moving dominant oscillator frequency by approximately `sqrt(2)`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 161 — ACE-style pitch eraser

Implemented the dedicated `⌦ Pitch` eraser (shortcut `3`). Dragging erases continuous user-pitch automation inside the swept project-time range, preserves outside automation exactly, and inserts zero-cent boundary anchors only when the surviving outside envelope would otherwise interpolate nonzero pitch through the erased span. Backtracking strokes expand one undoable erase transaction without accumulating stale interior points; blank or already-zero spans do not acquire redundant automation.

Validation: production frontend build passed. Independent visible-Chrome QA first exposed a real zero-crossing leak where independent endpoint decisions inserted only one boundary anchor; after the collective-boundary fix, exact recheck seeded `-100¢ @ 0`/`+100¢ @ 400`, erased approximately `200 → 300`, and produced `-100@0, 0@200, 0@300, +100@400` with interior samples exactly zero. Normal backtracking middle erase, already-zero no-pollution, blank erase, undo/redo/reload, brush/anchor/note/velocity regressions, 1272 layout, and console/network all passed. Fixture render hashes measurably changed after brush/erase and erased audio moved back toward baseline. Evidence: `artifacts/e2e_screenshots/pitch_eraser_qa/` plus recordings under `/home/ubuntu/screencasts/pitch-eraser-qa/` and `/home/ubuntu/screencasts/pitch-eraser-fix-qa/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 162 — truthful fixed pitch brush and rendered-F0 inspection

Implemented the remaining official ACE pitch-tool family semantics as far as the upstream architecture truthfully allows. Vocal renders now persist extracted F0 beside the render as compact JSON with unvoiced frames encoded explicitly as null, and a freshness-gated API serves that curve only while the render fingerprint matches the current score. Pitch modes draw this generated/rendered pitch as a dark curve and hide it when edits make the render stale. The `▣ Fixed` brush uses the official shortcut `2` and locks pitch into continuous user automation: it prefers real extracted fresh-rendered F0, falling back to the deterministic note/vibrato/anchor target when no fresh render exists or a frame is unvoiced. This is documented as an upstream-limited approximation because SoulX does not expose ACE's internal pre-render neural AI-pitch curve. The pitch eraser now uses the official shortcut `3` and erases both continuous user automation and per-note pitch anchors inside the swept range.

Validation: production frontend build passed; focused backend regression covers F0 null serialization, fresh endpoint data, stale HTTP 409, and real fixture-render `f0.json` creation. Independent visible-Chrome QA verified fallback target capture (`+72¢` varying anchor/vibrato points), render F0 persistence, 200 fresh endpoint with 226 frames/111 nulls, fixed rendered copying of 24 points with maximum error only 0.495 cents, backtracking range rewrite, truthful 409 after mutation, exact undo/redo/reload, shortcut-3 removal of continuous automation plus per-note anchor while preserving outside points, brush/pencil/select/velocity regressions, and clean console/network. Objective addendum verified 454 dark-curve pixels in fixed/freehand/eraser modes while fresh, dropping to 26 after staleness with visual hidden-state confirmation. A final denser-sampling recheck verified 37 swept vibrato points without runaway growth, maximum copied rendered-F0 error of 4.17 cents across 38 comparisons, zero dark pixels while stale, and restoration of endpoint 200 plus 420 dark pixels after undoing back to the exact pre-stroke input. Evidence: `artifacts/e2e_screenshots/fixed_brush_qa/` plus recordings under `/home/ubuntu/screencasts/fixed-brush-qa/` and `/home/ubuntu/screencasts/fixed-brush-regression-addendum/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 163 — direct ACE-style vibrato tool

Implemented direct mouse vibrato editing in the piano roll. The `∿ Vib` tool uses the official shortcut `4`; dragging right-to-left on a note creates/reshapes vibrato length through `start_ratio` while vertical distance controls depth. Existing vibratos expose canvas handles: top-left square for depth, bottom-left circle for phase, and bottom-right square for frequency. All gestures use the existing engine-consumed vibrato model and one undoable transaction. ACE's separate attack/release envelope-circle semantics, multi-vibrato marquee deletion, modulation tool, and unvoiced-pitch drawing remain documented gaps rather than being faked.

Validation: production frontend build passed. Independent visible-Chrome QA initially exposed that the gesture transaction end was accidentally inserted into the pointer-move path, leaving direct creation non-undoable; after the fix, exact recheck verified creation `{start_ratio:0.25, depth_cents:45, frequency_hz:5.2, phase:0}`, immediate Undo enablement, Ctrl+Z removal, exact redo restoration, depth `45→75¢`, phase `0→1.0`, frequency `5.2→6.2Hz`, exact undo/redo for every handle, unchanged note position/duration/pitch, visible sine updates, reload persistence, and pitch brush/eraser regression. Evidence: `artifacts/e2e_screenshots/vibrato_tool_qa/` plus recordings `/home/ubuntu/screencasts/vibrato-tool-qa/vibrato-tool-qa-edited.mp4` and `/home/ubuntu/screencasts/vibrato-undo-fix-qa/vibrato-undo-fix-qa-edited.mp4`. The canvas E2E regression now covers shortcut-4 activation, direct creation, undo, and exact redo; focused browser test passed. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 164 — pitch-brush right-button erase

Completed the remaining basic official pitch-brush mouse semantics: in `🖌 Pitch` mode, left-drag draws user pitch while right-drag reuses the truthful continuous pitch eraser, including zero-boundary interpolation protection and one-transaction undo/redo. The note context menu is intentionally suppressed in this mode because right button is an editing gesture; normal select-mode context menus remain available.

Validation: production frontend build passed. Independent visible-Chrome QA seeded exact cross-note automation, right-dragged a middle span, and verified exact zero anchors at `350/520`, no interior nonzero points, exact outside-point preservation, center interpolation correction from `100¢` to `0¢`, no pitch-mode context menu, exact one-step undo/redo, continued left-brush drawing afterward, select-mode context-menu regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/pitch_brush_right_erase_qa/` and recording `/home/ubuntu/screencasts/pitch-right-erase-qa/pitch-right-erase-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 165 — vibrato attack/release envelopes

Implemented deterministic vibrato amplitude envelopes end-to-end. `attack_ratio`/`release_ratio` now shape the engine-consumed target pitch and fixture oscillator, are visible in the note-body sine preview, can be edited numerically or through ACE-style middle canvas circles, persist through project JSON, and roundtrip through OpenUtau `in/out` vibrato fields. Because exact envelope continuity across split continuation notes is not yet representable, splitting or merging nonzero-envelope vibrato rejects loudly instead of silently corrupting expression; zero-envelope split behavior remains unchanged.

Validation: backend unit regressions verify exact envelope samples (`0` at vibrato start/end, `0.5` attack/release midpoints, `1` full-amplitude plateau), USTX `in/out` export/import, and loud split rejection. Independent visible-Chrome QA verified exact slider/canvas values, reload persistence, sine fade-in/out, rendered-F0 peak-to-peak low/high/low (`10¢/50¢/20¢`), both Ctrl+E and context-menu split rejection with actionable errors, zero-envelope split regression, classic depth/phase/frequency handles, direct creation, and clean backend/layout. QA exposed a real undo defect in pre-existing numeric vibrato editing: transient slider edits were not remembered before server echo, so Undo became disabled. Fixed by recording/coalescing numeric edits as normal undoable direct edits; exact retest verified five ArrowRight steps to `attack_ratio=0.05`, Undo still enabled after autosave/server echo/canvas refocus, one Ctrl+Z reverting only the coalesced slider edit, exact redo, `attack=0.25/release=0.20` reload persistence, and attack-handle regression. Evidence: `artifacts/e2e_screenshots/vibrato_envelope_qa/` plus recordings `/home/ubuntu/screencasts/vibrato-envelope-qa/vibrato-envelope-qa-edited.mp4` and `/home/ubuntu/screencasts/vibrato-numeric-undo-fix-qa/vibrato-numeric-undo-fix-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 166 — truthful pitch modulation tool

Implemented the official shortcut-5 modulation gesture as far as the upstream architecture truthfully allows. Dragging vertically on a note now stores per-note `pitch_modulation` in an explicit neutral ×1 / clamped ×0–2 range: downward flattens deterministic vibrato, upward amplifies it, with badge/sine-preview feedback and undoable transactional editing. The control deliberately does not scale written melody, merged pitch-step anchors, user pitch anchors, or continuous user-pitch automation, because those are explicit musical/user data rather than generated pitch dynamics. This limitation is documented: upstream SoulX exposes no neural AI-pitch modulation control, so exact ACE internal behavior cannot be claimed. Merge rejects mismatched modulation rather than inventing a combined value.

Validation: unit regressions verify exact ×0/×0.5/×1/×2 vibrato scaling while pitch anchors remain constant, plus loud merge rejection. Independent visible-Chrome QA verified shortcut activation, exact drag values and clamps (`1→0.5`, `0`, `2`, final `0.5`), undo/redo/reload, badge and sine flatten/amplify, unchanged written pitch/geometry/anchors/user automation, production target pitch peaks `150/180/210/270¢` for ×0/×0.5/×1/×2 with zero crossings fixed at `150¢`, fixture rendered-F0 exactly flat at ×0 and 200¢ peak-to-peak at ×2, actionable mismatched-merge rejection, successful same-modulation merge, vibrato envelope/handle regressions, select regressions, and clean backend/layout. Evidence: `artifacts/e2e_screenshots/pitch_modulation_qa/` and recording `/home/ubuntu/screencasts/pitch-modulation-qa/pitch-modulation-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 167 — ACE-style pitch anchor workflow

Implemented the complete mouse workflow for per-note pitch anchors instead of the earlier single-click/single-handle model. Double-clicking a note starts an anchor-curve transaction, subsequent clicks append points on the same note, and right-click or Escape commits one sorted undoable transaction. Blank-space drag marquee-selects anchor handles across notes (Shift additive), selected anchors render larger white/green, dragging any selected anchor group-moves all selected anchors by the same millisecond/cents delta while clamping each point to its own note duration and ±600¢ range, and Delete removes selected anchors without deleting notes. Alt-click individual deletion and single-anchor dragging remain regression-covered. Right-click session completion is explicitly prevented from opening the normal note context menu; ordinary context menus outside active anchor sessions still work.

Validation: production frontend build passed. Independent visible-Chrome QA verified exact sorted right-click creation `[125ms/-17¢, 250ms/-50¢, 375ms/+17¢]`, one-transaction undo/redo, Escape creation `[65ms/+17¢, 250ms/-17¢]`, no accidental lyric editor, marquee and Shift-additive selection, exact group delta `+46ms/-100¢` across notes with relative spacing/cents/unselected anchors/note geometry preserved, exact group undo/redo, selected-anchor deletion without note deletion, single-anchor drag `[421ms/-83¢]`, Alt-click deletion, and freehand/fixed/eraser/select regressions with clean console/network. QA exposed that session-ending right-click also opened the note context menu; after the suppression fix, exact retest verified no menu in the active-session commit path while a normal right-click outside a session still opens the note menu. Evidence: `artifacts/e2e_screenshots/pitch_anchor_workflow_qa/`, `artifacts/e2e_screenshots/pitch_anchor_workflow_retest/`, and recordings `/home/ubuntu/screencasts/pitch-anchor-workflow-qa/pitch-anchor-workflow-qa-edited.mp4` plus `/home/ubuntu/screencasts/pitch-anchor-contextmenu-retest/pitch-anchor-contextmenu-retest-edited.mp4`. Canvas E2E regression now covers double-click/append/right-click creation, drag, and Alt deletion; focused browser test passed. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 168 — multi-vibrato marquee selection and deletion

Implemented the remaining official ACE vibrato-tool selection behavior documented upstream: while the `∿ Vib` tool is active, dragging a selection box from blank space selects every vibrato span intersecting the rectangle, Shift-drag adds to the existing selection, selected vibratos receive a white/green waveform highlight plus dashed span outline, Escape clears the selection, and Delete/Backspace clears only the selected per-note vibrato objects as one undoable transaction without deleting or moving notes. Tool switching clears tool-specific pitch-anchor/vibrato selection so stale invisible selections cannot intercept later Delete gestures.

Validation: production frontend build passed. Independent visible-Chrome QA verified normal multi-span marquee selection, Shift additive selection, Escape clearing, tool-switch clearing, exact deletion of A/B/C while D and all note geometry/count remained unchanged, exact one-step undo/redo of the complete vibrato object set, reload persistence after delete, depth `50→80¢`, attack `0.15→0.35`, release `0.3→0.5` handle regressions, exact direct creation (`start_ratio=0.23214285714285715`, `depth=30¢`) with undo/redo, blank-click no-phantom-edit behavior, and clean console/network. Evidence: `artifacts/e2e_screenshots/vibrato_marquee_qa/` and recording `/home/ubuntu/screencasts/vibrato-marquee-qa/vibrato-marquee-qa-edited.mp4`. A dedicated headless canvas regression now seeds exact vibrato objects, marquee-selects them, verifies note-preserving deletion, and checks exact undo/redo; focused browser test passed. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 169 — explicit voiced and voiceless user pitch

Implemented ACE-documented voicing semantics for user pitch. `EnvelopePoint` now carries optional forward-held `voiced` metadata (`null`/missing means default voiced and truthfully resets earlier explicit voiceless state). The pitch brush writes voiced points normally, voiceless points under Alt/Option, and forced-voiced points under Shift+Alt/Option; voiceless user-pitch segments render dashed. Stroke completion inserts a voiced boundary at `maxTick+1` when needed so a voiceless stroke cannot leak indefinitely. Production SoulX target construction leaves upstream-compatible zero-frequency UV frames only inside explicit voiceless spans, while internal diagnostics keep those frames NaN rather than treating them as 0Hz pitch. The fixture renderer measurably suppresses harmonic output in those spans; pitch erasure clears voiceless state, automation copy/paste preserves voicing, and render fingerprints treat missing/null default voicing identically while remaining sensitive to explicit voiceless metadata.

Validation: focused backend tests passed for forward-held voicing semantics, exact SoulX target zero/positive frame boundaries, diagnostic NaN behavior, and exact fixture silence/re-voicing. Independent visible-Chrome QA verified 13 exact normal `voiced:true` points, 13 exact Alt `voiced:false` points plus terminal boundary `{"ticks":498,"voiced":true}` at `maxTick+1`, dashed visual rendering, Shift+Alt forced `voiced:true`, one-step undo/redo/reload exactness, production diagnostic target NaN in 35/37 frames across `0.16–0.52s`, exact fixture silence (`RMS=0`, `peak=0`) in the central voiceless interior, eraser boundary behavior, automation copy/paste preservation of seven `voiced:false` points, fixed-brush/right-erase/select regressions, and clean network except the expected 409 freshness probe. Evidence: `artifacts/e2e_screenshots/voiceless_pitch_qa/` and recording `/home/ubuntu/screencasts/voiceless-pitch-qa/voiceless-pitch-qa-edited.mp4`. Production frontend build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 170 — automatic voiceless-consonant inference

Extended pitch-brush voicing so an ordinary unmodified stroke inside a timed voiceless-consonant phoneme span automatically writes dashed `voiced:false` pitch, matching ACE's documented default more closely. Shift+Alt still forces voiced pitch in the same span. Blank-area inference remains intentionally absent because OpenACE stores pitch automation as cents relative to a written note and there is no truthful note reference in empty space.

Validation: independent visible-Chrome QA seeded exact `heart` phoneme timing, then verified eight automatic `voiced:false` coda points at ticks `883–1011`, exact terminal voiced boundary at `1012`, dashed rendering, undo/redo/reload exactness, ordinary vowel `voiced:true`, Shift+Alt forced `voiced:true`, eraser regression, and clean console/network. Evidence: `artifacts/e2e_screenshots/auto_voiceless_pitch_qa/` and recording `/home/ubuntu/screencasts/auto-voiceless-pitch-qa/auto-voiceless-pitch-qa-edited.mp4`. Production frontend build passed; full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 171 — local GPU verifier end-to-end contract audit

Statically audited the one-command physical-GPU acceptance path against upstream SoulX/ACE-Step loader contracts and fixed several defects that could otherwise produce false confidence or poor diagnostics. CUDA memory preflight/telemetry now honors `CUDA_VISIBLE_DEVICES` numeric and UUID selectors instead of assuming visible device 0 is always `nvidia-smi` index 0; `VRAMManager.available_gb()` uses the same mapping. The verifier now preflights the full dependency closure actually exercised by OpenACE's production paths: SoulX SVS/SVC weights, RMVPE, ROSVOT/RWBD weights/configs, Chinese ASR model/config/tokens/normalization artifacts, ACE-Step turbo/VAE/text-encoder/LM weight directories, and base DiT config/weights/remote code/silence latent. It rejects zero-byte required files, warns when currently free VRAM is below SoulX's estimated need, validates production timing contracts for SVS/SVC/complete/repaint outputs instead of accepting any nonsilent WAV, validates Demucs stems for duration and non-silence, and writes `artifacts/local_gpu/report.json` with the exception type/message even when a heavyweight stage crashes before successful completion.

Validation: focused VRAM/CUDA-visible and GPU-acceptance contract tests passed (17 tests). A sandbox smoke run with `--skip-download --skip-separation` correctly failed fast with a written CUDA-visibility report because this environment has no GPU. No real neural GPU inference is claimed. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 172 — production ACE-Step instrumental generation workflow

Exposed the previously dead ACE-Step `text2music` adapter as a complete workstation workflow instead of leaving it unreachable engine code. `RenderMode.TEXT2MUSIC` jobs are durable, recoverable, serialized through the same FIFO cancellation/progress infrastructure as other heavy jobs, and never require source audio. The production adapter now passes cancellation/progress into the real upstream subprocess and writes `task_type=text2music` with instrumental lyrics/configuration; the explicit CI fixture has a matching orchestration-only generator. Completion measures the generated WAV, creates/reuses the accompaniment track, and inserts a provenance-tagged `Generated instrumental` clip at the exact requested arrangement tick rather than inventing zero alignment. UI exposes caption plus validated duration and inserts at the current playhead; CLI `text2music` and MCP `text2music` use the same atomic semantics.

Validation: focused fixture service tests passed for exact duration/placement/provenance/recovery/validation; API validation tests passed; direct CLI smoke completed a 1–2s fixture job and inserted exact clips; direct MCP smoke completed and confirmed tool registration. Visible browser fixture QA passed with no product defect: nonzero playhead insertion was exact (1020 ticks), 2s output measured exactly 2.0s at 24kHz with nonzero audio, second job remained FIFO-queued until the first completed, progress was truthful coarse stages, playback/loudness proved inclusion, reload persistence was exact, undo/redo did not corrupt server-created content, Vocal2BGM/repaint/SVC layout remained intact, and console/network were clean. Evidence is committed under `artifacts/e2e_screenshots/text2music_qa/`. Real ACE-Step musical quality remains unvalidated until physical GPU execution.


## Iteration 173 — text2music physical-GPU acceptance coverage

Extended `scripts/verify_local_gpu.py` so a real 12GB acceptance run now exercises production `ACEStepEngine.text_to_music` in addition to Vocal2BGM `complete` and `repaint`. The stage uses the same production adapter as the workstation workflow, records truthful progress and NVML telemetry, requires a nonempty 3s instrumental WAV, includes it in loudness/true-peak inspection, validates duration within 350ms of the requested 3s contract, and prints it as a listening artifact. This is static/fixture verification only; no real neural GPU output is claimed from this sandbox. Focused GPU acceptance contract tests passed (11 tests).

## Iteration 174 — Vocal2BGM accompaniment instrument selection

Exposed a real upstream ACE-Step capability that was previously hidden behind a hard-coded instruction. ACE-Step `complete` supports explicit accompaniment track classes; OpenACE now validates and normalizes all twelve upstream classes (`woodwinds`, `brass`, `fx`, `synth`, `strings`, `percussion`, `keyboard`, `guitar`, `bass`, `drums`, `backing_vocals`, `vocals`), deduplicates case-insensitively, preserves valid order, rejects unknown/empty selections with actionable 422 errors, writes both the exact uppercase base-model instruction and comma-separated `complete_tracks`, persists normalized classes on durable/recoverable jobs, and displays them in render history. UI exposes chip selection with the prior drums/bass/keyboard/guitar defaults; CLI `--tracks` and MCP `music_track_classes` use the same atom. The physical-GPU verifier now exercises explicit `drums,bass,strings` complete instrumentation rather than only the default path.

Validation: focused fixture/service/API/GPU-contract suites passed (including exact class propagation, invalid `kazoo` rejection, empty selection rejection, and recording-engine persistence); frontend production build passed. Independent visible-Chrome fixture QA passed with no product defect: all 12 classes rendered, defaults exact, strings-on/drums-off visual state exact, empty selection disabled the action with actionable title, completed job carried exact `["bass","keyboard","guitar","strings"]`, job display showed those tracks, insertion was exact `start=0`/`duration=1920` ticks (2s at 120 BPM), output was exact 2s/24kHz nonzero audio, real playback produced visible loudness, reload/undo behavior was stable, invalid and empty API requests returned actionable 422s, layout had zero chip overflow, console/network/backend were clean, CLI `--tracks strings,drums` and direct MCP `["synth","percussion"]` atoms passed. Evidence: `artifacts/e2e_screenshots/vocal2bgm_tracks_qa/`. Fixture QA validates orchestration and exact data flow, not neural instrument timbre; real musical quality was pending physical GPU execution at that historical checkpoint (superseded by the 2026-12-06 T4 section).

## Iteration 175 — ACE-Step instrument-layer generation and idempotent music-job recovery

Exposed the upstream base-model `lego` task as a truthful workstation workflow instead of leaving only mixed Vocal2BGM accompaniment. OpenACE now validates ten non-vocal instrument-layer track names, rejects vocal/backing-vocal requests explicitly because this workflow does not yet expose lyric conditioning, writes exact `task_type=lego`/`lego_track`/uppercase instruction/instrumental configuration, reuses the same project-aware exact visible source segment resolution as Vocal2BGM, and runs durable FIFO/cancellable/recoverable jobs. Completion measures real output audio and creates a separate `ACE-Step <Instrument>` accompaniment lane rather than pretending lego returns a full mix or invisibly summing it into the mixed backing lane. UI exposes a non-vocal instrument select and generation button; API `/render/instrument-layer`, CLI `instrument-layer`, and MCP `instrument_layer` use the same atom. The physical-GPU verifier now also exercises production drums-layer generation with NVML/progress/duration/non-silence validation.

Adversarial browser QA initially exposed a real durability defect: if the backend died after arrangement integration but before the job row reached completed, recovery re-integrated the same instrument-layer output and duplicated the lane/clip. Music-job integration is now idempotent: recovery detects the exact `created_by_job_id` clip, reuses its parent lane, and leaves existing timing/trim/user edits untouched rather than appending a duplicate. A focused regression reruns the same job and proves exactly one lane/clip.

Validation: focused production-config/service/API/GPU-contract tests passed; frontend production build passed; direct CLI strings and direct MCP percussion fixture atoms completed exact 2s outputs. Independent visible-Chrome fixture QA passed the primary workflow: 10 non-vocal options rendered, strings generation used exact source `0–2s` and clip start `1020`, FIFO serialization held percussion queued, a separate `ACE-Step Strings` lane/clip integrated exactly, output was nonzero 2s/24kHz audio, solo playback showed loudness, reload/undo/layout/console/network were clean, and kazoo/backing-vocal API validation returned actionable 422s. The recovery recheck after the fix passed: a backend killed at `writing acoustic diagnostic` recovered to completion with exactly one Synth lane/clip and nonzero 8s audio, and normal strings generation regression also created exactly one lane/clip. Evidence: `artifacts/e2e_screenshots/instrument_layer_qa/`. Fixture QA validates orchestration/data flow, not neural timbre; real instrument quality was pending physical GPU execution at that historical checkpoint (superseded by the 2026-12-06 T4 section).



## Iteration 176 — durable generated-job recovery adoption and idempotency

Hardened recovery across all generated-audio job families rather than only ACE-Step music generation. Music, SVC, and stem-separation jobs now first inspect the atomically saved project for clips tagged with their own `created_by_job_id`; when deterministic output files exist and integration is already present, recovery completes by adopting those outputs instead of paying for another neural/CPU-heavy generation. If output files were removed after integration and an engine must regenerate, integration now reuses existing job-created lanes/clips and replaces same-job provenance metadata instead of duplicating tracks or appending duplicate entries. Existing timing, trim, lane placement, and user edits are preserved.

Validation: focused fixture regressions cover adoption without regeneration for music/SVC/separation plus output-deleted regeneration fallback with exactly one lane/clip set and one same-job metadata entry. Independent visible-Chrome true kill/restart separation QA passed with no product defect: the backend was killed after outputs and arrangement integration existed while the job was writing diagnostics; after restart the job completed with `adopting existing recovered separated tracks`, both output SHA-256 hashes were unchanged, exactly one vocal/instrumental lane and one clip per stem existed, exactly one metadata entry remained, reload persisted the correct visible arrangement, playback was non-silent, and console/network/backend logs were clean. Evidence: `artifacts/e2e_screenshots/recovery_hardening_qa/`. Full automated suite result is recorded before commit.


## Iteration 177 — quantitative rendered-vocal acoustic validation

Added normal-workstation acoustic validation instead of limiting objective onset/pitch checks to the physical-GPU verifier. SVS jobs reuse the existing rendered pyin F0 extraction to compute machine-readable `acoustic_metrics.json` and durable job metrics: sustained target-pitch onset error per note, measured/unmeasured counts, median/max absolute onset error, and median/p95 cents deviation from the time-varying symbolic target curve. The measurement is explicitly a 10ms-frame estimate, not sample-exact proof. Same-pitch contiguous notes are marked acoustically ambiguous rather than assigned fabricated zero-error onsets; pitch comparison follows frame-aligned target automation/vibrato rather than interpolating across explicit voiceless gaps. RenderPanel shows a concise acoustics summary beside the job and diagnostic.

Validation: focused service/unit tests passed for exact metric persistence, positive pitch-frame counts, small fixture pitch error, and truthful same-pitch ambiguity. Production frontend build passed. Independent visible-Chrome fixture QA passed with no product defect: a two-note different-pitch render visibly showed `onset 20ms med / 40ms max (2/2); pitch 0¢ med / 10¢ p95`, exact metrics contained 100 measured pitch frames, `acoustic_metrics.json`/`f0.json`/diagnostic existed, the row and Acoustic X-ray persisted after reload, a same-pitch contiguous pair truthfully measured only 1/2 onsets, and layout/console/network/backend were clean. Evidence: `artifacts/e2e_screenshots/acoustic_metrics_qa/`. Full automated suite result is recorded before commit.


## Iteration 178 — SVS recovery adoption without regeneration

Closed the remaining generated-job recovery waste for normal vocal renders. Recovery now adopts deterministic `vocal.wav` only when the latest track render path points to that exact output and the current input fingerprint proves the integrated render is still fresh; unchanged recovery performs zero engine calls, while any musical edit correctly falls back to regeneration. Missing diagnostics/metrics can be reconstructed from existing audio, but the neural engine is not rerun.

Validation: focused fixture regression passed proving unchanged reruns make zero engine calls and edited input regenerates once. Compact independent browser/backend QA passed with no product defect: a simulated durable interrupted SVS job recovered after backend restart with exact `completed; adopted existing recovered vocal render`, and editing pitch `60 → 62` produced a normal new render with acoustic metrics. Evidence: `artifacts/e2e_screenshots/svs_recovery_adoption_qa/`. Full automated suite result is recorded before commit.


## Iteration 179 — ACE-Step neural stem extraction

Exposed upstream ACE-Step base-model `extract` as a real workstation workflow distinct from Demucs dry/wet separation. OpenACE validates all twelve upstream track names including vocals/backing vocals, writes exact `task_type=extract`/`extract_track`/uppercase instruction, deliberately omits a conflicting caption because upstream warns that captions can cause input reconstruction rather than stem extraction, reuses exact project/clip source segments, and integrates output as one aligned `Extracted <Track>` audio lane. UI/API/CLI/MCP expose the same atom; the physical-GPU verifier now exercises production vocal extraction with progress/NVML/duration/non-silence validation.

Validation: focused production-config/service tests passed, including nonzero exact 2s aligned output and invalid-track rejection; GPU acceptance contract tests passed (14). Direct CLI and direct MCP fixture atoms completed vocal extraction. Independent visible-Chrome fixture QA passed with no product defect: all 12 picker options rendered, backing-vocal extraction completed with `stem: backing vocals`, exactly one separate audio lane/clip was aligned at start 0/duration 1920, output was nonzero exact 2s/24kHz audio, playback/reload/undo/layout/console/network/backend were clean, invalid `kazoo` returned actionable 422, and Demucs separation remained visually/functionally distinct. Evidence: `artifacts/e2e_screenshots/extract_stem_qa/`. Fixture QA validates orchestration/data flow, not neural stem quality; real extraction quality was pending physical GPU execution at that historical checkpoint (superseded by the 2026-12-06 T4 section).


## Iteration 180 — ACE-Step full-length cover generation

Exposed upstream ACE-Step `cover` as a distinct full-length audio-to-audio transformation workflow rather than conflating it with SVC voice conversion, repaint, or extraction. OpenACE validates a nonempty target-style caption and 0–1 cover strength, writes exact `task_type=cover`/`audio_cover_strength` production configuration, reuses exact project/clip source segments, and integrates output as one aligned `ACE-Step Cover` audio lane. UI/API/CLI/MCP expose the same atom; the physical-GPU verifier now exercises production cover generation with progress/NVML/duration/non-silence validation.

Validation: focused production-config/service tests passed for exact full-length aligned output, strength persistence, invalid-strength rejection, and blank-caption rejection; GPU acceptance contract tests passed (15). Direct CLI and direct MCP fixture atoms completed at strength 0.4. Independent visible-Chrome fixture QA passed with no product defect: controls were distinct from repaint/extract/SVC, job displayed exact `cover strength: 0.40`, exactly one separate lane/clip existed at start 0/duration 1920, output was nonzero exact 2s/24kHz audio, playback/reload/layout/console/network/backend were clean, and invalid inputs returned actionable 422s. Evidence: `artifacts/e2e_screenshots/cover_qa/`. Fixture QA validates orchestration/data flow, not musical cover quality; real neural quality was pending physical GPU execution at that historical checkpoint (superseded by the 2026-12-06 T4 section).


Post-cover correction: the first full-suite run exposed two static contract tests whose method-slice boundaries were invalidated by insertion order, not a product defect. The slices were corrected to the actual neighboring methods and the full automated suite was rerun to exit 0 before this correction commit.

## Iteration 181 — truthful vibrato envelope split/merge continuity

Closed a core piano-roll correctness gap in vibrato editing. Splitting envelope-bearing vibrato is no longer a blanket failure: exact mathematical transformations now preserve oscillator phase and attack/release shape when the split occurs before vibrato activation or inside the full-strength plateau. Repeated plateau splits also remain mergeable. Splits inside attack/release transitions still reject loudly because the current schema has no nonzero carry-in envelope parameter; OpenACE does not approximate those cases. Empty-lyric notes now receive structural continuation metadata without inventing a `-` lyric, so lyricless vibrato split→merge roundtrips remain reversible. Merging reconstructs start/depth/frequency/phase/attack/release only when the continuation chain is consistent and rejects broken/incompatible spans loudly.

Validation: focused unit regressions verify sample-exact original-vs-split envelopes across boundaries, exact attack/release/phase roundtrips for plateau and pre-activation splits, repeated three-piece merge reconstruction, lyricless structural continuation roundtrip, and no-mutation rejection inside transitions. Independent visible browser/backend QA initially found the lyricless roundtrip defect; after the fix, exact recheck passed lyricless and lyric-bearing restoration, actionable 422 attack-split rejection with note count unchanged, persistence, clean console/network/layout, and no project corruption. Evidence: `artifacts/e2e_screenshots/vibrato_split_merge_qa/` plus recordings under `/home/ubuntu/screencasts/vibrato-split-merge-qa/` and `/home/ubuntu/screencasts/vibrato-lyricless-fix-recheck/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 182 — truthful blank-area absolute pitch drawing

Closed the blank-area pitch-schema gap without borrowing nearby notes. `pitch_cents` points may now carry an explicit absolute MIDI reference for strokes authored outside written notes; legacy note-internal strokes remain relative deviations. Production SoulX target-F0 construction, core target curves, fixture rendering, validation, and frontend display interpolate mixed absolute/relative endpoints in MIDI space relative to the note being rendered. Blank strokes are visible as a faint absolute overlay only outside notes, support explicit Alt voiceless semantics, undo/redo/reload, erasing, and later influence notes moved/created into that region.

Validation: focused backend tests passed for exact absolute/mixed/legacy interpolation and loud invalid-pitch rejection; production frontend build passed. Independent visible-Chrome QA verified exact blank stroke persistence (`absolute_pitch=66.0`, `value=0`, voiced), overlay masking inside written notes, render influence at measured MIDI 66.0/369.994Hz on a written MIDI-60 note, note-internal legacy +500¢ regression, Alt voiceless blank pitch, erase behavior, undo/redo/reload, and clean console/network/layout. QA exposed that whole-project PUT bypassed absolute-pitch validation; fixed server/core validation and confirmed invalid 128 now returns 422. Evidence: `artifacts/e2e_screenshots/task165_abs_pitch_qa/` and recording `/home/ubuntu/screencasts/task165-blank-absolute-pitch-qa/task165-blank-absolute-pitch-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 183 — media-bin display rename aliases

Added physical-file-safe media renaming. Media rows can now receive a durable display alias without renaming/moving the underlying audio file, so existing arrangement clip paths, hashes, and in-use protection remain intact. The alias is shared through the same upload metadata by browser/API, CLI `rename-media`, and MCP `rename_media`; it participates in search, SSE refresh, placement track/clip labels, reload persistence, blank-reset restoration, 120-character validation, and metadata cleanup after safe deletion.

Validation: focused API/CLI/MCP tests passed for alias roundtrip, shared metadata, validation, restoration, and cleanup; production frontend build passed. Independent visible-Chrome QA passed with no product defect: visible rename/search/reload/SSE propagation, unchanged file path/hash/inode, arrangement placement as `Audio — SSE Alias QA`/clip `SSE Alias QA` at exact position/duration, blank restore, actionable overlong validation, tags/folders regression, in-use delete protection, post-use cleanup, CLI alias appearing in browser/API, and clean console/network/layout. Evidence: `artifacts/e2e_screenshots/media_alias_qa/` and recording `/home/ubuntu/screencasts/media-display-alias-qa/media-display-alias-qa-edited.mp4`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 184 — audio-reactive karaoke visualizer scenes

Added real audio-reactive scene graphics to karaoke MP4 export rather than decorative static overlays. Projects can persistently choose off/waveform/frequency-spectrum visualizers plus color, height, opacity, and top/center/bottom position. The ffmpeg filter graph now analyzes the actual master audio through `showwaves`/`showfreqs`, keys the generated black background, composites the visualizer beneath burned ASS lyrics, explicitly maps the original audio, and preserves normal off-export behavior. Stereo channel colors are explicitly assigned so the selected color is truthful rather than silently falling back to per-channel defaults. Style sanitization clamps invalid mode/height/opacity values.

Validation: focused exporter tests passed, including quantitative proof that loud waveform frames contain more than twice the green visualizer pixels of quiet frames, spectrum export success, green stereo spectrum pixels, and invalid-metadata clamping; production frontend build passed. Independent visible-Chrome QA verified all controls, reload persistence, valid h264/AAC MP4s, waveform quiet `0` vs loud `133k+` green pixels, lyric coexistence, spectrum frequency-centroid movement from MIDI60 to MIDI67, invalid clamping to height `240`/opacity `0.9`, off regression, and clean console/network/layout. QA exposed that stereo spectrum output ignored the selected color because only one channel color was specified; after the fix, exact recheck verified green spectrum quiet `0` vs loud `~10k` pixels and centroid movement `x≈515→579`. Evidence: `artifacts/e2e_screenshots/task167_visualizer_qa/` plus recordings `/home/ubuntu/screencasts/task167-visualizer-qa/` and `/home/ubuntu/screencasts/task167-spectrum-color-fix/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 185 — ACE-style audio clip analysis and transforms

Implemented the first truthful slice of ACE Studio's Audio Editor rather than leaving audio clips as trim/gain-only media. Arrangement clips now support persistent local onset BPM analysis, baked exact visible-segment Normalize to −3 dBFS peak, Reverse with correct fade-endpoint swapping and timed-lyric retiming, Rubber Band formant-preserving ±24-semitone pitch shift, constant 50–200% speed time-stretch with duration/fade/word scaling, and analyzed-BPM alignment to the active project tempo. Operations write new persistent media files with processing-history provenance, leave original media untouched, reset source offset correctly for the baked segment, expose analyzed BPM/FX badges in the arrangement, and are available through the context menu, API, CLI `process-clip`, and MCP `process_clip`. This is explicitly baked segment processing, not fake non-destructive warp metadata.

Validation: focused core/API/CLI/MCP tests passed for exact source-offset extraction, −3 dB peak normalization, reverse waveform/word/fade behavior, Rubber Band pitch/duration preservation, exact 1.5× time-stretch duration and 160-tick scaled fades, click-track BPM detection/silence rejection, schema roundtrip, endpoint validation, and shared agent atoms; production frontend build passed. Independent visible-Chrome QA on a rhythmic 100 BPM clip passed with no product defect: menu/layout at exact 1280×800, analyzed BPM `100.446` persisted after reload, normalized peak `0.7079457`, original media SHA unchanged, undo/redo path restoration, exact reverse comparison within `2e-4`, +2st output/history/playback, 125% speed shortening `3840→3072` ticks and BPM update `125.558`, align-to-project factor `0.955733605` lengthening `3072→3214` ticks with BPM `120.0`, actionable pitch-zero/speed-100 errors, and clean console/network/backend. Evidence: `artifacts/e2e_screenshots/audio_clip_editor_qa/` and recording `/home/ubuntu/screencasts/audio-clip-editor-qa/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 186 — clip-context Vocal-to-MIDI conversion

Implemented the ACE Audio Editor Vocal-to-MIDI action on existing arrangement clips. The converter extracts the exact visible source segment (including trim/source offset), analyzes stable monophonic pitch with librosa/pYIN, re-anchors note timing at the clip arrangement start through the project tempo map, creates a new editable vocal track, and performs best-effort local faster-whisper word alignment after shifting word timestamps into project time. Pitch extraction failure is loud; lyric failure leaves blank notes and is stored in conversion provenance instead of inventing placeholders. Conservative ASR confidence gating now rejects overwhelmingly non-speech segments and low-probability word hypotheses across this workflow and normal audio import. UI/API, CLI `clip-vocal-to-midi`, and MCP `clip_vocal_to_midi` share the same core path. The arrangement menu is now fixed-position in browser viewport space so the complete audio editor controls are visible initially instead of being clipped by the 210px arrangement scrollport.

Validation: focused core/API/CLI/MCP tests passed for aligned extraction, blank-lyric honesty, lyric alignment, endpoint persistence, agent atoms, and low-confidence ASR rejection; production frontend build passed. Independent visible-Chrome QA initially found menu clipping and a low-confidence hallucinated `"You"` lyric on pure tonal audio; both were fixed and exactly retested with no remaining product defect. Final evidence: menu `clientHeight=scrollHeight=410` with all audio controls initially visible; exact green notice `Created 4 notes; lyrics unavailable: ASR produced only low-confidence lyric hypotheses; refusing unreliable lyric assignment`; four blank lyrics; note starts `[480,989,1517,2045]` and pitches `[60,64,67,69]`; editable/selectable undo/redo/reload persistence; source SHA unchanged; normalize/reverse regression; clean console/network/backend. Evidence: `artifacts/e2e_screenshots/vocal_clip_midi_qa/` and recordings `/home/ubuntu/screencasts/vocal-clip-midi-qa/` plus `/home/ubuntu/screencasts/vocal-clip-midi-retest/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 187 — manual clip BPM edit and clear

Completed the reference-only BPM editing half of ACE Analyze Tempo. Users can now manually set a finite 30–300 BPM decimal or clear it from the arrangement Audio Editor menu; the value persists as clip metadata, drives the BPM badge, is undoable/redoable, and does not alter playback, media, or warping. CLI `set-clip-bpm` and MCP `set_clip_bpm` share the same validation and persistence atom.

Validation: focused core/CLI/MCP tests passed for valid decimal roundtrip, clear, and rejection of nonfinite/out-of-range values; production frontend build passed. Independent visible-Chrome QA passed with no product defect: BPM row visible initially, `123.456` displayed as `123.5 BPM` and persisted, edit to `98.765`, blank/29.999/300.001/text rejection without overwriting, clear removed badge and stored null, undo restored 98.765/redo cleared, playback smoke kept exact 2304-tick duration and unchanged media path, console/network/layout/backend clean. Evidence: `artifacts/e2e_screenshots/manual_clip_bpm_qa/` and recording `/home/ubuntu/screencasts/manual-clip-bpm-qa/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 188 — automatic long-clip BPM analysis

Imported/generated audio clips of at least one minute now best-effort auto-analyze reference BPM when placed on arrangement, matching ACE behavior; shorter clips remain blank until Analyze Tempo. Failure is non-blocking because this metadata is optional and manual analysis remains available. Browser QA: 60s click auto `117.188`, reload persisted, 12s control null, no defects. Full automated suite passed (exit 0).

## Iteration 189 — dedicated ACE-style audio clip editor panel

Added a dedicated Audio Clip Editor surface rather than squeezing all clip tooling into the arrangement context menu. Double-clicking an audio clip or choosing Open audio editor opens a professional fixed editor showing exact visible-segment waveform peaks, fade shading, clip/track/duration/source-offset/BPM metadata, and working gain, Analyze BPM, Normalize, Reverse, Align project BPM, Vocal-to-MIDI, manual BPM, pitch-shift, and speed controls. The compact arrangement menu now keeps editing actions plus Open audio editor; detailed processing lives in the panel. The panel explicitly states that formant shifting and non-destructive warp markers are not yet implemented rather than exposing fake controls.

Validation: production frontend build passed. Independent visible-Chrome QA verified exact visible waveform for a trimmed 1–4s source segment (offset 960 ticks, duration 2880 ticks), fade shading 8.333%, clip switching without stale targets, all operations including 1.2 align factor, reverse/pitch/speed/normalize mutations and undo restoration, Vocal-to-MIDI integration, playback with panel open, reload persistence, and clean console/network/backend. QA exposed context-menu overflow from the added Open audio editor action; the menu was simplified to move detailed controls exclusively into the dedicated panel, and exact retest showed `clientHeight=scrollHeight=211` with all remaining actions visible and panel controls still functional. Evidence: `artifacts/e2e_screenshots/audio_clip_panel_qa/` and recordings `/home/ubuntu/screencasts/audio-clip-panel-qa/` plus `/home/ubuntu/screencasts/audio-clip-panel-fix-retest/`. The first full-suite run exposed a stale arrangement E2E expectation that clip gain still lived in the compact context menu; the test was updated to the new dedicated editor surface, the focused test passed, and the final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 190 — independent spectral formant shifting

Added truthful independent formant shifting to the dedicated Audio Clip Editor and CLI/MCP/API `formant_shift` operation. The implementation decomposes STFT magnitude into a smoothed broadband spectral envelope and fine harmonic/noise structure, remaps only the envelope along frequency by ±12 semitones, preserves original phase/pitch/duration, writes new media with method provenance, and leaves source audio untouched. It is explicitly a transparent spectral-envelope DSP implementation rather than a claim of ACE's proprietary algorithm.

Validation: focused tests passed for spectral-centroid movement, exact duration, stable pitch, provenance, validation, and CLI/MCP wiring; production build passed. Browser QA measured +4st centroid `1532.06→1902.33Hz` (1.242×) while pitch stayed `220.018→220.020Hz` and duration exactly 4s/3840 ticks; invalid 0/12.5 rejected without mutation, undo/redo/reload/source SHA/pitch-shift regression passed. Evidence: `artifacts/e2e_screenshots/formant_shift_qa/`. Full automated suite passed (exit 0).

## Iteration 191 — Shift-drag whole-clip time-stretch interaction

Implemented the canvas half of ACE-style warp interaction truthfully on top of the existing baked audio engine: holding Shift while dragging an audio clip's right edge previews proportional whole-clip stretching locally, then on release invokes real Rubber Band `time_stretch` with factor `originalDuration/finalDuration` constrained to 50–200%. Ordinary unmodified right-edge drag remains source-constrained trimming. This is not claimed as marker-based non-destructive warp; that remains an explicit gap.

Validation: production frontend build passed. Independent browser QA verified shorter `3840→2880` ticks/factor `1.333333333`/exact 3.0s output, longer `3840→4800`/factor `0.8`/exact 5.0s output, undo/reload/source SHA/panel waveform updates, and ordinary trim regression. QA initially found transient preview autosave and silent processing failure; fixed with a skip-save preview path plus persistent red error toast/panel error, then retested clean. Final retest proved cancellation is completely write-free including unchanged `updated_at`. Evidence: `artifacts/e2e_screenshots/shift_stretch_qa/` and associated recordings. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 192 — clip beat/downbeat visualization foundation

Analyze Tempo now persists real librosa beat positions plus signal-accent-estimated downbeat positions and renders them in the dedicated editor clipped to the exact visible waveform segment. Processing retimes them with reverse/stretch. Browser QA verified placement/trim/move/persistence; a reverse ordering defect was fixed by sorting retimed arrays. Full automated suite passed (exit 0).

## Iteration 193 — fixed-boundary non-destructive warp markers

Implemented the first truthful marker-based warp slice in the dedicated Audio Clip Editor. Endpoint markers pin the fixed visible clip boundaries; interior markers are created by waveform double-click, dragged horizontally, and deleted by double-click. OpenACE validates non-crossing endpoint-pinned markers, renders a real piecewise Rubber Band proxy for playback/export, retimes timed lyrics and analyzed beat/downbeat positions through the same source→target mapping, preserves the original unwarped clip reference in `warp_source`, and restores that reference when warp is disabled while keeping markers available. Reset explicitly rebases markers after trim changes. Other baked transforms are rejected while warp is active rather than silently mixing incompatible processing generations. UI/API/CLI `warp-clip`/MCP `warp_clip` expose the same operation. This is honest non-destructive proxy warping, not a claim of full ACE live warp parity: boundary-changing markers, beat-suggested creation, project-downbeat sync, and alternate warp algorithms remain gaps.

Validation: focused core tests verified exact fixed duration, measured impulse movement, lyric/beat retiming, marker validation, original restoration, and trim-reset recovery; MCP/CLI atom tests passed. Production frontend build passed. Independent visible-Chrome QA initially found a server import 500 and impossible trim-reset recovery, both fixed; full retest then verified browser toggle/add/drag/delete/reset/off/re-enable, exact 4.0s duration, measured impulses `[1.002,2.002,3.002] → [1.495958,3.017167,3.514958]` for expected `[1.5,3.0,3.5]`, proxy playback fetch, original SHA preservation, undo/redo/reload persistence, bake-operation blocking, invalid marker rejection without mutation, trim-reset/rebase recovery with exact 3.0s output, and clean console/network/layout. A final residual off-center click drift defect was fixed with a drag threshold; focused retest verified zero mutation on single click, exactly one mutation on double-click delete, and correct deliberate dragging. Evidence: `artifacts/e2e_screenshots/warp_markers_qa/` and recordings `/home/ubuntu/screencasts/warp-markers-retest/` plus `/home/ubuntu/screencasts/warp-marker-noop-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0) after pinning endpoint target duration exactly.

## Iteration 194 — beat-aware Sync-to-Project warp

Extended warp markers with ACE-style musical synchronization: real Analyze BPM downbeats can now be mapped onto project bar lines through Sync to Project, with endpoint-pinned piecewise interpolation, overwrite confirmation in the UI, and identical API/CLI `--sync-project`/MCP `sync_project` access. Marker creation now inverse-maps the clicked target position through the active warp before snapping to unwarped analyzed beats within 80 ms, avoiding false `source=target` metadata after prior warping. Segment rendering was hardened after quantitative browser QA: each piecewise Rubber Band segment is processed with surrounding audio context and trimmed at the same constant tempo so downbeat transients positioned exactly on warp boundaries are not destroyed by analysis-edge effects.

Validation: focused core and MCP/CLI tests passed for exact marker geometry, fixed duration, missing-downbeat rejection, and boundary-transient survival; production frontend build passed. Independent visible-Chrome QA used real UI Analyze BPM downbeats `[1.216,3.221333,5.226667,7.210667]`, verified overwrite cancel/accept, exact marker targets `[1.5,3.5,5.5,7.5]`, fixed 8.0s duration, inverse-mapped marker creation, undo/redo/reload persistence, and clean layout/network. QA initially measured 95–97% transient loss at middle boundary downbeats; after the padded-rendering fix, peaks recovered from `0.040/0.026` to `0.768/0.751` versus original `0.800`, with timing offsets tracking the original analysis-frame offsets and one playback attempt passing. Evidence: `artifacts/e2e_screenshots/warp_sync_qa/` and recordings `/home/ubuntu/screencasts/warp-sync-qa/` plus `/home/ubuntu/screencasts/warp-sync-boundary-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 195 — dedicated-panel ACE-Step stem extraction

Added the Audio Clip Editor stem-extraction workflow missing from the ACE-style panel: users can choose any of the twelve upstream ACE-Step stem classes and queue extraction directly from the edited arrangement clip. The button passes explicit clip context rather than treating the audio lane as a vocal-render source, so the existing project-aware resolver materializes the exact visible segment and aligns the resulting stem lane to the clip position.

Validation: production frontend build passed. Independent browser QA initially found a real routing defect (`Vocal2BGM track must be a vocal track`) because the UI supplied the audio track id; after passing explicit `clip_id` instead, the same ordinary trimmed clip queued/completed a drums extraction with exact `1.0–4.0s` source provenance, arrangement start `1440` ticks, output exactly `3.0s/72000` samples, one persistent aligned `Extracted Drums` lane, clean console/network/backend, and no warp-control layout overflow. Evidence: `artifacts/e2e_screenshots/clip_stem_extract_qa/` and recordings `/home/ubuntu/screencasts/clip-stem-extract-qa/` plus `/home/ubuntu/screencasts/clip-stem-extract-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 196 — truthful Rubber Band warp modes

Added warp-mode selection to the Audio Clip Editor using real ffmpeg Rubber Band transient handling: crisp, mixed, and smooth. The mode persists on the clip, is exposed through UI/API/CLI `--mode`/MCP `mode`, re-renders active warp proxies exactly once per change, and is recorded in processing provenance. OpenACE presents these as transparent Rubber Band modes, not as a false claim of ACE Studio's proprietary internal warp algorithms.

Validation: focused core tests passed for mode provenance and invalid-mode rejection; production frontend build passed. Independent visible-Chrome QA verified crisp→mixed→smooth each caused exactly one render, distinct output SHAs, exact fixed 8.0s duration, correct transient timing within original analysis offsets, strong smooth middle-transient preservation (`0.761/0.775`), mixed softening (`0.557/0.540`), undo/redo/reload persistence, CLI/MCP invalid-mode rejection, and clean layout/network. Evidence: `artifacts/e2e_screenshots/warp_modes_qa/` and recording `/home/ubuntu/screencasts/warp-modes-qa/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 197 — boundary-changing warp endpoint semantics

Refactored warp markers from fixed-boundary endpoint pinning into a truthful two-domain mapping: source positions consume the complete unwarped input span while target positions live on the rendered output timeline. Dragging the end marker therefore changes the clip's actual output duration and arrangement boundary rather than merely editing metadata. Disabling warp restores the exact original unwarped reference/duration; resetting an active warp returns an identity input-length mapping while remaining a real rendered proxy. Interior marker behavior, analyzed-beat snapping, project sync, mode selection, UI/API/CLI/MCP access, undo, and persistence remain connected.

Validation: focused backend tests passed, including exact 2s→1.2s endpoint shortening (`1920→1152` ticks at 120 BPM), exact rendered sample length, timed-lyric remapping, disable restore, re-enable, and active reset back to the 2s input span. Production frontend build passed. Independent visible-Chrome QA verified real end drags shorter and longer with exact tick/sample durations (`8→6s`, `6→9s`), measured piecewise transient mapping close to marker math, complete 8s input consumption, undo/redo/reload/playback, exact unwarped disable restore, active reset identity, project sync regression, and clean layout/network. QA exposed a narrow half-clipped endpoint hit target; the endpoint hit area was widened and focused retest confirmed reliable multi-pixel grabbing plus further exact shorter/longer drags. Evidence: `artifacts/e2e_screenshots/warp_boundary_qa/` and recordings `/home/ubuntu/screencasts/warp-boundary-qa/`, `/home/ubuntu/screencasts/warp-end-hit-target-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 198 — ACE-style audio editor zoom and pan

Implemented the documented Clip Editor navigation model: horizontal ruler drag pans, vertical ruler drag zooms around the view center, Ctrl/⌘+wheel zooms around the cursor, and middle-dragging the waveform pans with content-follows-pointer direction. Waveform peak slicing, beat/downbeat positions, warp marker positions, double-click insertion time, and marker-drag sensitivity all share the same viewport mapping, so zoomed warp editing remains quantitatively correct rather than merely scaling pixels.

Validation: production frontend build passed. Independent visible-Chrome QA verified cursor-anchored wheel zoom math, center-anchored ruler zoom, standard pan direction, truthful waveform bar slicing (`120→76` bars in one zoomed window), marker/beat alignment within about `0.03%` panel width, zoomed double-click insertion within click quantization, zoom-sensitive interior/end marker drags with exact proxy durations, no audio renders from navigation alone, undo/reload persistence, and clean layout/network. QA exposed passive-wheel `preventDefault` console errors; a non-passive native listener fixed them, and focused retest confirmed completely clean console plus exact suppression of browser zoom/scroll. Evidence: `artifacts/e2e_screenshots/clip_editor_zoom_qa/` and recordings `/home/ubuntu/screencasts/clip-editor-zoom-qa-final/`, `/home/ubuntu/screencasts/clip-editor-passive-wheel-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 199 — full-source audio editor trim flags

Implemented the ACE Clip Editor trim model for unwarped clips. The editor now displays the complete current media waveform in absolute source seconds rather than only the already-trimmed segment, dims audio outside the audible trim range, and places draggable start/end flags on the ruler. Dragging either flag trims inward or re-extends outward using source-time→project-tick conversion; movement is write-free during the drag, persists once on release, and forms one undo transaction. Flags are hidden while a warp proxy is active because truthful independent warp/crop editing remains an explicit gap rather than being faked.

Validation: production frontend build passed. Independent visible-Chrome QA verified dimmed full-source display, exact inward/outward start/end arithmetic, transient-write-free held drags, one-transaction undo/redo, reload/arrangement/playback persistence, subpixel zoomed beat/flag alignment, hidden flags during warp, and a zoomed boundary-warp regression. QA first exposed no-op click drift, then residual absolute-coordinate precision error; both were fixed with movement thresholding and exact delta-based edge dragging. Focused retest measured zero mutation on simple clicks and zero tick error for exact full-view, fractional-quarter-second, start-edge, and zoomed end drags. Evidence: `artifacts/e2e_screenshots/clip_editor_trim_flags_qa/` and recordings `/home/ubuntu/screencasts/clip-editor-trim-flags-qa/`, `/home/ubuntu/screencasts/trim-click-drift-retest/`, `/home/ubuntu/screencasts/trim-precision-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0); one earlier full-run performance measurement was environment-sensitive and the identical focused performance test passed before the clean full rerun.

## Iteration 200 — ACE warp marker creation and context-menu semantics

Corrected warp creation to match ACE's documented interaction contract: double-clicking inserts at the exact clicked position without hidden beat snapping, inverse-mapped only through any existing piecewise warp. Analyzed beats now expose optional clickable suggestions that insert the exact unwarped source beat at its mathematically mapped target position; occupied suggestions disappear and duplicate clicks are no-ops. The waveform right-click menu implements exact-position Insert and Reset all, while interior markers additionally expose Delete; endpoints never offer destructive deletion.

Validation: production frontend build passed. Independent visible-Chrome QA verified exact near-beat/far-beat insertion, mathematically exact inverse mapping in zoomed nonidentity warps, exact beat-suggestion mapping, duplicate no-op, exact context-menu insertion/deletion/reset, endpoint-only marker persistence, undo/reload/audio-render regression, and clean console/network. QA exposed endpoint Delete being offered despite backend protection and excessive persistent suggestion density; both were fixed. Focused retest verified endpoint menus omit Delete, interior Delete still works, occupied suggestions disappear, unoccupied suggestions remain hover-discoverable/clickable, and layout stays clean. Evidence: `artifacts/e2e_screenshots/warp_context_menu_qa/` and recordings `/home/ubuntu/screencasts/warp-context-menu-qa/`, `/home/ubuntu/screencasts/warp-context-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 201 — placement-time beat and downbeat analysis

Imported and generated audio clips now receive best-effort beat/downbeat analysis when placed, matching ACE's expectation that warp beat metadata is available immediately. Automatic BPM remains reference metadata only for clips at least one minute long; shorter clips keep the BPM field blank while retaining analyzed beats/downbeats, and manual Analyze Tempo remains available. The hook covers direct upload, media-library placement, ACE-Step generated lanes, Demucs stems, SVC output clips, and USTX audio parts; analysis failure remains silent by design.

Validation: focused tests passed for short-clip beat retention without BPM plus the existing long-clip threshold. Independent visible-Chrome QA verified a rhythmic 8s upload completed placement in `0.365s` with immediate 16 beats/4 downbeats, blank BPM, visible editor lines, immediate warp beat suggestions after enabling warp, manual Analyze BPM still working, immediate beat metadata on a generated drums stem, reload/layout stability, and clean console/network. Evidence: `artifacts/e2e_screenshots/auto_beat_analysis_qa/` and recording `/home/ubuntu/screencasts/auto-beat-analysis-qa/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 202 — ACE Set-as-clip-start warp crop semantics

Implemented ACE's warp-domain `Set as clip start` behavior in the dedicated Audio Clip Editor. Choosing a right-click output position inverse-maps it through the active piecewise warp to an unwarped source cut, keeps the arrangement start fixed, crops the unwarped reference offset/duration, inserts a true `0→0` start marker, rebases all existing markers by the cut source/target offsets, preserves pre-start markers as signed out-of-range editing metadata, renders only the contiguous active marker chain, and exposes the operation through UI/API/CLI `--set-clip-start`/MCP `set_clip_start`. Hidden outside markers are retained in subsequent frontend edit payloads rather than being silently dropped; Reset and Sync remain explicit destructive replacement operations.

Validation: focused backend tests passed for exact crop offset/duration, active endpoint geometry, output length, out-of-range preservation, disable-to-cropped-original behavior, and MCP persistence; production frontend build passed. Independent visible-Chrome QA verified one-pixel-quantized target `1.491329s` inverse-mapped exactly to cut source `0.994220s`/target `1.491329s`, fixed arrangement start, exact output duration `6248` ticks, proxy length within `4.4µs`, hidden signed marker `-0.994220→-1.491329`, cropped snapshot `offset=954/duration=6726` ticks, absent pre-cut transients, surviving transient timing within `13.8ms` of piecewise prediction, undo/redo/reload exactness, later interior/end edits preserving hidden markers, cropped disable restore, intentional reset clearing, invalid CLI/MCP rejection without mutation, playback, clean layout/console/network, and clean backend scan. Evidence: `artifacts/e2e_screenshots/warp_set_clip_start_qa/` and recording `/home/ubuntu/screencasts/warp-set-clip-start-qa/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 203 — ACE single-marker warp slide

Implemented the documented single-marker slide behavior: when only the endpoint scaffolding exists, dragging the start marker translates the complete unwarped source inside fixed clip boundaries instead of stretching it. The renderer extracts a shifted, zero-padded window from the original media with fractional linear interpolation; positive slides expose leading silence and negative slides expose trailing silence while clip ticks/output duration remain unchanged. The slide amount persists through disable/re-enable, adding the first interior or boundary constraint materializes a signed pin at the slide position (including negative out-of-range positions), reset/sync/set-as-clip-start intentionally clear or bake the translation, and UI/API/CLI `--slide`/MCP `slide` share the same atom. Offscreen negative slide handles remain clipped at the editor edge but draggable using the true underlying value, and marker hit targets are widened without changing visual line thickness.

Validation: focused backend tests passed for exact positive/negative transient translation, fixed duration, pin materialization, and MCP/CLI atoms; production frontend build passed. Independent visible-Chrome QA verified `+1.00289s` and `-0.501445s` slides with exact fixed `7680` ticks/`8.0s` proxy, transient timing within `0.015ms`, unchanged `0.5s` transient spacing, exact exposed-edge silence, undo/redo/reload, multi-marker API/CLI rejection, reset clearing, playback, and clean layout/console/network. QA exposed clipped negative-handle recovery and missing negative-pin preservation; focused retest verified both fixes, including drag recovery from true `-0.5s` to `-0.249277s`, signed pin `-0.249277→-0.249277`, and positive-slide regression within `0.153ms`. Evidence: `artifacts/e2e_screenshots/warp_single_slide_qa/` and recordings `/home/ubuntu/screencasts/warp-single-slide-qa/`, `/home/ubuntu/screencasts/warp-slide-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 204 — warp-aware independent output trimming

Enabled the Audio Clip Editor start/end trim flags during active warp as a truthful independent crop of the rendered output graph. Enabling warp now pins the unwarped reference immediately—even when identity warp avoids a redundant proxy render—so trimming before the first render cannot corrupt the unwarped input domain. Re-rendering markers preserves fixed output crops; crops ending exactly at the prior graph boundary follow truthful end-marker boundary changes, while fixed user-cropped ends remain fixed. Reset uses pre-reset marker state to distinguish warp-owned graph endings from user crop endings, and trimming while warp is off remains an explicit validation error with reset recovery rather than silent metadata corruption.

Validation: focused backend tests passed for pre-first-render trimming, fixed crop preservation, graph-end following, slide/reset regressions, and existing boundary warp behavior; production frontend build passed. Independent visible-Chrome QA verified exact/one-tick inward and outward trim arithmetic, dimming/flags, zero-click no-op, undo/redo/reload, playback, unwarped regression, interior insertion after pre-render trim, fixed-crop endpoint editing, exact graph-end duration delta (`478/478` ticks), intentional trimmed-while-off 422 and reset recovery, slide under crop within `0.143ms`, Set-as-clip-start crop/source/marker consistency, clean disable/re-enable, and clean console/network/layout. Evidence: `artifacts/e2e_screenshots/warp_trim_integration_qa/` and recordings `/home/ubuntu/screencasts/warp-trim-integration-qa/`, `/home/ubuntu/screencasts/warp-trim-fix-retest/`, `/home/ubuntu/screencasts/warp-trim-interaction-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 205 — warp marker grid snapping and selection

Implemented ACE's documented marker editing interactions in the Audio Clip Editor. Marker drags snap to the project's musical grid relative to the true output-graph origin, including nonzero arrangement starts, independent output crops, zoomed/panned views, boundary endpoints, and single-marker slide; holding Ctrl/⌘ while dragging disables snapping. Click selects a marker, Ctrl/⌘-click toggles membership, Shift-click selects the ordered range from the latest anchor, selected markers receive a gold affordance, and Delete/Backspace removes all selected interior markers in one undoable render while endpoints remain protected. Input-focus deletion is explicitly ignored so text editing is not intercepted. A floating-point tie at exact half-grid positions is rounded deterministically upward.

The same iteration fixed a deep crop-origin defect: before the first proxy render, `offset_ticks` can contain both unwarped media trim and independent output crop. The first proxy now rewrites it to the pure output-crop component, preserving crop duration exactly and keeping snap phase/marker geometry anchored to the correct graph origin.

Validation: production frontend build passed; focused backend tests passed for nonzero-unwarped-offset rebasing and prior warp-trim regressions. Independent visible-Chrome QA verified exact upward half-grid snapping, Ctrl bypass, exact endpoint snapping at persisted grid division 8, neighbor constraints, single-marker slide snap/unsnap, zoomed quantitative dragging, input-focus Delete immunity, gold click/Ctrl/Shift selection, multi-delete with endpoint protection, one-undo restore, reload/playback, and clean console/network. QA exposed the post-first-proxy nonzero-offset rebase defect; focused retest verified exact `539→250` offset rebase, zero duration corruption, correct graph-origin modulo, and zero-offset regression. Evidence: `artifacts/e2e_screenshots/warp_marker_snap_selection_qa/` and recordings `/home/ubuntu/screencasts/warp-snap-selection-qa/`, `/home/ubuntu/screencasts/warp-snap-fix-retest/`, `/home/ubuntu/screencasts/warp-crop-offset-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 206 — ACE note slicer and snap-bypass editing

Implemented additional documented ACE note-editing behavior in the piano roll. The dedicated slicer (`X`/toolbar `Slice`) clicks inside a note and splits at the musical grid by default, while Ctrl/⌘ creates exact off-grid split positions through the same truthful vowel/pitch/vibrato backend split operation. Ctrl/⌘ also bypasses snapping during brush creation, note movement, and both edge-resize directions. Keyboard behavior now matches ACE more closely: plain horizontal arrows still move selections by the grid, Shift+↑/↓ remains octave transposition, and Shift+←/→ adjusts the duration of every selected note with positive-duration and overlap constraints.

Validation: production frontend build passed. Independent visible-Chrome QA verified invalid consonant-boundary rejection without mutation, snapped split `850→840`, exact Ctrl off-grid split at tick `900`, one-transaction undo, exact Ctrl brush creation (`2500`/`120`), normal snapped creation (`2800→2760`), exact Ctrl move `+37`, normal snapped move `+120`, exact Ctrl resize `+41`, normal snapped resize `+120`, multi-note Shift+Right duration/overlap behavior, one undo restoring both durations, repeated Shift+Left minimum-duration clamping, plain-arrow/octave regressions, lyric-input shortcut immunity, reload persistence, clean layout/console/network. Evidence: `artifacts/e2e_screenshots/note_slicer_snap_qa/` and recording `/home/ubuntu/screencasts/note-slicer-snap-qa/note-slicer-snap-qa-edited.mp4`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 207 — ACE adaptive grid and snap-off modes

Implemented shared ACE-style Grid & Snap behavior across piano-roll, arrangement, automation, and tempo editing. The grid control now exposes Auto-Narrow/Auto-Medium/Auto-Wide adaptive zoom-dependent spacing, fixed 1–16 cells/beat, and Snap Off; adaptive visuals redraw on all shared musical surfaces, while snapping uses integer ticks throughout so unusual divisions such as 7 cells/beat cannot corrupt project schemas. Snap Off preserves visible grid geometry but disables quantization for integer-tick free placement. Exact proprietary ACE density thresholds are undocumented, so the implementation uses explicit approximate target spacings (about 12/24/48 pixels per cell) and documents that limitation rather than claiming hidden parity.

Validation: production frontend build passed. Independent visible-Chrome QA initially exposed fractional fixed-7 ticks and a backend 500; after rounding all piano-roll division steps to integer ticks, focused retest verified fixed-7 creation/persistence (`1500→1518`, duration `69`), move/resize exact +69 steps, arrangement fixed/snap-off drag/trim/drop exactness, warp marker snapping and Ctrl bypass, existing automation-point drag/paste, tempo create/numeric/paste behavior, reload persistence, adaptive zoom behavior, fixed 5/16 and Snap Off probes, clean layout/console/network. Evidence: `artifacts/e2e_screenshots/adaptive_grid_snap_qa/` and recordings `/home/ubuntu/screencasts/adaptive-grid-snap-qa/`, `/home/ubuntu/screencasts/adaptive-grid-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 208 — ACE note range selection, arrangement grid menu, and MIDI melisma import

Implemented three documented note/arrangement editing details. Piano-roll Shift-click now uses ACE-style ordered first/last range selection with a stable anchor in forward and backward directions instead of simple toggle semantics, while plain clicks and blank marquee gestures re-anchor/reset truthfully. The arrangement canvas context menu now exposes the same shared Grid & Snap control as the piano toolbar (Auto-Narrow/Medium/Wide, Snap off, 1–16 cells/beat), including clip menus without overflow. MIDI import now enforces monophonic vocal ordering by cutting overlapping left notes and marks notes that overlapped a previous note as `-` melismatic continuations; exact commercial chord tie-breaking remains undocumented and is not claimed.

Validation: focused MIDI import tests passed, including regression tests for lyric roundtrip and channel splitting. Independent visible-Chrome QA verified exact forward/backward/re-anchored range selection, stale-anchor reset after marquee, exact +120 group movement, additive marquee regression, arrangement blank/clip menu control sharing, fixed-5 and Snap Off media drops, reload persistence, and clean console/network. QA exposed clip-menu clipping of the new select; after spanning the control across both columns and increasing menu height, focused retest verified fully visible blank/clip menus, functional fixed-7/Snap Off state sharing, reload persistence, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/note_range_grid_menu_qa/` and recordings `/home/ubuntu/screencasts/note-range-grid-menu-qa/`, `/home/ubuntu/screencasts/grid-menu-overflow-fix-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 209 — ACE melismatic note-brush insertion

Implemented the remaining documented note-brush melisma behavior. Starting a brush drag at a different pitch inside a host note's time range now shows a dashed continuation draft, horizontally resizes/clamps it inside the host, and on release calls a new atomic backend operation that splits the host at both strict interior boundaries using the existing truthful vowel/phoneme, pitch-curve, and vibrato-continuation rules. The interior piece receives the drawn pitch and explicit `-` lyric; invalid consonant-tail or outside-host boundaries fail loudly and roll back without mutating the host. The same operation is exposed through API, CLI `insert-melisma`, and MCP `insert_melisma`.

Validation: focused core tests verified exact three-piece monophonic output, vowel continuation durations, and rollback; CLI atom test passed; production frontend build passed. Independent visible-Chrome QA verified exact snapped pieces (`960+480 啊`, `1440+360 -`, `1800+600 -`), exact phoneme vowel timings (`500/375/625ms` across pieces), dashed draft clamping, exact Ctrl off-grid boundaries (`1500`/`1740`), invalid consonant-tail error without mutation, one-undo host restoration, ordinary blank brush and existing-note move regressions, reload persistence, range-selection regression, and clean console/network apart from the intentional 422 probe. Evidence: `artifacts/e2e_screenshots/melisma_brush_qa/` and recording `/home/ubuntu/screencasts/melisma-brush-qa/melisma-brush-qa-edited.mp4`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 210 — ACE multi-syllable note lyric distribution

Implemented documented edit-on-note lyric distribution in the piano roll. Double-clicking a note and entering multiple syllables now tokenizes them with the same language-aware Mandarin/English rules used by batch lyrics and assigns them in order from the edited note through following notes, replacing existing `-` continuations, clearing stale phoneme overrides, and keeping the whole replacement in one undoable transaction. Single-token editing, empty lyric correction, Tab/Shift+Tab navigation, and extra-syllable dropping beyond available following notes remain explicit and non-corrupting. A dedicated line-by-line lyrics panel with Skip Tenuto/Fill-the-Rest commands is still absent and is not falsely claimed.

Validation: production frontend build passed. Independent visible-Chrome QA verified Chinese `你好啊` distribution, replacement of existing `-`, truthful regenerated phonemes (`n+i`, `x+au`, `a`), one-undo atomic restoration, bounded extra-syllable dropping, single-lyric regression, English and mixed zh/en distribution, Tab/Shift+Tab editor navigation, input-focus shortcut immunity, reload persistence, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/note_lyric_distribution_qa/` and recording `/home/ubuntu/screencasts/lyric-distribution-qa/lyric-distribution-qa-edited.mp4`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 211 — ACE lyrics panel semantics

Implemented the documented ACE lyrics-panel workflow. Ctrl/⌘+E, the toolbar, or the note context menu opens a viewport-safe panel prefilled with selected-note lyrics (or the whole track when nothing is selected, an intentional OpenACE superset). `_` represents explicit empty lyrics; applying distributes syllables without the former exact-count deadlock. Skip Tenuto excludes existing `-` notes from fill slots so they remain untouched, while unchecked filling can replace them. Fill the Rest Lyrics continues excess syllables onto subsequent unselected notes; otherwise discarded syllables are visibly counted. Uncovered trailing slots remain unchanged rather than being silently erased. Because Ctrl/⌘+E now belongs to lyrics as in ACE, playhead splitting moved to Ctrl/⌘+Shift+E while toolbar/context split controls remain. Edit-on-note `_` input also clears lyrics truthfully.

Validation: production frontend build passed. Independent visible-Chrome QA verified Ctrl/Ctrl+Shift shortcut separation, toolbar/right-click entries, exact prefill, normal/fewer/excess distribution, selected scope, fill-rest continuation/exhaustion, skip-tenuto and combined modes, `_` clearing, atomic undo, mixed zh/en regression, Japanese warning/disable, input-focus shortcut immunity, reload persistence, and clean console/network. QA exposed warning-expanded panel clipping; after viewport-relative fixed positioning and max-height scrolling, focused retest verified normal/warning/expanded geometry fully inside the viewport with visible Apply controls. A final smoke verified note-level `_` clearing and multi-syllable `_` distribution. Evidence: `artifacts/e2e_screenshots/lyrics_panel_qa/` and recordings `/home/ubuntu/screencasts/lyrics-panel-qa/`, `/home/ubuntu/screencasts/lyrics-panel-layout-fix-retest2/`, `/home/ubuntu/screencasts/lyrics-underscore-smoke/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 212 — ACE line-by-line lyric filling

Updated the side-panel line lyric editor beyond exact-count batch correction. Language-aware line input now fills syllabic notes first in time order, uses existing `-` melismatic notes only for excess syllables, visibly reports any syllables discarded after all such targets are consumed, treats `_` as an explicit empty lyric, and leaves trailing targets unchanged when fewer syllables are entered. Exact proprietary interleaved-overflow ordering is undocumented, so OpenACE truthfully documents the implemented syllabic-first then melismatic-note order rather than claiming hidden ACE internals.

Validation: production frontend build passed. Independent visible-Chrome QA verified exact mixed melisma fill order (`甲/戊/乙/丙/-/丁` across interleaved targets), stale phoneme regeneration, atomic undo, `_` blank plus fewer-token trailing preservation, exact excess-discard warning, dash-token regression, English distribution, per-row correction regression, reload persistence, clean layout/console/network. Evidence: `artifacts/e2e_screenshots/line_lyrics_qa/` and recording `/home/ubuntu/screencasts/line-lyrics-qa/line-lyrics-qa-edited.mp4`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 213 — lyric language mismatch indicators

Implemented ACE-style visible language-mismatch warnings on piano-roll notes. English tracks warn for Han/Japanese script, Mandarin tracks warn for Latin/Japanese script, Cantonese and mixed modes warn for Japanese script while valid Han/Latin mixed lyrics remain unmarked; empty lyrics and `-` continuations do not warn. The warning is visual only and never substitutes a default syllable. Per-note language switching remains absent because OpenACE currently models language at track/mixed-token level.

Validation: production frontend build passed. Visible-browser QA verified exact Mandarin/English/mixed matrices, edit-time removal/persistence of indicators, reload survival, valid minimum-zoom/row-height readability, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/lyric_language_warning_qa/` plus recordings `/home/ubuntu/screencasts/lyric-language-warning-qa/` and `/home/ubuntu/screencasts/lyric-warning-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 214 — tempo-following warp markers

Implemented musical-time warp target persistence and re-render semantics. `WarpMarker` now stores durable `target_ticks` alongside runtime `target_seconds`; warp snapshots freeze the unwarped source crop in real seconds (`source_offset_seconds`/`visible_seconds`) so source audio cannot change length when project tempo changes. Whole-project workstation saves detect BPM/tempo-map changes and re-render every active warp proxy through the same piecewise Rubber Band path; CLI `set-tempo` and MCP `set_tempo_map` use the same operation. Single-marker slides carry their own durable musical tick and retarget with the same tempo transition. Hidden markers preserved while warp is off are reinterpreted from durable ticks when warp is re-enabled. Frontend marker display uses musical target ticks when present. Legacy markers/slides without tick metadata are interpreted through the pre-edit tempo at the transition where possible, while older already-changed projects are honestly not retroactively recoverable. Set-as-clip-start now rebases frozen source timing consistently.

Validation: production frontend build passed. Focused audio tests passed, including quantitative cases where 120→60 BPM preserved `target_ticks=3840`, changed output `4s→8s`, kept duration near `3840` ticks, doubled proxy sample length, retargeted piecewise tempo-map endpoints, converted a one-second single-marker slide at 960 ticks into two seconds at 60 BPM, and made hidden disabled markers re-render at doubled target seconds when re-enabled; a server whole-project PUT integration test verified the same hook. Independent browser retest—after correcting its initial pre-autosave read—verified exact UI-driven 120→60→120 behavior (`3→6→3s` interior, `8.75→17.5→8.75s` end), stable ticks/duration/source snapshot, proxy scaling, undo/reload, playback smoke, warp disable, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/tempo_warp_qa/` and recordings `/home/ubuntu/screencasts/tempo-warp-qa/`, `/home/ubuntu/screencasts/tempo-warp-retest/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 215 — per-note lyric language overrides

Implemented ACE-style optional `Note.language` inheritance/overrides. Piano-roll selection can assign Mandarin, English, Cantonese, or Track-language inheritance; overrides clear automatic phonemes for truthful regeneration, affect mismatch warnings and render fingerprints, persist/reload, and multi-select assignment/clearing is one atomic undo step. Server validation, editing operations, CLI/MCP note validation, and SoulX score construction now route each note through its effective language; cross-language merges are rejected rather than misrepresenting pronunciation. SoulX upstream still exposes only one global score-language metadata label, so OpenACE uses explicit per-note phoneme tokens plus dominant-language metadata and documents that limitation. Validation: production build passed; a SoulX contract test proved a zh-track English override emits `en_HH-AH0-L-OW1` beside `zh_ni3`; corrected deterministic browser QA verified exact backend languages, reload persistence, red mismatch only on inherited Mandarin, atomic multi-select undo, stale-render fingerprint behavior, and zero final console/network errors. Evidence: `artifacts/e2e_screenshots/note_language_qa/`, recording `/home/ubuntu/screencasts/note-language-corrected-rerun/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 216 — warp movement across nonlinear tempo maps

Generalized tempo-following warp retargeting beyond explicit BPM edits. Whole-project saves now compare every active warp clip against its prior state and re-render when durable marker/slide ticks represent different seconds because the clip's output-graph origin moved across a nonlinear tempo map; constant-tempo movement produces identical seconds and is verified not to re-render. Browser QA exposed a real undo defect: backend-retargeted proxy echoes were misclassified as foreign edits and cleared undo after autosave. Fixed by recognizing save-response ancestry and normalizing deterministic active-warp render products (proxy path, derived target seconds, remapped analysis/history) out of undo semantic signatures while retaining editable source/tick/crop/mode semantics.

Validation: direct tests proved tick-0→960 movement across a 120→60 step map preserved `target_ticks=1920`, changed end output `3s→4s`, replaced the proxy, and doubled sample length, while constant-tempo movement produced no output; a whole-project PUT integration test verified the server hook. Corrected browser QA verified exact drag to tick 960, 3↔4s proxy/media reversal, stable duration/source snapshot, reload, playback, and critically post-autosave Undo tick 960→0 plus Redo 0→960 with correct proxy lengths and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_move_tempo_qa/`, recordings `/home/ubuntu/screencasts/warp-move-tempo-qa/`, `/home/ubuntu/screencasts/warp-move-undo-fix-qa/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 217 — live unrendered warp graph preview

Implemented client-side visual prediction while a warp marker is being dragged. During the drag OpenACE hides the already-rendered static proxy peaks and repositions peak bars, beat/downbeat lines, and beat suggestions through the exact piecewise inverse-current/forward-preview source→target mapping; releasing the marker still performs the real backend Rubber Band render. Single-marker slide previews translate the visual graph and beat suggestions without pretending that time stretching occurred. The preview is therefore a truthful editing graph, not substitute audio. Browser QA exposed two real adjacent defects: whole-project warp retargeting could overwrite deliberate marker edits during undo because it ran even when timing geometry was unchanged, and slide beat suggestions omitted the slide offset. Retargeting is now gated to actual tempo-map/warp-graph-origin changes and honors incoming durable marker ticks; suggestions now include live/committed slide. A focused regression test proves marker edits survive unchanged-geometry saves without re-render.

Validation: production frontend build and focused audio/server tests passed. Independent visible-Chrome retest verified exactly 180 live peaks in held drags, monotonic directional movement (`45.31/50.00/54.69` mean positions for left/neutral/right), static-peak restoration after release, backend render at `2.375s/2280` ticks, coherent post-render undo/redo for interior and end-extension edits, positive `0.375s` slide suggestion/beat alignment after reload, Ctrl-negative live slide alignment, playback smoke, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/live_warp_graph_qa/`, `artifacts/e2e_screenshots/live_warp_graph_retest/`, recordings `/home/ubuntu/screencasts/live-warp-graph-qa/`, `/home/ubuntu/screencasts/live-warp-graph-retest/`. Remaining transparent limitation: end-marker extension can leave the old viewport during the drag because editor zoom is still relative to the pre-extension waveform duration; the extended graph appears correctly after release. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 218 — extracted-stem timing inheritance

Implemented ACE-style stem timing inheritance for ACE-Step extraction: generated stems copy the source clip's reference BPM and rebase source beat/downbeat evidence into the exact extracted source segment, while explicitly remaining unwarped and never inheriting warp markers, warp snapshots, or slide state. This preserves useful beat-grid context for the aligned stem without falsely claiming that warp edit state is transferable.

Validation: focused integration tests passed for exact BPM inheritance, `1–3s` source-window rebasing, empty warp state, and ordinary extraction regression. Independent visible-Chrome QA verified a trimmed `1.0–3.0s` source at 120 BPM producing exact stem beats `[0,0.5,1,1.5,2]`, downbeat `[1.0]`, matching editor beat/downbeat lines, no warp markers, exact aligned 2s output, reload persistence, playback smoke, no duplication, and a true no-metadata regression; console/network were clean. Evidence: `artifacts/e2e_screenshots/stem_timing_inheritance_qa/` and recording `/home/ubuntu/screencasts/stem-timing-inheritance-qa/`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 219 — cropped/zoomed warp editor coordinate correction

Corrected warp editor hit geometry so double-click insertion, right-click target calculation, and marker drags use the editor's true full waveform duration/visible viewport rather than the shorter audible clip crop. This is a real interaction fix for cropped or boundary-extended warp sessions; uncropped behavior is unchanged.

Validation: production build passed. Independent browser QA verified cropped zoom/pan interior drag tracking, double-click insertion exactly at x50/target `1.999988805s`, context insertion at x25/target `1.508559025s`, end-marker proxy duration `3.598083s` vs target `3.598079319s`, uncropped regression insertion/dragging, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_coordinate_fix_qa/`, recording `/home/ubuntu/screencasts/warp-coordinate-fix-qa/`.

## Iteration 220 — truthful smart media collections

Implemented derived Media bin collections with live truthful counts: all media, valid audio, invalid files, in use, unused, long-form ≥60s, short clips <60s, tagged, and untagged. In-use state derives from current project clip paths; collections are views over the same files and never copy media or invent AI metadata. Search and folder filters compose with the active collection.

Validation: production frontend build passed. Independent browser QA verified exact API/project-derived counts (`326/324/2/0/326/3/321/1/325`), filtering, tag/folder live count updates, placement-driven in-use updates without reload, reload persistence, composed filters, wrapped layout, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/media_smart_collections_qa/`, recording `/home/ubuntu/screencasts/media-smart-collections-qa/`.

## Iteration 221 — end-marker warp viewport follow

Extended the live warp editor viewport while a non-slide end-marker drag lengthens the output graph. The previewed marker-chain end now participates in editor total duration, so the handle remains visible at the right edge and the graph expands/compresses truthfully instead of vanishing beyond the pre-extension waveform duration; release still performs the real Rubber Band render.

Validation: production build passed. Independent browser QA verified ruler expansion `4.29→4.58→4.87s` during a held drag, end handle visible throughout, live peaks/beats visible, backend target `4.865379710s` vs proxy `4.865375s`, undo/redo/reload, interior-drag regression, negative single-slide regression, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_end_viewport_qa/`, recording `/home/ubuntu/screencasts/warp-end-viewport-qa/`. Negative offscreen slide positions remain clamped at the editor start because negative output time is outside the current graph viewport.

## Iteration 222 — Ctrl/⌘+I warp marker insertion

Implemented ACE's documented Audio Editor shortcut: Ctrl/⌘+I inserts a warp marker at the current arrangement marker-line/playhead when that position lies inside the visible warped clip crop. The implementation inverse-maps output time through the active warp, honors output-crop graph origin and tempo-map conversion, ignores text-input focus, and is a no-op outside the visible crop rather than creating hidden misleading markers. Browser QA caught a stale React closure when the playhead moved after editor opening; the dependency fix was applied and retested.

Validation: production build passed. Independent browser retest verified post-open movement insertion at current `2.5s`, repeated `3.5s` insertion, cropped crop-origin inverse mapping (`target 2.0s → source 1.777777778s`), true outside no-op, input guard, Delete regression, undo/redo/reload, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_ctrl_i_qa/`, `artifacts/e2e_screenshots/warp_ctrl_i_retest/`, recordings `/home/ubuntu/screencasts/warp-ctrl-i-qa/`, `/home/ubuntu/screencasts/warp-ctrl-i-retest/`.

## Iteration 223 — Reverse with active warp

Implemented ACE-style reverse semantics for non-destructively warped audio clips. Reverse no longer demands disabling warp: the exact current unwarped input window (including any single-marker slide window) is baked into a reversed reference file, source and output marker coordinates are mirrored, independent output-crop range is mirrored, fade endpoints swap, timed lyrics/beats/downbeats are rebased through the reversed reference, arrangement start/duration/BPM remain fixed, and the resulting clip remains an editable warp object rather than a frozen print. Other bake operations still correctly reject active warp.

Validation: focused `tests/test_audio_clip_editing.py` passed (36 tests), including a new quantitative reverse-with-warp regression covering exact reversed reference samples, marker mirroring `1.0→1.4` becoming source `1.0`/target `1.1` in a `2.5s` graph, output crop `.25–2.0s` mirroring to `.5–2.25s`, fixed arrangement geometry, swapped fades, transient order reversal, post-reverse marker editing, and history provenance. Independent visible-Chrome QA verified exact state mirroring (`start=506`, `duration=2516` fixed; markers `0/0.995192/3.0` → `0/2.004808/3.0` with output targets `0/2.0/3.5`; crop offset `338` ticks; fades `120/240→240/120`; BPM `120`), exact reversed reference correlation `1.0`, exact `3.5s` proxy duration, clear visual waveform reversal, coherent undo/redo with exact proxy sample equality, post-reverse marker drag `1.5→1.75s`, reload persistence, playback smoke, non-warp reverse regression, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_reverse_qa/` and recording `/home/ubuntu/screencasts/warp-reverse-qa/warp-reverse-qa-edited.mp4`. One cold-cache reverse request took ~54s once while a warm equivalent took `0.718s`; no feature defect was proven. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 224 — ACE outside-marker warp translation

Implemented the documented ACE warp rule that audio outside the first/last user markers moves with them without stretching. OpenACE still persists an end scaffold for crop/boundary editing, but while that scaffold equals the natural tail translation it is now treated as implicit: interior-marker edits move it by the same target-time delta, the output clip boundary follows, and the tail keeps its original rate. Dragging the end away from the natural position converts it into an explicit pin until reset/sync or an exact return to natural. Sync to Project now leaves a natural-speed tail after the final downbeat instead of pinning the old visible end, and tempo retargeting preserves the implicit/explicit distinction musically. Frontend live preview, end-handle semantics, and cropped/zoomed drag constraints follow the same model.

Validation: production frontend build passed; focused audio editing suite passed (37 tests). New/updated regressions cover interior drag `1.0→1.5` moving end `3.0→3.5`, explicit end pinning at `3.2`, Sync-to-Project end `3.9` from last downbeat target `3.0` plus a `0.9s` natural tail, and tempo-retargeted output `6s` with the two-second tail unstretched. Independent visible-Chrome QA verified exact interior/end delta `+0.254808s` (`1.25/3.254808`), live held preview peaks and semantic end movement, measured tail transients within about `2.3ms` of translation expectation versus a clearly different stretched position, explicit pin `4.0s` versus natural `3.754808s`, Sync end `3.6s`, cropped/zoomed exact `+0.25s`/240-tick behavior, tempo implicit/explicit distinction, undo/redo, reload persistence, playback smoke, endpoint-only single-marker slide regression, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/warp_tail_translation_qa/` and recording `/home/ubuntu/screencasts/warp-tail-translation-qa/warp-tail-translation-qa-edited.mp4`. Transparent UX caveat: the implicit end handle remains at the expanding viewport edge during live drag, so it does not visually translate across the screen even though its semantic target and ruler endpoint move correctly. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 225 — user-defined smart media rules

Implemented persistent user-defined smart media collections in the Media bin. Users can create, edit, and delete up to 64 validated rule collections with all/any matching over real metadata fields: display/file name, tag, folder, duration, sample rate, channel count, byte size, and audio validity. Collections are truthful dynamic views with live counts, never copied file sets or invented AI metadata; search/folder filters compose afterward. Backend persistence, FastAPI validation, CLI atomic operations, MCP tools, SSE refresh, edit/delete/fallback behavior, and no-fake-save validation are implemented.

Validation: production frontend build passed; focused server/media-agent tests passed. Independent visible-Chrome QA verified a multi-rule exact match (`tag smarttag`, duration `2`, sample rate `8000`) producing exactly one expected row, all→any count `1→13` with exactly 13 DOM rows, persistence after reload, metadata tag removal/restoration count `1→0→1`, placement-driven in-use count `0→1` persisting after reload, invalid numeric input rejected with `duration_seconds rule value must be numeric` and no backend mutation, delete fallback to All media, no layout overflow, zero unexpected console/network failures, and matching CLI/MCP create/filter/delete behavior. Evidence: `artifacts/e2e_screenshots/smart_media_rules_qa/` and recording `/home/ubuntu/screencasts/smart-media-rules-qa/smart-media-rules-qa-edited.mp4`.

## Iteration 226 — multi-marker warp group dragging

Implemented selected-marker group dragging in the warp editor as an explicitly documented OpenACE extension because ACE documentation does not specify group-drag semantics. Dragging an already-selected marker now moves all selected interior/end markers by the same output-time delta, preserves relative spacing/order, clamps against unselected neighbors, honors project-grid snapping and Ctrl/⌘ bypass, keeps implicit-end natural translation when the end is not explicitly dragged, and commits one backend render/undo step. Single-marker drags and endpoint-only slide behavior remain unchanged.

Validation: production frontend build passed. Independent visible-Chrome QA verified non-adjacent markers moving exactly `+0.736212s` together while an unselected middle marker stayed fixed and the implicit end translated identically, adjacent markers moving exactly `+0.288462s` together, neighbor clamping `0.021s` before the next unselected marker, live-preview/backend consistency, undo/redo/reload persistence, zero-write click regression, Ctrl non-grid `0.959135s` versus snapped `1.0s`, endpoint-only slide `0.216346s`, and clean console/network. An initial final-playback stall was investigated against the exact clip and an unwarped baseline: both advanced correctly from zero and mid-clip, proving intermittent browser/audio-startup behavior rather than a group-drag regression. Evidence: `artifacts/e2e_screenshots/warp_group_drag_qa/`, recordings `/home/ubuntu/screencasts/warp-group-drag-qa/` and `/home/ubuntu/screencasts/warp-group-playback-followup/`.

## Iteration 227 — karaoke scene templates

Implemented broader truthful karaoke motion-graphics scenes. MP4 rendering now supports three new real animated scene effects: moving cyan/amber stage-light beams, layered chromatic aurora ribbons, and a broadcast-safe scanline/frame treatment. The Motion toggle freezes scene-layer positions instead of merely relabeling static output. The workstation adds four one-click scene templates — Stage lights, Aurora pop, Broadcast clean, and Minimal focus — which apply concrete export-affecting combinations of theme, effect, typography, visualizer, title/brand, color, position, and motion settings. Manual edits truthfully mark the scene as custom rather than leaving a stale preset selected.

Validation: production frontend build passed. Focused pytest exports real 1080p MP4s for all three effects and measures frame-to-frame visual change; a static-motion regression verifies the stage beam centroid remains fixed within tolerance. Independent browser QA verified all four buttons, exact applied control values, persistence after reload, custom marking after manual edit, all six effect dropdown options, no overflow/dead controls, and zero console/network failures. Evidence: `artifacts/e2e_screenshots/karaoke_scene_templates_qa/` and recording `/home/ubuntu/screencasts/karaoke-scene-templates-qa/karaoke-scene-templates-qa-edited.mp4`.

## Iteration 228 — browser microphone recording

Implemented a truthful first audio-recording slice in the transport. `● Rec` or plain `R` requests real browser microphone input, starts transport playback from the current playhead, shows elapsed recording time, decodes the captured MediaRecorder stream, encodes finite PCM WAV in the browser, and imports it through the normal measured-audio pipeline at the original playhead. Following documented ACE transport semantics, pressing `R`/Rec or Space while recording stops both recording and playback rather than leaving a disconnected capture running. A selected audio/accompaniment track receives the clip; otherwise a new audio track is created. Permission, unsupported-browser, empty/decode/import, and timeout failures are surfaced rather than replaced with synthetic audio. Startup/stop races are guarded, constructor/acquisition failures release microphone tracks, decode/import are bounded, and narrow transports can scroll horizontally without clipping the fixed-position error pill.

Validation: production frontend build passed. Independent visible-Chrome QA used a fake Chrome microphone fed by a real sine-tone WAV and verified input-focus guarding, exact measured placement at tick `2865`, valid finite nonzero `44100Hz` mono WAVs (primary `1.979977s`, max `0.442657`, RMS `0.268904`), matching backend media metadata, waveform/playback/reload persistence, selected-track targeting, rapid button/`R` spam without overlapping recordings or duplicate clips, permission-denied recovery, constructor-failure microphone cleanup exactly once, bounded immediate-stop behavior, exact `R`/Space stop-recording-plus-playback semantics with frozen post-stop readouts, and clean console/network. QA initially exposed wrapped/clipped record controls and startup-failure microphone leakage; both were fixed and retested. Horizontal scrolling at `760px` reached `scrollLeft=496/496` and made transport controls reachable; `Record failed` is now visible/hit-testable at normal and narrow widths. Evidence: `artifacts/e2e_screenshots/audio_recording_qa/` and recordings `/home/ubuntu/screencasts/audio-recording-qa/`, `/home/ubuntu/screencasts/record-layout-retest/`. Transparent caveat: one cold-start probe intermittently hit the existing Chrome audio-output startup watchdog, while warm repeated recording auto-start passed 4/4 button and 4/4 shortcut trials; input/device selection, count-in, punch-in/out, latency compensation, monitoring, and MIDI recording remain explicit gaps. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0) before the frontend-only stop-semantics refinement; the refinement itself was production-build and browser-QA verified.

## Iteration 229 — clip disable/enable editing

Implemented persistent ACE-style audio-clip deactivation. Selected clips can be toggled with plain `0` or the arrangement context menu; mixed selections disable all clips first, all-disabled selections re-enable together, and the operation is undoable/persistent. Disabled clips render dark with an explicit badge, no longer participate in frontend/backend automatic-crossfade calculations, are omitted from WebAudio playback scheduling and backend master export, and remain editable/restorable rather than deleted.

Validation: production frontend build passed; focused backend regression verified disabled clips are omitted from export buffers, do not create crossfade intervals, and measurably disappear from mastered audio. Independent visible-Chrome QA verified overlapping audible baseline, exact backend state transitions, dark badge/canvas reduction, crossfade pixels removed/restored (`0→108`), disabled-master 440Hz/880Hz peak ratio `0.00001598` versus baseline `1.001`, mixed/all-disabled multi-selection semantics, one undo, reload persistence, input-focus guard, unclipped context menu, and clean console/network. Evidence: `artifacts/e2e_screenshots/clip_disable_qa/` and recording `/home/ubuntu/screencasts/clip-disable-qa/clip-disable-qa-edited.mp4`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 230 — virtual MIDI keyboard recording

- Production frontend build passed after implementing `/` virtual keyboard activation, exact ACE computer-key note mapping, octave/velocity controls, vocal-track MIDI recording, integer monophonic trimming, collision take isolation, post-save undo normalization, and Web MIDI input listening.
- Independent browser QA verified exact mapping/state (`Keys +0·v96`, octave/velocity changes), input-focus guards, inactive-key isolation, four persisted non-overlapping notes (`2303/384/p60/v96`, `2963/481/p61/v96`, `3851/359/p72/v96`, `4692/403/p72/v86`), R and Space joint stop behavior, reload persistence, collision preservation on `Lead Vocal MIDI take`, layout, and no unrelated console/network failures.
- Timing offsets were consistent (`mean -0.104s`, spread `0.025s`) because musical capture starts with the transport audio engine rather than pretending keyboard wall time equals musical time; there was no random drift.
- Initial adversarial QA exposed two real defects: independently rounded overlap trimming could leave a one-tick backend-invalid overlap, and post-save backend normalization erased undo. Fixes were retested successfully: overlapping A+W persisted as exact integer-boundary notes (`2269+286=2555`), all PUTs returned `200`, blank lyrics remained blank rather than fake melisma, Ctrl+Z removed both notes after save, and Ctrl+Y restored them exactly.
- Evidence: `artifacts/e2e_screenshots/virtual_midi_recording_qa/`; recordings `/home/ubuntu/screencasts/virtual-midi-recording-qa/` and `/home/ubuntu/screencasts/virtual-midi-fix-retest/`.
- Final full automated suite passed after the final frontend refinement (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 231 — ACE mixer channel-strip slice

- Production frontend build passed after implementing the persisted `M`/Mix mixer panel, real channel-strip faders/pan/mute/solo, ACE exclusive-vs-additive solo semantics, selected-track record-arm indicators, and Ctrl/⌘+U quantize.
- Independent browser QA passed with no product defects: exact wide/narrow non-overlapping layouts, persisted open state, volume drag `0.8→1.78` and exact `+5.0 dB` readout, double-click reset `1.0/+0.0 dB`, pan `0.56→0.0`, exact mute/solo backend state combinations, input-focus guards, virtual-keyboard `S` precedence recording pitch 62, and Ctrl+U/Q/button quantize equivalence (`103/217→120/240`) with exact undo.
- Evidence: `artifacts/e2e_screenshots/mixer_shortcuts_qa/`; recording `/home/ubuntu/screencasts/mixer-shortcuts-qa/`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 232 — mixer audio input routing

- Production frontend build passed after implementing real browser audioinput enumeration, per-track mixer input selection persisted in project metadata, exact `getUserMedia` device constraints, devicechange/permission refresh, and explicit unavailable-device failure.
- Independent browser QA passed with no product defects: independent assignments `{track_1968180e-0a3: fake-mic-1, track_eebf02b3-3ef: fake-mic-2}`, undo/redo/reload persistence, System-default constraints omitting `deviceId`, exact selected-input constraints, valid nonzero recordings (`1.079977s`/`0.959977s`, 44100Hz mono, max `0.450958`), unavailable-input no-clip bounded failure, devicechange restoration, no vocal audio-input selector, normal/narrow layout fit, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/audio_input_selection_qa/`; recording `/home/ubuntu/screencasts/audio-input-selection-qa/`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 233 — truthful clip consolidation

- Production frontend build passed after implementing same-track arrangement consolidation through context menu/Ctrl+⌘+J, FastAPI, CLI `consolidate-clips`, MCP `consolidate_clips`, real PCM rendering, provenance, and validation failures.
- Focused pytest passed for gap-preserving geometry/audio, gain/fade baking without track volume/pan, disabled/lyric/unselected-overlap rejection, CLI roundtrip, and HTTP endpoint persistence.
- Independent visible-Chrome QA verified exact replacement `(0,2400)` ticks, one selected clip, sources removed, first/gap/second RMS `0.159477/0/0.318199`, correct 440Hz/880Hz regions, undo/redo/reload persistence, playback through the post-gap second segment, explicit cross-track/disabled failures, and clean console/network.
- Initial adversarial QA exposed Ctrl+J leaking into piano-roll note merge (`notes/merge` 404). The arrangement shortcut was moved to capture-phase routing; focused retest verified zero merge requests/errors during clip consolidation and preserved Ctrl+J note merging when clips are not selected.
- Evidence: `artifacts/e2e_screenshots/clip_consolidation_qa/`; recordings `/home/ubuntu/screencasts/clip-consolidation-clean/clip-consolidation-clean-edited.mp4`, `/home/ubuntu/screencasts/clip-consolidation-ctrlj-fix/clip-consolidation-ctrlj-fix-edited.mp4`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 234 — mixer master output control

- Production frontend build passed after implementing the persisted master output fader, live playback gain/post-fader metering, export post-scaling, FastAPI/CLI/MCP atoms, and validation.
- Focused pytest passed for exact half-gain export scaling, unity no-op behavior, finite 0–2 validation, HTTP persistence/rejection, and CLI roundtrip.
- Independent visible-Chrome QA verified normal/narrow layout, half `0.53/-5.5dB` and high `1.61/+4.1dB` states, live uninterrupted playback meter/loudness changes, exact reset `1.0/+0.0dB`, undo/redo/reload persistence, export peak/RMS ratios exactly `0.500000/0.500000`, unchanged track metadata, per-track mixer regression, and zero console/network failures.
- QA exposed a pre-existing mixer-wide range-focus undo defect. The fix was browser-retested: focused Ctrl+Z/Ctrl+Y now works on master and track faders while text inputs retain local undo protection.
- Evidence: `artifacts/e2e_screenshots/master_volume_qa/`; recordings `/home/ubuntu/screencasts/master-volume-verified/master-volume-verified-edited.mp4`, `/home/ubuntu/screencasts/master-volume-undo-fix/master-volume-undo-fix-edited.mp4`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 235 — truthful audio input monitoring

- Production frontend build passed after implementing session-local non-vocal mixer `In` monitoring, raw exact-device capture, live track/master mixer routing, per-strip errors, feedback-safe non-persistence, and cleanup on toggle/reroute/track loss.
- Independent visible-Chrome QA verified default constraints exactly `{echoCancellation:false,noiseSuppression:false,autoGainControl:false}`, routed `deviceId:{exact:"fake-mic-1"}`, active/inactive behavior, stream-track stop cleanup, reroute shutdown, unavailable-device error without leaks, measured graph responses (track `0.8` baseline, mute/master zero, pan `0.5`, live volume `1.42`), no post-reload microphone reopen, concurrent recording success (`1.74s`, 44.1kHz mono, max `0.441498`, RMS `0.268764`), layouts, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/input_monitoring_qa/`; recording `/home/ubuntu/screencasts/input-monitoring-qa/input-monitoring-qa-edited.mp4`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 236 — recording pre-count and latency compensation

- Production frontend build passed after implementing persisted recording preferences, forced accented count-in clicks, cancellation-safe prepared capture, and physical leading-PCM latency compensation.
- Independent visible-Chrome QA verified preference layout/persistence/clamping, Off regression `0.358s`, exact 1-bar 120BPM 4/4 click timing (`1760Hz` downbeat, `1175Hz` others, `0.5s` spacing), capture only after clicks, exact marker clip start `960` ticks, cancellation while stopped/playing without clips or stream leaks, exact 120ms compensation (`5292` frames removed at 44.1kHz and first output sample matching source frame `5292`), bounded excessive-compensation failure, routing/monitoring coexistence, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/recording_precount_latency_qa/`; recording `/home/ubuntu/screencasts/recording-precount-latency-qa/recording-precount-latency-qa-edited.mp4`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 237 — MIDI recording pre-count

- Production frontend build passed after extending the same persisted pre-count preference to vocal MIDI recording without creating a capture session during clicks.
- Independent visible-Chrome QA verified exact click frequencies/spacing, visible count progression, ignored count-in keypresses, post-count capture/playback ordering, exact integer non-overlapping notes after the 960-tick marker, stopped/playing cancellation without notes, immediate-stop and Off regression, audio-recording regression, layouts, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/midi_precount_qa/`; recording `/home/ubuntu/screencasts/midi-precount-qa/midi-precount-qa-edited.mp4`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 238 — truthful EQ3 mixer insert effects

- Production frontend build passed after implementing typed persistent track/master EQ3 chains, real WebAudio/scipy processing, docked chain editing, active/bypass/reorder/delete semantics, and FastAPI/CLI/MCP atoms.
- Focused pytest passed quantitative mid/shelf shaping, bypass/deactivate transparency, validation bounds, stem/master export integration, HTTP validation/persistence, CLI roundtrip, and MCP roundtrip.
- Independent visible-Chrome QA verified exact playback node chain/settings, chain persistence/undo/reorder/reload, active/bypass/delete node counts, independent master chain, backend stem RMS `2.252x` versus expected `2.263x`, mixer/recording/input-monitor regressions, and zero console/network failures.
- Initial QA exposed the FX drawer covering mixer targets. The docked in-panel fix was retested: direct track↔master switching, clickable master/track controls, internal drawer scrolling, no horizontal overflow, and persistence all passed.
- Evidence: `artifacts/e2e_screenshots/eq3_effects_qa/`; recordings `/home/ubuntu/screencasts/eq3-effects-qa/eq3-effects-qa-edited.mp4`, `/home/ubuntu/screencasts/eq3-drawer-fix-retest/eq3-drawer-fix-retest-edited.mp4`.
- Final full automated suite passed after the drawer fix and documentation update (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 239 — input-monitor insert routing

- Production frontend build passed after routing input-monitor MediaStream audio through the persistent track EQ3 chain and rebuilding live filter segments on insert edits without reacquiring the microphone.
- Initial independent QA exposed a real stale-chain defect when monitoring began before transport playback; the shared AudioContext fix was implemented and retested.
- Retest verified exact live biquad counts/order/settings across add, frequency/gain/Q edits, bypass/unbypass, deactivate/reactivate, two-EQ ordering, single delete, and delete-all direct source→gain. `getUserMedia` count stayed exactly `1`; stream remained live; cleanup passed; console/network errors were zero.
- A separate narrow-layout defect was corrected and retested: 1024×768 gain sliders measured about 78px and positive dragging increased gain; 1400×900 measured about 128px; frequency/Q and reset behavior passed.
- Evidence: `artifacts/e2e_screenshots/input_monitor_effects_qa/`; recordings `/home/ubuntu/screencasts/input-monitor-effects-qa/`, `/home/ubuntu/screencasts/input-monitor-effects-fix-retest/`, `/home/ubuntu/screencasts/eq-gain-layout-fix-retest/`.
- Final full automated suite passed after the shared-context and narrow-layout fixes (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 240 — adversarial workflow first pass and fixes

- Fixture-backed adversarial UI/MCP workflow broadly passed: piano-roll notes/lyrics/phonemes, drag/resize/transpose, Pitch/Air/Tension lanes, uploads, render/Vocal2BGM/repaint/SVC, 11 exports, browser SSE, and a meaningful MCP chain. No real model-quality claim is made.
- QA found initial 1272×837 transport overflow and a legacy-project phoneme validation failure. Compact transport now passes exact zero-overflow/zero-overlap measurements at both 1272×837 and 1400×900, with clickable truthful controls and clean labels.
- Legacy phoneme rows missing serialized vowel flags are now reclassified by symbol inventory; focused tests prove `n/i` recovers `i` as vowel while consonant-only manual input still raises strict validation.
- Remaining risk: first playback after the long fixture workflow can hit the output-clock watchdog once or twice before retries play; automatic recovery remains under triage.
- Evidence: `artifacts/e2e_screenshots/adversarial_workflow_qa/`; recordings `/home/ubuntu/screencasts/adversarial-workflow-qa/`, `/home/ubuntu/screencasts/transport-compact-qa/`, `/home/ubuntu/screencasts/transport-compact-qa-retest2/`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).
## Iteration 241 — playback output-clock automatic recovery

- Production frontend build passed after implementing one-shot automatic output-engine recovery, cancellable generation tokens, and deferred race-safe source starts.
- Deterministic frozen-clock browser QA proved controlled unfreeze recovery after exactly one Play, exactly one replacement context, persistent-freeze stopped after one retry with explicit error, and normal/loop regressions.
- Cancellation retest proved Stop 39ms into the 400ms window created zero replacement contexts/source starts and remained stopped; project switching canceled recovery without stale error; console/network errors were zero.
- Evidence: `artifacts/e2e_screenshots/playback_recovery_qa/`; recordings `/home/ubuntu/screencasts/playback-recovery-qa/`, `/home/ubuntu/screencasts/playback-stop-cancel-400ms-retest/`.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 242 — Little Compressor insert effect

- Production frontend build passed after adding typed Little Compressor models/UI/WebAudio routing, fixed internal knee, scipy/numba export processing, and CLI atom support.
- Focused pytest passed steady-state quantitative gain reduction, makeup direction, bypass transparency, validation, stem/master export integration, HTTP/CLI/MCP roundtrips, and rejection of unsupported knee patching.
- Independent visible-Chrome QA passed exact settings `-24dB / 4.5:1 / 25ms / 250ms / +6dB`, keyboard editing, undo/redo, reload/reorder, exact DynamicsCompressor node parameters and series position, bypass/deactivate/delete behavior, input-monitor routing, independent master chain, normal/narrow layouts, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/little_compressor_qa/`; recording `/home/ubuntu/screencasts/little-compressor-qa/little-compressor-qa-edited.mp4`.
- Interactive compressor input/gain-reduction monitoring and draggable threshold visualization remain intentionally absent; other ACE dynamics/reverb effects remain absent.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 243 — Little Compressor input/gain-reduction monitor

- Production frontend build passed after implementing per-compressor WebAudio input analyser taps, live `DynamicsCompressorNode.reduction` metering, draggable threshold mapping, playback/input-monitor registry lifecycle, and compact FX-drawer visualization.
- Independent visible-Chrome QA passed inactive `-∞/0` state, `-1.9dB` input for a `-1.94dBFS` fixture, UI GR `-25.0dB` versus actual node `-25.038dB`, exact `-48/-24dB` threshold drags, rebuild/undo/redo/reload, bypass/deactivate/delete/re-add, stop/restart cleanup, fake-microphone monitoring, independent track/master chains, layouts, and zero console/network failures.
- Initial QA found the threshold numeric label fully clipped (`0px²` visible). The in-lane fix retested with `177.1875px²` visible area at normal and narrow widths, zero GR-lane overlap, exact `-24→-30dB` drag, synchronized project JSON, and clean console/network.
- Evidence: `artifacts/e2e_screenshots/compressor_monitor_qa/` and `artifacts/e2e_screenshots/compressor_monitor_label_retest/`; recordings `/home/ubuntu/screencasts/compressor-monitor-qa/compressor-monitor-qa-edited.mp4`, `/home/ubuntu/screencasts/compressor-label-retest/compressor-label-retest-edited.mp4`.
- Remaining truth boundary: this is live peak input/gain-reduction metering, not a certified loudness meter or compressor-transfer-curve editor.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 244 — Little Reverb insert effect

- Production frontend build passed after implementing Room/Hall/Church/Cinematic convolution reverb with dry/wet across playback/input monitoring/export and FastAPI/CLI/MCP atoms.
- Focused pytest passed wet=0 transparency, nonzero tail, validation, bypass/deactivate, stem export integration, HTTP/CLI/MCP roundtrips.
- Independent visible-Chrome QA passed exact preset cycling, dry/wet undo/redo/reload, ordered chain, stereo convolver topology/durations, quantitative IR energy, live preset rebuild, bypass/deactivate/re-enable, input-monitor convolution, independent track/master convolvers, layouts, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/little_reverb_qa/`; recording `/home/ubuntu/screencasts/little-reverb-qa/little-reverb-qa-edited.mp4`.
- Truth boundary: impulse responses are OpenACE approximations, not ACE proprietary internals; offline track-insert tails remain bounded by the per-clip render architecture.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 245 — Little De-Esser insert effect

- Production frontend build passed after implementing split-band De-Esser playback/input monitoring, scipy export, threshold-line metering, Listen routing, and FastAPI/CLI/MCP atoms.
- Focused pytest passed low-band preservation, high-band compression, Listen soloing, validation/edit atoms, bypass transparency, quantitative stem attenuation, and HTTP coverage.
- Independent visible-Chrome QA passed exact crossover/compressor/routing nodes, truthful high-band meter (`-7.0dB`, GR `-22.0dB` vs node `-21.95dB`), Listen gain triples, undo/redo/reload/reorder, bypass/deactivate/delete, input-monitor/master independence, layouts, export attenuation `0.110612→0.076732`, and zero console/network failures.
- QA exposed a real threshold-binding defect (`-42dB` rendered as `-18dB`); the fixed binding retested exact relative `-42→-47dB` dragging, undo, compressor regression, and clean health.
- Evidence: `artifacts/e2e_screenshots/little_deesser_qa/`, `artifacts/e2e_screenshots/deesser_threshold_retest/`; recordings `/home/ubuntu/screencasts/little-deesser-qa-full/little-deesser-qa-full-edited.mp4`, `/home/ubuntu/screencasts/deesser-threshold-retest/deesser-threshold-retest-edited.mp4`.
- Truth boundary: fixed ratio/attack/release/knee are explicit OpenACE internals because ACE documents no such controls.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 246 — Vocal EQ preset effect

- Production frontend build passed after implementing Choir/Backing/Lead/Bright Vocal EQ preset processing across playback/input monitoring/export and FastAPI/CLI/MCP atoms.
- Focused pytest passed frequency-dependent preset shaping, validation/edit atoms, bypass transparency, quantitative stem integration, and HTTP coverage.
- Independent visible-Chrome QA passed exact labels/default state, preset persistence/undo/redo/reload/reorder, exact three-filter series coefficients for all presets, bypass/deactivate/delete/re-add, input-monitor chain, independent track/master chains, layouts, export spectral tilt within `0.00449%` of theory, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/vocal_eq_qa/`; recording `/home/ubuntu/screencasts/vocal-eq-qa/vocal-eq-qa-edited.mp4`.
- Truth boundary: preset coefficients are explicit OpenACE approximations because ACE does not publish proprietary curves.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 247 — Interactive EQ3 spectrum graph

- Production frontend build passed after implementing live per-EQ input analysers, an interactive combined-response canvas, draggable frequency/gain handles, Mid-only wheel Q editing, double-click reset, focused-band controls, native non-passive wheel handling, narrow-width coordinate correction, and responsive FX add-button layout.
- Independent visible-Chrome QA passed truthful inactive/playing/stopped spectrum lifecycle, exact default handle pixels and theoretical combined RBJ curve positions, focused Low/Mid/High controls, atomic no-jump drags (`Low 616Hz/-8.9dB`, `Mid 260Hz/+11.1dB`, `High 13396Hz/-6.7dB`), Mid wheel `0.9→1.0`, shelf-wheel immutability, double-click reset, undo/redo/reload/reorder, exact playback filter chain, input-monitor spectrum appearance/clearing, independent track/master analysers, and clean network.
- Initial QA exposed passive-wheel console warnings and FX add-button clipping/horizontal overflow. Focused retest of the fixes passed exact narrow-width Mid drag `1000Hz/0.0dB → 328Hz/+8.9dB`, theoretical `+5.4423dB` curve alignment, drawer client/scroll widths `241/241` normal and `191/191` narrow, all add buttons unclipped, input-monitor score `23962→37664→23962`, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/eq3_graph_qa/`; recordings `/home/ubuntu/screencasts/eq3-graph-qa/eq3-graph-qa-edited.mp4`, `/home/ubuntu/screencasts/eq3-graph-fix-retest/eq3-graph-fix-retest-edited.mp4`.
- Truth boundary: the spectrum is real input-spectrum analysis, not a certified loudness/transfer measurement; shelf Q remains fixed because playback/export use fixed-slope shelves.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 248 — ACE track workflow parity

- Production frontend build passed after implementing Ctrl/⌘+T empty-track insertion below selection, Ctrl/⌘+R/context-menu rename focus, empty-track Audio/MIDI recording choice, truthful type conversion, and override-safe same-track recording starts.
- Independent visible-Chrome QA passed insertion order/type/name/color/selection, Ctrl/Meta variants, rename full-selection/persistence/undo, zero-mutation cancel, same-track audio conversion with real finite PCM, same-track MIDI conversion with exact C4 capture, pre-count smoke, joint R/Space stop, non-empty direct recording regressions, and clean console/network.
- Initial QA exposed two real defects: autosave echoes cleared inserted-track undo because backend/default effect metadata differed, and the choice dialog opened clipped above the viewport. Fixes normalized effect metadata, made repeated insertions discrete undo transactions, and fixed dialog positioning. Retest passed exact post-echo undo/redo, one-at-a-time rapid-insert undo/redo, fully visible normal/narrow dialogs (`y=76`), cancel immutability, and audio/MIDI smoke with zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/track_workflow_qa/`; recordings `/home/ubuntu/screencasts/track-workflow-qa-clean/track-workflow-qa-clean-edited.mp4`, `/home/ubuntu/screencasts/track-workflow-fix-retest/track-workflow-fix-retest-edited.mp4`.
- Truth boundary: ACE does not document the exact insert position, so below-selection insertion is an explicit OpenACE interpretation; blank tracks are represented as audio-capable tracks until the first recording choice converts them when needed.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 249 — truthful Little Limiter insert effect

- Production frontend build passed after implementing validated Little Limiter project/effect models, offline lookahead hard-ceiling rendering, browser AudioWorklet playback/input monitoring, exact sample-quantized inter-track delay compensation, mixer controls, and live output/reduction history.
- Focused pytest passed exact ceiling (`<= -6dB` within float tolerance), intentional pre-transient lookahead reduction, release persistence, bypass/deactivate transparency, parameter validation/patch rejection, stem/master export integration, and HTTP/CLI/MCP atoms.
- Independent visible-Chrome QA passed exact persistence `Gain 12dB / Ceiling -6dB / Attack 5ms / Release 200ms`, undo/redo/reload/reorder, one `openace-limiter` track worklet, one exact `0.005s` compensation DelayNode on the unlimited track, correct wiring, monitor reduction `5.602214dB` and output peak `0.50118723`, bypass/deactivate/delete/re-add, independent master limiter, input-monitor compensation, and clean console/network.
- Browser OfflineAudioContext verification passed exact quiet transparency, `221 samples = 5.011337868ms` delay, hot-signal peak `0.5011872053` versus `-6dB` ceiling `0.5011872336`, and release persistence; backend stem export peak was `0.5011872053` versus unlimited `0.2399940491`. Real playback compensation matched exact sample-quantized latency at 44.1kHz: expected `221/44100 = 0.005011337868480726s`, measured `0.00501133780926466s`, difference `5.92e-11s`.
- Initial QA exposed real narrow drawer horizontal overflow (`191/197`). The CSS fix retested exact zero overflow (`191/191`, normal `241/241`), `73px` usable narrow sliders, all add buttons visible, exact keyboard ceiling edit `-0.3 → -0.4 → -0.3` with backend persistence, truthful sample-quantization disclosure rendering `221/221` normal and `171/171` narrow without overflow, and clean console/network.
- Dynamic input-monitor compensation passed while monitoring remained active: bypassing another track's limiter rebuilt the monitored unlimited chain directly with zero stale DelayNodes, and unbypassing restored exactly one correct `0.00501133780926466s` compensation DelayNode without adding a limiter worklet to that chain; console/network stayed clean.
- Evidence: `artifacts/e2e_screenshots/little_limiter_qa/`; recordings `/home/ubuntu/screencasts/little-limiter-qa/little-limiter-qa-edited.mp4`, `/home/ubuntu/screencasts/little-limiter-layout-retest/little-limiter-layout-retest-edited.mp4`, `/home/ubuntu/screencasts/little-limiter-latency-retest/little-limiter-latency-retest-edited.mp4`, `/home/ubuntu/screencasts/little-limiter-dynamic-comp-retest/little-limiter-dynamic-comp-retest-edited.mp4`.
- Truth boundary: the monitor is live output/reduction history rather than certified loudness measurement; browser playback uses nominal-5ms sample-quantized lookahead latency with exact inter-track compensation, while offline export uses noncausal lookahead with zero net latency. ACE does not publish proprietary parameter internals, so the explicit 5ms lookahead/envelope implementation is documented rather than claimed sample-identical to ACE.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 250 — ACE insert-chip selection, drag, and clipboard workflow

- Production frontend build passed after implementing chip single/Ctrl/Shift selection, draggable reorder with insertion line, collapse/expand, and right-click Copy/Paste/Delete/Select All/Bypass/Activate-Deactivate across track/master chains.
- Independent visible-Chrome QA passed exact selection arrays/ranges, arrow fallback orders, native drag white line (`rgb(244,248,255)`) and exact final order `little_compressor, little_reverb, little_limiter, eq3`, collapse visibility counts, exact menu items and Escape close, pre-mutation deep-copy paste with fresh ids, independent cross-track/master paste, bulk state operations, delete/undo/redo/reload persistence, playback/input-monitor rebuilds with exact `0.00501133780926466s` compensation delays, normal/narrow zero-overflow layouts, and zero console/network failures.
- Evidence: `artifacts/e2e_screenshots/fx_chip_workflow_qa/`; recording `/home/ubuntu/screencasts/fx-chip-workflow-qa/fx-chip-workflow-qa-edited.mp4`.
- Truth boundary: paste position is an explicit after-last-selection/end interpretation because ACE documentation does not specify it. Saved FX-chain presets and FX Library search/likes/recent remain absent rather than faked.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 251 — FX Library and saved insert chains

- Production frontend build passed after implementing the FX Library modal, persistent likes/recent storage, premade OpenACE-authored chains, user-chain save/apply/rename/delete, and API/CLI/MCP atoms.
- Focused `tests/test_fx_library.py` passed core validation/persistence/fresh-id application plus HTTP/CLI/MCP roundtrips.
- Automated production-browser QA passed in system Chrome: exact 6 built-ins/4 premade chains and vendor counts, search/no-match/category/tab behavior, likes persistence, exact recent ordering, ordered premade-chain application, fresh/disjoint track/master IDs, master bypass independence, rapid discrete undo/redo and reload persistence, user-chain save validation/application/rename/reload/delete semantics, and normal/narrow viewport bounds with exact zero horizontal overflow. Console errors and failed network responses were both empty.
- Browser QA caught and fixed a real focus-capture defect in which the autofocused library search input could keep Ctrl+Z unavailable after modal insertion; the modal now blurs library focus when closing/inserting/applying.
- Evidence: `artifacts/e2e_screenshots/fx_library_qa/` including `FX_LIBRARY_QA_REPORT.md` and `results.json`.
- Truth boundaries: premade chains are OpenACE-authored starting points, not ACE proprietary content. Applying a chain appends at the end because ACE documentation does not specify insertion position. Type filtering built-ins is an explicit OpenACE extension. VST3/AU hosting remains absent rather than faked. Continuous effect-parameter gestures still coalesce under the existing global rapid-edit undo window, but rapid insert/reorder/chain operations now create distinct undo steps keyed by ordered effect identity.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 252 — ACE MIDI input device/channel routing

- Production frontend build passed after implementing validated project fields, Web MIDI device enumeration/hotplug handling, exact recording filters, mixer selectors, unavailable-device presentation, and a generic validated track PATCH endpoint.
- Focused pytest passed model/update validation/persistence including device id/name/channel roundtrips, null clearing, string length normalization, and channel-16 rejection.
- Automated production-browser QA passed exact device/channel selection persistence, toolbar undo/redo, hotplug insertion, filtered recording (`dev-b` Ch3 rejected, `dev-a` Ch2 rejected, `dev-a` Ch3 pitch 64 velocity 101 accepted), disconnected-device visibility after reload, narrow zero-overflow layout, and empty console/network failure lists.
- Evidence: `artifacts/e2e_screenshots/midi_input_routing_qa/` including `MIDI_INPUT_ROUTING_QA_REPORT.md` and `results.json`.
- Truth boundaries: All inputs/channels is an explicit compatibility default, not an ACE-documented default. MIDI input monitoring and polyphonic/monophonic input-mode selection remain absent; external routing affects recording only. Browser device ids are origin/browser-dependent, so the stored display name is retained only to make disconnected assignments understandable.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 253 — ACE Room Effect shared spatial positioning

- Production frontend build passed after implementing validated project/track room state, shared mixer Room panel, marker drag/keyboard editing, WebAudio playback spatialization, scipy export integration, and FastAPI/CLI/MCP atoms.
- Focused pytest passed transparent default/nonvocal scoping, stereo left/right energy direction, real post-delay convolution energy, room-size-dependent output, export-buffer integration, validation rejection, and HTTP/CLI/MCP persistence roundtrips.
- Automated production-browser QA passed exact marker count/options, drag target x≈-0.60/distance≈0.75 with backend/reload persistence, independent Harmony position, continuous-drag undo/redo, `church_30` persistence, exact keyboard increments, normal/narrow zero horizontal overflow, and empty console/network failure lists. Real PCM browser playback built the exact nonzero room chain `Gain→Delay→Convolver→wet Gain→merge Gain→distance Gain→StereoPanner` with measured `wetDelaySeconds 0.06559766829013824`, `wetGain 0.22499999403953552`, `distanceGain 0.5011872053146362`, `spatialPan -0.4424999952316284`, live loudness activity, and no runtime/console/network failure.
- Evidence: `artifacts/e2e_screenshots/room_effect_qa/` including `ROOM_EFFECT_QA_REPORT.md`, `playback_diagnostics.json`, and `results.json`.
- Truth boundaries: spatial DSP is an explicit OpenACE approximation, not ACE proprietary internals. Center/close defaults are transparent. Offline convolution tails remain bounded by per-clip export architecture; browser playback tails can ring naturally.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 254 — ACE multi-track selection and clipboard workflow

- Production frontend build passed after implementing Shift-click inclusive range selection, group-preserving right-click behavior, Copy/Cut/Paste tracks below, group duplicate/delete/color, fresh nested object ids, and derived-render metadata reset for copied vocal tracks.
- Automated production-browser QA passed exact `.multi-selected` count `3` plus one primary selection, `3 tracks selected` menu state, copy/paste insertion below the target in `Bravo/Charlie/Delta` source order, disjoint pasted/original track ids, contiguous duplicated `Bravo copy/Charlie copy/Delta copy` block with ten unique ids, exact group-color undo, seven-track cut state, paste restoration, separate undo steps for paste then cut, seven→ten-track multi-delete undo, reload persistence, first-selected recording arm behavior, and zero console errors.
- Existing single-track context regression also passed duplicate/reorder/color/delete/undo/redo/menu Escape behavior. Evidence: `artifacts/e2e_screenshots/track_multiselect_qa/`.
- Truth boundary: Copy/Cut/Paste is session-local browser clipboard state, not an OS clipboard serialization; group move is deliberately disabled because ACE documents track copy/cut/paste but not non-contiguous group reorder semantics.
- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 255 — ACE transport playback-anchor semantics

Implemented the documented transport position model truthfully. Normal Space/Play now treats the original playback marker as the session anchor: stopping returns there and a later normal start restarts there even after Shift+Space paused elsewhere. Shift+Space is the documented continue control, so stopping with it preserves the paused position and pressing it again continues from that position. Relocating the marker deliberately creates a new anchor; Enter and the dedicated back-to-start button jump the transport to tick zero, with Enter guarded so native button/dialog activation is not hijacked. Playback recovery, loop graph scheduling, and output-clock watchdog behavior remain on the same audio-clock path.

Validation: production frontend build passed. Automated production-browser QA used real transport time and verified ruler seek to tick `480`, forward motion under normal playback, exact return to `480` after normal stop, a paused position beyond `480` after Shift+Space stop, normal restart constrained near the original anchor rather than the paused position, exact return after that stop, relocation to a new `960` anchor, button and Enter back-to-start behavior, and zero console errors. Evidence: `artifacts/e2e_screenshots/transport_semantics_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 256 — ACE section tempo editing and range validation

Implemented the documented transport tempo slice: project and positive tempo-point BPM values are validated in the exact ACE 1–360 range, and transport tempo editing applies to the section at the current marker. In the first section it updates canonical tick-zero project BPM; at/after a positive tempo point it updates only that governing point without rewriting earlier sections. Zero/out-of-range UI input clamps truthfully instead of being ignored.

Validation: production frontend build passed. Focused backend tests passed exact 1/360 acceptance and below/above-range rejection. Automated production-browser QA verified first-section edit `1`, later-section edit `360` without changing tick-zero, returning to the first section without altering the later point, `999→360` and `0→1` clamping, persistence, and zero console errors. Evidence: `artifacts/e2e_screenshots/tempo_section_transport_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 257 — ACE loop-brace interaction

Implemented the documented loop-brace interaction slice. The ruler now draws a real brace/handles rather than only a shaded arrangement region. Dragging empty ruler space creates an enabled loop; clicking inside an existing brace without moving toggles loop mode; edge drags resize start/end independently with grid snapping and minimum-span clamping; interior drags move the whole brace by one shared musical delta. Ctrl/⌘+L exits an active loop, or when loop mode is off derives the brace from the union of currently selected clips. Since OpenACE still lacks ACE's full time-range selection model, selected-clip union is a truthful bounded interpretation and not claimed as exact host parity.

Validation: production frontend build passed. Automated production-browser QA verified exact creation `{480,960,enabled}`, interior-click disable, end resize `{480,1440}`, start resize `{240,1440}`, interior move `{720,1920}`, Ctrl+L exit, selected-clip-derived `{0,1920,enabled}`, second Ctrl+L exit, persistence through project metadata, clean visuals, and zero console errors. Evidence: `artifacts/e2e_screenshots/loop_brace_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 258 — playback follow manual-scroll suspension

Implemented the documented ACE auto-scroll interaction. Horizontal wheel/trackpad scrolling during playback now suspends follow-playhead only for the current playback session; pressing Play again restores following. Scrolling while stopped does not alter follow preference, zooming does not count as manual scrolling, and the one-shot hidden audio-output recovery path no longer masquerades as a user-initiated restart that clears suspension.

Validation: production build passed. Automated production-browser QA verified follow remains enabled after scrolling while stopped, becomes inactive immediately and remains inactive after horizontal scrolling during playback, does not become inactive after zooming during playback, and becomes active again on the next user-initiated playback start. Evidence: `artifacts/e2e_screenshots/follow_scroll_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).


## Iteration 259 — transport tempo drag interaction

Implemented the documented ACE-style transport tempo gesture: dragging the BPM value vertically adjusts the same section-aware tempo target as typed edits (up increases, down decreases), while double-click preserves exact numeric entry. Drag sensitivity is an explicit OpenACE UI choice of 0.25 BPM per pixel because ACE does not publish a pixel-to-BPM factor. Continuous pointer movement is coalesced through the existing direct-edit undo mechanism so one drag does not flood undo with intermediate values.

Validation: production frontend build passed. Automated production-browser QA verified exact 120→130 upward drag, 130→110 downward drag, one-undo restoration of a continuous 110→115 drag to 110, exact double-click entry 127.5, persistence, and zero console errors. Evidence: `artifacts/e2e_screenshots/tempo_drag_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 260 — measure-addressed Signature Track sections

Implemented the documented ACE sectioned time-signature architecture. Projects now store a canonical initial meter plus positive measure-addressed signature markers, with backend/frontend piecewise measure↔tick conversion, position-aware grid/readout/metronome/loop defaults, warp measure snapping, and section-aware transport editing. The dedicated Signature Track shares timeline scroll/zoom/playhead, creates measure-aligned markers from the previous value, drags positive markers between measures with collision protection, supports selection/copy/paste/delete and double-click numerator/denominator editing, and keeps the initial marker editable but immovable/nondeletable. Transport BPM/signature controls now display the section active at the playhead; signature double-click exact entry accepts validated arbitrary power-of-two meters. MIDI/USTX/SVP/VPR serialize all section events, USTX positive sections reimport, and CLI `set-signature`/MCP `set_signature_map` expose validated atoms.

Validation: production frontend build passed. Focused backend tests passed exact variable-measure math (`[0,1920,3840,5280,6720,8160]` for 4/4 + bar-2 3/4 + bar-4 6/8), validation rejection, and MIDI/USTX/SVP/VPR positions. Automated production-browser QA passed marker creation/copy/edit `5/8`/`3/4`, variable transport readout `2.1.4`, active-section BPM `120→90` and signature `4/4→3/4` display, shared zoom/scroll, measure drag, undo/redo, copy/paste/delete, initial-marker immovability, BPM/SIG visibility toggle, persistence, and zero console errors. Evidence: `artifacts/e2e_screenshots/signature_lane_qa/`. The legacy fixed-coordinate piano-roll browser regression now hides optional global tracks explicitly so it remains independent of their intentional vertical space.

Truth boundary: ACE documentation does not specify exact transport signature-drag direction/step behavior, so OpenACE implements exact double-click editing but does not invent that drag gesture. ACE visual micro-details and real commercial-host validation of sectioned meter interchange remain open; `.vpr` remains structurally unvalidated in an actual VOCALOID host.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 261 — ACE Tempo Track interaction parity

Implemented the documented remaining Tempo Track interaction slice. Tempo/Signature global tracks are docked above the arrangement; new lane points explicitly default to linear transitions without reinterpreting legacy/imported step projects; horizontal dragging snaps by default, Ctrl/⌘ bypasses snapping, and snapped/unsnapped movement cannot cross adjacent points; positive points delete on double-click while tick zero remains fixed; right-click opens typed BPM/delete actions; linear segments expose draggable midpoint curve handles with double-click reset; Tempo Brush writes dense real linear points; and the graph defaults to 60–180 BPM with automatic expansion plus persisted manual min/max controls. Straight linear timing remains exact logarithmic integration/inversion. Since ACE does not publish curved-transition mathematics, curved transitions use a clearly documented persisted quadratic-Bézier midpoint approximation represented and integrated as the same deterministic 64-piece linear curve, mirrored in backend/frontend timing and densified to stepped events for MIDI/USTX/SVP/VPR. `set_tempo_map` and CLI/MCP atoms now preserve curve metadata instead of reducing points to BPM floats.

Validation: production frontend build passed. Focused backend tests passed curved midpoint timing, seconds↔ticks inversion, curved-event export shape, curve metadata preservation, and legacy linear exactness. Automated production-browser QA verified dock order, linear default creation, Ctrl unsnapped movement, adjacent constraint at the next snapped position, curve-handle drag/reset, positive-point double-click deletion, right-click typed BPM/delete, dense brush output, manual/auto display persistence, screenshot evidence, and zero console errors. Evidence: `artifacts/e2e_screenshots/tempo_lane_interaction_qa/`.

- Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Independent pre-commit browser subagent QA also passed with zero console/network failures and no concrete defects; evidence: `artifacts/e2e_screenshots/tempo_track_qa/`. Backend/TypeScript curved timing spot checks matched exactly at ticks 1/240/480/777/960/1200, including seconds↔ticks inversion.

## Iteration 262 — documented manual punch-in recording semantics

Corrected recording documentation to match official ACE documentation rather than the earlier overbroad “no punch-in/out” claim: ACE documents manual punch-in during playback, but does not document automatic punch ranges or punch-out while playback continues. The implementation review found one real asynchronous boundary defect: microphone capture metadata could use the playhead value from the click that requested input access rather than the live position when asynchronous device acquisition completed. `TransportBar` now captures `propsRef.current.playheadTicks` after `getUserMedia` resolves, so the arrangement clip is placed at the actual capture-start position without changing ACE's joint record/playback stop behavior.

Validation: production TypeScript check and frontend build passed. The focused production-browser test uses Chrome's fake microphone, starts playback from zero, presses Record after the transport is moving, chooses Audio for the empty track, verifies capture starts at the moving playhead in exact 960 ticks/second at 120 BPM rather than at the original zero anchor, verifies R stops both recording and playback and normal-stop semantics return to the original anchor, verifies a real PCM WAV clip is imported, captures visual evidence, and reports zero browser console errors. Evidence: `artifacts/e2e_screenshots/manual_punch_recording_qa/01_manual_punch_recording.png`. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

Truth boundary: automatic punch-in/out ranges, punch-out while playback continues, and automatic latency calibration remain absent because they are not documented ACE behavior or remain browser/hardware-routing limitations; OpenACE does not invent them.

## Iteration 263 — truthful vocal doubles workflow

Implemented ACE-inspired vocal doubles without pretending undocumented internals are known. A vocal-track context menu now opens a Doubles panel with similarity and optional user-drawn-pitch randomization. The backend creates fresh editable vocal tracks rather than audio renders: note position/duration and consonant phoneme durations are deterministically humanized while generated vowel durations are reallocated to the humanized note length, first-vowel 0ms anchors and monophonic non-overlap remain valid, voice/language/automation/breath/effect settings are copied with fresh object ids, clips/render provenance are not copied, and 100% similarity preserves musical timing exactly. FastAPI, CLI `vocal-doubles`, and MCP `create_vocal_doubles` expose the same validated operation. The UI explains that exact ACE count/panning/random distributions are undocumented; OpenACE's 1–4 count control and ±50%/±75% pan placement are explicit bounded interpretations. VoiceMix randomization is not exposed because upstream SoulX has no voice-blending interface.

Validation: production TypeScript check and frontend build passed. Focused backend/API/CLI/MCP tests passed validation, deterministic editable-track creation, exact 100% behavior, nonempty/nonvocal/range rejection, persistence, and shared CLI/MCP state. Production-browser QA verified context-menu access, truthful VoiceMix boundary text, exact 85.0% similarity control, two created tracks at −0.5/+0.5 pan, fresh editable notes with real timing/pitch variation, no clips/render-path copying, first-vowel anchor validity, exact phoneme-body/note-duration agreement, monophonic non-overlap, Ctrl+Z/Ctrl+Y, reload persistence, screenshots, and zero console errors. Evidence: `artifacts/e2e_screenshots/vocal_doubles_qa/` and `artifacts/e2e_screenshots/vocal_doubles_independent_qa/`.

Independent visible-browser subagent QA found no concrete product defect. It adversarially checked empty/nonvocal enablement, count clamping, cancel atomicity, exact insertion/panning, measured tick humanization, first-vowel anchors, randomized user pitch, fresh automation/breath/EQ3 copies, independent editability, undo/redo/reload, normal/narrow layout containment, and zero console/network failures. The full `OPENACE_CI_SYNTH_FIXTURE=1` pytest suite then completed with `pytest-exit:0`.

## Iteration 264 — Chord Track production-browser validation

Implemented and validated the first truthful ACE Chord Track slice. Focused backend tests covered chord validation/voicing/expansion, insertion split behavior, inversion editing, loop-aware lookup, modeled-piano stereo audio, master WAV inclusion, and FastAPI/CLI/MCP shared persistence. Production TypeScript build passed.

Production-browser QA on port 8805 verified: empty-lane double-click creates one clip with exactly four chords, roots C/A/F/G and a four-measure cycle; bottom editor changes the first chord to Dm7/F and persists; visible Loop+ chip increments looping and persists; lane volume 0.55 and mute persist; switching piano-roll Scale Mode to Chord changes hundreds of canvas pixels with chord-tone highlighting; pressing play while muted schedules no long chord buffer, then unmuting and pressing play schedules a long modeled-piano AudioBufferSource; screenshots `01_chord_editor.png`, `02_looped_chord_clip.png`, and `03_chord_background.png` are stored in `artifacts/e2e_screenshots/chord_track_qa/`; zero browser console errors. A full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` run completed with `pytest-exit:0`; the final post-VRAM-hardening full run is recorded in task290.

## Iteration 265 — Chord mixer independent QA and range fix

Independent production-browser QA verified the documented Chord mixer strip: exactly volume+mute controls, no pan/solo/FX/input controls, zero normal/narrow horizontal overflow, lane/mixer/backend bidirectional sync, double-click reset to 0.8, mute sync, undo/redo/reload persistence, one unmuted chord playback source versus zero while muted, and zero console/network failures. QA found one real defect: mixer/backend correctly allowed volume 2.0 but the lane range clamped it to 1.5. The lane now uses the same validated 0–2 range and the production-browser regression presses End on the mixer fader and verifies exact 2.0 synchronization in both controls. Evidence: `artifacts/e2e_screenshots/chord_mixer_independent_qa/` and `04_chord_mixer_strip.png`.

Final validation after the lane-range fix: production-browser focused Chord/FX regression tests passed, and the complete `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` suite completed with `pytest-exit:0`.

## Iteration 266 — Vocal Unison independent production QA

Implemented truthful bounded vocal Unison. Vocal tracks can enable Unison from the Voice panel; enabling seeds the current voice, rows support up to eight independently rendered voices with library assignment, per-voice gain, duplicate/reorder/delete, Offset and Spread controls, reload persistence, undo/redo, and settings-clearing on disable as documented by ACE. Rendering synthesizes each layer independently through the vocal engine and mixes real stereo audio using explicitly documented centered bounded Offset/Spread approximations. FastAPI, CLI `unison`, and MCP `configure_vocal_unison`/`edit_vocal_unison` expose the same validated operations. Exact ACE distributions/ranges/internals remain undocumented and are not claimed.

Focused backend tests passed validation, disable-reset semantics, centered timing/pan mixing, two independent fixture engine renders, mixed stereo output, fingerprint invalidation, API/CLI/MCP persistence, and TypeScript production build. Independent production-browser QA found one real defect: browser/backend render fingerprints differed because frontend tempo canonicalization omitted `curve_mid_bpm`. The canonicalization was fixed; a documented duplicate-row operation and backend 1–8-voice invariant were added, focused backend tests passed, and a production-browser regression proved duplicate insertion immediately after source with copied voice/gain/path plus fresh id, reorder/delete/reload persistence, and zero overflow. Focused retest proved a fresh Unison render had zero stale badge/warning, one Offset edit to 21ms correctly produced stale state, and console/network remained clean. Evidence: `artifacts/e2e_screenshots/vocal_unison_independent_qa/`.

Final validation after duplicate-row and invariant completion: focused Unison tests passed, production build passed, duplicate-row browser regression passed, and the complete `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` suite completed with `pytest-exit:0`.


## Iteration 269 — Video Composer production-browser validation

Implemented and validated the truthful local Video Composer music-scoring slice. Focused pytest coverage passed for measurable frame analysis, explicit prompt/analysis captions, full-video and loop range math, rejection of non-overlapping and over-180-second ranges, persistent session creation/history, stale-full-project-save session merging, FastAPI validation/job creation, synchronous fixture-backed CLI completion, synchronous fixture-backed MCP completion, prior-prompt refinement context, and CLI/MCP registration. Production-browser validation passed for monitor opening, music-only/disabled-sound-effects transparency, loop-range selection, prompt submission, assistant analysis message, fixture job completion, generated editable arrangement clip at exact loop tick/duration, `+` new session, clock history switching, reload persistence, screenshot evidence, and clean console. Independent visible-browser QA additionally verified full/loop analysis offsets, Ctrl+Enter, session persistence, layout, stale-snapshot protection, and generated-clip editing. It found two real defects—long sessions did not reveal the latest message and exactly overlapping generated clips used bottom-first hit testing—which were fixed and independently retested: message scroll reached exactly `scrollHeight-clientHeight`, only the visible top overlapping clip moved, and non-overlapping drag/fade/undo regressions passed with clean console/network. Evidence: `artifacts/e2e_screenshots/video_composer_e2e/results.json`, `video-composer.png`, and `artifacts/e2e_screenshots/video_composer_independent_qa/fix_retest_results.json` plus the addendum/screenshots in that directory.

## Iteration 268 — Export Video production-browser validation

Implemented and validated the documented Export Video vertical slice. Focused pytest coverage passed for ffmpeg-backed MP4/MOV/WebM validation matrices, embedded-video audio participation in master export with mute/solo/detach state, exact explicit/loop/video ranges through musical ticks, black padding outside the video segment (quantified frame means), H.264/AAC and VP9/Opus outputs, source-copy fallback re-encoding, actionable validation failures, FastAPI bytes/422, CLI output, and MCP output. Production-browser validation passed for source metadata display, dynamic codec switching, resolution/frame-rate/bitrate/use-source-codecs href state, real browser download, ffprobe-verified H.264/AAC 320×180 output, and clean console. Evidence: `artifacts/e2e_screenshots/video_export_e2e/results.json` and `video-export-controls.png`.

Boundary truthfulness: ACE does not document exact codec lists/defaults, audio-mix inclusion, nonzero-start Video Range behavior, or frame-boundary semantics. OpenACE explicitly exports the transport/master mix (embedded video audio included unless detached or solo/muted out), starts Video Range at the clip boundary, and uses black frames outside the single video segment; these are documented interpretations, not proprietary parity claims.

## Iteration 267 — Video Track production-browser validation

Implemented and validated the documented Video Track vertical slice. Focused pytest coverage passed for ffprobe validation, import/one-segment rejection, configure/update rollback, replacement preservation, ffmpeg detach alignment, FastAPI, CLI, MCP, and the stale-full-project-save regression. Production-browser Playwright validation passed after fixes: hide/show lane, toggle-then-fast-import no longer erases the clip, native drag/drop imports at a nonzero musical drop position, 320×180 AAC/MP4 metadata is real, the floating monitor remains non-modal and visually advances with transport playback, Chrome decodeAudioData accepts the copied MP4 and exactly one embedded-audio AudioBufferSource is scheduled while the monitor stays muted (no double audio), lane movement and Ctrl+Z persist correctly, gain/fades survive reload, mixer volume/mute synchronize, replacement preserves start/duration/fades/gain, detach creates the aligned editable PCM clip and disables embedded scheduling, double-click reopens the monitor, and 1272px/1500px layouts remain usable with clean console/network after normal EventSource reconnect filtering. Evidence: `artifacts/e2e_screenshots/video_track_e2e/results.json`, `video-track-narrow.png`, `video-track-wide.png`, and focused test `tests/test_video_track_e2e.py`.

Important boundary: this validates a first vertical slice only. ACE does not document exact move/trim/reattach/export-inclusion/monitor internals; OpenACE labels move/replacement-preservation choices as interpretations and does not claim video-audio export inclusion or reattach parity.

## Iteration 270 — corrected lyrics to editable Vocal MIDI validation

Implemented and validated the corrected-lyrics conversion loop for arrangement/SVC audio clips. Focused tests prove user-corrected clip words are shifted into the exact visible crop and preferred without invoking a second ASR pass, out-of-crop corrections fall back to fresh ASR truthfully, and CLI/MCP provenance exposes `lyric_source=corrected_clip_words` with the corrected lyric on extracted notes. Production-browser QA verified editing `wrongASR` to `corrected`, direct conversion, exact note lyric propagation, provenance counts, reload persistence, arrangement-path availability, and clean layouts/console/network. QA found invisible success feedback and inconsistent direct-path undo semantics; both were corrected and independently retested: immediate in-card feedback appears, Undo/Ctrl+Z removes exactly the created track, redo/reload preserve it. Evidence: `artifacts/e2e_screenshots/svc_corrected_lyrics_qa/fix_retest_results.json` plus report/screenshots in that directory. Final validation: focused tests, production frontend build, independent browser retest, and the final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Iteration 267 — Local vocal Unison presets production QA

Implemented truthful local custom vocal-Unison presets as a bounded interpretation of the documented Voice Library Unison preset capability. A track's enabled Unison stack can be saved with validated name, tags, language, exact ordered voice rows/reference paths/gains, Offset, and Spread into persistent local `voices/unison_presets.json`. Presets can be listed, applied, renamed, and deleted without implying cloud synchronization; applying creates fresh editable row IDs, invalid application data rolls back without partially mutating the track, and deleting a preset leaves already configured tracks unchanged. FastAPI endpoints, CLI `unison-preset`, MCP atoms, SSE Voice Library refresh, and the Voice panel `Voice Library / Unison / local` UI expose the same semantics. The preset library remains visible when Unison is disabled so a user can reapply a preset after ACE-style disable clears the editable settings.

Focused backend tests covered validation boundaries, persistence, ordering/gain/offset/spread exactness, fresh row IDs, local storage scope, invalid-data rollback, API/CLI/MCP operations, and static frontend/API contracts. Production TypeScript build passed. Independent production-browser QA first verified exact two-row save/reload/apply with nondefault `25ms`/`0.75` and gains `0.8/1.2`; a focused retest then verified Ctrl+Z restore to the pre-apply state, redo of exact preset state, SSE rename visibility without reload, UI rename persistence, delete-without-track-mutation semantics, and normal/narrow layout with clean console/network. A final regression verified preset visibility while disabled, Apply from disabled state enabling/restoring exact settings with fresh row IDs, disabled-state save rejection without corruption, no overflow, and only the intentional validation response. Raw technical validation framing was subsequently reduced to readable UI error text. Evidence: `artifacts/e2e_screenshots/unison_preset_qa/` and `artifacts/e2e_screenshots/unison_preset_disabled_regression/`.

Transparency: ACE does not document the proprietary cloud/account preset synchronization behavior, exact serialized preset schema, numeric distributions, or internal unison renderer. OpenACE's preset implementation is deliberately local-only, and mixing remains the documented centered bounded approximation rather than proprietary parity.

Final validation: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0` after all implementation, documentation, UI, API, CLI, and MCP changes.

## Iteration 268 — Video Track conservative audio reattach

Implemented the documented Video Track audio reattach operation as a conservative truthful interpretation. Detached embedded audio can be folded back into the video only while the generated separated clip still exactly matches the video clip timing, fades, and gain; successful reattach removes the generated clip and the generated track when empty, clears linkage, and restores embedded playback/export mixing. If the separated clip was edited, reattach rejects without mutation rather than silently discarding user edits because ACE edge behavior is undocumented. FastAPI, CLI `video-track reattach-audio`, MCP `edit_video_track(..., "reattach-audio")`, and the Video lane Reattach control expose the same path.

Focused backend/API/CLI/MCP tests passed, including exact state restoration, edited-field rejection, and idempotent validation. Production-browser QA verified detach, unmodified reattach, generated clip/track removal, restored nonzero exported embedded audio (`RMS=0.15357`, `peak=0.22054`), edited start/gain rejection without mutation, and clean console/network. QA found narrow rejection text was truncated and technically framed; wrapping and readable-error formatting were fixed, and a focused retest verified the exact plain error in two lines at `298px` inside a `542px` lane with no overflow or mutation. Evidence: `artifacts/e2e_screenshots/video_reattach_qa/` and `artifacts/e2e_screenshots/video_reattach_error_retest/`.

## Iteration 271 — audio input channel production validation

- Production frontend build passed after implementing numeric per-track audio input channels, multichannel capture constraints, exact mono channel extraction, and live monitoring splitter routing.
- Focused static contract test passed: `tests/test_audio_input_channel_contract.py`.
- Automated production-browser E2E passed against the production build with Chrome fake stereo capture generated from real 440Hz/880Hz PCM: `tests/test_audio_input_channel_e2e.py`.
- Quantitative evidence: channel 1 dominant frequency 439.7957Hz in mono PCM, channel 2 dominant frequency 879.5913Hz in mono PCM, Auto retained both 440Hz and 880Hz power far above a 1200Hz control band, monitoring connect log contained exact `ChannelSplitterNode` output index 1 to a mono `ChannelMergerNode`, unavailable channel 3 produced visible monitoring and recording errors and no new clip, narrow mixer overflow was 0, and console/network failure arrays were empty.
- UI evidence is stored in `artifacts/e2e_screenshots/audio_input_channel_qa/` (`01_channel_persistence.png`, `02_unavailable_channel.png`, `03_narrow_layout.png`, `results.json`).
- Transparent browser limitation: channel counts cannot be enumerated before opening the input, and Chrome may downmix if echo cancellation/noise suppression/AGC remain enabled. Numeric capture therefore disables those processing constraints, requests an ideal channel count, validates the opened/captured stream, and hard-fails rather than silently substituting Auto. ACE does not document exact channel display/unavailable behavior; this numeric hard-fail behavior is an explicit OpenACE interpretation.

## Iteration 272 — vocal MIDI monitoring/input-mode production validation

Implemented durable validated `midi_monitor_enabled` (default true) and `midi_input_mode` (`monophonic` compatibility default / `polyphonic`) Track fields, exposed through the generic FastAPI/CLI/MCP update-track atom. Mixer vocal strips now expose a headphone Monitor Switch and Mono/Poly selector beside Web MIDI device/channel routing. Virtual keyboard and external Web MIDI note input produce a real synthesized audition tone when enabled; routing filters exact device/channel, and audibility follows volume/pan/mute/solo/master live. Mono uses explicit last-note-priority monitoring, Poly permits overlapping monitored tones, and recording remains monophonic in both modes because ACE documents monophonic vocal clips but not exact live-overlap semantics.

Focused backend/API/CLI/MCP/static contract tests passed (`tests/test_track_agent_operations.py`, `tests/test_midi_monitor_contract.py`). Production TypeScript build passed. Automated production-browser E2E passed against the production build in `tests/test_midi_input_routing_e2e.py`: monitoring default state, exact wrong-device/channel oscillator rejection, mono pitch-60 261.63Hz cutoff when pitch-62 293.66Hz starts, poly overlapping pitch-64/65 starts without premature pitch-64 stop, immediate Mono enforcement stopping the older overlapping tone while keeping the latest, virtual-keyboard toggle-off finalizing held notes, hardware disconnect stopping a sustained 440Hz monitored tone before hotplug reconnect, monitor-off silence with recording independence, mode Undo/Redo exactness, monitor/mode persistence across reload, unavailable-device display, filtered pitch-64/velocity-101 recording, zero narrow overflow, and empty console/network failure arrays. Evidence: `artifacts/e2e_screenshots/midi_input_routing_qa/results.json`, `04_midi_monitor_modes.png`, and `MIDI_INPUT_ROUTING_QA_REPORT.md`.

Truth boundary: ACE does not document the exact vocal monitoring timbre or live-overlap semantics. OpenACE explicitly uses a simple direct synthesized audition tone rather than fake AI-voice parity, does not route that tone through track inserts, and labels Mono/Poly behavior as an interpretation.

Final validation: focused tests, production frontend build, automated production-browser E2E, and `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

## Iteration 273 — General MIDI clip vertical-slice validation

Implemented a bounded truthful non-source/General MIDI clip slice: durable backend models/validation, FastAPI/CLI/MCP atoms, `+ MIDI` track creation, arrangement double-click clip creation/display/move/resize, a separate clip-local polyphonic editor with overlapped notes/move/resize/delete/velocity/name/disable/delete, transparent OpenACE piano-like playback approximation, MIDI export preserving polyphony/program data, and a `general_midi` import path that preserves simultaneous notes while leaving the existing vocal MIDI importer unchanged.

Focused backend/export/API/CLI/MCP tests passed (`tests/test_midi_clips.py`, `tests/test_interop.py`, `tests/test_midi_pitchbend.py`). Production TypeScript build passed. Automated production-browser E2E passed in `tests/test_general_midi_editor_e2e.py`: `+ MIDI`, double-click arrangement clip creation, separate editor opening, two simultaneous different-pitch notes persisted polyphonically, clip rename/disable/enable roundtrip, playback oscillator scheduling for two simultaneous notes, screenshot evidence `artifacts/e2e_screenshots/general_midi_qa/01_general_midi_editor.png`, and empty browser console errors.

Truth boundary: playback is an explicitly labeled OpenACE piano-like synthesized approximation, not ACE’s proprietary standard piano sample library. AI instruments, third-party plug-ins, undocumented MIDI clip conversion, clip copy/paste/fades, and audio-mixdown rendering of General MIDI remain absent.

## Iteration 274 — ACE-inspired visual alignment validation

Implemented a bounded screenshot-driven visual-alignment pass using official ACE canvas/UI references as direction, not as a pixel-perfect proprietary clone. The workstation chrome moved away from the prior blue-purple product theme toward neutral near-black/dark-gray surfaces; transport controls and global tempo/signature/chord lanes were compacted; arrangement audio and General MIDI clips now follow saturated track colors with contrast-aware labels/note miniatures/waveforms; General MIDI toolbar density was reduced; and canvas-first column widths plus responsive transport rules now keep 1400×900 and 1120×800 layouts free of horizontal overflow. The right inspector is now context-aware: selecting a non-source MIDI track hides vocal voice/render/lyric controls and instead shows truthful MIDI clip/note counts plus the explicit OpenACE piano-like playback limitation, while selecting a vocal track restores the complete voice workflow.

Manual screenshot inspection used real project content with a polyphonic General MIDI clip rather than only static code review. It confirmed the remaining structural gaps honestly: track headers are still independent cards rather than lane-aligned strips, the bottom editor remains always resident rather than opening only on clip double-click, ACE Studio 2.0's bottom floating toolbar is absent, and per-clip color overrides are not implemented.

Validation: production frontend build passed. New production-browser regression `tests/test_visual_alignment_e2e.py` passed at 1400×900 and 1120×800 with exact zero transport/right-panel/document overflow, lane heights `[43,42,46]`, correct MIDI-vs-vocal inspector switching, and clean browser consoles; evidence is `artifacts/e2e_screenshots/visual_alignment_qa/`. Focused regression batch passed for visual alignment, General MIDI editor, signature lane, tempo lane interactions, chord track, and transport tempo drag. Hardcoded arrangement/tempo test coordinates/colors were truthfully updated for the intentionally compacted lane and contrast-aware waveform rendering. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, `pytest-exit:0`).

## Iteration 275 — General MIDI export audio consistency validation

Closed the export-consistency hole in the non-source MIDI slice: audible General MIDI clips are no longer silently omitted from audio exports. The backend now deterministically renders the same explicitly labeled OpenACE approximation used by browser playback — triangle fundamental plus sine octave, velocity-dependent gain, attack/decay/release envelope, polyphonic overlap, nonlinear-tempo timing, visible clip-boundary clipping, and disabled-clip omission — into the normal track processing path. Master WAV exports, compressed master exports, and stem ZIPs therefore include MIDI notes through existing track insert effects plus static/automated volume/pan processing. Consolidation clip subsets explicitly do not pull in unrelated MIDI audio.

Validation: focused backend/export tests passed for simultaneous notes, pre-clip silence, audible attack-region audio, stem manifest/WAV inclusion, disabled-clip silence, MIDI file/API/CLI/MCP regressions, compressed export, consolidation isolation, and mixer-effect regressions. Production frontend build passed. Final full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, `pytest-exit:0`).

Truth boundary: this remains a transparent OpenACE piano-like approximation, not ACE's proprietary standard piano sample library, an AI instrument, or program-dependent General MIDI timbre synthesis.


## Iteration 276 — AI Instrument foundation validation

- Frontend production build passed after the instrument editor/inspector changes.
- Focused pytest `tests/test_ai_instruments.py` passed: catalog/program validation, fail-closed missing-runtime behavior, MIDI-DDSP subprocess contract through an isolated test executable, render-service adoption/fingerprinting, and FastAPI truth boundary/track creation validation.
- Focused production-browser pytest `tests/test_ai_instrument_e2e.py` passed: AI track creation, violin selector, labeled instrument editor, enabled Render instrument button, truth-boundary text, zero horizontal overflow, zero console errors. Evidence: `artifacts/e2e_screenshots/ai_instrument_qa/ai_instrument_context.png`.
- Full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0 after these changes. The subprocess test executable is an isolated orchestration fixture only; it is not production synthesis. Real MIDI-DDSP weight synthesis remains explicitly unvalidated until the heavyweight install/import/probe completes.


## Iteration 277 — real MIDI-DDSP probe and MIDI clip split/duplicate

- Manual Python-3.10 dependency-matrix probe succeeded after the stock resolver proved impractical: `midi_ddsp`/`ddsp` imported with TensorFlow 2.12.0, official URMP weights downloaded, and the upstream CLI synthesized a 3-note violin probe.
- Direct upstream CLI output evidence: `/tmp/midi_ddsp_real/out/probe/mix.wav`, 16000Hz, 40000 frames, peak 0.05823, RMS 0.012466.
- OpenACE adapter real-model probe passed: `/tmp/openace_midi_ddsp_real.wav`, 16000Hz, 48000 frames, peak 0.055634, RMS 0.013816. This is real MIDI-DDSP synthesis, not fixture audio.
- `scripts/verify_midi_ddsp.py` passed against the probe venv: 16000Hz, 40000 frames, peak 0.060303, RMS 0.013013. `scripts/setup_midi_ddsp.sh` now encodes the validated dependency matrix instead of the failing stock resolver path.
- Focused pytest `tests/test_midi_clips.py` passed for split/duplicate core and FastAPI atoms. Production-browser `tests/test_general_midi_editor_e2e.py` passed for Ctrl/⌘+E split contiguity/bounds and toolbar duplicate with zero console errors.
- Truth boundary unchanged: MIDI-DDSP is an Apache-2.0 open-model approximation, not ACE proprietary instrument parity. The official weights ZIP has no separate license file; OpenACE does not redistribute it in git.

## Iteration 280 — local instrument Unison presets

- Implemented truthful local custom AI-instrument Unison presets: save enabled layer/Offset/Spread snapshots with name/tags, apply/rename/delete, atomic JSON persistence, fresh layer ids on apply, FastAPI/CLI/MCP atoms, SSE refresh, and RenderPanel preset library UI.
- Focused API/CLI/MCP pytest passed, including save → rename → disable → apply exact violin/flute restoration → delete. Production-browser E2E covers saving a tagged preset, disabling Unison, scrolling to Apply, re-enabling exact two-layer state, and backend persistence.
- Truth boundary: presets are local user data only. ACE cloud/account synchronization and proprietary premade preset content are absent and not faked.

## Iteration 279 — open AI-instrument Unison rendering

- Implemented truthful documented instrument Unison editing: AI-instrument-only enable/disable with settings cleared on disable, seeded current instrument, add/update/duplicate/delete/reorder up to an explicit 8-layer bound, per-layer instrument/gain, and bounded 0–50ms Offset plus normalized Spread. Exact ACE ranges/distributions/internals are undocumented and are not claimed.
- Rendering now synthesizes each enabled layer independently through the real MIDI-DDSP backend, then mixes the actual layer PCM with the existing centered bounded Offset/Spread approximation. It does not use chorus/detune fakery. Exported layer MIDI uses the correct URMP program per layer; regression logs verified violin/flute/flute programs 40/73/73 in a three-layer fixture.
- Instrument render fingerprints now include unison enable/layers/gain/Offset/Spread without unstable row ids, so edits correctly stale prior renders.
- FastAPI/CLI/MCP atoms cover configure/add/update/duplicate/delete/reorder. Production-browser E2E verified enabling, adding a cello layer, truthful boundary text, reload persistence, zero horizontal overflow, and clean console; screenshot inspection confirms readable compact unison rows.
- Focused pytest `tests/test_ai_instruments.py` passed for editing validation, independent layer mixing, correct program routing, API/CLI/MCP atoms, and fingerprint invalidation. Full pytest suite exited 0 after this slice and the final post-icon-fix suite also exited 0. Independent production-browser QC additionally verified add/undo, real gain/Offset/Spread drags, duplicate/reorder/delete backend row ordering, reload persistence, truthful boundary text, controlled non-overlap behavior, narrow/wide overflow, and clean console/network; it caught an illegible duplicate icon, which was fixed with a CSS-rendered overlapping-squares icon and browser regression test rerun before final validation. Truth boundary: independent open MIDI-DDSP synthesis plus explicit OpenACE mixing approximation, not ACE proprietary Unison internals or cloud/premade preset parity.

## Iteration 278 — MIDI-DDSP monophonic truth enforcement

- Code inspection of upstream `mono_midi_to_note_sequence` confirmed that the exposed URMP synthesis path consumes one flattened monophonic note sequence. OpenACE therefore now detects overlapping visible MIDI events across AI-instrument clips and fails closed in both the render engine and job creation instead of silently merging/reordering notes.
- Focused pytest `tests/test_ai_instruments.py` passed for overlap detection plus engine/service rejection. The production-browser AI-instrument E2E now replaces notes with a controlled overlap, verifies FastAPI 422 contains the monophonic/overlap reason, and verifies the visible editor warning. Focused `tests/test_midi_clips.py` also passed for CLI/MCP split/duplicate atoms, explicit `--split-ticks`, and durable MCP delete persistence.
- Screenshot inspection exposed that the dense instrument toolbar pushed the truth/warning text off-canvas; the toolbar now wraps to a second status row instead of hiding truth text. Focused production-browser AI/General MIDI tests passed after the fix.
- `scripts/setup_midi_ddsp.sh` now chooses `python3.10` or validates that `python3` really is 3.10, then fails fast otherwise. It also pins the compatible Google/protobuf-era support packages needed by the validated matrix; residual `pip check` complaints are limited to upstream DDSP’s impossible legacy `numba<0.50`/missing `tflite-support` metadata and wheel’s newer packaging expectation, while real synthesis was rerun successfully after the support-pin probe.
- Independent production-browser subagent QC passed at 1400×900 and 1100×760: overlap warning/truth row visible, toolbar children non-overlapping, narrow wrapping visible, zero horizontal overflow, correct track/inspector counts, real Duplicate and Ctrl/⌘+E split behavior, and clean console/network. Evidence: `artifacts/e2e_screenshots/task251_instrument_editor_qc/results.json` plus the three sibling screenshots.
- Full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0 after these changes; unrelated generated artifact mutations were restored, while the intentional AI-instrument and General MIDI evidence screenshots remain updated.
- Truth boundary unchanged: MIDI-DDSP remains a 16kHz Apache-2.0 open-model approximation, not ACE proprietary instrument timbre/articulation parity.

## Iteration 281 — General MIDI arrangement fades and crossfades

Implemented truthful arrangement-level General MIDI clip fades and overlap crossfades. MIDI clips now persist nonnegative bounded `fade_in_ticks`/`fade_out_ticks`, expose them through existing FastAPI patch and CLI/MCP update atoms, render top-corner draggable fade handles on the arrangement canvas, shape browser monitor playback through per-note clip gain curves, and render the same linear edge fades into master/compressed/stem audio. Overlapping same-track MIDI clips now use explicit equal-power cosine/sine crossfades: frontend and backend implement matching interval/gain logic, overlap regions show a shaded band/curve/XF badge, browser playback applies the envelope, and export applies identical gain before track insert/mix processing. Disabled clips remain excluded. Split ownership is explicit interpretation: outer-edge fades remain on their respective outer clips while the new internal split boundary receives no artificial fade; ACE does not document this exact behavior. This is not claimed as ACE proprietary MIDI crossfade shaping or piano-sample behavior.

Validation: production frontend build passed. Focused pytest `tests/test_midi_clips.py` passed fade validation/rollback, split/duplicate fade semantics, exact crossfade midpoint/boundary math, backend constant-signal envelope positions, API patch persistence, and comparative master-export attenuation. New production-browser regression `tests/test_midi_arrangement_fade_e2e.py` passed top-corner fade dragging to exact `240/240` ticks, backend persistence across reload, zero horizontal overflow, real playback `setValueCurveAtTime` envelope activity beginning near zero and rising through the fade, clean console/network, and screenshot evidence at `artifacts/e2e_screenshots/midi_fade_qa/01_midi_fades_crossfade.png`. Screenshot inspection confirmed visible fade slopes/handles plus the overlap crossfade band on the arrangement lane; remaining arrangement-level copy/paste/type conversion gaps are unchanged. Independent production-browser QC confirmed exact persistence/undo/reload/playback curves and clean layout, then exposed two real defects: the XF badge collided with an incoming clip title, and coincident overlap handles made the lower outgoing clip unreachable. Both were fixed before final validation: the badge is centered inside sufficiently wide overlap bands, and coincident complementary handles now drag as one explicit paired crossfade handle (moving right increases the incoming fade while reducing the outgoing fade) rather than silently editing only the upper clip. Focused automated regression covers the exact 480/480 coincident case producing outgoing 240/incoming 720 after a half-beat right drag. QC evidence: `artifacts/e2e_screenshots/midi_crossfade_qc/`.

## Iteration 282 — General MIDI clipboard, conversion, and import placement

Implemented arrangement-level General MIDI clipboard and positioned import workflow. MIDI/AI-instrument arrangement context menus now support copy, paste at cursor, duplicate immediately after the clip, delete with normal project undo, disable/enable, and real `.mid` import as clip content at the clicked arrangement position. Paste creates fresh clip/note ids, preserves generic notes/fades/disabled state, and can convert a clip across non-source MIDI and AI-instrument track types. Direct arrangement dragging can also move a clip between those lane types while preserving clip identity, matching the documented ACE type-conversion path. This conversion is truthful but bounded: OpenACE MIDI clips currently carry no lyric/articulation payload, so there is no hidden type-specific data to strip; conversion into ACE-style vocal clips remains absent. Backend move/paste atoms are also exposed through FastAPI plus CLI/MCP and report whether source/target types differ.

Positioned MIDI-file import uses the existing real mido parser in General MIDI mode. Clip/note/fade positions scale by source-vs-destination PPQ. With a target MIDI/AI track, source clips merge onto that track; without one, one new MIDI track is created per source MIDI track. Imported tempo maps are deliberately not merged into an existing project, so destination tempo remains authoritative; exact ACE multi-track placement semantics are undocumented and this behavior is an explicit OpenACE interpretation.

Validation: production frontend build and TypeScript passed. Focused `tests/test_midi_clips.py` passed core paste conversion/fresh-id/fade preservation, PPQ-scaled placement, target merge and separate-track import behavior, FastAPI paste/import, CLI paste, MCP paste/import persistence. New production-browser `tests/test_midi_clip_clipboard_e2e.py` passed direct MIDI→AI drag conversion with preserved clip identity, copy → paste back onto a MIDI track at exact tick 1200, duplicate at 2160, delete/undo, positioned real `.mid` import, zero horizontal overflow, clean console/network, and screenshot evidence at `artifacts/e2e_screenshots/midi_clip_clipboard_qa/`. Independent browser QC additionally verified disable/enable, reload persistence, narrow/wide layout, and real two-note import; it exposed truncated context-menu labels in the prior two-column layout. The MIDI arrangement menu is now single-column, and defect retest passed with all labels fully readable. QC evidence: `artifacts/e2e_screenshots/midi_clipboard_qc/`, `artifacts/e2e_screenshots/midi_menu_visual_retest/`, and direct lane-drag conversion evidence in `artifacts/e2e_screenshots/midi_lane_drag_qc/`; undo/redo lane-selection reconciliation evidence is in `artifacts/e2e_screenshots/midi_lane_undo_selection_retest/`. Final validation after all fixes: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.

## Iteration 283 — Per-clip color overrides

Implemented documented ACE clip-color behavior for audio and MIDI clips: clips still follow their current track color by default, while arrangement right-click menus can assign an individual persistent #RRGGBB override or reset it with `Track`. Audio multi-selection color operations apply to the selected audio group; MIDI color operations apply to the clicked MIDI clip. Exact ACE picker/palette internals are undocumented, so the local six-color palette is an explicit bounded OpenACE interpretation rather than claimed proprietary UI parity. FastAPI `POST /clips/{clip_id}/color`, CLI `set-clip-color`, MCP `set_clip_color_tool`, and MIDI patch validation share the same #RRGGBB/reset semantics.

Validation: TypeScript and production build passed. `tests/test_clip_colors.py` passed audio/MIDI set-reset validation, invalid-color rejection/rollback, FastAPI/CLI/MCP atoms, and persistence. Production-browser `tests/test_clip_color_e2e.py` passed independent audio/MIDI overrides, undo/redo, reload persistence, MIDI reset, zero horizontal overflow, and clean console evidence at `artifacts/e2e_screenshots/clip_color_qa/`. Independent click-based browser QC passed override independence, reset, undo/redo, reload, menu readability, and layout/console cleanliness at `artifacts/e2e_screenshots/clip_color_qc/`. Final validation after model-level color validation: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.
## Iteration 284 — Chord Track arrangement workflow

Implemented arrangement-level chord-clip workflow rather than leaving clips fixed at creation time. Chord clips now drag horizontally with musical-grid snapping and preserve all chord events/loop repetitions; overlap targets are refused without corrupting the prior valid position. The lane context menu supports Copy chord clip, Paste chord clip here, Duplicate chord clip immediately after the looped end, and Delete chord clip. Copy/paste/duplicate are deep copies with fresh clip/chord IDs, overlap paste fails visibly without creating partial state, and the menu closes on that failure. Backend `move_chord_clip`/`duplicate_chord_clip` validate non-overlap atomically and are exposed through FastAPI plus CLI `chord-track move|duplicate` and MCP `edit_chord_track` operations. ACE documents general clip editing but not chord-specific drag/clipboard micro-details; OpenACE therefore labels grid snapping, duplicate-at-end, and non-overlap behavior as bounded interpretations rather than proprietary parity.

Validation: production TypeScript build passed. Focused `tests/test_chord_track.py` passed core move/duplicate fresh-ID/overlap-rollback behavior plus FastAPI/CLI/MCP atoms. New production-browser `tests/test_chord_arrangement_e2e.py` passed exact one-measure drag movement, move undo/redo, overlap paste rejection with menu dismissal, duplicate positioning/fresh IDs, paste/delete undo/redo, reload persistence, zero horizontal overflow, clean console, and screenshot evidence at `artifacts/e2e_screenshots/chord_arrangement_qa/`. Independent production-browser QC passed move/overlap constraint/copy/paste/duplicate/delete/undo/redo/reload/menu/layout behavior and exposed one minor stale-menu defect on failed overlap paste; the defect was fixed and regression-covered. QC evidence: `artifacts/e2e_screenshots/chord_arrangement_qc/`. Final validation after all fixes: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.

## Iteration 285 — partial-range arrangement clip selection

Focused validation after final fixes: `tests/test_partial_clips.py` and `tests/test_partial_range_arrangement_e2e.py` passed together with exit 0. Browser evidence covers persistent range shading, split/copy/paste/delete geometry, stale-menu regression, undo/redo, reload persistence, and zero horizontal overflow in `artifacts/e2e_screenshots/partial_range_arrangement_qa/`. Independent production-browser QC confirmed the same semantics plus ordinary title-drag/right-click regressions and found two defects: stale range actions after split and cramped/clipped menu layout. Both were fixed (range clears after split; range-aware menu becomes readable single-column) and covered by the automated browser regression. Partial-range move was then implemented and independently QC-passed: dragging inside the selection splits/moves exact audio/MIDI portions, remaps selection, supports copy/delete after move, and persists through undo/redo/reload. A minor overlap-title collision found in that round was fixed with dark ellipsized title strips and retested green. QC evidence: `artifacts/e2e_screenshots/partial_range_independent_qc/`, `artifacts/e2e_screenshots/partial_range_move_qc/`, and `artifacts/e2e_screenshots/partial_range_title_retest/`; recordings: `/home/ubuntu/screencasts/partial-range-independent-qc/partial-range-independent-qc-edited.mp4`, `/home/ubuntu/screencasts/partial-range-move-qc/partial-range-move-qc-edited.mp4`, `/home/ubuntu/screencasts/partial-range-title-retest/partial-range-title-retest-edited.mp4`.

Truth boundaries: half-open tick ranges, note clipping at boundaries, and no interior artificial fades are explicit interpretations because ACE does not publish microdetails. Horizontal dragging of partial selections is implemented; vertical/cross-track partial movement remains undocumented and unclaimed. Final validation after move/backend atoms/title-strip fixes: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.

### Iteration 285 final documented-range semantics (2026-12-01)

- Added title-bar whole-clip selection, title-only partial movement initiation, duplicate selected part, activate/deactivate selected part, cursor affordance, and backend/API/CLI/MCP range-disabled atoms.
- Focused `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests/test_partial_clips.py tests/test_partial_range_arrangement_e2e.py` completed with captured exit code 0 after these additions.
- Production-browser E2E covers whole-clip title click, partial copy/paste/move/delete, duplicate placement, deactivate split state, undo, reload persistence, and clean console.
- A final independent browser-QC handoff was attempted, but the persistent testing agent reported context exhaustion before executing runtime coverage; this limitation is recorded rather than misrepresented as independent verification.
- Final validation after all task258 semantics/docs/tests: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

## Iteration 286 — General MIDI controller lanes

Production TypeScript build passed. Focused backend tests passed validation/rollback, exact split interpolation, duplicate fresh IDs, partial-piece controller copying, MIDI file control-change/pitchwheel roundtrip, FastAPI/CLI/MCP atoms, and measurable pitch-bend export differences. Production-browser `tests/test_general_midi_editor_e2e.py` passed Pitch Bend double-click/drag persistence, Other CC64 pencil drawing, split/duplicate regressions, playback oscillator scheduling, zero console errors, and screenshot evidence at `artifacts/e2e_screenshots/general_midi_qa/01_general_midi_editor.png`. Screenshot-driven inspection exposed a real viewport layout defect (controller lane clipped by `height:100%` editor layout); the flex layout fix was applied and browser-retested.

Independent browser QC for the General MIDI controller lanes is archived under `artifacts/e2e_screenshots/task259_controller_lanes_qc/`; it caught rapid undo coalescing and vertically culled velocity bars. Both defects were fixed and independently retested in `artifacts/e2e_screenshots/task259_defect_retest/`, with the defect-retest recording at `/home/ubuntu/screencasts/task259-defect-retest/task259-defect-retest-edited.mp4` on the validation VM.
- Final validation after all task259 controller semantics/docs/QC fixes: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

## Iteration 287 — Polyphonic AI-instrument voice lanes

Production TypeScript build passed. Focused `tests/test_ai_instruments.py` passed deterministic greedy lane partitioning, per-lane monophonic invariants, one MIDI-DDSP subprocess invocation carrying two independent same-program parts with `2|1` note distribution, nonzero rendered audio, and render-job creation for an overlapping instrument track. Production-browser `tests/test_ai_instrument_e2e.py` passed with the revised truthful overlap copy, clean console, layout evidence, and confirmation that missing MIDI-DDSP installation rather than note overlap is the remaining render blocker in the uninstalled fixture environment. Independent browser QC artifacts are archived under `artifacts/e2e_screenshots/task260_overlap_voice_lanes_qc/`; it verified overlap editing/undo/redo/reload, Unison persistence, missing-backend-only render failure, wide/narrow layout, and capture-only generated MIDI containing three monophonic same-program voice-lane parts.
- Final validation after all task260 voice-lane implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

## Iteration 288 — Broad creative-loop audit repairs

Independent broad creative-loop audit artifacts are under `artifacts/e2e_screenshots/broad_creative_loop_audit/`; the fixture-backed loop covered editing, expression, reference upload, vocal render, Vocal2BGM, repaint, SVC, reload, eleven export endpoints, and CLI MIDI export. It found five real UX defects. Fixes for invalid-language lyric state poisoning, stale save banners, phoneme-label spill, and misleading non-vocal track metadata were implemented and independently retested; final evidence is under `artifacts/e2e_screenshots/broad_defect_retest/` and `artifacts/e2e_screenshots/lyric_warning_final_retest/`. Production build/TypeScript passed and focused production-browser piano-roll/track-operation tests passed. Piano-roll toolbar crowding at 1400px remains documented in `KNOWN_ISSUES.md`.
- Final validation after all task261 audit repairs/docs: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

## Iteration 289 — Piano-roll responsive toolbars

Implemented and browser-verified the documented 1400px piano-roll toolbar repair. The editor toolbar now wraps into compact rows with zero horizontal overflow, compressed `Lang`/`Scale` copy, and a bounded shortcut tooltip instead of a layout-breaking inline cheat sheet. Independent narrow-layout QC exposed an adjacent automation-header clipping defect; that header now wraps parameter tabs and Brush/Line/Erase controls as well.

Validation: production TypeScript/build passed. Focused `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests/test_piano_roll_e2e.py` passed with quantitative assertions that `.editor-toolbar` and `.automation-header` have no horizontal overflow at 1400px/1100px and that Lyrics/Grid/Line/Erase remain visible. Independent production-browser QC first confirmed the editor repair and exposed the automation defect (`artifacts/e2e_screenshots/task262_toolbar_overflow_qc/`); after the fix it measured zero overflow/control overlap at 1100×813 and 1400×813, verified tool switching, lyrics panel, grid selection, zoom/row sliders, note creation, Dynamic brush automation creation (`0 → 9` points), and usable piano/automation canvases (`artifacts/e2e_screenshots/task262_automation_wrap_retest/`). Independent recording: `/home/ubuntu/screencasts/task262-automation-wrap-retest/task262-automation-wrap-retest-edited.mp4`. Final validation after implementation/docs: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Remaining truth boundary: this is not ACE Studio 2.0 floating-toolbar parity; it is a truthful responsive compact-row repair. Very short/small windows still have limited piano-roll canvas height because controls remain visible rather than clipped.

## Iteration 290 — MusicXML project import

Implemented and browser-verified score-partwise MusicXML/`.mxl` project import through the visible `Import MIDI/XML` control, `/api/import/musicxml`, CLI `import-musicxml`, and MCP `import_musicxml_project`. Lyric parts become language-inferred vocal tracks with merged ties and monophonic overlap conversion; instrumental parts become polyphonic General MIDI clips with program/channel metadata; tempo and time-signature maps import.

Validation: focused `tests/test_musicxml_import.py` passed uncompressed/compressed import, tie merging, chords, multi-voice backup positions, tempo/signature extraction, forced vocal/MIDI modes, unsupported score-timewise/grace/empty-input errors, API/CLI/MCP atoms, and HTTP 200 unmodified save roundtrip. Production TypeScript/build passed. Independent browser QC (`artifacts/e2e_screenshots/task263_musicxml_import_qc/`) verified correct import but caught two real defects: Latin lyrics initially created a save-invalid Mandarin vocal track and imported notes were initially offscreen. Fixes added deterministic lyric-script language inference and one-time vertical note framing in vocal/General MIDI editors. Independent retest passed initial vocal/chord visibility, no mismatch markers, HTTP 200 save roundtrip, reload persistence, zero console/network errors, and zero horizontal overflow (`artifacts/e2e_screenshots/task263_musicxml_retest/`; recording `/home/ubuntu/screencasts/task263-musicxml-defect-retest/task263-musicxml-defect-retest-edited.mp4`).

Final validation after implementation/docs: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Remaining truth boundary: this is notation-data import, not engraving/notation rendering. Unsupported structural musical cases fail explicitly rather than silently becoming wrong notes.

## Task264 — UtaFormatix UFDATA interoperability

Implemented public-schema `.ufdata` (`formatVersion` 1) vocal-score import/export across UI, FastAPI, CLI, and MCP. Import restores multi-track notes/lyrics, strict phoneme symbols, tempo and measure-addressed signature maps, and relative/absolute stepped pitch automation; untimed Ufdata phonemes are explicitly re-timed with OpenACE beat-anchored manual-override rules and invalid inventories fail closed. Export supports lyrics/phonemes inclusion switches and optional multi-track merge. Backend step-pitch semantics, generic envelope evaluation, and frontend canvas rendering now agree: step automation holds plateaus and jumps at transition ticks instead of drawing false linear ramps.

Validation: focused tests cover import note/phoneme/tempo/signature restoration, exact step-transition values, absolute/null pitch handling, overlap-to-sustain conversion, validation failures, lossless stepped-pitch roundtrip, lyrics/phonemes off, merged-track export, linear-pitch omission, API import/export/options/reload roundtrip, CLI import/export/options, and MCP import/export/options. Independent visible-Chrome production-build QA imported `/tmp/sample.ufdata`, verified two English vocal tracks, framed notes, inline phonemes, clean lyric editing, reload persistence, export controls without overlap/overflow at 1400px and 1100px, and real browser downloads. The default download preserved both tracks, exact notes/lyrics/phonemes, pitch, tempo, and signatures; merged download produced one track with blank lyrics/null phonemes. Initial QA caught stepped pitch rendering as diagonal slopes; after the canvas fix, focused retest measured flat cyan plateaus (`y=734` then `y=732`) with vertical transitions and confirmed ordinary linear Dynamic automation still renders as a continuous diagonal. Evidence: `artifacts/e2e_screenshots/task264_ufdata_import_export_qc/` and `artifacts/e2e_screenshots/task264_ufdata_step_retest/`. Full automated suite passed (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0). Frontend production build passed.

## Task265 — Real OpenUtau UFDATA host validation

Validated `artifacts/e2e_screenshots/task264_ufdata_import_export_qc/browser_default.ufdata` in the installed real OpenUtau 0.1.576 GUI rather than relying on schema inspection alone. The host opened the file successfully and visibly loaded the 96→120 tempo map, 4/4 plus bar-2 3/4 signature map, Lead/Harmony parts, correct note pitches/durations, and English lyrics. This confirms structural interoperability of the OpenACE writer. The same host validation exposed lossy host behavior: an extra empty `Track1`, UFDATA track names becoming part names rather than host track names, no project-name preservation, no imported phoneme preservation, no `UfTrack.pitch` consumption, and no UFDATA export writer. Forcing a `.ufdata` filename in Save As wrote USTX YAML, captured as `openutau_host_save_as_mislabeled.ustx`; this is explicitly classified as an installed-host limitation, not an OpenACE schema defect. Evidence: `artifacts/e2e_screenshots/task265_openutau_ufdata_host/` plus recording `/home/ubuntu/screencasts/task265-openutau-ufdata-host/task265-openutau-ufdata-host-edited.mp4`. No implementation code changed in this validation round; the task264 full automated suite remains the current implementation validation (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, exit 0).

## Task266 — Collapsible ACE-style Clip Editor structure

Implemented a bounded structural slice of the documented ACE Clip Editor workflow: a persistent thin Clip Editor toggle can hide the bottom vocal/General MIDI editor, the arrangement vertically expands into the reclaimed space instead of leaving a blank region, and the visibility choice survives reload. Double-clicking a vocal contiguous-note pseudo-clip reopens the vocal piano roll plus automation editor; double-clicking an existing MIDI clip (or creating one) reopens the correct clip-local General MIDI editor. Vocal double-click hit detection reuses the same contiguous-note grouping as arrangement pseudo-clip rendering.

Validation: TypeScript and production build passed. New automated production-browser regression `tests/test_clip_editor_structure_e2e.py` passed default visibility, hide/expand, reload persistence, vocal reopen, MIDI reopen, and console cleanliness. Independent visible-browser QC under `artifacts/e2e_screenshots/task266_clip_editor_structure_qc/` passed all checks, measured arrangement expansion from 132px to 614px at both 1400px and 1100px widths, verified correct vocal/MIDI editor restoration, and found zero console/network errors or horizontal overflow. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: this is not yet ACE's full unified Clip Editor. Editor visibility defaults to visible for workflow continuity because ACE startup/session visibility is undocumented; vocal pseudo-clips remain derived contiguous-note groups rather than durable vocal clip objects; audio editing remains arrangement-embedded rather than switching into a unified bottom editor; playhead-positioned clip switching is absent; lane-aligned track headers and ACE Studio 2.0 floating-toolbar structure remain open.


## Task267 — Transport Import menu and density repair

Implemented a consolidated transport `Import` menu replacing three separate always-visible import buttons. The menu exposes MIDI/MusicXML, USTX/UFDATA, and audio transcription as real file-picker actions using the existing import handlers, clears inputs after selection so the same file can be chosen again, supports Escape/backdrop close, and moves to the transport's right edge. At 1350–1500px, responsive CSS restores readable New/Projects/Loop/Follow/Metro/Import labels where space permits; narrower widths retain compact controls. This is an OpenACE professional-workspace organization improvement, not a claim of exact undocumented ACE menu parity.

Validation: TypeScript and production build passed. New `tests/test_transport_import_menu_e2e.py` passed quantitative zero-overflow assertions, readable-label width checks, visible-hit testing of the first menu item, real file-chooser wiring, actual MIDI import, narrow popover bounds, Escape close, and console cleanliness. Independent visible-browser QC initially caught a high-severity popover clipping defect hidden from DOM-only tests; the fixed-position/z-index repair was retested and passed. Final evidence under `artifacts/e2e_screenshots/task267_import_menu_qc/` shows readable popovers at 1400/1100px, successful visible MusicXML import, and zero transport/document horizontal overflow at 1400/1300/1100px. Final validation after implementation/docs/QC repair: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundary: the underlying Import menu is an OpenACE organizational control rather than documented ACE File-menu parity. ACE transport structure/menu placement remains only partially replicated; project selection/manager density, lane-aligned track headers, and ACE Studio 2.0 floating-toolbar structure remain open.

## Task268 — Lane-aligned ACE-style track headers

Implemented compact 34px lane-pitch track headers aligned one-to-one with arrangement rows. Rows now expose track index, type icon, editable name, always-visible mute triangle, hover/focus solo/fx controls, and a compact operations button; volume/pan and OpenUtau singer/phonemizer metadata moved into the track context menu. `fx` opens the mixer. Vertical synchronization uses a transform-mirrored inner lane plus wheel forwarding into the arrangement because native independent scrolling cannot keep rows aligned when the left pane has no matching scroll range.

Validation: TypeScript and production build passed. New `tests/test_track_header_alignment_e2e.py` passed exact 34px heights for six tracks, row-center error ≤1px, zero document overflow, exact `translateY(-scrollTop)` synchronization, wheel forwarding, mute/solo backend persistence, mixer opening, and context-menu volume persistence. Existing `tests/test_track_operations_e2e.py` also passed after the structural redesign. Independent visible-browser QC under `artifacts/e2e_screenshots/task268_track_header_alignment_qc/` passed initial/collapsed-editor alignment, ten-track duplication alignment, scroll synchronization, hidden-control hit-testing, mute/solo/fx, rename persistence, volume/pan/OpenUtau persistence, multi-select duplicate, and wide/narrow zero-overflow checks. QC exposed only cosmetic long-name truncation when active mute/solo controls consume width; post-QC compact control sizing and a slightly wider 206px track column reduced that crowding while preserving the compact canvas-first layout. Post-QC hardening also preserved track-level keyboard shortcuts and context menus: clicking a compact name selects the track without capturing text-editing focus, while Rename remains available through the context menu/shortcut. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: this is a structural approximation informed by documented ACE track-header controls, not pixel-perfect proprietary ACE parity. Exact ACE iconography, master/loudness/add-track chrome, and unified native scroll/container architecture remain absent; OpenACE uses a transform-synchronized independent lane. Long names can still truncate in the compact header, though controls remain reachable and the context menu remains available.

## Task269 — Loop-range MIDI/UFDATA score export

Implemented a truthful first score-range export slice for `.mid` and `.ufdata`. Because ACE documents only unspecified “selection” export and GitBook confirmed that exact selection/boundary rules are undocumented, OpenACE explicitly implements playback-loop range export as its own interpretation: half-open boundaries cut overlapping vocal notes, MIDI clips/notes, and controller curves; content shifts to tick zero; stepped tempo and measure-signature maps are reconstructed; audio/video/non-score content is omitted. UI loop mode now includes range query parameters only for MID/UFDATA plus existing audio/stem formats, while FastAPI, CLI `--start-ticks/--end-ticks`, and MCP `export_project` expose the same atoms.

Validation: Python compile, TypeScript, production build passed. New `tests/test_score_range_export.py` passed exact vocal/MIDI boundary cutting, controller interpolation, zero shifting, stepped tempo/signature reconstruction, MIDI event ordering, UFDATA notes/tempo, API validation, CLI export, and MCP export. Independent visible-browser QC under `artifacts/e2e_screenshots/task269_score_range_export_qc/` imported a real MusicXML sample, drew a 480–1200 loop, verified full-vs-loop href behavior, captured real browser downloads, and parsed correct cut/zero-shifted MIDI/UFDATA notes with 96 BPM/4-4 reconstruction and preserved UFDATA lyric/phoneme data. Layout remained readable with zero overflow at 1400/1100px. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: this is loop-range export, not exact ACE selection export. Arrangement-selection export, selected-track filtering, exact ACE edge semantics, partial vocal phoneme retiming, and continuous automation/ramp preservation remain open rather than faked.


## Task270 — Arrangement-selection score export

Implementation: arrangement marquee selections now include overlapping vocal score rows, expose direct context-menu MID/UFDATA downloads, and lift into the Export panel as an arrangement-selection mode with UFDATA lyric/phoneme/merge controls. API/CLI/MCP support selected-track filtering (`track_ids` / `--track-ids`) with explicit unknown-id, no-range, and wrong-format failures.

Validation: Python compile, TypeScript, production build passed. Focused backend/API/CLI/MCP tests passed selected-track filtering and validation paths. Production-browser evidence under `artifacts/e2e_screenshots/arrangement_score_export_qa/` verifies marquee selection, direct UFDATA download content (`Lead Vocal` note 240–960 after zero shifting), Export panel arrangement-mode hrefs, and selected track ids. Independent visible-browser QC passed functional export/layout checks and caught one medium visual defect: vocal-only selections had no visible lane highlight. A vocal-score overlay repair plus pixel regression coverage fixed that defect. Final validation after implementation/docs/QC repair: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0. One interim full-suite failure was a backward-compatible test namespace missing the new optional CLI `track_ids` attribute; the CLI was hardened with `getattr`, focused regression passed, and the rerun full suite passed.

Truth boundaries: this is an explicit OpenACE interpretation because ACE documents only unspecified selection export. Vocal note groups remain pseudo-clips; exact vertical-row semantics, ACE boundary conventions, partial phoneme retiming, continuous automation/ramp preservation, and cross-track partial-range movement remain unclaimed.


## Task271 — Truthful vocal arrangement range workflow

Implemented vocal-score editing for arrangement marquee ranges. Copy stores zero-based note fragments; paste inserts them into vocal tracks with fresh IDs and explicit overlap rejection; split/delete use the same truth-preserving note-boundary splitter as the piano roll; backend/API/CLI/MCP additionally expose horizontal move atoms. Mutations merge backend vocal truth with existing audio/MIDI local range edits inside one undo transaction. Interior right-hand pieces become `-` continuations when phonemes exist; unsupported vibrato transitions fail loudly rather than inventing timing.

Validation: focused `tests/test_vocal_arrangement_range.py` passed exact geometry/collision/API/CLI/MCP behavior. TypeScript and frontend production build passed. `tests/test_vocal_arrangement_range_e2e.py` passed in a real production browser: visible marquee selection, overlap paste rejection with nonmutation, valid paste at 1920, exact split result `(240,720,你)/(960,240,-)/(1200,480,好)`, exact delete result `(960,240,-)/(1200,480,好)`, single-step undo restoration, and clean console. Evidence: `artifacts/e2e_screenshots/vocal_arrangement_range_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task271_vocal_arrangement_range_qc/` additionally passed reload persistence and readable zero-overflow menus at 1400/1100px, with no blocking defects. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: vocal groups remain pseudo-clips derived from contiguous notes, not durable proprietary ACE vocal clip objects. UI drag movement of vocal ranges is still absent even though backend/API/CLI/MCP move atoms exist. Clipboard state is in-memory only. Exact ACE edge inclusivity, vertical/cross-track semantics, continuous automation handling, and proprietary vocal clip internals remain undocumented/unclaimed.


## Task272 — Vocal arrangement range drag movement

Implemented horizontal dragging for one vocal-only arrangement marquee range. The interaction shows a dashed snapped ghost while the mouse is held, performs no optimistic note mutation, validates boundary splitting on release, invokes the backend collision-checked move atom, merges returned truthful notes in one undo transaction, and reselects the moved range. Collisions leave the backend unchanged and show a visible error; far-left movement clamps at zero; mixed or multi-vocal ranges fail explicitly instead of silently dragging whole notes.

Validation: TypeScript and production build passed. `tests/test_vocal_arrangement_range_e2e.py::test_vocal_arrangement_range_drag_move_browser` passed in a real production browser: collision rejection/nonmutation, valid move geometry `(0,720,你)/(1200,240,-)/(1440,480,好)`, single-step Undo restoration, reload persistence, and held-drag ghost screenshots. Evidence: `artifacts/e2e_screenshots/vocal_arrangement_range_move_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task272_vocal_range_move_qc/` additionally passed click-without-move nonmutation, zero clamping, multi-vocal boundary rejection, reload persistence, and clean zero-overflow menus/layout at 1400/1100px. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: horizontal-only single-vocal-range movement is implemented. Mixed audio/MIDI/vocal movement, multi-vocal simultaneous movement, vertical/cross-track movement, exact proprietary ACE pointer zones/edge inclusivity, and durable ACE vocal clip objects remain unclaimed.


## Task273 — Atomic multi-vocal arrangement range movement

Implemented simultaneous horizontal dragging for vocal-only marquee selections spanning multiple vocal tracks. Core `move_vocal_note_ranges` validates all lanes on a deep copy before mutating any real lane, rejects duplicates/non-vocal tracks, applies one group-wide zero clamp, and returns per-track results. FastAPI/CLI/MCP expose the multi-track atom. The arrangement UI draws per-row ghost previews, calls the atomic endpoint once, merges all lanes in one undo transaction, and keeps mixed audio/MIDI+vocal movement as an explicit unsupported boundary.

Validation: focused backend/API/CLI/MCP tests passed group clamping, collision atomicity/nonmutation, duplicate validation, and exact geometry. TypeScript and production build passed. `tests/test_vocal_arrangement_range_e2e.py::test_multi_vocal_arrangement_range_drag_move_browser` passed collision nonmutation across lanes, group-wide far-left clamping, exact simultaneous move geometry, one-step Undo, and reload persistence. Evidence: `artifacts/e2e_screenshots/multi_vocal_range_move_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task273_multi_vocal_range_move_qc/` additionally passed click-without-move nonmutation, single-vocal regression, mixed-selection boundary rejection, ghost visual quality, and zero-overflow menus/layout at 1400/1100px with no defects. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: horizontal-only vocal-only multi-track movement is implemented. Mixed-media partial-range movement, vertical/cross-track movement, exact proprietary ACE multi-track/edge internals, continuous automation handling, and durable ACE vocal clip objects remain unclaimed.


## Task274 — Atomic mixed arrangement range movement

Implemented horizontal dragging for marquee selections spanning audio/MIDI clips and vocal notes. The backend unified atom validates all lanes on a deep copy before copying validated lane contents back, preventing partial media mutation when a vocal collision occurs. FastAPI/CLI/MCP expose the mixed atom. The UI supports drag start from vocal pseudo-clip titles or media clip title rows, shows all-row ghost previews with a mixed-range label, avoids optimistic mutation for mixed selections, and commits/undoes the operation as one transaction.

Validation: focused backend/API/CLI/MCP tests passed atomic collision nonmutation, exact geometry, validation errors, and group clamping. TypeScript and production build passed. `tests/test_vocal_arrangement_range_e2e.py::test_mixed_arrangement_range_drag_move_browser` passed vocal-collision atomic rejection, shared group clamping, valid mixed movement across vocal/MIDI/audio lanes, one-step Undo, and reload persistence. Evidence: `artifacts/e2e_screenshots/mixed_arrangement_range_move_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task274_mixed_range_move_qc/` additionally passed media-row drag start, click-without-move nonmutation, pure multi-vocal/pure-media regressions, reload persistence, and zero-overflow menus/layout at 1400/1100px. QC's stale mixed ghost label defect was fixed and the focused browser test passed again. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: horizontal-only mixed movement is implemented. Vertical/cross-track movement, exact proprietary ACE internals, continuous automation handling, and durable ACE vocal clip objects remain unclaimed.


## Task275 — Truthful mixed arrangement range duplication

`Duplicate selected part` now includes vocal notes using the backend splitter/paste semantics, preserves range-relative vocal positions, prevalidates monophonic destination collisions before any media mutation, and commits successful mixed duplication in one undo transaction.

Validation: TypeScript/build passed. `tests/test_vocal_arrangement_range_e2e.py::test_mixed_arrangement_range_duplicate_browser` passed exact mixed geometry, collision nonmutation, Undo, and reload persistence. Evidence: `artifacts/e2e_screenshots/mixed_arrangement_range_duplicate_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task275_mixed_duplicate_qc/` passed vocal-only/pure-media regressions, relative gaps, atomic collision rejection, reload persistence, and 1400/1100px menus with no defects. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundary: resolved in Task276 by a single deep-copy-validated multi-vocal paste transaction.

## Task276 — Atomic multi-vocal paste transactions

Implemented a single server-side multi-vocal paste transaction for arrangement paste and, in that iteration, the vocal part of mixed duplication. `paste_vocal_note_ranges` validates unique vocal lanes and every paste on a deep project copy before copying validated notes back, eliminating the prior theoretical partial-mutation window in sequential per-track requests. FastAPI/CLI/MCP expose the atom, and arrangement paste/duplicate now use it once for multi-lane operations. Clipboard lane offsets are preserved relative to the earliest copied lane while the earliest content remains at the cursor. Undo infrastructure now uses timestamp-insensitive transaction comparison and recognizes local server-mutation SSE echoes, fixing the real browser-discovered no-op undo step after a rejected collision.

Validation: focused `tests/test_vocal_arrangement_range.py` passed exact atomic/nonmutation geometry plus API/CLI/MCP validation. TypeScript and production build passed. New production-browser `tests/test_vocal_arrangement_range_e2e.py::test_multi_vocal_range_paste_atomic_browser` passed valid multi-vocal paste geometry, collision atomicity, one-step Undo after collision, and reload persistence; evidence is under `artifacts/e2e_screenshots/multi_vocal_range_paste_qa/`. Independent visible-browser QC under `artifacts/e2e_screenshots/task276_atomic_vocal_paste_qc/` passed exact relative offsets/internal gaps, collision nonmutation, one-step Undo/Ctrl+Y, reload persistence, mixed duplicate and single-vocal regressions, and zero-overflow readable menus at 1400/1100px with no defects. Recording: `/home/ubuntu/screencasts/task276-atomic-vocal-paste-qc/task276-atomic-vocal-paste-qc-edited.mp4`. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: the atomic guarantee covers server-side multi-vocal paste and prevalidated mixed duplicate paths. Clipboard state is memory-only; durable ACE vocal clips, vertical/cross-track operations, continuous automation interactions, exact ACE paste placement/edge inclusivity, and proprietary ACE internals remain unclaimed.

## Task277 — Atomic mixed arrangement range duplication

Implemented a unified server-side arrangement-range duplicate transaction. `duplicate_arrangement_time_range` validates selected media/vocal lanes on a deep project copy, duplicates overlapping audio and MIDI/AI-instrument pieces with fresh IDs and accurate slice-local content, copies vocal fragments through the existing truthful boundary splitter/paste pipeline, preserves range-relative placement after the range end, and copies every validated lane back only after the mixed operation succeeds. FastAPI/CLI/MCP expose the atom. The arrangement UI now calls it once and uses authoritative returned piece IDs for selection remapping, eliminating the prior cross-layer window where vocals could be pasted without durable media duplication.

Validation: focused `tests/test_partial_clips.py` passed exact audio/MIDI/vocal geometry, fresh IDs, fade/offset/controller slicing, API/CLI/MCP exposure, validation errors, and repeated-collision nonmutation across every lane type. TypeScript and production build passed. Existing production-browser `tests/test_vocal_arrangement_range_e2e.py::test_mixed_arrangement_range_duplicate_browser` passed valid mixed duplicate geometry, duplicate-specific collision rejection, one-step Undo, and reload persistence. Independent visible-browser QC under `artifacts/e2e_screenshots/task277_mixed_duplicate_atomic_qc/` passed exact multi-lane geometry, unique backend IDs, repeated-collision atomicity, Undo/Ctrl+Y, reload persistence, vocal-only and pure-media regressions, zero-overflow readable menus at 1400/1100px, and visual inspection with no defects. Recording: `/home/ubuntu/screencasts/task277-mixed-duplicate-atomic-qc/task277-mixed-duplicate-atomic-qc-edited.mp4`. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: exact ACE duplicate placement/edge inclusivity is undocumented; range-end-plus-relative placement remains an explicit interpretation. Atomicity covers the implemented server-side range duplicate operation. Durable ACE vocal clip objects, vertical/cross-track movement, clipboard persistence, continuous automation interactions, and proprietary ACE internals remain unclaimed.

## Task278 — Atomic mixed arrangement range paste

Implemented unified server-side mixed arrangement paste. `paste_arrangement_time_range` accepts serialized copied audio pieces, MIDI clips, and zero-based vocal note fragments; normalizes the earliest copied item to the paste cursor while preserving all relative offsets; validates audio/MIDI/vocal target lane types; deep-copy-validates all payload and vocal monophonic collision constraints before copyback; preserves fades/disabled state/gain/warp metadata/controller curves; and freshens clip/note/controller IDs. FastAPI/CLI/MCP expose the atom. The arrangement UI now has one `Paste copied part at cursor` action, clears stale cross-type clipboard entries when a new direct copy is made, preserves single-MIDI menu-target conversion, restores mixed/multi-lane source lanes, and disables incompatible single-type targets with explanatory copy rather than showing a dead control.

Validation: focused `tests/test_partial_clips.py` passed exact paste geometry, fresh IDs, collision atomicity/nonmutation, malformed-input validation, earliest-content cursor normalization, and API/CLI/MCP persistence. TypeScript and production build passed. Focused production-browser suites `tests/test_vocal_arrangement_range_e2e.py`, `tests/test_partial_range_arrangement_e2e.py`, `tests/test_midi_clip_clipboard_e2e.py`, and `tests/test_arrangement_e2e.py` all passed after the workflow migration. New browser evidence under `artifacts/e2e_screenshots/mixed_arrangement_range_paste_qa/` verifies mixed geometry `(vocal 480/2160, MIDI 240/1920, audio 960/2640)`, one-step Undo/Ctrl+Y, repeated-collision atomic rejection, and reload persistence. Independent visible-browser QC under `artifacts/e2e_screenshots/task278_mixed_paste_atomic_qc/` found no defects: exact mixed spacing, fresh unique IDs, atomic repeated-paste rejection, Undo/Redo/reload, vocal-only cursor normalization, direct MIDI paste regression, disabled explanatory incompatible-lane control, and zero-overflow readable menus at 1400/1100px all passed. Recording: `/home/ubuntu/screencasts/task278-mixed-paste-atomic-qc/task278-mixed-paste-atomic-qc-edited.mp4`. Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0.

Truth boundaries: clipboard state is memory-only; exact ACE paste placement/edge inclusivity is undocumented, so earliest-content-at-cursor plus relative offsets is an explicit interpretation. Media overlap remains legal because OpenACE implements real crossfades; vocal overlap is still rejected. Durable ACE vocal clip objects, vertical/cross-track operations, continuous automation interactions, and proprietary ACE internals remain unclaimed.


## Iteration 287 — General MIDI controller-anchor marquee clipboard

Implemented and browser-verified bounded controller-anchor clipboard editing in the clip-local General MIDI editor. Select-tool marquee now selects anchors in the visible Pitch Bend/Modulation/other-CC lane and renders them gold. Copy/Ctrl+C preserves controller type, values, and zero-based relative spacing. Paste/Ctrl+V puts the earliest copied anchor at the playhead, assigns fresh IDs, selects the pasted anchors, and replaces existing anchors inside the pasted span. Delete removes selected anchors. Paste is disabled with exact explanatory titles when the copied lane differs, the playhead is outside the clip, or the copied range does not fit. These semantics are explicit OpenACE interpretations because ACE does not document controller clipboard internals.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Focused production-browser `tests/test_general_midi_editor_e2e.py` passed after correcting test geometry for the responsive wrapped toolbar and covering exact CC64 paste geometry, fresh IDs, repeated-paste replacement, Delete/Undo/Redo, and reload persistence; evidence includes `artifacts/e2e_screenshots/general_midi_qa/02_controller_anchor_paste.png` and `03_controller_anchor_paste_reloaded.png`. Independent visible-browser QC passed with no defects: exact pasted triples `(720,20),(840,90),(960,40)` and keyboard `(1200,20),(1320,90),(1440,40)`, repeat-paste non-accumulation, unique IDs, gold marquee/selection rendering, lane-mismatch/playhead-outside/fit disabled messages, Undo/Redo/Delete/reload persistence, and zero document/transport/editor overflow at 1400px and 1100px. Evidence: `artifacts/e2e_screenshots/task279_controller_clipboard_qc/`; recording on validation VM: `/home/ubuntu/screencasts/task279-controller-clipboard-qc-final/task279-controller-clipboard-qc-final-edited.mp4`.

Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0; unrelated generated artifact mutations were restored while intentional General MIDI/controller clipboard evidence remains.

Truth boundaries: clipboard state remains memory-only, only one controller lane is visible/editable at a time, pasted clipboard data must match the visible controller lane, simultaneous multi-lane editing is absent, and no proprietary ACE controller clipboard behavior is claimed.


## Iteration 288 — General MIDI controller-anchor group dragging

Implemented group dragging for marquee-selected General MIDI controller anchors. A drag on any selected anchor applies shared tick/value deltas to every selected anchor while preserving relative spacing and value intervals. Clamp calculation is group-aware: raw deltas are constrained by the group's minimum/maximum tick and value before application, so zero, clip-end, high, and low boundaries do not collapse anchors onto one another. Dragging an unselected anchor still selects and moves only that anchor.

Validation: TypeScript and production frontend build passed. Focused production-browser `tests/test_general_midi_editor_e2e.py` passed exact valid shared deltas, left-edge `(0,20),(120,90),(240,40)`, high-edge `(120,57),(240,127),(360,77)`, Undo restoration, copy/paste regression, fresh IDs, and reload persistence. Independent visible-browser QC first caught the per-anchor clamp-collapse defect, then retested the corrected implementation with no defects: valid exact drag, copy/paste after group selection, zero `(0,40),(120,80),(240,120)`, clip-end `(1680,40),(1800,80),(1920,120)`, high `(360,47),(480,87),(600,127)`, low `(360,0),(480,40),(600,80)`, Undo/Redo, single-anchor regression, reload persistence, and zero 1400/1100px overflow. A post-fix regression retest also passed the stale-request case: an unrelated project update no longer reopens a closed audio editor. Evidence: `artifacts/e2e_screenshots/task280_controller_group_drag_qc/`; corrected recording `/home/ubuntu/screencasts/task280-group-clamp-corrected/task280-group-clamp-corrected-edited.mp4`.

Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0; unrelated generated artifact mutations were restored while intentional controller group-drag evidence remains.

Truth boundaries: group movement is horizontal/vertical anchor editing in one visible controller lane, not simultaneous multi-lane editing or documented proprietary ACE parity. Collisions at shared clamp boundaries intentionally compress the available movement delta but never alter relative spacing/intervals.


## Iteration 289 — simultaneous General MIDI controller lanes

Implemented simultaneous controller-lane editing in the clip-local General MIDI editor. Up to three stacked lanes can be shown at once; each lane independently selects Velocity, Pitch Bend, Modulation, or another CC. Clicking a lane activates it and updates the toolbar. Controller drawing, double-click anchors, marquee selection, clipboard operations, group dragging, and velocity editing are routed by the lane where the gesture begins. The note editor height shrinks to accommodate the lanes, active lanes are visually highlighted, `Add lane` disables at three lanes, `Remove lane` removes the active lane, and the local lane layout persists across reload in `openace_midi_controller_lanes`.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production build passed. Focused production-browser `tests/test_general_midi_editor_e2e.py` passed both the existing controller clipboard/group-drag regression and a new simultaneous-lane test covering independent CC64/pitch-bend creation, edit isolation, lane activation, third-lane maximum/removal, curve persistence, and layout persistence. Evidence includes `artifacts/e2e_screenshots/general_midi_qa/04_simultaneous_controller_lanes.png` and `05_simultaneous_controller_lanes_reloaded.png`. Independent visible-browser QC passed with no defects: exact non-bottom CC64 group drag `(360,40),(480,80),(600,120)` while pitch bend remained `(120,-2000),(240,0),(360,2000)`, non-bottom copy/paste `(960,40),(1080,80),(1200,120)`, velocity edit `105→120` without CC64 mutation, add/remove/maximum behavior, reload persistence, resize geometry, zero console errors, and zero overflow at 1400/1100px. Evidence: `artifacts/e2e_screenshots/task281_multi_controller_lanes_qc/`; recording `/home/ubuntu/screencasts/task281-multi-controller-lanes-qc/task281-multi-controller-lanes-qc-edited.mp4`.

Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0; unrelated generated artifact mutations were restored while intentional simultaneous-lane evidence remains.

Truth boundaries: simultaneous lanes are an open-standard MIDI editing workflow, not proprietary ACE parity. Lane layout persistence is browser-local rather than project metadata; simultaneous multi-lane marquee selection and cross-lane clipboard reparsing remain absent.


## Task282 — Vertical vocal arrangement range movement

Implemented vertical/cross-lane dragging for vocal-only arrangement range selections. Dragging inside the selected pseudo-clip title area can now move the same half-open range horizontally and across vocal lanes in one atomic backend transaction. Vocal lanes are indexed among vocal tracks only, vertical movement clamps as a group, and extraction from all source lanes happens before insertion into targets so simultaneous lane-to-lane movement is valid. The existing truthful boundary splitter preserves lyric/phoneme/pitch/vibrato continuation data. Collisions reject without partial writes. API/CLI/MCP expose the operation through optional `track_delta` / `--track-delta`.

Validation: TypeScript and production build passed. Focused `tests/test_vocal_arrangement_range.py` passed, including API/CLI/MCP coverage, single-lane cross-track movement, vertical clamp, atomic collision rollback, and multi-source extraction ordering. Production-browser `test_vertical_vocal_arrangement_range_drag_move_browser` passed valid simultaneous horizontal+vertical movement, exact source continuation geometry, undo, repeat, reload persistence, and zero console errors. Independent visible-browser QC passed cross-track geometry, ghost target lane, collision atomicity, undo/redo/reload, mixed vocal+MIDI vertical no-op boundary, zero document/transport overflow at 1400/1100px, and fresh-backend two-source lane-to-lane movement. Evidence: `artifacts/e2e_screenshots/vertical_vocal_range_move_qa/`, `artifacts/e2e_screenshots/task282_vertical_vocal_move_qc/`, and `artifacts/e2e_screenshots/task282_vertical_multi_move_fix_qc/`.


Final validation after implementation/docs/QC: full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured exit code 0; unrelated generated artifact mutations were restored while intentional vertical-range evidence remains.


## Task283 — Mixed cross-track arrangement range movement

Implemented simultaneous horizontal and vertical movement for vocal-inclusive mixed arrangement marquee ranges. The unified backend transaction now accepts an optional vertical component and maps each content family through compatible compressed lanes: audio pieces among audio/accompaniment lanes, MIDI pieces among MIDI/AI-instrument lanes, and vocal notes among vocal lanes. Categories clamp independently, all source lanes are extracted before target insertion, and vocal destinations remain monophonic/collision-checked while media overlap stays legal for real crossfades. Same-lane selected audio+MIDI vertical movement rejects conservatively because one lane cannot truthfully map to two incompatible destination families. The arrangement UI renders type-aware ghosts, passes the vertical delta for mixed selections, merges target lanes from authoritative backend results, and treats fully clamped vertical-only boundary drags as no-ops so they do not split/reinsert content. API/CLI/MCP expose `track_delta` / `--track-delta`.

Validation: TypeScript and production build passed. Focused `tests/test_partial_clips.py` passed type-specific lane mapping, exact fragmented geometry, independent clamping, same-lane hybrid rejection, API/CLI/MCP atoms, and atomic collision rollback. Production-browser `tests/test_vocal_arrangement_range_e2e.py::test_vertical_mixed_arrangement_range_drag_move_browser` passed correct type-compatible ghosts, exact backend geometry, Undo, repeat, reload persistence, and zero console errors; evidence is under `artifacts/e2e_screenshots/vertical_mixed_range_move_qa/`. Independent visible-browser QC passed vertical+horizontal movement, top/bottom clamp nonmutation, atomic target-vocal collision rejection, Undo/Redo/reload, horizontal-only mixed regression, vocal-only vertical regression, and zero document/transport overflow at 1400/1100px. Evidence: `artifacts/e2e_screenshots/task283_mixed_vertical_move_qc/`; recording `/home/ubuntu/screencasts/task283-mixed-vertical-move-qc/task283-mixed-vertical-move-qc-edited.mp4` on the validation VM.

Truth boundaries: compressed type-aware lane mapping and independent category clamping are explicit OpenACE semantics, not documented ACE parity. Exact proprietary ACE mixed-selection lane/edge semantics, durable vocal clip objects, clipboard persistence, continuous automation interactions, and precise physical-row-to-compressed-lane mapping remain unclaimed.


## Task284 — Media-only vertical arrangement range movement

Pure media-only partial arrangement ranges now use the unified backend move transaction rather than the older local horizontal-only path. Dragging an audio/MIDI-only marquee selection shows type-aware ghosts and, on release, calls the same atomic arrangement-range endpoint with optional vertical movement. Audio fragments move among audio/accompaniment lanes and MIDI fragments among MIDI/AI-instrument lanes; independent clamping, extraction-before-insertion, overlap-permitting media behavior, and one-step Undo match the mixed implementation.

Validation: TypeScript and production build passed. Focused `tests/test_partial_clips.py::test_vertical_media_only_arrangement_range_move_type_lanes` passed exact lane/fragment geometry. Production-browser `tests/test_partial_range_arrangement_e2e.py::test_vertical_media_only_range_drag_move_browser` passed correct target ghosts, exact backend geometry, Undo, repeat, reload persistence, and zero console errors; evidence is under `artifacts/e2e_screenshots/vertical_media_range_move_qa/`. The existing horizontal partial-range browser regression passed against the new backend path. Independent visible-browser QC passed click-without-move nonmutation, horizontal-only regression, vertical+horizontal movement through interleaved compatible lanes, Undo/Redo/reload, top/bottom clamp nonmutation, and zero document/transport overflow at 1400/1100px. Evidence: `artifacts/e2e_screenshots/task284_media_vertical_move_qc/`; recording `/home/ubuntu/screencasts/task284-media-vertical-final/task284-media-vertical-final-edited.mp4` on the validation VM.

Truth boundaries: compressed type-aware lane mapping is an explicit OpenACE interpretation, not documented ACE parity. Exact proprietary ACE media-only edge/lane semantics, precise physical-row-to-compressed-lane mapping, continuous automation interactions, and clipboard persistence remain unclaimed.


## Task285 — Contextual bottom Clip Editor

Implemented contextual bottom-editor structure. Vocal tracks show the piano roll/automation editor, MIDI/AI-instrument tracks show the General MIDI editor, and audio/accompaniment tracks no longer render a fake empty vocal piano roll. Selecting a non-score audio lane collapses the bottom editor so the arrangement expands, disables the Clip Editor toggle with an explicit explanatory title, and preserves the user's prior visibility state for when a vocal/MIDI lane is selected again. Audio clips continue to use the arrangement waveform clip editor.

Validation: TypeScript and production build passed. Focused production-browser `tests/test_clip_editor_structure_e2e.py` passed vocal hide/persist/reopen, MIDI reopen, audio contextual collapse, disabled explanatory toggle, arrangement height expansion, vocal restoration, and clean console behavior. Independent visible-browser QC passed initial vocal/MIDI switching, audio collapse with a measured 482px arrangement height gain, waveform-overlay regression, overlay close, vocal restoration, manual hide/show persistence, MIDI double-click reopen, reload persistence, zero console errors, and zero document/transport overflow at 1400/1100px. Evidence: `artifacts/e2e_screenshots/task285_contextual_editor_qc/`; recording `/home/ubuntu/screencasts/task285-contextual-editor-qc/task285-contextual-editor-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0` after updating the lane-alignment regression to select a vocal lane before compact-scroll assertions, matching the intentional audio-context collapse.

Truth boundaries: this is an explicit OpenACE contextual-editor workflow, not undocumented ACE parity. Audio editing remains arrangement-embedded rather than one unified bottom Clip Editor; durable vocal clip objects, playhead-positioned editor switching, and ACE Studio 2.0 floating toolbar structure remain absent.

## Task286 — Playback playhead rendering isolation

Moved arrangement and General MIDI transport playheads out of dense canvas paint effects into zero-width pointer-events-none overlay elements. The arrangement and MIDI canvases no longer depend on `playheadTicks`, so dense clips/notes are not repainted every playback animation frame; the visible playhead still updates at transport rate through a cheap transform.

Validation: TypeScript/production build passed. Focused production-browser tests passed `tests/test_performance_e2e.py`, `tests/test_general_midi_editor_e2e.py`, and `tests/test_clip_editor_structure_e2e.py`. The dense 3000-note DPR2 benchmark passed playback at 60.002fps with p95 16.8ms in the isolated post-fix run. Independent visible-browser QC passed smooth arrangement movement with evenly advancing sampled positions, exact ruler seek, loop/follow controls, pause stability, vocal piano-roll playback, MIDI overlay alignment/editing, marquee nonblocking, reload behavior, zero console errors, and zero overflow at 1400/1100px. Evidence: `artifacts/e2e_screenshots/task286_playhead_overlay_qc/`; recording `/home/ubuntu/screencasts/task286-playhead-overlay-qc/task286-playhead-overlay-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

## Task287 — Marker-line contextual Clip Editor switching

Implemented explicit-seek marker contextual switching. MIDI/AI bottom editors select the clip containing the current seek marker; explicit MIDI double-click selection wins only until the next actual seek, and continuous playback does not by itself switch clips at boundaries. Audio/accompaniment lanes keep the score editor collapsed, but the bottom toggle becomes an enabled Audio Editor action when the marker is on an audio clip; the existing waveform editor opens that clip and follows subsequent actual seeks while preserving explicit double-click opens in between.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Focused production-browser `tests/test_clip_editor_structure_e2e.py` passed after adding explicit MIDI precedence/invalidation coverage. Independent visible-browser QC first found a real defect where the marker clip incorrectly took precedence over explicit MIDI double-click; after fixing precedence and rerunning, the exact reproduction passed: marker-in-B + double-click-A opened A, and a different seek inside B returned to B. Audio explicit preservation/subsequent switching, playback non-switching, pause-anchor behavior, vocal regression, console cleanliness, and 1400/1100px no-overflow checks passed. Evidence: `artifacts/e2e_screenshots/task287_marker_editor_qc/`; retest recording `/home/ubuntu/screencasts/task287-marker-editor-retest/task287-marker-editor-retest-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundaries: this uses an explicit seek/transport-boundary anchor because ACE documentation does not specify playback-position automatic switching or overlapping-track winner selection. It is not a unified bottom audio Clip Editor; audio editing remains arrangement-embedded/floating.

## Task288 — Documented General MIDI multi-note editing

Implemented multi-note editing in the clip-local General MIDI/AI-instrument editor: marquee, ctrl additive, and shift ordered-range selection; collective movement with shared boundary/pitch clamps; shared-duration right-edge group resizing; note copy/cut/paste/duplicate/delete with fresh IDs; arrow/octave/duration shortcuts; V/B/E shortcuts; select-tool double-click creation; and explicit latest-copy focus separating note clipboard behavior from controller-anchor clipboard behavior.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Existing `tests/test_general_midi_editor_e2e.py` passed, proving controller-lane regression. New `tests/test_general_midi_note_editing_e2e.py` passed with exact paste tuples `(960,240,64,90)`/`(1200,240,62,96)`, unique IDs, undo/redo counts, arrow movement to `1080/1320`, shared duration `360`, boundary-clamped group drag to `0/240`, duplicate-after-range, reload persistence, no console errors, and zero horizontal overflow. Independent visible-browser QC passed with no defects, additionally covering ctrl additive selection, shift ordered-range selection, right-edge group resize to shared duration `480`, Shift+octave movement, V/B/E shortcuts, select-double-click creation `(1200,60,67,96)`, Ctrl+C/X/V/D, controller/note clipboard separation, and 1400/1100px layouts. Evidence: `artifacts/e2e_screenshots/task288_midi_note_editing_qc/`; recording `/home/ubuntu/screencasts/task288-midi-note-editing-qc/task288-midi-note-editing-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundaries: exact proprietary ACE internal clipboard/ordering details are not claimed. Simultaneous cross-controller-lane marquee editing and note-brush drag-length creation remain open; scale/chord backgrounds were completed in task289.

## Task289 — Truthful scale and chord backgrounds

Implemented real scale/chord row highlighting in both vocal PianoRoll and GeneralMidiEditor. A persistent Scale bg toggle controls the feature; changing Scale/Chord mode intentionally re-enables it so the pre-existing chord workflow remains discoverable. Scale mode supports an explicit bounded catalog of Major and Natural minor across twelve roots. Chord mode highlights pitch classes from base and looped chord events using the existing chord model. State persists across reload.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Focused batch passed `tests/test_general_midi_editor_e2e.py`, `tests/test_general_midi_note_editing_e2e.py`, `tests/test_chord_track_e2e.py`, and new `tests/test_scale_chord_background_e2e.py`. The new test uses canvas-pixel proof in both editors, validates correct scale-row/non-scale-row behavior, chord-vs-scale differences, vocal control truthfulness, reload persistence, and zero 1100px horizontal overflow. A full-suite exposure of the denser toolbar led to compact <=1150px toolbar treatments for both editors. Independent retest measured 1100px toolbar heights of 85px vocal and 86px General MIDI, with scale controls still usable, zero horizontal overflow, no visual cutoff, and no console errors. Independent visible-browser QC passed with exact pixel proof: C major highlights C/D but not C#, natural minor removes E natural and adds Eb, D major moves C→C#, chord segments differ correctly, loop repetitions match exactly, toggle-off restores exact original pixels, mode selection re-enables, vocal/GM behavior matches, and 1400/1100px layouts are clean. Evidence: `artifacts/e2e_screenshots/task289_scale_background_qc/`; recording `/home/ubuntu/screencasts/task289-scale-background-qc/task289-scale-background-qc-edited.mp4` on the validation VM; narrow-retest recording `/home/ubuntu/screencasts/task289-narrow-toolbar-retest/task289-narrow-toolbar-retest-edited.mp4`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundaries: this is not ACE's full undocumented scale catalog and does not implement scale folding. Chord highlighting is a truthful pitch-class compositional guide, not a claim of proprietary ACE visual or harmonic-analysis internals.

## Task290 — Cross-process VRAM lock hardening

Hardened the VRAM reservation boundary after the final full suite exposed a load-dependent timeout in `test_vram_lock_serializes_independent_processes`. First-time torch availability imports no longer run while holding the cross-process file lock; the availability backend is resolved before lock acquisition and checked again inside the lock. When `CUDA_VISIBLE_DEVICES` is explicitly empty, the orchestrator now skips the unnecessary torch import while preserving stage serialization semantics.

Validation: focused `tests/test_vram_lock.py` plus `tests/test_scale_chord_background_e2e.py` passed. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0` after both task289 and task290 changes.

Truth boundaries: this is orchestration robustness only; it does not claim real GPU model validation on this CPU-only session VM.

## Task291 — General MIDI brush drag-length creation

Implemented truthful General MIDI/AI-instrument pencil brush creation: click creates default grid length, dragging right determines duration with grid snapping, Ctrl/⌘ bypasses end snapping, clip-end clamping applies, and create+drag is one undo transaction.

Validation: TypeScript and production build passed. Focused `tests/test_general_midi_note_editing_e2e.py` passed exact `(1440,360,70,96)` drag creation and one-step undo/redo. Independent visible-browser QC passed simple click `(240,120,70,96)`, right drag `(1440,360,70,96)`, Ctrl exact non-grid `(480,250,71,96)`, clip-end clamp `(1680,240,69,96)`, single undo/redo, reload persistence, move/resize/controller-lane regressions, no console errors, and zero 1400/1100px overflow. A post-fix regression retest also passed the stale-request case: an unrelated project update no longer reopens a closed audio editor. Evidence: `artifacts/e2e_screenshots/task291_brush_drag_qc/`; recording `/home/ubuntu/screencasts/task291-brush-drag-qc/task291-brush-drag-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

## Task292 — General MIDI Ctrl-exact move and resize

Implemented Ctrl/⌘ exact unsnapped movement and right-edge resizing in the General MIDI/AI-instrument editor while preserving normal grid snapping. Ctrl+drag now moves even when additive selection is involved; Ctrl click-without-drag on an already selected note still deselects it.

Validation: TypeScript and production build passed. Focused `tests/test_general_midi_note_editing_e2e.py` passed normal small-drag snapping at `1440`, Ctrl move to exact `1483`, and Ctrl resize duration `403`. Independent visible-browser QC passed additive selection, click-without-drag deselection, exact move/resize, normal grid regression, group clamping, no console errors, and zero 1400/1100px overflow. A post-fix regression retest also passed the stale-request case: an unrelated project update no longer reopens a closed audio editor. Evidence: `artifacts/e2e_screenshots/task292_ctrl_exact_qc/`; recording `/home/ubuntu/screencasts/task292-ctrl-exact-qc/task292-ctrl-exact-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

## Task293 — General MIDI note audition preview

Implemented persistent General MIDI/AI-instrument note audition preview with a truthful simple reference tone. Creation/click audition immediately, pitch-drag feedback is throttled, off suppresses both paths, and the toggle persists across reload while remaining shared with vocal audition.

Validation: TypeScript/production build passed. Focused `tests/test_general_midi_editor_e2e.py` plus vocal toolbar regression passed oscillator-count proof. Independent visible-browser QC passed creation count `0→1→2`, click `2→3`, throttled pitch drag `+2`, complete off suppression, re-enable, reload persistence, vocal regression, no console errors, and zero 1400/1100px overflow. A post-fix regression retest also passed the stale-request case: an unrelated project update no longer reopens a closed audio editor. Evidence: `artifacts/e2e_screenshots/task293_gm_audition_qc/`; recording `/home/ubuntu/screencasts/task293-gm-audition-qc/task293-gm-audition-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

## Task294 — Documented clip-viewer shell shortcut

Implemented Shift+Tab open/collapse behavior for the Clip Editor shell. Vocal and General MIDI score editors share the persisted visibility state; audio/accompaniment lanes toggle the contextual waveform Audio Editor when the marker is on a clip. Toggle tooltips expose the shortcut, while input-focus guards preserve normal typing/navigation inside fields.

Validation: TypeScript/production build passed. Focused `tests/test_clip_editor_structure_e2e.py` passed vocal Shift+Tab hide/show and audio close/reopen. Independent visible-browser QC passed vocal/GM collapse/reopen, hidden-state reload persistence and post-reload reopen, audio open/close/open, `M` mixer regression, input-focus guards, no console errors, and zero 1400/1100px overflow. A post-fix regression retest also passed the stale-request case: an unrelated project update no longer reopens a closed audio editor. Evidence: `artifacts/e2e_screenshots/task294_clip_shell_qc/`; recording `/home/ubuntu/screencasts/task294-clip-shell-qc/task294-clip-shell-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed with exit 0.

Truth boundaries: this is the documented shell shortcut only; ACE Studio 2.0's full visual floating-toolbar microstructure, unified bottom audio editor, and durable vocal clip objects remain absent.

## Task295 — Documented Note Mover creation and piano-key audition shell

Implemented documented instrument Note Mover shell behavior and cross-editor piano-key audition. General MIDI/AI-instrument editors default to active Mover, expose Brush/Erase labels, create a half-cell note on the second empty-grid press, and let a held drag adjust length before release. The browser `dblclick` fallback is explicitly suppressed after pointer-level creation, preventing duplicates. Vocal and instrument editors share the persistent upper-left speaker control; piano keys now audition in both editors through the truthful simple reference-tone utility.

Validation: TypeScript/production build passed. New focused `tests/test_general_midi_note_mover_e2e.py` passed exact geometry `(480,60)` and `(960,240)`, speaker geometry/off-on oscillator counts, GM+vocal coverage, and no-console-error assertions. Existing focused General MIDI/note-editing/scale/piano-roll batch passed 5 tests. Independent visible-browser QC passed default/active tool, V shortcut, exact `(1200,60,67,96)` half-cell and `(960,360,69,96)` drag creation, stale-click suppression, GM/vocal/AI speaker behavior, Brush/Ctrl/marquee/vocal regressions, and 1100px layouts with zero overflow. Evidence: `artifacts/e2e_screenshots/task295_note_mover_audition_qc/` and `artifacts/e2e_screenshots/general_midi_note_mover_qa/`; recording `/home/ubuntu/screencasts/task295-note-mover-audition-qc/task295-note-mover-audition-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0 after documentation; unrelated regenerated artifact mutations were restored before commit.

Truth boundaries: the preview is not ACE proprietary instrument audio or synthesized vocal audio. Vocal Note Mover default/double-click creation, scale/chord folding, full ACE scale catalog depth, current-instrument preview timbre, and exact visual microstructure remain absent/unclaimed.

## Task296 — Documented vocal Note Mover creation workflow

Implemented vocal Note Mover as the default documented tool, official Mover/Brush/Slicer tooltips, half-cell double-click creation, drag-before-release length adjustment, Ctrl/⌘ exact creation, stale-click suppression, no duplicate fallback creation, and immediate lyric-editor handoff while preserving monophonic cleanup.

Validation: TypeScript/production build passed. New focused `tests/test_vocal_note_mover_e2e.py` passed exact backend geometry `(480,60,71,90)` and `(960,240,73,90)`, lyric-editor handoff, stale-click suppression, Brush regression, oscillator audition, and no-console-error assertions. Focused batch `test_vocal_note_mover + test_piano_roll + test_scale_chord_background + test_vibrato_marquee + test_general_midi_note_mover` exited 0. Independent visible-browser QC passed exact `(480,60,72,"啊",90)` plain creation, exact `(960,360,69,"",90)` drag creation, Undo/Redo/reload, exact Ctrl creation `(603,250,74,"",90)`, Brush/Mover/marquee/copy-paste/monophonic-overlap regressions, speaker-gated key audition, and zero overflow at 1100px. Evidence: `artifacts/e2e_screenshots/vocal_note_mover_qa/` and `artifacts/e2e_screenshots/task296_vocal_note_mover_qc/`; recording `/home/ubuntu/screencasts/task296-vocal-note-mover-qc/task296-vocal-note-mover-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0 after documentation; unrelated regenerated artifact mutations were restored before commit.

Truth boundaries: exact ACE double-click timeout/grid microbehavior is undocumented; OpenACE uses a bounded 500ms/8px interpretation. Scale/chord folding, full ACE scale catalog depth, exact visual microstructure, and proprietary vocal audition timbre remain unclaimed.

## Task297 — Documented scale background settings shell

Implemented the documented ACE chords/scale background shell in vocal, General MIDI, and AI-instrument editors. The upper-left keyboard/ruler strip now stacks a compact speaker control above the current scale/chord label (`C Major`, `D Minor`, or `Chord`); the label is the real background on/off switch, and the small triangle opens a real settings popover containing the bounded Scale/Chord mode, twelve-root key, and Major/Natural-minor controls. These controls were removed from crowded toolbars, reducing the 1100px General MIDI toolbar height from 86px to 59px in QC while preserving shared localStorage state across editors and reload. No folding control is shown because exact ACE folding semantics remain undocumented.

Validation: TypeScript/production build passed; focused scale/GM-mover/vocal-mover batch exited 0. Independent visible-browser QC passed correct C-major/D-minor/C-minor pixel highlighting, chord-track-following D/F/A highlighting after backend chord mutation, popover open/outside-close, cross-editor persistence, speaker-gated audition, Note Mover creation, zero console errors, and zero document overflow. Initial QC found GM/AI shell overlap into the first key row; after compaction to a 12px speaker and top-13 shell, retest measured 2px GM/AI clearance and 6px vocal clearance at 1400/1100px with all regressions passing. Evidence: `artifacts/e2e_screenshots/task297_scale_settings_shell_qc/`; recordings `/home/ubuntu/screencasts/task297-scale-settings-shell-qc/task297-scale-settings-shell-qc-edited.mp4` and `task297-overlap-retest-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0 after documentation and harness updates; unrelated regenerated artifact mutations were restored before commit.

Truth boundaries: this is the documented settings shell and bounded scale/chord highlighting only. Scale/chord folding, the full undocumented ACE scale catalog, exact popover visual microstructure, and compressed/out-of-scale row semantics remain unclaimed.

## Task298 — AI-instrument scale folding slice

Implemented a bounded scale-folding slice in the shared General MIDI/AI-instrument editor. The Scale settings popover now exposes a persistent Fold control in Scale mode. Folding compresses visible keyboard/canvas rows to scale degrees, constrains empty-grid creation/key hit-testing to visible rows, moves non-octave arrow-key and vertical-drag edits by scale degrees, and hides out-of-scale note rectangles/velocity bars without deleting backend data. Unfolding restores the chromatic rows and all notes. Chord mode intentionally exposes no fold control, and the vocal piano roll intentionally remains outside this slice.

Validation: TypeScript/production build passed. Focused `tests/test_scale_chord_background_e2e.py` exited 0, including compressed C-major row geometry, B4 creation on folded row 8, one-scale-degree ArrowDown to A4, hidden-but-preserved C#5 backend data, and unfolded restoration. Independent visible-browser QC passed GM and AI-instrument compression, creation `(1200,60,71,96)`, drag movement to `(1200,60,67,96)`, backend-preserved C#/velocity hiding/restoration, reload persistence, brush/controller/marquee/speaker regressions, and clean 1400/1100px layouts. Evidence: `artifacts/e2e_screenshots/task298_scale_fold_qc/`; recording `/home/ubuntu/screencasts/task298-scale-fold-qc-final/task298-scale-fold-qc-final-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.

Truth boundaries: exact proprietary ACE folding microbehavior remains undocumented; this is an explicit OpenACE interpretation. Existing out-of-scale notes are hidden rather than altered, visible rows compress uniformly in Scale mode, and vertical editing follows scale degrees. Chord folding/time-varying chord rows, vocal-editor folding, the full undocumented ACE scale catalog, and exact visual microstructure remain unclaimed.

## Task299 — Vocal scale folding slice

Implemented the shared bounded Scale-mode Fold control in the vocal piano roll. Folding compresses visible keyboard/canvas rows to scale degrees; full visual row bands hit their own degree for creation and piano-key audition; empty-grid Mover/Brush creation and non-octave arrow-key/vertical-drag movement follow scale degrees; Shift+octave remains semitone-exact; and out-of-scale note rectangles, velocity bars, pitch anchors, brush targets, and melisma hosts are hidden/non-interactive without deleting backend data; hidden notes are also pruned from selection/editor state and excluded from Ctrl+A so folded keyboard/delete gestures cannot mutate them invisibly. Continuous pitch automation and anchor rendering use piecewise interpolation across compressed scale rows rather than breaking at variable semitone spacing. Chord mode still exposes no fold control, and unfolding restores chromatic rows and preserved data.

Validation: TypeScript/production build passed. Focused `tests/test_scale_chord_background_e2e.py + tests/test_piano_roll_e2e.py + tests/test_vocal_note_mover_e2e.py` exited 0, including compressed vocal row geometry, lower-half folded-row C5 creation, one-degree ArrowDown to B4, hidden-but-preserved C#5 backend data, and unfolded restoration. Independent visible-browser QC initially found center/lower-half hit-testing jumping to the next lower degree; after the row-band fix, retest passed upper/center/lower creation all at C5, oscillator-frequency key-audition proof at exact row center/lower edge, correct adjacent-row boundary behavior, C5→B4 arrow movement, folded pitch-brush interpolation, hidden-but-preserved C#5/unfold restoration, velocity/vibrato/slicer/melisma/lyric/speaker/GM coexistence, hidden-selection pruning plus Ctrl+A/Delete safety, reload persistence, zero console errors, and clean 1400/1100px layouts. Evidence: `artifacts/e2e_screenshots/task299_vocal_scale_fold_qc/`; recordings `/home/ubuntu/screencasts/task299-vocal-scale-fold-clean/task299-vocal-scale-fold-clean-edited.mp4`, `/home/ubuntu/screencasts/task299-row-hit-retest/task299-row-hit-retest-edited.mp4`, and `/home/ubuntu/screencasts/task299-final-selection-clean/task299-final-selection-clean-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with exit 0.

Truth boundaries: exact proprietary ACE folding microbehavior remains undocumented; this is an explicit OpenACE interpretation. Hidden out-of-scale notes still exist in the monophonic vocal data model and can still participate in overlap cleanup when new visible notes overlap them; the lyric-correction panel remains a data/truth surface rather than being folded. Rendered-f0-specific folded interpolation was not GPU/render verified in this fixture. Chord/time-varying folding, the full undocumented ACE scale catalog, and exact visual microstructure remain unclaimed.


## Task300 — durable vocal clip model foundation

Implemented the first durable vocal-clip architecture slice rather than continuing to treat contiguous-note groups as the only arrangement truth. `VocalClip` objects now persist on vocal tracks and `Note.clip_id` is durable membership. Save/load migration assigns legacy track-global notes to deterministic clips using the previous <=2-beat contiguous-group heuristic strictly as compatibility migration; empty user-created clips persist, while non-empty clips expand just enough to contain their members because ACE does not document overlap/default trim semantics.

In the arrangement, durable vocal clips render with truthful labels/counts and a synchronized white selection stroke. Double-clicking empty Vocal Track space creates a real one-bar clip (explicit OpenACE default), and double-clicking a clip opens it. The bottom piano roll filters note visibility/hit-testing/selection to the active clip, assigns newly created or pasted notes to that clip, scopes Ctrl+A/Delete and monophonic overlap cleanup to it, and preserves ordinary undo/reload behavior. Legacy migration was browser-verified without note loss.

Validation: unit migration tests passed; production-browser regression passed for two-clip creation, distinct backend membership, clip-bound containment, active-clip bulk delete safety, undo, and reload persistence. Independent visible-browser QC initially caught stale active-clip painting/hit closures, invisible Ctrl+A mutation, and a one-step-lagging arrangement selection stroke; all three were fixed and the final focused retest passed with quantitative stroke/note scans, clean 1400/1100px layout evidence, and no console errors.

Truth boundary: this is not yet full ACE clip parity. Vocal clip move/resize/split/deactivate/color operations, whole-clip range-operation integration, clip-local Vocal Control parameter ownership, overlapping-clip semantics, exact default-length semantics, and full unified bottom Clip Editor structure remain unimplemented or undocumented. Vocal synthesis/render input remains track-global in this foundation slice.


## Task301 — vocal clip arrangement operations

Implemented the next truthful durable-vocal-clip slice. Clip title strips can now be dragged horizontally in the arrangement and vertically across vocal lanes (lower clip bodies instead start range marquee selection, matching the arrangement’s media-clip interaction-zone convention); member notes move by the same delta, keep the same `clip_id`, transfer exactly once with their clip, and cannot be dropped into note overlap. Durable clip boundaries also cannot overlap other vocal clips on the destination lane, including empty clips. Because ACE does not document overlapping-vocal-clip playback winners, this no-overlap boundary rule is an explicit OpenACE interpretation rather than claimed ACE internals. Double-click creation now refuses a default-length clip that would overlap an existing durable boundary and surfaces a visible overlap explanation instead of silently doing nothing. Right-clicking a vocal clip exposes a real Open vocal editor action and persistent clip-color swatches/reset; clip ownership/editor selection follows vertical transfer without hijacking later audio/MIDI track selection; undo/redo reconciles cross-lane ownership.

Validation: TypeScript and production build passed. Focused production-browser regression `tests/test_arrangement_e2e.py::test_vocal_clip_move_and_color_browser_slice` exited 0, covering exact horizontal clip/note delta preservation, vertical same-ID transfer without duplication/orphans, context-menu color `#7c5cff`, reload persistence, and empty-boundary collision rejection. Independent visible-browser QC initially found empty clips could exactly overlap; after boundary validation was added, the exact reproduction retest passed, clean empty/nonempty movement still passed, context menus remained usable at 1400/1100px, and no console errors remained. A final interaction-zone retest also passed top-strip movement/collision rejection and verified that lower-body drag creates a visible marquee without moving clip state. Evidence: `artifacts/e2e_screenshots/task301_vocal_clip_ops_qc/`; recordings `/home/ubuntu/screencasts/task301-vocal-clip-ops/task301-vocal-clip-ops-edited.mp4` `/home/ubuntu/screencasts/task301-collision-retest/task301-collision-retest-edited.mp4`, and `/home/ubuntu/screencasts/task301-final-zone-qc/task301-final-zone-qc-edited.mp4` on the validation VM.

Truth boundary: vocal clip resize/split/deactivate, whole-clip range-operation integration, clip-local Vocal Control ownership, exact ACE overlap/trim/default-length internals, and unified bottom Clip Editor structure remain unimplemented or undocumented. Vocal rendering remains track-global in this slice.


## Task302 — vocal clip range-membership integrity

Implemented durable vocal-clip ownership for arrangement range operations instead of allowing copied or moved notes to retain stale source `clip_id`s. Clipboard vocal-note payloads are now content-only. Pasting assigns notes either to one fully containing destination clip or to a newly created exact durable shell; shell-boundary-crossing placements are rejected explicitly. Horizontal partial-range moves split durable shells at the same range boundaries as lyric-bearing notes, move covered shell pieces with their notes, reject destination shell overlap atomically, and preserve source outer pieces. Vertical cross-vocal-lane range moves transfer those covered shell pieces exactly once. Split/delete range operations now split/remove shell pieces as well; OpenACE uses explicit shell-only splitting because vocal clips do not store hidden local note data and ACE does not document hidden trim semantics. Backend mixed arrangement move/paste/duplicate copybacks now preserve `vocal_clips` as well as notes, and frontend vocal/mixed mutation merges copy server-returned `vocal_clips`, so undo/reload-visible shells stay synchronized.

Validation: TypeScript and production build passed. Backend `tests/test_vocal_arrangement_range.py` exited 0 (17 tests), including fresh paste membership, horizontal shell split/move, vertical same-ID shell transfer, delete shell splitting, API/CLI/MCP atoms, and collision atomicity. Focused production-browser assertions passed for paste-created shell membership and vertical shell transfer; the full `tests/test_vocal_arrangement_range_e2e.py` browser file also exited 0, including mixed-media arrangement range coverage. Independent visible-browser QC found no defects: copy/paste membership, split/delete through note bodies, horizontal valid move and visible collision rejection, undo/redo shell restoration, vertical cross-lane transfer/reload, arrangement frame visuals, and console cleanliness all passed. Evidence: `artifacts/e2e_screenshots/task302_vocal_range_qc/`; recording `/home/ubuntu/screencasts/task302-vocal-range-qc/task302-vocal-range-qc-edited.mp4` on the validation VM.

Truth boundary: this is shell-aware partial-range editing, not proof of ACE's undocumented hidden-note trim internals. Whole-clip resize/split/deactivate operations, clip-local Vocal Control ownership, exact ACE overlap/default-length semantics, backend/API/CLI/MCP atoms for whole-clip move/color, and unified bottom Clip Editor structure remain unfinished. Vocal rendering remains track-global.


## Task303 — whole vocal clip split

Implemented whole durable vocal clip splitting at the arrangement cursor through UI, API, CLI, and MCP. The first shell preserves source clip identity and the second receives a fresh durable ID; note content crossing the cursor uses the shared truthful lyric/phoneme/pitch/vibrato splitter, producing a real `-` continuation rather than hidden-note state. Empty-space splits divide only the shell. Boundary splits reject loudly without mutation, and clip membership is reassigned by full containment with overlap validation.

Validation: TypeScript/production build passed; backend vocal-range tests exit 0 including exact shell/note/membership split. Independent visible-browser QC found no defects for note-crossing split, empty-space split, visible shells/lyric correction, undo/redo, reload persistence, boundary rejection, outside-menu behavior, 1400/1100px menus, and console health. Evidence: `artifacts/e2e_screenshots/task303_vocal_clip_split_qc/`; recording `/home/ubuntu/screencasts/task303-vocal-split-qc/task303-vocal-split-qc-edited.mp4` on the validation VM.

Truth boundary: this is explicit shell-only clip splitting plus real note splitting, not a claim about ACE's undocumented hidden-note trim internals. Whole-clip resize/deactivate, clip-local Vocal Control ownership, and track-global vocal rendering remain unfinished.

## Task304 — durable vocal clip resize

Implemented whole durable vocal clip edge resize across Arrangement UI, FastAPI, CLI `resize-vocal-clip`, and MCP `resize_vocal_clip`. Because ACE does not document hidden-note trim semantics and OpenACE stores no hidden local note state, shrinking into member notes explicitly destructively trims them with the shared lyric/phoneme/pitch/vibrato splitter (left-edge pieces become real `-` continuations; fully covered notes are removed), while expansion into clear space changes only shell bounds. Resizing into another durable vocal shell rejects loudly without mutation. Arrangement edge hovers expose `ew-resize`; drag previews are transient/non-autosaved, commit once on pointer-up, roll back visibly on rejection, and form one undo transaction.

Validation: TypeScript/production build passed; focused `tests/test_vocal_arrangement_range.py` exit 0 including exact destructive trim/overlap rejection plus API/CLI/MCP atoms; the production-browser `test_vocal_clip_move_and_color_browser_slice` regression also passes visible-cursor edge resize. Independent visible-browser QC found no defects: left/right destructive trims, clear-space expansion, minimum-duration/full-note removal, empty-clip resize, collision rejection with rollback, undo/redo exact shell/note/membership restoration, reload persistence, `ew-resize` affordance, and clean 1400/1100px layouts. Evidence: `artifacts/e2e_screenshots/task304_vocal_clip_resize_qc/`; recording `/home/ubuntu/screencasts/task304-vocal-resize-qc/task304-vocal-resize-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundary: resize is explicit destructive trimming, not a claim about ACE's undocumented hidden-note internals. Whole-clip deactivate/move backend atoms, clip-local Vocal Control ownership, exact ACE overlap/default internals, and track-global vocal rendering boundaries remain unfinished.
## Task305 — vocal clip activate/deactivate

Implemented durable vocal clip activation semantics across Arrangement UI, FastAPI, CLI `set-vocal-clip-disabled`, and MCP `set_vocal_clip_disabled`. Deactivation preserves clip/note/lyric/breath data and visibly grays the shell, but excludes member notes from the deep-copied vocal render track used for synthesis, Unison layers, breath/expression DSP, diagnostics, acoustic metrics, and input fingerprints. Breaths starting inside a disabled clip span are excluded as an explicit OpenACE interpretation because ACE does not document deactivate internals. Rendering with no active notes fails loudly instead of producing fake silence. Frontend and server fingerprint logic are aligned (including filtering disabled content and omitting durable `clip_id`), and stale renders no longer trigger noisy intentional `rendered-f0` 409 requests just by viewing the editor.

Because whole-track renders can be stale, playback and master export also gate deactivated clip spans directly: browser playback rebuilds when activation state changes and schedules click-free near-zero gain around disabled spans, while backend export mutes those spans in stale whole-track vocal renders. Fresh renders already omit disabled notes, so this guard is idempotent rather than a substitute for correct rendering.

Validation: TypeScript/production build passed. Focused backend tests passed for API/CLI/MCP state+fingerprint changes, filtered render-engine input `(0,60,"你")` only, loud failure with all clips disabled, master-export exact silence in a stale disabled span, and production-browser context-menu deactivate/activate state. Independent visible-browser QC found no functional defects: undo/redo/reload exactness, data preservation, both-active RMS `0.21717` in two note regions, disabled render active RMS `0.21717`/disabled RMS exactly `0.0`, reactivation restoration, all-disabled loud failure, and clean 1400/1100px layouts. A focused retest confirmed stale rendered-f0 requests and 409 console noise are eliminated while fresh f0 still returns 200. Playback/export gate QC instrumented real WebAudio ramps (`0.0001` inside the span with 8ms boundaries), observed playback graph rebuild `1 → 2` on reactivation during playback, and measured master export RMS `0.18770`/exact `0.0` before reactivation and `0.18770` in both regions after reactivation. Evidence: `artifacts/e2e_screenshots/task305_vocal_clip_active_qc/`, `artifacts/e2e_screenshots/task305_stale_f0_retest/`, `artifacts/e2e_screenshots/task305_disabled_gate_qc/`; recordings `/home/ubuntu/screencasts/task305-vocal-active-qc/task305-vocal-active-qc-edited.mp4`, `/home/ubuntu/screencasts/task305-stale-f0-retest/task305-stale-f0-retest-edited.mp4`, and `/home/ubuntu/screencasts/task305-disabled-gate-qc/task305-disabled-gate-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundary: this is an explicit OpenACE deactivate interpretation, not proof of undocumented ACE internals. Playback gate verification is WebAudio graph/export evidence, not an OS-output recording. Clip-local Vocal Control ownership, whole-clip move/color backend atoms, exact ACE overlap/default internals, and track-global vocal rendering architecture remain unfinished.
## Task306 — clip-local Vocal Control ownership

Implemented clip-owned Vocal Control performance lanes for durable vocal clips. `pitch_cents`, Dynamic, Air, Falsetto, Tension, and Energy now live on `VocalClip.automation` in absolute arrangement ticks; legacy track-global points inside a clip migrate into that clip on save, while genuinely outside points remain explicit track-level orphan automation. Volume and Pan intentionally remain track-level mix controls rather than fake clip Vocal Control. Rendering hashes and the deep-copied render input merge active clip-owned lanes plus orphan lanes, exclude disabled clips, and avoid double-merging. UFData/USTX/SVP/MIDI-LRC score export paths now use the same effective performance automation. Split/resize filter automation to resulting shells; whole-clip arrangement movement shifts clip automation with notes and shell.

Validation: TypeScript and production build passed. Focused backend tests passed for migration, active/disabled render input, split/resize filtering, UFData API atoms, tempo-map export integration, and repeated CLI/MCP whole-lane replacement without stale clip-owned points. Independent visible production-browser QC initially found a real stale AutomationLane canvas defect when switching clips and then a lane-aware volume visibility defect; both were fixed and retested clean. The first full-suite run then exposed a real production runtime initialization defect in the filtered vocal editor fallback plus stale CLI/MCP ownership assertions; the runtime defect was fixed, the assertions were corrected for clip-local ownership, and focused CLI/MCP/browser regression tests passed. Final QC verified drawn pitch/dynamic ownership through autosave/reload, orphan ownership, backend independence across clips, exact shell/note/automation movement with undo/redo/reload, disabled exclusion and exact hash restoration, split redistribution, track-level Volume/Pan visibility+ownership, clean 1400/1100px layouts, and zero console/network failures. A final targeted post-fix production-browser smoke additionally confirmed crash-free clip-editor opening, lane switching, reload ownership, track-owned Volume/Pan, exact basic clip movement/undo, and zero network/console failures. Evidence: `artifacts/e2e_screenshots/task306_vocal_control_qc/`; recordings `/home/ubuntu/screencasts/task306-vocal-control-qc/task306-vocal-control-qc-edited.mp4`, `/home/ubuntu/screencasts/task306-vocal-control-retest-valid/task306-vocal-control-retest-valid-edited.mp4`, `/home/ubuntu/screencasts/task306-vocal-control-retest2/task306-vocal-control-retest2-edited.mp4`, and `/home/ubuntu/screencasts/task306-final-smoke/task306-final-smoke-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundary: this is an explicit OpenACE ownership model informed by ACE's documented fact that vocal clips contain Vocal Control parameters; ACE does not document exact migration, boundary interpolation, overlap, or hidden automation internals. Automation outside a shell is dormant/filtered after destructive shell edits rather than claimed as ACE behavior. Track-global vocal rendering architecture remains unchanged.

## Task307 — whole vocal clip clipboard operations

Implemented truthful whole vocal clip Copy/Paste/Duplicate/Delete across arrangement UI, FastAPI, CLI, and MCP. Copy produces a zero-based self-contained clipboard payload with member notes/lyrics/phoneme continuation data, six clip-local Vocal Control performance lanes, and in-shell breath events; Volume/Pan remain track-level mix automation and are intentionally not copied. Paste creates fresh clip/note/breath IDs, shifts content into absolute arrangement ticks, makes performance automation clip-owned, supports any vocal target track, and rejects overlapping durable shells or vocal notes before mutation. The paste operation validates on a deep-copied working project before assigning back. Duplicate uses the same paste semantics at the next arrangement position; Delete removes the shell, member notes, in-shell breaths, and in-shell legacy performance points. Copying remains usable after deleting the source because the clipboard payload is self-contained.

A deterministic conflict rule is now explicit: when legacy/orphan track performance automation migrates into a clip, existing clip-owned automation wins at the same tick rather than creating ambiguous duplicate points. Non-conflicting orphan points still migrate and remain audible content. ACE does not document clipboard, overlap, hidden automation, or conflict internals, so these are explicit OpenACE interpretations rather than proprietary parity claims.

Validation: TypeScript and production build passed. Focused core tests covered zero-based copying, automation/breath shifting, fresh IDs, conflict precedence, overlap rejection, duplicate, delete, and API/CLI/MCP atoms. A formal production-browser regression verified copy/paste, duplicate, delete, Ctrl+Z restore, collision rejection with a visible overlap toast and no mutation, reload persistence, and clean unexpected console state. Independent visible production-browser QC additionally verified copy-after-source-delete paste completeness, exact breath/automation relative timing, undo/redo, delete scope, collision paste/duplicate atomicity, wrong-target paste disablement on accompaniment lanes, editor lane rendering, 1100px menu/layout behavior, and zero unexpected page/network failures. Evidence: `artifacts/e2e_screenshots/task307_vocal_clip_clipboard_qc/`; recording `/home/ubuntu/screencasts/task307-vocal-clipboard-qc/task307-vocal-clipboard-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundary: at the Task307 stage clipboard lifetime was memory-only rather than persistent across reload; Task343 later added bounded browser-local persistence, still without OS/system clipboard integration. Exact ACE clipboard/duplicate placement/conflict semantics are undocumented; OpenACE uses explicit snap-aligned paste, audio-like duplicate shift, no-overlap rejection, and clip-owned automation precedence instead of claiming hidden ACE behavior.

## Task308 — disabled vocal clip score-export correctness

Aligned score/lyric export semantics with durable vocal clip activation. MIDI, LRC, UFDATA, USTX, SVP, VPR, and karaoke lyric-video phrase collection now enumerate active vocal notes rather than every stored note, so deactivated clips preserve project data without exporting as sounding score content. Arrangement/playback-loop score-range slicing now slices active vocal notes, flattens effective active clip-local pitch automation into the sliced track exactly once, clears sliced note `clip_id` values, and removes stale unsliced vocal clip shells before export. This prevents both disabled-content leakage and double-counted clip/track automation.

Validation: focused backend tests passed direct MIDI/LRC/UFDATA/USTX/SVP/VPR disabled-content omission plus flattened range automation; broader score/stem/video/compressed export tests passed. The production-browser arrangement score-export regression now covers a disabled clip inside the exported selection and passes. Independent visible production-browser QC found no defects: the real Export panel download omitted disabled lyric `呜`, preserved active lyric `啊` with correct zero-shifted range timing, flattened active pitch automation without duplicates or disabled leakage, direct/full/range/merged UFDATA and MID probes passed, LRC/USTX/SVP/VPR probes passed, reload preserved disabled state/data, and 1100px layout/console/network were clean. Evidence: `artifacts/e2e_screenshots/task308_score_export_qc/`; recording `/home/ubuntu/screencasts/task308-score-export-valid/task308-score-export-valid-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundaries: score export reflects active musical content, not proof of undocumented ACE deactivated-clip export internals. UFDATA still omits continuous linear/voiceless pitch and merged-track pitch by format/exporter design; host validation limitations remain unchanged.

## Task309 — chord-aware scale/chord folding

Implemented Chord-mode Fold in the vocal piano roll and the shared General MIDI/AI-instrument editor through a common `frontend/src/folding.ts` mapping rather than duplicated row logic. Because ACE does not document chord-fold internals, OpenACE explicitly interprets chord folding as compression to the union of pitch classes from expanded chord events intersecting the visible horizontal canvas range, including loop repetitions. If no chord overlaps that range, Fold is disabled with an explanatory unavailable state and the editor remains unfolded rather than hiding every note. Enabling Fold no longer force-switches the mode back to Scale. Both editors keep hidden non-chord notes in backend state, align compressed-row creation/hit-testing/degree movement to the active union, prune/hide folded-out note selection and velocity-hit targets rather than allowing invisible mutation, restore hidden notes on unfold, react to horizontal scrolling, and redraw when viewport resizing changes the visible chord union. Vocal folded continuous pitch/anchor interpolation and hidden-selection protections are inherited from the shared folding path.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Focused `tests/test_scale_chord_background_e2e.py` exited 0, including the new production-browser chord-fold test covering time-varying C-major/D-minor visible-union rows, General MIDI C5 creation and ArrowDown to A4, vocal C5 creation and ArrowDown to A4, hidden-but-preserved B4, unfold restoration, and screenshots `artifacts/e2e_screenshots/scale_chord_background_qa/09_instrument_chord_folded.png` through `11_vocal_chord_unfolded.png`. Independent visible production-browser QC initially confirmed one real General MIDI resize/redraw defect: hit-testing updated after viewport narrowing but stale canvas rows/notes remained painted until a mutation. The redraw dependency defect was fixed and retested clean. Final QC passed GM/vocal chord-fold creation and Arrow movement, hidden-note preservation/unfold, chord-mode persistence, horizontal C-only/Dm-only union changes, loop repetition inclusion, no-chord Fold disablement, immediate narrow/wide redraws, vocal scale-mode regression, zero document overflow at 700/1400px, and zero console/page/network failures. A focused post-QC implementation hardening also prunes stale General MIDI selections when folding hides their notes and prevents invisible velocity-bar hit-editing; its focused production-browser regression passes; independent retest evidence is recorded with the final QC artifacts. Evidence: `artifacts/e2e_screenshots/task309_chord_fold_qc/`; recordings `/home/ubuntu/screencasts/task309-chord-fold-defect/task309-chord-fold-defect-edited.mp4`, `/home/ubuntu/screencasts/task309-chord-fold-retest/task309-chord-fold-retest-edited.mp4`, `/home/ubuntu/screencasts/task309-hidden-selection-qc/task309-hidden-selection-qc-edited.mp4`, and `/home/ubuntu/screencasts/task309-final-smoke/task309-final-smoke-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with `pytest-exit:0`.

Truth boundaries: exact proprietary ACE folding microbehavior and any ACE scale catalog beyond Major/Natural minor remain undocumented and unclaimed. Chord folding uses OpenACE's explicit visible-range pitch-class union; it is not harmonic-analysis or proprietary ACE visual parity. Fold state is local browser preference rather than project-persistent score data.

## Iteration 310 — automatic audio punch recording

Implemented a bounded automatic audio punch slice. A persistent Recording preferences toggle uses the project playback-loop range as punch locators, rejects missing/invalid ranges or a playhead beyond punch-out before microphone acquisition, crops real decoded PCM after latency compensation, imports at punch-in, and stops capture at punch-out while transport playback continues. Manual stopping still stops capture and playback together. Loop-range reuse is an explicit OpenACE interpretation because ACE does not document independent punch-marker internals; MIDI punch recording remains absent.

Validation: TypeScript and production frontend build passed. Focused browser regression `tests/test_auto_punch_recording_e2e.py` passed exit0 with loop-enabled punch range 1920–3840, exact imported start tick1920, WAV duration within 1.75–2.25s, playback continuing after punch-out, and manual joint stop. Independent visible production-browser QC initially found recording-preferences clipping (TASK310-D1); the fixed viewport-positioned popover passed retest with real mouse hit-testing, wide/narrow usability, persistence, validation/no-microphone-leak, and clean console/network. Functional QC verified exact 1.95998s punch WAV, playback continuation, manual-stop truthfulness, latency-trim-before-crop ordering, and validation errors. Evidence: `artifacts/e2e_screenshots/auto_punch_recording_qa/`, `artifacts/e2e_screenshots/task310_auto_punch_qc/`, `artifacts/e2e_screenshots/task310d1_prefs_retest/`; recordings `/home/ubuntu/screencasts/task310-auto-punch-qc/task310-auto-punch-qc-edited.mp4` and `/home/ubuntu/screencasts/task310d1-prefs-retest/task310d1-prefs-retest-edited.mp4`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.

## Iteration 311 — automatic MIDI punch recording

Extended automatic punch recording to vocal MIDI capture using the same explicit loop-range punch-locator interpretation. Recording validates missing/inverted ranges and playheads beyond punch-out before capture; sessions carry explicit punch bounds; captured note events are clipped/filtered to `[punchIn,punchOut)`; punch-out is finalized from the playback engine's actual transport ticks rather than wall-clock approximation, including the seamless-loop boundary before pending loop commit, so playback can continue/loop while capture ends exactly at punch-out. Manual stopping still stops capture and playback together. Exact independent ACE punch-marker internals remain undocumented.

Validation: TypeScript and production frontend build passed. Focused browser regression `tests/test_auto_punch_midi_recording_e2e.py` passed exit0: loop-enabled 1920–3840 punch, virtual key held across both boundaries, exact note start1920/duration1920, playback continuing, and manual joint stop. Independent visible production-browser QC found no defects: missing/inverted loop validation before capture, wholly pre-punch note omission, exact C4 clipping, loop continuation `2.54s→2.78s`, no stuck monitor oscillators, reload visual persistence, narrow/wide overflow0, and clean console/page/network. Independent follow-up QC also found no defects in this single-surface replacement behavior for existing vocal/MIDI clips and subsequent explicit audio reopen. Evidence: `artifacts/e2e_screenshots/auto_punch_midi_qa/` and `artifacts/e2e_screenshots/task311_midi_punch_qc/`; recording `/home/ubuntu/screencasts/task311-midi-punch-qc/task311-midi-punch-qc-edited.mp4`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.

## Iteration 312 — bottom-docked Audio Editor

Reworked the audio/accompaniment Clip Editor shell from a fixed floating overlay into a real bottom-docked pane. `ArrangementView` now portals the existing truthful waveform/warp editor into an `.audio-editor-dock` flex child owned by the center workspace. Opening the editor reserves layout space, shrinks the arrangement instead of covering it, spans only the center workspace, and closing or Shift+Tab/bottom-toggle collapsing empties the dock so arrangement height is restored. The bottom toggle now uses the same toggle request as Shift+Tab. Marker-line behavior intentionally remains the documented static-seek model: explicit double-click wins until the next real seek; continuous playback movement alone does not switch editor content. Explicitly opening a vocal or MIDI clip clears the dock before the score editor opens, preserving one Clip Editor surface rather than stacking editors.

Validation: TypeScript and production frontend build passed. Focused production-browser `tests/test_clip_editor_structure_e2e.py` passed exit0 with new geometry assertions: arrangement shrink by more than 180px, exact center-workspace x/width alignment, dock height at least 220px, no arrangement overlap, screenshot evidence, and exact height restoration after close. Focused real-editing regression `tests/test_arrangement_e2e.py` passed exit0. Independent visible production-browser QC found no confirmed defects: arrangement height `614→376` while docked, exact close restoration to `614`, bottom-toggle/Shift+Tab equivalence, marker seek switching, explicit double-click winner behavior, no playback-only retargeting, clean reload, real waveform peaks, backend gain persistence, reachable warp controls, zero horizontal overflow at 800/1400px, and clean console/page/network. Evidence: `artifacts/e2e_screenshots/audio_editor_dock_qa/` and `artifacts/e2e_screenshots/task312_audio_editor_dock_qc/`; recordings `/home/ubuntu/screencasts/task312-audio-dock-qc/task312-audio-dock-qc-edited.mp4` and `/home/ubuntu/screencasts/task312-single-editor-retest/task312-single-editor-retest-edited.mp4`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.


## Iteration 313 — local Voice Library canvas workflow

Implemented a bounded local Voice Library workflow over the persistent zero-shot reference store. The Tracks sidebar `Voices` button opens an in-flow library rather than an overlay that blocks drop targets; cards expose real duration/channel/quality metadata, draggable voice payloads, and live SSE refresh when voices change externally. Empty-canvas drops create a new vocal track plus a durable empty one-bar vocal clip at the snapped musical position; vocal-lane drops assign the voice and create the clip; vocal-header drops replace the voice without creating a clip. Overlap and typed audio/MIDI lane drops are loud no-ops. This typed-track behavior is an explicit OpenACE interpretation; ACE click-to-place, premade/cloned/cloud voice tabs, and proprietary voice internals remain unclaimed.

Validation: TypeScript and production frontend build passed. New focused production-browser `tests/test_voice_library_canvas_e2e.py` passed exit0: empty-canvas `Aria` track/clip creation, exact one-bar duration, header replacement with `Bella`, lane clip creation at tick480, overlap and typed-lane backend no-ops, zero 1100px overflow, and reload persistence. Independent visible production-browser QC found no defects: live SSE creation of `Cora` refreshed an already-open library, exact empty-canvas `1920/1920` and corrected lane `2880/1920` placements, backend-exact collision/MIDI/audio-lane rejection, undo/redo, reload persistence, in-flow 800/1400px usability, and clean console/page/network. Evidence: `artifacts/e2e_screenshots/voice_library_canvas_qa/` and `artifacts/e2e_screenshots/task313_voice_library_qc/`; recording `/home/ubuntu/screencasts/task313-voice-library-qc/task313-voice-library-qc-edited.mp4`. Final full automated suite passed: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, explicit `pytest-exit:0`.


## Iteration 314 — Voice Library click-to-place access paths

Implemented click-to-place over the real local zero-shot Voice Library. Voice cards arm with highlight, arrangement hint, and copy cursor; clicking a vocal lane or empty canvas creates the same validated track/clip structures as drag placement and disarms on success. Typed-lane/overlap clicks are loud no-ops and remain armed; Escape or closing the library cancels. Vocal track `V` affordances reopen the library. Drag-create/replace remains intact. Premade/cloned/cloud voices remain unclaimed.

Validation: TypeScript and production build passed. Extended focused browser test passed exit0: exact lane click `2400/1920`, typed-lane rejection plus Escape no-op, vocal `V` entry, empty-canvas Bella creation at `3240/1920`, narrow zero overflow, and reload persistence. Independent visible production-browser QC found no defects across armed state/cursor/hint, exact placements, rejection semantics, cancellation, drag regression, undo/redo/reload, narrow layout, and clean console/page/network. Evidence: `artifacts/e2e_screenshots/task314_voice_click_qc/`; recording `/home/ubuntu/screencasts/task314-voice-click-qc/task314-voice-click-qc-edited.mp4`. Final full automated suite passed: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, explicit `pytest-exit:0`. The run exposed a real automatic-MIDI-punch precision defect: a note held through punch-out could end a few ticks early because wall-clock conversion was clipped instead of transport-exact. Active held notes are now ended exactly at the punch-out locator when transport-driven punch-out finishes capture; focused regression and final full suite pass.


## Iteration 315 — arrangement scroll architecture hardening

Implemented the smallest robust shared-scroll equivalent: arrangement `scrollTop` remains the single authoritative vertical scroll state, compact headers are passive exact mirrors, geometry is measured directly against the arrangement viewport with ResizeObserver, and no second visible lane scrollbar exists. Voice Library moved below the lane viewport so opening it no longer pushes headers out of alignment or covers drop targets.

Validation: TypeScript and production build passed. Focused alignment plus Voice Library browser tests passed exit0. Independent visible production-browser QC found no defects: exact 0px lane/header center delta in small and 13-track projects with library closed/open, exact top/mid/bottom synchronization (`263=maxScroll` at bottom), no visible double scrollbar, master/loudness visibility, voice click/drag regression, undo/redo/reload, arrangement seek/clip selection, narrow zero overflow, and clean console/page/network. Evidence: `artifacts/e2e_screenshots/task315_scroll_architecture_qc/`; recording `/home/ubuntu/screencasts/task315-scroll-architecture-qc/task315-scroll-architecture-qc-edited.mp4`. Final full automated suite passed: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`, explicit `pytest-exit:0`.

## Task316 — overlapping Clip Editor ownership verification

Implemented and browser-verified the explicit deterministic cross-track Clip Editor winner model described in `PARITY_MATRIX.md`: current-anchor explicit owner, then selected-track hit, then topmost/frontmost marker-hit clip for non-score lanes; selected empty score tracks still open their empty editor; clickable owner cycling in the fixed-height control strip; sole audio editor auto-open/close behavior; and real-seek invalidation of pinned ownership.

Evidence:
- Production TypeScript check: passed.
- Production frontend build: passed.
- Focused `tests/test_clip_editor_structure_e2e.py`: passed exit0.
- Broader focused arrangement/header/Voice Library/auto-punch batch: passed exit0 (7 tests).
- Independent visible production-browser QC: final verdict no defects after TASK316-R1 fix and adversarial mixed-owner retest.
- Screenshots/results: `artifacts/e2e_screenshots/task316_editor_winner_qc/`, `artifacts/e2e_screenshots/task316_editor_winner_retest/`.
- Recordings on validation VM: `/home/ubuntu/screencasts/task316-editor-winner-qc/task316-editor-winner-qc-edited.mp4`, `/home/ubuntu/screencasts/task316-winner-retest/task316-winner-retest-edited.mp4`, `/home/ubuntu/screencasts/task316-r1-fix-retest/task316-r1-fix-retest-edited.mp4`.

Regression note: the first attempted full-suite run was invalidated by stale exact test servers occupying ports 8805/8845 after the run was interrupted; a clean isolated `tests/test_chord_track_e2e.py` rerun passed exit0. The first full clean run then exposed two real integration regressions: empty selected score tracks were hidden behind another track’s marker-hit clip, and the owner affordance added a layout row that invalidated fixed-coordinate editor gestures. Both were fixed; the focused four failing/browser structure batch passed exit0 (7 tests). Final clean full automated suite: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.

Final independent visible production-browser QC after the empty-score/layout fixes: no confirmed defects. Verified overlap order vocal→Keys overlap→Keys clip→audio, sole audio dock auto-open/close, mixed explicit-away plus marker-hit audio candidates without duplicates, real-seek invalidation, empty vocal editor fallback, exact unchanged piano-roll geometry (`y=425,height=281`) when the owner affordance appears, zero 800px overflow, and clean console/page/network. Evidence: `artifacts/e2e_screenshots/task316_final_layout_qc/`; recording `/home/ubuntu/screencasts/task316-final-layout-qc/task316-final-layout-qc-edited.mp4` on the validation VM.


## Task317 — Inspire Me interim verification

TypeScript and production frontend build passed. Focused fixture text2music tests passed exit0 (4 tests), including direct lyric propagation into the engine and honest Generated song labeling. New production-browser `tests/test_inspire_me_e2e.py` passed exit0: instrumental generation, lyric-guided generation, persisted job lyrics, Generated instrumental/Generated song arrangement labels, zero 1280px overflow, and clean console. Independent visible production-browser QC found no confirmed defects: default instrumental generation at exact playhead, disabled empty lyric mode, exact multiline lyric persistence/Generated song creation, no lyric reuse after switching back to instrumental, truthful job history/audio outputs, reload persistence at ticks 0/960/1920, zero 800px overflow, and clean console/page/network. Evidence `artifacts/e2e_screenshots/task317_inspire_qc/`; recording `/home/ubuntu/screencasts/task317-inspire-qc/task317-inspire-qc-edited.mp4`. Final full automated suite passed: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` explicit `pytest-exit:0`.

## Task318 — MIDI recording latency compensation and pending-start stop safety

Implemented bounded manual MIDI latency compensation using the persisted `openace_record_latency_comp_ms` preference: recorded MIDI note onsets and offsets shift earlier together, preserving performed duration except at the zero-tick clamp or subsequent punch clipping. Punch clipping and transport-exact punch-out behavior remain unchanged. This is truthful manual compensation only; automatic ACE-style calibration remains absent rather than invented.

Fixed a real cold-start race found during adversarial QC: manual MIDI stop during asynchronous playback startup now recognizes recording-initiated playback, calls the hard stop path, and invalidates the pending playback-start token so playback cannot revive after stop. Normal, manual-punch, and automatic-punch semantics remain distinct.

Validation: TypeScript and production frontend build passed. Focused production-browser tests passed exit0 (5 tests): uncompensated/compensated fresh-project recording, preference copy/persistence, fast manual-stop regression, automatic MIDI punch, automatic audio punch, and manual punch. Independent visible production-browser QC found no confirmed defects: five repeated immediate cold-start-style stops never left playback active; 120ms compensation shifted a matched note onset `113` ticks earlier with only `3` ticks duration delta; preference persisted after reload; automatic punch remained exact `1920..3840` while playback continued; manual punch stopped capture and playback; narrow layout overflow was zero; visual/console/page/network health was clean. Evidence: `artifacts/e2e_screenshots/midi_latency_comp_qa/`, `artifacts/e2e_screenshots/task318_midi_latency_qc/`, `artifacts/e2e_screenshots/task318_midi_latency_retest/`; recording `/home/ubuntu/screencasts/task318-race-fix-qc/task318-race-fix-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.

## Task319 — durable VocalClip MIDI recording

Implemented immediate durable VocalClip ownership for vocal MIDI recording. Clear completed takes create one clip spanning the recorded-note union; clear-space takes wholly inside an enabled existing clip merge into it; note overlaps or durable-shell boundary crossings preserve the performance on a separate MIDI-take vocal track whose notes are owned by a coherent durable clip. ACE does not document recording clip extent or overlap behavior, so these are explicit OpenACE interpretations rather than proprietary parity claims. Latency compensation, punch exactness, monophonic trimming, and pending-start cancellation remain unchanged.

Validation: TypeScript and production frontend build passed. Focused production-browser tests passed exit0: exact fresh-take clip/note bounds and membership, undo removing both note and clip, empty-clip merge, deterministic empty-shell boundary-crossing take preservation, existing-note overlap take preservation, reload persistence, MIDI latency compensation regression, and automatic/manual punch regressions. Independent visible production-browser QC found no confirmed defects: exact fresh clip ownership/bounds (`start=10,duration=317` in its probe), undo, merge, boundary and overlap behavior, exact automatic punch `1920..3840` with correct membership, Clip Editor opening, zero narrow overflow, and clean console/page/network. The QC agent's comparative latency A/B retry was invalid due harness/project-picker state, but clip membership was correct and the Task318 latency regression passes. Evidence: `artifacts/e2e_screenshots/midi_recording_vocal_clips_qa/`, `artifacts/e2e_screenshots/task319_vocalclip_qc/`; recording `/home/ubuntu/screencasts/task319-vocalclip-qc/task319-vocalclip-qc-edited.mp4` on the validation VM. Final full-suite result: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` explicit exit0.

## Task320 — MIDI recording on instrument tracks

Implemented the documented ACE MIDI-record target types beyond vocal tracks: typed non-source MIDI and AI-instrument tracks now record directly into durable clip-local MIDI clips. Instrument takes preserve polyphonic overlap; a wholly contained take merges only into an empty enabled clip, while other takes create exact note-union MIDI/Instrument Clips even when overlapping existing clips. This overlap-preserving behavior is an explicit OpenACE interpretation because ACE does not document recording clip extent/overdub internals and OpenACE MIDI overlaps are valid. Device/channel routing and default MIDI monitor controls now appear on all MIDI-capable mixer strips; vocal-only Mono/Poly remains correctly scoped. MIDI tracks no longer expose or start incorrect microphone input monitoring. Shared latency compensation, punch clipping, playback-continuing punch-out, and pending-start cancellation are preserved.

Validation: TypeScript and production frontend build passed. New production-browser tests passed exit0 covering polyphonic MIDI-track recording with exact clip bounds/membership, undo removal, empty-clip merge with clip-local positions, boundary-crossing overlap preservation without mutating the existing clip, AI-instrument clip naming/content, mixer routing/monitor controls, no incorrect audio-input controls on MIDI strips, reload persistence, and exact automatic punch `1920..3840` with playback continuing. Evidence: `artifacts/e2e_screenshots/midi_recording_instrument_qa/`. Focused vocal recording, punch, routing, and audio-channel regressions passed exit0. Independent visible production-browser QC found no confirmed defects: direct typed recording, exact polyphonic clip bounds/editor/undo/reload, empty merge, boundary overlap preservation, AI-instrument recording, mixer scoping, exact punch with playback continuation, zero narrow overflow, and clean console/page/network all passed. Final full-suite result: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` explicit exit0.

## Task321 — bounded instrument articulation foundation

Implemented and verified durable AI-instrument articulation metadata (`smart`, `general`, `legato`, `pizzicato`, `tremolo`, `mute`) with editor assignment, canvas labels, clipboard/duplicate and arrangement-operation propagation, undo separation, reload persistence, General MIDI hiding/conversion stripping, and controlled HTTP 422 rejection for invalid values. MIDI export and MIDI-DDSP synthesis input now truthfully realize the bounded subset as deterministic performance transformations: legato connects within a same-clip voice lane, pizzicato shortens decay, tremolo re-articulates at 8Hz, and mute lowers velocity/shortens slightly; `smart`/`general` remain explicitly neutral because MIDI-DDSP has no neural articulation-conditioning interface. This is not claimed as ACE proprietary Smart-articulation, Glissando/Growl/Scoop/Arp-fall, Split-tones/Expression Controls, articulation DSP, or timbre parity.

Validation: TypeScript and production frontend build passed. Focused backend/browser tests passed exit0, including exported-MIDI transformation assertions and the production-browser articulation workflow. Independent visible production-browser QC found no remaining defects after the controlled-validation fix: dropdown visibility/enabled state, exact rapid undo/redo separation, canvas labels, paste/duplicate/reload persistence, drag conversion stripping, narrow zero-overflow layout, console/page/network health, and script-only legato/pizzicato/tremolo/mute MIDI evidence all passed. Evidence: `artifacts/e2e_screenshots/instrument_articulation_qa/`, `artifacts/e2e_screenshots/task321_articulation_qc/`; recording `/home/ubuntu/screencasts/task321-articulation-qc/task321-articulation-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0`.
## Task322 — bounded instrument vibrato expression-control foundation

Implemented a truthful Vibrato Expression foundation for AI-instrument clips after auditing upstream MIDI-DDSP: the stock CLI builds note sequences from `instrument.notes` only, so pitchbend/CC cannot truthfully affect neural synthesis and are not faked. OpenACE instead stores explicit clip-local `vibrato` intensity anchors (0–127), exposes them only in the AI-instrument controller lane, supports brush painting/right-click-drag erase/undo/redo/reload persistence, propagates them through existing split/copy/range operations, hides them on General MIDI, and strips them with articulation during whole-clip and arrangement-range conversion. Split-tones remain deliberately unexposed because MIDI-DDSP has no truthful equivalent.

Rendering uses `openace/engines/midi_ddsp_render.py` when the MIDI-DDSP launcher has its environment Python beside it. The driver recreates upstream expression conditioning, replaces per-note `vibrato` conditioning using lane-ordered sidecar specs, preserves upstream-generated vibrato for uncontrolled placeholder notes, and invokes the real synthesis generator. The engine now exports already-transformed monophonic lane performances, avoiding double articulation transformation. If only the stock CLI fallback exists and authored vibrato is present, rendering fails loudly instead of silently discarding the control; stock fallback without authored vibrato still renders. This continuous-intensity/onset-scoped lane is an explicit OpenACE interpretation, not exact undocumented ACE painted-region internals.

Validation: TypeScript and production frontend build passed. Focused backend tests passed exit0 for schema bounds/rejection, mixed controlled/uncontrolled ordering, custom-driver selection/sidecar delivery, fallback loud failure, row mapping around rest rows, conversion stripping, and articulation/lane regressions. Production-browser `tests/test_instrument_vibrato_e2e.py` passed exit0 for lane visibility, brush persistence, right-drag erase, undo, reload, narrow layout, and clean console/network. Independent visible production-browser QC initially passed UI/backend probes but caught the stock-fallback truthfulness defect; after the loud-failure fix, focused independent retest passed stock/custom command behavior, no-vibrato fallback regression, user-facing truth copy, documentation consistency, zero overflow, and clean console/page/network. A real local MIDI-DDSP installation was then rebuilt with `scripts/setup_midi_ddsp.sh` and the custom driver completed real nonzero violin synthesis with authored vibrato: 16000Hz, 40000 frames, peak 0.069855, RMS 0.011937. This exposed and fixed a real module-shadowing bug before final validation. Evidence: `artifacts/e2e_screenshots/instrument_vibrato_qa/`, `artifacts/e2e_screenshots/task322_vibrato_qc/`, `artifacts/e2e_screenshots/task322_vibrato_fix_qc/`; recordings `/home/ubuntu/screencasts/task322-vibrato-qc/task322-vibrato-qc-edited.mp4` and `/home/ubuntu/screencasts/task322-vibrato-fix-qc/task322-vibrato-fix-qc-edited.mp4` on the validation VM. Final full-suite result: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` exit 0 on the final tree.

## Task323 — bounded clip-local vocal render architecture

Implemented a truthful first clip-local vocal rendering slice. Each active durable vocal clip now becomes a self-contained local render input with member notes shifted to clip-local ticks, in-shell breath and Vocal Control data, and a step/plain-linear tempo map translated exactly from the global arrangement tempo map. Clips render independently through a content-addressed cache whose key includes the clip musical-input fingerprint plus reference-audio content; unchanged clips are reused when another clip is edited. Postprocessed clip outputs are assembled at exact global arrangement positions into the existing track-level vocal render consumed by playback/export/master rendering, while durable per-clip `render_path`/revision/fingerprint provenance persists in project JSON. Disabled clips are omitted. Mixed sample rates fail loudly rather than being low-quality resampled. Undo semantic ancestry now ignores render provenance, fixing a real integration defect where render adoption erased user-edit undo history.

The implementation deliberately falls back to whole-track rendering when clip-local rendering would change meaning: shaped curved tempo-midpoint transitions, legacy Vocal Control crossing clip boundaries, clips that start with a `-` melisma continuation, orphan notes outside durable clips, or breath events outside active clip shells. Cross-clip neural boundary/overlap internals remain undocumented and are not faked; this slice does not yet make browser playback/export schedule independent per-clip audio sources.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Focused backend tests passed exit0 for exact local tempo translation, input localization/rejection, breath ownership fallback, multi-clip arrangement assembly, step-tempo positioning, disabled-clip omission, curved-tempo whole-track fallback, per-clip provenance persistence, and exact unchanged-clip cache reuse. Production-browser `tests/test_clip_local_vocal_render_e2e.py` passed exit0 for three independently created clips, manual render, edit-one-clip cache reuse, undo after render adoption, reload persistence, narrow layout, and clean console/API network health. Independent visible production-browser QC confirmed no defects: initial `clip-local 3 clip(s), 0 cache reuse(s)`, edit-one-clip `2 cache reuse(s)` with only the edited clip path/revision changing, undo/reload correctness, visible deactivation reducing the plan to two cached clips, waveform/export silence in the disabled middle region with active first/third placement, curved-tempo fallback diagnostic provenance, playback loudness history, 900px zero-overflow layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/clip_local_vocal_qa/`, `artifacts/e2e_screenshots/task323_clip_vocal_qc/`; recording `/home/ubuntu/screencasts/task323-clip-vocal-qc/task323-clip-vocal-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit `pytest-exit:0` on the final tree.

## Task324 — clip-independent vocal playback/export sources

Implemented truthful independent consumption of fresh clip-local vocal renders. Browser playback now validates each active durable vocal clip against the same clip-local musical-input fingerprint used by backend rendering and, only when every sounding note/breath is covered by fresh active clip provenance, schedules the independent per-clip cache WAVs at their exact arrangement start ticks. Master/stem export applies the same backend validation, positions those independent clips through the project tempo map, premixes overlapping clips before track room/insert/mix processing, and omits disabled clips without requiring a new assembled render. Explicit `vocal_render_mode` provenance prevents stale per-clip files from being reused after a whole-track fallback. If any active input is stale, unsupported, orphaned, or missing, playback/export conservatively fall back to the assembled track-level render and its existing disabled-span/stale-render protections instead of silently omitting musical content. Undo semantic ancestry now ignores the new render-mode provenance as well as render paths/fingerprints, so render adoption still cannot erase user-edit history. Vocal2BGM and rendered-F0 intentionally continue to require a fresh assembled whole-track render because they consume complete-track audio/analysis rather than playback buffers.

Validation: TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Browser/server clip-input hashes matched exactly on a real rendered project state. Focused backend tests passed exit0 for fresh independent export even after the assembled track WAV was silenced, disabled-clip omission without rerender, exact step-tempo arrangement positions, stale-input fallback to assembled output, and curved-tempo `whole_track` isolation from bogus stale clip provenance. Production-browser `tests/test_clip_independent_vocal_playback_e2e.py` passed exit0: both per-clip cache WAVs were requested, playback remained audible after the assembled `vocal.wav` was overwritten with silence, deactivating the second clip required no additional SVS job and playback still used the active independent clip, reload/narrow layout remained correct, and console/API network health was clean. Evidence: `artifacts/e2e_screenshots/clip_independent_vocal_qa/`.

Independent visible production-browser/backend QC found no confirmed defects. It separately verified fresh independent playback after assembled-output corruption, disabled-clip playback without rerender, exact tempo-mapped export placement, stale warning plus conservative fallback with no per-clip cache requests, curved-tempo `whole_track` isolation, undo/redo survival across render adoption, reload persistence, 900px zero-overflow layout, and clean final console/network health. Evidence: `artifacts/e2e_screenshots/task324_clip_independent_qc/`; recording `/home/ubuntu/screencasts/task324-independent-vocal-qc/task324-independent-vocal-qc-edited.mp4` on the validation VM. One transient controlled `409` from `rendered-f0` during rapid undo/redo was diagnostic noise from an in-flight request becoming stale and final reload was clean.

## Task325 — clip-independent vocal analysis/generation input buffers

Implemented content-addressed arrangement-timeline mixes built from fresh independent vocal clip renders. `build_independent_vocal_mix` validates the same exact clip-local provenance used by playback/export, hashes source file contents plus clip starts/PPQ/tempo map, mixes overlapping clips at exact arrangement positions, and atomically caches the result. Vocal2BGM plus the shared instrument-layer/extract/cover source resolver now use that durable mix for selected vocal tracks when valid. Rendered-F0 first reuses a fresh existing assembled render/F0 cache (`fresh-rendered-f0`); it materializes and analyzes the independent mix only when assembled output is stale/missing but exact independent clips are fresh (`fresh-independent-clip-f0`). Stale/unsupported input still falls back to prior assembled-track freshness checks instead of silently using partial clips. Browser Vocal2BGM/shared-generation controls now understand fresh independent provenance, and stale warning copy distinguishes independent-source validity from true old-render fallback.

Validation: TypeScript and production build passed. Focused/backend broader suites passed exit0 (including exact tempo positioning, overlap/cache behavior, Vocal2BGM source selection, stale fallback, and rendered-F0 provenance/cache). Production-browser `tests/test_independent_vocal_generation_inputs_e2e.py` passed exit0: after disabling one clip without rerender and corrupting assembled audio to silence, the UI enabled Vocal2BGM with fresh independent clips, completed the job from a short independent mix, and did not create another SVS render. Evidence: `artifacts/e2e_screenshots/independent_vocal_generation_qa/`.

Independent visible production-browser/backend QC initially found two UI defects: shared generation buttons still blocked despite fresh independent provenance, and stale-warning copy falsely said playback/export used old audio. Both were fixed. Final QC recheck found no defects: all four generation buttons enabled in fresh-independent state, edited stale input blocked all four with correct fallback copy, rendered-F0/cache, exact tempo positions, overlap summing, cache-key sensitivity, reload persistence, narrow zero-overflow, and clean final console/network passed. Evidence: `artifacts/e2e_screenshots/task325_independent_generation_qc/`; recordings under `/home/ubuntu/screencasts/task325-independent-vocal-inputs-qc/` and `/home/ubuntu/screencasts/task325-fix-qc/` on the validation VM.

A final rendered-F0 delta pass fixed two integration defects found during full regression diagnosis: redundant independent-mix pyin extraction could starve interactive API requests when a fresh assembled F0 cache already existed, and PianoRoll still discarded independent rendered pitch merely because the assembled whole track was stale. The endpoint now prefers the fresh assembled cache, requires the assembled file to exist before choosing it, and uses independent extraction only for the stale/missing-assembled case; PianoRoll accepts either fresh assembled or fresh independent provenance. Independent delta QC found no defects: browser/API initial render returned `fresh-rendered-f0` with unchanged cache mtime and no independent mix creation, cached response measured about 35ms, disabled-clip state returned `fresh-independent-clip-f0`, fixed-brush rendered-pitch input remained usable, edited stale clips returned controlled 409 and disabled generation controls, and narrow/final console/network health stayed clean. Evidence: `artifacts/e2e_screenshots/task325_independent_generation_qc/F0_DELTA_ADDENDUM.md`; recording `/home/ubuntu/screencasts/task325-f0-delta-qc/task325-f0-delta-qc-edited.mp4` on the validation VM.

Final edge/race hardening before completion: independent mixes now use the same final-channel mono duplication and 0.98 peak scaling as assembled clip rendering, with cache schema `independent-vocal-mix-v2`; regression coverage proves overlap limiting and no silent right channel. Independent mix-delta QC confirmed those behaviors and found one intermittent concurrency defect: concurrent first rendered-F0 extraction could read a partially written JSON cache as HTTP 500. F0 cache publication is now atomic via unique temporary file plus `os.replace`; focused retest passed 48/48 concurrent first-cache requests with HTTP 200 `fresh-independent-clip-f0` and no recurrence. Evidence: `artifacts/e2e_screenshots/task325_independent_generation_qc/MIX_DELTA_ADDENDUM.md`, `artifacts/e2e_screenshots/task325_independent_generation_qc/F0_RACE_FIX_ADDENDUM.md`; recording `/home/ubuntu/screencasts/task325-mix-delta-qc/task325-mix-delta-qc-edited.mp4` on the validation VM.

## Task326 — exact integer-piece shaped tempo clip-local rendering

Expanded the clip-local vocal rendering subset for shaped curved tempo transitions. Because OpenACE's public curved timing is already a 64-piece piecewise-linear approximation, curved segments whose piece boundaries land exactly on integer ticks are expanded into equivalent plain-linear tempo pieces before clip-local translation; common bar-length spans such as 1920 ticks are exact. Segments whose boundaries require fractional ticks still use whole-track fallback rather than approximating. Backend/frontend expanded endpoint quantization now uses matching half-up nine-decimal canonicalization. Validation: focused backend tests, TypeScript, production build passed. Independent curved browser/API QC verified exact arrangement placement within 1.9ms, clip-local render/cache reuse, undo/redo/reload, frontend/backend hash equality, fresh-independent generation controls/F0, span-480 fallback, zero overflow, clean console/network; final no-defect evidence `artifacts/e2e_screenshots/task326_hash_fix2_retest/`, recording `/home/ubuntu/screencasts/task326-hash-fix2-retest/task326-hash-fix2-retest-edited.mp4`.

## Task327 — exact cross-boundary legacy Vocal Control clip-local rendering

Implemented exact localization of legacy track-level Vocal Control inside clip shells. The localized input uses the stable combined legacy/in-shell clip vertex sequence, inserts carried clip-start anchors when required, and appends an end boundary vertex so linear interpolation across the shell remains mathematically equivalent instead of flattening. It preserves step transitions, before-first/after-last constants, exact-start clip overrides, same-tick ordering, and end-boundary ownership; duplicate same-tick legacy points still fall back to whole-track rendering. Backend/frontend clip-input fingerprints now omit semantic-null `absolute_pitch` consistently, and nine-decimal numeric canonicalization matches JavaScript tie rounding.

Validation before final regression: focused backend tests passed explicit exit0 for linear/step/constant envelopes, exact-start overrides, duplicate fallback, and deterministic boundary/grid/random equivalence across 12 mixed envelopes; TypeScript and production frontend build passed. Independent visible production-browser/backend QC first found two defects (linear flattening and hash mismatch), then after fixes found no defects: envelope equivalence within `1.2e-16`, frontend/backend hash `fc297a98b454b265` equality, clip-local render/edit cache reuse, undo/redo, fresh-independent rendered-F0/generation controls, reload persistence, duplicate fallback, narrow layout, and clean console/network. Evidence: `artifacts/e2e_screenshots/task327_defect_fix_retest/`; recording `/home/ubuntu/screencasts/task327-defect-fix-retest/task327-defect-fix-retest-edited.mp4` on the validation VM.

Final full regression status: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` explicit exit 0 on the final implementation tree.

## Task328 — cross-clip melisma continuation carry-in

Implemented symbolic continuation carry-in for durable vocal clips whose first note is `-`. The backend derives the nearest preceding active sung lyric, effective language, and phoneme symbols as a clip input seed; backend/frontend fingerprints hash that seed; and the render service passes it into SoulX score metadata so the first continuation is emitted as upstream note type `3` with the correct source lyric/token. Editing source lyric/language invalidates both source and dependent continuation clips while unrelated clips remain cache-reusable. Disabled-source or otherwise seedless input still uses conservative whole-track fallback. This is not a claim of exact undocumented neural cross-boundary context.

Validation: focused backend suites passed explicit exit0; fixture integration verified seed delivery plus first+dependent re-render with exactly one unrelated cache reuse; direct metadata tests verified type `3`, text `你`, token `zh_ni3`, and representable custom English override conversion; TypeScript and production frontend build passed. Production-browser `tests/test_cross_clip_melisma_render_e2e.py` passed explicit exit0 after hardening job polling for the longer three-clip render. Independent visible production-browser/backend QC found no defects: compiled frontend/backend seeded hashes matched exactly, fresh-independent generation/F0 persisted across reload, seed-sensitive lyric/language invalidation was exact, disabled-source fallback remained conservative, undo/redo/step localization/narrow layout/console/network health passed, and claim inspection found no neural-exactness overstatement. Evidence: `artifacts/e2e_screenshots/cross_clip_melisma_qa/`, `artifacts/e2e_screenshots/task328_cross_clip_melisma_qc/`; recording `/home/ubuntu/screencasts/task328-crossclip-melisma-qc/task328-crossclip-melisma-qc-edited.mp4` on the validation VM.

Final full regression `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0.


## Task331 — outside-shell breath overlays in clip-local rendering

Expanded the bounded clip-local vocal-rendering subset for active breath events outside durable clip shells. These breaths remain truthful post-render donor-noise overlays rather than neural conditioning inputs: they are excluded from per-clip neural input/fingerprints, then applied once to the assembled arrangement-timeline vocal at original project tempo positions using the same reference-voice/rendered-vocal donor extraction semantics. In-shell breath ownership is unchanged. Outside overlays conservatively prevent per-clip-only independent-source substitution because no individual clip owns the gap audio; the assembled output remains authoritative. Trailing active gap breaths now extend the in-memory assembly through their authored end before donor overlay processing, so disabling a downstream clip does not omit or misreport them.

Validation: focused backend suites passed explicit exit0 for ownership/fingerprint movement, conservative independent-source rejection, exact neural-cache reuse after intensity-only edits, quantitative overlay RMS increases, and trailing-output extension. TypeScript and production frontend build passed explicit exit0. Production-browser `tests/test_gap_breath_clip_render_e2e.py` passed explicit exit0: two separated clips rendered clip-locally with one real-donor overlay, intensity-only edits reused both clip caches, the UI truthfully used the selected assembled render rather than independent clips, stale unrendered edits blocked generation controls, and final console/network/overflow checks were clean. Evidence: `artifacts/e2e_screenshots/gap_breath_clip_qa/`.

Independent visible production-browser/backend QC initially confirmed the core behavior and found one trailing-span edge defect. After the padding fix, independent retest found no defects: exact project-tempo overlay span 1.5000417–1.9999167s, output extended exactly to the 2.0s breath end, pre-overlay RMS was exactly zero, overlay RMS about 0.03537, active clip cache was reused, in-shell assembled/cache RMS ratio was exactly 1.0 (no double application), simultaneous in-shell+gap events produced two truthful overlays, conservative freshness/backend agreement held, undo/reload/narrow-layout/console/network checks passed, and claim inspection found no exact-neural overstatement. Evidence: `artifacts/e2e_screenshots/task331_gap_breath_qc/`; recordings `/home/ubuntu/screencasts/task331-gap-breath-qc/task331-gap-breath-qc-edited.mp4` and `/home/ubuntu/screencasts/task331-trailing-fix-retest/task331-trailing-fix-retest-edited.mp4` on the validation VM.

Final full regression `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the final implementation tree.

## Task332 — truthful breath outcome reporting

Render completion and diagnostic provenance now propagate the real breath-processing outcome instead of collapsing it to an applied count. Whole-track rendering, clip-local cache metadata (`vocal-clip-v2`), and outside-shell overlay aggregation carry applied count, skipped count, and donor availability. Activation-filtered breath semantics are used for final reporting, so breaths inside disabled clips do not produce false donor-failure text; donor-available out-of-range/too-short events are distinguished from missing donors; expression lanes no longer hide breath failures; mixed applied/skipped outcomes report both. No synthetic or neural breath behavior is claimed.

Validation: focused backend regressions passed explicit exit0 for inactive disabled-clip breaths, donor-available 1-tick skips, outside-shell overlays, and trailing overlays; broader clip-local/fixture/production-browser suites passed explicit exit0. Independent visible production-browser/API QC found no defects: v2 cache metadata/reuse exact, disabled-clip breath produced plain completion, 1-tick skip message matched API/UI, Dynamic+no-donor reported both outcomes with measured gap RMS exactly zero, mixed applied+skipped outcomes were truthful in clip-local and whole-track modes, reload/layout/console/network health passed, and claim inspection found no neural overstatement. Evidence: `artifacts/e2e_screenshots/task332_breath_reporting_qc/`; recording `/home/ubuntu/screencasts/task332-breath-reporting-qc/task332-breath-reporting-qc-edited.mp4` on the validation VM.

Final full regression `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the final implementation tree.

## Task333 — independent vocal generation-input cache recovery

Hardened the content-addressed independent vocal mix cache used as the exact generation input for Vocal2BGM/instrument-layer/extract/cover when all active clips are fresh. Cached mixes now have atomic SHA-256 sidecars; reuse requires a readable soundfile plus a byte-for-byte checksum match. Missing audio, missing/stale sidecars, invalid headers, and valid-header payload corruption are discarded and rebuilt through the same deterministic content-addressed cache path.

Music-generation job execution and backend-restart recovery now identify durable inputs inside the project `vocal_independent_mixes` cache directory and attempt exact-identity restoration before ACE-Step dispatch. If the original mix filename can no longer be reproduced because the clip/project input changed, recovery fails loudly with `recreate the generation job` rather than silently substituting different vocal audio. Non-independent user/source paths are not reinterpreted as cache files.

Validation: focused backend regressions passed explicit exit0 for missing audio, invalid header, valid-header payload corruption, missing sidecar, byte-exact rebuild, changed-input refusal, and restart recovery integration. Broader clip-local/independent playback/generation-input production-browser suites passed explicit exit0 before the final checksum-cleanup refinement, and the focused cache tests passed after it.

Independent visible production-browser/backend QC found no confirmed defects. It verified genuine SIGKILL backend-restart recovery for missing, payload-corrupt, and sidecarless caches; exact filename/content restoration; visible controlled changed-input failure; assembled-render fallback with outside-shell breaths; independent rendered-F0; undo/reload; cache hygiene/no temporary leaks; zero overflow; and clean final console/network health. Evidence: `artifacts/e2e_screenshots/task333_mix_recovery_qc/`.

Final full regression `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the final implementation tree with the progress stream accounting for 596 outcomes: 595 passed, 1 skipped. TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` also passed.

## Task334 — truthful open premade voice slice

Implemented and verified a bounded out-of-the-box voice source: immutable Apache-2.0 SoulX-Singer Mandarin/English demo references are bundled with license/notice files, exposed through backend/CLI/MCP/API metadata, served for preview, usable in render/placement/replacement/Unison flows, protected from rename/delete, and trimmable into mutable custom copies that preserve source license/language/tags. The production Voice Library separates open demo and custom zero-shot tabs and truthfully labels the voices as not ACE Studio proprietary voices.

Focused backend regressions `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests/test_voice_library.py tests/test_vocal_unison.py` passed explicit exit0 after derivative-provenance hardening; TypeScript `npx tsc --noEmit -p frontend` and production `npm --prefix frontend run build` passed. Independent visible production-browser/backend QC verified tab/card truth, exact MP3 preview response/browser duration, drag assignment and durable clip creation, fixture render nonzero output, immutable UI/API controls, exact trim duration/provenance, custom-copy mutability, reload persistence, path validation, scrolling/layout, and clean console/network. Initial cosmetic horizontal-scrollbar defect was fixed and independently retested with no open defects. Evidence: `artifacts/e2e_screenshots/task334_premade_voices_qc/`; recordings `/home/ubuntu/screencasts/task334-premade-voices-qc/task334-premade-voices-qc-edited.mp4` and `/home/ubuntu/screencasts/task334-delta-recheck/task334-delta-recheck-edited.mp4` on the validation VM.

Task334 final full regression `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the final implementation tree after updating the legacy Voice Library browser fixture for the new default premade tab.

## Task335 — Voice Library local search/filter/likes/recent slice

Implemented and verified persistent local voice-library likes/recent state, validated/pruned voice IDs, FastAPI/CLI/MCP state atoms, truthful search over real metadata, language/quality filters, compact All/Demo/User/Likes/Recent tabs, heart controls, expandable full provenance/metrics/trim-lineage info, and Recent recording only after successful assignment/placement/replacement/Unison use.

Focused `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q tests/test_voice_library.py tests/test_voice_library_canvas_e2e.py` passed explicit exit0; TypeScript and production build passed. Independent production-browser/backend/file/CLI/MCP QC verified search/filter truth, likes persistence across reload/restart, exact Recent semantics including invalid-action exclusion, stale-voice pruning, placement/assignment/render regressions, API 404s, state atomicity, narrow layout, and clean console/network. Initial QC found a real card-visibility defect and then a missing-full-license defect; both were fixed and independently retested. Final independent QC reported no remaining defects. Evidence: `artifacts/e2e_screenshots/task335_voice_library_qc/`; recordings `/home/ubuntu/screencasts/task335-voice-library-qc/task335-voice-library-qc-edited.mp4`, `/home/ubuntu/screencasts/task335-delta-visibility-qc/task335-delta-visibility-qc-edited.mp4`, and `/home/ubuntu/screencasts/task335-qc2-license-delta/task335-qc2-license-delta-edited.mp4` on the validation VM.

## Task336 — bounded instrument pitch-effect articulation depth

Implemented ACE-documented Glissando, Scoop, and Arp-fall as truthful bounded MIDI-DDSP input transformations rather than fake neural articulation conditioning. Glissando chromatically steps from the previous monophonic lane-note pitch into the target; scoop steps up from up to two semitones below; arp-fall sustains then steps down up to three semitones in a rapid tail. Total duration and monophonic non-overlap are preserved, transforms are time-capped, first-note/too-short cases remain neutral, conversion still strips AI-only articulation payload, and Growl/Split-tones/continuous neural slide internals remain absent rather than faked.

Focused backend tests passed explicit exit0 for exact stepped sequences, duration preservation, monotone non-overlap, exported MIDI pitches, short-note fallback, prior articulation regressions, invalid controlled 422, and conversion stripping. Production-browser `tests/test_instrument_articulation_e2e.py` passed explicit exit0 for visible dropdown options, scoop assignment/reload persistence, undo/copy semantics, truth copy, narrow layout, and clean console/network. TypeScript/build passed. Independent visible production-browser/backend QC found no remaining defects across assignments/reload/undo/copy/duplicate/narrow layout, exact sequences, duration/non-overlap, first-note/short-note fallbacks, conversion stripping, controlled validation, vibrato/custom-driver truth, and final console/network health. Evidence: `artifacts/e2e_screenshots/task336_articulation_depth_qc/`; recording `/home/ubuntu/screencasts/task336-articulation-depth-qc/task336-articulation-depth-qc-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit0.

## Task337 — continuous instrument pitch conditioning validation

Validated upstream MIDI-DDSP internals before implementation: inference `q_pitch` is a continuous per-frame tensor consumed by `ExpressionMidiDecoder`/the f0 decoder, but the stock CLI builds it only from integer notes and ignores pitchbend. OpenACE now keeps portable MIDI export truthful with stepped integer-note glissando/scoop while custom-driver neural rendering preserves whole written notes and injects bounded continuous linear MIDI-pitch contours directly into per-frame `q_pitch`. Glissando uses the previous monophonic lane-note pitch over `min(0.28s, duration*45%)`; scoop bends up from up to two semitones below over `min(0.18s, duration*45%)`; first-note/too-short cases remain neutral. Arp-fall intentionally remains a stepped series because ACE documents a rapid series of notes. Stock-only rendering fails loudly when continuous pitch is authored.

Focused/full AI-instrument backend tests and production-browser articulation test passed explicit exit0; TypeScript/build passed. A real local MIDI-DDSP violin probe compared identical constant-vs-overridden input and completed exit0 for both renders. Driver report: one applied glissando contour, `60→63`, 70 transition frames, final exactly 63. Measured control f0 early/mid-glide means were -2.459/-0.964 MIDI semitones versus constant baseline while post-glide/end differences were only -0.051/-0.030 semitones, demonstrating a real smooth rise rather than metadata-only behavior. Evidence: `artifacts/e2e_screenshots/task337_continuous_pitch_qc/real_continuous_pitch_f0.png` and `real_continuous_pitch_probe.json`. Independent visible production-browser/backend/docs QC found no remaining defects across UI semantics, persistence/clipboard/undo, portable-vs-neural render input sequences, sidecar ordering/multi-lane/vibrato interaction, pure q_pitch/rest isolation, stock fallback, conversion/validation regressions, documentation consistency, narrow layout, and final console/network health. QC evidence: `artifacts/e2e_screenshots/task337_continuous_pitch_qc/`; recording `/home/ubuntu/screencasts/task337-continuous-pitch-qc/task337-continuous-pitch-qc-edited.mp4` on the validation VM. A focused post-copy delta QC also passed the final vibrato-inclusive truth copy at 1400px/760px with clean health; recording `/home/ubuntu/screencasts/task337-postcopy-truth-delta/task337-postcopy-truth-delta-edited.mp4` on the validation VM. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the implementation tree after this copy correction.

## Task338 — fractional-boundary curved-tempo clip-local rendering

Closed the remaining shaped-tempo clip-local fallback mathematically rather than approximating it. OpenACE's public curved tempo transition is already a deterministic 64-piece linear approximation. When a curved span is not divisible by 64, the self-contained clip render input now scales local PPQ plus all localized note, breath, automation, and tempo tick positions by 64; because tick positions and PPQ scale together, musical timing is invariant while every public curved-piece boundary becomes an exact integer. Curves ending at or before a clip start remain unscaled because their boundary value is already carried by the initial local BPM. Backend/frontend fingerprint construction mirrors the same scale decision and quantized expansion.

Validation before independent QC: focused `tests/test_vocal_clip_render_input.py tests/test_clip_local_vocal_render.py` passed explicit exit0, including exact global/local timing and BPM equality at fractional positions, scaled note positions, render-mode conversion of the former span-480 fallback, and preservation of whole-track fallback for invalid initial melisma. TypeScript and production build passed explicit exit0. Production-browser `tests/test_clip_local_vocal_render_e2e.py` passed explicit exit0 with a fractional curved tempo map, three clip-local renders, cache reuse, undo, reload, narrow layout, and clean console/network. Independent visible production-browser/backend/docs QC found no remaining defects: scaling decisions exact, maximum timing error 6.347e-13s and inverse-tick error 1.330e-11 scaled ticks, notes/breaths/envelopes invariant, frontend/backend fingerprints exactly matched scaled and unscaled clips, visible renders used clip-local mode with 2/3 cache reuse after a third-clip edit, independent freshness/master export/arrangement placement passed, divisible/plain/step regressions and duplicate-automation/initial-melisma fallbacks passed, and narrow/console/network health was clean. Evidence: `artifacts/e2e_screenshots/task338_scaled_tempo_qc/`; recording `artifacts/e2e_screenshots/task338_scaled_tempo_qc/task338_scaled_tempo_qc.mp4`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed explicit exit0. One unrelated full-suite FX-library timing flake exposed by the first run was hardened test-side by waiting for the actual rendered FX names rather than fixed 250ms delays; the focused test then passed and the second full run was green.

## Task339 — outside-breath independent generation-input mixes

Closed the remaining generation-input false fallback for valid clip-local vocals with breath markers in gaps or trailers. Raw interactive per-clip playback/export remains conservative because no individual clip owns that overlay, but offline generation-input and rendered-F0 buffers are arrangement-timeline mixes and can represent the exact semantics: fresh clip sources are mixed at arrangement positions, then only unowned active breaths are applied once with the same real donor-noise post-render path used by assembled rendering. The content-addressed mix schema now includes outside-breath timing/duration/intensity/timbre plus reference-donor content identity, while retaining source SHA-256 identity, atomic WAV/checksum writes, and exact rebuild-or-fail recovery. Interactive strict source validation still rejects unowned overlays for raw playback/export rather than silently omitting breaths.

Validation before independent QC: focused `tests/test_clip_local_vocal_render.py tests/test_vocal_clip_render_input.py` passed explicit exit0, including assembled-vs-independent waveform agreement within 3e-4, nonzero donor overlay, exact unchanged-cache reuse, and intensity-edit cache invalidation without neural rerender. TypeScript and production build passed explicit exit0. Production-browser `tests/test_independent_vocal_generation_inputs_e2e.py` passed explicit exit0 with a gap breath edited after rendering, the second clip disabled, the assembled render deliberately silenced, and no second SVS job: the UI remained enabled through fresh independent generation-mix semantics, Vocal2BGM consumed `vocal_independent_mixes`, and overlay RMS dropped truthfully with intensity while remaining nonzero. Independent visible production-browser/backend/docs QC found no remaining defects: independent/assembled waveform diff was exactly 0 over 4s with gap and trailing overlays, cache invalidation covered intensity/timbre/timing/reference content, missing donor inserted no fake noise, strict playback/export remained conservative, all generation/rendered-F0 resolutions used fresh mixes, SHA256 recovery rebuilt exact bytes and rejected changed projects, stale/disabled/whole-track/no-breath/tempo regressions passed, undo/reload/UI narrow/console/network health were clean, and visible Vocal2BGM completed from the independent mix without another SVS job. Evidence: `artifacts/e2e_screenshots/task339_breath_generation_mix_qc/`; recording `artifacts/e2e_screenshots/task339_breath_generation_mix_qc/task339_breath_generation_mix_qc.mp4`.

The first final regression exposed only stale browser-test copy/behavior assumptions in cross-clip and gap-breath tests; both were updated to the intentional independent-generation-mix semantics. Focused reruns of those tests passed explicit exit0, and final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the unchanged implementation tree.

## Task340 — outside-breath independent playback/export

Extended the exact independent arrangement-timeline mix into browser playback and master/stem export for the remaining case raw per-clip scheduling cannot represent: active breath markers in gaps or trailers. When no unowned overlay exists, playback/export still schedule/mix fresh raw per-clip sources exactly as before. When an unowned overlay exists and all clip-local provenance is fresh, the backend materializes the same content-addressed independent mix used by generation inputs; browser playback fetches that cache at tick zero through a new snapshot-aware endpoint, while export uses the same reusable assembly helper before track room/effects/mix processing. This does not pretend any individual clip owns gap audio, does not synthesize donor noise in the frontend, and does not force a whole-track neural rerender. The endpoint accepts the browser's current project snapshot only for validation/cache identity and does not persist it, eliminating the debounced-save race for just-edited breath settings; stale/unsupported input still falls back conservatively to assembled-render behavior.

Validation before independent QC: focused backend coverage passed explicit exit0, including nonzero master-export overlay after the assembled render was deliberately silenced. Production-browser `tests/test_clip_independent_vocal_playback_e2e.py::test_gap_breath_playback_uses_materialized_independent_mix` passed explicit exit0: the no-body endpoint materialized a `vocal_independent_mixes` cache, visible playback reached nonzero loudness despite the silenced assembled render, the browser requested the independent-mix endpoint/cache, and no extra SVS job was created. TypeScript and production build passed explicit exit0.

Independent visible production-browser/backend/docs QC initially found one low-severity stale `KNOWN_ISSUES.md` sentence and no runtime defect. The sentence was corrected and delta QC passed; merged task340 QC reported 41/41 checks passing. Verified evidence included assembled-vs-independent waveform agreement with gap/trailing overlays (max diff 1.189e-7 over 4s), once-only overlay RMS, sample-exact export track/stem behavior after assembled silence (max diffs 2.98e-8 and 1.192e-7), unchanged-cache reuse plus invalidation on intensity/timing/timbre/reference content, stale-input conservative fallback, strict no-breath raw-clip playback without endpoint use, step/fractional-curved tempo placement, snapshot cache identity/non-persistence/409 rejection, undo/reload/truth copy, narrow zero-overflow, clean console/network, and visible playback at max −15.6 with zeroed assembled audio. Evidence: `artifacts/e2e_screenshots/task340_independent_playback_export_qc/`; recording `artifacts/e2e_screenshots/task340_independent_playback_export_qc/task340_independent_playback_export_qc.mp4`.

Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the unchanged implementation tree after independent QC and documentation correction.

## Task341 — bounded instrument brightness expression-control foundation

Implemented a truthful Brightness Expression foundation for AI-instrument clips using the same audited MIDI-DDSP scalar conditioning path as vibrato. Clip-local `brightness` intensity anchors (0–127) persist in project data, are exposed only in the AI-instrument controller lane, support brush painting/right-click-drag erase/undo/redo/reload persistence, propagate through existing split/copy/range controller infrastructure, hide on General MIDI, and strip during whole-clip and arrangement-range conversion. The lane is sampled once at each note onset because MIDI-DDSP conditioning is per-note scalar; this is an explicit OpenACE interpretation, not exact undocumented ACE painted-region internals or proprietary timbre parity.

Rendering sends brightness through the lane-ordered custom-driver sidecar. `openace/engines/midi_ddsp_render.py` now applies generalized scalar vibrato/brightness overrides only to non-rest note rows while preserving upstream-generated conditioning for uncontrolled notes. If only the stock CLI fallback exists and authored brightness is present, rendering fails loudly instead of silently discarding the control. The initial independent QC pass caught stale vibrato-only RenderPanel copy; it was corrected to vibrato/brightness before final validation.

Validation: focused `tests/test_ai_instruments.py` passed explicit exit0 for schema bounds/rejection, onset sampling, explicit-zero semantics, absent-lane preservation, mixed controlled/uncontrolled ordering, conversion stripping, custom-driver row mapping around rests, sidecar delivery, and stock fallback loud failure. TypeScript and production build passed explicit exit0. Production-browser `tests/test_instrument_vibrato_e2e.py` passed explicit exit0 for lane visibility, brightness brush persistence, reload persistence, existing vibrato erase/undo regression, truth copy, narrow layout, and clean console/network. A real local MIDI-DDSP violin probe completed exit0 for otherwise identical brightness 0/1 input: exact conditioned values 0.0/1.0, 32000 frames at 16kHz for both outputs, spectral centroid 560.876845611234Hz vs 2812.510193750588Hz (+2251.633348139354Hz), normalized mean absolute waveform difference 0.161978926279783. Independent visible production-browser/backend QC passed schema/onset/zero/absence/conversion/rest-row/stock-fallback assertions, independently recomputed a large positive spectral-centroid shift (+2327.814Hz by its mono full-file method) and exact normalized difference 0.16197893, verified 13 painted anchors/right-drag erase/undo/redo/reload persistence/General MIDI hiding/narrow overflow0/console-network health, and found only the fixed RenderPanel copy defect. Evidence: `artifacts/e2e_screenshots/instrument_expression_qa/` and `artifacts/e2e_screenshots/task341_brightness_expression_qc/`, including `QC_REPORT.md`, real probe JSON/WAVs, browser screenshots, and recording.

Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 on the final task341 implementation/documentation tree.

## Task342 — bounded instrument volume/attack expression controls

Implemented bounded Volume and Attack Expression lanes for AI-instrument clips after auditing upstream MIDI-DDSP interpretable conditioning. `volume` is the upstream mean-amplitude conditioning input and `attack` is the upstream attack-noise-level input; both are scalar per-note synthesis conditioning, not continuous automation and not documented ACE proprietary painted-region internals. The lanes persist clip-local 0–127 anchors, are exposed only in the AI-instrument controller lane, support brush painting/reload persistence through the shared controller infrastructure, hide on General MIDI, strip during conversion, sample once per note onset, preserve upstream-generated values when absent, and keep explicit zero as a real override. `vol_fluc` and `vol_peak_pos` remain deliberately unexposed as low-level upstream controls without a clear user-facing ACE concept.

The canonical sidecar builder is now `ai_instrument_expression_override_parts` (with a backwards-compatible vibrato-named wrapper), and the custom driver applies generalized vibrato/brightness/volume/attack overrides only to non-rest rows. Stock-only rendering fails loudly for any authored scalar expression rather than silently discarding it.

Validation: focused `tests/test_ai_instruments.py` passed explicit exit0 for schema acceptance/rejection, onset sampling, explicit zero/absent-lane behavior, conversion stripping, generalized rest-row mapping, sidecar delivery, and stock fallback loud failure for volume and attack. TypeScript and production build passed explicit exit0. Production-browser `tests/test_instrument_vibrato_e2e.py` passed explicit exit0 for all four lane options, Volume painting and exact reload persistence, Vibrato erase/undo regression, Brightness painting/reload regression, truthful custom-driver copy, narrow layout, and clean console/network. Real local MIDI-DDSP violin probes completed exit0 for volume/attack 0-vs-1 overrides with exact conditioned values. Volume output RMS changed from 0.000397961132187175 to 0.09576126339173895 (ratio 240.62968879759615). Attack output RMS ratio was 0.830546213678151 while onset high-frequency ratio rose by 0.1843665878871207, spectral centroid rose by 408.6159782858815Hz, and normalized waveform difference was 0.18386103187515118, demonstrating real attack-noise conditioning rather than metadata-only behavior. Independent testing-agent QC found no defects across schema/sidecar/rest-row/conversion/stock-fallback behavior, independent real-audio recomputation, visible production-browser painting/erase/undo/redo/reload, General MIDI hiding, narrow layout, console/network health, and documentation truthfulness. Full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit rc0 after all implementation/docs changes; unrelated artifact mutations were restored. Evidence: `artifacts/e2e_screenshots/task342_volume_attack_expression_qc/real_volume_attack_probe.json`, QC report/JSONs/recording, the four probe WAVs, and regenerated browser evidence in `artifacts/e2e_screenshots/instrument_expression_qa/`.

## Task343 — persistent arrangement clipboard

Implemented bounded persistence for the existing arrangement clipboard across browser reload. Copy operations now write a versioned JSON snapshot of the four real clipboard families—audio pieces, MIDI clips, vocal ranges, and whole-vocal clipboard payloads—to browser-local storage (`openace-arrangement-clipboard-v1`), while paste logic and the atomic server-side endpoints remain unchanged. Reloaded arrangements lazily restore those clipboard families so copied content remains pasteable after React refs are destroyed. Storage failure is non-fatal and leaves the prior memory-local copy workflow intact. This is deliberately **not** OS/system clipboard integration and is not described as such.

The loader validates malformed/corrupt snapshots defensively before exposing paste: wrong versions, non-object entries, invalid audio/MIDI clip shell geometry, invalid MIDI note/controller ranges, empty vocal-range note lists, invalid vocal notes, malformed whole-vocal breath entries/automation envelopes, and missing/invalid whole-vocal payload clip shells are filtered rather than creating enabled controls that deterministically fail. This is bounded schema validation rather than a duplicate of every backend rule; backend validation remains the final authority for context-dependent collisions and deep project compatibility. Copying a mixed/audio/MIDI range now also clears stale whole-vocal clipboard state, matching the existing single-type replacement semantics.

Validation: TypeScript and production build passed explicit exit0. Focused production-browser `tests/test_midi_clip_clipboard_e2e.py` passed explicit exit0 with malformed-storage disabled-paste regression, valid MIDI clipboard serialization, page reload, exact paste at tick 1200 with fresh ID/pitch 60, subsequent duplicate/delete/undo/import regressions, zero horizontal overflow, and clean console state. Initial independent QC confirmed MIDI and whole-vocal reload persistence, type replacement, collision atomicity, undo/redo, storage-failure memory fallback, narrow layout, and clean health, but found shallow malformed entries could still create enabled dead paste plus a stale historical documentation sentence. Deep validation and the documentation clarification were implemented in response; focused browser validation passed again after the fix. A second delta QC found one residual malformed-breath validation hole; breath/automation plus nested clipboard shape validation was hardened, and the final independent delta QC reported no remaining meaningful defects. Final QC verified exact malformed breath/automation filtering, valid MIDI reload paste at tick 1200/pitch 60, valid whole-vocal reload paste at tick 2520 without over-filtering, truthful bounded documentation, and clean final console/page/network health. Evidence: `artifacts/e2e_screenshots/midi_clip_clipboard_qa/01_midi_clip_clipboard_import.png` and QC artifacts/recordings under `artifacts/e2e_screenshots/task343_arrangement_clipboard_qc/`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit rc0; unrelated artifact mutations were restored.



## Task364 — truthful Monkey's Audio arrangement import

Implemented bounded `.ape` support across arrangement audio drag/batch placement, media-library recognition, FastAPI/CLI/MCP import paths, backend audio consumption, and browser playback/waveform. ffmpeg exact PCM decode measures APE imports; `read_audio` now falls back to ffmpeg float PCM for ffmpeg-only formats; uploaded APE browser URLs decode through an atomic SHA256 PCM24 cache outside static uploads. Cache generation/deletion share a global lifecycle lock so duplicate sources share cache, final-source deletion prunes it, deletion waits behind in-flight decode, and old static cache exposure is impossible.

Final clean-tree full suite passed explicit rc0: `674 passed, 1 skipped, 18 warnings in 1175.59s`. Validation before that full suite: TypeScript and production build passed explicit rc0. Focused `tests/test_audio_file_drag_import.py tests/test_ape_audio_import_e2e.py tests/test_audio_file_drag_e2e.py tests/test_mixed_file_batch_drag_e2e.py` passed explicit rc0 (11/11), including exact 16,317-frame/44.1kHz/0.37s decode, master export, API/media/decode endpoint, duplicate cache retention/final prune, browser drag/reload/layout, frontend decoded-audio resource use, direct browser `decodeAudioData`, and existing compressed/mixed regressions. Independent adversarial QC first found cache deletion/static exposure plus test flakiness, then forced decode/delete and duplicate-delete races; all were fixed. Final independent QC reported **no implementation defect** in the tested final-delta scope. Evidence/report: `artifacts/e2e_screenshots/ape_audio_import_qa/` including `TASK364_FINAL_RACE_QC_REPORT.md`.

Truth boundary: bounded arrangement/media-library `.ape` import/playback/export through ffmpeg decode only; no native browser APE support, generalized codec SDK integration, or exact ACE complete-format-list parity is claimed. Voice-reference upload formats remain separately bounded. Exact occupied sequential lane reuse/insertion and OS-level file-manager integration remain unclaimed.

## Task363 — bounded common-scale catalog expansion

Implemented a truthful shared 12-type OpenACE common-scale catalog in `frontend/src/scales.ts`: Major, Natural minor (legacy `minor` key preserved), Harmonic minor, ascending Melodic minor, Major/Minor pentatonic, Minor blues, Dorian, Phrygian, Lydian, Mixolydian, and Locrian. `ScaleKeyControls` now derives labels/options from the shared catalog, both editor families sanitize unknown stored scale types to Major, and scale highlighting plus Fold compression share `scalePitchClasses` rather than diverging.

Validation: TypeScript and production build passed explicit rc0. New production-browser `tests/test_scale_catalog_e2e.py` passed explicit rc0 for exact A harmonic-minor General MIDI row treatment (A/G# highlighted, G unchanged), dynamic option labels, persistence/reload, and C Lydian vocal rows (F# highlighted, F unchanged). Combined with legacy `tests/test_scale_chord_background_e2e.py`, focused scale regressions passed explicit rc0 (5/5). Independent visible-browser QC reported **no implementation defect** after testing every scale type on the real canvas against independent pitch-class expectations, legacy `minor` compatibility, unknown-type fallback, shared highlight/fold source, C Locrian fold compression, and clean console/page health. Evidence/recording: `artifacts/e2e_screenshots/scale_catalog_qa/` including `task363_scale_catalog_qc.mp4`. Exact final full validation: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` finished explicit rc0 with `670 passed, 1 skipped, 18 warnings in 1173.19s (0:19:33)`.

Truth boundary: explicit bounded OpenACE common-scale catalog only. ACE Studio's exact/full proprietary scale catalog, proprietary folding microbehavior, and exact visual microstructure remain undocumented/unclaimed. Invalid stored localStorage values are runtime-sanitized but not rewritten in place.

## Task362 — persistent vocal automation clipboard

Implemented browser-local plus best-effort system clipboard persistence for vocal automation range copy/paste. The versioned `openace-vocal-automation-clipboard` payload preserves exact lane/span/delta-tick/value/curve data and pitch `voiced` flags; valid external payloads take precedence, unrelated text or permission failure falls back internally, malformed marked payloads and lane mismatches are loud no-ops, and paste controls remain available for external-only clipboard data. Hover-scoped Ctrl/⌘+C and real ClipboardEvent Ctrl/⌘+V avoid cross-editor interference. Piano-roll note paste was corrected from global keydown suppression to ClipboardEvent handling: unrelated/internal fallback is hover-scoped, while valid or malformed OpenACE-note-marked payloads remain pasteable after keyboard-centric cross-track selection so legacy cross-vocal-track Ctrl/⌘+V is not broken.

Validation: TypeScript/build passed explicit rc0. New `tests/test_vocal_automation_clipboard_e2e.py` passed explicit rc0; focused piano-note/GM/arrangement/signature clipboard regressions passed explicit rc0 (5 tests). Independent visible-browser QC reported **no implementation defect** across exact dynamic and pitch voiced preservation, system precedence, reload/unrelated/permission fallback, malformed/lane-mismatch loud nonmutation, empty/external-only paste, undo/redo, piano-roll cross-track regression, arrangement/signature noninterference, zero overflow, and clean console/network. Evidence/recordings: `artifacts/e2e_screenshots/vocal_automation_clipboard_qa/` including `task362_automation_clipboard_qc.mp4`. Exact final full validation after the cross-track paste regression fix: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` finished explicit rc0 with `669 passed, 1 skipped, 18 warnings in 1151.17s (0:19:11)`.

Truth boundary: explicit OpenACE lane-scoped automation semantics only; no unified note/GM/automation clipboard, proprietary ACE internals, breath/phoneme clipboard, cross-lane reparsing, or guaranteed OS/cross-browser synchronization is claimed.

## Task361 — bounded General MIDI clipboard persistence

Implemented browser-local plus best-effort system clipboard persistence for clip-local General MIDI notes and controller anchors. The versioned compound `openace-general-midi-clipboard` payload preserves exact note geometry/velocity/articulation and controller key/tick/value data, records note/controller focus for Ctrl/⌘+V, validates malformed marked payloads loudly, uses fresh IDs, and keeps clip-boundary/replacement validation. Paste prefers valid external payloads, falls back for unrelated text or permission failure, uses hover-scoped ClipboardEvent handling so arrangement/signature paste is not intercepted, and exposes viewport-clamped toolbar/context paste controls that work with external-only clipboard data. Right-click controller erasure was removed because it conflicted destructively with context-menu access.

Validation: TypeScript and production build passed explicit rc0. `tests/test_general_midi_clipboard_persistence_e2e.py` passed explicit rc0 for exact payloads, valid-system precedence, reload fallback, malformed nonmutation, and context-menu paste. Focused General MIDI editor/note-editing/note-mover plus arrangement-shortcut/signature regressions passed explicit rc0 (7 tests). Independent visible-browser QC initially found absent context paste, menu viewport overflow, and destructive right-click erasure; all were fixed. Final independent QC reported **no implementation defect** for exact note/controller context paste, external-only paste, malformed loud no-op, controller-right-click nonmutation, menu clamping, arrangement noninterference, zero overflow, and clean console/network. Evidence/recordings: `artifacts/e2e_screenshots/general_midi_clipboard_qa/` including `task361_general_midi_clipboard_qc.mp4` and `task361_context_fix_qc.mp4`. Exact final full validation after the interaction-split fix: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` finished explicit rc0 with `668 passed, 1 skipped, 18 warnings in 1106.90s (0:18:26)`.

Truth boundary: explicit OpenACE compound clipboard semantics only; not unified vocal/GM clipboard, proprietary ACE parity, guaranteed OS/cross-browser synchronization, or cross-lane controller reparsing. MIDI velocity clipboards and non-vocal/unimplemented automation clipboard families remain outside scope; task362 separately covers vocal automation lanes.

## Task360 — persistent system-first piano-roll note clipboard

The vocal piano-roll note clipboard is no longer memory-only within one loaded page. Ctrl/⌘+C and the existing Copy actions now store a versioned `openace-piano-note-clipboard` payload in browser-local storage and best-effort Web Clipboard text. The payload preserves full note musical/expression state: timing, pitch, lyric/language, velocity, phonemes including negative pre-vowel consonant offsets, pitch curves, pitch modulation, vibrato attack/release, and techniques. Paste reads a valid external system payload first, falls back to internal/browser-restored notes for unrelated text or permission failure, and treats malformed or deeply invalid OpenACE-marked payloads as loud no-ops. Pasted notes receive fresh IDs and current target-clip ownership; empty-copy no longer clears the clipboard; duplicate intentionally uses the just-copied internal notes rather than any newer external system payload. Paste controls remain clickable even with empty internal state because valid external-only clipboard data is validated asynchronously rather than hidden behind a dead control.

Validation: TypeScript and production build passed explicit rc0. New production-browser `tests/test_piano_note_clipboard_e2e.py` passed explicit rc0 for exact expression payload preservation, valid-system precedence, external-only toolbar paste after localStorage removal/reload, reload plus unrelated-text fallback, malformed loud nonmutation, layout, and clean console. Focused legacy piano-roll, arrangement clipboard shortcut, and General MIDI note-editing regressions passed explicit rc0 (4 tests). Independent visible production-browser continuation QC reported **no implementation defect**: duplicate-versus-external precedence exact at 1440/2400, keyboard/toolbar/context-menu paste, undo/redo, valid external precedence, unrelated fallback, deep-invalid loud no-op, empty-copy nonclearing, textarea noninterception, cross-track/cross-project target ownership, simulated permission fallback, arrangement/signature noninterference, zero overflow, and clean console. A post-QC paste-control delta also reported **no defect** for external-only toolbar/context paste, empty-clipboard loud nonmutation, and normal internal fallback. Evidence/recordings: `artifacts/e2e_screenshots/piano_note_clipboard_qa/`. Exact final full validation after the paste-control delta: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` finished explicit rc0 with `667 passed, 1 skipped, 18 warnings in 1107.68s (0:18:27)`.

Truth boundary: this is a bounded vocal piano-roll note clipboard implementation and explicit OpenACE clipboard semantics, not proof of undocumented ACE proprietary clipboard internals or guaranteed OS/cross-browser synchronization. Exact ACE overlap/clipboard target internals and physical OS integration beyond best-effort Web Clipboard remain outside scope; task361 separately adds bounded General MIDI note/controller clipboard persistence and task362 separately adds vocal automation clipboard persistence.

## Task359 — arrangement clipboard keyboard shortcuts

- Added hover-scoped arrangement Ctrl/⌘+C and Ctrl/⌘+V shortcuts outside text inputs/editors. Copy priority is active cross-type range, selected audio clip/multi-selection, selected MIDI clip, then selected/active vocal clip, reusing the exact context-menu copy implementations. MIDI/vocal selection clears stale internal audio multi-selection to keep priority unambiguous.
- Ctrl/⌘+V uses the real paste ClipboardEvent rather than keydown interception. Arrangement paste activates only for OpenACE-marked system text (including malformed marked text, which remains a loud no-op) or existing internal/browser-restored arrangement clipboard state; unrelated signature/editor clipboard paste is not blocked. It then reads the valid external system clipboard snapshot before target selection, uses the selected compatible lane or first compatible fallback for single-type clipboard data, and pastes atomically at the arrangement playhead through the same validated `pasteCopiedPart` transaction. Malformed marked payloads, unrelated text, permission failure, empty clipboard, and wrong-type targets retain the task355 loud-no-op/fallback semantics. Menu entries now expose truthful shortcut hints.
- TypeScript and production frontend build passed explicit rc0. New production-browser `tests/test_arrangement_clipboard_shortcuts_e2e.py` passed explicit rc0 for cross-type marquee Ctrl/⌘+C/V exact 2400-tick placement, whole MIDI paste at 3360, corrupt system clipboard loud nonmutation, whole audio paste at 3840 with compatible audio-lane fallback, exact payload geometry, layout, and clean console. Evidence: `artifacts/e2e_screenshots/arrangement_clipboard_shortcuts_qa/`.
- Independent visible production-browser QC reported **no defects**: valid external MIDI clipboard overrides internal audio and pastes exactly at tick 1920, atomic undo restores counts, unrelated clipboard falls back internally, malformed/empty clipboard loud no-ops avoid mutation, cross-type range priority exact at 720 ticks, vocal/MIDI exclusivity works, input-focus and non-arrangement hover guards prevent editor interference, layout overflow is zero, and console/page health is clean. A post-hint accessibility correction restored stable menu accessible names while preserving visible shortcut hints; delta QC verified accessible cursor paste at tick 960, keyboard playhead paste at tick 1920, zero overflow, and clean console. A first full suite exposed signature-lane paste interception and legacy menu-substring regressions; ClipboardEvent gating plus the truthful `Paste copied part at cursor / keyboard playhead` label fixed them. Second delta QC reproduced no defect, and focused new-shortcut/signature/whole-vocal/arrangement regressions passed explicit rc0. Focused legacy partial-range/MIDI clipboard regressions passed explicit rc0. Evidence/recording: `artifacts/e2e_screenshots/arrangement_clipboard_shortcuts_qa/TASK359_QC_REPORT.md`, `TASK359_ACCESSIBILITY_DELTA.md`, and `task359_arrangement_clipboard_shortcuts_qc.mp4`.
- Truth boundary: hover-scoped arrangement shortcuts only; keyboard paste-at-playhead and compatible-lane fallback are explicit OpenACE interpretations because ACE proprietary shortcut/target internals are undocumented. General MIDI note/controller clipboards and guaranteed OS/cross-browser integration remain outside scope; task360 covers the bounded vocal piano-roll note clipboard separately.
- Exact final full validation after the ClipboardEvent/signature-scope fix: `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` finished explicit rc0 with `666 passed, 1 skipped, 18 warnings in 1114.07s (0:18:34)`.

## Task358 — bounded local Music Enhancer selection workflow

- Implemented a truthful bounded local Music Enhancer slice rather than faking ACE parity. An Alt-drag arrangement selection now renders the exact audible project master inside that range as a durable non-loudness-normalized model-input mixture, including mute/solo routing, track/master processing, master effects, and master volume but excluding distribution-master loudness normalization. Because the shared master mix helper is reused exactly, its existing 0.98 peak ceiling can still attenuate already-hot summed mixes before master effects; this is documented rather than hidden. Empty, silent, nonfinite, negative-start, reversed, or master-volume-zero selections reject loudly before creating jobs/input files.
- ACE-Step cover conditioning now accepts optional target lyrics in addition to caption/style and validated 0–1 `audio_cover_strength`; blank lyrics remain `[Instrumental]`/`instrumental:true`, nonempty lyrics set `instrumental:false`. Music-enhancement consistency maps to upstream `cover_noise_strength` melody retention (`1` closest) while reference conditioning remains at upstream-default `audio_cover_strength=1`. API/CLI/MCP cover surfaces expose lyrics consistently.
- Completed enhancement jobs integrate a separate `Music Enhancer` audio lane and `Enhanced selection` clip at the exact arrangement selection start with position-aware duration conversion. Jobs are durable, FIFO-serialized through the web API, cancellable through the shared render architecture, and restart-recoverable without duplicating already integrated lanes/clips. CLI `music-enhance` and MCP `music_enhance` expose the same local atom.
- Focused backend/static/API/CLI tests passed explicit rc0 for sample-accurate non-loudness-normalized master-range input, mute/master-volume/master-effect behavior, exact job metadata/output geometry, invalid-input nonmutation, wrong-mode shared-field 422s, restart recovery contracts, MCP surface signatures, and CLI propagation. TypeScript and production frontend build passed explicit rc0. Production-browser `tests/test_music_enhancer_e2e.py` passed explicit rc0 for exact Alt-drag `1–2s` selection, style/lyrics/0.4 consistency propagation, exact mixture/output duration and non-silence, `960/960` clip placement, layout, and clean console. Evidence: `artifacts/e2e_screenshots/music_enhancer_qa/`.
- Independent initial QC verified exact master semantics, tempo-map alignment, browser valid/silent-selection flows, reload/undo smoke, narrow layout, CLI/MCP, recovery/idempotency, immutable inputs, ordinary cover/repaint regressions, and upstream payload instrumentation. It found wrong-mode shared fields silently discarded, missing MCP cover lyrics, and stale matrix wording. Fixes added pre-render endpoint validation plus broader `cover_strength` forwarding, MCP lyrics, finite/negative/master-volume-zero hardening, and cleanup on job-creation failure. Delta QC reported **no defects** in the bounded scope. A follow-up upstream audit then corrected consistency mapping to the more direct `cover_noise_strength` melody-retention knob; second delta QC verified exact upstream payloads, monotonic fixture retention, live API placement, recovery, wrong-mode regressions, and reported no implementation blocker. The remaining stale historical repaint boundary was scoped truthfully. Evidence: `artifacts/e2e_screenshots/music_enhancer_qa/TASK358_DELTA_QC_REPORT.md`, `TASK358_SECOND_DELTA_QC_REPORT.md`, and `task358_music_enhancer_qc.mp4`.
- Truth boundary: this is only a bounded local cover-based approximation. Automatic lyrics/style analysis, ACE cloud/session/download/drag-result management, exact proprietary enhancer internals/quality, and physical-GPU musical validation remain absent. Real GPU verification is still required through `scripts/verify_local_gpu.py`.
- Final exact full suite: `665 passed, 1 skipped, 18 warnings in 1131.93s`, explicit exit code 0 (`OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q`).

## Task357 — truthful repaint consistency and lyric conditioning

- Repaint jobs now persist optional target lyrics and balanced-mode `repaint_strength` through UI/FastAPI/CLI/MCP. Blank lyrics preserve upstream instrumental behavior; nonempty lyrics set `instrumental:false`. The consistency slider maps directly to upstream `0=aggressive/1=conservative`; wrong-mode API fields, invalid/nonfinite strengths, and over-4096-character lyrics reject loudly.
- Focused backend/static/CLI tests passed explicit rc0 for exact job metadata, measurable aggressive-vs-conservative fixture output, invalid inputs, wrong-mode 422 nonmutation, and CLI propagation. TypeScript/build passed explicit rc0. Production-browser `tests/test_repaint_conditioning_e2e.py` passed explicit rc0 for exact Alt-drag/source mapping, 25% consistency, lyrics, selected-span nonzero output, layout, and clean console. Evidence: `artifacts/e2e_screenshots/repaint_conditioning_qa/`.
- Independent QC verified exact upstream payload instrumentation, trim/fade/gain preservation, blank/default regression, CLI/MCP/recovery/boundary behavior, narrow layout, and clean health. It found wrong-mode cover fields silently discarded plus stale matrix wording. Endpoint validation forwarding fixed the defect; delta QC reported **no defects** for exact wrong-mode 422s and correct repaint/cover/vocal2bgm/layer/text2music/SVC regressions.
- Truth boundary: direct repaint conditioning only; not full ACE Music Enhancer automatic analysis, toolbar/session/download/cloud workflow, or proprietary parity; all-audio selection mixdown is outside repaint itself and was later added only as the separate bounded task358 slice.
- Final clean full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed with explicit rc0 after implementation freeze: `660 passed, 1 skipped, 18 warnings in 1112.58s (0:18:32)`. Unrelated artifact mutations were restored before commit.

## Task356 — bounded Add a Layer time-selection workflow

- Added a bounded `Add a Layer` Render panel subsection and optional arrangement `start_s/end_s` selection to instrument-layer FastAPI/CLI/MCP jobs. Valid selections inside one unwarped arrangement source clip map exactly into source-file seconds, determine `lego` duration, and place the isolated output at the selection start using position-aware tick conversion.
- Incomplete start/end pairs, reversed ranges, unanchored sources, outside-clip selections, and warped clips reject loudly without mutation. Legacy whole-visible-clip generation remains unchanged when no selection is supplied.
- Focused backend fixture tests passed explicit rc0 for exact mapping/output geometry, invalid inputs, and CLI placement. TypeScript/build passed explicit rc0. Production-browser `tests/test_add_layer_selection_e2e.py` passed explicit rc0 for exact Alt-drag 1–2s selection, source `.5–1.5s`, output start/duration `960/960`, job metadata, layout, and clean console. Evidence: `artifacts/e2e_screenshots/add_layer_selection_qa/`.
- Independent QC verified exact browser geometry, piecewise-tempo conversion, normal-layer regression, CLI/MCP exactness, recovery, reload, narrow layout, and health. It found end-only API acceptance plus stale matrix wording. Optional request fields/pair validation fixed the defect; delta QC reported **no defects** for end/start-only 422 nonmutation, intentional zero-start success, normal layer/repaint regressions, browser behavior, and clean network/console. Evidence/recordings: `artifacts/e2e_screenshots/task356_add_layer_qc/`.
- Truth boundary: this is not full ACE Add a Layer parity. Dedicated toolbar surface, Song Track/Vocal/Backing Vocals/Custom types, lyric/custom-instrument fields, project-aware analysis, cloud/model variants, and proprietary internals remain unclaimed.
- Final clean full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed with explicit rc0 after implementation freeze: `656 passed, 1 skipped, 18 warnings in 1136.33s (0:18:56)`. Unrelated artifact mutations were restored before commit.

## Task355 — bounded arrangement Web Clipboard integration

- Arrangement copy now writes a versioned `openace-arrangement-clipboard` JSON payload through the browser Web Clipboard API when available. Paste reads system clipboard first, uses valid same-format external payloads over stale internal state, ignores unrelated text, rejects malformed/invalid OpenACE-marked payloads loudly without mutation, and preserves browser-local/internal fallback on permission/security failure.
- Implementation scope is arrangement audio/MIDI/vocal clip/range clipboard only. Browser-localStorage remains fallback; task360 separately adds bounded vocal piano-roll note clipboard integration, while General MIDI/controller clipboards remain outside this slice. Task359 later adds hover-scoped arrangement Ctrl/⌘+C/Ctrl/⌘+V shortcuts without changing the arrangement boundary. Because system clipboard state is asynchronous, empty/invalid internal state is validated by a loud paste no-op rather than synchronous menu disablement.
- TypeScript and production build passed explicit rc0. Focused production-browser `tests/test_partial_range_arrangement_e2e.py` passed explicit rc0, including permission-enabled system write/read, malformed payload no-mutation, valid repaste, and fresh valid external payload after localStorage removal plus reload with external-only pitch `61` proof.
- Independent initial QC found one defect: synchronous menu gating blocked fresh valid external payloads. The async active-snapshot fix was implemented. A final precedence correction makes explicit external `vocalWhole:null` authoritative over stale internal whole-vocal clipboard state. Independent delta/final QC reported **no defects** for exact external paste, stale-vocal non-leakage, empty-clipboard loud no-op, malformed loud no-op, wrong target errors, clean console/network, and regressions. Evidence/recordings: `artifacts/e2e_screenshots/task355_clipboard_qc/`, `artifacts/e2e_screenshots/task355_d1_clipboard_qc/`, and `artifacts/e2e_screenshots/task355_final_clipboard_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation/test freeze with captured explicit exit 0: `654 passed, 1 skipped` in 1047.41s.

## Task354 — missing ACE feature-family parity audit

- Corrected the living parity map to include previously omitted ACE feature families: Add a Layer, Music Enhancer, Sound Generator, Speech Generator, Music Video, Creative Library samples/song templates, third-party instrument hosting, Cloud rendering, Local rendering/Turbo, and ACE Bridge 2.
- Rows distinguish truthful existing local primitives (`lego`, cover/repaint, lyric video/Video Composer, local subprocess rendering) from missing proprietary/cloud/community/plugin surfaces without overclaiming parity. Sound/speech constraints are model-specific rather than blurred.
- Static documentation QC initially found exact wording/placement/table defects; all were corrected. Delta QC reported **no defects**, including consistent table arity across all matrix sections and no duplicate scoped rows. No runtime/browser evidence was applicable because this task intentionally changed documentation only.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed with captured explicit exit 0: `654 passed, 1 skipped` in 1039.73s.

## Task353 — documented chord bass keyboard picker

- Added the documented Bass-button piano-keyboard inversion picker with correct 12-pitch-class piano geometry, selected-key highlighting, root pitch-class marking, synchronized exact bass dropdown, and real Root-position clear behavior. It edits existing validated `bass_pc` semantics; labels/voicings/render behavior are unchanged.
- Truth boundary: this is a bounded OpenACE interpretation of the documented keyboard display, not a claim of undocumented pixel-perfect ACE internals.
- TypeScript/build passed rc0. Production browser regression passed rc0 for keyboard A# selection, backend persistence, `Cm9/A#` label, dropdown synchronization, clear/reapply, playback/reload, and narrow panel bounds. Evidence: `artifacts/e2e_screenshots/extended_chord_quality_qa/`.
- Independent visible-browser plus backend QC reported **no defects** after exact geometry, multi-key interaction, dropdown↔keyboard sync, toggle/root marking, undo/redo/reload, playback/voicing regression, narrow layout, and console/network validation. Evidence/recordings: `artifacts/e2e_screenshots/task353_bass_keyboard_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation and browser validation with captured explicit exit 0: `654 passed, 1 skipped` in 1073.79s.

## Task352 — truthful Chord Track harmonic-vocabulary depth

- Added a bounded OpenACE common-harmony chord-quality extension (`major6`, `minor6`, `half_diminished7`, `diminished7`, `dominant7sus4`, `add9`, `minor_add9`, `dominant9`, `major9`, `minor9`) across backend/frontend definitions, labels, voicings, validation, playback/export, fold/background, and API/CLI/MCP atoms.
- Truth boundary: ACE docs only exemplify Major/minor/7th and do not publish a complete proprietary catalog or voicing internals; this is explicit OpenACE vocabulary, not claimed exact ACE parity.
- Focused backend tests passed rc0 for exact pitch classes/labels/root and slash voicings/render. TypeScript and production build passed rc0. Production-browser regression passed rc0 for exact dropdown order, Cm9/A# edit/persistence/reload, playback scheduling, narrow layout, and clean console. Evidence: `artifacts/e2e_screenshots/extended_chord_quality_qa/`.
- Independent visible-browser plus shell/API/CLI/MCP QC reported **no defects** after verifying all new/legacy definitions, exact Cm9 fold rows, quality-differentiating renders/exports, invalid-quality rejection, existing regressions, layout, and console/network health. Evidence/recordings: `artifacts/e2e_screenshots/task352_chord_quality_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation and browser validation with captured explicit exit 0: `654 passed, 1 skipped` in 1057.71s.

## Task351 — mixed score/audio arrangement batch import

- Added canonical mixed empty-canvas batch import through `/api/projects/{id}/import-arrangement-files`, CLI `import-arrangement-files`, and MCP `import_arrangement_files_into_project`. Mixed batches require at least one supported score and one supported audio file, preserve original heterogeneous drop order/file-zero, use existing score placement plus durable measured audio clips, and clean copied media atomically on failure.
- Truth boundary: exact ACE occupied sequential lane reuse/insertion and OS-level file-manager integration remain unclaimed.
- Focused backend/API/CLI/MCP tests, TypeScript/build, and production browser DataTransfer regression passed explicit rc0.
- Independent visible-browser/API/CLI/MCP QC reported **no defects** after verifying exact heterogeneous/compressed/interleaved ordering, tempo-mapped durations, durable media, playback/waveform, malformed/unsupported/occupied atomic cleanup, undo/redo/reload, single-file regressions, narrow layout, and clean health. Evidence/recordings: `artifacts/e2e_screenshots/task351_mixed_batch_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed with captured explicit rc=0 after regression correction and independent QC.

## Task350 — bounded automatic recording latency estimation

- Recording preferences now include Auto-estimate for latency compensation. The estimate uses browser-reported selected-input `MediaStreamTrack` latency plus `AudioContext.outputLatency`/`baseLatency` fallback, persists total and input/output breakdown, and feeds the same existing compensation consumed by audio PCM trimming and MIDI note timestamp shifting.
- Truth boundary: this is a browser/device latency estimate, not an acoustic loopback measurement and not ACE proprietary calibration. Unsupported browsers/input devices fail loudly without overwriting manual compensation.
- TypeScript and production build passed rc0. Production-browser regression passed rc0 for exact fake-device estimate/localStorage/breakdown, manual edit persistence across reload, unavailable-latency failure without overwrite, truthful copy, and clean console. Evidence: `artifacts/e2e_screenshots/recording_latency_estimate_qa/`.
- Independent visible-browser QC verified exact fake-device estimates, selected-input constraints/device usage, outputLatency/baseLatency behavior, manual persistence, loud failure cleanup/non-overwrite, real audio/MIDI consumer effects, preference regressions, layout, and console/network health. It initially found a low-severity clamped-total presentation defect; after adding truthful `unclampedMs`/`clamped` metadata and copy, final delta QC reported **no defects**. Evidence/recordings: `artifacts/e2e_screenshots/task350_latency_qc/`. Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed with captured explicit rc=0 after independent delta QC.

## Task349 — arrangement external audio drag import

- Added external arrangement audio drag import for `.wav/.flac/.ogg/.mp3/.m4a/.aac/.aiff/.aif` through FastAPI `/api/projects/{id}/import-audio-files`, CLI `import-audio-files`, and MCP `import_audio_files_into_project`. Single files may target audio/accompaniment lanes; multi-file empty-canvas batches create one new audio track per file atomically in drop order at the same file-zero tick.
- Duration ticks now derive from the actual arrangement start through destination tempo maps in canonical import, legacy `/clips/import`, and `/media/clip`. Compressed AAC/M4A-like inputs use exact streaming ffmpeg PCM decode for import validation/duration; media listings use cheap ffprobe metadata rather than repeated full decodes.
- Truth boundary at that time: occupied-lane multi-file batches, mixed audio+score/other payloads, wrong-type lanes, malformed files, and `.ape` fail loudly. Exact ACE occupied sequential lane reuse/insertion internals and OS-level file-manager integration remain unclaimed. Superseded for `.ape` by task364: bounded `.ape` import/playback/export is now implemented.
- Focused backend/API/CLI/MCP tests passed explicit rc0; TypeScript/production build passed rc0; production-browser `tests/test_audio_file_drag_e2e.py` passed rc0 for rejection boundaries, batch order/file-zero/duration, single merge, undo/redo/reload/layout/console health. Evidence: `artifacts/e2e_screenshots/audio_file_drag_qa/`.
- Independent visible production-browser/API/CLI/MCP QC verified the supported-format matrix, exact compressed M4A decode/import/playback loudness, tempo-crossing durations, malformed/occupied/wrong-target cleanup, legacy endpoint behavior, score regressions, narrow layout, and clean successful-flow health. It initially found a legacy `/clips/import` orphan-upload leak; the fix was regression-tested and final delta QC reported **no defects**. Evidence/recordings: `artifacts/e2e_screenshots/task349_audio_drag_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed with captured explicit rc=0 after independent delta QC.

## Task348 — bounded multi-file arrangement score drag import

- Added atomic multi-file arrangement score placement for `.mid/.midi/.musicxml/.xml/.mxl/.ufdata` through FastAPI `/api/projects/{id}/import-score-files`, CLI `import-score-files`, and MCP `import_score_files_into_project`. Files import in drop order as independent groups at the same file-zero tick; MIDI/Ufdata use vocal durable-clip placement and MusicXML uses unified vocal+instrumental placement.
- Truth boundary: this first multi-file slice requires empty arrangement canvas because ACE does not document exact lane reuse/insertion semantics for occupied lanes. Mixed score+nonscore payloads, malformed/unsupported files, one-file batch endpoint calls, and occupied-lane batches fail loudly without mutation. Audio multi-file drag and targeted multi-file lane assignment remain unclaimed.
- Ctrl/⌘ split-polyphony is propagated to MIDI files even when another score format is first in the batch. PPQ scaling, destination-tempo authority, durable clip membership, MusicXML program/channel on created MIDI tracks, Ufdata phonemes/pitch, and one-step undo are preserved.
- Focused backend/API/CLI/MCP tests passed explicit rc0 (5 tests); TypeScript/build passed rc0; production-browser regression passed rc0 for two-file drag/order/shared file-zero/durable clips/undo/redo/reload/layout/console health. Evidence: `artifacts/e2e_screenshots/score_file_batch_drag_qa/`.
- Independent visible production-browser QC verified compressed mixed `.mxl` + `.ufdata` + PPQ-240 `.mid` exact content/order, reverse-order API placement, MIDI split propagation, occupied/nonscore/malformed/score-timewise atomic rejections, single-file regressions, CLI/MCP atoms, narrow layout, and clean network/console health. It found stale README multi-file claims; final confirmation QC reported **no defects**. Evidence/recordings: `artifacts/e2e_screenshots/task348_score_batch_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` passed with captured explicit `rc=0` after implementation/doc freeze.

## Task347 — mixed and instrumental MusicXML arrangement placement

- Added unified atomic arrangement placement for vocal-only, instrumental-only, and mixed score-partwise `.musicxml/.xml/.mxl` files. Vocal parts preserve merged ties/language/phoneme validity in durable clips; instrumental parts preserve MIDI notes/controllers and PPQ scaling as General MIDI clips. Newly created MIDI tracks preserve zero-based program/channel metadata; targeted merges keep the destination lane identity because OpenACE MIDI clips do not own program/channel metadata. Destination tempo remains authoritative.
- Truthful target semantics are explicit: vocal targets receive vocal parts, instrumental-only files may merge onto MIDI/AI-instrument lanes, mixed files may target vocal lanes or empty canvas, and mixed drops onto MIDI/AI-instrument lanes fail loudly. Targetless/new-track ordering is vocal-before-instrumental as a documented OpenACE interpretation because ACE does not document exact cross-type ordering.
- Canonical atoms are FastAPI `/api/projects/{id}/import-musicxml`, CLI `import-musicxml-into-project`, and MCP `import_musicxml_into_project`; legacy vocal-named API/CLI/MCP atoms remain compatibility aliases. Results expose both `instrumental_parts_imported` (source parts) and `instrumental_tracks_imported` (touched destination tracks after merging).
- Focused backend/API/CLI/MCP tests plus production-browser regression passed explicit rc0 (7 tests total). TypeScript and production frontend build passed explicit rc0. Browser evidence covers exact mixed placement, instrumental merge behavior, atomic errors/collisions, undo/redo/reload, narrow layout, and clean console/network.
- Independent visible production-browser QC verified exact mixed ordering/content, instrumental-only MIDI and AI-instrument targets, compressed endpoint behavior, CLI/MCP atoms, MIDI/Ufdata regressions, collision atomicity, and final health. Initial QC found vocal-only documentation/count ambiguity; canonical naming/count distinction was implemented; residual README/test-evidence issues were fixed, and final confirmation QC reported **no defects**. Evidence/recordings: `artifacts/e2e_screenshots/mixed_musicxml_drag_qa/` and `artifacts/e2e_screenshots/task347_mixed_musicxml_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with captured explicit exit code 0 after implementation; unrelated artifact mutations were restored before commit, and this documentation-only validation record was then completed.

## Task346 — bounded arrangement Ufdata vocal drag import

- Added single-file `.ufdata` arrangement drag placement through FastAPI/CLI/MCP. File zero, multi-track ordering, notes/lyrics/phonemes, durable clip membership, destination-tempo authority, and relative/absolute stepped pitch automation are preserved.
- Lyricless overlaps no longer invent false melisma. Ctrl split remains MIDI-only; multi-file and non-vocal conversion remain unclaimed.
- Focused backend/API/CLI/MCP tests passed explicit rc0 (5 tests); TypeScript/build passed rc0; production-browser regression passed rc0. Evidence: `artifacts/e2e_screenshots/vocal_ufdata_drag_qa/01_vocal_ufdata_drag_import.png`.
- Independent QC found absolute-pitch loss; fixed by preserving `absolute_pitch`. Delta QC reported no defects for direct/browser absolute and relative pitch. Evidence/recordings: `artifacts/e2e_screenshots/task346_ufdata_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit rc0; unrelated artifact mutations were restored.

## Task345 — bounded arrangement vocal MusicXML drag import

- Added bounded arrangement drag import for single vocal-only `.musicxml/.xml/.mxl` files through the existing score-partwise importer and durable vocal clip placement architecture. File zero maps to the snapped drop tick, ties/language inference survive placement, destination tempo remains authoritative, and FastAPI/CLI/MCP expose the same transaction.
- Instrumental-only or mixed MusicXML files fail atomically because arrangement instrumental placement is outside this slice; malformed/unsupported notation and wrong target types also fail explicitly. Ctrl/⌘ split remains MIDI-only. Ufdata arrangement drag, mixed/instrumental placement, multi-file drag, and non-vocal conversion remain unclaimed.
- Focused backend/API/CLI/MCP tests passed explicit rc0 (4 tests). TypeScript and production build passed explicit rc0. Production-browser regression passed explicit rc0 for uncompressed MusicXML drag, tie merge, durable clip membership, undo, reload persistence, layout, and console health; evidence: `artifacts/e2e_screenshots/vocal_musicxml_drag_qa/01_vocal_musicxml_drag_import.png`.
- Independent production-browser QC verified uncompressed/compressed placement, exact file-zero positions, mixed/instrumental/malformed/score-timewise atomic rejections, undo/redo/reload, MIDI regression, narrow layout, and clean console/network. It found one format-copy defect; after the fix, delta QC reported no defects. Evidence/recordings: `artifacts/e2e_screenshots/task345_musicxml_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 after implementation; unrelated artifact mutations were restored before commit.

## Task344 — arrangement vocal MIDI drag and Ctrl/⌘ split-polyphony import

- Implemented bounded single-file external `.mid/.midi` arrangement drag for vocal scores. File tick zero lands at the snapped drop tick, leading silence remains inside the durable clip shell, PPQ scales positions/durations/pitchbend, destination tempo stays authoritative, typed lanes and existing-note collisions reject atomically, and malformed/truncated files produce controlled visible 422 errors rather than HTTP 500s.
- Normal overlapping vocal MIDI keeps melisma conversion when a sung antecedent exists. Lyricless overlaps no longer receive a false `-` because there is no vowel to sustain; they remain valid truncated monophonic lyricless notes. MIDI lyric language inference now supports Latin→English, CJK→Mandarin, mixed→mixed, and explicit Japanese failure through per-note language overrides plus inferred new-track language.
- Ctrl/⌘ drop splits overlapping channel content into deterministic monophonic vocal lanes using OpenACE's documented lowest-free chronological lane assignment. The first voice uses the targeted vocal lane when present, extra voices insert immediately after it, targetless drops append coherent tracks, and channel pitchbend is copied into each owning durable clip (including a final end-tick reset through exclusive shell-end expansion).
- FastAPI `/api/projects/{id}/import-vocal-midi`, CLI `import-vocal-midi`, and MCP `import_vocal_midi_into_project` expose the same backend transaction. MusicXML/Ufdata arrangement drag, multi-file drag, non-vocal conversion, and exact proprietary ACE lane assignment remain explicitly unclaimed.
- Focused backend/API/CLI/MCP `tests/test_vocal_midi_drag_import.py` passed explicit rc0 (12 tests). TypeScript and production frontend build passed explicit rc0. Production-browser `tests/test_vocal_midi_drag_e2e.py` passed explicit rc0 for normal drop, Ctrl split, durable clips, undo, reload persistence, layout, and console health; evidence screenshot: `artifacts/e2e_screenshots/vocal_midi_drag_qa/01_vocal_midi_drag_import.png`.
- Independent visible production-browser QC ran three rounds. Initial QC found malformed-file 500, lyricless-overlap rejection, final-tick pitchbend rejection, and unreachable typed-file rejection. Delta QC confirmed those fixes and found mislabeled valid-file errors plus targetless English-language failure. Final QC after those fixes reported no defects remain in the tested scope. Evidence/recordings: `artifacts/e2e_screenshots/task344_vocal_midi_drag_qc/`, `artifacts/e2e_screenshots/task344_delta_vocal_midi_qc/`, and `artifacts/e2e_screenshots/task344_final_vocal_midi_qc/`.
- Final full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q` completed with explicit exit 0 after all implementation and documentation changes; unrelated artifact mutations were restored before commit.

## Task365 — bounded local Sound Generator workflow

Implemented a truthful bounded Sound Generator approximation rather than faking SeedAudio/ElevenLabs parity. Alt-drag arrangement selections validate exact 1–120 second placement/duration; nonempty prompts are bounded at 1000 characters; prompt examples are explicit convenience text only. One optional reference is bounded to 30 seconds/10 MB, decoded into a private content-addressed PCM snapshot outside the static render tree before queueing, and passed through real local ACE-Step `cover` conditioning. Without a reference the same local ACE-Step music engine uses real `text2music`. Pitch ±12 semitones and loudness ×0.5–2 use real ffmpeg Rubber Band/gain postprocessing; input-side padding plus exact trimming preserves frame count without replacing the tail with digital silence; reference-conditioned output is looped or trimmed as real generated audio so the clip fills the exact selection duration rather than inheriting the reference length.

Generated output integrates at the exact selection start as a `Generated sound` audio clip through durable FIFO/cancellable/restart-recoverable jobs. API `POST /api/projects/{id}/render/sound-generate`, CLI `sound-generate`, MCP `sound_generate`, and the production Render panel expose the same bounded atom. Asynchronous insertion is undoable for browser-local and externally initiated jobs; project `render_job_awareness` distinguishes acknowledged intentional deletion/undo from stale unacknowledged autosaves without regressing cover/music-enhancer merge protection.

Validation: focused backend tests passed explicit rc0 (4/4) for validation boundaries, exact reference duration, post-validation mutation/deletion durability, private PCM snapshot behavior, pitch/loudness semantics, exact frame counts across ±12 semitones, nonzero real final-tail waveform, recovery, CLI, and MCP exposure. Production-browser `tests/test_sound_generator_e2e.py` passed explicit rc0 for BPM-aware Alt selection, prompt example use, pitch/loudness controls, generated output/clip placement, reference generation, reload persistence, horizontal-overflow health, and independent undo/redo ordering. Independent adversarial QC initially found pitch-tail substitution, reference durability, and async-undo defects; after repair a second pass reported **no implementation defect found in the tested scope**, including waveform-level tail checks, external API insertion undo, pre-completion undo, stale-autosave protection, acknowledged deletion, cover/music-enhancer merge regression checks, static-exposure 404s, exact reference-selection duration fitting, and an independent 5/5 focused rerun. Evidence: `artifacts/e2e_screenshots/sound_generator_qa/`, `sound_generator_qc/`, `sound_generator_delta_qc/`, and `sound_generator_delta2_qc/`.

Truth boundary: this is an open local ACE-Step music-model approximation, not sound-effect-specific SeedAudio/ElevenLabs parity. Exact proprietary models/settings, up-to-three references, canvas reference workflow, @mentions, ElevenLabs 0.5–30 second bounds, Loop, Prompt Influence, and physical-GPU sound quality validation remain absent/unclaimed.

Final duration-correction QC reported **no defect found in the tested scope** for exact short-reference looping, long-reference trimming, pitch/loudness combinations, nonzero real tails, text2music regression, validation, restart recovery, and independent backend/browser focused reruns; evidence: `artifacts/e2e_screenshots/sound_generator_duration_qc/`. Final exact full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed with explicit exit 0: `679 passed, 1 skipped, 18 warnings in 1162.37s (0:19:22)`. Unrelated artifact mutations were restored before commit.

## Task366 — bounded local Speech Generator workflow

Implemented a truthful bounded Speech Generator approximation rather than faking SeedAudio/ElevenLabs parity. Scripts are bounded to 3000 characters, reject empty/mention-only input, and support explicit `@piper-voice-id` turns across at most four curated voices. Curated English and Mandarin Piper ONNX voice ids are validated against the open upstream voice catalog and downloaded on first use without API keys. Real Piper synthesis uses `SynthesisConfig(length_scale=1/speed)` for the bounded ×0.5–2 speed control, concatenates validated nonzero speaker turns into 44.1kHz PCM, and exposes cancellation inside chunked synthesis plus cancellable first-use model-download subprocesses. Pitch ±12 semitones and loudness ×0.5–2 use real Rubber Band/gain postprocessing. Generated output integrates at the exact arrangement playhead as a `Generated speech` audio clip through durable FIFO/cancellable/restart-recoverable jobs; FastAPI `POST /api/projects/{id}/render/speech-generate`, CLI `speech-generate`, MCP `speech_generate`, and the production Render panel expose the same validated atom.

Validation: focused backend tests passed explicit rc0 (`5 passed, 1 skipped`) for parser ordering/bounds/speaker limits, integration at tick 960, speed-duration truthfulness, direct validation, endpoint wrong-field/unknown-field rejection, engine provenance, CLI integration, MCP registration/call/integration, and one opt-in real-Piper test skipped by default. Production-browser `tests/test_speech_generator_e2e.py` passed explicit rc0 for ruler-click playhead placement, mixed English/Mandarin speaker mentions, speed/pitch/loudness controls, generated clip insertion at tick 960, undo/redo, reload persistence, horizontal-overflow health, and clean page state. Independent adversarial QC found wrong-field validation and engine-provenance defects; after repair, a second pass found misspelled/unknown JSON extras; after adding strict extra rejection, final validation QC reported **no defect found in the tested scope**. Real already-downloaded Piper probes measured nonzero 44.1kHz English and mixed English+Mandarin output, slow/normal duration ratio about 1.642 and fast/normal about 0.622, controlled voiced-speech ±12-semitone f0 ratios about 2.015/0.502, exact loudness RMS scaling, cancellation, FIFO, restart recovery, static non-exposure, and valid browser undo/reload behavior. Evidence: `artifacts/e2e_screenshots/speech_generator_qc/`, `speech_generator_delta_qc/`, and `speech_generator_delta2_qc/`.

Truth boundary: this is open local Piper neural-TTS approximation, not SeedAudio 1.0 or ElevenLabs V3 parity. Voice cloning, described speakers, proprietary pre-made speaker catalogs, exact proprietary script/@speaker semantics, Stability/model settings, exact cloud speech quality, and proprietary insertion micro-interactions remain absent/unclaimed. Production speech quality uses Piper and does not require SoulX/ACE-Step GPU inference, but no physical-GPU listening validation is claimed.

Final exact full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation and documentation with explicit exit 0: `685 passed, 2 skipped, 18 warnings in 1170.75s (0:19:30)`.

## Task367 — bounded local Creative Library song templates

Implemented a truthful local-only user song-template library rather than faking ACE community Creative Library parity. Saving a project validates bounded name/description/tags, rejects missing or relative playback-critical media, recursively packages existing absolute media/render/reference/video/warp references into template assets with SHA-256 integrity metadata, deduplicates exact references, and stores a strict schema-versioned template payload. Instantiating verifies every asset hash, copies assets into project-specific independent storage, rewrites all serialized references, creates a new project id, clears job-awareness state, and saves through the normal project store. Deleting a template never deletes instantiated assets; deleting a project cleans only its project-specific template-instance asset directory. FastAPI, CLI `save-template`/`list-templates`/`instantiate-template`/`delete-template`, MCP tools, and the project-manager UI expose the same local-only atom. Template listing omits asset/source-path details and contains no fake community/download/author metrics.

Validation: focused backend tests passed explicit rc0 (4/4) for independent audio/render/reference/unison/vocal-render/video/warp asset remapping, original mutation/deletion durability, exact-path dedupe, missing/relative media rejection, integrity corruption/unsafe metadata/traversal rejection, malformed deletion remediation, API wrong-field rejection, list privacy, CLI, and MCP. Production-browser `tests/test_template_library_e2e.py` passed explicit rc0 for save/use/reload/delete, independent copied media after original deletion, template deletion persistence, layout, and console health. Independent adversarial QC initially found a clipped popover and undeletable malformed-template defect; after repair, delta QC reported **no defect found in the tested scope**, including human-visible fixed popover geometry/hit targets, malformed/schema-999 deletion, strict instantiate/list behavior, workflow regression, and an independent focused 5/5 rerun. Evidence: `artifacts/e2e_screenshots/template_library_qa/`, `template_library_qc/`, and `template_library_delta_qc/`.

Truth boundary: this is local user-defined template infrastructure only, not ACE community Creative Library parity. Community catalog, preview, cloud collection/download state, author/download metrics, community distribution, and proprietary template curation remain absent/unclaimed.

Final exact full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed with explicit exit 0: `690 passed, 2 skipped, 18 warnings in 1214.41s (0:20:14)`.

## Task368 — bounded local Creative Library sample clips

Implemented a truthful local-only editable sample-clip library rather than faking ACE community Creative Library parity. Users can save selected durable General MIDI/AI-instrument clips or vocal clips with bounded name/description/tags/source metadata into strict schema-versioned local payloads capped at 1 MiB. MIDI samples preserve notes, velocities, clip timing duration, fades, program/channel metadata, and controller lanes; vocal samples use the existing zero-based durable vocal clipboard payload and preserve notes, lyrics/phonemes/expression data, clip-owned Vocal Control, techniques/language overrides, and breath events. Listing/search exposes truthful kind/duration/note/breath/controller metadata without payload contents or fake community metrics. Insertion validates compatible target tracks, freshens clip/note/breath IDs, converts AI-instrument clips into General MIDI only through the existing explicit expression-stripping boundary, places content at a nonnegative arrangement tick through durable clip semantics, and persists through the normal project store. Deleting a sample never affects clips already inserted into projects and remains available even when a local payload is corrupt. FastAPI endpoints, CLI `save-midi-sample`/`save-vocal-sample`/`list-samples`/`insert-sample`/`delete-sample`, MCP sample tools, and the production Render-panel Sample clips section expose the same bounded local atom.

Validation: focused backend tests passed explicit rc0 (5/5) for MIDI/vocal preservation, overlap rejection, malformed/corrupt payload deletion, traversal-like/missing ids, metadata bounds, API wrong/unknown-field rejection, list privacy, CLI, and MCP surface/error behavior. Production-browser `tests/test_sample_library_e2e.py` passed explicit rc0 for ruler playhead placement, MIDI sample save/list/search metadata/insertion, exact note/controller preservation, Undo/Redo, vocal sample save/insertion with lyrics/automation/breath preservation, safe sample deletion with inserted clips persisting, reload persistence, layout overflow, and clean console. Independent adversarial QC reported **no concrete defect found in the tested scope**, including rich phoneme/pitch/technique/language/all-six-Vocal-Control preservation, wrong-target rejection, oversized-payload atomicity, path/id boundaries, false-parity static review, and an independent focused 6/6 rerun. Evidence: `artifacts/e2e_screenshots/sample_library_qa/` and `sample_library_qc/`.

Truth boundary: this is local user-defined editable MIDI/vocal sample infrastructure only, not ACE community Creative Library parity. Community catalog browsing, cloud collection/download state, author/download metrics, community distribution, audio/video samples, proprietary preview/curation, and exact ACE insertion micro-interactions remain absent/unclaimed.

Final exact full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation and documentation with explicit exit 0: `696 passed, 2 skipped, 18 warnings in 1199.97s (0:19:59)`. Unrelated artifact mutations were restored before commit.
## Task369 — bounded arrangement-range sample clip capture

Implemented a truthful extension of the local-only sample library so a user can capture one arrangement score marquee range on exactly one vocal, General MIDI, or AI-instrument track as an editable sample. The capture uses a nonnegative half-open tick range, cuts overlapping content at exact boundaries, records arrangement-piece relative starts and total range duration, and preserves MIDI notes/velocities/interpolated controller curves plus vocal notes/lyrics/phonemes, exact interpolated clip-owned Vocal Control boundary vertices with pitch voicing/absolute-pitch metadata, techniques/language overrides, and breath events within supported durable clip boundaries. A sliced vocal note whose lyric onset precedes the captured range truthfully remains a melisma continuation (`-`) rather than inventing a new syllable onset. Multi-piece MIDI and vocal arrangement insertion is validated and applied atomically: any target overlap or malformed/non-object/boolean-corrupted payload rejects loudly before mutating the user's project; mixed absolute/relative linear pitch-automation split boundaries also reject loudly instead of silently detuning note-reference-dependent curves. FastAPI `POST /samples/arrangement`, CLI `save-arrangement-sample`, MCP `save_arrangement_sample`, and the Render-panel arrangement-selection button expose the same bounded local atom.

Validation: focused backend/API/CLI/MCP and vocal automation regression tests passed explicit rc0 (`54 passed`) for exact MIDI note/controller interpolation, multi-piece vocal insertion, boundary-note melisma semantics, breath/Vocal Control preservation, no-content/audio-lane rejection, multi-piece overlap atomicity, strict unknown-field/boolean rejection, corrupt nested-payload 422 semantics, exact-shell membership preservation, outside-shell orphan rejection, pitch metadata boundary preservation, mixed absolute/relative pitch-split rejection, mixed/audio-only loud rejection, CLI persistence/search, and MCP registration. TypeScript check and production frontend build passed explicit rc0. Production-browser `tests/test_sample_arrangement_library_e2e.py` passed explicit rc0 for a real canvas marquee over 1200–1680 ticks, visible selection capture, sample metadata listing, playhead insertion, exact pasted clip/note/lyric/automation/breath backend state, safe deletion with inserted content persisting, mixed score+audio and audio-only marquee rejection, reload/layout, and clean console. Independent QC reviewed adversarial backend/API/frontend cases across three delta rounds and reported no concrete defect in the final tested scope. Evidence: `artifacts/e2e_screenshots/sample_arrangement_library_qa/`.

Truth boundary: this remains local user-defined sample infrastructure, not ACE community Creative Library parity. One range can capture only one score lane; multi-track arrangements, audio/video samples, community catalog browsing, cloud collection/download state, author/download metrics, proprietary previews/curation, and exact ACE insertion micro-interactions remain absent/unclaimed.

Final exact full `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` completed after implementation, documentation, QC fixes, and boundary regression-test correction with explicit exit 0: `710 passed, 2 skipped, 18 warnings in 1216.79s (0:20:16)`. Unrelated artifact mutations were restored before commit.

## Visual Alignment Overhaul (2026-12-05, branch `feat/visual-alignment`)

Implemented a 4-phase clean-room commercial dark-DAW visual overhaul on branch `feat/visual-alignment` (branched from `main` `01bb7f3`) without modifying backend `openace/` logic, `tests/`, or installing `.[gpu]`/`torch`:

- **Commits & Scope**:
  - `254da65` — Phase 1: Cool Graphite (`--oa-*`) + Electric Cobalt (`#3b82f6`) design tokens (`tokens.css`, `primitives.css`, `transport.css`), reusable `frontend/src/components/daw/` primitives (`DawSelect`, `DawCheckbox`, `DawSlider`, `DawKnob`, `SegmentedControl`, `FloatingDock`, `DawModal`, `ContextMenu`, `DawIcons`), and minimalist `42px` `TransportBar`.
  - `65b7a44` — Phase 2: compact `34px` `TrackList`, left-expanding `MixerPanel` with dual-channel LED `LevelMeter` and `LoudnessMeter`, and unified global lanes (`TempoLane`, `SignatureLane`, `ChordLane`, `VideoLane`, `tracks-mixer-lanes.css`).
  - `c3713dd` — Phase 3: floating rounded track-accented `Clip Editor` shell, 3-capsule toolbar dock, Cool Graphite canvas grid/note polish across `ArrangementView`, `PianoRoll`, `GeneralMidiEditor`, `AutomationLane`, `ScaleKeyControls`, and `editors.css`.
  - `94c8cbc` — Phase 4 + performance isolation: de-cluttered `RenderPanel` with sticky `.inspector-nav`, two-column Audio Clip Editor rotary knob sidebar (`Gain`, `Pitch`, `Formant`), unified `VideoMonitor`/modals (`inspector-modals.css`), removal of software-composited `backdrop-filter` rules, and `memo`/`useMemo` isolation of `RenderPanel`/`TrackList`/`AutomationLane` from 60Hz `playheadTicks` updates.
- **IP & Workspace Hygiene**: Zero files or proprietary ACE assets/fonts/logos copied from external reference directories (`git diff main..HEAD` verified clean); `artifacts/` mutations from E2E runs restored.
- **Zero-Native-Control Audit**: `rg -n "<select|type=[\"'](range|checkbox)[\"']" frontend/src/ --glob '!**/components/daw/**' --glob '*.tsx'` confirmed zero raw native `<select>`, `<input type="range">`, or `<input type="checkbox">` controls anywhere outside `frontend/src/components/daw/` hidden-opacity accessibility/Playwright bridges (`DawSelect.tsx`, `DawSlider.tsx`, `DawCheckbox.tsx`).
- **Build Verification (observed after final code commit `94c8cbc`)**:
  - `npx --prefix frontend tsc --noEmit -p frontend` -> exit `0`.
  - `npm --prefix frontend run build` -> exit `0` (`✓ built in 640ms`, 2,256 modules transformed).
- **Production-Browser Visual Verification (observed after final code commit `94c8cbc`)**:
  - All 8 screenshots captured and directly inspected across `1440×900` and `1100×800` (`overview_1440x900`, `overview_1100x800`, `mixer_1440x900`, `pianoroll_1440x900`, `audio_editor_1440x900`, `midi_editor_1440x900`, `render_panel_1440x900`, `modals_1440x900`): `console_errors: 0`, `page_errors: 0`, `overflowX: false`, `overflowY: false` in every shot.
- **Automated Test Evidence & Honest Host Boundaries**:
  - Post-`94c8cbc` verified passing: `tests/test_performance_e2e.py` (`1 passed in 33.42s`, sustaining `>= 55 FPS` playback and scrolling at `1400×900@2x` with 3,000 notes) and `tests/test_arrangement_e2e.py` + `tests/test_clip_editor_structure_e2e.py` + `tests/test_visual_alignment_e2e.py` (`6 passed in 88.16s`).
  - Targeted Playwright E2E regression runs verified across Phases 1–4 rollout covered Transport, TrackList/Mixer/FX/Room/Global Lanes, Piano Roll/MIDI/Scale/Automation, and RenderPanel/AI Tools/Export/VideoMonitor suites.
  - **Full 152-file `pytest` suite was NOT completed to exit `0` on this host** and was explicitly halted per user instruction to protect shared mechanical-HDD (`rotational=1`) host stability after backend `tests/test_interop.py` ffmpeg video encoding triggered HDD swap contention. Pre-existing non-UI host/environment constraints observed without modifying upstream tests or host services:
    1. `test_signature_lane_e2e.py` & `test_vibrato_marquee_e2e.py` hardcode `OPENACE_PORT=8801`, which is occupied by a pre-existing host `php` daemon;
    2. `test_recording_latency_estimate_e2e.py` asserts `"611.6ms"` whereas host Chromium v1255 reports `"610.0ms"` (`baseLatency=0.010s`);
    3. `test_auto_punch_recording_e2e.py` & `test_audio_input_channel_e2e.py` hit 5s `httpx.ReadTimeout` in synchronous `import_audio_clip` under CPython 3.14 cold import after UI steps pass;
    4. Partial throttled backend unit run (`[1..23]/74` files before halt) passed 19/23 files (`test_acoustic_invariants.py` 11 failed, `test_ai_instruments.py` 5 failed, and `test_audio_file_drag_import.py` 1 failed in this CPU-only `.venv` without excluded optional dependencies/models; `test_interop.py` timed out after 240s on HDD ffmpeg encoding). Full 152-file acceptance should be run on a dedicated SSD CI/GPU runner.

## Visual Alignment V2 Rebuild (2026-12-05, branch `feat/visual-alignment`)

Completed a deep 4-phase V2 clean-room visual rebuild + 60FPS compositor/canvas optimization + lockstep E2E alignment on branch `feat/visual-alignment` (with zero backend `openace/` modifications and zero `.[gpu]`/`torch` installs):

- **V2 Commits & Scope**:
  - `3dd24de` — V2 Phase A: Velvet Carbon (`#121316`) + Subtle Cobalt (`#5274ff`) palette (`tokens.css` / `v2-studio.css`), borderless `40px` `TransportBar`, retractable tabbed `Studio Drawer` (`RenderPanel`), bottom floating capsule `StudioDock`, and fullscreen 2-column canvas.
  - `da2bda5` — V2 Phase B: neutral carbon `DawKnob`, `68px` minimalist `TrackList` avatar rail (`62px` row height) + Voice Library popover, `1:1` scroll-synced `272px` horizontal `MixerPanel` with integrated stereo LED faders + headroom (`Chord`/`Master`) + bottom `LoudnessMeter`, ACE 2.0-style left-docked `FX Panel` (`Basic Effects` + perspective trapezoid `Room Effect`), vivid `62px` arrangement clips, and neutral carbon Global Lanes + `#ec72c6` `ChordLane`.
  - `3006a9a` — V2 Phase C: floating rounded `.v2-clip-editor-window`, borderless single-row icon toolbars (`PianoRoll` & `GeneralMidiEditor`), protruding piano keys, vivid solid notes with dark lyrics and floating `[phoneme]` tags, area-filled track-tinted expression curves (`AutomationLane`), left-gutter `Global` rotary `DawKnob`, centered bottom pill switcher, and `TrackList`/`MixerPanel` top alignment precision.
  - `c646565` — V2 Phase D: dual-channel stereo `leftPeaks`/`rightPeaks` waveform bars inside floating `372px` `Audio Warp Editor`, 4 stacked `#1a1c21` sidebar cards (`Gain`/`Pitch`/`Formant` knobs + inline borderless inputs + micro `Apply`, `Normalize -3dB`/`Reverse`, `WARP [Off|ON]` + full-width `Crisp/Mixed/Smooth` + `Sync to Project`/`Reset`, `AI Tools` `Vocal to MIDI` + `Extract Stem`), white circular-head `.warp-marker` pins, `Tempo · Speed · Guide` header popover, and neutral carbon polish across `Studio Drawer` and modals.
  - `7fcdc39` — 60FPS compositor/canvas pass: CSS `transform: translateX(...)` playhead overlays on `PianoRoll`/`TempoLane`/`SignatureLane`/`ChordLane`, lifted `ResizeObserver` allocation, missing `useEffect` dependency arrays fixed in `TrackList`/`MixerPanel`, `rAF`-coalesced horizontal scroll ticks, `WeakMap`-cached `vocalNoteGroups` + strided/culled preview bars, batched gridline/divider strokes, and `contain: layout paint`.
  - `0ef00db` — Responsive narrow-viewport (`<=1220px`) wrapping for `.v2-clip-editor-window` toolbars preventing `1100×760` horizontal clipping.
  - `d357777` — Lockstep updates across 7 frontend E2E tests (`test_fx_library_e2e.py`, `test_room_effect_e2e.py`, `test_piano_roll_e2e.py`, `test_ai_instrument_e2e.py`, `test_visual_alignment_e2e.py`, `test_track_header_alignment_e2e.py`, `test_clip_editor_structure_e2e.py`).
  - `b1fdf93` — Removal of residual/overridden `backdrop-filter` CSS declarations from `styles.css` and `tracks-mixer-lanes.css`.
- **Final Throttled Build Verification (after final code edit `b1fdf93`)**:
  - `npx tsc --noEmit && npm run build` under `taskset -c 6,7 nice -n 19 ionice -c 3` -> exit `0` (`✓ 2258 modules transformed`, `✓ built in 787ms`).
- **Post-Edit 10-View Visual & DOM Verification (after `b1fdf93`)**:
  - Throttled Chromium v1255 capture across 10 views (`01_canvas_1440x900`, `02_canvas_1100x800`, `03_mixer_1440x900`, `03b_fx_room_1440x900`, `04_clip_editor_1440x900`, `04b_midi_editor_1440x900`, `05_audio_editor_1440x900`, `06_studio_drawer_voice_1440x900`, `07_studio_drawer_ai_1440x900`, `08_studio_drawer_export_1440x900` saved outside repo under `/home/lijiahua/ace-studio-visual-ref/v2_screenshots/final/`): `console_errors: 0`, `page_errors: 0`, `overflowX: false`, `overflowY: false`, `rawNativeControlsOutsideDaw: 0`, `warp_marker_count: 3`.
- **Throttled Single-File E2E Gates Verified Passing**:
  - `tests/test_performance_e2e.py` (re-verified AFTER final code edit `b1fdf93`, `1400×900@2x`, 3,000 notes): **PASSED** (`playback`: `239` frames, **`59.26 FPS`**, `p95_ms = 16.80 ms`; `scroll`: `239` frames, **`59.75 FPS`**, `p95_ms = 16.70 ms`).
  - Verified on V2 single-file runs (`1 passed`, exit `0` each under `taskset -c 6,7 nice -n 19 ionice -c 3` + `/dev/shm` cleanup):
    1. `tests/test_chord_track_e2e.py` (`7fcdc39`)
    2. `tests/test_fx_library_e2e.py` (lockstep V2 `.v2-fx-panel`)
    3. `tests/test_room_effect_e2e.py` (lockstep V2 `StudioRoom`/`ChoirHall`/`Church` + `.room-dim-badge`)
    4. `tests/test_piano_roll_e2e.py` (verified after `0ef00db` narrow-toolbar wrap fix)
    5. `tests/test_ai_instrument_e2e.py` (lockstep V2 `.studio-drawer` open flow)
    6. `tests/test_visual_alignment_e2e.py` (V2 fullscreen landing + open `Studio Drawer` at `1400×900` & `1120×800`)
    7. `tests/test_track_header_alignment_e2e.py` (V2 `62px` row sync, rail `+` menu, Voice Library & hover quick actions)
    8. `tests/test_clip_editor_structure_e2e.py` (V2 floating `Clip Editor` + `372px` floating `Audio Editor` dock)
- **Clean-Room & Host Safety Audit**:
  - `git diff --name-only main..HEAD -- openace/`: empty (zero backend modifications).
  - `rg -n "backdrop-filter" frontend/src/`: zero matches.
  - Raw `<select>` / `type="range"` / `type="checkbox"` outside `frontend/src/components/daw/`: zero matches.
  - Zero reference files/images/fonts/icons copied from `/home/lijiahua/ace-studio-visual-ref/`; zero added `"ACE Studio"` or `"ACE Bridge"` brand impersonation strings.
  - Full 152-file `pytest` and `tests/test_interop.py` remain intentionally skipped on this shared spinning-HDD (`rotational=1`) host (preserving pre-existing host caveat constraints listed above for `8801` php port, Chromium v1255 latency estimate `610.0ms`, and CPython 3.14 cold import timeout).

### V2.5 Pixel-Precision Visual Polish (2026-12-06, commit `7c41dbb`)

Completed 5 targeted visual refinements on top of V2 (preserving 100% of backend APIs, zero `openace/` diffs, zero `backdrop-filter`, and zero raw native controls outside `components/daw/`):

- **Scope (`7c41dbb`)**:
  1. **Unified Single-Row `38px` Clip Editor Top Bar** (`App.tsx`, `PianoRoll.tsx`, `GeneralMidiEditor.tsx`, `v2-studio.css`): integrated track accent pill + owner-cycle title + `Grid`/`Lang` selects + pure icon tool group + right-aligned `Lyrics…`, `···` actions popover (`Copy`, `Paste`, `Dup`, `Quant`, `Split`, `Merge`, `Vibrato…`, `Zoom`, `Row` sliders), and `×` close button into one `38px` bar (wrapping cleanly below `1220px`).
  2. **Push-Aside `296px` FX / Room Panel** (`v2-studio.css`): `.workspace-grid:has(.v2-fx-panel), .workspace-grid:has(.standalone-room-drawer)` shifts desktop workspace right (`padding-left: 296px`, `box-sizing: border-box`) and expands `.standalone-room-drawer` full-height so zero half-clipped mixer strips peek out.
  3. **Filled Stereo Audio Warp Waveform & Bar Ruler** (`ArrangementView.tsx`, `v2-studio.css`): replaced vertical peak lines with continuous solid filled `L/R` stereo polygon envelopes + inner core highlight, added musical bar/beat ruler ticks + vertical beat gridlines, converted top `Gain`/`Pitch`/`Formant` knobs to compact horizontal layout with hover/focus-revealed `Apply` pill (`0` default shift), and refined Warp markers to white shield-pill heads.
  4. **Clean Arrangement Gutter Micro-Badges** (`ArrangementView.tsx`, `v2-studio.css`): replaced `Vocal`/`MIDI`/`Audio` text labels in `64px` arrangement gutter with subtle `S`/`FX` rounded micro-badges and softened `.rail-square-btn.active` into dark-indigo accenting.
  5. **Quiet Dark Mixer Bottom & Sage-Tinted Faders** (`MixerPanel.tsx`, `v2-studio.css`): tucked `.mixer-loudness-footer` behind a header `LUFS` toggle (default off) leaving an uncluttered dark lower canvas at rest, quieted header typography, and styled stereo volume faders with sage-emerald gradients.
- **V2.5 Throttled Build & 11-View Screenshot Capture**:
  - `npx tsc --noEmit && npm run build` under `taskset -c 6,7 nice -n 19 ionice -c 3` -> exit `0` (`✓ 2258 modules transformed`, `✓ built in 644ms`).
  - All 11 views captured into `/home/lijiahua/ace-studio-visual-ref/v2_screenshots/v2_5/` (`01_canvas_1440x900`, `01b_canvas_clean_1440x900`, `02_canvas_1100x800`, `03_mixer_1440x900`, `03b_fx_room_1440x900`, `04_clip_editor_1440x900`, `04b_midi_editor_1440x900`, `05_audio_editor_1440x900`, `06_studio_drawer_voice_1440x900`, `07_studio_drawer_ai_1440x900`, `08_studio_drawer_export_1440x900`): `console_errors: 0`, `page_errors: 0`, `overflowX: false`, `overflowY: false`, `rawNativeControlsOutsideDaw: 0`.
- **V2.5 Single-File E2E Regression Suite (7/7 Passed After `7c41dbb`)**:
  1. `tests/test_performance_e2e.py`: **PASSED** (`playback`: `239` frames, **`59.26 FPS`**, `p95_ms = 16.80 ms`; `scroll`: `239` frames, **`59.50 FPS`**, `p95_ms = 16.80 ms` at `1400×900@2x`).
  2. `tests/test_piano_roll_e2e.py`: **PASSED**
  3. `tests/test_clip_editor_structure_e2e.py`: **PASSED**
  4. `tests/test_fx_library_e2e.py`: **PASSED**
  5. `tests/test_room_effect_e2e.py`: **PASSED**
  6. `tests/test_ai_instrument_e2e.py`: **PASSED**
  7. `tests/test_visual_alignment_e2e.py`: **PASSED**

### Comprehensive EN / zh-CN Frontend i18n (2026-12-06)

Completed full bilingual (`en` / `zh-CN`) localization across all OpenACE workstation React components, HTML5 canvas overlays, modals, tooltips, aria-labels, context menus, status helpers, and Studio Inspector tabs with zero backend (`openace/`) changes:

- **Architecture (`frontend/src/i18n/`)**:
  - Zero-dependency phrase-keyed `I18nProvider` + `useI18n()` context (`index.tsx`) and split Simplified Chinese dictionaries (`zhCN/shell.ts`, `zhCN/tracksMixer.ts`, `zhCN/editors.ts`, `zhCN/studioInspector.ts`, `zhCN/index.ts`).
  - Default locale remains strictly `'en'` when unset (never auto-switches via `navigator.language`), persisted to `localStorage['openace_ui_locale']`, toggled live via `TransportBar` `.lang-toggle`, and overridable via `?lang=zh` / `?lang=zh-CN` / `?lang=en`.
- **Build & Static Coverage (after final code edit)**:
  - `npm run build` (`tsc && vite build`) under `taskset -c 6,7 nice -n 19 ionice -c 3` -> exit `0` (`✓ 2264 modules transformed`, `✓ built in 593ms`).
  - Static check of `1,322` `t()`/`tr()` literal keys against `zhCN/*.ts`: `0` missing keys.
- **Runtime Chinese DOM & Visual Screenshot Audit (after final build)**:
  - Audited 12 views in headless Chromium across `1440×900` and narrow `1100×800` (screenshots saved outside repo under `/home/lijiahua/ace-studio-visual-ref/v2_screenshots/i18n_zh/`): `0` console errors, `0` page errors, `docOverflow: 0`, `topOverflow: 0`, `rightOverflow: []`, `leftOverflow: []`, and `0` untranslated UI labels across Transport, Project Library, Mixer + FX + Room Effect, FX Library, Piano Roll + Automation, and all 6 Studio Inspector tabs.
- **Single-File E2E Regression Suite (10/10 Passed After Final Frontend Build)**:
  1. `tests/test_i18n_e2e.py`: **PASSED** (verifies strict `'en'` default, `.lang-toggle` switch to `'zh-CN'`, localized Studio/Mixer/FX/Automation views, zero overflow at `1400×900` & `1120×800`, reload persistence, toggle back to `'en'`, and `?lang=zh` / `?lang=en` overrides)
  2. `tests/test_performance_e2e.py`: **PASSED** (`1 passed`, exit `0`, sustaining `>= 55 FPS` & `p95 <= 22 ms` thresholds at `1400×900@2x`, 3,000 notes)
  3. `tests/test_visual_alignment_e2e.py`: **PASSED**
  4. `tests/test_piano_roll_e2e.py`: **PASSED**
  5. `tests/test_fx_library_e2e.py`: **PASSED**
  6. `tests/test_room_effect_e2e.py`: **PASSED**
  7. `tests/test_ai_instrument_e2e.py`: **PASSED**
  8. `tests/test_track_header_alignment_e2e.py`: **PASSED**
  9. `tests/test_clip_editor_structure_e2e.py`: **PASSED**
  10. `tests/test_chord_track_e2e.py`: **PASSED**
- **Hygiene Check**:
  - `git diff --name-only openace/` is empty, `backdrop-filter` count in `frontend/src/` is `0`, raw `<select>` / `type="range"` / `type="checkbox"` outside `frontend/src/components/daw/` is `0`, and `artifacts/` was restored cleanly before commit.
