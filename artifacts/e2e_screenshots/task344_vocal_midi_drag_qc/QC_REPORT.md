# Task344 vocal MIDI drag/drop independent QC

Visible production-browser QC was run against the production build on port 9086 using synthetic browser `File`/`DataTransfer` drag events in real Chrome. Backend endpoint/core edge probes supplemented the browser evidence. Implementation files were not edited.

## Defects

### TASK344-QC1 — medium — malformed `.mid` upload is an uncontrolled HTTP 500

Reproduction: drag `task344_bad.mid` (plain non-MIDI bytes with a `.mid` name) onto the vocal lane, or POST it to `/api/projects/{id}/import-vocal-midi`.

Observed: endpoint returns `500 Internal Server Error`; visible UI says only `Internal Server Error`. Direct parser exceptions are `OSError: MThd not found. Probably not a MIDI file` for invalid headers and `EOFError` for truncated data. `openace/server/app.py` catches only `TypeError`/`ValueError`, so these parser failures escape.

Evidence: `01_bad_mid_visible_error.png`, `task344_endpoint_probe.json`, `task344_backend_edge_probe.json`.

### TASK344-QC2 — high — lyricless overlapping MIDI cannot use normal overlap-to-melisma import

Reproduction: normal-drop `task344_overlap_nolyric.mid` onto empty arrangement canvas (or a vocal lane). The file has overlapping notes and no lyrics.

Observed: import is rejected with `melisma continuation '-' cannot appear before a sung lyric note`; no track/notes are created. Direct core probes fail identically for both zh and en targets. The importer leaves the first note lyric empty but marks the overlapped continuation `-`, producing a project that its own phoneme validation rejects. This makes normal collapse unusable for a common lyricless overlapping MIDI input; Ctrl split is only a workaround.

Evidence: `08_empty_canvas_import.png`, `task344_backend_edge_probe.json`, merged `task344_results.json`.

### TASK344-QC3 — medium — pitchbend reset at final note/file end makes the whole import fail

Reproduction: import `t344_end_bend.mid`, whose pitchwheel reset occurs exactly at the final note/file end tick 960.

Observed: endpoint returns 422 `imported pitch automation falls outside the destination vocal clip shell` and no import occurs. `_expand_new_import_clip` uses the automation span as the shell end, but `_copy_imported_pitch_automation` requires points to be strictly `< clip.end_ticks`; therefore a final automation point at that exact end can never be accepted.

Evidence: `task344_backend_edge_probe.json`; direct endpoint probe recorded in the QC transcript/results.

### TASK344-QC4 — low — typed non-MIDI dragover is not accepted, so the explicit rejection is unreachable in real drag behavior

Reproduction: drag a typed `text/plain` `.txt` file over the arrangement.

Observed in real Chrome synthetic event probe: `dragoverDefaultPrevented=false`. Because the implementation does not prevent dragover for a typed non-MIDI file, a real browser drop is not delivered to the handler that would show `Only .mid/.midi...`. A forced synthetic drop does show the correct error and does not mutate, but that path is unreachable for the typed real-file case.

Evidence: `t344_errors.json` / merged `task344_results.json`.

## Passing coverage

- Normal valid MIDI drop onto vocal lane: file zero exactly at drop tick 1200 despite 480 ticks of leading source silence; notes at 1680/1920; overlap collapsed to duration 480 plus continuation `-`; durable clip membership true; pitchbend copied at exact scaled positions.
- Ctrl drop onto same vocal lane: deterministic split voices; first voice remained in target `Lead Vocal`, second voice `Choir voice 2` inserted immediately after target and before `Keys`; exact file zero 3120; durable clips and copied pitchbend present.
- Complex allocation probe: lowest-free chronological lane reuse passed; every split lane monophonic.
- PPQ probe: source PPQ 240 correctly scaled into destination PPQ 480; file zero remained fixed.
- Empty-canvas normal monophonic import: appended `Solo`, exact positions/file-zero, durable clip.
- Empty-canvas Ctrl split import: appended coherent `Choir voice 1/2`, exact positions/file-zero, one note per monophonic lane, durable clips.
- Non-vocal target and multi-file drops: exact visible errors, no mutation.
- Collision drop: exact overlap error; track/note counts unchanged atomically.
- One-step undo/redo and reload persistence passed.
- `.midi` extension accepted; empty MIDI and non-vocal target return controlled 422s.
- Narrow 760px layout: arrangement remained usable/visible and document overflow was 0.
- Final clean reload: no console errors, page errors, unexpected request failures, or bad responses.

## Harness boundary

Browser file drops were synthetic `DataTransfer`/`File` events in real Chrome. They verify application event behavior and `dragover` acceptance, but do not prove OS-level MIME/file-drag behavior.
