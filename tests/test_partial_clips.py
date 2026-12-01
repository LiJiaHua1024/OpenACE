import json
from types import SimpleNamespace

import pytest

from openace.core.midi_clips import create_midi_track
from openace.core.models import AudioClip, MidiClip, MidiNote, Note, Project, Track, TrackType
from openace.core.partial_clips import (
    cut_audio_clip_range,
    cut_midi_clip_range,
    delete_clip_time_range,
    duplicate_arrangement_time_range,
    midi_clip_piece,
    move_arrangement_time_range,
    move_clip_time_range,
    split_audio_clip_range,
    split_clip_time_range,
    split_midi_clip_range,
)


def audio_fixture(project: Project) -> tuple[Track, AudioClip]:
    track = Track(name="Audio", type=TrackType.AUDIO)
    project.tracks.append(track)
    clip = AudioClip(path="missing.wav", start_ticks=960, duration_ticks=1920, offset_ticks=120, fade_in_ticks=120, fade_out_ticks=180, label="Take")
    track.clips.append(clip)
    return track, clip


def midi_fixture(project: Project) -> tuple[Track, MidiClip]:
    track = create_midi_track(project, "General MIDI")
    clip = MidiClip(start_ticks=0, duration_ticks=1920, name="Keys")
    clip.notes = [
        MidiNote(start_ticks=0, duration_ticks=960, pitch=60, velocity=100),
        MidiNote(start_ticks=480, duration_ticks=960, pitch=64, velocity=90),
        MidiNote(start_ticks=1200, duration_ticks=720, pitch=67, velocity=80),
    ]
    track.midi_clips = [clip]
    return track, clip


def test_audio_partial_delete_split_and_piece_semantics():
    project = Project(title="partial audio")
    _, clip = audio_fixture(project)

    left, right = cut_audio_clip_range(project, clip, 1440, 1920)
    assert (left.start_ticks, left.duration_ticks, left.offset_ticks) == (960, 480, 120)
    assert left.fade_out_ticks == 0
    assert (right.start_ticks, right.duration_ticks, right.offset_ticks) == (1920, 960, 1080)
    assert right.fade_in_ticks == 0
    assert right.id != clip.id

    pieces = split_audio_clip_range(project, clip, 1440, 1920)
    assert [(piece.start_ticks, piece.duration_ticks) for piece in pieces] == [(960, 480), (1440, 480), (1920, 960)]
    assert pieces[0].id == clip.id
    assert pieces[1].offset_ticks == 600
    assert pieces[1].fade_in_ticks == 0 and pieces[1].fade_out_ticks == 0
    assert pieces[2].offset_ticks == 1080

    head = cut_audio_clip_range(project, clip, 0, 1200)
    assert len(head) == 1 and head[0].start_ticks == 1200 and head[0].duration_ticks == 1680
    assert cut_audio_clip_range(project, clip, 0, 5000) == []


def test_midi_partial_piece_cut_and_split_preserves_polyphony():
    project = Project(title="partial midi")
    _, clip = midi_fixture(project)

    piece = midi_clip_piece(clip, 480, 960)
    assert piece.start_ticks == 480 and piece.duration_ticks == 480
    assert len(piece.notes) == 2
    assert sorted((note.start_ticks, note.duration_ticks, note.pitch) for note in piece.notes) == [(0, 480, 60), (0, 480, 64)]
    assert len({note.id for note in piece.notes}) == 2

    left, right = cut_midi_clip_range(clip, 480, 960)
    assert (left.start_ticks, left.duration_ticks) == (0, 480)
    assert (right.start_ticks, right.duration_ticks) == (960, 960)
    assert all(note.start_ticks + note.duration_ticks <= 480 for note in left.notes)
    assert all(note.start_ticks >= 0 for note in right.notes)
    crossing = next(note for note in right.notes if note.pitch == 64)
    assert (crossing.start_ticks, crossing.duration_ticks) == (0, 480)

    pieces = split_midi_clip_range(clip, 480, 960)
    assert [(item.start_ticks, item.duration_ticks) for item in pieces] == [(0, 480), (480, 480), (960, 960)]
    assert len(pieces[1].notes) == 2


def test_project_range_delete_split_api_cli_and_mcp(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    project = store.create("Partial range atoms")
    audio_track, audio = audio_fixture(project)
    midi_track, midi = midi_fixture(project)
    store.save(project)

    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    client = TestClient(app_module.app)

    response = client.post(f"/api/projects/{project.id}/clips/range/split", json={"start_ticks": 1440, "end_ticks": 1920})
    assert response.status_code == 200, response.text
    assert response.json()["audio_clips_split"] == 1
    saved = store.get(project.id)
    audio_pieces = next(track for track in saved.tracks if track.id == audio_track.id).clips
    assert [(item.start_ticks, item.duration_ticks) for item in audio_pieces] == [(960, 480), (1440, 480), (1920, 960)]

    # The first range operation also split the overlapping MIDI clip at 1440–1920.
    # Split its remaining first piece through MCP; both range operations compose.
    payload = json.loads(mcp.split_clip_time_range_tool(project.id, 480, 960))
    assert payload["midi_clips_split"] == 1
    saved = store.get(project.id)
    midi_pieces = next(track for track in saved.tracks if track.id == midi_track.id).midi_clips
    assert [(item.start_ticks, item.duration_ticks) for item in midi_pieces] == [(0, 480), (480, 480), (960, 480), (1440, 480)]

    cli.cmd_delete_clip_time_range(SimpleNamespace(project=project.id, start_ticks=1440, end_ticks=1920))
    saved = store.get(project.id)
    remaining_audio = [(item.start_ticks, item.duration_ticks) for item in next(track for track in saved.tracks if track.id == audio_track.id).clips]
    assert (1440, 480) not in remaining_audio
    assert (960, 480) in remaining_audio and (1920, 960) in remaining_audio

    payload = json.loads(mcp.delete_clip_time_range_tool(project.id, 480, 960))
    assert payload["midi_clips_removed"] >= 1 or payload["midi_clips_split"] >= 1
    saved = store.get(project.id)
    midi_after = next(track for track in saved.tracks if track.id == midi_track.id).midi_clips
    assert all(not (item.start_ticks < 960 and item.start_ticks + item.duration_ticks > 480) for item in midi_after)

    response = client.post(f"/api/projects/{project.id}/clips/range/delete", json={"start_ticks": 5000, "end_ticks": 4800})
    assert response.status_code == 422

    with pytest.raises(ValueError):
        delete_clip_time_range(project, 10, 10)
    with pytest.raises(ValueError):
        split_clip_time_range(project, -1, 10)

def test_project_range_move_atoms(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    client = TestClient(app_module.app)

    def fresh_project(title: str):
        item = store.create(title)
        audio_track, audio_source = audio_fixture(item)
        audio_source.start_ticks = 0
        midi_track, _ = midi_fixture(item)
        store.save(item)
        return item, audio_track, midi_track

    project, audio_track, midi_track = fresh_project("Partial range move api")
    response = client.post(f"/api/projects/{project.id}/clips/range/move", json={"start_ticks": 240, "end_ticks": 960, "delta_ticks": 120})
    assert response.status_code == 200, response.text
    assert response.json()["audio_clips_moved"] == 1
    assert response.json()["midi_clips_moved"] == 1
    saved = store.get(project.id)
    audio_saved = next(track for track in saved.tracks if track.id == audio_track.id)
    midi_saved = next(track for track in saved.tracks if track.id == midi_track.id)
    assert sorted((item.start_ticks, item.duration_ticks) for item in audio_saved.clips) == [(0, 240), (360, 720), (960, 960)]
    assert sorted((item.start_ticks, item.duration_ticks) for item in midi_saved.midi_clips) == [(0, 240), (360, 720), (960, 960)]

    mcp_project, mcp_audio_track, _ = fresh_project("Partial range move mcp")
    payload = json.loads(mcp.move_clip_time_range_tool(mcp_project.id, 240, 960, 120))
    assert payload == {"audio_clips_moved": 1, "midi_clips_moved": 1, "delta_ticks": 120}
    saved = store.get(mcp_project.id)
    audio_saved = next(track for track in saved.tracks if track.id == mcp_audio_track.id)
    assert sorted((item.start_ticks, item.duration_ticks) for item in audio_saved.clips) == [(0, 240), (360, 720), (960, 960)]

    cli_project, cli_audio_track, cli_midi_track = fresh_project("Partial range move cli")
    cli.cmd_move_clip_time_range(SimpleNamespace(project=cli_project.id, start_ticks=240, end_ticks=960, delta_ticks=-500))
    saved = store.get(cli_project.id)
    audio_saved = next(track for track in saved.tracks if track.id == cli_audio_track.id)
    midi_saved = next(track for track in saved.tracks if track.id == cli_midi_track.id)
    # The whole group clamps at zero rather than allowing any piece to become negative.
    assert sorted((item.start_ticks, item.duration_ticks) for item in audio_saved.clips) == [(0, 240), (0, 720), (960, 960)]
    assert sorted((item.start_ticks, item.duration_ticks) for item in midi_saved.midi_clips) == [(0, 240), (0, 720), (960, 960)]

    disabled_project, disabled_audio_track, disabled_midi_track = fresh_project("Partial range deactivate")
    response = client.post(f"/api/projects/{disabled_project.id}/clips/range/disabled", json={"start_ticks": 240, "end_ticks": 960, "disabled": True})
    assert response.status_code == 200, response.text
    assert response.json()["audio_clips_changed"] == 1
    saved = store.get(disabled_project.id)
    audio_saved = next(track for track in saved.tracks if track.id == disabled_audio_track.id)
    midi_saved = next(track for track in saved.tracks if track.id == disabled_midi_track.id)
    audio_middle = next(item for item in audio_saved.clips if item.start_ticks == 240)
    midi_middle = next(item for item in midi_saved.midi_clips if item.start_ticks == 240)
    assert audio_middle.disabled is True and midi_middle.disabled is True
    assert sorted((item.start_ticks, item.disabled) for item in audio_saved.clips) == [(0, False), (240, True), (960, False)]

    payload = json.loads(mcp.set_clip_time_range_disabled_tool(disabled_project.id, 240, 960, False))
    assert payload["disabled"] is False
    saved = store.get(disabled_project.id)
    audio_saved = next(track for track in saved.tracks if track.id == disabled_audio_track.id)
    assert next(item for item in audio_saved.clips if item.start_ticks == 240).disabled is False

    cli_project2, cli_audio_track2, _ = fresh_project("Partial range deactivate cli")
    cli.cmd_set_clip_time_range_disabled(SimpleNamespace(project=cli_project2.id, start_ticks=240, end_ticks=960, enable=False))
    saved = store.get(cli_project2.id)
    audio_saved = next(track for track in saved.tracks if track.id == cli_audio_track2.id)
    assert next(item for item in audio_saved.clips if item.start_ticks == 240).disabled is True

    response = client.post(f"/api/projects/{project.id}/clips/range/move", json={"start_ticks": 5000, "end_ticks": 4800, "delta_ticks": 1})
    assert response.status_code == 422


def test_mixed_arrangement_range_move_is_atomic_and_group_clamped():
    project = Project(title="mixed move", bpm=120, ppq=480)
    audio_track, _ = audio_fixture(project)
    midi_track, _ = midi_fixture(project)
    vocal_track = project.add_track(Track(name="Lead"))
    vocal_track.notes = [Note(start_ticks=480, duration_ticks=960, pitch=60, lyric="你")]

    before_audio = [clip.model_copy(deep=True) for clip in audio_track.clips]
    before_midi = [clip.model_copy(deep=True) for clip in midi_track.midi_clips]
    before_vocal = [note.model_copy(deep=True) for note in vocal_track.notes]
    vocal_track.notes.append(Note(start_ticks=1440, duration_ticks=480, pitch=62, lyric="好"))
    with pytest.raises(ValueError, match="overlaps unselected notes"):
        move_arrangement_time_range(project, [audio_track.id, midi_track.id], [vocal_track.id], 240, 1200, 960)
    assert audio_track.clips == before_audio
    assert midi_track.midi_clips == before_midi
    assert vocal_track.notes[:1] == before_vocal

    vocal_track.notes = before_vocal
    result = move_arrangement_time_range(project, [audio_track.id, midi_track.id], [vocal_track.id], 240, 1200, 960)
    assert result["delta_ticks"] == 960
    assert result["audio_clips_moved"] == 1
    assert result["midi_clips_moved"] == 1
    assert result["vocal_notes_moved"] == 1
    assert [(clip.start_ticks, clip.duration_ticks) for clip in audio_track.clips] == [(1200, 1680), (1920, 240)]
    assert sorted((clip.start_ticks, clip.duration_ticks) for clip in midi_track.midi_clips) == [(0, 240), (1200, 720), (1200, 960)]
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in vocal_track.notes] == [(1200, 240, "-"), (1440, 720, "你")]

    clamped = move_arrangement_time_range(project, [audio_track.id, midi_track.id], [vocal_track.id], 720, 1440, -1440)
    assert clamped["delta_ticks"] == -1200


def test_mixed_arrangement_range_move_api_cli_and_mcp(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    project = store.create("Mixed move atoms")
    audio_track, _ = audio_fixture(project)
    midi_track, _ = midi_fixture(project)
    vocal_track = project.add_track(Track(name="Lead"))
    vocal_track.notes = [Note(start_ticks=480, duration_ticks=960, pitch=60, lyric="你")]
    store.save(project)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    monkeypatch.setattr(mcp, "notify_web", lambda project: None)
    client = TestClient(app_module.app)

    bad = client.post(f"/api/projects/{project.id}/arrangement-range/move", json={"media_track_ids": audio_track.id, "vocal_track_ids": [vocal_track.id], "start_ticks": 240, "end_ticks": 1200, "delta_ticks": 480})
    assert bad.status_code == 422
    response = client.post(f"/api/projects/{project.id}/arrangement-range/move", json={"media_track_ids": [audio_track.id, midi_track.id], "vocal_track_ids": [vocal_track.id], "start_ticks": 240, "end_ticks": 1200, "delta_ticks": 960})
    assert response.status_code == 200, response.text
    assert response.json()["vocal_notes_moved"] == 1

    # Exercise the CLI atom on the already-moved range and verify machine-readable counts.
    cli.cmd_move_arrangement_range(SimpleNamespace(project=project.id, media_track_ids=f"{audio_track.id},{midi_track.id}", vocal_track_ids=vocal_track.id, start_ticks=720, end_ticks=1440, delta_ticks=-720))
    assert "delta_ticks" in capsys.readouterr().out

    mcp_result = mcp.move_arrangement_range_tool(project.id, f"{audio_track.id},{midi_track.id}", vocal_track.id, 240, 1200, 0)
    assert "vocal_notes_moved" in mcp_result


def test_mixed_arrangement_range_duplicate_is_atomic_and_preserves_relative_positions():
    project = Project(title="mixed duplicate", bpm=120, ppq=480)
    audio_track, audio = audio_fixture(project)
    midi_track, midi = midi_fixture(project)
    vocal_track = project.add_track(Track(name="Lead"))
    vocal_track.notes = [Note(start_ticks=480, duration_ticks=960, pitch=60, lyric="你")]

    result = duplicate_arrangement_time_range(project, [audio_track.id, midi_track.id], [vocal_track.id], 240, 1200)

    assert result["audio_clips_duplicated"] == 1
    assert result["midi_clips_duplicated"] == 1
    assert result["vocal_tracks_duplicated"] == 1
    assert result["vocal_notes_duplicated"] == 1
    assert [(clip.start_ticks, clip.duration_ticks) for clip in audio_track.clips] == [(960, 1920), (1920, 240)]
    audio_duplicate = audio_track.clips[1]
    assert audio_duplicate.id != audio.id
    assert audio_duplicate.offset_ticks == 120
    assert audio_duplicate.fade_in_ticks == 120
    assert audio_duplicate.fade_out_ticks == 0
    assert sorted((clip.start_ticks, clip.duration_ticks) for clip in midi_track.midi_clips) == [(0, 1920), (1200, 960)]
    midi_duplicate = next(clip for clip in midi_track.midi_clips if clip.start_ticks == 1200)
    assert midi_duplicate.id != midi.id
    assert len({note.id for note in midi_duplicate.notes}) == len(midi_duplicate.notes)
    assert all(note.id not in {source.id for source in midi.notes} for note in midi_duplicate.notes)
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in vocal_track.notes] == [(480, 960, "你"), (1440, 720, "你")]
    assert vocal_track.notes[1].id != vocal_track.notes[0].id

    before_audio = [clip.model_copy(deep=True) for clip in audio_track.clips]
    before_midi = [clip.model_copy(deep=True) for clip in midi_track.midi_clips]
    before_vocal = [note.model_copy(deep=True) for note in vocal_track.notes]
    with pytest.raises(ValueError, match="overlaps existing notes"):
        duplicate_arrangement_time_range(project, [audio_track.id, midi_track.id], [vocal_track.id], 240, 1200)
    assert audio_track.clips == before_audio
    assert midi_track.midi_clips == before_midi
    assert vocal_track.notes == before_vocal

    with pytest.raises(ValueError, match="unique"):
        duplicate_arrangement_time_range(project, [audio_track.id, audio_track.id], [], 240, 1200)
    with pytest.raises(ValueError, match="non-vocal"):
        duplicate_arrangement_time_range(project, [vocal_track.id], [], 240, 1200)


def test_mixed_arrangement_range_duplicate_api_cli_and_mcp(tmp_path, monkeypatch, capsys):
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    monkeypatch.setattr(mcp, "notify_web", lambda project: None)
    client = TestClient(app_module.app)

    def fresh_project(title: str):
        item = store.create(title)
        vocal = item.tracks[0]
        vocal.notes = [Note(start_ticks=480, duration_ticks=960, pitch=60, lyric="你")]
        audio_track, _ = audio_fixture(item)
        midi_track, _ = midi_fixture(item)
        store.save(item)
        return item, vocal, audio_track, midi_track

    project, vocal_track, audio_track, midi_track = fresh_project("Mixed duplicate api")
    bad = client.post(f"/api/projects/{project.id}/arrangement-range/duplicate", json={"media_track_ids": audio_track.id, "vocal_track_ids": [vocal_track.id], "start_ticks": 240, "end_ticks": 1200})
    assert bad.status_code == 422
    response = client.post(f"/api/projects/{project.id}/arrangement-range/duplicate", json={"media_track_ids": [audio_track.id, midi_track.id], "vocal_track_ids": [vocal_track.id], "start_ticks": 240, "end_ticks": 1200})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["audio_clips_duplicated"] == 1
    assert payload["midi_clips_duplicated"] == 1
    assert payload["vocal_notes_duplicated"] == 1
    saved = store.get(project.id)
    saved_vocal = next(track for track in saved.tracks if track.id == vocal_track.id)
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in saved_vocal.notes] == [(480, 960, "你"), (1440, 720, "你")]

    collision = client.post(f"/api/projects/{project.id}/arrangement-range/duplicate", json={"media_track_ids": [audio_track.id, midi_track.id], "vocal_track_ids": [vocal_track.id], "start_ticks": 240, "end_ticks": 1200})
    assert collision.status_code == 422
    saved = store.get(project.id)
    saved_audio = next(track for track in saved.tracks if track.id == audio_track.id)
    saved_midi = next(track for track in saved.tracks if track.id == midi_track.id)
    assert len(saved_audio.clips) == 2
    assert len(saved_midi.midi_clips) == 2

    cli_project, cli_vocal, cli_audio, cli_midi = fresh_project("Mixed duplicate cli")
    cli.cmd_duplicate_arrangement_range(SimpleNamespace(project=cli_project.id, media_track_ids=f"{cli_audio.id},{cli_midi.id}", vocal_track_ids=cli_vocal.id, start_ticks=240, end_ticks=1200))
    cli_payload = json.loads(capsys.readouterr().out)
    assert cli_payload["vocal_notes_duplicated"] == 1
    saved = store.get(cli_project.id)
    assert len(next(track for track in saved.tracks if track.id == cli_audio.id).clips) == 2

    mcp_project, mcp_vocal, mcp_audio, mcp_midi = fresh_project("Mixed duplicate mcp")
    mcp_payload = json.loads(mcp.duplicate_arrangement_range_tool(mcp_project.id, f"{mcp_audio.id},{mcp_midi.id}", mcp_vocal.id, 240, 1200))
    assert mcp_payload["midi_clips_duplicated"] == 1
    saved = store.get(mcp_project.id)
    assert len(next(track for track in saved.tracks if track.id == mcp_midi.id).midi_clips) == 2
