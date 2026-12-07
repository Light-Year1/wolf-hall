"""In-game table, action panels, role card and the result screen."""

from __future__ import annotations

import threading
import time
import tkinter as tk
from tkinter import messagebox

from ..config import C, NIGHT_ORDER, is_wolf
from ..i18n import seats_text
from ..roles import ROLES
from .rolecard import role_detail_window
from .theme import avatar_color, darken, f, rounded_rect
from .widgets import ChatBox, Chip, RButton, ScrollFrame

PHASE_KEYS = {
    "cupid": "game.night",
    "guard": "game.night",
    "wolf": "game.night",
    "witch": "game.night",
    "seer": "game.night",
    "gravekeeper": "game.night",
    "dawn": "game.dawn",
    "discussion": "game.discussion",
    "vote": "game.vote",
    "last_words": "game.last_words",
    "hunter": "game.hunter",
    "exile_words": "game.last_words",
    "end": "game.ended",
}


class PlayerTile(tk.Canvas):
    def __init__(self, master, seat, width=158, height=84):
        super().__init__(master, width=width, height=height, bg=C["bg"], highlightthickness=0, bd=0)
        self.seat = seat
        self.w, self.h = width, height
        self.lang = "zh"
        self.data = {
            "name": "",
            "alive": True,
            "me": False,
            "speaking": False,
            "role": None,
            "votes": 0,
            "voted": False,
            "connected": True,
        }
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    def update_player(self, **kw):
        self.data.update(kw)
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() if self.winfo_width() > 1 else self.w
        h = self.winfo_height() if self.winfo_height() > 1 else self.h
        d = self.data
        alive = d["alive"]
        fill = C["card"] if alive else C["bg2"]
        outline = C["gold"] if d["speaking"] else (C["accent"] if d["me"] else C["line"])
        width = 2 if (d["speaking"] or d["me"]) else 1
        rounded_rect(self, 1, 1, w - 1, h - 1, r=12, fill=fill, outline=outline, width=width)
        color = avatar_color(self.seat) if alive else C["line"]
        cx, cy = 32, h / 2 - 4
        self.create_oval(cx - 20, cy - 20, cx + 20, cy + 20, fill=color, outline="")
        self.create_text(cx, cy, text=str(self.seat), fill="#141020" if alive else C["dim"], font=f(14, True))
        name = d["name"] or "—"
        if len(name) > 8:
            name = name[:7] + "…"
        self.create_text(62, h / 2 - 12, text=name, anchor="w",
                         fill=C["text"] if alive else C["dim"], font=f(11, True))
        sub = ""
        sub_color = C["muted"]
        if not alive:
            sub = "out"
            sub_color = C["danger"]
        elif d["role"]:
            sub = ROLES[d["role"]][self.lang]["name"]
            sub_color = ROLES[d["role"]]["color"]
        elif d["voted"]:
            sub = "✓"
            sub_color = C["green"]
        elif not d["connected"]:
            sub = "offline"
            sub_color = C["danger"]
        self.create_text(62, h / 2 + 12, text=("你" if d["me"] else sub), anchor="w",
                         fill=C["gold"] if d["me"] else sub_color, font=f(9))
        if d["votes"]:
            self.create_oval(w - 40, 8, w - 12, 36, fill=C["accent"], outline="")
            self.create_text(w - 26, 22, text=str(d["votes"]), fill="#fff", font=f(10, True))
        if not alive:
            self.create_line(10, h - 6, w - 10, 6, fill=C["danger"], width=1)


class GameScreen(tk.Frame):
    is_room_screen = True

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        self.snap = None
        self.tiles: dict[int, PlayerTile] = {}
        self.selected = None
        self.mode = None
        self._action_sig = None
        self._day_off = None
        self._cupid_pick: list[int] = []
        self._checks_seen = 0
        self._flash_job = None
        self._seen_log = set()
        self._seen_chat = 0
        self._remaining = 0.0
        self._dead = False
        self._voice_started = False
        self._build()
        self._render()
        self._loop()

    # ------------------------------------------------------------------ ui
    def _build(self):
        app = self.app
        top = tk.Frame(self, bg=C["bg2"], height=64)
        top.pack(fill="x")
        top.pack_propagate(False)
        self.phase_lbl = tk.Label(top, text="", bg=C["bg2"], fg=C["text"], font=f(18, True))
        self.phase_lbl.pack(side="left", padx=24)
        self.round_lbl = tk.Label(top, text="", bg=C["bg2"], fg=C["muted"], font=f(11))
        self.round_lbl.pack(side="left")
        self.timer_lbl = tk.Label(top, text="", bg=C["bg2"], fg=C["gold"], font=f(16, True))
        self.timer_lbl.pack(side="left", padx=18)
        self.conn_lbl = tk.Label(top, text="", bg=C["bg2"], fg=C["danger"], font=f(10))
        self.conn_lbl.pack(side="left", padx=10)
        RButton(top, app.t("game.leave"), self._leave, width=96, height=34, bg=C["card"], size=10).pack(
            side="right", padx=18
        )
        self.role_chip = Chip(top, text="", width=140, height=34, bg=C["card"], fg=C["gold"], parent_bg=C["bg2"], size=11)
        self.role_chip.pack(side="right", padx=8)

        main = tk.Frame(self, bg=C["bg"])
        main.pack(fill="both", expand=True)

        right = tk.Frame(main, bg=C["card"], width=372)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        head = tk.Frame(right, bg=C["card"])
        head.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(head, text=app.t("game.chat_title"), bg=C["card"], fg=C["text"], font=f(12, True)).pack(side="left")
        self.chan_lbl = tk.Label(head, text="", bg=C["card"], fg=C["dim"], font=f(9))
        self.chan_lbl.pack(side="right")
        self.chat = ChatBox(right, bg=C["bg2"], size=10)
        self.chat.pack(fill="both", expand=True, padx=10, pady=4)
        row = tk.Frame(right, bg=C["card"])
        row.pack(fill="x", padx=10, pady=(2, 4))
        self.entry = tk.Entry(
            row, bg=C["bg2"], fg=C["text"], insertbackground=C["text"], bd=0,
            highlightthickness=1, highlightbackground=C["line"], font=f(10),
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 6))
        self.entry.bind("<Return>", lambda e: self._send())
        RButton(row, app.t("game.send"), self._send, width=70, height=34, bg=C["accent"], size=9).pack(side="left")
        voice = tk.Frame(right, bg=C["card"])
        voice.pack(fill="x", padx=10, pady=(2, 10))
        self.talk_btn = RButton(voice, app.t("game.hold_talk"), None, width=176, height=38, bg=C["green"], size=10)
        self.talk_btn.pack(side="left")
        self.talk_btn.bind("<ButtonPress-1>", self._talk_start)
        self.talk_btn.bind("<ButtonRelease-1>", self._talk_stop)
        self.asr_btn = RButton(voice, app.t("game.voice_input"), self._asr, width=136, height=38, bg=C["card2"], size=10)
        self.asr_btn.pack(side="left", padx=8)
        self.voice_lbl = tk.Label(right, text="", bg=C["card"], fg=C["dim"], font=f(9))
        self.voice_lbl.pack(anchor="w", padx=16, pady=(0, 6))

        left = tk.Frame(main, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        self.board = ScrollFrame(left, bg=C["bg"])
        self.board.pack(fill="both", expand=True)
        self.action = tk.Frame(left, bg=C["bg"], height=150)
        self.action.pack(fill="x", side="bottom")
        self.action.pack_propagate(False)
        self.info = tk.Frame(left, bg=C["bg"])
        self.info.pack(fill="x", side="bottom", pady=(2, 0))
        self.flash = tk.Label(self.info, text="", bg=C["card2"], fg=C["gold"], font=f(11, True), padx=10, pady=4)
        self.checks = tk.Label(self.info, text="", bg=C["bg"], fg=C["gold"], font=f(10, True), anchor="w", justify="left")
        self.banner = tk.Label(self.info, text="", bg=C["bg"], fg=C["gold"], font=f(11, True))
        self.banner.pack(fill="x", side="bottom")

        self.role_btn = tk.Canvas(self.board, width=176, height=64, bg=C["bg"], highlightthickness=0, bd=0,
                                  cursor="hand2")
        self.role_btn.bind("<Button-1>", lambda e: self._show_role())
        self.role_btn.bind("<Configure>", lambda e: self._draw_role_btn())
        self.role_btn.place(relx=1.0, rely=1.0, anchor="se", x=-6, y=-6)

        self.toast = tk.Label(self, text="", bg=C["accent"], fg="#fff", font=f(10, True))
        self.toast.place_forget()

    # --------------------------------------------------------------- render
    def _render(self):
        snap = self.snap
        if not snap:
            return
        t = self.app.t
        step = snap.get("phase", "")
        phase_key = PHASE_KEYS.get(step, "game.night")
        self.phase_lbl.configure(text=t(phase_key))
        night_like = step in NIGHT_ORDER or step in ("dawn", "last_words")
        self.round_lbl.configure(
            text=t("game.round", n=snap.get("round", 0)) if night_like
            else t("game.round_day", n=snap.get("round", 0))
        )
        self._remaining = float(snap.get("remaining", 0))
        self._layout_tiles()
        me = snap.get("me") or {}
        role = me.get("role")
        if role:
            self.role_chip.set(self.app.role_name(role))
            self._draw_role_btn()
        alive = me.get("alive", True)
        god = snap.get("god_view")
        if role and not alive:
            if not self._dead:
                self._dead = True
                self.banner.configure(text=t("game.eliminated"))
        elif not alive and not role:
            self.banner.configure(text=t("game.watch"))
        elif alive:
            self.banner.configure(text="")
        self.chan_lbl.configure(text=t("game.god_view") if god else t("game.day_chat"))
        self._render_checks(snap)
        self._render_log()
        self._render_action()
        self._update_tiles()

    # ----------------------------------------------------------- seer state
    def _render_checks(self, snap):
        me = snap.get("me") or {}
        checks = snap.get("checks") or []
        if me.get("role") != "seer":
            self.checks.pack_forget()
            return
        if not checks:
            self.checks.configure(text=self.app.t("game.no_checks"))
            if not self.checks.winfo_ismapped():
                self.checks.pack(fill="x", side="bottom", padx=6, pady=(2, 0))
            return
        parts = []
        for chk in checks:
            mark = self.app.t("game.seer_wolf_short") if chk.get("result") == "wolf" else self.app.t("game.seer_good_short")
            parts.append(f"{self.app.t('game.seat', n=chk.get('seat'))} {mark}")
        self.checks.configure(text=self.app.t("game.checks_line", items="  ·  ".join(parts)))
        if not self.checks.winfo_ismapped():
            self.checks.pack(fill="x", side="bottom", padx=6, pady=(2, 0))
        if len(checks) > self._checks_seen:
            latest = checks[-1]
            self._checks_seen = len(checks)
            mark = self.app.t("game.seer_wolf_short") if latest.get("result") == "wolf" else self.app.t("game.seer_good_short")
            self._show_flash(self.app.t("game.check_result", n=latest.get("seat"), mark=mark))
            entry = self.app.t("game.check_log", n=latest.get("seat"), mark=mark)
            self.chat.append("", "· " + entry, "sys")

    def _show_flash(self, text):
        self.flash.configure(text=text)
        if not self.flash.winfo_ismapped():
            self.flash.pack(fill="x", side="bottom", pady=(2, 0))
        if self._flash_job:
            try:
                self.after_cancel(self._flash_job)
            except Exception:  # noqa: BLE001
                pass
        self._flash_job = self.after(6000, self._hide_flash)

    def _hide_flash(self):
        self._flash_job = None
        self.flash.pack_forget()

    def _layout_tiles(self):
        snap = self.snap
        players = snap.get("players", [])
        n = len(players)
        if n == len(self.tiles) and all(p["seat"] in self.tiles for p in players):
            return
        for tile in self.tiles.values():
            tile.destroy()
        self.tiles = {}
        cols = 5 if n > 8 else 4
        if n <= 4:
            cols = 4
        for p in players:
            tile = PlayerTile(self.board.inner, p["seat"])
            tile.lang = self.app.lang
            self.tiles[p["seat"]] = tile
        for idx, p in enumerate(players):
            self.tiles[p["seat"]].grid(row=idx // cols, column=idx % cols, padx=6, pady=6)
        for c in range(cols):
            self.board.inner.columnconfigure(c, weight=1)
        for r in range((n + cols - 1) // cols):
            self.board.inner.rowconfigure(r, weight=1)
        self.board.inner.update_idletasks()
        self.board._on_inner()

    def _update_tiles(self):
        snap = self.snap
        me_seat = snap.get("seat")
        speaker = snap.get("speaker")
        god = snap.get("god_view")
        for p in snap.get("players", []):
            tile = self.tiles.get(p["seat"])
            if not tile:
                continue
            role = p.get("role") if god else None
            tile.update_player(
                name=p.get("name", ""),
                alive=p.get("alive", True),
                me=(p["seat"] == me_seat),
                speaking=(speaker == p["seat"]),
                role=role,
                votes=p.get("votes", 0),
                voted=p.get("voted", False),
                connected=p.get("connected", True),
            )
            if role and p.get("alive") is not None:
                pass

    def _render_log(self):
        for entry in self.snap.get("log", []):
            key = (entry.get("ts"), entry.get("k"))
            if key in self._seen_log:
                continue
            self._seen_log.add(key)
            self.chat.append("", self._fmt_log(entry), "sys")

    def _fmt_log(self, entry: dict) -> str:
        args = dict(entry.get("a") or {})
        if "seats" in args and isinstance(args["seats"], (list, tuple)):
            args["seats"] = seats_text(args["seats"], self.app.lang)
        try:
            return "· " + self.app.t(entry.get("k", ""), **args)
        except Exception:  # noqa: BLE001
            return "· " + str(entry.get("k"))

    # --------------------------------------------------------------- action
    def _action_signature(self, act):
        if not act:
            return None
        return (
            act.get("kind"),
            tuple(act.get("targets") or []),
            act.get("victim"),
            bool(act.get("can_heal")),
            act.get("poison_left"),
        )

    def _render_action(self):
        for child in self.action.winfo_children():
            child.destroy()
        self.mode = None
        snap = self.snap
        act = snap.get("action")
        t = self.app.t
        sig = self._action_signature(act)
        if sig != self._action_sig:
            self._action_sig = sig
            self.selected = None
        if act is not None and self.selected is not None and self.selected not in (act.get("targets") or []):
            self.selected = None
        if snap.get("over"):
            return
        me = snap.get("me") or {}
        if not act and snap.get("phase") == "discussion" and me.get("alive") and snap.get("speaker") == snap.get("seat"):
            tk.Label(self.action, text=t("game.your_speech"), bg=C["bg"], fg=C["gold"], font=f(12, True)).pack(
                anchor="w", padx=6, pady=(8, 4)
            )
            RButton(self.action, t("game.end_speak"), lambda: self._send_action({"type": "end_speak"}),
                    width=140, height=38, bg=C["accent"], size=10).pack(anchor="w", padx=6)
            return
        if not act:
            me = snap.get("me") or {}
            text = ""
            if me.get("alive"):
                step = snap.get("phase")
                if step in ("cupid", "guard", "wolf", "witch", "seer", "gravekeeper"):
                    text = t("game.waiting")
                elif step == "vote":
                    text = t("game.vote_wait")
                elif step == "discussion":
                    text = t("game.speaking_now", n=snap.get("speaker") or "-")
                else:
                    text = t("game.waiting")
            tk.Label(self.action, text=text, bg=C["bg"], fg=C["dim"], font=f(11)).pack(pady=30)
            return
        kind = act.get("kind")
        if kind == "witch":
            self._witch_panel(act)
            return
        if kind == "gravekeeper":
            self._grave_panel(act)
            return
        if kind == "cupid":
            self._cupid_panel(act)
            return
        if kind in ("knight", "wwk") and self._day_off == (kind, snap.get("round")):
            RButton(self.action, t("game.knight" if kind == "knight" else "game.wwk"), self._day_reopen,
                    width=200, height=36, bg=C["card2"], size=10).pack(anchor="w", padx=6, pady=(6, 6))
            tk.Label(self.action, text=t("game.knight_hint" if kind == "knight" else "game.wwk_hint"),
                     bg=C["bg"], fg=C["dim"], font=f(9)).pack(anchor="w", padx=6)
            return
        title = {
            "guard": t("game.select"),
            "wolf": t("game.select"),
            "seer": t("game.select"),
            "vote": t("game.vote"),
            "hunter": t("game.hunter"),
            "knight": t("game.knight"),
            "wwk": t("game.wwk"),
        }.get(kind, t("game.select"))
        tk.Label(self.action, text=title, bg=C["bg"], fg=C["gold"], font=f(12, True)).pack(anchor="w", padx=6, pady=(4, 2))
        hint = {"knight": "game.knight_hint", "wwk": "game.wwk_hint"}.get(kind)
        if hint:
            tk.Label(self.action, text=t(hint), bg=C["bg"], fg=C["muted"], font=f(9), wraplength=460,
                     justify="left").pack(anchor="w", padx=6)
        row = tk.Frame(self.action, bg=C["bg"])
        row.pack(anchor="w", padx=4)
        for seat in act.get("targets", []):
            picked = seat == self.selected
            btn = RButton(row, t("game.seat", n=seat), lambda s=seat: self._pick(s), width=64, height=34,
                          bg=C["accent"] if picked else C["card2"], size=10)
            btn.pack(side="left", padx=3, pady=2)
        bott = tk.Frame(self.action, bg=C["bg"])
        bott.pack(anchor="w", padx=6, pady=(8, 0))
        confirm = RButton(bott, t("game.confirm"), lambda: self._confirm(kind), width=110, height=36,
                          bg=C["accent"], size=10)
        confirm.pack(side="left")
        confirm.set_enabled(self.selected is not None)
        self.sel_lbl = tk.Label(
            bott,
            text=t("game.selected", n=self.selected) if self.selected is not None else t("game.pick_hint"),
            bg=C["bg"],
            fg=C["gold"] if self.selected is not None else C["muted"],
            font=f(10),
        )
        self.sel_lbl.pack(side="left", padx=10)
        if kind in ("knight", "wwk"):
            RButton(bott, t("game.cancel"), lambda: self._day_dismiss(kind), width=90, height=36,
                    bg=C["card2"], size=10).pack(side="left", padx=8)
        else:
            skip = RButton(bott, t("game.abstain") if kind == "vote" else t("game.skip"), lambda: self._skip(kind),
                           width=90, height=36, bg=C["card2"], size=10)
            skip.pack(side="left", padx=8)

    def _witch_panel(self, act):
        t = self.app.t
        victim = act.get("victim")
        info = t("game.witch_info", n=victim) if victim else t("game.witch_none")
        tk.Label(self.action, text=info, bg=C["bg"], fg=C["gold"], font=f(12, True)).pack(anchor="w", padx=6, pady=(4, 2))
        row = tk.Frame(self.action, bg=C["bg"])
        row.pack(anchor="w", padx=4)
        if act.get("can_heal"):
            RButton(row, t("game.heal"), lambda: self._send_action({"type": "witch", "heal": True, "poison": None}),
                    width=120, height=36, bg=C["green"], size=10).pack(side="left", padx=4)
        if act.get("poison_left", 0) > 0:
            RButton(row, t("game.poison"), self._witch_poison, width=120, height=36, bg=C["purple"], size=10).pack(
                side="left", padx=4
            )
        RButton(row, t("game.skip"), lambda: self._send_action({"type": "witch", "heal": False, "poison": None}),
                width=90, height=36, bg=C["card2"], size=10).pack(side="left", padx=4)
        self._witch_targets = act.get("targets", [])

    def _witch_poison(self):
        t = self.app.t
        for child in self.action.winfo_children():
            child.destroy()
        tk.Label(self.action, text=t("game.poison_target"), bg=C["bg"], fg=C["purple"], font=f(12, True)).pack(
            anchor="w", padx=6, pady=(4, 2)
        )
        row = tk.Frame(self.action, bg=C["bg"])
        row.pack(anchor="w", padx=4)
        for seat in self._witch_targets:
            RButton(row, t("game.seat", n=seat),
                    lambda s=seat: self._send_action({"type": "witch", "heal": False, "poison": s}),
                    width=64, height=34, bg=C["card2"], size=10).pack(side="left", padx=3, pady=2)
        RButton(row, t("common.back"), lambda: self._render_action(), width=80, height=34, bg=C["bg2"], size=10).pack(
            side="left", padx=8
        )

    def _pick(self, seat):
        if self.selected == seat:
            return
        self.selected = seat
        self._render_action()

    def _confirm(self, kind):
        if self.selected is None:
            return
        seat = self.selected
        if kind == "vote":
            self._send_action({"type": "vote", "target": seat})
        elif kind == "hunter":
            self._send_action({"type": "hunter", "target": seat})
        else:
            self._send_action({"type": kind, "target": seat})

    def _day_dismiss(self, kind):
        snap = self.snap or {}
        self._day_off = (kind, snap.get("round"))
        self._action_sig = None
        self._render_action()

    def _day_reopen(self):
        self._day_off = None
        self._action_sig = None
        self._render_action()

    def _grave_panel(self, act):
        t = self.app.t
        info = act.get("info") or {}
        tk.Label(self.action, text=t("game.gravekeeper"), bg=C["bg"], fg=C["gold"],
                 font=f(12, True)).pack(anchor="w", padx=6, pady=(4, 2))
        if not info:
            msg = t("role.grave_none")
            color = C["muted"]
        elif info.get("wolf"):
            msg = t("role.grave_wolf")
            color = C["accent"]
        else:
            msg = t("role.grave_good")
            color = C["green"]
        if info:
            msg = t("game.seat", n=info.get("seat")) + " · " + msg
        tk.Label(self.action, text=msg, bg=C["bg"], fg=color, font=f(11, True)).pack(anchor="w", padx=6, pady=(0, 6))
        RButton(self.action, t("game.grave_seen"), lambda: self._send_action({"type": "gravekeeper"}),
                width=140, height=36, bg=C["accent"], size=10).pack(anchor="w", padx=6)

    def _cupid_panel(self, act):
        t = self.app.t
        targets = act.get("targets") or []
        picked = [s for s in self._cupid_pick if s in targets]
        self._cupid_pick = picked
        tk.Label(self.action, text=t("game.cupid"), bg=C["bg"], fg=C["gold"], font=f(12, True)).pack(
            anchor="w", padx=6, pady=(4, 2)
        )
        tk.Label(self.action, text=t("game.cupid_hint"), bg=C["bg"], fg=C["muted"], font=f(9),
                 wraplength=440, justify="left").pack(anchor="w", padx=6)
        row = tk.Frame(self.action, bg=C["bg"])
        row.pack(anchor="w", padx=4, pady=(4, 0))
        for seat in targets:
            on = seat in picked
            RButton(row, t("game.seat", n=seat), lambda s=seat: self._cupid_toggle(s), width=64, height=34,
                    bg=C["accent"] if on else C["card2"], size=10).pack(side="left", padx=3, pady=2)
        bott = tk.Frame(self.action, bg=C["bg"])
        bott.pack(anchor="w", padx=6, pady=(6, 0))
        ok = RButton(bott, t("game.confirm"), self._cupid_confirm, width=110, height=36, bg=C["accent"], size=10)
        ok.pack(side="left")
        ok.set_enabled(len(picked) == 2)
        tk.Label(bott, text=t("game.cupid_need", n=len(picked)), bg=C["bg"], fg=C["muted"], font=f(10)).pack(
            side="left", padx=10
        )

    def _cupid_toggle(self, seat):
        if seat in self._cupid_pick:
            self._cupid_pick.remove(seat)
        elif len(self._cupid_pick) < 2:
            self._cupid_pick.append(seat)
        self._action_sig = None
        self._render_action()

    def _cupid_confirm(self):
        if len(self._cupid_pick) != 2:
            return
        self._send_action({"type": "cupid", "lovers": list(self._cupid_pick)})
        self._cupid_pick = []

    def _skip(self, kind):
        if kind == "vote":
            self._send_action({"type": "vote", "target": None})
        elif kind == "hunter":
            self._send_action({"type": "hunter", "target": None})
        else:
            self._send_action({"type": kind, "target": None})

    def _send_action(self, action: dict):
        if self.app.client:
            self.app.client.action(action)
        self._action_sig = None
        self.selected = None
        for child in self.action.winfo_children():
            child.destroy()
        tk.Label(self.action, text=self.app.t("game.waiting"), bg=C["bg"], fg=C["dim"], font=f(11)).pack(pady=30)

    # --------------------------------------------------------------- role
    def _draw_role_btn(self):
        c = self.role_btn
        c.delete("all")
        me = (self.snap or {}).get("me") or {}
        role = me.get("role")
        if not role:
            return
        w = c.winfo_width() if c.winfo_width() > 1 else 170
        h = c.winfo_height() if c.winfo_height() > 1 else 58
        color = ROLES[role]["color"]
        rounded_rect(c, 1, 1, w - 1, h - 1, r=14, fill=C["card"], outline=color, width=2)
        c.create_rectangle(13, h / 2 - 9, 25, h / 2 + 11, outline=color, width=2)
        c.create_line(17, h / 2 - 12, 29, h / 2 - 12, fill=color, width=2)
        c.create_text(w / 2 + 12, h / 2 - 8, text=self.app.t("game.role_card"), fill=C["muted"], font=f(8))
        c.create_text(w / 2 + 12, h / 2 + 10, text=self.app.role_name(role), fill=color, font=f(12, True))

    def _show_role(self):
        me = (self.snap or {}).get("me") or {}
        role = me.get("role")
        if not role:
            return
        t = self.app.t
        snap = self.snap or {}
        extras: list[tuple[str, str, str]] = []
        if is_wolf(role) and snap.get("teammates"):
            extras.append((t("role.teammates"), seats_text(snap["teammates"], self.app.lang), C["accent"]))
        if role == "seer" and snap.get("checks"):
            lines = []
            for chk in snap["checks"]:
                lines.append(
                    t("game.seer_wolf", n=chk["seat"]) if chk["result"] == "wolf" else t("game.seer_good", n=chk["seat"])
                )
            extras.append((t("role.checks"), " / ".join(lines), C["gold"]))
        if me.get("lovers"):
            extras.append((t("role.lovers"), seats_text(me["lovers"], self.app.lang), C["purple"]))
        if role == "gravekeeper":
            info = snap.get("grave")
            if info is None:
                text = t("role.grave_none")
            elif info:
                text = t("role.grave_wolf")
            else:
                text = t("role.grave_good")
            extras.append((t("game.gravekeeper"), text, C["gold"]))
        role_detail_window(self.app, role, extras)

    # ----------------------------------------------------------------- chat
    def _send(self):
        text = self.entry.get().strip()
        if not text or not self.app.client:
            return
        self.app.client.chat(text)
        self.entry.delete(0, "end")

    def _talk_start(self, _e):
        if self.app.voice:
            self.app.voice.set_talking(True)
            self.talk_btn.set_fill(C["accent"])
            self.voice_lbl.configure(text=self.app.t("game.listening"))
        else:
            self.voice_lbl.configure(text=self.app.t("game.mic_fail"))
    def _talk_stop(self, _e):
        if self.app.voice:
            self.app.voice.set_talking(False)
            self.talk_btn.set_fill(C["green"])
            self.voice_lbl.configure(text="")

    def _asr(self):
        self.asr_btn.set_enabled(False)
        self.asr_btn.set_text(self.app.t("game.listening"))

        def work():
            from ..asr import listen

            text = listen(4.5)
            self.app.after(0, lambda: self._asr_done(text))

        threading.Thread(target=work, daemon=True).start()

    def _asr_done(self, text):
        self.asr_btn.set_enabled(True)
        self.asr_btn.set_text(self.app.t("game.voice_input"))
        if text:
            self.entry.insert("end", text)
            self._send()
        else:
            self.voice_lbl.configure(text=self.app.t("game.asr_fail"))

    # --------------------------------------------------------------- timer
    def _loop(self):
        if not self.winfo_exists():
            return
        if self.snap and self._remaining > 0:
            self._remaining = max(0.0, self._remaining - 0.25)
            self.timer_lbl.configure(text=f"{int(self._remaining)}s")
        elif self.snap:
            self.timer_lbl.configure(text="")
        self.after(250, self._loop)

    # -------------------------------------------------------------- events
    def on_event(self, ev: dict) -> bool:
        op = ev.get("op")
        if op == "state":
            self.snap = ev.get("snap")
            self.app.snap = self.snap
            self._render()
            return True
        if op == "chat":
            tag = {"dead": "dead", "wolf": "dead", "day": "day", "room": "room"}.get(ev.get("channel"), "day")
            self.chat.append(f"{ev.get('name', '')}: ", ev.get("text", ""), tag)
            return True
        if op == "chat_history":
            self.chat.clear()
            self._seen_chat = 0
            for item in ev.get("items", []):
                self.chat.append(f"{item.get('name', '')}: ", item.get("text", ""), "day")
            return True
        if op == "welcome":
            if not self._voice_started:
                self._voice_started = True
                self.app.start_voice(ev.get("ip") or "127.0.0.1", ev.get("voice_port") or 0)
            return True
        if op == "ended":
            self.app.results = ev.get("results")
            self.app.show(ResultScreen)
            return True
        if op == "back_to_room":
            from .screens_room import LobbyScreen

            self.app.show(LobbyScreen)
            return True
        if op == "_disconnected":
            self.conn_lbl.configure(text=self.app.t("game.reconnect"))
            return True
        if op == "_reconnected":
            self.conn_lbl.configure(text="")
            return True
        if op == "error":
            text = self.app.t(ev.get("key", ""))
            self.toast.configure(text=text)
            self.toast.place(relx=0.5, rely=0.08, anchor="n")
            self.after(2200, self.toast.place_forget)
            return True
        if op == "kicked":
            self.app.close_room()
            messagebox.showinfo(self.app.t("room.title"), self.app.t("room.kicked"))
            from .screens_home import MenuScreen

            self.app.show(MenuScreen)
            return True
        return False

    def _leave(self):
        if not messagebox.askyesno(self.app.t("game.leave"), self.app.t("game.leave")):
            return
        self.app.close_room()
        from .screens_home import MenuScreen

        self.app.show(MenuScreen)


class ResultScreen(tk.Frame):
    is_room_screen = True

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        self.results = app.results or {}
        self._record()
        self._build()

    def _record(self):
        res = self.results
        seat = self.app.my_seat
        if not res or not seat:
            return
        row = next((r for r in res.get("rows", []) if r["seat"] == seat), None)
        if not row:
            return
        if getattr(self.app, "_recorded_result", None) is res:
            return
        self.app._recorded_result = res
        record = {
            "ts": time.time(),
            "role": row["role"],
            "win": bool(row["win"]),
            "score": row["score"],
            "players": len(res.get("rows", [])),
        }
        if res.get("replay"):
            record["replay"] = res["replay"]
        self.app.store.add_match(record)

    def _build(self):
        app = self.app
        res = self.results
        winner = res.get("winner")
        good = winner == "good"
        lovers = winner == "lovers"
        color = C["green"] if good else (C["purple"] if lovers else C["accent"])
        head = tk.Frame(self, bg=C["bg"])
        head.pack(fill="x", padx=44, pady=(28, 6))
        tk.Label(head, text=app.t("result.title"), bg=C["bg"], fg=C["muted"], font=f(11)).pack(anchor="w")
        title_key = "game.win_lovers" if lovers else ("game.win_good" if good else "game.win_wolf")
        tk.Label(
            head,
            text=app.t(title_key),
            bg=C["bg"],
            fg=color,
            font=f(30, True),
        ).pack(anchor="w")
        winners = [r for r in res.get("rows", []) if r.get("win")]
        tk.Label(head, text="  ·  ".join(f"{r['name']}" for r in winners),
                 bg=C["bg"], fg=C["muted"], font=f(10), wraplength=1000, justify="left").pack(anchor="w")

        body = ScrollFrame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=40, pady=(8, 8))
        cols = ["result.seat", "result.player", "result.role", "result.result", "result.total",
                "result.win", "result.skill", "result.vote", "result.survive", "result.join"]
        grid = tk.Frame(body.inner, bg=C["bg"])
        grid.pack(fill="x", padx=4)
        for i, key in enumerate(cols):
            tk.Label(grid, text=app.t(key), bg=C["bg"], fg=C["dim"], font=f(9, True)).grid(
                row=0, column=i, padx=6, pady=6, sticky="w"
            )
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=3)
        grid.columnconfigure(2, weight=2)
        for idx, row in enumerate(res.get("rows", [])):
            mvp = res.get("mvp") == row["seat"]
            bg = darken(C["gold"], 0.78) if mvp else C["card"]
            cells = [
                str(row["seat"]),
                row["name"] + ("  MVP" if mvp else ""),
                app.role_name(row["role"]),
                app.t("result.win_label") if row["win"] else app.t("result.lose_label"),
                f"{row['score']:.0f}",
                f"{row['dims']['win']:.0f}",
                f"{row['dims']['skill']:.0f}",
                f"{row['dims']['vote']:.0f}",
                f"{row['dims']['survive']:.0f}",
                f"{row['dims']['join']:.0f}",
            ]
            for c, text in enumerate(cells):
                fg = C["text"]
                if c == 3:
                    fg = C["green"] if row["win"] else C["danger"]
                elif c == 4:
                    fg = C["gold"]
                elif c == 2:
                    fg = ROLES[row["role"]]["color"]
                tk.Label(grid, text=text, bg=bg, fg=fg, font=f(10, c in (4,)), padx=8, pady=9, anchor="w").grid(
                    row=idx + 1, column=c, sticky="nsew", padx=1, pady=1
                )

        foot = tk.Frame(self, bg=C["bg"])
        foot.pack(fill="x", padx=44, pady=(4, 24))
        RButton(foot, app.t("result.keep"), self._stay, width=180, height=44, bg=C["card2"]).pack(side="left")
        if res.get("replay"):
            RButton(foot, app.t("result.replay"), self._open_replay, width=150, height=44, bg=C["card2"]).pack(
                side="left", padx=10
            )
        RButton(foot, app.t("result.menu"), self._menu, width=180, height=44, bg=C["accent"]).pack(
            side="right"
        )

    def _open_replay(self):
        from .replay import ReplayWindow

        ReplayWindow(self.app, self.results.get("replay") or {}, subtitle=self.app.t("result.title"))

    def _stay(self):
        room = self.app.room or {}
        if room.get("you_are_host") and self.app.client:
            self.app.client.restart()
        from .screens_room import LobbyScreen

        self.app.show(LobbyScreen)

    def _menu(self):
        self.app.close_room()
        from .screens_home import MenuScreen

        self.app.show(MenuScreen)

    def on_event(self, ev: dict) -> bool:
        if ev.get("op") == "back_to_room":
            from .screens_room import LobbyScreen

            self.app.show(LobbyScreen)
            return True
        if ev.get("op") == "closed":
            self.app.close_room()
            from .screens_home import MenuScreen

            self.app.show(MenuScreen)
            return True
        return False

