# Task364 final race-fix QC report

## Verdict

**No implementation defect found in the tested final-delta scope.**

The two previously reproduced lifecycle races are fixed under the same forced interleavings, sequential duplicate/static behavior remains correct, exactly one constant lifecycle lock remains, and the focused backend/browser batch independently passes 11/11.

## Race verification

### Delete during in-flight cold decode: passed

Controlled slow-ffmpeg interleaving:

- decode entered ffmpeg while holding `lifecycle.lock`;
- deletion was initiated while decode was blocked;
- deletion did **not** finish before ffmpeg release;
- completion order was `decode` then `delete`;
- source was deleted;
- no WAV cache remained.

Evidence:

```json
{
  "delete_finished_before_ffmpeg_release": false,
  "order": ["decode", "delete"],
  "source_exists": false,
  "wav_cache_files": [],
  "lock_files": ["lifecycle.lock"]
}
```

### Simultaneous duplicate deletion attempt: passed

Instrumented concurrent duplicate deletion:

- only one thread entered the candidate-scan critical section before release (`scan_arrivals_before_release: 1`), showing serialization rather than simultaneous duplicate scans;
- both sources were deleted;
- no WAV cache remained;
- only `lifecycle.lock` remained.

Evidence:

```json
{
  "scan_arrivals_before_release": 1,
  "sources_left": 0,
  "wav_cache_exists": false,
  "wav_cache_files": [],
  "lock_files": ["lifecycle.lock"]
}
```

## Sequential/static verification

Live server probe:

- upload 200;
- decoded endpoint 200 / 49,054 bytes;
- delete 200;
- WAV cache count after deletion: 0;
- lock-file count: 1 (`lifecycle.lock`, as designed);
- `uploads/decoded_audio` tree absent;
- direct static `/uploads/decoded_audio/<sha>.wav` returned 404.

## Regression verification

Independently reran:

```bash
tests/test_audio_file_drag_import.py
tests/test_ape_audio_import_e2e.py
tests/test_audio_file_drag_e2e.py
tests/test_mixed_file_batch_drag_e2e.py
```

Result: rc0, **11/11 passed**.

## Remaining observations, not defects in scope

- The global lifecycle lock intentionally serializes all APE decode generation and deletion. This is a scalability tradeoff, but it is the stated design and prevents the reproduced races.
- `lifecycle.lock` remains as one constant metadata file; this is intentional and no longer accumulates per-content lock files.
- Browser coverage remains the automated production-browser test plus prior independent transport scheduling evidence; this delta did not alter visible UI behavior.

## Artifacts

- Race evidence: `t364_final_race_results.json`
- Sequential/static evidence: `t364_final_sequential_static_probe.txt`
- Focused regression log: `t364_final_focused.log`
