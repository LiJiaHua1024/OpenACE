# Corrected SVC Clip Lyrics → Vocal MIDI Independent QA

Production frontend tested in visible Chrome against fixture backend on port 8941. Controlled fixture audio was a real 2-second monophonic vocal-ish tone; pitch extraction ran for real. The clip lyric row was seeded as controlled test data (`wrongASR`) and then corrected through the actual RenderPanel UI before conversion.

## Concrete defects / behavioral inconsistencies

### 1. Success notice is invisible while still on the source audio clip

After clicking **Use corrected words → Vocal MIDI**, conversion succeeded and the new track appeared, but no status/notice was visible in the SVC clip lyrics section or anywhere else while the source audio track remained selected:

- `.batch-lyric-warning` count immediately after conversion: `0`
- only after manually selecting the new vocal track did the truthful notice appear: “Created 1 editable notes from corrected clip words; 1 word assigned and phonemes will regenerate from the corrected lyrics.”

This happens because `lyricsNotice` is rendered only inside the vocal-note lyric-correction branch, not in the SVC clip lyrics section where the action was invoked.

Evidence: `02_after_conversion_source_selected.png`, `03_new_vocal_track_corrected_lyric.png`, `results.json`.

### 2. Direct button and arrangement-editor path have inconsistent undo semantics

Same core conversion operation, different undo behavior:

- Direct RenderPanel button:
  - conversion created a track
  - Undo button immediately remained disabled
  - Ctrl+Z was a no-op
- Arrangement audio editor **Vocal to MIDI** button:
  - conversion created a track
  - Undo button became enabled
  - Ctrl+Z removed the newly created track exactly

Measured arrangement path: Vocal MIDI track count `2 → 3` after conversion, then `3 → 2` after Ctrl+Z.

This is not misleading within each individual path, but it is inconsistent for the same user operation.

Evidence: `undo_immediate_results.json`, `arrangement_undo_results.json`, `08_arrangement_conversion_undo_state.png`, `09_arrangement_conversion_after_undo.png`.

## Passed coverage

- Seeded wrong word was editable in RenderPanel and corrected to `corrected` through the visible UI.
- Corrected clip lyric persisted to backend before conversion.
- Direct conversion completed through the real UI.
- New editable vocal track was created.
- Exactly one extracted note was created at pitch `57`, start `0`, duration `1930` ticks.
- Note lyric was exactly `corrected`; no fresh `wrongASR` lyric appeared.
- Provenance was truthful:
  - `lyric_source: corrected_clip_words`
  - `corrected_clip_word_count: 1`
  - `corrected_visible_word_count: 1`
  - `assigned_word_count: 1`
  - `lyric_error: null`
- Lyric correction surface on the new vocal track showed editable `corrected`.
- Phonemes visible in the lyric surface corresponded to the corrected English word.
- Reload persistence passed: converted track, corrected note lyric, and source clip corrected word all persisted.
- Arrangement path was available through context menu → Open audio editor → Vocal to MIDI.
- Normal and narrow layouts had no horizontal overflow; screenshots visually inspected.
- Console errors `0`; failed network responses `0` in the main browser run.

## Harness notes

- The first run used a text locator that could not match the track name because it lives in an input value; this harness issue was corrected by selecting the audio track by index.
- Backend on the prior port had exited, so a fresh isolated backend/data directory was started on port 8941.

## Artifact index

- `results.json`
- `undo_immediate_results.json`
- `arrangement_undo_results.json`
- `01_corrected_word_before_conversion.png`
- `02_after_conversion_source_selected.png`
- `03_new_vocal_track_corrected_lyric.png`
- `04_after_undo_redo.png`
- `05_arrangement_audio_editor_vocal_to_midi.png`
- `06_narrow_layout.png`
- `07_immediate_undo_state.png`
- `08_arrangement_conversion_undo_state.png`
- `09_arrangement_conversion_after_undo.png`
