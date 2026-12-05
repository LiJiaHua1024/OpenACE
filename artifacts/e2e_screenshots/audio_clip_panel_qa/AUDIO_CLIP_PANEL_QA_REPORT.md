# Dedicated Audio Clip Editor Panel QA

Date: 2026-11-28
Surface: visible Chrome/Playwright, production frontend rebuilt, fixture backend restarted
Viewport: `1280x800` class viewport

## Product defect found

### Arrangement context-menu regression: Pitch/Speed are pushed below the initial visible scrollport

Reproduction:

1. Open a project with an audio clip.
2. Right-click the clip body.
3. Observe the initial context menu without scrolling.

Adding the new `Open audio editor` row increased the menu content beyond the visible scrollport:

```json
{"clientHeight":418,"scrollHeight":471,"scrollTop":0}
```

At initial open, `Open audio editor`, Normalize, Reverse, and Vocal-to-MIDI are visible, but:

- `Pitch ±st / Apply` is not geometrically visible
- `Speed % / Apply` is not geometrically visible

This regresses the previous fixed menu behavior where all audio-editor controls were visible initially. Evidence: `11_final_menu.png`, `menu_overflow_results.json`.

## Concise pass evidence

- Double-clicking the main audio clip opened the dedicated fixed panel.
- Context menu `Open audio editor` also opened it and closed the context menu.
- Close button worked; reopening worked.
- Switching between the main trimmed clip and second clip updated the panel target without stale metadata:
  - main: `panel_melody · 3.000s · offset 960 ticks`
  - second: `short120 · 12.000s · offset 0 ticks`
- Exact visible-segment waveform verification passed after trimming to source offset `960` ticks / 1 second and visible duration `2880` ticks / 3 seconds:
  - 120 bars rendered
  - mean bar height `6.41%`
  - max `10.00%`
  - this matches the intentionally quiet 1–4s source segment, not the loud whole-file portions
- Fade shading rendered at `8.33333%` on both ends for `240/2880` tick fades.
- Metadata shown: clip label, track name, duration, offset, BPM, honest formant/warp note.
- Gain control mutated same clip `-3 dB` and reset to `0`.
- Manual BPM `100` set successfully.
- Align project BPM used exact visible segment and correct direction:
  - factor `1.2`
  - duration `2880 -> 2400`
  - undo restored duration/path/history.
- Analyze BPM produced persistent `117.188`.
- Normalize and Reverse each created correct processing history/new file; undo restored original path.
- Pitch `+2st` created correct processing history with unchanged duration; undo restored.
- Speed `125%` shortened duration `2880 -> 2304`; undo restored `2880`.
- Pitch `0` showed actionable error: `Enter a nonzero pitch shift in semitones`.
- Vocal-to-MIDI from panel showed busy state, created one vocal track with six aligned notes, and honest green notice:
  `Created 6 notes; lyrics unavailable: ASR produced only low-confidence lyric hypotheses; refusing unreliable lyric assignment`
  Undo removed the generated track.
- Reload persistence: final clip remained original source path, duration `2880`, offset `960`, fades `240/240`, gain `0`, BPM `117.188`, empty processing history.
- Source file hash exactly matched the original generated media.
- Playback start/stop worked while panel was open.
- Panel geometry at normal viewport: `left=230`, `right=950`, `width=720`, bottom inside viewport; transport and most piano roll remained usable. It overlays the lower automation area but did not make transport/piano roll impossible to use.
- Browser console `[]`, failed network `[]`, layout width exact `1280/1280`, backend log scan clean.

## Artifacts

- Recording: `/home/ubuntu/screencasts/audio-clip-panel-qa/audio-clip-panel-qa-edited.mp4`
- Results:
  - `panel_open_results.json`
  - `panel_controls_results.json`
  - `panel_vocal_final_results.json`
  - `menu_overflow_results.json`
- Screenshots: `01_doubleclick_panel.png` through `11_final_menu.png`
