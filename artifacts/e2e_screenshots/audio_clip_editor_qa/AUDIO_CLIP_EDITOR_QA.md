# Audio Clip Editor QA

Visible-browser QA on generated 4s non-silent 100 BPM rhythmic clip. No product defects found.

- Context menu visible/uncluttered enough at 1280x800; Audio editor controls all rendered.
- Analyze BPM persisted after reload: `100.446`.
- Normalize wrote new file, peak `0.7079457` (~-3dB), original source SHA unchanged; undo restored original path and redo allowed continued processing.
- Reverse produced exact sample-reversed output (`max diff < 2e-4`) and new path.
- Pitch +2st wrote new output, same duration within 20 samples, exact history metadata; playback advanced to `2.1.3 / 00:02.27` with playing state.
- Speed 125% shortened duration exactly `3840 -> 3072` ticks (ratio `1.25`) and updated analyzed BPM to `125.558`.
- Align project BPM used factor `0.955733605`, duration `3072 -> 3214`, BPM metadata `120.0`.
- Invalid pitch 0 error exact: `Enter a nonzero pitch shift in semitones`.
- Invalid speed 100 error exact: `Speed must be 50–200% and differ from 100%`.
- Console/network clean; layout exact `1280/1280/1280`; original media untouched.

Recording: `/home/ubuntu/screencasts/audio-clip-editor-qa/audio-clip-editor-qa-edited.mp4`
