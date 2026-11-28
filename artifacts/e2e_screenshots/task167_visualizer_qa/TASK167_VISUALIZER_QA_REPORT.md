# Task167 Audio-Reactive Karaoke Visualizer QA

Visible Chrome/CDP test against fixture backend `http://127.0.0.1:8787`, project `project_1bc87b402330`. The project had two rendered notes separated by silence: MIDI60 `啊` at 0–0.5s and MIDI67 `啦` at 1.0–1.5s. No implementation files were modified.

## Product defect found

### Spectrum visualizer ignores the selected color on stereo master audio

The UI style was exactly `visualizer=spectrum`, `visualizer_color=#00ff00`, `height=180`, `opacity=0.8`, `position=top`. The exported spectrum MP4 rendered spectrum bars/line in near-white/grayscale, not green. Quantitatively, green-dominant pixels in the visualizer band were `0` in low loud, quiet, and high loud frames, while near-white visualizer pixels were `10060` in the low loud frame.

A direct ffmpeg reproduction shows the likely stereo-channel cause: mono `showfreqs ... colors=0x00ff00` produces `(0,255,0)` pixels, but stereo input with the same single color produces `(255,255,255)` pixels because only the first channel color is specified. OpenACE master audio is stereo.

The spectrum is otherwise visibly/quantitatively audio-reactive:

- quiet frame: only the 1920-pixel full-width baseline
- low loud frame: `10060` white pixels, about `8140` above the quiet baseline
- high loud frame: `9870` white pixels, about `7950` above the quiet baseline
- weighted spectrum centroid shifted right with higher pitch: low MIDI60 `x≈528.9`, high MIDI67 `x≈588.3`

## Passing assertions

- Karaoke style controls were visible in the real UI, including exactly `Off`, `Audio waveform`, and `Frequency spectrum` options.
- Waveform style edit through visible controls persisted exact values after reload:
  - `visualizer=waveform`
  - `visualizer_color=#00ff00`
  - `visualizer_height=180`
  - `visualizer_opacity=0.8`
  - `visualizer_position=top`
- Waveform MP4 exported through the visible MP4 link. FFprobe exact: `2.0s`, video `h264`, audio `aac`.
- Waveform was strongly audio-reactive:
  - low loud frame green count `133967`
  - quiet frame green count `0`
  - high loud frame green count `136384`
- Waveform and lyric overlay visibly coexisted: top green waveform plus bottom lyric `啊`/`啦`.
- Invalid clamping passed: raw UI/project values `height=999`, `opacity=2` were clamped by backend export settings to exact `height=240`, `opacity=0.9`; export succeeded as valid `2.0s` MP4 with `h264+aac`.
- Off/normal MP4 regression passed: off export succeeded as valid `2.0s` MP4 with `h264+aac`; visualizer band green count was `0` while lyric pixels remained visible in loud frames.
- Final reload showed all 21 karaoke style labels; console errors/warnings `[]`, failed browser responses `[]`, layout exact `1280/1280/1280`; backend log scan clean.

## Key artifacts

- Recording: `/home/ubuntu/screencasts/task167-visualizer-qa/task167-visualizer-qa-edited.mp4`
- Waveform MP4: `waveform_top_green.mp4`
- Spectrum MP4: `spectrum_top_green.mp4`
- Off MP4: `off_normal.mp4`
- Invalid-clamped MP4: `invalid_clamped_waveform.mp4`
- Key frames:
  - `waveform_low_loud.png` — green waveform plus lyric
  - `waveform_quiet.png` — quiet segment has no waveform
  - `spectrum_low_loud.png` — defective white spectrum despite green selection
  - `spectrum_high_loud.png` — high-note spectrum shifted right
  - `off_low_loud.png` — normal MP4 lyric overlay without visualizer
- Runtime screenshot: `06_final_runtime.png`
