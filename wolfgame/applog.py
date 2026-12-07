"""Plain-text app log for the Android build.

Java owns the file (it also prunes old runs) and hands the path over at startup
via :func:`set_path`; everything on the Python side just appends.  On the desktop
nothing calls ``set_path``, so the helpers are silent no-ops there.
"""

from __future__ import annotations

import threading
import time
import traceback

_path = ""
_lock = threading.Lock()


def set_path(path: str) -> None:
    global _path
    with _lock:
        _path = str(path or "")


def path() -> str:
    return _path


def log(message: str, tag: str = "PY") -> None:
    if not _path:
        return
    line = f"{time.strftime('%H:%M:%S')} {tag} {message}\n"
    try:
        with _lock, open(_path, "a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass


def exception(where: str) -> None:
    log(f"{where}: {traceback.format_exc().strip().replace(chr(10), ' | ')}", "ERR")
