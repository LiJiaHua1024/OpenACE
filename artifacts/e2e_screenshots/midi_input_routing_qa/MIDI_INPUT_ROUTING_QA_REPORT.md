# MIDI Input Routing QA

Automated production-browser verification passed in system Chrome with fake Web MIDI devices.

Verified:
- Mixer exposes per-vocal-track MIDI device and channel selectors with real hotplug updates.
- Device/channel choices persist through backend save, undo/redo, reload, and the generic `PATCH /api/projects/{project}/tracks/{track}` atom; invalid channel 16 is rejected with 422.
- Recording from `dev-b` channel 3 and `dev-a` channel 2 was ignored; only `dev-a` channel 3 pitch 64/velocity 101 was recorded.
- Disconnected selected devices remain visible as unavailable instead of silently falling back to another input.
- Normal and narrow mixer layouts have exact zero horizontal overflow.
- Console errors and failed network responses were empty.

Truth boundary: All inputs/channels is an explicit backward-compatible OpenACE default. ACE documents MIDI device/channel selection, but does not document exact unavailable-device presentation. MIDI input monitoring and polyphonic/monophonic mode selection remain unimplemented rather than faked.

Evidence: screenshots `01_midi_input_routing.png`, `02_filtered_midi_recording.png`, `03_unavailable_narrow_layout.png`, and `results.json`.
