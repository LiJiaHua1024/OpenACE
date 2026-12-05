# task368 local Creative Library sample clips — independent QC

## Verdict

**No concrete defect found in the tested scope.**

## Adversarial checks performed

- Reviewed uncommitted API/CLI/MCP/UI diff, `openace/core/sample_library.py`, focused backend/browser tests, and committed browser evidence.
- Rich vocal preservation probe: lyrics, valid phonemes, pitch curve, techniques, language override, and all six clip Vocal Control lanes (`pitch_cents`, `dynamic`, `air`, `falsetto`, `tension`, `energy`) survived save/insert at the new playhead position.
- Wrong-boundary probes: vocal sample insertion into audio and MIDI targets rejected loudly.
- Negative start, traversal-like sample id, and missing sample id rejected loudly.
- Unsupported/missing non-editable source clip rejected loudly.
- Oversized payload probe: >1 MiB MIDI sample rejected with the explicit local-library bound and left no partial sample directory.
- Existing browser evidence covers save/list/search/truthful metadata/insert at playhead/target track/undo-redo/delete/reload/no-community claims.
- Independent focused rerun: `tests/test_sample_library.py tests/test_sample_library_e2e.py`, rc0, 6/6.

## Notes reviewed but not counted as defects

- MIDI overlap is intentionally supported elsewhere in OpenACE with overlap/crossfade logic, so sample insertion does not need vocal-style overlap rejection.
- Volume/pan remain track mix automation rather than clip-owned Vocal Control; the vocal clipboard design documents that boundary.
- Exact-path-style sample ids are sanitized; traversal-like ids cannot escape the local sample root.

## Evidence

- `t368_core_probe.json`
- `t368_core_probe_output.txt`
- `t368_focused.log`
- Existing committed browser evidence under `artifacts/e2e_screenshots/sample_library_qa/`
