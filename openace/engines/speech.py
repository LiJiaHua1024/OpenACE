"""Real local Piper neural speech synthesis adapter."""

import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import soundfile as sf

from openace.core.audio import read_audio, true_peak_db
from openace.core.platform_utils import utf8_subprocess_env
from openace.core.speech import SpeechSegment, parse_speech_script
from openace.engines.processes import CancellationToken, JobCancelled, popen_kwargs, terminate_process_tree


def apply_true_peak_ceiling(path: Path, ceiling_dbtp: float = -1.0) -> None:
    """Apply broadband gain only when PCM speech exceeds the true-peak ceiling."""
    audio, sample_rate = read_audio(path)
    measured = true_peak_db(audio, sample_rate)
    if measured <= ceiling_dbtp:
        return
    gain = 10.0 ** ((ceiling_dbtp - measured) / 20.0)
    sf.write(str(path), audio * gain, sample_rate, subtype="PCM_24")


class PiperSpeechEngine:
    """Synthesize speech with official open Piper ONNX voices downloaded without keys."""

    def __init__(self, voices_root: Path):
        self.voices_root = Path(voices_root)
        self.voices_root.mkdir(parents=True, exist_ok=True)
        self._voices: Dict[str, object] = {}

    @staticmethod
    def availability_error() -> Optional[str]:
        try:
            import piper_tts  # noqa: F401
        except Exception:
            return "Piper speech runtime is missing; install OpenACE dependencies including piper-tts"
        return None

    def _download_voice(self, voice_id: str, cancellation: Optional[CancellationToken] = None) -> None:
        command = [sys.executable, "-m", "piper_tts.download_voices", voice_id, "--download-dir", str(self.voices_root)]
        process = subprocess.Popen(
            command,
            env=utf8_subprocess_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            **popen_kwargs(),
        )
        deadline = time.time() + 300
        while process.poll() is None:
            if cancellation is not None and cancellation.cancelled:
                terminate_process_tree(process)
                raise JobCancelled("render job cancelled")
            if time.time() > deadline:
                terminate_process_tree(process)
                raise RuntimeError(f"Piper voice '{voice_id}' download timed out")
            time.sleep(0.05)
        stdout, stderr = process.communicate()
        if process.returncode != 0:
            raise RuntimeError((stderr or stdout or f"Piper voice '{voice_id}' download failed").strip())

    def _load_voice(self, voice_id: str, cancellation: Optional[CancellationToken] = None):
        try:
            from piper_tts import PiperVoice
        except Exception as exc:
            raise RuntimeError("Piper speech runtime is missing; install OpenACE dependencies including piper-tts") from exc
        if voice_id in self._voices:
            return self._voices[voice_id]
        model = self.voices_root / f"{voice_id}.onnx"
        config = self.voices_root / f"{voice_id}.onnx.json"
        if not model.exists() or not config.exists():
            self._download_voice(voice_id, cancellation)
        if not model.exists() or not config.exists():
            raise RuntimeError(f"Piper voice '{voice_id}' download did not produce model/config files")
        loaded = PiperVoice.load(model, config_path=config, use_cuda=False, download_dir=self.voices_root)
        self._voices[voice_id] = loaded
        return loaded

    def synthesize(
        self,
        output_path: Path,
        script: str,
        default_voice: str,
        speed: float = 1.0,
        cancellation: Optional[CancellationToken] = None,
        progress=None,
    ) -> Path:
        """Synthesize a validated multi-speaker script to one 44.1kHz PCM WAV."""
        from piper_tts import SynthesisConfig

        availability = self.availability_error()
        if availability:
            raise RuntimeError(availability)
        segments = parse_speech_script(script, default_voice)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_files: List[Path] = []
        try:
            for index, segment in enumerate(segments):
                if cancellation is not None and cancellation.cancelled:
                    raise JobCancelled("render job cancelled")
                voice = self._load_voice(segment.voice, cancellation)
                config = SynthesisConfig(length_scale=1.0 / float(speed), sentence_silence=0.16)
                chunks = []
                for chunk in voice.synthesize(segment.text, config):
                    if cancellation is not None and cancellation.cancelled:
                        raise JobCancelled("render job cancelled")
                    chunks.append(chunk)
                arrays = [np.asarray(chunk.audio_float_array, dtype=np.float32) for chunk in chunks if len(chunk.audio_float_array)]
                if not arrays:
                    raise RuntimeError(f"Piper produced no audio for speaker turn {index + 1}")
                samples = np.concatenate(arrays)
                sample_rate = int(chunks[0].sample_rate)
                if not np.max(np.abs(samples)) > 1e-4:
                    raise RuntimeError(f"Piper produced silent audio for speaker turn {index + 1}")
                temporary = output_path.with_name(f".{output_path.stem}.segment{index}-{time.time_ns()}.wav")
                sf.write(str(temporary), samples, sample_rate, subtype="PCM_24")
                temporary_files.append(temporary)
                if progress is not None:
                    progress(0.15 + 0.65 * ((index + 1) / len(segments)), f"synthesized speech turn {index + 1}/{len(segments)}")

            command = ["ffmpeg", "-hide_banner", "-v", "error", "-y"]
            for temporary in temporary_files:
                command.extend(["-i", str(temporary)])
            labels = []
            filters = []
            for index in range(len(temporary_files)):
                filters.append(f"[{index}:a]aresample=44100[a{index}]")
                labels.append(f"[a{index}]")
            filters.append("".join(labels) + f"concat=n={len(temporary_files)}:v=0:a=1[out]")
            command.extend(["-filter_complex", ";".join(filters), "-map", "[out]", "-c:a", "pcm_s24le", str(output_path)])
            completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=False)
            if completed.returncode != 0 or not output_path.exists() or output_path.stat().st_size <= 44:
                raise RuntimeError((completed.stderr or "speech concatenation failed").strip())
            audio, sample_rate = read_audio(output_path)
            if sample_rate != 44100 or len(audio) == 0 or not np.max(np.abs(audio)) > 1e-4:
                raise RuntimeError("Piper speech output is missing, silent, or not 44.1kHz PCM")
            apply_true_peak_ceiling(output_path)
            return output_path
        finally:
            for temporary in temporary_files:
                temporary.unlink(missing_ok=True)
