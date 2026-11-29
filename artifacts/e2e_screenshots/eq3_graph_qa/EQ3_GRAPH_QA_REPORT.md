# Interactive EQ3 Spectrum Graph Browser QA — Task 222

**Current-status note:** the two failures documented in this original report were retested after local fixes. The focused retest passed completely; see `FIX_RETEST_ADDENDUM.md` and `fix_retest_results.json` for current evidence.

Tested the original task-222 revision in visible production Chrome using a generated 20-second broadband pink-ish fixture and Chrome fake-microphone input. Product code was not modified.

## Result summary

Core interactive EQ behavior passed, including truthful spectrum lifecycle, exact drags, focused controls, wheel semantics, reset, undo/reload/reorder, playback filters, input-monitor lifecycle, and master independence.

Two scoped failures were confirmed:

1. **Console error on mid-band wheel Q editing:** each wheel edit emits `Unable to preventDefault inside passive event listener invocation.`
2. **FX drawer horizontal overflow/clipped effect-add buttons:** the EQ canvas and focused controls fit, but the drawer itself horizontally overflows and the add-effect buttons are clipped in both normal and narrow widths.

## Passing evidence

### Truthful spectrum lifecycle

- Inactive/stopped canvas hash was stable: no fake motion.
- During pink-noise playback the canvas hash changed across frames and differed from inactive state.
- After Stop the hash became stable again.
- Spectrum blue-channel score: playing `829551`, stopped `161458` (the stopped remainder is the static curve/handles/grid, not moving spectrum).
- Fresh input-monitor baseline hash `1259220015` / score `36112`; after enabling fake-microphone monitoring hash `1690209412` / score `55638`; after disabling, hash/score returned exactly to baseline `1259220015` / `36112`.

### Curve and handle positions

- Default handle center pixels exactly matched expected colors:
  - low `[117,214,156]`
  - mid `[255,211,110]`
  - high `[159,199,255]`
- At 500Hz, the visible curve was found at the calculated combined RBJ response position for both default and edited settings.
- Corrected edited-state response at 500Hz was `-1.66896dB`; the bright curve pixel was present at that location.

### Exact drag behavior

A corrected focused test pre-focused each band so drawer width was stable, then performed real held mouse drags. Backend frequency and gain changed together and exactly matched the pointer delta; no initial jump occurred.

| Band | Drag dx/dy | Expected backend | Actual backend | Result |
|---|---:|---|---|---|
| Low | `+35,+20px` | `616Hz / -8.9dB` | `616Hz / -8.9dB` | pass |
| Mid | `-40,-25px` | `260Hz / +11.1dB` | `260Hz / +11.1dB` | pass |
| High | `+25,+15px` | `13396Hz / -6.7dB` | `13396Hz / -6.7dB` | pass |

### Focused controls, wheel, reset, persistence

- Clicking low/mid/high handles switched the controls respectively to `Low shelf`, `Mid bell`, and `High shelf`.
- Only the focused band's frequency/gain controls were visible.
- Q input appeared only for Mid.
- One upward mid wheel step changed Q exactly `0.9 → 1.0`; the isolated undo/redo step verified `1.1 → 1.0 → 1.1`.
- Low shelf wheel left the entire low band unchanged, including fixed honest Q `0.707`.
- Double-clicking the edited high handle reset it exactly to `6000Hz / 0.0dB / Q0.707`.
- Reload persisted edited band settings.
- Reorder persisted exact order `vocal_eq → eq3`.

### Playback and input-monitor DSP graph

After edits, playback contained the exact series chain:

`lowshelf 616Hz -8.9dB → peaking 314Hz +11.0dB Q1.1 → highshelf 6000Hz 0dB`

The graph also contained the per-EQ input analyser with `fftSize=2048`, and connection edges proved series order.

Input-monitor playback chain independently contained the exact edited triplet and a 2048-point analyser.

Master independence passed with simultaneous distinct track and master EQ chains. Master peaking `1800Hz Q2.5` and track peaking `314Hz Q1.1` were both present, with two independent 2048-point EQ input analysers.

## Confirmed failures

### 1. Passive wheel console error

Reproduced with a controlled real mouse wheel over the mid handle. Chrome console error:

```text
Unable to preventDefault inside passive event listener invocation.
```

The Q value still changed exactly, but the console is not clean and `preventDefault` is ineffective in the passive listener.

### 2. FX drawer horizontal overflow / clipped buttons

The graph canvas and focused controls themselves had no overflow (`controls_overflow=0`), but the drawer did:

- Normal width: drawer clientWidth `251`, scrollWidth `259`, horizontal overflow present.
- Narrow width: drawer clientWidth `191`, scrollWidth `211`, horizontal overflow present.

Effect-add button clipping measured by scrollWidth vs clientWidth:

| Button | Normal client/scroll | Narrow client/scroll |
|---|---:|---:|
| `+ EQ 3` | `39/39` | `27/36` |
| `+ Little Comp` | `39/69` | `27/69` |
| `+ Reverb` | `39/48` | `27/48` |
| `+ De-Esser` | `39/59` | `27/59` |
| `+ Vocal EQ` | `39/57` | `27/57` |

This is visible as truncated button labels and a horizontal scrollbar in the narrow screenshot.

## Network health

- Failed network responses: `0`

## Artifacts

- Main results: `results.json`
- Focused corrected results: `focused_results.json`
- Key screenshots:
  - `01_eq3_default_normal.png`
  - `02_spectrum_playing.png`
  - `f02_mid_drag.png`
  - `f04_input_monitor_active.png`
  - `09_master_independence.png`
  - `f05_layout_normal.png`
  - `f05_layout_narrow.png`


## Focused fix retest resolution

The two failures above were fixed in the current revision and retested in production Chrome. Wheel handling now uses a native non-passive canvas listener: Q changed exactly `0.9 → 1.0`, drawer scrollTop remained `0 → 0`, and console warnings were zero. Narrow-width canvas coordinates now use the actual CSS width: a real held drag moved Mid exactly `1000Hz / 0.0dB → 328Hz / +8.9dB`, with exact handle and theoretical `+5.4423dB` curve alignment. The add-effect row now wraps responsively: normal drawer client/scroll width `241/241`, narrow `191/191`, all five buttons unclipped. Spectrum playback/stop and input-monitor smoke retests passed with clean console/network. See `FIX_RETEST_ADDENDUM.md` and `fix_retest_results.json`.
