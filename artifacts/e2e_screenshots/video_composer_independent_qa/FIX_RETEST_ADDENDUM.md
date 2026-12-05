# Video Composer Fix Retest Addendum

Focused retest of the two defects reported in the independent QA. Production build, visible Chrome, fixture backend port 8931, project `project_236bcc27e708`.

## Result

Both reported defects are fixed in this retest. No new defect was observed in the focused regression.

## Evidence

### Auto-scroll fix

After switching away from Session 1 and back through session history:

- `scrollHeight`: `292`
- `clientHeight`: `136`
- expected bottom scroll position: `156`
- actual `scrollTop`: `156`
- latest message bottom `652.6875` vs container bottom `653.125`
- latest message visible: `true`

Screenshot: `12_fix_retest_autoscroll.png`

### Topmost overlapping clip hit fix

Precondition:

- hidden/lower `clip_e7529f5c5475`: start `480`, duration `1920`
- visible/top `clip_ebeb23ff12b0`: start `480`, duration `1920`

A real body drag at canvas-relative `(250,75)` moved only `clip_ebeb23ff12b0` to start `2400`; `clip_e7529f5c5475` remained at `480`.

Screenshot: `13_fix_retest_overlap_top_moved.png`

### Non-overlap regression

Using the now-separated visible clip:

- body drag moved it `2400 → 2880`; Ctrl+Z restored `2400`
- fade-in handle drag wrote fade-in `120` ticks; Ctrl+Z restored `0`
- final undo restored the original overlapped positions exactly

Console errors: `0`; failed network responses: `0`.

Machine-readable evidence: `fix_retest_results.json`.
