# Track Workflow Fix Retest Addendum — task 223

Focused retest of the two confirmed task-223 defects in the current uncommitted revision. Tested in visible production Chrome against the local production backend with fake microphone and virtual MIDI keys. No product code was modified. Project: `project_050b00c302af`. Machine-readable evidence: `fix_retest_results.json`.

## Result

**All focused retest checks passed. No remaining failure was found in the requested scope.**

## Ctrl+T undo/redo after autosave echo

- After the first Ctrl+T insert and autosave echo, Undo was enabled: `undo_disabled_after_insert=false`.
- Ctrl+Z removed the inserted track exactly: backend track count `2 → 1`, UI track count `1`.
- Ctrl+Y restored the same track id exactly: `track_590fa27e-665`.
- Backend echo included normalized `effects: []`.

## Rapid repeated Ctrl+T inserts as discrete undo steps

Exact id sequence after two rapid additional inserts:

```text
track_7596a7e38833
track_590fa27e-665
track_ca493c1a-c99
track_b0383f7b-baf
```

- First undo removed only `track_b0383f7b-baf`.
- Second undo removed only `track_ca493c1a-c99`.
- First redo restored `track_ca493c1a-c99`.
- Second redo restored `track_b0383f7b-baf`.
- Final order exactly matched the original four-id sequence.

![Rapid insert undo/redo](fix_zoom_rapid_undo.png)

## Recording-choice dialog layout

Normal 1400×900:

- `x=567.5`, `y=76`, `width=265`, `height=118.6875`
- Fully inside viewport: yes

Narrow 1024×768:

- `x=379.5`, `y=76`, `width=265`, `height=118.6875`
- Fully inside viewport: yes

![Fixed normal dialog](fix_zoom_choice_normal.png)
![Fixed narrow dialog](fix_zoom_choice_narrow.png)

## Cancel and quick recording-choice smoke

- Escape closed the dialog and caused zero backend mutation.
- Backdrop click closed the dialog and caused zero backend mutation.
- Audio choice converted empty vocal track `track_7596a7e38833` to `audio`, started recording (`● 0.7s`), and imported a real finite PCM clip at tick `0`:
  - `44100Hz`, mono
  - duration `1.1999773242630385s`
  - max `0.442657470703125`
  - RMS `0.26860355023270965`
- MIDI choice converted empty audio track `track_590fa27e-665` to `vocal`, started MIDI recording, and saved exactly one C4 note:
  - pitch `60`
  - start `1933 ticks`
  - duration `318 ticks`
  - velocity `96`

## Health

- Console errors: `0`
- Failed network responses: `0`

## Artifact

- Focused retest recording: `/home/ubuntu/screencasts/track-workflow-fix-retest/track-workflow-fix-retest-edited.mp4`
