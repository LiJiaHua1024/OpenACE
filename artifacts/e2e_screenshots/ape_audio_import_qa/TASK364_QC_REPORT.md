# Task364 APE import QC report

## Verdict

Core `.ape` arrangement import, browser decode, waveform/transport playback, persistence, backend read, CLI/MCP import, and master-export paths passed adversarial verification. However, this is **not a clean no-defect QC**:

1. **Medium implementation defect:** decoded PCM cache entries survive deletion of the source media and have no lifecycle/eviction bound. The cache is inside the statically served `uploads` tree, so the deleted audio remains present as a WAV cache artifact (and is URL-accessible if its content-hash filename is known).
2. **Medium test reliability/truthfulness defect:** the new production-browser test is not reproducibly green here. Independently it fails because no Playwright `response` event is observed for `/decoded-audio`, even though server logs show HTTP 200 and independent browser probing proves the response can be fetched and decoded. The claimed test-pass state is therefore flaky/inaccurate as written.
3. **Minor reporting mismatch:** `tests/test_audio_file_drag_import.py` contains/passes 7 tests, not 8. The only way to reach 8 is to count the separate browser test, but that browser test failed in independent runs.

## Defect evidence

### Medium: decoded audio cache survives media deletion and remains statically exposed

Exact independent probe:

1. `POST /api/upload` with `openace-sine.ape` -> 200.
2. `GET /api/uploads/{media_name}/decoded-audio` -> 200 and creates `decoded_audio/d39fdfb472ef890a746d3fb301348062fd642ca67aa016fe5742a4f367e6d6a3.wav`.
3. `DELETE /api/media/{media_name}` -> 200.
4. Source `.ape` no longer exists, but the decoded WAV cache still exists with 49,054 bytes.

Exact captured output: `t364_delete_cache_results.txt`.

Because `app.mount("/uploads", StaticFiles(...))` serves the whole uploads tree and the cache lives at `uploads/decoded_audio`, a direct request for the known cache filename returned:

```text
GET /uploads/decoded_audio/d39fdfb472ef890a746d3fb301348062fd642ca67aa016fe5742a4f367e6d6a3.wav -> static_cache_status:200 bytes:49054
```

Evidence: `t364_static_cache_exposure.txt`.

Impact: user-deleted media remains recoverable on disk and potentially over the static server; repeated/large imports also have no cache eviction or size bound. This is a lifecycle/privacy/storage defect even though the atomic content-addressed decode itself is race-safe.

Related low-severity scalability concern: cold playback/waveform loading can issue multiple concurrent decode requests for the same source. The implementation atomically handles the final file, but does not coalesce in-flight ffmpeg work or bound temporary disk/CPU usage.

### Medium: production-browser test is false-failing/flaky

Independent command:

```bash
.venv/bin/python -m pytest -q tests/test_ape_audio_import_e2e.py
```

Result: rc1 twice. Failure:

```text
assert any(status==200 for status,_ in decoded),decoded
AssertionError: []
```

Evidence: `t364_browser_test_failure.log` and `t364_browser_batch_failure.log`.

A timing-instrumented exact-sequence repro showed:

```text
at selector events [{'dt': 2.069, 'event': 'req', ... '/decoded-audio'}]
after 5 events [{'dt': 2.069, 'event': 'req', ... '/decoded-audio'}]
cache files [.../decoded_audio/d39fdfb...wav]
```

Yet the server log for the same run recorded two decoded-audio responses:

```text
GET /api/uploads/.../decoded-audio HTTP/1.1" 200 OK
GET /api/uploads/.../decoded-audio HTTP/1.1" 200 OK
```

Evidence: `t364_exact_sequence_probe_output.txt` and `t364_exact_sequence_server.log`.

Independent visible-browser probing then proved the actual feature path works: response 200, Web Audio decode succeeded, and transport scheduled the decoded buffer. Therefore this appears to be a bad/flaky browser-network assertion rather than an implementation playback failure, but the automated test and pass claim are still not trustworthy as written.

## Passing adversarial checks

- Static interval/path review: `media_path_for` normalizes to basename, resolves under uploads, rejects missing/non-file/nested paths; traversal probes returned 404.
- Decoded endpoint correctly rejects non-`.ape` input with 422 and missing media with 404.
- Corrupt `.ape` direct media produced controlled 422, not a crash.
- Eight-thread cold-cache race probe: no errors, one content-addressed output, no temporary files left.
- Cached output probe: `pcm_s24le`, 44.1 kHz, mono, duration 0.37s.
- Backend `read_audio` fallback exact shape `(16317, 1)`, sample rate 44100, peak approximately 0.2.
- Fixture content analysis: dominant frequency approximately 440Hz and peak 0.2; consistent with the stated synthetic sine provenance. No commercial-audio evidence found. No regeneration script is present, which is a minor maintainability note rather than a functional defect.
- CLI `.ape` arrangement import: `ffmpeg-decode`, duration 355 ticks, `.ape` path preserved.
- MCP `.ape` arrangement import: `ffmpeg-decode`, duration 355 ticks, `.ape` path preserved.
- Backend regression file independently passed: 7/7 tests collected/passed.
- Existing visible-browser compressed/mixed drag regressions independently passed 2/2:
  - `tests/test_audio_file_drag_e2e.py`
  - `tests/test_mixed_file_batch_drag_e2e.py`
- Visible production Chrome drag import:
  - clip imported at start tick 960, duration 355 ticks;
  - decoded-audio requests returned 200;
  - direct Web Audio decode returned status 200, 49,054 bytes, duration 0.37s, 44.1kHz, mono in about 5ms;
  - no console or page errors;
  - horizontal overflow 0.
- Transport playback instrumentation:
  - pressing the real play button scheduled a buffer of duration 0.37s, sample rate 44100, one channel, offset 0, duration about 0.36979s;
  - no console/page errors.
- Reload persistence:
  - project retained 2 tracks and 1 APE clip;
  - decoded-audio responses remained 200;
  - horizontal overflow 0;
  - no console errors.

## Artifact index

- Recording: `task364_ape_audio_import_qc.mp4`
- Visible import evidence: `t364_visible_probe_results.json`
- Transport evidence: `t364_transport_probe_results.json`
- Reload evidence: `t364_reload_probe_results.json`
- Backend/cache/security evidence: `t364_backend_probe_results.json`
- Deletion lifecycle evidence: `t364_delete_cache_results.txt`
- Static cache exposure evidence: `t364_static_cache_exposure.txt`
- Browser test failure: `t364_browser_test_failure.log`
- Exact-sequence timing evidence: `t364_exact_sequence_probe_output.txt`, `t364_exact_sequence_server.log`
- Backend regression log: `t364_backend_tests.log`
- Existing audio/mixed regression log: `t364_existing_audio_regressions.log`
- Screenshots: `qc_00_before_drop.png`, `qc_01_after_drop_wait.png`, `qc_01_clip_zoom.png`, `qc_03_before_transport.png`, `qc_04_transport_after_play.png`, `qc_05_after_reload.png`
