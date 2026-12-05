# Warp Markers Browser QA

## Verdict

The browser feature is **not currently usable end-to-end**. Two reproducible product defects were found. Interactive browser warp editing, undo/redo, deletion, reset, and toggle behavior could not be fully tested because the server warp endpoint fails before any browser-driven warp mutation.

## Defect 1 — Every server-side warp request fails with HTTP 500

Repro:

1. Create/import a non-silent audio clip.
2. Open the dedicated Audio Clip Editor.
3. Click `Warp off` (the toggle intended to enable warp).

Observed:

- Browser panel shows `Internal Server Error`.
- POST `/api/projects/{project}/tracks/{track}/clips/{clip}/warp` returns `500`.
- Backend traceback ends with:

```text
File "/home/ubuntu/repos/OpenACE/openace/server/app.py", line 992, in warp_clip
  updated, output = set_clip_warp_enabled(project, clip, bool(request.enabled), UPLOADS)
NameError: name 'set_clip_warp_enabled' is not defined
```

- Current server import line imports only:

```python
from openace.core.audio_editing import auto_analyze_long_clip_tempo, process_audio_clip, vocal_midi_track_from_clip
```

so the warp functions referenced by the endpoint are missing.
- Clip state remains unwarped: `warp_active=false`, no markers, original path.

Evidence: `02_warp_toggle_500_error.png`, `warp_failure_and_audio_evidence.json`.

## Defect 2 — Trim recovery instruction is impossible to follow: reset does not clear/rebase stale `warp_source`

Supporting CLI/core evidence, because the browser endpoint is blocked by Defect 1:

1. A valid custom warp was created with markers `0→0`, `2→3`, `4→4`.
2. Warp was disabled; original path was restored and custom markers were preserved correctly.
3. Re-enable without trim worked and rendered a new proxy correctly.
4. Warp was disabled again, then the test clip duration was changed from `3840` to `2880` ticks to simulate arrangement trimming while warp was off.
5. Re-enable correctly failed with:

```text
the visible clip trim changed while warp was off; reset warp markers before re-enabling
```

6. `warp-clip --reset` succeeded and replaced markers with endpoints `[0,3]` for the trimmed 3-second visible clip.
7. Re-enable after that reset still failed with exactly the same error.

Reason visible in state: `warp_source` still contains the stale old `duration_ticks=3840`, while the trimmed clip is now `2880`; re-enable compares those values before considering the reset markers. Thus the error tells the user to reset, but resetting does not make re-enable possible.

Evidence: `warp_cli_semantics.json`.

## Passing/supporting evidence despite the server blocker

A valid warp state was seeded through the CLI/core path only to inspect otherwise-blocked UI behavior. This is supporting evidence, not interactive browser coverage.

- Core/CLI valid warp succeeded with markers `0→0`, `2→3`, `4→4`.
- Output path became `clipproc_7fb01760666e_warp.wav`; `warp_active=true`; `warp_source` retained the original upload path.
- Output duration remained exactly fixed: original `96000` samples / `4.0s`; proxy `96000` samples / `4.0s` at 24 kHz.
- Measured impulse timing changed truthfully:
  - original: `[1.002, 2.002, 3.002]`
  - proxy: `[1.495958, 3.017167, 3.514958]`
  - expected approximately `[1.5, 3.0, 3.5]`
- CLI invalid endpoint validation passed: first marker `source=0.1,target=0` exited nonzero with `the first warp marker must pin source 0s to target 0s`; project file SHA was unchanged.
- CLI disable restored the original unwarped path and preserved all three custom markers including interior target `3.0`.
- CLI re-enable without trim rendered a proxy again and preserved markers.
- In the browser, the CLI-seeded warped state rendered three markers at `0%`, `75%`, `100%`; all were inside the waveform/panel with no overflow/layout breakage.
- The warped waveform itself visibly matched the measured timing: impulses at about `37.5%`, `75%`, `87.5%` of the fixed 4-second panel.
- Playback started successfully in the warped state. The exact proxy basename `clipproc_7fb01760666e_warp.wav` was fetched by the frontend media/playback pipeline.
- Reverse while warp was active was blocked with the exact actionable error `disable or reset non-destructive warp before baking another audio transform`, with path/history unchanged.
- Layout remained exact `1280/1280/1280`.

## Untested because of Defect 1

- Browser toggle on/off.
- Browser double-click add marker.
- Browser marker drag and transient target preview.
- Browser double-click delete marker and re-render.
- Browser Reset warp.
- Browser undo/redo of warp operations.
- Browser-driven trim-change validation and recovery.
- Reload persistence of a browser-created warp.

## Console/network note

The initial warp toggle caused an unexpected HTTP 500. The later bake-block probe intentionally caused a 422 resource error while verifying validation; the visible error itself was correct and the clip remained unchanged. No page-error or layout regression was observed in the CLI-seeded static panel state.

## Artifact index

- `01_panel_before_warp.png`
- `02_warp_toggle_500_error.png`
- `03_cli_seeded_warp_markers.png`
- `04_bake_blocked_while_warp_active.png`
- `05_playback_warp_proxy.png`
- `warp_failure_and_audio_evidence.json`
- `warp_static_results.json`
- `warp_cli_valid_output.json`
- `warp_cli_semantics.json`
- `warp_cli_invalid_endpoint_error.txt`
