"""Replay viewer: step through a finished match with full information."""

from __future__ import annotations

import tkinter as tk

from ..config import C
from ..roles import ROLES
from .theme import darken, f, rounded_rect
from .widgets import RButton, ScrollFrame


class ReplayWindow(tk.Toplevel):
    def __init__(self, app, replay: dict, subtitle: str = ""):
        super().__init__(app)
        self.app = app
        self.replay = replay or {}
        self.events = [{"kind": "start", "round": 0}] + list(self.replay.get("events") or [])
        self.players = {int(p["seat"]): p for p in self.replay.get("players") or []}
        self.index = 0
        self.playing = False
        self._play_job = None
        self.entry_labels: list[tk.Label] = []

        self.title(app.t("replay.title"))
        self.configure(bg=C["bg"])
        self.geometry("1060x720")
        self.minsize(900, 620)
        self.transient(app)

        self._build(subtitle)
        self._select(0)

    # ------------------------------------------------------------------ ui
    def _build(self, subtitle):
        app = self.app
        head = tk.Frame(self, bg=C["bg"])
        head.pack(fill="x", padx=26, pady=(18, 6))
        left = tk.Frame(head, bg=C["bg"])
        left.pack(side="left")
        tk.Label(left, text=app.t("replay.title"), bg=C["bg"], fg=C["text"], font=f(22, True)).pack(anchor="w")
        cfg = self.replay.get("config") or {}
        meta = app.t(
            "replay.meta",
            n=cfg.get("players", len(self.players)),
            w=cfg.get("wolves", 0),
            g=cfg.get("gods", 0),
            r=self.replay.get("rounds", 0),
        )
        if subtitle:
            meta = subtitle + "  ·  " + meta
        tk.Label(left, text=meta, bg=C["bg"], fg=C["muted"], font=f(10)).pack(anchor="w")
        RButton(head, app.t("common.close"), self.destroy, width=100, height=38, bg=C["card2"], size=10).pack(
            side="right"
        )

        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=26, pady=(4, 8))
        body.columnconfigure(0, weight=2, uniform="rp")
        body.columnconfigure(1, weight=3, uniform="rp")
        body.rowconfigure(0, weight=1)

        # timeline -----------------------------------------------------
        tl_card = tk.Frame(body, bg=C["card"], highlightbackground=C["line"], highlightthickness=1)
        tl_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(tl_card, text=app.t("replay.timeline"), bg=C["card"], fg=C["text"], font=f(12, True)).pack(
            anchor="w", padx=16, pady=(12, 6)
        )
        self.tl = ScrollFrame(tl_card, bg=C["card"])
        self.tl.pack(fill="both", expand=True, padx=(8, 0), pady=(0, 10))

        # board --------------------------------------------------------
        right = tk.Frame(body, bg=C["bg"])
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        self.detail = tk.Label(
            right,
            text="",
            bg=C["card2"],
            fg=C["text"],
            font=f(12, True),
            anchor="w",
            justify="left",
            wraplength=520,
            padx=14,
            pady=10,
        )
        self.detail.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.board = tk.Frame(right, bg=C["bg"])
        self.board.grid(row=1, column=0, sticky="nsew")
        self.cards: dict[int, dict] = {}
        self._build_board()

        # controls -----------------------------------------------------
        ctrl = tk.Frame(self, bg=C["bg"])
        ctrl.pack(fill="x", padx=26, pady=(0, 18))
        self.prev_btn = RButton(ctrl, "‹", lambda: self._step(-1), width=54, height=42, bg=C["card2"], size=16)
        self.prev_btn.pack(side="left")
        self.play_btn = RButton(ctrl, self.app.t("replay.play"), self._toggle_play, width=110, height=42,
                                bg=C["accent"], size=11)
        self.play_btn.pack(side="left", padx=8)
        self.next_btn = RButton(ctrl, "›", lambda: self._step(1), width=54, height=42, bg=C["card2"], size=16)
        self.next_btn.pack(side="left")
        self.pos_lbl = tk.Label(ctrl, text="", bg=C["bg"], fg=C["muted"], font=f(11))
        self.pos_lbl.pack(side="left", padx=14)
        winner = self.replay.get("winner")
        self.winner_lbl = tk.Label(
            ctrl,
            text=self._winner_text(winner),
            bg=C["bg"],
            fg={"wolf": C["accent"], "lovers": C["purple"]}.get(winner, C["green"]),
            font=f(14, True),
        )
        self.winner_lbl.pack(side="right")

        self._fill_timeline()

    def _build_board(self):
        n = len(self.players) or 12
        cols = 4
        for idx, seat in enumerate(sorted(self.players)):
            p = self.players[seat]
            card = tk.Frame(self.board, bg=C["card"], highlightbackground=C["line"], highlightthickness=1)
            card.grid(row=idx // cols, column=idx % cols, padx=5, pady=5, sticky="nsew")
            header = tk.Frame(card, bg=C["card"])
            header.pack(fill="x", padx=8, pady=(7, 0))
            tk.Label(header, text=str(seat), bg=C["card"], fg=C["muted"], font=f(10, True)).pack(side="left")
            status = tk.Label(header, text="", bg=C["card"], fg=C["dim"], font=f(8))
            status.pack(side="right")
            name = tk.Label(card, text=p.get("name", ""), bg=C["card"], fg=C["text"], font=f(10, True), anchor="w")
            name.pack(fill="x", padx=8)
            role = ROLES.get(p.get("role"), ROLES["villager"])
            role_lbl = tk.Label(card, text=role[self.app.lang]["name"], bg=C["card"], fg=role["color"],
                                font=f(10, True), anchor="w")
            role_lbl.pack(fill="x", padx=8, pady=(0, 7))
            self.cards[seat] = {"frame": card, "name": name, "role": role_lbl, "status": status}
        for c in range(cols):
            self.board.columnconfigure(c, weight=1)
        for r in range((n + cols - 1) // cols):
            self.board.rowconfigure(r, weight=1)

    def _fill_timeline(self):
        for i, ev in enumerate(self.events):
            text = self._event_text(ev)
            if ev.get("kind") == "night":
                text = "— " + text + " —"
            lbl = tk.Label(
                self.tl.inner,
                text=text,
                bg=C["card"],
                fg=C["muted"] if ev.get("kind") not in ("deaths", "exile", "end") else C["text"],
                font=f(10, ev.get("kind") in ("night", "deaths", "exile", "end")),
                anchor="w",
                justify="left",
                wraplength=330,
                padx=10,
                pady=5,
                cursor="hand2",
            )
            lbl.pack(fill="x", padx=6, pady=1)
            lbl.bind("<Button-1>", lambda e, i=i: self._select(i))
            self.entry_labels.append(lbl)

    # ------------------------------------------------------------- helpers
    def _pname(self, seat):
        p = self.players.get(int(seat)) if seat is not None else None
        if not p:
            return self.app.t("game.seat", n=seat)
        if self.app.lang == "zh":
            return f"{p['name']}（{seat} 号）"
        return f"{p['name']} (seat {seat})"

    def _votes_detail(self, votes):
        items = [f"{s}→{t}" for s, t in (votes or {}).items()]
        if len(items) > 8:
            items = items[:8] + ["…"]
        return ("、" if self.app.lang == "zh" else ", ").join(items)

    def _event_text(self, ev):
        app = self.app
        k = ev.get("kind")
        rnd = ev.get("round", 0)
        if k == "start":
            return app.t("replay.start", n=len(self.players))
        if k == "night":
            return app.t("replay.night", n=ev.get("n", rnd))
        if k == "dawn":
            return app.t("replay.dawn", n=rnd)
        if k == "guard":
            return app.t("replay.guard", name=self._pname(ev.get("seat")), target=self._pname(ev.get("target")))
        if k == "wolf":
            detail = self._votes_detail(ev.get("votes"))
            base = app.t("replay.wolf", target=self._pname(ev.get("target")))
            return base + (("  ·  " + app.t("replay.wolf_votes", detail=detail)) if detail else "")
        if k == "witch_save":
            return app.t("replay.witch_save", target=self._pname(ev.get("target")))
        if k == "witch_poison":
            return app.t("replay.witch_poison", target=self._pname(ev.get("target")))
        if k in ("witch_pass", "peace"):
            return app.t("replay.peace") if k == "peace" else app.t("replay.witch_pass")
        if k == "seer":
            mark = app.t("replay.result_wolf") if ev.get("result") == "wolf" else app.t("replay.result_good")
            return app.t("replay.seer", name=self._pname(ev.get("seat")), target=self._pname(ev.get("target")), result=mark)
        if k == "deaths":
            seats = ev.get("seats") or []
            names = "、".join(self._pname(s) for s in seats) if self.app.lang == "zh" else ", ".join(self._pname(s) for s in seats)
            return app.t("replay.deaths", seats=names)
        if k == "speech":
            return app.t("replay.speech", name=self._pname(ev.get("seat")))
        if k == "chat":
            return app.t("replay.chat", name=ev.get("name") or self._pname(ev.get("seat")), text=ev.get("text", ""))
        if k == "vote":
            if ev.get("result") == "tie":
                return app.t("replay.vote_tie")
            detail = self._votes_detail(ev.get("votes"))
            return app.t("replay.vote", detail=detail) + "  →  " + app.t("replay.exile_target", name=self._pname(ev.get("target")))
        if k == "exile":
            return app.t("replay.exile", name=self._pname(ev.get("seat")))
        if k == "idiot":
            return app.t("replay.idiot", name=self._pname(ev.get("seat")))
        if k == "hunter":
            return app.t("replay.hunter", name=self._pname(ev.get("seat")), target=self._pname(ev.get("target")))
        if k == "knight":
            key = "replay.knight_hit" if ev.get("hit") else "replay.knight_miss"
            return app.t(key, name=self._pname(ev.get("seat")), target=self._pname(ev.get("target")))
        if k == "wwk":
            return app.t("replay.wwk", name=self._pname(ev.get("seat")), target=self._pname(ev.get("target")))
        if k == "cupid":
            lovers = ev.get("lovers") or []
            if len(lovers) == 2:
                return app.t("replay.cupid", a=self._pname(lovers[0]), b=self._pname(lovers[1]))
            return str(k)
        if k == "grave":
            info = ev.get("info")
            if info is None:
                return app.t("replay.grave", info="—")
            text = app.t("replay.grave_wolf") if info else app.t("replay.grave_good")
            return app.t("replay.grave", info=text)
        if k == "grief":
            return app.t("replay.grief", a=self._pname(ev.get("a")), b=self._pname(ev.get("b")))
        if k == "hunter_pass":
            return app.t("replay.hunter_pass", name=self._pname(ev.get("seat")))
        if k == "end":
            return app.t("replay.end", winner=self._winner_text(ev.get("winner")))
        return str(k)

    def _winner_text(self, winner) -> str:
        if winner == "wolf":
            return self.app.t("replay.winner_wolf")
        if winner == "lovers":
            return self.app.t("replay.winner_lovers")
        return self.app.t("replay.winner_good")

    def _state_at(self, index):
        alive = {seat: True for seat in self.players}
        for ev in self.events[: index + 1]:
            k = ev.get("kind")
            if k == "deaths":
                for s in ev.get("seats") or []:
                    alive[int(s)] = False
            elif k in ("exile", "hunter"):
                seat = ev.get("seat") if k == "exile" else ev.get("target")
                if seat is not None:
                    alive[int(seat)] = False
            elif k == "idiot":
                pass
        return alive

    # ------------------------------------------------------------ actions
    def _select(self, index):
        self.index = max(0, min(len(self.events) - 1, index))
        alive = self._state_at(self.index)
        for seat, card in self.cards.items():
            dead = not alive.get(seat, True)
            card["frame"].configure(bg=darken(C["card"], 0.25) if dead else C["card"])
            for w in (card["name"], card["role"], card["status"]):
                w.configure(bg=darken(C["card"], 0.25) if dead else C["card"])
            card["name"].configure(fg=C["dim"] if dead else C["text"])
            card["role"].configure(fg=C["dim"] if dead else ROLES.get(
                self.players[seat].get("role"), ROLES["villager"])["color"])
            card["status"].configure(text=self.app.t("replay.dead") if dead else "", fg=C["accent"])
            card["frame"].configure(highlightbackground=C["accent"] if self.index and self._event_seat() == seat else C["line"])
        for i, lbl in enumerate(self.entry_labels):
            if i == self.index:
                lbl.configure(bg=C["accent"], fg="#ffffff")
            else:
                kind = self.events[i].get("kind")
                lbl.configure(bg=C["card"], fg=C["text"] if kind in ("deaths", "exile", "end") else C["muted"])
        ev = self.events[self.index]
        self.detail.configure(text=self._event_text(ev))
        self.pos_lbl.configure(text=f"{self.index + 1} / {len(self.events)}")
        self.prev_btn.set_enabled(self.index > 0)
        self.next_btn.set_enabled(self.index < len(self.events) - 1)
        # keep the selected row visible (centre it when possible)
        try:
            self.tl.update_idletasks()
            lbl = self.entry_labels[self.index]
            total = max(1, self.tl.inner.winfo_height())
            view = max(1, self.tl.canvas.winfo_height())
            if total > view:
                y = lbl.winfo_y()
                h = lbl.winfo_height()
                target = y - (view - h) / 2
                self.tl.canvas.yview_moveto(max(0.0, min(1.0, target / total)))
        except (tk.TclError, IndexError):
            pass

    def _event_seat(self):
        ev = self.events[self.index]
        for key in ("seat", "target"):
            if ev.get(key) is not None:
                try:
                    return int(ev[key])
                except (TypeError, ValueError):
                    return None
        return None

    def _step(self, delta):
        self._select(self.index + delta)

    def _toggle_play(self):
        self.playing = not self.playing
        self.play_btn.set_text(self.app.t("replay.pause") if self.playing else self.app.t("replay.play"))
        if self.playing:
            self._tick()
        elif self._play_job:
            self.after_cancel(self._play_job)
            self._play_job = None

    def _tick(self):
        if not self.playing:
            return
        if self.index >= len(self.events) - 1:
            self._toggle_play()
            return
        self._step(1)
        self._play_job = self.after(1100, self._tick)

    def destroy(self):
        self.playing = False
        if self._play_job:
            try:
                self.after_cancel(self._play_job)
            except tk.TclError:
                pass
        super().destroy()
