# Task325 rendered-F0 delta QC

Focused independent recheck after the rendered-F0 integration/performance fix. Backend was restarted; visible production browser was cache-busted. No implementation files were modified.

## Result

No confirmed defects.

- Initial fresh render: browser/API rendered-F0 used `fresh-rendered-f0`; existing assembled `f0.json` cache was reused with unchanged mtime; no `vocal_independent_mixes` directory/files were created. Direct cached API response measured about `0.035s`.
- Separate fresh browser-load probe captured the actual UI request: HTTP 200, `source=fresh-rendered-f0`, still no independent mix.
- Disabled-clip fresh-independent state: rendered-F0 used `fresh-independent-clip-f0`, produced a 101-frame curve and an independent `.f0.json` cache.
- Visible fixed-brush probe passed: while held, the readout showed `103 ticks · fixed rendered pitch 0¢`; six clip-local pitch points were written. Fixture rendered pitch matching target pitch at `0¢` is expected for this simple fixture note.
- Edited stale clip: rendered-F0 returned controlled 409; Vocal2BGM/instrument/extract/cover buttons all disabled.
- Fresh-independent generation buttons remained enabled.
- Narrow layout overflow exactly `0`; final clean reload had no console errors, page errors, bad responses, non-media request failures, and overflow exactly `0`.

Harness notes: Chrome had to be relaunched once. My first fixed-brush mouse probe missed the note input area because the canvas has a 64px keyboard gutter; corrected probe used a real held drag inside the note lane. The first double-navigation `/api/jobs` abort was harness noise and was absent in the final clean single reload.

Evidence: `f0_delta_results.json`, `initial_ui_f0_results.json`, `f0_delta_final_health.json`, screenshots `14`–`22`.
