# Adversarial End-to-End Workflow QA — task 203 first pass

Revision under test: clean pushed `7a7f527` on `devin/1795696369-dynamic-expression`, production frontend build and backend.

**Model caveat:** the backend was deliberately run with `OPENACE_CI_SYNTH_FIXTURE=1` and `OPENACE_CI_FIXTURE_DELAY_SECONDS=1` because real GPU models are unavailable here. Every vocal, accompaniment, repaint, cover, and SVC result below is therefore **fixture-backed pipeline evidence only**. This report makes no claim about real model quality.

## Prioritized defects / risks

### 1. User-visible playback stall after the full workflow — needs product/environment investigation

After the continuous browser workflow, the first playback attempt visibly failed:

- position before: `1.1 / 00:00.00`
- position after 1.2s: `1.1 / 00:00.01`
- visible error: `Audio output clock stalled; playback was stopped instead of pretending transport time was advancing. Press Play again to rebuild the audio engine.`

Focused retry evidence on the same project:

| attempt | result |
|---|---|
| first retry sequence attempt 1 | stalled again at `00:00.01`, same visible error |
| attempt 2 | played to `1.3 / 00:01.82` with no error |
| attempt 3 | played to `1.3 / 00:01.78` with no error |

This is recoverable by pressing Play again, but it is a real user-visible workflow interruption in the exact adversarial chain. It may be environment-sensitive audio-output behavior rather than deterministic product logic; it still needs reproduction/triage because the user cannot know whether the first playback failure is expected.

The empty render-request list in the original playback assertion was **not** treated as a defect because decoded playback media can be served from the frontend cache after preloading.

### 2. Transport layout overflows the initial 1272px viewport

At exact `1272×837`, these transport controls extended beyond the viewport:

- time-signature selector right edge: `1280.828px`
- Import MIDI right edge: `1328.828px`
- Import USTX right edge: `1376.828px`
- Import audio right edge: `1424.828px`

The transport has `overflow-x:auto`, so this is not proven to make the controls impossible to reach, but they are off the initial visible viewport and the visual layout is broken/cramped for a desktop width that otherwise fits the workspace. Severity is layout/UX rather than a hard workflow blocker.

## Corrected piano-roll harness note

The first run reported only two drawn notes because the harness targeted one gesture in the velocity/offscreen area and another note center outside the narrowed canvas. A corrected supplement kept coordinates inside the visible note grid and passed. I do **not** count the initial two-note result as a product defect.

Corrected supplement evidence:

- 3 notes created
- lyrics: `你 / 好 / 唱`
- phoneme symbols: `n i / x au / ʈʂʰ aŋ`
- resize: duration `600 → 720` ticks
- drag: start/pitch `960/67 → 720/68`

## Pass/fail matrix

| workflow area | result | evidence |
|---|---|---|
| New project creation | PASS | project created and renamed through UI |
| Piano-roll note creation | PASS after corrected supplement | 3 notes, exact lyrics/phonemes above |
| Note drag/resize | PASS | drag `960/67 → 720/68`; resize `600 → 720` |
| Lyric edit + visible phoneme feedback | PASS | visible Breath/Phoneme lane and exact backend phonemes |
| Transpose controls / 翻调 behavior | PASS | `+1` then `-1` exactly transposed and restored pitches |
| Pitch/Air/Tension curves | PASS | point counts `13/13/13` |
| Zoom | PASS | zoom slider `112 → 136` |
| Reference/source upload | PASS | real browser file chooser upload accepted |
| Vocal render | PASS, fixture-backed | job completed; no real model-quality claim |
| ACE-Step accompaniment | PASS, fixture-backed | accompaniment clip created |
| Alt-drag local repaint selection | PASS | visible yellow region, numeric selection populated |
| Repaint trigger/replacement | PASS, fixture-backed | exactly one accompaniment clip labeled `Repaint` |
| SVC manual transpose mode | PASS, fixture-backed | exact `pitch_shift=-3`, `auto_shift=false`, UI `key: -3 semitones` |
| First playback after chain | FAIL / risk | audio output clock stalled; retry worked |
| Export all exposed formats | PASS | all 11 formats nonzero and structurally validated |
| MCP browser SSE subset | PASS | external MCP note appeared live in open project |
| MCP meaningful workflow | PASS, fixture-backed | project/notes/lanes/render/BGM/repaint/SVC/exports completed |
| Console/network/backend health | PASS | 0 console errors, 0 failed network responses, 0 backend exception lines |

## Export validation

Browser-downloaded exports were inspected structurally:

- WAV/MP3/FLAC/OGG: stereo `48000Hz`, exactly `3.000s`
- WAV subtype `PCM_24`; FLAC subtype `PCM_24`; OGG Vorbis; MP3 MPEG Layer III
- MP4: ffprobe duration exactly `3.0s`
- stems zip: valid zip, `4` entries including manifest and three stem WAVs
- MIDI begins with `MThd`
- LRC/USTX/SVP/VPR nonempty with expected container/text headers

All 11 UI export downloads were nonzero. MCP export of the same 11 formats also succeeded.

## MCP-driven workflow evidence

The MCP pass performed project creation, voice import/assignment, batch note creation, expression lanes, fixture vocal render, fixture Vocal2BGM, fixture repaint, fixture SVC, and exports.

Key exact results:

- SSE live note update: `true`
- added notes: `3`
- phonemes: `n i / x au / ʈʂʰ aŋ`
- automation counts: pitch `3`, air `2`, tension `2`
- vocal/BGM/repaint/SVC statuses: all `completed` (fixture-backed)
- final track count: `4`
- clip total: `2`
- all 11 MCP exports succeeded

## Artifact index

Primary recording: `/home/ubuntu/screencasts/adversarial-workflow-qa/adversarial-workflow-qa-edited.mp4`

Key evidence in this directory:

- `01_new_project_transport_fit.png` — transport overflow
- `supplement_valid_piano_lyrics_phonemes.png` — corrected piano/lyric/phoneme proof
- `probe_existing_note_drag.png` — drag proof
- `05_automation_curves.png` — automation lanes
- `08_vocal_render.png` — fixture-backed vocal/BGM render state
- `11_repaint_replacement_arrangement.png` — repaint replacement
- `12_playback.png` — visible playback stall error
- `probe_playback_stall.png` — playback retry evidence
- `14_exports_downloaded.png` — export panel
- `21_mcp_final_project.png` — MCP final project
- `final_qa_results.json`
- `mcp_workflow_results.json`
- `export_validation.json`
- `supplement_valid_piano_results.json`
- `probe_existing_note_drag.json`
- `browser_workflow.log`
- `mcp_workflow.log`
- `backend_fixture.log`
