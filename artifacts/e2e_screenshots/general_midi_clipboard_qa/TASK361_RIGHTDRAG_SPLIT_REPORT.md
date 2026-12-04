# Task361 right-click/right-drag interaction split QC

Date: 2026-06-26

## Verdict

No implementation defect found in the tested interaction-split scope.

## Assertions

- Simple right-click in cc64 controller lane opened the menu with zero mutation:
  - backend anchors `3 -> 3`, ticks originally `[120,240,360]`;
  - menu visible and fully clamped inside viewport;
  - measured rect `x=262,y=519,width=167.578125,height=130` in viewport `1004x661`.
- Right-drag erase restored documented behavior:
  - right-drag from approximately tick 110 to 380 across painted cc64 anchors erased all three anchors;
  - backend ticks changed `[120,240,360] -> []`;
  - no context menu remained/opened after drag (`menu_count_after_drag=0`).
- Context menu paste still worked once after erase:
  - valid external cc64 payload pasted exactly `(0,5),(240,125)`.
- Arrangement paste noninterference passed:
  - real OS paste inserted audio exactly at tick 1920;
  - spans `[0,1920]`, `[1920,1920]`;
  - GM note count unchanged.
- Console/network health passed:
  - no console errors, page errors, or HTTP 5xx responses.

## Evidence

- `t361_rightdrag_split_results.json`
- `11_t361_rightclick_split_menu.png`
- `12_t361_rightdrag_erase_after.png`
- `task361_rightdrag_split_qc.mp4`
