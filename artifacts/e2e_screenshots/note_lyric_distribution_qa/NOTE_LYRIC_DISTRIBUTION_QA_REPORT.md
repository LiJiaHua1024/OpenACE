# Note Lyric Distribution QA

Visible-browser QA of double-click multi-syllable lyric distribution. Implementation not modified.

## Verdict

No product defect confirmed in covered flows.

## Evidence

- Chinese multi-character input `你好啊` distributed exactly `你/好/啊` from edited note through following notes; fourth note remained `啊`.
- Existing `-` continuation at the second note was replaced correctly.
- Manual stale one-symbol `a` phoneme overrides were replaced by truthful language-aware phonemes after save: `你 → n+i`, `好 → x+au`, `啊 → a`.
- One Undo restored all four original lyrics and phoneme overrides atomically.
- Extra syllable overflow: entering `一二三` from note 3 changed only notes 3/4 to `一/二`; the extra syllable was dropped with no corruption.
- Single-token regression: `喵` changed only the edited note.
- English multi-word input `hello world again` distributed exactly `hello/world/again`; fourth note remained empty.
- Mixed Mandarin/English input `你好hello world` distributed exactly `你/好/hello/world`.
- Tab opened the next note editor with value `好`; Shift+Tab returned to the previous editor with value `你`.
- Input-focus shortcut probe did not mutate notes or lyrics; Escape abandoned the edited text.
- Reload persistence passed for the mixed final state.
- Console errors: none. Failed network responses: none.

## Harness note

The first English backend read raced the debounced autosave (blank first read, correct second read); a slowed supplement verified backend-persisted lyrics exactly. This was a harness timing issue, not a product failure.

## Not covered

A full vocal render was not triggered; however backend save regenerated correct phonemes, covering the stale-override/regeneration mechanism short of render.

## Artifacts

- `results.json`
- `01_zh_distribution.png`
- `02_english_distribution.png`
- `03_mixed_distribution.png`
- `04_reload_final.png`
