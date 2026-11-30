import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts/e2e_screenshots/ai_instrument_qa"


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
def test_ai_instrument_track_browser_foundation(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8813"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8813"
    try:
        wait_health(base)
        catalog = httpx.get(f"{base}/api/instruments").json()
        assert catalog["backend"] == "midi-ddsp"
        assert "not ACE Studio proprietary" in catalog["truth_boundary"]
        project = httpx.post(f"{base}/api/projects", json={"title": "AI Instrument QA"}).json()
        track = httpx.post(f"{base}/api/projects/{project['id']}/ai-instrument-tracks", json={"instrument_name": "violin", "name": "Solo violin"}).json()["track"]
        assert track["type"] == "ai_instrument"
        clip = httpx.post(f"{base}/api/projects/{project['id']}/midi-clips", json={"track_id": track["id"], "start_ticks": 0, "duration_ticks": 1920, "name": "Theme"}).json()["clip"]
        response = httpx.put(f"{base}/api/projects/{project['id']}/midi-clips/{clip['id']}/notes", json={"notes": [
            {"start_ticks": 0, "duration_ticks": 480, "pitch": 69, "velocity": 100},
            {"start_ticks": 480, "duration_ticks": 480, "pitch": 72, "velocity": 96},
        ]})
        assert response.status_code == 200, response.text
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(700)
            page.locator("[data-track-id]").nth(1).click()
            page.wait_for_timeout(400)
            metrics = page.evaluate("""(() => ({
              text: document.body.innerText,
              renderButtons: Array.from(document.querySelectorAll('.render-button')).map(el => ({text: el.textContent, disabled: el.disabled})),
              selectValue: document.querySelector('.track-context-section select')?.value || '',
              editorTitle: document.querySelector('.midi-editor-title')?.textContent || '',
              truth: document.querySelector('.midi-editor-truth')?.textContent || '',
              horizontalOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            }))()""")
            assert metrics["selectValue"] == "violin"
            assert "AI instrument" in metrics["editorTitle"]
            assert "MIDI-DDSP monophonic open render" in metrics["truth"]
            assert "not ACE Studio proprietary" in metrics["text"]
            assert metrics["renderButtons"] == [{"text": "Render instrument", "disabled": False}]
            assert metrics["horizontalOverflow"] == 0
            overlap = httpx.put(f"{base}/api/projects/{project['id']}/midi-clips/{clip['id']}/notes", json={"notes": [
                {"start_ticks": 0, "duration_ticks": 960, "pitch": 69, "velocity": 100},
                {"start_ticks": 480, "duration_ticks": 480, "pitch": 72, "velocity": 96},
            ]})
            assert overlap.status_code == 200, overlap.text
            rejected = httpx.post(f"{base}/api/projects/{project['id']}/render/instrument", json={"track_id": track["id"]})
            assert rejected.status_code == 422
            assert "monophonic" in rejected.text and "overlapping" in rejected.text
            page.wait_for_timeout(700)
            warning = page.locator(".midi-editor-truth").inner_text()
            assert "Overlapping notes" in warning
            assert "render will fail" in warning
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "ai_instrument_context.png"), full_page=True)
            assert errors == []
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
