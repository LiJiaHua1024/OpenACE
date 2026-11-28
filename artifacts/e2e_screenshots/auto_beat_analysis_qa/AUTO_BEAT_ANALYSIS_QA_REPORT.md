# Placement-Time Beat Analysis QA

Real-browser QA after rebuilding the frontend and restarting the fixture backend. The rhythmic 8-second click fixture was imported through the visible UI file chooser without clicking Analyze.

## Result

No product defects found.

## Evidence

- Placement was fast: repeat UI import produced a project clip in `0.365s` including placement-time analysis.
- Immediately after placement/opening the editor:
  - `16` beat times
  - `4` downbeat times
  - `analyzed_bpm=null`
  - editor header displayed `no BPM`
  - `16` visible beat lines and `4` visible downbeat lines rendered in the waveform
- Beat/downbeat positions matched the familiar click-fixture analysis (`0.213s` first beat, etc.).
- With warp still off, suggestions were correctly absent (`0`). After enabling Warp manually—still without clicking Analyze—`16` beat suggestions appeared immediately.
- Manual Analyze BPM still worked for the short clip and surfaced `122.283 BPM` in the editor header.
- Feasible stem-hook inspection passed: UI drums extraction created aligned `Drums stem` clip with immediate `15` beats, `3` downbeats, `analyzed_bpm=null`, start `0`, duration `7680` ticks.
- Reload/layout quick check passed; no overflow.
- Console and failed-network lists empty; backend scan had no errors/tracebacks.

## Harness note

The first automation pass stopped when it searched for a button labeled `Warp on`; the UI label means current state, so the correct enable control was labeled `Warp off`. This was a harness mistake, not a product defect.

## Artifacts

- `auto_beat_results.json`
- `01_immediate_editor_no_analyze.png` through `05_stem_extracted_layout.png`
