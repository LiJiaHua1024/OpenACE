from pathlib import Path

import numpy as np
import pytest

from openace.core.audio import read_audio, write_wav
from openace.core.consolidation import consolidate_track_clips
from openace.core.models import AudioClip, Project, TimedLyric, Track, TrackType


def tone(path, frequency=440.0, seconds=1.0, sample_rate=48000, amplitude=0.2):
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    data = (amplitude * np.sin(2 * np.pi * frequency * t)).astype(np.float32)
    write_wav(path, np.stack([data, data], axis=1), sample_rate, normalize=False)
    return path


def rms(data):
    return float(np.sqrt(np.mean(np.square(data)))) if data.size else 0.0


def test_consolidate_preserves_gap_and_replaces_sources(tmp_path):
    project = Project(title="Consolidate", bpm=120)
    track = Track(name="Audio", type=TrackType.AUDIO)
    project.add_track(track)
    first = tone(tmp_path / "first.wav", 440)
    second = tone(tmp_path / "second.wav", 880)
    # At 120 BPM with 480ppq, 960 ticks are one second.
    clip1 = AudioClip(path=str(first), start_ticks=0, duration_ticks=960, label="first")
    clip2 = AudioClip(path=str(second), start_ticks=1440, duration_ticks=960, label="second")
    track.clips = [clip1, clip2]

    consolidated, output = consolidate_track_clips(project, track, [clip1.id, clip2.id], tmp_path / "out")

    assert output.exists()
    assert len(track.clips) == 1
    assert track.clips[0].id == consolidated.id
    assert consolidated.start_ticks == 0
    assert consolidated.duration_ticks == 2400
    assert consolidated.offset_ticks == 0
    assert consolidated.fade_in_ticks == 0
    assert consolidated.gain_db == 0
    data, sr = read_audio(output)
    assert sr == 48000
    assert len(data) == 120000
    assert rms(data[10000:40000]) > 0.05
    assert rms(data[54000:66000]) < 0.0002
    assert rms(data[74000:110000]) > 0.05
    assert consolidated.processing_history[0]["operation"] == "consolidate"
    assert consolidated.processing_history[0]["source_clip_ids"] == [clip1.id, clip2.id]


def test_consolidate_bakes_gain_and_fade_without_track_volume(tmp_path):
    project = Project(title="Consolidate gain", bpm=120)
    track = Track(name="Audio", type=TrackType.AUDIO, volume=0.25, pan=-1.0)
    project.add_track(track)
    source = tone(tmp_path / "source.wav", 440, amplitude=0.2)
    clip = AudioClip(path=str(source), start_ticks=0, duration_ticks=960, gain_db=6.0, fade_in_ticks=480)
    track.clips = [clip]

    consolidated, output = consolidate_track_clips(project, track, [clip.id], tmp_path / "out")
    data, _ = read_audio(output)
    # Gain is baked (+6dB ≈ 2x), while low track volume/pan are not baked.
    assert float(np.max(np.abs(data[-48000:]))) > 0.35
    assert float(np.max(np.abs(data[-48000:, 0]))) == pytest.approx(float(np.max(np.abs(data[-48000:, 1]))), rel=1e-4)
    assert rms(data[1000:12000]) < rms(data[36000:47000]) * 0.45
    assert consolidated.processing_history[0]["not_baked"] == ["track_volume", "track_pan", "track_mix_automation"]


def test_consolidate_rejects_disabled_lyric_and_unselected_overlap(tmp_path):
    project = Project(title="Consolidate validation", bpm=120)
    track = Track(name="Audio", type=TrackType.AUDIO)
    project.add_track(track)
    source = tone(tmp_path / "source.wav")
    selected = AudioClip(path=str(source), start_ticks=0, duration_ticks=960)
    track.clips = [selected]

    selected.disabled = True
    with pytest.raises(ValueError, match="disabled"):
        consolidate_track_clips(project, track, [selected.id], tmp_path / "out")
    selected.disabled = False

    selected.transcribed_lyrics = [TimedLyric(text="word", start=0.1, end=0.2)]
    with pytest.raises(ValueError, match="lyric"):
        consolidate_track_clips(project, track, [selected.id], tmp_path / "out")
    selected.transcribed_lyrics = []

    other = AudioClip(path=str(source), start_ticks=480, duration_ticks=960)
    track.clips.append(other)
    with pytest.raises(ValueError, match="unselected"):
        consolidate_track_clips(project, track, [selected.id], tmp_path / "out")

    other.duration_ticks = None
    with pytest.raises(ValueError, match="unselected"):
        consolidate_track_clips(project, track, [selected.id], tmp_path / "out")


def test_consolidate_cli_and_http_endpoints(tmp_path, monkeypatch):
    import json
    import os
    import subprocess
    import sys

    media = tmp_path / "cli-src.wav"
    tone(media, 330)
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_CI_SYNTH_FIXTURE"] = "1"

    def cli(*args):
        result = subprocess.run([sys.executable, "-m", "openace.cli", *args], cwd=os.getcwd(), env=env, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert result.returncode == 0, result.stderr + result.stdout
        return json.loads(result.stdout)

    project = cli("create-project", "--title", "CLI consolidate")
    audio_track = cli("add-track", project["id"], "--name", "Audio", "--type", "audio")
    first = cli("upsert-clip", project["id"], audio_track["id"], json.dumps({"path": str(media), "start_ticks": 0, "duration_ticks": 960}))
    second = cli("upsert-clip", project["id"], audio_track["id"], json.dumps({"path": str(media), "start_ticks": 1440, "duration_ticks": 960}))
    consolidated = cli("consolidate-clips", project["id"], audio_track["id"], f"{first['id']},{second['id']}")
    assert consolidated["clip"]["duration_ticks"] == 2400
    assert consolidated["media"]["valid"] is True

    from fastapi.testclient import TestClient
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    uploads = tmp_path / "api-uploads"
    uploads.mkdir()
    monkeypatch.setattr(app_module, "UPLOADS", uploads)
    store = ProjectStore(tmp_path / "api-projects")
    monkeypatch.setattr(app_module, "store", store)
    api_project = store.create("API consolidate")
    api_project.tracks = []
    api_track = Track(name="Audio", type=TrackType.AUDIO)
    api_project.add_track(api_track)
    api_track.clips = [
        AudioClip(path=str(media), start_ticks=0, duration_ticks=960),
        AudioClip(path=str(media), start_ticks=1440, duration_ticks=960),
    ]
    store.save(api_project)
    client = TestClient(app_module.app)
    response = client.post(f"/api/projects/{api_project.id}/tracks/{api_track.id}/clips/consolidate", json={"clip_ids": [item.id for item in api_track.clips]})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["clip"]["duration_ticks"] == 2400
    assert len(payload["track"]["clips"]) == 1
    assert Path(payload["clip"]["path"]).exists()
