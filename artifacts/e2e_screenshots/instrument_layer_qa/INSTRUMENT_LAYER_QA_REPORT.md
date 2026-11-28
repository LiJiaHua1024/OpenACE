# ACE-Step Instrument-Layer Generation QA

Visible-Chrome QA of the uncommitted working tree after production rebuild/restart/cache-bust (`index-BAlF_yS6.js`, unique query `instrumentlayerqa=...`). Backend used `OPENACE_CI_SYNTH_FIXTURE=1`. Main project `project_06847e65c6e0`; source was a 2.0s/24000Hz audio clip imported at nonzero playhead `1020` ticks (`1.3.1 / 00:01.06`, 120 BPM). No implementation files modified.

## Result

One product defect found in durable recovery. The primary visible generation workflow itself passed.

## Product defect: recovered instrument-layer job duplicate-integrates lane and clip

A supplementary shell/API recovery atom deliberately killed the backend while job `job_4b136eab4083` was durable as:

```json
{"status":"running","mode":"instrument_layer","music_track":"synth","message":"writing acoustic diagnostic"}
```

At that point integration had already been saved before the diagnostic phase. After backend restart, recovery re-ran the same job to completion, but integration was not idempotent. The project ended with **two** separate tracks both named `ACE-Step Synth`, both `created_by_job_id=job_4b136eab4083`, each with an identical clip:

```json
[
  {"track":"ACE-Step Synth","start":0,"duration":7680,"label":"Synth layer","job":"job_4b136eab4083"},
  {"track":"ACE-Step Synth","start":0,"duration":7680,"label":"Synth layer","job":"job_4b136eab4083"}
]
```

This is a real product defect in recoverable job integration, not a harness artifact. Evidence: `recovery_atom_results.json`.

## Primary browser findings

### Setup/source semantics

- Imported source clip exact: `start=1020`, `duration=1920`, label `vocal2bgm_tracksel_input`.
- The UI hint correctly said visible clip segment aligned to clip start.
- Instrument-layer select rendered 10 non-vocal options:
  ```json
  ["woodwinds","brass","fx","synth","strings","percussion","keyboard","guitar","bass","drums"]
  ```
- Vocal2BGM chip picker still rendered all 12 classes.

### Vocal2BGM mixed-lane regression/setup

A visible Vocal2BGM click first completed `job_470aac019f67` with default classes `drums,bass,keyboard,guitar` and created the existing mixed lane `ACE-Step BGM` at `start=1020,duration=1920`. This established that the later instrument layer did not reuse the first mixed lane.

### Strings generation/job/FIFO

Selected `strings` visibly and clicked `Generate instrument layer`. A second API percussion job was queued immediately as a serialization probe.

Observed FIFO:

```text
t=0.01s: strings running 92%; percussion queued 0%
t=0.48s: strings completed; percussion running 92%
t=0.88s: both completed
```

Strings job `job_61606d0843f0` exact metadata:

```json
{
  "mode":"instrument_layer",
  "status":"completed",
  "music_track":"strings",
  "clip_id":"clip_4c4759a00d5c",
  "source_start_s":0.0,
  "source_end_s":2.0,
  "arrangement_start_ticks":1020,
  "fixture":true
}
```

Job-list cards displayed exact layer metadata:

```text
layer: strings
layer: percussion
```

### Separate lane and exact clip/audio

After generation, lanes were exact:

```json
[
  {"name":"ACE-Step BGM","type":"accompaniment","job":"job_470aac019f67"},
  {"name":"ACE-Step Strings","type":"accompaniment","job":"job_61606d0843f0"},
  {"name":"ACE-Step Percussion","type":"accompaniment","job":"job_f902272afc7a"}
]
```

Strings clip exact:

```json
{"track":"ACE-Step Strings","start":1020,"duration":1920,"label":"Strings layer","job":"job_61606d0843f0"}
```

It was a distinct lane from `ACE-Step BGM`. At 120 BPM, `1920` ticks is exactly `2.0s`, matching the source segment.

Measured strings output:

```json
{"duration_seconds":2.0,"sample_rate":24000,"rms":0.0468322722,"peak":0.0800170898}
```

### Playback

The strings lane was visibly soloed. After project state settled, real mouse playback reached `2.1.1 / 00:02.04` with loudness `M -34.3`, `S -34.5`, `max -26.3`; since only `ACE-Step Strings` was soloed, this is strong visible evidence the layer was included in playback. Stop reset exactly to `1.1.1 / 00:00.00`.

Transient caveat: two immediate play attempts during/shortly after the solo autosave hit the app's truthful watchdog:

```text
Audio output clock stalled; playback was stopped instead of pretending transport time was advancing.
```

A prior single-clip Vocal2BGM project played normally in the same browser/audio environment. After switching back and letting autosave settle, the layered project played successfully. I classify this as a transient autosave/playback-rebuild timing artifact rather than proven instrument-layer logic, but it is still product-visible friction worth noting.

### Undo/reload

- Undo/redo buttons disabled for server-created jobs.
- Ctrl+Z/Ctrl+Y left exact clip tuples unchanged.
- Browser reload exact:
  ```json
  {"tracks":true,"clips":true,"job_metadata":true}
  ```
- `ACE-Step Strings` solo state also persisted after reload.

### Validation/layout/console/backend

Invalid API probes:

```json
kazoo={"status":422,"detail":"unsupported ACE-Step instrument layer track: kazoo; supported: woodwinds, brass, fx, synth, strings, percussion, keyboard, guitar, bass, drums"}
backing_vocals={"status":422,"detail":"vocal layer generation requires lyrics and is not exposed by the instrument-layer workflow"}
```

Layout exact:

```json
{"innerWidth":1280,"documentScrollWidth":1280,"bodyScrollWidth":1280,"rightPanelClientWidth":311,"rightPanelScrollWidth":311,"chipOutsidePanelCount":0}
```

Vocal2BGM chips, layer select/button, text2music input/button, repaint fields/button all rendered without overlap. Browser console errors/warnings: none. Failed browser responses: none. Backend tracebacks: none; only intentional validation 422s.

## CLI/MCP

Not retested. The handoff already had direct CLI strings and direct MCP percussion smoke evidence, and no browser regression required additional atom coverage.

## Artifacts

- `instrument_layer_stage1_results.json`
- `instrument_layer_stage2_results.json`
- `instrument_layer_results_combined.json`
- `recovery_atom_results.json`
- `00_setup_source_clip_layer_controls.png`
- `01_mixed_bgm_lane_before_layer.png`
- `02_strings_selected.png`
- `03_jobs_completed_layer_display.png`
- `04_new_strings_lane_arrangement.png`
- `05_strings_solo_ready_for_playback.png`
- `06_reload_exact_persistence.png`
- `07_music_controls_layout.png`
- `08_repaint_text2music_controls.png`
- `09_soloed_strings_playback_loudness.png`
- `10_stop_after_successful_playback.png`
- `11_transient_clock_stall_first.png`
- `12_transient_clock_stall_second.png`
- `13_recovery_duplicate_synth_lanes.png`
