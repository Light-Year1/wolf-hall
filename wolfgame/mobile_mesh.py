"""Mesh plans for the Android build (Chaquopy side).

Desktop spawns the EasyTier CLI; Android cannot (no exec from app storage and no
shipped binary), so the same core is linked into ``libwolfmesh.so`` and driven
through its JNI surface.  Everything that decides *what* to start — the virtual
identity, the invite code, the TOML config — stays here in Python so both
platforms share one implementation.  Java only does two things: call
``EasyTierJNI.runNetworkInstance(toml)`` and wait for the tunnel to come up.

Every function returns a JSON string so it can cross the Chaquopy boundary.
"""

from __future__ import annotations

import json

import time

from . import applog, mesh_code
from .mesh import build_toml, free_port
from .nodes import all_nodes, node_uri as _node_uri

INSTANCE_HOST = "wolfhall-host"
INSTANCE_GUEST = "wolfhall-guest"


def _fail(message: str) -> str:
    return json.dumps({"ok": False, "error": str(message)[:200]}, ensure_ascii=False)


def _peer_list(node_uri: str, limit: int = 4) -> list[str]:
    """Selected node first, then the built-in list as fallbacks.

    The guest and the host must meet on the *same* rendezvous nodes, so both
    sides are configured with the same short list instead of a single URI.
    """
    out: list[str] = []
    for part in str(node_uri or "").replace(";", ",").split(","):
        uri = part.strip()
        if uri and uri not in out:
            out.append(uri)
    for node in all_nodes():
        uri = _node_uri(node)
        if uri not in out:
            out.append(uri)
        if len(out) >= limit:
            break
    return out[:limit]


def host_plan(port, voice_port, node_uri: str = "") -> str:
    """Advertise a running room on the virtual network.

    The invite code becomes the ``U/`` mesh code the guests type; the TOML
    whitelists both the room port and the voice port, exactly like the desktop
    host does.
    """
    try:
        port = int(port)
        voice_port = int(voice_port or 0)
        info = mesh_code.from_port(port)
        peers = _peer_list(node_uri)
        toml = build_toml(
            info,
            "host",
            peers,
            ports=[port, voice_port],
            instance_name=INSTANCE_HOST,
        )
        return json.dumps(
            {
                "ok": True,
                "instance": INSTANCE_HOST,
                "code": info["code"],
                "key": info["network_secret"],
                "peers": peers,
                "network_name": info["network_name"],
                "host_ip": info["host_ip"],
                "guest_ip": info["guest_ip"],
                "port": port,
                "toml": toml,
            },
            ensure_ascii=False,
        )
    except Exception as exc:  # noqa: BLE001 - reported to the UI, never fatal
        return _fail(exc)


def join_plan(code: str, node_uri: str = "") -> str:
    """Turn a ``U/`` code into a guest config plus the local port to dial."""
    info = mesh_code.parse(code)
    if not info:
        return _fail("bad code")
    try:
        local_port = free_port()
        toml = build_toml(
            info,
            "guest",
            _peer_list(node_uri),
            local_port=local_port,
            instance_name=INSTANCE_GUEST,
        )
        return json.dumps(
            {
                "ok": True,
                "instance": INSTANCE_GUEST,
                "code": info["code"],
                "local_port": local_port,
                "key": info["network_secret"],
                "host_ip": info["host_ip"],
                "port": info["port"],
                "network_name": info["network_name"],
                "toml": toml,
            },
            ensure_ascii=False,
        )
    except Exception as exc:  # noqa: BLE001
        return _fail(exc)


def is_mesh_code(text: str) -> bool:
    return mesh_code.looks_like_mesh(text)


def decode(text: str) -> str:
    """Describe any invite code, so Java does not have to parse ``U/`` itself."""
    info = mesh_code.parse(text)
    if not info:
        return json.dumps({"ok": False, "mesh": False}, ensure_ascii=False)
    return json.dumps(
        {
            "ok": True,
            "mesh": True,
            "code": info["code"],
            "host_ip": info["host_ip"],
            "port": info["port"],
            "network_name": info["network_name"],
        },
        ensure_ascii=False,
    )


# ------------------------------------------------------------------ relay ---
# Cross-network play goes through a public MQTT broker (see wolfgame.mqtt_relay);
# EasyTier's shared nodes cannot relay a private room.
_relay = None
_relay_voice = None


def _broker(spec: str) -> tuple[str, int]:
    from .config import RELAY_BROKER_HOST, RELAY_BROKER_PORT

    host, _, port = str(spec or "").partition(":")
    try:
        number = int(port or RELAY_BROKER_PORT)
    except ValueError:
        number = RELAY_BROKER_PORT
    return (host or RELAY_BROKER_HOST, number)


def _broker_candidates(spec: str) -> list[tuple[str, int, bool]]:
    """(host, port, tls): configured broker first, then the built-in fallbacks.

    8883 is the TLS port — some mobile networks drop plain 1883 while letting
    443/8883 through, so both variants are tried and each attempt is logged with
    its duration.
    """
    from .config import RELAY_BROKERS

    raw = ([spec] if spec else []) + list(RELAY_BROKERS)
    out: list[tuple[str, int, bool]] = []
    for item in raw:
        host, port = _broker(item)
        tls = port in (8883, 443)
        triple = (host, port, tls)
        if triple not in out:
            out.append(triple)
    return out


def start_relay(port, voice_port, broker: str = "") -> str:
    """Host the room through the MQTT relay and publish the U/ code."""
    global _relay, _relay_voice
    try:
        import wolfhall_host
        from . import mqtt_relay

        info = mesh_code.from_port(int(port))
        server = getattr(wolfhall_host, "_server", None)
        if server is None:
            return _fail("server not running")
        room = mqtt_relay.room_of(info["code"])
        relay = None
        last_error = ""
        started_at = time.time()
        for host, number, tls in _broker_candidates(broker):
            applog.log(f"relay host try {host}:{number} tls={tls} room={room}", "RELAY")
            candidate = mqtt_relay.DirectHost(host, number, room, server, tls=tls)
            attempt = time.time()
            if not candidate.start():
                last_error = candidate.error or "relay failed"
                applog.log(
                    f"relay host failed {host}:{number} after {time.time()-attempt:.1f}s: {last_error}",
                    "RELAY",
                )
                continue
            applog.log(
                f"relay host up {host}:{number} in {time.time()-attempt:.1f}s "
                f"(total {time.time()-started_at:.1f}s)",
                "RELAY",
            )
            relay = candidate
            break
        if relay is None:
            return _fail(last_error or "relay failed")
        voice = None
        voice = None  # voice is LAN-only for now (needs its own MQTT channel)
        _relay, _relay_voice = relay, voice
        server.key = info["network_secret"]
        server.code = info["code"]
        try:
            server._broadcast_room()
        except Exception:  # noqa: BLE001
            pass
        return json.dumps(
            {
                "ok": True,
                "code": info["code"],
                "key": info["network_secret"],
                "broker": f"{relay.host}:{relay.port}",
                "voice": bool(voice),
            },
            ensure_ascii=False,
        )
    except Exception as exc:  # noqa: BLE001
        return _fail(exc)


def stop_relay() -> str:
    global _relay, _relay_voice
    for obj in (_relay_voice, _relay):
        if obj is not None:
            try:
                obj.stop()
            except Exception:  # noqa: BLE001
                pass
    _relay = None
    _relay_voice = None
    return json.dumps({"ok": True})


def join_relay(code: str, broker: str = "") -> str:
    """Join through the relay; returns the loopback ports the UI should dial."""
    global _relay, _relay_voice
    info = mesh_code.parse(code)
    if not info:
        return _fail("bad code")
    try:
        from . import mqtt_relay

        stop_relay()
        room = mqtt_relay.room_of(info["code"])
        relay = None
        local = 0
        last_error = ""
        started_at = time.time()
        for host, number, tls in _broker_candidates(broker):
            applog.log(f"relay guest try {host}:{number} tls={tls} room={room}", "RELAY")
            candidate = mqtt_relay.GuestRelay(host, number, room, tls=tls)
            attempt = time.time()
            local = candidate.start()
            if not local:
                last_error = candidate.error or "relay failed"
                applog.log(
                    f"relay guest failed {host}:{number} after {time.time()-attempt:.1f}s: {last_error}",
                    "RELAY",
                )
                continue
            applog.log(
                f"relay guest up {host}:{number} in {time.time()-attempt:.1f}s "
                f"(total {time.time()-started_at:.1f}s)",
                "RELAY",
            )
            relay = candidate
            break
        if relay is None:
            return _fail(last_error or "relay failed")
        voice = mqtt_relay.GuestVoiceRelay(relay.host, relay.port, room, relay.guest)
        voice_port = voice.start()
        _relay, _relay_voice = relay, (voice if voice_port else None)
        applog.log(f"relay guest ready local={local} voice={voice_port}", "RELAY")
        return json.dumps(
            {
                "ok": True,
                "local_port": local,
                "voice_port": voice_port or 0,
                "key": info["network_secret"],
                "broker": f"{host}:{number}",
                "code": info["code"],
            },
            ensure_ascii=False,
        )
    except Exception as exc:  # noqa: BLE001
        return _fail(exc)
