# Passive Wheel Focused Retest

No defects found.

## Evidence

- Console completely clean: zero errors and zero warnings; specifically no `Unable to preventDefault inside passive event listener invocation` messages.
- Browser default behavior suppressed: `devicePixelRatio`, `innerWidth`, `innerHeight`, `scrollX`, and `scrollY` were exactly unchanged before/after repeated Ctrl+wheel gestures.
- Waveform Ctrl+wheel zoom-in anchored correctly: full `0–7.60s · 1.0×` became `2.08–6.79s · 1.6×`; anchor error about `0.8ms`.
- Waveform Ctrl+wheel zoom-out correctly clamped at the clip end while preserving zoom behavior; apparent anchor deviation is expected boundary clamping at `7.60s`.
- Ruler Ctrl+wheel zoom-in anchored correctly: `1.62–7.60s · 1.3×` became `3.10–6.80s · 2.1×`; anchor error about `2ms`.
- Ruler Ctrl+wheel zoom-out anchored correctly: `3.10–6.80s · 2.1×` became `2.75–7.46s · 1.6×`; anchor error about `3.5ms` after label rounding.
- Quick ruler pan remained mathematically correct: start `2.75 → 2.05`, expected `2.0435`.
- Zoomed/panned marker and beat alignment remained correct: marker max error `0.0033%`, beat max error `0.0455%` of panel width.
- Layout unchanged and no network failures.
