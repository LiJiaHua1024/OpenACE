# Task315 scroll architecture QC

Result: **no confirmed defects**.

Environment: rebuilt production frontend, fresh backend on port 9063, cache-busted visible browser, initial 3-track project expanded through visible controls to 13 tracks, persistent Aria/Bella voices.

## Verified

- Exact lane/header center alignment in the small project with Voice Library closed and open: max visible delta `0`, all headers `34px`, document overflow `0`.
- Exact alignment after expanding to 13 tracks with Voice Library closed and open: max visible delta `0`, all headers `34px`, overflow `0`.
- Voice Library is below `.tracks-scroll`; opening it did not move the first card or cover arrangement drop targets. Master and Loudness remained visible in small and large layouts.
- Real wheel forwarding over the headers synchronized arrangement and header transform exactly:
  - top `translateY(0px)` delta `0`
  - mid `scrollTop=130/190`, exact matching transform, max delta `0`
  - bottom `scrollTop=263=maxScroll`, transform `translateY(-263px)`, max delta `0`
  - wheel back returned exactly to top with delta `0`
- `.tracks-scroll` uses hidden overflow and shows no second visible scrollbar; arrangement remains the single scrolling surface.
- Voice click regression with library open: exact lane clip `start=2400,duration=1920`, correct Aria assignment, disarm after success.
- Voice drag regression: header drag replaced Aria with Bella without creating another clip.
- Ctrl+Z/Ctrl+Y reverted/restored the header replacement; reload preserved 13 tracks, Bella assignment, and created clip.
- Arrangement ruler seek changed transport from `1.1.1/00:00.00` to `2.3.3/00:03.29`; clicking the MIDI clip selected the Keys track. A real held marquee drag was captured for visual inspection.
- Narrow 800px large-project layout: library, master, and loudness visible; document overflow `0`.
- Console errors, page errors, network 4xx/5xx: zero in instrumented stages.

Harness note: an initial “double scrollbar” check treated `tracks-scroll.scrollHeight > clientHeight` as failure even though `overflow-y` is intentionally `hidden`; corrected interpretation confirms no visible second scrollbar. Not an implementation defect.

## Artifacts

Screenshots `01`–`09`, including held marquee capture, plus `contact_sheet.png` and JSON stage evidence in this directory.
