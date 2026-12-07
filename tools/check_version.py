"""Check that one version string is used everywhere, and that builds match it.

Usage:
    python tools/check_version.py           # source tree only
    python tools/check_version.py --dist    # also inspect dist/ + Desktop artifacts
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wolfgame.config import APP_VERSION  # noqa: E402


def read(rel: str) -> str:
    return io.open(ROOT / rel, encoding="utf-8").read()


def check_sources() -> list[tuple[str, bool, str]]:
    out = []
    init = read("wolfgame/__init__.py")
    out.append(("wolfgame/__init__.py", f'"{APP_VERSION}"' in init, init.strip().splitlines()[-1]))

    gradle = read("android/gradle/app/build.gradle")
    out.append(("gradle versionName", f'versionName "{APP_VERSION}"' in gradle, "versionName"))
    code = int(re.search(r"versionCode\s+(\d+)", gradle).group(1))
    out.append(("gradle versionCode", code > 0, str(code)))

    manifest = read("android/gradle/app/src/main/AndroidManifest.xml")
    out.append((
        "AndroidManifest",
        f'android:versionName="{APP_VERSION}"' in manifest
        and f'android:versionCode="{code}"' in manifest,
        f"versionCode={code}",
    ))

    js = read("mobile/assets/app.js")
    out.append(("mobile app.js", f"var VERSION = '{APP_VERSION}'" in js, "VERSION"))

    synced = read("android/gradle/app/src/main/assets/app.js")
    out.append(("mobile assets synced", synced == js, "gradle == mobile/assets"))

    py_sync = read("android/gradle/app/src/main/python/wolfgame/config.py")
    out.append(("python sources synced", f'APP_VERSION = "{APP_VERSION}"' in py_sync, "config.py"))

    i18n = read("wolfgame/i18n.py")
    out.append(("i18n about uses {ver}", i18n.count('"settings.about_body"') == 2, "zh + en"))
    return out


def check_dist() -> list[tuple[str, bool, str]]:
    out = []
    dist_exe = ROOT / "dist" / "WolfHall.exe"
    desktop_exe = Path.home() / "Desktop" / "狼人酒馆.exe"
    for label, path in (("dist exe", dist_exe), ("desktop exe", desktop_exe)):
        ok = path.exists() and path.stat().st_size > 5_000_000
        size = f"{path.stat().st_size / 1048576:.1f} MB" if path.exists() else "missing"
        out.append((label, ok, size))

    apk = ROOT / "android" / "gradle" / "app" / "build" / "outputs" / "apk" / "release" / "app-release.apk"
    desktop_apk = Path.home() / "Desktop" / "狼人酒馆.apk"
    for label, path in (("gradle apk", apk), ("desktop apk", desktop_apk)):
        if not path.exists():
            out.append((label, False, "missing"))
            continue
        z = zipfile.ZipFile(path)
        js = z.read("assets/app.js").decode("utf-8")
        imports = z.read("assets/chaquopy/app.imy")
        import io as _io

        inner = zipfile.ZipFile(_io.BytesIO(imports))
        has_nat = "wolfgame/nat.py" in inner.namelist()
        ok = f"var VERSION = '{APP_VERSION}'" in js and has_nat
        out.append((label, ok, f"js={APP_VERSION if ok else 'stale'}, nat.py={has_nat}"))
    return out


def main() -> int:
    rows = check_sources()
    if "--dist" in sys.argv:
        rows += check_dist()
    failed = 0
    for name, ok, detail in rows:
        if not ok:
            failed += 1
        print(f"{'ok  ' if ok else 'FAIL'} {name:<24} {detail}")
    print(f"\nversion {APP_VERSION}: {'all consistent' if not failed else str(failed) + ' problem(s)'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
