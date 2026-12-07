import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import numpy as np
import pytest
import soundfile as sf

from openace.core.models import AudioClip, Project, Track, TrackType
from openace.core.project_store import ProjectStore
from tests.browser_utils import default_browser_executable, open_studio_tab

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts" / "e2e_screenshots" / "music_enhancer_qa"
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


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_music_enhancer_time_selection_browser(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME") or default_browser_executable())
    if not chrome.exists():
        pytest.skip("system Chrome not available")

    data = tmp_path / "data"
    source = tmp_path / "source.wav"
    sr = 48000
    t = np.arange(sr * 4) / sr
    sf.write(str(source), (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), sr)
    project = Project(title="Music Enhancer QA", ppq=480)
    track = project.add_track(Track(name="Source", type=TrackType.ACCOMPANIMENT))
    track.clips.append(AudioClip(path=str(source), start_ticks=0, duration_ticks=3840, label="Source clip"))
    store = ProjectStore(data / "projects")
    store.save(project)

    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(data)
    env["OPENACE_PORT"] = "8839"
    env["OPENACE_CI_SYNTH_FIXTURE"] = "1"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8839"
    try:
        wait_health(base)
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(base + "/?qa=music-enhancer", wait_until="networkidle")
            page.wait_for_timeout(900)
            box = page.locator(".arrangement-view canvas").bounding_box()
            assert box

            page.mouse.click(box["x"] + x_for_tick(960), box["y"] + 35)
            page.wait_for_timeout(250)
            page.keyboard.down("Alt")
            page.mouse.move(box["x"] + x_for_tick(960), box["y"] + 41)
            page.mouse.down()
            page.mouse.move(box["x"] + x_for_tick(1920), box["y"] + 41, steps=8)
            page.mouse.up()
            page.keyboard.up("Alt")
            page.wait_for_timeout(250)

            open_studio_tab(page, "ai")
            assert "enhance selection: 1.00–2.00s" in page.locator(".enhance-selection-source").inner_text()
            page.locator(".enhance-style-input").fill("orchestral cinematic enhancement")
            page.locator(".enhance-lyrics-input").fill("shine through the night")
            page.locator(".enhance-consistency-slider").fill("0.4")
            button = page.locator(".music-enhance-button")
            assert button.is_enabled()
            button.click()

            deadline = time.time() + 8
            generated = None
            job = None
            while time.time() < deadline:
                saved = httpx.get(f"{base}/api/projects/{project.id}").json()
                generated = next((clip for item in saved["tracks"] for clip in item.get("clips", []) if clip.get("created_by_job_id")), None)
                if generated:
                    jobs = httpx.get(f"{base}/api/jobs").json()
                    job = next((item for item in jobs if item["id"] == generated["created_by_job_id"] and item.get("output_path")), None)
                    if job:
                        break
                time.sleep(0.15)
            assert generated is not None
            assert job is not None
            assert generated["start_ticks"] == 960
            assert generated["duration_ticks"] == 960
            assert generated["label"] == "Enhanced selection"
            assert job["mode"] == "music_enhance"
            assert job["start_s"] == pytest.approx(1.0)
            assert job["end_s"] == pytest.approx(2.0)
            assert job["source_start_s"] == pytest.approx(0.0)
            assert job["source_end_s"] == pytest.approx(1.0)
            assert job["cover_strength"] == pytest.approx(0.4)
            assert job["lyrics"] == "shine through the night"
            mixture, mixture_sr = sf.read(job["source_audio"], always_2d=True)
            assert mixture_sr == 48000
            assert len(mixture) == 48000
            assert np.max(np.abs(mixture)) > 0.1
            output, output_sr = sf.read(job["output_path"])
            assert output_sr == 48000
            assert len(output) == 48000
            assert np.max(np.abs(output)) > 0.01

            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "01_music_enhancer_selection.png"), full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
            assert errors == []
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
