# ACE-Step Text2Music Instrumental Workflow QA

Visible-Chrome QA of the current uncommitted branch `devin/1795696369-dynamic-expression` after rebuild/restart/cache-bust (`index-BwAdeA4V.js`), using `OPENACE_CI_SYNTH_FIXTURE=1` and fixture delay. No implementation files modified. Main project: `project_e90f51e31f3c`.

## Result

No product defect found in the tested workflow.

## Exact findings

### Playhead and UI generation

- Visible ruler seek produced transport readout `1.3.1 / 00:01.06`.
- At 120 BPM this corresponds to `1020` ticks (`1.0625s`); the first job therefore correctly used `arrangement_start_ticks=1020`.
- Instrumental duration was set to exactly `2` seconds in the visible UI.
- Distinctive caption: `QA sparse glass bells, dry kick, short test instrumental`.
- `Generate instrumental at playhead` created a `text2music` job without page reload.

### FIFO serialization and truthful progress

A second supplementary API job (`1s`, start `2880`) was queued while the UI job was active. Samples show serialization:

```text
t=0.01s: first running 92% "writing acoustic diagnostic"; second queued 0%
t=1.28s: first completed; second running 5% "running explicit CI music fixture"
t=1.30s: second running 82% "writing fixture instrumental output"
t=1.34s: second running 92% "writing acoustic diagnostic"
t=2.01s: second completed 100%
```

This is FIFO/serialized, and progress is coarse/truthful rather than fake-smooth.

Final jobs:

```json
first={"mode":"text2music","status":"completed","arrangement_start_ticks":1020,"duration_seconds":2.0,"engine":"explicit CI music fixture","fixture":true}
second={"mode":"text2music","status":"completed","arrangement_start_ticks":2880,"duration_seconds":1.0,"engine":"explicit CI music fixture","fixture":true}
```

### Arrangement insertion and audio measurements

Accompaniment track `ACE-Step BGM` was created. Without reload, clips appeared labeled `Generated instrumental`:

```json
first={"start_ticks":1020,"duration_ticks":1920,"label":"Generated instrumental"}
second={"start_ticks":2880,"duration_ticks":960,"label":"Generated instrumental"}
```

At 120 BPM these are exactly `2.0s` and `1.0s` respectively.

Measured WAVs:

```json
first={"duration_seconds":2.0,"sample_rate":24000,"rms":0.0629854141,"peak":0.1711425781}
second={"duration_seconds":1.0,"sample_rate":24000,"rms":0.0630365393,"peak":0.1711425781}
```

### Playback/stop/seek

- Playback started at `1.3.1 / 00:01.06` and advanced to about `2.1.4 / 00:02.43`.
- Transport play state active (`play-button playing`).
- Loudness became available and non-silent in the visible UI: about `M -26.8`, `S -27.1`, `max -25.4`; because the project contained no other audio, this is strong visible evidence the generated instrumental was in the playback graph.
- Stop reset transport exactly to `1.1.1 / 00:00.00`.
- No playback error banner.

### Undo/redo/reload

- Undo and redo buttons were disabled after job-created insertion.
- Ctrl+Z and Ctrl+Y did not alter either clip; exact clip tuples unchanged.
- Reload restored exactly the same clips/paths/start/duration/labels.

### Layout and regression surface

- Vocal2BGM button rendered.
- Repaint controls rendered after sidebar scroll: start/end fields, `Repaint selection`, separation and SVC controls; no overlap or clipping observed.
- Vocal2BGM was disabled because no source was selected; Repaint was disabled because no valid repaint selection/target existed. These are truthful disabled states, not dead controls.
- Instrumental input and Generate button rendered cleanly.
- `body_scrollWidth=1272`, `innerWidth=1272`; no horizontal overflow.
- Browser console errors/warnings: none.
- Failed browser network responses: none.

### CLI/MCP atoms

CLI atom passed in fixture mode:

```text
openace-tool text2music project_f3c8fe8bf044 --caption 'cli atom bells' --duration 1 --start-ticks 480
```

Result: exit `0`, job completed, clip inserted at `(start_ticks=480,duration_ticks=960,label='Generated instrumental')`, WAV exactly `1.0s` at `24000Hz`.

MCP was not retested here because this testing session has no MCP server configured; direct smoke evidence was already supplied in the handoff.

## Harness note

The initial harness expectation assumed the ruler click would produce exactly `960` ticks, but the actual visible playhead was `1020` ticks (`00:01.06`). The implementation correctly used that exact current playhead; the generated clip start `1020` is therefore correct. This was a harness expectation error, not a product defect.

## Artifacts

- Video: `/home/ubuntu/screencasts/text2music-workflow-qa/text2music-workflow-qa-edited.mp4`
- Exact JSON: `text2music_results.json`
- CLI JSON: `cli_text2music_result.json`
- `01_before_generate.png`
- `02_jobs_completed.png`
- `03_clip_visible_without_reload.png`
- `04_playing_generated_clip.png`
- `05_reload_persistence.png`
- `06_music_controls_layout.png`
- `07_repaint_controls_scrolled.png`
- `08_jobs_panel_scrolled.png`
