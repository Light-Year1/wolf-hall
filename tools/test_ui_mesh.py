"""Desktop mesh UI: the lobby must repaint status changes without network events.

The second part (real mesh) needs the bundled easytier binary and is skipped
when it is missing, so this test stays useful on a bare checkout.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfmeshui_")

from wolfgame import mesh  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


def pump(app, seconds=0.3):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def room_payload(code="U/AAAA-BBBB-CCCC-DDDD-EEEE"):
    return {
        "op": "room",
        "code": code,
        "ip": "10.0.0.1",
        "port": 34567,
        "config": {"players": 4, "wolves": 1, "gods": 1, "villagers": 2},
        "phase": "lobby",
        "players": [{"seat": 1, "name": "h", "connected": True, "host": True}],
        "spectators": [],
        "you_are_host": True,
        "you": 1,
        "nat_state": "off",
    }


class StubMesh:
    def __init__(self, state="starting"):
        self.state = state
        self.error = ""


def test_lobby_repaints_without_events() -> bool:
    """Regression: the lobby used to show 'starting' forever (no timer)."""
    from wolfgame.ui.screens_room import LobbyScreen

    app = App()
    app.store.nickname = "t"
    app.room = room_payload()
    stub = StubMesh()
    app.mesh = stub
    ok = True
    try:
        app.show(LobbyScreen)
        pump(app, 0.8)
        first = app.screen.nat_lbl.cget("text")
        ok &= first == app.t("room.mesh_starting")
        print("lobby initial:", ascii(first))

        stub.state = "up"  # no network event at all
        pump(app, 1.2)
        after = app.screen.nat_lbl.cget("text")
        ok &= after == app.t("room.mesh_up")
        print("lobby after state change:", ascii(after), "| repainted:", after != first)

        stub.state = "failed"
        stub.error = "easytier exited (1)"
        pump(app, 1.2)
        failed = app.screen.nat_lbl.cget("text")
        ok &= failed.startswith(app.t("room.mesh_failed"))
        ok &= "easytier exited (1)" in failed
        print("lobby failed text:", ascii(failed))
    finally:
        app.mesh = None
        app.destroy()
    return ok


def test_real_mesh_flow() -> bool:
    app = App()
    app.store.nickname = "测试员"
    app.store.relay_enabled = False  # this test covers the EasyTier path
    app.geometry("1120x760+20+20")
    ok = True
    try:
        started = app.create_room(4, 1, 1)
        print("create_room:", started)
        ok &= bool(started)
        print("code before mesh is up:", app.server.code if app.server else None)
        # the LAN code must survive until the tunnel actually carries traffic
        ok &= bool(app.server and not app.server.code.startswith("U/"))

        from wolfgame.ui.screens_room import LobbyScreen

        app.show(LobbyScreen)
        deadline = time.time() + 40
        while time.time() < deadline and app.mesh and app.mesh.state == "starting":
            pump(app, 0.5)
        state = app.mesh.state if app.mesh else "none"
        print("mesh state:", state)
        ok &= state == "up"

        # ... and then the lobby must switch to the U/ code
        deadline = time.time() + 10
        while time.time() < deadline and not app.server.code.startswith("U/"):
            pump(app, 0.2)
        print("code after mesh is up:", app.server.code)
        ok &= app.server.code.startswith("U/")

        pump(app, 1.0)
        label = app.screen.nat_lbl.cget("text")
        print("lobby status:", ascii(label))
        ok &= label == app.t("room.mesh_up")
    finally:
        app.close_room()
        pump(app, 0.3)
        app.destroy()
    return ok


def main() -> int:
    ok = test_lobby_repaints_without_events()
    if mesh.mesh_available():
        ok = test_real_mesh_flow() and ok
    else:
        print("SKIP real mesh: easytier binary missing")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
