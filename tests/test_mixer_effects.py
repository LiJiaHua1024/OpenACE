import zipfile

import numpy as np
import pytest
import soundfile as sf

from openace.core.effects import apply_effect_chain
from openace.core.models import AudioClip, EQ3Band, EQ3Settings, EffectInstance, Project, Track, TrackType
from openace.exporters.master import export_master_wav, export_stems_zip


def sine(path, frequency, sr=24000, seconds=1.0, amplitude=0.1):
    t = np.arange(int(sr * seconds)) / sr
    data = (np.sin(2 * np.pi * frequency * t) * amplitude).astype(np.float32)
    sf.write(path, np.column_stack([data, data]), sr)


def test_eq3_mid_peaking_has_quantitative_center_boost_and_bypass_semantics():
    sr = 24000
    t = np.arange(sr) / sr
    data = (np.sin(2 * np.pi * 1000 * t) * 0.1).astype(np.float32)[:, None]
    effect = EffectInstance(eq3=EQ3Settings(mid=EQ3Band(frequency_hz=1000, gain_db=12.0, q=1.0)))
    processed = apply_effect_chain(data, sr, [effect])
    steady = slice(sr // 10, sr)
    ratio = float(np.sqrt(np.mean(processed[steady] ** 2)) / np.sqrt(np.mean(data[steady] ** 2)))
    assert ratio == pytest.approx(3.981, rel=0.025)

    effect.bypassed = True
    bypassed = apply_effect_chain(data, sr, [effect])
    assert np.allclose(bypassed, data, atol=1e-6)
    effect.bypassed = False
    effect.active = False
    deactivated = apply_effect_chain(data, sr, [effect])
    assert np.allclose(deactivated, data, atol=1e-6)


def test_eq3_shelves_shape_low_and_high_frequency_energy():
    sr = 24000
    t = np.arange(sr) / sr
    low_tone = (np.sin(2 * np.pi * 100 * t) * 0.1).astype(np.float32)[:, None]
    high_tone = (np.sin(2 * np.pi * 8000 * t) * 0.1).astype(np.float32)[:, None]
    effect = EffectInstance(eq3=EQ3Settings(
        low=EQ3Band(frequency_hz=200, gain_db=12.0),
        high=EQ3Band(frequency_hz=6000, gain_db=-12.0),
    ))
    low_processed = apply_effect_chain(low_tone, sr, [effect])
    high_processed = apply_effect_chain(high_tone, sr, [effect])
    steady = slice(sr // 4, sr)
    low_ratio = float(np.sqrt(np.mean(low_processed[steady] ** 2)) / np.sqrt(np.mean(low_tone[steady] ** 2)))
    high_ratio = float(np.sqrt(np.mean(high_processed[steady] ** 2)) / np.sqrt(np.mean(high_tone[steady] ** 2)))
    assert low_ratio > 2.5
    assert high_ratio < 0.35


def test_eq3_band_validation_is_bounded():
    with pytest.raises(ValueError, match="20–20000"):
        EQ3Band(frequency_hz=10)
    with pytest.raises(ValueError, match="±24"):
        EQ3Band(frequency_hz=1000, gain_db=25)
    with pytest.raises(ValueError, match="0.1–18"):
        EQ3Band(frequency_hz=1000, q=20)


def test_track_eq3_is_exported_in_stems_and_master_eq_in_master_only(tmp_path, monkeypatch):
    sr = 24000
    source = tmp_path / "tone.wav"
    sine(source, 1000, sr)
    project = Project(title="FX", bpm=120)
    track = project.add_track(Track(name="Lead", type=TrackType.VOCAL, volume=1.0))
    track.clips.append(AudioClip(path=str(source), start_ticks=0, duration_ticks=960))
    track.effects.append(EffectInstance(eq3=EQ3Settings(mid=EQ3Band(frequency_hz=1000, gain_db=12.0, q=1.0))))

    output = tmp_path / "fx-stems.zip"
    export_stems_zip(project, output, sample_rate=sr)
    extract = tmp_path / "fx-extract"
    with zipfile.ZipFile(output) as archive:
        archive.extractall(extract)
    stem, stem_sr = sf.read(extract / "01_Lead.wav", always_2d=True)
    assert stem_sr == sr
    steady = slice(sr // 10, sr)
    assert float(np.sqrt(np.mean(stem[steady] ** 2))) == pytest.approx(0.1 / np.sqrt(2) * 3.981, rel=0.04)

    captured = {}
    def capture(samples, output_path, sample_rate):
        captured["samples"] = samples.copy()
        return output_path
    monkeypatch.setattr("openace.exporters.master.write_standards_compliant_master", capture)
    export_master_wav(project, tmp_path / "fx-master.wav", sample_rate=sr)
    mastered = captured["samples"]
    assert float(np.sqrt(np.mean(mastered[steady] ** 2))) == pytest.approx(0.1 / np.sqrt(2) * 3.981, rel=0.04)

    project.master_effects.append(EffectInstance(eq3=EQ3Settings(mid=EQ3Band(frequency_hz=1000, gain_db=-12.0, q=1.0))))
    captured.clear()
    export_master_wav(project, tmp_path / "fx-master-cut.wav", sample_rate=sr)
    mastered_cut = captured["samples"]
    # +12dB track EQ followed by -12dB master EQ approximately restores the original steady-state level.
    assert float(np.sqrt(np.mean(mastered_cut[steady] ** 2))) == pytest.approx(0.1 / np.sqrt(2), rel=0.08)


def test_effect_http_cli_and_mcp_atoms(tmp_path, monkeypatch):
    import json
    import os
    import subprocess
    import sys

    from fastapi.testclient import TestClient
    import openace.server.app as app_module
    import openace.mcp_server as mcp_server
    from openace.core.project_store import ProjectStore

    store = ProjectStore(tmp_path / "http-projects")
    monkeypatch.setattr(app_module, "store", store)
    project = store.create("FX HTTP")
    track = project.tracks[0]
    client = TestClient(app_module.app)
    response = client.post(f"/api/projects/{project.id}/tracks/{track.id}/effects", json={"type": "eq3"})
    assert response.status_code == 200, response.text
    effect = response.json()
    patch = client.patch(f"/api/projects/{project.id}/tracks/{track.id}/effects/{effect['id']}", json={"mid": {"gain_db": 9.5, "frequency_hz": 1400, "q": 2.0}, "bypassed": True})
    assert patch.status_code == 200, patch.text
    assert patch.json()["eq3"]["mid"]["gain_db"] == 9.5
    assert patch.json()["bypassed"] is True
    invalid = client.patch(f"/api/projects/{project.id}/tracks/{track.id}/effects/{effect['id']}", json={"mid": {"gain_db": 99}})
    assert invalid.status_code == 422
    deleted = client.delete(f"/api/projects/{project.id}/tracks/{track.id}/effects/{effect['id']}")
    assert deleted.status_code == 200

    master = client.post(f"/api/projects/{project.id}/master-effects", json={"type": "eq3"})
    assert master.status_code == 200, master.text
    assert store.get(project.id).master_effects[0].type == "eq3"

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "cli-data")
    env["OPENACE_CI_SYNTH_FIXTURE"] = "1"
    def cli(*args):
        result = subprocess.run([sys.executable, "-m", "openace.cli", *args], cwd=os.getcwd(), env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert result.returncode == 0, result.stderr + result.stdout
        return json.loads(result.stdout)
    cli_project = cli("create-project", "--title", "FX CLI")
    cli_track = cli("add-track", cli_project["id"], "--name", "FX track")
    cli_effect = cli("add-effect", cli_project["id"], cli_track["id"])
    updated = cli("update-effect", cli_project["id"], cli_track["id"], cli_effect["id"], '{"mid":{"gain_db":6},"active":true}')
    assert updated["eq3"]["mid"]["gain_db"] == 6
    removed = cli("delete-effect", cli_project["id"], cli_track["id"], cli_effect["id"])
    assert removed["deleted"] is True

    mcp_store = ProjectStore(tmp_path / "mcp-projects")
    monkeypatch.setattr(mcp_server, "store", mcp_store)
    monkeypatch.setattr(mcp_server, "DATA", tmp_path / "mcp-data")
    mcp_project = mcp_store.create("FX MCP")
    added = json.loads(mcp_server.add_effect(mcp_project.id, "master"))
    patched = json.loads(mcp_server.update_effect(mcp_project.id, "master", added["id"], {"high": {"gain_db": -3}}))
    assert patched["eq3"]["high"]["gain_db"] == -3
    assert json.loads(mcp_server.delete_effect(mcp_project.id, "master", added["id"]))["deleted"] is True
