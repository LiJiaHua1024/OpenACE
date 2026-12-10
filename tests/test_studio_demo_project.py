import pytest
from fastapi.testclient import TestClient

import openace.server.app as app_module
from openace.core import editing
from openace.core.demo_projects import (
    BAR,
    CLIP_TICKS,
    DEMO_LYRICS,
    NUM_CLIPS,
    STUDIO_DEMO_BGM_CAPTION,
    build_studio_demo_project,
)
from openace.core.models import Project
from openace.core.phonemes import phonemes_for_text
from openace.core.project_store import ProjectStore
from openace.core.timing import validate_absolute_beat_anchor
from openace.core.vocal_rendering import build_vocal_clip_render_plan
from openace.core.voice_library import VoiceLibrary
from openace.engines.soulx import resolve_soulx_control_mode


def test_studio_demo_project_is_valid_f_major_score_controlled_ballad():
    project = build_studio_demo_project("demo-check", reference_voice_path="/tmp/zh_prompt.mp3")
    editing.validate_project(project)
    app_module.validate_project_editing_invariants(project)

    vocal = project.tracks[0]
    assert len(vocal.vocal_clips) == NUM_CLIPS
    assert [clip.start_ticks for clip in vocal.vocal_clips] == [
        BAR + CLIP_TICKS * index for index in range(NUM_CLIPS)
    ]
    assert all(clip.duration_ticks == CLIP_TICKS for clip in vocal.vocal_clips)
    assert vocal.unison_enabled is False
    assert vocal.room_distance == 0.0
    assert vocal.vocal_control_mode == "auto"

    specs = build_vocal_clip_render_plan(project, vocal)
    assert len(specs) == NUM_CLIPS
    assert all(resolve_soulx_control_mode(spec.track) == "score" for spec in specs)

    anchors = validate_absolute_beat_anchor(vocal.notes, project.ppq, project.bpm, project=project)
    assert len(anchors) == len(vocal.notes) == 105
    assert all(60 <= note.pitch <= 72 for note in vocal.notes)
    assert len(DEMO_LYRICS) == 96
    assert "-" not in DEMO_LYRICS
    for ch in DEMO_LYRICS:
        assert phonemes_for_text(ch, "zh")


def test_studio_demo_bgm_prompt_constrains_boundary_percussion():
    assert "soft rounded attacks" in STUDIO_DEMO_BGM_CAPTION
    assert "no hard downbeat" in STUDIO_DEMO_BGM_CAPTION
    assert "four-bar section boundaries" in STUDIO_DEMO_BGM_CAPTION


def test_update_track_validates_vocal_control_mode():
    project = Project(bpm=120)
    track = build_studio_demo_project().tracks[0]
    project.add_track(track)

    updated = editing.update_track(project, track.id, {"vocal_control_mode": "SCORE"})
    assert updated.vocal_control_mode == "score"
    updated = editing.update_track(project, track.id, {"vocal_control_mode": "melody"})
    assert updated.vocal_control_mode == "melody"
    with pytest.raises(ValueError, match="vocal_control_mode"):
        editing.update_track(project, track.id, {"vocal_control_mode": "robot"})


def test_studio_demo_endpoint_persists_project_and_assigns_mandarin_voice(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "store", ProjectStore(tmp_path / "projects"))
    monkeypatch.setattr(app_module, "voice_library", VoiceLibrary(tmp_path / "voices"))
    client = TestClient(app_module.app)

    response = client.post("/api/projects/studio-demo")
    assert response.status_code == 200, response.text
    payload = response.json()
    saved = Project.model_validate(payload)
    assert len(saved.tracks) == 1
    vocal = saved.tracks[0]
    assert len(vocal.vocal_clips) == NUM_CLIPS
    assert len(vocal.notes) == 105
    if app_module.voice_library.list():
        assert vocal.voice_id == "premade-soulx-demo-zh"
        assert vocal.reference_voice_path
