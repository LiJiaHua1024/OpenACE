# Task316 winner retest

## Confirmed defect

**TASK316-R1: explicit audio owner disappears from the cycle after cycling away, so cycling cannot return to it.**

Repro evidence: marker at tick0 overlaps vocal+MIDI; selected audio track has no marker hit. Double-clicking away audio clip correctly opens sole dock and owner `audio · Reference Audio · ref-away · 1/3`. Clicking owner cycles to vocal `1/2` then MIDI `2/2`, but the explicit audio owner is dropped from the candidate count. A third click returns to vocal `1/2`, never audio; audio dock never reopens through cycling. This contradicts correct index/count/cycling and requested cycling-back behavior.

Passed: selected-no-hit topmost fallback; explicit away audio sole ownership; real seek invalidation; cross-track marker winner/open target; no stacked editors; narrow strip; zero console/page/network errors.

## TASK316-R1 fix retest

Fixed. Exact prior scenario now passes: explicit away audio starts as `ref-away · 1/3` with sole dock; repeated cycles remain stable vocal `2/3` → MIDI `3/3` → audio `1/3` and cycling onto audio automatically reopens sole dock. After a real seek, explicit ownership invalidates to vocal `1/2` and further cycling never returns to ref-away. Marker audio candidate regression passes: cycling onto overlapping `ref-a · 4/4` auto-opens sole dock. Narrow overflow and console/network health clean.

## Final pinned-owner refinement retest

No defects. Exact R1 scenario passes again: stable explicit `ref-away · 1/3` cycling and real-seek invalidation. Adversarial mixed-owner variant passes: explicit away `ref-b · 1/5` coexists with marker-hit `ref-a · 5/5`; normal co-located order remains vocal `2/5` → Keys overlap `3/5` → Keys clip `4/5` → ref-a `5/5`; cycling returns to ref-b without duplicates. Both audio owners auto-open sole dock; no stacked editors.
