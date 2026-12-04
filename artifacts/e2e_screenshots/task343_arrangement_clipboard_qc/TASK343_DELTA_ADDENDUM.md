# Task343 delta QC addendum

Verdict: original `TASK343-QC2` documentation contradiction is fixed, and the exact malformed examples from `TASK343-QC1` are fixed. One low-severity residual validation hole remains.

## Remaining defect

**TASK343-QC1-RESIDUAL — low — whole-vocal malformed breath entries still create enabled dead paste.** `ArrangementView.tsx:164` checks only that `payload.breaths` is an array, not that entries have valid breath shape. Runtime probe with `payload={clip:{duration_ticks:480},breaths:[{}]}` reloaded without crashing but left `Paste copied part at cursor` enabled; clicking it failed with HTTP 422/toast `int() argument must be a string, a bytes-like object or a real number, not NoneType`. This means the broad current claim in `PARITY_MATRIX.md:761` that semantically malformed snapshots are filtered remains overstated for malformed breath items.

## Concise pass evidence

- Exact prior examples now disabled with `copy an arrangement clip or selected part first`: `vocalWhole.payload={}`, MIDI `clip={}`, vocal-range `notes=[]`, null audio.
- Additional invalid shapes also disabled: empty audio path, MIDI note pitch 128, whole-vocal note pitch 128.
- Valid MIDI copy serialized and survived reload; paste produced fresh `midiclip_a1e44d2d7e54` exactly at tick 1200 with pitch 60.
- Final clean reload after idle: no console errors, page errors, unexpected network failures, or bad responses.
- Original memory-only/current-feature documentation contradiction is fixed; no affirmative OS/system clipboard claim found.
