# Clip Consolidation QA

## Verdict

Core clip consolidation works end-to-end, but one real shortcut-conflict defect was found: **Ctrl+J consolidated clips and also fired the piano-roll `notes/merge` request**. In this run the merge request targeted the selected audio track and failed with 404, so the two vocal notes remained unchanged; however this proves the piano-roll handler still receives the same shortcut and could cause incorrect side effects depending on selection/track state.

## Quantitative results

### Context-menu consolidation

- Before: clips at `(0,960)` and `(1440,960)` ticks.
- After: exactly one clip at `0` ticks, duration `2400` ticks.
- Label: `ccq_tone_a + ccq_tone_b`; source ids removed and recorded in processing history.
- Output: `2.5s`, `48000Hz`, stereo, finite, max `0.45001220703125`.
- First-region RMS / peak: `0.1594769348973834` / `440.0Hz`.
- Gap RMS: `0.0`.
- Second-region RMS / peak: `0.31819915938193116` / `880.0305566165493Hz`.
- White selected-border pixel evidence increased `8 -> 330 -> 346`.

### Undo / redo / Ctrl+J / reload

- Undo restored `(0,960)+(1440,960)`: `True`.
- Redo restored `(0,2400)`: `True`.
- Ctrl+J produced `(0,2400)`: `True`.
- Reload persisted `(0,2400)`: `True`.
- Vocal notes before/after: `[2, 2]`.
- **Defect:** merge request delta `1`; observed 404 URL in `results.json` and console resource error.

### Playback

- Readout after playback: `2.2.3 / 00:02.87`.
- Loudness: `M -17.5 / S -12.8 / max -12.3`.
- Scheduled consolidated buffer: duration `2.4999773242630385s`, RMS first/gap/second `0.15947277836592677` / `0` / `0.31820154910240844`.

### Negative truthfulness

- Cross-track selected rows visible: `[163, 163]`.
- Explicit UI error: `Consolidation currently requires clips from one audio/accompaniment track at a time`.
- Clip count remained `2`.
- Disabled direct API status/detail: `422` / `enable disabled clips before consolidating them`.

## Main artifacts

- `context_consolidated_selected.png`
- `undo_restored_two_sources.png`
- `redo_restored_consolidated.png`
- `shortcut_consolidated.png`
- `reload_consolidated_persisted.png`
- `playback_consolidated_after_gap.png`
- `negative_cross_track_error.png`
- `results.json`
