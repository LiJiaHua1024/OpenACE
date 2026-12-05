# Task308 disabled vocal clip score export QC

## Defects first

No confirmed implementation defects found in the valid final QC run.

Harness note: an initial arrangement-drag probe used the wrong interaction/location and destructively mutated the fixture instead of making a score selection. That recording/results run was discarded. The valid final evidence uses a clean project `project_01af907dd451` and a playback-loop score range chosen through the visible Export panel.

## Passed assertions

- Visible Export panel flow passed: selected `Playback loop range` for loop ticks `240–1440`, clicked the visible `UFDATA` export button, and downloaded the real file.
- UI range export URL correctly included `start_ticks=240&end_ticks=1440`.
- Downloaded range UFDATA contained only active lyric `啊`; disabled lyric `呜` was absent.
- Range slicing shifted the active note truthfully to `(tickOn=240, tickOff=480, key=72)`.
- Active clip-local pitch automation was flattened into the sliced export without duplication: pitch ticks `[0,240,360]`, values `[1.5,1.5,2.2]`. The extra tick `0` is the documented boundary value preserving the active automation value at the slice start. Disabled pitch value `4.0` was absent.
- Direct full-project UFDATA contained only active lyric `啊` at tick `480`; pitch ticks `[480,600]`, values `[1.5,2.2]`.
- Direct range UFDATA matched the UI range semantics.
- Merged UFDATA contained only active lyric `啊`; merged pitch is intentionally omitted by the exporter.
- Direct full MID probe passed: exactly one lyric/note-on pair for the active note; no disabled lyric/note. Range MID had lyric at tick `240` and note-on at zero-based slice time `0`.
- Direct full LRC contained `[00:00.50]啊` and no `呜`.
- Direct USTX/SVP/VPR probes contained active lyric `啊` and no disabled lyric `呜`.
- Reload persistence passed in backend state: `clip_active.disabled=false`, `clip_disabled.disabled=true`, both stored notes/lyrics remained in project data.
- 1100px visual inspection passed: disabled clip visibly darker, layout usable, document overflow `0`.
- Console errors `0`, page errors `0`, network 4xx/5xx `0`.

## Artifacts

- Valid recording: `/home/ubuntu/screencasts/task308-score-export-valid/task308-score-export-valid-edited.mp4`
- UI-downloaded range UFDATA: `ui_range.ufdata`
- Direct exports: `full.ufdata`, `merged.ufdata`, `range_direct.ufdata`, `full.mid`, `range.mid`, `full.lrc`, `full.ustx`, `full.svp`, `full.vpr`
- Results: `results.json`, `format_probe_results.json`
- Screenshots: `00_initial.png` through `04_layout_1100.png`
