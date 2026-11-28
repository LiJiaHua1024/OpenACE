# Warp Single Slide Fix Retest

Focused real-browser retest after rebuilding the frontend and restarting the correct backend.

## Result

Both reported defects are fixed. No new defect found.

## Evidence

- Negative slide `-0.5s` now keeps two markers visible; the start handle is clipped at `left=0%` and remains grabbable.
- Dragging that clipped handle right by about `0.25s` produced `warp_slide_seconds=-0.249277`, proving drag math started from the true negative `-0.5s` value rather than the clipped visual zero. Duration stayed exact `7680` ticks.
- Adding the first interior constraint materialized signed negative pin `-0.249277 → -0.249277` in project JSON. Marker count became four, including the hidden signed pin plus active chain.
- Positive-slide regression passed:
  - slide `0.501445s`
  - duration exact `7680` ticks
  - proxy exact `8.0s`
  - first peak `0.7015s` versus expected `0.701653s` (`-0.153ms`)
  - leading exposed edge exactly silent
  - marker visual position `6.26808%`, matching positive slide ratio
- Console/failed network empty; layout normal.

Minor usability note: the clipped negative start handle's DOM line is only 2px wide, though its diamond affordance is visible and automation successfully grabbed it. A wider hit target may still be desirable.

## Harness note

The first retest accidentally exercised a stale backend because an older server process still owned port 8787; the negative-pin failure in that run was harness-induced. After explicitly verifying the listening PID and restarting the current backend, the retest passed as above.

## Artifacts

- `slide_fix_results.json`
- `01_negative_start_visible_left_edge.png` through `04_positive_slide_regression.png`
