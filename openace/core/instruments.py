"""Open neural-instrument catalog and validation.

These instruments are the Apache-2.0 MIDI-DDSP/URMP capability set. They are not
ACE Studio's proprietary AI instruments and must not be presented as such.
"""
from __future__ import annotations

from openace.core.midi_clips import visible_midi_notes
from openace.core.models import Project, Track, TrackType

AI_INSTRUMENTS = {
    "violin": {"program": 40, "category": "Strings"},
    "viola": {"program": 41, "category": "Strings"},
    "cello": {"program": 42, "category": "Strings"},
    "double bass": {"program": 43, "category": "Strings"},
    "flute": {"program": 73, "category": "Woodwinds"},
    "oboe": {"program": 68, "category": "Woodwinds"},
    "clarinet": {"program": 71, "category": "Woodwinds"},
    "saxophone": {"program": 66, "category": "Woodwinds"},
    "bassoon": {"program": 70, "category": "Woodwinds"},
    "trumpet": {"program": 56, "category": "Brass"},
    "horn": {"program": 60, "category": "Brass"},
    "trombone": {"program": 57, "category": "Brass"},
    "tuba": {"program": 58, "category": "Brass"},
}


def validate_instrument_name(name: str) -> str:
    normalized = str(name or "").strip().lower().replace("_", " ").replace("-", " ")
    if normalized not in AI_INSTRUMENTS:
        choices = ", ".join(sorted(AI_INSTRUMENTS))
        raise ValueError(f"unsupported open neural instrument {name!r}; choose one of: {choices}")
    return normalized


def has_overlapping_ai_instrument_notes(project: Project, track: Track) -> bool:
    """Whether visible AI-instrument MIDI events overlap in project time.

    The MIDI-DDSP URMP checkpoint exposed by upstream ``midi_ddsp_synthesize`` is
    monophonic within one instrument part. OpenACE uses this detection to partition
    overlaps into independent voice lanes instead of silently reordering or dropping
    notes. General MIDI tracks remain clip-local and polyphonic.
    """
    events = []
    for clip in sorted(track.midi_clips, key=lambda item: (item.start_ticks, item.id)):
        if clip.disabled:
            continue
        for note in visible_midi_notes(clip):
            start = clip.start_ticks + note.start_ticks
            events.append((start, start + note.duration_ticks))
    events.sort(key=lambda item: (item[0], item[1]))
    active_end = -1
    for start, end in events:
        if start < active_end:
            return True
        active_end = max(active_end, end)
    return False


def ai_instrument_note_lanes(project: Project, track: Track) -> list[list[dict]]:
    """Partition visible note events into deterministic monophonic voice lanes.

    MIDI-DDSP/URMP synthesis is monophonic within one instrument part. OpenACE
    preserves user polyphony honestly by assigning overlapping events to separate
    lanes that can be rendered as independent parts and mixed. Events touching at
    an exact end/start boundary may share a lane; any positive-time overlap cannot.
    """
    events: list[dict] = []
    for clip in sorted(track.midi_clips, key=lambda item: (item.start_ticks, item.id)):
        if clip.disabled:
            continue
        for note_index, note in enumerate(clip.notes):
            local_start = max(0, note.start_ticks)
            local_end = min(int(clip.duration_ticks), note.end_ticks)
            if local_end <= local_start:
                continue
            start = clip.start_ticks + local_start
            end = clip.start_ticks + local_end
            events.append({
                "clip_id": clip.id,
                "note_index": note_index,
                "note_id": note.id,
                "start": start,
                "end": end,
                "pitch": note.pitch,
            })
    events.sort(key=lambda item: (item["start"], item["end"], item["pitch"], item["clip_id"], item["note_index"]))
    lanes: list[list[dict]] = []
    lane_ends: list[int] = []
    for event in events:
        available = [index for index, end in enumerate(lane_ends) if end <= event["start"]]
        if available:
            lane_index = min(available, key=lambda index: (lane_ends[index], index))
            lanes[lane_index].append(event)
            lane_ends[lane_index] = event["end"]
        else:
            lanes.append([event])
            lane_ends.append(event["end"])
    return lanes


def create_ai_instrument_track(project: Project, instrument_name: str, name: str | None = None) -> Track:
    instrument = validate_instrument_name(instrument_name)
    title = str(name or "").strip() or instrument.title()
    track = project.add_track(Track(
        name=title,
        type=TrackType.AI_INSTRUMENT,
        color="#d8a24a",
        voice_id="",
        language="",
        instrument_name=instrument,
        instrument_backend="midi-ddsp",
        midi_program=int(AI_INSTRUMENTS[instrument]["program"]),
    ))
    return track
