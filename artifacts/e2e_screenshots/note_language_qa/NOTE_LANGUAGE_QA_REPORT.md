# Corrected per-note lyric language browser QA

Fresh project `project_a438754e887e`; deterministic note coordinates derived from backend note positions; selection count verified before operations. Frontend had already been rebuilt; backend was restarted and cache-busting query strings used.

## Results

- **PASS — single English override in Mandarin track:** selecting the deterministic second note showed `1 selected`; setting Note language to English produced backend languages exactly `[null, en, null]`.
- **PASS — English lyric save:** entering `hello` on the overridden empty note persisted exactly; other notes remained empty.
- **PASS — reload persistence:** after reload, note 2 still had `language=en` and the toolbar select displayed `en` when selected.
- **PASS — effective mismatch indicator:** with both notes showing `hello`, red-pixel evidence was `[16, 0]`: inherited Mandarin note showed the red `!`, English-override note showed none. Canvas screenshot visually confirms this.
- **PASS — multi-select set/clear/one undo:** two selected notes set to English exactly `[en,en,null]`; clearing to Track language produced `[null,null,null]`; one Ctrl+Z restored exactly `[en,en,null]`.
- **PASS — stale-render state mechanism:** with a fixture-injected fresh render fingerprint, no stale warning existed at baseline; after changing the note lyric/fingerprint, the stale-render warning appeared.
- **PASS — stable-state console/network:** after correcting the fixture render file to a valid existing WAV and recomputing the current fingerprint, fresh cache-busted reload had zero console errors and zero failed network responses.

## Coverage caveat

I did not run a real vocal render job. The stale-render test used fixture-injected render metadata plus a valid existing WAV specifically to isolate the fingerprint/frontend stale mechanism. That is objective evidence for the mechanism, but not end-to-end proof of the render-job provenance.

Earlier harness/serverrestart artifacts produced expected rendered-F0 404/409s; final stable-state clean probe is the valid network evidence.

## Artifacts

- Recording: `/home/ubuntu/screencasts/note-language-corrected-rerun/note-language-corrected-rerun-edited.mp4`
- Results: `results.json`
- Screenshots:
  - `corrected_01_override_stale.png`
  - `corrected_02_multi_undo.png`
  - `corrected_03_mismatch.png`
  - `corrected_04_final.png`
  - `corrected_05_clean_stable.png`
