# Warp Mode QA

No product defects found in the focused browser retest.

- Existing active fixed-boundary warp with four clear transient/downbeat markers was used.
- UI crisp → mixed and mixed → smooth each produced exactly one warp POST/render, a new proxy path, correct history `transients` mode, and exact fixed duration `7680` ticks / `192000` samples / `8.0s`.
- Crisp/mixed/smooth output SHA256 values were all distinct, proving real re-renders rather than metadata-only changes.
- Timing remained correct: all measured transient peaks stayed within about 26ms of bar targets, matching the original analysis-frame offsets. Smooth preserved strong middle peaks (`0.761`, `0.775`); mixed somewhat softened peaks (`0.557`, `0.540`) but remained clearly present.
- Undo smooth → mixed and redo mixed → smooth restored exact modes/path.
- Reload persisted smooth mode, exact path/duration, and select value.
- CLI invalid mode rejected by argparse (`invalid choice`); MCP rejected with `warp mode must be crisp, mixed, or smooth`.
- Console/failed network empty; layout normal, no overflow (`panel 720x287`, controls `694x79`).

Evidence: `warp_modes_results.json`, `01_crisp_initial.png`, `02_mixed.png`, `02_smooth.png`, `03_reload_smooth.png`.
