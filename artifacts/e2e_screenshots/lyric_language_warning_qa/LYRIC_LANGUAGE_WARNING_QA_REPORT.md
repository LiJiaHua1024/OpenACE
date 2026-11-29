# Lyric language warning QA

Core visible-canvas matrices passed using red-pixel evidence:
- Mandarin: `[valid Han, Latin, empty, dash, Kana] → [no, yes, no, no, yes]`.
- English: same fixture → `[yes, no, no, no, yes]`.
- Mixed: same fixture → `[no, no, no, no, yes]`.
- Editing English Han lyric to Latin removed the indicator while Kana remained.
- Seeded mismatched fixture persisted in backend project state.

Incomplete: dense-zoom readability was not proven because the zoom control clamped below the assumed 16px/beat probe; browser navigation hung on final visual reload, so visual reload and final console/network collection are incomplete. See results.json and screenshots.
