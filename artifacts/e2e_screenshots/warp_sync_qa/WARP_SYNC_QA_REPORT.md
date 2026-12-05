# Warp Sync to Project + Beat-Suggested Marker QA

Real-browser QA on the uncommitted working tree after rebuilding the production frontend, restarting the fixture backend, and cache-busting the browser. Fixture: an 8-second accented nominal-120 BPM click track placed at tick 480 (0.5s), so analyzed downbeats were off the project's 2-second 4/4 bar grid.

## Product defects / red flags

### 1. Warp segment-boundary rendering loses or corrupts downbeat transients

Sync correctly wrote markers pinning analyzed downbeats to project-bar-relative targets:

- `1.216 -> 1.5`
- `3.221333 -> 3.5`
- `5.226667 -> 5.5`
- `7.210667 -> 7.5`
- endpoints fixed at `0 -> 0`, `8 -> 8`

However the rendered proxy does not preserve the middle downbeat transients truthfully. Local peak measurements in a ±60ms window:

| source -> target | original peak | synced peak |
|---|---:|---:|
| `1.216 -> 1.5` | `0.800` at `-15.9ms` | `0.806` at `-31.8ms` |
| `3.221333 -> 3.5` | `0.800` at `-21.2ms` | **`0.040` at `+14.0ms`** |
| `5.226667 -> 5.5` | `0.800` at `-26.5ms` | **`0.026` at `+15.0ms`** |
| `7.210667 -> 7.5` | `0.800` at `-10.5ms` | `0.864` at `-11.1ms` |

Thus the middle two downbeats are attenuated by about 95–97% and no longer provide usable bar transients. This is especially serious for Sync to Project because downbeats are exactly the musical events the feature is meant to preserve and align. Evidence: `boundary_transient_measurements.json`, `sync_audio_quant.json`, `quant_sync_waveform_alignment.png`, `synced_proxy.wav`.

### 2. Playback is currently blocked by the audio-output clock watchdog, including an unwarped control

Pressing Play on the warped project repeatedly produced:

```text
Audio output clock stalled; playback was stopped instead of pretending transport time was advancing. Press Play again to rebuild the audio engine.
```

A fresh unwarped control clip produced the same watchdog after a clean reload, so this is not proven to be warp-specific. It still prevented verification of audible playback in this environment. Exact proxy files were fetched under `/uploads/..._warp.wav` by the frontend, but audible playback correctness is **untested**, not passed. Evidence: `18_playback_synced_proxy.png`, `23_playback_retry_during.png`, `25_playback_third_attempt.png`, `26_unwarped_playback_control.png`.

## Passing evidence

- Real UI Analyze BPM produced `122.283 BPM`, 16 beats, and four plausible accent-phase downbeats `[1.216, 3.221333, 5.226667, 7.210667]`; no seeding was used.
- Warp enable created fixed endpoint markers without error.
- A custom midpoint marker was added and deliberately dragged to non-identity target `4.737752161383285` before sync.
- Confirmation cancel showed the exact overwrite confirmation, sent `0` warp POSTs, and left path/markers/history exactly unchanged.
- Confirmation accept sent exactly `1` warp POST, overwrote custom markers with the four project-bar markers, created a new proxy, preserved fixed duration exactly `7680` ticks / `192000` samples / `8.0s`, and retained the original upload in `warp_source`.
- Synced marker DOM positions after reload were exactly `0%`, `18.75%`, `43.75%`, `68.75%`, `93.75%`, `100%`; count `6`.
- Undo restored the pre-sync custom/proxy state; redo restored exact synced markers/path/duration.
- Reload persisted exact path/markers/active/duration.
- Inverse-mapped double-click creation passed: a click at target approximately `0.894736s` inside the first warped segment created source exactly `0.725333s` (the unwarped analyzed beat) and target `0.8876080691642652s`, not false `source=target`. Exactly one POST/history entry; fixed duration remained `7680` ticks.
- CLI no-downbeat regression exited nonzero with `sync to project requires analyzed downbeats; run Analyze BPM first`; direct MCP-layer call produced the same `ValueError`; path remained original, warp inactive, markers/history empty.
- Browser console errors `[]`, page errors `[]`, failed network responses `[]`; backend scan found no traceback/error. Layout remained normal at viewport `1280x841`, panel `720x261` with no clipping of controls.

## Harness notes

Initial attempts hit harness-only issues: browser-native context menu left open, wrong canvas row/x coordinate at reset zoom, and wrong transport button title (`Space`, not `Play Space`). These were corrected and are not product defects.

## Artifact index

- `01_panel_before_analysis.png` through `10_confirm_accept_synced.png`
- `16_recheck_confirm_cancel.png` through `22_final_inverse_state.png`
- `23_playback_retry_during.png` through `27_final_warp_project_state.png`
- `warp_sync_stage3_results.json`
- `boundary_transient_measurements.json`
- `sync_audio_quant.json`
- `quant_sync_waveform_alignment.png`
- `synced_proxy.wav`

## Focused boundary-transient fix retest

The boundary-transient defect is fixed in the focused retest. No new product defect was found.

Fresh same-scenario clip, real UI Analyze BPM, Warp on, Sync to Project:

| source -> target | original peak/time error | synced peak/time error |
|---|---:|---:|
| `1.216 -> 1.5` | `0.800`, `-15.9ms` | `0.627`, `-26.8ms` |
| `3.221333 -> 3.5` | `0.800`, `-21.2ms` | `0.768`, `-21.0ms` |
| `5.226667 -> 5.5` | `0.800`, `-26.5ms` | `0.751`, `-26.3ms` |
| `7.210667 -> 7.5` | `0.800`, `-10.5ms` | `0.669`, `-10.9ms` |

Middle transients are no longer attenuated; their timing offsets closely track the original analysis-frame-to-transient offsets. Duration remained exact `7680` ticks / `192000` samples / `8.0s`. Undo restored the original unwarped path; redo restored the exact synced proxy/markers. Reload persisted exact state with six visible markers. One playback attempt produced no watchdog/error banner. Console/page errors/network failures were empty and layout remained normal.

Evidence: `warp_boundary_retest_results.json`, `fix_synced_proxy.wav`, `fix_quant_sync_waveform_alignment.png`, `fix_01_panel_before_analyze.png` through `fix_06_playback_once.png`.
