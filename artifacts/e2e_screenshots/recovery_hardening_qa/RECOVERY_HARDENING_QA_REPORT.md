# Durable Recovery Hardening QA — Separation Atom

## Verdict

No product defect found in the durable-recovery hardening delta. The separation recovery atom adopted existing outputs without re-running the fixture engine, completed idempotently, preserved exactly one set of tracks/clips/metadata, and remained playable after reload.

## Kill/restart recovery atom

- Project: `project_b003fc7a095f`
- Job: `job_27ff927adc93`
- Mode: `separate`
- Backend was killed after outputs and arrangement integration already existed, while durable job state was:
  - `status=running`
  - `progress=0.92`
  - `message=writing acoustic diagnostic`
- Pre-kill project state already contained exactly:
  - one `Separated vocal — instrument_layer_recovery_input` lane
  - one `Separated instrumental — instrument_layer_recovery_input` lane
  - one `Separated vocal` clip at `start=0`, `duration=7680`
  - one `Separated instrumental` clip at `start=0`, `duration=7680`

## Recovery/adoption result

After backend restart, recovery samples were:

```text
running 0.92 adopting existing recovered stems
completed 1.0 completed; adopted existing recovered separated tracks
```

Exact completion message:

```text
completed; adopted existing recovered separated tracks
```

Adoption without regeneration was confirmed by unchanged SHA-256 hashes for both stem files:

- `separated_vocal.wav` pre/post hash identical: `62ce7f7d14c4c1101b32e08cddadd9c116536f0d6346a1c3372f4d839bcca342`
- `separated_accompaniment.wav` pre/post hash identical: `de37f7e066087e82a826094376cdb7ee03071ef9ffea5f098660bba218e8e027`

## Idempotency/project-state assertions

- exactly one job-created vocal lane: true
- exactly one job-created instrumental lane: true
- job-created clip labels exact: `['Separated vocal', 'Separated instrumental']`
- exactly one clip per stem: true
- exactly one `stem_separations` metadata entry for the job: true
- no duplicate lanes/clips after reload

## Audio measurements

```json
{
  "Separated vocal": {
    "duration_seconds": 8.0,
    "sample_rate": 24000,
    "rms": 2.1452938546715434e-05,
    "peak": 3.0517578125e-05
  },
  "Separated instrumental": {
    "duration_seconds": 8.0,
    "sample_rate": 24000,
    "rms": 0.10606603974856375,
    "peak": 0.1500244140625
  }
}
```

The vocal stem is quiet because the synthetic source energy is mostly below the fixture's 500 Hz split; the combined arrangement playback was non-silent.

## Playback/reload/browser health

- Initial playback attempts hit the audio-output-clock watchdog. A control music project and a fresh normal-separation project both played successfully, and the recovered project then played successfully on retry, so this was transient browser/audio-engine startup behavior rather than recovery integration corruption.
- Successful recovered-project playback reached `2.2.3 / 00:02.51` with loudness approximately `M -22.3`, `S -22.6`, `max -22.3`.
- Reloaded visible state retained exactly one separated-vocal and one separated-instrumental lane/clip.
- Browser console errors/warnings: `[]`
- Failed browser responses: `[]`
- Backend log error scan: no traceback/error/exception lines.

## Artifacts

- `01_recovered_separation_tracks.png`
- `02_recovered_separation_playback.png`
- `03_recovered_state_after_reload.png`
- `separation_recovery_results.json`
- Recording: `/home/ubuntu/screencasts/separation-recovery-hardening-qa/separation-recovery-hardening-qa-edited.mp4`
