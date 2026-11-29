# Recording Pre-count / Latency Compensation Browser QA

Branch: `devin/1795696369-dynamic-expression`  
Project: `project_e5a773a7776b`  
Environment: production frontend in visible Chrome, fake microphone devices, page-level instrumentation for getUserMedia, streams, MediaRecorder, oscillator scheduling, decoded AudioBuffers and buffer copies. No product code modified.

## Verdict

No confirmed product defect. All requested pre-count, cancellation, playback interaction, quantitative latency compensation, routing/monitoring regression, layout, persistence, and console/network checks passed.

## Results

### Preferences UI

- Rec⚙ popover opened at normal `1400x900` and narrow `1000x700`.
- Popover fully inside viewport both widths; select/input enabled and inside popover.
- Copy explicitly explains positive compensation trims milliseconds from the start and that pre-count clicks happen before recording/playback at the marker.
- Input clamping: `999 → 500`, `-20 → 0`.
- `1 Bar` + `120ms` persisted exactly across reload.

### Pre-count Off regression

- Off recording reached active recording/playback in `0.358s` after click.
- Imported clip delta `+1`.

### One-bar pre-count at 4/4 120 BPM

- Exactly 4 count-in oscillator starts observed.
- Frequencies: first/downbeat `1760 Hz`; remaining three `1175 Hz`.
- Scheduled spacings exactly `0.5s, 0.5s, 0.5s`.
- Button displayed `● Count n/4`, including `1/4` through `4/4` in polled samples.
- Playback did not start during count-in.
- Capture began only after clicks completed.
- Recording/import succeeded and clip was placed exactly at the clicked marker: start `960` ticks; readout was `1.3.1 / 00:01.00`.

### Cancellation

- Cancellation with `R` during count-in: no clip imported, prepared stream ended, playback stopped/not started, no error.
- While playback was already active, count-in kept backing playback running; capture began after count-in.
- Cancellation with Space while already playing stopped both playback and count-in, ended the stream, imported no clip, and produced no error.

### Quantitative latency compensation

For a controlled 120ms compensation recording:

- decoded source length: `55565` frames at `44100 Hz` (`1.259977s`)
- compensated output length: `50273` frames (`1.139977s`)
- exact frame difference: `5292`, which is exactly `0.120s × 44100`
- imported WAV frame count exactly matched compensated output: `50273`
- first copied sample equaled the decoded source sample at frame `5292` exactly (`-0.017911560833454132`), proving leading samples were physically removed rather than metadata shifted
- compensated WAV finite/nonzero: max `0.437012`, RMS `0.269302`

Excessive compensation:

- 500ms compensation on a deliberately very short capture produced bounded visible error: `latency compensation consumes the entire recording`
- no clip imported; record button returned enabled/non-busy.

### Routing/input-monitoring regression

- Per-track `fake-mic-1` selection remained effective; recording constraints included exact `deviceId`.
- Input monitoring stayed active during routed recording regression.
- Independent monitoring/recording streams did not deadlock.

### Console/network

- console errors: `0`
- failed network responses: `0`

## Harness note

Initial latency analysis selected the wrong backend clip because clip ordering is not insertion order; the evidence was corrected by matching the newest recording path and exact frame counts. This was an analysis-script issue, not an application defect.

## Key evidence

- `prefs_normal.png`, `prefs_narrow.png`, `prefs_reload_persisted.png`
- `countin_recording_imported.png`
- `countin_while_playing_completion.png`
- `countin_while_playing_cancelled.png`
- `latency_excessive_visible_error.png`
- `results.json`
