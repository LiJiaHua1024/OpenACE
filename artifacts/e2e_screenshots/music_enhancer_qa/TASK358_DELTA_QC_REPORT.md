# Task358 delta QC report

Delta scope: wrong-mode shared-field hardening, MCP cover lyrics, updated bounded-slice documentation, and music-enhancement validation hardening. Live fixture-backed production API probes only; no browser recording was needed for this delta.

## Verdict

No defects found in the delta scope.

## Evidence summary

- Original repro `POST /render/music-enhance` with `repaint_strength:0.5`: exact 422 `repaint_strength applies only to ACE-Step repaint jobs`, job count delta 0, music-enhance input count delta 0.
- Original repro `POST /render/repaint` with `cover_strength:0.5`: exact 422 `cover_strength applies only to ACE-Step cover or music-enhancement jobs`, job count delta 0.
- Representative wrong-mode `cover_strength` probes on SVS vocal render, instrument render, Vocal2BGM, instrument-layer, extract-stem, text2music, separate, and SVC all returned the same exact 422 with job count delta 0.
- Hardening probes: negative start, NaN start, infinite end, and master-volume-zero audible selection all returned exact 422s with zero job/input mutation.
- Correct regressions completed: music-enhance with lyrics/consistency .4, lyric-guided cover, and lyric-guided repaint all persisted exact metadata.
- MCP `cover_generate` signature now includes `lyrics: str = ''`; direct probe completed with exact `lyrics:"mcp cover lyric proof"` and `cover_strength:0.6`.
- PARITY_MATRIX, README, and KNOWN_ISSUES now describe only the bounded local slice and continue to deny automatic analysis, ACE cloud/session/download/drag-result management, proprietary enhancer internals/parity, and physical-GPU quality validation.

Evidence files:

- `t358_delta_api.json`
- `t358_delta_mcp_cover.json`

## Remaining notes

- Job-creation-failure input cleanup was verified statically (`mixture.unlink(missing_ok=True)` in the exception path), but the narrow race was not dynamically reproduced.
- FIFO/cancellation timing and real GPU musical quality remain outside fixture-backed proof.
