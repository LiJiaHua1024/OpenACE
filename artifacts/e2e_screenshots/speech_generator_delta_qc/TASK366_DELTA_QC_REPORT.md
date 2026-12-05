# Task366 Speech Generator delta QC

Verdict: **one residual low-severity defect found.** I did not modify implementation or git.

## Residual defect

### Low — undeclared/misspelled extra request fields are still silently accepted

The endpoint now rejects every *declared* wrong `RenderRequest` field from the prior repro, but `RenderRequest` does not forbid Pydantic extras. Therefore arbitrary or misspelled fields never enter `request.model_fields_set` and bypass the new strict check.

Exact repro:

```json
{
  "arrangement_start_ticks": 0,
  "caption": "typo probe",
  "speech_voice": "en_US-lessac-medium",
  "speech_speed": 1,
  "speech_pitch": 0,
  "speech_loudness": 1,
  "speech_pitchh": 12
}
```

Observed: HTTP 200, job accepted, `speech_pitch` remained default `0.0`; the misspelled `speech_pitchh` was silently ignored. Evidence: `t366_delta_typo_probe.json`. A generic `totally_unknown_field` probe also returned 200 and created a job. Evidence: `t366_delta_probe.json`.

Recommended fix: forbid extras on the request model for this endpoint (or otherwise inspect the raw JSON keys) in addition to the declared-field allowlist.

## Fixed assertions

- Exact prior API repro fields: **passed**. `source_audio`, `lyrics`, `start_s/end_s`, `duration_seconds`, `reference_voice`, `track_id`, and `clip_id` all returned 422 with zero new speech jobs.
- Valid browser-shaped speech request: **passed**. HTTP 200, mode `speech_generate`, engine `explicit CI speech fixture`.
- Engine provenance: **passed**.
  - Fixture direct service/API: `explicit CI speech fixture`.
  - Production direct service construction: `Piper neural TTS`.
- Direct service validation: **passed**. Reference voice, track/clip targeting, time selection, and duration fields were rejected for speech.
- Sound/music regression: **passed**. Valid sound-generation and text2music jobs still created directly and through their endpoints, retaining `explicit CI music fixture` provenance and correct durations.
- Focused backend regression: **passed**. Independently reran `tests/test_speech_generator.py`: rc0, `....s` (4 passes + expected real-Piper skip).
