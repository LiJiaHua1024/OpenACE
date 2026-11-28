# Vocal Clip-to-MIDI QA Report

Date: 2026-11-28
Branch: `devin/1795696369-dynamic-expression`
Surface: visible Chrome through Playwright/CDP against `http://127.0.0.1:8787`
Viewport: `1280x800` CSS px

## Test fixture

Generated `/tmp/vocalmidi_source.wav` locally:

- 2.4 seconds, 24 kHz
- monophonic pure-sine melody: MIDI `60, 64, 67, 69`
- no speech, words, or lyrics
- imported as an arrangement audio clip starting at tick `480`, deliberately not zero

The conversion was run once in an initial harness pass for undo/redo evidence and then rerun in a fresh project while recording the primary browser flow.

## Product defects found

### 1. Audio editor controls, including Vocal to MIDI, are below the context-menu fold on initial open

At initial open the menu is only `202px` visible high but has `410px` of content:

```json
{"clientHeight":202,"scrollHeight":410,"scrollTop":0}
```

The audio editor section and all audio processing actions start below the visible menu bottom (`263px`):

- `Audio editor`: top `275`
- `Normalize -3dB`: top `291`
- `Reverse`: top `332`
- `Vocal to MIDI`: top `373`
- pitch/speed controls: still lower

So the first visible menu shows only generic clip operations, not the audio editor or the new button. Playwright could click the button because it automatically scrolls elements into view, but a real user must manually scroll the small menu. This also means the green completion/failure notice appended below the speed controls is not reliably surfaced in the visible menu area.

Evidence:

- initial menu: `10_recorded_menu.png`
- regression menu: `26_process_menu_regression.png`
- after manual menu scroll: `30_menu_manually_scrolled.png`

### 2. Pure non-speech tonal audio receives a fake low-confidence lyric without warning

The generated sine-wave melody contains no speech. Nevertheless the first extracted note was assigned lyric `"You"`; the UI notice was only:

```text
Created 4 editable notes
```

Metadata recorded `lyric_error: null`, so no uncertainty or lyric failure was surfaced.

Direct faster-whisper evidence for the assigned word:

```json
{
  "text": " You",
  "avg_logprob": -0.9222317039966583,
  "no_speech_prob": 0.7487735152244568,
  "word_probability": 0.024826031178236008,
  "language_probability": 0.5285810828208923
}
```

This is reproducible across multiple generated pure-tone variants/durations, which repeatedly hallucinated `"You"` or `"Beep"`. The implementation currently accepts any timestamped ASR word without confidence/no-speech filtering. Result: the requirement not to invent fake lyrics is not met for non-speech tonal audio. There was no `"la"` placeholder, but `"You"` is still a fabricated lyric in this fixture.

Evidence:

- `asr_confidence_evidence.json`
- visible right-side lyric correction row in `15_note_selected.png` / `29_final_state.png`

## Passing assertions

- Menu DOM contains `Vocal to MIDI`, `Normalize -3dB`, and `Reverse`; after menu scrolling/auto-scrolling they are actionable.
- Busy state displayed exact `Converting…` while conversion was running.
- Conversion completed without browser crash, browser console errors, or failed network responses.
- Exactly one new vocal track was created:
  - name: `Vocal MIDI — vocalmidi_source`
  - notes: `4`
  - pitches: `[60, 64, 67, 69]`
  - starts: `[480, 989, 1517, 2045]`
  - minimum start: `480`, exactly the source clip arrangement start; no note incorrectly started at zero.
- Notes persisted after reload with exact starts and pitches.
- Notes are selectable/editable in the piano roll after activating the Select tool:
  - click selection: exact `1 selected`
  - drag first note: MIDI `60 -> 61`
  - undo edit: restored MIDI `60`
- Conversion undo/redo evidence from the initial pre-recording harness pass:
  - after undo: project track count `3 -> 2`
  - after redo: project track count `2 -> 3`
- Source audio remained unchanged:
  - clip path remained the original upload path
  - source/upload SHA-256 exact match: `49f5010d7201c9cb5b145d9cd4dfe9800f4d0e6b996dfeb5fa089129771dcb56`
- Reverse regression:
  - `Reverse` action created `clipproc_7cfaf4906bbb_reverse.wav` with correct processing history
  - undo restored the original upload path and empty processing history
- Project provenance/metadata stored conversion info:
  - clip id, source path, created track id, note count `4`, lyric language `en`, lyric word count `1`, assigned word count `1`, lyric error `null`
- Final runtime:
  - console errors/warnings: `[]`
  - failed network responses: `[]`
  - layout exact `1280 / 1280` width with no horizontal overflow
  - backend log scan found no traceback/error lines

## Incomplete / caveats

- A true “ASR produced no words” branch was not reached because faster-whisper hallucinated low-confidence words even for pure tones. The blank-note failure notice path therefore remains untested end-to-end.
- Positive lyric transcription correctness on real sung speech was not tested; this run intentionally used generated tonal audio as allowed by the brief.
- Conversion undo/redo was verified in the initial harness run before recording. The primary conversion itself was rerun and recorded.

## Key artifacts

- Recording: `/home/ubuntu/screencasts/vocal-clip-midi-qa/vocal-clip-midi-qa-edited.mp4`
- Conversion evidence: `recorded_conversion_results.json`
- Edit evidence: `visible_edit_results.json`
- Process regression: `process_regression_results.json`
- Final runtime/persistence evidence: `final_check_results.json`
- Initial undo/redo evidence: `unrecorded_initial_results.json`
- ASR confidence evidence: `asr_confidence_evidence.json`
