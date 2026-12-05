# Task365 bounded Sound Generator independent adversarial QC

Verdict: **implementation defects found**. The bounded implementation is not clean enough to treat as correct before merge. I did not modify implementation or git.

## Defects

### 1. Medium — pitch postprocessing can shorten no-reference output below the exact time-selection duration

ACE's documentation says the time selection defines insertion position and duration. Without reference audio, the implementation also promises text2music "at the time-selection duration". However the ffmpeg `rubberband` pitch filter drops a small algorithmic tail for several pitch/duration combinations. Arrangement integration truthfully measures the shortened file, so the generated clip itself is shorter than the selected range.

Exact fixture-backed repro at 120 BPM, selection 1–3 s (expected 2.0 s / 1920 ticks):

| pitch | actual output | actual clip ticks | tick delta |
|---|---:|---:|---:|
| -2 st | 1.981083 s | 1902 | -18 |
| +7 st | 1.987667 s | 1908 | -12 |
| +12 st | 1.972875 s | 1894 | -26 |

Evidence: `t365_pitch_duration_results.json`.

This was hidden by the current tests: the browser test uses pitch +2 (a combination that happened to remain exact for the tested length) and accepts no-reference duration with `abs=0.03`, enough to tolerate the +12 st error above.

Recommended fix: use an offline Rubber Band invocation/filter graph that is explicitly length-preserving. For example, process with sufficient padded tail material and trim/pad back to the exact input frame count, or use a Rubber Band API/CLI path proven to preserve duration. Add a strict frame/tick-duration matrix across representative pitches in the full ±12 range rather than a 30 ms single-point tolerance.

### 2. Medium — reference validation is a time-of-check/time-of-use race and references are not durable job inputs

`create_job` validates the reference path, but the job stores the original mutable path. Because API jobs are asynchronous, the file can be replaced or deleted after validation and before execution/recovery. There is no immutable copy and no execution-time revalidation.

Exact validation-bypass repro:

1. Create a valid 1.0 s reference.
2. Create a sound-generation job; validation stores `source_end_s=1.0`.
3. Replace the same path with a 31.0 s file, which would have been rejected at creation.
4. Run the job.

Observed:

```json
{
  "status": "completed",
  "source_end_s_validated": 1.0,
  "output_seconds": 31.0
}
```

Evidence: `t365_reference_toctou_results.json`.

A deletion variant also fails exactly as expected:

```json
{
  "status": "failed",
  "error": "Error opening '/tmp/.../reference.wav': System error.",
  "output_exists": false
}
```

Evidence: `t365_reference_durability_results.json`.

Impact: the promised <=30 s/10 MB single-reference validation is not durable or enforceable for queued/recovered jobs; recovery can fail or generate from different content than the validated input.

Recommended fix: at job creation, copy the validated reference into an immutable content-addressed or job-scoped render-input file and store that snapshot path in the durable job. Ideally retain execution-time validation as defense in depth. Do not rely on a user-writable original path.

### 3. Medium — asynchronous insertion erases the user's existing undo history

In visible production Chrome:

1. Edited BPM from 120 to 130; the Undo button became enabled.
2. Created an Alt-drag selection and generated a sound through the real UI.
3. After asynchronous completion inserted the clip, the Undo button became disabled.
4. Ctrl+Z could not restore BPM 120; it remained 130.

Evidence: `t365_undo_results.json`, `01_undo_cleared_after_sound_generation.png`, and `task365_sound_generator_qc.mp4`. No console/page errors occurred.

Static cause: the completion project-update event is treated as an external mutation. Because the generated insertion is not part of the local undo ancestry, `App.tsx` clears `past` and `future`. The test server intentionally slowed only fixture generation by two seconds so completion occurred outside the one-second local-mutation suppression window; real ACE-Step generation naturally takes far longer, so this is not a fixture-only behavior.

Impact: users lose the ability to undo unrelated edits made before generation. In a DAW-like arranger this is significant user-trust damage, especially because generation is asynchronous and may complete while the user continues editing.

Recommended fix: model job-completion arrangement insertion as an explicit undoable transaction, or at minimum preserve the existing undo stack and append a synthetic pre-insertion state when the generated clip arrives. Add a production-browser regression that edits a value, waits for real asynchronous completion, and verifies undo remains usable.

## Positive verification

- Independently reran `tests/test_sound_generator.py tests/test_sound_generator_e2e.py`: rc0, **5/5 passed** (`t365_focused_tests.log`).
- Custom restart/recovery probe passed: a durable interrupted sound-generation job was requeued, completed, preserved pitch 2.0/loudness 0.8, wrote output, and produced exactly one clip (`t365_recovery_results.json`).
- No accidental broadening of cover/music-enhancer recovery requirements was visible in static review; sound generation has a separate `_can_recover` branch and is included in the music-generation recovery dispatcher.
- Validation boundary matrix passed: exactly 1 s/120 s accepted; below/above rejected; negative/equal/NaN/infinite selections rejected; 1000-character prompt accepted and 1001 rejected; whitespace rejected; pitch/loudness endpoints accepted and out-of-range/NaN rejected (`t365_validation_results.json`).
- Reference duration exactness passed at creation time: exactly 30 s accepted, 30.01 s rejected; exactly 10 MiB accepted, 10 MiB+1 rejected (`t365_reference_size_results.json`). This does not mitigate the post-validation mutation race above.
- No-reference jobs correctly use ACE-Step `text2music`; reference jobs use cover conditioning. This is an approximation and is truthfully disclosed in UI/MCP copy.
- Production-browser evidence showed the disclaimer, bounded model label, example prompts, reference affordance, pitch/loudness controls, generated clip insertion, and reload persistence. Existing browser evidence showed no console errors and no horizontal overflow.
- Arrangement insertion starts at the selection start and clip duration follows measured generated audio. Track-per-generation behavior is not counted as a defect because separate tracks permit overlapping generated sounds.
- CLI and MCP plumbing are present and covered by the passing focused tests.
- No real GPU/model musical quality was validated; fixture runs prove orchestration only. The UI does not claim SeedAudio/ElevenLabs parity.

## Non-blocking parity observations

- The tool lives in the render side panel rather than the main toolbar location described by ACE documentation.
- The documented multi-reference/canvas-selection/reference-preview/@mention workflows are absent, but the task scope explicitly bounded references to one file and the UI is truthful about that bound.
