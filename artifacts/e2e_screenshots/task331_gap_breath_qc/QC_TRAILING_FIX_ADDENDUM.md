# Task331 Trailing Outside-Shell Breath Fix Retest Addendum

Date: 2026-12-03  
Scope: independent retest of the TASK331-QC1 fix only, plus requested normal-gap and in-shell no-double-count regressions.  
Backend: restarted exact listener PID with the updated uncommitted working tree, fixture mode `OPENACE_CI_SYNTH_FIXTURE=1`.  
**No real neural/model quality is claimed.**

## Verdict

TASK331-QC1 is fixed. The exact prior failing repro now extends the assembled output through the trailing breath end, applies the real donor overlay at the original project-tempo timing, reuses the active upstream clip cache, and truthfully reports one real-donor overlay. Requested normal-gap and simultaneous in-shell/gap no-double-count regressions pass. No new confirmed defects.

## Exact prior failing repro

State: two separated clips, noise-bearing reference, gap breath at tick 1200 expected at 1.5–2.0s under the step tempo map, downstream second clip disabled.

Observed fixed behavior:

- Job: `completed with 1 real-donor breath overlay(s); clip-local 1 clip(s), 1 cache reuse(s)`
- No `donor unavailable` text.
- Output duration: exactly `2.0s`, extending through expected breath end `2.0s`.
- First nonzero audio after 1s: `1.5000416667s`.
- Last nonzero sample: `1.9999166667s`.
- Overlay RMS 1.55–1.95s: `0.0353724046`.
- Pre-overlay control RMS 1.25–1.45s: exactly `0.0`.
- Active upstream clip audio remains present: RMS `0.2375308623`.
- Upstream cache path exactly matched the normal two-clip render path and the job reported `1 cache reuse(s)`.

## Regression spot checks

| Check | Result | Evidence |
|---|---:|---|
| Normal two-clip gap behavior | Pass | `completed with 1 real-donor breath overlay(s); clip-local 2 clip(s), 2 cache reuse(s)`; overlay RMS `0.035374583`; pre/post control RMS exactly 0 |
| Simultaneous copied in-shell + gap behavior | Pass | `completed with 2 real-donor breath overlay(s); clip-local 2 clip(s), 2 cache reuse(s)` |
| In-shell no-double-count | Pass | assembled/cache RMS ratio exactly `1.0`; clip metadata `breath_applied: 1`; separate gap overlay RMS `0.035417316` |
| Conservative source state | Pass | final UI label remains `input: selected vocal render` while Vocal2BGM is enabled |
| Final browser health | Pass | overflow exactly 0; no console/page errors, bad responses, or non-media request failures |

Harness note: the first retest page captured one `/api/jobs` abort caused by navigating away from the pre-existing page after the backend restart. A final clean new-page reload had no request failures or console/page errors.

## Retest artifact index

- `task331_fix_retest_results.json` — complete retest jobs/audio/UI/assertion data.
- `quantitative_trailing_fix_analysis.json` — concise quantitative evidence.
- `retest_normal_gap.wav`
- `retest_trailing_disabled_downstream.wav`
- `retest_simultaneous.wav`
- `retest_simultaneous_first_clip.wav`
- `retest_01_normal_gap_complete.png`
- `retest_02_trailing_disabled_downstream_complete.png`
- `retest_03_simultaneous_regression_complete.png`
- `retest_05_final_clean.png`
- Recording: `/home/ubuntu/screencasts/task331-trailing-fix-retest/task331-trailing-fix-retest-edited.mp4`
