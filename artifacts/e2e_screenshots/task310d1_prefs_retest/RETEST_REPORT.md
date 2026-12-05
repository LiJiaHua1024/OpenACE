# TASK310-D1 recording preferences popover retest

Result: fixed; no remaining defects in this focused retest.

Evidence summary:
- Wide 1400px: popover bounds `567.5,58,265×362.7`; hit-test at Auto punch checkbox center returns the actual `INPUT`.
- Real mouse click toggles Auto punch from off to on, leaves the popover open, and stores `openace_record_auto_punch=on`.
- Backdrop click closes the popover intentionally while preserving the preference.
- Reload persistence passes; reopened popover remains checked.
- Narrow 800px: popover bounds `267.5,58,265×362.7`; hit-test still returns the actual input; no clipping and zero document overflow.
- Missing-loop automatic punch validation still fails before microphone acquisition with `Automatic punch recording requires a valid loop range`; zero `getUserMedia` calls and no recording start.
- Console errors, page errors, and network 4xx/5xx: zero.
