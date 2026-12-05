# Beat Visualization Browser QA

## Verdict

One minor metadata-ordering defect was found. The visible waveform beat/downbeat positions are correct, but `beat_times` and `downbeat_times` become reverse-chronological after Reverse and remain reverse-chronological after subsequent time-stretch. The arrays therefore no longer represent beat events in chronological source-time order, even though rendering is order-independent and visually correct.

## Defect

### Beat metadata becomes reverse-chronological after Reverse

Repro: analyze an accented click clip, then apply Reverse from the dedicated Audio Clip Editor. Original beats are ascending (`0.512 … 7.018667`). After reverse, persisted beats are descending (`7.488 … 0.981333`) and downbeats are descending (`5.973333, 3.989333, 1.984`). A following 125% time-stretch preserves that descending order (`5.9904 … 0.785066`). Positions are mathematically correct and all values remain inside the output duration, so the visible panel is correct, but the metadata contract is no longer chronological as consumers would reasonably expect for `*_times` arrays. Retimed arrays should be sorted after reverse.

## Browser evidence

- Before Analyze: panel waveform had exactly `0` beat (`u`) lines and `0` downbeat (`s`) lines.
- Analyze BPM: busy state was visible; persisted `analyzed_bpm=122.283` on the accented nominal-120 BPM click fixture.
- Beat positions were plausible: 14 beats, first `0.512s`, last `7.018667s`, median spacing `0.490667s` (range `0.490666–0.512s`). Librosa did not emit boundary beats at exactly 0s/7.5s, but the emitted grid was regular and musically plausible.
- Downbeats were plausible accent-phase estimates: `[2.026667, 4.010667, 6.016]`, median spacing `1.9946665s` in 4/4.
- Rendered counts/styles matched data: 14 thin blue-gray beats (`rgba(111,127,168,0.667)`) and 3 thicker yellow downbeats (`rgba(255,209,102,0.867)`).
- Reload before processing preserved exact arrays, BPM, counts, and line positions.

## Exact visible-segment clipping / arrangement behavior

- Ordinary right-edge trim `7680→5760` ticks (`8→6s`) exactly matched expected clip geometry; panel showed `6.000s`. Rendered counts exactly matched source-time clipping: 11 beats / 2 downbeats.
- Left-edge trim then produced exact `start=960`, `offset=960`, `duration=4800` (`5s` visible from source 1–6s); rendered counts exactly matched offset clipping: 10 beats / 2 downbeats. Positions correctly shifted, e.g. first beat at `0.48%` because source beat `1.024s` is only `0.024s` after the visible offset.
- Undo restored both trims exactly.
- Moving the final processed clip by exactly `960` ticks left duration, arrays, and rendered line percentages unchanged; undo restored arrangement start.

## Reverse/time-stretch retiming

- Reverse preserved duration `7680` ticks and exactly retimed every beat/downbeat as `8.0 - source_time`; all values remained within `[0,8]`. Example first beat `0.512→7.488`; downbeats became `[5.973333,3.989333,1.984]`. Rendered positions matched exactly.
- Time-stretch at `125%` shortened `7680→6144` ticks (`8→6.4s`), history exact `tempo_factor=1.25`, and exactly retimed all prior times by `0.8`; all values remained within `[0,6.4]`. Example `7.488→5.9904`, `1.984→1.5872`. Rendered positions matched.
- Final reload after reverse+stretch preserved exact arrays and positions (`duration=6144`, BPM `152.854`).

## Runtime regression

- Browser console errors/warnings: none.
- Failed network responses: none.
- Backend ERROR/Traceback scan: none.
- Layout exact: `innerWidth/clientWidth/scrollWidth = 1280/1280/1280`.

## Artifact index

- `01_before_analyze_no_lines.png`
- `02_after_analyze_beat_lines.png`
- `03_reload_persistent_lines.png`
- `04_right_trim_drag_held.png` / `05_right_trim_lines_clipped.png`
- `06_left_trim_drag_held.png` / `07_left_trim_offset_lines.png`
- `08_reverse_retimed_lines.png`
- `09_timestretch_retimed_lines.png`
- `10_move_clip_drag_held.png` / `11_move_clip_lines_stable.png`
- `12_final_reload_persistent_retimed_lines.png`
- `beatviz_analyze_results.json`
- `beatviz_trim_process_results.json`
- `beatviz_move_results.json`
- `beatviz_final_results.json`
