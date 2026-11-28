# Instrument-Layer Durable Recovery Recheck

## Verdict

The duplicate durable-recovery defect is fixed in this recheck. No product defect found in the kill/restart recovery atom or the normal-generation regression.

## Recovery atom

- Project: `project_ae21a20b274e`
- Job: `job_4f7478e3310b`
- Mode/track: `instrument_layer` / `synth`
- Backend was killed after integration while durable job state was exactly:
  - `status=running`
  - `progress=0.92`
  - `message=writing acoustic diagnostic`
- Pre-kill project integration already existed:
  - one `ACE-Step Synth` lane
  - one `Synth layer` clip at `start=0`, `duration=7680`
- After restart:
  - job recovered and completed at `progress=1.0`
  - exactly one lane for the job: `ACE-Step Synth`
  - exactly one clip for the job: `clip_98f0c84375af`
  - clip exact: `start=0`, `duration=7680`, `label=Synth layer`
  - no duplicate synth lanes/clips
- Recovered audio exact:
  - duration `8.0s`
  - sample rate `24000Hz`
  - RMS `0.04683162641223719`
  - peak `0.08001708984375`

## Normal-generation regression

- Project: see `normal_generation_recheck_results.json`
- Job: `job_19f37a4cf510`
- Mode/track: `instrument_layer` / `strings`
- Status: completed
- Exactly one job-created lane: `ACE-Step Strings`
- Exactly one job-created clip: `start=0`, `duration=1920`, `label=Strings layer`
- Audio exact:
  - duration `2.0s`
  - sample rate `24000Hz`
  - RMS `0.04683227223201114`
  - peak `0.08001708984375`

## Browser/runtime health

- Visible browser state showed exactly one `ACE-Step Synth` lane and one `Synth layer` arrangement clip.
- Render Jobs card visibly showed `instrument_layer · CI FIXTURE`, `completed · 100%`, `layer: synth`.
- Console errors/warnings: `[]`
- Failed browser responses: `[]`
- Backend log tail: no tracebacks.

## Artifacts

- `14_recovery_recheck_exactly_one_synth_lane.png`
- `15_recovery_recheck_completed_job_card.png`
- `recovery_recheck_results.json`
- `normal_generation_recheck_results.json`
- Recording: `/home/ubuntu/screencasts/instrument-layer-recovery-recheck/instrument-layer-recovery-recheck-edited.mp4`
