# Task312 follow-up single Clip Editor surface retest

Result: no defects.

- Precondition: docked audio editor open (`dockH=238`, arrangement `376`).
- Double-clicking the existing vocal clip emptied the audio dock (`audio=0,dockH=0`) and opened the vocal piano roll.
- Reopening audio, then double-clicking the existing MIDI clip emptied the audio dock and opened the General MIDI editor.
- Explicitly double-clicking audio afterward reopened the dock correctly: `dockH=238`, editor `x=206,width=902` exactly matching center workspace, arrangement `376`, overflow `0`.
- Console errors, page errors, and network 4xx/5xx: zero.

Artifacts:
- `follow01_vocal_open_audio_dock_empty.png`
- `follow02_midi_open_audio_dock_empty.png`
- `follow03_audio_reopened_after_score_editors.png`
- `followup_results.json`
