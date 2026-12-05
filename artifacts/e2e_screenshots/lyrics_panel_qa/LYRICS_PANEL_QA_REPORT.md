# Lyrics panel adversarial browser QA

Visible-Chrome CDP QA against the local OpenACE backend, using a five-note Mandarin fixture (`前 / - / empty / 后 / 尾`), real keyboard shortcuts, right-click/toolbar entry points, textarea editing, checkbox interaction, backend project-state verification, reload, and screenshot inspection.

## Defect found

**Layout overflow when the lyrics panel contains a warning.** In the real visible browser viewport (`innerHeight=661` in the 1024×768 test desktop), the warning-expanded panel measured `bottom=683`, overflowing the viewport by **22px**. The Apply/Cancel row measured `bottom=670` with 26px-high buttons, leaving the bottom **9px clipped**. The panel is absolutely positioned at fixed `top: 88px` with `max-height: none`, so warning/count lines grow it downward instead of preserving access to actions.

Evidence: `06_layout_clipping_probe.png`; geometry in `results.json.layout_visibility`.

## Results

- **PASS — Ctrl+Shift+E split regression:** selected empty note count changed exactly `5 → 6`; one undo restored `5`.
- **PASS — Ctrl+E opens panel and does not split:** panel opened with exact selected prefill `- _`; note count remained exactly `5`.
- **PASS — toolbar/context entry points:** both `Lyrics…` and right-click `Edit lyrics…` opened the same panel with exact `- _` prefill.
- **PASS — input-focus shortcut immunity:** pressing Ctrl+E and `x` inside the textarea did not close the panel, activate slicing, split, or mutate notes.
- **PASS — nonselected prefill/scope:** with no selection, exact prefill was `前 - _ 后 尾`; count was `5 syllables → 5 of 5 fill slots (track scope)`.
- **PASS — nonselected apply:** applying `甲乙丙丁戊` in track scope produced exactly `甲/乙/丙/丁/戊`.
- **PASS — unchecked replacement/excess/scope:** selected `n2+n3`, input `甲乙丙` produced `前/甲/乙/后/尾`; warning exactly reported `1 excess syllable`; notes outside the selection were unchanged.
- **PASS — single undo atomicity:** one Ctrl+Z restored every lyric and generated phoneme signature exactly to the pre-apply state.
- **PASS — `_` explicit empty lyric:** `_ 秋` produced `前/empty/秋/后/尾`.
- **PASS — fewer syllables leave trailing slot unchanged:** subsequent one-token input `春` produced `前/春/秋/后/尾`; the trailing selected slot retained `秋`.
- **PASS — Skip Tenuto:** with only `n2+n3` selected and Skip Tenuto checked, `甲乙` produced `前/-/甲/后/尾`; the existing dash note was untouched and the extra syllable was visibly counted.
- **PASS — unchecked replaces dash:** the earlier unchecked `甲乙丙` test replaced the dash slot with `甲`.
- **PASS — Fill the Rest exact continuation:** selected `n2+n3`, input `甲乙丙丁` continued exactly into unselected following notes and produced `前/甲/乙/丙/丁`.
- **PASS — combined Skip Tenuto + Fill the Rest:** input `甲乙丙` preserved `n2=-` and filled `n3/n4/n5` exactly as `甲/乙/丙`.
- **PASS — Fill-the-Rest exhaustion:** selecting `n4+n5`, checking Fill the Rest, and entering `甲乙丙丁` produced exactly `前/-/empty/甲/乙`; warning reported `2 excess syllables will be discarded because no further notes are available.`
- **PASS — mixed zh/en regression:** `你hello` in mixed mode distributed exactly as `你/hello` across the two selected slots.
- **PASS — Japanese warning in mixed mode:** exact warning displayed; Apply was disabled; lyrics remained unchanged.
- **PASS — reload/persistence:** mixed final lyrics `前/你/hello/后/尾` matched exactly after browser reload.
- **PASS — console/network:** zero console errors and zero failed network responses during the main recorded browser run.
- **FAIL — layout visibility:** warning-expanded panel overflows the real viewport and clips action buttons as described above.

## Artifacts

- Recording: `/home/ubuntu/screencasts/lyrics-panel-qa/lyrics-panel-qa-edited.mp4`
- Results JSON: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/lyrics_panel_qa/results.json`
- Key screenshots:
  - `01_panel_prefill.png` — exact prefill and overflow-sensitive warning state
  - `02_panel_layout.png` — baseline panel layout
  - `03_after_undo.png` — state after atomic undo
  - `04_japanese_warning.png` — Japanese mixed-mode blocking warning
  - `05_final_reload.png` — persisted mixed lyrics after reload
  - `06_layout_clipping_probe.png` — measured clipped warning-expanded layout
