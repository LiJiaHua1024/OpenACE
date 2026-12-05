# EQ3 Mixer Insert Effects Browser QA

Branch: `devin/1795696369-dynamic-expression`  
Project: `project_f685efec0991`  
Environment: production frontend in visible Chrome with generated 1 kHz tone, page-level WebAudio node/connect instrumentation, backend CLI export analysis. No product code modified.

## Defect found

**FX drawer blocks direct FX-target switching.** With a track FX drawer open, clicking the Master FX button timed out because the drawer’s truth-note subtree intercepted pointer events. The drawer is very wide/tall and overlaps the mixer/center boundary; other FX controls underneath are not merely visually covered but dead to real clicks. Closing the drawer first allows the other target to open, so this is a target-switching/layout defect rather than a total feature blocker. Evidence: `fx_empty_normal.png` and `debug_after_add.png` show the large overlay.

## Results

### Layout and truthful empty state

- Track/master FX drawers open after close/reopen; empty chain truthfully says `No inserts. Audio passes through unchanged.`
- Truth note discloses fixed shelf slope and absence of shelf Q, spectrum, Vocal EQ, dynamics, reverb, plug-ins.
- Drawer itself inside viewport at normal/narrow width, but see target-switching defect above.

### Track EQ3 and playback graph

- Added EQ3 and set mid exactly `1000 Hz`, `+12.0 dB`, `Q 1.0`; backend project JSON matched exactly.
- Playback-created filters exactly:
  1. `lowshelf`, `200 Hz`, gain `0`
  2. `peaking`, `1000 Hz`, gain `12`, Q `1`
  3. `highshelf`, `6000 Hz`, gain `0`
- Instrumented connect log proved series `low → mid → high → gain`, i.e. before track volume/pan.
- Playback started/remained active without errors.

### Chain operations, undo, persistence

- Added second EQ3, reordered; project JSON order reversed exactly.
- Ctrl+Z restored prior order; Ctrl+Y restored reordered chain.
- Rapid frequency/Q edits ended exactly at `1000 Hz`, `Q 1` with no deadlock.
- Graph node counts on fresh playback starts:
  - two active EQ3 chips → 6 biquads
  - first bypassed → 3 biquads
  - both inactive → 0 biquads
  - restore one active chip → 3 biquads
- Delete/deactivate/bypass behaved measurably. One initial test expectation targeted the wrong chip after reorder; inspection confirmed the remaining chip behavior was correct, not a product failure.
- Reload persisted track and master chains.

### Master EQ3

- Added master EQ3 at exactly `-12.0 dB`; `project.master_effects` persisted exactly.
- With one track EQ and one master EQ, playback graph contained 6 biquads total including a master peaking filter at `-12 dB`, independently of the track chain.

### Backend quantitative export

- Exported stem `02_Audio_eq3_tone1k.wav`: stereo `48000 Hz`, RMS `0.318486`, max `0.450414`.
- Source 1 kHz tone RMS `0.141421`.
- Observed ratio `2.252x` matches expected `2.263x` once the required post-insert track volume `0.8` and center equal-power pan attenuation `0.707` are included: `4 × 0.8 × 0.707 = 2.263`.
- This confirms the +12 dB 1 kHz track insert materially reaches backend stem rendering.
- Master export was produced successfully; absolute master RMS is loudness-normalized, so it was not used as a unity-scaling proof.

### Regression

- Master fader, track volume/pan/mute/solo state changes still worked.
- Input monitoring toggled on/off.
- Audio pre-count recording still displayed count-in and imported a clip after completion.
- console errors: `0`; failed network responses: `0`.

## Harness note

The first backend persistence confusion was caused by an older backend process surviving a restart attempt; after killing the actual `openace-server` PID and restarting current code, whole-project persistence worked. This was harness state, not a product defect.

## Key evidence

- `fx_empty_normal.png`, `fx_empty_narrow.png`
- `track_eq3_edited.png`, `track_eq3_playback.png`
- `track_chain_after_bypass_delete.png`
- `master_eq3_edited.png`, `reload_eq_persisted.png`
- `regression_precount_recording.png`
- `stems.zip`, `master.wav`
- `results.json`
