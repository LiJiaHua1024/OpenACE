# Task300 Durable Vocal Clip QC

FAIL — one critical active-clip filtering defect remains.

Passing:
- Empty vocal lane double-click created durable one-bar clips with labels and visible arrangement rendering.
- Notes created after explicitly opening clip1/clip2 received distinct correct backend clip_id values and survived reload.
- Legacy track-global notes migrated into grouped durable clips without loss: 3 notes became clips covering 0-360 and 2400-2520 with correct memberships.
- Ordinary active-note drag, resize, delete undo, layout, and console checks passed.

Critical defect:
- Double-clicking the second arrangement clip moves the white arrangement selection stroke to it, but the PianoRoll still displays the first clip's note. Screenshots 05/06 are visually identical, and debug_switch_e05.png shows second clip selected while first-clip note remains in editor.
- Because filtering fails, Ctrl+A/Delete is not scoped to the active clip in real editing: both notes were deleted even though only one belongs to the active clip. This violates the hidden-note editing requirement.

Evidence: results.json, debug_switch_e05.png, 03-11 screenshots, recording task300-vocal-clip-clean-edited.mp4.
