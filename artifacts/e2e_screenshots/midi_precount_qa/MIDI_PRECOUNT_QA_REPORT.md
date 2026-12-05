# MIDI Recording Pre-count Browser QA

Branch: `devin/1795696369-dynamic-expression`  
Project: `project_35d6b59115b2`  
Environment: production frontend in visible Chrome, virtual MIDI keyboard active, backing audio clip present, page-level oscillator/MediaRecorder instrumentation. No product code modified.

## Verdict

No confirmed product defect. All requested MIDI pre-count completion, cancellation, immediate-stop/off regressions, already-playing behavior, audio-recording regression, layout, and console/network checks passed.

## Results

### One-bar MIDI pre-count completion

- Vocal track selected; virtual MIDI keyboard active.
- Playhead clicked to readout `1.3.1 / 00:01.00` (`960` ticks at 120 BPM).
- Exactly 4 count-in oscillator starts observed.
- Frequencies: first/downbeat `1760 Hz`, remaining clicks `1175 Hz`.
- Scheduled spacing exactly `0.5s, 0.5s, 0.5s`.
- Button showed count-in text including `● Count 2/4`, `3/4`, and `4/4`; polling missed the transient `1/4` label but confirmed count display format and progression.
- Keys `a`/`w` pressed during count-in were not captured.
- MIDI session appeared only after count-in (`● MIDI`).
- Keys pressed after completion produced exactly two backend notes:
  - pitch `60`, start `1248`, duration `274`, velocity `96`, blank lyric
  - pitch `61`, start `1624`, duration `320`, velocity `96`, blank lyric
- All starts/durations are positive integers; notes begin after the original marker and do not overlap.
- Playback started only after count-in completion.

### Cancellation and regression

- While stopped: R started count-in, second R canceled; no notes, no MIDI session, playback not started, no error.
- Pre-count Off: MIDI capture became active in `0.067s`; immediate regression passed and a note was created.
- While already playing: backing playback continued during count-in; Space cancellation stopped playback, created no notes/session, and produced no error.
- Stop of already-active MIDI recording remained immediate because pressing R ended the active session directly.
- Audio regression: with pre-count still 1 Bar, audio recording showed count-in then captured/imported a clip after completion; no MIDI state leakage (`● MIDI` absent).

### Layout / cleanliness

- Rec⚙ popover fully inside viewport at `1400x900` and `1000x700`; controls inside and enabled.
- console errors: `0`
- failed network responses: `0`

## Key evidence

- `setup_vocal_virtual_midi.png`
- `midi_capture_started_after_countin.png`
- `midi_notes_after_precount.png`
- `midi_countin_cancelled_r.png`
- `midi_countin_cancelled_space_playing.png`
- `audio_countin_regression_after_midi.png`
- `layout_normal.png`
- `layout_narrow.png`
- `results.json`
