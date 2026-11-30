#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV="$ROOT/engines/midi-ddsp-venv"
python3 -m venv "$VENV"
"$VENV/bin/pip" install --upgrade pip setuptools wheel
# crepe's legacy sdist requires setuptools inside the non-isolated build environment.
"$VENV/bin/pip" install --no-build-isolation 'crepe<0.0.13'
"$VENV/bin/pip" install midi-ddsp
"$VENV/bin/midi_ddsp_download_model_weights"
echo "MIDI-DDSP installed at $VENV"
