# Task344 tiny hardening QC addendum

No defects found.

- General MIDI clip endpoint accepted the handcrafted Japanese-lyric MIDI: HTTP 200, one clip `[0,960)`, one note; lyric metadata was discarded as intended.
- Vocal MIDI endpoint rejected the same file with controlled HTTP 422 text `Japanese MIDI lyrics are unsupported because the current SoulX phone inventory has no Japanese phones`, with no `invalid MIDI file:` prefix.
- Visible browser vocal drop showed the same specific error.
- Normal English smoke import succeeded with inferred `en`, exact melisma `(1680,240,60,"la")` + `(1920,720,64,"-")`.
- Ctrl split smoke appended exact monophonic voices at `(3600,960,60)` and `(3840,720,64)`.
