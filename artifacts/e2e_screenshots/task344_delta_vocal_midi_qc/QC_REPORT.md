# Task344 delta vocal MIDI drag/drop QC

Independent visible production-browser QC plus focused endpoint probes. Implementation files were not edited.

## Fixed defects verified

- Malformed `.mid` now returns controlled 422 and visible `invalid MIDI file: MThd not found. Probably not a MIDI file`; project remains unchanged. Truncated EOF data also returns controlled 422.
- Typed `text/plain` non-MIDI dragover is now prevented/accepted (`dragoverDefaultPrevented=true`), allowing the drop handler to show the explicit `.mid/.midi` rejection; project remains unchanged.
- Lyricless overlapping normal import succeeds. Exact imported notes were `(1680,240,60,"")` and `(1920,720,64,"")`, with no false `-`, durable clip membership, and file zero at `1200`.
- Lyriced overlapping normal import still uses melisma. Exact imported notes were `(3600,240,60,"la")` and `(3840,720,64,"-")`, with file zero at `3120`.
- Final-tick pitchbend reset now imports. Clip shell is `[1200,2161)` and copied automation includes the final reset at `2160` inside the shell.
- Ctrl split regression passed with exact monophonic `Choir voice 1/2`; one-step undo removed both, redo restored both, reload persisted both.
- Narrow 760px overflow was `0`; final reload had no console/page/network/bad-response errors.

## Remaining defects

### TASK344-DQC1 — low — valid-MIDI placement validation errors are mislabeled as invalid MIDI files

Reproduction: import a valid overlapping MIDI into an occupied destination, or target a non-vocal track.

Observed endpoint/UI detail:

- `invalid MIDI file: vocal paste destination overlaps existing notes; move or delete the conflicting notes first`
- `invalid MIDI file: vocal MIDI drag import requires a vocal track or empty arrangement canvas`

The MIDI file is valid in both cases; the failure is destination validation. The broad endpoint handler prefixes every `ValueError` from placement as `invalid MIDI file`. Operation remains controlled and atomic, so severity is low, but the user-facing diagnosis is misleading.

Evidence: `11_valid_file_collision_mislabeled_invalid_midi.png`, `t344d_endpoint_regressions.json`, `t344d_collision_ui.json`.

### TASK344-DQC2 — medium — empty-canvas import of ASCII/English lyric MIDI fails because new tracks default to Mandarin

Reproduction: targetless/empty-canvas normal import of `overlap_lyric.mid` containing ASCII lyric `la`.

Observed: 422 `invalid MIDI file: Mandarin lyrics contain unsupported character 'l'`; no new track is created. There is no target lane from which to inherit English, and the newly created vocal track defaults to `zh`, so empty-canvas import of ordinary Latin/English lyric MIDI is unusable unless the user first creates/configures an English vocal lane and targets it.

This is a pre-existing task344 edge rather than a regression from the four fixes, but it remains a real empty-canvas correctness gap.

Evidence: `t344d_empty_lyric_language_probe.json`; browser Ctrl attempt produced the same visible error before the lyricless Ctrl regression was used.

## Harness boundary

Drops were synthetic browser `File`/`DataTransfer` events in real Chrome. They verify dragover/drop event behavior but not OS-level file-drag MIME behavior.
