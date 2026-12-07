"""Fixed-port hosting: the room should honour a pinned port and degrade cleanly."""

from __future__ import annotations

import os
import socket
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfport_")

from wolfgame.server import RoomServer  # noqa: E402
from wolfgame.storage import Store  # noqa: E402


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("0.0.0.0", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_store_validation():
    store = Store(os.path.join(tempfile.mkdtemp(prefix="wolfstore_"), "profile.json"))
    assert store.fixed_port == 0, "default must be automatic"
    for good in (0, 1024, 20000, 65535):
        store.fixed_port = good
        assert store.fixed_port == good, good
    for bad in (80, 70000, -1, "abc", None):
        store.fixed_port = bad
        assert store.fixed_port == 0, bad
    # and it must survive a reload
    store.fixed_port = 34567
    again = Store(store.path)
    assert again.fixed_port == 34567


def test_preferred_port_used():
    port = free_port()
    server = RoomServer("tester", 4, 1, 1, port_mapping=False)
    code = server.start(port)
    try:
        assert server.port == port, (server.port, port)
        assert server.preferred_port == port
        assert server.port_fallback is False
        assert code
        payload = server._room_payload()
        assert payload["preferred_port"] == port
        assert payload["port_fallback"] is False
    finally:
        server.stop()


def test_busy_port_falls_back():
    port = free_port()
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    blocker.bind(("0.0.0.0", port))
    blocker.listen(4)
    server = RoomServer("tester", 4, 1, 1, port_mapping=False)
    try:
        server.start(port)
        assert server.port != port, server.port
        assert server.port_fallback is True
        payload = server._room_payload()
        assert payload["port_fallback"] is True
        assert payload["preferred_port"] == port
        assert payload["port"] != port
    finally:
        server.stop()
        blocker.close()


def test_auto_port_has_no_fallback_flag():
    server = RoomServer("tester", 4, 1, 1, port_mapping=False)
    try:
        server.start(0)
        assert server.preferred_port == 0
        assert server.port_fallback is False
        assert server.port > 0
    finally:
        server.stop()


def test_voice_port_follows_room():
    port = free_port()
    server = RoomServer("tester", 4, 1, 1, port_mapping=False)
    try:
        server.start(port)
        assert server.voice_port == server.port + 1, (server.port, server.voice_port)
    finally:
        server.stop()
        time.sleep(0.1)


def test_client_can_join_fixed_port():
    """The pinned port must be a real, connectable room, not just a bound socket."""
    from wolfgame.client import RoomClient

    port = free_port()
    server = RoomServer("Host", 4, 1, 1, port_mapping=False)
    client = RoomClient("127.0.0.1", port, "guest")
    try:
        server.start(port)
        client.connect(timeout=5)
        deadline = time.time() + 5
        welcome = None
        while time.time() < deadline and welcome is None:
            try:
                ev = client.events.get(timeout=0.2)
            except Exception:
                continue
            if ev.get("op") == "welcome":
                welcome = ev
        assert welcome, "no welcome event on the fixed port"
        assert welcome["port"] == port
        assert welcome["seat"] == 1
        assert client.token
    finally:
        try:
            client.leave()
        except Exception:
            pass
        server.stop()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
        print("ok", test.__name__)
    print("all fixed-port tests passed")
