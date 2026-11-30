"""Validated non-source/General MIDI clip editing operations."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Literal, Optional

from openace.core.models import MidiClip, MidiNote, Project, Track, TrackType, new_id


def require_midi_track(project: Project, track_id: str) -> Track:
    track = project.track(track_id)
    if track.type not in {TrackType.MIDI, TrackType.AI_INSTRUMENT}:
        raise ValueError("MIDI clip operation requires a MIDI or AI instrument track")
    return track


def find_midi_clip(project: Project, clip_id: str) -> tuple[Track, MidiClip]:
    for track in project.tracks:
        for clip in track.midi_clips:
            if clip.id == clip_id:
                return track, clip
    raise KeyError(f"MIDI clip not found: {clip_id}")


def create_midi_track(project: Project, name: str = "MIDI Track") -> Track:
    name = str(name).strip() or "MIDI Track"
    track = project.add_track(Track(name=name, type=TrackType.MIDI, color="#5aa7ff", voice_id="", language=""))
    return track


def create_midi_clip(project: Project, track_id: str, start_ticks: int, duration_ticks: Optional[int] = None, name: str = "MIDI Clip") -> MidiClip:
    track = require_midi_track(project, track_id)
    start_ticks = int(start_ticks)
    if start_ticks < 0:
        raise ValueError("MIDI clip start must be non-negative")
    duration = int(duration_ticks or project.bar_ticks_at(start_ticks))
    if duration <= 0:
        raise ValueError("MIDI clip duration must be positive")
    clip = MidiClip(name=str(name).strip() or "MIDI Clip", start_ticks=start_ticks, duration_ticks=duration)
    track.midi_clips.append(clip)
    track.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return clip


def _coerce_notes(raw_notes: Iterable[Dict[str, Any] | MidiNote]) -> List[MidiNote]:
    notes: List[MidiNote] = []
    for raw in raw_notes:
        note = raw if isinstance(raw, MidiNote) else MidiNote(**dict(raw))
        notes.append(note)
    return sorted(notes, key=lambda item: (item.start_ticks, item.pitch, item.id))


def replace_midi_clip_notes(project: Project, clip_id: str, raw_notes: Iterable[Dict[str, Any] | MidiNote]) -> MidiClip:
    _track, clip = find_midi_clip(project, clip_id)
    original = list(clip.notes)
    try:
        clip.notes = _coerce_notes(raw_notes)
    except Exception:
        clip.notes = original
        raise
    project.touch()
    return clip


def update_midi_clip(project: Project, clip_id: str, patch: Dict[str, Any]) -> MidiClip:
    allowed = {"name", "start_ticks", "duration_ticks", "disabled", "fade_in_ticks", "fade_out_ticks"}
    unknown = sorted(set(patch) - allowed)
    if unknown:
        raise ValueError("unsupported MIDI clip patch fields: " + ", ".join(unknown))
    track, clip = find_midi_clip(project, clip_id)
    original = clip.model_copy(deep=True)
    try:
        for key, value in patch.items():
            if key == "name":
                value = str(value).strip()
                if not value:
                    raise ValueError("MIDI clip name must not be empty")
            elif key in {"start_ticks", "duration_ticks"}:
                value = int(value)
                if key == "start_ticks" and value < 0:
                    raise ValueError("MIDI clip start must be non-negative")
                if key == "duration_ticks" and value <= 0:
                    raise ValueError("MIDI clip duration must be positive")
            elif key == "disabled":
                value = bool(value)
            elif key in {"fade_in_ticks", "fade_out_ticks"}:
                value = int(value)
                if value < 0:
                    raise ValueError(f"{key} must be non-negative")
            setattr(clip, key, value)
        validate_midi_clip_fades(clip)
        # Force model validation of the mutated aggregate before committing.
        MidiClip.model_validate(clip.model_dump())
    except Exception:
        clip.name = original.name
        clip.start_ticks = original.start_ticks
        clip.duration_ticks = original.duration_ticks
        clip.notes = original.notes
        clip.disabled = original.disabled
        clip.fade_in_ticks = original.fade_in_ticks
        clip.fade_out_ticks = original.fade_out_ticks
        raise
    track.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return clip


def delete_midi_clip(project: Project, clip_id: str) -> bool:
    track, clip = find_midi_clip(project, clip_id)
    before = len(track.midi_clips)
    track.midi_clips = [item for item in track.midi_clips if item.id != clip_id]
    deleted = len(track.midi_clips) != before
    if deleted:
        project.touch()
    return deleted


def validate_midi_clip_fades(clip: MidiClip) -> None:
    if clip.fade_in_ticks + clip.fade_out_ticks > clip.duration_ticks:
        raise ValueError("MIDI clip fade-in plus fade-out must not exceed clip duration")


@dataclass(frozen=True)
class MidiCrossfadeInterval:
    start_ticks: int
    end_ticks: int
    role: Literal["outgoing", "incoming"]
    other_clip_id: str


def midi_crossfade_intervals(track: Track, clip: MidiClip) -> List[MidiCrossfadeInterval]:
    """Automatic overlap intervals for same-track MIDI clips.

    ACE documents cross-fades when dragging a fade across connected clips but does
    not document MIDI-specific shaping. OpenACE uses the same equal-power overlap
    approximation as audio clips and keeps that boundary explicit.
    """
    if clip.disabled or clip.duration_ticks <= 0:
        return []
    ordered = sorted((item for item in track.midi_clips if not item.disabled), key=lambda item: (item.start_ticks, item.id))
    positions = {item.id: index for index, item in enumerate(ordered)}
    clip_start = clip.start_ticks
    clip_end = clip.end_ticks
    intervals: List[MidiCrossfadeInterval] = []
    for other in ordered:
        if other.id == clip.id:
            continue
        start = max(clip_start, other.start_ticks)
        end = min(clip_end, other.end_ticks)
        if end <= start:
            continue
        role: Literal["outgoing", "incoming"] = "outgoing" if positions[clip.id] < positions[other.id] else "incoming"
        intervals.append(MidiCrossfadeInterval(start, end, role, other.id))
    return intervals


def midi_crossfade_gain_at(track: Track, clip: MidiClip, position_ticks: float) -> float:
    gain = 1.0
    for interval in midi_crossfade_intervals(track, clip):
        if position_ticks < interval.start_ticks or position_ticks > interval.end_ticks:
            continue
        progress = max(0.0, min(1.0, (position_ticks - interval.start_ticks) / max(1e-9, interval.end_ticks - interval.start_ticks)))
        gain *= math.cos(progress * math.pi / 2.0) if interval.role == "outgoing" else math.sin(progress * math.pi / 2.0)
    return gain


def duplicate_midi_clip(project: Project, clip_id: str) -> MidiClip:
    """Duplicate a MIDI clip immediately after its visible end with fresh ids."""
    track, clip = find_midi_clip(project, clip_id)
    duplicate = clip.model_copy(deep=True)
    duplicate.id = new_id("midiclip")
    duplicate.start_ticks = clip.end_ticks
    duplicate.notes = [
        MidiNote(id=new_id("midinote"), start_ticks=note.start_ticks, duration_ticks=note.duration_ticks, pitch=note.pitch, velocity=note.velocity)
        for note in duplicate.notes
    ]
    track.midi_clips.append(duplicate)
    track.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return duplicate


def split_midi_clip(project: Project, clip_id: str, split_ticks: int) -> tuple[MidiClip, MidiClip]:
    """Split a MIDI clip at an absolute project tick.

    Notes crossing the boundary are cut into left/right portions so no audio leaks
    outside either visible clip; this explicit bounded behavior preserves playback.
    """
    track, clip = find_midi_clip(project, clip_id)
    split_ticks = int(split_ticks)
    end = clip.end_ticks
    if split_ticks <= clip.start_ticks or split_ticks >= end:
        raise ValueError("MIDI clip split point must be inside the clip")
    original_notes = list(visible_midi_notes(clip))
    left_duration = split_ticks - clip.start_ticks
    right_duration = end - split_ticks
    left_notes: List[MidiNote] = []
    right_notes: List[MidiNote] = []
    for note in original_notes:
        note_end = note.end_ticks
        if note.start_ticks < left_duration:
            left_notes.append(MidiNote(
                id=new_id("midinote"),
                start_ticks=note.start_ticks,
                duration_ticks=min(note_end, left_duration) - note.start_ticks,
                pitch=note.pitch,
                velocity=note.velocity,
            ))
        if note_end > left_duration:
            right_start = max(0, note.start_ticks - left_duration)
            right_end = note_end - left_duration
            right_notes.append(MidiNote(
                id=new_id("midinote"),
                start_ticks=right_start,
                duration_ticks=right_end - right_start,
                pitch=note.pitch,
                velocity=note.velocity,
            ))
    original_clip = clip.model_copy(deep=True)
    right = clip.model_copy(deep=True)
    right.id = new_id("midiclip")
    right.start_ticks = split_ticks
    right.duration_ticks = right_duration
    right.notes = right_notes
    # Explicit interpretation because ACE does not document fade ownership after a
    # MIDI split: outer edge fades stay on their respective outer clips; the new
    # internal split boundary itself gets no artificial fade.
    right.fade_in_ticks = 0
    right.fade_out_ticks = min(clip.fade_out_ticks, right_duration)
    try:
        clip.duration_ticks = left_duration
        clip.notes = left_notes
        clip.fade_in_ticks = min(clip.fade_in_ticks, left_duration)
        clip.fade_out_ticks = 0
        validate_midi_clip_fades(clip)
        validate_midi_clip_fades(right)
        MidiClip.model_validate(clip.model_dump())
        MidiClip.model_validate(right.model_dump())
    except Exception:
        clip.name = original_clip.name
        clip.start_ticks = original_clip.start_ticks
        clip.duration_ticks = original_clip.duration_ticks
        clip.notes = original_clip.notes
        clip.disabled = original_clip.disabled
        clip.fade_in_ticks = original_clip.fade_in_ticks
        clip.fade_out_ticks = original_clip.fade_out_ticks
        raise
    index = track.midi_clips.index(clip)
    track.midi_clips.insert(index + 1, right)
    track.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return clip, right


def visible_midi_notes(clip: MidiClip) -> List[MidiNote]:
    """Visible clip-local notes, cut at the right clip boundary.

    ACE does not document whether a note starting inside a trimmed MIDI clip sustains
    beyond the clip edge. OpenACE explicitly cuts it at the boundary instead of silently
    leaking audio outside the visible clip.
    """
    visible: List[MidiNote] = []
    for note in clip.notes:
        start = max(0, note.start_ticks)
        end = min(int(clip.duration_ticks), note.end_ticks)
        if end > start:
            visible.append(MidiNote(id=note.id, start_ticks=start, duration_ticks=end - start, pitch=note.pitch, velocity=note.velocity))
    return visible
