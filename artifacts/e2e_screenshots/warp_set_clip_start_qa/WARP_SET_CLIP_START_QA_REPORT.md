# Warp Set as Clip Start QA

Real-browser adversarial QA after rebuilding the frontend and restarting the fixture backend. A transient-rich click clip was imported through the UI, then given a nonidentity warp `0→0, 2→3, 8→8` before using the context-menu Set as clip start action.

## Result

No product defects found.

## Quantitative evidence

The right-click target was `1.491329s` (one-pixel input quantization from nominal `1.5s`). Backend inverse math computed:

- cut source `0.994220s`
- cut target `1.491329s`
- preserved marker count `4`

Verified after the operation:

- arrangement start fixed at `0` ticks
- output duration `6248` ticks, exactly matching `(8 - cut_target) × 960`
- proxy length `6.5086667s`, matching expected `6.508671s` within `4.4µs`
- new active start marker `0→0` existed
- previous start marker persisted as signed out-of-range `-0.994220 → -1.491329` in project JSON
- only the active three-marker chain was visible in the editor; the negative marker was hidden
- unwarped snapshot cropped exactly to offset `954` ticks and duration `6726` ticks
- audio before the cut no longer played: original strong transients at `0.200s` and `0.700s` were absent; first surviving original transient at `1.200125s` appeared at `0.295042s`, matching piecewise-warp prediction `0.308859s` within `13.8ms` (normal transient/analysis-frame tolerance)
- Undo restored the exact pre-operation clip; Redo restored the exact post-operation clip
- reload preserved markers/path/duration exactly

Subsequent editing regression:

- interior and end drags both rendered successfully
- both browser marker-edit payloads included the hidden negative marker
- hidden negative marker remained in project JSON after both drags
- endpoint drag changed duration truthfully (`6411` ticks)

Disable/reset regression:

- Disable restored the cropped original media path exactly, with cropped offset `954` and duration `6726` ticks—not the pre-crop full `7680` ticks
- Re-enable plus Reset intentionally cleared hidden/edit markers and left exactly two identity endpoints for the cropped input

Validation regression:

- CLI `--set-clip-start 0` rejected: `Set as clip start requires a position inside the warped clip boundaries`
- direct MCP-layer `set_clip_start=999` rejected with the same message
- neither invalid call mutated the clip

One playback attempt started without the recurring watchdog. Console and failed-network lists were empty; backend scan was clean; layout remained normal.

## Harness note

The first run reached the reset step but then used the wrong CLI executable name (`openace` rather than `openace-tool`). A fresh rerun completed end-to-end; this was a harness issue, not a product defect.

## Artifacts

- `warp_setstart_results.json`
- `01_nonidentity_warp_before.png` through `08_final_layout.png`
