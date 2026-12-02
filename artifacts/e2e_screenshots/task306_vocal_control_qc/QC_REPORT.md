# Task306 clip-local Vocal Control ownership QC

## Defects first

### TASK306-D1 — AutomationLane canvas is stale immediately after switching vocal clips (medium)

After drawing clip1 automation, double-clicking the independent empty second clip opened the correct clip2 note editor, but the Dynamic automation canvas initially still painted clip1's points. Backend `clip_two.automation` was genuinely empty, so this is a visible stale-canvas defect rather than duplicated ownership. Toggling Pitch then Dynamic forced a redraw and correctly showed `AUTO`/empty. Evidence: `16_clip2_editor_empty_automation.png` versus `20_clip2_dynamic_after_tab_redraw.png`. The AutomationLane draw effect appears to omit `props.clipId` from its dependency invalidation.

## Environment / cache-busting

- Rebuilt production frontend successfully with `npm run build` before testing.
- Restarted fixture backend cleanly by exact PID; task306 server PID `616273`, port `9052`, fresh data dir.
- Loaded project `project_c21ff593b716` with a unique cache-busting query string.

## Passed assertions

- Drew Dynamic and Pitch automation inside clip1 through the visible AutomationLane brush. Initial backend ownership was exactly 11 pitch + 11 dynamic points in `clip_one.automation`, ticks `480..720` step `24`.
- Legacy/orphan seeded points outside all clips remained track-level at dynamic tick `3000` and pitch tick `3120`; they did not migrate into clips.
- Immediate, post-autosave, and post-reload backend states matched exactly. Dynamic and pitch points remained visible in the editor; final reload pitch evidence is `21_clip1_pitch_visible_after_final_reload.png`.
- Legacy migration scratch test passed: a track-level dynamic point at tick `480` inside a clip migrated into that clip on save, while an outside point at `1200` remained track-level.
- Clip2 backend automation remained empty; editing clip1 did not duplicate points into clip2.
- Whole-clip horizontal drag by +240 ticks moved shell `240+840 -> 480+840`, note `480+240 -> 720+240`, and every clip-owned pitch/dynamic point `480..720 -> 720..960`. Redo and reload matched exactly.
- A clean repeated drag verified Ctrl+Z/Ctrl+Shift+Z exact shell/note/automation restoration. The first scripted undo probe was inconclusive because the preceding harness crashed after mutation; the clean retry passed exactly.
- Deactivating clip1 preserved all 11 pitch + 11 dynamic clip-owned points. Effective active automation dropped from 12+12 total points (including one orphan per lane) to exactly the one orphan per lane. Render input hash changed `4bf3074b3f9d257b -> 3ba524017f003828` and reactivation restored `4bf3074b3f9d257b` exactly.
- Split at tick 600 produced `clip_one 240+360` and fresh shell `vocalclip_dec46f1a67a2 600+480`. Pitch/dynamic points `480,504,528,552,576` stayed in clip1; points `600,624,648,672,696,720` moved with the copied automation into the fresh shell. No point remained outside its owning shell.
- The crossing note split truthfully: left `480+120` lyric `啊` in clip1; right `600+120` lyric `-` in the fresh shell.
- 1400px visual inspection showed truthful arrangement shells/editor state. 1100px document overflow was `0`.
- No application console errors and no network 4xx/5xx responses were captured during final visible flows. No intentional rejection test was part of this task, so there was no expected-error caveat.

## Coverage boundary

Resize-specific automation filtering was not separately exercised; the destructive filtering path was covered through split. Backend effective-state/hash inspection was used instead of an audio render, as permitted.

## Key artifacts

- Recording: `/home/ubuntu/screencasts/task306-vocal-control-qc/task306-vocal-control-qc-edited.mp4`
- Machine-readable results: `results.json`
- Ownership/draw evidence: `03_pitch_drawn.png`, `05_after_reload.png`, `21_clip1_pitch_visible_after_final_reload.png`
- Defect evidence: `16_clip2_editor_empty_automation.png`, `20_clip2_dynamic_after_tab_redraw.png`
- Movement evidence: `06_clip1_moved.png`, `08_move_redo.png`, `09_move_reloaded.png`
- Disable/reactivate evidence: `11_clip1_deactivated.png`, `13_clip1_reactivated.png`
- Split evidence: `15_after_split.png`
- Narrow layout: `18_final_1100.png`

---

# Focused retest after TASK306-D1 fix

## Retest defects first

### TASK306-D2 — Track-owned volume automation is invisible while a vocal clip editor is open (medium)

The backend ownership fix works: a volume point drawn while clip1 was open persisted in `track.automation.volume` and not in any `clip.automation.volume` after save/reload. However the AutomationLane still reads volume/pan from the open clip before falling back to track automation. As a result, the track-owned volume point is not painted immediately or after reload; the lane incorrectly shows `AUTO`. Evidence: `retest05_volume_drawn_clip_open.png` and `retest06_volume_after_reload.png`. The likely incomplete fix is `pointsFor()` still preferring `clip.automation[key]` for every lane instead of using the lane-aware track/clip source.

## Retest setup validity note

The first retest server restart was invalid: the shell captured/killed a wrapper/non-listener PID and port `9052` remained on the stale backend, so its volume result was discarded. I corrected this by killing the exact listening PID and restarting the backend; valid listener PID was `641815`. Browser cache was explicitly cleared/disabled through CDP in addition to the unique project query string.

## Retest passed assertions

- Original TASK306-D1 reproduction now passes. Clip1 Dynamic points were present on first paint (`bright-pixel probe 148`), empty clip2 had zero stale bright points at first paint and after settling, and switching back to clip1 restored the same first-paint point evidence (`148`).
- Screenshots confirm empty clip2 first paint: `retest02_clip2_empty_first_paint.png`.
- Volume ownership passes backend verification after save and reload: `track_volume=1`, `clip_volume=0`, `track_pan=0`, `clip_pan=0`; persisted point tick `576`.
- 1100px overflow remained `0`.
- Console errors: `0`; network 4xx/5xx: `0`.

## Retest artifacts

- Valid recording: `/home/ubuntu/screencasts/task306-vocal-control-retest-valid/task306-vocal-control-retest-valid-edited.mp4`
- Machine-readable retest results: `retest_results.json`
- Key retest screenshots: `retest01_clip1_dynamic_first_paint.png` through `retest07_layout_1100.png`

---

# Retest2 — TASK306-D2 volume/pan read-path fix

## Defects first

None found in this focused retest.

## Setup

- Production frontend rebuilt successfully.
- Backend restarted by exact listener PID `643742`; pidfile and listener matched.
- Browser cache cleared/disabled through CDP and project loaded with cache-busting query.
- Existing volume/pan fixture state was reset before drawing.

## Passed assertions

- Dynamic regression remained fixed: clip1 first paint bright probe `148`; empty clip2 first paint `0`; switching back to clip1 restored `148`.
- Volume drawn while clip1 was open was visible immediately (`bright=30`) and after reload (`bright=30`), not `AUTO`.
- Volume backend ownership after save/reload: `track_volume=1`, `clip_volume=0`; persisted tick `576`.
- Quick pan check passed: visible immediately (`bright=30`), backend `track_pan=1`, `clip_pan=0`; persisted tick `576`.
- Console errors `0`; network 4xx/5xx `0`.

## Retest2 artifacts

- Recording: `/home/ubuntu/screencasts/task306-vocal-control-retest2/task306-vocal-control-retest2-edited.mp4`
- Results: `retest2_results.json`
- Screenshots: `retest2_01_clip1_dynamic.png` through `retest2_06_pan_immediate.png`

---

# Final targeted post-fix smoke QC

## Defects first

None found in this final targeted smoke.

## Setup

- Production frontend rebuilt successfully.
- Backend restarted by exact matching listener PID `688967`.
- Browser cache cleared/disabled through CDP and project loaded with cache-busting query.
- Existing durable split vocal clips and automation fixture reused.

## Passed assertions

- Vocal clip editor opened visibly with no production runtime `Cannot access ... before initialization` crash, no page errors, and no console errors.
- Lane switching sanity passed with visible automation in Pitch (`148`), Dynamic (`148`), Volume (`30`), and Pan (`30`) bright-pixel probes.
- Clip-local pitch/dynamic ownership survived reload: 22 total clip-owned performance points remained distributed across the split shells; track-level performance ownership remained only the intentional orphan points (`pitch_cents` tick `3120`, `dynamic` tick `3000`).
- Volume/Pan survived reload as visible track-level mix controls: `track.volume=[576]`, `track.pan=[576]`, zero clip-owned volume/pan points.
- Basic whole-clip movement left by 120 ticks exactly shifted clip1 shell/note/performance automation; Ctrl+Z restored exact state; reload matched the pre-move state exactly.
- Network 4xx/5xx count `0`.

## Final smoke artifacts

- Recording: `/home/ubuntu/screencasts/task306-final-smoke/task306-final-smoke-edited.mp4`
- Results: `final_smoke_results.json`
- Screenshots: `final01_clip_editor_open.png` through `final05_after_reload.png`
