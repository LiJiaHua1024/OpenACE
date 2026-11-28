# Task165 Blank-Area Absolute Pitch QA

Visible Chrome/CDP test against fixture backend `http://127.0.0.1:8787`, project `project_d3141b962614`. No implementation files were modified.

## Product defect found

### Invalid `absolute_pitch` is accepted through the whole-project API

A whole-project `PUT /api/projects/project_d3141b962614` containing:

```json
{"ticks":3000,"value":0.0,"curve":"linear","voiced":true,"absolute_pitch":128.0}
```

returned HTTP `200` and persisted the invalid point. The schema/editing rule says valid MIDI pitch must be `[0,127]`; the API should reject this with an actionable validation error. The test project was restored exactly afterward (`restored_exact=true`).

## Passing assertions

- Blank-area freehand stroke was drawn with the visible pitch brush. Readout exact: `960 ticks · absolute 66.00 voiced pitch`.
- All 21 initial blank stroke points were exact `absolute_pitch=66.0`, `value=0.0`, `voiced=true`.
- Undo removed the stroke exactly; redo restored it exactly; reload persisted it exactly.
- The faint white absolute overlay was visibly present only outside the written note; the note interior was masked out in `03_absolute_pitch_rendered.png`.
- A written MIDI-60 note created over the blank absolute MIDI-66 stroke rendered measurably at MIDI 66:
  - median measured frequency: `369.9944227116344 Hz`
  - measured MIDI: `66.0`
  - written MIDI: `60.0`
  - render job: `job_fa96a1e8df5a`, completed
- Note-internal legacy regression passed. A stroke drawn at MIDI 65 inside a MIDI-60 note produced 21 points exactly `value=500.0`, `absolute_pitch=null`, `voiced=true`; readout exact: `1900 ticks · +500¢ voiced pitch`.
- Alt blank stroke semantics passed. Readout exact: `2880 ticks · absolute 64.00 voiceless pitch`; 21 points exact `absolute_pitch=64.0`, `value=0.0`, `voiced=false`.
- Pitch eraser removed the original blank absolute stroke and Alt stroke while preserving the 21 note-internal legacy points.
- After rendering the final state and reloading, console errors/warnings were `[]`, failed browser responses were `[]`, and layout was exactly `innerWidth/docScrollWidth/bodyScrollWidth = 1280/1280/1280`.
- Backend log scan found no traceback/error/exception lines.

## Notes

- During an intentionally stale-render state, `/rendered-f0` returned the designed HTTP 409. After rendering the final edited state, reload was completely clean; this is not counted as a product defect.
- Eraser leaves neutral boundary automation points outside erased spans. They did not alter the tested note-internal legacy behavior and are consistent with range-boundary preservation behavior.

## Artifacts

- Recording: `/home/ubuntu/screencasts/task165-blank-absolute-pitch-qa/task165-blank-absolute-pitch-qa-edited.mp4`
- Blank overlay: `01_blank_absolute_overlay.png`
- Reload persistence: `02_blank_absolute_reload.png`
- Overlay masked inside note/render state: `03_absolute_pitch_rendered.png`
- Legacy internal stroke: `04_legacy_note_internal_stroke.png`
- After erase: `05_after_blank_erase.png`
- Final runtime state: `06_final_runtime_state.png`
- Final visible notes: `07_final_notes_visible_scrolled.png`
- Exact JSON results in `/tmp/task165_*_results.json` and this artifact directory's source screenshots.
