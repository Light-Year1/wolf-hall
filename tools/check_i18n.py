"""Report translation keys referenced in code but missing from STRINGS."""

import glob
import os
import re
import sys

sys.path.insert(0, ".")

from wolfgame.i18n import STRINGS

FILE_EXT = {
    ".json", ".py", ".png", ".ico", ".txt", ".md", ".wav", ".mp3",
    ".apk", ".exe", ".dll", ".sys", ".toml", ".log", ".zip", ".js", ".css",
}

known = set(STRINGS["zh"])
used = set()
for path in glob.glob("wolfgame/**/*.py", recursive=True):
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    used |= set(re.findall(r"""\bt\(\s*["']([a-zA-Z0-9_.]+)["']""", src))
    used |= set(
        re.findall(
            r"""["']((?:game|room|menu|mp|create|result|settings|profile|tut|lang|splash|setup|common|err|ev)\.[a-zA-Z0-9_.]+)["']""",
            src,
        )
    )

missing = sorted(
    k
    for k in used
    if k not in known and os.path.splitext(k)[1] not in FILE_EXT
)
print("missing:", missing)
extra = sorted(k for k in known if k not in used and k.startswith(("game.", "room.", "ev.")))
print("unused (sample):", extra[:25])
