# Video Track Reattach QA

Production-browser QA against fresh isolated fixture backend `127.0.0.1:8981`, project `project_52b49e0e8152`, using generated 320×180 MP4 with embedded sine audio.

## Functional results

- PASSED — Import fixture: 320×180, 2.0s, embedded audio, initially attached.
- PASSED — Detach: generated one aligned audio track/clip; timing/fades/gain exactly matched video; Video lane replaced Detach with Reattach.
- PASSED — Successful reattach: removed generated detached clip, removed the now-empty generated track, cleared `detached_clip_id`, restored `audio_detached=false`, and restored Detach visibility.
- PASSED — Export inclusion after reattach (supplemental API measurement): WAV export returned 200 with RMS `0.15357` and peak `0.22054`, proving embedded audio participated in the master again.
- PASSED — Edited rejection: moving detached clip to start `480` and changing gain to `3dB` caused visible rejection: `detached video audio was edited (start_ticks, gain_db); reattach would discard those edits`.
- PASSED — No mutation after rejection: detached clip remained at start `480`, gain `3`; video linkage remained intact; generated track remained present; audio stayed detached.
- PASSED — Measured lane overflow: `842/842` wide and `542/542` narrow client/scroll width.
- PASSED — Console/network: no unexpected failures; exactly one expected validation 422 occurred. Chrome emitted only its generic resource-load console line for that expected response.

## Defect

- FAILED — Narrow-layout error readability: `.video-lane-error` uses `white-space: nowrap; overflow: hidden; text-overflow: ellipsis`, so the rejection reason is visibly truncated at narrow width. The error is also shown with raw technical framing (`422: {"detail":"..."}`). Functional rejection is correct, but the UI does not fully satisfy “reject clearly” in narrow layout.

## Harness artifact

The first harness attempt stalled because the Video lane was hidden by default and the script did not show it before import. The harness was corrected; this is not product evidence.

## Artifacts

- `results.json`
- `01_detached_reattach_visible.png`
- `02_reattached_clean.png`
- `03_edited_detached_before_reject.png`
- `04_edited_reattach_rejected.png`
- `05_narrow.png`
