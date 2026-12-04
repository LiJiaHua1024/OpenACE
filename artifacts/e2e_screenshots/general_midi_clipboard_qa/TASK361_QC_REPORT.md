# Task361 General MIDI clipboard independent QC

## Verdict

Core persistent/system-aware clipboard behavior passed independent visible-browser QC, but one stated-surface implementation gap was found: **GeneralMidiEditor has no custom context menu or context paste controls at all**. If context-menu paste availability is part of the task361 contract, this is a defect.

## Defect / scope gap

### Missing context-menu paste surface

Repro:
1. Open a General MIDI clip editor.
2. Right-click the editor canvas.
3. Observe that the native browser menu is suppressed, but no custom General MIDI context menu appears.
4. Consequently there is no context-menu `Paste notes` / `Paste anchors` control to remain clickable or validate external-only clipboard data.

Evidence: `context_paste_surface` in `t361_independent_results.json` (`visible_custom_menu_count: 0`) and `02_t361_empty_external_only.png`. Static inspection likewise shows only `onContextMenu={event => event.preventDefault()}` and no General MIDI context-menu paste implementation.

## Passing assertions

- Exact note copy payload: passed. Compound versioned kind/focus correct; exact starts `0/240`, durations `240`, pitches `82/80`, velocities `90/96`, articulations `legato/pizzicato`.
- Valid external note precedence through real OS paste ClipboardEvent: passed. Exact pasted notes at `960/1200`, pitches `65/61`, velocities `111/77`, articulations `tremolo/legato`; fresh IDs.
- Undo/redo of note paste: passed (`4→2→4`).
- Exact controller copy payload: passed. Focus `controller`, key `cc64`, normalized points `(0,20),(120,90),(240,40)`, span `240`; compound note component preserved.
- Compound focus switching: passed. Recopying notes changed focus to `note` while retaining the controller component.
- Valid external controller precedence and replacement: passed. External points pasted at `(720,10),(840,100),(960,30)`; repasting at `120` replaced the original `120..360` span with `(120,10),(240,100),(360,30)` with no duplicate tick/value pairs and unique IDs.
- Reload persistence plus unrelated-text fallback: passed. Restored internal note clipboard pasted exact high-pitch notes at `1440/1680` through visible `Paste notes`.
- Malformed marked payload: passed. Exact visible error `system clipboard contains invalid OpenACE MIDI data; paste was not changed`; backend notes/controllers unchanged.
- Empty clipboard and no internal state: passed. `Paste notes` and `Paste anchors` remain clickable; exact errors `copy notes first` / `copy controller anchors first`; zero mutation.
- External-only visible controls in empty project: passed. Valid external note payload pasted exact notes `0/120` and valid external controller payload pasted `(0,5),(240,125)` with no internal clipboard.
- Clip-local bounds: passed in corrected supplemental probe. At local playhead `1800`, valid external note span produced exact error `copied note range does not fit inside this clip at the playhead`; count unchanged.
- Input noninterception: passed. MIDI clip-name input copied `clipboard probe`; paste caused zero note/controller mutation.
- Permission-failure fallback: passed as a controlled seeded-restoration probe. With stored clipboard present and `navigator.clipboard.readText` forced to reject, visible paste inserted two notes (`6→8`) with no error.
- Arrangement positive noninterference: passed. With GM editor/data present, arrangement audio copy/paste through real OS paste produced exact audio spans `[0,1920]` and `[1920,1920]`; GM note count unchanged.
- Signature-lane regression: passed. `pytest -q tests/test_signature_lane_e2e.py` rc0, 1 passed.
- Narrow viewport/layout/console/network: passed. At 1004px width overflow X `0`; no console errors, page errors, or HTTP 5xx responses.
- Screenshots visually inspected; no clipping or unexpected layout defect beyond the missing context-menu surface.

## Caveats

- Permission failure was simulated by forcing `readText` rejection and seeding the same versioned browser-local payload that copy had already been proven to write; no real browser permission prompt was used.
- Signature coverage is the focused production regression, not a new manual signature-marker permutation.
- Several early harness attempts were superseded because low-pitch fixture notes were vertically hidden in the narrow visible viewport and because an init script accidentally cleared localStorage on reload. Final evidence uses a corrected high-pitch fixture and preservation-safe harness.

## Artifacts

- `task361_general_midi_clipboard_qc.mp4`
- `TASK361_QC_REPORT.md`
- `t361_independent_results.json`
- `t361_supplement_results.json`
- `t361_permission_results.json`
- `t361_signature_regression.log`
- `01_t361_main_clipboard_state.png`
- `02_t361_empty_external_only.png`
- `03_t361_final_arrangement_noninterference.png`
- `04_t361_permission_fallback.png`
