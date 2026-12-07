"""Sync the shared sources into the Gradle (Chaquopy) Android project.

Two things must stay identical to the desktop build:

* ``wolfgame/*.py``  -> ``android/gradle/app/src/main/python/wolfgame/``
  (``asr.py`` is Windows SAPI only and is deliberately skipped)
* ``mobile/assets/*`` -> ``android/gradle/app/src/main/assets/``

Run this before every ``assembleRelease``.
"""

from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_PY = ROOT / "wolfgame"
DST_PY = ROOT / "android" / "gradle" / "app" / "src" / "main" / "python" / "wolfgame"
SRC_ASSETS = ROOT / "mobile" / "assets"
DST_ASSETS = ROOT / "android" / "gradle" / "app" / "src" / "main" / "assets"
SKIP = {"asr.py"}

# Files that live only on the Android side and must not be deleted.
PY_KEEP = set()


def copy_python() -> tuple[int, list[str]]:
    DST_PY.mkdir(parents=True, exist_ok=True)
    copied = 0
    changed: list[str] = []
    for src in sorted(SRC_PY.glob("*.py")):
        if src.name in SKIP:
            continue
        dst = DST_PY / src.name
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        shutil.copyfile(src, dst)
        copied += 1
        changed.append(src.name)
    for dst in sorted(DST_PY.glob("*.py")):
        if dst.name not in {s.name for s in SRC_PY.glob("*.py")}:
            dst.unlink()
            changed.append(f"-{dst.name}")
    return copied, changed


def copy_assets() -> tuple[int, list[str]]:
    DST_ASSETS.mkdir(parents=True, exist_ok=True)
    copied = 0
    changed: list[str] = []
    for src in sorted(SRC_ASSETS.iterdir()):
        if not src.is_file():
            continue
        dst = DST_ASSETS / src.name
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        shutil.copyfile(src, dst)
        copied += 1
        changed.append(src.name)
    return copied, changed


def main() -> int:
    py_n, py_changed = copy_python()
    as_n, as_changed = copy_assets()
    print(f"python: {py_n} copied {py_changed}")
    print(f"assets: {as_n} copied {as_changed}")
    if not py_n and not as_n:
        print("already in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
