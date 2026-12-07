"""Android mesh plans must match what the desktop CLI would have been given.

The phone cannot spawn ``easytier-core``; the same core is linked into
``libwolfmesh.so`` and started through JNI.  These tests pin the two things that
could silently drift apart: the TOML config and the invite-code maths.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from wolfgame import mesh, mesh_code, mobile_mesh  # noqa: E402

failures = 0


def check(cond, msg):
    global failures
    if cond:
        print(f"  ok  {msg}")
    else:
        failures += 1
        print(f"  FAIL {msg}")


def main() -> int:
    info = mesh_code.from_port(34567)

    # --- the shared config builder -------------------------------------
    print("build_toml")
    host = mesh.build_toml(info, "host", "wss://et.chinokou.cn", ports=[34567, 34568])
    check('instance_name = "wolfhall-host"' in host, "host instance name")
    check('ipv4 = "' + info["host_ip"] + '"' in host, "host virtual ip")
    check('tcp_whitelist = ["34567", "34568"]' in host, "both ports whitelisted")
    check('uri = "wss://et.chinokou.cn"' in host, "peer uri kept verbatim")
    check("no_tun = true" in host, "no tun, so no root/VpnService needed")
    check("[[port_forward]]" not in host, "host does not forward")

    guest = mesh.build_toml(info, "guest", "tcp://225284.xyz:11010", local_port=40111)
    check('ipv4 = "' + info["guest_ip"] + '"' in guest, "guest virtual ip")
    check('bind_addr = "127.0.0.1:40111"' in guest, "guest binds loopback")
    check('dst_addr = "' + info["host_ip"] + ':34567"' in guest, "guest forwards to host port")
    check("listeners = []" in guest, "guest does not listen")

    runner = mesh.MeshRunner(info, "guest", "tcp://225284.xyz:11010", local_port=40111)
    check(runner.toml() == guest, "MeshRunner.toml delegates to build_toml")
    check("tcp://225284.xyz:11010" in runner.toml(), "runner keeps the node uri")

    # --- JNI-side plans -------------------------------------------------
    print("host_plan")
    plan = json.loads(mobile_mesh.host_plan(34567, 34568, "wss://et.chinokou.cn"))
    check(plan["ok"] is True, "host plan ok")
    check(plan["code"].startswith("U/"), "host plan publishes a mesh code")
    check(plan["instance"] == mobile_mesh.INSTANCE_HOST, "host instance name")
    check(plan["code"] == mesh_code.parse(plan["code"])["code"], "host code round-trips")
    check(plan.get("key") == mesh_code.parse(plan["code"])["network_secret"],
          "host plan carries the room key")
    check(json.loads(mobile_mesh.host_plan(0, 0, ""))["ok"] is False, "port 0 is rejected")

    print("join_plan")
    code = plan["code"]
    join = json.loads(mobile_mesh.join_plan(code, "tcp://225284.xyz:11010"))
    check(join["ok"] is True, "join plan ok")
    check(join["instance"] == mobile_mesh.INSTANCE_GUEST, "guest instance name")
    check(1 <= join["local_port"] <= 65535, "local port allocated")
    check(join["port"] == 34567, "room port recovered from the code")
    check(join.get("key") == plan.get("key"), "guest plan carries the same room key")
    check(str(join["local_port"]) in join["toml"], "toml binds the allocated port")
    check(json.loads(mobile_mesh.join_plan("2CWA-XXXX", ""))["ok"] is False, "LAN code is not a mesh code")
    check(json.loads(mobile_mesh.join_plan("U/BAD", ""))["ok"] is False, "truncated mesh code rejected")

    print("decode")
    dec = json.loads(mobile_mesh.decode(code))
    check(dec["mesh"] is True and dec["port"] == 34567, "decode returns mesh info")
    check(json.loads(mobile_mesh.decode("2CWA-XXXX"))["mesh"] is False, "decode rejects LAN code")
    check(mobile_mesh.is_mesh_code(" u/abcd-efgh ") is True, "is_mesh_code is lenient")

    print("parity")
    check(join["host_ip"] == mesh_code.parse(code)["host_ip"], "guest targets the code's host ip")

    # --- Android host glue (wolfhall_host.set_code / fallback_lan) -------
    print("android host glue")
    android_py = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "android", "gradle", "app", "src", "main", "python",
    )
    sys.path.insert(0, android_py)
    try:
        import wolfhall_host  # noqa: E402

        started = json.loads(wolfhall_host.start(6, 2, 2, "127.0.0.1", False, 0))
        check(started.get("ok") is True, "host server starts through the Android module")
        room_code = started.get("code", "")
        check(bool(room_code), "LAN code published first")

        mesh_code_value = mesh_code.from_port(started["port"])["code"]
        res = json.loads(wolfhall_host.set_code(mesh_code_value))
        check(res.get("ok") is True and res.get("code") == mesh_code_value, "set_code publishes the U/ code")

        back = json.loads(wolfhall_host.fallback_lan())
        check(back.get("ok") is True, "fallback_lan succeeds")
        check(back.get("code") != mesh_code_value, "fallback replaces the mesh code")
        check(back.get("code", "").startswith(("2CWA", "4", "5", "6", "7")) or len(back.get("code", "")) == 14,
              "fallback code looks like a LAN code")
    finally:
        try:
            wolfhall_host.stop()
        except Exception:  # noqa: BLE001
            pass
        sys.path.remove(android_py)

    print()
    if failures:
        print(f"{failures} check(s) failed")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
