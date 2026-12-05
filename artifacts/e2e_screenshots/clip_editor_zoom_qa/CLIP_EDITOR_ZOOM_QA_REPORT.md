# Audio Clip Editor Zoom/Pan QA

Real-browser adversarial QA after rebuilding/cache-busting the frontend and restarting the fixture backend.

## Defect

- **Ctrl/Cmd+wheel zoom emits repeated browser console errors:** `Unable to preventDefault inside passive event listener invocation.` Ten instances were captured during wheel testing. The zoom math still worked and no obvious browser zoom occurred in this Chrome run, but the implementation uses a passive wheel path where `preventDefault()` is ineffective. This violates the clean-console requirement and risks browser-zoom/default-scroll interference in real use.

## Passing evidence

- Ctrl+wheel zoom-in at 75% matched cursor-anchor math: `4.01–8.00s · 2.0× → 5.15–7.62s · 3.2×`; expected `5.146–7.621s · 3.232×`.
- Ctrl+wheel zoom-out at 25% also matched anchor math: result `4.86–8.00s · 2.5×`; expected `4.822–8.000s · 2.517×`.
- Ruler vertical drag up/down was center-anchored and mathematically correct; direction was standard (up zooms in, down zooms out).
- Ruler horizontal drag and waveform middle-drag both used content-follows-pointer panning: drag right decreases start/content moves right; drag left increases start/content moves left. No inverted direction found.
- Waveform peak slicing responded truthfully: full `0–7.60s` showed 120 bars; zoomed `1.45–6.15s · 1.6×` showed 76 bars, consistent with slicing the visible subset.
- Beat/downbeat/warp-marker positions remained aligned while zoomed/panned: max positional error about `0.031%`, `0.022%`, and `0.022%` of panel width respectively.
- Double-click insertion in the zoomed end viewport added a marker at the clicked analyzed beat: source `5.226667`, initial target `5.224069` (about 2.6ms click quantization), not a false source=target inversion.
- Interior marker drag used zoomed sensitivity correctly: target `5.224069 → 5.511432` for a 50px drag in a 4s viewport (expected about `+0.288s`).
- Zoomed end-marker drag shorter: endpoint `8.0 → 7.601139`, duration `7297` ticks, proxy exact `182427` samples / `7.601125s`; interior marker unchanged.
- Zoomed end-marker drag longer: endpoint `7.601139 → 7.904315`, duration `7588` ticks, proxy exact `189704` samples / `7.904333s`; interior marker unchanged.
- Zoom/pan itself did not render audio or add processing-history entries; render/duration only changed during actual marker edits.
- Undo restored the exact shorter endpoint state. Reload persisted warp data/path/duration exactly.
- Editor viewport is local UI state: reload reset it sensibly to full `0–7.60s · 1.0×` rather than restoring corrupt/impossible coordinates.
- Layout remained normal: panel `720x324`, ruler `694x18`, waveform `694x72`; no network failures or backend errors.

## Harness note

One early endpoint drag aimed at the clipped boundary pixel and therefore missed, causing browser text selection in intermediate screenshots. The corrected inside hit position worked consistently; final screenshots are clean. This was a harness aiming issue, not counted as a product defect.

## Artifacts

- `clip_editor_zoom_results.json`
- `01_initial_full.png` through `23_peak_slicing_zoomed.png`
