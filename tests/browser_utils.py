"""Shared browser executable discovery for Playwright end-to-end tests."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def default_browser_executable() -> str:
    """Return an installed Chrome/Edge executable path, or a non-existent sentinel."""
    names = ("chrome", "google-chrome", "chromium", "msedge") if os.name != "nt" else ("chrome.exe", "msedge.exe")
    for name in names:
        found = shutil.which(name)
        if found:
            return found

    candidates: list[Path] = []
    if os.name == "nt":
        roots = (
            os.environ.get("PROGRAMFILES"),
            os.environ.get("PROGRAMFILES(X86)"),
            os.environ.get("LOCALAPPDATA"),
        )
        for root in filter(None, roots):
            base = Path(root)
            candidates.extend((
                base / "Google" / "Chrome" / "Application" / "chrome.exe",
                base / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            ))
    elif sys.platform == "darwin":
        candidates.extend((
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ))
    else:
        candidates.extend((
            Path("/usr/bin/google-chrome"),
            Path("/usr/bin/chromium"),
            Path("/usr/bin/chromium-browser"),
            Path("/home/ubuntu/.local/bin/google-chrome"),
        ))

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return str(candidates[-1]) if candidates else "browser-not-found"
