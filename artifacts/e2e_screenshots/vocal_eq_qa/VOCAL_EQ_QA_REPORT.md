# Vocal EQ Browser QA Report — Task 221

Tested the current uncommitted revision in visible production Chrome against `http://127.0.0.1:8787`, using the fixture audio project and Chrome fake-microphone capture. Product code was not modified.

## Overall result

All requested checks passed. No confirmed product defect was found. The documented OpenACE approximation boundary was not treated as a defect.

## Evidence summary

### UI and persistence

- The Vocal EQ control presents an exact 2×2 preset grid with labels `Choir`, `Backing`, `Lead`, and `Bright`.
- A newly added effect defaults to active `Lead`.
- Real preset switching followed the exact persistence sequence `backing → choir → bright → lead`; backend project JSON matched after debounced autosave.
- Preset undo/redo passed; after reload the selected Bright state persisted exactly.
- Ordered effects remained `eq3 → vocal_eq → little_deesser` after reordering with another effect.
- Normal and narrow layouts had no overflow; all four preset buttons retained positive usable dimensions.

### Playback WebAudio graph

A focused playback rebuild test verified exact three-filter series chains for every preset. Types, frequencies, gains, and Q values matched the documented coefficients within normal floating-point precision, and graph connection edges proved series order `low shelf → peaking → high shelf`:

| Preset | Exact filter sequence |
|---|---|
| Choir | lowshelf 180Hz +2.2dB Q0.707 → peaking 380Hz +1.2dB Q0.9 → highshelf 7800Hz −1.0dB Q0.707 |
| Backing | lowshelf 180Hz −1.5dB Q0.707 → peaking 2600Hz −2.2dB Q0.9 → highshelf 7600Hz −3.0dB Q0.707 |
| Lead | lowshelf 150Hz −0.8dB Q0.707 → peaking 2800Hz +2.4dB Q0.85 → highshelf 7200Hz +1.3dB Q0.707 |
| Bright | lowshelf 170Hz −1.0dB Q0.707 → peaking 4800Hz +1.2dB Q0.8 → highshelf 7000Hz +3.8dB Q0.707 |

### State behavior

- Bypass and deactivate removed newly created Vocal EQ biquads on rebuild.
- Unbypass and reactivate restored the filters.
- Delete removed the effect; re-adding recreated it.
- No stale duplicate filters were observed in the tested playback rebuilds.

### Input monitor and master independence

- Fake-microphone input-monitor playback included the exact Lead triplet.
- Simultaneous track/master playback showed two independent triplets: track Bright and master Backing, with correct distinct coefficients.
- Master processing did not overwrite or reuse the track chain.

### Quantitative backend export comparison

A generated simultaneous 220Hz/10kHz fixture was exported with Backing and Bright. Because standards-compliant master export applies overall level scaling, absolute amplitude comparison is confounded. The valid spectral-tilt comparison was used:

- Backing 10kHz/220Hz tilt: `0.568619`
- Bright 10kHz/220Hz tilt: `1.121386`
- Measured Bright-over-Backing tilt ratio: `1.972121`
- Theoretical RBJ chain tilt ratio: `1.972209`
- Relative error: `-0.00449%`

This confirms backend export applies the documented preset curves quantitatively and Bright is substantially brighter than Backing.

### Health

- Console errors: `0`
- Failed network responses: `0`

## Main artifact files

- Main results: `results.json`
- Exact all-preset graph evidence: `all_preset_graphs.json`
- Export evidence: `export10k_results.json`, `export10k_backing.wav`, `export10k_bright.wav`
- Screenshots: `01_added_default_lead.png` through `08_all_preset_graphs_final_bright.png`
