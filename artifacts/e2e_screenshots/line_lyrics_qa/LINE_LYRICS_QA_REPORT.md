# Line lyrics adversarial browser QA

Visible-Chrome QA against the local backend using a six-note mixed syllabic/melismatic fixture: `前 / - / empty / 后 / - / 尾`.

## Results

- **PASS — exact fill order:** `甲乙丙丁戊` produced exactly `甲 / 戊 / 乙 / 丙 / - / 丁`. This proves the four syllabic targets were filled first in time order (`n1,n3,n4,n6`), then the first existing melisma (`n2`) was used for the excess fifth token, while the second melisma (`n5`) remained untouched.
- **PASS — phoneme clearing/regeneration:** `n1` cleared stale phonemes and backend save regenerated truthful Mandarin phonemes for `甲` (`tɕ + ia`).
- **PASS — atomic undo:** one Ctrl+Z restored the complete original lyric/phoneme signature.
- **PASS — `_` blank + fewer tokens:** `_ 春` produced `empty / - / 春 / 后 / - / 尾`; later syllabic targets `后/尾` remained unchanged.
- **PASS — excess melisma consumption + discard warning:** `甲乙丙丁戊己庚` produced `甲 / 戊 / 乙 / 丙 / 己 / 丁`; exact visible warning: `1 excess syllable discarded after using all syllabic and existing melismatic notes.`
- **PASS — dash-token regression:** `甲 -` assigned the dash token to the second syllabic target, producing `甲 / - / - / 后 / - / 尾` rather than dropping it.
- **PASS — English tokenization:** in English mode, `hello world again` distributed exactly `hello / - / world / again / - / end`.
- **PASS — per-row correction regression:** editing the first row to `喵` changed only note 1 and regenerated its phonemes.
- **PASS — reload persistence:** row-edited lyrics persisted exactly after browser reload.
- **PASS — layout/console/network:** lyric correction panel, warning, rows, and scrolling rendered normally in the real viewport; zero console errors and zero failed network responses.

No product defect found. No implementation modified.

## Artifacts

- Recording: `/home/ubuntu/screencasts/line-lyrics-qa/line-lyrics-qa-edited.mp4`
- Results: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/line_lyrics_qa/results.json`
- Screenshots: `01_fill_order.png`, `02_discard_warning.png`, `03_final_rows.png`
