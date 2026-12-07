"""Desktop UI checks: target selection survives state ticks, seer panel, scrolling."""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfui_")

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from wolfgame.config import C  # noqa: E402
from wolfgame.ui import screens_game  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


def fake_snap(role="seer", targets=(2, 3, 4, 5), checks=None):
    names = ["夜行者", "老猎人", "小女巫", "阿狼", "村民甲", "守卫老张", "白痴", "预言家"]
    players = []
    for i, n in enumerate(names, start=1):
        players.append({"seat": i, "name": n, "alive": i not in (3,), "connected": True,
                        "host": i == 1, "voted": False, "votes": 0, "role": None})
    return {
        "phase": "vote", "round": 2, "remaining": 25, "over": False, "winner": None, "seat": 1,
        "players": players, "speaker": None, "god_view": False, "acted": [], "dead_tonight": [],
        "vote_result": None, "log": [], "mvp": None,
        "me": {"role": role, "alive": True, "can_vote": True, "heal_left": 1, "poison_left": 1, "guard_last": None},
        "checks": checks or [{"seat": 3, "result": "wolf", "round": 1}, {"seat": 6, "result": "good", "round": 2}],
        "action": {"kind": "vote", "targets": list(targets), "self": False},
    }


def pump(app, seconds=0.4):
    import time
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def main():
    app = App()
    app.store.nickname = "测试员"
    app.geometry("1120x700+20+20")
    from wolfgame.ui.screens_home import MenuScreen

    app.show(MenuScreen)
    pump(app, 0.6)

    app.my_seat = 1
    app.snap = fake_snap()
    app.show(screens_game.GameScreen)
    gs = app.screen
    gs.snap = fake_snap()
    gs._render()
    pump(app, 0.5)

    ok = True
    ok &= "查验记录" in gs.checks.cget("text")
    print("checks label:", gs.checks.cget("text"))

    gs._pick(3)
    pump(app, 0.2)
    ok &= gs.selected == 3
    # simulate a server tick with the same action
    gs.snap = fake_snap()
    gs._render()
    pump(app, 0.2)
    ok &= gs.selected == 3
    print("selected after tick:", gs.selected)

    # new action signature resets the pick
    gs.snap = fake_snap()
    gs.snap["action"] = {"kind": "vote", "targets": [5, 6, 7, 8], "self": False}
    gs._render()
    pump(app, 0.2)
    ok &= gs.selected is None
    print("selected after new action:", gs.selected)

    # ScrollFrame: thumb appears and wheel scrolling moves the view
    import tkinter as tk
    from wolfgame.ui.widgets import ScrollFrame

    holder = tk.Frame(app, bg=C["bg"])
    holder.place(x=0, y=0, width=220, height=120)
    sf = ScrollFrame(holder, bg=C["bg"])
    sf.pack(fill="both", expand=True)
    for i in range(40):
        tk.Label(sf.inner, text="row %d" % i, bg=C["bg"], fg=C["text"]).pack(anchor="w")
    pump(app, 0.5)
    visible = bool(sf.thumb.winfo_ismapped())
    before = sf.canvas.yview()[0]
    sf.scroll(-120)
    pump(app, 0.2)
    after = sf.canvas.yview()[0]
    print("scroll thumb visible:", visible, "yview", before, "->", after)
    ok &= visible and after > before
    holder.destroy()

    print("RESULT:", "PASS" if ok else "FAIL")
    pump(app, 0.3)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
