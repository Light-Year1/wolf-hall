"""Generate the application icon (run once, output is committed)."""

from __future__ import annotations

import os

from PIL import Image, ImageDraw

SIZE = 256


def build():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=54, fill=(26, 20, 38, 255), outline=(226, 69, 92, 255), width=6)
    # ears
    d.polygon([(58, 74), (86, 40), (112, 88)], fill=(226, 69, 92, 255))
    d.polygon([(198, 74), (170, 40), (144, 88)], fill=(226, 69, 92, 255))
    # head
    d.polygon([(128, 62), (196, 108), (176, 186), (128, 218), (80, 186), (60, 108)], fill=(226, 69, 92, 255))
    # muzzle
    d.polygon([(128, 140), (168, 168), (128, 206), (88, 168)], fill=(243, 196, 107, 255))
    # eyes
    d.polygon([(96, 118), (118, 110), (114, 134)], fill=(20, 16, 32, 255))
    d.polygon([(160, 118), (138, 110), (142, 134)], fill=(20, 16, 32, 255))
    # nose
    d.ellipse((118, 166, 138, 184), fill=(20, 16, 32, 255))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "wolf.ico")
    img.save(path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    img.resize((256, 256), Image.LANCZOS).save(os.path.join(out, "wolf.png"))
    print("wrote", path)


if __name__ == "__main__":
    build()
