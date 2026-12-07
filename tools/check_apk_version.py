"""Report the version actually baked into the built APK on the Desktop."""

from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wolfgame.config import APP_VERSION  # noqa: E402

APK = Path.home() / "Desktop" / "狼人酒馆.apk"

z = zipfile.ZipFile(APK)
js = z.read("assets/app.js").decode("utf-8")
m = re.search(r"var VERSION = '([^']+)'", js)
found = m.group(1) if m else "?"
print(f"desktop apk app.js version: {found} (expected {APP_VERSION})")
print("matches:", found == APP_VERSION)

inner = zipfile.ZipFile(io.BytesIO(z.read("assets/chaquopy/app.imy")))
names = inner.namelist()
print("nat.py bundled:", "wolfgame/nat.py" in names)
print("python modules:", len([n for n in names if n.endswith('.py')]))
