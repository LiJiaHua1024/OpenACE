# Adaptive Grid Snap Fix Retest

Retest target: verify the fixed-7 integer-tick correction and complete the regressions left incomplete in the first adaptive-grid pass. Tested in visible Chrome through real mouse drags/clicks against the local backend; implementation was not modified.

## Verdict

No product defect was confirmed in this retest. The blocking fixed-7 fractional-tick/save failure is fixed in the tested flow, and the requested arrangement, warp, automation, tempo, piano, persistence, layout, console, and network checks passed.

## Evidence

| Test | Result | Exact evidence |
|---|---:|---|
| Fixed 7 note creation | PASS | raw click tick 1500 produced integer start **1518**, duration **69** (`round(480/7)=69`; `round(1500/69)*69=1518`) |
| Fixed 7 save correctness | PASS | all `PUT /api/projects/project_d71a8a444883` entries inspected in backend log were **200**; no fractional-tick validation error for this retest project |
| Piano move regression | PASS | note moved exactly `1518 → 1587` (+69) |
| Piano resize regression | PASS | duration resized exactly `69 → 138` (+69) |
| Arrangement move, fixed 7 | PASS | clip start exactly **69** after raw +80-tick drag |
| Arrangement trim, fixed 7 | PASS | `(start, offset, duration)` exactly `(138, 69, 7611)` |
| Arrangement move, snap off | PASS | raw +37-tick drag produced exact delta **+37** (`138 → 175`) |
| Arrangement trim, snap off | PASS | raw -41-tick edge drag produced exact duration delta **-41** (`7611 → 7570`) |
| Media drop, fixed 7 | PASS | raw target 1000 created clip at exactly **966** (`round(1000/69)*69`) |
| Media drop, snap off | PASS | exact-pixel target 1200 created clip at exactly **1200** |
| Warp marker snap, fixed 7 | PASS | interior target **4.2125s** mapped to absolute tick **5244**, exactly divisible by 69 relative to graph origin 1200 |
| Warp Ctrl bypass | PASS | Ctrl drag produced off-lattice target **4.29342485549133s** (mod 69 = 8.687861) |
| Warp snap-off | PASS | meaningful normal drag in snap-off remained off-lattice at absolute tick **5510** (mod 69 = 59), so no hidden division quantization |
| Automation existing-point drag | PASS | existing dynamic point moved `1000 → 1104`; **1104 is exactly 16×69** |
| Automation paste | PASS | copied segment pasted at playhead with exact relative positions: endpoints/interior points at **0, 207, 603, 690** matching selection-relative source positions |
| Tempo creation | PASS | raw exact-pixel tick 2400 created point at exactly **2415** (`35×69`) |
| Tempo numeric edit | PASS | input tick **2501** snapped exactly to **2484** (`36×69`); BPM edit **132.5** persisted exactly |
| Tempo paste | PASS | pasted point appeared at minimum/grid tick **69** with BPM **132.5** exactly |
| Reload/persistence | PASS | exact subset comparison of notes, clips, warp markers, automation, and tempo map was identical before/after reload |
| Grid persistence | PASS | localStorage/select state remained `fixed` + `7` after reload |
| Layout | PASS | arrangement, tempo, piano, and automation surfaces rendered with normal dimensions and no adaptive-grid visual pathology in inspected screenshots |
| Console/network | PASS | final reload/test capture had **zero console errors** and **zero failed network responses** |

## Harness notes

- The first snap-off arrangement trim attempt did not move because the clip end was outside the visible canvas at the initial zoom. The test was repeated after zooming out so the edge was actually grabbable; it then passed exactly. This was a harness coordinate issue, not a product failure.
- A snap-off media-drop probe at nominal tick 1300 created tick 1299 because HTML5 mouse coordinates quantized the fractional pixel position. A control target at exact integral-pixel tick 1200 passed exactly, so this was input quantization rather than hidden grid snapping.
- Older backend-log 500s belong to the pre-fix projects from the prior adaptive-grid run. The retest project (`project_d71a8a444883`) had no 500 save entries.

## Files

- Machine-readable results: `results_retest.json`
- Fixed-7 piano evidence: `retest_01_fixed7_piano.png`
- Arrangement fixed/snap-off evidence: `retest_02_arrangement_fixed7.png`, `retest_03_arrangement_snapoff.png`
- Media-drag evidence while held: `retest_04_fixed7_media_drag_held.png`, `retest_04_snapoff_media_drag_held.png`, final `retest_05_media_drop_final.png`
- Warp evidence: `retest_06_warp_snap.png`, `retest_07_warp_snapoff_drag_held.png`
- Automation evidence: `retest_08_automation_point_drag_held.png`, `retest_09_automation_selection.png`, `retest_10_automation_paste.png`
- Tempo evidence: `retest_11_tempo_paste_numeric.png`
- Reload/layout evidence: `retest_12_reload_layout.png`
