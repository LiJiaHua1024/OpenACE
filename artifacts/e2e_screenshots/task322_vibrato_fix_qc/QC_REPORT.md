# Task322 vibrato stock-fallback fix QC

Focused independent retest after TASK322-QC1. No implementation or git files were modified.

## Result

No confirmed defects in the follow-up fix.

## Controlled backend probes

- Stock fallback + authored vibrato: passed. `EngineUnavailable` raised before the fake stock executable was invoked. Message explains that OpenACE's custom MIDI-DDSP driver is required, that the upstream stock CLI ignores pitchbend/CC/expression data, and that OpenACE will not silently render the control away.
- Stock fallback + no authored vibrato: passed regression. Fake stock CLI was invoked without `--expression_overrides` and rendered valid output.
- Custom driver + authored vibrato: passed regression. Invocation selected `openace/engines/midi_ddsp_render.py`, included `--expression_overrides`, and the copied sidecar contained vibrato `1.0` for the note.

## UI/docs inspection

- GeneralMidiEditor truth copy now says: `articulation transforms + vibrato via custom driver · stock fallback fails if vibrato is authored`.
- RenderPanel now says vibrato uses OpenACE's custom MIDI-DDSP driver and that authored vibrato fails loudly instead of being silently ignored.
- README/KNOWN_ISSUES/PARITY_MATRIX contain matching stock/custom-driver documentation; no contradictory unconditional conditioning claim found.
- Vibrato lane remains available in the AI editor; horizontal overflow is zero; console/page/network health is clean.

## Harness note

Driver behavior was verified with controlled fake executables because real MIDI-DDSP/TensorFlow is not installed locally. These checks validate command selection, loud failure, and sidecar plumbing, not neural audio quality.
