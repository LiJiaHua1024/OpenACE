# Task358 bounded local Music Enhancer independent QC

Recorded visible-browser QC plus live production API/CLI/MCP/runtime probes. Fixture-backed generation only; real GPU musical quality was not validated.

## Defects ordered by severity

1. **Wrong-mode shared render fields are still silently accepted/discarded instead of loud 422s.**
   - `POST /render/music-enhance` with wrong `repaint_strength:0.5` returned 200, created job `job_e0f5c6680480`, wrote an input mixture, and persisted `repaint_strength:null`.
   - `POST /render/repaint` with wrong `cover_strength:0.5` returned 200 and created a job instead of rejecting.
   - Evidence: `t358_api_probe.json`. Root cause appears architectural: endpoints do not forward irrelevant shared `RenderRequest` fields to service validation.
2. **MCP cover surface is inconsistent with CLI/API: optional cover lyrics are not exposed.**
   - `cover_generate` signature remains `(project_id, source_audio='', caption=..., cover_strength=1.0, track_id='', clip_id='')` with no `lyrics` parameter.
   - CLI cover does accept `--lyrics` and completed with exact persisted lyrics.
   - Evidence: `t358_mcp_cover_signature.txt`, `t358_cover_cli.json`.
3. **Documentation is stale about the new bounded slice.**
   - `PARITY_MATRIX.md` line 786 still says all-audio-in-selection mixdown is absent. That is now false for the bounded local Music Enhancer slice, although automatic analysis/cloud/session/unified ACE parity correctly remain unclaimed.

## Passing validation highlights

- Master-range input was unnormalized, exactly one second at 48kHz, included track/master scaling and master EQ, excluded muted/non-solo tracks, and preserved center-pan scaling. Standard export still loudness-normalized quiet material, so export behavior did not obviously regress.
- Tempo-map slice alignment was sample-exact for the first mixture (`relative_max_error ≈ 9.53e-7` at expected scale); output start/duration was exactly `960/480` ticks after a 120→60 tempo change.
- Every tested invalid API input returned exact 422 with zero job/input mutation: missing start/end, reversed, negative, NaN/infinite, blank style, overlong lyrics, invalid/NaN consistency, silent selection.
- Visible browser silent selection showed exact error `music enhancement selection contains no audible audio` with no job/input file.
- Visible browser valid flow propagated style, lyrics `shine through the night`, and consistency `0.4` exactly; input first half was audible and second half exactly zero as designed; enhanced output appeared in a separate `Music Enhancer` audio lane as `Enhanced selection` at start/duration `960/960` ticks.
- Reload persistence and undo smoke passed; 760px layout had zero document overflow and visible controls.
- CLI and MCP `music-enhance` completed with exact caption/lyrics/consistency/timing metadata.
- Restart recovery adopted an already integrated output without duplicating lanes/clips (`completed; adopted existing recovered output`).
- Repeated enhancement created a new input while leaving prior input hashes unchanged; inclusion of prior audible enhanced lanes is intended.
- Controlled ACE-Step instrumentation confirmed exact cover payload: `task_type:cover`, `src_audio`, caption, `audio_cover_strength`, correct `instrumental` flag and lyrics. High consistency=stronger source influence is defensible from upstream docs/code.

![Armed valid enhancement](https://app.devin.ai/attachments/0a5d940d-fb33-4098-a540-4d2e5a933c90/02_music_enhancer_armed.png#w=1000&h=800)

![Silent selection rejection](https://app.devin.ai/attachments/9d409a8c-00da-4697-a9ae-475b4d7933c0/01_silent_selection_error.png#w=1000&h=800)

## Remaining gaps / risks

- Real ACE-Step GPU output quality and exact musical behavior remain untested; fixture generation only proves orchestration/contract.
- FIFO ordering and cancellation races were not dynamically proven because fixture jobs complete almost instantly; they reuse the existing render-queue architecture.
- Mixture preparation occurs before durable job creation. A crash/project deletion in that narrow window can orphan an input file, and concurrent project mutation during threaded preparation can make the mixture reflect a slightly older project state. This was code-reviewed as a risk, not reproduced as a user-visible defect.
- Deliberate silent-selection API rejection caused one expected browser resource log for the intentional 422; no unexpected console/page/HTTP errors were observed.
