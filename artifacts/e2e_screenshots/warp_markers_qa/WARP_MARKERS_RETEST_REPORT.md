# Warp Markers Retest Report

## Verdict

The two previously reported blockers are fixed: the server endpoint no longer 500s, and trim-off/reset/re-enable recovery now works end-to-end. Most of the browser workflow passes with quantitative audio evidence. **One residual product defect remains:** a single click on an off-center warp marker can still commit a tiny unintended drag and re-render instead of being a no-op.

## Remaining defect — off-center no-op marker click still commits/renders

Repro:

1. Create a warp marker at source `2.0s`, target exactly `3.0s` (75% position in a 4s clip).
2. Single-click the visible marker once without dragging.

Observed:

- Exactly one warp POST was sent.
- The clip path changed and a new `warp` processing-history entry was committed.
- Target changed from `3.0` to `2.9971181556195967` even though the gesture was a click with no intentional drag.

Exact processing-history evidence:

```text
before click:  source 2, target 3
after click:   source 2, target 2.9971181556195967
```

This means the no-op guard is not reliable away from the exact waveform midpoint and can still defeat the double-click-delete race fix at off-center positions. At midpoint, the later double-click delete did produce exactly one POST total, so the race fix works there; the residual problem is positional/subpixel drift.

Evidence: `warp_retest_stage2_results.json`, `warp_retest_summary.json`.

## Passing browser evidence

### Toggle/add/drag/render

- Fresh 4-second impulse clip opened in the dedicated editor.
- Warp toggle no longer 500s. It activated endpoint markers `0→0` and `4→4` while keeping the original path for the initial identity state.
- Double-click at waveform midpoint added interior marker `2→2` and rendered a proxy.
- Real drag moved the interior marker to source `2.0s` → target `3.0s`.
- Dragged state:
  - `warp_active=true`
  - path became `clipproc_9a75ce151af4_warp.wav`
  - `warp_source.path` remained the original upload
  - duration stayed exactly `3840` ticks / `96000` samples / `4.0s`
  - source media SHA remained unchanged.
- Measured impulse timing:
  - original `[1.002, 2.002, 3.002]`
  - warped `[1.495958, 3.017167, 3.514958]`
  - expected approximately `[1.5, 3.0, 3.5]`

### Undo/redo, reload, playback

- Undo restored the pre-drag identity marker `2→2` and pre-drag proxy `clipproc_1928d4b153b7_warp.wav`.
- Redo restored target `3.0` and dragged proxy `clipproc_9a75ce151af4_warp.wav`.
- Reload preserved exact path, marker list, active state, duration, and panel marker positions (`0%`, `75%`, `100%`).
- Playback started successfully; exact proxy basename `clipproc_9a75ce151af4_warp.wav` was fetched by the frontend media/playback pipeline.

### Bake blocking

- Reverse while warp active was blocked with the exact visible error:

```text
disable or reset non-destructive warp before baking another audio transform
```

- Clip path/history/markers remained unchanged.
- The resulting 422 console/resource entry is expected intentional validation evidence, not an unexpected runtime failure.

### Toggle off / re-enable

- Warp off restored exact original unwarped path.
- Notice shown: `Warp disabled; original unwarped media restored and markers preserved`.
- Custom interior marker target was preserved exactly across off/on (after the unintended no-op drift above, both states had `2.9971181556195967`).
- Re-enable without trim rendered a new fixed-duration warp proxy and preserved the same markers.

### Reset/delete

- Reset replaced custom markers with exact endpoint markers `0→0` and `4→4` and rendered an identity proxy.
- A fresh midpoint interior marker `2→2` was added.
- Double-clicking that midpoint marker deleted it and re-rendered exactly once; final state had only endpoint markers.
- Markers stayed inside the waveform/panel; no overflow or layout breakage.

### Trim-off/reset/re-enable recovery

- With warp off, ordinary arrangement trim shortened the clip exactly `3840→2880` ticks (`4→3s`); panel showed `3.000s`.
- Re-enable before reset correctly failed without mutation:

```text
the visible clip trim changed while warp was off; reset warp markers before re-enabling
```

- Reset while off now correctly:
  - set endpoint markers `0→0` and `3→3`
  - cleared stale `warp_source` (`null`)
- Re-enable after reset succeeded with no error and activated warp on the current 3-second unwarped reference.
- A new midpoint marker `1.5→1.5` was added and dragged to target `2.25`.
- Rebased warp output was exactly `2880` ticks / `72000` samples / `3.0s`.
- Measured impulses `[1.495958, 2.516417]`, matching expected approximately `[1.5, 2.5]`; the source impulse at 3s was correctly outside the trimmed segment.
- Final reload preserved exact path/markers/active state.

### CLI invalid endpoint regression

- Invalid first endpoint `source=0.1,target=0` exited nonzero with:

```text
the first warp marker must pin source 0s to target 0s
```

- Project SHA before/after was exactly unchanged.

### Runtime/layout

- No page errors.
- No unexpected backend ERROR/Traceback.
- Layout exact `1280/1280/1280`.
- Only intentional validation 422s were observed for bake-blocking/trim-validation probes.

## Artifact index

- `retest_01_panel_before_warp.png` through `retest_24_final_reload_recovery.png`
- `warp_retest_stage1_results.json`
- `warp_retest_stage2_results.json`
- `warp_retest_stage3_results.json`
- `warp_retest_summary.json`
- `warp_retest_cli_invalid_results.json`

## Focused no-op/drag retest addendum

No remaining defect was found in the focused residual-fix retest.

- Starting state was a valid active warp with off-center interior marker source `1.5s` → target `2.25s` in the fixed 3-second trimmed clip.
- Single click on that off-center marker: exactly `0` warp POSTs; path, target, markers, and history length all exactly unchanged.
- Double-click delete: exactly `1` warp POST and exactly `1` new history entry; interior marker removed, endpoints retained.
- Replacement midpoint marker was added, then deliberately dragged `173.5px` (far above 3px) from target `1.5` to `2.25`: exactly `1` POST/history entry, new proxy path, duration exactly `2880` ticks / `72000` samples / `3.0s`.
- Measured impulses after deliberate drag `[1.495958, 2.516417]`, matching expected approximately `[1.5, 2.5]`.
- Console/page errors/network failures empty; layout exact `1280/1280/1280`.

Evidence: `warp_noop_retest_results.json`, `noop_01_offcenter_marker_before_click.png` through `noop_05_deliberate_drag_warped.png`.
