# Vocal Doubles Independent Pre-Commit QA

## Verdict

No concrete product defect was found in the requested browser/runtime coverage. The production frontend was exercised against an isolated production backend on port 8890 using visible Chrome/CDP. Backend/core/CLI/MCP unit-test status was not treated as a substitute for browser testing.

Important harness correction: the first fixture/menu run was contaminated because the harness dismissed a context menu by clicking the workspace, which created accidental notes. This falsely made `Empty Vocal QA` appear non-empty. The fixture was corrected by track name and the menu states were re-probed; this was not a product defect.

## Exact results

### Menu enablement

After correcting the fixture:

- Nonempty vocal `Lead QA`: enabled; title `Create editable humanized vocal-double tracks`.
- Empty vocal `Empty Vocal QA`: disabled; title `Vocal doubles require notes`.
- Non-vocal accompaniment `BGM QA`: disabled; title `Vocal doubles require a vocal track`.

### Modal validation, boundary text, cancel, layout

- Count input bounds: typing `0` clamped to `1`; typing `5` clamped to `4`.
- Similarity slider attributes: min `50`, max `100`, step `0.5`, default `87.5`.
- The modal visibly states that exact ACE count/panning/random distributions are undocumented and OpenACE uses deterministic `±50%/±75%` pan placement as an explicit interpretation.
- The modal visibly states that VoiceMix randomization is not exposed because OpenACE has no upstream voice-blending interface.
- Cancel produced zero mutation: track count remained `3` and the modal closed.
- Normal modal box at 1400×900: `350×386.5`, fully within viewport.
- Narrow modal box at 1024×768: `350×386.5`, fully within viewport.
- Screenshots were visually inspected; no overlapping controls, clipped modal content, dead controls, or rough rendering was found.

### Creation

Created exactly two doubles using the real modal controls:

- Count: `2`
- Similarity: `85` percent
- Randomize user-drawn pitch: checked

Track count changed `3 → 5`. The new vocal tracks were inserted immediately after the source:

1. `Lead QA`
2. `Lead QA double 1`
3. `Lead QA double 2`
4. `Empty Vocal QA`
5. `BGM QA`

Pan values were exactly `[-0.5, 0.5]`. Both doubles were vocal tracks with fresh ids and two notes each.

### Humanization, monophonic validity, and phoneme anchors

Both doubles differed in timing while remaining monophonic:

- Double 1 note start/duration deltas: `+14/-8`, `+8/+30` ticks.
- Double 2 note start/duration deltas: `+14/-7`, `+7/+34` ticks.
- Monophonic ordering remained valid on both tracks.
- Lyrics and pitch were preserved.
- All copied note ids were fresh.
- First-vowel phoneme anchors were exact: every first vowel started at `0.0 ms`; all pre-vowel/consonant phonemes ended at `0.0 ms`.

### Randomize user-drawn pitch

- Source first note pitch curve: `10.0` cents.
- Double 1 first note pitch curve: `14.377724873710209` cents.
- Double 2 first note pitch curve: `8.264767664995551` cents.

This verifies that note-level user-drawn pitch was randomized independently rather than copied byte-for-byte.

### Automation, breath, and effects copies

For both doubles:

- Dynamic automation copied exactly.
- Pitch automation values changed as expected with randomize-user-pitch enabled; maximum deviations were `5.081978080658285` and `2.9449550084696448` cents respectively.
- Breath start/duration/intensity/timbre copied exactly with fresh ids.
- The source EQ3 effect copied with mid gain exactly `5.5` and a fresh effect id.

A structural edit-independence probe changed the first double's first note pitch to `65` while source and second double remained `60`, then restored it. This confirms the copied note objects are independently editable rather than shared references.

### Undo/redo/reload

- Undo after creation returned track count to `3`.
- Redo restored both doubles in order.
- Reload persisted the redone state exactly (`reload_same: true`).

### Health

- Console errors: `0`
- Failed network responses: `0`

## Artifacts

- `results.json` — exact structured measurements.
- `01_modal_normal.png` — normal modal.
- `02_modal_narrow.png` — narrow modal.
- `03_modal_configured.png` — configured creation settings.
- `04_created_doubles.png` — immediately after creation.
- `07_final_corrected_project.png` — final corrected project/track state.
- `menu_lead.png`, `menu_empty.png`, `menu_bgm.png` — corrected menu-state probes.
