# Trim Precision Focused Retest

No defects found.

## Evidence

- Simple clicks on start and end flags remained exactly write-free: no clip mutation and no `updated_at` mutation.
- Exact 24px end drag at full 8s view: expected `-266` ticks, actual `-266` ticks (`6950 → 6684`), zero error.
- Exact fractional-distance nominal 0.25s end drag: expected `240` ticks trimmed, actual `240` ticks (`6950 → 6710`), zero error.
- Exact 24px start drag: expected `+266` ticks, actual `+266` ticks; start and offset both `720 → 986`, duration `6950 → 6684`, internally consistent.
- Zoomed exact 18px end drag: expected `-177` ticks, actual `-177` ticks (`6950 → 6773`), zero error.
- Every tested drag was restored exactly by one undo action, confirming one-transaction grouping.
- Console and failed network lists empty; layout unchanged.

Note: an integer-rounded 22px approximation of 0.25s produced the mathematically expected 244 ticks for that larger pixel distance; the exact fractional 21.625px drag produced exactly 240 ticks. This confirms the remaining difference was input quantization, not implementation error.
