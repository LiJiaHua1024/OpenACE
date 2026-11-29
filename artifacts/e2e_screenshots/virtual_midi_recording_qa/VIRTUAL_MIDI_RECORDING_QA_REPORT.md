# Virtual MIDI Keyboard / MIDI Recording QA Report

## Summary

Browser QA was executed in visible Chrome against the restarted backend and cache-busted production frontend. The virtual keyboard controls, non-overlapping MIDI recording, R/Space stop behavior, keys-off guard, collision take isolation, reload persistence, timing behavior, and transport layout were tested with real keyboard input and exact backend project JSON.

Two product defects were confirmed:

1. **Overlapping recorded notes fail to save.** The monophonic trim leaves a one-tick overlap after independent rounding. The UI generated pitch 60 at `start=2302`, `duration=288` (end `2590`) and pitch 61 at `start=2589`, lyric `-`; backend rejected the PUT with 422 because the notes still overlap by one tick. Backend persisted zero notes.
2. **MIDI recording undo disappears after save.** Undo was enabled immediately after recording, but became disabled by the post-save state echo/update. Ctrl+Z afterward did nothing and the note remained.

## Passing quantitative evidence

### Virtual keyboard controls

- `/` input inside title input did not toggle: button stayed `Keys`.
- `/` outside input activated `Keys +0·v96` with active class.
- `Z` → `Keys -1·v96`; `X` → `Keys +0·v96`.
- `C` → `Keys +0·v86`; `V` → `Keys +0·v96`.
- `/` again returned inactive `Keys`.
- Active layout fit exactly: scroll/client width `64/64`, scroll/client height `28/28`.

### Non-overlapping R-stopped recording

Started at nonzero playhead `2.1.1 / 00:02.00`; playback started and stopped with R. Final transport `3.4.2 / 00:05.67`, non-playing, `Saved`.

Persisted notes on the original vocal track:

| note | start | duration | pitch | velocity | lyric |
|---|---:|---:|---:|---:|---|
| 1 | 2303 | 384 | 60 | 96 | empty |
| 2 | 2963 | 481 | 61 | 96 | empty |
| 3 | 3851 | 359 | 72 | 96 | empty |
| 4 | 4692 | 403 | 72 | 86 | empty |

The first three notes validate A=60, W=61, K=72 at base octave. The fourth A after `X` then `C` validates octave +1 and velocity 86.

Timing showed a consistent playback-start offset rather than random drift:

- offsets: `-0.101s`, `-0.114s`, `-0.089s`, `-0.112s`
- mean `-0.104s`, spread `0.025s`
- playback became active about `0.153s` after pressing R

### Space stop and keys-off guard

- With virtual keyboard off, pressing A/W/K during MIDI recording produced zero notes and the bounded visible error `MIDI recording captured no notes`.
- With virtual keyboard on, Space stopped recording and playback. Persisted notes:
  - pitch 60: start `2221`, duration `346`, velocity `96`
  - pitch 61: start `2799`, duration `347`, velocity `96`
  - pitch 72: start `3364`, duration `344`, velocity `96`
- timing offsets were consistent: about `-0.086s`, `-0.084s`, `-0.096s`.

### Collision preservation

Recording a new note overlapping existing notes preserved the take on a new vocal track:

- original `Lead Vocal` retained four notes;
- new `Lead Vocal MIDI take` contained one note, pitch 60, start `2570`, duration `527`, velocity `96`;
- visible message: `Recorded MIDI overlapped existing notes, so the take was preserved on a new vocal track`.

### Reload persistence

The four-note non-overlapping take survived reload exactly.

## Defect details

### Defect 1 — overlap trim rounding causes save failure

Measured generated local payload:

```text
pitch 60: start 2302, duration 288 → end 2590, lyric empty
pitch 61: start 2589, duration 584, lyric '-'
```

These overlap by one tick (`2589 < 2590`). Backend PUT returned 422:

```text
save failed: vocal notes may not overlap on a monophonic track; trim or move the conflicting note
```

No notes persisted. In the first longer overlap attempt, the UI also surfaced a melisma validation failure (`melisma continuation '-' cannot appear before a sung lyric note`).

### Defect 2 — undo history is lost after save

Measured undo availability:

- immediate after recording: enabled
- about 350ms later after save/update: disabled
- about 1200ms later: disabled
- Ctrl+Z then left one note persisted

This violates the requested one-undo behavior.

## Console/network

- One console resource error and one network 422 were observed, both directly tied to defect 1.
- No unrelated console errors or network failures were observed.
