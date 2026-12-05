# Little De-Esser QA Report — task 220

Tested current uncommitted production build in visible Chrome using a generated 40s fixture containing simultaneous low (`220Hz`) and sibilant/high (`6.2kHz`) sustained content, plus fake-microphone input monitoring. No product code modified. Fixed ratio/attack/release/knee were treated as documented OpenACE internals.

## Confirmed defect

**De-Esser threshold line is bound to the Little Compressor fallback, not `little_deesser.threshold_db`.** With project threshold exactly `-42.0dB`, the visible line/label still showed `-18.0` at the fallback position (line measured `28.2%` from lane top, consistent with `-18dB`, not `-42dB`). A real small drag starting on that visible line ended with backend threshold `-23.0dB` rather than a small movement from `-42dB`. Evidence: `focused_results.json`, `09_visual_line_drag_jump.png`, `zoom_visual_line_drag_jump.png`. This is a real user-facing threshold-editing defect.

## Passed coverage

- PASS — inactive before playback: input `-∞`, GR `-0.0dB`.
- PASS — initial threshold drag/frequency/listen edit: drag produced backend threshold exactly `-36`; frequency `5000Hz`; listen `true` persisted in JSON.
- PASS — isolated frequency undo/redo: `5000 ↔ 7000`; reload persisted desired exact state threshold `-36`, frequency `5000`, listen `false`.
- PASS — reorder: exact chain `eq3 → little_deesser → little_reverb`.
- PASS — layout: no overflow normal/narrow; lanes `24px`; frequency slider `92.55px` normal and `77.83px` narrow, visually usable.
- PASS — playback graph at threshold `-36`, frequency `5000`: lowpass `5000Hz Q0.7071`, highpass `5000Hz Q0.7071`, compressor threshold `-36`, ratio `6`, attack `0.002s`, release `0.08s`, knee `6`; normal routing gains exactly low `1`, listen `0`, compressed `1`.
- PASS — high-band monitor during loud high content: input `-7.0dB`, GR `-22.0dB`; node reduction `-21.95dB`.
- PASS — listen routing corrected focused probe: normal gain triple `[1,0,1]`, listen gain triple `[0,1,0]`; compressor exact ratio/attack/release/knee.
- PASS — bypass/deactivate/re-enable on long fixture: bypass/deactivate inactive `-∞ / -0.0dB`; unbypass and reactivate restored live high-band input/reduction.
- PASS — delete removed monitor.
- PASS — input-monitor chain: exact crossover/compressor/routing graph present for default `-30/6000` De-Esser.
- PASS — master independence: two compressor nodes; crossover frequencies included `5000/8000Hz`; thresholds included `-42/-20dB`.
- PASS — backend export quantitative high-tone attenuation: bypassed 6.2kHz amplitude `0.110612`, active `0.076732`, attenuation `-3.176dB`.
- PASS — console/network clean in completed passes.

## Harness corrections

Initial listen/unbypass false negatives were caused by the original 15s fixture ending during the long interaction sequence and by init-script ordering of compressor instrumentation. Focused retests used a 40s fixture and independent compressor instrumentation; corrected tests passed. These were not product defects.

## Artifacts

- Recording: `/home/ubuntu/screencasts/little-deesser-qa-full/little-deesser-qa-full-edited.mp4` (plus earlier incomplete `/home/ubuntu/screencasts/little-deesser-qa/little-deesser-qa-edited.mp4`)
- Main results: `artifacts/e2e_screenshots/little_deesser_qa/results_full.json`
- Focused results: `artifacts/e2e_screenshots/little_deesser_qa/focused_results.json`
- Listen routing proof: `artifacts/e2e_screenshots/little_deesser_qa/listen_probe_results.json`
- Export comparison: `export_bypassed.wav`, `export_active.wav`
- Key screenshots: `01_added_inactive.png`, `02_layout_normal.png`, `03_layout_narrow.png`, `04_playback_graph_meter.png`, `09_visual_line_drag_jump.png`, `zoom_visual_line_drag_jump.png`, `12_listen_probe_corrected.png`
