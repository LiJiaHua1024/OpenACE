# Warp Marker Snap/Selection QA

Real-browser focused QA at non-grid arrangement start `100` ticks.

## Defect / red flag

- Interior marker drag did not snap in one clear case: final target `2.083333s` means absolute `2100` ticks, exactly halfway between 120-tick grid positions (`-60` ticks from the expected upward snap and `+60` from downward). Endpoint snapping did work exactly, so snapping is inconsistent/possibly bypassed or clamped for this interior drag. Needs investigation with non-midpoint instrumentation.

## Passing evidence

- Ctrl+drag produced unsnapped target `2.203680s`, clearly not grid-aligned.
- Endpoint drag snapped exactly to grid (error ~0 ticks).
- Click selection showed one gold marker; Ctrl-click toggle showed two; Shift range showed two using latest anchor semantics.
- Delete removed two selected interior markers in one render (`5→3`), endpoints protected.
- One Undo restored all five markers.
- Reload preserved five markers; playback started without watchdog.
- Console/network clean.

## Untested / incomplete

Neighbor constraint exhaustive cases, single-marker slide snapping, zoomed drag quantitative correctness, input-focus interference, and nonzero unwound source-offset crop regression were not fully covered in this short run.
