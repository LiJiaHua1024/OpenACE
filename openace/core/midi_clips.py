"""Validated non-source/General MIDI clip editing operations."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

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
    allowed = {"name", "start_ticks", "duration_ticks", "disabled"}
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
            setattr(clip, key, value)
        # Force model validation of the mutated aggregate before committing.
        MidiClip.model_validate(clip.model_dump())
    except Exception:
        clip.name = original.name
        clip.start_ticks = original.start_ticks
        clip.duration_ticks = original.duration_ticks
        clip.notes = original.notes
        clip.disabled = original.disabled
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
