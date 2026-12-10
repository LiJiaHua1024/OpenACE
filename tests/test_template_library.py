import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from openace.core.models import AudioClip, Project, Track, TrackType, UnisonVoice, VideoClip
from openace.core.project_store import ProjectStore
from openace.core.templates import LocalTemplateLibrary


def write_wav(path: Path, frequency=440.0):
    sr = 22050
    t = np.arange(sr // 2) / sr
    sf.write(str(path), 0.2 * np.sin(2 * np.pi * frequency * t), sr, subtype="PCM_24")
    return path


def make_project(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source = write_wav(tmp_path / "source.wav")
    render = write_wav(tmp_path / "render.wav", 660.0)
    reference = write_wav(tmp_path / "reference.wav", 330.0)
    video = tmp_path / "video.mp4"
    video.write_bytes(b"openace-test-video")
    project = Project(title="Template Source")
    track = Track(name="Audio", type=TrackType.AUDIO, reference_voice_path=str(reference), render_path=str(render))
    track.unison_voices.append(UnisonVoice(reference_voice_path=str(reference)))
    track.clips.append(AudioClip(path=str(source), start_ticks=480, duration_ticks=480, warp_source={"path": str(source), "visible_seconds": 0.5}))
    project.tracks.append(track)
    project.video_track.clip = VideoClip(path=str(video), start_ticks=0, duration_ticks=960, duration_seconds=1.0)
    return project, source, reference


def test_template_save_list_instantiate_independent_assets(tmp_path):
    project, source, reference = make_project(tmp_path)
    store = ProjectStore(tmp_path / "projects")
    library = LocalTemplateLibrary(tmp_path / "templates", tmp_path / "instances")

    metadata = library.save_template(project, "My Template", "  local   template  ", ["pop", "pop", "中文"])
    assert metadata["name"] == "My Template"
    assert metadata["description"] == "local template"
    assert metadata["tags"] == ["pop", "中文"]
    assert metadata["asset_count"] >= 3
    listed = library.list_templates("pop")[0]
    assert listed["id"] == metadata["id"]
    assert "assets" not in listed
    assert library.list_templates("missing") == []

    source.write_bytes(b"corrupt original after save")
    reference.unlink()
    instance = library.instantiate(metadata["id"], store, "Instance Title")
    assert instance.id != project.id
    assert instance.title == "Instance Title"
    assert instance.metadata["template_instance_of"] == metadata["id"]
    clip_path = Path(instance.tracks[0].clips[0].path)
    assert clip_path.is_file()
    assert clip_path != source
    assert instance.tracks[0].clips[0].warp_source["path"] == str(clip_path)
    assert Path(instance.tracks[0].reference_voice_path).is_file()
    assert Path(instance.tracks[0].unison_voices[0].reference_voice_path).is_file()
    assert Path(instance.video_track.clip.path).is_file()
    assert store.get(instance.id).title == "Instance Title"

    # Deleting the template must not affect already instantiated independent assets.
    assert library.delete_template(metadata["id"])
    assert clip_path.is_file()
    assert not library.delete_template(metadata["id"])
    instance_root = clip_path.parent.parent
    library.cleanup_instance_assets(instance.id)
    assert not instance_root.exists()


def test_template_validation_integrity_and_missing_media(tmp_path):
    project, source, _ = make_project(tmp_path)
    store = ProjectStore(tmp_path / "projects")
    library = LocalTemplateLibrary(tmp_path / "templates", tmp_path / "instances")
    with pytest.raises(ValueError, match="name"):
        library.save_template(project, " ")
    with pytest.raises(ValueError, match="description"):
        library.save_template(project, "x", "x" * 501)

    metadata = library.save_template(project, "Integrity")
    asset = tmp_path / "templates" / metadata["id"] / "assets" / metadata["assets"][0]["asset"]
    asset.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="integrity"):
        library.instantiate(metadata["id"], store)
    assert not (tmp_path / "instances").exists() or not any((tmp_path / "instances").iterdir())
    (tmp_path / "templates" / metadata["id"] / "template.json").write_text("not json", encoding="utf-8")
    assert library.delete_template(metadata["id"]), "corrupt templates must remain deletable as the remediation path"

    relative_project = Project(title="Relative")
    relative_project.tracks.append(Track(name="Audio", type=TrackType.AUDIO, clips=[AudioClip(path="relative.wav", start_ticks=0, duration_ticks=1)]))
    with pytest.raises(ValueError, match="absolute durable"):
        library.save_template(relative_project, "Relative")

    source.unlink()
    with pytest.raises(ValueError, match="required project media is missing"):
        library.save_template(project, "Missing")


def test_template_api_cli_and_mcp(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    import openace.server.app as app_module

    store = ProjectStore(tmp_path / "api-projects")
    library = LocalTemplateLibrary(tmp_path / "api-templates", tmp_path / "api-instances")
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "template_library", library)
    client = TestClient(app_module.app)
    project, source, _ = make_project(tmp_path / "api")
    store.save(project)

    before = len(library.list_templates())
    response = client.post(f"/api/projects/{project.id}/templates", json={"name": "API Template", "description": "local", "tags": ["api"], "unknown": True})
    assert response.status_code == 422
    assert len(library.list_templates()) == before
    response = client.post(f"/api/projects/{project.id}/templates", json={"name": "API Template", "description": "local", "tags": ["api"]})
    assert response.status_code == 200, response.text
    metadata = response.json()
    assert metadata["local_only"] is True
    assert client.get("/api/templates", params={"query": "api"}).json()[0]["id"] == metadata["id"]
    response = client.post(f"/api/templates/{metadata['id']}/instantiate", json={"title": "API Instance", "extra": 1})
    assert response.status_code == 422
    response = client.post(f"/api/templates/{metadata['id']}/instantiate", json={"title": "API Instance"})
    assert response.status_code == 200, response.text
    instance = response.json()
    assert instance["id"] != project.id
    assert Path(instance["tracks"][0]["clips"][0]["path"]).is_file()

    # CLI uses the same core library and exposes machine-readable JSON.
    import os
    import subprocess
    import sys
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "cli-data")
    store.create("CLI Source")
    # Reuse the already validated template id only to prove CLI list/instantiate behavior against isolated CLI data.
    cli_library = LocalTemplateLibrary(tmp_path / "cli-data" / "templates", tmp_path / "cli-data" / "template_instances")
    cli_metadata = cli_library.save_template(project, "CLI Template", tags=["cli"])
    listed = subprocess.run([sys.executable, "-m", "openace.cli", "list-templates", "--query", "cli"], cwd=Path(__file__).resolve().parent.parent, env=env, encoding="utf-8", capture_output=True)
    assert listed.returncode == 0, listed.stderr
    assert json.loads(listed.stdout)[0]["id"] == cli_metadata["id"]
    instantiated = subprocess.run([sys.executable, "-m", "openace.cli", "instantiate-template", cli_metadata["id"], "--title", "CLI Instance"], cwd=Path(__file__).resolve().parent.parent, env=env, encoding="utf-8", capture_output=True)
    assert instantiated.returncode == 0, instantiated.stderr
    cli_instance = json.loads(instantiated.stdout)
    assert cli_instance["title"] == "CLI Instance"
    deleted = subprocess.run([sys.executable, "-m", "openace.cli", "delete-template", cli_metadata["id"]], cwd=Path(__file__).resolve().parent.parent, env=env, encoding="utf-8", capture_output=True)
    assert deleted.returncode == 0, deleted.stderr
    assert json.loads(deleted.stdout)["ok"] is True
    assert Path(cli_instance["tracks"][0]["clips"][0]["path"]).is_file()


@pytest.mark.asyncio
async def test_template_mcp_tool(tmp_path):
    pytest.importorskip("mcp")
    import os
    import sys

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "mcp-data")
    params = StdioServerParameters(command=sys.executable, args=["-m", "openace.mcp_server", "--transport", "stdio"], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {"save_project_template", "list_project_templates", "instantiate_project_template", "delete_project_template"}.issubset({tool.name for tool in tools.tools})
            created = await session.call_tool("create_project", {"title": "MCP Template Source"})
            project = json.loads(created.content[0].text)
            saved = await session.call_tool("save_project_template", {"project_id": project["id"], "name": "MCP Template", "description": "local", "tags": "mcp"})
            metadata = json.loads(saved.content[0].text)
            instantiated = await session.call_tool("instantiate_project_template", {"template_id": metadata["id"], "title": "MCP Instance"})
            instance = json.loads(instantiated.content[0].text)
            assert instance["title"] == "MCP Instance"
            assert instance["id"] != project["id"]
            listed = await session.call_tool("list_project_templates", {"query": "mcp"})
            assert json.loads(listed.content[0].text)[0]["id"] == metadata["id"]
