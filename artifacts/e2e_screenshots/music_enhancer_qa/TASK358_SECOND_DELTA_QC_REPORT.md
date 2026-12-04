# Task358 second delta QC report — cover-noise consistency mapping

Delta scope: semantic correction from `audio_cover_strength` source-influence mapping to `cover_noise_strength` melody-retention mapping. Live fixture-backed production API, controlled service-dispatch instrumentation, exact ACE adapter payload instrumentation, fixture retention measurement, and documentation/static audit. No browser recording was needed because the changed behavior is nonvisual API/generation semantics.

## Verdict

The semantic implementation correction is verified. **No implementation blocker found.** One minor nonblocking documentation staleness remains in the historical task357 section.

## Evidence summary

- Exact controlled service dispatch for enhancer consistency `.4`: `cover_strength=1.0`, `lyrics="semantic lyrics"`, `cover_noise_strength=0.4`.
- Exact ordinary lyric cover strength `.8`: `cover_strength=0.8`, `cover_noise_strength=0.0`.
- Exact ACE adapter payload for enhancer `.4`: `task_type:"cover"`, `audio_cover_strength:1.0`, `cover_noise_strength:0.4`, `instrumental:false`, exact lyrics.
- Exact ordinary cover payload `.8`: `audio_cover_strength:0.8`, `cover_noise_strength:0.0`, `instrumental:false`, exact lyrics.
- Blank ordinary cover default remains `audio_cover_strength:1.0`, `cover_noise_strength:0.0`, `instrumental:true`, `lyrics:"[Instrumental]"`.
- Fixture retention is monotonic as claimed: consistency `1.0` output is effectively the input (`relative_max_error_vs_input≈0.000224`, least-squares scale `1.00000015`), while consistency `0.0` is materially different (`relative_max_error_vs_input≈0.22897`, scale `0.89999975`).
- Live API valid enhancer flow completed exactly: lyrics `live lyrics`, serialized `cover_strength:0.4`, source `0–1s`, arrangement start `960`, separate `Music Enhancer` audio lane, `Enhanced selection` clip `960/960` ticks, output 48000 frames/48kHz and nonzero.
- Wrong-mode regression remains exact: enhancer with `repaint_strength` is 422 `repaint_strength applies only to ACE-Step repaint jobs`, zero job mutation.
- Restart recovery completed with exact lyrics `recovery lyrics` and serialized `cover_strength:0.4`.
- Current UI/docs explicitly describe noise/melody retention and upstream-default continuous reference conditioning; no stale source-influence mapping was found in current UI/main matrix/README/verification text.

## Documentation issue (minor, nonblocking)

`PARITY_MATRIX.md` historical task357 truth-boundary text still says all-audio-in-selection mixdown “remain[s] absent rather than faked.” Since the bounded task358 slice now implements that behavior separately, this present-tense historical sentence is stale or at least globally misleading. It is minor because it is scoped under the task357 repaint section and the current Music Enhancer matrix row is correct, but it should be reworded to say absent **from repaint** or superseded by task358.

## `job.cover_strength` metadata assessment

Not a blocker. It is serialized job metadata, not an upstream payload field name, and mode-specific dispatch now maps it correctly: enhancer `cover_strength` means user consistency/noise-retention strength, while ordinary cover means upstream `audio_cover_strength`. The name is imperfect and could confuse future maintainers, but behavior, persistence, recovery, and documentation are consistent. A future schema alias such as `enhancer_consistency` would be cleaner, not required for correctness.

Evidence files:

- `t358_second_payload.json`
- `t358_second_service_dispatch.json`
- `t358_second_live_api.json`
