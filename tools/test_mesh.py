"""End-to-end mesh test: host + guest through a real EasyTier node.

Both sides run on this machine, but they only talk through the EasyTier virtual
network — the guest client connects to 127.0.0.1:<local forward>, never to the
host's real address.  This is the same path two players take.

The test needs the bundled easytier-core binary; when it is missing the test
reports SKIP instead of failing, so the rest of the suite still runs.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfmesh_")

from wolfgame import mesh, mesh_code  # noqa: E402
from wolfgame.client import RoomClient  # noqa: E402
from wolfgame.nodes import BUILTIN_NODES, node_uri  # noqa: E402
from wolfgame.server import RoomServer  # noqa: E402

NODE = node_uri(BUILTIN_NODES[0])


def wait_welcome(client, timeout=25):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            ev = client.events.get(timeout=0.4)
        except Exception:  # noqa: BLE001 - queue.Empty
            continue
        if ev.get("op") == "welcome":
            return ev
    return None


def main() -> int:
    if not mesh.mesh_available():
        print("SKIP: easytier binary not found at", mesh.binary_path())
        return 0
    print("binary:", mesh.binary_path())
    print("node:", NODE)

    server = RoomServer("Host", 4, 1, 1, port_mapping=False)
    server.start(0)
    info = mesh_code.from_port(server.port)
    server.code = info["code"]
    host = mesh.MeshRunner(info, "host", NODE, ports=[server.port, server.voice_port])
    host.start()
    guest = None
    client = None
    ok = False
    try:
        if not host.wait_ready(30):
            print("FAIL: host mesh not ready:", host.snapshot())
            return 1
        print("host mesh:", host.snapshot(), "port", server.port, "code", server.code)

        local = mesh.free_port()
        guest = mesh.MeshRunner(info, "guest", NODE, local_port=local)
        guest.start()
        if not guest.wait_ready(40):
            print("FAIL: guest mesh not ready:", guest.snapshot())
            return 1
        print("guest mesh:", guest.snapshot(), "local forward", local)
        # Let the two instances finish exchanging their virtual addresses.
        time.sleep(6)

        client = RoomClient("127.0.0.1", local, "Guest")
        client.connect(timeout=10)
        welcome = wait_welcome(client)
        print("welcome:", {k: welcome.get(k) for k in ("seat", "code", "port")} if welcome else None)
        ok = bool(welcome) and welcome.get("code") == info["code"]
        print("seat/code ok:", ok)
    finally:
        if client is not None:
            try:
                client.leave()
            except Exception:  # noqa: BLE001
                pass
        if guest is not None:
            guest.stop()
        host.stop()
        server.stop()

    print("MESH:", "PASS" if ok else "FAIL")
    if not ok:
        from wolfgame.config import app_dir

        log = os.path.join(app_dir(), "mesh.log")
        if os.path.exists(log):
            with open(log, "rb") as fh:
                tail = fh.read()[-2500:].decode("utf-8", "replace")
            print("--- mesh.log tail ---\n", tail)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
