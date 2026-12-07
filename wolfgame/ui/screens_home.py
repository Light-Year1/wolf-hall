"""Splash, nickname, main menu, language, settings, tutorial and profile."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox

from ..config import APP_VERSION, C
from ..roles import ROLES
from .rolecard import role_detail_window, role_tile
from .theme import darken, f, lighten, rounded_rect, vertical_gradient
from .widgets import Card, Chip, IconBadge, NavCard, RButton, ScrollFrame


# --------------------------------------------------------------- helpers ----
def goto_join(app):
    from .screens_room import JoinRoomScreen

    app.show(JoinRoomScreen)


def goto_create(app):
    from .screens_room import CreateRoomScreen

    app.show(CreateRoomScreen)


def page_header(app, parent, title: str, back=None, subtitle: str = ""):
    bar = tk.Frame(parent, bg=C["bg"])
    bar.pack(fill="x", padx=40, pady=(26, 10))
    if back is not None:
        RButton(bar, "‹  " + app.t("common.back"), back, width=104, height=38, bg=C["card2"], size=11).pack(
            side="left", padx=(0, 18)
        )
    box = tk.Frame(bar, bg=C["bg"])
    box.pack(side="left")
    tk.Label(box, text=title, bg=C["bg"], fg=C["text"], font=f(24, True), anchor="w").pack(anchor="w")
    if subtitle:
        tk.Label(box, text=subtitle, bg=C["bg"], fg=C["muted"], font=f(11), anchor="w").pack(anchor="w", pady=(2, 0))
    return bar


class SplashScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        self.canvas = tk.Canvas(self, bg=C["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.progress = 0.0
        self.ready = False
        self.entered = False
        self.canvas.bind("<Configure>", lambda e: self._draw())
        self.app.bind("<Key>", self._on_key)
        self.app.bind("<Button-1>", self._on_click)
        self.after(40, self._tick)
        self.after(300, self._draw)

    @property
    def t(self):
        return self.app.t

    def _draw(self):
        c = self.canvas
        w = max(1, c.winfo_width())
        h = max(1, c.winfo_height())
        c.delete("all")
        vertical_gradient(c, w, h, "#1a1426", "#0e0b14", 70)

        cx, cy = w / 2, h / 2 - 90
        c.create_oval(cx - 86, cy - 86, cx + 86, cy + 86, fill="#241d38", outline="#33284d", width=2)
        c.create_oval(cx - 60, cy - 60, cx + 60, cy + 60, fill="#2c2244", outline="")
        c.create_text(cx, cy, text="🐺", font=("Segoe UI Emoji", 62))
        c.create_text(cx, cy + 118, text=self.t("app.title"), fill=C["text"], font=f(40, True))
        c.create_text(cx, cy + 188, text=self.t("app.subtitle"), fill=C["muted"], font=f(13))

        bw, bh = 460, 10
        bx, by = cx - bw / 2, h - 150
        rounded_rect(c, bx, by, bx + bw, by + bh, r=5, fill="#2a2340", outline="")
        fill_w = max(0.0, min(1.0, self.progress)) * bw
        if fill_w > 4:
            rounded_rect(c, bx, by, bx + fill_w, by + bh, r=5, fill=C["accent"], outline="")
        label = self.t("splash.press_any") if self.ready else self.t("splash.loading")
        c.create_text(cx, by + 42, text=label, fill=C["text"] if self.ready else C["muted"],
                      font=f(13, self.ready))
        if self.ready:
            c.create_text(cx, h - 58, text=self.t("splash.tip"), fill=C["dim"], font=f(10))
        c.create_text(w - 24, h - 24, text=f"V{APP_VERSION}", fill=C["dim"], font=f(9), anchor="se")

    def _tick(self):
        if self.progress < 1.0:
            self.progress = min(1.0, self.progress + 0.035)
            self._draw()
            self.after(40, self._tick)
        if not self.ready:
            self.ready = True
            self._draw()

    def _on_key(self, _e):
        self._enter()

    def _on_click(self, _e):
        self._enter()

    def _enter(self):
        if not self.ready or self.entered:
            return
        self.entered = True
        self.app.unbind("<Key>")
        self.app.unbind("<Button-1>")
        if self.app.store.nickname:
            self.app.show(MenuScreen)
        else:
            self.app.show(NicknameScreen)


class NicknameScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        self.bg = tk.Canvas(self, bg=C["bg"], highlightthickness=0)
        self.bg.pack(fill="both", expand=True)

        wrap = tk.Frame(self.bg, bg=C["bg"])
        self._win = self.bg.create_window(0, 0, window=wrap, anchor="center", width=560)

        def on_resize(e):
            self.bg.coords(self._win, e.width / 2, e.height * 0.46)

        self.bg.bind("<Configure>", on_resize)

        tk.Label(wrap, text=app.t("setup.title"), bg=C["bg"], fg=C["text"], font=f(30, True)).pack(pady=(0, 6))
        tk.Label(
            wrap,
            text=app.t("setup.subtitle"),
            bg=C["bg"],
            fg=C["muted"],
            font=f(11),
            wraplength=460,
            justify="center",
        ).pack(pady=(0, 26))

        card = Card(wrap, bg=C["card"], pad=24)
        card.pack(fill="x", padx=22, ipady=10)
        self.entry = tk.Entry(
            card,
            bg=C["card2"],
            fg=C["text"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            highlightcolor=C["accent"],
            font=f(15),
            justify="center",
        )
        self.entry.pack(fill="x", padx=22, pady=(18, 10), ipady=10)
        self.entry.insert(0, "")
        self.entry.focus_set()
        self.err = tk.Label(card, text="", bg=C["card"], fg=C["danger"], font=f(10))
        self.err.pack()
        self.btn = RButton(card, app.t("setup.enter"), self._submit, width=420, height=48, bg=C["accent"])
        self.btn.pack(pady=(6, 18))
        self.entry.bind("<Return>", lambda e: self._submit())

    def _submit(self):
        name = self.entry.get().strip()
        if not (1 <= len(name) <= 12):
            self.err.configure(text=self.app.t("setup.err"))
            return
        self.app.store.nickname = name
        self.app.show(MenuScreen)


class MenuCard(tk.Canvas):
    def __init__(self, master, title="", subtitle="", accent="", command=None, icon="", **kwargs):
        super().__init__(
            master,
            bg=C["card"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            **kwargs,
        )
        self.title = title
        self.subtitle = subtitle
        self.accent = accent
        self.command = command
        self.icon = icon
        self.hover = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Configure>", lambda e: self._draw())

    def _enter(self, _e):
        self.hover = True
        self._draw()

    def _leave(self, _e):
        self.hover = False
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() if self.winfo_width() > 1 else 300
        h = self.winfo_height() if self.winfo_height() > 1 else 180
        fill = lighten(C["card"], 0.05) if self.hover else C["card"]
        rounded_rect(self, 1, 1, w - 1, h - 1, r=18, fill=fill, outline=C["line"])
        rounded_rect(self, 1, 1, 6, h - 1, r=3, fill=self.accent, outline="")
        self.create_oval(26, 24, 82, 80, fill=darken(self.accent, 0.55), outline="")
        self.create_text(54, 52, text=self.icon, font=("Segoe UI Emoji", 22), fill=self.accent)
        self.create_text(26, 104, text=self.title, anchor="w", fill=C["text"], font=f(19, True))
        self.create_text(26, 138, text=self.subtitle, anchor="w", fill=C["muted"], font=f(11))
        self.create_text(w - 30, h - 28, text="›", anchor="e", fill=self.accent, font=f(22, True))


class MenuScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        head = tk.Frame(self, bg=C["bg"])
        head.pack(fill="x", padx=44, pady=(34, 18))
        left = tk.Frame(head, bg=C["bg"])
        left.pack(side="left")
        tk.Label(left, text=app.t("menu.hello") + "，", bg=C["bg"], fg=C["muted"], font=f(12)).pack(anchor="w")
        tk.Label(left, text=app.store.nickname, bg=C["bg"], fg=C["text"], font=f(30, True)).pack(anchor="w")
        right = tk.Frame(head, bg=C["bg"])
        right.pack(side="right")
        Chip(right, app.t("app.title"), 118, 32, bg=C["card"], fg=C["gold"], parent_bg=C["bg"]).pack(side="right")

        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=44, pady=(0, 30))
        for col in range(3):
            body.columnconfigure(col, weight=1, uniform="menu")
        body.rowconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        cards = [
            ("multiplayer", 0, 0, 2, C["accent"], "🐺"),
            ("language", 0, 2, 1, C["blue"], "🌐"),
            ("settings", 1, 0, 1, C["purple"], "⚙"),
            ("tutorial", 1, 1, 1, C["gold"], "📖"),
            ("profile", 1, 2, 1, C["green"], "👤"),
        ]
        targets = {
            "multiplayer": MultiplayerScreen,
            "language": LanguageScreen,
            "settings": SettingsScreen,
            "tutorial": TutorialScreen,
            "profile": ProfileScreen,
        }
        for key, row, col, span, accent, icon in cards:
            card = MenuCard(
                body,
                app.t(f"menu.{key}"),
                app.t(f"menu.{key}_sub"),
                accent,
                lambda k=key: app.show(targets[k]),
                icon=icon,
            )
            card.grid(row=row, column=col, columnspan=span, sticky="nsew", padx=9, pady=9)

        foot = tk.Frame(self, bg=C["bg"])
        foot.pack(fill="x", padx=48, pady=(0, 16))
        tk.Label(foot, text=app.t("splash.tip"), bg=C["bg"], fg=C["dim"], font=f(9), anchor="w").pack(side="left")


class LanguageScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("lang.title"), back=lambda: app.show(MenuScreen),
                    subtitle=app.t("lang.hint"))
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=44, pady=10)
        for code, label_key in (("zh", "lang.zh"), ("en", "lang.en")):
            self._option(body, code, app.t(label_key))

    def _option(self, parent, code, label):
        selected = self.app.lang == code
        bg = darken(C["accent"], 0.55) if selected else C["card"]
        card = tk.Frame(
            parent,
            bg=bg,
            highlightbackground=C["accent"] if selected else C["line"],
            highlightthickness=2 if selected else 1,
        )
        card.pack(fill="x", pady=6, ipady=6)
        box = tk.Frame(card, bg=card["bg"])
        box.pack(fill="x", padx=26, pady=16)
        tk.Label(box, text=label, bg=card["bg"], fg=C["text"], font=f(18, True)).pack(side="left")
        if selected:
            tk.Label(box, text="✓", bg=card["bg"], fg=C["accent"], font=f(20, True)).pack(side="right")
        else:
            tk.Label(box, text="选择" if self.app.lang == "zh" else "Select", bg=card["bg"],
                     fg=C["muted"], font=f(11)).pack(side="right")
        for widget in (card, box):
            widget.bind("<Button-1>", lambda e, c=code: self.app.set_lang(c))
        for child in box.winfo_children():
            child.bind("<Button-1>", lambda e, c=code: self.app.set_lang(c))


class SettingsScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("settings.title"), back=lambda: app.show(MenuScreen))

        body = ScrollFrame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(0, 20))
        inner = body.inner

        # nickname
        card = Card(inner, bg=C["card"])
        card.pack(fill="x", pady=8)
        self._card_head(card, "名", C["accent2"], app.t("settings.nickname"), app.t("settings.nickname_sub"))
        row = tk.Frame(card, bg=C["card"])
        row.pack(fill="x", padx=24, pady=(0, 20))
        self.entry = tk.Entry(
            row,
            bg=C["card2"],
            fg=C["text"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            highlightcolor=C["accent"],
            font=f(13),
        )
        self.entry.insert(0, app.store.nickname)
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 12))
        RButton(row, app.t("settings.save"), self._save_name, width=110, height=42, bg=C["accent"]).pack(side="left")
        self.saved = tk.Label(card, text="", bg=C["card"], fg=C["green"], font=f(10))
        self.saved.pack(anchor="w", padx=26, pady=(0, 10))

        # voice
        card2 = Card(inner, bg=C["card"])
        card2.pack(fill="x", pady=8)
        self._card_head(card2, "声", C["green"], app.t("settings.voice"), app.t("settings.voice_sub"))
        line = tk.Frame(card2, bg=C["card"])
        line.pack(fill="x", padx=24, pady=(0, 14))
        from ..voice import VoiceClient  # noqa: F401

        mic_ok = self._mic_ok()
        tk.Label(
            line,
            text="🎙  " + (app.t("settings.mic_ok") if mic_ok else app.t("settings.mic_missing")),
            bg=C["card"],
            fg=C["green"] if mic_ok else C["danger"],
            font=f(11),
        ).pack(side="left")
        self.voice_btn = RButton(
            line,
            app.t("settings.voice_on") if app.voice_on else app.t("settings.voice_off"),
            self._toggle_voice,
            width=150,
            height=38,
            bg=C["green"] if app.voice_on else C["line"],
            size=11,
        )
        self.voice_btn.pack(side="right")

        # network / automatic port mapping
        card_net = Card(inner, bg=C["card"])
        card_net.pack(fill="x", pady=8)
        self._card_head(card_net, "网", C["blue"], app.t("settings.network"), app.t("settings.network_sub"))
        nat_row = tk.Frame(card_net, bg=C["card"])
        nat_row.pack(fill="x", padx=24, pady=(0, 8))
        tk.Label(nat_row, text=app.t("settings.nat"), bg=C["card"], fg=C["text"], font=f(11)).pack(side="left")
        nat_on = self.app.store.port_mapping
        self.nat_btn = RButton(
            nat_row,
            app.t("settings.nat_on") if nat_on else app.t("settings.nat_off"),
            self._toggle_nat,
            width=150,
            height=38,
            bg=C["green"] if nat_on else C["line"],
            size=11,
        )
        self.nat_btn.pack(side="right")
        tk.Label(
            card_net,
            text=app.t("settings.nat_hint"),
            bg=C["card"],
            fg=C["muted"],
            font=f(10),
            wraplength=860,
            justify="left",
        ).pack(anchor="w", padx=24, pady=(0, 8))

        port_row = tk.Frame(card_net, bg=C["card"])
        port_row.pack(fill="x", padx=24, pady=(6, 4))
        tk.Label(port_row, text=app.t("settings.port"), bg=C["card"], fg=C["text"], font=f(11)).pack(side="left")
        self.port_entry = tk.Entry(
            port_row,
            bg=C["card2"],
            fg=C["text"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            highlightcolor=C["accent"],
            font=f(12),
            width=12,
            justify="center",
        )
        fixed = self.app.store.fixed_port
        if fixed:
            self.port_entry.insert(0, str(fixed))
        self.port_entry.pack(side="left", padx=(14, 10), ipady=6)
        tk.Label(port_row, text=app.t("settings.port_ph"), bg=C["card"], fg=C["dim"], font=f(9)).pack(side="left")
        RButton(port_row, app.t("settings.save"), self._save_port, width=100, height=36, bg=C["card2"], size=10).pack(
            side="right"
        )
        self.port_saved = tk.Label(card_net, text="", bg=C["card"], fg=C["green"], font=f(10))
        self.port_saved.pack(anchor="w", padx=26)
        tk.Label(
            card_net,
            text=app.t("settings.port_hint"),
            bg=C["card"],
            fg=C["muted"],
            font=f(10),
            wraplength=860,
            justify="left",
        ).pack(anchor="w", padx=24, pady=(4, 18))

        # speech input
        card3 = Card(inner, bg=C["card"])
        card3.pack(fill="x", pady=8)
        self._card_head(card3, "语", C["purple"], app.t("settings.asr"), app.t("settings.asr_sub"))
        from ..asr import probe

        info = probe()
        tk.Label(
            card3,
            text=("✅  " if info.get("ok") else "❌  ")
            + (app.t("settings.asr_ok") if info.get("ok") else app.t("settings.asr_no")),
            bg=C["card"],
            fg=C["green"] if info.get("ok") else C["dim"],
            font=f(11),
        ).pack(anchor="w", padx=26, pady=(0, 16))

        # data
        card4 = Card(inner, bg=C["card"])
        card4.pack(fill="x", pady=8)
        self._card_head(card4, "存", C["gold"], app.t("settings.data"), app.t("settings.data_sub"))
        row4 = tk.Frame(card4, bg=C["card"])
        row4.pack(fill="x", padx=24, pady=(0, 18))
        tk.Label(row4, text=self._data_line(), bg=C["card"], fg=C["muted"], font=f(11)).pack(side="left")
        RButton(row4, app.t("settings.clear"), self._clear, width=150, height=38, bg=C["card2"], size=11).pack(
            side="right"
        )

        # about / P2P / credits: whole cards are clickable, each opens a full screen
        NavCard(
            inner,
            app.t("settings.about"),
            app.t("settings.about_body", ver=APP_VERSION),
            glyph="i",
            color=C["blue"],
            command=lambda: app.show(AboutScreen),
        ).pack(fill="x", pady=8)
        NavCard(
            inner,
            app.t("settings.mesh"),
            app.t("settings.nodes_sub"),
            glyph="◎",
            color=C["gold"],
            command=lambda: app.show(NodeScreen),
        ).pack(fill="x", pady=8)
        NavCard(
            inner,
            app.t("settings.credits"),
            app.t("settings.credits_sub"),
            glyph="♥",
            color=C["purple"],
            command=lambda: app.show(CreditsScreen),
        ).pack(fill="x", pady=8)

    def _card_head(self, card, glyph, color, title, sub=""):
        head = tk.Frame(card, bg=C["card"])
        head.pack(fill="x", padx=22, pady=(18, 6))
        IconBadge(head, glyph, color, size=36, parent_bg=C["card"]).pack(side="left")
        box = tk.Frame(head, bg=C["card"])
        box.pack(side="left", padx=12, fill="x", expand=True)
        tk.Label(box, text=title, bg=C["card"], fg=C["text"], font=f(14, True), anchor="w").pack(anchor="w")
        if sub:
            tk.Label(box, text=sub, bg=C["card"], fg=C["muted"], font=f(9), anchor="w").pack(anchor="w")
        return box

    def _mic_ok(self) -> bool:
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            return any(d.get("max_input_channels", 0) > 0 for d in devices)
        except Exception:  # noqa: BLE001
            return False

    def _data_line(self) -> str:
        stats = self.app.store.stats()
        return f"{stats['total']} matches"

    def _save_name(self):
        name = self.entry.get().strip()
        if not (1 <= len(name) <= 12):
            self.saved.configure(text=self.app.t("settings.err"), fg=C["danger"])
            return
        self.app.store.nickname = name
        self.saved.configure(text=self.app.t("settings.saved"), fg=C["green"])
        self.after(1400, lambda: self.saved.configure(text=""))

    def _toggle_voice(self):
        self.app.voice_on = not self.app.voice_on
        if not self.app.voice_on:
            self.app.stop_voice()
        self.voice_btn.set_text(self.app.t("settings.voice_on") if self.app.voice_on else self.app.t("settings.voice_off"))
        self.voice_btn.set_fill(C["green"] if self.app.voice_on else C["line"])

    def _toggle_nat(self):
        on = not self.app.store.port_mapping
        self.app.store.port_mapping = on
        self.nat_btn.set_text(self.app.t("settings.nat_on") if on else self.app.t("settings.nat_off"))
        self.nat_btn.set_fill(C["green"] if on else C["line"])

    def _save_port(self):
        from ..config import PORT_MAX, PORT_MIN

        raw = self.port_entry.get().strip()
        try:
            value = int(raw) if raw else 0
        except ValueError:
            value = -1
        if value == 0 or PORT_MIN <= value <= PORT_MAX:
            self.app.store.fixed_port = value
            self.port_saved.configure(text=self.app.t("settings.port_saved"), fg=C["green"])
            self.after(1600, lambda: self.port_saved.configure(text=""))
        else:
            self.port_saved.configure(text=self.app.t("settings.port_err"), fg=C["danger"])

    def _clear(self):
        if messagebox.askyesno(self.app.t("settings.title"), self.app.t("settings.clear_confirm")):
            self.app.store.clear_matches()
            self.app.rebuild()


class AboutScreen(tk.Frame):
    """Version, how the project was built (including the AI), and the stack."""

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("about.title"), back=lambda: app.show(SettingsScreen))
        body = ScrollFrame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(0, 18))
        inner = body.inner

        hero = Card(inner, bg=C["card"])
        hero.pack(fill="x", pady=(4, 8))
        top = tk.Frame(hero, bg=C["card"])
        top.pack(fill="x", padx=24, pady=(22, 4))
        badge = IconBadge(top, "狼", C["accent"], size=58, parent_bg=C["card"])
        badge.pack(side="left")
        box = tk.Frame(top, bg=C["card"])
        box.pack(side="left", padx=16)
        tk.Label(box, text="狼人酒馆", bg=C["card"], fg=C["text"], font=f(22, True)).pack(anchor="w")
        tk.Label(box, text=app.t("about.tagline"), bg=C["card"], fg=C["muted"], font=f(10)).pack(anchor="w")
        Chip(top, app.t("about.version", ver=APP_VERSION), 110, 32, bg=C["card2"], fg=C["gold"],
             parent_bg=C["card"], size=10).pack(side="right", padx=(0, 4))
        tk.Frame(hero, bg=C["card"], height=12).pack()

        ai = Card(inner, bg=C["card"])
        ai.pack(fill="x", pady=8)
        head = tk.Frame(ai, bg=C["card"])
        head.pack(fill="x", padx=24, pady=(20, 4))
        IconBadge(head, "AI", C["purple"], size=36, parent_bg=C["card"]).pack(side="left")
        tk.Label(head, text=app.t("about.ai_title"), bg=C["card"], fg=C["text"], font=f(15, True)).pack(
            side="left", padx=12)
        tk.Label(ai, text=app.t("about.ai_body"), bg=C["card"], fg=C["muted"], font=f(11), wraplength=860,
                 justify="left").pack(anchor="w", padx=26, pady=(4, 12))
        for label, value, color in (
            (app.t("about.model"), app.t("about.model_value"), C["gold"]),
            (app.t("about.tool"), app.t("about.tool_value"), C["blue"]),
            (app.t("about.author_title"), app.t("about.author_value"), C["green"]),
        ):
            row = tk.Frame(ai, bg=C["card"])
            row.pack(fill="x", padx=26, pady=(0, 6))
            tk.Label(row, text=label, bg=C["card"], fg=C["dim"], font=f(10), width=10, anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=C["card"], fg=color, font=f(11, True), anchor="w").pack(side="left")
        tk.Frame(ai, bg=C["card"], height=14).pack()

        tech = Card(inner, bg=C["card"])
        tech.pack(fill="x", pady=8)
        head2 = tk.Frame(tech, bg=C["card"])
        head2.pack(fill="x", padx=24, pady=(20, 4))
        IconBadge(head2, "堆", C["blue"], size=36, parent_bg=C["card"]).pack(side="left")
        tk.Label(head2, text=app.t("about.tech_title"), bg=C["card"], fg=C["text"], font=f(15, True)).pack(
            side="left", padx=12)
        tk.Label(tech, text=app.t("about.tech_body"), bg=C["card"], fg=C["muted"], font=f(11), wraplength=860,
                 justify="left").pack(anchor="w", padx=26, pady=(4, 18))

        RButton(inner, app.t("about.credits"), lambda: app.show(CreditsScreen), width=220, height=44,
                bg=C["card2"], size=11).pack(anchor="w", pady=(6, 20))


def open_url(url: str):
    """Open a link in the system browser (never in-app)."""
    try:
        import webbrowser

        webbrowser.open(url, new=2)
    except Exception:  # noqa: BLE001 - a missing browser must not crash the UI
        pass


class CreditsScreen(tk.Frame):
    """Third-party components and design references, with clickable links."""

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        from ..credits import by_group

        page_header(
            app,
            self,
            app.t("credits.title"),
            back=lambda: app.show(SettingsScreen),
            subtitle=app.t("credits.intro"),
        )
        body = ScrollFrame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(0, 20))
        inner = body.inner

        for group, title_key in (
            ("component", "credits.group_component"),
            ("inspiration", "credits.group_inspiration"),
        ):
            entries = by_group(group)
            if not entries:
                continue
            tk.Label(inner, text=app.t(title_key), bg=C["bg"], fg=C["text"], font=f(15, True)).pack(
                anchor="w", padx=4, pady=(14, 6)
            )
            for item in entries:
                self._entry(inner, item)

        tk.Label(
            inner,
            text=app.t("credits.footer"),
            bg=C["bg"],
            fg=C["dim"],
            font=f(10),
            wraplength=900,
            justify="left",
        ).pack(anchor="w", padx=6, pady=(14, 30))

    def _entry(self, parent, item):
        app = self.app
        card = Card(parent, bg=C["card"])
        card.pack(fill="x", pady=4)
        head = tk.Frame(card, bg=C["card"])
        head.pack(fill="x", padx=20, pady=(14, 2))
        tk.Label(head, text=item["name"], bg=C["card"], fg=C["text"], font=f(13, True)).pack(side="left")
        tk.Label(
            head,
            text=f"{item['license']}",
            bg=C["card2"],
            fg=C["muted"],
            font=f(9),
            padx=8,
            pady=2,
        ).pack(side="left", padx=10)
        tk.Label(
            card,
            text=f"{app.t('credits.author')}: {item['author']}",
            bg=C["card"],
            fg=C["muted"],
            font=f(10),
        ).pack(anchor="w", padx=20)
        use = item.get("use_zh") if app.lang == "zh" else item.get("use_en")
        if use:
            tk.Label(
                card,
                text=use,
                bg=C["card"],
                fg=C["text"],
                font=f(10),
                wraplength=860,
                justify="left",
            ).pack(anchor="w", padx=20, pady=(4, 2))
        link = tk.Label(
            card,
            text=item["url"],
            bg=C["card"],
            fg=C["blue"],
            font=f(10, True, underline=True),
            cursor="hand2",
        )
        link.pack(anchor="w", padx=20, pady=(0, 14))
        link.bind("<Button-1>", lambda _e, url=item["url"]: open_url(url))


class NodeScreen(tk.Frame):
    """Pick a rendezvous node, subscribe to a public list, or add one by hand."""

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        self._build()

    # ------------------------------------------------------------------ ui
    def _build(self):
        app = self.app
        from ..node_feed import age_text, is_stale, load_cache
        from ..nodes import all_nodes

        self.cache = load_cache()
        feed_url = app.store.node_feed_url
        feed_nodes = self.cache.get("nodes") or []
        self.nodes = all_nodes(app.store.mesh_nodes, feed_nodes)

        page_header(
            app,
            self,
            app.t("nodes.title"),
            back=lambda: app.show(SettingsScreen),
            subtitle=app.t("nodes.hint"),
        )
        body = ScrollFrame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(0, 20))
        self.inner = body.inner

        current = app.store.mesh_node
        if not current and self.nodes:
            current = self.nodes[0]["name"]

        self._feed_card(feed_url, feed_nodes, age_text(self.cache, app.lang))

        for source, label in (
            ("builtin", app.t("nodes.builtin")),
            ("feed", app.t("nodes.feed_section")),
            ("custom", app.t("nodes.custom")),
        ):
            group = [n for n in self.nodes if n.get("source") == source]
            if not group:
                continue
            self._section_label(label)
            for node in group:
                self._row(node, node["name"] == current, source == "custom")
        if not [n for n in self.nodes if n.get("source") == "custom"]:
            self._section_label(app.t("nodes.custom"))
            tk.Label(self.inner, text=app.t("nodes.empty"), bg=C["bg"], fg=C["dim"], font=f(10)).pack(
                anchor="w", padx=8, pady=(0, 8)
            )

        self._add_form()

        # Refresh in the background when the cached list is old.
        if feed_url and is_stale(self.cache):
            self._refresh(feed_url)

    def _feed_card(self, feed_url, feed_nodes, age):
        app = self.app
        card = Card(self.inner, bg=C["card"])
        card.pack(fill="x", pady=(10, 4))
        tk.Label(card, text=app.t("nodes.feed_title"), bg=C["card"], fg=C["text"], font=f(13, True)).pack(
            anchor="w", padx=18, pady=(14, 2)
        )
        tk.Label(card, text=app.t("nodes.feed_hint"), bg=C["card"], fg=C["muted"], font=f(9),
                 wraplength=820, justify="left").pack(anchor="w", padx=18)
        if app.store.node_feed_is_default:
            tk.Label(card, text=app.t("nodes.feed_default"), bg=C["card"], fg=C["gold"], font=f(9),
                     wraplength=820, justify="left").pack(anchor="w", padx=18, pady=(2, 0))

        form = tk.Frame(card, bg=C["card"])
        form.pack(fill="x", padx=18, pady=(8, 4))
        self.feed_entry = tk.Entry(
            form,
            bg=C["card2"],
            fg=C["text"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            highlightcolor=C["accent"],
            font=f(10),
        )
        if feed_url:
            self.feed_entry.insert(0, feed_url)
        self.feed_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        RButton(form, app.t("nodes.feed_save"), self._save_feed, width=90, height=34, bg=C["card2"],
                size=10).pack(side="left", padx=(0, 8))
        RButton(form, app.t("nodes.feed_refresh"), lambda: self._refresh(app.store.node_feed_url),
                width=110, height=34, bg=C["accent"], size=10).pack(side="left")

        if not feed_url:
            status = app.t("nodes.feed_none")
        elif feed_nodes:
            status = app.t("nodes.feed_status", age=age, n=len(feed_nodes))
        else:
            status = app.t("nodes.feed_empty")
        msg = getattr(self.app, "_node_feed_msg", "")
        self.feed_status = tk.Label(card, text=msg or status, bg=C["card"],
                                    fg=C["green"] if msg else C["dim"], font=f(9))
        self.feed_status.pack(anchor="w", padx=18, pady=(2, 14))

    def _section_label(self, text):
        tk.Label(self.inner, text=text, bg=C["bg"], fg=C["text"], font=f(15, True)).pack(
            anchor="w", padx=4, pady=(14, 6)
        )

    def _row(self, node, active, custom):
        app = self.app
        card = Card(self.inner, bg=C["card"])
        card.pack(fill="x", pady=4)
        row = tk.Frame(card, bg=C["card"])
        row.pack(fill="x", padx=18, pady=12)
        tag = tk.Frame(row, bg=C["card"])
        tag.pack(side="left")
        tk.Label(tag, text=node["name"], bg=C["card"], fg=C["text"], font=f(12, True)).pack(anchor="w")
        from ..nodes import node_uri

        tk.Label(
            tag, text=node_uri(node), bg=C["card"], fg=C["muted"], font=f(9)
        ).pack(anchor="w")

        if active:
            tk.Label(
                row,
                text=app.t("nodes.in_use"),
                bg=C["card"],
                fg=C["green"],
                font=f(10, True),
            ).pack(side="right", padx=(8, 6))
        else:
            RButton(
                row,
                app.t("nodes.use"),
                lambda n=node: self._select(n),
                width=88,
                height=34,
                bg=C["card2"],
                size=10,
            ).pack(side="right", padx=(8, 6), pady=2)
        if custom:
            RButton(
                row,
                app.t("nodes.delete"),
                lambda n=node: self._delete(n),
                width=76,
                height=34,
                bg=C["card2"],
                size=10,
            ).pack(side="right", padx=4)

    # -------------------------------------------------------------- actions
    def _save_feed(self):
        import threading

        app = self.app
        typed = self.feed_entry.get().strip()
        if typed and not typed.startswith(("http://", "https://")):
            self.feed_status.configure(text=app.t("nodes.feed_bad"), fg=C["danger"])
            return
        app.store.node_feed_url = typed  # blank means "use the default"
        app._node_feed_msg = ""
        self.feed_status.configure(text=app.t("nodes.feed_updating"), fg=C["muted"])
        threading.Thread(
            target=self._refresh_worker, args=(app.store.node_feed_url,), daemon=True
        ).start()

    def _refresh(self, url):
        import threading

        if not url:
            self.feed_status.configure(text=self.app.t("nodes.feed_none"), fg=C["dim"])
            return
        self.feed_status.configure(text=self.app.t("nodes.feed_updating"), fg=C["muted"])
        threading.Thread(target=self._refresh_worker, args=(url,), daemon=True).start()

    def _refresh_worker(self, url):
        from ..node_feed import refresh

        result = refresh(url, force=True)
        app = self.app

        def done():
            if result.get("error"):
                app._node_feed_msg = app.t("nodes.feed_err", err=str(result["error"])[:80])
            else:
                app._node_feed_msg = app.t("nodes.feed_ok", n=len(result.get("nodes") or []))
                app.after(2600, lambda: setattr(app, "_node_feed_msg", ""))
            app.show(NodeScreen)

        try:
            app.call_soon(done)
        except Exception:  # noqa: BLE001 - window closed mid-flight
            pass

    def _select(self, node):
        self.app.store.mesh_node = node["name"]
        self.app._node_feed_msg = ""
        self.app.show(NodeScreen)

    def _delete(self, node):
        keep = [n for n in self.app.store.mesh_nodes if not (n["host"] == node["host"] and n["port"] == node["port"])]
        self.app.store.mesh_nodes = keep
        if self.app.store.mesh_node == node["name"]:
            self.app.store.mesh_node = ""
        self.app.show(NodeScreen)

    def _add_form(self):
        app = self.app
        card = Card(self.inner, bg=C["card"])
        card.pack(fill="x", pady=(10, 20))
        tk.Label(card, text=app.t("nodes.add"), bg=C["card"], fg=C["text"], font=f(13, True)).pack(
            anchor="w", padx=18, pady=(14, 6)
        )
        form = tk.Frame(card, bg=C["card"])
        form.pack(fill="x", padx=18, pady=(0, 6))

        def field(label, width):
            tk.Label(form, text=label, bg=C["card"], fg=C["muted"], font=f(9)).pack(side="left", padx=(0, 6))
            entry = tk.Entry(
                form,
                bg=C["card2"],
                fg=C["text"],
                insertbackground=C["text"],
                bd=0,
                highlightthickness=1,
                highlightbackground=C["line"],
                highlightcolor=C["accent"],
                font=f(11),
                width=width,
            )
            entry.pack(side="left", ipady=6, padx=(0, 12))
            return entry

        self.host_entry = field(app.t("nodes.add_host"), 24)
        self.port_entry = field(app.t("nodes.add_port"), 7)
        self.port_entry.insert(0, "11010")
        self.name_entry = field(app.t("nodes.add_name"), 14)

        self.err = tk.Label(card, text="", bg=C["card"], fg=C["danger"], font=f(10))
        self.err.pack(anchor="w", padx=20)
        RButton(card, app.t("nodes.add"), self._add, width=110, height=38, bg=C["accent"], size=11).pack(
            anchor="w", padx=18, pady=(4, 16)
        )

    def _add(self):
        from ..nodes import normalize_node

        node = normalize_node(
            {
                "name": self.name_entry.get().strip(),
                "host": self.host_entry.get().strip(),
                "port": self.port_entry.get().strip() or "11010",
            }
        )
        if not node:
            self.err.configure(text=self.app.t("nodes.err"))
            return
        self.app.store.mesh_nodes = self.app.store.mesh_nodes + [node]
        self.app.show(NodeScreen)


class TutorialScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        self.page = int(kwargs.pop("page", 0))
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("tut.title"), back=lambda: app.show(MenuScreen))
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(4, 24))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        nav = tk.Frame(body, bg=C["bg"])
        nav.grid(row=0, column=0, sticky="nsw", padx=(0, 18))
        self.nav_buttons = []
        for i in range(5):
            btn = RButton(
                nav,
                app.t(f"tut.p{i + 1}_title"),
                lambda i=i: self._go(i),
                width=230,
                height=44,
                bg=C["card2"],
                size=11,
                bold=False,
            )
            btn.pack(pady=4)
            self.nav_buttons.append(btn)

        self.card = Card(body, bg=C["card"])
        self.card.grid(row=0, column=1, sticky="nsew")
        self.title_lbl = tk.Label(self.card, text="", bg=C["card"], fg=C["text"], font=f(20, True), justify="left")
        self.title_lbl.pack(anchor="w", padx=34, pady=(30, 10))
        self.scroll = ScrollFrame(self.card, bg=C["card"])
        self.scroll.pack(fill="both", expand=True, padx=(10, 0), pady=(0, 6))
        self.body_lbl = tk.Label(
            self.scroll.inner,
            text="",
            bg=C["card"],
            fg=C["muted"],
            font=f(12),
            justify="left",
            anchor="nw",
            wraplength=760,
        )
        self.body_lbl.pack(anchor="w", padx=24, pady=(0, 10))
        self.roles_holder = tk.Frame(self.scroll.inner, bg=C["card"])
        self.roles_holder.pack(fill="both", expand=True, padx=24, pady=(4, 10))
        nav2 = tk.Frame(self.card, bg=C["card"])
        nav2.pack(fill="x", padx=34, pady=(0, 22))
        self.prev = RButton(nav2, app.t("tut.prev"), lambda: self._go(self.page - 1), width=110, height=40, bg=C["card2"], size=11)
        self.prev.pack(side="left")
        self.next = RButton(nav2, app.t("tut.next"), lambda: self._go(self.page + 1), width=110, height=40, bg=C["accent"], size=11)
        self.next.pack(side="right")
        self._render()

    def _go(self, page):
        self.page = max(0, min(4, page))
        self._render()

    def _render(self):
        for i, btn in enumerate(self.nav_buttons):
            btn.set_fill(C["accent"] if i == self.page else C["card2"])
        self.title_lbl.configure(text=self.app.t(f"tut.p{self.page + 1}_title"))
        self.body_lbl.configure(text=self.app.t(f"tut.p{self.page + 1}_body"))
        for child in self.roles_holder.winfo_children():
            child.destroy()
        if self.page == 2:
            self.body_lbl.configure(text=self.app.t("tut.p3_body"))
            grid = tk.Frame(self.roles_holder, bg=C["card"])
            grid.pack(anchor="w", fill="x")
            for idx, rid in enumerate(ROLES):
                tile = role_tile(grid, self.app, rid, self._open_role, width=214, height=118)
                tile.grid(row=idx // 3, column=idx % 3, padx=4, pady=4, sticky="nsew")
            for c in range(3):
                grid.columnconfigure(c, weight=1)
        self.prev.set_enabled(self.page > 0)
        self.next.set_enabled(self.page < 4)

    def _open_role(self, role):
        role_detail_window(self.app, role)


class ProfileScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("profile.title"), back=lambda: app.show(MenuScreen))
        stats = app.store.stats()

        row = tk.Frame(self, bg=C["bg"])
        row.pack(fill="x", padx=40, pady=(6, 14))
        for key, value, color in (
            ("profile.total", str(stats["total"]), C["blue"]),
            ("profile.wins", str(stats["wins"]), C["green"]),
            ("profile.winrate", f"{stats['rate']:.1f}%", C["gold"]),
        ):
            card = Card(row, bg=C["card"])
            card.pack(side="left", fill="x", expand=True, padx=6, ipady=10)
            tk.Label(card, text=app.t(key), bg=C["card"], fg=C["muted"], font=f(11)).pack(anchor="w", padx=22, pady=(14, 2))
            tk.Label(card, text=value, bg=C["card"], fg=color, font=f(28, True)).pack(anchor="w", padx=22, pady=(0, 14))

        tk.Label(self, text=app.t("profile.matches"), bg=C["bg"], fg=C["text"], font=f(14, True)).pack(
            anchor="w", padx=46, pady=(6, 4)
        )
        scroll = ScrollFrame(self, bg=C["bg"])
        scroll.pack(fill="both", expand=True, padx=40, pady=(0, 24))
        if not stats["matches"]:
            tk.Label(scroll.inner, text=app.t("profile.none"), bg=C["bg"], fg=C["dim"], font=f(12)).pack(pady=40)
            return
        for match in stats["matches"][:60]:
            self._row(scroll.inner, match)

    def _row(self, parent, match):
        app = self.app
        has_replay = bool(match.get("replay"))
        card = tk.Frame(
            parent,
            bg=C["card"],
            highlightbackground=C["line"],
            highlightthickness=1,
            cursor="hand2" if has_replay else "",
        )
        card.pack(fill="x", pady=4)
        win = bool(match.get("win"))
        role = match.get("role", "villager")
        role_name = ROLES.get(role, ROLES["villager"])[app.lang]["name"]
        color = ROLES.get(role, ROLES["villager"])["color"]
        when = time.strftime("%m-%d %H:%M", time.localtime(match.get("ts") or 0))

        parts = [
            (when, C["muted"], 110, 10),
            (role_name, color, 110, 12),
            (app.t("profile.win") if win else app.t("profile.lose"),
             C["green"] if win else C["danger"], 90, 11),
            (f"{match.get('players', 0)}P", C["dim"], 60, 10),
        ]
        for text, fg, width, size in parts:
            tk.Label(
                card,
                text=text,
                bg=C["card"],
                fg=fg,
                font=f(size, size >= 11),
                width=int(width / 9),
            ).pack(side="left", padx=14, pady=12)
        tk.Label(
            card,
            text=f"{match.get('score', 0):.0f}",
            bg=C["card"],
            fg=C["gold"],
            font=f(16, True),
        ).pack(side="right", padx=18)
        if has_replay:
            tk.Label(
                card,
                text=app.t("result.replay") + " ›",
                bg=C["card"],
                fg=C["blue"],
                font=f(10, True),
            ).pack(side="right", padx=6)

            def open_replay(_event, record=None):
                from .replay import ReplayWindow

                ReplayWindow(app, record.get("replay") or {}, when=when)

            card.bind("<Button-1>", open_replay)
            for child in card.winfo_children():
                child.bind("<Button-1>", open_replay)
        else:
            card.bind("<Button-1>", lambda e: messagebox.showinfo(app.t("profile.title"),
                                                                  app.t("profile.no_replay")))


class MultiplayerScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"], **kwargs)
        self.app = app
        page_header(app, self, app.t("mp.title"), back=lambda: app.show(MenuScreen))
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=44, pady=8)
        for col in range(2):
            body.columnconfigure(col, weight=1, uniform="mp")
        body.rowconfigure(0, weight=1)
        self._card(body, 0, "mp.join", "mp.join_sub", C["blue"], "🔑", lambda: goto_join(app))
        self._card(body, 1, "mp.create", "mp.create_sub", C["accent"], "🏠", lambda: goto_create(app))
        note = tk.Label(
            self,
            text=app.t("mp.note"),
            bg=C["bg"],
            fg=C["dim"],
            font=f(10),
            wraplength=900,
            justify="left",
        )
        note.pack(anchor="w", padx=48, pady=(0, 26))

    def _card(self, body, col, title_key, sub_key, accent, icon, command):
        card = tk.Frame(body, bg=C["card"], highlightbackground=C["line"], highlightthickness=1, cursor="hand2")
        card.grid(row=0, column=col, sticky="nsew", padx=10, pady=10)
        card.bind("<Button-1>", lambda e: command())
        tk.Label(card, text=icon, bg=C["card"], font=("Segoe UI Emoji", 40)).pack(pady=(60, 10))
        tk.Label(card, text=self.app.t(title_key), bg=C["card"], fg=C["text"], font=f(24, True)).pack()
        tk.Label(card, text=self.app.t(sub_key), bg=C["card"], fg=C["muted"], font=f(11)).pack(pady=(6, 22))
        btn = RButton(card, self.app.t(title_key), command, width=200, height=46, bg=accent)
        btn.pack(pady=(0, 60))
