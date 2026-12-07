"""Role card rendering shared by the match screen and the role gallery."""

from __future__ import annotations

import tkinter as tk

from ..config import C
from ..roles import ROLES
from .theme import f, rounded_rect
from .widgets import RButton, ScrollFrame


def _block(parent, title: str, text: str, color: str):
    tk.Label(parent, text=title, bg=C["card"], fg=color, font=f(11, True)).pack(anchor="w", pady=(12, 2))
    tk.Label(
        parent,
        text=text,
        bg=C["card"],
        fg=C["text"],
        font=f(10),
        wraplength=520,
        justify="left",
        anchor="w",
    ).pack(anchor="w")


def role_detail_window(app, role: str, extras: list[tuple[str, str, str]] | None = None):
    """Open the full role card for ``role``.

    ``extras`` lets the match screen append live information such as the wolf
    pack, seer results, lovers or the gravekeeper's findings.
    """
    data = ROLES[role][app.lang]
    color = ROLES[role]["color"]
    t = app.t

    win = tk.Toplevel(app)
    win.title(data["name"])
    win.configure(bg=C["bg"])
    win.geometry("620x660")
    win.minsize(520, 460)
    win.transient(app)
    try:
        win.grab_set()
    except tk.TclError:
        pass

    head = tk.Frame(win, bg=C["bg"])
    head.pack(fill="x", padx=26, pady=(22, 6))
    badge = tk.Canvas(head, width=64, height=64, bg=C["bg"], highlightthickness=0, bd=0)
    badge.pack(side="left")
    rounded_rect(badge, 2, 2, 62, 62, r=18, fill=color, outline="")
    badge.create_text(32, 33, text=data["name"][:1], fill="#1a1424", font=f(26, True))
    title_box = tk.Frame(head, bg=C["bg"])
    title_box.pack(side="left", padx=16, fill="x", expand=True)
    tk.Label(title_box, text=data["name"], bg=C["bg"], fg=color, font=f(24, True)).pack(anchor="w")
    tk.Label(title_box, text=data["camp"], bg=C["bg"], fg=C["muted"], font=f(11)).pack(anchor="w", pady=(2, 0))

    card = tk.Frame(win, bg=C["card"], highlightbackground=C["line"], highlightthickness=1, bd=0)
    card.pack(fill="both", expand=True, padx=26, pady=(6, 10))
    body = ScrollFrame(card, bg=C["card"])
    body.pack(fill="both", expand=True, padx=(16, 4), pady=10)
    inner = body.inner
    _block(inner, t("role.intro"), data["intro"], color)
    _block(inner, t("role.how"), data["how"], color)
    _block(inner, t("role.tips"), data["tips"], color)
    for title, text, tone in extras or []:
        if text:
            _block(inner, title, text, tone)

    RButton(win, t("common.close"), win.destroy, width=150, height=42, bg=C["card2"]).pack(pady=(0, 18))
    win.bind("<Escape>", lambda _e: win.destroy())
    return win


def role_tile(parent, app, role: str, on_pick, width: int = 168, height: int = 120):
    """One clickable tile in the role gallery."""
    data = ROLES[role][app.lang]
    color = ROLES[role]["color"]

    tile = tk.Frame(parent, bg=C["card2"], highlightbackground=C["line"], highlightthickness=1, bd=0,
                    width=width, height=height, cursor="hand2")
    tile.pack_propagate(False)
    badge = tk.Canvas(tile, width=30, height=30, bg=C["card2"], highlightthickness=0, bd=0, cursor="hand2")
    badge.pack(anchor="w", padx=12, pady=(10, 4))
    rounded_rect(badge, 1, 1, 29, 29, r=9, fill=color, outline="")
    badge.create_text(15, 16, text=data["name"][:1], fill="#1a1424", font=f(13, True))
    name = tk.Label(tile, text=data["name"], bg=C["card2"], fg=color, font=f(13, True), cursor="hand2")
    name.pack(anchor="w", padx=12)
    camp = tk.Label(tile, text=data["camp"], bg=C["card2"], fg=C["muted"], font=f(9), cursor="hand2")
    camp.pack(anchor="w", padx=12, pady=(1, 8))

    def click(_e=None):
        on_pick(role)
        return "break"

    widgets = [tile, badge, name, camp]
    for w in widgets:
        w.bind("<Button-1>", click)
        w.bind("<Enter>", lambda _e, ws=widgets: [x.configure(bg=C["card"]) for x in ws])
        w.bind("<Leave>", lambda _e, ws=widgets: [x.configure(bg=C["card2"]) for x in ws])
    return tile
