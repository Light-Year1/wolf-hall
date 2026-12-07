"""Mesh invite codes: everything a guest needs, and nothing it does not.

A LAN room still uses the old 12-character ``ip:port`` code.  A mesh room uses a
``U/`` code that carries a network name, a network secret and the port.  The
virtual addresses are derived from the code, so they never have to be sent.

Layout::

    U/XXXX-XXXX-XXXX-XXXX-XXXX
      \\_____ 16 chars ______/ \\_ 4 chars _/
        network name + secret       port

The 16 leading characters are random: the first 8 name the network, the last 8
are its secret.  Anyone with the code joins the same virtual network, which is
exactly the trust model the invite code already had.
"""

from __future__ import annotations

import hashlib
import os

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_INDEX = {c: i for i, c in enumerate(ALPHABET)}
PREFIX = "U/"
NET_PREFIX = "WolfHall-"
DIGITS = 16
PORT_DIGITS = 4
# Deliberately *not* 10.144.x: that is the range EasyTier's public shared
# network hands out, and a shared node can drop routes that collide with it.
VIRTUAL_PREFIX = "10.207"  # private range, far from the public servers

# EasyTier public shared nodes only introduce peers that belong to the node's
# own network, so the P2P path joins that shared network and uses the invite
# code's secret as a *room key* instead of as the network secret.
PUBLIC_NET_NAME = "easytier"
PUBLIC_NET_SECRET = "easytier"


def _encode(data: bytes, digits: int) -> str:
    value = int.from_bytes(data, "big")
    out = []
    for _ in range(digits):
        out.append(ALPHABET[value & 31])
        value >>= 5
    return "".join(reversed(out))


def _decode(text: str) -> int:
    value = 0
    for ch in text:
        value = (value << 5) | _INDEX[ch]
    return value


def _group(digits: str) -> str:
    return "-".join(digits[i : i + 4] for i in range(0, len(digits), 4))


def _octets(digest: bytes) -> tuple[int, int, int, int]:
    def octet(raw: int) -> int:
        return raw % 250 + 2  # 2..251, never 0/1/255

    return octet(digest[0]), octet(digest[1]), octet(digest[2]), octet(digest[3])


def from_port(port: int) -> dict:
    """Create a fresh mesh identity for a room on ``port``."""
    port = int(port)
    if not (1 <= port <= 65535):
        raise ValueError("port out of range")
    digits = _encode(os.urandom(DIGITS), DIGITS)
    port_part = _encode(port.to_bytes(2, "big"), PORT_DIGITS)
    code = PREFIX + _group(digits + port_part)
    return _build(code, digits, port)


def _build(code: str, digits: str, port: int) -> dict:
    digest = hashlib.sha256(digits.encode("ascii")).digest()
    h0, h1, g0, g1 = _octets(digest)
    return {
        "code": code,
        "network_name": NET_PREFIX + digits[:8],
        "network_secret": digits[8:16],
        "host_ip": f"{VIRTUAL_PREFIX}.{h0}.{h1}",
        "guest_ip": f"{VIRTUAL_PREFIX}.{g0}.{g1}",
        "port": port,
        "is_mesh": True,
    }


def parse(code: str) -> dict | None:
    """Decode a ``U/`` code; return None when it is not one."""
    text = (code or "").strip()
    if not text.upper().startswith(PREFIX):
        return None
    body = "".join(ch for ch in text[2:].upper() if ch.isalnum())
    if len(body) != DIGITS + PORT_DIGITS:
        return None
    digits, port_part = body[:DIGITS], body[DIGITS:]
    try:
        port = _decode(port_part)
    except KeyError:
        return None
    if not (1 <= port <= 65535):
        return None
    return _build(PREFIX + _group(body), digits, port)


def looks_like_mesh(code: str) -> bool:
    return (code or "").strip().upper().startswith(PREFIX)
