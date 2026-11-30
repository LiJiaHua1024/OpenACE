# Vocal Unison Independent QA

## Verdict

The Unison editing/rendering vertical slice mostly works, but one concrete blocking defect was found: **the browser and server vocal render fingerprints do not match, so a freshly completed render is immediately shown as stale**. No implementation files were modified.

## Defect: fresh render is always shown stale because browser/server fingerprints differ

### Exact reproduction

1. Open a vocal project with notes and a reference voice.
2. Enable Unison and configure two rows.
3. Click **Render vocal** in the production frontend.
4. Wait for the job to complete.

### Observed

- Render job completed successfully.
- Backend stored fingerprint: `ab1933a5c03c9997`.
- Backend recomputed fingerprint at the same project state: `ab1933a5c03c9997` — equal.
- Browser fingerprint algorithm recomputed at the same project state: `5c09adb75f705ffa` — different.
- The track card visibly showed `STALE RENDER` and the Voice panel showed the stale-render warning immediately after the supposedly fresh render.

Root-cause evidence: the canonical backend payload includes `"curve_mid_bpm":null` in each normalized tempo point, while the frontend tempo-map normalization omits `curve_mid_bpm`. The rest of the compared canonical payload matched in this fixture.

Impact: render freshness is not truthful in the browser. The requested “fresh after render, stale after Offset edit” behavior cannot be validated as a user-visible transition because it is already stale before the Offset edit. Backend fingerprint input did change when Offset changed (`ab1933a5c03c9997` at 20ms to `7187efbaa4066a61` at 26ms), proving Offset is included in the backend fingerprint input, but the UI cannot represent the fresh baseline correctly.

Evidence: `07_render_completed.png`, `results.json`.

## Passed coverage

### Enable/seed semantics

- Enabling Unison seeded exactly one row.
- Seeded row used the current assigned voice exactly:
  - voice id `voice_0f4255a8f15e`
  - reference path `/tmp/openace-unison-data/voices/voice_0f4255a8f15e_Unison_Ref_A.wav`
- Defaults were exactly Offset `12ms`, Spread `0.5`.
- UI row count was exactly `1`.

### Slider/control ranges and synchronization

DOM control ranges matched backend validation:

- Offset: min `0`, max `50`, step `1`.
- Spread: min `0`, max `1`, step `0.01`.
- Per-voice gain: min `0`, max `2`, step `0.01`.

Slider edits synchronized exactly between UI and backend. Note: the first automated numeric expectation was a harness artifact because clicking the center of a range input intentionally moved the thumb before pressing ArrowUp; UI/backend values remained identical.

### Add/edit/reorder/delete rows

- Add unison voice created rows up to exactly `8`; the Add button became disabled at 8.
- Deleting rows reduced state exactly back to `2` while Unison remained enabled.
- Voice-library assignment worked with real uploaded references.
- Reordered rows persisted as `Unison Ref B` then `Unison Ref A` before the later clear/reseed test.
- Gain edit persisted as `0.8` on the intended row.
- Fresh row ids/paths were present; no shared-row mutation was observed.

### Layout

Normal 1400×900:

- right panel `clientWidth/scrollWidth = 311/311`
- unison panel `287/287`
- rows `287/287`
- add button `285/285`

Narrow 1024×768:

- right panel `269/269`
- unison panel `245/245`
- rows `245/245`
- add button `243/243`

Screenshots were visually inspected; rows are dense but controls remain visible and no horizontal overflow/dead buttons were found.

### Reload persistence

Reload preserved exactly:

- two rows
- voice order and gains
- Offset `26ms` / Spread `0.51` at that stage
- selected voice ids in the UI

### Disable/re-enable semantics

Disabling Unison cleared settings exactly as documented:

- rows `0`
- Offset reset `12ms`
- Spread reset `0.5`
- UI rows `0`

Re-enabling reseeded exactly one row with the current voice/reference path.

### Render execution and output

A real UI click on **Render vocal** created a job that completed:

- status `completed`
- output `/tmp/openace-unison-data/renders/project_7eaff0f8a8b9/job_98a3300b4eac/vocal.wav`
- output exists
- `unison_layer_1.wav` exists
- `unison_layer_2.wav` exists
- mixed output shape `[36240, 2]` at `24000Hz`
- peak `0.47986817359924316`
- max left/right difference `0.4152261018753052`, confirming real stereo spread in the mixed output

Both layer files exist and are mono `36000` samples. They are byte-identical in fixture mode because the fixture engine does not model different reference timbres; this is not treated as a product failure. The independent-render call behavior is already covered by focused backend tests, while browser QA verifies the mixed output path/files.

### Undo/redo

Undo/redo changed the Offset state correctly:

- stale edit state: backend Offset `26ms`
- undo: backend Offset `20ms`
- redo: backend Offset `26ms`

Backend fingerprint input changed accordingly. However, the user-visible fresh/stale transition could not pass because of the fingerprint mismatch defect above.

### Health

- Console errors: `0`
- failed network responses: `0`

## Artifacts

- `results.json` — consolidated exact measurements.
- `control_attributes.json` — DOM control bounds/state.
- `01_enabled_seed.png`
- `02_eight_rows_limit.png`
- `03_rows_edited_reordered.png`
- `04_narrow_layout.png`
- `05_reseeded_after_clear.png`
- `06_render_setup.png`
- `07_render_completed.png` — visible stale defect after completed render.
- `08_stale_after_offset_redo.png`
