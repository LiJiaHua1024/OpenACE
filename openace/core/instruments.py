"""Open neural-instrument catalog and validation.

These instruments are the Apache-2.0 MIDI-DDSP/URMP capability set. They are not
ACE Studio's proprietary AI instruments and must not be presented as such.
"""
from __future__ import annotations

from openace.core.midi_clips import control_value_at, visible_midi_notes
from openace.core.models import MidiNote, Project, Track, TrackType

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


def ai_instrument_performance_segments(project: Project, track: Track) -> dict[tuple[str, int], list[MidiNote]]:
    """Return clip-local performed note segments for the bounded articulation subset.

    MIDI-DDSP accepts only a MIDI performance, not ACE-style neural articulation
    conditioning. OpenACE therefore implements a documented deterministic subset as
    performance transformations: legato connects within a clip, pizzicato shortens
    decay, tremolo re-articulates at 8Hz, and mute lowers velocity/shortens slightly.
    Smart/general remain the unchanged upstream-neutral performance rather than a
    fake intelligent articulation model.
    """
    if track.type != TrackType.AI_INSTRUMENT:
        return {}
    clips = {clip.id: clip for clip in track.midi_clips}
    output: dict[tuple[str, int], list[MidiNote]] = {}

    def local_tick_at_seconds(clip_start_ticks: int, seconds: float) -> int:
        return int(round(project.seconds_to_ticks_float(seconds) - clip_start_ticks))

    for lane in ai_instrument_note_lanes(project, track):
        for lane_index, event in enumerate(lane):
            clip = clips[event["clip_id"]]
            source = clip.notes[event["note_index"]]
            start = max(0, source.start_ticks)
            original_end = min(int(clip.duration_ticks), source.end_ticks)
            if original_end <= start:
                continue
            end = original_end
            velocity = source.velocity
            articulation = source.articulation or "smart"
            absolute_start = clip.start_ticks + start
            absolute_end = clip.start_ticks + end
            start_seconds = project.ticks_to_seconds(absolute_start)
            end_seconds = project.ticks_to_seconds(absolute_end)

            if articulation == "legato" and lane_index + 1 < len(lane):
                following = lane[lane_index + 1]
                if following["clip_id"] == clip.id:
                    following_start = max(0, clip.notes[following["note_index"]].start_ticks)
                    end = max(end, min(int(clip.duration_ticks), following_start))
                    absolute_end = clip.start_ticks + end
                    end_seconds = project.ticks_to_seconds(absolute_end)
            elif articulation == "pizzicato":
                duration_seconds = max(0.0, end_seconds - start_seconds)
                if duration_seconds > 0.04:
                    shortened = min(duration_seconds, max(0.04, min(0.22, duration_seconds * 0.38)))
                    end = max(start + 1, local_tick_at_seconds(clip.start_ticks, start_seconds + shortened))
                    absolute_end = clip.start_ticks + end
                    end_seconds = project.ticks_to_seconds(absolute_end)
            elif articulation == "mute":
                duration_seconds = max(0.0, end_seconds - start_seconds)
                if duration_seconds > 0.04:
                    end = max(start + 1, local_tick_at_seconds(clip.start_ticks, start_seconds + duration_seconds * 0.82))
                    absolute_end = clip.start_ticks + end
                    end_seconds = project.ticks_to_seconds(absolute_end)
                velocity = max(18, min(127, int(round(velocity * 0.46))))

            if articulation == "tremolo" and end_seconds - start_seconds >= 0.18:
                segments: list[MidiNote] = []
                step_seconds = 0.125
                duty = 0.68
                position = start_seconds
                while position < end_seconds - 0.025:
                    segment_end = min(end_seconds, position + step_seconds)
                    audible_end = min(segment_end, position + step_seconds * duty)
                    segment_start_ticks = max(start, local_tick_at_seconds(clip.start_ticks, position))
                    segment_end_ticks = max(segment_start_ticks + 1, local_tick_at_seconds(clip.start_ticks, audible_end))
                    segment_end_ticks = min(end, segment_end_ticks)
                    if segment_end_ticks > segment_start_ticks:
                        segments.append(source.model_copy(update={
                            "start_ticks": segment_start_ticks,
                            "duration_ticks": segment_end_ticks - segment_start_ticks,
                            "velocity": velocity,
                        }))
                    position = segment_end
                output[(clip.id, event["note_index"])] = segments or [source.model_copy(update={"start_ticks": start, "duration_ticks": end - start, "velocity": velocity})]
            else:
                output[(clip.id, event["note_index"])] = [source.model_copy(update={
                    "start_ticks": start,
                    "duration_ticks": max(1, end - start),
                    "velocity": velocity,
                })]
    return output


def ai_instrument_vibrato_override_parts(project: Project, track: Track) -> list[dict]:
    """Build lane-ordered neural vibrato overrides for the custom MIDI-DDSP driver.

    The upstream stock CLI only reads notes. OpenACE therefore passes this JSON sidecar
    to its own driver, which replaces the expression generator's per-note vibrato
    conditioning only when the clip has an explicit vibrato lane. Absent lanes preserve
    upstream-generated vibrato; explicit zero means no vibrato.
    """
    if track.type != TrackType.AI_INSTRUMENT:
        return []
    clips = {clip.id: clip for clip in track.midi_clips}
    performance = ai_instrument_performance_segments(project, track)
    parts: list[dict] = []
    for lane_index, lane in enumerate(ai_instrument_note_lanes(project, track)):
        if not lane:
            continue
        notes: list[dict] = []
        for event in lane:
            clip = clips[event["clip_id"]]
            points = (clip.controller_curves or {}).get("vibrato") or []
            source = clip.notes[event["note_index"]]
            local_onset = max(0, source.start_ticks)
            vibrato = max(0.0, min(1.0, control_value_at(points, local_onset, "vibrato") / 127.0)) if points else None
            key = (clip.id, event["note_index"])
            for segment in performance.get(key, []):
                absolute_start = clip.start_ticks + segment.start_ticks
                absolute_end = clip.start_ticks + segment.end_ticks
                spec = {
                    "pitch": segment.pitch,
                    "start_seconds": project.ticks_to_seconds(absolute_start),
                    "end_seconds": project.ticks_to_seconds(absolute_end),
                }
                if vibrato is not None:
                    spec["vibrato"] = vibrato
                notes.append(spec)
        notes.sort(key=lambda item: (item["start_seconds"], item["pitch"]))
        parts.append({"part_index": lane_index, "notes": notes})
    return parts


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
