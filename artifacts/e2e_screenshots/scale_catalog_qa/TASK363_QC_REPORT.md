# Task363 independent QC: expanded scale catalog

Date: 2026-06-26
Scope: adversarial static and visible-production-browser verification of the expanded scale catalog, sanitization, shared highlight/fold source, labels, persistence, and regression coverage.

## Verdict

No implementation defect found in the tested scope.

## Static implementation review

- Interval definitions are correct for:
  - major/natural minor;
  - harmonic minor `[0,2,3,5,7,8,11]`;
  - ascending melodic minor `[0,2,3,5,7,9,11]`;
  - major/minor pentatonic;
  - minor blues;
  - all seven church modes, including correct Lydian `#4` and Locrian `b2/b5`.
- `SCALE_TYPES` is the single shared source for labels/options in `ScaleKeyControls`; no divergent duplicate labels remain.
- `validScaleType` accepts legacy `minor` and all new catalog IDs, falling back to `major` for absent/unknown values.
- Highlighting in both `PianoRoll` and `GeneralMidiEditor` uses `scalePitchClasses(scaleRoot, scaleType)`.
- Folding uses the same `scalePitchClasses` through `foldPitchClassesForMode`; there is no separate stale major/minor-only fold source.
- `Melodic minor (ascending)` and `Minor blues` labels are truthful rather than overclaiming descending melodic minor or major blues behavior.

## Independent visible-browser evidence

- All 12 catalog labels exact:
  `Major`, `Natural minor`, `Harmonic minor`, `Melodic minor (ascending)`, `Major pentatonic`, `Minor pentatonic`, `Minor blues`, `Dorian`, `Phrygian`, `Lydian`, `Mixolydian`, `Locrian`.
- Canvas pitch-class membership matrix passed for all 12 scale types in General MIDI:
  - every scale was selected in the real UI;
  - one octave of visible rows was sampled from the production canvas;
  - highlighted/non-highlighted pitch classes exactly matched the independent expected interval sets;
  - `mismatches: {}`.
- Fold smoke/visual check passed:
  - C Locrian fold compressed visible rows to Locrian pitch classes (screenshot shows rows such as G♯/F♯/F consistent with C Locrian);
  - no console errors.
- Legacy compatibility passed:
  - stored `openace_scale_type=minor` renders as `C Natural minor` and select value `minor`.
- Unknown stored type fallback passed:
  - stored `not-a-scale` renders/selects `C Major` without crashing.
  - Non-defect observation: the invalid localStorage string itself is not rewritten; runtime state/select are correctly sanitized, so this has no user-facing consequence.
- Existing focused regression independently rerun:
  - `tests/test_scale_catalog_e2e.py tests/test_scale_chord_background_e2e.py` completed rc0, 5/5 passed.
- Console/page health:
  - no console errors or page errors in the independent matrix.

## Evidence

- `t363_independent_results.json`
- `03_t363_all_scale_matrix.png`
- `04_t363_locrian_fold.png`
- `05_t363_unknown_fallback.png`
- `t363_focused_regression.log`
- `task363_scale_catalog_qc.mp4`
