# Task359 arrangement clipboard shortcuts independent QC

Visible production-browser QC with audio/MIDI/vocal fixture project. No implementation files edited.

## Verdict

No defects found in the tested scope.

## Key evidence

- Menu exposes `Copy Ctrl/⌘+C` and `Paste copied part at playhead/cursor Ctrl/⌘+V`; wording accurately distinguishes context-menu cursor use from keyboard playhead use.
- Internal clipboard audio + valid external system MIDI: Ctrl+V pasted external MIDI at exact playhead tick 1920 on compatible MIDI lane; audio lane unchanged.
- Ctrl+Z removed that pasted MIDI clip exactly and restored counts, indicating atomic paste/undo for the tested single-type case.
- Unrelated external text did not masquerade as arrangement data; internal audio clipboard fallback pasted one audio clip.
- Malformed marked system payload produced exact loud no-op `system clipboard contains malformed OpenACE arrangement data; paste was not changed` with zero count mutation.
- Cross-type marquee Ctrl+C captured audio, MIDI, and vocal range items with exact 720-tick partial media durations, demonstrating range priority.
- MIDI/vocal selection exclusivity worked: whole vocal copy produced vocalWhole-only payload; reselecting MIDI produced MIDI-only whole 1920-tick payload.
- Input focus guard worked: Ctrl+C copied input text `typed-input-copy`, not arrangement payload.
- Editor/piano-roll hover guard worked: outside arrangement Ctrl+C left `piano-guard` unchanged and Ctrl+V caused no arrangement mutation.
- Empty internal/system clipboard produced exact `copy an arrangement clip or selected part first` no-op.
- Layout overflow 0 at 1004px; no console or page errors in final clean run.

## Limits

- Explicit multi-select audio Ctrl+C priority was not separately exercised; whole audio, cross-type range, MIDI, and vocal priorities were.
- Duplicate-save request counts were not instrumented; final project state had no duplicate clips/lanes and undo restored exact counts.

Artifacts: `independent_results.json`, screenshots, recording.
