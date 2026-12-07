from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from openace.core.audio import write_wav
from openace.core.models import AudioClip, Project, Track, TrackType, new_id
from openace.exporters.master import _resolve, _track_audio_buffers


def _clip_end_ticks(clip: AudioClip) -> int:
    if clip.duration_ticks is None or clip.duration_ticks <= 0:
        raise ValueError("consolidation requires clips with measured finite durations")
    return clip.start_ticks + clip.duration_ticks


def _validate_selection(project: Project, track: Track, clip_ids: list[str]) -> list[AudioClip]:
    if track.type == TrackType.VOCAL:
        raise ValueError("audio consolidation requires an audio or accompaniment track")
    unique_ids = list(dict.fromkeys(clip_ids))
    if not unique_ids:
        raise ValueError("select at least one audio clip to consolidate")
    selected: list[AudioClip] = []
    missing: list[str] = []
    for clip_id in unique_ids:
        clip = next((item for item in track.clips if item.id == clip_id), None)
        if clip is None:
            missing.append(clip_id)
        else:
            selected.append(clip)
    if missing:
        raise ValueError(f"clip not found on selected track: {missing[0]}")
    if any(clip.disabled for clip in selected):
        raise ValueError("enable disabled clips before consolidating them")
    if any(clip.transcribed_lyrics for clip in selected):
        raise ValueError("consolidating clips with editable ASR lyric timings is not yet supported; duplicate the clips first or correct lyrics after consolidation")
    intervals = sorted((clip.start_ticks, _clip_end_ticks(clip), clip.id) for clip in selected)
    selected_ids = {clip.id for clip in selected}
    for start, end, clip_id in intervals:
        for other in track.clips:
            if other.id in selected_ids or other.disabled:
                continue
            if other.duration_ticks is not None:
                overlaps = start < other.start_ticks + other.duration_ticks and end > other.start_ticks
            else:
                # Durationless clips extend to their physical source end. Measure that
                # end instead of pretending overlap semantics are known.
                try:
                    info = sf.info(str(_resolve(other.path)))
                    if info.samplerate <= 0:
                        raise ValueError("invalid sample rate")
                    source_seconds = info.frames / info.samplerate
                except Exception as exc:
                    raise ValueError(f"cannot validate overlap with unselected durationless clip {other.id}: unreadable audio") from exc
                source_offset_seconds = project.seconds_between_ticks(other.start_ticks - other.offset_ticks, other.start_ticks)
                other_start_seconds = project.ticks_to_seconds(other.start_ticks)
                other_end_seconds = other_start_seconds + max(0.0, source_seconds - source_offset_seconds)
                overlaps = project.ticks_to_seconds(start) < other_end_seconds and project.ticks_to_seconds(end) > other_start_seconds
            if overlaps:
                raise ValueError("selected clips overlap an unselected clip; consolidate the overlapping group together or move it first")
    return sorted(selected, key=lambda clip: (clip.start_ticks, clip.id))


def consolidate_track_clips(project: Project, track: Track, clip_ids: list[str], output_dir: Path, sample_rate: int = 48000) -> tuple[AudioClip, Path]:
    """Render selected same-track clips into one pre-fader PCM clip.

    The bounce intentionally excludes track volume/pan/automation because those remain
    live mixer controls. Clip trims, clip gain, fades, automatic selected-clip
    crossfades, and already-rendered warp/processing proxy audio are baked. Gaps are
    preserved as silence. Summing is raw floating-point mixdown rather than a hidden
    loudness normalize; PCM encoding clips exactly like the eventual output path.
    """
    selected = _validate_selection(project, track, clip_ids)
    selected_ids = {clip.id for clip in selected}
    isolated = track.model_copy(deep=True)
    isolated.clips = [clip.model_copy(deep=True) for clip in selected]
    buffers = _track_audio_buffers(project, isolated, sample_rate, apply_track_mixdown=False, clip_ids=selected_ids, preserve_tail=False)
    if not buffers:
        raise ValueError("selected clips contain no decodable audible audio")
    max_len = max((len(data) for data, _rate in buffers), default=0)
    mixed = np.zeros((max_len, 2), dtype=np.float32)
    for data, rate in buffers:
        if rate != sample_rate:
            raise ValueError("internal consolidation resampling mismatch")
        if data.ndim == 1:
            data = data[:, None].repeat(2, axis=1)
        elif data.shape[1] == 1:
            data = data.repeat(2, axis=1)
        mixed[:len(data), :2] += data[:, :2]
    start_ticks = min(clip.start_ticks for clip in selected)
    end_ticks = max(_clip_end_ticks(clip) for clip in selected)
    if end_ticks <= start_ticks:
        raise ValueError("selected clips resolve to an empty consolidation range")
    start_sample = int(round(project.ticks_to_seconds(start_ticks) * sample_rate))
    end_sample = int(round(project.ticks_to_seconds(end_ticks) * sample_rate))
    if end_sample <= start_sample:
        raise ValueError("selected clips resolve to an empty audio range")
    if len(mixed) < end_sample:
        padding = np.zeros((end_sample - len(mixed), 2), dtype=np.float32)
        mixed = np.concatenate([mixed, padding], axis=0) if len(mixed) else padding
    bounced = np.array(mixed[start_sample:end_sample], dtype=np.float32, copy=True)
    if not len(bounced) or not np.isfinite(bounced).all():
        raise ValueError("consolidation produced invalid audio")
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"consolidated-{new_id('clip')}.wav"
    write_wav(output, bounced, sample_rate, normalize=False)
    label_parts = [clip.label or Path(clip.path).stem for clip in selected[:3]]
    label = " + ".join(part for part in label_parts if part) or "Consolidated audio"
    consolidated = AudioClip(
        path=str(output),
        start_ticks=start_ticks,
        duration_ticks=end_ticks - start_ticks,
        offset_ticks=0,
        label=label if len(selected) <= 3 else f"{label} +{len(selected) - 3}",
        processing_history=[{
            "operation": "consolidate",
            "source_clip_ids": [clip.id for clip in selected],
            "sample_rate": sample_rate,
            "baked": ["trim", "clip_gain", "manual_fades", "automatic_selected_clip_crossfades", "rendered_warp_or_processing_proxy"],
            "not_baked": ["track_volume", "track_pan", "track_mix_automation"],
        }],
    )
    track.clips = [clip for clip in track.clips if clip.id not in selected_ids]
    track.clips.append(consolidated)
    track.clips.sort(key=lambda clip: (clip.start_ticks, clip.id))
    return consolidated, output
