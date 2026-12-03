# Task339 breath generation-input mix independent QC

Verdict: **no remaining defects in tested scope**. 51 checks passed; none failed.

Key quantitative evidence:
- independent mix vs assembled waveform max diff: `0.0` over 4.0s with gap and trailing breaths.
- gap/trailing overlay RMS: `0.034192` / `0.029803`.
- missing-donor gap RMS: `0.0`, with truthful no-crash/no-fake-noise behavior.
- visible Vocal2BGM mix: `1.0`s, overlay RMS `0.009525` versus original assembled `0.034204`, late RMS `0.0`.

Scope covered exact once-only overlays, padding, cache-key invalidation for intensity/timbre/timing/donor content, no clip-cache baking, strict playback/export conservatism, server generation/rendered-F0 resolution, SHA-256 cache recovery/refusal, disabled/stale/whole-track/no-breath/tempo regressions, frontend/backend freshness parity, undo/reload/narrow/console/network health, and documentation truthfulness.

Harness notes: fixture mode validates orchestration/audio-buffer semantics rather than real neural model quality. One early browser setup probe used nonstandard direct-store notes with empty phonemes and was discarded; final browser evidence uses production API-seeded notes. The temporary rendered-f0 409 occurred only during the intentional stale-note interval; final clean reload was clean.
