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
    monophonic: it consumes one flattened note sequence per instrument. OpenACE
    therefore rejects overlaps explicitly instead of silently reordering or dropping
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


def validate_ai_instrument_monophonic(project: Project, track: Track) -> None:
    if has_overlapping_ai_instrument_notes(project, track):
        raise ValueError("MIDI-DDSP URMP rendering is monophonic; overlapping notes are not supported and will not be silently merged")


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
