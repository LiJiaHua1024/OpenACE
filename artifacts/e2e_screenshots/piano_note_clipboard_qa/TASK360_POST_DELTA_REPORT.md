# Task360 post-QC delta — external-only visible paste controls

## Verdict

No defect found in this delta.

## Independent evidence

- Browser-local piano-note clipboard was cleared before load; internal clipboard count was zero.
- Valid external-only two-note system payload:
  - toolbar Paste was enabled and pasted both notes;
  - exact starts `0` and `240`, relative gap `240`, lyrics `世/界`;
  - IDs were regenerated, all notes belonged to the expected target vocal clip, and UI selection was `2 selected`.
- After undo, context-menu `Paste at playhead` was visibly enabled with no internal/stored clipboard and pasted the same exact external-only payload.
- Empty system clipboard:
  - Paste remained clickable;
  - exact visible error `copy notes first`;
  - note count unchanged `2→2`.
- Normal internal clipboard regression:
  - copied the two pasted notes, replaced system clipboard with unrelated text, sought arrangement playhead to tick `1920`, and used visible Paste;
  - count `2→4` with exact starts `0,240,1920,2160`, duplicated lyrics `世/界`, and correct target clip ownership.
- Final layout overflow X `0`; console errors `[]`; page errors `[]`.
- Screenshots were visually inspected. The context-menu screenshot shows `Paste at playhead` enabled while selection-dependent Copy/Duplicate remain disabled; final layout shows no clipping or unexpected overlap.

Harness note: an intermediate probe used a fragile piano-grid click to seek and produced a false negative when the playhead did not move. The final verification used the arrangement ruler for deterministic seek and passed cleanly; no product defect was reproduced.

## Artifacts

- `t360_post_delta_results.json`
- `05_post_delta_external_only_context.png`
- `06_post_delta_final_layout.png`
- `task360_post_delta_paste_controls.mp4`
