# task367 template-library defect-fix delta QC

## Verdict

**No defect found in the tested delta scope.**

## Assertions

- Fixed popover geometry: **passed**
  - Production-browser viewport: 1004×661.
  - Popover computed as `position: fixed`, top 64, bottom 401, inside viewport.
  - `overflow-y: auto`, max-height viewport-bounded in built CSS.
  - Template name input and save button center hit-tests returned the actual controls, not the backdrop.
  - Visual screenshot inspection shows the full project/template panel with search, project row, template inputs, save button, and empty-template state visible.
- Template controls usable: **passed**
  - Name/description/tags were filled through the visible browser UI and save succeeded.
- Save/use/reload/delete regression: **passed**
  - Template row appeared.
  - Use created independent project media inside `template_instances`.
  - Original media was deleted; reload still persisted the instantiated project and copied asset.
  - Template deletion removed the row while instance assets persisted.
  - No console errors, page errors, or horizontal overflow.
- Malformed metadata deletion: **passed**
  - Malformed JSON template directory deleted successfully; directory removed.
- Unsupported schema deletion: **passed**
  - `schema_version: 999` template directory deleted successfully; directory removed.
- Strict instantiate/list behavior: **passed**
  - Malformed and unsupported templates were rejected by instantiate with loud errors.
  - They were omitted from strict template listing rather than exposed as valid templates.
- Focused regression: **passed**
  - Independently reran `tests/test_template_library.py tests/test_template_library_e2e.py`: rc0, 5/5.

## Evidence

- `01_fixed_popover_visible.png`
- `02_instantiated_reloaded.png`
- `03_template_deleted_instance_persistent.png`
- `t367_delta_browser_probe.json`
- `t367_delta_malformed_delete.json`
- `t367_delta_browser_qc.mp4`
- `t367_delta_focused.log`
