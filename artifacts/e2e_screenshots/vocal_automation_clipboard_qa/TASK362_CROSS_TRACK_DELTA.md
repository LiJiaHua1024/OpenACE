# Task362 post-full-suite cross-track paste delta QC

Date: 2026-06-26

## Verdict

No implementation defect found in the tested delta scope.

## Assertions

- Cross-vocal-track marked piano keyboard paste passed:
  - copied two notes in source piano roll;
  - clicked the target vocal track row/card outside the piano;
  - real OS Ctrl+V pasted both notes into the target;
  - exact starts/pitches/lyrics `(0,72,你)`, `(240,74,好)`;
  - both notes owned by expected target clip.
- Valid automation payload still pasted while hovering automation and was not stolen by piano:
  - dynamic points exact `(0,0.3,linear)`, `(240,0.7,step)`;
  - target piano note count unchanged.
- Malformed marked piano payload was loud and zero-mutation even with pointer outside piano:
  - exact error `system clipboard contains invalid OpenACE note data; paste was not changed`;
  - notes and automation unchanged.
- Arrangement paste noninterference passed:
  - real OS paste inserted audio exactly at tick `1920`;
  - spans `[0,1920]`, `[1920,1920]`.
- Console/network health passed:
  - no console errors, page errors, or HTTP 5xx responses.

## Evidence

- `t362_cross_track_delta_results.json`
- `05_t362_cross_track_malformed.png`
- `06_t362_cross_track_final.png`
- `task362_cross_track_delta_qc.mp4`
