import pytest

from openace.core.models import Note, Project, Track
from openace.core.partial_clips import (
    copy_vocal_note_range,
    delete_vocal_note_range,
    move_vocal_note_range,
    paste_vocal_notes,
    split_vocal_note_range,
)


def fixture_project():
    project = Project(bpm=120, ppq=480)
    track = project.add_track(Track(name="Lead"))
    first = track.add_note(Note(start_ticks=0, duration_ticks=960, pitch=60, lyric="你"))
    second = track.add_note(Note(start_ticks=960, duration_ticks=480, pitch=62, lyric="好"))
    return project, track, first, second


def test_copy_vocal_range_uses_truthful_note_split_semantics_and_zero_base():
    project, track, first, second = fixture_project()

    pieces = copy_vocal_note_range(project, track.id, 240, 1200)

    assert [(piece.start_ticks, piece.duration_ticks, piece.pitch, piece.lyric) for piece in pieces] == [
        (0, 720, 60, "-"),
        (720, 240, 62, "好"),
    ]
    assert pieces[0].id not in {first.id, second.id}
    assert pieces[1].id not in {first.id, second.id}
    assert "continuation" in pieces[0].techniques
    assert pieces[0].phonemes and pieces[1].phonemes
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in track.notes] == [(0, 960, "你"), (960, 480, "好")]


def test_split_vocal_range_isolates_boundaries_without_deleting_content():
    project, track, _, _ = fixture_project()

    result = split_vocal_note_range(project, track.id, 240, 1200)

    assert result["vocal_notes_split"] == 2
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in track.notes] == [
        (0, 240, "你"),
        (240, 720, "-"),
        (960, 240, "好"),
        (1200, 240, "-"),
    ]
    assert len({note.id for note in track.notes}) == 4
    assert all(left.start_ticks + left.duration_ticks <= right.start_ticks for left, right in zip(track.notes, track.notes[1:]))


def test_delete_vocal_range_removes_only_selected_half_open_content():
    project, track, _, _ = fixture_project()

    result = delete_vocal_note_range(project, track.id, 240, 1200)

    assert result["vocal_notes_removed"] == 2
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in track.notes] == [
        (0, 240, "你"),
        (1200, 240, "-"),
    ]


def test_move_vocal_range_valid_partial_shift_and_collision_rejection():
    project = Project(bpm=120, ppq=480)
    track = project.add_track(Track(name="Lead"))
    track.add_note(Note(start_ticks=0, duration_ticks=480, pitch=60, lyric="你"))
    track.add_note(Note(start_ticks=1440, duration_ticks=480, pitch=62, lyric="好"))

    result = move_vocal_note_range(project, track.id, 120, 360, 480)

    assert result["vocal_notes_moved"] == 1
    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in track.notes] == [
        (0, 120, "你"),
        (360, 120, "-"),
        (600, 240, "-"),
        (1440, 480, "好"),
    ]

    project, track, _, _ = fixture_project()
    with pytest.raises(ValueError, match="overlaps unselected notes"):
        move_vocal_note_range(project, track.id, 240, 1200, 240)
    assert [(note.start_ticks, note.duration_ticks) for note in track.notes] == [(0, 960), (960, 480)]


def test_paste_vocal_notes_preserves_relative_gaps_and_rejects_overlap():
    project, track, _, _ = fixture_project()
    pieces = copy_vocal_note_range(project, track.id, 240, 1200)

    pasted = paste_vocal_notes(project, track.id, pieces, 1920)

    assert [(note.start_ticks, note.duration_ticks, note.lyric) for note in pasted] == [
        (1920, 720, "-"),
        (2640, 240, "好"),
    ]
    assert all(note.id not in {piece.id for piece in pieces} for note in pasted)
    assert len(track.notes) == 4

    with pytest.raises(ValueError, match="overlaps existing notes"):
        paste_vocal_notes(project, track.id, pieces, 900)
    assert len(track.notes) == 4


def test_vocal_range_api_cli_and_mcp_atoms(tmp_path, monkeypatch, capsys):
    import json
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    project = store.create("Vocal range atoms")
    track = project.tracks[0]
    track.notes = [
        Note(start_ticks=0, duration_ticks=960, pitch=60, lyric="你"),
        Note(start_ticks=960, duration_ticks=480, pitch=62, lyric="好"),
    ]
    store.save(project)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    monkeypatch.setattr(mcp, "notify_web", lambda project: None)
    client = TestClient(app_module.app)

    copied = client.post(f"/api/projects/{project.id}/tracks/{track.id}/vocal-range/copy", json={"start_ticks": 240, "end_ticks": 1200})
    assert copied.status_code == 200, copied.text
    notes = copied.json()["notes"]
    assert [(item["start_ticks"], item["duration_ticks"], item["lyric"]) for item in notes] == [(0, 720, "-"), (720, 240, "好")]

    split = client.post(f"/api/projects/{project.id}/tracks/{track.id}/vocal-range/split", json={"start_ticks": 240, "end_ticks": 1200})
    assert split.status_code == 200, split.text
    assert split.json()["vocal_notes_split"] == 2
    assert len(store.get(project.id).tracks[0].notes) == 4

    paste = client.post(f"/api/projects/{project.id}/tracks/{track.id}/vocal-notes/paste", json={"notes": notes, "start_ticks": 2400})
    assert paste.status_code == 200, paste.text
    assert paste.json()["count"] == 2
    overlap = client.post(f"/api/projects/{project.id}/tracks/{track.id}/vocal-notes/paste", json={"notes": notes, "start_ticks": 480})
    assert overlap.status_code == 422

    cli.cmd_vocal_range(SimpleNamespace(project=project.id, track=track.id, operation="delete", start_ticks=240, end_ticks=1200, delta_ticks=0))
    saved = store.get(project.id)
    assert all(not (note.start_ticks < 1200 and note.start_ticks + note.duration_ticks > 240) for note in saved.tracks[0].notes[:2])
    assert capsys.readouterr().out.strip()

    # Rebuild a simple two-note lane for the MCP copy atom.
    saved.tracks[0].notes = [
        Note(start_ticks=0, duration_ticks=960, pitch=60, lyric="你"),
        Note(start_ticks=960, duration_ticks=480, pitch=62, lyric="好"),
    ]
    store.save(saved)
    payload = json.loads(mcp.vocal_range(project.id, track.id, "copy", 240, 1200))
    assert payload["count"] == 2
    paste_payload = json.loads(mcp.paste_vocal_notes_tool(project.id, track.id, json.dumps(payload["notes"]), 2400))
    assert paste_payload["count"] == 2
