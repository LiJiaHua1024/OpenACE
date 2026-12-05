# Task 252 AI-instrument Unison QC

Production-like browser QC against fresh isolated fixture backend `127.0.0.1:8995`. Project contained an AI instrument track with controlled non-overlapping MIDI notes.

## Browser results

- PASSED — enabling Unison instruments seeded one layer matching the track instrument (`violin`), gain `1.0`, default Offset `12ms`, Spread `50%`.
- PASSED — undo smoke test: adding a layer then Ctrl+Z removed exactly that added layer (`2 -> 1`).
- PASSED — second layer changed to `cello`; real slider drag changed gain to `1.69` and backend state matched.
- PASSED — duplicate/reorder/delete row controls operated with exact backend row-ID ordering:
  - before `[violin, cello]`
  - duplicate appended copy
  - move-down reordered copy before original cello
  - delete removed exactly the duplicate, restoring original two-row order.
- PASSED — Offset/Spread slider drags persisted as `25ms` and `77%`.
- PASSED — reload persistence: backend and UI both retained two rows (`violin` gain `1.0`, `cello` gain `1.69`), Offset `25ms`, Spread `77%`.
- PASSED — truthful boundary text visible: open MIDI-DDSP approximation, not ACE proprietary parity; independent layer synthesis with bounded Offset/Spread approximations; backend-unavailable message displayed honestly.
- PASSED — controlled non-overlapping notes did not produce the monophonic overlap warning.
- PASSED — layout measurements: panel `257/257` wide and narrow; document `1400/1400` and `1100/1100`; no child control outside panel.
- PASSED — console/network clean.

## Defect / visual issue

- MINOR VISUAL DEFECT — the duplicate-layer `⧉` icon is illegible in the actual narrow 22px row button, appearing as a small hollow rectangle/tofu-like glyph. It is visible in the cropped screenshot. The control remains functional and has a tooltip, but the visual affordance is unclear.

## Harness artifacts

- The first harness run accidentally mutated a separately fetched project object, so the MIDI clip seed was not actually included in the PUT. That run was discarded as harness error.
- The first full pytest invocation ran concurrently with browser QA and without global fixture env; it produced load/environment-contaminated failures. A clean unconcurrent run with `OPENACE_CI_SYNTH_FIXTURE=1` then passed: exit `0`, 100% complete with one skip and warnings only.

## Full pytest

- PASSED — clean unconcurrent `OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest -q`: exit `0`. Log `/tmp/task252_pytest_clean.log`.
- Note: pytest refreshed tracked performance artifacts under `artifacts/e2e_screenshots/performance_large_project/`; they were not restored because this QC was explicitly forbidden from modifying implementation/git state and the pre-existing uncommitted tree already contained artifact changes.

## Artifacts

- `results.json`
- `01_wide_configured.png`
- `02_narrow_reload.png`
- `03_unison_rows_crop.png`
- recording `/home/ubuntu/screencasts/task252-instrument-unison-qc/task252-instrument-unison-qc-edited.mp4`
