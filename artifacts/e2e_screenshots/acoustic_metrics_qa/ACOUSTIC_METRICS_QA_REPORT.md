# Quantitative Acoustic Validation QA

No product defect found.

## Different-pitch contiguous notes

Visible browser render of two contiguous notes (`60` then `64`) completed. Job row visibly showed:

```text
acoustics: onset 20ms med / 40ms max (2/2); pitch 0¢ med / 10¢ p95
```

Exact job/metrics facts:

- job `job_07f58907604e`, project `project_0da65c011034`, status `completed`
- onset measured/unmeasured/note count: `2/0/2`
- onset median/max: `20.0ms / 40.0ms`
- pitch measured frames: `100`
- pitch median/p95: `0.0¢ / 10.0¢`
- `acoustic_metrics.json`, `f0.json`, and diagnostic files exist
- diagnostic visibly rendered under `ACOUSTIC X-RAY`
- after reload, the same row and diagnostic persisted

## Same-pitch contiguous pair

- job `job_45eb7ecb2d33`, project `project_01c8ea523c5b`, status `completed`
- onset measured/unmeasured/note count: `1/1/2`
- the second same-pitch contiguous onset was truthfully unmeasured rather than fake-perfect
- pitch measured frames: `100`
- metrics/f0/diagnostic files exist

## Runtime health

- browser console errors/warnings: `[]`
- failed browser responses: `[]`
- layout exact: `innerWidth=1280`, document/body scrollWidth `1280`
- backend log scan: no traceback/error/exception lines

Artifacts: screenshots `01_acoustic_metrics_row_diagnostic.png`, `02_metrics_persist_after_reload.png`; exact results in `acoustic_metrics_results.json`; recording `/home/ubuntu/screencasts/acoustic-metrics-qa/acoustic-metrics-qa-edited.mp4`.
