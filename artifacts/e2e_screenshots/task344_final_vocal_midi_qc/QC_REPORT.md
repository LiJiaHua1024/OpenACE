# Task344 final vocal MIDI drag/drop QC

Independent visible production-browser QC plus focused endpoint/language probes. Implementation files were not edited.

## Result

No defects remain in the tested scope.

## Passing evidence

- Malformed `.mid` remains controlled: visible/backend 422 `invalid MIDI file: MThd not found. Probably not a MIDI file`, no mutation.
- Japanese lyric MIDI is controlled explicitly: visible `Japanese MIDI lyrics are unsupported because the current SoulX phone inventory has no Japanese phones`, no mutation.
- Valid-file non-vocal target error is correctly labeled without the malformed-file prefix: `vocal MIDI drag import requires a vocal track or empty arrangement canvas`.
- Valid-file collision error is correctly labeled without the malformed-file prefix: `vocal paste destination overlaps existing notes; move or delete the conflicting notes first`; track/note counts unchanged atomically.
- Targetless ASCII/English lyric normal import succeeds: new track language `en`; exact notes `(1680,240,60,"la",language="en")` and `(1920,720,64,"-")`; overlap remains melisma and durable clip membership is true.
- Lyricless overlap remains valid without false melisma: exact notes `(3600,240,60,"")` and `(3840,720,64,"")`.
- Supplemental language probes: CJK inferred `zh`; mixed CJK+Latin inferred `mixed`; both endpoint imports succeeded with correct track/note language values.
- Ctrl split regression appended exact monophonic `Choir voice 1/2` at file zero `3120` with notes `3600`/`3840`; undo removed both, redo restored both, reload persisted both exactly.
- Narrow 760px layout overflow was `0`; final listeners observed no console errors, page errors, unexpected network failures, or bad responses.

## Harness boundary

Drops were synthetic browser `File`/`DataTransfer` events in real Chrome. They verify application dragover/drop behavior but not OS-level file-drag MIME behavior.
