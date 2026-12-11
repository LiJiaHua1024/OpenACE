# Changelog

All notable changes to OpenACE are documented in this file.

## [0.2.0] - 2026-12-11

Major acoustic quality, direct ACE-Step execution, Windows bootstrap, and pre-release reliability release validated on real NVIDIA Tesla T4 GPUs (Linux & Windows Server 2022).

### Highlights
- **Natural Score-Controlled Singing (`--control score` default & `Pitch control` UI)**: SoulX-Singer defaults cleanly to natural score-guided synthesis (`vocal_control_mode`: `auto` / `score` / `melody`, `vocal-clip-v4` cache key) for human expression, vibrato, scoops, and breath intakes—raising Studio Demo dry vocal Whisper ASR intelligibility from `0.639` to `0.973` (`20.0 cents` median F0 error), alongside verified physical T4 multilingual `--control score` samples for English (`1.0` ASR), Cantonese (`0.8–0.9` ASR), and Mandarin/English mixed singing ([docs/gpu_v02_validation/REPORT.md](docs/gpu_v02_validation/REPORT.md)).
- **Built-In Studio Demo & One-Click Launch**: Added the F-major Mandarin ballad demo project `OpenACE Studio Demo：晚风与星海` (`POST /api/projects/studio-demo` + one-click **Open Studio Demo** button inside `Project Library`), paired with a vocal-pocket BGM mix (`0.56` volume + `2400 Hz / -2.0 dB` EQ raising master lyric ASR from `46/74` to `69/74`) and melisma-folded karaoke ASS/LRC subtitles (`0` trailing `-` hyphens).
- **Direct ACE-Step 1.5 Runner & Physical T4 Validation**: Replaced upstream `cli.py` TOML invocation with `openace.engines._acestep_runner` so `chunk_mask_mode`, `repaint_mode`, `repaint_strength`, `cover_noise_strength`, Base-model `dcw_enabled=False`, `guidance_scale=7.0`, and `lego` 50-step explicit masks reach `AceStepHandler` intact—fixing repaint silent holes (`-64.32 dB -> -16.94 dB` interior RMS) and `lego` Base-model distortion (`sub20hz 0.0228 -> 0.0012`) on real NVIDIA Tesla T4.
- **DSP, DAW & Interoperability Upgrades**: Polyphase anti-aliasing resampling (eliminating `12 kHz` mirroring), clip-local consonant pre-roll preservation, breath sibilant suppression, offline reverb/room convolution gain normalization & decaying tails across tracks/master, vectorized curved tempo inversion, multitrack audio consolidation, vocal `lego` layering, FluidSynth GM SF2 discovery on Windows (Chocolatey / env override), synchronized multi-lane GM controller editing, and MusicXML timewise/grace/multi-verse support.
- **Reliability, Diagnostics & Pre-Release Hardening**: Added the Studio Runtime Diagnostics panel, Windows prebuilt-wheel & ACE-Step dependency bootstrap (`diskcache`, `pytorch-wavelets`, `pywavelets`), and 12 pre-release P1 reliability fixes—thread-safe SSE event bus, `RLock`-guarded render cancellation & `jobs.json` persistence, fresh per-request REST MP4 master rendering, CLI/MCP dynamic loopback port discovery, ACE-Step 10.5 GB T4 VRAM budget, SoulX reference sidecar isolation, malformed UFDATA/USTX/MusicXML 422 hardening, POSIX SIGKILL zombie reaping, silence loudness NaN guard, and stricter launcher partial-venv probes.

## [0.1.0] - 2026-12-07

First public open-source release of **OpenACE**, a local-first virtual singer and AI music production workstation with MCP-native automation.

### Highlights
- **V2.5 Clean-Room Dark Workstation UI**: Canvas/React workstation with custom `components/daw/` controls, Clip Editor, Audio Warp Editor, FX/Room Effect, Studio Inspector Drawer, and live `EN / 简体中文` i18n switching (`?lang=zh` / `?lang=en`).
- **Vocal Synthesis & Audio Workflows**:
  - Zero-shot **SoulX-Singer** SVS and **SoulX-Singer-SVC** support for Mandarin (`zh`), Cantonese (`yue`), English (`en`), `mixed`, and `mixed-yue` with beat-anchored phoneme timing and continuous pitch/vibrato/dynamic expression lanes.
  - **ACE-Step 1.5** accompaniment (`vocal2bgm` / `complete`), instrument layers (`lego`), stem extraction (`extract`), cover/enhance (`cover`), `repaint`, and lyric-guided `text2music` (with T4 `fp32` / `bfloat16` safeguards eliminating DC collapse).
  - Local CPU authoring, Piper TTS speech synthesis, pYIN Audio-to-MIDI, `faster-whisper` ASR lyrics, `Demucs` stem separation, Rubber Band Audio Warp, EBU R128 `-14.0 LUFS` mastering, ASS `\kf` karaoke MP4 export, and cross-DAW interchange (`.ustx`, `.svp`, `.vpr`, `.ufdata`, `.mid`/`.lrc`, `.musicxml`).
- **Agent-Native Automation**: Atomic CLI (`openace-tool`), MCP server (`openace-mcp` over `stdio` and `streamable-http`), and FastAPI SSE browser live sync.
- **Full Windows 10/11 & Linux Real-GPU Support**:
  - Cross-platform file locking (`msvcrt` + Win32 `FILE_SHARE_DELETE` shared reads + rename-aside atomic saves), FFmpeg filter path escaping with CJK fonts (`Microsoft YaHei` on Windows), `taskkill /T /F` process-tree cancellation, CUDA DLL discovery, `start.bat` & `start.ps1` launchers, and prebuilt-UI Release bundles requiring no Node.js.
  - Verified on both Linux NVIDIA Tesla T4 ([docs/gpu_verification_t4/](docs/gpu_verification_t4/)) and Windows Server 2022 + NVIDIA Tesla T4 ([docs/windows_verification/REPORT.md](docs/windows_verification/REPORT.md)).
- **Cross-Platform CI & Release Packaging**: GitHub Actions `ubuntu-latest` + `windows-latest` CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) and automated prebuilt-UI release packaging ([.github/workflows/release.yml](.github/workflows/release.yml)).
