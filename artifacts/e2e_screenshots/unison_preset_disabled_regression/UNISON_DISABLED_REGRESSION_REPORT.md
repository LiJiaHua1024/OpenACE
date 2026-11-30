# Unison Disabled-State Preset Regression

Focused production-browser regression against fresh isolated fixture backend `127.0.0.1:8971`, project `project_4d6d65c99218`.

## Results

- PASSED — Preset block visible while Unison disabled: checkbox unchecked, no editable voice rows exposed, `.unison-preset-library` visible with `Disabled Reapply QA` and Apply/Rename/Delete controls.
- PASSED — Apply from disabled state: enabled Unison and restored exact saved state: offset `25ms`, spread `0.75`, two ordered rows, gains `0.8/1.2`, fresh row IDs `unisonvoice_5830e9ed465f` / `unisonvoice_97c3f359ad6c`.
- PASSED — Save while disabled: rejected with visible error `enable vocal unison with at least one voice before saving a preset`; no additional preset created and track remained disabled with zero rows.
- PASSED — Layout: `.unison-preset-library` measured `287/287` client/scroll width at normal and narrow widths; no horizontal overflow.
- PASSED — Health: no unexpected network failures and no application console errors. The intentional validation save produced exactly one expected HTTP 422 and Chrome's generic resource-load console line.

## Cosmetic note

The error text is understandable but is displayed with raw technical framing (`422: {"detail":"..."}`). This is not a functional failure, but a user-facing polish concern.

## Artifacts

- `results.json`
- `01_disabled_block_visible.png`
- `02_applied_from_disabled.png`
- `03_disabled_save_error.png`
- `04_narrow.png`
