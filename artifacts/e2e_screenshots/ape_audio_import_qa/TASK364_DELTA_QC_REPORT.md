# Task364 delta QC report

## Verdict

The exact sequential deletion/static-exposure repro is fixed, the focused 11-test batch passes independently, and the revised browser test is materially more trustworthy. However, the cache lifecycle fix is **still not race-safe**.

## Defects

### Medium: decode cache lifecycle remains vulnerable to concurrent deletion/decode interleavings

Two controlled concurrency repros leave an orphaned WAV cache even though every source has been deleted:

1. **Delete during in-flight cold decode:** with ffmpeg decode artificially slowed, `delete_audio_source_and_orphaned_decode_cache` ran while `decoded_audio_cache` was still generating. Deletion found no output to prune; when ffmpeg completed, `os.replace` recreated the WAV cache after the final source was gone.

   Evidence `t364_delta_race_results.json`:

   ```json
   {"source_exists": false, "wav_cache_exists_after_delete": 1, "worker": ["decoded"]}
   ```

2. **Concurrent deletion of byte-identical duplicates:** two threads both scanned while the other duplicate still existed, both concluded `duplicate_remains=True`, then both deleted their sources. Result: zero `.ape` sources remained but the shared WAV cache survived.

   Evidence `t364_duplicate_delete_race_results.json`:

   ```json
   {"sources_left": 0, "wav_cache_exists_after_both_deleted": true, "both_threads_finished": true}
   ```

Root cause: decode generation is serialized with a per-content lock, but deletion does not participate in that lock around the duplicate scan/source unlink/cache unlink critical section.

### Low: per-content `.lock` files are never pruned

After the successful sequential final-source deletion, one `.lock` file remained in `decoded_audio`. Lock files do not contain audio and are outside the static tree, so this is not a privacy defect, but they accumulate indefinitely.

## Passing checks

- Exact prior sequential repro fixed on a live server:
  - upload 200;
  - decode 200 / 49,054 bytes;
  - delete 200;
  - no WAV cache afterward;
  - no `uploads/decoded_audio` tree;
  - direct static `/uploads/decoded_audio/<sha>.wav` returned 404.
  Evidence: `t364_delta_exact_delete_probe.txt`.
- Sequential duplicate retention/final prune control passed:
  - first duplicate deletion retained cache;
  - final duplicate deletion removed WAV cache.
- Cold-generation `fcntl` lock works:
  - six concurrent decode callers produced exactly one ffmpeg invocation, one output, no errors, no temp files.
  Evidence: `t364_lock_probe_results.json`.
- Focused batch independently passed **11/11**:
  - `tests/test_audio_file_drag_import.py`
  - `tests/test_ape_audio_import_e2e.py`
  - `tests/test_audio_file_drag_e2e.py`
  - `tests/test_mixed_file_batch_drag_e2e.py`
  Evidence: `t364_delta_focused_11.log`.
- Revised browser test independently passed standalone rc0.
  Evidence: `t364_delta_browser_single.log`.
- Browser test evidence now verifies PerformanceResourceTiming initiation plus direct browser `fetch`/`decodeAudioData` exact status/bytes/duration/sample rate/channels. This is substantially more trustworthy than the previous response-event-only assertion. Remaining limitation: it still does not directly assert waveform pixels or transport `createBufferSource` scheduling, though those were independently verified in the prior round.

## Artifact index

- Report: `TASK364_DELTA_QC_REPORT.md`
- Focused batch log: `t364_delta_focused_11.log`
- Browser standalone log: `t364_delta_browser_single.log`
- Exact deletion/static repro: `t364_delta_exact_delete_probe.txt`
- In-flight decode/delete race evidence: `t364_delta_race_results.json`
- Duplicate-delete race evidence: `t364_duplicate_delete_race_results.json`
- Lock-generation evidence: `t364_lock_probe_results.json`
- Browser screenshot/results: `01_ape_waveform.png`, `02_ape_reloaded.png`, `results.json`
