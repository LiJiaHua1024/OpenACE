# Extracted-Stem Timing Inheritance Browser QA

## Scope and method

Tested in visible Chrome against the restarted local backend with `OPENACE_CI_SYNTH_FIXTURE=1`, using a generated 4s transient-click WAV. The primary source was trimmed to the exact audible source window **1.0s–3.0s** (`offset_ticks=960`, `duration_ticks=1920` at 120 BPM). Extraction was triggered through the visible audio-clip editor **Extract** control; generated arrangement/backend/editor state was then verified.

This validates integration, timing metadata, placement, reload, and job orchestration. The audio output is explicit CI synthesis fixture material, not real ACE-Step stem quality.

## Results

### PASS — offset-window timing inheritance

Source timing metadata before extraction:

- analyzed BPM: `120.0`
- beats: `[0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]`
- downbeats: `[0, 2]`
- audible source window: `1.0s` through `3.0s`

Expected rebased stem timing:

- beats inside `[1,3]`, minus 1s: `[0, 0.5, 1, 1.5, 2]`
- downbeat `2.0` rebased to `1.0`; downbeat `0.0` excluded as outside the extracted window

Generated stem backend state matched exactly:

- `analyzed_bpm`: `120.0`
- `beat_times`: `[0, 0.5, 1, 1.5, 2]`
- `downbeat_times`: `[1.0]`
- media duration: `2.0s`
- arrangement `start_ticks=0`, `duration_ticks=1920`, `offset_ticks=0`
- `warp_active=false`, `warp_markers=[]`, `warp_source=null`

### PASS — editor visualization

Generated stem editor showed:

- beat lines at approximately `0 / 25.0003 / 50.0006 / 75.0009%`
- downbeat line at approximately `50.0006%`
- header `120.000 BPM`
- no warp markers

The backend terminal beat at exactly `2.0s` exists, but no separate endpoint line was visible at the clip boundary in DOM measurement. Interior visible positions match the rebased metadata exactly; this endpoint rendering behavior is a boundary/UI precision limitation rather than evidence of wrong inherited timing.

### PASS — alignment, playback, and reload persistence

- generated stem had the same arrangement start/duration ticks as the trimmed source (`0 / 1920`)
- media output duration was exactly `2.0s`
- transport playback toggled into the playing state and back without errors (smoke check only)
- after cache-busted reload, BPM, rebased beat/downbeat arrays, clip bounds, and no-warp state persisted
- no duplicate clips/tracks were observed in the primary project (`3` tracks including the empty default vocal lane, `2` audio clips total)

### PASS — true no-metadata regression

A separate fresh source was explicitly cleared to:

- `analyzed_bpm=null`
- `beat_times=[]`
- `downbeat_times=[]`
- no warp state

Its editor correctly displayed `no BPM` and no beat/downbeat lines before extraction. Extraction still completed successfully into an aligned `4.0s` generated stem with `warp_active=false`, `warp_markers=[]`, and `warp_source=null`. Because normal placement auto-analysis runs on generated audio, the fixture stem itself acquired beat/downbeat estimates but no BPM; this does not block the regression requirement that extraction works for a metadata-free source.

### PASS — jobs, console, and network

Both extract jobs completed:

- primary `job_aa04d449aae9`: `completed`, progress `1.0`
- no-metadata regression `job_adbc74dbcfdf`: `completed`, progress `1.0`

Captured browser console errors: `0`  
Captured failed network responses: `0`

## Key evidence

- `source_editor_trimmed.png` — source editor with 1–3s trim window and 120 BPM metadata
- `stem_editor_lines.png` — generated stem editor showing rebased beat/downbeat lines
- `reload_stem_editor.png` — persistence after cache-busted reload
- `regression_clean_source_editor.png` — truly metadata-free source showing `no BPM`
- `regression_clean_extracted.png` — completed no-metadata extraction arrangement
- `results.json` — backend/media/DOM measurements and final console/network audit

## Defects

No implementation defect was proven in this run.
