# Task366 speech validation final delta QC

Verdict: **no defect found in the tested final-validation scope.** I did not modify implementation or git.

## Assertions

- Exact prior `speech_pitchh` typo repro: **passed**. HTTP 422, Pydantic `extra_forbidden`, zero new speech jobs.
- Exact prior `totally_unknown_field` repro: **passed**. HTTP 422, Pydantic `extra_forbidden`, zero new speech jobs.
- Declared wrong-field protection remains: **passed**. `source_audio` still returns endpoint-level 422 and creates zero jobs.
- Valid browser-shaped speech payload: **passed**. HTTP 200, mode `speech_generate`, pitch 2.0 preserved, engine `explicit CI speech fixture`, one job created.
- Sound endpoint regression: **passed**. Valid declared payload accepted with HTTP 200 and `explicit CI music fixture` provenance.
- Text2music endpoint regression: **passed**. Valid declared payload accepted with HTTP 200 and `explicit CI music fixture` provenance.
- Same-family strictness spot check: **passed**. An unknown extra on sound generation is also rejected as `extra_forbidden`; no valid-payload regression observed.
- Independent focused matrix: **passed**. `tests/test_conflict_safe_project_save.py tests/test_sound_generator.py tests/test_speech_generator.py` rc0; progress `...................s` = 19 passed, 1 skipped.
