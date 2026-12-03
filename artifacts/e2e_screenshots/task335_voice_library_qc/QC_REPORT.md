# Task335 voice-library QC

## Verdict

All original functional/API/persistence/render checks passed. **TASK335-QC1 is fixed/materially improved**, and **TASK335-QC2 is fixed** in the final narrow delta. No defects remain in the tested task335 scope.

Fixture mode validates orchestration/UI behavior only, not real model quality.

## Defect history / resolution

- **TASK335-QC1 (medium, visual/usability) — fixed.** Original measurement: fixed 210px popover, first card height 202.7px, only **13px** visible. Compact-chrome measurement after fix: 240px popover, first card starts 111px inside it, and the first compact card is fully visible.
- **TASK335-QC2 (medium, truthfulness/UX) — fixed.** Previously compact cards said `Apache-2.0 demo · info for full provenance`, but expanded info omitted the full license. Final delta verifies both trim and premade expanded info contain the exact visible line: `SoulX-Singer example prompt · Apache-2.0 · open demo reference, not an ACE Studio voice`.

## Original assertions

- `library_layout_usable`: passed functionally, with original TASK335-QC1 visibility defect
- `search_truthful`: passed
- `language_quality_truthful`: passed
- `info_lineage_truthful`: passed
- `likes_recorded_visible`: passed
- `successful_paths_record_recent_order`: passed
- `arming_and_invalid_do_not_record_recent`: passed
- `placement_assignment_unison_regression`: passed
- `stale_deleted_voice_pruned`: passed
- `api_cli_mcp_atoms_truthful`: passed
- `fixture_render_regression`: passed
- `state_file_atomic_no_tmp`: passed
- `likes_recent_persist_backend_restart`: passed
- `final_console_network_health`: passed

## TASK335-QC1 compact-layout delta assertions

- First-card visibility normal/narrow: passed — first compact card fully visible.
- Compact one-row tabs with truthful tooltips: passed.
- Tab/search/filter/like/recent regression: passed.
- Horizontal overflow/console/network health: passed.

## TASK335-QC2 license delta assertions

- `trim_info_exact_license_visible`: passed — exact full license visible in expanded trim-card info.
- `premade_info_exact_license_visible`: passed — exact full license visible in expanded premade-card info.
- `compact_first_card_still_fully_visible_normal`: passed — **73.78/73.78px** visible.
- `compact_first_card_still_fully_visible_narrow`: passed — **73.78/73.78px** visible.
- `no_horizontal_overflow_compact_or_expanded`: passed — document overflow 0; license element width/scrollWidth both 119px; popover remains `overflow-x:hidden`.
- `tabs_search_filters_likes_recent_healthy`: passed — Demo 2, User 1, Likes 2, Recent ordered trim/English/Mandarin; Apache search matches 3; zh/en/clean/warning filters truthful in current populated state.
- `console_network_clean`: passed — no console errors, page errors, bad responses, or request failures.

## Key quantitative evidence

- Original defect: first card 13px visible of 202.7px in a 210px popover.
- Final compact state: first card 73.78px visible of 73.78px in a 240px popover at normal and narrow widths.
- Expanded license line wraps cleanly at width 119px, height 43.19px, with scrollWidth equal to clientWidth.
- Expanded cards are intentionally taller and scroll within the popover; compact initial visibility is unaffected.

## Artifacts

- `task335_results.json` — full original evidence plus merged delta evidence.
- `task335_delta_results.json` — TASK335-QC1 compact-layout delta results.
- `task335_qc2_results.json` — final license-line delta results.
- `task335_qc2_raw.json` — raw browser measurements/interactions.
- `quantitative_voice_library_evidence.json` — extracted quantitative evidence including both deltas.
- Original screenshots `01`–`11`.
- Compact-layout delta screenshots: `delta_01`–`delta_06`.
- License delta screenshots: `qc2_01_initial_compact.png`, `qc2_02_trim_expanded_license_crop.png`, `qc2_03_premade_expanded_license_crop.png`, `qc2_04_narrow_compact.png`.
