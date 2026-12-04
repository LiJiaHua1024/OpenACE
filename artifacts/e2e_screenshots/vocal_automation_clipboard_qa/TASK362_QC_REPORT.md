# Task362 independent QC: vocal automation clipboard + piano paste interference fix

Date: 2026-06-26  
Scope: visible-Chrome production-build QC of persistent/system-aware vocal automation clipboard and hover-scoped piano paste regression.

## Verdict

No implementation defect found in the tested scope.

## Assertions

- Dynamic exact copy payload passed:
  - lane `dynamic`, span `480`;
  - points `(0,0.2,linear)`, `(240,0.8,step)`, `(480,0.5,linear)`;
  - browser-local storage written.
- Unrelated-text keyboard fallback passed through real OS paste event:
  - count `6`;
  - exact pasted segment `(960,0.2,linear)`, `(1200,0.8,step)`, `(1440,0.5,linear)`.
- Valid external precedence + target-span replacement passed through visible Paste button:
  - count remained `6`;
  - replacement segment `(960,0.9,linear)`, `(1200,0.1,step)`, `(1440,0.6,linear)`.
- Undo/redo passed with paste-operation grouping correctly accounted for:
  - undo returned to first six-point paste `(960,0.2),(1200,0.8),(1440,0.5)`;
  - redo restored external replacement `(960,0.9),(1200,0.1),(1440,0.6)`.
- Reload persistence + unrelated fallback passed:
  - count `9`;
  - restored segment `(1920,0.2,linear)`, `(2160,0.8,step)`, `(2400,0.5,linear)`.
- Lane mismatch loud no-op passed:
  - exact error `copied automation belongs to dynamic; switch lanes before pasting`;
  - pitch lane unchanged.
- Pitch copy exactness including voiced flags passed:
  - lane `pitch_cents`, span `480`;
  - `(0,-120,linear,voiced=true)`, `(240,80,step,voiced=false)`, `(480,140,linear,voiced=true)`.
- Pitch paste exactness including voiced flags passed:
  - `(960,-120,linear,true)`, `(1200,80,step,false)`, `(1440,140,linear,true)`.
- Malformed marked payload loud no-op passed:
  - exact error `system clipboard contains invalid OpenACE automation data; paste was not changed`;
  - zero backend mutation.
- Empty clipboard behavior passed in clean browser context/project:
  - Paste visible;
  - exact error `copy automation first`;
  - count stayed `0`.
- External-only visible Paste passed in clean browser context/project:
  - exact `(0,0.3,linear)`, `(240,0.7,step)`.
- Keyboard/button parity passed:
  - keyboard real ClipboardEvent path pasted dynamic fallback;
  - visible button pasted external/reload/external-only cases.
- Piano-roll note clipboard regression passed:
  - copied two notes;
  - valid external piano payload pasted one `世` note while hovering piano;
  - automation unchanged.
- Arrangement paste noninterference passed:
  - arrangement payload recognized;
  - real OS paste inserted audio exactly at tick `1920`;
  - spans `[0,1920]`, `[1920,1920]`;
  - automation unchanged.
- Signature regression passed:
  - `pytest -q tests/test_signature_lane_e2e.py` rc0 / 1 passed.
- Narrow layout/console/network health passed:
  - horizontal overflow `0` at client width `1004`;
  - no console errors, page errors, or HTTP 5xx responses.

## Permission-failure fallback

A controlled visible-browser simulation forced `navigator.clipboard.readText` to reject after seeding the same versioned browser-local clipboard. Visible Paste fell back correctly and inserted exact points `(480,0.11,linear)`, `(720,0.91,step)`; count `2→4`. This was a controlled simulation rather than a real browser permission prompt. Evidence: `t362_permission_results.json`, `04_t362_permission_fallback.png`.

## Evidence

- `t362_independent_results.json`
- `01_t362_automation_main.png`
- `02_t362_external_only_empty.png`
- `03_t362_final_layout.png`
- `t362_signature_regression.log`
- `t362_permission_results.json`
- `04_t362_permission_fallback.png`
- `task362_automation_clipboard_qc.mp4`
