# Task366 bounded Speech Generator adversarial QC

Verdict: **implementation defects found.** I did not modify implementation or git.

## Defects

### Medium — API silently accepts and ignores wrong render fields

`POST /api/projects/<id>/render/speech-generate` returns 200 and creates a speech job when the request contains irrelevant/meaning-changing fields such as `source_audio`, `lyrics`, `start_s/end_s`, `duration_seconds`, or `reference_voice`. Those fields are silently ignored rather than rejected. This is especially misleading for `source_audio`/`reference_voice`, because a caller can reasonably believe reference conditioning was used when it was not.

Exact evidence: `t366_api_probe.json` shows all of these wrong-field probes with status 200:

- `source_audio_wrong_field`
- `lyrics_wrong_field`
- `time_selection_wrong_fields`
- `duration_wrong_field`
- `reference_voice_wrong_field`

The lower-level service rejects `source_audio`/lyrics but still accepts/persists some unrelated fields when called directly; the API endpoint bypasses even the source-audio validation by simply dropping the field.

Recommended fix: reject non-applicable render keys explicitly at the API boundary (preferably using `model_fields_set`/equivalent) and tighten direct service validation for `track_id`, `clip_id`, `reference_voice`, `start_s/end_s`, and `duration_seconds` on speech jobs.

### Low — job engine metadata falsely labels Piper speech as ACE-Step/music fixture

`RenderService.create_job` assigns speech jobs the music engine label. In production the job says `ACE-Step 1.5`; in fixture mode it says `explicit CI music fixture`, despite execution actually using `Piper neural TTS` or `explicit CI speech fixture`.

Exact evidence:

- `t366_service_recovery_fifo.json`: `job_engine: ACE-Step 1.5`, `speech_engine_name: Piper neural TTS`
- Browser job evidence: `engine: explicit CI music fixture` for a completed speech job.

Recommended fix: choose `speech_engine_name` when `mode == SPEECH_GENERATE` and add a regression assertion.

## Passing checks

- Parser positive/negative matrix: passed for valid English/Mandarin turns, valid-shaped unknown mentions, mention-only scripts, exactly 3000 accepted, 3001 rejected, exactly four distinct speakers accepted, five rejected. Evidence: `t366_parser_validation.json`.
- Curated voice IDs all exist upstream in the public Piper `voices.json`; no weights were downloaded or committed.
- Real Piper English output from already-downloaded open voices: nonzero 44.1kHz mono; speed x0.5/x1/x2 materially changed duration (`slow/normal=1.642`, `fast/normal=0.622`). Evidence: `t366_real_piper_probe.json`.
- Real mixed English+Mandarin synthesis: 44.1kHz mono, nonzero, no segment temp files left. Concat boundary plot: `t366_concat_boundary.png`.
- Pitch/loudness: gain x0.5 RMS ratio exactly 0.5; controlled voiced-speech f0 median ratios were about 2.015 for +12st and 0.502 for -12st, with exact frame counts. Evidence: `t366_pitch_loudness_probe.json`, `t366_pitch_f0_probe.json`.
- Real synthesis cancellation: passed; cancellation raised `JobCancelled`, no output file, no segment temp leakage. Evidence: `t366_real_piper_probe.json`.
- Model-download subprocess cancellation: passed in controlled subprocess instrumentation; terminate was invoked, `JobCancelled` surfaced, and no final model/config appeared. Evidence: `t366_download_cancel_probe.json`.
- Recovery with real Piper engine: passed; interrupted job recovered and completed at 44.1kHz, inserted at tick 960. Evidence: `t366_service_recovery_fifo.json`.
- FIFO: passed in controlled instrumentation; three speech jobs started strictly in submission order. Evidence: `t366_service_recovery_fifo.json`.
- API validation positive controls: unknown voice, unknown mention, and out-of-range speed returned 422. Static guessed voice-model URL and `/renders/` returned 404. Evidence: `t366_api_probe.json`.
- Visible production-browser flow: passed. Invalid mention showed a visible error and no job; valid multispeaker generation inserted at tick 960; Undo removed it; Redo restored it; reload persisted it; horizontal overflow was zero; no page errors. The only console error was the deliberate 422 rejection. Evidence: `t366_browser_probe.json`, screenshots, recording.
- Independent focused batch: rc0, `....s.` (4 passes + expected real-Piper skip + browser pass). Evidence: `t366_focused_tests.log`.

## Notes / non-defect observations

- Real Piper output peaks can reach full scale but only isolated samples were observed at exactly +1.0 in the probe; I did not count this as clipping corruption.
- Piper duration is inherently somewhat nondeterministic even for repeated identical text, so exact repeated durations were not treated as a requirement.
- Malformed partial mentions such as `@en_US-lessac` can be treated as literal spoken text when no valid mention exists, but are rejected once a valid mention exists. This is inconsistent, but I did not count it as a defect because the documented syntax only defines full `@voice-id` tokens.
