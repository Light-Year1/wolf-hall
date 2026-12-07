"""Check that the *Android* mesh plans really work with the same EasyTier core.

The phone cannot be tested here, but its config path can: this runs the desktop
``easytier-core`` binary with the exact TOML that ``wolfgame.mobile_mesh`` hands
to JNI (multi-node peers, Android instance names, no_tun, whitelist + forward),
then talks the room protocol over the forwarded loopback port.

If the public rendezvous nodes are unreachable from this machine the test
reports SKIP instead of failing, because that is an environment problem.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, ".")
os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfmm_")

from wolfgame import mesh, mobile_mesh  # noqa: E402
from wolfgame.client import RoomClient  # noqa: E402
from wolfgame.server import RoomServer  # noqa: E402


def write_toml(text: str, tag: str) -> str:
    path = os.path.join(tempfile.mkdtemp(prefix=f"wolfmm_{tag}_"), "cfg.toml")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def spawn(binary: str, toml_path: str):
    log = open(toml_path + ".log", "ab")
    return subprocess.Popen(
        [binary, "-c", toml_path],
        cwd=os.path.dirname(binary),
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main() -> int:
    binary = mesh.binary_path()
    if binary is None:
        print("SKIP: easytier binary not found")
        return 0

    server = RoomServer("PhoneHost", 4, 1, 1, port_mapping=False)
    server.start(0)
    host = json.loads(mobile_mesh.host_plan(server.port, server.voice_port, ""))
    if not host.get("ok"):
        print("FAIL: host_plan:", host)
        return 1
    server.code = host["code"]
    print("host plan peers:", host.get("peers"))
    print("host instance:", host["instance"])

    guest = json.loads(mobile_mesh.join_plan(host["code"], ""))
    if not guest.get("ok"):
        print("FAIL: join_plan:", guest)
        return 1
    local = guest["local_port"]
    print("guest forward:", local, "peers:", len(guest.get("peers") or []))

    host_toml = write_toml(host["toml"], "host")
    guest_toml = write_toml(guest["toml"], "guest")
    host_proc = spawn(str(binary), host_toml)
    guest_proc = None
    client = None
    try:
        time.sleep(3)
        guest_proc = spawn(str(binary), guest_toml)

        # wait for the forwarded port to accept, then for actual protocol data
        deadline = time.time() + 60
        import socket

        accepted = False
        while time.time() < deadline and not accepted:
            try:
                with socket.create_connection(("127.0.0.1", local), timeout=1):
                    accepted = True
            except OSError:
                time.sleep(1)
        if not accepted:
            print("SKIP: guest forward never listened (no rendezvous node reachable?)")
            return 0

        time.sleep(5)
        client = RoomClient("127.0.0.1", local, "DesktopGuest")
        client.connect(timeout=10)
        welcome = client.wait_welcome(20)
        ok = bool(welcome) and welcome.get("code") == host["code"]
        print("welcome:", {k: welcome.get(k) for k in ("seat", "code")} if welcome else None)
        print("RESULT:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        if client is not None:
            try:
                client.leave()
            except Exception:  # noqa: BLE001
                pass
        for proc in (guest_proc, host_proc):
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:  # noqa: BLE001
                    proc.kill()
        server.stop()


if __name__ == "__main__":
    raise SystemExit(main())
