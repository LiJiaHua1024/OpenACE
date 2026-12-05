# Task361 context-menu fix delta QC

Date: 2026-06-26  
Scope: verification of the two previously reported context-menu defects plus focused clipboard/interference regression.

## Verdict

No implementation defect found in the tested delta scope.

## Fixed-defect verification

### 1. Viewport clamping

Right-clicking near the bottom of the cc64 controller lane now opens the menu fully inside the visible viewport.

Measured menu rect: `x=374, y=519, width=167.578125, height=130` inside viewport `1004x661`. All four entries were visible; `Copy anchors` was clickable and copied exact points `(0,20),(120,90),(240,40)`.

Visual proof: `09_t361_context_menu_clamped.png`.

### 2. Non-destructive controller right-click

With cc64 count `3`, right-clicking in the controller lane at the x position for tick `120` opened the menu and left backend count unchanged at `3` after a persistence wait. No anchor was erased.

## Regression checks

- Context note copy/paste exactness passed:
  - copied `(0,240,82,90,legato)`, `(240,240,80,96,pizzicato)`;
  - pasted exactly `(960,240,82,90,legato)`, `(1200,240,80,96,pizzicato)`.
- Context controller paste exactness passed:
  - count `6`;
  - pasted segment `(720,20),(840,90),(960,40)`;
  - IDs unique.
- Malformed marked payload through context paste passed:
  - exact error `system clipboard contains invalid OpenACE MIDI data; paste was not changed`;
  - zero backend mutation.
- Arrangement noninterference passed:
  - real OS paste inserted audio exactly at tick `1920`;
  - spans `[0,1920]`, `[1920,1920]`;
  - GM note count unchanged.
- Layout/console/network health passed:
  - horizontal overflow `0` at client width `1004`;
  - no console errors, page errors, or HTTP 5xx responses.

## Evidence

- `t361_context_fix_results.json`
- `09_t361_context_menu_clamped.png`
- `10_t361_context_fix_final.png`
- `task361_context_fix_qc.mp4`
