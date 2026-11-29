# Task-206 Focused Fix Retest Addendum

## Result

Both previously reported defects are fixed in this retest.

### Overlap/melisma save defect — fixed

Reproduced the same overlapping A+W sequence from nonzero playhead `00:02.00`:

- A down `0.502s`, W down `0.801s`, A up `1.101s`, W up `1.402s`, R stop `1.702s`.
- Backend persisted exactly two notes:
  - pitch 60: start `2269`, duration `286`, velocity `96`, lyric blank
  - pitch 61: start `2555`, duration `595`, velocity `96`, lyric blank
- Exact boundary: first end `2269+286=2555`; second start `2555`; gap/overlap `0`.
- Lyrics are blank rather than invalid fake `-` melisma.
- Project PUT statuses were `200, 200, 200`; no 422.
- Save state visible as `Saved`.

### Undo defect — fixed

After the overlapped take saved:

- Undo remained enabled after save.
- Ctrl+Z removed both notes; backend count became `0`.
- Redo was enabled after undo.
- Ctrl+Y restored exactly the same two notes.

### Regression — passed

A cheap non-overlapping A/W recording also passed:

- pitch 60: start `2190`, duration `355`, velocity `96`
- pitch 61: start `2821`, duration `393`, velocity `96`
- reload persisted exactly the same starts/durations/pitches/velocities.

No implementation files were modified.
