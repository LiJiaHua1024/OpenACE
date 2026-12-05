# Warp Tail Translation Browser QA

## Verdict

Core backend/frontend semantics passed end-to-end. No functional defect was proven. One UX caveat remains: during implicit-tail preview the end handle's semantic target and the ruler endpoint move, but its screen x stays at `100%` because the editor viewport expands; it does not literally slide across the screen in parallel with the interior handle.

## Exact evidence

### 1. Implicit tail follows interior edits

Initial marker chain after enabling warp and inserting an interior marker:

- `0→0`
- `0.995192→0.995192`
- `3.0→3.0`

After a real interior drag:

- `0→0`
- `0.995192→1.25`
- `3.0→3.254808`

Both interior and end moved by exactly `+0.254808s`. Clip duration followed from `2880` to `3125` ticks; end target ticks were `3124.615`, matching the same musical boundary within rounding.

Held-drag DOM preview:

- at interior target `1.125s`, end target preview was `3.130s`
- at interior target `1.25s`, end target preview was `3.255s`
- 180 live preview peaks were rendered in both held states

The end handle x stayed `100%` as the ruler expanded `3.13s → 3.25s`; semantically it followed, visually it remained at the viewport end.

### 2. Tail audio translates, not stretches

Measured rendered proxy transient peaks:

- early before-marker transient: `0.2175s` measured vs `0.2261s` theoretical
- mid tail transient: `1.5025s` measured vs `1.504808s` expected translation, error `-0.002308s`
- late tail transient: `2.8025s` measured vs `2.804808s` expected translation, error `-0.002308s`

If the tail had instead been stretched into the old `3.0s` end, the late transient would have been expected near `2.607194s`. The measured `2.8025s` strongly confirms translation rather than stretching.

### 3. Explicit end pin

After dragging the end explicitly to `4.0s`, an interior drag moved:

- interior `1.5 → 1.75s`
- end stayed exactly `4.0s`
- natural implicit end would have been `3.754808s`
- duration stayed `3840` ticks

This cleanly distinguishes explicit pinning from implicit-tail following.

### 4. Sync-to-project natural tail

With unwarped downbeat `1.4s`, Sync to Project produced:

- `0→0`
- `1.4→2.0` (downbeat aligned to project bar)
- `3.0→3.6`

Natural end was exactly `2.0 + (3.0 - 1.4) = 3.6s`, not the old `3.0s` visible end. Duration followed to `3456` ticks.

### 5. Cropped/zoomed regression

With output crop established (`start_ticks=382`, `offset_ticks=382`) and editor zoomed to `1.5×` (`0.57s–3.03s` viewport):

- interior `2.0 → 2.25s`
- end `3.6 → 3.85s`
- both deltas exactly `+0.25s`
- clip duration increased by exactly `240` ticks
- start/offset stayed unchanged during marker drag

### 6. Tempo retargeting

At 120→100 BPM with implicit end:

- interior became `1.4→2.7` with tick `2160` preserved
- end became `3.0→4.3`
- natural end was exactly `2.7 + (3.0 - 1.4) = 4.3s`

After explicitly pinning end at `4.8s`, 100→110 BPM:

- interior tick `2160` preserved, seconds `2.454545`
- end tick `3840` preserved, seconds `4.363636`
- natural tail would have been `4.054545s`, proving explicit distinction survived retargeting

### 7. Undo/redo/reload/playback/regression

- In-session undo restored pre-drag interior/end `0.995192/3.0`; redo restored `1.25/3.254808`.
- Reload persisted path, geometry, markers, warp source, slide state, warp-active state, and BPM exactly.
- Playback smoke started and reached `00:00.51` before stop; not an audio-quality assessment.
- Endpoint-only reset produced `0→0`, `3→3`; dragging the lone start marker set `warp_slide_seconds=0.272727`, kept exactly two markers, and preserved warp-active state.
- Console errors: `0`; failed network responses: `0`.

## Key images

| Held implicit-tail drag | After release |
|---|---|
| ![held](https://app.devin.ai/attachments/d492997d-1b93-4f17-ac5d-bd496645bd82/implicit_tail_drag_held.png#w=1004&h=661) | ![after](https://app.devin.ai/attachments/39b41c93-def5-4d35-82d1-f42dbcecc468/implicit_tail_after_release.png#w=1004&h=661) |

| Explicit end pinned | Sync natural tail |
|---|---|
| ![explicit](https://app.devin.ai/attachments/9a4184df-8baf-499d-a7ba-7d86545f0419/explicit_strong_after.png#w=1004&h=661) | ![sync](https://app.devin.ai/attachments/2831bac3-da66-4cea-8564-304c37d7bfaa/sync_project_natural_tail.png#w=1004&h=661) |
