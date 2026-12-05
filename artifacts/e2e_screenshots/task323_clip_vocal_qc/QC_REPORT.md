# Task323 bounded clip-local vocal render QC

Independent fixture-backend/visible-browser QC. No implementation or git files were modified. `OPENACE_CI_SYNTH_FIXTURE=1` was used, so audio validates orchestration/placement only, not model quality.

## Confirmed defects

None.

## Results

- Initial visible `Render vocal`: passed. Job completed with `clip-local 3 clip(s), 0 cache reuse(s)`; all three durable clips gained `render_path`, `render_revision=1`, and render fingerprints, and the track-level assembled `vocal.wav` was adopted.
- Edit-one-clip rerender: passed. Editing only the third lyric through visible lyric correction produced `clip-local 3 clip(s), 2 cache reuse(s)`. The first two clip render paths were unchanged; the third path changed and its clip revision became 2.
- Undo/reload: passed. The first undo after render completion restored the edited lyric (`呀`) rather than erasing edit history through render-provenance adoption. Reload preserved track and per-clip render provenance.
- Visible deactivate: passed. Right-clicking the middle arrangement clip and choosing `Deactivate clip` set only that clip disabled. Rerender message was `clip-local 2 clip(s), 2 cache reuse(s)`.
- Disabled audio omission: passed. Assembled track output RMS: first clip window `0.1717`, disabled middle window `0.0`, third clip window `0.1717`, gap `0.0`.
- Curved-tempo fallback: passed. A shaped curved-tempo project rendered through whole-track fallback: job completed without clip-local message, no per-clip provenance was adopted, and the diagnostic explicitly states the curved-tempo whole-track fallback reason.
- Playback/export arrangement consistency: passed. Visible playback advanced with loudness history. Exported WAV RMS matched the assembled arrangement: first `0.1502`, disabled middle `0.0`, third `0.1501`.
- Narrow/final health: passed. 900px and final 1024px reloads had horizontal overflow exactly `0`; final reload had no console errors, page errors, or network 4xx/5xx.
- Visual screenshot inspection: passed. No obvious overlap or clipping defect specific to this slice. Narrow layout is dense but usable and internally scrollable.

## Harness notes

- One polling attempt timed out while the server was busy assembling the first long fixture render, but the job completed normally and the resumed probe captured all evidence. This was a harness timeout, not an application failure.
- Fallback loudness is visible in render progress/diagnostic provenance, not the final terse job message (`completed`). I did not count this as a defect because the diagnostic explicitly carries the exact fallback reason.
