# EQ3 Graph Focused Fix Retest Addendum

Retested the current uncommitted revision after the local wheel/canvas-width/add-button fixes. The page loaded the current production bundle `assets/index-D5u3eSMI.js`, matching `frontend/dist`. Product code was not modified.

## Result

All focused regression checks passed. The two failures reported in the first task-222 pass are fixed.

## Exact results

### Wheel handling

- Real upward wheel over the narrow-layout mid handle changed Q exactly `0.9 → 1.0`.
- Passive listener warnings: `0`.
- New console messages during the wheel action: `0`.
- FX drawer scrollTop remained exactly `0 → 0`, confirming the wheel was consumed by the canvas rather than scrolling the drawer.

### Narrow drag exactness and alignment

At 1024×768, after pre-focusing Mid so the drawer layout was stable:

- Real held drag `-25px,-20px` from `1000Hz / 0.0dB` produced expected and actual backend values exactly `328Hz / +8.9dB`.
- No initial jump: frequency remained `1000` and gain `0.0` immediately after mouse-down before movement.
- The redrawn mid-handle center pixel at the calculated narrow-width coordinate exactly matched the expected yellow `[255,211,110]`.
- The visible 500Hz curve point matched the theoretical combined RBJ response location at `+5.4423dB`; exact bright curve pixels were present at the calculated position.

### Layout overflow/buttons

Normal 1400px width:

- Drawer clientWidth/scrollWidth exactly `241/241`.
- Horizontal overflow: none.
- All five add buttons unclipped; each measured clientWidth/scrollWidth `105/105`.

Narrow 1024px width:

- Drawer clientWidth/scrollWidth exactly `191/191`.
- Horizontal overflow: none.
- All five add buttons unclipped; each measured clientWidth/scrollWidth `80/80`.
- Buttons wrap into a readable responsive grid.

### Spectrum/input-monitor smoke

- Inactive canvas hash stable: no fake motion.
- Playing pink-noise canvas hash changed across frames.
- Stopped canvas hash stable again.
- Input-monitor score changed `23962 → 37664` when enabled and returned exactly `23962` when disabled.

### Health

- Console errors: `0`
- Failed network responses: `0`

## Evidence files

- Results: `fix_retest_results.json`
- Narrow layout: `fix_01_layout_narrow.png`
- Held narrow drag: `fix_02_narrow_mid_drag_held.png`
- After wheel: `fix_03_after_wheel_narrow.png`
- Playback spectrum: `fix_04_spectrum_playing.png`
- Input-monitor spectrum: `fix_05_input_monitor_active.png`
