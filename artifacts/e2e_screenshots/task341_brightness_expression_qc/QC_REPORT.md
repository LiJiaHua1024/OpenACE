# Task341 brightness expression independent QC

Verdict: **one low-severity UI-copy defect (`TASK341-QC1`); backend/browser runtime checks passed in tested scope.**

## Defect

- **TASK341-QC1 — low — Render instrument panel copy remains vibrato-only.** Exact evidence: `frontend/src/components/RenderPanel.tsx:1171` and visible screenshots show: “Vibrato expression uses OpenACE's custom MIDI-DDSP driver; the upstream stock CLI cannot consume it and authored vibrato fails loudly instead of being silently ignored.” It omits brightness even though authored brightness now likewise requires the custom driver. The editor toolbar truth copy is correct and explicitly says `per-note vibrato/brightness via custom driver`, so this is adjacent stale/incomplete copy, not a runtime failure or fake continuous/neural claim.

## Evidence summary

Backend probe: PASS; browser probe: PASS.

- Brightness schema accepts 0–127 and rejects -1/128 plus unsupported expression keys.
- Sidecar samples once per note onset: first explicit brightness exactly 0.0; second onset exactly 64/127.
- Absent brightness lane omits the override key, preserving upstream-generated conditioning.
- General MIDI conversion strips brightness/vibrato and resets AI-only articulation.
- Driver row mapping applies brightness only to non-rest note rows; rest rows remain uncontaminated.
- Stock fallback fails loudly for authored brightness with the explicit “stock CLI ignores” error; neutral content is not rejected for that reason.
- Real MIDI-DDSP artifact is internally consistent: equal 32000-frame/16kHz shapes and conditioning 0 vs 1 in the probe JSON. Independent mono full-file recomputation confirmed the direction and magnitude of the brightness effect: centroid delta +2327.814Hz (probe-reported STFT-style delta +2251.633Hz) and normalized mean abs diff 0.161979 matching the probe exactly.
- Visible production browser: brightness lane exposed; brush painted 13 bounded anchors; right-drag erased; undo restored 13; second undo removed them; redo/reload persisted exactly 13; General MIDI hid both expression lanes; narrow overflow 0; console/network clean.

Documentation note: README/PARITY/KNOWN_ISSUES currently contain no task341 brightness copy, but the handoff warned final documentation copy may still be updating concurrently. No fake continuous-brightness or neural-ACE-parity claim was found in scanned docs.
