# FX Library browser QA report

Automated production-browser QA passed in system Chrome against the production frontend/backend with an isolated data directory.

Verified exactly:

- FX Library modal opens from `+ Insert` inside the viewport at normal and narrow widths; final narrow overflow assertions require `clientWidth == scrollWidth` for modal/results.
- Vendor/count sidebar shows six OpenACE built-ins and four OpenACE-authored premade chains; All/Likes/Recent/FX Chain tabs, search/no-match state, and category filtering behave correctly.
- Likes for EQ3/Little Reverb persist across close/reopen/page reload. Recent ordering after inserting Limiter then De-Esser is exact and persisted backend-side.
- Built-in insertion appends real editable effects. `Vocal Cleanup` appends exact ordered chain `De-Esser, Little Comp, EQ 3` after existing inserts with fresh IDs.
- Track/master applications are independent object graphs with disjoint IDs; bypassing master does not bypass the track chain.
- Rapid consecutive insert/chain operations create distinct undo steps keyed by ordered effect identity while continuous parameter gestures still coalesce; chain application is undoable/redoable and reload preserves the final chain.
- Right-click Save FX Chain validates an empty name, saves the two selected master inserts in order, and makes the user chain available in the FX Chain tab.
- Applying the user chain appends exact ordered deep copies with fresh ids. Inline rename persists across reload. Two-step delete removes only the preset; already-applied project effects remain.
- Zero browser console errors and zero failed network responses.

Evidence files:

- `01_fx_library_all.png` — library overview/counts/cards
- `02_likes_filter.png` — persisted likes filter
- `03_recent_order.png` — exact recent ordering
- `04_premade_chain_applied.png` — premade chain applied to track
- `05_save_fx_chain_dialog.png` — Save FX Chain dialog
- `06_user_chain_library.png` — renamed user chain in library
- `07_narrow_layout.png` — narrow viewport layout
- `results.json` — machine-readable pass summary

Truth boundaries: premade chains are OpenACE-authored starting points, not copied ACE proprietary presets. Applying a chain appends at the end because ACE documentation does not specify insertion position. Type filtering of built-ins is an explicit OpenACE extension; third-party VST3/AU hosting remains absent rather than faked.
