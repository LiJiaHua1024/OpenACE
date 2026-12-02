# Task318 MIDI latency/race-fix independent retest

## Verdict

No confirmed defects found in visible cache-busted production-browser QC.

## Results

- Five repeated cold-start-style immediate manual MIDI stop attempts passed. After pressing R again immediately once capture became active, every attempt ended with recording inactive and playback inactive (`playing=0`, play button `▶`). No pending playback revived after the 1.4s observation window.
- Recording preference copy truthfully states that compensation trims captured audio and shifts recorded MIDI notes earlier.
- The 120ms latency compensation value persisted after reload.
- Corrected deterministic A/B repeat: zero compensation note `start=583,duration=231`; 120ms compensation note `start=470,duration=228`. Shift was `113` ticks earlier (theoretical 96 ticks at 120 BPM) and duration delta was only `3` ticks.
- Automatic MIDI punch remained exact despite compensation: `start=1920,duration=1920`; capture stopped while playback continued (`00:02.05` → `00:02.42`).
- Manual punch behavior remained unchanged: manual stop ended both capture and playback.
- Narrow 800px preferences popover stayed within viewport; document overflow was `0`.
- Console errors, page errors, and network 4xx/5xx were all zero.

## Harness note

One intermediate compensated capture produced no note because the harness toggled the virtual keyboard off with `/` while it was already persisted on, and subsequent retries were also affected by auto-punch still being enabled from the punch scenario. After correcting those harness states and selecting the track visibly, compensated capture succeeded. A fresh matched A/B repeat then passed cleanly. These were harness setup issues, not implementation defects.

## Key files

- `results.json` — main five-fast-stop/punch/layout results
- `comp_retry.json` — corrected compensated capture
- `repeat_ab.json` — matched compensated/uncompensated repeat comparison
- `contact_sheet.png` — visual inspection sheet
- `02_fast_manual_stop_attempt1.png`, `02_fast_manual_stop_attempt5.png` — immediate-stop evidence
- `05_latency120_after_reload.png` — persistence evidence
- `07_auto_punch_exact_playback_continues.png` — exact punch/playback evidence
- `16_repeat_zero.png`, `17_repeat_comp.png` — matched A/B visual evidence
