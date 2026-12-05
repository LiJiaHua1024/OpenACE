# User Smart Media Collections Browser QA

## Verdict

Browser QA passed for creation, editing, persistence, metadata reactivity, in-use reactivity, validation, deletion fallback, and layout. No product defect was proven. One expected validation `422` was intentionally triggered and correctly surfaced; there were no unexpected network failures or application console errors.

Harness note: the first metadata-prompt automation attempt double-handled a browser prompt and timed out before changing data. I corrected the harness and reran the test; this was not a product failure.

## Exact browser evidence

Media library baseline: `389` files, `387` valid, `2` invalid. Fresh project baseline: `In use 0`, `Unused 389` (after settling).

### Multi-rule create/edit

Created `QA Smarttag Exact` with match `all` and three rules:

1. `tag includes smarttag`
2. `duration_seconds = 2`
3. `sample_rate = 8000`

Independent backend/media evaluation expected exactly `1` row, `smartqa_short.wav`; UI chip and row list both showed exactly `1` truthful row.

Edited the same collection from `all` to `any`; independent evaluation expected exactly `13` rows. UI chip showed `13` and DOM row count was exactly `13`. After a cache-busted reload, the collection and count `13` persisted.

### Metadata and in-use reactivity

Edited the collection back to `all`:

- Before metadata edit: count `1`, one row.
- Removed tag `smarttag` using the visible Tags control: count became `0`, row list empty.
- Cache-busted reload: count remained truthfully `0`.
- Restored tag `smarttag`: count returned to `1`, row `smartqa_short.wav` returned.
- Placement test: before placement `In use 0`, `Unused 389`; clicking **Add at playhead** produced `In use 1`, `Unused 388` without manual refresh. After reload, `In use 1` persisted.

### Validation, fields, delete, layout

- Rule field menu exposed all required fields: Name, File name, Tag, Folder, Duration seconds, Sample rate, Channels, File bytes, Valid audio.
- Entering duration value `abc` and saving produced visible validation: `duration_seconds rule value must be numeric`.
- The editor remained open; backend collection count stayed unchanged (`1 → 1`), so no fake state was saved.
- Delete confirmation removed the collection from backend (`0` user collections remained), removed its chip, hid Edit/Delete, and active selection fell back cleanly to `All media`.
- Reload after deletion kept it deleted.
- No horizontal overflow: media section `269/269px`, collection rail `245/245px`.
- Controls were live/enabled where applicable.

## Supporting shell-only CLI/MCP atom checks

These are supporting evidence, not recorded browser coverage:

- CLI `save-smart-collection` created `QA CLI Temp`; `filter-media-smart-collection` returned exactly `1`, `smartqa_short.wav`; invalid numeric input exited nonzero with numeric validation; delete removed it.
- Real stdio MCP session registered smart collection tools; `save_smart_collection` created `QA MCP Temp`; `filter_media_by_smart_collection` returned exactly `1`, `smartqa_short.wav`; `delete_smart_media_collection` removed it.
- No CLI/MCP temporary collections remained.

## Console/network

- Unexpected failed network responses: `0`.
- Intentional validation response: one `422` on `POST /api/media/smart-collections` for `abc`, which was the correct rejection path.
- Browser console contained only the automatic resource log for that intentional 422; no application exception or unrelated console error.

## Key images

| ALL exact match | ANY edited count |
|---|---|
| ![all](https://app.devin.ai/attachments/13ebc533-eaa0-4361-b741-985b44a62045/created_all_rules.png#w=1004&h=661) | ![any](https://app.devin.ai/attachments/e343617a-8994-4fb2-9205-cdca464d6dd3/edited_any_rules.png#w=1004&h=661) |

| Tag removed count zero | In-use after placement |
|---|---|
| ![tag removed](https://app.devin.ai/attachments/3f682eed-8ec5-4b6e-8795-b071f9d836b7/metadata_tag_removed_count0.png#w=1004&h=661) | ![in use](https://app.devin.ai/attachments/a42b98a1-f6e2-4fd3-b64c-a94e8abb7bdc/inuse_after_place.png#w=1004&h=661) |

| Numeric validation | Delete fallback |
|---|---|
| ![invalid](https://app.devin.ai/attachments/5e97fa81-0d78-49a3-9e72-01bab187cfad/invalid_numeric_validation.png#w=1004&h=661) | ![delete](https://app.devin.ai/attachments/2940aa25-5d35-4ad2-828e-7382901b4b31/after_delete_fallback_all.png#w=1004&h=661) |
