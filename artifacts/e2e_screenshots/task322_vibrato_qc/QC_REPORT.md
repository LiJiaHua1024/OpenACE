# Task322 AI-instrument vibrato expression independent QC

Visible cache-busted production-browser QC against a freshly restarted backend on port 9071. No implementation or git files were modified.

## Confirmed defect

### TASK322-QC1 — stock MIDI-DDSP fallback silently ignores vibrato while UI/docs still promise conditioning

The custom driver is used only when the upstream executable is named `midi_ddsp_synthesize` and has a sibling `python`. A fake stock launcher without that sibling was invoked successfully with only:

```text
midi_ddsp_synthesize --midi_path ... --output_dir ...
```

It received no `--expression_overrides`, so vibrato cannot affect that render. Evidence: `stock_fallback_results.json` and `stock_cli_invocation.txt`.

However, the editor truth line unconditionally says `deterministic articulation + explicit vibrato conditioning`, and the scanned user-facing surfaces (`README.md`, `scripts/setup_midi_ddsp.sh`, RenderPanel instrument copy, `/api/instruments truth_boundary`, GeneralMidiEditor truth copy) do not disclose that stock fallback ignores vibrato. Only an internal backend docstring mentions that the stock CLI reads notes. This violates the requirement that fallback behavior be documented and can silently produce renders missing user-authored vibrato.

## Browser assertions

- AI-instrument controller selector exposes `Vibrato (Expression)`: passed.
- Selecting vibrato and Brush drawing a real mouse drag creates a visible continuous curve: passed; held-drag screenshot captured before release.
- Backend persisted 17 integer anchors, all within 0..127: passed.
- One Ctrl+Z removed the entire brush transaction (`17 → 0`); Ctrl+Y restored all 17 points exactly: passed.
- Cache-busted reload persisted all 17 exact points: passed.
- Right-drag erase with held-drag evidence removed all swept anchors (`17 → 0`): passed.
- Ctrl+Z after erase restored all 17 exact points: passed.
- General MIDI controller selector has zero vibrato options: passed.
- Dragging the AI clip onto a General MIDI lane moved the clip and removed `controller_curves.vibrato` completely; converted editor has no vibrato option: passed.
- Narrow 800px layout has horizontal overflow exactly `0`; controls wrap densely but do not overlap or clip horizontally: passed.
- Final cache-busted reload has no console errors, page errors, network 4xx/5xx, failed requests, or horizontal overflow: passed.

## Backend/script assertions

- Mixed controlled/uncontrolled single-lane specs remain ordered: first two notes have no `vibrato` key, later controlled note is exactly `1.0`: passed.
- Multi-lane overlapping-note specs remain lane/part ordered: lane 1 uncontrolled pitch72, lane 2 controlled pitch76 vibrato `1.0`: passed.
- Fake custom driver invocation selects `openace/engines/midi_ddsp_render.py` and receives the durable sidecar: passed.
- Multi-lane driver input MIDI track order and sidecar part order align (`voice lane 1`, then `voice lane 2`): passed.
- Pure row-mapping probe skips rest rows, preserves generated vibrato for uncontrolled placeholders, and applies controlled overrides to later rows in order: passed.
- Stock fallback receives no expression sidecar: confirmed; see defect.
- API schema rejects vibrato value 128, fractional values, and unsupported controller keys with controlled 422 responses: passed.

## Visual inspection notes

- Vibrato curve and lane label are legible at normal width.
- While Brush remains active, individual anchor dots are intentionally not drawn; the continuous line is visible. Switching tool would be needed for point-level visual editing. I did not count this as a defect because drawing/erasing/persistence all work and this appears deliberate in implementation.
- At 800px with the right inspector open, the center editor is very dense and the toolbar wraps into several rows, but there is no horizontal overflow or overlapping control. I did not count this as a defect.

## Harness notes / limitations

- No real MIDI-DDSP/TensorFlow installation or GPU render was available; custom-driver and stock-fallback behavior were verified with controlled fake executables that preserve invocations/sidecars and emit valid test audio.
- The first browser paint used a high visible pitch seed so the lane remained visible in the fixed desktop viewport; backend coordinates/results were independently verified.
