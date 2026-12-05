# Audio Recording Browser QA Report

## Scope
Visible-Chrome browser QA of the uncommitted task-204 microphone recording implementation using the restarted backend on `127.0.0.1:8787`, cache-busted production frontend pages, Chrome fake microphone capture fed by a real 4-second sine-tone WAV, backend/media inspection, reload persistence, and transport probes. No implementation files were modified.

## Key measured outcomes

### Primary `● Rec` button flow — passed
- Input-focus guard: pressing `r` inside the BPM input did **not** start recording.
- Actual nonzero original playhead: `00:02.98` (the first probe intended 2s but the canvas coordinate mapped to 2.98s; measured readout is used as truth).
- Recording started, elapsed timer appeared (`● 0.5s`), and transport initially advanced from `00:02.98` to `00:03.48`.
- Stop/save created a new audio track and one clip at exact measured start tick `2865`.
- Clip duration `1901` ticks at 120 BPM, matching decoded duration `1.979977s` within rounding.
- Decoded WAV: valid finite PCM, `44100 Hz`, mono, `87317` frames, max `0.442657`, RMS `0.268904`; nonzero fake-microphone tone was therefore captured.
- Backend media row agreed: valid, duration `1.979977s`, sample rate `44100`, channels `1`, size `174678` bytes.
- Reload persistence matched exactly; arrangement zoomed-out screenshot showed the clip waveform.
- Direct playback smoke advanced to `00:01.22`.

### `R` shortcut / selected-track flow — passed with transport caveat
- Plain `R` started recording.
- Import used the already-selected non-vocal audio track rather than creating another track.
- Exactly two clips total existed in that audio track; no extra track was created.
- Second clip start `2865`, duration `1325` ticks; decoded WAV `1.379977s`, `44100 Hz`, mono, max `0.453522`, RMS `0.268613`.
- The original R run did not show reliable immediate transport advancement; see intermittent transport caveat below.

### Rapid/double toggle — passed
- Canonical rapid double-click/toggle sequence produced exactly one persistent clip, no duplicate clips after reload, and no recording left active.
- Rapid-test WAV: valid finite `44100 Hz` mono, `1.5s`, max `0.441498`, RMS `0.268668`.

### Permission failure — passed
- In a browser launched without Chrome's auto-grant fake UI, CDP denial produced visible error text `Permission denied`.
- No recording started while denied.
- Restoring permission allowed recording again.

### Layout — failed
- The inactive `● Rec` label wraps onto two visual lines at the tested 1004px-wide browser viewport.
- Measured button box: `58.95 x 30px`; text content height `40px`; scroll height `41px` versus client height `28px`.
- This is a real visual layout defect even though it does not spill beyond the 58px transport bar.

### Intermittent auto-start transport risk — unresolved, not proven as deterministic product defect
- Cold-start probes for both button and `R` once showed playback entering `playing`, advancing only about `0.02s`, then stopping around the watchdog threshold with visible error: `Audio output clock stalled; playback was stopped instead of pretending transport time was advancing. Press Play again to rebuild the audio engine.`
- Direct Play in the same browser/project advanced normally from `00:01.13` to `00:03.73` over 2 seconds with no error.
- However, warm repeated recording trials then passed: button auto-start `4/4`, `R` auto-start `4/4`, each advancing from about `00:01.13` to `00:02.33–00:02.46` by 1.4s.
- Classification: intermittent browser/audio-engine startup risk observed in real UI, but not reproducible consistently enough here to isolate as a deterministic recording implementation defect. It should not be silently ignored.

### Console/network
- Zero browser console errors captured.
- Zero failed network responses captured.
- The first permission-denied attempt using `--use-fake-ui-for-media-stream` was environment-limited because that flag auto-grants permission; it is superseded by the real no-fake-ui denial test.

## Artifact index
- Recording: `/home/ubuntu/screencasts/audio-recording-qa/audio-recording-qa-edited.mp4` (after recording finalization)
- Results JSON: `/home/ubuntu/repos/OpenACE/artifacts/e2e_screenshots/audio_recording_qa/results.json`
- Key screenshots:
  - `arrangement_zoomed_out_waveforms.png`
  - `first_recording_arrangement.png`
  - `first_recording_reload.png`
  - `permission_denied_real.png`
  - `r_shortcut_transport_probe.png`
  - `transport_layout.png`

## Focused layout retest addendum

Production CSS was rebuilt and the backend restarted. The original `● Rec` wrapping defect is fixed for the record button itself:

- Normal width inactive `● Rec`: text height `20px`, scroll/client height `28/28px`, scroll/client width `57/57px`, single-line, no clipping.
- Normal width active `● 0.7s`: text height `20px`, scroll/client height `28/28px`, scroll/client width `59/59px`, single-line, no clipping.
- Narrow width inactive/active showed the same single-line no-internal-overflow measurements.

However, the retest found a remaining layout defect in the error state:

- `Record failed` is horizontally compressed/clipped to only `16px` wide even at normal width `1004px`; visually only `R` is visible.
- Its text needs `62.33px`, scroll/client width is `76/14px`.
- The same clipping occurs at `900px` and `760px`; at narrow widths the transport row as a whole also has substantial horizontal overflow (`scrollWidth` about `1249–1271px` versus client width `760–1004px`).
- Therefore the nowrap change fixed vertical wrapping but does **not** satisfy the no-overflow requirement for the error pill.

Warm recording smoke remained functional after the CSS change. Two resulting recordings were valid finite `44100Hz` mono WAVs: `1.259977s` max `0.442657` and `1.079977s` max `0.453522`.

Additional screenshots: `layout_retest_normal_inactive.png`, `layout_retest_normal_active.png`, `layout_retest_narrow_inactive.png`, `layout_retest_narrow_active.png`, `layout_retest_error_1004.png`, `layout_retest_error_900.png`, `layout_retest_error_760.png`.

## Second focused layout retest addendum

After the second CSS-only change (`.record-error, .save-state { flex: 0 0 auto; }`), production assets were rebuilt and the backend restarted.

- `Record failed` now displays in full at normal width. Measured pill width `78.33px`; text width `62.33px`; scroll/client width `76/76px`; scroll/client height `20/20px`; single-line, no clipping.
- The same intrinsic pill measurements were observed at narrow width `760px`: scroll/client width `76/76px`, height `20/20px`, full `Record failed` text, no internal clipping.
- Inactive `● Rec` remained fixed: scroll/client width `57/57px`, height `28/28px`, single-line.
- Active elapsed recording label remained fixed: scroll/client width `59–60/59–60px`, height `28/28px`, single-line.
- Separate existing transport-row issue: the overall row still overflows horizontally at both tested widths (`scrollWidth` about `1249–1334px` versus client width `760–1004px`). Per the retest criterion, this is reported separately and is not counted as a pill defect because the pill itself is fully sized within the row.

Screenshot: `layout_retest2_error_fulltext.png`.

## Final focused layout retest addendum

Production assets were rebuilt and the backend restarted after the final CSS change.

### Passed
- Inactive `● Rec` remains single-line and unclipped: scroll/client width `57/57px`, height `28/28px` at normal and narrow widths.
- Active elapsed Rec remains single-line and unclipped: scroll/client width `59–60/59–60px`, height `28/28px`.
- Horizontal transport scrolling works at narrow width using a user-like Shift+wheel gesture; no script fallback was needed.
- At `760px`, scrolling reached `scrollLeft=496/496`; record, play, save state, position readout, and BPM input became fully visible. Before scrolling, record/play/save/position/BPM were partially or wholly outside the viewport, so scrolling does make otherwise overflowing controls reachable.

### Failed: error overlay is geometrically present but visually occluded/clipped
- The `.record-error` element has correct intrinsic dimensions: width `78.33px`, text width `62.33px`, scroll/client width `76/76px`, height `20/20px` at both `1004px` and `760px`.
- However, it is positioned at `y=47` inside a `58px` transport bar whose computed overflow is `overflow-x:auto; overflow-y:auto`. Because horizontal scrolling forces vertical overflow to compute as `auto`, the part extending below the transport is clipped.
- The upper part is also not hit-testable: `elementFromPoint` at the error center/upper/inside-bar positions returns `.transport-bar` or `.side-section`, never `.record-error`.
- High-resolution screenshots show no visible `Record failed` pill at normal or narrow width. Thus the user-facing requirement is still **not met**, despite correct DOM geometry.
- No excessive overlap with transport controls was measured because the overlay is not visibly rendered/hit-testable in the first place.

Screenshots: `layout_final_error_normal.png`, `layout_final_error_760_visual.png`, `layout_final_narrow_scrolled_right.png`.

## Fixed-position final regression addendum

After changing `.record-error` to `position: fixed`, production assets were rebuilt and the backend restarted.

- `Record failed` is now actually visible and hit-testable at both `1004px` and `760px` widths.
- Error pill remains full-size and unclipped: scroll/client width `76/76px`, height `20/20px`; hit test returns the error button itself.
- Inactive `● Rec` remains unclipped/single-line: `57/57px` width, `28/28px` height.
- Active elapsed Rec remains unclipped/single-line: about `59–61px` client width, `28px` client height.
- Narrow horizontal scrolling still works with Shift+wheel: `scrollLeft` reached `496/496` at `760px`; Rec, Play, Saved, position readout, and BPM input became fully visible.
- One captured proof screenshot: `layout_final_fixed_error_visible.png`.

## Race-fix regression addendum

Production assets were rebuilt and the backend restarted.

### Passed
- Extremely rapid physical mouse-click spam during startup produced exactly one clip.
- A subsequent rapid `R`-key spam startup produced one additional clip, for exactly two total clips and no duplicate clip IDs. Each clip was valid finite nonzero `44100Hz` mono audio (`0.959977s` max `0.453522`; `0.9s` max `0.442657`).
- The second rapid sequence created a second new audio track because no non-vocal track was explicitly selected; this is consistent with the specified fallback behavior rather than a duplicate-clip defect.
- Normal record→stop→save imported exactly one valid finite nonzero WAV: start `1637` ticks versus displayed playhead-derived expectation about `1642` ticks (within readout quantization), duration `1210` ticks / `1.259977s`, `44100Hz` mono, max `0.453522`, RMS `0.268516`.
- Permission failure still surfaced as full `Record failed`; fixed-position pill was visible, unclipped, and hit-testable at narrow width.
- Rec layout and horizontal scrolling remained correct; narrow transport scroll reached `496/496`.

### Failed: startup-failure microphone cleanup is incomplete
- A harness-forced constructor-time `MediaRecorder` failure surfaced correctly as `forced recorder construction failure` and left no recording active.
- However, instrumentation of `MediaStreamTrack.prototype.stop` observed **zero** microphone track stops. A successful normal-recording control using the same instrumentation observed one stop, proving the probe works.
- Cause visible in the implementation: `recordStreamRef.current` is assigned only after successful `MediaRecorder` construction, so if construction itself throws, the catch cleanup sees no stream ref and cannot stop the already-acquired microphone track.
- Therefore the requested “startup failure cleans microphone tracks/refs” behavior is not fully proven; constructor-time startup failure still leaks/does not explicitly release the microphone track.

Screenshot: `race_retest_one_valid_import.png`.

### Additional race-edge transparency
- One early exact-playhead probe produced a persistent `Saving…` state with no clip after an immediate startup/stop race. It did not recur in four focused zero-delay stop trials; all four settled and imported exactly one clip each. Treat this as an intermittent short-recording/save race risk, not fully disproven.
- A later React-fiber exact-tick probe was invalid because the fiber readout was stale (`0` while UI showed `00:01.71`); exact placement evidence therefore remains the consistent `1637`-tick clip at the displayed `00:01.71` playhead rather than an independent exact React-state measurement.

## Final robustness retest addendum

Production assets were rebuilt and the backend restarted after the constructor-cleanup and decode/import-timeout fix.

- **PASS — constructor failure cleanup:** instrumented forced `MediaRecorder` constructor failure stopped the fake microphone track exactly once (`Fake Default Audio Input`, kind `audio`, stop count `1`). Visible error was `Record failed` with title `forced recorder construction failure`; recording was inactive and the button was enabled again.
- **PASS — immediate short stop bounded:** stopping immediately after recording became active settled promptly and never remained `Saving…` through 6.5 seconds. It imported valid finite audio: `0.479977s`, `44100Hz` mono, max `0.442657`, RMS `0.267654`.
- **PASS — normal regression:** one clip only; start `8486` ticks exactly matching the displayed-playhead-derived expectation `8486`; valid finite `1.5s` `44100Hz` mono WAV, max `0.450958`, RMS `0.268746`.
- Proof screenshot: `robust_forced_constructor_cleanup.png`.

## Stop-semantics regression addendum

Production assets were rebuilt and the backend restarted after the R/Space stop-semantics fix.

- **R stop:** recording advanced from `00:01.71` to `00:02.51`; after one `R`, transport was non-playing and frozen at exactly `00:02.69` at 250ms, 1.25s, and final post-import samples. One valid finite nonzero clip imported: start `1637`, duration `979` ticks / `1.019977s`, `44100Hz` mono, max `0.453522`.
- **Space stop:** recording advanced from `00:01.71` to `00:02.55`; after one Space, transport was non-playing and frozen at exactly `00:02.77` at 250ms, 1.25s, and final post-import samples. It did not toggle back on. One valid finite nonzero clip imported: start `1637`, duration `1037` ticks / `1.079977s`, `44100Hz` mono, max `0.450958`.
- **Rapid regression:** rapid repeated `R` spam produced exactly one valid finite nonzero clip: start `1089`, duration `806` ticks / `0.84s`, max `0.442657`; final state had neither recording nor playback active.
- Console errors: `0`; failed network responses: `0`.
