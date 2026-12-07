# Changelog

All notable changes to OpenACE are documented in this file.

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
