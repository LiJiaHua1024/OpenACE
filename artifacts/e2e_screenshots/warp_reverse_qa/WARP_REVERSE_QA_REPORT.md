# Warp-Active Reverse Browser QA

## Verdict

No functional product defect was proven. Reverse now succeeds while non-destructive warp is active, preserves the arrangement object, mirrors warp/output-crop/fade state correctly, keeps warp editable, survives undo/redo/reload, and does not break ordinary non-warp Reverse.

## Fixture and pre-reverse state

A 3.000s asymmetric click fixture was imported through the browser UI. Warp was enabled and edited through the Audio Clip Editor:

- input unwarped length: `3.0s`
- output end: `3.5s`
- markers before first reverse: `0→0`, `0.995192→1.5`, `3.0→3.5`
- nonzero output crop: start `0.5270833333s`, end `3.1479166667s`
- arrangement/clip geometry before reverse: `start_ticks=506`, `offset_ticks=506`, `duration_ticks=2516`
- fades before reverse: outer `120/240` ticks, warp-source snapshot `120/240` ticks
- BPM: `120.0`

## Exact first-reverse results

Reverse was clicked in the visible editor while warp was active; it succeeded without asking the user to disable warp.

- arrangement start unchanged: `506 → 506` ticks
- arrangement duration unchanged: `2516 → 2516` ticks
- warp remained active: `true`
- BPM unchanged: `120.0`
- markers mirrored exactly to `0→0`, `2.004808→2.0`, `3.0→3.5`
- output crop offset mirrored exactly: crop start became `0.3520833333s`, `offset_ticks=338`
- outer fades swapped exactly: `120/240 → 240/120`
- warp-source snapshot fades swapped exactly: `120/240 → 240/120`
- generated unwarped reversed reference matched exact time-reversal of the fixture: correlation `1.0`
- rendered proxy duration exactly matched the warped output graph: `3.5s`
- editor peak sequence correlated with reversed pre-reverse peaks at `0.8255`, versus `-0.0363` unreversed; strong transient direction visibly flipped

## Editing, undo/redo, reload, playback

- A second reverse restored the original orientation/geometry (`offset_ticks=506`, fades `120/240`, interior marker `0.995192→1.5`) while keeping warp active.
- In-session Ctrl+Z/Ctrl+Shift+Z after reverse restored the expected reversed/unreversed marker, crop, fade, and unwarped-reference states coherently.
- Undo/redo proxy files were re-rendered under new paths, but their audio exactly matched the expected states: correlation `1.0`, max sample difference `0.0`, duration `3.5s`.
- After reversal, a real held mouse drag moved the interior marker from target `1.5s` to `1.75s`; source stayed `0.995192s`, output end stayed `3.5s`, proxy duration stayed `3.5s`, and the path changed after render.
- Reload preserved path, start/offset/duration ticks, fades, warp-active state, BPM, markers, slide state, and warp-source snapshot exactly.
- Playback smoke: transport entered `playing`, advanced to `00:01.14`, and stopped cleanly. This was not an audio-quality assessment.

## Arrangement visual check

The editor waveform reversal is clear. Arrangement clips are vertically small, but the arrangement waveform/fade rendering also changed; the amplified arrangement difference crop shows mirrored interior transient positions and swapped edge fade slopes. A warm repeat active-warp reverse completed in `0.718s`.

## Non-warp regression

A truly fresh non-warp clip was reversed through the same visible editor control:

- warp remained inactive: `false`
- start unchanged: `0` ticks
- duration unchanged: `2880` ticks
- output audio exactly reversed: correlation `1.0`
- repeat non-warp reverse completed in `0.458s`

## Caveats / harness notes

- No console errors and no failed network responses were captured.
- One cold/cache-busted active-warp reverse request took about `54s` during a heavily loaded page startup. The same kind of active-warp reverse later completed in `0.718s`, so this is an unexplained environmental/cold-load latency anomaly rather than a proven feature defect.
- Two initial harness probes are marked invalid in `results.json`: one reloaded before undo (which legitimately clears local undo history), and one regression attempt selected the still-current main project before the New-project selection refreshed and added an extra unwarped copy lane there. Corrected in-session/fresh-project probes are the valid evidence above; the extra lane did not affect quantitative clip-state assertions.

## Key images

| Before reverse | After reverse |
|---|---|
| ![before](https://app.devin.ai/attachments/0a8610f6-ab95-446a-94ad-eda4fb6e769a/before_reverse.png#w=1004&h=661) | ![after](https://app.devin.ai/attachments/17b5d680-8ffa-4080-bfb4-eef5972db72e/after_reverse.png#w=1004&h=661) |

Post-reverse marker edit:

![post-reverse edit](https://app.devin.ai/attachments/16a2dc72-3c73-4986-b750-9b36116d9fee/post_reverse_marker_edited.png#w=1004&h=661)

Amplified arrangement difference:

![arrangement diff](https://app.devin.ai/attachments/4fa9ec05-19f8-4147-8aef-a0cdb2eb5957/arrangement_high_diff_x8.png#w=1396&h=92)
