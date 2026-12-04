import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

import openace.mcp_server as mcp_module
import openace.server.app as app_module
from openace.core.audio_file_imports import place_imported_audio_file_batch, probe_audio_file
from openace.core.models import Project, TempoPoint, Track, TrackType
from openace.core.project_store import ProjectStore


def write_wav(path: Path, seconds: float = 1.0, frequency: float = 220.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 24000
    t = np.arange(int(sample_rate * seconds), dtype=np.float32) / sample_rate
    sf.write(path, 0.1 * np.sin(2 * np.pi * frequency * t), sample_rate)
    return path


def test_audio_batch_preserves_drop_order_file_zero_and_tempo_mapped_duration(tmp_path):
    first = write_wav(tmp_path / "lead.wav", 1.0)
    second = write_wav(tmp_path / "pad.wav", 0.5)
    project = Project(title="Audio batch", ppq=480)
    project.tempo_map = [TempoPoint(ticks=960, bpm=60.0)]

    result = place_imported_audio_file_batch(project, [(first, first.name), (second, second.name)], start_ticks=960)

    assert result["files_imported"] == 2
    assert [track.name for track in project.tracks] == ["Audio — lead", "Audio — pad"]
    assert [track.type for track in project.tracks] == [TrackType.AUDIO, TrackType.AUDIO]
    assert [track.clips[0].start_ticks for track in project.tracks] == [960, 960]
    # At the 60 BPM position, one real second is 480 ticks rather than the
    # position-independent 960 ticks produced by the older import path.
    assert [track.clips[0].duration_ticks for track in project.tracks] == [480, 240]
    assert [file["name"] for file in result["file_results"]] == ["lead.wav", "pad.wav"]
    assert all(Path(track.clips[0].path).exists() for track in project.tracks)

    targeted = Project(title="Occupied", ppq=480)
    target = targeted.add_track(Track(name="Existing audio", type=TrackType.AUDIO))
    before = targeted.model_dump(mode="json")
    with pytest.raises(ValueError, match="empty arrangement canvas"):
        place_imported_audio_file_batch(targeted, [(first, first.name), (second, second.name)], target_track_id=target.id, start_ticks=960)
    assert targeted.model_dump(mode="json") == before


def test_audio_single_file_merges_only_audio_family_target(tmp_path):
    source = write_wav(tmp_path / "take.wav", 0.25)
    project = Project(title="Single audio", ppq=480)
    audio = project.add_track(Track(name="Audio lane", type=TrackType.AUDIO))
    midi = project.add_track(Track(name="Keys", type=TrackType.MIDI))

    result = place_imported_audio_file_batch(project, [(source, source.name)], target_track_id=audio.id, start_ticks=480)

    assert len(project.tracks) == 2
    assert result["tracks"][0].id == audio.id
    assert project.track(audio.id).clips[0].start_ticks == 480
    before = project.model_dump(mode="json")
    with pytest.raises(ValueError, match="audio/accompaniment"):
        place_imported_audio_file_batch(project, [(source, source.name)], target_track_id=midi.id, start_ticks=480)
    assert project.model_dump(mode="json") == before


def test_import_audio_files_endpoint_success_and_atomic_rejections(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "UPLOADS", tmp_path / "uploads")
    (tmp_path / "uploads").mkdir()
    store = ProjectStore(tmp_path / "api-projects")
    monkeypatch.setattr(app_module, "store", store)
    project = Project(title="Audio API", ppq=480)
    store.save(project)
    first = write_wav(tmp_path / "first.wav", 0.5)
    second = write_wav(tmp_path / "second.wav", 0.25)
    client = TestClient(app_module.app)

    with first.open("rb") as first_handle, second.open("rb") as second_handle:
        response = client.post(
            f"/api/projects/{project.id}/import-audio-files",
            files=[("files", ("first.wav", first_handle, "audio/wav")), ("files", ("second.wav", second_handle, "audio/wav"))],
            data={"start_ticks": "480"},
        )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["files_imported"] == 2
    assert [track["name"] for track in payload["tracks"]] == ["Audio — first", "Audio — second"]
    assert [clip["start_ticks"] for clip in payload["clips"]] == [480, 480]
    assert len(list((tmp_path / "uploads").iterdir())) == 2

    before_project = store.get(project.id).model_dump(mode="json")
    before_uploads = sorted(path.name for path in (tmp_path / "uploads").iterdir())
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"not audio")
    with first.open("rb") as first_handle, bad.open("rb") as bad_handle:
        malformed = client.post(
            f"/api/projects/{project.id}/import-audio-files",
            files=[("files", ("first.wav", first_handle, "audio/wav")), ("files", ("bad.wav", bad_handle, "audio/wav"))],
            data={"start_ticks": "480"},
        )
    assert malformed.status_code == 422
    assert store.get(project.id).model_dump(mode="json") == before_project
    assert sorted(path.name for path in (tmp_path / "uploads").iterdir()) == before_uploads

    audio_target = store.get(project.id).tracks[0]
    with first.open("rb") as first_handle, second.open("rb") as second_handle:
        occupied = client.post(
            f"/api/projects/{project.id}/import-audio-files",
            files=[("files", ("first.wav", first_handle, "audio/wav")), ("files", ("second.wav", second_handle, "audio/wav"))],
            data={"start_ticks": "480", "track_id": audio_target.id},
        )
    assert occupied.status_code == 422
    assert "empty arrangement canvas" in occupied.text

    with first.open("rb") as first_handle:
        single = client.post(
            f"/api/projects/{project.id}/import-audio-files",
            files=[("files", ("first.wav", first_handle, "audio/wav"))],
            data={"start_ticks": "960", "track_id": audio_target.id},
        )
    assert single.status_code == 200, single.text
    assert single.json()["tracks"][0]["id"] == audio_target.id
    assert len(store.get(project.id).track(audio_target.id).clips) == 2


def test_ffprobe_fallback_imports_valid_m4a(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg unavailable")
    source = tmp_path / "compressed.m4a"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100", "-t", "0.5", "-c:a", "aac", str(source)],
        check=True,
    )
    info = probe_audio_file(source)
    assert info["probe"] == "ffmpeg-decode"
    assert 0.45 <= info["duration_seconds"] <= 0.56

    project = Project(title="Compressed", ppq=480)
    result = place_imported_audio_file_batch(project, [(source, source.name)], start_ticks=0)
    assert result["file_results"][0]["probe"] == "ffmpeg-decode"
    assert project.tracks[0].clips[0].duration_ticks > 0


def test_import_audio_files_cli_and_mcp(tmp_path, monkeypatch):
    first = write_wav(tmp_path / "cli-first.wav", 0.25)
    second = write_wav(tmp_path / "cli-second.wav", 0.25)

    mcp_data = tmp_path / "mcp-data"
    (mcp_data / "uploads").mkdir(parents=True)
    monkeypatch.setattr(mcp_module, "DATA", mcp_data)
    mcp_store = ProjectStore(mcp_data / "projects")
    monkeypatch.setattr(mcp_module, "store", mcp_store)
    mcp_project = mcp_store.create("MCP audio batch")
    mcp_result = json.loads(mcp_module.import_audio_files_into_project(mcp_project.id, [str(first), str(second)], start_ticks=240))
    assert mcp_result["files_imported"] == 2
    assert [track["name"] for track in mcp_result["tracks"]] == ["Audio — cli-first", "Audio — cli-second"]
    assert [clip["start_ticks"] for clip in mcp_result["clips"]] == [240, 240]

    cli_data = tmp_path / "cli-data"
    env = dict(os.environ, OPENACE_DATA_DIR=str(cli_data), OPENACE_CI_SYNTH_FIXTURE="1")
    cmd = [sys.executable, "-m", "openace.cli"]
    created = subprocess.run(cmd + ["create-project", "--title", "CLI audio batch"], cwd="/home/ubuntu/repos/OpenACE", env=env, text=True, capture_output=True)
    assert created.returncode == 0, created.stderr
    project_id = json.loads(created.stdout)["id"]
    imported = subprocess.run(
        cmd + ["import-audio-files", project_id, str(second), str(first), "--start-ticks", "240"],
        cwd="/home/ubuntu/repos/OpenACE",
        env=env,
        text=True,
        capture_output=True,
    )
    assert imported.returncode == 0, imported.stderr
    payload = json.loads(imported.stdout)
    assert payload["files_imported"] == 2
    assert [track["name"] for track in payload["tracks"]] == ["Audio — cli-second", "Audio — cli-first"]
    assert [clip["start_ticks"] for clip in payload["clips"]] == [240, 240]
