# Warp End-Marker Hit-Target Focused Retest

No defects found.

## Evidence

- Widened endpoint hit target measures `14px` wide while the visible marker remains a precise thin cyan line/diamond at the clip edge.
- Hit testing showed the marker target across the widened inside area (`x=924`, `928`, `932`, `935` hit `.warp-marker-end`); extreme boundary pixels still fall to waveform/editor, but there is now a clearly usable multi-pixel grab zone.
- A real pointer drag at the visible endpoint shortened output `8.0 → 7.521s` and duration `7680 → 7220` ticks. The endpoint correctly clamped just after the nearest interior target at `7.5s`; proxy audio exactly matched `7.521s`.
- A second real drag lengthened output `7.521 → 11.281416666666667s` and duration `7220 → 10830` ticks; proxy audio exactly matched the endpoint target.
- All interior markers remained exactly unchanged through both endpoint edits.
- Visual line remained understandable/precise at the waveform boundary; no layout overflow.
- Console errors and failed network responses empty.

Artifacts are in `artifacts/e2e_screenshots/warp_boundary_qa/end_hit_retest/`.
