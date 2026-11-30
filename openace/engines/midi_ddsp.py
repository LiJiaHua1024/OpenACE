"""Optional Apache-2.0 MIDI-DDSP neural instrument renderer.

The engine is intentionally optional because TensorFlow/MIDI-DDSP is heavyweight and
uses legacy dependency pins. OpenACE never substitutes a fake instrument when it is
missing; rendering fails with explicit setup guidance instead.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

from openace.core.audio import read_audio, write_wav
from openace.core.instruments import AI_INSTRUMENTS, validate_ai_instrument_monophonic, validate_instrument_name
from openace.core.models import Project, Track, TrackType
from openace.core.midi_clips import visible_midi_notes
from openace.engines.base import EngineUnavailable
from openace.engines.processes import CancellationToken, run_cancellable
from openace.exporters.midi_lrc import export_midi


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


class MidiDDSPEngine:
    name = "MIDI-DDSP URMP (Apache-2.0 open neural instrument approximation)"

    def __init__(self, executable: str | None = None):
        self.executable = executable or os.environ.get("OPENACE_MIDI_DDSP_EXECUTABLE") or self._default_executable()

    def _default_executable(self) -> str | None:
        local = _repo_root() / "engines/midi-ddsp-venv/bin/midi_ddsp_synthesize"
        if local.exists():
            return str(local)
        return shutil.which("midi_ddsp_synthesize")

    def availability_error(self) -> str | None:
        if not self.executable:
            return "MIDI-DDSP is not installed; run scripts/setup_midi_ddsp.sh or set OPENACE_MIDI_DDSP_EXECUTABLE"
        if not Path(self.executable).exists() and shutil.which(self.executable) is None:
            return f"MIDI-DDSP executable is unavailable: {self.executable}"
        return None

    def render_track(self, project: Project, track: Track, output_path: Path, cancellation: CancellationToken | None = None, progress=None) -> Path:
        error = self.availability_error()
        if error:
            raise EngineUnavailable(error)
        if track.type != TrackType.AI_INSTRUMENT:
            raise ValueError("MIDI-DDSP rendering requires an AI instrument track")
        instrument = validate_instrument_name(track.instrument_name)
        validate_ai_instrument_monophonic(project, track)
        note_count = sum(len(visible_midi_notes(clip)) for clip in track.midi_clips if not clip.disabled)
        if not note_count:
            raise ValueError("AI instrument track has no visible MIDI notes to render")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if progress:
            progress(0.12, "writing instrument MIDI performance")
        with tempfile.TemporaryDirectory(prefix="openace-midi-ddsp-", dir=output_path.parent) as temporary:
            work = Path(temporary)
            midi_path = work / "instrument.mid"
            solo_project = project.model_copy(deep=True)
            solo_track = track.model_copy(deep=True)
            solo_track.midi_program = int(AI_INSTRUMENTS[instrument]["program"])
            solo_project.tracks = [solo_track]
            export_midi(solo_project, midi_path)
            render_dir = work / "rendered"
            command = [
                str(self.executable),
                "--midi_path", str(midi_path),
                "--output_dir", str(render_dir),
            ]
            env = os.environ.copy()
            env.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
            if progress:
                progress(0.22, f"running MIDI-DDSP {instrument} synthesis")
            result = run_cancellable(command, cancellation, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=work)
            if result.returncode != 0:
                details = (result.stderr or result.stdout or "")[-1200:]
                raise EngineUnavailable(f"MIDI-DDSP synthesis failed ({result.returncode}): {details}")
            mix = render_dir / "instrument" / "mix.wav"
            if not mix.exists():
                candidates = list(render_dir.glob("**/mix.wav"))
                mix = candidates[0] if candidates else mix
            if not mix.exists():
                raise EngineUnavailable("MIDI-DDSP completed without producing mix.wav")
            audio, sample_rate = read_audio(mix)
            if not len(audio) or float(abs(audio).max()) < 1e-8:
                raise EngineUnavailable("MIDI-DDSP produced silent/empty instrument audio")
            write_wav(output_path, audio, sample_rate, normalize=False)
        if progress:
            progress(0.9, "instrument audio rendered")
        return output_path
