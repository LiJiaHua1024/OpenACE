# Room Effect QA

Automated production-browser verification passed in system Chrome.

Verified:
- Mixer Room panel shows one colored marker per vocal track and exactly the documented 8m Studio, 16m Choir hall, and 30m Church choices.
- Dragging the Lead marker to x≈-0.60/distance≈0.75 persisted exactly through backend save and reload; Harmony remained independent.
- Continuous dragging coalesced into one useful undo/redo transaction.
- Room size persisted as `church_30`; keyboard arrows adjusted Harmony independently by exact 0.03 increments.
- Normal/narrow mixer layouts had exact zero horizontal overflow; console errors and failed network responses were empty.
- Focused backend tests verified transparent defaults, vocal-only scoping, stereo positioning, wet delayed convolution energy, distinct room sizes, export-buffer integration, validation, HTTP/CLI/MCP roundtrips, and invalid-value rejection.

Truth boundary: DSP is an explicit OpenACE approximation (distance gain/width narrowing/wet-only acoustic delay/deterministic convolution), not ACE proprietary room internals. Center/close default is transparent for backward compatibility. Offline room tails are bounded by the existing per-clip export architecture.

Evidence: screenshots `01_room_initial.png`, `02_room_dragged.png`, `03_room_narrow.png`, and `results.json`.
