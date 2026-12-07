"""Move the whole project to a new version, in one shot.

Usage:
    python tools/bump_version.py 0.0.4          # bump everywhere
    python tools/bump_version.py 0.0.4 --code 5 # also pin the Android versionCode

Touches: wolfgame/config.py, wolfgame/__init__.py, mobile app.js,
Gradle build.gradle and AndroidManifest.xml.  Verifies afterwards with
tools/check_version.py.
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel: str) -> str:
    return io.open(ROOT / rel, encoding="utf-8").read()


def write(rel: str, text: str) -> None:
    io.open(ROOT / rel, "w", encoding="utf-8", newline="\n").write(text)


def sub(rel: str, pattern: str, repl: str) -> bool:
    text = read(rel)
    new, count = re.subn(pattern, repl, text)
    if count:
        write(rel, new)
    return bool(count)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    version = args[0].lstrip("vV")
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+){1,2}", version):
        print(f"not a x.y.z version: {version}")
        return 2
    code = None
    if "--code" in sys.argv:
        try:
            code = int(sys.argv[sys.argv.index("--code") + 1])
        except (IndexError, ValueError):
            print("--code needs an integer")
            return 2

    changes = 0

    def bump(rel: str, pattern: str, repl: str, label: str) -> None:
        nonlocal changes
        if sub(rel, pattern, repl):
            changes += 1
            print(f"updated {label}")
        else:
            print(f"SKIP    {label} (pattern not found)")

    bump("wolfgame/config.py", r'APP_VERSION = "[^"]*"', f'APP_VERSION = "{version}"', "config.APP_VERSION")
    bump("wolfgame/__init__.py", r'__version__ = "[^"]*"', f'__version__ = "{version}"', "package __version__")
    bump("mobile/assets/app.js", r"var VERSION = '[^']*'", f"var VERSION = '{version}'", "mobile VERSION")
    bump("android/gradle/app/build.gradle", r'versionName "[^"]*"', f'versionName "{version}"', "gradle versionName")
    bump(
        "android/gradle/app/src/main/AndroidManifest.xml",
        r'android:versionName="[^"]*"',
        f'android:versionName="{version}"',
        "manifest versionName",
    )
    if code is not None:
        bump("android/gradle/app/build.gradle", r"versionCode\s+\d+", f"versionCode {code}", "gradle versionCode")
        bump(
            "android/gradle/app/src/main/AndroidManifest.xml",
            r'android:versionCode="\d+"',
            f'android:versionCode="{code}"',
            "manifest versionCode",
        )

    print(f"\n{changes} file(s) updated to {version}; re-sync with tools/sync_mobile.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
