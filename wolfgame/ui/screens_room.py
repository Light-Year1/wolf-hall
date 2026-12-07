"""Join / create screens and the room lobby."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from ..config import C, MAX_SPECTATORS, max_wolves
from .screens_home import page_header
from .theme import avatar_color, f, lighten, rounded_rect
from .widgets import Card, ChatBox, Chip, RButton, ScrollFrame, Stepper


class JoinRoomScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        page_header(
            app,
            self,
            app.t("mp.join"),
            back=lambda: app.show(__import__("wolfgame.ui.screens_home", fromlist=["MenuScreen"]).MenuScreen),
            subtitle=app.t("mp.join_sub"),
        )
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=44, pady=10)
        card = Card(wrap, bg=C["card"])
        card.pack(fill="x", pady=8, ipady=16)
        tk.Label(card, text=app.t("room.code"), bg=C["card"], fg=C["muted"], font=f(11)).pack(
            anchor="w", padx=30, pady=(22, 6)
        )
        self.entry = tk.Entry(
            card,
            bg=C["card2"],
            fg=C["gold"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            highlightcolor=C["accent"],
            font=("Cascadia Mono", 22, "bold"),
            justify="center",
        )
        self.entry.pack(fill="x", padx=30, ipady=14)
        self.entry.insert(0, "")
        self.entry.bind("<Return>", lambda e: self._go())
        self.entry.bind("<KeyRelease>", self._format)
        self.hint = tk.Label(card, text=app.t("mp.code_hint"), bg=C["card"], fg=C["dim"], font=f(10))
        self.hint.pack(pady=(12, 0))
        self.err = tk.Label(card, text="", bg=C["card"], fg=C["danger"], font=f(10), wraplength=700)
        self.err.pack()
        self.btn = RButton(card, app.t("mp.join_btn"), self._go, width=420, height=50, bg=C["accent"])
        self.btn.pack(pady=(14, 14))
        self.entry.focus_set()

    def _format(self, _e=None):
        text = self.entry.get().upper()
        if text.startswith("U/"):
            body = "".join(ch for ch in text[2:] if ch.isalnum())[:20]
            grouped = "U/" + "-".join(body[i : i + 4] for i in range(0, len(body), 4))
        elif text.startswith("U") and len("".join(ch for ch in text if ch.isalnum())) > 13:
            # pasted without the slash: U + 20 digits is a mesh code
            body = "".join(ch for ch in text if ch.isalnum())[1:21]
            grouped = "U/" + "-".join(body[i : i + 4] for i in range(0, len(body), 4))
        else:
            raw = "".join(ch for ch in text if ch.isalnum())[:12]
            grouped = "-".join(raw[i : i + 4] for i in range(0, len(raw), 4))
        if grouped != self.entry.get():
            pos = self.entry.index("insert")
            self.entry.delete(0, "end")
            self.entry.insert(0, grouped)
            self.entry.icursor(min(len(grouped), pos + 1))

    def _go(self):
        code = self.entry.get().strip()
        if not code:
            self.err.configure(text=self.app.t("mp.bad_code"))
            return
        self.btn.set_text(self.app.t("mp.connecting"))
        self.btn.set_enabled(False)
        self.update_idletasks()
        if self.app.join_room(code):
            from .screens_room import LobbyScreen

            self.app.show(LobbyScreen)
        else:
            self.err.configure(text=self.app.t("mp.bad_code"))
            self.btn.set_text(self.app.t("mp.join_btn"))
            self.btn.set_enabled(True)


class CreateRoomScreen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        page_header(
            app,
            self,
            app.t("create.title"),
            back=lambda: app.show(__import__("wolfgame.ui.screens_home", fromlist=["MenuScreen"]).MenuScreen),
            subtitle=app.t("create.hint"),
        )
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=44, pady=10)
        card = Card(body, bg=C["card"])
        card.pack(fill="x", ipady=8)
        self.players = 12
        self.wolves = 4
        self.gods = 4
        self._rows(card)
        self.total = tk.Label(
            card,
            text="",
            bg=C["card"],
            fg=C["gold"],
            font=f(15, True),
        )
        self.total.pack(anchor="w", padx=36, pady=(8, 2))
        self.good_lbl = tk.Label(card, text="", bg=C["card"], fg=C["muted"], font=f(10))
        self.good_lbl.pack(anchor="w", padx=36)
        self.warn = tk.Label(card, text="", bg=C["card"], fg=C["danger"], font=f(10))
        self.warn.pack(anchor="w", padx=36)
        RButton(card, app.t("create.start"), self._go, width=300, height=50, bg=C["accent"]).pack(
            anchor="w", padx=36, pady=(12, 26)
        )
        self._update()

    def _rows(self, card):
        for key, attr, lo, hi in (
            ("create.players", "players", 4, 15),
            ("create.wolves", "wolves", 1, 14),
            ("create.gods", "gods", 1, 5),
        ):
            row = tk.Frame(card, bg=C["card"])
            row.pack(fill="x", padx=36, pady=8)
            tk.Label(row, text=self.app.t(key), bg=C["card"], fg=C["text"], font=f(13)).pack(side="left")
            step = Stepper(row, getattr(self, attr), lo, hi, lambda v, a=attr: self._change(a, v))
            step.pack(side="right")
            setattr(self, attr + "_stepper", step)

    def _change(self, attr, value):
        setattr(self, attr, value)
        self._update()

    def _update(self):
        limit = max_wolves(self.players)
        self.wolves_stepper.maximum = limit
        if self.wolves > limit:
            self.wolves = limit
            self.wolves_stepper.set(self.wolves)
        if self.gods > min(5, self.players - self.wolves):
            self.gods = min(5, self.players - self.wolves)
            self.gods_stepper.set(self.gods)
        if self.gods < 1:
            self.gods = 1
            self.gods_stepper.set(self.gods)
        villagers = self.players - self.wolves - self.gods
        good = self.players - self.wolves
        self.total.configure(
            text=f"{self.players} · {self.wolves} 🐺 · {self.gods} ✦ · {villagers} 👤"
        )
        self.good_lbl.configure(
            text=self.app.t("create.good_line", good=good, gods=self.gods, villagers=villagers, max=limit)
        )
        self.warn.configure(
            text=self.app.t("create.balance") if self.wolves >= limit and limit > 1 else ""
        )

    def _go(self):
        if self.app.create_room(self.players, self.wolves, self.gods):
            from .screens_room import LobbyScreen

            self.app.show(LobbyScreen)


class SeatTile(tk.Canvas):
    def __init__(self, master, seat, name="", host=False, connected=True, me=False, onclick=None, w=120, h=112):
        super().__init__(master, width=w, height=h, bg=C["card"], highlightthickness=0, bd=0)
        self.seat = seat
        self.name = name
        self.host = host
        self.connected = connected
        self.me = me
        self.onclick = onclick
        self.w, self.h = w, h
        if onclick:
            self.configure(cursor="hand2")
            self.bind("<Button-1>", lambda e: onclick(seat))
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    def set(self, name="", host=False, connected=True, me=False):
        self.name, self.host, self.connected, self.me = name, host, connected, me
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() if self.winfo_width() > 1 else self.w
        h = self.winfo_height() if self.winfo_height() > 1 else self.h
        empty = not self.name
        fill = C["bg2"] if empty else C["card2"]
        outline = C["accent"] if self.me else C["line"]
        rounded_rect(self, 1, 1, w - 1, h - 1, r=12, fill=fill, outline=outline)
        color = avatar_color(self.seat) if not empty else C["line"]
        cx, cy = w / 2, 40
        self.create_oval(cx - 22, cy - 22, cx + 22, cy + 22, fill=color if not empty else C["line"], outline="")
        self.create_text(cx, cy, text=str(self.seat), fill="#12101a" if not empty else C["dim"], font=f(15, True))
        if empty:
            self.create_text(cx, h - 30, text="—", fill=C["dim"], font=f(11))
            return
        name = self.name if len(self.name) <= 8 else self.name[:7] + "…"
        self.create_text(cx, h - 36, text=name, fill=C["text"], font=f(10, True))
        tag = "" 
        if not self.connected:
            self.create_text(cx, h - 16, text="offline", fill=C["danger"], font=f(8))
        elif self.host:
            self.create_text(cx, h - 16, text="HOST", fill=C["gold"], font=f(8, True))
        elif self.me:
            self.create_text(cx, h - 16, text="YOU", fill=C["accent"], font=f(8, True))


class LobbyScreen(tk.Frame):
    is_room_screen = True

    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        self.room = app.room or {}
        self.seat_tiles: list[SeatTile] = []
        self.bench_tiles: list[SeatTile] = []
        self._voice_started = False
        self._pump_id = None
        self._build()
        self._render_room()
        # Mesh/port-mapping state changes produce no network events, so the
        # lobby needs its own timer or the status line stays on frame one.
        self._pump_id = self.after(400, self._pump_lobby)
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _on_destroy(self, event):
        if event.widget is not self:
            return
        if self._pump_id is not None:
            try:
                self.after_cancel(self._pump_id)
            except Exception:  # noqa: BLE001 - already gone
                pass
            self._pump_id = None

    # ------------------------------------------------------------------ ui
    def _build(self):
        app = self.app
        top = tk.Frame(self, bg=C["bg"])
        top.pack(fill="x", padx=36, pady=(22, 10))
        left = tk.Frame(top, bg=C["bg"])
        left.pack(side="left")
        tk.Label(left, text=app.t("room.title"), bg=C["bg"], fg=C["text"], font=f(22, True)).pack(side="left")
        self.code_chip = Chip(left, text="", width=318, height=40, bg=C["card2"], fg=C["gold"], parent_bg=C["bg"], size=14)
        self.code_chip.pack(side="left", padx=(18, 8))
        RButton(left, app.t("room.copy"), self._copy, width=110, height=38, bg=C["card2"], size=10).pack(side="left")
        self.addr = tk.Label(left, text="", bg=C["bg"], fg=C["dim"], font=f(9))
        self.addr.pack(side="left", padx=10)
        RButton(top, app.t("room.leave"), self._leave, width=110, height=38, bg=C["card2"], size=10).pack(side="right")

        # public reachability row (filled in by the port mapper)
        self.nat_row = tk.Frame(self, bg=C["bg"])
        self.nat_row.pack(fill="x", padx=36, pady=(0, 4))
        self.nat_lbl = tk.Label(self.nat_row, text="", bg=C["bg"], fg=C["muted"], font=f(10))
        self.nat_lbl.pack(side="left")
        self.port_lbl = tk.Label(self.nat_row, text="", bg=C["bg"], fg=C["dim"], font=f(9))
        self.port_lbl.pack(side="left", padx=(12, 0))
        self.wan_chip = Chip(
            self.nat_row, text="", width=210, height=34, bg=C["card2"], fg=C["blue"], parent_bg=C["bg"], size=12
        )
        self.wan_lbl = tk.Label(self.nat_row, text=app.t("room.wan"), bg=C["bg"], fg=C["dim"], font=f(9))
        self._wan_visible = False

        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=36, pady=(0, 20))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left_panel = Card(body, bg=C["card"])
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        head = tk.Frame(left_panel, bg=C["card"])
        head.pack(fill="x", padx=18, pady=(16, 2))
        tk.Label(head, text=app.t("room.players"), bg=C["card"], fg=C["text"], font=f(13, True)).pack(side="left")
        self.setup_btn = RButton(head, app.t("room.settings"), self._open_config, width=100, height=32, bg=C["card2"], size=10)
        self.config_lbl = tk.Label(left_panel, text="", bg=C["card"], fg=C["muted"], font=f(10))
        self.config_lbl.pack(anchor="w", padx=20, pady=(0, 2))

        self.left_scroll = ScrollFrame(left_panel, bg=C["card"])
        self.left_scroll.pack(fill="both", expand=True, padx=(6, 4), pady=(2, 4))
        self.seat_wrap = tk.Frame(self.left_scroll.inner, bg=C["card"])
        self.seat_wrap.pack(fill="x", padx=8, pady=6)
        self.bench_head = tk.Label(self.left_scroll.inner, text=app.t("room.spectators"), bg=C["card"], fg=C["muted"], font=f(11))
        self.bench_head.pack(anchor="w", padx=14, pady=(6, 2))
        self.bench_wrap = tk.Frame(self.left_scroll.inner, bg=C["card"])
        self.bench_wrap.pack(fill="x", padx=8, pady=(0, 8))
        self.status = tk.Label(left_panel, text="", bg=C["card"], fg=C["muted"], font=f(11))
        self.status.pack(anchor="w", padx=20)
        self.start_btn = RButton(left_panel, app.t("room.start"), self._start, width=260, height=48, bg=C["accent"])
        self.start_btn.pack(anchor="w", padx=20, pady=(8, 18))

        right = Card(body, bg=C["card"])
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(right, text=app.t("room.chat"), bg=C["card"], fg=C["text"], font=f(13, True)).pack(
            anchor="w", padx=18, pady=(16, 6)
        )
        self.chat = ChatBox(right, bg=C["bg2"], size=10)
        self.chat.pack(fill="both", expand=True, padx=12, pady=6)
        row = tk.Frame(right, bg=C["card"])
        row.pack(fill="x", padx=12, pady=(4, 14))
        self.entry = tk.Entry(
            row,
            bg=C["bg2"],
            fg=C["text"],
            insertbackground=C["text"],
            bd=0,
            highlightthickness=1,
            highlightbackground=C["line"],
            font=f(11),
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self._send())
        RButton(row, app.t("game.send"), self._send, width=84, height=40, bg=C["accent"], size=10).pack(side="left")

    # ------------------------------------------------------------- helpers
    def _layout_seats(self, players, me=None):
        for tile in self.seat_tiles:
            tile.destroy()
        self.seat_tiles = []
        for p in players:
            tile = SeatTile(self.seat_wrap, p["seat"], p.get("name", ""), p.get("host"), p.get("connected", True),
                            me=me == p["seat"], onclick=self._kick)
            self.seat_tiles.append(tile)
        cols = 5 if len(players) > 8 else 4
        for idx, tile in enumerate(self.seat_tiles):
            tile.grid(row=idx // cols, column=idx % cols, padx=5, pady=5)
        for c in range(cols):
            self.seat_wrap.columnconfigure(c, weight=1)

    def _layout_bench(self, bench):
        for tile in self.bench_tiles:
            tile.destroy()
        self.bench_tiles = []
        for b in bench:
            tile = SeatTile(self.bench_wrap, b["seat"], b.get("name", ""), False, True, w=100, h=86)
            self.bench_tiles.append(tile)
        for idx, tile in enumerate(self.bench_tiles):
            tile.pack(side="left", padx=5)
        if not any(b.get("name") for b in bench):
            tk.Label(self.bench_wrap, text=self.app.t("room.empty"), bg=C["card"], fg=C["dim"], font=f(9)).pack(
                side="left", padx=8
            )

    def _render_room(self):
        room = self.app.room or self.room
        if not room:
            self.status.configure(text=self.app.t("mp.connecting"))
            return
        self.room = room
        cfg = room.get("config", {})
        self.code_chip.set(room.get("code", ""))
        self.addr.configure(text=f"{room.get('ip', '')}:{room.get('port', '')}")
        self._render_nat(room)
        self.config_lbl.configure(
            text=self.app.t("room.config", n=cfg.get("players", 0), w=cfg.get("wolves", 0),
                            g=cfg.get("gods", 0), v=cfg.get("villagers", 0))
        )
        me = room.get("you")
        players = room.get("players", [])
        bench = room.get("spectators", [])
        sig = (
            room.get("code"),
            tuple(cfg.items()),
            tuple((p.get("seat"), p.get("name"), p.get("host"), p.get("connected")) for p in players),
            tuple((b.get("seat"), b.get("name")) for b in bench),
            me,
        )
        if sig != getattr(self, "_sig", None):
            self._sig = sig
            self._layout_seats(players, me)
            self._layout_bench(bench)
        names = [p for p in room.get("players", []) if p.get("name")]
        filled = len(names)
        total = cfg.get("players", 0)
        is_host = bool(room.get("you_are_host"))
        self.setup_btn.pack_forget()
        if is_host and room.get("phase") == "lobby":
            self.setup_btn.pack(side="right")
        if is_host:
            self.start_btn.set_text(self.app.t("room.start"))
            self.start_btn.set_enabled(filled >= total)
            self.status.configure(
                text="" if filled >= total else self.app.t("room.need", n=total - filled), fg=C["muted"]
            )
        else:
            self.start_btn.set_enabled(False)
            self.start_btn.set_text(self.app.t("room.waiting"))
            self.status.configure(text=self.app.t("room.need", n=max(0, total - filled)), fg=C["muted"])
        if not self._voice_started and self.app.client and self.app.client.welcome:
            w = self.app.client.welcome
            self._voice_started = True
            self.app.start_voice(w.get("ip") or "127.0.0.1", w.get("voice_port") or 0)

    def _render_nat(self, room):
        """Show whether the room is reachable from outside the LAN."""
        mesh = getattr(self.app, "mesh", None)
        if mesh is not None:
            if self._wan_visible:
                self.wan_chip.pack_forget()
                self.wan_lbl.pack_forget()
                self._wan_visible = False
            self.port_lbl.configure(text="")
            if not room.get("you_are_host"):
                self.nat_lbl.configure(text="")
                return
            if mesh.state == "up":
                text, color = self.app.t("room.mesh_up"), C["green"]
            elif mesh.state == "failed":
                reason = mesh.error or ""
                text = self.app.t("room.mesh_failed")
                if reason:
                    text = f"{text}（{reason}）"
                color = C["danger"]
            else:
                text, color = self.app.t("room.mesh_starting"), C["muted"]
            self.nat_lbl.configure(text=text, fg=color)
            return
        state = room.get("nat_state") or "off"
        wan_code = room.get("wan_code") or ""
        if wan_code:
            self.wan_chip.set(wan_code)
            if not self._wan_visible:
                self.wan_lbl.pack(side="left", padx=(14, 4))
                self.wan_chip.pack(side="left")
                self._wan_visible = True
        elif self._wan_visible:
            self.wan_chip.pack_forget()
            self.wan_lbl.pack_forget()
            self._wan_visible = False
        if not room.get("you_are_host"):
            self.nat_lbl.configure(text="")
            self.port_lbl.configure(text="")
            return
        preferred = room.get("preferred_port") or 0
        if preferred and room.get("port_fallback"):
            self.port_lbl.configure(
                text=self.app.t("room.port_fallback", port=preferred, used=room.get("port", "")), fg=C["gold"]
            )
        elif preferred:
            self.port_lbl.configure(text=self.app.t("room.port_fixed", port=preferred), fg=C["green"])
        else:
            self.port_lbl.configure(text="")
        if state == "mapped":
            text, color = self.app.t("room.nat_mapped"), C["green"]
        elif state == "searching":
            text, color = self.app.t("room.nat_searching"), C["muted"]
        elif state == "partial":
            text, color = self.app.t("room.nat_partial"), C["gold"]
        elif state == "failed":
            text, color = self.app.t("room.nat_failed"), C["danger"]
        else:
            text, color = self.app.t("room.nat_off"), C["dim"]
        self.nat_lbl.configure(text=text, fg=color)

    def _pump_lobby(self):
        self._pump_id = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:  # the window was destroyed while the timer was queued
            return
        try:
            self._render_room()
        except Exception:  # noqa: BLE001 - a render error must not freeze the lobby
            pass
        self._pump_id = self.after(400, self._pump_lobby)

    # ------------------------------------------------------------- actions
    def _copy(self):
        room = self.app.room or {}
        # Prefer the internet code: that is the one remote friends need.
        code = room.get("wan_code") or room.get("code", "")
        try:
            self.clipboard_clear()
            self.clipboard_append(code)
            self.status.configure(text=self.app.t("room.copied"), fg=C["green"])
        except tk.TclError:
            pass

    def _send(self):
        text = self.entry.get().strip()
        if not text or not self.app.client:
            return
        self.app.client.chat(text)
        self.entry.delete(0, "end")

    def _kick(self, seat):
        room = self.app.room or {}
        if not room.get("you_are_host") or room.get("phase") != "lobby":
            return
        player = next((p for p in room.get("players", []) if p["seat"] == seat), None)
        if not player or not player.get("name") or player.get("host"):
            return
        self.app.client.kick(seat)

    def _start(self):
        if self.app.client:
            self.app.client.start_game()

    def _leave(self):
        self.app.close_room()
        from .screens_home import MenuScreen

        self.app.show(MenuScreen)

    def _open_config(self):
        room = self.app.room or {}
        if not room.get("you_are_host"):
            return
        cfg = room.get("config", {})
        win = tk.Toplevel(self)
        win.title(self.app.t("create.title"))
        win.configure(bg=C["bg"])
        win.geometry("460x420")
        win.transient(self.app)
        win.grab_set()
        tk.Label(win, text=self.app.t("create.title"), bg=C["bg"], fg=C["text"], font=f(18, True)).pack(pady=(24, 8))
        state = {"players": cfg.get("players", 8), "wolves": cfg.get("wolves", 2), "gods": cfg.get("gods", 2)}
        total_lbl = tk.Label(win, text="", bg=C["bg"], fg=C["gold"], font=f(12, True))
        total_lbl.pack(pady=6)

        def update():
            state["wolves_stepper"].maximum = max_wolves(state["players"])
            state["wolves"] = max(1, min(state["wolves"], max_wolves(state["players"])))
            state["wolves_stepper"].set(state["wolves"])
            state["gods"] = max(1, min(state["gods"], min(5, state["players"] - state["wolves"])))
            v = state["players"] - state["wolves"] - state["gods"]
            total_lbl.configure(text=self.app.t("room.config", n=state["players"], w=state["wolves"], g=state["gods"], v=v))

        for key, attr, lo, hi in (
            ("create.players", "players", 4, 15),
            ("create.wolves", "wolves", 1, 14),
            ("create.gods", "gods", 1, 5),
        ):
            row = tk.Frame(win, bg=C["bg"])
            row.pack(fill="x", padx=50, pady=6)
            tk.Label(row, text=self.app.t(key), bg=C["bg"], fg=C["text"], font=f(12)).pack(side="left")
            if attr == "wolves":
                hi = max_wolves(state["players"])
            step = Stepper(row, min(state[attr], hi), lo, hi, lambda v, a=attr: (state.__setitem__(a, v), update()))
            step.pack(side="right")
            setattr(step, "_attr", attr)
            state[attr + "_stepper"] = step
        def save():
            if self.app.client:
                self.app.client.set_config(state["players"], state["wolves"], state["gods"])
            win.destroy()

        update()
        RButton(win, self.app.t("common.confirm"), save, width=220, height=44, bg=C["accent"]).pack(pady=18)

    # -------------------------------------------------------------- events
    def on_event(self, ev: dict) -> bool:
        op = ev.get("op")
        if op == "room":
            self.app.room = ev
            self._render_room()
            return True
        if op == "welcome":
            if not self._voice_started:
                self._voice_started = True
                self.app.start_voice(ev.get("ip") or "127.0.0.1", ev.get("voice_port") or 0)
            return True
        if op == "chat":
            tag = "dead" if ev.get("channel") == "dead" else "room"
            self.chat.append(f"{ev.get('name', '')}: ", ev.get("text", ""), tag)
            return True
        if op == "chat_history":
            self.chat.clear()
            for item in ev.get("items", []):
                tag = "dead" if item.get("channel") == "dead" else "room"
                self.chat.append(f"{item.get('name', '')}: ", item.get("text", ""), tag)
            return True
        if op == "game_started":
            self.app.results = None
            self.app.snap = None
            from .screens_game import GameScreen

            self.app.show(GameScreen)
            return True
        if op == "state" and (self.app.room or {}).get("phase") == "playing":
            self.app.snap = ev.get("snap")
            from .screens_game import GameScreen

            self.app.show(GameScreen)
            return True
        if op == "kicked":
            self.app.close_room()
            from .screens_home import MenuScreen

            messagebox.showinfo(self.app.t("room.title"), self.app.t("room.kicked"))
            self.app.show(MenuScreen)
            return True
        if op == "error":
            key = ev.get("key", "")
            if key:
                self.status.configure(text=self.app.t(key), fg=C["danger"])
            return True
        return False
