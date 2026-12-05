# Task334 premade/open-demo voice QC

## Current verdict after delta re-QC

No open defects. The earlier cosmetic defect **TASK334-QC1** is fixed, and derivative trim-copy provenance propagation is now verified. Fixture-mode evidence validates UI/orchestration only, not real model quality.

## Delta re-QC assertions

- `horizontal_scrollbar_fixed_vertical_scroll_intact`: passed — computed `overflow-x: hidden`; no horizontal scrollbar; scrollHeight/clientHeight 488/208; both premade cards remain vertically reachable; document overflow 0.
- `premade_immutable_controls_no_regression`: passed — premade Rename/Delete remain disabled and the exact Apache/SoulX “not an ACE Studio voice” license remains visible.
- `trim_copy_preserves_derivative_provenance`: passed — new custom copy `voice_387a596422fa` has `source_voice_id=premade-soulx-demo-zh`, exact original license label, `native_language=zh`, tags `open-demo/mandarin/zero-shot`; the same license is visible in the inspector and custom Voice Library tab.
- `delta_console_network_health`: passed — no console errors, page errors, bad responses, or non-media request failures.

## Prior full-pass evidence retained

The prior run verified truthful tabs/cards, lane-drag assignment to the bundled MP3, audio endpoint/browser preview, backend rename/delete immutability, tiny fixture render, custom mutability, path validation, reload persistence, and final health. See `task334_results.json` for full original evidence and `task334_delta_results.json` for the fix verification.

## Key delta screenshots

- `delta_01_library_no_horizontal_scrollbar.png` — no horizontal scrollbar; vertical scrolling still exposes English card.
- `delta_02_premade_immutable_controls.png` — premade license and disabled immutable controls.
- `delta_03_trim_copy_provenance.png` — trimmed copy inspector with source license visible.
- `delta_04_custom_tab_provenance.png` — custom tab card with derivative provenance.

## Historical defect status

- **TASK334-QC1 — fixed.** Previously the narrow Voice Library popover showed an unnecessary horizontal scrollbar. The delta uses `overflow-x:hidden`; the horizontal scrollbar is gone and vertical scrolling/cards still work.

## Artifacts

- `task334_delta_results.json` — authoritative delta assertions/evidence.
- `task334_results.json` — original full-pass evidence.
- `quantitative_voice_evidence.json` — original plus delta quantitative evidence.
- `implementation_inspection.json` — immutable/path-validation/provenance inspection.
- `QC_REPORT.md` — this report.
