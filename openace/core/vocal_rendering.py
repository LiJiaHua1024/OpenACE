"""Clip-local vocal render input construction.

The clip-local renderer intentionally supports a bounded exact subset: step and
unshaped linear tempo maps, self-contained clip automation, and no cross-clip
melisma dependency. Unsupported inputs fall back to the legacy whole-track render
rather than silently changing acoustic meaning.
"""
from __future__ import annotations

from dataclasses import dataclass

from openace.core.models import (
    CLIP_VOCAL_CONTROL_LANES,
    Project,
    TempoPoint,
    Track,
    VocalAutomation,
    VocalClip,
)
from openace.core.render_fingerprint import vocal_render_input_hash


class ClipLocalRenderUnsupported(ValueError):
    """Raised when a vocal clip cannot be rendered independently without changing meaning."""


@dataclass
class VocalClipRenderSpec:
    """Self-contained local render input for one durable vocal clip."""

    clip: VocalClip
    project: Project
    track: Track
    fingerprint: str


def _clip_members(track: Track, clip: VocalClip):
    return sorted(
        (note for note in track.notes if note.clip_id == clip.id),
        key=lambda note: (note.start_ticks, note.pitch, note.id),
    )


def _translated_tempo_map(project: Project, offset_ticks: int) -> tuple[float, list[TempoPoint]]:
    """Translate global tempo automation so a clip start becomes local tick zero.

    This is exact for step points and plain linear ramps: the inserted local anchor
    lies on the same ramp, and later endpoints keep their original slope in tick
    space. Shaped quadratic-midpoint ramps are excluded because truncating their
    public 64-piece approximation requires a distinct exact curve representation.
    """
    points = project.normalized_tempo_map()
    if any(point.curve_mid_bpm is not None for point in points):
        raise ClipLocalRenderUnsupported(
            "clip-local vocal rendering does not yet support shaped curved tempo transitions; use step/plain linear tempo or whole-track rendering"
        )
    translated: list[TempoPoint] = []
    for point in points[1:]:
        local_tick = int(point.ticks) - int(offset_ticks)
        if local_tick <= 0:
            continue
        translated.append(
            TempoPoint(
                ticks=local_tick,
                bpm=point.bpm,
                curve=point.curve,
                curve_mid_bpm=point.curve_mid_bpm,
            )
        )
    return project.bpm_at(offset_ticks), translated


def build_vocal_clip_render_input(project: Project, track: Track, clip: VocalClip) -> VocalClipRenderSpec:
    """Build an exact clip-local project/track render input or fail loudly.

    Notes, breaths, and Vocal Control points remain absolute in project storage;
    this helper shifts only the deep-copied render input. Track-level legacy
    automation outside the clip is conservatively unsupported because its carried
    interpolated value could cross the clip boundary. Clip-owned automation from
    other clips is deliberately not part of this clip's input.
    """
    if clip.disabled:
        raise ClipLocalRenderUnsupported("disabled vocal clips have no sounding render input")
    members = _clip_members(track, clip)
    if not members:
        raise ClipLocalRenderUnsupported("active vocal clip has no member notes")
    if members[0].lyric.strip() == "-":
        raise ClipLocalRenderUnsupported(
            "vocal clip starts with a melisma continuation that depends on a previous clip; whole-track rendering is required"
        )
    start = int(clip.start_ticks)
    end = int(clip.end_ticks)
    if any(note.start_ticks < start or note.end_ticks > end for note in members):
        raise ClipLocalRenderUnsupported("vocal clip member notes escape the clip shell")

    bpm, tempo_points = _translated_tempo_map(project, start)

    automation = VocalAutomation()
    for lane in CLIP_VOCAL_CONTROL_LANES:
        legacy_points = list(getattr(track.automation, lane))
        if any(not start <= int(point.ticks) < end for point in legacy_points):
            raise ClipLocalRenderUnsupported(
                "legacy track-level Vocal Control points cross clip boundaries; whole-track rendering is required"
            )
        clip_points = [
            point
            for point in getattr(clip.automation, lane)
            if start <= int(point.ticks) < end
        ]
        localized = []
        for point in sorted([*legacy_points, *clip_points], key=lambda item: item.ticks):
            copy = point.model_copy(deep=True)
            copy.ticks = int(copy.ticks) - start
            localized.append(copy)
        setattr(automation, lane, localized)

    local_track = track.model_copy(deep=True)
    local_track.notes = []
    for note in members:
        copy = note.model_copy(deep=True)
        copy.start_ticks = int(copy.start_ticks) - start
        local_track.notes.append(copy)
    local_track.breaths = []
    for breath in track.breaths:
        if start <= int(breath.start_ticks) < end:
            copy = breath.model_copy(deep=True)
            copy.start_ticks = int(copy.start_ticks) - start
            local_track.breaths.append(copy)
    local_track.automation = automation
    local_track.vocal_clips = []
    local_track.clips = []
    local_track.midi_clips = []

    local_project = project.model_copy(deep=True)
    local_project.tracks = [local_track]
    local_project.chord_track.clips = []
    local_project.video_track.clip = None
    local_project.bpm = bpm
    local_project.tempo_map = tempo_points

    fingerprint = vocal_render_input_hash(local_project, local_track)
    return VocalClipRenderSpec(clip=clip, project=local_project, track=local_track, fingerprint=fingerprint)


def build_vocal_clip_render_plan(project: Project, track: Track) -> list[VocalClipRenderSpec]:
    """Build specs for every sounding clip, or raise one truthful unsupported reason."""
    active_notes = track.active_vocal_notes()
    if not active_notes:
        raise ClipLocalRenderUnsupported("vocal render requires at least one note in an active vocal clip")
    clips = {clip.id: clip for clip in track.vocal_clips or []}
    orphans = [note for note in active_notes if not note.clip_id or note.clip_id not in clips]
    if orphans:
        raise ClipLocalRenderUnsupported("vocal track has legacy orphan notes outside durable clips; whole-track rendering is required")
    specs: list[VocalClipRenderSpec] = []
    for clip in sorted(track.vocal_clips or [], key=lambda item: (item.start_ticks, item.id)):
        if clip.disabled or not _clip_members(track, clip):
            continue
        specs.append(build_vocal_clip_render_input(project, track, clip))
    covered_spans = [(int(spec.clip.start_ticks), int(spec.clip.end_ticks)) for spec in specs]
    if any(
        not any(start <= int(breath.start_ticks) < end for start, end in covered_spans)
        for breath in track.active_breaths()
    ):
        raise ClipLocalRenderUnsupported(
            "breath events outside active clip shells have no exact clip-local owner; whole-track rendering is required"
        )
    covered = {note.id for spec in specs for note in spec.track.notes}
    if covered != {note.id for note in active_notes}:
        raise ClipLocalRenderUnsupported("active vocal notes are not fully covered by active durable clips")
    if not specs:
        raise ClipLocalRenderUnsupported("no active vocal clips contain notes")
    return specs
