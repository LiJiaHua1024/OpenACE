# Melismatic Note Brush QA

Tested in visible Chrome through real note-brush drags against the local backend. Implementation not modified.

## Verdict

No product defect confirmed in the covered flows. The invalid-consonant test intentionally produced one 422; that was the expected rollback/error path, not an unexpected network failure.

## Evidence

- Snapped interior melisma produced exactly three monophonic notes:
  - `960+480 pitch75 lyric 啊`
  - `1440+360 pitch77 lyric -`
  - `1800+600 pitch75 lyric -`
- Backend phoneme continuation was truthful: vowel pieces `a` measured `500ms / 375ms / 625ms`, each starting at zero in its piece.
- Draft visual was visible while held; dragging far beyond the host clamped at the host interior edge, then returning to the intended length produced the exact `360`-tick duration above.
- Ctrl/off-grid melisma produced exact off-grid boundaries:
  - `960+540 pitch75 啊`
  - `1500+240 pitch77 -`
  - `1740+660 pitch75 -`
- Invalid boundary in consonant tail displayed `Melisma boundaries must land inside a sustained vowel`; host note remained exactly unchanged.
- One Undo after valid melisma restored exactly the original `960+1440 pitch75 啊` host.
- Ordinary blank brush creation still worked: `2520+120 pitch77`, empty lyric.
- Existing-note move regression passed: host moved exactly `960 → 1080` (+120) with duration unchanged.
- Reload/persistence exact for final host + blank note state.
- Range-selection regression passed: host then Shift-click blank selected both; probe deletion removed both and Undo restored both.
- Console/network: only the intentional 422 resource error from the invalid melisma probe. No unexpected console errors or failed network responses.

## Harness note

The desktop X session had disappeared at the start of this run, so Xvfb and Chrome were restarted. Early harness attempts clicked in the velocity lane / used stale zoom after reload and did not exercise the intended UI; the final v3-corrected coordinates and v5 run above are the valid evidence. No implementation was changed.

## Artifacts

- `results.json`
- `01_melisma_draft_clamped_held.png`
- `02_melisma_draft_final_held.png`
- `03_melisma_created.png`
- `04_invalid_consonant_error.png`
- `05_final_reload_range.png`
