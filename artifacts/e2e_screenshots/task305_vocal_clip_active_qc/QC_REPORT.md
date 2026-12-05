# Task305 vocal clip activate/deactivate QC

Result: core behavior PASS; one low-severity console-noise finding.

Visible production-browser QC on port `9050`, project `project_dc3e43eaa26c`, two separated durable clips/notes: clip1 `240+840`/note1 `480+480`; clip2 `1680+960`/note2 `1920+480`; one breath at `1800` inside clip2.

## Passing evidence

- Context-menu Deactivate on clip2 set backend `disabled=true`; both notes/lyrics and the breath remained stored unchanged. Clip2 visibly grayed.
- Reopening the menu showed `Activate clip`.
- Ctrl+Z restored exact enabled clip state; Ctrl+Shift+Z restored exact disabled state; reload preserved redo state.
- Initial fixture render completed; measured RMS was `0.21717` in both note regions (`0.5–1.0s`, `2.0–2.5s`).
- After clip2 deactivation, current input fingerprint changed `f2e6f1b0e11877ae -> 44a17220d5d05710` while the old render fingerprint/path remained; stale warning was visible.
- Script-only model/fingerprint probe: active notes `2 -> 1`; active breaths `1 -> 0`, confirming disabled-span breath exclusion.
- Disabled-state fixture render completed; measured RMS note1 `0.21717`, note2 exactly `0.0`. Note data remained present.
- Reactivate restored original enabled state/fingerprint `f2e6f1b0e11877ae`; stale warning appeared against disabled-only render; re-render restored RMS `0.21717` in both note regions.
- With both clips disabled through real menus, render job failed loudly: `vocal render requires at least one note in an active vocal clip`; failure is visible in Render jobs and no output path was produced. Notes remained stored.
- No overlap/membership mutation occurred.
- 1100px menu was fully within viewport; document overflow `0`; 1400/1100 visual quality acceptable.

## Finding

- Low-severity console noise: in normal stale-render state the frontend automatically requests `rendered-f0`; backend intentionally answers `409 Conflict`, causing Chrome to log `Failed to load resource: ... 409`. Example repro: render both clips, deactivate clip2, reload or revisit the vocal track. This does not corrupt state and appears semantically intentional, but it violates a strict zero-console-error expectation.

Evidence: `results.json`, screenshots `00_initial.png` through `09_menu_1100.png` plus `08b_all_disabled_failure_visible.png`; recording `/home/ubuntu/screencasts/task305-vocal-active-qc/task305-vocal-active-qc-edited.mp4`.
