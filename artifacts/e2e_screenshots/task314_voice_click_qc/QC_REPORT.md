# Task314 voice click placement QC

Result: no confirmed defects.

Verified in visible production browser with rebuilt frontend, fresh backend, vocal/MIDI/audio lanes, and persistent local voices:

- Clicking a voice card arms placement with visible `.armed` highlight, placement hint, and effective `copy` cursor over the arrangement canvas.
- Vocal lane click created exact clip `start=2400,duration=1920`, assigned Aria, and disarmed.
- Typed MIDI/audio lane click and overlap click were loud no-ops, left backend unchanged, and remained armed.
- Escape cancelled without mutation; closing library also cleared armed state.
- Vocal track `V` affordance reopened library.
- Empty-canvas click created new Bella vocal track with correct voice fields and exact clip `start=3240,duration=1920`.
- Drag regression remained intact: lane drag created exact clip `start=0,duration=1920` and assigned Aria.
- Undo removed and redo restored the drag-created clip; reload persisted all expected tracks/clips/assignments.
- Narrow 800px popover remained in-flow/usable with zero document overflow.
- Console errors, page errors, network 4xx/5xx: zero.

Harness note: an initial parent-element cursor read returned `auto`; the implementation correctly applies `cursor: copy` to the arrangement canvas itself, confirmed by computed style. Not a defect.
