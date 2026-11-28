from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

from openace.core.audio import read_audio
from openace.core.models import AudioClip, Project, TimedLyric, Track, TrackType, new_id

AUDIO_CLIP_OPERATIONS = {"analyze_tempo", "normalize", "reverse", "pitch_shift", "formant_shift", "time_stretch", "align_tempo"}


def _resolve(path_value: str) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else Path.cwd() / path


def _clip_duration(project: Project, clip: AudioClip) -> int:
    return int(clip.duration_ticks or project.ppq * 8)


def visible_clip_audio(project: Project, clip: AudioClip) -> tuple[np.ndarray, int, float, float]:
    """Return the exact raw visible source segment, zero-padded to its musical clip length."""
    path = _resolve(clip.path)
    if not path.exists():
        raise ValueError(f"audio clip file does not exist: {clip.path}")
    data, sr = read_audio(path)
    if data.ndim == 1:
        data = data[:, None]
    duration_ticks = _clip_duration(project, clip)
    source_offset_seconds = project.seconds_between_ticks(clip.start_ticks - int(clip.offset_ticks or 0), clip.start_ticks)
    visible_seconds = project.tick_duration_seconds(clip.start_ticks, duration_ticks)
    source_start = max(0, int(round(source_offset_seconds * sr)))
    target_len = max(1, int(round(visible_seconds * sr)))
    available = data[source_start:min(len(data), source_start + target_len)]
    segment = np.zeros((target_len, data.shape[1]), dtype=np.float32)
    count = min(target_len, len(available))
    if count:
        segment[:count] = available[:count]
    return segment, sr, source_offset_seconds, visible_seconds


def _write_pcm24(path: Path, data: np.ndarray, sample_rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(data, dtype=np.float32), sample_rate, subtype="PCM_24")


def _fit_length(data: np.ndarray, expected_len: int) -> np.ndarray:
    if len(data) == expected_len:
        return np.asarray(data, dtype=np.float32)
    if len(data) > expected_len:
        return np.asarray(data[:expected_len], dtype=np.float32)
    padding = np.zeros((expected_len - len(data), data.shape[1]), dtype=np.float32)
    return np.concatenate([np.asarray(data, dtype=np.float32), padding], axis=0)


def _rubberband(segment: np.ndarray, sample_rate: int, *, tempo: float = 1.0, pitch: float = 1.0) -> np.ndarray:
    """Process audio with ffmpeg's Rubber Band filter while preserving formants for pitch shifts."""
    expected_len = max(1, int(round(len(segment) / tempo)))
    with tempfile.TemporaryDirectory(prefix="openace-rubberband-") as raw:
        tmp = Path(raw)
        source = tmp / "input.wav"
        output = tmp / "output.wav"
        _write_pcm24(source, segment, sample_rate)
        af = (
            f"rubberband=tempo={tempo:.9f}:pitch={pitch:.9f}:"
            "formant=preserved:pitchq=quality:transients=crisp:channels=together"
        )
        cmd = [
            "ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(source),
            "-af", af, "-ar", str(sample_rate), "-c:a", "pcm_s24le", str(output),
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            detail = ""
            if isinstance(exc, subprocess.CalledProcessError):
                detail = exc.stderr.decode("utf-8", "replace")[-500:]
            raise ValueError("ffmpeg Rubber Band audio processing failed" + (f": {detail}" if detail else "")) from exc
        processed, sr = read_audio(output)
    if sr != sample_rate:
        raise ValueError("ffmpeg Rubber Band processing returned an unexpected sample rate")
    if processed.ndim == 1:
        processed = processed[:, None]
    return _fit_length(processed, expected_len)


def analyze_clip_tempo(project: Project, clip: AudioClip) -> float:
    """Estimate a constant BPM from the exact visible clip segment using local onset analysis."""
    segment, sample_rate, _, _ = visible_clip_audio(project, clip)
    mono = np.mean(segment, axis=1) if segment.ndim == 2 else segment
    if len(mono) < sample_rate:
        raise ValueError("at least one second of visible audio is required for tempo analysis")
    try:
        import librosa
    except ImportError as exc:
        raise ValueError("librosa is required for local clip tempo analysis") from exc
    onset = librosa.onset.onset_strength(y=np.asarray(mono, dtype=np.float32), sr=sample_rate)
    if not len(onset) or float(np.max(onset)) < 0.05 or float(np.std(onset)) < 0.01:
        raise ValueError("no detectable rhythmic onsets in the visible clip segment")
    tempo, beat_frames = librosa.beat.beat_track(onset_envelope=onset, sr=sample_rate)
    value = float(np.asarray(tempo).reshape(-1)[0])
    if not math.isfinite(value) or not 30.0 <= value <= 300.0:
        raise ValueError("tempo analysis did not produce a plausible BPM estimate")
    segment, sample_rate, source_offset, _visible = visible_clip_audio(project, clip)
    beat_times = [round(float(t) + source_offset, 6) for t in librosa.frames_to_time(beat_frames, sr=sample_rate)]
    # Estimate the most accented beat phase in the project meter. This is signal
    # evidence, not a fabricated assumption: the phase with the greatest mean onset
    # strength is treated as the downbeat phase.
    numerator = max(1, int(project.time_signature.numerator))
    if len(beat_frames):
        scores = []
        for phase in range(numerator):
            positions = list(range(phase, len(beat_frames), numerator))
            scores.append(float(np.mean(onset[beat_frames[positions]])) if positions else -1.0)
        best_phase = max(range(numerator), key=lambda phase: scores[phase])
        downbeats = [beat_times[index] for index in range(best_phase, len(beat_times), numerator)]
    else:
        downbeats = []
    clip.beat_times = beat_times
    clip.downbeat_times = downbeats
    return round(value, 3)


def _shifted_visible_lyrics(clip: AudioClip, source_offset: float, visible_seconds: float, transform: str, time_scale: float = 1.0) -> list[TimedLyric]:
    """Retime source-relative word timings into the baked visible output segment."""
    shifted: list[TimedLyric] = []
    end_limit = source_offset + visible_seconds
    for word in clip.transcribed_lyrics:
        if word.end < source_offset or word.start > end_limit:
            continue
        start = max(source_offset, float(word.start)) - source_offset
        end = min(end_limit, float(word.end)) - source_offset
        if transform == "reverse":
            start, end = max(0.0, visible_seconds - end), max(0.0, visible_seconds - start)
        elif transform == "stretch":
            start, end = start * time_scale, end * time_scale
        if end <= start:
            continue
        shifted.append(TimedLyric(text=word.text, start=round(start, 6), end=round(end, 6)))
    return sorted(shifted, key=lambda item: item.start)


def _scaled_fade_ticks(project: Project, clip: AudioClip, original_duration_ticks: int, original_seconds: float, output_seconds: float) -> tuple[int, int]:
    """Scale fade positions with stretched content using seconds rather than assuming constant BPM."""
    start = clip.start_ticks
    original_duration = max(1e-9, original_seconds)
    duration_ticks = max(1, int(original_duration_ticks))

    def scale_from_start(ticks: int) -> int:
        if ticks <= 0:
            return 0
        seconds = project.tick_duration_seconds(start, min(ticks, duration_ticks))
        return project.seconds_to_ticks_from(start, seconds / original_duration * output_seconds)

    fade_in = scale_from_start(int(clip.fade_in_ticks or 0))
    fade_out_ticks = int(clip.fade_out_ticks or 0)
    if fade_out_ticks <= 0:
        return fade_in, 0
    fade_out_start_ticks = max(0, duration_ticks - fade_out_ticks)
    fade_out_start_seconds = project.tick_duration_seconds(start, fade_out_start_ticks)
    scaled_start = project.seconds_to_ticks_from(start, fade_out_start_seconds / original_duration * output_seconds)
    new_duration_ticks = project.seconds_to_ticks_from(start, output_seconds)
    return fade_in, max(0, new_duration_ticks - scaled_start)



def _formant_shift(segment: np.ndarray, sample_rate: int, semitones: float) -> np.ndarray:
    """Shift spectral-envelope formants while preserving pitch timing and phase."""
    import librosa
    factor = 2.0 ** (float(semitones) / 12.0)
    n_fft = 2048 if sample_rate >= 16000 else 1024
    hop = n_fft // 4
    freqs = np.linspace(0.0, sample_rate / 2.0, n_fft // 2 + 1)
    output = np.zeros_like(segment)
    for channel in range(segment.shape[1]):
        x = np.ascontiguousarray(segment[:, channel]).astype(np.float32)
        if not np.max(np.abs(x)) > 1e-8:
            continue
        stft = librosa.stft(x, n_fft=n_fft, hop_length=hop, window="hann", center=True)
        magnitude = np.abs(stft)
        phase = stft / np.maximum(magnitude, 1e-12)
        bin_hz = (sample_rate / 2.0) / max(1, magnitude.shape[0] - 1)
        smooth_bins = max(5, int(round(300.0 / max(1.0, bin_hz))))
        if smooth_bins % 2 == 0:
            smooth_bins += 1
        from scipy.ndimage import uniform_filter1d
        envelope = uniform_filter1d(magnitude + 1e-9, size=smooth_bins, axis=0, mode="nearest")
        fine = magnitude / np.maximum(envelope, 1e-9)
        shifted = np.empty_like(envelope)
        for frame in range(envelope.shape[1]):
            shifted[:, frame] = np.interp(freqs / factor, freqs, envelope[:, frame], left=envelope[0, frame], right=envelope[-1, frame])
        rebuilt = librosa.istft((fine * shifted) * phase, hop_length=hop, window="hann", center=True, length=len(x))
        peak_in = float(np.max(np.abs(x)))
        peak_out = float(np.max(np.abs(rebuilt))) if len(rebuilt) else 0.0
        if peak_out > 1e-8:
            rebuilt = rebuilt * min(1.0, peak_in / peak_out)
        output[:, channel] = rebuilt[:len(x)].astype(np.float32)
    return output


def process_audio_clip(
    project: Project,
    clip: AudioClip,
    operation: str,
    uploads_dir: Path,
    *,
    pitch_semitones: float = 0.0,
    formant_semitones: float = 0.0,
    tempo_factor: Optional[float] = None,
) -> tuple[AudioClip, Optional[Path], float | None]:
    """Analyze or bake a truthful visible-segment audio transform into a new media file.

    Processing is intentionally segment-exact rather than a fake live effect. Undo restores
    the prior project reference, while the original uploaded media file remains untouched.
    """
    operation = str(operation or "").strip()
    if operation not in AUDIO_CLIP_OPERATIONS:
        raise ValueError("unsupported audio clip operation: " + (operation or "<empty>"))
    if operation == "analyze_tempo":
        bpm = analyze_clip_tempo(project, clip)
        clip.analyzed_bpm = bpm
        return clip, None, bpm

    segment, sample_rate, source_offset, visible_seconds = visible_clip_audio(project, clip)
    if not np.max(np.abs(segment)) > 1e-7:
        raise ValueError("cannot process a silent or empty visible clip segment")
    original_duration_ticks = max(1, _clip_duration(project, clip))
    transform = "copy"
    time_scale = 1.0
    output_seconds = visible_seconds
    parameters: dict[str, float | str] = {}

    if operation == "normalize":
        peak = float(np.max(np.abs(segment)))
        target_peak = 10.0 ** (-3.0 / 20.0)
        processed = np.asarray(segment * (target_peak / peak), dtype=np.float32)
        parameters = {"target_peak_dbfs": -3.0, "input_peak_dbfs": round(20.0 * math.log10(peak), 3)}
    elif operation == "reverse":
        processed = np.ascontiguousarray(segment[::-1], dtype=np.float32)
        transform = "reverse"
    elif operation == "pitch_shift":
        semitones = float(pitch_semitones)
        if not math.isfinite(semitones) or not -24.0 <= semitones <= 24.0 or abs(semitones) < 1e-9:
            raise ValueError("pitch shift requires a nonzero semitone amount in [-24, 24]")
        processed = _rubberband(segment, sample_rate, pitch=2.0 ** (semitones / 12.0))
        parameters = {"semitones": semitones, "formant": "preserved"}
    elif operation == "formant_shift":
        semitones = float(formant_semitones)
        if not math.isfinite(semitones) or not -12.0 <= semitones <= 12.0 or abs(semitones) < 1e-9:
            raise ValueError("formant shift requires a nonzero semitone amount in [-12, 12]")
        processed = _formant_shift(segment, sample_rate, semitones)
        parameters = {"semitones": semitones, "pitch": "preserved", "method": "spectral-envelope"}
    else:
        if operation == "time_stretch":
            if tempo_factor is None:
                raise ValueError("time stretch requires tempo_factor")
            factor = float(tempo_factor)
        else:
            source_bpm = clip.analyzed_bpm or analyze_clip_tempo(project, clip)
            clip.analyzed_bpm = source_bpm
            target_bpm = project.bpm_at(clip.start_ticks)
            factor = float(target_bpm) / float(source_bpm)
            parameters = {"analyzed_bpm": source_bpm, "target_project_bpm": round(float(target_bpm), 6)}
        if not math.isfinite(factor) or not 0.5 <= factor <= 2.0 or abs(factor - 1.0) < 1e-9:
            raise ValueError("time stretch factor must differ from 1 and stay within [0.5, 2.0]")
        processed = _rubberband(segment, sample_rate, tempo=factor)
        output_seconds = len(processed) / sample_rate
        time_scale = 1.0 / factor
        transform = "stretch"
        parameters.update({"tempo_factor": round(factor, 9)})

    output = uploads_dir / f"{new_id('clipproc')}_{operation}.wav"
    _write_pcm24(output, processed, sample_rate)

    history = list(getattr(clip, "processing_history", []) or [])
    history.append({
        "operation": operation,
        "source_path": str(_resolve(clip.path)),
        "source_offset_seconds": round(source_offset, 6),
        "visible_seconds": round(visible_seconds, 6),
        **parameters,
    })
    previous_analyzed_bpm = clip.analyzed_bpm
    clip.processing_history = history
    clip.path = str(output)
    clip.offset_ticks = 0

    if transform == "stretch":
        old_fade_in, old_fade_out = int(clip.fade_in_ticks or 0), int(clip.fade_out_ticks or 0)
        clip.duration_ticks = project.seconds_to_ticks_from(clip.start_ticks, output_seconds)
        fade_in, fade_out = _scaled_fade_ticks(project, clip, original_duration_ticks, visible_seconds, output_seconds)
        clip.fade_in_ticks = fade_in if old_fade_in else 0
        clip.fade_out_ticks = fade_out if old_fade_out else 0
    else:
        clip.duration_ticks = original_duration_ticks
        if transform == "reverse":
            clip.fade_in_ticks, clip.fade_out_ticks = int(clip.fade_out_ticks or 0), int(clip.fade_in_ticks or 0)

    if operation == "align_tempo":
        clip.analyzed_bpm = round(float(parameters["target_project_bpm"]), 3)
    elif operation == "time_stretch" and previous_analyzed_bpm:
        clip.analyzed_bpm = round(float(previous_analyzed_bpm) * float(parameters["tempo_factor"]), 3)
    # Normalize/reverse/pitch shifting do not change the underlying beat rate.

    def retimed(times: list[float]) -> list[float]:
        values = []
        end_limit = source_offset + visible_seconds
        for source_time in times:
            if source_time < source_offset or source_time > end_limit:
                continue
            relative = float(source_time) - source_offset
            if transform == "reverse":
                relative = max(0.0, visible_seconds - relative)
            elif transform == "stretch":
                relative *= time_scale
            values.append(round(relative, 6))
        return sorted(values)
    clip.beat_times = retimed(list(clip.beat_times or []))
    clip.downbeat_times = retimed(list(clip.downbeat_times or []))
    clip.transcribed_lyrics = _shifted_visible_lyrics(clip, source_offset, visible_seconds, transform, time_scale)
    return clip, output, clip.analyzed_bpm




def auto_analyze_long_clip_tempo(project: Project, clip: AudioClip) -> None:
    """Analyze reference BPM automatically for clips at least one minute long.

    Failure is intentionally silent because the commercial-host contract treats this as
    best-effort reference metadata; users can still run Analyze Tempo manually and see
    the actionable error there.
    """
    if clip.analyzed_bpm is not None:
        return
    try:
        duration_seconds = project.tick_duration_seconds(clip.start_ticks, clip.duration_ticks or 0)
        if duration_seconds >= 60.0:
            clip.analyzed_bpm = analyze_clip_tempo(project, clip)
    except Exception:
        return

def set_clip_analyzed_bpm(clip: AudioClip, bpm: Optional[float]) -> None:
    """Set or clear the clip's reference-only analyzed BPM.

    The value is documented as analysis metadata: it must never alter playback or
    warping by itself. Invalid/nonfinite values are rejected instead of silently
    becoming meaningless badge text.
    """
    if bpm is None:
        clip.analyzed_bpm = None
        return
    value = float(bpm)
    if not math.isfinite(value) or value < 30.0 or value > 300.0:
        raise ValueError("analyzed BPM must be blank or a finite value between 30 and 300")
    clip.analyzed_bpm = value

def vocal_midi_track_from_clip(project: Project, clip: AudioClip) -> tuple[Track, dict]:
    """Convert the exact visible clip segment into aligned editable vocal notes.

    Pitch extraction is mandatory and must come from the real audio. Lyric transcription
    is best-effort evidence: words are shifted into project time before alignment, while
    ASR failure leaves notes blank and is reported rather than inventing placeholders.
    """
    segment, sample_rate, _, _ = visible_clip_audio(project, clip)
    if not len(segment) or not np.max(np.abs(segment)) > 1e-7:
        raise ValueError("cannot convert a silent or empty visible clip segment to MIDI")
    from openace.importers.audio import assign_lyrics_to_notes, audio_to_midi_notes, transcribe_lyric_words

    with tempfile.TemporaryDirectory(prefix="openace-vocal-midi-") as raw:
        excerpt = Path(raw) / "visible-vocal.wav"
        _write_pcm24(excerpt, segment, sample_rate)
        raw_notes = audio_to_midi_notes(excerpt, project)
        if not raw_notes:
            raise ValueError("no stable monophonic pitch contour found in the visible clip segment")
        words = []
        lyric_language = "en"
        lyric_error = None
        try:
            words, lyric_language = transcribe_lyric_words(excerpt)
        except Exception as exc:
            lyric_error = str(exc)

    clip_start_seconds = project.ticks_to_seconds(clip.start_ticks)
    notes = []
    for note in raw_notes:
        # audio_to_midi_notes intentionally measured the excerpt from zero. Convert those
        # relative seconds back through the tempo map, then re-anchor them at the clip's
        # actual arrangement position so piecewise/linear tempo maps remain correct.
        relative_start_seconds = project.ticks_to_seconds(note.start_ticks)
        relative_end_seconds = project.ticks_to_seconds(note.start_ticks + note.duration_ticks)
        start_ticks = clip.start_ticks + project.seconds_to_ticks_from(clip.start_ticks, relative_start_seconds)
        end_ticks = clip.start_ticks + project.seconds_to_ticks_from(clip.start_ticks, relative_end_seconds)
        note.start_ticks = start_ticks
        note.duration_ticks = max(1, end_ticks - start_ticks)
        notes.append(note)

    assigned = 0
    if words:
        project_words = [
            {"text": str(word["text"]), "start": float(word["start"]) + clip_start_seconds, "end": float(word["end"]) + clip_start_seconds}
            for word in words
        ]
        assigned = assign_lyrics_to_notes(notes, project_words, project, lyric_language)
        if not assigned:
            lyric_error = "transcribed lyrics could not be aligned to the extracted melody"

    source_name = clip.label or Path(clip.path).stem or "audio clip"
    track = project.add_track(
        Track(
            name=f"Vocal MIDI — {source_name}",
            type=TrackType.VOCAL,
            color="#9fd7ff",
            language=lyric_language,
        )
    )
    track.notes = sorted(notes, key=lambda item: (item.start_ticks, item.pitch))
    provenance = {
        "clip_id": clip.id,
        "source_path": str(_resolve(clip.path)),
        "track_id": track.id,
        "note_count": len(notes),
        "lyric_language": lyric_language if words else None,
        "lyric_word_count": len(words),
        "assigned_word_count": assigned,
        "lyric_error": lyric_error,
    }
    conversions = list(project.metadata.get("vocal_midi_conversions", []))
    conversions.append(provenance)
    project.metadata["vocal_midi_conversions"] = conversions
    return track, provenance
