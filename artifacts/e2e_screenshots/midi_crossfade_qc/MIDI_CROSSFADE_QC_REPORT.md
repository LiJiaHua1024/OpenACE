# General MIDI arrangement fade/crossfade focused QC

## Verdict
Core fade editing, undo/redo, persistence, layout, and playback-curve scheduling work. Two actionable visual/interaction defects were found in overlapping MIDI clips.

## Passing evidence
- Fixture: exactly one MIDI track and two overlapping MIDI clips with notes.
- Real top-corner drags set outgoing Clip A fade-out and incoming Clip B fade-in to 480 ticks.
- Ctrl+Z reverted the first fade edit to 0; Ctrl+Shift+Z restored 480.
- Reload persistence retained exact backend values: Clip A fade_out=480, Clip B fade_in=480.
- Playback scheduled four 25-step AudioParam gain curves; two were nonzero varying curves affected by fade/crossfade shaping.
- Wide and narrow arrangement/document widths had no horizontal overflow.
- Console/network clean in the completed primary run.

## Actionable defects
1. XF badge/clip-name collision: when the overlap begins exactly at the incoming clip start, the tiny XF label is drawn at essentially the same position as the clip name, rendering as an overlapping `XF`/`Clip B` cluster. See `11_xf_label_collision_crop.png`.
2. Coincident fade handles are not independently reachable: with Clip A fade-out=480 and Clip B fade-in=480, both handles coincide at tick 1440. Dragging that point right changed only Clip B fade-in from 480 to 960; Clip A fade-out remained 480. Thus the lower/outgoing clip fade handle cannot be edited in that state. Undo restored the intended values.

## Harness notes
- Initial `add_init_script` curve instrumentation did not persist reliably through this CDP browser; final playback evidence used an explicit in-page AudioParam monkeypatch before pressing Play.
- Initial fixture clip names (`XF A`, `XF B`) made visual label assessment ambiguous and were renamed before final screenshots. This was harness-only.
- Chrome was restarted once after accumulated CDP pages became unreliable.

## Artifacts
- `05_wide_corrected_before_play.png`
- `07_narrow_corrected.png`
- `08_wide_arrangement_corrected_crop.png`
- `09_narrow_arrangement_corrected_crop.png`
- `11_xf_label_collision_crop.png`
- `playback_curves.json`
- `results.json`
