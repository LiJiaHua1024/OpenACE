# Task312 audio editor dock QC

Result: no confirmed defects.

## Evidence summary

- Bottom marker-line toggle opened the audio editor for `ref-a`.
- The editor is genuinely docked: arrangement height shrank `614 → 376`, dock height `238`, editor `x=206,width=902` exactly matching center workspace, editor begins below arrangement, and no overlap was visible.
- Header Close emptied the dock and restored arrangement height exactly to `614`.
- Bottom toggle and Shift+Tab both closed/reopened the same editor.
- Double-click opened the explicitly clicked audio clip.
- Static seek switched marker-line clips. Explicit double-click winner behavior passed: with the marker at 0, explicit `ref-b` stayed active while playback moved inside `ref-a`; an unambiguous later static seek inside `ref-a` switched back to `ref-a`.
- Reload behavior passed: no stale/duplicate editor or layout leak; arrangement re-expanded; double-click reopened the editor.
- Real waveform rendered with 180 peaks. Editing Gain to `3 dB` persisted to backend for `ref-a`.
- Warp button and warp-mode select were visible and hit-testable/clickable.
- Narrow 800px layout passed: editor stayed center-workspace-docked (`x=176,width=356`), internal vertical scrolling exposed warp controls, hit-test reached `Warp off`, and document overflow was zero.
- Wide 1400px layout passed with zero overflow.
- Console errors, page errors, and network 4xx/5xx were zero.

Harness note: an initial shallow ruler click at x70/tick~26 after stopping playback did not switch the explicit winner. A clearer x200/tick~582 static seek did switch correctly. Because x70 is only 6px inside the ruler and no position/effect evidence proved the click constituted a new seek, this was treated as an ambiguous harness interaction rather than a defect. The confirmed x200 repro is preserved in `07_seek_back_to_refa_repro.png`.

## Key artifacts

- `results.json`
- `01_audio_editor_docked.png`
- `02_seek_switching_explicit_winner.png`
- `03_reloaded_reopened_editor.png`
- `04_editor_gain_waveform_warp_controls.png`
- `05_narrow_dock.png`
- `06_wide_dock.png`
- `07_seek_back_to_refa_repro.png`
- `08_narrow_warp_control_visible.png`
