"""Desktop UI checks for the action panels of the 0.0.5.1 roles."""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfroles_")

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from wolfgame.ui import screens_game  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


class FakeClient:
    def __init__(self):
        import queue
        self.sent = []
        self.events = queue.Queue()

    def action(self, payload):
        self.sent.append(payload)


def base_snap(role, action, phase="discussion", extra_me=None):
    names = [f"P{i}" for i in range(1, 7)]
    players = [
        {"seat": i, "name": n, "alive": True, "connected": True, "host": i == 1,
         "voted": False, "votes": 0, "role": None}
        for i, n in enumerate(names, start=1)
    ]
    me = {"role": role, "alive": True, "can_vote": True, "heal_left": 1, "poison_left": 1,
          "guard_last": None, "lovers": [], "duel_used": False, "bomb_used": False}
    me.update(extra_me or {})
    return {
        "phase": phase, "round": 1, "remaining": 20, "over": False, "winner": None, "seat": 1,
        "players": players, "speaker": 1, "god_view": False, "acted": [], "dead_tonight": [],
        "vote_result": None, "log": [], "mvp": None, "me": me, "action": action,
    }


def pump(app, seconds=0.25):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def texts(widget):
    out = []
    stack = [widget]
    while stack:
        w = stack.pop()
        stack.extend(w.winfo_children())
        try:
            if "text" in w.keys():
                out.append(str(w.cget("text")))
        except Exception:  # noqa: BLE001
            continue
    return out


def show(app, snap):
    app.snap = snap
    app.show(screens_game.GameScreen)
    gs = app.screen
    gs.snap = snap
    gs._action_sig = None
    gs._render()
    return gs


def main():
    app = App()
    app.store.nickname = "测试员"
    app.geometry("1180x760+20+20")
    client = FakeClient()
    ok = True

    # ------------------------------------------------------------- cupid
    snap = base_snap("cupid", {"kind": "cupid", "targets": [2, 3, 4, 5, 6], "pick": 2, "self": True},
                     phase="cupid")
    gs = show(app, snap)
    app.client = client
    pump(app)
    hit4 = app.t("game.cupid") in texts(gs.action)
    print("cupid title:", hit4, texts(gs.action)[:6])
    ok &= hit4
    gs._cupid_toggle(3)
    gs._cupid_toggle(5)
    pump(app)
    hit = app.t("game.cupid_need", n=2) in texts(gs.action)
    print("cupid need label:", hit, texts(gs.action)[:6])
    ok &= hit
    gs._cupid_confirm()
    ok &= client.sent and client.sent[-1] == {"type": "cupid", "lovers": [3, 5]}
    print("cupid panel ->", client.sent[-1] if client.sent else None)

    # ------------------------------------------------------------- knight
    client.sent.clear()
    snap = base_snap("knight", {"kind": "knight", "targets": [2, 3, 4], "once": True})
    gs = show(app, snap)
    app.client = client
    pump(app)
    hit5 = app.t("game.knight") in texts(gs.action)
    print("knight title:", hit5, texts(gs.action)[:6])
    ok &= hit5
    gs.selected = 4
    gs._confirm("knight")
    ok &= client.sent[-1] == {"type": "knight", "target": 4}
    # dismissing hides the panel until the round changes
    snap2 = base_snap("knight", {"kind": "knight", "targets": [2, 3, 4], "once": True})
    gs = show(app, snap2)
    gs._day_dismiss("knight")
    pump(app)
    hit2 = app.t("game.knight_hint") in texts(gs.action)
    print("knight dismiss label:", hit2, texts(gs.action)[:6])
    ok &= hit2
    print("knight panel ->", client.sent[-1])

    # -------------------------------------------------- white wolf king
    client.sent.clear()
    snap = base_snap("white_wolf_king", {"kind": "wwk", "targets": [2, 3], "once": True},
                     extra_me={"bomb_used": False})
    gs = show(app, snap)
    app.client = client
    pump(app)
    hit6 = app.t("game.wwk") in texts(gs.action)
    print("wwk title:", hit6, texts(gs.action)[:6])
    ok &= hit6
    gs.selected = 2
    gs._confirm("wwk")
    ok &= client.sent[-1] == {"type": "wwk", "target": 2}
    print("wwk panel ->", client.sent[-1])

    # -------------------------------------------------------- gravekeeper
    client.sent.clear()
    snap = base_snap("gravekeeper", {"kind": "gravekeeper", "targets": [], "info": {"seat": 3, "wolf": True}},
                     phase="gravekeeper")
    snap["grave"] = True
    gs = show(app, snap)
    app.client = client
    pump(app)
    hit3 = any(app.t("role.grave_wolf") in x for x in texts(gs.action))
    print("grave label:", hit3, texts(gs.action)[:6])
    ok &= hit3
    gs._send_action({"type": "gravekeeper"})
    ok &= client.sent[-1] == {"type": "gravekeeper"}
    print("grave panel ->", client.sent[-1])

    # ------------------------------------------------------------ role sheet
    snap = base_snap("knight", None, extra_me={"lovers": [2, 3]})
    gs = show(app, snap)
    pump(app)
    gs._show_role()
    pump(app, 0.3)
    tops = [w for w in app.winfo_children() if w.winfo_class() == "Toplevel"]
    ok &= bool(tops)
    sheet = texts(tops[0]) if tops else []
    ok &= app.t("role.how") in sheet and app.t("role.lovers") in sheet
    print("role sheet blocks:", app.t("role.how") in sheet, app.t("role.lovers") in sheet)
    for win in tops:
        win.destroy()

    print("RESULT:", "PASS" if ok else "FAIL")
    pump(app, 0.2)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
