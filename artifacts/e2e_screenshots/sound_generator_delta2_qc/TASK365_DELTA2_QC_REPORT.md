# Task365 Sound Generator second delta QC

Verdict: **no implementation defect found in the tested second-pass scope.** I did not modify implementation or git.

## Assertions

- Rubber Band tail correctness: **passed**. Continuous-sine outputs remained exact-frame with zero trailing digital silence for -12/-7/-2/-1/+1/+2/+7/+12 st at 24kHz/2s. Final 20 ms was nonzero with substantial RMS/peak. Edge matrix also passed stereo 1s at 24kHz/44.1kHz and 2s at 48kHz for ±12 st. Evidence: `t365_d2_tail_probe.json`, `t365_d2_tail_edge_matrix.json`.
- Exact duration: **passed**. Outputs retained exact input frame counts in every probed pitch case.
- Reference mutation/deletion durability: **passed**. Replacing a validated 1s reference with 31s content still produced 1s output; deleting the original did not prevent completion. Evidence: `t365_d2_reference_static.json`.
- Reference snapshot placement/static exposure: **passed**. Snapshots are under `data/sound_inputs/<project>/`, outside `/renders`; direct `/renders/...` and root static probes returned 404. Evidence: `t365_d2_reference_static.json`.
- PCM snapshot correctness: **passed**. APE fixture snapshot was PCM24, 44.1kHz mono, 16317 frames, duration 0.37s, correlation 1.0. Evidence: `t365_d2_snapshot_correctness.json`.
- External/API job undo: **passed** in visible production Chrome. External insertion appeared, Undo remained enabled, Undo removed the generated clip, and BPM 130 was preserved. Evidence: `t365_d2_external_undo_visible.json`, `03_d2_external_undo_visible.png`, `task365_delta2_external_undo.mp4`.
- Pre-completion undo: **passed**. The job was still `running` when the clip became visible; Undo removed the clip and preserved BPM 130. Evidence: `t365_d2_precompletion_undo.json`.
- Stale-autosave protection: **passed** in an end-to-end API probe. A stale whole-project PUT whose timestamp predated job completion and which lacked awareness preserved the fresh generated clip while retaining the stale BPM edit. Evidence: `t365_d2_stale_autosave_api.json`.
- Acknowledged intentional deletion: **passed**. The same stale PUT with `render_job_awareness` for the job honored deletion. Evidence: `t365_d2_stale_autosave_api.json`.
- Cover/music-enhancer merge behavior: **passed** in a direct merge matrix. For sound_generate, cover, and music_enhance, stale unacknowledged outputs were preserved while acknowledged outputs could be intentionally deleted. Evidence: `t365_d2_awareness_merge_matrix.json`.
- Focused regression batch: **passed**. Independently reran `tests/test_sound_generator.py tests/test_sound_generator_e2e.py`, rc0, 5/5. Evidence: `t365_d2_focused.log`.

## Non-defect notes

- Reference snapshots still persist as durable job inputs after completion. They are now outside the static tree, so I did not count this as a defect; if desired, lifecycle cleanup/refcounting can be a later hardening task.
- Fixture evidence validates orchestration only; real GPU/model musical quality remains unvalidated.
