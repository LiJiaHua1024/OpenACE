# Vocal2BGM Accompaniment Instrument Selection QA

Visible-Chrome QA of the uncommitted working tree after production rebuild/restart/cache-bust (`index-BcnSb0Eu.js`, unique query `vocal2bgmtracksqa=...`). Backend used `OPENACE_CI_SYNTH_FIXTURE=1` and `OPENACE_CI_FIXTURE_DELAY_SECONDS=1`. Main project `project_75789ee896a9`; input was an uploaded local 2.0s/24000Hz vocal-like WAV. No implementation files modified.

## Result

No product defect found.

One harness artifact occurred: the first synthetic Playwright click on the transport play button did not unlock/start WebAudio playback. A real OS-level mouse click started playback normally and produced loudness/transport evidence. This is attributed to browser autoplay/trusted-gesture behavior, not the product implementation.

## Exact browser findings

### Picker rendering/defaults/toggles

All 12 upstream classes rendered in exact DOM order:

```json
["woodwinds","brass","fx","synth","strings","percussion","keyboard","guitar","bass","drums","backing_vocals","vocals"]
```

Default active set was exactly `{drums,bass,keyboard,guitar}` (DOM observation order: `keyboard,guitar,bass,drums`).

Visible toggles:

```json
after strings on + drums off=["strings","keyboard","guitar","bass"]
```

### Empty selection

After toggling all selected chips off:

```json
active=[]
button_disabled=true
button_title="Choose at least one accompaniment instrument"
```

### Selected job creation/persistence/display

Reselected visible set/order: `bass,keyboard,guitar,strings`; Vocal2BGM was enabled and clicked.

Completed job `job_5a06c91af9de`:

```json
{
  "mode":"vocal2bgm",
  "status":"completed",
  "progress":1.0,
  "engine":"explicit CI music fixture",
  "fixture":true,
  "arrangement_start_ticks":0,
  "music_track_classes":["bass","keyboard","guitar","strings"]
}
```

Visible job card exactly included:

```text
tracks: bass, keyboard, guitar, strings
```

Progress samples were sparse but truthful for this short fixture job: running `92% writing acoustic diagnostic`, then completed `100%` after `0.7s` total.

### Clip/audio integration

Inserted clip without reload:

```json
{"track":"ACE-Step BGM","type":"accompaniment","start_ticks":0,"duration_ticks":1920,"label":"Vocal2BGM","created_by_job_id":"job_5a06c91af9de"}
```

At 120 BPM, `1920` ticks is exactly `2.0s`, matching the uploaded input duration.

Measured output WAV:

```json
{"duration_seconds":2.0,"sample_rate":24000,"rms":0.0531210642,"peak":0.1331787109}
```

### Playback/stop/reload/undo

Real mouse playback:

```text
transport after 1.2s: 1.4.1 / 00:01.53
visible loudness: M -29.7, S -28.7, max -26.3
after Stop: 1.1.1 / 00:00.00
```

Because the project had no other audio, non-silent loudness is strong visible evidence that the Vocal2BGM clip was in the playback graph.

Undo/redo buttons were disabled for the server-created insertion. Ctrl+Z/Ctrl+Y left exact clip tuples unchanged. Reload restored the exact clip/path/start/duration/label and the job JSON still carried `music_track_classes=["bass","keyboard","guitar","strings"]`.

### Validation and layout

Invalid API request `music_track_classes=["drums","kazoo"]`:

```json
{
  "status":422,
  "detail":"unsupported ACE-Step accompaniment track(s): kazoo; supported: woodwinds, brass, fx, synth, strings, percussion, keyboard, guitar, bass, drums, backing_vocals, vocals"
}
```

Empty API selection `[]`:

```json
{"status":422,"detail":"choose at least one ACE-Step accompaniment track"}
```

Layout metrics at desktop width:

```json
{"innerWidth":1280,"documentScrollWidth":1280,"bodyScrollWidth":1280,"rightPanelClientWidth":311,"rightPanelScrollWidth":311,"pickerWidth":287,"chipOverflowCount":0}
```

No console errors/warnings. No failed browser network responses. Backend log had no tracebacks; the only 422s were intentional validation probes.

## CLI/MCP atoms

CLI command:

```bash
openace-tool vocal2bgm project_f57d15a55da8 /tmp/vocal2bgm_tracksel_input.wav --caption 'cli strings drums atom' --tracks strings,drums
```

Result: exit `0`, job `job_6300fd773682` completed, exact `music_track_classes=["strings","drums"]`; clip `(start=0,duration=1920,label=Vocal2BGM)`; output exactly `2.0s/24000Hz`.

Direct MCP-function atom (not a full MCP-protocol client session):

```json
job_6599e194fd7d={"status":"completed","music_track_classes":["synth","percussion"]}
```

Its inserted clip was `(start=0,duration=1920,label=Vocal2BGM)` and output exactly `2.0s/24000Hz`.

## Artifacts

- `vocal2bgm_tracks_results.json` — exact browser/API measurements
- `cli_vocal2bgm_tracks_result.json` — CLI completed job JSON
- `mcp_direct_vocal2bgm_tracks_result.json` — direct MCP-function completed job JSON
- `00_setup_picker.png`
- `01_default_12_picker.png`
- `02_strings_on_drums_off.png`
- `03_empty_selection_button_disabled.png`
- `04_selected_before_vocal2bgm.png`
- `05_job_completed_track_display.png`
- `06_playing_vocal2bgm_clip.png` — synthetic-click non-start harness artifact
- `07_reload_persistence.png`
- `08_final_layout.png`
- `09_manual_playback_loudness.png` — real mouse playback evidence
- `10_manual_stop_reset.png` — real stop/reset evidence
