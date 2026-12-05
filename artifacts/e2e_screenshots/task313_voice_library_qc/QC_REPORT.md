# Task313 Voice Library QC

Result: **no confirmed defects**.

Environment: rebuilt production frontend, fresh fixture backend on port 9061, cache-busted visible Chrome/CDP browser, fresh project with vocal, MIDI, and audio lanes plus persistent local reference voices.

## Verified behavior

- `Voices` opens an in-flow Voice Library popover listing persistent local zero-shot voices. The popover stays inside the track-list column and does not overlap the arrangement canvas.
- With the popover open, creating `Cora` externally through `/api/voices` live-refreshed the open list from 2 to 3 cards through SSE without reload.
- Dragging `Aria` onto empty arrangement canvas created a new vocal track named `Aria`, assigned the correct `voice_id` and `reference_voice_path`, and created exactly one durable vocal clip at `start_ticks=1920`, `duration_ticks=1920`.
- Dragging `Bella` onto the existing vocal lane assigned Bella and created a durable one-bar clip. A corrected non-overlapping snap probe at x=736 created exactly `start_ticks=2880`, `duration_ticks=1920`.
- Dragging `Cora` onto the vocal track header replaced the voice without creating another clip.
- Repeating a colliding lane drop produced the loud overlap error and left backend tracks exactly unchanged.
- Drops on MIDI and audio lanes produced the loud typed-lane rejection and left backend tracks exactly unchanged.
- Ctrl+Z reverted the header replacement; Ctrl+Y restored it. A separate lane-created clip probe was also removed by undo.
- After reload, the created track, clip placement, and replaced voice assignment persisted.
- Narrow 800px layout: popover remains in-flow and hit-testable, document overflow `0`.
- Wide 1400px layout: popover remains clear of canvas, document overflow `0`.
- Console errors, page errors, and network 4xx/5xx observed during instrumented flows: zero.

## Harness note

An intermediate probe expected tick 480 at x=200; that coordinate actually snaps to tick 600 under the current musical grid, so the first exact-lane assertion was a harness coordinate mistake rather than an implementation defect. A corrected non-overlapping x=736 probe verified exact snapped placement at tick 2880.

## Artifacts

- `01_voice_library_open_live_refresh.png`
- `02_empty_canvas_created_exact_clip.png`
- `03_vocal_lane_created_clip.png`
- `04_header_voice_replaced_no_new_clip.png`
- `05_collision_and_lane_rejections.png`
- `06_undo_redo_voice_assignment.png`
- `07_reload_persistence.png`
- `08_lane_exact_snap_corrected_probe.png`
- `09_narrow_popover_in_flow.png`
- `10_wide_popover_final.png`
- `contact_sheet.png`
- `stage1_live_refresh.json`
- `stage2_drop_flows.json`
- `stage3_snap_layout_health.json`
- `stage3c_lane_exact_snap.json`
