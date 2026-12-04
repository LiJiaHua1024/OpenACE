# Task360 independent QC — continuation final

## Verdict

No implementation defect found in the independently tested task360 scope.

The earlier partial production-test rerun remained valid, but this continuation did not rely on repeating it. I exercised the missing high-priority matrix in a visible production browser against the fixture-backed local server, then validated one ambiguous arrangement paste path with real operating-system keyboard input.

## Independently verified assertions

- Exact copied expression payload: **passed**
  - Two selected notes copied.
  - Negative Mandarin pre-vowel consonant start `-80ms` preserved.
  - Exact vibrato attack/release `.2/.3`, depth `64`, frequency `5.8`, phase `.4`; pitch modulation `1.35`; techniques `breathy`/`accent`; pitch curves and velocity preserved.
- Duplicate-versus-external precedence: **passed**
  - With a valid different external system note payload present, Ctrl+D duplicated the just-copied internal `你/好` notes.
  - Exact duplicate starts were `1440` and `2400`; external `世` was absent.
  - Count `2→4`.
- Undo/redo: **passed**
  - Ctrl+Z `4→2`; Ctrl+Y `2→4`; final undo restored `2` for subsequent tests.
- Toolbar copy/paste and valid external precedence: **passed**
  - External valid payload won over internal clipboard.
  - Count `2→3`; pasted `世` had exact start `2040`, duration `240`, pitch `70`, velocity `99`, pitch modulation `1.2`, vibrato attack/release `.2/.2`, technique `accent`.
  - Pasted note ID was regenerated, target `clip_id` was the active clip, and UI selection became `1 selected`.
- Context-menu copy/paste and unrelated-text fallback: **passed**
  - Context menu appeared and copy wrote kind `openace-piano-note-clipboard` with two notes.
  - Unrelated system text fell back to the internal copied notes; paste count `2→4`.
- Empty-selection copy nonclearing: **passed**
  - Empty copy did not alter either system clipboard text or browser-local stored clipboard.
- Input noninterception: **passed**
  - Ctrl+C inside a textarea copied `input-copy-proof`.
  - Ctrl+V there caused zero note-count mutation.
- Deeply invalid optional expression field: **passed**
  - Vibrato `attack_ratio:1.2` produced exact visible error `system clipboard contains invalid OpenACE note data; paste was not changed`.
  - Note count unchanged `4→4`.
- Cross-track paste and target ownership: **passed**
  - Empty target vocal clip count `0→2`.
  - All pasted notes had exactly the target clip ID and regenerated note IDs.
  - A repeated post-reset backend proof confirmed exact expressive persistence in the target clip: negative phoneme `-80ms`, exact pitch curve, pitch modulation `1.35`, exact vibrato attack/release `.2/.3`, velocity `117`, and technique `breathy` on the first pasted note.
- Cross-project paste under simulated permission failure: **passed**
  - Clipboard `readText` rejection fell back to browser-local/internal clipboard.
  - Two internal `你/好` notes pasted in the second project, all owned by the expected cross-project vocal clip.
  - Valid external-only payload was not used.
- Arrangement clipboard noninterference: **passed after resolving an automation false alarm**
  - Headed Playwright Ctrl+V did not generate a `paste` ClipboardEvent, so the first harness pass showed no arrangement mutation despite arrangement data having been copied. This was an automation/input-path limitation.
  - Repeating with real operating-system Ctrl+C/Ctrl+V in visible Chrome generated the paste event and pasted the arrangement audio clip exactly at playhead tick `1920`; backend spans became `[0,1920]` and `[1920,1920]`.
- Signature-lane noninterference: **passed as a focused production regression**
  - `pytest -q tests/test_signature_lane_e2e.py` completed rc0, 1 passed.
  - This is regression evidence, not a newly hand-driven signature-lane permutation matrix.
- Layout/console health: **passed**
  - Final document overflow X `0` at 1004px width.
  - No console errors or page errors in the final checks.
  - Final piano/arrangement screenshots were visually inspected; no obvious clipping, overlap, or unexpected layout defect was visible.

## Nonblocking caveats / not separately proven

- Permission failure was realistically simulated by forcing `navigator.clipboard.readText` rejection, not by changing OS/browser permission state.
- Duplicate-save network request counts were not instrumented; backend project JSON showed correct final persisted state without duplicated notes/clips.
- Signature-lane coverage is the existing focused production regression rather than a new independent manual copy/paste permutation.
- The initial arrangement no-mutation result should not be treated as a product defect: real OS input proved the arrangement paste path works. It does expose that headed-Playwright Ctrl+V is not reliable evidence for the new ClipboardEvent-based arrangement paste implementation.

## Artifact index

- `t360_delta_results.json` — structured primary matrix evidence.
- `t360_delta_supplement.json` — real-OS arrangement paste, signature regression, layout/console supplement.
- `t360_cross_track_expression_backend.json` — exact backend persistence proof for expressive cross-track paste.
- `t360_post_reset_backend_state.json` — arrangement spans after real-OS paste.
- `02_piano_note_clipboard_delta.png` — cross-project piano state screenshot.
- `03_arrangement_clipboard_regression.png` — original automation-false-alarm arrangement screenshot; superseded for paste behavior by the next file.
- `04_arrangement_real_os_paste.png` — visible real-OS paste result showing two audio clips.
- `t360_signature_regression.log` — focused signature regression output.
- `t360_independent_pytest.log` — initial independent production-test rerun.
