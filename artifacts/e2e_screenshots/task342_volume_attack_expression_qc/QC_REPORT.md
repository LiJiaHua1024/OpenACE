# Task342 volume/attack expression independent QC

Verdict: **no defects found in the tested scope.**

## Evidence summary

Backend probe: PASS; visible browser probe: PASS; docs/UI audit: FAIL.

- Schema accepts vibrato/brightness/volume/attack 0–127 and rejects volume/attack -1/128.
- `vol_fluc` and `vol_peak_pos` remain rejected/unexposed.
- Canonical sidecar samples all four once per note onset: first explicit values exactly 0.0, second onset exactly 64/127; vibrato wrapper matches canonical builder.
- Absent lanes omit override keys while present volume remains a real override.
- General MIDI conversion strips all four expression lanes and AI-only articulation.
- Driver applies all four only to non-rest rows; rest rows remain unchanged.
- Stock-only rendering fails loudly for authored volume and authored attack; neutral content is not rejected for the stock-expression reason.
- Independent real-audio recomputation matches the supplied probe closely/exactly where definitions are clear: volume RMS ratio 240.629674 vs probe 240.629689; volume normalized diff 30.978868 vs probe 30.978869; attack normalized diff 0.183861032 vs probe 0.183861032; attack full-file centroid delta +408.615978Hz exactly matching probe; attack >4kHz first-100ms energy ratio is 14.692× higher in attack=1 than attack=0.
- Visible production browser exposes all four lanes, paints 13 bounded Volume anchors and 13 bounded Attack anchors, erases/undoes/redoes Attack without touching Volume, reloads both exactly, hides all four on General MIDI, has zero narrow document overflow, and clean final console/network health.
- Editor and RenderPanel copy include all four scalar expressions and the custom-driver/stock boundary. Docs truthfully describe scalar onset sampling, upstream mean-amplitude/attack-noise mappings, and deliberate vol_fluc/vol_peak_pos exclusion. No false continuous-automation or ACE-parity claim found.
