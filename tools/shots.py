"""Render every screen to PNG for visual inspection (not shipped)."""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfshots_")

from PIL import ImageGrab  # noqa: E402

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from wolfgame.ui.app import App  # noqa: E402
from winshot import capture_window  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shots")
os.makedirs(OUT, exist_ok=True)


def shot(app, name, delay=0.5):
    end = time.time() + delay
    while time.time() < end:
        app.update()
        time.sleep(0.02)
    path = os.path.join(OUT, name + ".png")
    hwnd = int(app.frame(), 16)
    if not capture_window(hwnd, path):
        x = app.winfo_rootx()
        y = app.winfo_rooty()
        w = app.winfo_width()
        h = app.winfo_height()
        ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(path)
    print("saved", path)


def fake_snap():
    players = []
    for i in range(1, 13):
        role = ["wolf", "wolf", "wolf", "seer", "witch", "hunter", "guard", "villager", "villager", "villager", "villager", "villager"][i - 1]
        players.append(
            {"seat": i, "name": f"玩家{i}", "alive": i not in (3, 7), "connected": True, "host": i == 1,
             "voted": i in (1, 2, 4), "votes": 0, "role": role if i in (3, 7) else None}
        )
    return {
        "phase": "vote",
        "round": 2,
        "remaining": 21,
        "over": False,
        "winner": None,
        "seat": 1,
        "players": players,
        "speaker": None,
        "god_view": False,
        "acted": [1],
        "dead_tonight": [],
        "vote_result": None,
        "log": [
            {"k": "ev.night", "a": {"n": 2}, "ts": 1},
            {"k": "ev.dawn", "a": {"n": 1}, "ts": 2},
            {"k": "ev.deaths", "a": {"seats": [3, 7]}, "ts": 3},
            {"k": "ev.speaking", "a": {"name": "玩家4", "seat": 4}, "ts": 4},
            {"k": "ev.vote_result", "a": {"name": "玩家9", "seat": 9}, "ts": 5},
        ],
        "mvp": None,
        "me": {"role": "seer", "alive": True, "can_vote": True, "heal_left": 1, "poison_left": 1, "guard_last": None},
        "checks": [{"seat": 3, "result": "wolf", "round": 1}, {"seat": 6, "result": "good", "round": 2}],
        "teammates": [2, 3],
        "action": {"kind": "vote", "targets": [4, 5, 6, 8, 9, 10, 11, 12], "self": False},
    }


def fake_room():
    players = []
    for i in range(1, 13):
        players.append({"seat": i, "name": f"玩家{i}" if i <= 7 else "", "connected": True, "host": i == 1})
    bench = [{"seat": i, "name": f"观众{i}" if i <= 1 else "", "connected": True} for i in range(1, 5)]
    return {
        "op": "room",
        "code": "K7M2-QP4X-9D",
        "ip": "192.168.1.23",
        "port": 51234,
        "config": {"players": 12, "wolves": 3, "gods": 4, "villagers": 5},
        "phase": "lobby",
        "players": players,
        "spectators": bench,
        "can_start": False,
        "you_are_host": True,
        "you": 1,
    }


def fake_results():
    roles = ["wolf", "wolf", "wolf", "seer", "witch", "hunter", "guard", "villager", "villager", "villager", "villager", "villager"]
    rows = []
    for i in range(1, 13):
        win = i <= 3
        rows.append(
            {
                "seat": i,
                "name": f"玩家{i}",
                "role": roles[i - 1],
                "side": "wolf" if i <= 3 else "good",
                "alive": i in (1, 2, 5, 8),
                "win": win,
                "score": 82.5 if i == 1 else 40 + i,
                "dims": {"win": 40 if win else 0, "skill": 22, "vote": 9, "survive": 8, "join": 4},
            }
        )
    return {"winner": "wolf", "mvp": 1, "rounds": 3, "rows": rows}


def main():
    app = App()
    app.store.nickname = "夜行者"
    app.store.save()
    app.geometry("1180x720+30+20")
    app.attributes("-topmost", True)
    app.show(__import__("wolfgame.ui.screens_home", fromlist=["SplashScreen"]).SplashScreen)
    app.screen.progress = 1.0
    app.screen.ready = True
    app.screen._draw()
    shot(app, "01_splash", 1.0)

    from wolfgame.ui import screens_game, screens_home, screens_room

    app.show(screens_home.NicknameScreen)
    shot(app, "02_nickname")

    app.show(screens_home.MenuScreen)
    shot(app, "03_menu")

    app.show(screens_home.LanguageScreen)
    shot(app, "04_language")

    app.show(screens_home.TutorialScreen)
    shot(app, "05_tutorial")

    app.show(screens_home.TutorialScreen, page=2)
    shot(app, "06_tutorial_roles")

    app.store.data["matches"] = [
        {"ts": time.time() - 3600 * i, "role": ["wolf", "seer", "villager", "witch"][i % 4], "win": i % 3 != 0,
         "score": 55 + i * 7, "players": 12}
        for i in range(6)
    ]
    app.show(screens_home.ProfileScreen)
    shot(app, "07_profile")

    app.show(screens_home.SettingsScreen)
    shot(app, "08_settings", 1.6)

    app.show(screens_home.AboutScreen)
    shot(app, "08b_about", 1.0)

    from wolfgame.ui.rolecard import role_detail_window

    win = role_detail_window(app, "white_wolf_king")
    end = time.time() + 0.8
    while time.time() < end:
        app.update()
        time.sleep(0.02)
    role_path = os.path.join(OUT, "08c_role_sheet.png")
    if not capture_window(int(win.winfo_id()), role_path):
        x, y = win.winfo_rootx(), win.winfo_rooty()
        ImageGrab.grab(bbox=(x, y, x + win.winfo_width(), y + win.winfo_height()), all_screens=True).save(role_path)
    print("saved", role_path)
    win.destroy()
    pump = end

    app.show(screens_home.MultiplayerScreen)
    shot(app, "09_multiplayer")

    app.show(screens_room.JoinRoomScreen)
    shot(app, "10_join")

    app.show(screens_room.CreateRoomScreen)
    shot(app, "11_create")

    app.show(screens_room.LobbyScreen)
    app.room = fake_room()
    app.screen._render_room()
    shot(app, "12_lobby")

    app.my_seat = 1
    app.snap = fake_snap()
    app.show(screens_game.GameScreen)
    app.screen.snap = fake_snap()
    app.screen._render()
    app.screen.chat.append("玩家4: ", "我昨晚查验了 6 号，是狼。", "day")
    app.screen.chat.append("玩家5: ", "别急，我先听 4 号怎么解释。", "day")
    shot(app, "13_game")

    app.results = fake_results()
    app.show(screens_game.ResultScreen)
    shot(app, "14_result")

    app.attributes("-topmost", False)
    app.destroy()


if __name__ == "__main__":
    main()
