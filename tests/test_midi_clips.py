import pytest

from openace.core.midi_clips import create_midi_clip, create_midi_track, delete_midi_clip, duplicate_midi_clip, midi_crossfade_gain_at, midi_crossfade_intervals, replace_midi_clip_notes, split_midi_clip, update_midi_clip, visible_midi_notes
from openace.core.models import Project, TrackType


def test_midi_clip_core_operations_validate_and_roll_back():
    project = Project(title="midi clips")
    track = create_midi_track(project, "General MIDI")
    assert track.type == TrackType.MIDI
    clip = create_midi_clip(project, track.id, 480)
    assert clip.duration_ticks == project.bar_ticks_at(480)

    replace_midi_clip_notes(project, clip.id, [
        {"start_ticks": 0, "duration_ticks": 480, "pitch": 60, "velocity": 100},
        {"start_ticks": 0, "duration_ticks": 240, "pitch": 64, "velocity": 90},
        {"start_ticks": 1800, "duration_ticks": 480, "pitch": 67, "velocity": 80},
    ])
    assert len(clip.notes) == 3
    assert project.duration_ticks() >= clip.end_ticks

    with pytest.raises(ValueError, match="duration"):
        update_midi_clip(project, clip.id, {"duration_ticks": 0})
    assert clip.duration_ticks == project.bar_ticks_at(480)
    update_midi_clip(project, clip.id, {"start_ticks": 960, "duration_ticks": 1920, "name": "Keys", "disabled": True})
    assert clip.start_ticks == 960 and clip.name == "Keys" and clip.disabled is True

    # Overlapping General MIDI notes are valid; visibility only cuts the sustained note
    # at the visible clip boundary without deleting re-extension data.
    update_midi_clip(project, clip.id, {"duration_ticks": 2000, "disabled": False})
    update_midi_clip(project, clip.id, {"fade_in_ticks": 240, "fade_out_ticks": 480})
    assert (clip.fade_in_ticks, clip.fade_out_ticks) == (240, 480)
    with pytest.raises(ValueError, match="fade-in plus fade-out"):
        update_midi_clip(project, clip.id, {"fade_in_ticks": 1600})
    assert clip.fade_in_ticks == 240
    visible = visible_midi_notes(clip)
    assert len(visible) == 3
    sustained = next(note for note in visible if note.pitch == 67)
    assert sustained.start_ticks == 1800
    assert sustained.duration_ticks == 200
    assert next(note for note in clip.notes if note.pitch == 67).duration_ticks == 480

    before = len(clip.notes)
    with pytest.raises(Exception):
        replace_midi_clip_notes(project, clip.id, [{"start_ticks": 0, "duration_ticks": 1, "pitch": 200}])
    assert len(clip.notes) == before
    assert delete_midi_clip(project, clip.id) is True
    assert not track.midi_clips


def test_midi_clip_split_and_duplicate_preserve_boundary_notes():
    project = Project(title="midi split", ppq=480)
    track = create_midi_track(project, "Keys")
    clip = create_midi_clip(project, track.id, 480, 1920)
    replace_midi_clip_notes(project, clip.id, [
        {"start_ticks": 240, "duration_ticks": 960, "pitch": 60, "velocity": 100},
        {"start_ticks": 720, "duration_ticks": 240, "pitch": 64, "velocity": 90},
    ])
    update_midi_clip(project, clip.id, {"fade_in_ticks": 240, "fade_out_ticks": 480})
    left, right = split_midi_clip(project, clip.id, 960)
    assert left.duration_ticks == 480
    assert right.start_ticks == 960 and right.duration_ticks == 1440
    assert [(n.start_ticks, n.duration_ticks, n.pitch) for n in left.notes] == [(240, 240, 60)]
    assert sorted((n.start_ticks, n.duration_ticks, n.pitch) for n in right.notes) == [(0, 720, 60), (240, 240, 64)]
    assert len({n.id for n in left.notes + right.notes}) == 3
    assert (left.fade_in_ticks, left.fade_out_ticks) == (240, 0)
    assert (right.fade_in_ticks, right.fade_out_ticks) == (0, 480)
    duplicate = duplicate_midi_clip(project, right.id)
    assert duplicate.start_ticks == right.end_ticks
    assert duplicate.duration_ticks == right.duration_ticks
    assert duplicate.id != right.id
    assert all(note.id not in {item.id for item in right.notes} for note in duplicate.notes)
    with pytest.raises(ValueError, match="inside"):
        split_midi_clip(project, left.id, 480)


def test_general_midi_clip_export_preserves_polyphony_and_visibility(tmp_path):
    import mido
    from openace.exporters.midi_lrc import export_midi

    project = Project(title="midi export", ppq=480)
    track = create_midi_track(project, "Keys")
    clip = create_midi_clip(project, track.id, 480, 960)
    replace_midi_clip_notes(project, clip.id, [
        {"start_ticks": 0, "duration_ticks": 480, "pitch": 60, "velocity": 100},
        {"start_ticks": 0, "duration_ticks": 480, "pitch": 64, "velocity": 90},
        {"start_ticks": 720, "duration_ticks": 480, "pitch": 67, "velocity": 80},
    ])
    out = export_midi(project, tmp_path / "out.mid")
    mid = mido.MidiFile(str(out))
    exported = next(item for item in mid.tracks if any(getattr(msg, "name", "") == "Keys" for msg in item))
    absolute = 0
    events = []
    for msg in exported:
        absolute += msg.time
        if msg.type in {"note_on", "note_off", "program_change"}:
            events.append((absolute, msg.type, getattr(msg, "note", None), getattr(msg, "velocity", getattr(msg, "program", None))))
    assert (0, "program_change", None, 0) in events
    assert (480, "note_on", 60, 100) in events
    assert (480, "note_on", 64, 90) in events
    # Sustained pitch 67 starts at 480+720 and is cut at the visible clip end 1440.
    assert (1200, "note_on", 67, 80) in events
    assert (1440, "note_off", 67, 0) in events


def test_midi_clip_api_cli_and_mcp_atoms(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import openace.cli as cli
    import openace.mcp_server as mcp
    import openace.server.app as app_module
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "projects")
    project = store.create("MIDI clip atoms")
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(cli, "services", lambda: (store, None))
    monkeypatch.setattr(mcp, "store", store)
    client = TestClient(app_module.app)

    response = client.post(f"/api/projects/{project.id}/midi-tracks", json={"name": "Keys"})
    assert response.status_code == 200, response.text
    track = response.json()["track"]
    assert track["type"] == "midi"
    response = client.post(f"/api/projects/{project.id}/midi-clips", json={"track_id": track["id"], "start_ticks": 480, "duration_ticks": 960, "name": "Riff"})
    assert response.status_code == 200, response.text
    clip = response.json()["clip"]
    response = client.put(f"/api/projects/{project.id}/midi-clips/{clip['id']}/notes", json={"notes": [
        {"start_ticks": 0, "duration_ticks": 240, "pitch": 60, "velocity": 100},
        {"start_ticks": 0, "duration_ticks": 240, "pitch": 64, "velocity": 96},
    ]})
    assert response.status_code == 200, response.text
    assert len(response.json()["clip"]["notes"]) == 2
    response = client.patch(f"/api/projects/{project.id}/midi-clips/{clip['id']}", json={"start_ticks": 960, "name": "Moved riff"})
    assert response.status_code == 200, response.text
    assert response.json()["clip"]["start_ticks"] == 960
    response = client.patch(f"/api/projects/{project.id}/midi-clips/{clip['id']}", json={"fade_in_ticks": 240, "fade_out_ticks": 240})
    assert response.status_code == 200, response.text
    assert (response.json()["clip"]["fade_in_ticks"], response.json()["clip"]["fade_out_ticks"]) == (240, 240)
    bad = client.patch(f"/api/projects/{project.id}/midi-clips/{clip['id']}", json={"duration_ticks": 0})
    assert bad.status_code == 422
    split_response = client.post(f"/api/projects/{project.id}/midi-clips/{clip['id']}/split", json={"split_ticks": 1440})
    assert split_response.status_code == 200, split_response.text
    second_clip = split_response.json()["second"]
    duplicate_response = client.post(f"/api/projects/{project.id}/midi-clips/{clip['id']}/duplicate")
    assert duplicate_response.status_code == 200, duplicate_response.text
    assert duplicate_response.json()["clip"]["start_ticks"] == 1440

    cli.cmd_midi_clip(SimpleNamespace(project=project.id, operation="update", track="", clip=clip["id"], start_ticks=0, split_ticks=None, duration_ticks=0, name="", patch_json=json.dumps({"disabled": True}), notes_json="[]"))
    assert store.get(project.id).tracks[-1].midi_clips[0].disabled is True
    payload = json.loads(mcp.edit_midi_clip(project.id, "update", clip["id"], patch={"disabled": False}))
    assert payload["disabled"] is False
    payload = json.loads(mcp.create_midi_clip_tool(project.id, track["id"], start_ticks=1920, duration_ticks=480, name="Second"))
    assert payload["start_ticks"] == 1920
    cli.cmd_midi_clip(SimpleNamespace(project=project.id, operation="split", track="", clip=payload["id"], start_ticks=0, split_ticks=2160, duration_ticks=0, name="", patch_json="{}", notes_json="[]"))
    split_parts = [item for item in store.get(project.id).tracks[-1].midi_clips if item.start_ticks in {1920, 2160}]
    assert len(split_parts) == 2
    duplicate_payload = json.loads(mcp.edit_midi_clip(project.id, "duplicate", split_parts[0].id))
    assert duplicate_payload["start_ticks"] == split_parts[0].end_ticks
    assert duplicate_payload["id"] != split_parts[0].id
    payload = json.loads(mcp.edit_midi_clip(project.id, "delete", split_parts[0].id))
    assert payload["deleted"] is True
    assert all(item.id != split_parts[0].id for item in store.get(project.id).tracks[-1].midi_clips)


def test_midi_crossfade_math_and_export_fade_envelope(tmp_path):
    import numpy as np

    from openace.core.audio import read_audio
    from openace.exporters.master import _apply_midi_automatic_crossfades, _apply_midi_clip_fades, export_master_wav

    project = Project(title="midi fades", ppq=480)
    track = create_midi_track(project, "Keys")
    first = create_midi_clip(project, track.id, 0, 1920, "First")
    second = create_midi_clip(project, track.id, 960, 1920, "Second")
    intervals = midi_crossfade_intervals(track, first)
    assert [(item.start_ticks, item.end_ticks, item.role) for item in intervals] == [(960, 1920, "outgoing")]
    assert midi_crossfade_gain_at(track, first, 960) == pytest.approx(1.0)
    assert midi_crossfade_gain_at(track, first, 1440) == pytest.approx(2 ** -0.5, abs=1e-3)
    assert midi_crossfade_gain_at(track, second, 1440) == pytest.approx(2 ** -0.5, abs=1e-3)

    constant = np.ones((4800, 1), dtype=np.float32)
    faded = _apply_midi_automatic_crossfades(constant, project, track, first, 2400)
    assert float(faded[0, 0]) == pytest.approx(1.0)
    assert float(faded[1200, 0]) == pytest.approx(1.0)
    assert float(faded[2400, 0]) == pytest.approx(1.0)
    assert float(faded[3600, 0]) == pytest.approx(2 ** -0.5, abs=0.02)
    assert float(faded[4799, 0]) < 0.01

    first.fade_out_ticks = 480
    constant_tail = np.ones((4968, 1), dtype=np.float32)
    manual = _apply_midi_clip_fades(constant_tail, project, first, 2400)
    clip_end_sample = int(2.0 * 2400)
    assert float(manual[int(1.5 * 2400), 0]) == pytest.approx(1.0, abs=0.02)
    assert float(manual[int(1.75 * 2400), 0]) == pytest.approx(0.5, abs=0.03)
    assert float(manual[clip_end_sample - 1, 0]) < 0.01
    assert float(manual[clip_end_sample + 24, 0]) == pytest.approx(0.0)
    first.fade_out_ticks = 0

    replace_midi_clip_notes(project, first.id, [{"start_ticks": 0, "duration_ticks": 1920, "pitch": 60, "velocity": 110}])
    track.midi_clips = [first]
    plain_path = export_master_wav(project, tmp_path / "plain.wav", sample_rate=24000)
    plain, sr = read_audio(plain_path)
    update_midi_clip(project, first.id, {"fade_in_ticks": 480, "fade_out_ticks": 480})
    faded_path = export_master_wav(project, tmp_path / "faded.wav", sample_rate=24000)
    faded, _ = read_audio(faded_path)
    early = slice(int(0.08 * sr), int(0.30 * sr))
    middle = slice(int(1.0 * sr), int(1.35 * sr))
    assert float(np.max(np.abs(faded[early]))) < float(np.max(np.abs(plain[early]))) * 0.45
    assert float(np.max(np.abs(faded[middle]))) > float(np.max(np.abs(plain[middle]))) * 0.65


def test_general_midi_import_preserves_polyphony_and_vocal_default_unchanged(tmp_path):
    import mido
    from openace.importers.midi import import_midi

    path = tmp_path / "poly.mid"
    mid = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack()
    track.append(mido.Message("note_on", note=60, velocity=100, time=0))
    track.append(mido.Message("note_on", note=64, velocity=96, time=0))
    track.append(mido.Message("note_off", note=60, velocity=0, time=480))
    track.append(mido.Message("note_off", note=64, velocity=0, time=0))
    mid.tracks.append(track)
    mid.save(path)

    general = import_midi(path, general_midi=True)
    midi_track = general.tracks[0]
    assert midi_track.type.value == "midi"
    assert len(midi_track.midi_clips) == 1
    assert sorted(note.pitch for note in midi_track.midi_clips[0].notes) == [60, 64]
    assert len(midi_track.notes) == 0

    vocal = import_midi(path)
    assert vocal.tracks[0].type.value == "vocal"
    assert vocal.tracks[0].notes
    assert not vocal.tracks[0].midi_clips


def test_general_midi_notes_are_audible_in_master_and_stem_exports(tmp_path):
    import json
    import zipfile
    import numpy as np

    from openace.core.audio import read_audio
    from openace.exporters.master import export_master_wav, export_stems_zip

    project = Project(title="MIDI audio export", ppq=480)
    track = create_midi_track(project, "Keys")
    clip = create_midi_clip(project, track.id, 480, 1920)
    replace_midi_clip_notes(project, clip.id, [
        {"start_ticks": 0, "duration_ticks": 960, "pitch": 60, "velocity": 110},
        {"start_ticks": 0, "duration_ticks": 960, "pitch": 64, "velocity": 100},
        {"start_ticks": 960, "duration_ticks": 720, "pitch": 67, "velocity": 90},
    ])

    master = export_master_wav(project, tmp_path / "master.wav", sample_rate=24000)
    audio, sr = read_audio(master)
    assert sr == 24000
    assert len(audio) > 24000
    assert float(np.max(np.abs(audio))) > 0.01
    first_half_second = audio[: int(0.45 * sr)]
    attack_region = audio[int(0.52 * sr): int(1.2 * sr)]
    assert float(np.max(np.abs(first_half_second))) < 1e-5
    assert float(np.max(np.abs(attack_region))) > 0.01

    stems = export_stems_zip(project, tmp_path / "stems.zip", sample_rate=24000)
    with zipfile.ZipFile(stems) as archive:
        manifest = json.loads(archive.read("stems_manifest.json"))
        assert len(manifest["tracks"]) == 1
        assert manifest["tracks"][0]["type"] == "midi"
        assert manifest["tracks"][0]["peak"] > 0.01
        stem_name = manifest["tracks"][0]["file"]
        extracted = tmp_path / stem_name
        extracted.write_bytes(archive.read(stem_name))
    stem_audio, _ = read_audio(extracted)
    assert float(np.max(np.abs(stem_audio))) > 0.01

    clip.disabled = True
    silent = export_master_wav(project, tmp_path / "silent.wav", sample_rate=24000)
    silent_audio, _ = read_audio(silent)
    assert len(silent_audio) == 0 or float(np.max(np.abs(silent_audio))) < 1e-7
