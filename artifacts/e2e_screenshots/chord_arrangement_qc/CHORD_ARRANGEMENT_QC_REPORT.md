# Chord arrangement QC

All functional operations passed: grid-snapped move, loop/chord preservation, overlap move constraint, copy/paste/duplicate/delete, fresh deep IDs, delete/paste undo-redo, reload persistence, wide/narrow layout, and console/network health.

## Minor actionable defect
Failed overlap paste leaves the context menu open at the impossible location while showing the overlap error, creating a stale overlapping UI state. See `08_overlap_error_menu_crop.png`.
