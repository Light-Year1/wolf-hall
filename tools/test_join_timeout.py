"""A listener that accepts but never answers must not hang the room screen.

This is the phone-host / P2P case: EasyTier's ``port_forward`` accepts the TCP
connection locally before its tunnel carries any traffic, so a plain
``connect()`` succeeds while the host is still unreachable.  Without the
welcome watchdog the lobby sat on "connecting to host" forever.
"""

from __future__ import annotations

import os
import socket
import sys
import tempfile
import threading
import time

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfjoin_")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from wolfgame.net import encode_code  # noqa: E402
from wolfgame.ui import app as app_mod  # noqa: E402
from wolfgame.ui import screens_room  # noqa: E402

failures = 0


def check(cond, msg):
    global failures
    if cond:
        print(f"  ok  {msg}")
    else:
        failures += 1
        print(f"  FAIL {msg}")


class SilentListener:
    """Accepts connections and never writes a byte."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.port = self.sock.getsockname()[1]
        self.held = []
        self.stop = False
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while not self.stop:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            self.held.append(conn)

    def close(self):
        self.stop = True
        for conn in self.held:
            try:
                conn.close()
            except OSError:
                pass
        try:
            self.sock.close()
        except OSError:
            pass


def pump(app, seconds: float):
    end = time.time() + seconds
    while time.time() < end:
        try:
            app.update()
        except Exception:  # noqa: BLE001 - window torn down
            return
        time.sleep(0.02)


def main() -> int:
    listener = SilentListener()
    errors = []
    shown_screens = []

    original = app_mod.messagebox.showerror

    def fake_showerror(title, message):
        errors.append((title, message))

    app_mod.messagebox.showerror = fake_showerror
    try:
        app = app_mod.App()
        app.withdraw()
        app.store.nickname = "测试员"
        app.store.mesh_enabled = False
        original_show = app.show

        def tracking_show(screen, **kwargs):
            shown_screens.append(screen.__name__)
            return original_show(screen, **kwargs)

        app.show = tracking_show

        ok = app.join_room(encode_code("127.0.0.1", listener.port))
        check(ok, "join_room accepts a reachable port")
        check(app.client is not None, "client object created")
        check(app.client.welcome is None, "no welcome from a silent listener")

        pump(app, 1.0)
        check(not errors, "error is not shown before the timeout")

        pump(app, 10.0)
        check(bool(errors), "welcome timeout reports an error")
        if errors:
            title, message = errors[-1]
            check("没有回应" in message or "never answered" in message,
                  f"message explains the silence: {message[:40]!r}")
        check(app.client is None, "room is closed after the timeout")
        check("JoinRoomScreen" in shown_screens, f"back to the join screen ({shown_screens[-2:]})")

        app.destroy()
    finally:
        app_mod.messagebox.showerror = original
        listener.close()

    print()
    if failures:
        print(f"{failures} check(s) failed")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
