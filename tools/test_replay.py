"""Replay viewer smoke test against a real simulated match."""

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")
sys.path.insert(0, "tools")
os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfrp_")

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from simulate import play  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402
from wolfgame.ui.replay import ReplayWindow  # noqa: E402
from wolfgame.ui.screens_home import MenuScreen  # noqa: E402


def pump(app, seconds=0.4):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def main():
    game, _ = play(9, 2, 3, 11, verbose=False)
    replay = game.results.get("replay")
    ok = bool(replay) and len(replay.get("events") or []) > 5
    print("replay events:", len(replay.get("events") or []))

    app = App()
    app.store.nickname = "复盘测试"
    app.show(MenuScreen)
    pump(app, 0.4)
    win = ReplayWindow(app, replay, subtitle="测试对局")
    pump(app, 0.5)
    ok &= len(win.events) == len(replay["events"]) + 1
    win._select(1)
    pump(app, 0.2)
    print("event 1:", win.detail.cget("text"))
    # jump to the first death event and verify the card is marked out
    death_idx = next((i for i, e in enumerate(win.events) if e.get("kind") == "deaths"), None)
    if death_idx is not None:
        win._select(death_idx)
        pump(app, 0.2)
        dead_seats = win.events[death_idx].get("seats") or []
        for seat in dead_seats:
            card = win.cards.get(int(seat))
            ok &= card is not None and card["status"].cget("text") != ""
        print("death event:", win.detail.cget("text"), "dead:", dead_seats)
    win._step(1)
    pump(app, 0.2)
    print("pos:", win.pos_lbl.cget("text"))
    win._toggle_play()
    pump(app, 1.4)
    win._toggle_play()
    pump(app, 0.2)
    print("RESULT:", "PASS" if ok else "FAIL")
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
