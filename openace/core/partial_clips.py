"""Partial clip-range editing helpers.

ACE documents that dragging a selection over part of clips lets users copy/clone,
delete, split, deactivate, and move that covered part, but it does not document
edge inclusivity or fade ownership. OpenACE uses explicit half-open tick ranges
[start, end), clips note/audio content at range boundaries, and gives newly cut
interior boundaries no artificial fade.
"""
from __future__ import annotations

from typing import Iterable, Optional

from openace.core.midi_clips import slice_controller_curves
from openace.core.models import AudioClip, MidiClip, MidiNote, Project, new_id


def audio_clip_duration(project: Project, clip: AudioClip) -> int:
    return max(1, int(clip.duration_ticks or project.ppq * 8))


def _validate_range(start_ticks: int, end_ticks: int) -> tuple[int, int]:
    start = int(start_ticks)
    end = int(end_ticks)
    if start < 0 or end <= start:
        raise ValueError("clip range must be non-negative with end after start")
    return start, end


def _audio_piece(project: Project, source: AudioClip, start_ticks: int, end_ticks: int, *, fresh: bool) -> AudioClip:
    clip_start = int(source.start_ticks)
    duration = audio_clip_duration(project, source)
    clip_end = clip_start + duration
    start = max(clip_start, int(start_ticks))
    end = min(clip_end, int(end_ticks))
    if end <= start:
        raise ValueError("audio clip piece is empty")
    piece = source.model_copy(deep=True)
    if fresh:
        piece.id = new_id("clip")
    piece.start_ticks = start
    piece.duration_ticks = end - start
    piece.offset_ticks = max(0, int(source.offset_ticks or 0) + (start - clip_start))
    if start > clip_start:
        piece.fade_in_ticks = 0
    if end < clip_end:
        piece.fade_out_ticks = 0
    piece.fade_in_ticks = min(int(piece.fade_in_ticks or 0), piece.duration_ticks)
    piece.fade_out_ticks = min(int(piece.fade_out_ticks or 0), piece.duration_ticks)
    return piece


def cut_audio_clip_range(project: Project, source: AudioClip, start_ticks: int, end_ticks: int) -> list[AudioClip]:
    """Remove a half-open absolute-tick range from one audio clip."""
    start, end = _validate_range(start_ticks, end_ticks)
    clip_start = int(source.start_ticks)
    clip_end = clip_start + audio_clip_duration(project, source)
    overlap_start = max(clip_start, start)
    overlap_end = min(clip_end, end)
    if overlap_end <= overlap_start:
        return [source]
    if overlap_start <= clip_start and overlap_end >= clip_end:
        return []
    pieces: list[AudioClip] = []
    if overlap_start > clip_start:
        pieces.append(_audio_piece(project, source, clip_start, overlap_start, fresh=False))
    if overlap_end < clip_end:
        pieces.append(_audio_piece(project, source, overlap_end, clip_end, fresh=bool(pieces)))
    return pieces


def split_audio_clip_range(project: Project, source: AudioClip, start_ticks: int, end_ticks: int) -> list[AudioClip]:
    """Split out the selected part of one audio clip into contiguous pieces."""
    start, end = _validate_range(start_ticks, end_ticks)
    clip_start = int(source.start_ticks)
    clip_end = clip_start + audio_clip_duration(project, source)
    overlap_start = max(clip_start, start)
    overlap_end = min(clip_end, end)
    if overlap_end <= overlap_start or (overlap_start <= clip_start and overlap_end >= clip_end):
        return [source]
    ranges = []
    if overlap_start > clip_start:
        ranges.append((clip_start, overlap_start))
    ranges.append((overlap_start, overlap_end))
    if overlap_end < clip_end:
        ranges.append((overlap_end, clip_end))
    return [_audio_piece(project, source, a, b, fresh=index > 0) for index, (a, b) in enumerate(ranges)]


def _midi_notes_in_range(notes: Iterable[MidiNote], start: int, end: int, *, fresh_ids: bool) -> list[MidiNote]:
    result: list[MidiNote] = []
    for note in sorted(notes, key=lambda item: (item.start_ticks, item.pitch, item.id)):
        overlap_start = max(int(note.start_ticks), start)
        overlap_end = min(int(note.start_ticks) + int(note.duration_ticks), end)
        if overlap_end <= overlap_start:
            continue
        result.append(MidiNote(
            id=new_id("midinote") if fresh_ids else note.id,
            start_ticks=overlap_start - start,
            duration_ticks=overlap_end - overlap_start,
            pitch=note.pitch,
            velocity=note.velocity,
        ))
    return result


def midi_clip_piece(source: MidiClip, start_ticks: int, end_ticks: int, *, fresh: bool = True) -> MidiClip:
    """Copy the half-open absolute-tick portion of a MIDI clip as a standalone clip."""
    start, end = _validate_range(start_ticks, end_ticks)
    clip_start = int(source.start_ticks)
    clip_end = clip_start + int(source.duration_ticks)
    overlap_start = max(clip_start, start)
    overlap_end = min(clip_end, end)
    if overlap_end <= overlap_start:
        raise ValueError("MIDI clip piece is empty")
    local_start = overlap_start - clip_start
    local_end = overlap_end - clip_start
    piece = source.model_copy(deep=True)
    piece.id = new_id("midiclip") if fresh else source.id
    piece.start_ticks = overlap_start
    piece.duration_ticks = overlap_end - overlap_start
    piece.notes = _midi_notes_in_range(source.notes, local_start, local_end, fresh_ids=True)
    if local_start > 0:
        piece.fade_in_ticks = 0
    if overlap_end < clip_end:
        piece.fade_out_ticks = 0
    piece.fade_in_ticks = min(int(piece.fade_in_ticks or 0), piece.duration_ticks)
    piece.fade_out_ticks = min(int(piece.fade_out_ticks or 0), piece.duration_ticks)
    piece.controller_curves = slice_controller_curves(source.controller_curves, local_start, local_end)
    return piece


def _midi_piece_for_span(source: MidiClip, absolute_start: int, absolute_end: int, *, preserve_id: bool) -> MidiClip:
    piece = midi_clip_piece(source, absolute_start, absolute_end, fresh=not preserve_id)
    if preserve_id:
        piece.id = source.id
        piece.notes = [note.model_copy(update={"id": note.id}) for note in piece.notes]
    return piece


def cut_midi_clip_range(source: MidiClip, start_ticks: int, end_ticks: int) -> list[MidiClip]:
    start, end = _validate_range(start_ticks, end_ticks)
    clip_start = int(source.start_ticks)
    clip_end = clip_start + int(source.duration_ticks)
    overlap_start = max(clip_start, start)
    overlap_end = min(clip_end, end)
    if overlap_end <= overlap_start:
        return [source]
    if overlap_start <= clip_start and overlap_end >= clip_end:
        return []
    pieces: list[MidiClip] = []
    if overlap_start > clip_start:
        pieces.append(_midi_piece_for_span(source, clip_start, overlap_start, preserve_id=True))
    if overlap_end < clip_end:
        pieces.append(_midi_piece_for_span(source, overlap_end, clip_end, preserve_id=not pieces))
    return pieces


def split_midi_clip_range(source: MidiClip, start_ticks: int, end_ticks: int) -> list[MidiClip]:
    start, end = _validate_range(start_ticks, end_ticks)
    clip_start = int(source.start_ticks)
    clip_end = clip_start + int(source.duration_ticks)
    overlap_start = max(clip_start, start)
    overlap_end = min(clip_end, end)
    if overlap_end <= overlap_start or (overlap_start <= clip_start and overlap_end >= clip_end):
        return [source]
    ranges = []
    if overlap_start > clip_start:
        ranges.append((clip_start, overlap_start))
    ranges.append((overlap_start, overlap_end))
    if overlap_end < clip_end:
        ranges.append((overlap_end, clip_end))
    return [_midi_piece_for_span(source, a, b, preserve_id=index == 0) for index, (a, b) in enumerate(ranges)]


def delete_clip_time_range(project: Project, start_ticks: int, end_ticks: int) -> dict[str, int]:
    """Delete a half-open arrangement time range from audio and MIDI clips."""
    start, end = _validate_range(start_ticks, end_ticks)
    audio_removed = 0
    midi_removed = 0
    audio_split = 0
    midi_split = 0
    for track in project.tracks:
        next_audio = []
        for clip in track.clips:
            before_end = int(clip.start_ticks) + audio_clip_duration(project, clip)
            pieces = cut_audio_clip_range(project, clip, start, end)
            if not pieces:
                audio_removed += 1
            elif len(pieces) != 1 or pieces[0].start_ticks != clip.start_ticks or pieces[0].duration_ticks != before_end - int(clip.start_ticks):
                if len(pieces) > 1:
                    audio_split += 1
                else:
                    audio_removed += 1
            next_audio.extend(pieces)
        track.clips = sorted(next_audio, key=lambda item: (item.start_ticks, item.id))

        next_midi = []
        for clip in track.midi_clips or []:
            pieces = cut_midi_clip_range(clip, start, end)
            if not pieces:
                midi_removed += 1
            elif len(pieces) != 1 or pieces[0].start_ticks != clip.start_ticks or pieces[0].duration_ticks != clip.duration_ticks:
                if len(pieces) > 1:
                    midi_split += 1
                else:
                    midi_removed += 1
            next_midi.extend(pieces)
        track.midi_clips = sorted(next_midi, key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return {"audio_clips_removed": audio_removed, "midi_clips_removed": midi_removed, "audio_clips_split": audio_split, "midi_clips_split": midi_split}


def split_clip_time_range(project: Project, start_ticks: int, end_ticks: int) -> dict[str, int]:
    """Split out the covered part of intersecting audio and MIDI clips."""
    start, end = _validate_range(start_ticks, end_ticks)
    audio_split = 0
    midi_split = 0
    for track in project.tracks:
        next_audio = []
        for clip in track.clips:
            pieces = split_audio_clip_range(project, clip, start, end)
            if len(pieces) > 1:
                audio_split += 1
            next_audio.extend(pieces)
        track.clips = sorted(next_audio, key=lambda item: (item.start_ticks, item.id))
        next_midi = []
        for clip in track.midi_clips or []:
            pieces = split_midi_clip_range(clip, start, end)
            if len(pieces) > 1:
                midi_split += 1
            next_midi.extend(pieces)
        track.midi_clips = sorted(next_midi, key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return {"audio_clips_split": audio_split, "midi_clips_split": midi_split}

def move_clip_time_range(project: Project, start_ticks: int, end_ticks: int, delta_ticks: int) -> dict[str, int]:
    """Split out intersecting clip portions and move them horizontally as one group.

    The group is clamped at tick zero as a whole, matching arrangement clip dragging.
    Vertical/track movement is intentionally not inferred because ACE does not document
    partial-range cross-track behavior.
    """
    start, end = _validate_range(start_ticks, end_ticks)
    delta = int(delta_ticks)
    moved_audio: list[tuple[AudioClip, int]] = []
    moved_midi: list[tuple[MidiClip, int]] = []

    for track in project.tracks:
        next_audio = []
        for clip in track.clips:
            pieces = split_audio_clip_range(project, clip, start, end)
            overlap_start = max(int(clip.start_ticks), start)
            overlap_end = min(int(clip.start_ticks) + audio_clip_duration(project, clip), end)
            if overlap_end > overlap_start:
                selected = next((piece for piece in pieces if int(piece.start_ticks) == overlap_start and audio_clip_duration(project, piece) == overlap_end - overlap_start), None)
                if selected is not None:
                    moved_audio.append((selected, overlap_start))
            next_audio.extend(pieces)
        track.clips = next_audio

        next_midi = []
        for clip in track.midi_clips or []:
            pieces = split_midi_clip_range(clip, start, end)
            overlap_start = max(int(clip.start_ticks), start)
            overlap_end = min(int(clip.start_ticks) + int(clip.duration_ticks), end)
            if overlap_end > overlap_start:
                selected = next((piece for piece in pieces if int(piece.start_ticks) == overlap_start and int(piece.duration_ticks) == overlap_end - overlap_start), None)
                if selected is not None:
                    moved_midi.append((selected, overlap_start))
            next_midi.extend(pieces)
        track.midi_clips = next_midi

    originals = [original for _, original in moved_audio + moved_midi]
    if not originals:
        return {"audio_clips_moved": 0, "midi_clips_moved": 0, "delta_ticks": 0}
    allowed_delta = max(delta, -min(originals))
    for piece, original_start in moved_audio + moved_midi:
        piece.start_ticks = max(0, original_start + allowed_delta)
    for track in project.tracks:
        track.clips = sorted(track.clips, key=lambda item: (item.start_ticks, item.id))
        track.midi_clips = sorted(track.midi_clips or [], key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return {"audio_clips_moved": len(moved_audio), "midi_clips_moved": len(moved_midi), "delta_ticks": allowed_delta}

def set_clip_time_range_disabled(project: Project, start_ticks: int, end_ticks: int, disabled: bool = True) -> dict[str, int]:
    """Split out intersecting clip portions and activate/deactivate only those pieces."""
    start, end = _validate_range(start_ticks, end_ticks)
    audio_changed = 0
    midi_changed = 0
    target_disabled = bool(disabled)
    for track in project.tracks:
        next_audio = []
        for clip in track.clips:
            pieces = split_audio_clip_range(project, clip, start, end)
            overlap_start = max(int(clip.start_ticks), start)
            overlap_end = min(int(clip.start_ticks) + audio_clip_duration(project, clip), end)
            if overlap_end > overlap_start:
                selected = next((piece for piece in pieces if int(piece.start_ticks) == overlap_start and audio_clip_duration(project, piece) == overlap_end - overlap_start), None)
                if selected is not None:
                    selected.disabled = target_disabled
                    audio_changed += 1
            next_audio.extend(pieces)
        track.clips = sorted(next_audio, key=lambda item: (item.start_ticks, item.id))

        next_midi = []
        for clip in track.midi_clips or []:
            pieces = split_midi_clip_range(clip, start, end)
            overlap_start = max(int(clip.start_ticks), start)
            overlap_end = min(int(clip.start_ticks) + int(clip.duration_ticks), end)
            if overlap_end > overlap_start:
                selected = next((piece for piece in pieces if int(piece.start_ticks) == overlap_start and int(piece.duration_ticks) == overlap_end - overlap_start), None)
                if selected is not None:
                    selected.disabled = target_disabled
                    midi_changed += 1
            next_midi.extend(pieces)
        track.midi_clips = sorted(next_midi, key=lambda item: (item.start_ticks, item.id))
    project.touch()
    return {"audio_clips_changed": audio_changed, "midi_clips_changed": midi_changed, "disabled": target_disabled}
