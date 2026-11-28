# Warp-Trim Integration Fix Retest

Fresh real-browser QA of the previously failing sequence.

## Result

Core fix passed. The only 422 was the intentional trimmed-while-off re-enable validation and surfaced a clear actionable error.

## Evidence

- Enabling identity warp immediately created `warp_source` while keeping the original unwarped path and avoiding redundant render.
- Trimming before first proxy render produced crop `(481,481,6718)` with unwarped reference duration still `7680`.
- Double-click interior insertion then succeeded with no unexpected 422; crop exactly preserved and marker count became 3.
- Fixed-crop endpoint drag to target `8.438634` preserved crop exactly `(481,481,6718)`.
- After re-extending crop end to graph end, endpoint drag target delta `0.497528s` produced duration delta `478` ticks, exactly expected; error `0` ticks.
- Unwarped trim regression passed within one tick input quantization and Undo restored exactly.
- Clean disable/re-enable passed.
- Trimming while warp was off then re-enabling produced the intended clear error: `the visible clip trim changed while warp was off; reset warp markers before re-enabling`.
- Reset recovery then allowed re-enable successfully with no error and a fresh snapshot.
- Reload completed; playback started without watchdog; layout normal.
- Slide/set-start crop interactions were not covered in this focused rerun.

Harness note: final JSON serialization initially crashed because the script ended with `p.stop()` instead of playwright-stopper cleanup; all test actions had already completed and results were reconstructed/verified. This was harness-only.

## Artifacts

- screenshots `01`–`05`
- `results.json` (final state summary)
