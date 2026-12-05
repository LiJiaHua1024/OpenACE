# Corrected Lyrics Vocal MIDI Fix Retest

Focused retest in production visible Chrome against fixture backend port 8941.

Both reported issues are fixed; no new defect observed in the focused path.

## Evidence

- Direct conversion succeeded while source audio track remained selected.
- Success notice was immediately visible inside the SVC clip-lyrics card: “Created 1 editable notes from corrected clip words; 1 word assigned and phonemes will regenerate from the corrected lyrics.”
- Corrected propagation remained exact: created note lyric `corrected`; provenance `lyric_source=corrected_clip_words`, corrected visible count `1`, assigned count `1`.
- Undo was enabled immediately after direct conversion.
- Ctrl+Z removed exactly the created track `track_e4b61707429f`; Vocal MIDI count `3 → 2`.
- Ctrl+Shift+Z restored the track and its `corrected` lyric.
- Reload after redo preserved the track and lyric.
- Console errors `0`; failed network responses `0`.

Machine-readable evidence: `fix_retest_results.json`.
Screenshots: `10_fix_direct_notice_undo_enabled.png`, `11_fix_after_undo.png`, `12_fix_after_redo_reload.png`.
