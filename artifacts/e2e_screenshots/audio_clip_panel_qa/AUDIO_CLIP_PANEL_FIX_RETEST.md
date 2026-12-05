# Audio Clip Panel Menu Fix Retest

Date: 2026-11-28

## Result

No remaining product defect found in this delta retest.

## Evidence

- Initial arrangement context menu geometry exact: `clientHeight=211`, `scrollHeight=211`, `scrollTop=0`; no overflow.
- Every remaining menu action was geometrically visible initially:
  - Split at cursor
  - Copy
  - Paste at cursor
  - Ripple delete time range
  - Duplicate
  - Delete
  - Ripple delete
  - Ripple delete across tracks
  - Open audio editor
- Detailed audio processing controls no longer duplicate inside the arrangement menu.
- `Open audio editor` remained visible/actionable and opened the dedicated panel.
- Panel still showed full controls: Gain, Analyze BPM, Normalize, Reverse, Align project BPM, Vocal to MIDI, manual BPM Set/Clear, Pitch, Speed.
- Panel header remained correct: `panel_melody`, `3.000s`, `offset 960 ticks`, `117.188 BPM`.
- Reverse from the panel mutated the correct clip using exact visible segment (`source_offset_seconds=1.0`, `visible_seconds=3.0`); undo restored the original path.
- Close button worked.
- Browser console `[]`, failed network responses `[]`, layout exact `1280/1280`.

## Artifacts

- Recording: `/home/ubuntu/screencasts/audio-clip-panel-fix-retest/audio-clip-panel-fix-retest-edited.mp4`
- Results: `panel_fix_retest_results.json`
- Screenshots: `fix_01_simplified_menu.png`, `fix_02_panel_from_menu.png`, `fix_03_reverse_applied.png`
