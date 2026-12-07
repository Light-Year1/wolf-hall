"""Socket helpers, invite-code codec and JSON line protocol."""

from __future__ import annotations

import json
import socket
import threading

# Crockford-ish alphabet: no I, O, 0, 1 to keep codes readable.
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_INDEX = {c: i for i, c in enumerate(ALPHABET)}


def _b32(data: bytes) -> str:
    bits = 0
    value = 0
    out = []
    for byte in data:
        value = (value << 8) | byte
        bits += 8
        while bits >= 5:
            bits -= 5
            out.append(ALPHABET[(value >> bits) & 31])
    if bits:
        out.append(ALPHABET[(value << (5 - bits)) & 31])
    return "".join(out)


def _unb32(text: str) -> bytes:
    value = 0
    bits = 0
    out = bytearray()
    for ch in text:
        value = (value << 5) | _INDEX[ch]
        bits += 5
        if bits >= 8:
            bits -= 8
            out.append((value >> bits) & 0xFF)
    return bytes(out)


def encode_code(ip: str, port: int) -> str:
    raw = socket.inet_aton(ip) + int(port).to_bytes(2, "big")
    check = (sum(raw) * 31 + 17) & 0xFF
    text = _b32(raw) + _b32(bytes([check]))[:2]
    return "-".join(text[i : i + 4] for i in range(0, len(text), 4))


def decode_code(code: str):
    if not code:
        return None
    compact = "".join(ch for ch in code.upper() if ch.isalnum())
    if len(compact) != 12:
        return None
    try:
        raw = _unb32(compact[:-2])
        check = _unb32(compact[-2:])[0]
    except (KeyError, IndexError):
        return None
    if len(raw) < 6:
        return None
    ip = socket.inet_ntoa(raw[:4])
    port = int.from_bytes(raw[4:6], "big")
    if (sum(raw[:6]) * 31 + 17) & 0xFF != check:
        return None
    if not (1 <= port <= 65535):
        return None
    return ip, port


def parse_address(text: str):
    """Accept an invite code or a raw ip:port address."""
    text = (text or "").strip()
    if not text:
        return None
    if ":" in text:
        host, _, port = text.rpartition(":")
        try:
            return host.strip(), int(port)
        except ValueError:
            return None
    return decode_code(text)


def local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def encode_msg(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


class Peer:
    """A JSON-line socket peer with a background reader."""

    def __init__(self, sock: socket.socket, on_message=None, on_close=None, name: str = ""):
        self.sock = sock
        self.name = name
        self.on_message = on_message
        self.on_close = on_close
        self.ctx: dict = {}
        self._send_lock = threading.Lock()
        self._buf = b""
        self.closed = False
        self.close_reason = ""
        self.reader = threading.Thread(target=self._read_loop, daemon=True)

    def start(self):
        self.reader.start()

    def send(self, obj) -> bool:
        if self.closed:
            return False
        data = encode_msg(obj)
        try:
            with self._send_lock:
                self.sock.sendall(data)
            return True
        except OSError as exc:
            self.close_reason = f"send error: {exc}"
            self.close()
            return False

    def _read_loop(self):
        try:
            while not self.closed:
                chunk = self.sock.recv(65536)
                if not chunk:
                    self.close_reason = self.close_reason or "eof from remote"
                    break
                self._buf += chunk
                while b"\n" in self._buf:
                    line, self._buf = self._buf.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line.decode("utf-8"))
                    except (ValueError, UnicodeDecodeError):
                        continue
                    if isinstance(msg, dict):
                        try:
                            if self.on_message is not None:
                                self.on_message(msg)
                        except Exception:  # noqa: BLE001 - never kill the reader
                            pass
        except OSError:
            pass
        finally:
            self.close()

    def close(self):
        if not self.close_reason:
            import traceback

            stack = traceback.format_stack(limit=4)[:-1]
            self.close_reason = 'closed by ' + ' > '.join(
                line.strip().split(', ')[-1].split('\n')[0] for line in stack if line.strip()
            )[:200]
        if self.closed:
            return
        self.closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass
        if self.on_close:
            try:
                self.on_close()
            except Exception:  # noqa: BLE001
                pass


class VirtualPeer:
    """A peer that is not a socket.

    The room protocol only needs ``send()``, an inbound callback and a close
    hook; a transport (e.g. MQTT) can provide those without a TCP connection.
    """

    def __init__(self, send_fn, name: str = ""):
        self.send_fn = send_fn
        self.name = name
        self.ctx: dict = {}
        self.on_message = None
        self.on_close = None
        self.closed = False
        self.close_reason = ""

    def start(self):
        return None

    def send(self, obj) -> bool:
        if self.closed:
            return False
        try:
            return bool(self.send_fn(obj))
        except Exception:  # noqa: BLE001
            self.close_reason = "transport error"
            self.close()
            return False

    def deliver(self, msg: dict) -> None:
        if self.closed or not isinstance(msg, dict):
            return
        if self.on_message is not None:
            self.on_message(msg)

    def close(self):
        if self.closed:
            return
        self.closed = True
        callback = self.on_close
        if callback is not None:
            try:
                callback()
            except Exception:  # noqa: BLE001
                pass
