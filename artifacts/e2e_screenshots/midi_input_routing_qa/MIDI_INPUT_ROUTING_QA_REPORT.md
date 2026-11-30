# MIDI Input Routing + Monitoring QA

Automated production-browser verification passed in system Chrome with fake Web MIDI devices and instrumented oscillator nodes.

Verified:
- Mixer exposes per-vocal-track MIDI device, channel, Mono/Poly input-mode selectors, and a headphone Monitor Switch with real hotplug updates.
- Device/channel/mode choices persist through backend save, undo/redo, reload, and the generic `PATCH /api/projects/{project}/tracks/{track}` atom; invalid channel 16 is rejected with 422.
- MIDI monitoring is enabled by default. Wrong-device/channel note input creates no monitored oscillator; exact `dev-a` channel 3 input does.
- Monophonic compatibility mode uses explicit last-note-priority monitoring: pitch 60 starts near 261.63Hz, pitch 62 starts near 293.66Hz, and the 261.63Hz oscillator is stopped. Polyphonic mode allows overlapping pitch 64/65 monitored tones without stopping pitch 64 when pitch 65 starts; switching back to Mono while they overlap stops the older tone and keeps the latest.
- Toggling the virtual keyboard off finalizes a held monitored note, and disconnecting `dev-a` stops its sustained 440Hz monitored tone instead of leaving a phantom oscillator; reconnecting restores hotplug capture.
- Turning the Monitor Switch off produces no new monitored tone while MIDI recording remains independent; turning it back on persists the enabled state across reload.
- Recording from `dev-b` channel 3 and `dev-a` channel 2 was ignored; only `dev-a` channel 3 pitch 64/velocity 101 was recorded.
- Disconnected selected devices remain visible as unavailable instead of silently falling back to another input.
- Normal and narrow mixer layouts have exact zero horizontal overflow.
- Console errors and failed network responses were empty.

Truth boundary: All inputs/channels and Monophonic default are explicit backward-compatible OpenACE interpretations. ACE documents MIDI device/channel selection, monitor switching, and Polyphonic/Monophonic modes but does not document the exact monitoring timbre, unavailable-device presentation, or live-overlap semantics. OpenACE therefore uses a transparent simple synthesized audition tone, not fake AI-voice parity, and keeps recorded vocal clips monophonic in both modes.

Evidence: screenshots `01_midi_input_routing.png`, `02_filtered_midi_recording.png`, `03_unavailable_narrow_layout.png`, `04_midi_monitor_modes.png`, and `results.json`.
