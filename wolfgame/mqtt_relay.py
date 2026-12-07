"""Relay a room through a public MQTT broker (no server of our own, no NAT).

Two devices that cannot reach each other directly can still play if both can
reach an MQTT broker: the host publishes the room's output and subscribes to its
input, and each guest does the mirror image.  Messages are exactly the JSON
lines of the room protocol, one per MQTT publish.

Topics::

    wolfhall/v1/<room>/up/<guest>      guest -> host
    wolfhall/v1/<room>/down/<guest>    host  -> guest

``<room>`` is derived from the invite code (same 16 characters), so knowing the
code is enough to find the room; the code's secret is still required by the room
server itself (``RoomServer.key``), so a stranger who guesses the room id cannot
join.

The host side keeps one TCP connection per guest to the real room server; the
guest side exposes a loopback port that the normal :class:`RoomClient` dials, so
neither the server nor the client knows a relay is in play.
"""

from __future__ import annotations

import socket
import threading
import time

from .mqtt import MqttClient, MqttError
from .net import VirtualPeer

TOPIC_ROOT = "wolfhall/v1"
MAX_MESSAGE = 64 * 1024


def room_of(code: str) -> str:
    """Topic-safe room id from an invite code (keeps the 16 random characters)."""
    body = "".join(ch for ch in str(code or "").upper() if ch.isalnum())
    if body.startswith("U"):
        body = body[1:]
    return (body or "ROOM")[:16]


def _line_splitter(handle_line):
    buf = bytearray()

    def feed(chunk: bytes):
        buf.extend(chunk)
        while b"\n" in buf:
            idx = buf.index(b"\n")
            line = bytes(buf[:idx]).strip()
            del buf[: idx + 1]
            if line:
                handle_line(line)

    return feed



class _BrokerSession:
    """Reconnects the broker session instead of silently going dead."""

    _reconnecting = False

    def _schedule_reconnect(self):
        if self.state == "off" or self._reconnecting:
            return
        self._reconnecting = True
        threading.Thread(target=self._reconnect, daemon=True, name="wh-relay-reconnect").start()

    def _reconnect(self):
        try:
            for _ in range(6):
                if self.state == "off":
                    return
                time.sleep(2.0)
                try:
                    self.client = MqttClient(self.broker, self.port, tls=self.tls)
                    self.client.connect(timeout=6.0)
                    self.client.on_close = self._schedule_reconnect
                    self._resubscribe()
                    self.error = ""
                    return
                except (OSError, MqttError) as exc:
                    self.error = str(exc)[:120]
        finally:
            self._reconnecting = False


class HostRelay(_BrokerSession):
    """Publishes the room server's output and feeds guests' input back in."""

    def __init__(self, broker: str, port: int, room: str, local_port: int, local_host: str = "127.0.0.1",
                 tls: bool = False):
        self.host = broker
        self.broker = broker
        self.tls = bool(tls)
        self.port = int(port)
        self.room = room
        self.local_port = int(local_port)
        self.local_host = local_host
        self.client: MqttClient | None = None
        self.state = "off"
        self.error = ""
        self._guests: dict[str, socket.socket] = {}
        self._lock = threading.RLock()

    def start(self) -> bool:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/up/#", self._on_up)
            self.client.on_close = self._schedule_reconnect
            self.state = "up"
            threading.Thread(target=self._heartbeat, daemon=True, name="wh-relay-hb").start()
            return True
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return False

    def _resubscribe(self) -> None:
        self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/up/#", self._on_up)

    def stop(self) -> None:
        self.state = "off"
        try:
            from . import applog

            applog.log("host relay stop() called", "RELAY")
        except Exception:  # noqa: BLE001
            pass
        if self.client is not None:
            self.client.close()
        with self._lock:
            for sock in self._guests.values():
                try:
                    sock.close()
                except OSError:
                    pass
            self._guests.clear()

    def publish(self, guest: str, data: bytes) -> None:
        if self.client is not None:
            self.client.publish(f"{TOPIC_ROOT}/{self.room}/down/{guest}", data)

    def _heartbeat(self) -> None:
        """Tell every guest the bridge is alive.

        The guest side closes its local socket when these stop arriving, which
        makes the (unchanged) desktop/mobile client auto-reconnect and send its
        ``hello`` again — that is the whole "reconnect after a drop" story.
        """
        while self.state == "up":
            time.sleep(PING_EVERY)
            if self.state != "up":
                return
            with self._lock:
                guests = list(self._guests.keys())
            for guest in guests:
                try:
                    self.client.publish(f"{TOPIC_ROOT}/{self.room}/down/{guest}", PING_PAYLOAD)
                except Exception:  # noqa: BLE001
                    pass

    # ------------------------------------------------------------------
    def _on_up(self, topic: str, payload: bytes) -> None:
        guest = topic.rsplit("/", 1)[-1]
        sock = self._guest_socket(guest)
        if sock is None:
            return
        try:
            sock.sendall(payload + b"\n")
        except OSError as exc:
            try:
                from . import applog

                applog.log(f"host bridge send failed guest={guest}: {exc}", "RELAY")
            except Exception:  # noqa: BLE001
                pass
            self._drop(guest)

    def _guest_socket(self, guest: str) -> socket.socket | None:
        with self._lock:
            sock = self._guests.get(guest)
            if sock is not None:
                return sock
            try:
                sock = socket.create_connection((self.local_host, self.local_port), timeout=5)
            except OSError as exc:
                self.error = f"room server unreachable: {exc}"
                return None
            self._guests[guest] = sock
        threading.Thread(target=self._pump, args=(guest, sock), daemon=True, name="wh-relay-out").start()
        return sock

    def _pump(self, guest: str, sock: socket.socket) -> None:
        feed = _line_splitter(lambda line: self.publish(guest, line))
        try:
            while True:
                chunk = sock.recv(MAX_MESSAGE)
                if not chunk:
                    break
                feed(chunk)
        except OSError:
            pass
        finally:
            self._drop(guest)

    def _drop(self, guest: str) -> None:
        with self._lock:
            sock = self._guests.pop(guest, None)
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
            # The room server has dropped this member; its client still thinks it
            # is connected and would keep writing into a socket nobody reads.
            # Tell the guest side to hang up so its client reconnects and sends
            # hello again.
            if self.client is not None:
                try:
                    self.client.publish(
                        f"{TOPIC_ROOT}/{self.room}/down/{guest}", DROP_PAYLOAD
                    )
                except Exception:  # noqa: BLE001
                    pass


class GuestRelay(_BrokerSession):
    """Exposes a loopback port that tunnels to the host through MQTT."""

    def __init__(self, broker: str, port: int, room: str, tls: bool = False):
        self.host = broker
        self.broker = broker
        self.tls = bool(tls)
        self.port = int(port)
        self.room = room
        self.guest = "g" + f"{int(time.time() * 1000) % 10_000_000:07d}"
        self.client: MqttClient | None = None
        self.local_port = 0
        self.state = "off"
        self.error = ""
        self._sock: socket.socket | None = None
        self._conn: socket.socket | None = None
        self._lock = threading.RLock()

    def start(self) -> int:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/down/{self.guest}", self._on_down)
            self.client.on_close = self._schedule_reconnect
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return 0
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(4)
        self._sock = listener
        self.local_port = listener.getsockname()[1]
        self.state = "up"
        threading.Thread(target=self._accept, daemon=True, name="wh-relay-in").start()
        threading.Thread(target=self._watchdog, daemon=True, name="wh-relay-watch").start()
        return self.local_port

    def _resubscribe(self) -> None:
        self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/down/{self.guest}", self._on_down)

    def stop(self) -> None:
        self.state = "off"
        if self.client is not None:
            self.client.close()
        for sock in (self._sock, self._conn):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._sock = None
        self._conn = None

    # ------------------------------------------------------------------
    def _accept(self) -> None:
        assert self._sock is not None
        while self.state == "up":
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            with self._lock:
                if self._conn is not None:
                    try:
                        self._conn.close()
                    except OSError:
                        pass
                self._conn = conn
            threading.Thread(target=self._pump, args=(conn,), daemon=True, name="wh-relay-guest").start()

    def _pump(self, conn: socket.socket) -> None:
        def send(line: bytes):
            if self.client is not None:
                self.client.publish(f"{TOPIC_ROOT}/{self.room}/up/{self.guest}", line)

        feed = _line_splitter(send)
        try:
            while True:
                chunk = conn.recv(MAX_MESSAGE)
                if not chunk:
                    break
                feed(chunk)
        except OSError:
            pass
        finally:
            if self._conn is conn:
                self._conn = None

    def _watchdog(self) -> None:
        """Hang up when the host stops talking, so the client reconnects."""
        while self.state == "up":
            time.sleep(5.0)
            if self._conn is None:
                self._last_down = time.time()
                continue
            if time.time() - self._last_down > GUEST_SILENCE:
                conn, self._conn = self._conn, None
                self._last_down = time.time()
                try:
                    from . import applog

                    applog.log("guest bridge silent for %.0fs, reconnecting" % GUEST_SILENCE, "RELAY")
                except Exception:  # noqa: BLE001
                    pass
                if conn is not None:
                    try:
                        conn.close()
                    except OSError:
                        pass

    def _on_down(self, topic: str, payload: bytes) -> None:
        self._last_down = time.time()
        if payload.strip() == PING_PAYLOAD:
            return
        if payload.strip() == DROP_PAYLOAD:
            conn = self._conn
            self._conn = None
            if conn is not None:
                try:
                    conn.close()
                except OSError:
                    pass
            return
        conn = self._conn
        if conn is None:
            return
        try:
            conn.sendall(payload + b"\n")
        except OSError:
            self._conn = None


# ----------------------------------------------------------------- voice ----
# The voice channel is an opaque byte stream (4-byte length framed PCM), so the
# relay treats it as bytes.  Frames are coalesced for ~90 ms before publishing:
# a 20 ms frame per MQTT message would be 50 messages/second.
VOICE_TOPIC = "voice"
DROP_PAYLOAD = b'{"op":"__relay_drop"}'
PING_PAYLOAD = b'{"op":"__relay_ping"}'
PING_EVERY = 10.0
GUEST_SILENCE = 30.0
VOICE_FLUSH = 0.09
VOICE_MAX = 24 * 1024


class _Coalescer:
    def __init__(self, send, delay: float = VOICE_FLUSH, limit: int = VOICE_MAX):
        self.send = send
        self.delay = delay
        self.limit = limit
        self.buf = bytearray()
        self.lock = threading.Lock()
        self.timer: threading.Timer | None = None

    def feed(self, chunk: bytes) -> None:
        with self.lock:
            self.buf.extend(chunk)
            if len(self.buf) >= self.limit:
                self._flush_locked()
                return
            if self.timer is None:
                self.timer = threading.Timer(self.delay, self.flush)
                self.timer.daemon = True
                self.timer.start()

    def flush(self) -> None:
        with self.lock:
            self._flush_locked()

    def _flush_locked(self) -> None:
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None
        if not self.buf:
            return
        data = bytes(self.buf)
        self.buf.clear()
        try:
            self.send(data)
        except Exception:  # noqa: BLE001
            pass


class HostVoiceRelay:
    """Pipes each guest's voice channel to the room's voice server."""

    def __init__(self, broker: str, port: int, room: str, local_voice_port: int, tls: bool = False):
        self.host = broker
        self.broker = broker
        self.tls = bool(tls)
        self.port = int(port)
        self.room = room
        self.local_voice_port = int(local_voice_port)
        self.client: MqttClient | None = None
        self.state = "off"
        self.error = ""
        self._guests: dict[str, tuple] = {}
        self._lock = threading.RLock()

    def start(self) -> bool:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/{VOICE_TOPIC}/up/#", self._on_up)
            self.state = "up"
            return True
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return False

    def stop(self) -> None:
        self.state = "off"
        if self.client is not None:
            self.client.close()
        with self._lock:
            for sock, _ in self._guests.values():
                try:
                    sock.close()
                except OSError:
                    pass
            self._guests.clear()

    def _on_up(self, topic: str, payload: bytes) -> None:
        guest = topic.rsplit("/", 1)[-1]
        sock = self._guest_socket(guest)
        if sock is None:
            return
        try:
            sock.sendall(payload)
        except OSError:
            self._drop(guest)

    def _guest_socket(self, guest: str):
        with self._lock:
            entry = self._guests.get(guest)
            if entry is not None:
                return entry[0]
            try:
                sock = socket.create_connection(("127.0.0.1", self.local_voice_port), timeout=5)
            except OSError as exc:
                self.error = f"voice server unreachable: {exc}"
                return None
            coalescer = _Coalescer(
                lambda data, g=guest: self.client.publish(
                    f"{TOPIC_ROOT}/{self.room}/{VOICE_TOPIC}/down/{g}", data
                )
            )
            self._guests[guest] = (sock, coalescer)
        threading.Thread(target=self._pump, args=(guest, sock, coalescer), daemon=True,
                         name="wh-relay-voice-out").start()
        return sock

    def _pump(self, guest: str, sock, coalescer) -> None:
        try:
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                coalescer.feed(chunk)
        except OSError:
            pass
        finally:
            self._drop(guest)

    def _drop(self, guest: str) -> None:
        with self._lock:
            entry = self._guests.pop(guest, None)
        if entry is not None:
            try:
                entry[0].close()
            except OSError:
                pass


class GuestVoiceRelay:
    """Loopback voice port that tunnels to the host's voice server."""

    def __init__(self, broker: str, port: int, room: str, guest: str, tls: bool = False):
        self.host = broker
        self.broker = broker
        self.tls = bool(tls)
        self.port = int(port)
        self.room = room
        self.guest = guest
        self.client: MqttClient | None = None
        self.local_port = 0
        self.state = "off"
        self.error = ""
        self._sock: socket.socket | None = None
        self._conn: socket.socket | None = None
        self._coalescer: _Coalescer | None = None
        self._last_down = time.time()
        self._lock = threading.RLock()

    def start(self) -> int:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(
                f"{TOPIC_ROOT}/{self.room}/{VOICE_TOPIC}/down/{self.guest}", self._on_down
            )
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return 0
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(2)
        self._sock = listener
        self.local_port = listener.getsockname()[1]
        self.state = "up"
        threading.Thread(target=self._accept, daemon=True, name="wh-relay-voice-in").start()
        return self.local_port

    def stop(self) -> None:
        self.state = "off"
        if self.client is not None:
            self.client.close()
        for sock in (self._sock, self._conn):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._sock = None
        self._conn = None

    def _accept(self) -> None:
        assert self._sock is not None
        while self.state == "up":
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            with self._lock:
                if self._conn is not None:
                    try:
                        self._conn.close()
                    except OSError:
                        pass
                self._conn = conn
                self._coalescer = _Coalescer(
                    lambda data: self.client.publish(
                        f"{TOPIC_ROOT}/{self.room}/{VOICE_TOPIC}/up/{self.guest}", data
                    )
                )
            threading.Thread(target=self._pump, args=(conn, self._coalescer), daemon=True,
                             name="wh-relay-voice-guest").start()

    def _pump(self, conn: socket.socket, coalescer: _Coalescer) -> None:
        try:
            while True:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                coalescer.feed(chunk)
        except OSError:
            pass
        finally:
            if self._conn is conn:
                self._conn = None

    def _on_down(self, topic: str, payload: bytes) -> None:
        conn = self._conn
        if conn is None:
            return
        try:
            conn.sendall(payload)
        except OSError:
            self._conn = None


class DirectHost:
    """Feeds the room server straight from MQTT — no local TCP socket.

    Every guest gets a :class:`VirtualPeer`; ``send()`` publishes, inbound
    messages are delivered into ``RoomServer._dispatch`` as if they came from a
    socket.  This removes the per-guest bridge connection that kept dying
    silently on Android.
    """

    def __init__(self, broker: str, port: int, room: str, server, tls: bool = False):
        self.host = broker
        self.broker = broker
        self.port = int(port)
        self.tls = bool(tls)
        self.room = room
        self.server = server
        self.client: MqttClient | None = None
        self.state = "off"
        self.error = ""
        self._peers: dict[str, VirtualPeer] = {}
        self._lock = threading.RLock()
        self._reconnecting = False

    # ---------------------------------------------------------------- api
    def start(self) -> bool:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/up/#", self._on_up)
            self.client.on_close = self._schedule_reconnect
            self.state = "up"
            threading.Thread(target=self._heartbeat, daemon=True, name="wh-direct-hb").start()
            return True
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return False

    def stop(self) -> None:
        self.state = "off"
        if self.client is not None:
            self.client.close()
        with self._lock:
            peers = list(self._peers.values())
            self._peers.clear()
        for peer in peers:
            try:
                peer.close()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------ internals
    def _peer(self, guest: str) -> VirtualPeer:
        with self._lock:
            peer = self._peers.get(guest)
            if peer is not None:
                return peer
            peer = VirtualPeer(
                lambda obj, g=guest: self._publish(g, obj), name=guest
            )
            peer.on_message = lambda msg, p=peer: self.server._dispatch(p, msg)
            peer.on_close = lambda p=peer, g=guest: self._forget(g, p)
            self._peers[guest] = peer
            return peer

    def _forget(self, guest: str, peer: VirtualPeer) -> None:
        with self._lock:
            if self._peers.get(guest) is peer:
                self._peers.pop(guest, None)
        token = peer.ctx.get("token")
        if token:
            try:
                self.server._on_peer_closed(token, peer)
            except Exception:  # noqa: BLE001
                pass

    def _publish(self, guest: str, obj) -> bool:
        if self.client is None:
            return False
        try:
            from .net import encode_msg

            self.client.publish(f"{TOPIC_ROOT}/{self.room}/down/{guest}", encode_msg(obj).rstrip(b"\n"))
            return True
        except Exception:  # noqa: BLE001
            return False

    def _on_up(self, topic: str, payload: bytes) -> None:
        guest = topic.rsplit("/", 1)[-1]
        try:
            import json

            msg = json.loads(payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return
        self._peer(guest).deliver(msg)

    def _heartbeat(self) -> None:
        while self.state == "up":
            time.sleep(PING_EVERY)
            if self.state != "up":
                return
            with self._lock:
                guests = list(self._peers.keys())
            for guest in guests:
                if self.client is not None:
                    try:
                        self.client.publish(f"{TOPIC_ROOT}/{self.room}/down/{guest}", PING_PAYLOAD)
                    except Exception:  # noqa: BLE001
                        pass

    def _schedule_reconnect(self):
        if self.state == "off" or self._reconnecting:
            return
        self._reconnecting = True
        threading.Thread(target=self._reconnect, daemon=True, name="wh-direct-reconnect").start()

    def _reconnect(self):
        try:
            for _ in range(6):
                if self.state == "off":
                    return
                time.sleep(2.0)
                try:
                    self.client = MqttClient(self.broker, self.port, tls=self.tls)
                    self.client.connect(timeout=6.0)
                    self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/up/#", self._on_up)
                    self.client.on_close = self._schedule_reconnect
                    self.error = ""
                    return
                except (OSError, MqttError) as exc:
                    self.error = str(exc)[:120]
        finally:
            self._reconnecting = False


class DirectGuest:
    """Client-side counterpart: the room client talks straight over MQTT."""

    def __init__(self, broker: str, port: int, room: str, tls: bool = False):
        self.host = broker
        self.broker = broker
        self.port = int(port)
        self.tls = bool(tls)
        self.room = room
        self.guest = "g" + f"{int(time.time() * 1000) % 10_000_000:07d}"
        self.client: MqttClient | None = None
        self.state = "off"
        self.error = ""
        self.peer: VirtualPeer | None = None

    def start(self) -> VirtualPeer | None:
        try:
            self.client = MqttClient(self.broker, self.port, tls=self.tls)
            self.client.connect(timeout=6.0)
            self.client.subscribe(f"{TOPIC_ROOT}/{self.room}/down/{self.guest}", self._on_down)
        except (OSError, MqttError) as exc:
            self.error = str(exc)[:160]
            self.state = "failed"
            return None
        self.peer = VirtualPeer(lambda obj: self._publish(obj), name=self.guest)
        self.peer.on_close = self._on_peer_closed
        self.state = "up"
        return self.peer

    def stop(self) -> None:
        self.state = "off"
        if self.client is not None:
            self.client.close()

    def _publish(self, obj) -> bool:
        if self.client is None:
            return False
        try:
            from .net import encode_msg

            self.client.publish(f"{TOPIC_ROOT}/{self.room}/up/{self.guest}", encode_msg(obj).rstrip(b"\n"))
            return True
        except Exception:  # noqa: BLE001
            return False

    def _on_down(self, topic: str, payload: bytes) -> None:
        if payload.strip() == PING_PAYLOAD or payload.strip() == DROP_PAYLOAD:
            return
        if self.peer is None:
            return
        try:
            import json

            self.peer.deliver(json.loads(payload.decode("utf-8")))
        except (ValueError, UnicodeDecodeError):
            pass

    def _on_peer_closed(self):
        return None
