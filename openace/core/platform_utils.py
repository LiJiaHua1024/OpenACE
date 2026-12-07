"""Cross-platform filesystem, locking, process, and encoding utilities."""
from __future__ import annotations

import os
import shutil
import sys
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


def is_windows() -> bool:
    """Return True when running on Windows (helper for clean cross-platform testing)."""
    return os.name == "nt"


_WINDOWS_RESERVED_NAMES = frozenset({
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})


def acquire_file_lock(handle) -> None:
    """Acquire a blocking cross-process advisory/byte-range file lock."""
    try:
        if os.fstat(handle.fileno()).st_size == 0:
            handle.write(b"\0")
            handle.flush()
    except OSError:
        pass
    if is_windows():
        import msvcrt

        while True:
            try:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:
                time.sleep(0.05)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)


def release_file_lock(handle) -> None:
    """Release a cross-process file lock acquired by ``acquire_file_lock``."""
    try:
        if is_windows():
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


@contextmanager
def exclusive_file_lock(lock_path: Path) -> Iterator[None]:
    """Context manager holding a cross-platform exclusive lock on ``lock_path``."""
    lock_path = Path(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as handle:
        acquire_file_lock(handle)
        try:
            yield
        finally:
            release_file_lock(handle)


def atomic_replace(
    source: Path,
    destination: Path,
    *,
    retries: int = 8,
    delay_s: float = 0.03,
) -> None:
    """Replace ``destination`` with ``source``, retrying transient Windows share/AV locks."""
    src = Path(source)
    dst = Path(destination)
    for attempt in range(retries + 1):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt >= retries:
                raise
            time.sleep(delay_s * (attempt + 1))


def atomic_write_text(
    path: Path,
    content: str,
    *,
    encoding: str = "utf-8",
    fsync: bool = False,
) -> None:
    """Write text atomically using a unique sibling temporary file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        with temporary.open("w", encoding=encoding) as handle:
            handle.write(content)
            if fsync:
                handle.flush()
                os.fsync(handle.fileno())
        atomic_replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def sanitize_filename_component(
    name: str,
    fallback: str = "file",
    *,
    preserve_spaces: bool = False,
    max_length: int = 180,
) -> str:
    """Return a single path-safe filename component valid on both POSIX and Windows."""
    raw = str(name or "").replace("\\", "/").rsplit("/", 1)[-1].strip().rstrip(" .")
    cleaned = "".join(
        "_"
        if (ch in '<>:"/\\|?*' or ord(ch) < 32 or (not preserve_spaces and ch.isspace()))
        else ch
        for ch in raw
    )
    cleaned = cleaned.strip().rstrip(" .")
    if not cleaned or cleaned in {".", ".."}:
        return fallback

    dot_idx = cleaned.rfind(".")
    if dot_idx > 0:
        stem, suffix = cleaned[:dot_idx], cleaned[dot_idx:]
    else:
        stem, suffix = cleaned, ""

    if stem.rstrip(" .").upper() in _WINDOWS_RESERVED_NAMES:
        stem = "_" + stem

    if len(stem) + len(suffix) > max_length:
        if len(suffix) >= max_length:
            suffix = suffix[: max(0, max_length - 1)]
        stem = stem[: max(1, max_length - len(suffix))]

    result = (stem + suffix).rstrip(" .")
    if not result or result in {".", ".."}:
        return fallback
    return result


def is_absolute_filesystem_path(raw: str) -> bool:
    """Return True if ``raw`` is an absolute POSIX, Windows drive, or UNC filesystem path."""
    if not isinstance(raw, str) or not raw:
        return False
    if any(ch in raw for ch in ("\0", "\r", "\n")):
        return False
    if "://" in raw:
        return False
    if raw.startswith("/") or raw.startswith("\\\\"):
        return True
    if len(raw) >= 3 and raw[0].isascii() and raw[0].isalpha() and raw[1] == ":" and raw[2] in ("/", "\\"):
        return True
    return False


def ffmpeg_filter_path(path: Path | str) -> str:
    """Escape a filesystem path as an unquoted FFmpeg filtergraph option value."""
    text = str(path).replace("\\", "/")
    # FFmpeg parses filter option values first (where ':', apostrophe, and
    # backslash are significant) and then the enclosing filtergraph (where the
    # escape characters themselves plus [],; are significant). Apply both
    # escaping passes instead of shell-style single-quote concatenation, which
    # FFmpeg does not implement and which drops apostrophes in real paths.
    option_escaped = text.replace(":", "\\:").replace("'", "\\'")
    return (
        option_escaped.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace(";", "\\;")
    )


def default_karaoke_font_family() -> str:
    """Return the default system UI/CJK font family for ASS karaoke subtitle rendering."""
    if is_windows():
        return "Microsoft YaHei"
    if sys.platform == "darwin":
        return "PingFang SC"
    return "Noto Sans CJK SC"


def utf8_subprocess_env(base: dict[str, str] | None = None) -> dict[str, str]:
    """Return a copy of environment variables with UTF-8 enforced for Python child processes."""
    env = dict(base if base is not None else os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def configure_utf8_stdio() -> None:
    """Ensure stdout/stderr use UTF-8 on Windows consoles without failing on restricted streams."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def find_nvidia_smi() -> str | None:
    """Locate ``nvidia-smi`` on PATH or standard Windows NVIDIA driver locations."""
    executable = shutil.which("nvidia-smi")
    if executable:
        return executable
    if is_windows():
        candidates = (
            Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "NVIDIA Corporation"
            / "NVSMI"
            / "nvidia-smi.exe",
        )
        for candidate in candidates:
            try:
                if candidate.is_file():
                    return str(candidate)
            except OSError:
                continue
    return None


def ffmpeg_install_hint(feature: str = "") -> str:
    """Return a platform-appropriate actionable hint for installing full FFmpeg."""
    detail = f" with {feature}" if feature else ""
    if is_windows():
        return (
            f"Install FFmpeg full build{detail} on Windows "
            "(e.g. `winget install Gyan.FFmpeg`) and restart your terminal so ffmpeg/ffprobe are in PATH."
        )
    return f"install ffmpeg{detail}"
