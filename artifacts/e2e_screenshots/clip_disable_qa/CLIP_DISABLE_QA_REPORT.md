# Clip Disable/Enable QA Report

## Summary

Browser QA of the uncommitted task-205 clip disable/enable implementation was executed in visible Chrome against the restarted backend and cache-busted production frontend. Two real generated sine-wave clips were placed overlapping on one audio track: 440 Hz at tick 0 and 880 Hz at tick 960, each 1920 ticks/2 seconds.

All required functional checks passed in the final controlled run. No console errors or failed network responses were observed.

## Quantitative evidence

- Baseline project: two clips on one audio track, starts `0` and `960`, durations `1920` ticks, overlap `960` ticks.
- Baseline playback: transport advanced to `00:01.81`; loudness available at about `M -12.2 / S -12.5 / max -12.5`.
- Baseline master export: 3.0 s, 48000 Hz, max `0.263999`; 440 Hz peak `4457.43`, 880 Hz peak `4452.97`, ratio `1.001`.
- First clip disabled: canvas cyan-pixel count fell from `2616` baseline to `1109`; clip visibly dark with `Disabled` badge.
- Disabled-state crossfade pixels in overlap: `0`; after re-enable: `108`.
- Disabled-state master export: 3.0 s, 48000 Hz, max `0.218091`; 440 Hz peak `0.1005`, 880 Hz peak `6290.54`, ratio `0.00001598` — the disabled 440 Hz clip was omitted.
- Keyboard re-enable after deliberate click selection: backend state became `[false, false]`; active element before key was `BODY`.
- Keyboard re-disable: backend state became `[true, false]`.
- Mixed selection Ctrl+click then `0`: `[true, true]` — mixed selection disabled all.
- All-disabled selection then `0`: `[false, false]` — all-disabled selection enabled all without re-clicking, indicating selection remained sane/preserved.
- One Ctrl+Z: `[true, true]`, restoring the immediately prior all-disabled state.
- Reload persistence: `[true, true]` persisted.
- Input-focus guard: pressing `0` inside title input left `[true, true]` unchanged.
- Context menu: `Enable clip 0` visible; menu bounds `204×262` at `(300,133)`, inside `1004×613` viewport, not clipped.
- Context Enable click: backend state changed `[true, true] → [false, true]`; second clip was then restored, ending clean at `[false, false]`.
- Console errors: `[]`; failed network responses: `[]`.

## Caveat

An initial script run had one repeat-toggle wait timeout. Focus/state were not captured in that run, and the behavior did not reproduce in the subsequent deliberate test where the active element was verified as `BODY`; repeated keyboard toggles and group toggles then passed consistently. This is treated as a non-reproduced harness/timing ambiguity rather than a proven product defect, but it is disclosed conservatively.

## Verdict

No confirmed product defect found in the tested clip disable/enable implementation.
