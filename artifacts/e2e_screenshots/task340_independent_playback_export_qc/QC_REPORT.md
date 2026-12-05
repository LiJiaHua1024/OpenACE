# Task340 independent playback/export QC

Verdict: **one low-severity documentation staleness/ambiguity found; no runtime defect found in tested scope.**

Runtime/backend evidence:
- raw independent mix vs assembled max diff `1.1894354656760697e-07` over `4.0s` with gap and trailing breaths.
- export track buffer vs processed independent mix max diff `2.9802322387695312e-08`; stem max diff `1.1920928955078125e-07` after the assembled render was silenced.
- master export after silencing still had vocal RMS `0.195976`, gap overlay RMS `0.028347`, trailing overlay RMS `0.024708`.
- visible playback loudness `M -17.8 / S -23.6 / max -15.6` despite zeroed assembled render; endpoint and `vocal_independent_mixes` cache decode observed; no extra SVS job.

Documentation finding:
- TASK340-QC1 (low): `KNOWN_ISSUES.md` still says `browser playback/export still conservatively disable raw per-clip-source substitution because no clip owns that gap audio` in the generation-mix contrast without mentioning the new playback/export independent-mix path. The raw-substitution limitation is technically true, and README/PARITY are correct, but this known-issues sentence is stale/ambiguous enough to mislead a reader into thinking playback/export still lack the new overlay-capable independent path.

Harness notes: fixture mode validates orchestration/audio-buffer/network semantics rather than real neural model quality. Assembled `vocal.wav` media requests also appear because the UI loads render preview/media resources; the decisive playback evidence is nonzero loudness after that assembled file was zeroed plus the independent cache fetch.
