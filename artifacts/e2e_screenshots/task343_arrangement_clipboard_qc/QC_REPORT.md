# Task343 arrangement clipboard persistence independent QC

Verdict: **two low-severity findings; valid-copy runtime behavior passed in the tested scope.**

## Findings

1. **TASK343-QC1 — low — semantically malformed persisted clipboard entries still create enabled dead paste actions.** `ArrangementView.tsx:103-121` validates only shallow object/key shape. Runtime evidence: `vocalWhole.payload={}`, MIDI `clip={}`, and vocal-range `notes=[]` all produced enabled paste controls after reload; clicking them deterministically failed with 422 validation errors. This violates the no-dead-enabled-paste defensive boundary, although malformed JSON/null entries/old versions are safely ignored and valid copies work.
2. **TASK343-QC2 — low — stale verification documentation.** `VERIFICATION_REPORT.md:2932` still says clipboard lifetime is memory-only rather than persistent across reload. This contradicts the new browser-localStorage feature. No OS/system clipboard claim was found.

## Passing evidence

- Malformed JSON and null-shaped entries did not crash arrangement startup.
- Version 0 snapshot was ignored and paste stayed disabled.
- MIDI copy serialized versioned browser-local snapshot; after reload paste produced exact pitch 60 at tick 1200 with a fresh clip ID.
- MIDI paste undo/redo remained exact (2→1→2 clips).
- Wrong-target MIDI→vocal paste stayed disabled with explicit explanation.
- Copying whole vocal cleared stale MIDI state; after reload whole-vocal paste produced exact clip/note at tick 2520.
- Collision paste remained atomically rejected with overlap toast and no count change.
- Copying MIDI afterward cleared stale whole-vocal state.
- Simulated localStorage `setItem` failure did not break memory-local copy/paste.
- Narrow 760px overflow was zero; final health had no unexpected errors besides the intentional collision 422.
