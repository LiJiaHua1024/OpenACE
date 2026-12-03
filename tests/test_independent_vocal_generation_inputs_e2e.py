import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import numpy as np
import pytest
import soundfile as sf

from openace.core.audio import read_audio

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts" / "e2e_screenshots" / "independent_vocal_generation_qa"


def wait_health(base: str, timeout: float = 10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/api/health", timeout=0.5).status_code == 200:
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("test server did not become healthy")


def wait_job(base: str, job_id: str, timeout: float = 12.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = httpx.get(f"{base}/api/jobs/{job_id}", timeout=3.0).json()
        if job["status"] in {"completed", "failed", "canceled"}:
            return job
        time.sleep(0.12)
    raise AssertionError("job did not finish")


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_vocal2bgm_ui_uses_independent_clips_after_disable_without_rerender(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8881"
    env["OPENACE_CI_SYNTH_FIXTURE"] = "1"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8881"
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "Independent Vocal2BGM QA"}).json()
        track = project["tracks"][0]
        for payload in [
            {"start_ticks": 0, "duration_ticks": 480, "pitch": 60, "lyric": "你", "velocity": 90},
            {"start_ticks": 2880, "duration_ticks": 480, "pitch": 67, "lyric": "呀", "velocity": 90},
        ]:
            response = httpx.post(f"{base}/api/projects/{project['id']}/tracks/{track['id']}/notes", json=payload)
            assert response.status_code == 200, response.text
        render_job = httpx.post(f"{base}/api/projects/{project['id']}/render/vocal", json={"track_id": track["id"]}).json()
        assert wait_job(base, render_job["id"])["status"] == "completed"
        state = httpx.get(f"{base}/api/projects/{project['id']}").json()
        track_state = state["tracks"][0]
        second = track_state["vocal_clips"][1]
        response = httpx.post(f"{base}/api/projects/{project['id']}/tracks/{track['id']}/vocal-clips/{second['id']}/disabled", json={"disabled": True})
        assert response.status_code == 200, response.text
        assembled, assembled_sr = read_audio(Path(track_state["render_path"]))
        sf.write(track_state["render_path"], np.zeros_like(assembled), assembled_sr, subtype="PCM_24")

        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1320, "height": 860})
            errors = []
            failed_requests = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.on("requestfailed", lambda request: failed_requests.append(request.url) if "/api/events" not in request.url and "/renders/" not in request.url else None)
            page.goto(base + "/?task325=independent-bgm", wait_until="networkidle")
            button = page.get_by_role("button", name="Vocal2BGM")
            button.wait_for(timeout=5000)
            assert button.is_enabled()
            assert "fresh independent vocal clips" in page.locator(".vocal2bgm-source").inner_text()
            before_jobs = httpx.get(f"{base}/api/jobs").json()
            button.click()
            deadline = time.time() + 8
            bgm_job = None
            while time.time() < deadline:
                jobs = httpx.get(f"{base}/api/jobs").json()
                bgm_job = next((job for job in jobs if job["mode"] == "vocal2bgm" and job["id"] not in {item["id"] for item in before_jobs}), None)
                if bgm_job and bgm_job["status"] in {"completed", "failed", "canceled"}:
                    break
                time.sleep(0.15)
            assert bgm_job is not None
            assert bgm_job["status"] == "completed", bgm_job
            assert "vocal_independent_mixes" in bgm_job.get("source_audio", "")
            mix_audio, mix_sr = read_audio(Path(bgm_job["source_audio"]))
            assert len(mix_audio) / mix_sr < 2.0
            assert len([job for job in httpx.get(f"{base}/api/jobs").json() if job["mode"] == "svs_score"]) == 1
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "01_vocal2bgm_independent_source.png"), full_page=True)
            assert errors == []
            assert failed_requests == []
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
