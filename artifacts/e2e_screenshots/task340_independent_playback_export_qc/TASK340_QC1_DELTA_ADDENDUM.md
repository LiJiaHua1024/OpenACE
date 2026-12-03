# TASK340-QC1 documentation delta recheck

Verdict: **fixed; no remaining task340 playback/export contradiction found in README.md, PARITY_MATRIX.md, or KNOWN_ISSUES.md.**

Checked exact current wording:

- KNOWN_ISSUES now states that browser playback and master/stem export likewise use the exact arrangement-timeline independent mix when unowned overlays are present.
- It still truthfully states that raw per-clip-source substitution remains disabled in that case because no individual clip owns the gap audio.
- README and PARITY use the same semantics: raw clips only when they exactly represent input; otherwise the exact content-addressed independent arrangement-timeline mix applies unowned overlays once without pretending a clip owns them.
- The prior generation-only contrast sentence is gone.

Copied recording exists: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/task340_independent_playback_export_qc/task340_independent_playback_export_qc.mp4`.

Machine-readable result: `task340_qc1_delta_recheck.json`; merged task340 results now have all 41 checks passing.
