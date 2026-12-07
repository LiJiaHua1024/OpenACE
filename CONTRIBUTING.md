# Contributing to OpenACE

Thank you for contributing to OpenACE! Before making changes, please read [PARITY_MATRIX.md](PARITY_MATRIX.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md), and [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md) to understand the project's clean-room boundaries and verified baseline.

## Engineering & Truth Rules

1. **No Fake Production Audio**: Production render paths must never substitute sine waves, noise generators, or placeholder audio when an engine or GPU is unavailable. Synthetic test fixtures belong strictly behind explicit `OPENACE_CI_SYNTH_FIXTURE=1` for CI/UI orchestration.
2. **Clean-Room IP Discipline**: Never commit proprietary ACE voicebanks, avatars, fonts, or third-party model weights into the repository. Keep upstream code and HuggingFace weights separated in gitignored `external/` and `models/`.
3. **Fail Loudly on Unsupported Input**: Unsupported scripts/languages, invalid phoneme timing, unrepresentable conversions, or missing external binaries (`ffmpeg`, GPU adapters) must raise explicit actionable errors rather than silently substituting placeholders.
4. **Acoustic & Musical Invariants**: Preserve beat-anchored vowel timing, adjacent semitone intervals, and monophonic vocal integrity; never silently fold octaves, mutate pitches, or drift phoneme onsets.
5. **VRAM Budget Awareness**: Do not keep multiple large neural models resident simultaneously within the ~12 GB target GPU budget; use `VRAMManager` serialization.
6. **Cross-Platform Portability (Linux, macOS, Windows 10/11)**:
   - Never import POSIX-only modules (`fcntl`, `termios`, `pwd`, etc.) or Windows-only modules (`msvcrt`, `winreg`) at module top level; use [openace/core/platform_utils.py](openace/core/platform_utils.py).
   - Always pass explicit `encoding="utf-8"` to `Path.read_text` / `Path.write_text` and subprocess text calls.
   - Use `atomic_replace`, `atomic_write_text`, `read_text_shared`, and `exclusive_file_lock` for persistent state files so concurrent Windows readers never block writes.
   - Ensure changes pass the AST and portability guardrails in [tests/test_windows_portability.py](tests/test_windows_portability.py).

## Local Development & Verification

```bash
# Python setup
python -m venv .venv
.venv/bin/pip install -e ".[dev]"

# Lint & compile checks
.venv/bin/ruff check openace/core/platform_utils.py scripts/bootstrap_models.py tests/test_windows_portability.py
.venv/bin/python -m compileall -q openace scripts

# Non-E2E test suite
OPENACE_CI_SYNTH_FIXTURE=1 .venv/bin/pytest --ignore-glob="tests/*_e2e.py" -o addopts="" -q

# Frontend type-check & production build
cd frontend && npm install && npx tsc --noEmit && npm run build
```

All pull requests and pushes to `main` are automatically verified across `ubuntu-latest` and `windows-latest` via [.github/workflows/ci.yml](.github/workflows/ci.yml).
