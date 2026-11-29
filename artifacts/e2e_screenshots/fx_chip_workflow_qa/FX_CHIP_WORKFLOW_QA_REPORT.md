# FX Insert-Chip Workflow QA

Visible cache-busted production Chrome, production backend, hot two-track fixture project, fake microphone. No product code modified.

## Result

**PASS — all focused acceptance checks passed. Console/network clean.**

Harness notes: an early drag attempt began over a header button and targeted off-viewport chain space, so no drag occurred; after starting on the draggable chip name with compact collapsed chips, native HTML5 drag events fired and the test passed. An early overly strict overflow probe counted intentionally truncated flex children/input intrinsic widths; the corrected acceptance measurement checks drawer/chain/chip/head container scroll widths and actual button bounds.

## Exact results

### Layout and collapse

- Normal: drawer `241/241`, chain `221/221`, chip `219/219`, head `205/205` client/scroll px.
- Narrow: drawer `191/191`, chain `171/171`, chip `169/169`, head `155/155` client/scroll px.
- Every header control (`●`, chevron, Byp, ↑, ↓, ×) remained inside chip bounds at normal width.
- Collapse first EQ chip: inputs `3 → 0`, canvases `1 → 0`; expand restored `3` inputs.
- Normal/narrow add buttons were visible; widths normal `107px`, narrow `82px`.

### Selection semantics

- Single: `['EQ 3']`
- Ctrl non-contiguous: `['EQ 3','Little Comp','Limiter']`
- Shift backward from Limiter anchor to EQ: all four in chain order
- Shift forward Comp→Limiter: `['Little Comp','Little Reverb','Limiter']`

### Reorder

- Arrow first down: `comp, eq, reverb, limiter`
- Arrow last up: `comp, eq, limiter, reverb`
- Real HTML5 drag of first compact chip to end:
  - white insertion line count `1`, color `rgb(244, 248, 255)`
  - exact final order `little_compressor, little_reverb, little_limiter, eq3`

### Context menu / clipboard

- Exact menu items: `Copy`, `Paste`, `Delete`, `Select All`, `Bypass`, `Deactivate`; Escape closed menu.
- Copied two selected chips in chain order (`little_reverb`, `eq3`).
- Mutated source EQ mid gain after copy to exactly `0.5`.
- Same-track paste inserted after the last selected chip with fresh ids:
  - final chain `comp, reverb, limiter, eq, reverb, eq`
  - clone ids `fx_8dc33388-c21`, `fx_e8d7b594-8aa`
  - pasted EQ mid gain retained copied pre-mutation value `0.0`, not `0.5`
- Cross-track paste order: `vocal_eq, little_reverb, eq3`
- Master paste order: `vocal_eq, little_reverb, eq3`
- Fresh ids across track/master; deep-copy independence verified by changing track clone EQ gain to `9.9` while master clone stayed `0.0`.

### Bulk state operations, delete, undo/redo, reload

- Select All selected exactly `3` master chips.
- Bulk bypass states `[true,true,true]`; clear bypass `[false,false,false]`.
- Bulk deactivate `[false,false,false]`; activate `[true,true,true]`.
- Bulk delete: master effects `3 → 0`.
- Ctrl+Z restored `3`; Ctrl+Y deleted to `0`; Ctrl+Z restored exact order `vocal_eq, little_reverb, eq3`.
- Reload preserved exact restored order.

### Playback/input-monitor structural regression

- While playing and fake-mic monitoring the unlimited track, bypassing the track limiter rebuilt playback/input-monitor chains: `14` new gain nodes and `0` new `openace-limiter` worklets.
- Unbypassing rebuilt again: exactly `1` new `openace-limiter` worklet and two exact compensation delays `0.00501133780926466s` (playback unlimited chain plus monitored unlimited chain).
- Monitor remained active.

### Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Recording: `/home/ubuntu/screencasts/fx-chip-workflow-qa/fx-chip-workflow-qa-edited.mp4`
- Results: `results.json`
- Key screenshots: `01_initial_four_effects.png`, `02_layout_narrow.png`, `04_shift_forward_selection.png`, `06_drag_white_line_compact.png`, `07_paste_same_track.png`, `08_master_paste.png`, `09_playback_monitor_regression.png`
