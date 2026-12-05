# Warp End Viewport Follow QA

Tested exact prior limitation in visible Chrome: uncropped 4s active-warp clip, end marker dragged beyond the original waveform end while held.

## Results

- **PASS — end remains visible while held:** at drag offsets +30/+60/+90px, ruler expanded `4.29s → 4.58s → 4.87s`; end marker stayed DOM-visible inside the waveform viewport at x `100%` in every held measurement.
- **PASS — live graph/beats:** 180 `.warp-live-graph-peak` bars remained visible during extension; 7 beat lines and 2 downbeat lines remained visible.
- **PASS — release render:** backend end target `4.865379710s`; rendered media duration `4.865375s`; duration `4671` ticks; static peaks returned after release.
- **PASS — undo/redo/reload:** undo restored end `4.0s`/`3840` ticks; redo restored `4.865379710s`/`4671` ticks; cache-busted reload persisted the extended state and editor graph.
- **PASS — interior regression:** context-inserted interior marker at `1.798s` was Ctrl-dragged right 10% waveform width; held/backend target `2.199987411s`, media duration stayed `4.0s`.
- **PASS — negative single-slide regression:** after positive slide setup, Ctrl-negative drag previewed and committed `warp_slide_seconds=-0.576919`; output remained `4.0s`/`3840` ticks. Handle remained clamped/visible at x `0%` as designed.
- **PASS — console/network:** zero errors/failures.

Note: direct double-click insertion at x45% did not fire in two harness attempts despite the point resolving to the waveform; this was not conclusively reproducible as a product defect. Context-menu insertion was used for the interior-drag regression. This did not affect the end-viewport fix under test.
