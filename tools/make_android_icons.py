"""Generate Android launcher icons from the desktop icon."""

from __future__ import annotations

import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "wolf.png")
RES = os.path.join(ROOT, "android", "app", "res")
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def main():
    img = Image.open(SRC).convert("RGBA")
    for density, size in SIZES.items():
        folder = os.path.join(RES, "mipmap-" + density)
        os.makedirs(folder, exist_ok=True)
        img.resize((size, size), Image.LANCZOS).save(os.path.join(folder, "ic_launcher.png"))
    print("icons written")


if __name__ == "__main__":
    main()
