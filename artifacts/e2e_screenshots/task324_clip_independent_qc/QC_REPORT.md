# Task324 clip-independent vocal playback/export QC

Independent fixture-backend/visible-browser QC of the rolling worktree. No implementation or git files were modified. `OPENACE_CI_SYNTH_FIXTURE=1` validates orchestration, source selection, arrangement positions, and mixing only — not neural model quality.

## Confirmed defects

None.

## Runtime results

- Clip-local render/provenance: passed. Two separated clips rendered with `vocal_render_mode=clip_local`, track provenance, and per-clip render provenance.
- Undo semantic ancestry: passed. A lyric edit made before rendering remained undoable after render adoption; undo restored `呀`, redo restored `喂`.
- Fresh independent playback: passed. The assembled track `vocal.wav` was overwritten with silence before first browser load. Playback still produced loudness (`S -23.0`, `max -15.6`), and resource timing showed both per-clip cache WAVs preloaded. This is strong evidence playback was not using the assembled track file.
- Disabled clip without rerender: passed. Deactivating the second clip queued no additional SVS job. Playback from tick zero still produced loudness (`S -22.6`, `max -16.1`) while the assembled track render remained silent.
- Exact export positions: passed. With a step tempo change at tick 1920 from 120 to 60 BPM, independent export had strong first-clip energy, silence at 3.1–3.8s, and strong second-clip energy at the exact tempo-translated 4.02–4.4s arrangement position.
- Stale-input fallback: passed. After editing one clip, the stale-render warning appeared. With per-clip cache files silenced and the nonzero assembled render restored, playback was audible and a fresh app instance made no per-clip cache requests. Export retained first/second energy, proving conservative assembled-track fallback.
- Whole-track fallback provenance isolation: passed. A curved-tempo whole-track render still exported nonzero assembled audio after bogus silent per-clip provenance was injected, so `whole_track` mode did not consume stale clip provenance.
- Reload persistence: passed — `vocal_render_mode=clip_local`, track render provenance, and per-clip provenance persisted.
- Narrow layout: passed — 900px overflow exactly `0`; dense but usable, no overlap found.
- Final health: passed — final stale-state reload had no console errors, page errors, network 4xx/5xx, and overflow exactly `0`.
- Visual inspection: passed — playback screenshots show expected transport/loudness/clip state; no obvious task-specific visual defect.

## Harness notes

- Early probes were invalid harness attempts: one opened the previously remembered project because visible-browser `localStorage` was not reset; one tried to test undo after reload even though reload clears browser undo history; one measured later playback without returning the paused playhead to tick zero. Corrected fresh-project probes above are the valid evidence.
- During the valid rapid undo/redo sequence one transient controlled `409` from `rendered-f0` was observed, likely because a request issued while fresh completed after the undo made the render stale. The endpoint intentionally returns 409 for stale rendered F0, the frontend caught it, and the final clean reload had no network errors. I do not count this as a confirmed defect, but it is a minor diagnostic-noise observation.

## Artifact index

- `task324_results.json` — main render/export/undo/whole-track probe results.
- `playback_source_results.json` — corrected playback source-selection results.
- `final_health.json` — final console/network/overflow proof.
- Screenshots `01`–`13` and `contact_sheet.png`.
