# Task361 post-QC delta: General MIDI context menu

Date: 2026-06-26  
Scope: only the newly added `.general-midi-context-menu`, plus close interference regressions.

## Verdict

Implementation defects found. Core clipboard exactness and external/system-first paste behavior work when the menu is reachable, but the controller-lane context-menu surface is not safe/reliable yet.

## Defect 1: controller-lane menu opens almost entirely outside the viewport

Repro:

1. Open a General MIDI clip in the visible production browser at the normal desktop size (inner viewport about 1004x661).
2. Switch the lane to `Other CC` / `cc64`.
3. Right-click in the controller lane near the bottom of the canvas.
4. The menu opens at cursor y without upward clamping.

Observed: menu rect approximately `x=374,y=651,width=168,height=130` in a viewport of height `661`; only about 10 px were visible. Playwright could not click `Copy anchors` because it was outside the viewport. Screenshot `05_t361_context_menu_bottom_right.png` shows only a thin sliver of the menu at the bottom edge.

Impact: controller context entries are unreachable when right-clicking in much/all of the controller lane, which is exactly where anchor copy/paste users will click.

## Defect 2: right-clicking a controller tick erases anchors while merely opening the menu

Repro:

1. In the empty target project, paste the valid external controller payload so cc64 anchors exist at ticks `[0,240]`.
2. Reload/open the clip and switch to `Other CC` / `cc64`.
3. Right-click in the controller lane at the x position corresponding to tick `240` (no drag).
4. Menu appears, but backend cc64 count changes `2 -> 1`; remaining ticks are `[0]`.

Observed evidence: `t361_context_delta_erase_evidence.json` and screenshot `08_t361_rightclick_erase_check.png`. Static cause is consistent with `onPointerDown` treating every right-click in the controller lane as erase mode before `onContextMenu` opens the menu.

Impact: merely opening the context menu can destructively delete musical controller data.

## Passing checks

- Baseline velocity-lane menu visibility: visible, near cursor, inside viewport at safe position, controller entries hidden, outside pointerdown dismissal worked.
- Context copy/paste notes exactness: copied `(0,240,82,90,legato)` and `(240,240,80,96,pizzicato)`; pasted at `(960,1200)` unchanged with fresh IDs; menu closed.
- Context copy/paste controller exactness when menu was reachable at the top of the lane: copied `(0,20),(120,90),(240,40)`; pasted at `(720,20),(840,90),(960,40)` with unique IDs.
- Valid external-only note payload through context paste with empty internal clipboard: exact `(0,120,67,101,mute)`, `(120,120,69,93,scoop)`.
- Valid external-only controller payload through context paste with empty internal clipboard: exact `(0,5),(240,125)`.
- Malformed marked payload through context paste: exact loud error `system clipboard contains invalid OpenACE MIDI data; paste was not changed`; zero backend mutation.
- MIDI clip-name input copy/paste was not intercepted; zero note/controller mutation.
- Arrangement real-OS paste noninterference: audio clip pasted exactly at tick 1920, spans `[0,1920]` and `[1920,1920]`; GM note count unchanged.
- Signature regression: `pytest -q tests/test_signature_lane_e2e.py` rc0 / 1 passed.
- Narrow layout/console/network: horizontal overflow 0, no console errors, page errors, or HTTP 5xx.

## Evidence

- `t361_context_delta_results.json` — first probe, including exact note copy/paste and the placement click failure.
- `t361_context_continue_results.json` — continuation matrix.
- `t361_context_delta_erase_evidence.json` — destructive right-click proof.
- `05_t361_context_menu_bottom_right.png` — visual viewport-overflow proof.
- `06_t361_context_empty_final.png` — empty-project external/malformed/input evidence.
- `07_t361_context_final_layout.png` — final arrangement/layout evidence.
- `08_t361_rightclick_erase_check.png` — destructive right-click surface.
- `t361_context_signature_regression.log` — focused signature regression.
