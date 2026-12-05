# Master Volume QA

## Verdict

Core master-volume implementation passed browser/UI, live playback, persistence, export scaling, and mixer regression checks. One pre-existing mixer-wide keyboard-focus caveat was reproduced: Ctrl+Z is inert while a range input still has focus. The same behavior occurs on the older track fader, so it is not master-volume-specific. Undo via the Undo button—or moving focus away before Ctrl+Z—works.

## Quantitative evidence

### Layout

- Master strip `203×143` at normal width; fader/readout/meter fully inside.
- Narrow viewport `760px`: same containment; strip scroll/client `[201, 201, 141, 141]`.
- Checks `{'normal_inside': True, 'narrow_inside': True, 'normal_no_strip_clipping': True, 'narrow_no_strip_clipping': True}`.

### Live playback / metering

- Unity meter peak `0.338282`, loudness max `-14.7 dB`, play state `True`, time `1.4.3 / 00:01.82`.
- Down-drag result `0.53` / backend `0.53` / `-5.5 dB`.
- Half-gain meter peak `0.222057` versus unity `0.338282` ratio `0.6564257039984391`.
- Half loudness max `-20.2 dB` versus unity `-14.7 dB`.
- High-drag result `1.61` / backend `1.61` / `+4.1 dB`.
- High meter peak `0.461095`, ratio versus half `2.076471356453523`; loudness max `-10.6 dB`.
- Playback remained active at unity/half/high: `True/True/True`; times advanced `1.4.3 / 00:01.82 -> 3.2.1 / 00:04.52 -> 6.2.1 / 00:10.51` without restart.
- Track volume/pan/mute/solo metadata unchanged during master movement.
- Double-click reset exactly `1.0` / backend `1` / `+0.0 dB`.

### Undo/redo/persistence

- Focused Ctrl+Z caveat: stayed `0.53` instead of returning to `1.0` while slider focused.
- Moving focus away + Ctrl+Z / Undo button restored `1.0`.
- Ctrl+Y restored backend/input `0.53/0.53`.
- Reload persisted backend/input/readout `0.53/0.53/-5.5 dB`.

### Export scaling

- Unity export peak/RMS `0.21584928035736084` / `0.15262593841494865`.
- 0.5 export peak/RMS `0.1079246997833252` / `0.07631296566962954`.
- Ratios peak `0.5000002761401134`, RMS `0.49999997682016034`.

### Mixer regression

- Track controls after manipulation: volume `1.33`, pan `0.6`, mute `True`, solo `True`.
- Master before/after track-control regression: `[0.5, 0.5]`.
- Console errors `0`; failed network responses `0`.
