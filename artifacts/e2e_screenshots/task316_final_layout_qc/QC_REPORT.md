# Task316 final layout QC

Result: no confirmed defects.

Verified visible production browser matrix:

- Overlapping ownership order remains `vocal 1/4 → Keys overlap 2/4 → Keys clip 3/4 → audio ref-hit 4/4 → vocal`; cycling onto audio auto-opens sole dock and cycling back closes it.
- Mixed explicit away audio plus marker-hit audio remains stable: `ref-away 1/5`, then normal co-located order vocal `2/5` → Keys overlap `3/5` → Keys clip `4/5` → ref-hit `5/5`, then back to ref-away without duplicates. Both audio winners open sole dock.
- Real seek invalidated explicit ref-away ownership. Because the audio lane was selected by the double-click, deterministic marker ownership correctly became ref-hit rather than ref-away; this is expected cross-track dock following, not a defect.
- Explicitly opening MIDI then clicking the empty vocal track opens the empty vocal piano roll (`piano=1,gm=0`) and hides irrelevant clip ownership.
- Owner strip appearance does not shift geometry: `.piano-roll-canvas` stayed `y=425,height=281` before and after owner appeared.
- Narrow 800px overflow `0`.
- Console errors, page errors, network 4xx/5xx: zero.

Harness note: initial empty/geometry probes were invalidated by a stale cycle override from the prior cycling sequence. A clean reload and no-cycle sequence confirmed the intended behavior; no implementation defect.
