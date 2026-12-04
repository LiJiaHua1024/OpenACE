# Task347 Mixed/Instrumental MusicXML Independent QC

## Verdict

One low-severity user-visible truthfulness defect found. Core/browser/endpoint mixed placement behavior itself passed the tested scope.

## Defect

### TASK347-QC1 — low — MCP/CLI/API presentation still exposes a false vocal-only contract

`import_vocal_musicxml_into_project` still has this user-visible MCP documentation:

> Import a vocal-only MusicXML file ... Instrumental or mixed files fail loudly rather than silently dropping MIDI content.

That is now false: direct MCP import of the mixed fixture succeeded with `vocal_notes_imported=5` and `instrumental_clips_imported=2`. The legacy CLI/MCP/API names also remain vocal-specific while instrumental-only MusicXML is now supported. Keeping legacy names as aliases may be correct for compatibility, but the exposed documentation/schema must not claim mixed/instrumental rejection.

Response-shape note: `instrumental_tracks_imported` counts touched destination tracks, not source parts. Merging two source instrumental parts onto one MIDI/AI target truthfully produces two clips on one destination track and returns `instrumental_tracks_imported=1`, `instrumental_clips_imported=2`. This is defensible if documented as touched-track count, but ambiguous without that contract.

## Passing coverage

- Browser vocal-target mixed import passed exact file-zero placement at tick 1200.
- First vocal part used the target; second vocal part inserted after it; instrumental tracks appended after new vocal tracks.
- Exact vocal notes: lead `(1200,480,60,Hel)`, tie-merged `(1680,960,62,lo)`, `(2640,480,64,world)`; harmony `(1200,480,67,ah)`, `(1680,480,69,oo)`.
- Durable vocal clip `[1200,1920)` and clip ownership passed.
- Keys program/channel preserved as 0/1; Bass as 33/2 in targetless/new-track placement.
- Instrumental clips had exact polyphonic notes and file-zero start; no fabricated controller curves.
- Browser targetless ordering passed: existing lane, Lead Voice, Harmony Voice, Keys, Bass.
- Instrumental-only browser drop onto MIDI target merged two clips at the same file zero per bounded semantics.
- Direct/endpoint AI-instrument target merge passed; target type/instrument remained valid.
- Mixed-on-MIDI and instrumental-on-vocal errors were explicit and atomic.
- Browser collision failure was atomic: no vocal notes or instrumental clips partially imported.
- One-step undo removed the whole mixed import; redo/reload restored/persisted it.
- Compressed `.mxl` endpoint mixed placement passed with correct counts/order/program/channel.
- Endpoint malformed MusicXML stayed controlled as 422 `invalid MusicXML document...`; wrong suffix stayed controlled as 400; both were atomic.
- CLI and MCP direct mixed execution returned instrumental counts and persisted mixed content.
- MIDI normal/Ctrl regression and Ufdata regression remained exact.
- Narrow 760px layout had overflow 0; final console/page/network health was clean.
- Real OS-level drag behavior was not tested; drops were synthetic `File`/`DataTransfer` events in visible Chrome.
