# Task316 Clip Editor winner QC

Result: no confirmed defects.

Verified in visible production browser with overlapping vocal/MIDI/audio candidates, including two overlapping MIDI clips on one track:

- Initial selected vocal winner: `vocal · Lead · Lead clip · 1/4`.
- Selecting empty lane falls back to topmost vocal.
- Selecting audio wins over topmost vocal: `audio · Reference Audio · ref-a · 4/4`.
- Ownership strip cycles deterministically: vocal → `Keys overlap` MIDI → `Keys clip` MIDI → audio → vocal.
- Audio winner opens docked ref-a editor without score editor stacking; cycling back to vocal closes dock and shows piano roll only.
- Explicit vocal double-click wins at its anchor; seeking to tick1920 invalidates it and deterministic marker winner becomes `midi · Keys · Keys clip B · 1/2`.
- Cycling at tick1920 opens docked cross-track audio ref-b editor; cycling back to MIDI closes dock and shows GM editor only.
- Empty lane plus no-hit seek hides owner strip, closes all editors, disables toggle, no overflow.
- Narrow 800px no-hit layout overflow `0`.
- Console errors, page errors, network 4xx/5xx: zero.
