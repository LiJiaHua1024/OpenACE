# Task318 MIDI latency compensation independent QC

## Defect found

### TASK318-QC1 — first cold manual MIDI stop can leave playback running

In the first cold visible-browser recording pass, manual MIDI stop ended capture (`.record-toggle` became inactive and the note was written), but playback remained active: the transport still showed the red pause/playing button after the stop. Evidence: `02_zero_manual_stop_and_note.png` and `results.json` (`zero baseline captured and manual stop.passed=false`, `playbackStopped=false`).

Follow-up reproductions did **not** reproduce the failure: three warm manual trials and two reload/cold-project manual trials all ended with capture inactive and playback stopped. This appears intermittent and is consistent with a startup-timing race when recording is stopped before the initial asynchronous playback start has fully committed. It should still be treated as a real edge defect because the first user-visible run left the transport in the wrong state.

## Passing assertions

- Recording preferences copy truthfully states that positive compensation trims captured audio and shifts recorded MIDI notes earlier.
- Latency compensation control persists across reload: `120` remained in the input; pre-count remained off; auto-punch remained off in the non-punch project.
- Zero-compensation baseline captured a note at `start=541`, `duration=224`.
- 120ms compensation captured a comparable note at `start=402`, `duration=221`.
- Shift was `139` ticks earlier at 120 BPM, within the expected noisy window around the theoretical 96 ticks; duration delta was only `3` ticks.
- Automatic MIDI punch produced exactly `start=1920`, `duration=1920` despite nonzero compensation; punch-out ended capture while playback continued (`00:02.05` → `00:02.41`).
- Manual stop in the punch-project regression stopped both capture and playback.
- Narrow 800px recording-preferences popover remained inside the viewport with document overflow `0`.
- Console errors, page errors, and network 4xx/5xx were all zero.

## Files

- `results.json` — primary machine-readable results, including the failed first manual-stop assertion
- `manual_repro.json` — warm manual-stop retrials, all passing
- `cold_manual_repro.json` — reload/cold-project retrials, all passing
- `01_recording_prefs_copy_zero.png` — truthful preference copy
- `02_zero_manual_stop_and_note.png` — defect evidence: playback still active after manual stop
- `03_latency_120_preference_copy.png` — nonzero compensation control
- `04_latency_preference_persisted_after_reload.png` — preference persistence after reload
- `05_compensated_manual_stop_and_note.png` — compensated note/manual-stop pass
- `06_auto_punch_exact_playback_continues.png` — exact punch while playback continues
- `07_manual_stop_punch_project.png` — punch-project manual-stop pass
- `08_narrow_recording_preferences.png` — narrow preferences layout
- `contact_sheet.png` — combined visual review sheet
