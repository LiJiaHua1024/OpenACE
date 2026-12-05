# Media Display Alias QA

Visible Chrome/CDP test against fixture backend `http://127.0.0.1:8787`, project `project_d8cfce83eab2`. No implementation files were modified.

## Result

No product defect found.

## Assertions

- Uploaded fixture media `upload_0425979479d9_alias_source.wav` was visible in the media bin with derived original name `alias_source.wav`.
- Visible Rename changed the row to `Media Alias QA`; API entry exact:
  - `name`: `Media Alias QA`
  - `file_name`: `upload_0425979479d9_alias_source.wav`
  - `path`: `/home/ubuntu/repos/OpenACE/data/uploads/upload_0425979479d9_alias_source.wav`
- Source identity remained unchanged: same `file_name`, `path`, SHA-256, and inode.
- Search for `Media Alias` found the aliased row.
- Reload persistence passed: `Media Alias QA` remained visible.
- SSE propagation passed: an external patch to `SSE Alias QA` appeared in the open browser without another reload.
- Visible `Add at playhead` created exactly one arrangement use:
  - track: `Audio — SSE Alias QA`
  - type: `audio`
  - clip label: `SSE Alias QA`
  - start/duration: `0 / 1920`
- Blank Rename restored exact derived original `alias_source.wav` and removed `display_name` from the API entry.
- A 121-character rename through the visible Rename control was rejected with actionable error: `media display name must be 120 characters or fewer`; the original name remained unchanged.
- Tags/folders regression passed:
  - tags exact `['aliasqa', 'regression']`
  - folders exact `['QAFolder']`
  - chips visible, folder filter option visible, folder filtering and tag search found the row
  - tags/folders persisted after reload
- Delete protection passed while the arrangement clip existed: actionable error exact `media file is used by arrangement clips in 1 project(s); remove those clips before deleting it`; file and row remained.
- After removing the test arrangement use, visible Delete removed the row/file/API entry and removed the media metadata key.
- CLI shared-metadata regression passed: `openace-tool rename-media ... "CLI Alias QA"` produced API/browser-visible `CLI Alias QA` with unchanged `file_name/path`; blank CLI rename restored `cli_alias_source.wav`.
- Final reload runtime was clean: console `[]`, failed responses `[]`, layout exact `1280/1280/1280`; backend log scan clean.

## Harness note

The first direct CLI attempt used non-existent executable `.venv/bin/openace`; the actual installed CLI is `.venv/bin/openace-tool`. The corrected command passed. This was a harness mistake, not a product defect.

## Artifacts

- Recording: `/home/ubuntu/screencasts/media-display-alias-qa/media-display-alias-qa-edited.mp4`
- Key screenshots in this directory:
  - `01_original_media_row.png`
  - `02_alias_after_reload.png`
  - `03_alias_placed_track.png`
  - `04_blank_restored_original.png`
  - `05_overlong_validation.png`
  - `06_tags_folder_filter.png`
  - `07_organization_after_reload.png`
  - `08_delete_protected_in_use.png`
  - `09_media_deleted_cleanup.png`
  - `10_cli_alias_sse_visible.png`
  - `11_final_runtime.png`
