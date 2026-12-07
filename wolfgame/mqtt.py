"""A very small MQTT 3.1.1 client (QoS 0) — just enough to relay a room.

The app ships as a single PyInstaller binary and as a Chaquopy bundle, so adding
a third-party MQTT library means packaging it twice; the subset we need
(CONNECT / SUBSCRIBE / PUBLISH / PING) is small enough to keep here.

Only plain TCP is used. Topic layout is owned by :mod:`wolfgame.mqtt_relay`.
"""

from __future__ import annotations

import random
import socket
import ssl
import threading
import time


class MqttError(RuntimeError):
    pass


def _encode_len(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value % 128
        value //= 128
        if value:
            byte |= 0x80
        out.append(byte)
        if not value:
            return bytes(out)


def _string(text: str) -> bytes:
    data = text.encode("utf-8")
    return len(data).to_bytes(2, "big") + data


class MqttClient:
    """QoS-0 MQTT client with a background reader thread."""

    def __init__(self, host: str, port: int = 1883, client_id: str = "", tls: bool = False):
        self.host = host
        self.port = int(port)
        self.tls = bool(tls)
        self.client_id = client_id or f"wh-{random.getrandbits(48):012x}"
        self.sock: socket.socket | None = None
        self.handlers: list = []          # [(topic_prefix, callback(topic, payload))]
        self.on_close = None
        self._send_lock = threading.Lock()
        self._alive = False
        self._thread: threading.Thread | None = None
        self.last_error = ""

    # ------------------------------------------------------------------ api
    def connect(self, timeout: float = 10.0) -> None:
        """Connect with a hard deadline.

        ``socket.create_connection``'s timeout does **not** cover DNS resolution,
        and a phone whose network silently drops port 1883 can sit in
        ``getaddrinfo`` forever — which is exactly what made "create room" hang
        with no error.  The whole handshake therefore runs in a worker thread and
        we give up after ``timeout`` seconds.
        """
        result: dict = {}

        def worker():
            try:
                sock = socket.create_connection((self.host, self.port), timeout=timeout)
                if self.tls:
                    context = ssl.create_default_context()
                    sock = context.wrap_socket(sock, server_hostname=self.host)
                sock.settimeout(None)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.sock = sock
                flags = 0x02  # clean session
                payload = _string(self.client_id)
                body = _string("MQTT") + bytes([4, flags]) + (60).to_bytes(2, "big") + payload
                self._send(bytes([0x10]) + _encode_len(len(body)) + body)
                self._alive = True
                self._thread = threading.Thread(target=self._read_loop, daemon=True, name="wh-mqtt")
                self._thread.start()
                deadline = time.time() + timeout
                while time.time() < deadline and not self.connected:
                    if self.last_error:
                        break
                    time.sleep(0.02)
                if not self.connected:
                    raise MqttError(self.last_error or "no CONNACK")
            except Exception as exc:  # noqa: BLE001 - reported to the caller
                result["error"] = exc
                self.close()

        thread = threading.Thread(target=worker, daemon=True, name="wh-mqtt-connect")
        thread.start()
        thread.join(timeout)
        if thread.is_alive():
            self._alive = False
            sock, self.sock = self.sock, None
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            raise MqttError("connect timed out (network cannot reach the broker)")
        if "error" in result:
            raise MqttError(str(result["error"]))
        threading.Thread(target=self._keepalive, daemon=True, name="wh-mqtt-ping").start()

    connected = False

    def subscribe(self, topic: str, callback) -> None:
        self.handlers.append((topic, callback))
        packet_id = random.getrandbits(15) | 1
        body = packet_id.to_bytes(2, "big") + _string(topic) + b"\x00"
        self._send(bytes([0x82]) + _encode_len(len(body)) + body)

    def publish(self, topic: str, payload: bytes) -> None:
        if not self._alive:
            return
        body = _string(topic) + payload
        try:
            self._send(bytes([0x30]) + _encode_len(len(body)) + body)
        except OSError:
            self.close()

    def close(self) -> None:
        self._alive = False
        self.connected = False
        sock, self.sock = self.sock, None
        if sock is not None:
            try:
                with self._send_lock:
                    sock.sendall(b"\xe0\x00")  # DISCONNECT
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        if self.on_close:
            try:
                self.on_close()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------- internals
    def _send(self, data: bytes) -> None:
        sock = self.sock
        if sock is None:
            raise OSError("not connected")
        with self._send_lock:
            sock.sendall(data)

    def _read_exact(self, n: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < n:
            chunk = self.sock.recv(n - len(chunks)) if self.sock else b""
            if not chunk:
                raise OSError("broker closed the connection")
            chunks.extend(chunk)
        return bytes(chunks)

    def _read_packet(self) -> tuple[int, bytes]:
        header = self._read_exact(1)[0]
        multiplier = 1
        length = 0
        while True:
            byte = self._read_exact(1)[0]
            length += (byte & 0x7F) * multiplier
            if not byte & 0x80:
                break
            multiplier *= 128
            if multiplier > 128 ** 3:
                raise MqttError("bad remaining length")
        return header, self._read_exact(length) if length else b""


    def _keepalive(self) -> None:
        """Ping the broker on a timer.

        The reader used to send PINGREQ only after receiving a packet, so a quiet
        room (no traffic for a while) could exceed the broker's keepalive and get
        silently disconnected — which looked like a random "peer closed".
        """
        while self._alive:
            time.sleep(20.0)
            if not self._alive:
                return
            try:
                self._send(b"\xc0\x00")
            except OSError:
                return

    def _read_loop(self) -> None:
        last_ping = time.time()
        try:
            while self._alive:
                header, body = self._read_packet()
                kind = header >> 4
                if kind == 2:  # CONNACK
                    if len(body) >= 2 and body[1] != 0:
                        self.last_error = f"connack {body[1]}"
                        raise MqttError(self.last_error)
                    self.connected = True
                elif kind == 3:  # PUBLISH (qos 0 only)
                    if len(body) < 2:
                        continue
                    name_len = int.from_bytes(body[:2], "big")
                    topic = body[2:2 + name_len].decode("utf-8", "replace")
                    payload = body[2 + name_len:]
                    self._dispatch(topic, payload)
                elif kind == 9:  # SUBACK
                    pass
                elif kind == 13:  # PINGRESP
                    pass
                _ = last_ping  # pinging is handled by _keepalive
        except (OSError, MqttError) as exc:
            self.last_error = str(exc)
        finally:
            self.connected = False
            if self._alive:
                self.close()

    def _dispatch(self, topic: str, payload: bytes) -> None:
        for prefix, callback in list(self.handlers):
            base = prefix[:-2] if prefix.endswith("/#") else prefix
            if topic == base or topic.startswith(base + "/"):
                try:
                    callback(topic, payload)
                except Exception:  # noqa: BLE001 - a handler must not kill the reader
                    pass
