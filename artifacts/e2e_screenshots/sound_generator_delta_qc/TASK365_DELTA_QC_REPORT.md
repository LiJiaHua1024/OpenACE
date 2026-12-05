# Task365 Sound Generator delta QC

Verdict: **implementation defects remain**. I did not modify implementation or git.

## Remaining defects

### 1. Medium — the pitch-duration fix preserves frame count by appending silence, losing the real audio tail

The new filter orders Rubber Band first and only then applies `apad`/`atrim`. This makes the frame count exact, but it cannot recover the tail that Rubber Band dropped; it fills the missing tail with digital silence. A continuous 220 Hz sine that should remain continuous after pitch shifting ends early:

| pitch | trailing digital silence after fix |
|---|---:|
| -2 st | 18.46 ms |
| -1 st | 17.58 ms |
| +7 st | 12.50 ms |
| +12 st | 28.29 ms |

Evidence: `t365_postprocess_tail_probe.json`. The strict frame/tick matrix now passes, but frame count alone masks this audio defect (`t365_delta_pitch_matrix.json`).

I also tested the obvious correct ordering without editing implementation: padding **before** Rubber Band and trimming after it produced exact frames with zero trailing silence and nonzero final 20 ms for -2/+7/+12 st. Evidence: `t365_input_padding_alternative.json`.

Recommended fix: move padding before the Rubber Band filter (`apad` on input -> `rubberband` -> `atrim` to the original frame count), not after pitch processing. Add waveform-tail assertions, not only frame-count assertions.

### 2. Medium — externally initiated job insertion still clears/does not join undo history

A clean visible-browser probe:

1. Edited BPM 120 -> 130; Undo was enabled.
2. Waited beyond the one-second local mutation window.
3. Created a sound-generation job through direct API, as CLI/MCP/another client would.
4. Waited for the job to complete and for the frontend to display the generated track.
5. Undo was disabled; the externally inserted clip remained.

Evidence: `t365_external_undo_clean.json`, `02_external_undo_clean.png`, and `task365_delta_undo_qc.mp4`.

Static cause: the undo-preserving branch only runs when the job id is browser-local or the event happens inside `api.recentLocalProjectMutation()`. An externally created job outside that window falls through to the external-update branch, which clears undo history. This matters even in single-user use because CLI/MCP generation is explicitly part of the feature surface and can run while the browser is open.

Recommended fix: treat every newly appearing `created_by_job_id` clip insertion as an undoable additive insertion, regardless of which client created the job, while continuing to clear or reconcile truly external non-job project mutations.

### 3. Low — a narrow finalization race can resurrect a clip if Undo happens after the clip appears but before job completion

Instrumented fast-job evidence shows the browser PUT did contain the correct undo state with no clips, yet the server project still contained `Generated sound` afterward:

```text
PUT tracks: ["Vocal 1"], clips: []
server clips ['Generated sound'] bpm 130.0
```

Evidence: `t365_fast_undo_instrument.txt`.

When the probe waits for job status `completed`, fast local undo works correctly (`t365_fast_undo_completed_instrument.txt`). The race is the small window in which arrangement integration is visible but the job is still running/finalizing diagnostics. `merge_unacknowledged_render_outputs` treats running-job output as fresh and reinserts it because it cannot distinguish intentional undo from a stale autosave.

Recommended fix: make render-output acknowledgement/deletion intent explicit rather than relying only on completion timestamps, or suppress/handle undo of a not-yet-complete insertion consistently.

### 4. Low — PCM reference snapshots are statically exposed and have no lifecycle bound

Reference snapshots are stored under `renders/<project>/sound_inputs`, and `/renders` is statically mounted. Exact probe:

```json
{"url":"/renders/project_d716e638c742/sound_inputs/6e47e3f2146180d006bceb9e7d35dea09c1a89240c566111ac79933d227f8327.wav","status":200,"bytes":72044}
```

Evidence: `t365_snapshot_static_exposure.json`.

This is loopback-only in the default server configuration, so severity is low. Still, CLI/MCP users can now have a local private reference copied into a static tree, snapshots persist after the original is deleted, and there is no cleanup/eviction after successful completion.

Recommended fix: store input snapshots outside the static render tree or behind an intentional API endpoint, and define cleanup after the durable output is complete while retaining enough for interrupted-job recovery.

## Fixes verified as passing

- Exact frame/tick duration matrix passed for -12/-7/-2/+2/+7/+12 st: every output was exactly 48000 frames for a 2s/24kHz fixture and exactly 1920 ticks at 120 BPM (`t365_delta_pitch_matrix.json`). This does not negate the silent-tail defect above.
- Reference replacement after job creation no longer affects execution: replacing a validated 1s reference with a 31s file still produced a 1s output from the snapshot.
- Reference deletion after job creation no longer prevents execution: the job completed with a 1s output.
- PCM snapshot correctness passed for the ffmpeg-only APE fixture: 44100 Hz, mono, 16317 frames, PCM_24, correlation 1.0 (`t365_snapshot_correctness.json`).
- Restart recovery with the original reference deleted passed: recovered 1 job, snapshot existed, final status completed, one clip at tick 960 with duration 1152 ticks, pitch/loudness preserved (`t365_delta_recovery_probe.json`).
- Cover/music-enhancer recovery requirements were not broadened in the direct matrix: missing cover strength is still unrecoverable, complete cover/music-enhance jobs remain recoverable, and sound generation has its own field requirements (`t365_recovery_matrix.json`).
- Validation boundaries still passed: 1s/120s exact selection accepted; prompt/pitch/loudness bounds enforced; exactly 30s reference accepted; over-30s rejected (`t365_delta_validation_results.json`). Exactly 10MiB accepted and 10MiB+1 rejected (`t365_delta_size_results.json`).
- Independently reran `tests/test_sound_generator.py tests/test_sound_generator_e2e.py`: rc0, 5/5 passed (`t365_delta_focused.log`). The included slow-completion browser undo sequence passed.
- Fast local completion undo passed after waiting for job completion: the instrumented undo PUT removed the generated clip and the server stayed at BPM 130 with zero clips (`t365_fast_undo_completed_instrument.txt`).
- No console/page errors were observed in the visible undo probes.

## Notes

- The visible recording contains an initial fast probe that was later classified as synchronization/finalization-race evidence rather than a simple fast-undo failure; the headless instrumented probes provide the cleaner distinction. The external-undo failure shown later in the recording is valid.
- Real GPU/model musical quality remains unvalidated; fixture evidence validates orchestration only.
