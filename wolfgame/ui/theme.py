"""Colours, fonts and canvas drawing helpers."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ..config import C

FAMILY = "Microsoft YaHei UI"
_MONO = "Cascadia Mono"


def pick_fonts():
    global FAMILY
    try:
        families = set(tkfont.families())
    except tk.TclError:
        families = set()
    for candidate in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Segoe UI"):
        if candidate in families:
            FAMILY = candidate
            break
    return FAMILY


def f(size: int = 12, bold: bool = False, underline: bool = False) -> tuple:
    styles = []
    if bold:
        styles.append("bold")
    if underline:
        styles.append("underline")
    return (FAMILY, size, " ".join(styles)) if styles else (FAMILY, size)


def init_ttk(root):
    """Dark, slim scrollbars for every ttk.Scrollbar in the app."""
    try:
        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Wolf.Vertical.TScrollbar",
            background=C["line"],
            troughcolor=C["bg2"],
            bordercolor=C["bg2"],
            darkcolor=C["line"],
            lightcolor=C["line"],
            arrowcolor=C["muted"],
            gripcount=0,
            width=8,
        )
        style.map(
            "Wolf.Vertical.TScrollbar",
            background=[("active", C["dim"]), ("pressed", C["muted"])],
        )
    except tk.TclError:
        pass


def mono(size: int = 12, bold: bool = False) -> tuple:
    return (_MONO, size, "bold") if bold else (_MONO, size)


def rounded_rect(canvas: tk.Canvas, x1, y1, x2, y2, r=16, **kw):
    """Draw a smooth rounded rectangle and return the item id."""
    r = min(r, abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kw)


def vertical_gradient(canvas: tk.Canvas, w: int, h: int, top: str, bottom: str, steps: int = 60, tag: str = ""):
    """Paint a vertical gradient by stacking thin rectangles."""
    t = tuple(int(top[i : i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(bottom[i : i + 2], 16) for i in (1, 3, 5))
    band = max(1, h // steps)
    for i in range(0, h, band):
        k = i / max(1, h)
        col = "#%02x%02x%02x" % tuple(int(t[j] + (b[j] - t[j]) * k) for j in range(3))
        canvas.create_rectangle(0, i, w, i + band + 1, outline="", fill=col, tags=(tag,) if tag else ())


def mix(color: str, other: str, k: float) -> str:
    a = tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(other[i : i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def lighten(color: str, k: float = 0.12) -> str:
    return mix(color, "#ffffff", k)


def darken(color: str, k: float = 0.15) -> str:
    return mix(color, "#000000", k)


def avatar_color(seat: int) -> str:
    from ..config import SEAT_COLORS

    if not seat:
        return C["muted"]
    return SEAT_COLORS[(seat - 1) % len(SEAT_COLORS)]


def draw_avatar(canvas: tk.Canvas, cx, cy, r, color, text, fg="#ffffff", font_size=13):
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline="")
    canvas.create_text(cx, cy, text=text, fill=fg, font=f(font_size, True))
