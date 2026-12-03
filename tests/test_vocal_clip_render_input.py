import pytest

from openace.core.models import Breath, EnvelopePoint, Note, Project, TempoPoint, Track, VocalClip
from openace.core.vocal_rendering import (
    ClipLocalRenderUnsupported,
    build_vocal_clip_render_input,
    build_vocal_clip_render_plan,
)


def make_clip_track(start=480):
    project = Project(title="clip input", ppq=480, bpm=120)
    track = project.add_track(Track(name="Lead"))
    clip = VocalClip(start_ticks=start, duration_ticks=960)
    track.vocal_clips = [clip]
    first = Note(start_ticks=start, duration_ticks=480, pitch=60, lyric="你", clip_id=clip.id)
    second = Note(start_ticks=start + 480, duration_ticks=480, pitch=64, lyric="好", clip_id=clip.id)
    track.notes = [first, second]
    return project, track, clip


def test_clip_local_input_translates_plain_linear_tempo_exactly():
    project, track, clip = make_clip_track(480)
    project.tempo_map = [TempoPoint(ticks=960, bpm=60, curve="linear")]
    spec = build_vocal_clip_render_input(project, track, clip)
    assert spec.project.bpm == pytest.approx(project.bpm_at(480))
    assert spec.project.normalized_tempo_map()[1].ticks == 480
    for local_tick in (0, 120, 240, 480, 960):
        expected = project.seconds_between_ticks(480, 480 + local_tick)
        assert spec.project.ticks_to_seconds(local_tick) == pytest.approx(expected, abs=1e-9)
    assert [note.start_ticks for note in spec.track.notes] == [0, 480]
    assert spec.track.notes[0].clip_id == clip.id
    assert spec.fingerprint


def test_clip_local_input_translates_step_tempo_exactly():
    project, track, clip = make_clip_track(960)
    project.tempo_map = [TempoPoint(ticks=960, bpm=60, curve="step")]
    spec = build_vocal_clip_render_input(project, track, clip)
    assert spec.project.bpm == 60
    assert spec.project.tempo_map == []
    assert spec.project.ticks_to_seconds(480) == pytest.approx(project.seconds_between_ticks(960, 1440))


def test_clip_local_input_localizes_only_owned_and_in_span_automation_and_breaths():
    project, track, clip = make_clip_track(480)
    clip.automation.dynamic = [
        EnvelopePoint(ticks=480, value=0.2),
        EnvelopePoint(ticks=960, value=0.8),
        EnvelopePoint(ticks=1440, value=1.0),
    ]
    track.automation.air = [EnvelopePoint(ticks=720, value=0.7)]
    track.breaths = [Breath(start_ticks=480, duration_ticks=120), Breath(start_ticks=1440, duration_ticks=120)]
    spec = build_vocal_clip_render_input(project, track, clip)
    assert [point.ticks for point in spec.track.automation.dynamic] == [0, 480]
    assert [point.value for point in spec.track.automation.dynamic] == [0.2, 0.8]
    assert [point.ticks for point in spec.track.automation.air] == [240]
    assert [breath.start_ticks for breath in spec.track.breaths] == [0]


def test_clip_local_input_rejects_curved_tempo_cross_boundary_legacy_automation_and_initial_melisma():
    project, track, clip = make_clip_track(480)
    project.tempo_map = [TempoPoint(ticks=960, bpm=60, curve="linear", curve_mid_bpm=90)]
    spec = build_vocal_clip_render_input(project, track, clip)
    assert spec.project.tempo_map
    assert all(point.curve_mid_bpm is None for point in spec.project.tempo_map)

    project, track, clip = make_clip_track(480)
    project.tempo_map = [TempoPoint(ticks=480, bpm=60, curve="linear", curve_mid_bpm=90)]
    with pytest.raises(ClipLocalRenderUnsupported, match="curved tempo"):
        build_vocal_clip_render_input(project, track, clip)

    project, track, clip = make_clip_track(480)
    track.automation.dynamic = [EnvelopePoint(ticks=0, value=0.3)]
    with pytest.raises(ClipLocalRenderUnsupported, match="legacy track-level"):
        build_vocal_clip_render_input(project, track, clip)

    project, track, clip = make_clip_track(480)
    track.notes[0].lyric = "-"
    with pytest.raises(ClipLocalRenderUnsupported, match="melisma continuation"):
        build_vocal_clip_render_input(project, track, clip)


def test_clip_render_plan_covers_active_clips_and_rejects_orphans():
    project, track, first = make_clip_track(0)
    second = VocalClip(start_ticks=1920, duration_ticks=480)
    track.vocal_clips.append(second)
    note = Note(start_ticks=1920, duration_ticks=480, pitch=67, lyric="呀", clip_id=second.id)
    track.notes.append(note)
    specs = build_vocal_clip_render_plan(project, track)
    assert [spec.clip.id for spec in specs] == [first.id, second.id]
    assert {spec.clip.id for spec in specs} == {first.id, second.id}

    orphan = Note(start_ticks=2880, duration_ticks=480, pitch=69, lyric="啦", clip_id=None)
    track.notes.append(orphan)
    with pytest.raises(ClipLocalRenderUnsupported, match="orphan"):
        build_vocal_clip_render_plan(project, track)


def test_breath_outside_active_clip_shell_forces_whole_track_fallback():
    project, track, clip = make_clip_track(0)
    track.breaths = [Breath(start_ticks=clip.end_ticks, duration_ticks=120)]
    with pytest.raises(ClipLocalRenderUnsupported, match="breath events outside"):
        build_vocal_clip_render_plan(project, track)
