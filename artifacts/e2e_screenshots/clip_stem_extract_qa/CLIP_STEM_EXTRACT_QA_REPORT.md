# Dedicated Clip Stem Extraction QA

Real-browser QA after rebuilding the production frontend and restarting the fixture backend (`OPENACE_CI_SYNTH_FIXTURE=1`). Source clip was trimmed to exact audible source segment 1–4s: arrangement start `1440` ticks, offset `960` ticks, visible duration `2880` ticks / 3s.

## Product defect

### UI Extract never queues because audio track context is rejected by Vocal2BGM validation

Repro:

1. Double-click the trimmed arrangement audio clip.
2. Choose nondefault stem `drums`.
3. Click Extract.

The panel surfaces:

```text
Vocal2BGM track must be a vocal track
```

Server log shows the UI request as HTTP 422 and no job is queued. Root cause is evident in the integration path: the frontend passes the arrangement audio `track_id` together with `clip_id`; `create_job` for EXTRACT_STEM calls `resolve_vocal2bgm_source`, whose `track_id` branch requires a vocal track before considering the explicit clip context. Thus the new UI integration is blocked for ordinary arrangement audio clips.

Evidence: `02_extract_queued_notice.png` and server log entries.

## Supporting backend evidence (not UI-pass evidence)

Calling the same endpoint with explicit `clip_id` but no audio `track_id` completed successfully, proving the underlying exact-segment backend path works:

- job `job_5275514cb8cb`, fixture engine, status `completed`
- exact source `/uploads/upload_2dbf573a27ad_sync_offbar_clicks.wav`
- exact `source_start_s=1.0`, `source_end_s=4.0`
- exact `arrangement_start_ticks=1440`, `clip_id=clip_46d33331d826`, `music_track=drums`
- created exactly one `Extracted Drums` audio lane and one clip labeled `Drums stem`
- created clip exact start `1440`, duration `2880`, offset `0`
- output exact `72000` samples / `3.0s` at 24kHz, nonzero RMS `0.0534`
- after browser reload the aligned lane/clip persisted visually at the same arrangement position

This does **not** clear the UI defect; users cannot reach that path through the new Extract button.

## Other results

- Panel correctly showed trimmed metadata `3.000s` and `offset 960 ticks`.
- Stem select visibly offered nondefault `drums`; selection itself worked.
- Error surfacing in the panel worked and was actionable enough to expose the validation failure.
- Layout regression passed: Warp off, Reset warp, Sync to Project, Stem select, and Extract all fit visibly in the panel at normal viewport. Panel `720x274`, controls `694x79`, no severe overflow.
- Playback remains untested/blocked: one attempt again produced the environmental/non-warp-specific audio-output clock stall. Per instruction, no further time was spent.
- Backend scan had no traceback/errors. Expected HTTP 422 from the UI defect and HTTP 200 from the direct supporting call were present.

## Artifacts

- `01_trimmed_panel_stem_control.png`
- `02_extract_queued_notice.png` — despite filename, this is the visible failure state
- `03_backend_created_aligned_lane.png`
- `04_playback_once.png`
- `05_layout_warp_stem_controls.png`
- `backend_support_results.json`
- `visual_finish_results.json`

## Focused defect-fix retest

The prior UI-blocking defect is fixed. On a fresh ordinary trimmed arrangement audio clip, selecting `drums` and clicking Extract queued and completed `job_358748bf182e` with exact `source_start_s=1.0`, `source_end_s=4.0`, `arrangement_start_ticks=1440`, explicit clip context, and `music_track=drums`. Exactly one `Extracted Drums` lane/clip was created at start `1440` with duration `2880`; output was exact `72000` samples / `3.0s`. Reload persisted the aligned lane. Warp controls and Stem controls remained visible without overflow. Browser console/page errors/failed network responses were empty. Playback was not retested due the known environmental watchdog.

Evidence: `clip_stem_extract_fix_results.json`, `fix_01_panel_drums_before.png` through `fix_05_layout_warp_controls.png`.
