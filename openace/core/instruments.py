"""Open neural-instrument catalog and validation.

These instruments are the Apache-2.0 MIDI-DDSP/URMP capability set. They are not
ACE Studio's proprietary AI instruments and must not be presented as such.
"""
from __future__ import annotations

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
