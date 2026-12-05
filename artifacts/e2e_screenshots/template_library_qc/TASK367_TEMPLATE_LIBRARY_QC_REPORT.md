# task367 Creative Library local song templates — independent adversarial QC

## Verdict

**Implementation defects found — not clean for merge.**

## Defects

### 1. Medium — template UI is visually clipped inside the transport header and is not human-usable as a normal popover

Repro:

1. Open OpenACE in production Chrome at a normal approximately 1004×661 page viewport.
2. Click **Projects**.
3. Observe the project/template popover.

Observed evidence:

- `01_template_saved.png` shows only a thin slice of the template panel, with the save button squeezed into the transport strip rather than a full popover.
- `03_template_deleted_instance_persistent.png` shows only the “No local templates” slice.
- Geometry probe at viewport 1004×661: `.project-manager-popover` is only 337px tall, but its rendered interaction context is abnormal; element-hit probing at the template input center returned `project-manager-backdrop`, and visual screenshots show clipping.
- Root cause inspection: `.project-manager-popover` is absolutely positioned inside `.transport-bar`; `.transport-bar` has `overflow-x: auto`, which makes vertical overflow effectively clipped despite `overflow-y: visible` intent. The autofocus/scroll behavior exposes only a narrow slice at a time. Playwright can force interaction, but the human-visible UI is clipped and does not behave like an accessible popover.

Impact: the primary browser save/use/delete workflow is technically reachable to automation but is not acceptable visible UI for the new feature.

### 2. Low — malformed or unsupported template metadata makes the template undeletable through the normal delete operation

Exact repro:

1. Save a valid local template.
2. Corrupt `template.json` to malformed JSON, or change `schema_version` to `999`.
3. Call template deletion.

Observed:

- malformed JSON: `ValueError template metadata is unreadable: ...`, directory remains.
- unsupported schema: `ValueError unsupported template schema version: 999`, directory remains.

This happens because `delete_template()` validates `_metadata(template_id)` before `rmtree`. Failing loudly on instantiate/list is correct, but delete should remain available as the remediation path for corrupt local template directories.

Evidence: `t367_malformed_delete_probe.json`.

## Passing assertions

- Exact asset independence: **passed**. Audio clip path, warp source path, track render path, reference path, unison reference path, vocal-clip render path, and video path were all copied into `template_instances/<project>/assets`, existed after instantiation, and matched template sha256 entries.
- Original mutation/deletion: **passed**. Mutating the original clip/video and deleting the original reference after template save did not affect instantiation.
- Template deletion vs instance persistence: **passed**. Deleting the template left instantiated asset files intact.
- Project deletion cleanup: **passed**. API deletion of an instantiated project removed only its project-specific `template_instances/<project>` directory.
- Path dedupe: **passed**. Three references to the exact same source path produced one asset. Observation: byte-identical files at distinct paths are copied separately; this is not counted as a defect because the implementation only claims path/reference packaging, not content-addressed global dedupe.
- Hash corruption/missing/unsafe asset behavior: **passed**. Corrupted asset, missing asset, and `../escape` asset metadata were rejected loudly; failed instantiation left no partial instance directory.
- Traversal template ids: **passed** at core level; `../x` was not resolved as a template.
- Missing/relative playback media: **passed**. Missing required media and relative media paths were rejected loudly.
- Metadata bounds: **passed** for oversized name/description and wrong tag type. Tags are normalized to bounded length/count rather than rejected; not counted as malformed input because normalization is deliberate.
- API wrong/unknown fields: **passed**. Unknown save/instantiate fields returned Pydantic `extra_forbidden` 422 with zero template/job-like side effects; wrong tag type returned 422.
- List privacy/truthfulness: **passed**. Listed templates omit `assets` and serialized source paths; no download counts, likes, community catalog, cloud, or author metrics are exposed or faked. UI explicitly says `user-defined · no community/cloud parity`.
- CLI/MCP parity: **passed** through independent focused test rerun covering API/CLI/MCP template operations.
- Browser flush/save/use/reload/delete: **passed functionally**. A visible unsaved title edit was flushed into the template before saving; Use created an independent project; reload persisted after deleting the original media; template deletion left instance assets intact.
- Browser console/page errors/horizontal overflow: **passed**. No unexpected console errors, no page errors, horizontal overflow 0. This does not override the vertical clipping defect above.
- Focused backend batch: **passed**. Independently reran `tests/test_template_library.py`: rc0, 4/4.

## Evidence files

- `t367_core_probe.json` / `t367_core_probe_output.txt`
- `t367_api_probe.json` / `t367_api_probe_output.txt`
- `t367_malformed_delete_probe.json`
- `t367_path_dedupe_probe.json`
- `t367_browser_probe.json` / `t367_browser_probe_output.txt`
- `t367_geometry_probe.json`
- `01_template_saved.png`
- `02_template_instantiated_reloaded.png`
- `03_template_deleted_instance_persistent.png`
- `t367_template_browser_qc.mp4`
- `t367_focused_backend.log`
