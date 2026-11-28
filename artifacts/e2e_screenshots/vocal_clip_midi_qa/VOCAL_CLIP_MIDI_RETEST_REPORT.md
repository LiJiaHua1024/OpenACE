# Vocal Clip-to-MIDI Delta Retest

Date: 2026-11-28
Branch: `devin/1795696369-dynamic-expression`
Surface: visible Chrome through Playwright/CDP, production frontend rebuilt, fixture backend restarted
Viewport: `1280x800` CSS px

## Result

No remaining product defect found in this delta retest.

## Defect-fix verification

### 1. Context-menu visibility/positioning — fixed

Initial menu geometry:

```json
{
  "position": "fixed",
  "clientHeight": 410,
  "scrollHeight": 410,
  "scrollTop": 0
}
```

All required controls were geometrically inside the visible menu at initial open, without manual scrolling:

- `Audio editor`: visible
- `Normalize -3dB`: visible
- `Reverse`: visible
- `Vocal to MIDI`: visible
- `Speed %`: visible

The menu is fixed in browser viewport coordinates and visibly extends beyond the small arrangement viewport into the editor area, as intended. Arrangement-scroll-specific positioning was not separately tested because this compact project has only three lanes and no meaningful arrangement overflow.

Evidence: `retest_01_initial_menu_all_visible.png`, `retest_10_process_menu_initial.png`.

### 2. Low-confidence ASR hallucination rejection — fixed

The same pure sine-wave non-speech melody produced four aligned notes with all lyrics exactly blank:

```json
["", "", "", ""]
```

No `"You"` lyric was assigned. The green notice was exact:

```text
Created 4 notes; lyrics unavailable: ASR produced only low-confidence lyric hypotheses; refusing unreliable lyric assignment
```

Notice color: `rgb(139, 229, 199)`.

Metadata honestly persisted:

```json
{
  "lyric_language": null,
  "lyric_word_count": 0,
  "assigned_word_count": 0,
  "lyric_error": "ASR produced only low-confidence lyric hypotheses; refusing unreliable lyric assignment"
}
```

Evidence: `retest_03_after_conversion_notice.png`, `retest_conversion_results.json`.

## Regression evidence

- Exactly one generated vocal track.
- Notes exact:
  - count `4`
  - starts `[480, 989, 1517, 2045]`
  - pitches `[60, 64, 67, 69]`
  - minimum start exactly source clip start `480`, not zero.
- Conversion undo/redo through visible toolbar:
  - undo removed generated track: count `1 -> 0`
  - redo restored it: count `0 -> 1`
- Piano-roll editability:
  - note selection exact `1 selected`
  - drag changed first note MIDI `60 -> 61`
  - undo restored MIDI `60`
- Reload persistence:
  - generated track count `1`
  - note count `4`
  - starts remained `[480, 989, 1517, 2045]`
  - lyrics remained blank.
- Source audio unchanged:
  - clip path remained original upload path
  - source/upload SHA-256 exact match `49f5010d7201c9cb5b145d9cd4dfe9800f4d0e6b996dfeb5fa089129771dcb56`
- Normalize/Reverse access:
  - both visible initially with `scrollTop=0`
  - Reverse created a new processed file with correct history
  - undo restored original path and empty processing history
- Runtime:
  - browser console errors/warnings `[]`
  - failed network responses `[]`
  - layout exact `1280/1280` width
  - backend log scan clean

## Artifacts

- Recording: `/home/ubuntu/screencasts/vocal-clip-midi-retest/vocal-clip-midi-retest-edited.mp4`
- Results:
  - `retest_conversion_results.json`
  - `retest_edit_undo_results.json`
  - `retest_process_final_results.json`
- Screenshots: `retest_01` through `retest_12` in this directory.
