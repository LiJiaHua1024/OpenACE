import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from openace.core.models import MidiClip, MidiNote, Note, Project, Track, TrackType
from openace.core.project_store import ProjectStore

ROOT = Path(__file__).resolve().parent.parent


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
def test_clip_editor_hide_persist_and_doubleclick_reopen(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")

    project = Project(title="Clip Editor Structure")
    vocal = Track(name="Lead", type=TrackType.VOCAL)
    vocal.notes.append(Note(start_ticks=0, duration_ticks=480, pitch=60, lyric="Hel"))
    project.add_track(vocal)
    midi = Track(name="Keys", type=TrackType.MIDI)
    midi.midi_clips.append(MidiClip(name="Keys clip", start_ticks=0, duration_ticks=960, notes=[MidiNote(start_ticks=0, duration_ticks=480, pitch=60)]))
    project.add_track(midi)
    store = ProjectStore(tmp_path / "data" / "projects")
    store.save(project)

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8817"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8817"
    try:
        wait_health(base)
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".piano-roll-shell", timeout=8000)
            initial_height = page.locator(".arrangement-view").evaluate("el => el.getBoundingClientRect().height")
            assert initial_height < 180

            page.locator(".editor-visibility-toggle").click()
            page.wait_for_timeout(350)
            assert page.locator(".piano-roll-shell").count() == 0
            hidden_height = page.locator(".arrangement-view").evaluate("el => el.getBoundingClientRect().height")
            assert hidden_height > initial_height + 250
            assert page.evaluate("localStorage.getItem('openace_clip_editor')") == "hidden"

            page.reload(wait_until="networkidle")
            page.wait_for_timeout(700)
            assert page.locator(".piano-roll-shell").count() == 0
            assert page.locator(".arrangement-view").evaluate("el => el.getBoundingClientRect().height") > initial_height + 250

            arrangement = page.locator(".arrangement-content canvas")
            box = arrangement.bounding_box()
            assert box
            # First lane vocal pseudo-clip: double-click reopens the documented Clip Editor.
            page.mouse.dblclick(box["x"] + 100, box["y"] + 24 + 17)
            page.wait_for_selector(".piano-roll-shell", timeout=5000)
            assert page.locator(".automation-panel").count() == 1

            page.locator(".editor-visibility-toggle").click()
            page.wait_for_timeout(350)
            assert page.locator(".piano-roll-shell").count() == 0
            box = arrangement.bounding_box()
            assert box
            # Second lane existing MIDI clip reopens the General MIDI editor rather than vocal automation.
            page.mouse.dblclick(box["x"] + 100, box["y"] + 24 + 34 + 17)
            page.wait_for_selector(".general-midi-editor", timeout=5000)
            assert page.locator(".automation-panel").count() == 0
            assert not errors, errors[:3]
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
