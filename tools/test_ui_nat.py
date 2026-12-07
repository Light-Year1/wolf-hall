"""Desktop UI checks for the v0.0.3 port-mapping UI (settings toggle + lobby status).

No sockets are opened: the lobby is fed a hand-built room payload, so this test
never asks the router for anything.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfnat_")

from wolfgame.config import C  # noqa: E402
from wolfgame.ui import screens_home, screens_room  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


def pump(app, seconds=0.35):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def room_payload(who="host", nat_state="mapped", wan_code="K7M2-QP4X-9D", preferred=0, fallback=False):
    return {
        "op": "room",
        "code": "2CWA-LHZB-WWEA",
        "ip": "192.168.1.23",
        "port": 51234,
        "config": {"players": 4, "wolves": 1, "gods": 1, "villagers": 2},
        "phase": "lobby",
        "players": [
            {"seat": 1, "name": "房主", "connected": True, "host": True},
            {"seat": 2, "name": "路人", "connected": True, "host": False},
        ],
        "spectators": [],
        "can_start": False,
        "you_are_host": who == "host",
        "you": 1,
        "nat_state": nat_state,
        "nat_method": "upnp" if nat_state in ("mapped", "partial") else "",
        "wan_code": wan_code if nat_state == "mapped" else "",
        "wan_ip": "203.0.113.7" if nat_state == "mapped" else "",
        "wan_port": 51234,
        "preferred_port": preferred,
        "port_fallback": fallback,
    }


def main():
    app = App()
    app.store.nickname = "测试员"
    app.geometry("1120x700+20+20")
    ok = True

    # ---------------------------------------------------------- settings card
    app.show(screens_home.SettingsScreen)
    settings = app.screen
    pump(app, 0.5)
    assert app.store.port_mapping is True, "port mapping must default to on"
    ok &= settings.nat_btn._text == app.t("settings.nat_on")
    print("settings nat label:", settings.nat_btn._text)

    settings._toggle_nat()
    pump(app, 0.2)
    ok &= app.store.port_mapping is False
    ok &= settings.nat_btn._text == app.t("settings.nat_off")
    print("after toggle:", settings.nat_btn._text, "store:", app.store.port_mapping)

    settings._toggle_nat()
    pump(app, 0.2)
    ok &= app.store.port_mapping is True
    print("toggled back:", app.store.port_mapping)

    # ------------------------------------------------------- fixed port field
    assert settings.port_entry.get() == "", "port field starts empty when automatic"
    settings.port_entry.delete(0, "end")
    settings.port_entry.insert(0, "34567")
    settings._save_port()
    pump(app, 0.2)
    assert app.store.fixed_port == 34567, app.store.fixed_port
    ok &= True
    print("fixed port saved:", app.store.fixed_port)

    settings.port_entry.delete(0, "end")
    settings.port_entry.insert(0, "80")
    settings._save_port()
    pump(app, 0.2)
    assert app.store.fixed_port == 34567, "out-of-range port must be rejected"
    ok &= settings.port_saved.cget("text") == app.t("settings.port_err")
    print("invalid port rejected:", ascii(settings.port_saved.cget("text")))

    settings.port_entry.delete(0, "end")
    settings.port_entry.insert(0, "0")
    settings._save_port()
    pump(app, 0.2)
    ok &= app.store.fixed_port == 0
    print("back to automatic:", app.store.fixed_port)

    # ------------------------------------------------------------ lobby status
    app.room = room_payload()
    app.show(screens_room.LobbyScreen)
    lobby = app.screen
    pump(app, 0.6)
    ok &= lobby.nat_lbl.cget("text") == app.t("room.nat_mapped")
    ok &= lobby._wan_visible is True
    ok &= lobby.wan_chip._text == "K7M2-QP4X-9D"
    print("lobby mapped:", lobby.nat_lbl.cget("text"), "| wan:", lobby.wan_chip._text)

    for state, key in (
        ("searching", "room.nat_searching"),
        ("partial", "room.nat_partial"),
        ("failed", "room.nat_failed"),
        ("off", "room.nat_off"),
    ):
        app.room = room_payload(nat_state=state)
        lobby.room = app.room
        lobby._render_room()
        pump(app, 0.25)
        want = app.t(key)
        got = lobby.nat_lbl.cget("text")
        ok &= got == want
        ok &= lobby._wan_visible is False
        print(f"lobby {state}: {ascii(got)} want {ascii(want)}")

    # a joining player (not host) must not see the host-only status line
    app.room = room_payload(who="guest")
    lobby.room = app.room
    lobby._render_room()
    pump(app, 0.25)
    ok &= lobby.nat_lbl.cget("text") == ""
    ok &= lobby.port_lbl.cget("text") == ""
    print("guest sees status:", ascii(lobby.nat_lbl.cget("text")))

    # fixed port note in the lobby
    app.room = room_payload(preferred=34567)
    lobby.room = app.room
    lobby._render_room()
    pump(app, 0.25)
    want_fixed = app.t("room.port_fixed", port=34567)
    ok &= lobby.port_lbl.cget("text") == want_fixed
    print("lobby fixed port:", ascii(lobby.port_lbl.cget("text")))

    app.room = room_payload(preferred=34567, fallback=True)
    lobby.room = app.room
    lobby._render_room()
    pump(app, 0.25)
    want_fb = app.t("room.port_fallback", port=34567, used=51234)
    ok &= lobby.port_lbl.cget("text") == want_fb
    print("lobby port fallback:", ascii(lobby.port_lbl.cget("text")))

    print("RESULT:", "PASS" if ok else "FAIL")
    pump(app, 0.2)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
