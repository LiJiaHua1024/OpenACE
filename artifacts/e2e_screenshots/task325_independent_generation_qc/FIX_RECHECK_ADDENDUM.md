# Task325 defect-fix recheck

Focused visible production-browser recheck of TASK325-QC1/QC2 in the fresh-independent disabled-clip state.

## Result

Both confirmed defects are fixed; no new defect found in this focused recheck.

- Vocal2BGM, Generate instrument layer, Extract stem, and Generate cover were all enabled while labeled `input: fresh independent vocal clips`.
- Warning copy correctly changed to independent-render language and no longer claimed playback/export use the old assembled render.
- After editing one clip stale, all four generation buttons were disabled and the warning correctly returned to assembled-render fallback language.
- Final cache-busted reload had no console errors, page errors, bad HTTP responses, non-event request failures, and horizontal overflow exactly `0`.

Evidence: `fix_recheck_results.json`, `11_fix_fresh_independent_buttons.png`, `12_fix_stale_buttons_blocked.png`, `13_fix_final_health.png`.
