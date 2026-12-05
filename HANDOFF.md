# OpenACE continuation charter and handoff

This file is the entry point for the next agent. Read `PARITY_MATRIX.md`, `KNOWN_ISSUES.md`, and `VERIFICATION_REPORT.md` before editing.

## North-star charter

OpenACE is a local-first open-source virtual-singer workstation whose target is deep daily-production parity with commercial ACE Studio: synthesis architecture, DAW interaction feel, visual quality, editing depth, export/project interoperability, and agent-native operation. It must expose MCP/server/agent-skill automation without bundling cloud API keys or proprietary commercial audio/IP.

The charter is deliberately not a closed feature checklist. Any capability a real ACE Studio user needs in daily production is in scope for research and truthful implementation. `PARITY_MATRIX.md` is the living adversarial inventory and must be updated with real status, not aspirational claims.

Non-negotiable truth rules:
- No fake production audio, sine/noise stand-ins, dead buttons, decorative controls, or false ACE/cloud/community parity.
- Test-only fixture audio is allowed only behind explicit `OPENACE_CI_SYNTH_FIXTURE=1` and must never be a production engine.
- No infringing commercial ACE audio/voice/model assets in the repository.
- Unknown lyrics/phonemes, unsupported formats, mixed-language gaps, GPU/runtime absence, and undocumented ACE internals must fail loudly or be labeled as explicit OpenACE interpretations.
- Preserve musical timing, adjacent semitone intervals, monophonic vocal integrity, and exact beat anchoring; do not silently fold octaves, drop notes, mutate pitch, or drift phoneme timing.
- Do not keep two large neural models resident when doing so can exceed the 12GB target GPU budget; serialize or offload truthfully.
- Browser/API/CLI/MCP-visible features must be implemented end-to-end and verified, not merely scaffolded.

## Current repository state

Branch: `devin/1795696369-dynamic-expression`; rolling PR: https://github.com/LiJiaHua1024/OpenACE/pull/5. PRs #1–#4 are merged milestone PRs. The latest pushed work through task369 implements bounded arrangement-range sample capture in the local-only sample library.

Top-level parity audit snapshot (see `PARITY_MATRIX.md` for authoritative detail):
- P0 synthesis/acoustic invariants: 5 Done / 7 Partial.
- P1 DAW editing surface: 1 Done / 12 Partial.
- P2 audio/project production workflows: 2 Done / 30 Partial / 3 Gap.
- P3 agent-native operation: 6 Done / 8 Partial / 1 Gap.

These counts are not weighted completion percentages. The largest blockers to daily-use replacement are physical-GPU acceptance evidence, visual/interaction polish, and proprietary ACE ecosystem features.

## Highest-priority handoff tracks

### 1. Physical GPU acceptance agent

Use a session/machine with a real NVIDIA GPU (target about 12GB VRAM). Prioritize `scripts/verify_local_gpu.py` before further feature work. Verify real SoulX-Singer/SoulX-Singer-SVC and ACE-Step 1.5 behavior through production OpenACE adapters, not only upstream examples. Capture exact versions, weights hashes/paths, VRAM/serialization behavior, latency, output audio diagnostics, failures, and acoustic invariants in `VERIFICATION_REPORT.md`. Do not substitute fixture audio. If weights cannot be downloaded or the GPU is unavailable, record the exact blocker in `KNOWN_ISSUES.md` rather than claiming validation.

Relevant existing files: `scripts/verify_local_gpu.py`, `openace/engines/soulx.py`, `openace/engines/acestep.py`, `openace/core/vram.py`, `KNOWN_ISSUES.md`, `VERIFICATION_REPORT.md`.

### 2. Frontend/visual-parity agent

The UI is functional and dense but not yet commercial ACE visual quality. Use production-browser screenshots and actual ACE Studio reference material lawfully available to the user; do not copy proprietary assets. Prioritize interaction structure and visual hierarchy over cosmetic-only changes: arrangement/piano-roll geometry, toolbar organization, panel density, typography/spacing, scrolling ownership, contextual Clip Editor behavior, and 60fps pointer feel. Every visual change needs production-browser evidence at normal and narrow widths plus console-clean regression coverage.

Useful current evidence directories include `artifacts/e2e_screenshots/sample_arrangement_library_qa/`, `general_midi_qa/`, `chord_track_qa/`, `audio_editor_dock_qa/`, and the many feature-specific QA directories. Treat them as evidence, not proof of completed ACE parity.

### 3. Proprietary ecosystem/truthful-local-alternative track

Music Video Director, ACE Bridge 2, third-party plug-in hosting, cloud rendering, and community Creative Library remain gaps. Do not claim exact parity. Implement only truthful local/open substitutes with explicit boundaries, or document why they are out of scope. Community/catalog/download metrics, cloud state, plug-in binaries, and DAW bridge behavior must not be faked.

## Required working/validation discipline

- Make focused real implementations; avoid broad refactors and unrelated artifact churn.
- Use `.venv/bin/python` / `.venv/bin/pytest` in `/home/ubuntu/repos/OpenACE`.
- Focused tests are useful during development, but final validation for a completed slice uses exactly `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -o addopts='' -q` with explicit exit-code capture.
- TypeScript check: `PATH=/home/ubuntu/tools/node22/bin:$PATH npx --prefix frontend tsc --noEmit -p frontend`.
- Production frontend build: `PATH=/home/ubuntu/tools/node22/bin:$PATH npm --prefix frontend run build`.
- Browser validation must run against the production build/backend, not an unverified stale bundle. Restore unrelated tracked artifact mutations before commit while preserving intentional new evidence.
- Update `PARITY_MATRIX.md`, `KNOWN_ISSUES.md` when applicable, and `VERIFICATION_REPORT.md` truthfully after implementation and validation.
- Do not open a new milestone PR for every small slice unless the user changes the release strategy; continue the existing rolling PR/branch or the handoff branch the user designates.
- Cost constraint from the user: do not create paid Normal/Lite child sessions unless explicitly approved. Subagents are separately metered unless confirmed to run on a free model; otherwise state that independent QC was not performed.

## Immediate next step after this handoff commit

No further feature was started after task369 because the user asked to stop after this slice. The next agent should first read the current git log/status and the three status documents, then choose either the GPU acceptance track or the frontend visual-parity track according to the user's assignment.
