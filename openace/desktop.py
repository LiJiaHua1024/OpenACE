"""Native desktop WebView shell (`pywebview`) with isolated OS sub-windows."""
from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
from typing import Any
from urllib.parse import quote

import httpx
import uvicorn

from openace.core.platform_utils import configure_utf8_stdio
from openace.core.service_discovery import clear_loopback_discovery, write_loopback_discovery
from openace.server import app as server_app

SUBWINDOW_SPECS: dict[str, dict[str, Any]] = {
    "mixer": {
        "title": "OpenACE Mixer",
        "width": 980,
        "height": 560,
        "min_size": (680, 420),
    },
    "video": {
        "title": "OpenACE Video Monitor",
        "width": 860,
        "height": 620,
        "min_size": (560, 420),
    },
    "setup": {
        "title": "OpenACE AI Engine Setup",
        "width": 560,
        "height": 680,
        "min_size": (440, 520),
    },
    "jobs": {
        "title": "OpenACE Render Jobs",
        "width": 540,
        "height": 620,
        "min_size": (420, 420),
    },
}


def _load_webview() -> Any | None:
    try:
        import webview  # type: ignore[import-not-found]

        return webview
    except ImportError:
        return None


def _has_graphical_display() -> bool:
    if os.name == "nt" or sys.platform == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _connect_host(bind_host: str) -> str:
    if bind_host in {"0.0.0.0", "::", ""}:
        return "127.0.0.1"
    return bind_host


def _resolve_listen_port(host: str, preferred_port: int, *, strict_port: bool = False) -> int:
    connect = _connect_host(host)
    family = socket.AF_INET6 if ":" in connect else socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_STREAM) as probe:
            probe.bind((connect, preferred_port))
            return preferred_port
    except OSError:
        if strict_port or preferred_port == 0:
            raise
    with socket.socket(family, socket.SOCK_STREAM) as free_sock:
        free_sock.bind((connect, 0))
        return int(free_sock.getsockname()[1])


def _wait_server_ready(base_url: str, server_thread: threading.Thread, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    health_url = f"{base_url}/api/health"
    while time.monotonic() < deadline:
        if not server_thread.is_alive():
            raise RuntimeError("OpenACE backend thread exited before becoming healthy")
        try:
            response = httpx.get(health_url, timeout=0.5)
            if response.status_code == 200:
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"OpenACE backend did not respond at {health_url} within {timeout_s:.1f}s")


class DesktopBridge:
    """Thin pywebview js_api adapter holding only private manager state."""

    def __init__(self, manager: DesktopWindowManager) -> None:
        self._manager = manager

    def capabilities(self) -> dict[str, Any]:
        return self._manager.capabilities()

    def open_window(self, kind: str, project_id: str | None = None) -> dict[str, Any]:
        return self._manager.open_window(kind, project_id=project_id)

    def close_window(self, kind: str) -> dict[str, Any]:
        return self._manager.close_window(kind)

    def set_title(self, title: str) -> dict[str, Any]:
        return self._manager.set_title(title)


class DesktopWindowManager:
    """Thread-safe controller for the main WebView window and native sub-windows."""

    def __init__(
        self,
        base_url: str,
        event_bus: Any,
        *,
        webview_module: Any | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.event_bus = event_bus
        self._webview = webview_module
        self._lock = threading.RLock()
        self._main_window: Any | None = None
        self._subwindows: dict[str, Any] = {}
        self._subwindow_urls: dict[str, str] = {}

    def _require_webview(self) -> Any:
        if self._webview is None:
            self._webview = _load_webview()
        if self._webview is None:
            raise RuntimeError("pywebview is not installed")
        return self._webview

    def create_bridge(self) -> DesktopBridge:
        return DesktopBridge(self)

    def subwindow_url(self, kind: str, project_id: str | None = None) -> str:
        normalized = str(kind or "").strip().lower()
        if normalized not in SUBWINDOW_SPECS:
            raise ValueError(f"unsupported subwindow kind: {kind!r}")
        url = f"{self.base_url}/?desktop=1&window={normalized}"
        if project_id:
            url += f"&project={quote(str(project_id))}"
        return url

    def _publish_windows(self) -> None:
        if self.event_bus is not None:
            self.event_bus.publish("desktop_windows", {"open_windows": self.open_kinds()})

    def open_kinds(self) -> list[str]:
        with self._lock:
            return sorted(self._subwindows.keys())

    def attach_main_window(self, window: Any) -> None:
        with self._lock:
            self._main_window = window
        events = getattr(window, "events", None)
        if events is not None and hasattr(events, "closed"):
            events.closed += self.close_all_subwindows

    def capabilities(self) -> dict[str, Any]:
        with self._lock:
            return {
                "desktop_mode": True,
                "backend": "pywebview",
                "supports_subwindows": True,
                "open_windows": sorted(self._subwindows.keys()),
                "available_kinds": list(SUBWINDOW_SPECS.keys()),
            }

    @staticmethod
    def _bring_to_front(window: Any) -> None:
        for method_name in ("restore", "show"):
            method = getattr(window, method_name, None)
            if callable(method):
                try:
                    method()
                except Exception:
                    pass

    def open_window(self, kind: str, project_id: str | None = None) -> dict[str, Any]:
        normalized = str(kind or "").strip().lower()
        if normalized not in SUBWINDOW_SPECS:
            raise ValueError(f"unsupported subwindow kind: {kind!r}")
        url = self.subwindow_url(normalized, project_id=project_id)
        spec = SUBWINDOW_SPECS[normalized]

        with self._lock:
            existing = self._subwindows.get(normalized)
            if existing is not None:
                prev_url = self._subwindow_urls.get(normalized)
                if prev_url != url and hasattr(existing, "load_url"):
                    try:
                        existing.load_url(url)
                        self._subwindow_urls[normalized] = url
                    except Exception:
                        pass
                self._bring_to_front(existing)
                return {
                    "ok": True,
                    "kind": normalized,
                    "created": False,
                    "url": url,
                    "open_windows": sorted(self._subwindows.keys()),
                }

        wv = self._require_webview()
        child = wv.create_window(
            title=spec["title"],
            url=url,
            width=spec["width"],
            height=spec["height"],
            min_size=spec["min_size"],
            background_color="#101115",
            js_api=self.create_bridge(),
        )
        with self._lock:
            self._subwindows[normalized] = child
            self._subwindow_urls[normalized] = url

        events = getattr(child, "events", None)
        if events is not None and hasattr(events, "closed"):
            def _on_closed(*_args: Any, key: str = normalized, target: Any = child) -> None:
                removed = False
                with self._lock:
                    if self._subwindows.get(key) is target:
                        self._subwindows.pop(key, None)
                        self._subwindow_urls.pop(key, None)
                        removed = True
                if removed:
                    self._publish_windows()

            events.closed += _on_closed

        self._publish_windows()
        return {
            "ok": True,
            "kind": normalized,
            "created": True,
            "url": url,
            "open_windows": self.open_kinds(),
        }

    def close_window(self, kind: str) -> dict[str, Any]:
        normalized = str(kind or "").strip().lower()
        with self._lock:
            child = self._subwindows.pop(normalized, None)
            self._subwindow_urls.pop(normalized, None)
        if child is not None and hasattr(child, "destroy"):
            try:
                child.destroy()
            except Exception:
                pass
        self._publish_windows()
        return {"ok": True, "kind": normalized, "closed": child is not None, "open_windows": self.open_kinds()}

    def close_all_subwindows(self) -> None:
        with self._lock:
            children = list(self._subwindows.values())
            self._subwindows.clear()
            self._subwindow_urls.clear()
        for child in children:
            if hasattr(child, "destroy"):
                try:
                    child.destroy()
                except Exception:
                    pass
        if children:
            self._publish_windows()

    def set_title(self, title: str) -> dict[str, Any]:
        clean = str(title or "OpenACE Studio").strip() or "OpenACE Studio"
        with self._lock:
            main_win = self._main_window
        if main_win is not None:
            setter = getattr(main_win, "set_title", None)
            if callable(setter):
                try:
                    setter(clean)
                except Exception:
                    pass
            elif hasattr(main_win, "title"):
                try:
                    main_win.title = clean
                except Exception:
                    pass
        return {"ok": True, "title": clean}


def _fallback_to_web(reason: str, host: str, port: int, open_browser: bool) -> int:
    print(f"[OpenACE] {reason}; falling back to browser server mode.")
    server_args = ["--host", host, "--port", str(port)]
    if open_browser:
        server_args.append("--open-browser")
    server_app.run(server_args)
    return 0


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(prog="openace-desktop")
    parser.add_argument("--host", default=os.environ.get("OPENACE_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("OPENACE_PORT", "8787")))
    parser.add_argument("--strict-port", action="store_true")
    parser.add_argument("--web", action="store_true", help="run plain web server instead of desktop WebView")
    parser.add_argument("--open-browser", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args, _ = parser.parse_known_args(argv)

    if args.web or os.environ.get("OPENACE_WEB") == "1":
        return _fallback_to_web("Web mode requested", args.host, args.port, args.open_browser)

    if not _has_graphical_display():
        return _fallback_to_web("No graphical display detected", args.host, args.port, args.open_browser)

    webview = _load_webview()
    if webview is None:
        return _fallback_to_web("pywebview is not installed (install with `pip install -e .[desktop]`)", args.host, args.port, args.open_browser)

    listen_port = _resolve_listen_port(args.host, args.port, strict_port=args.strict_port)
    connect = _connect_host(args.host)
    base_url = f"http://{connect}:{listen_port}"
    manager = DesktopWindowManager(base_url, server_app.event_bus, webview_module=webview)
    server_app.set_desktop_window_manager(manager)

    config = uvicorn.Config(server_app.app, host=args.host, port=listen_port, log_level="warning")
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True, name="openace-desktop-server")
    server_thread.start()
    write_loopback_discovery(args.host, listen_port)

    try:
        _wait_server_ready(base_url, server_thread)
        main_window = webview.create_window(
            title="OpenACE Studio",
            url=f"{base_url}/?desktop=1",
            width=1440,
            height=900,
            min_size=(1060, 680),
            background_color="#101115",
            js_api=manager.create_bridge(),
        )
        manager.attach_main_window(main_window)
        webview.start(debug=args.debug)
    finally:
        manager.close_all_subwindows()
        server_app.set_desktop_window_manager(None)
        server.should_exit = True
        server_thread.join(timeout=4.0)
        clear_loopback_discovery()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
