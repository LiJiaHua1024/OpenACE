# Task365 final reference immutability micro-QC

Verdict: **no defect found in the exact final micro-delta scope.** I did not modify implementation or git.

## Checks

- Static inspection: `validate_sound_reference` now writes the exact validated payload bytes to a unique `input-<digest>-<timestamp><suffix>` private copy, decodes that copy, and unlinks it in `finally`; PCM output still uses unique `decode-*` plus atomic `os.replace`.
- Valid WAV: passed. Controlled instrumentation mutated the user-writable original to garbage immediately before decode; decoding still used the private copy, the copy existed during decode, and the resulting snapshot was valid 1.0s audio.
- Valid APE: passed. Snapshot duration 0.37s, 44.1kHz mono.
- Malformed input: passed. Invalid bytes raise `ValueError` loudly rather than silently producing a snapshot.
- Shared snapshot concurrency: passed. Eight concurrent validations of identical payload produced one content-addressed snapshot, all durations exactly 1.0s, and the final snapshot probed valid.
- Temp leakage: passed in success, malformed-input, and concurrency paths. Zero `input-*` and zero `decode-*` temp files remained.
- Static exposure: passed. Snapshot was outside `/renders`; guessed `/renders/sound_inputs/...` URL and `/renders/` both returned 404.
- Focused backend regression: independently reran `tests/test_sound_generator.py`, rc0, 4/4 passed.

## Evidence

- `t365_final_reference_immutability.json`
- `t365_final_probe_output.txt`
- `t365_final_focused.log`
