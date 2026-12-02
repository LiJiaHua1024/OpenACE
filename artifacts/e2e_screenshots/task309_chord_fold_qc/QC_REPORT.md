# Task309 chord-aware scale folding QC

## Defects first

### TASK309-D1 — General MIDI chord-fold canvas does not redraw when viewport width changes the visible chord union

**Severity: medium.** The logical fold union and hit-testing update correctly after narrowing, but the General MIDI canvas remains stale until an unrelated mutation forces a redraw. This creates a direct visual/interaction mismatch.

Exact repro:

1. Seed a chord clip with C major at ticks `0–1920`, D minor at `1920–3840`, and `loop_count=1`.
2. Seed a MIDI D5 note at `960+240`.
3. Open the General MIDI editor, enable chord background and Fold, zoom to `360 px/beat`, and scroll to tick `1000`.
4. At 1400px viewport width, canvas width is `902px`; the visible range includes both chords, so D5 is rightly visible.
5. Resize to 700px viewport width. Canvas width becomes `340px`; visible range is roughly `1000–1368`, so only C major is visible. D5 should disappear and rows should collapse to C/E/G.
6. Actual: D5 remains painted and row labels still show the stale wide C/D/E/F/G/A union.
7. Click empty space on the painted D5 row. Hit-testing correctly uses the new C/E/G union and creates E4 (`pitch=64`), not D5 (`pitch=74`). The mutation-triggered redraw then removes D5 and corrects the rows.

Objective probes:

- Wide D5 pixel: `[105,183,255,255]`; canvas `902px`.
- Narrow before click: D5 pixel still `[105,183,255,255]`; canvas `340px`.
- Click on that row created `pitch=64` (E4), not `74` (D5).
- After that click/redraw, the old D5 pixel became background `[25,50,59,255]`.

Vocal comparison: the same resize scenario redraws correctly in the vocal editor; D5 disappears immediately and rows collapse to C/E/G.

## Passed focused behavior before stopping at the defect

- General MIDI chord Fold creation/hit-testing/ArrowDown at the initial visible C+Dm union: C5 then A4.
- Vocal chord Fold creation/hit-testing/ArrowDown: C5 then A4.
- Non-chord B4/C#5 notes were hidden while folded but preserved in backend and restored by unfold in both editors.
- Fold remained in chord mode rather than force-switching to scale mode.
- Horizontal scrolling truthfully changed the union at fixed width: C-only creation C5→G4; Dm-only creation A4→F4.
- Loop repetition was included: scrolling into the repeated C-major region kept Fold enabled and produced C5.
- Scrolling beyond all chords disabled Fold and left far notes visible/unhidden.
- Vocal scale-mode Fold regression passed: C5 creation then ArrowDown to B4; C#5 hidden but preserved.

Machine-readable evidence: `results.json` and `final_results.json`.


## Retest after TASK309-D1 fix

**TASK309-D1 is fixed.** Rebuilding the production frontend and restarting the fixture backend by exact listener PID, the exact viewport-narrowing repro now redraws immediately without any note mutation:

- Wide canvas `902px`: D5 probe pixel `[105,183,255,255]`.
- Narrow canvas `340px`: D5 probe pixel immediately becomes background `[25,50,59,255]`; rows visibly collapse to C/E/G.
- Widening again immediately restores D5 pixel `[105,183,255,255]`.

Completion of the previously incomplete broad checks:

- Narrow C-only creation/hit-testing/ArrowDown still passes: C5 `72` then G4 `67`.
- Narrow Dm-only creation/hit-testing/ArrowDown still passes: A4 `69` then F4 `65`.
- Loop repetition keeps Fold enabled.
- Scrolling beyond chords disables Fold and unfolds rows.
- Vocal chord-fold smoke passes after reload.
- 700px and 1400px document overflow are both `0`.
- Console errors `0`, page errors `0`, network 4xx/5xx `0` during both exact retest and smoke interactions.
- Direct screenshot review found no remaining visual/interaction defect.

Retest recording: `/home/ubuntu/screencasts/task309-chord-fold-retest/task309-chord-fold-retest-edited.mp4`  
Retest machine-readable results: `retest_results.json`

## Hidden-selection safety delta QC

No defects found.

- Selected B4 before folding; after enabling chord Fold, B4 was hidden and the selection was pruned (`Copy notes` disabled).
- Delete, ArrowDown, Ctrl+C, and Ctrl+V caused no invisible mutation: backend note state exactly unchanged.
- Visible folded G4 remained selectable/editable; ArrowDown truthfully moved it to E4 (`pitch=64`).
- Dragging the hidden B4 velocity-lane x-range did not mutate velocity (`80` remained `80`), with a screenshot captured while the drag was held.
- Dragging the visible note velocity lane increased velocity `80 → 125`.
- Quick vocal regression passed: hidden B4 survived Delete/ArrowDown unchanged; visible folded G4 edited to E4.
- Layout overflow `0`; console errors `0`; page errors `0`; network 4xx/5xx `0`.

Recording: `/home/ubuntu/screencasts/task309-hidden-selection-qc/task309-hidden-selection-qc-edited.mp4`  
Results: `hidden_selection_results.json`
