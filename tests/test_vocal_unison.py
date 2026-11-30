import asyncio
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from openace.core.audio import read_audio
from openace.core.models import Note, RenderMode, Track, UnisonVoice
from openace.core.project_store import ProjectStore
from openace.core.render_fingerprint import vocal_render_input_hash
from openace.core.unison import add_unison_voice, configure_unison, duplicate_unison_voice, layer_positions, mix_unison_layers
import openace.mcp_server as mcp_module
from openace.mcp_server import configure_vocal_unison, edit_vocal_unison
from openace.server.app import app, store as app_store
from openace.server.render_service import RenderService


def make_project(tmp_path):
    store = ProjectStore(tmp_path / 'projects')
    project = store.create('unison')
    track = project.add_track(Track(name='Lead'))
    track.add_note(Note(start_ticks=0, duration_ticks=480, pitch=60, lyric='你'))
    store.save(project)
    return store, project, track


def test_unison_configuration_and_validation(tmp_path):
    store, project, track = make_project(tmp_path)
    configure_unison(project, track.id, enabled=True, offset_ms=20, spread=0.75)
    assert len(track.unison_voices) == 1
    assert track.unison_voices[0].voice_id == track.voice_id
    voice = add_unison_voice(project, track.id, 'voice-b', '/tmp/ref-b.wav', 0.7)
    assert voice.gain == 0.7
    duplicate = duplicate_unison_voice(project, track.id, voice.id)
    assert duplicate.id != voice.id and duplicate.voice_id == voice.voice_id
    assert [item.id for item in track.unison_voices].index(duplicate.id) == [item.id for item in track.unison_voices].index(voice.id) + 1
    with pytest.raises(ValueError, match='0-50'):
        configure_unison(project, track.id, offset_ms=51)
    with pytest.raises(ValueError, match='gain'):
        add_unison_voice(project, track.id, 'bad', gain=2.1)
    configure_unison(project, track.id, enabled=False)
    assert track.unison_voices == []
    assert track.unison_offset_ms == 12.0
    assert track.unison_spread == 0.5


def test_unison_positions_and_mixing_are_centered_and_panned():
    assert layer_positions(3, 20.0) == pytest.approx([-10.0, 0.0, 10.0])
    sr = 1000
    impulse = np.zeros((100, 1), dtype=np.float32); impulse[10, 0] = 1.0
    layers = [impulse.copy(), impulse.copy(), impulse.copy()]
    mixed, out_sr = mix_unison_layers(layers, [sr, sr, sr], [1, 1, 1], offset_ms=20, spread=1.0)
    assert out_sr == sr
    # ±10 ms offsets move outer impulses five samples either side of the center impulse.
    positions = np.argmax(np.abs(mixed), axis=0)
    assert positions[0] == 0
    assert positions[1] == 20
    center = mixed[:, 0] + mixed[:, 1]
    assert center[10] > 0.4  # center layer contributes equally to both channels
    assert mixed[0, 0] > mixed[0, 1]  # first layer pans left
    assert mixed[20, 1] > mixed[20, 0]  # third layer pans right


def test_unison_render_independently_renders_and_mixes_layers(monkeypatch, tmp_path):
    monkeypatch.setenv('OPENACE_CI_SYNTH_FIXTURE', '1')
    store, project, track = make_project(tmp_path)
    configure_unison(project, track.id, enabled=True, offset_ms=12, spread=1.0)
    add_unison_voice(project, track.id, 'voice-b', '/tmp/ref-b.wav', 0.8)
    store.save(project)
    service = RenderService(store, tmp_path / 'renders')
    calls = []
    original = service.vocal_engine.render_score
    def counting_render(project_arg, track_arg, output_path, **kwargs):
        calls.append((track_arg.voice_id, track_arg.reference_voice_path, bool(track_arg.unison_enabled)))
        return original(project_arg, track_arg, output_path, **kwargs)
    service.vocal_engine.render_score = counting_render
    job = service.create_job(project.id, RenderMode.SVS_SCORE, track.id)
    result = asyncio.run(service.run_vocal_render(job.id))
    assert result.status == 'completed'
    assert len(calls) == 2
    assert calls[0][2] is False and calls[1][2] is False
    assert calls[1][0] == 'voice-b'
    out = Path(result.output_path)
    assert out.exists()
    assert (out.parent / 'unison_layer_1.wav').exists()
    assert (out.parent / 'unison_layer_2.wav').exists()
    audio, sr = read_audio(out)
    assert audio.shape[1] >= 1 and np.max(np.abs(audio)) > 0.01
    stored = store.get(project.id)
    stored_track = stored.track(track.id)
    assert stored_track.render_fingerprint == vocal_render_input_hash(stored, stored_track)
    before = stored_track.render_fingerprint
    stored_track.unison_offset_ms = 24
    assert vocal_render_input_hash(stored, stored_track) != before


def test_unison_api_cli_mcp(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENACE_DATA_DIR', str(tmp_path / 'data'))
    # API uses the process-global store; point it at this test's temporary root.
    monkeypatch.setattr(app_store, 'root', tmp_path / 'api-projects')
    client = TestClient(app)
    created = client.post('/api/projects', json={'name': 'api-unison'}).json()
    project_id = created['id']
    track = client.post(f'/api/projects/{project_id}/tracks', json={'name': 'Lead', 'type': 'vocal', 'language': 'zh'}).json()
    response = client.post(f"/api/projects/{project_id}/tracks/{track['id']}/unison/configure", json={'enabled': True, 'offset_ms': 18, 'spread': 0.8})
    assert response.status_code == 200, response.text
    assert response.json()['unison_offset_ms'] == 18
    added = client.post(f"/api/projects/{project_id}/tracks/{track['id']}/unison/voices", json={'voice_id': 'voice-b', 'reference_voice_path': '/tmp/b.wav', 'gain': 0.6})
    assert added.status_code == 200, added.text
    row = added.json()['id']
    duplicated = client.post(f"/api/projects/{project_id}/tracks/{track['id']}/unison/voices/{row}/duplicate")
    assert duplicated.status_code == 200, duplicated.text
    assert duplicated.json()['id'] != row

    env = dict(__import__('os').environ)
    env['OPENACE_DATA_DIR'] = str(tmp_path / 'data')
    created_cli = subprocess.run([sys.executable, '-m', 'openace.cli', 'create-project', '--title', 'cli-unison'], cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True)
    assert created_cli.returncode == 0, created_cli.stdout + created_cli.stderr
    cli_project_id = json.loads(created_cli.stdout)['id']
    added_track = subprocess.run([sys.executable, '-m', 'openace.cli', 'add-track', cli_project_id, '--name', 'Lead', '--type', 'vocal'], cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True)
    assert added_track.returncode == 0, added_track.stdout + added_track.stderr
    cli_track_id = json.loads(added_track.stdout)['id']
    cli = subprocess.run([sys.executable, '-m', 'openace.cli', 'unison', cli_project_id, 'configure', '--track', cli_track_id, '--enabled', 'true', '--offset-ms', '22', '--spread', '0.7'], cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True)
    assert cli.returncode == 0, cli.stderr + cli.stdout
    assert json.loads(cli.stdout)['unison_offset_ms'] == 22

    monkeypatch.setenv('OPENACE_DATA_DIR', str(tmp_path / 'data'))
    monkeypatch.setattr(mcp_module.store, 'root', tmp_path / 'data' / 'projects')
    payload = json.loads(configure_vocal_unison(cli_project_id, cli_track_id, enabled=True, offset_ms=15, spread=0.5))
    assert payload['unison_enabled'] is True
    added = json.loads(edit_vocal_unison(cli_project_id, cli_track_id, 'add', voice_id='voice-c', reference_voice_path='/tmp/c.wav', gain=0.9))
    assert added['voice_id'] == 'voice-c'
    duplicated = json.loads(edit_vocal_unison(cli_project_id, cli_track_id, 'duplicate', unison_voice_id=added['id']))
    assert duplicated['id'] != added['id'] and duplicated['voice_id'] == 'voice-c'
    deleted = json.loads(edit_vocal_unison(cli_project_id, cli_track_id, 'delete', unison_voice_id=added['id']))
    assert deleted['deleted'] is True
