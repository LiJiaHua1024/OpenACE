# Track Workflow QA Report — task 223

Tested the current uncommitted revision in visible production Chrome against the local production backend (`127.0.0.1:8787`) with Chrome fake microphone capture and the app's virtual MIDI keys. No product code was modified. The final clean end-to-end run used project `project_426ca650679e`; machine-readable results are in `results.json`.

## Result summary

**Two real product defects were confirmed. The remaining requested coverage passed, with clean console and network health.**

## Confirmed defects

### 1. Ctrl+T track insertion is not undoable

- Ctrl+T inserted the new empty audio track correctly, but Ctrl+Z did not remove it.
- Exact final probe state: `undo_removed=false`, `redo_restored=false`.
- The inserted track still persisted after reload, so persistence itself passed, but undo/redo failed.
- An independent focused probe also found the Undo button remained disabled immediately after insertion; exact probe output is saved in `ctrlt_undo_probe.txt`.

### 2. Empty-track Audio/MIDI choice dialog opens clipped above the viewport

Normal width:

- Dialog bounding box: `x=562.5`, `y=-66`, `width=265`, `height=118.6875`.
- Only the bottom ~52.7px is inside a 900px-high viewport.

Narrow width:

- Dialog bounding box: `x=374.5`, `y=-66`, `width=265`, `height=118.6875`.
- Only the bottom ~52.7px is inside a 768px-high viewport.

The title/body copy is clipped offscreen; only the Audio/MIDI buttons remain visible at the top edge. The buttons are still clickable, but the dialog layout does not satisfy the requested normal/narrow dialog behavior.

![Normal clipped choice dialog](zoom_record_choice_normal.png)
![Narrow clipped choice dialog](zoom_record_choice_narrow.png)

## Passed coverage

### Ctrl+T insertion order, selection, type, name, color, and reload persistence

- Initial selected track: `Lead Vocal` (`vocal`).
- First Ctrl+T inserted `Track 2` immediately below it.
- Inserted track type/color/name exactly: `audio`, `#ff8f5a`, `Track 2`.
- The new track was selected in the UI.
- After selecting `Lead Vocal` again, Ctrl+T inserted `Track 3` exactly between `Lead Vocal` and `Track 2`.
- Reload persisted the inserted tracks and ordering.
- Browser tab count stayed `1 → 1`; Ctrl+T did not trigger browser behavior.

![Ctrl+T insertion](01_ctrl_t_inserted.png)

### Ctrl+R and context-menu rename

- Supplementary visible-browser probe after the recording also passed the ⌘/Meta variants: Meta+T inserted a second `audio` track, and Meta+R focused/selected `Track 2` exactly (`0..7`). This probe is script-captured in `meta_shortcut_probe.json` and is not part of the video.
- Ctrl+R did not reload the page: a page-global marker survived (`marker=12345`).
- Ctrl+R focused the selected track-name input and selected the full existing text (`selectionStart=0`, `selectionEnd=7` for `Track 3`).
- Typing replaced it exactly with `Renamed Middle`; backend JSON matched.
- Context menu contained `Rename track` and focused/selected the full existing input text (`0..14`).
- Typed rename persisted exactly as `Context Renamed`.
- Rename-specific undo/redo passed: `Context Renamed → Renamed Middle → Context Renamed`.
- This shows general direct-edit undo can work; the confirmed failure is specific to the Ctrl+T insertion history entry.

![Context rename menu](02_context_menu_rename.png)

### Choice-dialog cancellation

- Reopening the empty-track choice dialog and pressing Escape produced zero project mutation.
- Reopening and clicking the backdrop also produced zero project mutation.
- Track types/names/note counts/clip counts remained byte-for-byte equivalent in the simplified backend comparison.
- Layout itself failed as described above.

### Audio choice on a truly empty selected track

- Empty `Lead Vocal` (`vocal`, zero notes/clips) opened the choice dialog.
- Choosing Audio converted the same track (`track_68cfa0446183`) to `audio`; track count stayed exactly `3`.
- Pre-count off started microphone recording immediately (`● 1.1s`, transport playing).
- Space stopped both recording and playback; UI entered `Saving…`.
- The clip landed on that same track at `start_ticks=0`, with `duration_ticks=1498`.
- PCM file was real, finite, nonzero audio:
  - sample rate `44100`
  - channels `1`
  - duration `1.56s`
  - frames `68796`
  - max amplitude `0.442657470703125`
  - RMS `0.26875770244847136`

![Audio recording active](05_audio_choice_recording.png)
![Imported audio clip](zoom_audio_clip_imported.png)

### MIDI choice on a truly empty selected track

- Empty `Context Renamed` (`audio`, zero notes/clips) opened the choice dialog.
- Choosing MIDI converted the same track (`track_935777d7-939`) to `vocal`; track count stayed exactly `3`.
- With pre-count set to one bar, the visible count-in appeared before MIDI recording became active.
- Virtual key C4 produced exactly one backend note on the same track:
  - pitch `60`
  - start `574 ticks`
  - duration `590 ticks`
  - velocity `96`
- R stopped both MIDI recording and playback.

![MIDI count-in](07_midi_choice_countin.png)
![MIDI recording active](08_midi_recording_active.png)
![Recorded MIDI note](zoom_midi_notes_recorded.png)

### Non-empty direct behavior

- On the now-nonempty audio track, pressing R did not open the choice dialog (`modal_count=0`) and direct microphone recording started (`● 1.0s`).
- On the now-nonempty vocal track, pressing R did not open the choice dialog (`modal_count=0`) and direct MIDI recording started (`● MIDI`).

![Direct non-empty audio behavior](10_direct_nonempty_audio.png)
![Direct non-empty vocal behavior](11_direct_nonempty_vocal.png)

### Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- Clean end-to-end recording: `/home/ubuntu/screencasts/track-workflow-qa-clean/track-workflow-qa-clean-edited.mp4`
- Results JSON: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/track_workflow_qa/results.json`
- Screenshot directory: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/track_workflow_qa/`

## Harness note

The first harness run stopped prematurely because it treated the now-confirmed Ctrl+T undo defect as a fatal script condition. The harness was corrected to record that failure and continue. A second harness issue attempted to close the recording-preferences popover through its own toggle while the modal backdrop intercepted pointer events; the final run closed it through the backdrop, matching the UI's cancel surface. Neither harness issue is reported as a product defect.

## Focused fix retest update

The two defects above were retested after the local fix. **Both now pass**: Ctrl+T undo/redo works after autosave echo and as discrete steps for rapid inserts; the choice dialog is fully visible at `top=76px` at normal and narrow widths. Escape/backdrop cancellation and quick audio/MIDI choice smoke also passed. See `FIX_RETEST_ADDENDUM.md` and `fix_retest_results.json`; recording: `/home/ubuntu/screencasts/track-workflow-fix-retest/track-workflow-fix-retest-edited.mp4`.
