# General MIDI arrangement clipboard/import QC

All functional operations passed: cross-type copy/paste from MIDI to AI-instrument, duplicate, delete+undo, disable/enable, real `.mid` import, reload persistence, wide/narrow layout, and console/network health.

## Actionable defect
The MIDI clip context menu uses a fixed narrow two-column layout. Long actions are clipped/unreadable: `Copy MIDI clip` renders as `Copy M...` and `Duplicate MIDI clip` as `Duplicat...` at the right edge. See `06_clip_menu_crop.png`.

## Key evidence
- Cross-type paste created fresh AI clip `midiclip_3e920c661151` at tick 1920 with both notes.
- Duplicate created clips at ticks 0/960.
- Delete removed the duplicate and Ctrl+Z restored it.
- Disable/enable round-trip persisted.
- Real MIDI import created a clip at tick 2880 with pitches 60/64.
- Reload persistence counts: MIDI track 3 clips, AI track 1 clip.
- No console errors or failed network responses.
