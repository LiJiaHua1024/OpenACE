# Little Reverb QA Report — task 219

Tested current uncommitted production build in visible Chrome using the loud sustained fixture tone and Chrome fake microphone. No product code modified. OpenACE impulse responses were evaluated as documented approximations only; no ACE proprietary-response fidelity was demanded.

## Result

All requested runtime checks passed. No confirmed product defect.

## Exact evidence

- PASS — preset arrows: focused UI+backend sequence exactly `room → hall → church → cinematic → room`, then previous returned `cinematic`; labels Hall/Church/Cinematic/Room matched.
- PASS — dry/wet persistence: set `65%`; undo returned `20%`; redo restored `65%`; reload persisted `65%`.
- PASS — ordered insert/reorder: UI reorder produced exact chain `eq3 → little_reverb → little_compressor`.
- PASS — layout: normal drawer `253px`, preset row `215px`, dry/wet slider `122.09px`; narrow drawer `203px`, preset row `165px`, slider `72.09px`; zero measured overflow at both widths.
- PASS — playback convolution graph: exactly one convolver for room, stereo IR `2` channels, duration `0.45s` (`19845` samples at `44.1kHz`); wet gain `0.65`, dry gain `0.35`, both merged.
- PASS — quantitative IR energy: room impulse nonzero samples `19844/19845`, RMS `0.16313`, late energy `51.6469`, peak `1`; hall impulse duration `1.6s`, nonzero `70520/70560`, RMS `0.11079`, late energy `8.2575`.
- PASS — preset rebuild: changing room→hall during playback rebuilt graph; new convolver duration `1.6s`, stereo, wet preserved `0.65`, dry `0.35`.
- PASS — wet=0 transparent topology: convolver still present but wet gain exactly `0`, dry gain exactly `1`.
- PASS — bypass/deactivate: bypass and deactivate each produced zero new convolver nodes after playback rebuild; unbypass/reactivate each restored one.
- PASS — input monitor: fake-microphone monitor chain included convolver with correct stereo IR topology.
- PASS — master independence: simultaneous playback produced exactly two convolvers with durations `[0.45, 4.2]s` and wet values `[0.30, 0.65]`, matching independent track room 65% and master cinematic 30%.
- PASS — health: zero console errors and zero failed network responses.

## Harness note

The first fast preset-cycle probe appeared shifted because backend autosave debounce meant 220ms samples read stale JSON. A focused retest waiting for persistence showed exact correct UI and backend ordering. This was test timing, not a product defect.

## Artifacts

- Recording: `/home/ubuntu/screencasts/little-reverb-qa/little-reverb-qa-edited.mp4`
- Main results: `artifacts/e2e_screenshots/little_reverb_qa/results.json`
- Focused preset evidence: `artifacts/e2e_screenshots/little_reverb_qa/preset_cycle_focused.json`
- Key screenshots:
  - `01_reverb_layout_normal.png`
  - `02_reverb_layout_narrow.png`
  - `03_playback_reverb_graph.png`
  - `04_wet0_graph.png`
  - `05_input_monitor_reverb.png`
  - `06_master_independent_reverb.png`
  - `07_preset_cycle_focused.png`
