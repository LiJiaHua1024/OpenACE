from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

from openace.core.models import (
    PPQ,
    MidiClip,
    MidiNote,
    Note,
    Project,
    TempoPoint,
    TimeSignature,
    TimeSignaturePoint,
    Track,
    TrackType,
)

_STEP_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _children(element: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in list(element) if _local(child.tag) == name]


def _child(element: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in list(element) if _local(child.tag) == name), None)


def _text(element: ET.Element | None, name: str, default: str = "") -> str:
    if element is None:
        return default
    found = _child(element, name)
    return (found.text or "").strip() if found is not None else default


def _int_text(element: ET.Element | None, name: str, default: int = 0) -> int:
    value = _text(element, name)
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


@dataclass
class _RawMusicNote:
    start_ticks: int
    duration_ticks: int
    pitch: int
    lyric: str
    voice: str
    staff: str
    order: int
    tie_start: bool = False
    tie_stop: bool = False

    @property
    def end_ticks(self) -> int:
        return self.start_ticks + self.duration_ticks


def _root_from_musicxml(path: Path) -> ET.Element:
    suffix = path.suffix.lower()
    try:
        if suffix == ".mxl":
            with zipfile.ZipFile(path) as archive:
                rootfile = ""
                try:
                    container = ET.fromstring(archive.read("META-INF/container.xml"))
                    for element in container.iter():
                        if _local(element.tag) == "rootfile":
                            rootfile = element.attrib.get("full-path", "")
                            break
                except KeyError:
                    pass
                if not rootfile:
                    rootfile = next((name for name in archive.namelist() if name.lower().endswith((".musicxml", ".xml"))), "")
                if not rootfile:
                    raise RuntimeError("compressed MusicXML archive contains no score XML rootfile")
                return ET.fromstring(archive.read(rootfile))
        return ET.parse(path).getroot()
    except zipfile.BadZipFile as exc:
        raise RuntimeError("invalid compressed MusicXML archive") from exc
    except ET.ParseError as exc:
        raise RuntimeError(f"invalid MusicXML document: {exc}") from exc


def _pitch_value(note: ET.Element) -> int:
    pitch = _child(note, "pitch")
    if pitch is None:
        if _child(note, "unpitched") is not None:
            raise RuntimeError("MusicXML unpitched percussion notes are not supported yet")
        raise RuntimeError("MusicXML note is missing pitch/rest data")
    step = _text(pitch, "step").upper()
    if step not in _STEP_SEMITONES:
        raise RuntimeError(f"unsupported MusicXML pitch step: {step or 'missing'}")
    try:
        octave = int(_text(pitch, "octave", "4"))
    except ValueError as exc:
        raise RuntimeError("MusicXML pitch octave must be an integer") from exc
    alter_text = _text(pitch, "alter", "0") or "0"
    try:
        alter_value = float(alter_text)
    except ValueError as exc:
        raise RuntimeError(f"unsupported MusicXML pitch alter: {alter_text}") from exc
    if not alter_value.is_integer():
        raise RuntimeError("microtonal MusicXML pitch alterations are not supported yet")
    alter = int(alter_value)
    midi = (octave + 1) * 12 + _STEP_SEMITONES[step] + alter
    if not 0 <= midi <= 127:
        raise RuntimeError(f"MusicXML pitch {step}{octave} is outside MIDI range")
    return midi


def _lyric_text(note: ET.Element) -> str:
    lyric = _child(note, "lyric")
    if lyric is None:
        return ""
    # Multiple lyric lines/verses cannot be represented by one vocal note. The
    # first verse is the deterministic musical default; the limitation is documented.
    return _text(lyric, "text")


def _duration_ticks(note_or_direction: ET.Element, divisions: int) -> int:
    units = _int_text(note_or_direction, "duration", 0)
    if units <= 0:
        raise RuntimeError("MusicXML note/backup/forward is missing a positive duration")
    return max(1, int(round(units * PPQ / max(1, divisions))))


def _merge_ties(events: list[_RawMusicNote]) -> list[_RawMusicNote]:
    ordered = sorted(events, key=lambda event: (event.start_ticks, event.order))
    output: list[_RawMusicNote] = []
    active: dict[tuple[str, str, int], _RawMusicNote] = {}

    def flush_finished(before_start: int | None = None) -> None:
        for key, event in list(active.items()):
            if before_start is None or event.end_ticks <= before_start:
                output.append(event)
                active.pop(key, None)

    for event in ordered:
        key = (event.voice, event.staff, event.pitch)
        prior = active.get(key)
        if event.tie_stop and prior is not None and prior.end_ticks == event.start_ticks:
            merged = _RawMusicNote(
                start_ticks=prior.start_ticks,
                duration_ticks=event.end_ticks - prior.start_ticks,
                pitch=prior.pitch,
                lyric=prior.lyric or event.lyric,
                voice=prior.voice,
                staff=prior.staff,
                order=prior.order,
                tie_start=event.tie_start,
                tie_stop=False,
            )
            if event.tie_start:
                active[key] = merged
            else:
                output.append(merged)
                active.pop(key, None)
            continue
        flush_finished(event.start_ticks)
        if event.tie_start:
            active[key] = event
        else:
            output.append(event)
    flush_finished(None)
    return sorted(output, key=lambda event: (event.start_ticks, event.pitch, event.order))


def _infer_vocal_language(events: list[_RawMusicNote]) -> str:
    text = "".join(event.lyric for event in events)
    if any("\u3040" <= char <= "\u30ff" for char in text):
        raise RuntimeError("Japanese MusicXML lyrics are unsupported because the current SoulX phone inventory has no Japanese phones")
    has_cjk = any("\u3400" <= char <= "\u9fff" or "\uf900" <= char <= "\ufaff" for char in text)
    has_latin = any(("A" <= char <= "Z") or ("a" <= char <= "z") for char in text)
    if has_cjk and has_latin:
        return "mixed"
    if has_cjk:
        return "zh"
    if has_latin:
        return "en"
    return "zh"


def _monophonic_vocal_notes(events: list[_RawMusicNote]) -> list[Note]:
    notes = [Note(start_ticks=e.start_ticks, duration_ticks=e.duration_ticks, pitch=e.pitch, lyric=e.lyric) for e in sorted(events, key=lambda item: (item.start_ticks, item.pitch, item.order))]
    overlapped_ids: set[str] = set()
    latest_end = -1
    for note in notes:
        if note.start_ticks < latest_end:
            overlapped_ids.add(note.id)
        latest_end = max(latest_end, note.start_ticks + note.duration_ticks)
    for index in range(len(notes) - 2, -1, -1):
        note = notes[index]
        following = notes[index + 1]
        if note.start_ticks + note.duration_ticks > following.start_ticks:
            note.duration_ticks = max(0, following.start_ticks - note.start_ticks)
    notes = [note for note in notes if note.duration_ticks > 0]
    has_sung_antecedent = False
    for note in notes:
        if note.id in overlapped_ids and has_sung_antecedent:
            # Same explicit default as MIDI import: overlaps become melismatic
            # continuations rather than impossible simultaneous vocal syllables.
            note.lyric = "-"
        lyric = note.lyric.strip()
        if lyric and lyric != "-":
            has_sung_antecedent = True
    return notes


def import_musicxml(path: Path, title: str | None = None, mode: str = "auto") -> Project:
    """Import uncompressed MusicXML or compressed .mxl score-partwise files.

    This is a notation-data importer, not a full engraving renderer. Unsupported
    semantics fail loudly instead of being silently transformed.
    """
    path = Path(path)
    mode = mode.lower()
    if mode not in {"auto", "vocal", "midi"}:
        raise ValueError("MusicXML import mode must be auto, vocal, or midi")
    root = _root_from_musicxml(path)
    root_kind = _local(root.tag)
    if root_kind == "score-timewise":
        raise RuntimeError("score-timewise MusicXML is not supported; export score-partwise MusicXML instead")
    if root_kind != "score-partwise":
        raise RuntimeError(f"unsupported MusicXML root element: {root_kind or 'missing'}")

    part_names: dict[str, str] = {}
    part_programs: dict[str, int | None] = {}
    part_channels: dict[str, int | None] = {}
    part_list = _child(root, "part-list")
    for score_part in _children(part_list, "score-part") if part_list is not None else []:
        part_id = score_part.attrib.get("id", "")
        if not part_id:
            continue
        part_names[part_id] = _text(score_part, "part-name") or part_id
        program = None
        channel = None
        midi_instrument = _child(score_part, "midi-instrument")
        if midi_instrument is not None:
            raw_program = _int_text(midi_instrument, "midi-program", 0)
            raw_channel = _int_text(midi_instrument, "midi-channel", 0)
            program = raw_program - 1 if 1 <= raw_program <= 128 else None
            channel = raw_channel - 1 if 1 <= raw_channel <= 16 else None
        part_programs[part_id] = program
        part_channels[part_id] = channel

    project = Project(title=title or path.stem, ppq=PPQ)
    project.metadata["musicxml_import"] = {
        "format": "compressed-mxl" if path.suffix.lower() == ".mxl" else "musicxml",
        "lyric_verses": "first verse only",
        "overlap_policy": "vocal overlaps become sustain continuations; MIDI parts preserve polyphony",
        "language_policy": "deterministic lyric-script inference (Latin=en, CJK=zh, both=mixed); Japanese fails closed",
    }
    tempos: dict[int, float] = {}
    signatures: dict[int, tuple[int, int]] = {}
    imported_parts = 0

    for part_index, part in enumerate(_children(root, "part")):
        part_id = part.attrib.get("id", f"P{part_index + 1}")
        name = part_names.get(part_id, f"Part {part_index + 1}")
        divisions = 1
        cursor = 0
        last_note_start = 0
        order = 0
        events: list[_RawMusicNote] = []

        for measure in _children(part, "measure"):
            measure_number = measure.attrib.get("number", "")
            try:
                measure_bar = max(0, int(measure_number) - 1)
            except (TypeError, ValueError):
                measure_bar = 0
            for element in list(measure):
                kind = _local(element.tag)
                if kind == "attributes":
                    new_divisions = _int_text(element, "divisions", 0)
                    if new_divisions > 0:
                        divisions = new_divisions
                    for time_element in _children(element, "time"):
                        beats_text = _text(time_element, "beats")
                        beat_type_text = _text(time_element, "beat-type")
                        try:
                            beats = int(beats_text)
                            beat_type = int(beat_type_text)
                        except ValueError as exc:
                            raise RuntimeError("compound or mixed MusicXML time signatures are not supported yet") from exc
                        if beats > 0 and beat_type > 0:
                            signatures[measure_bar] = (beats, beat_type)
                elif kind == "direction":
                    for descendant in element.iter():
                        if _local(descendant.tag) == "sound" and descendant.attrib.get("tempo"):
                            try:
                                tempo = float(descendant.attrib["tempo"])
                            except ValueError:
                                continue
                            if 1 <= tempo <= 360:
                                tempos[cursor] = round(tempo, 6)
                elif kind == "note":
                    if _child(element, "grace") is not None:
                        raise RuntimeError("MusicXML grace notes are not supported yet")
                    duration = _duration_ticks(element, divisions)
                    chord_tone = _child(element, "chord") is not None
                    start = last_note_start if chord_tone else cursor
                    if not chord_tone:
                        last_note_start = cursor
                        cursor += duration
                    if _child(element, "rest") is not None:
                        continue
                    pitch = _pitch_value(element)
                    tie_types = {tie.attrib.get("type", "") for tie in _children(element, "tie")}
                    events.append(_RawMusicNote(
                        start_ticks=max(0, int(start)),
                        duration_ticks=duration,
                        pitch=pitch,
                        lyric=_lyric_text(element),
                        voice=_text(element, "voice") or "1",
                        staff=_text(element, "staff") or "1",
                        order=order,
                        tie_start="start" in tie_types,
                        tie_stop="stop" in tie_types,
                    ))
                    order += 1
                elif kind in {"backup", "forward"}:
                    duration = _duration_ticks(element, divisions)
                    if kind == "backup":
                        if duration > cursor:
                            raise RuntimeError("MusicXML backup moves before the start of the score")
                        cursor -= duration
                    else:
                        cursor += duration
                    last_note_start = cursor

        events = _merge_ties(events)
        if not events:
            continue
        imported_parts += 1
        has_lyrics = any(event.lyric.strip() for event in events)
        as_vocal = mode == "vocal" or (mode == "auto" and has_lyrics)
        if as_vocal:
            track = Track(name=name, type=TrackType.VOCAL, language=_infer_vocal_language(events), notes=_monophonic_vocal_notes(events))
            track.midi_program = part_programs.get(part_id)
            track.midi_channel = part_channels.get(part_id)
        else:
            clip_end = max(event.end_ticks for event in events)
            midi_notes = [
                MidiNote(start_ticks=event.start_ticks, duration_ticks=event.duration_ticks, pitch=event.pitch)
                for event in events
            ]
            track = Track(
                name=name,
                type=TrackType.MIDI,
                notes=[],
                midi_program=part_programs.get(part_id),
                midi_channel=part_channels.get(part_id),
                midi_clips=[MidiClip(name=f"{name} clip", start_ticks=0, duration_ticks=max(1, clip_end), notes=midi_notes)],
            )
        project.add_track(track)

    if tempos:
        ordered = sorted(tempos.items())
        if ordered[0][0] != 0:
            ordered.insert(0, (0, 120.0))
        project.tempo_map = [TempoPoint(ticks=ticks, bpm=bpm, curve="step") for ticks, bpm in ordered]
        project.bpm = project.tempo_map[0].bpm
    if signatures:
        first_bar = min(signatures)
        first = signatures[first_bar]
        project.time_signature = TimeSignature(numerator=first[0], denominator=first[1])
        project.signature_map = [
            TimeSignaturePoint(bar=bar, numerator=value[0], denominator=value[1])
            for bar, value in sorted(signatures.items())
            if bar > first_bar
        ]

    if not project.tracks:
        if imported_parts == 0:
            raise RuntimeError("MusicXML score contains no pitched notes")
        project.add_track(Track(name="Vocal 1"))
    return project
