# Chord Mixer Independent QA

## Verdict

One concrete integration defect was found: the Chord mixer fader and Chord lane volume slider do not stay bidirectionally synchronized over the backend-valid volume range. All other requested checks passed.

## Defect: mixer/lane volume range mismatch

### Reproduction

1. Open a project with a chord clip.
2. Open the Mix panel so the pseudo-global Chord strip is visible beside the Chord lane.
3. Focus the Chord mixer fader and press `End`.

### Observed

- Mixer fader value: `2`
- Backend `project.chord_track.volume`: `2.0`
- Mixer readout: `+6.0 dB`
- Chord lane input value: `1.5`
- Chord lane input max: `1.5`
- Mixer input max: `2`

Backend/core validation explicitly permits chord volume in `0–2`, so `2.0` is a valid project state. The lane cannot represent it and reports/displays `1.5`, breaking true bidirectional synchronization at the top of the range. This also makes valid states above `1.5` indistinguishable from `1.5` in the lane and risks silently reducing the value when the lane control is next edited.

Evidence: `07_mixer_end_range_probe.png`, `focus_probe_results.json`.

## Passed coverage

### Control surface audit

The pseudo-global Chord strip exposes exactly:

- one range input: `Chord volume`
- one button: `M` / `Mute chord track`

It does **not** expose pan, solo, FX, input, monitor, or track-host controls. The strip text was exactly `Chord`, `-1.9 dB`, `M` at the default state.

### Layout

Normal 1400×900 measurements:

- Mixer panel: `clientWidth/scrollWidth = 269/269`
- strips container: `269/269`
- Chord strip: `251/251`
- fader row: `235/235`
- button row: `235/235`
- exactly two controls

Narrow 1024×768 measurements:

- Mixer panel: `219/219`
- strips container: `219/219`
- Chord strip: `201/201`
- fader row: `185/185`
- button row: `185/185`
- exactly two controls

Screenshots were visually inspected; no clipping, overlap, dead controls, or horizontal overflow was found.

### Normal-range volume synchronization

- Initial mixer/lane/backend state was exactly `0.8` with mute inactive.
- Mixer `ArrowUp` produced `0.81` in both mixer and lane; backend converged to `0.81` after debounce.
- Lane two `ArrowDown` steps produced `0.79` in both mixer and lane; backend converged to `0.79`.
- Mixer readout at `0.8` was exactly `-1.9 dB`.

### Double-click reset

Double-clicking the mixer fader reset mixer, lane, and backend state to exactly `0.8`, with readout `-1.9 dB`.

### Mute synchronization

Both directions passed after allowing the debounced backend autosave to settle:

- Mixer mute click: mixer active, lane active, backend `true`.
- Lane unmute click: mixer inactive, lane inactive, backend `false`.
- Lane mute click: lane active, mixer active, backend `true`.
- Mixer unmute click: lane inactive, mixer inactive, backend `false`.

### Undo/redo/reload persistence

- A volume edit to `0.85` was undoable to `0.8` and redoable to `0.85`; mixer/lane/backend matched each state.
- With volume `0.79` and mute `true`, reload restored mixer volume `0.79`, lane volume `0.79`, backend volume `0.79`, mixer mute active, lane mute active, and backend mute `true`.

### Playback scheduling / audible-path structure

Using a chord-only fixture so any real buffer source was chord playback:

- Unmuted playback created exactly one `AudioBufferSourceNode`, proving the chord render was scheduled into the playback graph.
- After muting the chord track, playback created zero buffer sources, proving chord playback was suppressed rather than merely silenced downstream.

No exact loudness measurement was performed in the live browser; this was structural playback evidence rather than a calibrated audible-level test.

### Health

- Console errors: `0`
- Failed network responses: `0`

## Harness note

The first automated pass read backend state before debounced autosave completed and briefly appeared to fail mute/persistence checks. Focused re-probes with backend settling showed those were harness timing artifacts, not product defects. The range mismatch was reproduced independently and is a real defect.

## Artifacts

- `results.json` — consolidated structured results.
- `focus_probe_results.json` — exact range/mute probe.
- `final_probe_results.json` — reverse mute/reload probe.
- `01_normal_mixer_chord_strip.png`
- `02_bidirectional_volume_sync.png`
- `03_mute_unmuted_sync.png`
- `04_playback_unmuted.png`
- `05_playback_muted.png`
- `06_narrow_mixer_chord_strip.png`
- `07_mixer_end_range_probe.png`
- `09_before_reload_muted.png`
- `10_after_reload_muted.png`
