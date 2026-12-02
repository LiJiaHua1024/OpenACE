# Task317 Inspire Me independent QC

## Verdict

No confirmed defects found in visible production-browser QC.

## Evidence summary

- Default state was instrumental: checkbox on, lyrics textarea hidden, and `Generate instrumental at playhead` enabled.
- With duration set to 1 second and playhead at tick 1920, generation created `Generated instrumental` at exactly `start_ticks=1920`, `duration_ticks=960`; the text2music job completed at 100% with `arrangement_start_ticks=1920` and instrumental sentinel lyrics.
- Unchecking `Instrumental` revealed an empty lyrics textarea and disabled `Generate lyric-guided song` while lyrics were empty.
- Entering `La la la\nWe sing tonight` re-enabled generation. With playhead at tick 960 it created `Generated song` at exactly `start_ticks=960`, `duration_ticks=960`; the completed backend job persisted the exact multiline lyrics.
- Switching back to instrumental hid the textarea and restored the instrumental button. A further generation at tick 0 used `[Instrumental]` and did not reuse either custom lyric line.
- Render jobs remained visible and truthful: three `text2music · CI FIXTURE` cards, all `completed · 100%`, with playable audio outputs.
- Reload persisted all three generated clips at ticks 0, 960, and 1920, and the arrangement visibly showed the contiguous generated regions.
- At 800px width the document overflow was exactly 0. The Inspire Me block remained inside the sidebar (`panel right=778` within viewport 800), with no clipped generate button.
- Console errors, page errors, and network 4xx/5xx were all zero.

## Harness note

The first polling loop hit a transient API read timeout while the first fixture render was still completing; the backend subsequently completed correctly and the resumed visible-browser run verified all assertions. This was harness polling behavior, not an application defect.

## Files

- `results.json` — machine-readable assertion outcomes
- `narrow_inspire.json` — narrow Inspire panel geometry
- `01_instrumental_job_and_clip.png` — first instrumental job and arrangement placement
- `01b_empty_lyrics_disabled.png` — lyric-guided mode disabled with empty lyrics
- `02_lyric_song_job_and_clip.png` — lyric-guided song job and arrangement placement
- `03_instrumental_after_lyrics_hidden.png` — instrumental mode restored and lyrics hidden
- `04_job_history.png` — truthful render job history
- `05_reload_arrangement_persistence.png` — post-reload arrangement persistence
- `06_narrow_layout.png` — narrow application layout
- `07_narrow_inspire_panel.png` — narrow Inspire Me panel geometry
- `contact_sheet.png` — combined visual review sheet
