# Mixer / Shortcut Vertical Slice QA Report

## Summary

Browser QA was executed in visible Chrome against the restarted backend and cache-busted production frontend. All requested mixer, solo, shortcut, layout, recording-precedence, and quantize checks passed. No product defects, console errors, or failed network responses were found.

## Quantitative results

### Mixer toggle, persistence, and layout

- Input-focused `m` did not toggle mixer.
- Plain `M` toggled mixer closed → open → closed.
- `Mix` button opened mixer.
- Reload persistence: mixer remained open.

Layout measurements:

| viewport | grid columns | mixer rect | center rect | result |
|---|---|---|---|---|
| 1400×900 | `236px 270px 572px 322px` | x236 width270 | x506 width572 | no overlap, fully inside |
| 1000×700 | `190px 220px 360px 280px` | x190 width220 | x410 width360 | no overlap, fully inside |

Mixer contained 1 Master strip and 2 track strips. Exactly 2 red record-arm dots were visible for the selected track: one in the track header and one in the mixer strip.

### Mixer controls

Selected vocal track:

- Real vertical fader drag: backend volume `0.8 → 1.78`; input value `1.78`; readout `+5.0 dB`, matching exact calculation.
- Double-click fader reset: backend exactly `1.0`; readout `+0.0 dB`.
- Real pan drag: backend/input `0.56`.
- Double-click pan reset: backend exactly `0.0`.
- Mute click: backend `true`, active class present; second click: backend `false`.

Exact backend state was used as the required state evidence; no playback loudness claim was needed.

### ACE solo semantics

Exact two-track backend states `[Lead Vocal, BGM 2]`:

- Mixer plain click vocal: `[true,false]`
- Mixer plain click vocal again: `[false,false]`
- Header Ctrl-click vocal: `[true,false]`
- Header Ctrl-click BGM additively: `[true,true]`
- Header plain click vocal from multi-solo: `[true,false]`
- Plain `S` on selected vocal: `[false,false]`
- Plain `S` again: `[true,false]`
- `s` inside title input left state unchanged at `[true,false]`

### Virtual keyboard precedence

With virtual MIDI active (`Keys +0·v96`), pressing `S` during MIDI recording produced exactly one backend note:

- pitch `62`
- velocity `96`
- start `396`, duration `374`

Solo remained `false`, proving virtual keyboard `S` plays MIDI rather than soloing.

### Ctrl+U quantize

Fixture note before edit: start `103`, duration `217` at grid step 120.

- Ctrl+U → `120/240`
- Ctrl+Z → `103/217`
- Q → `120/240`
- Ctrl+Z → `103/217`
- Quant button → `120/240`

Thus Ctrl+U matches Q/button and is undoable.

## Console/network

- Console errors: none
- Failed network responses: none
