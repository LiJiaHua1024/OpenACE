# Task346 Ufdata Drag Import Independent QC

## Verdict

One defect found: **TASK346-QC1 — absolute Ufdata pitch automation is silently corrupted during arrangement placement.**

## Defect details

Source pitch automation in `/tmp/t346absolute.ufdata`:

```json
{"ticks":[0,240,480],"values":[60.5,null,61.0],"isAbsolute":true}
```

After a real visible production-browser drop, the imported lead clip automation was:

```json
[[3120, 0.0, "step", null], [3360, 0.0, "step", null], [3600, 0.0, "step", null]]
```

The browser/backend state contains only `absolute_pitch=null` and `value=0.0` at every point. The importer initially preserves `EnvelopePoint.absolute_pitch`, but arrangement placement reconstructs points without copying `absolute_pitch`/`voiced`, so both absolute semitone values and meaningful null/rest points are silently lost. This is silent musical-pitch corruption, not a controlled rejection.

## Passing coverage

- Valid standard Ufdata import passed exact file-zero placement: drop tick 1200; notes `(1200,480,60,"Hel")`, `(1680,480,62,"lo")`; Harmony `(1200,480,64,"ah")`; destination bpm remained 120.
- Explicit phoneme symbols preserved: `hh/eh/l` and `l/ow`.
- Relative stepped pitch automation preserved exactly: `(1200,20)`, `(1440,40)`, `(1680,-10)`.
- Multi-source-track target placement/order correct: `Lead Vocal`, inserted `Harmony`, original `Keys`.
- Undo/redo/reload passed. The earlier `undo_waited:false` harness flag was a wait-condition error: undo correctly restored the original two tracks (`Lead Vocal`,`Keys`) and removed imported notes/clips.
- Lyricless overlap passed without invented `-`: notes `(1200,240,60,"")`, `(1440,480,62,"")`.
- Malformed Ufdata controlled: `invalid Ufdata JSON...`; no mutation.
- Wrong suffix controlled in browser and endpoint; endpoint returned HTTP 400 exact `.ufdata` requirement; no mutation.
- Wrong target controlled with exact `vocal Ufdata drag import requires...`; no mutation.
- Valid-file collision controlled and atomic; track/note counts unchanged.
- Supplemental direct probes passed final-tick automation containment and independent per-track automation copying.
- MIDI normal/Ctrl regression passed; MusicXML regression passed.
- Narrow 760px layout passed with overflow 0.
- Final console/page/network health was clean.
- Real OS-level drag behavior was not tested; drops were synthetic `File`/`DataTransfer` events in real visible Chrome.

## Key raw results

- Valid: `t346_valid.json`
- Absolute/overlap: `t346_edges.json`
- Error/atomicity: `t346_errors.json`
- Regression/health: `t346_regression.json`
- Supplemental edge probes: `t346_extra_edges.json`
