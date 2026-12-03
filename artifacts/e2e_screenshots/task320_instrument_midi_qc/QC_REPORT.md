# Task320 typed MIDI / AI-instrument recording independent QC

## Confirmed defects

None.

## Coverage gaps

None for the requested matrix. Two initial negative probes were harness artifacts and were corrected:

- The first editor double-click missed the actual arrangement clip because the arrangement canvas starts below the tempo/signature/chord lanes. Corrected hit-testing at the real clip opened the General MIDI editor and displayed both overlapping notes (`14_editor_corrected_y45.png`).
- The first undo probe likely did not deliver the shortcut to the correct focused surface. A clean corrected repro removed the MIDI clip completely (`undo_editor_repro.json`, `after=[]`).

## Passing evidence

### 1. Direct typed-MIDI recording, polyphony, undo, reload

- Typed MIDI track recorded directly: no Audio/MIDI empty-track popover appeared.
- Exactly one durable `MIDI Clip` was created on the same track.
- The clip preserved two overlapping polyphonic notes:
  - clip `start=240`, `duration=395`
  - note 1 local `0..305`, pitch 60
  - note 2 local `89..395`, pitch 62
  - union exactly matches clip bounds.
- Corrected editor hit test opened `General MIDI — MIDI Clip`; both notes were visibly present in the piano-roll-like editor.
- Corrected undo repro removed the clip completely.
- Reload persistence was verified for the AI-instrument clip.

### 2. Empty containing MIDI clip merge

- A wholly contained take merged into existing empty enabled `clip_existing`.
- Original clip identity and shell were preserved: `clip_existing`, `start=0`, `duration=3840`.
- Two recorded notes became clip-local content at approximately `250..471` and `341..573`.
- No extra track or extra clip was created.

### 3. Boundary-crossing/existing overlap

- Boundary-crossing recording stayed on the same MIDI track; no extra track was created.
- Original `clip_existing` remained unchanged at `duration=480` with exactly its original seeded note.
- A second coherent overlapping durable clip was created (`start=3,duration=1355`) with one clip-local note `0..1355`.

### 4. AI instrument recording

- AI instrument track recorded directly into exactly one durable clip named `Instrument Clip`.
- Two overlapping notes were preserved with exact clip-local union.
- Reload preserved the instrument clip and both notes.

### 5. Mixer routing/monitoring

- MIDI track mixer showed MIDI input device/channel controls and headphone MIDI monitor.
- MIDI track mixer showed no audio input/device controls and no microphone `In` monitor.
- AI instrument track mixer showed the same MIDI input + headphone monitor behavior without audio input or microphone monitor.
- Vocal mixer still showed vocal-only Mono/Poly MIDI mode plus MIDI input and headphone monitor.

### 6. Automatic punch

- Automatic punch on a typed MIDI track produced exactly:
  - clip `start=1920`, `duration=1920`
  - contained note local `start=0`, `duration=1920`
- Punch-out stopped capture while playback continued (`00:02.09` → `00:02.40`).

### 7. Layout and health

- Narrow 800px layout had document overflow `0`.
- Console errors: zero.
- Page errors: zero.
- Network 4xx/5xx: zero.
- Visual screenshot inspection found no obvious layout, clipping, or mixer affordance regression.

## Files

- `results.json` — primary machine-readable results
- `undo_editor_repro.json` — corrected undo/editor repro data
- `editor_corrected_y45.json` — corrected editor hit-test data
- `contact_sheet.png` — combined visual inspection sheet
- `01_direct_polyphonic_midi_clip.png` — direct MIDI clip in arrangement
- `04_empty_clip_merge.png` — merge into existing empty MIDI clip
- `05_boundary_overlap_clips.png` — coherent overlapping MIDI clips on one track
- `06_ai_instrument_clip.png` — AI Instrument Clip
- `03_midi_mixer.png`, `07_ai_mixer.png`, `08_vocal_mixer_monopoly.png` — mixer matrix
- `09_punch_exact_playback.png` — exact punch while playback continues
- `10_narrow.png` — narrow layout
- `14_editor_corrected_y45.png` — corrected editor visibility proof
