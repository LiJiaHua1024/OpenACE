import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts/e2e_screenshots/midi_input_routing_qa"


def wait_health(base: str):
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/api/health", timeout=0.5).status_code == 200:
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_midi_input_device_channel_routing_and_recording(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env["OPENACE_PORT"] = str(port)
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "MIDI Routing QA"}).json()
        project_id = project["id"]
        track_id = project["tracks"][0]["id"]
        httpx.post(f"{base}/api/projects/{project_id}/tracks/{track_id}/notes", json={"start_ticks": 9600, "duration_ticks": 240, "pitch": 60, "lyric": "", "velocity": 90}).raise_for_status()
        # The generic track patch atom validates and persists the same routing used by UI/CLI/MCP.
        patched = httpx.patch(f"{base}/api/projects/{project_id}/tracks/{track_id}", json={"midi_input_channel": 2})
        assert patched.status_code == 200
        assert httpx.patch(f"{base}/api/projects/{project_id}/tracks/{track_id}", json={"midi_input_channel": 16}).status_code == 422

        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            console_errors = []
            failed_responses = []
            page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
            page.on("response", lambda response: failed_responses.append(f"{response.status} {response.url}") if response.status >= 400 else None)
            page.add_init_script("""
              class FakeMidiInput {
                constructor(id, name) { this.id = id; this.name = name; this.onmidimessage = null }
                send(data) { if (this.onmidimessage) this.onmidimessage({ data: new Uint8Array(data) }) }
              }
              const inputs = new Map()
              for (const [id, name] of [['dev-a','Controller A'],['dev-b','Controller B']]) inputs.set(id, new FakeMidiInput(id, name))
              const access = { inputs, onstatechange: null }
              Object.defineProperty(window, '__fakeMidi', { value: {
                inputs,
                send(id, data) { inputs.get(id)?.send(data) },
                add(id, name) { inputs.set(id, new FakeMidiInput(id, name)); access.onstatechange?.() },
                remove(id) { inputs.delete(id); access.onstatechange?.() },
              }})
              Object.defineProperty(navigator, 'requestMIDIAccess', { configurable: true, value: async () => access })
            """)
            page.goto(base + "?midiroutingqa=1", wait_until="networkidle")
            page.wait_for_selector(".track-card")
            if page.locator(".mixer-panel").count() == 0:
                page.locator(".mixer-toggle").click()
            page.wait_for_selector(".mixer-panel")

            device_select = page.get_by_label("Vocal MIDI input device")
            channel_select = page.get_by_label("Vocal MIDI input channel")
            device_select.wait_for()
            assert "Controller A" in device_select.inner_text()
            assert "Controller B" in device_select.inner_text()
            assert channel_select.input_value() == "2"  # patched before load; zero-based Ch 3
            device_select.select_option(value="dev-a")
            page.wait_for_timeout(900)
            saved = httpx.get(f"{base}/api/projects/{project_id}").json()
            track = saved["tracks"][0]
            assert track["midi_input_device_id"] == "dev-a"
            assert track["midi_input_device_name"] == "Controller A"
            assert track["midi_input_channel"] == 2
            page.screenshot(path=str(ARTIFACTS / "01_midi_input_routing.png"))

            # Undo/redo are real project operations even when initiated from the toolbar.
            page.locator('button[title="Undo Ctrl+Z"]').click()
            page.wait_for_timeout(500)
            assert httpx.get(f"{base}/api/projects/{project_id}").json()["tracks"][0]["midi_input_device_id"] is None
            page.locator('button[title^="Redo"]').click()
            page.wait_for_timeout(700)
            assert httpx.get(f"{base}/api/projects/{project_id}").json()["tracks"][0]["midi_input_device_id"] == "dev-a"

            # Hotplug is reflected without a reload.
            page.evaluate("window.__fakeMidi.add('dev-c','Controller C')")
            page.wait_for_timeout(250)
            assert "Controller C" in device_select.inner_text()

            # Exact device+channel filtering: wrong device/channel events are ignored; dev-a/channel-3 records.
            page.locator(".record-toggle").click()
            page.wait_for_timeout(350)
            assert "MIDI" in page.locator(".record-toggle").inner_text()
            page.evaluate("window.__fakeMidi.send('dev-b',[0x92,60,100])")
            page.wait_for_timeout(40)
            page.evaluate("window.__fakeMidi.send('dev-b',[0x82,60,0])")
            page.evaluate("window.__fakeMidi.send('dev-a',[0x91,62,100])")
            page.wait_for_timeout(40)
            page.evaluate("window.__fakeMidi.send('dev-a',[0x81,62,0])")
            page.evaluate("window.__fakeMidi.send('dev-a',[0x92,64,101])")
            page.wait_for_timeout(180)
            page.evaluate("window.__fakeMidi.send('dev-a',[0x82,64,0])")
            page.wait_for_timeout(120)
            page.keyboard.press(" ")
            page.wait_for_timeout(1200)
            saved = httpx.get(f"{base}/api/projects/{project_id}").json()
            notes = saved["tracks"][0]["notes"] + (saved["tracks"][1]["notes"] if len(saved["tracks"]) > 1 else [])
            recorded = [note for note in notes if note["start_ticks"] < 9600]
            assert len(recorded) == 1
            assert recorded[0]["pitch"] == 64
            assert recorded[0]["velocity"] == 101
            assert recorded[0]["duration_ticks"] >= 40
            page.screenshot(path=str(ARTIFACTS / "02_filtered_midi_recording.png"))

            # A disconnected selected device remains visible as unavailable and persists across reload.
            page.evaluate("window.__fakeMidi.remove('dev-a')")
            page.wait_for_timeout(250)
            assert "Unavailable: Controller A" in device_select.inner_text()
            page.reload(wait_until="networkidle")
            if page.locator(".mixer-panel").count() == 0:
                page.locator(".mixer-toggle").click()
            page.wait_for_selector(".mixer-panel")
            page.evaluate("window.__fakeMidi.remove('dev-a')")
            page.wait_for_timeout(250)
            device_select = page.get_by_label("Vocal MIDI input device")
            assert "Unavailable: Controller A" in device_select.inner_text()
            assert device_select.input_value() == "dev-a"
            assert page.get_by_label("Vocal MIDI input channel").input_value() == "2"

            page.set_viewport_size({"width": 980, "height": 760})
            page.wait_for_timeout(250)
            overflow = page.evaluate("""() => {
              const panel = document.querySelector('.mixer-panel')
              const rows = [...document.querySelectorAll('.mixer-input-row.midi-input')].map(el => [el.clientWidth, el.scrollWidth])
              return { panel: [panel.clientWidth, panel.scrollWidth], rows }
            }""")
            assert overflow["panel"][0] == overflow["panel"][1]
            assert all(client == scroll for client, scroll in overflow["rows"])
            page.screenshot(path=str(ARTIFACTS / "03_unavailable_narrow_layout.png"))

            assert console_errors == []
            assert failed_responses == []
            (ARTIFACTS / "results.json").write_text(json.dumps({
                "passed": True,
                "project_id": project_id,
                "recorded_pitch": recorded[0]["pitch"],
                "recorded_velocity": recorded[0]["velocity"],
                "console_errors": console_errors,
                "failed_responses": failed_responses,
            }, indent=2), encoding="utf-8")
            browser.close()
    finally:
        server.kill()
        server.wait(timeout=5)
