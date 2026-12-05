# Range Input Undo/Redo Fix Retest

Focused retest passed.

- Master fader drag: input/backend `[0.53, 0.53]`. With focus still on the fader, Ctrl+Z restored input/backend `[1.0, 1]`; Ctrl+Y restored `[0.53, 0.53]`.
- Track fader drag: input/backend `[0.53, 0.53]`. With focus still on the fader, Ctrl+Z restored input/backend `[1.0, 1.0]`; Ctrl+Y restored `[0.53, 0.53]`.
- Text-input protection: title Ctrl+Z did not globally undo master/track state; master remained `0.53`, track volume remained `0.53`.
- Console error delta `0`; failed network delta `0`.

Screenshots: `fix_master_focused_undo_redo.png`, `fix_track_focused_undo_redo.png`.
