"""The create-room screen must not let wolves reach the good-side count."""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfcreate_")

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from wolfgame.config import max_wolves  # noqa: E402
from wolfgame.ui import screens_room  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


def pump(app, seconds=0.3):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def main():
    app = App()
    app.store.nickname = "测试员"
    app.geometry("1180x760+20+20")
    from wolfgame.ui.screens_home import MenuScreen

    app.show(MenuScreen)
    pump(app, 0.4)
    app.show(screens_room.CreateRoomScreen)
    pump(app, 0.4)
    scr = app.screen
    ok = True

    def check(label, cond):
        nonlocal ok
        if not cond:
            print("FAILED:", label)
        ok = ok and bool(cond)

    # shrink the table to 6 seats — wolves must be clamped to 2
    scr._change("players", 6)
    pump(app, 0.2)
    check("players=6 clamp", scr.wolves <= max_wolves(6))
    check("stepper maximum follows table", scr.wolves_stepper.maximum == max_wolves(6))
    print("6 players -> wolves", scr.wolves, "max", scr.wolves_stepper.maximum)

    # keep pressing + — it must never pass the cap
    for _ in range(10):
        scr._change("wolves", scr.wolves + 1)
    pump(app, 0.2)
    check("plus button capped", scr.wolves == max_wolves(6))
    check("good side larger", 6 - scr.wolves > scr.wolves)
    print("after 10 presses -> wolves", scr.wolves)

    # grow the table again: the cap rises but good always outnumbers wolves
    for players in (4, 8, 12, 15):
        scr._change("players", players)
        pump(app, 0.1)
        check(f"players={players} cap", scr.wolves <= max_wolves(players))
        check(f"players={players} good wins count", players - scr.wolves > scr.wolves)
        text = scr.good_lbl.cget("text")
        check(f"players={players} hint", app.t("create.good_line")[:2] in text)
    print("hint:", scr.good_lbl.cget("text"))

    # the server is the last line of defence: ask it for an illegal setup
    from wolfgame.server import RoomServer

    cfg = RoomServer._normalize_config(6, 5, 1)
    check("server clamps", cfg["wolves"] <= max_wolves(6) and cfg["wolves"] < 6 - cfg["wolves"])
    print("server config:", cfg)

    print("RESULT:", "PASS" if ok else "FAIL")
    pump(app, 0.2)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
