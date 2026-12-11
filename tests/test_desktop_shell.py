import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from openace import desktop
from openace.core.models import Project, Track, TrackType
from openace.core.project_store import ProjectStore
from openace.server import app as server_app
from openace.server.events import EventBus
from tests.browser_utils import default_browser_executable

ROOT = Path(__file__).resolve().parent.parent


class _EventSlot:
    def __init__(self) -> None:
        self._handlers: list = []

    def __iadd__(self, fn):
        self._handlers.append(fn)
        return self

    def fire(self) -> None:
        for fn in list(self._handlers):
            fn()


class _FakeWebViewWindow:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.title = kwargs.get("title", "")
        self.url = kwargs.get("url", "")
        self.events = SimpleNamespace(closed=_EventSlot(), shown=_EventSlot())
        self.restored = 0
        self.shown = 0
        self.destroyed = 0
        self.loaded_urls: list[str] = []

    def restore(self) -> None:
        self.restored += 1

    def show(self) -> None:
        self.shown += 1

    def destroy(self) -> None:
        self.destroyed += 1

    def load_url(self, url: str) -> None:
        self.url = url
        self.loaded_urls.append(url)

    def set_title(self, title: str) -> None:
        self.title = title


class _FakeWebViewModule:
    def __init__(self) -> None:
        self.created: list[_FakeWebViewWindow] = []

    def create_window(self, **kwargs) -> _FakeWebViewWindow:
        win = _FakeWebViewWindow(**kwargs)
        self.created.append(win)
        return win


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_health(base: str) -> None:
    deadline = time.time() + 12
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/api/health", timeout=0.5).status_code == 200:
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def test_desktop_window_manager_lifecycle_and_single_instance():
    fake_wv = _FakeWebViewModule()
    bus = EventBus()
    published: list[tuple[str, dict]] = []
    bus_orig_publish = bus.publish

    def record_publish(event_type: str, payload: dict):
        published.append((event_type, payload))
        return bus_orig_publish(event_type, payload)

    bus.publish = record_publish  # type: ignore[method-assign]
    manager = desktop.DesktopWindowManager("http://127.0.0.1:8787", bus, webview_module=fake_wv)

    main_win = fake_wv.create_window(title="OpenACE Studio", url="http://127.0.0.1:8787/?desktop=1")
    manager.attach_main_window(main_win)
    manager.set_title("OpenACE Studio — Demo")
    assert main_win.title == "OpenACE Studio — Demo"

    caps = manager.capabilities()
    assert caps["desktop_mode"] is True
    assert caps["supports_subwindows"] is True
    assert caps["open_windows"] == []

    first = manager.open_window("mixer", project_id="proj_1")
    assert first["created"] is True
    assert first["open_windows"] == ["mixer"]
    mixer_win = fake_wv.created[-1]
    assert mixer_win.url == "http://127.0.0.1:8787/?desktop=1&window=mixer&project=proj_1"

    again = manager.open_window("mixer", project_id="proj_1")
    assert again["created"] is False
    assert mixer_win.restored == 1
    assert len(fake_wv.created) == 2

    switched = manager.open_window("mixer", project_id="proj_2")
    assert switched["created"] is False
    assert mixer_win.loaded_urls == ["http://127.0.0.1:8787/?desktop=1&window=mixer&project=proj_2"]

    with pytest.raises(ValueError, match="unsupported subwindow"):
        manager.open_window("not-valid")

    mixer_win.events.closed.fire()
    assert manager.open_kinds() == []

    manager.open_window("setup")
    setup_win = fake_wv.created[-1]
    manager.open_window("jobs")
    jobs_win = fake_wv.created[-1]
    main_win.events.closed.fire()
    assert setup_win.destroyed == 1
    assert jobs_win.destroyed == 1
    assert manager.open_kinds() == []
    assert any(event_type == "desktop_windows" for event_type, _payload in published)


def test_desktop_main_web_and_missing_webview_fallback():
    with patch.object(server_app, "run") as run_server:
        assert desktop.main(["--web", "--host", "127.0.0.1", "--port", "8899"]) == 0
    run_server.assert_called_once_with(["--host", "127.0.0.1", "--port", "8899"])

    with (
        patch.object(desktop, "_has_graphical_display", return_value=True),
        patch.object(desktop, "_load_webview", return_value=None),
        patch.object(server_app, "run") as run_server,
    ):
        assert desktop.main(["--port", "8899", "--open-browser"]) == 0
    run_server.assert_called_once_with(["--host", "127.0.0.1", "--port", "8899", "--open-browser"])


def test_desktop_http_api_routes_without_and_with_manager():
    server_app.set_desktop_window_manager(None)
    try:
        with TestClient(server_app.app) as client:
            caps = client.get("/api/desktop/capabilities")
            assert caps.status_code == 200
            assert caps.json()["desktop_mode"] is False
            assert caps.json()["supports_subwindows"] is False

            blocked = client.post("/api/desktop/windows/open", json={"kind": "mixer"})
            assert blocked.status_code == 503

        fake_wv = _FakeWebViewModule()
        manager = desktop.DesktopWindowManager("http://127.0.0.1:8787", server_app.event_bus, webview_module=fake_wv)
        server_app.set_desktop_window_manager(manager)
        with TestClient(server_app.app) as client:
            caps = client.get("/api/desktop/capabilities").json()
            assert caps["desktop_mode"] is True
            assert caps["supports_subwindows"] is True

            opened = client.post("/api/desktop/windows/open", json={"kind": "mixer", "project_id": "p1"})
            assert opened.status_code == 200
            assert opened.json()["open_windows"] == ["mixer"]

            invalid = client.post("/api/desktop/windows/open", json={"kind": "unknown"})
            assert invalid.status_code == 422

            titled = client.post("/api/desktop/title", json={"title": "OpenACE Studio — Song"})
            assert titled.status_code == 200

            closed = client.post("/api/desktop/windows/close", json={"kind": "mixer"})
            assert closed.status_code == 200
            assert closed.json()["open_windows"] == []
    finally:
        server_app.set_desktop_window_manager(None)


@pytest.mark.skipif(not (ROOT / "frontend/dist/index.html").exists(), reason="frontend production build required")
def test_desktop_subwindow_routes_and_live_mixer_sync_e2e(tmp_path: Path):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = Path(os.environ.get("OPENACE_CHROME") or default_browser_executable())
    if not chrome.exists():
        pytest.skip("system Chrome not available")

    store = ProjectStore(tmp_path / "data" / "projects")
    project = Project(title="Desktop Subwindow QA")
    track = Track(name="Lead Vocal", type=TrackType.VOCAL, mute=False)
    project.add_track(track)
    store.save(project)

    port = _free_port()
    env = os.environ.copy()
    env["OPENACE_DATA_DIR"] = str(tmp_path / "data")
    env["OPENACE_PORT"] = str(port)
    env["OPENACE_CI_SYNTH_FIXTURE"] = "1"
    server = subprocess.Popen(
        [sys.executable, "-m", "openace.server.app"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        _wait_health(base)
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                executable_path=str(chrome),
                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"],
            )
            page = browser.new_page(viewport={"width": 980, "height": 580})
            errors: list[str] = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: errors.append(str(err)))

            # Standalone Setup sub-window
            page.goto(f"{base}/?desktop=1&window=setup", wait_until="networkidle")
            page.wait_for_selector(".oa-subwindow-setup #inspector-system", timeout=8000)
            assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0

            # Standalone Jobs sub-window
            page.goto(f"{base}/?desktop=1&window=jobs&project={project.id}", wait_until="networkidle")
            page.wait_for_selector(".oa-subwindow-jobs #inspector-jobs", timeout=8000)

            # Standalone Mixer sub-window edits persist back to backend project
            page.goto(f"{base}/?desktop=1&window=mixer&project={project.id}", wait_until="networkidle")
            page.wait_for_selector(".oa-subwindow-mixer .mixer-panel.is-subwindow", timeout=8000)
            assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
            mute_btn = page.locator(f".mixer-strip[data-track-id='{track.id}'] button", has_text="M").first
            mute_btn.click()

            deadline = time.time() + 5
            saved = None
            while time.time() < deadline:
                saved = httpx.get(f"{base}/api/projects/{project.id}").json()
                if saved["tracks"][0]["mute"] is True:
                    break
                time.sleep(0.1)
            assert saved is not None and saved["tracks"][0]["mute"] is True

            assert not errors, json.dumps(errors)
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


def test_windows_dark_titlebar_dwm_attributes_and_hook():
    import ctypes

    fake_handle = SimpleNamespace(ToInt64=lambda: 0x12345)
    win = SimpleNamespace(native=SimpleNamespace(Handle=fake_handle), events=SimpleNamespace(shown=_EventSlot()))

    # On non-Windows hosts without force=True it is a safe no-op returning False.
    if os.name != "nt":
        assert desktop._apply_windows_dark_titlebar(win) is False

    dwm_calls: list[tuple[int, int, int, int]] = []
    pos_calls: list[tuple[int, int]] = []

    class _FakeDwmapi:
        def __init__(self, *, fail_attr20: bool = False) -> None:
            self.fail_attr20 = fail_attr20

        def DwmSetWindowAttribute(self, hwnd_arg, attr_arg, val_ref, size_arg):
            attr = int(attr_arg.value)
            raw_val = ctypes.cast(val_ref, ctypes.POINTER(ctypes.c_uint32)).contents.value
            dwm_calls.append((int(hwnd_arg.value), attr, int(raw_val), int(size_arg.value)))
            if self.fail_attr20 and attr == desktop._DWMWA_USE_IMMERSIVE_DARK_MODE:
                return 1
            return 0

    class _FakeUser32:
        def SetWindowPos(self, hwnd_arg, _after, _x, _y, _cx, _cy, flags_arg):
            pos_calls.append((int(hwnd_arg.value), int(flags_arg.value)))
            return 1

    assert desktop._apply_windows_dark_titlebar(
        win, dwmapi=_FakeDwmapi(), user32=_FakeUser32(), force=True
    ) is True
    assert [(attr, val) for _hwnd, attr, val, _sz in dwm_calls] == [
        (desktop._DWMWA_USE_IMMERSIVE_DARK_MODE, 1),
        (desktop._DWMWA_CAPTION_COLOR, desktop._DARK_CAPTION_COLORREF),
        (desktop._DWMWA_TEXT_COLOR, desktop._DARK_TEXT_COLORREF),
        (desktop._DWMWA_BORDER_COLOR, desktop._DARK_BORDER_COLORREF),
    ]
    assert dwm_calls[0][0] == 0x12345
    assert pos_calls == [(0x12345, desktop._SWP_FRAMECHANGED_FLAGS)]

    # Falls back cleanly to pre-20H1 attribute 19 if attribute 20 returns nonzero HRESULT.
    dwm_calls.clear()
    pos_calls.clear()
    assert desktop._apply_windows_dark_titlebar(
        win, dwmapi=_FakeDwmapi(fail_attr20=True), user32=_FakeUser32(), force=True
    ) is True
    assert [attr for _hwnd, attr, _val, _sz in dwm_calls[:2]] == [
        desktop._DWMWA_USE_IMMERSIVE_DARK_MODE,
        desktop._DWMWA_USE_IMMERSIVE_DARK_MODE_PRE_20H1,
    ]

    # Hooks shown slot cleanly without crashing on headless / missing native handle.
    fake_wv = _FakeWebViewModule()
    manager = desktop.DesktopWindowManager("http://127.0.0.1:8787", EventBus(), webview_module=fake_wv)
    main_win = fake_wv.create_window(title="OpenACE Studio", url="http://127.0.0.1:8787/?desktop=1")
    manager.attach_main_window(main_win)
    manager.open_window("setup")
    child_win = fake_wv.created[-1]
    assert len(main_win.events.shown._handlers) == 1
    assert len(child_win.events.shown._handlers) == 1
    main_win.events.shown.fire()
    child_win.events.shown.fire()
