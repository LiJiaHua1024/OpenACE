# Live warp graph fixes retest

Scope: retest of the uncommitted fixes for warp-marker undo coherence and slide-aware beat suggestions. Backend restarted; frontend cache-busted. Fresh deterministic transient-click fixture `project_7648d6e13c2d`, 4 seconds, beats every 0.5s, downbeats at 0/2s. Real visible-Chrome held mouse drags were used. No implementation was modified.

## Result

All requested fix acceptance checks passed. The two prior failures did not reproduce.

## Prior failure 1 — warp-marker undo hybrid state

PASS.

Interior marker exact repro:

- Base target: `2.0s / 1920 ticks`.
- Held-drag live preview remained correct, then release rendered exactly `2.375s / 2280 ticks`.
- After the render and server echo, Undo remained enabled.
- Ctrl+Z restored:
  - marker `target_seconds=2.0`, `target_ticks=1920`
  - beats exactly `[0,0.5,1,1.5,2,2.5,3,3.5]`
  - downbeats exactly `[0,2]`
  - media duration `4.0s`
  - DOM marker positions `0 / 50.0003 / 100`
- Ctrl+Shift+Z restored:
  - marker `target_seconds=2.375`, `target_ticks=2280`
  - beats `[0,0.59375,1.1875,1.78125,2.375,2.78125,3.1875,3.59375]`
  - downbeat `[0,2.375]`
  - DOM marker positions `0 / 59.3753 / 100`
- No hybrid marker/analysis mismatch remained.

End-extension repro:

- End marker drag rendered `4.0 → 4.375s`, duration `3840 → 4200` ticks, proxy duration `4.375s`.
- Post-echo Undo restored end `4.0s`, ticks `3840`, duration `3840`, interior-mapped beats/downbeats, and all 3 DOM markers.
- Redo restored end `4.375s`, ticks `4200`, duration `4200`, remapped beats, and all 3 DOM markers.
- Undo/redo were not cleared and no hybrid state appeared.

Evidence: `interior_undo_coherent.png`, `interior_redo_coherent.png`, `end_undo_coherent.png`, `end_redo_coherent.png`.

## Prior failure 2 — slide beat suggestions

PASS.

Positive committed slide:

- Dragging the lone start marker right previewed slide `0.375s`.
- During the held drag, suggestions shifted right exactly with the beats:
  - beats `[9.37505,21.8751,34.3752,...]`
  - suggestions `[21.8751,34.3752,46.8753,...]`
- Backend render committed `warp_slide_seconds=0.375`, `warp_slide_ticks=360`, duration `4.0s`.
- After release, suggestions exactly matched beat lines for beats 1–7.
- After playback smoke and reload, the same alignment persisted:
  - backend beats `[0.375,0.875,1.375,...,3.875]`
  - DOM beat positions `[9.37505,21.8751,...,96.8755]`
  - DOM suggestions `[21.8751,34.3752,...,96.8755]`

Ctrl-negative live slide:

- Held Ctrl-drag previewed target `-0.394s`.
- Live peak count `147` due viewport clipping; positions remained monotonic and static peaks stayed hidden.
- Suggestions moved left by about `-19.23%`, exactly matching the visible beat-line movement.
- Visible negative-state beats and suggestions matched exactly:
  `[2.64425,15.1443,27.6444,40.1445,52.6445,65.1446,77.6447]`.

Evidence: `slide_positive_held.png`, `slide_positive_after_echo.png`, `slide_reload_aligned.png`, `slide_negative_ctrl_held.png`.

## Reconfirmed live graph/render regressions

- PASS — interior live preview: 180 live peaks in left/neutral/right held states, zero static peaks while held, monotonic positions.
- PASS — directional consistency: mean live peaks `45.31 / 50.00 / 54.69`; moving downbeat `40.6252 / 50.0003 / 59.3753`.
- PASS — static flex peaks returned after release.
- PASS — backend Rubber Band render completed after release with exact target `2.375s` and output duration `4.0s`.
- PASS — playback smoke.
- PASS — reload persistence.
- PASS — zero console errors and zero failed network responses.

## Remaining truthful limitation

The pre-existing viewport behavior remains: while extending the end marker beyond the old 4-second waveform duration, the end handle can leave the visible DOM/viewport during the drag because the editor cannot zoom out beyond the old source duration; it reappears after release when the rendered proxy duration becomes 4.375s. Negative slide handles are also clamped at the viewport start. This did not prevent correct preview shifting or correct backend/undo/redo behavior.

## Artifacts

- `results.json` — exact DOM/backend measurements.
- `prepared.png`
- `interior_left_held.png`, `interior_right_held.png`, `interior_after_echo.png`
- `interior_undo_coherent.png`, `interior_redo_coherent.png`
- `end_extension_held.png`, `end_undo_coherent.png`, `end_redo_coherent.png`
- `slide_positive_held.png`, `slide_positive_after_echo.png`, `slide_reload_aligned.png`, `slide_negative_ctrl_held.png`
