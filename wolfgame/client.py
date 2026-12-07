"""Client side of the room protocol with automatic reconnect."""

from __future__ import annotations

import queue
import socket
import threading
import time

from .net import Peer


class RoomClient:
    def __init__(self, host: str, port: int, name: str, token: str | None = None, spectator: bool = False,
                 key: str = ""):
        self.host = host
        self.port = port
        self.name = name
        self.token = token
        self.spectator = spectator
        self.key = str(key or "")
        self.peer: Peer | None = None
        self.events: queue.Queue = queue.Queue()
        self.connected = False
        self.closing = False
        self.auto_reconnect = True
        self.welcome: dict | None = None
        self._reconnecting = False

    # ------------------------------------------------------------------
    def connect(self, timeout: float = 6.0) -> None:
        sock = socket.create_connection((self.host, self.port), timeout=timeout)
        sock.settimeout(None)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        peer = Peer(sock, self._on_message, self._on_close)
        self.peer = peer
        peer.start()
        self.connected = True
        self.closing = False
        self.send(
            {
                "op": "hello",
                "name": self.name,
                "token": self.token,
                "spectator": self.spectator,
                "key": self.key,
            }
        )

    def wait_welcome(self, timeout: float = 10.0) -> dict | None:
        """Block until the server's welcome arrives (or give up).

        A TCP ``connect`` can succeed against a listener that has no working
        peer behind it — exactly what an EasyTier ``port_forward`` looks like
        while the tunnel is still coming up.  Without this check the room
        screen would sit on "connecting to host" forever.
        """
        deadline = time.time() + max(0.1, timeout)
        while time.time() < deadline:
            if self.welcome is not None:
                return self.welcome
            if not self.connected and self.peer is None:
                return None
            time.sleep(0.05)
        return self.welcome

    def connect_peer(self, peer) -> None:
        """Attach a transport-provided peer (e.g. the MQTT relay)."""
        self.peer = peer
        peer.on_message = self._on_message
        peer.on_close = self._on_close
        peer.start()
        self.connected = True
        self.closing = False
        self.send(
            {
                "op": "hello",
                "name": self.name,
                "token": self.token,
                "spectator": self.spectator,
                "key": self.key,
            }
        )

    def _on_message(self, msg: dict):
        if msg.get("op") == "welcome":
            self.welcome = msg
            self.token = msg.get("token")
            self.spectator = bool(msg.get("spectator"))
            self.name = msg.get("name") or self.name
        if msg.get("op") == "error" and msg.get("key") in ("err.full", "err.started"):
            self.auto_reconnect = False
        self.events.put(msg)

    def _on_close(self):
        self.connected = False
        self.events.put({"op": "_disconnected"})
        if self.closing or not self.auto_reconnect or not self.token:
            return
        if self._reconnecting:
            return
        self._reconnecting = True
        threading.Thread(target=self._reconnect_loop, daemon=True).start()

    def _reconnect_loop(self):
        if not hasattr(self.peer, "sock"):
            self._reconnecting = False
            return
        for attempt in range(20):
            if self.closing:
                break
            time.sleep(1.5)
            try:
                sock = socket.create_connection((self.host, self.port), timeout=5)
                sock.settimeout(None)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                peer = Peer(sock, self._on_message, self._on_close)
                self.peer = peer
                peer.start()
                self.connected = True
                self.send({"op": "hello", "name": self.name, "token": self.token,
                           "spectator": self.spectator, "key": self.key})
                self.events.put({"op": "_reconnected"})
                self._reconnecting = False
                return
            except OSError:
                continue
        self._reconnecting = False
        self.events.put({"op": "_reconnect_failed"})

    # ------------------------------------------------------------------
    def send(self, obj) -> bool:
        if self.peer is None:
            return False
        return self.peer.send(obj)

    def chat(self, text: str):
        self.send({"op": "chat", "text": text})

    def action(self, action: dict):
        self.send({"op": "action", "action": action})

    def set_config(self, players: int, wolves: int, gods: int):
        self.send({"op": "config", "players": players, "wolves": wolves, "gods": gods})

    def start_game(self):
        self.send({"op": "start"})

    def kick(self, seat: int):
        self.send({"op": "kick", "seat": seat})

    def restart(self):
        self.send({"op": "restart"})

    def leave(self):
        self.closing = True
        self.auto_reconnect = False
        if self.peer:
            self.send({"op": "leave"})
            time.sleep(0.05)
            self.peer.close()
        self.peer = None
        self.connected = False
