import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from openace.core.models import Note, Project, Track, TrackType
from openace.core.project_store import ProjectStore

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts/e2e_screenshots/vocal_arrangement_range_qa"
PPQ = 480
PX_PER_BEAT = 112
LABEL_WIDTH = 64


def wait_health(base: str):
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/api/health", timeout=0.5).status_code == 200:
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def x_for_tick(ticks: int) -> float:
    return LABEL_WIDTH + (ticks / PPQ) * PX_PER_BEAT


def wait_saved(base: str, project_id: str, predicate, timeout=5):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = httpx.get(f"{base}/api/projects/{project_id}").json()
        if predicate(last):
            return last
        time.sleep(0.12)
    raise AssertionError(f"timed out waiting for project state: {last['tracks'][0]['notes'] if last else None}")


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_vocal_arrangement_range_copy_paste_split_delete_browser(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")

    data = tmp_path / "data"
    project = Project(title="Vocal Range QA", ppq=PPQ)
    vocal = Track(name="Lead Vocal", type=TrackType.VOCAL)
    vocal.notes = [
        Note(start_ticks=240, duration_ticks=960, pitch=60, lyric="你"),
        Note(start_ticks=1200, duration_ticks=480, pitch=62, lyric="好"),
    ]
    project.tracks.append(vocal)
    store = ProjectStore(data / "projects")
    store.save(project)

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(data)
    env["OPENACE_PORT"] = "8831"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8831"
    try:
        wait_health(base)
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(f"{base}/?qa=vocal-range", wait_until="networkidle")
            page.wait_for_timeout(900)
            box = page.locator(".arrangement-view canvas").bounding_box()
            assert box

            def select_range():
                page.mouse.move(box["x"] + x_for_tick(0) + 3, box["y"] + 54)
                page.mouse.down()
                page.mouse.move(box["x"] + x_for_tick(960), box["y"] + 30, steps=8)
                page.mouse.up()
                page.wait_for_timeout(220)

            def notes_state(saved):
                return [(n["start_ticks"], n["duration_ticks"], n["lyric"]) for n in saved["tracks"][0]["notes"]]

            select_range()
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "01_vocal_range_selection.png"), full_page=True)

            # Copy the partial vocal range. Pasting into its source range is an
            # explicit overlap failure rather than destructive lyric trimming.
            page.mouse.click(box["x"] + x_for_tick(480), box["y"] + 41, button="right")
            page.get_by_role("button", name="Copy selected part").click()
            page.wait_for_timeout(350)
            page.mouse.click(box["x"] + x_for_tick(480), box["y"] + 41, button="right")
            paste_button = page.get_by_role("button", name="Paste vocal notes at cursor")
            assert paste_button.is_enabled()
            paste_button.click()
            page.wait_for_selector(".audio-tool-toast", timeout=3000)
            assert "overlaps existing notes" in page.locator(".audio-tool-toast").inner_text()
            page.keyboard.press("Escape")

            # Paste the copied fragment into empty space; expressive continuation
            # semantics preserve the source syllable when the range starts exactly
            # on the note boundary; interior cuts become `-` continuations instead of
            # fabricating independent lyrics.
            page.mouse.click(box["x"] + x_for_tick(1920), box["y"] + 41, button="right")
            page.get_by_role("button", name="Paste vocal notes at cursor").click()
            wait_saved(base, project.id, lambda saved: any(n["start_ticks"] == 1920 and n["duration_ticks"] == 720 and n["lyric"] == "你" for n in saved["tracks"][0]["notes"]))
            page.screenshot(path=str(ARTIFACTS / "02_vocal_range_pasted.png"), full_page=True)

            # Undo restores the two original notes as one arrangement transaction.
            page.keyboard.press("Control+z")
            wait_saved(base, project.id, lambda saved: len(saved["tracks"][0]["notes"]) == 2)

            # Splitting the same range isolates the selected part using the real
            # sustained-vowel/phoneme splitter rather than naive lyric duplication.
            select_range()
            page.mouse.click(box["x"] + x_for_tick(480), box["y"] + 41, button="right")
            page.get_by_role("button", name="Split out selected part").click()
            wait_saved(base, project.id, lambda saved: len(saved["tracks"][0]["notes"]) == 3)
            saved = httpx.get(f"{base}/api/projects/{project.id}").json()
            assert notes_state(saved) == [(240, 720, "你"), (960, 240, "-"), (1200, 480, "好")]
            page.keyboard.press("Control+z")
            wait_saved(base, project.id, lambda saved: len(saved["tracks"][0]["notes"]) == 2)

            # Deleting the selected range removes the covered portion and keeps
            # the right-hand continuation truthful.
            select_range()
            page.mouse.click(box["x"] + x_for_tick(480), box["y"] + 41, button="right")
            page.get_by_role("button", name="Delete selected part").click()
            wait_saved(base, project.id, lambda saved: notes_state(saved) == [(960, 240, "-"), (1200, 480, "好")])
            page.screenshot(path=str(ARTIFACTS / "03_vocal_range_deleted.png"), full_page=True)

            unexpected_errors = [error for error in errors if "422 (Unprocessable Entity)" not in error]
            assert not unexpected_errors, unexpected_errors
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=4)
        except subprocess.TimeoutExpired:
            server.kill()
