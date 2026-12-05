# Task311 automatic MIDI punch recording QC

Result: no confirmed defects.

## Evidence summary

- Auto punch preference was enabled through the now-visible recording preferences popover and persisted across reload (`openace_record_auto_punch=on`).
- Missing loop range rejected MIDI capture before transport/capture start with `Automatic punch recording requires a valid loop range`.
- Inverted invalid loop range `3840→1920` rejected MIDI capture the same way.
- Main loop-enabled punch range `1920–3840` at 120 BPM started MIDI capture before punch-in.
- A wholly pre-punch D4/virtual `s` note was omitted.
- A C4/virtual `a` note held from before punch-in through after punch-out was committed as exactly one note: start `1920`, duration `1920`, pitch `60`, velocity `96`.
- Automatic punch-out finished MIDI capture while playback continued; transport positions advanced `2.54s → 2.78s` after loop restart.
- Manual early stop joint-stopped capture and playback.
- Oscillator lifecycle instrumentation showed both monitor oscillators for C4 and both for D4 received stop calls; no stuck monitored virtual notes.
- Reload persistence/visual inspection passed: C4 is visibly rendered exactly across the punch/loop span.
- Narrow 800px and wide 1400px document overflow were both zero. Narrow transport uses its designed horizontal scroll; no blocking layout defect seen.
- Console errors, page errors, and network 4xx/5xx were zero.

Note: the manual-stop smoke intentionally played no keys, so the transient `MIDI recording captured no notes` error visible in the narrow screenshot is expected and not a defect.

## Key artifacts

- `validation_results.json`
- `main_results.json`
- `06_midi_capture_stopped_playback_continues.png`
- `07_clipped_midi_note.png`
- `08_manual_early_stop.png`
- `09_narrow_layout.png`
- `10_wide_layout.png`
- `11_after_reload_note_visual.png`
