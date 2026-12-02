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


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_instrument_scale_fold_collapses_rows_without_deleting_notes(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8854"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8854"
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "Scale fold QA"}).json()
        track = httpx.post(f"{base}/api/projects/{project['id']}/midi-tracks", json={"name": "Keys"}).json()["track"]
        clip = httpx.post(
            f"{base}/api/projects/{project['id']}/midi-clips",
            json={"track_id": track["id"], "start_ticks": 0, "duration_ticks": 1920, "name": "Theme"},
        ).json()["clip"]

        def state_notes():
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            midi_track = next(item for item in state["tracks"] if item["id"] == track["id"])
            return midi_track["midi_clips"][0]["notes"]

        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.locator(f'[data-track-id="{track["id"]}"]').click()
            page.wait_for_selector(".general-midi-editor", timeout=5000)
            page.wait_for_timeout(350)

            settings = page.locator('.general-midi-editor [aria-label="Scale background settings"]')
            settings.click()
            fold = page.locator('.general-midi-editor input[aria-label="Fold scale rows"]')
            assert fold.is_visible()
            fold.check()
            page.wait_for_timeout(350)
            assert page.evaluate("window.localStorage.getItem('openace_scale_fold')") == "on"

            editor = page.locator(".general-midi-canvas-wrap canvas")
            ebox = editor.bounding_box()
            assert ebox
            # Folded C major rows from C6 are compressed as C,B,A,G,F,E,D,C,B.
            # Row 8 is B4 rather than semitone row C#5/C5 territory.
            x = ebox["x"] + 358
            y = ebox["y"] + 26 + 8 * 12 + 6
            page.mouse.move(x, y)
            page.mouse.down(); page.mouse.up()
            page.mouse.down(); page.mouse.up()
            page.wait_for_timeout(500)
            notes = state_notes()
            assert len(notes) == 1
            assert notes[0]["pitch"] == 71
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(350)
            assert state_notes()[0]["pitch"] == 69  # A4, the next lower visible scale degree

            existing = state_notes()
            existing.extend([
                {"start_ticks": 0, "duration_ticks": 480, "pitch": 72, "velocity": 99},
                {"start_ticks": 0, "duration_ticks": 480, "pitch": 73, "velocity": 99},
            ])
            response = httpx.put(f"{base}/api/projects/{project['id']}/midi-clips/{clip['id']}/notes", json={"notes": existing})
            assert response.status_code == 200, response.text
            page.wait_for_timeout(500)

            def pixel(cx, cy):
                return page.evaluate(
                    """([x, y]) => {
                      const canvas = document.querySelector('.general-midi-canvas-wrap canvas')
                      return Array.from(canvas.getContext('2d').getImageData(x, y, 1, 1).data)
                    }""",
                    [cx, cy],
                )

            def bluish(px):
                return px[2] > 150 and px[1] > px[0]

            # C5 is compressed from unfolded row 12 (center y176) to scale row 7
            # (center y116). C#5 is not a row while folded, but its data survives.
            assert bluish(pixel(100, 116))
            assert not bluish(pixel(100, 176))
            pitches = sorted(note["pitch"] for note in state_notes())
            assert 72 in pitches and 73 in pitches
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "05_instrument_scale_folded.png"), full_page=True)

            settings.click()
            fold = page.locator('.general-midi-editor input[aria-label="Fold scale rows"]')
            assert fold.is_checked()
            fold.uncheck()
            page.wait_for_timeout(350)
            assert page.evaluate("window.localStorage.getItem('openace_scale_fold')") == "off"
            assert bluish(pixel(100, 164))
            assert bluish(pixel(100, 176))
            page.screenshot(path=str(ARTIFACTS / "06_instrument_scale_unfolded.png"), full_page=True)
            assert not errors, errors[:3]
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_vocal_scale_fold_collapses_rows_without_deleting_notes(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8855"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8855"
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "Vocal scale fold QA"}).json()
        track = project["tracks"][0]

        def state_notes():
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            return next(item for item in state["tracks"] if item["id"] == track["id"])["notes"]

        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.locator(f'[data-track-id="{track["id"]}"]').click()
            page.wait_for_selector(".piano-roll-canvas", timeout=5000)
            page.wait_for_timeout(350)

            editor = page.locator(".piano-roll-canvas")
            box = editor.bounding_box()
            assert box
            # Create and leave an out-of-scale C#5 selected before folding. Folded
            # pruning must make sure later keyboard edits cannot mutate it invisibly.
            pre_x = box["x"] + 500
            pre_y = box["y"] + 127
            page.mouse.move(pre_x, pre_y)
            page.mouse.down(); page.mouse.up()
            page.mouse.down(); page.mouse.up()
            page.wait_for_timeout(500)
            page.keyboard.press("Escape")

            page.locator('.piano-roll-shell [aria-label="Scale background settings"]').click()
            fold = page.locator('.piano-roll-shell input[aria-label="Fold scale rows"]')
            assert fold.is_visible()
            fold.check()
            page.wait_for_timeout(350)
            assert page.evaluate("window.localStorage.getItem('openace_scale_fold')") == "on"

            editor = page.locator(".piano-roll-canvas")
            box = editor.bounding_box()
            assert box
            # Vocal defaults to topPitch G5(79), rowHeight 15, ruler 30. In folded
            # C major, row 4 is C5 (center y97.5) instead of chromatic-row math.
            x = box["x"] + 300
            y = box["y"] + 98
            page.mouse.move(x, y)
            page.mouse.down(); page.mouse.up()
            page.mouse.down(); page.mouse.up()
            page.wait_for_timeout(600)
            notes = state_notes()
            assert len(notes) == 2
            created = next(note for note in notes if note["pitch"] == 72)
            assert created["pitch"] == 72
            assert any(note["pitch"] == 73 for note in notes)
            page.keyboard.press("Escape")
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(350)
            notes = state_notes()
            assert sorted(note["pitch"] for note in notes) == [71, 73]

            response = httpx.post(f"{base}/api/projects/{project['id']}/tracks/{track['id']}/notes", json={
                "start_ticks": 0,
                "duration_ticks": 240,
                "pitch": 73,
                "lyric": "啊",
                "velocity": 100,
                "clip_id": notes[0].get("clip_id"),
            })
            assert response.status_code == 200, response.text
            page.wait_for_timeout(500)

            def pixel(cx, cy):
                return page.evaluate(
                    """([x, y]) => {
                      const canvas = document.querySelector('.piano-roll-canvas')
                      return Array.from(canvas.getContext('2d').getImageData(x, y, 1, 1).data)
                    }""",
                    [cx, cy],
                )

            def bright(px):
                return max(px[:3]) > 100

            # B4 is compressed to scale row 5 (center y112.5). Out-of-scale C#5
            # has no row and no velocity bar while folded, but remains in backend.
            assert bright(pixel(300, 113))
            assert not any(bright(pixel(80, yy)) for yy in range(32, 250))
            canvas_height = editor.evaluate("el => el.getBoundingClientRect().height")
            assert not bright(pixel(80, canvas_height - 10))
            assert sorted(note["pitch"] for note in state_notes()) == [71, 73, 73]
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "07_vocal_scale_folded.png"), full_page=True)

            page.locator('.piano-roll-shell [aria-label="Scale background settings"]').click()
            fold = page.locator('.piano-roll-shell input[aria-label="Fold scale rows"]')
            assert fold.is_checked()
            fold.uncheck()
            page.wait_for_timeout(400)
            assert page.evaluate("window.localStorage.getItem('openace_scale_fold')") == "off"
            # Unfolded chromatic rows restore C#5 around y128 and B4 around y158.
            assert bright(pixel(80, 128))
            assert bright(pixel(300, 158))
            assert bright(pixel(80, canvas_height - 10))
            page.screenshot(path=str(ARTIFACTS / "08_vocal_scale_unfolded.png"), full_page=True)
            assert not errors, errors[:3]
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
