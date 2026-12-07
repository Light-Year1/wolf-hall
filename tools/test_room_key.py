"""The room key protects a room that lives on the shared public network.

Tunneled guests arrive from loopback (EasyTier forwards to 127.0.0.1), so the
server demands the key there; a friend on the same Wi-Fi connects from the LAN
address and must keep working without one.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfkey_")

from wolfgame.client import RoomClient  # noqa: E402
from wolfgame.server import RoomServer  # noqa: E402

failures = 0


def check(cond, msg):
    global failures
    if cond:
        print(f"  ok  {msg}")
    else:
        failures += 1
        print(f"  FAIL {msg}")


def wait_events(client, seconds=4.0):
    out = []
    end = time.time() + seconds
    while time.time() < end and not out:
        try:
            out.append(client.events.get(timeout=0.2))
        except Exception:  # noqa: BLE001 - queue.Empty
            continue
    return out


def main() -> int:
    server = RoomServer("Host", 4, 1, 1, port_mapping=False, key="ABCD2345")
    server.start(0)
    try:
        wrong = RoomClient("127.0.0.1", server.port, "Stranger")
        wrong.connect(timeout=4)
        evs = wait_events(wrong, 4)
        check(bool(evs) and evs[0].get("key") == "err.key",
              f"tunneled guest without the key is rejected ({evs[:1]})")
        wrong.leave()

        right = RoomClient("127.0.0.1", server.port, "Friend", key="ABCD2345")
        right.connect(timeout=4)
        welcome = right.wait_welcome(5.0)
        check(welcome is not None, "guest with the right key gets in")
        check(welcome and welcome.get("code") == server.code, "welcome carries the room code")
        right.leave()
    finally:
        server.stop()

    # a server without a key keeps accepting anyone (LAN rooms, old behaviour)
    plain = RoomServer("Host2", 4, 1, 1, port_mapping=False)
    plain.start(0)
    try:
        guest = RoomClient("127.0.0.1", plain.port, "Guest")
        guest.connect(timeout=4)
        check(guest.wait_welcome(5.0) is not None, "no key configured -> no check")
        guest.leave()
    finally:
        plain.stop()

    print()
    if failures:
        print(f"{failures} check(s) failed")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
