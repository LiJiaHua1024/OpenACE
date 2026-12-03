# Task321 instrument articulation independent QC

Visible cache-busted production-browser QC against a freshly restarted backend on port 9070. No implementation or git files were modified.

## Confirmed defect

### TASK321-QC1 — malformed articulation API input returns HTTP 500 instead of controlled validation

Exact repro:

1. GET any valid project containing an AI-instrument MIDI note.
2. PUT the unchanged project JSON except set `tracks[0].midi_clips[0].notes[0].articulation` to `growl`.
3. Response is `500 Internal Server Error`; backend traceback is the expected Pydantic literal validation failure escaping `Project.model_validate(payload)` in `openace/server/app.py:785`.

The invalid value is rejected and the project remains unchanged, so this is not data corruption. It is still an API robustness defect because malformed bounded metadata should surface as a controlled 4xx validation response rather than an internal server error.

## Browser assertions

- AI instrument editor exposes exactly one Articulation dropdown; disabled before selection and enabled after selecting the seeded note: passed.
- Rapid `smart → pizzicato → legato` assignments create separate undo entries: passed. First effective undo returned `pizzicato`, second returned `smart`; redo returned `pizzicato`, then `legato`.
- Final pizzicato assignment persisted in backend project JSON and displayed a visible `Piz` canvas label: passed.
- Keyboard copy/paste preserved `pizzicato` on both notes; undoing paste returned exactly one note: passed. Paste happened at the playhead, so the copied pair intentionally overlapped at `(0,480)`.
- Visible `Duplicate notes` action preserved `pizzicato` and produced positions `(0,480)` and `(480,480)`: passed.
- Reload persisted both duplicated pizzicato notes and the AI-only dropdown: passed.
- Canvas labels for all non-neutral articulations were visually inspected: `Leg`, `Piz`, `Tre`, and `Mut` are distinct and legible: passed.
- Separate General MIDI clip editor has zero articulation dropdowns and truthful General MIDI copy: passed.
- Visible drag of the AI clip onto a General MIDI lane moved the clip, converted both notes back to `smart`, removed the articulation labels, and hid the dropdown: passed.
- Narrow 800px AI layout: document overflow exactly `0`; dropdown remains present; no obvious visual defect beyond expected dense wrapping: passed.
- Final cache-busted reload: no console errors, page errors, network 4xx/5xx, failed requests, or document overflow: passed.

## Backend/export assertions (script-only supplementary evidence)

Exported MIDI from an AI-instrument fixture was parsed independently with `mido`; this is relevant because the MIDI-DDSP renderer writes its performance through the same `export_midi` path.

- Legato pitch60 connected forward exactly to the following lane note start: duration `960`: passed.
- Pizzicato pitch62 decay shortened to `211` ticks (expected bounded roughly 180–225): passed.
- Tremolo pitch64 produced exactly 8 re-articulated note-ons at 8Hz spacing; each audible segment was 82 ticks: passed.
- Mute pitch65 lowered velocity 100 to 46 and shortened duration to 787 ticks: passed.
- Smart pitch67 remained exactly neutral at `start=3840,duration=960,velocity=100`: passed.
- General pitch69 remained exactly neutral at `start=4800,duration=960,velocity=100`: passed.
- Invalid `growl` was not saved, but surfaced as HTTP 500; see defect above.

## Harness notes / limitations

- No local GPU or MIDI-DDSP installation exists, so neural audio render quality was not tested.
- The first duplicate-button harness attempt failed because undoing paste cleared note selection; reselecting the surviving note made the visible duplicate action pass. This was a harness sequencing issue, not an implementation defect.
- The first conversion drag hit the lower part of the arrangement clip and started marquee behavior. Correcting to the top clip body produced a valid drag; this was arrangement interaction geometry knowledge, not an implementation defect.
- EventSource `/api/events` aborts appeared only during reloads in one harness capture and are expected teardown noise; final clean reload had no failed requests.
