import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts/e2e_screenshots/scale_chord_background_qa"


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
def test_scale_and_chord_backgrounds_are_real_and_persistent(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8847"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8847"
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "Scale background QA"}).json()
        track = httpx.post(f"{base}/api/projects/{project['id']}/midi-tracks", json={"name": "Keys"}).json()["track"]
        httpx.post(f"{base}/api/projects/{project['id']}/midi-clips", json={"track_id": track["id"], "start_ticks": 0, "duration_ticks": 1920, "name": "Theme"})
        response = httpx.post(f"{base}/api/projects/{project['id']}/chord-track/clips", json={"start_ticks": 0})
        assert response.status_code == 200, response.text

        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(700)
            page.locator(f'[data-track-id="{track["id"]}"]').click()
            page.wait_for_selector(".general-midi-editor", timeout=5000)
            page.wait_for_timeout(350)

            def pixel(selector, x, y):
                return page.evaluate(
                    """([selector, x, y]) => {
                      const canvas = document.querySelector(selector)
                      return Array.from(canvas.getContext('2d').getImageData(x, y, 1, 1).data)
                    }""",
                    [selector, x, y],
                )

            gm = ".general-midi-canvas-wrap canvas"
            # General MIDI uses topPitch 84, rowHeight 12, ruler 26. C5/D5/C#5 centers:
            c5 = (120, 176)
            d5 = (120, 152)
            csharp5 = (120, 164)
            c_before = pixel(gm, *c5)
            csharp_before = pixel(gm, *csharp5)
            page.locator('.general-midi-editor [aria-label="Scale background"]').click()
            page.wait_for_timeout(300)
            c_scale = pixel(gm, *c5)
            csharp_scale = pixel(gm, *csharp5)
            assert c_scale != c_before
            assert csharp_scale == csharp_before
            d_scale = pixel(gm, *d5)

            page.locator('.general-midi-editor [aria-label="Scale background settings"]').click()
            page.locator('.general-midi-editor select[aria-label="Scale mode"]').select_option("chord")
            page.wait_for_timeout(300)
            d_chord = pixel(gm, *d5)
            assert d_chord != d_scale
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "01_general_midi_chord_background.png"), full_page=True)

            page.reload(wait_until="networkidle")
            page.wait_for_timeout(800)
            page.locator(f'[data-track-id="{track["id"]}"]').click()
            page.wait_for_selector(".general-midi-editor", timeout=5000)
            page.wait_for_timeout(350)
            assert pixel(gm, *d5) == d_chord

            # The same truthful background control exists in the vocal piano roll rather
            # than remaining a dead Scale selector. Vocal uses topPitch 79/rowHeight 15.
            page.locator('.track-card').first.click()
            page.wait_for_selector(".piano-roll-canvas", timeout=5000)
            page.wait_for_timeout(350)
            vocal = ".piano-roll-canvas"
            vocal_c5 = (120, 142)
            page.locator('.piano-roll-shell [aria-label="Scale background"]').click()
            page.wait_for_timeout(250)
            vocal_off = pixel(vocal, *vocal_c5)
            page.locator('.piano-roll-shell [aria-label="Scale background"]').click()
            page.wait_for_timeout(250)
            vocal_on = pixel(vocal, *vocal_c5)
            assert vocal_on != vocal_off
            page.screenshot(path=str(ARTIFACTS / "02_vocal_chord_background.png"), full_page=True)

            page.set_viewport_size({"width": 1100, "height": 800})
            page.wait_for_timeout(350)
            assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
            vocal_toolbar_height = page.locator(".piano-roll-shell .editor-toolbar").evaluate("el => el.getBoundingClientRect().height")
            assert vocal_toolbar_height <= 92
            page.screenshot(path=str(ARTIFACTS / "03_narrow_1100.png"), full_page=True)

            page.locator(f'[data-track-id="{track["id"]}"]').click()
            page.wait_for_selector(".general-midi-editor", timeout=5000)
            page.wait_for_timeout(350)
            assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
            gm_toolbar_height = page.locator(".general-midi-toolbar").evaluate("el => el.getBoundingClientRect().height")
            assert gm_toolbar_height <= 92
            page.screenshot(path=str(ARTIFACTS / "04_narrow_general_midi_1100.png"), full_page=True)
            assert not errors, errors[:3]
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
