# Little Compressor QA

## Verdict

**PASS** for the browser-tested vertical slice. No confirmed product defect.

Important harness note: the first run used a stale backend process and direct range-value assignment, causing false failures. After restarting current backend and using React-compatible input events plus real keyboard smoke coverage, all required checks passed. Slider precision edits were instrumented; buttons/reorder/reload/playback/monitoring were real browser interactions.

## Exact results

- Track compressor persisted exactly: threshold `-24dB`, ratio `4.5`, attack `25ms`, release `250ms`, makeup `+6dB`, fixed knee `12dB`.
- Real keyboard smoke test passed: focused threshold arrow changed `-18` to `-18.5`.
- Focused undo/redo passed after allowing the app's 900ms edit-coalescing window: undo restored threshold `-18` while preserving the compressor; redo restored `-24`.
- Reload persistence passed; reorder passed as exact order `EQ3 -> Little Comp`.
- Playback WebAudio chain included exactly one compressor: threshold `-24`, ratio `4.5`, attack `0.025s`, release `0.25s`, knee `12`; makeup gain `1.995262` (+6dB). Connect evidence showed EQ high shelf -> DynamicsCompressor -> makeup gain -> track volume -> panner.
- Bypass, deactivate, and delete each produced zero compressor nodes on subsequent playback; JSON delete persisted.
- Input monitoring: exactly one live compressor with the same exact settings; stream remained live.
- Master independence: project master JSON exact `-30dB/2:1/10ms/200ms/+3dB`; playback graph contained both master compressor (`-30/2`) and track compressor (`-24/4.5`).
- Layout: normal widths `111.5–137.6px`; narrow widths `72–77.6px`; no overflow.
- Console errors `0`; failed network responses `0`.
- Backend export quantitative comparison was not completed in this pass (optional practical item). Gain-reduction/input meter absence was not flagged because explicitly unimplemented.

## Evidence

- `results.json`
- `undo_focused.json`
- `01_empty_fx.png`
- `02_track_comp_edited.png`
- `03_playback_comp_chain.png`
- `04_input_monitor_comp.png`
- `05_master_comp.png`
- `06_layout_normal.png`
- `06_layout_narrow.png`
- `undo_focused.png`
- Recording: `/home/ubuntu/screencasts/little-compressor-qa/little-compressor-qa-edited.mp4`
