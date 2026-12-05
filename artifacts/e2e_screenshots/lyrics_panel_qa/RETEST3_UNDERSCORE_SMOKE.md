# Retest3: edit-on-note underscore normalization smoke

Visible-Chrome focused smoke after rebuilding the frontend.

- **PASS — single `_`:** double-clicking note 2 and entering `_` produced exact lyrics `前 / empty / empty / 后 / 尾`; no literal `_` persisted.
- **PASS — multi-syllable `_`:** entering `甲 _ 乙` from note 2 produced exact lyrics `前 / 甲 / empty / 乙 / 尾`.
- **PASS — one undo atomicity:** one Ctrl+Z restored the exact pre-multi lyric and phoneme signature.
- **PASS — split tooltip:** exact tooltip `Split selected note at playhead (Ctrl/⌘+Shift+E)`.
- **PASS — panel layout regression:** fixed panel `top=88`, `bottom=367`, Apply button bottom `354`, all inside viewport `661`; `max-height=561px`.
- **PASS — console/network:** zero console errors and zero failed network responses.

Artifacts:
- Recording: `/home/ubuntu/screencasts/lyrics-underscore-smoke/lyrics-underscore-smoke-edited.mp4`
- Results: `retest3_underscore_results.json`
- Screenshots: `retest3_01_single_underscore.png`, `retest3_02_multi_underscore.png`, `retest3_03_panel_layout.png`
