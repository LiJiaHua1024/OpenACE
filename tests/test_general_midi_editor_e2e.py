import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts/e2e_screenshots/general_midi_qa"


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
def test_general_midi_clip_editor_browser_slice(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME", "/home/ubuntu/.local/bin/google-chrome"))
    if not chrome.exists():
        pytest.skip("system Chrome not available")
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = "8807"
    server = subprocess.Popen([sys.executable, "-m", "openace.server.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:8807"
    try:
        wait_health(base)
        project = httpx.post(f"{base}/api/projects", json={"title": "General MIDI QA"}).json()
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=str(chrome), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.add_init_script("""
              window.__openaceOscillators = 0;
              const originalCreate = AudioContext.prototype.createOscillator;
              AudioContext.prototype.createOscillator = function() {
                window.__openaceOscillators += 1;
                return originalCreate.call(this);
              };
            """)
            page.goto(base, wait_until="networkidle")
            page.get_by_text("+ MIDI", exact=True).click()
            page.wait_for_timeout(450)
            arrangement = page.locator(".arrangement-content canvas")
            box = arrangement.bounding_box()
            assert box
            # Double-click empty MIDI lane: ACE-style clip creation.
            x = box["x"] + 190
            y = box["y"] + 24 + 34 + 17
            page.mouse.dblclick(x, y)
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            midi_track = next(track for track in state["tracks"] if track["type"] == "midi")
            assert len(midi_track["midi_clips"]) == 1
            page.wait_for_selector(".general-midi-editor")
            assert "OpenACE piano approximation" in page.locator(".midi-editor-truth").inner_text()

            editor = page.locator(".general-midi-canvas-wrap canvas")
            ebox = editor.bounding_box()
            assert ebox
            # Pencil creation at two pitches at the same time proves General MIDI polyphony is not vocal-monophonic corruption.
            nx = ebox["x"] + 150
            page.mouse.click(nx, ebox["y"] + 92)
            page.wait_for_timeout(450)
            page.mouse.click(nx, ebox["y"] + 140)
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            midi_track = next(track for track in state["tracks"] if track["type"] == "midi")
            clip = midi_track["midi_clips"][0]
            assert len(clip["notes"]) == 2
            assert len({note["start_ticks"] for note in clip["notes"]}) == 1
            assert len({note["pitch"] for note in clip["notes"]}) == 2

            # Controller lane: double-click adds a pitch-bend anchor and dragging it edits
            # real clip-local curve data; pencil drawing creates continuous sustain-CC anchors.
            page.locator('select[aria-label="MIDI controller lane"]').select_option("pitch_bend")
            page.get_by_role("button", name="select", exact=True).click()
            lane_y = ebox["y"] + ebox["height"] - 32
            page.mouse.dblclick(ebox["x"] + 220, lane_y)
            page.wait_for_timeout(550)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clip = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"][0]
            assert len(clip["controller_curves"]["pitch_bend"]) == 1
            original_bend = clip["controller_curves"]["pitch_bend"][0]["value"]
            page.mouse.move(ebox["x"] + 220, lane_y)
            page.mouse.down()
            page.mouse.move(ebox["x"] + 260, lane_y - 18, steps=4)
            page.mouse.up()
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clip = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"][0]
            moved_bend = clip["controller_curves"]["pitch_bend"][0]
            assert moved_bend["value"] > original_bend
            assert moved_bend["tick"] > 0

            page.locator('select[aria-label="MIDI controller lane"]').select_option("other")
            assert page.locator('input[aria-label="Other MIDI CC"]').input_value() == "64"
            page.get_by_role("button", name="pencil", exact=True).click()
            page.mouse.move(ebox["x"] + 180, lane_y)
            page.mouse.down()
            page.mouse.move(ebox["x"] + 330, lane_y - 22, steps=8)
            page.mouse.up()
            page.wait_for_timeout(700)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clip = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"][0]
            assert len(clip["controller_curves"]["cc64"]) >= 2
            assert max(point["value"] for point in clip["controller_curves"]["cc64"]) > min(point["value"] for point in clip["controller_curves"]["cc64"])

            # Rename/disable controls are real project edits rather than dead UI.
            page.locator('input[aria-label="MIDI clip name"]').fill("QA Riff")
            page.get_by_text("Disable", exact=True).click()
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clip = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"][0]
            assert clip["name"] == "QA Riff"
            assert clip["disabled"] is True
            page.get_by_text("Enable", exact=True).click()
            page.wait_for_timeout(650)

            # Space playback schedules transparent polyphonic oscillator audition for the two simultaneous notes.
            before = page.evaluate("window.__openaceOscillators")
            page.keyboard.press(" ")
            page.wait_for_timeout(1200)
            after = page.evaluate("window.__openaceOscillators")
            assert after - before >= 4
            page.keyboard.press(" ")

            # Documented ACE Ctrl/⌘+E clip split works in the MIDI editor at the clicked ruler position.
            initial_clip = next(track for track in httpx.get(f"{base}/api/projects/{project['id']}").json()["tracks"] if track["type"] == "midi")["midi_clips"][0]
            initial_start = initial_clip["start_ticks"]
            initial_end = initial_clip["start_ticks"] + initial_clip["duration_ticks"]
            page.mouse.click(box["x"] + 290, box["y"] + 10)
            page.wait_for_timeout(180)
            page.keyboard.press("Control+e")
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clips = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"]
            assert len(clips) == 2
            ordered = sorted(clips, key=lambda item: item["start_ticks"])
            assert ordered[0]["start_ticks"] == initial_start
            split_start = ordered[1]["start_ticks"]
            assert initial_start < split_start < initial_end
            assert ordered[0]["start_ticks"] + ordered[0]["duration_ticks"] == split_start
            assert split_start + ordered[1]["duration_ticks"] == initial_end
            assert any((item.get("controller_curves") or {}).get("pitch_bend") for item in ordered)
            assert any((item.get("controller_curves") or {}).get("cc64") for item in ordered)
            # The toolbar duplicate control performs a real deep copy after the visible clip end.
            page.get_by_text("Duplicate", exact=True).click()
            page.wait_for_timeout(650)
            state = httpx.get(f"{base}/api/projects/{project['id']}").json()
            clips = next(track for track in state["tracks"] if track["type"] == "midi")["midi_clips"]
            assert len(clips) == 3
            assert len({item["id"] for item in clips}) == 3
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(ARTIFACTS / "01_general_midi_editor.png"), full_page=True)
            assert errors == []
            browser.close()
    finally:
        server.kill()
        server.wait(timeout=5)
