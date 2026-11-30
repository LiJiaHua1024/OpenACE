# Video Composer Independent QA Report

Production frontend tested in visible Chrome against fixture backend on port 8931. Fixture mode validates orchestration only; it does not validate real ACE-Step musical quality.

## Concrete defects

### 1. Long Video Composer sessions do not reveal the latest message

Reproduction: open `Session 1` with two completed user/assistant exchanges in the Video Monitor.

Measured DOM state:

- `.video-composer-messages.scrollHeight`: `292`
- `clientHeight`: `136`
- `scrollTop`: `0`
- last message bottom: `837.6875`
- visible container bottom: `682.125`

Thus the latest completed generation is below the visible region and the user must manually scroll. The UI does not auto-scroll or otherwise indicate that the newest message is hidden.

Evidence: `11_session1_scroll_latest_hidden.png` and `deep_results.json`.

### 2. Overlapping generated clips use bottom-first hit testing, so clicking the visible clip moves a hidden clip

Repeated full-video generations intentionally create separate editable clips at identical positions. Canvas drawing iterates clips in array order, so the later clip is visibly on top; `clipAt()` also searches in forward array order, so the earlier hidden clip receives the pointer hit.

Measured reproduction:

- Before drag: `clip_e7529f5c5475` and `clip_ebeb23ff12b0` both occupied start `480`, duration `1920`; `clip_ebeb23ff12b0` was later in draw order and therefore the visible/top clip.
- A real drag at arrangement-canvas relative coordinate `(250,75)` moved hidden `clip_e7529f5c5475` from `480` to `960`, while visible `clip_ebeb23ff12b0` remained at `480`.
- Ctrl+Z restored the pre-drag state exactly.

Evidence: `overlap_hit_results.json`, `09_overlap_hit_after_drag.png`, `10_overlap_hit_after_undo.png`.

This is especially relevant to Video Composer because the disclosed design intentionally creates a new clip for each generation, making exact overlap common when generating repeated full-video cues.

## Passed coverage

- Imported/opened the fixture video project and opened the floating Video Monitor.
- Full-video generation completed through the real UI.
  - job `completed`
  - analysis duration `2.0s`
  - `2` sampled frames
  - arrangement clip initially aligned at start `0`, duration `1920` ticks
- Loop-range generation completed through the real UI.
  - job `completed`
  - analysis source start `0.5s`
  - analysis duration `1.0s`
  - arrangement clip initially aligned at start `480`, duration `960` ticks
- Range label switched exactly between `Full video · 2.00s` and `Loop range · 1.00s`.
- Measurable analysis was present and bounded/truthful: brightness/color/motion/scene-change signals, with no claim of semantic understanding.
- Generated audio files existed with expected durations: full clips `2.0s`, loop clip `1.0s`, fixture sample rate `24000Hz`.
- Empty prompt disabled generation.
- Ctrl+Enter generation worked.
- Music-only boundary was explicit: `Music` enabled; `Sound effects unavailable locally` disabled.
- Session `+` created `Session 2`; history exposed both sessions; switching restored the correct messages.
- Active session and messages persisted across reload.
- Generated clips were mechanically draggable and undoable exactly.
- Server-side stale full-project snapshot merge preserved a concurrently created Video Composer session.
- Normal and narrow layouts had no horizontal overflow and were visually usable.
- Console errors: `0`; failed network responses: `0` in the main deep browser run.

## Harness notes

- One isolated-clip probe initially failed because the harness used JSON rather than multipart upload for the video-import endpoint and then selected the wrong newly created project. That was a harness/setup issue, not product evidence.
- Early drag readings were taken before debounced autosave. Later settled probes showed real clip movement and exact undo.
- The overlap-hit probe intentionally moved and then restored clips using Ctrl+Z; the current ordering in backend JSON may differ from the pristine initial alignment because sorting occurs after drags. Initial correct alignment is preserved in `results.json` and the early screenshots.

## Artifact index

- `results.json` — initial independent full/loop/reload/layout evidence
- `deep_results.json` — session/range/music-only/stale-merge/deep interaction evidence
- `overlap_hit_results.json` — quantitative overlap hit-test defect evidence
- `01_full_generation.png`
- `02_loop_generation.png`
- `03_narrow_layout.png`
- `04_session2_generated.png`
- `09_overlap_hit_after_drag.png`
- `10_overlap_hit_after_undo.png`
- `11_session1_scroll_latest_hidden.png`
