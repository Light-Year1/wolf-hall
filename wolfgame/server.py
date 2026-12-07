"""Room server: owns the lobby, the authoritative game and the voice relay."""

from __future__ import annotations

import secrets
import socket
import threading
import time

from .config import MAX_SPECTATORS, NIGHT_ORDER, is_wolf, max_wolves
from .engine import Game
from .nat import PortMapper
from .net import Peer, encode_code, local_ip
from .voice import VoiceHost

HOST_GRACE = 60.0


class Member:
    def __init__(self, token: str, name: str, seat: int, spectator: bool):
        self.token = token
        self.name = name
        self.seat = seat
        self.spectator = spectator
        self.peer: Peer | None = None
        self.connected = True
        self.host = False
        self.joined = time.time()


class RoomServer:
    @staticmethod
    def _normalize_config(players: int, wolves: int, gods: int) -> dict:
        """Clamp a room setup.

        Every match needs at least one god (the Seer), and the wolves must stay
        a minority — otherwise the good camp is wiped before the first vote.
        """
        players = max(4, min(15, int(players)))
        wolves = max(1, min(max_wolves(players), int(wolves)))
        gods = max(1, min(5, min(players - wolves, int(gods))))
        return {
            "players": players,
            "wolves": wolves,
            "gods": gods,
            "villagers": players - wolves - gods,
        }

    def __init__(self, host_name: str, players: int = 8, wolves: int = 2, gods: int = 2,
                 port_mapping: bool = True, key: str = ""):
        self.lock = threading.RLock()
        self.alive = True
        self.ip = local_ip()
        self.port = 0
        self.voice_port = 0
        self.code = ""
        # Room key: only connections arriving through the P2P tunnel have to
        # present it, so a stranger on the shared public network cannot join.
        self.key = str(key or "")
        # Public reachability, filled in asynchronously by the port mapper.
        self.port_mapping = bool(port_mapping)
        self.nat: PortMapper | None = None
        self.nat_state = "off" if not port_mapping else "searching"
        self.nat_method = ""
        self.preferred_port = 0
        self.port_fallback = False
        self.wan_ip = ""
        self.wan_port = 0
        self.wan_code = ""
        self.config = self._normalize_config(players, wolves, gods)
        self.members: dict[str, Member] = {}
        self.seats: dict[int, Member] = {}
        self.bench: dict[int, Member] = {}
        self.host_token: str | None = None
        self.phase = "lobby"
        self.engine: Game | None = None
        self.chats: list[dict] = []
        self.host_name = host_name
        self._sock: socket.socket | None = None
        self._last_version = -1
        self._last_push = 0.0
        self._ended_sent = False
        self._closed = False
        self._host_gone_at: float | None = None
        self.voice = VoiceHost(self._voice_channel)

    # ------------------------------------------------------------- lifecycle
    def start(self, preferred_port: int = 0) -> str:
        self.preferred_port = int(preferred_port or 0)
        self._sock, used_fixed = self._listen(self.preferred_port)
        self.port_fallback = bool(self.preferred_port) and not used_fixed
        self.port = self._sock.getsockname()[1]
        self.code = encode_code(self.ip, self.port)
        self.voice_port = self.voice.start(self.port + 1)
        self.nat = PortMapper(
            self.ip,
            [self.port, self.voice_port],
            enabled=self.port_mapping,
            on_change=self._on_nat_change,
        )
        self.nat.start()
        threading.Thread(target=self._accept_loop, daemon=True).start()
        threading.Thread(target=self._tick_loop, daemon=True).start()
        return self.code

    def _listen(self, preferred: int):
        """Bind the room socket, preferring ``preferred`` and falling back to any free port."""
        if preferred:
            try:
                # No SO_REUSEADDR here: on Windows it would let us bind a port
                # another process is already listening on, and the "port busy"
                # fallback would silently never trigger.
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.bind(("0.0.0.0", preferred))
                sock.listen(16)
                return sock, True
            except OSError:
                pass
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("0.0.0.0", 0))
        sock.listen(16)
        return sock, False

    def enable_port_mapping(self):
        """Start the router-side mapping late (used when mesh setup fails)."""
        if self.nat is not None:
            return False
        self.port_mapping = True
        self.nat = PortMapper(
            self.ip,
            [self.port, self.voice_port],
            enabled=True,
            on_change=self._on_nat_change,
        )
        self.nat_state = "searching"
        self.nat.start()
        return True

    def _on_nat_change(self, snap: dict):
        """Port mapper callback (runs on its worker thread)."""
        with self.lock:
            self.nat_state = snap.get("state", "failed")
            self.nat_method = snap.get("method", "")
            self.wan_ip = snap.get("external_ip", "")
            self.wan_port = int(snap.get("external_port") or 0)
            if self.nat_state == "mapped" and self.wan_ip:
                self.wan_code = encode_code(self.wan_ip, self.wan_port)
            else:
                self.wan_code = ""
        try:
            self._broadcast_room()
        except Exception:  # noqa: BLE001 - the worker must survive
            pass

    def stop(self):
        with self.lock:
            if self._closed:
                return
            self._closed = True
            self.alive = False
            members = list(self.members.values())
        for m in members:
            if m.peer:
                m.peer.close()
        try:
            if self._sock:
                self._sock.close()
        except OSError:
            pass
        self.voice.stop()
        if self.nat is not None:
            try:
                self.nat.stop()
            except Exception:  # noqa: BLE001
                pass
            self.nat = None

    def _close_room(self, reason: str):
        self._broadcast({"op": "closed", "reason": reason})
        self.stop()

    # ---------------------------------------------------------------- accept
    def _accept_loop(self):
        while self.alive:
            try:
                conn, _addr = self._sock.accept()
            except OSError:
                return
            try:
                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
            peer = Peer(conn)
            try:
                peer.ctx["remote"] = _addr[0]
            except (IndexError, TypeError):
                peer.ctx["remote"] = ""

            def handler(msg, p=peer):
                self._dispatch(p, msg)

            def closer(p=peer):
                token = p.ctx.get("token")
                if token:
                    self._on_peer_closed(token, p)

            peer.on_message = handler
            peer.on_close = closer
            peer.start()

    def _dispatch(self, peer: Peer, msg: dict):
        if msg.get("op") == "hello":
            self._hello(peer, msg)
            return
        token = peer.ctx.get("token")
        member = self.members.get(token) if token else None
        if member is None:
            return
        try:
            op = msg.get("op")
            if op == "chat":
                self._handle_chat(member, str(msg.get("text", ""))[:500])
            elif op == "action":
                action = msg.get("action")
                if isinstance(action, dict):
                    self._handle_action(member, action)
            elif op == "config":
                self._handle_config(member, msg)
            elif op == "start":
                self._handle_start(member)
            elif op == "kick":
                self._handle_kick(member, msg.get("seat"))
            elif op == "restart":
                self._handle_restart(member)
            elif op == "leave":
                self._handle_leave(member)
            elif op == "ping":
                peer.send({"op": "pong"})
        except Exception as exc:  # noqa: BLE001
            peer.send({"op": "error", "key": "err.net", "err": str(exc)})

    # ----------------------------------------------------------------- hello
    def _unique_name(self, name: str) -> str:
        name = (name or "").strip()[:12] or "Player"
        used = {m.name for m in self.members.values()}
        if name not in used:
            return name
        for i in range(2, 100):
            candidate = f"{name[:10]}{i}"
            if candidate not in used:
                return candidate
        return name + str(int(time.time()) % 100)

    def _hello(self, peer: Peer, msg: dict):
        if self.key and self._needs_key(peer):
            if str(msg.get("key") or "") != self.key:
                peer.send({"op": "error", "key": "err.key"})
                peer.close()
                return
        token = str(msg.get("token") or "")
        want_spectator = bool(msg.get("spectator"))
        name = self._unique_name(str(msg.get("name") or "Player"))

        with self.lock:
            existing = self.members.get(token) if token else None
            if existing is not None:
                existing.peer = peer
                existing.connected = True
                peer.ctx["token"] = token
                if existing.host:
                    self._host_gone_at = None
                self._send_welcome(existing)
                self._send_room(existing)
                self._send_chat_history(existing)
                if self.engine:
                    self._send_state(existing)
                print(f"[room] reconnect {existing.name}")
                self._broadcast_room()
                return

            token = "t_" + secrets.token_hex(8)
            peer.ctx["token"] = token
            if self.phase == "lobby" and not want_spectator and len(self.seats) < self.config["players"]:
                seat = self._free_player_seat()
                member = Member(token, name, seat, False)
                self.seats[seat] = member
            else:
                seat = self._free_bench_seat()
                if seat is None:
                    peer.send({"op": "error", "key": "err.full"})
                    peer.close()
                    return
                member = Member(token, name, seat, True)
                self.bench[seat] = member
            member.peer = peer
            self.members[token] = member
            if self.host_token is None:
                self.host_token = token
                member.host = True
                self._host_gone_at = None
            self._send_welcome(member)
            self._send_room(member)
            self._send_chat_history(member)
            if self.engine:
                self._send_state(member)
            self._broadcast_room()

    @staticmethod
    def _needs_key(peer: Peer) -> bool:
        """Only tunneled guests need the key: EasyTier forwards them from loopback.

        A friend on the same Wi-Fi connects straight to the LAN address and keeps
        working without having to carry the key anywhere.
        """
        remote = str(peer.ctx.get("remote") or "")
        return remote.startswith("127.") or remote in ("::1", "localhost")

    def _free_player_seat(self) -> int:
        for seat in range(1, self.config["players"] + 1):
            if seat not in self.seats:
                return seat
        return 0

    def _free_bench_seat(self) -> int | None:
        for seat in range(1, MAX_SPECTATORS + 1):
            if seat not in self.bench:
                return seat
        return None

    def _send_welcome(self, m: Member):
        if not m.peer:
            return
        m.peer.send(
            {
                "op": "welcome",
                "token": m.token,
                "seat": m.seat,
                "spectator": m.spectator,
                "host": m.host,
                "name": m.name,
                "code": self.code,
                "ip": self.ip,
                "port": self.port,
                "voice_port": self.voice_port,
                "wan_code": self.wan_code,
                "wan_ip": self.wan_ip,
                "wan_port": self.wan_port,
                "nat_state": self.nat_state,
                "port_fallback": self.port_fallback,
                "config": self.config,
                "phase": self.phase,
            }
        )

    # ------------------------------------------------------------------ room
    def _room_payload(self) -> dict:
        players = []
        for seat in range(1, self.config["players"] + 1):
            m = self.seats.get(seat)
            players.append(
                {
                    "seat": seat,
                    "name": m.name if m else "",
                    "connected": m.connected if m else False,
                    "host": bool(m and m.host),
                }
            )
        bench = []
        for seat in range(1, MAX_SPECTATORS + 1):
            m = self.bench.get(seat)
            bench.append(
                {"seat": seat, "name": m.name if m else "", "connected": m.connected if m else False}
            )
        return {
            "op": "room",
            "code": self.code,
            "ip": self.ip,
            "port": self.port,
            "config": dict(self.config),
            "phase": self.phase,
            "players": players,
            "spectators": bench,
            "can_start": len(self.seats) >= self.config["players"] and self.phase == "lobby",
            "nat_state": self.nat_state,
            "nat_method": self.nat_method,
            "wan_code": self.wan_code,
            "wan_ip": self.wan_ip,
            "wan_port": self.wan_port,
            "preferred_port": self.preferred_port,
            "port_fallback": self.port_fallback,
        }

    def _send_room(self, m: Member):
        if m.peer:
            payload = self._room_payload()
            payload["you_are_host"] = m.host
            payload["you"] = m.seat
            m.peer.send(payload)

    def _send(self, member: Member, obj) -> None:
        if member and member.peer:
            member.peer.send(obj)

    def _broadcast(self, obj, filter_fn=None):
        with self.lock:
            members = list(self.members.values())
        for m in members:
            if m.peer and (filter_fn is None or filter_fn(m)):
                m.peer.send(obj)

    def _broadcast_room(self):
        payload = self._room_payload()
        with self.lock:
            members = list(self.members.values())
        for m in members:
            if not m.peer:
                continue
            p = dict(payload)
            p["you_are_host"] = m.host
            p["you"] = m.seat
            m.peer.send(p)

    # ------------------------------------------------------------------ chat
    def _channel_for(self, m: Member) -> str | None:
        if self.phase != "playing" or self.engine is None:
            return "room"
        if m.spectator:
            return "dead"
        p = self.engine.players.get(m.seat)
        if p is None:
            return "dead"
        if not p.alive:
            return "dead"
        step = self.engine.step or {}
        t = step.get("t", "")
        if t in NIGHT_ORDER:
            return "wolf" if is_wolf(p.role) else None
        if t == "last_words" and m.seat in step.get("seats", []):
            return "day"
        if t == "exile_words" and step.get("seat") == m.seat:
            return "day"
        return "day"

    def _can_read(self, m: Member, channel: str) -> bool:
        if channel in ("room", "day"):
            return True
        if channel == "dead":
            return m.spectator or self._is_dead(m)
        if channel == "wolf":
            return self._is_wolf(m)
        return False

    def _is_dead(self, m: Member) -> bool:
        if m.spectator or self.engine is None:
            return True
        p = self.engine.players.get(m.seat)
        return bool(p and not p.alive)

    def _is_wolf(self, m: Member) -> bool:
        if m.spectator or self.engine is None:
            return False
        p = self.engine.players.get(m.seat)
        return bool(p and is_wolf(p.role))

    def _handle_chat(self, m: Member, text: str):
        text = text.strip()
        if not text:
            return
        channel = self._channel_for(m)
        if channel is None:
            return
        msg = {
            "op": "chat",
            "channel": channel,
            "seat": m.seat if not m.spectator else None,
            "name": m.name,
            "text": text,
            "ts": time.time(),
        }
        self.chats.append(msg)
        del self.chats[:-200]
        if self.phase == "playing" and self.engine is not None and not m.spectator:
            self.engine.add_chat_event(m.seat, m.name, text, channel)
        with self.lock:
            members = list(self.members.values())
        sent = []
        for other in members:
            if other.peer and self._can_read(other, channel):
                other.peer.send(msg)
                sent.append(other.name)
        try:
            from . import applog

            applog.log(
                f"chat from {m.name}#{m.seat} channel={channel} -> {sent}", "CHAT"
            )
        except Exception:  # noqa: BLE001 - logging must never break chat
            pass

    def _send_chat_history(self, m: Member):
        if not m.peer:
            return
        recent = [c for c in self.chats[-60:] if self._can_read(m, c["channel"])]
        if recent:
            m.peer.send({"op": "chat_history", "items": recent})

    # ------------------------------------------------------------------ game
    def _handle_config(self, m: Member, msg: dict):
        if not m.host or self.phase != "lobby":
            return
        try:
            players = int(msg.get("players", self.config["players"]))
            wolves = int(msg.get("wolves", self.config["wolves"]))
            gods = int(msg.get("gods", self.config["gods"]))
        except (TypeError, ValueError):
            return
        self.config = self._normalize_config(players, wolves, gods)
        for seat in list(self.seats):
            if seat > players:
                self._remove_member(self.seats[seat], notify=True)
        self._broadcast_room()

    def _handle_start(self, m: Member):
        if not m.host or self.phase != "lobby":
            return
        if len(self.seats) < self.config["players"]:
            return
        names = [self.seats[s].name for s in range(1, self.config["players"] + 1)]
        engine = Game(names, self.config["wolves"], self.config["gods"], host_seat=1)
        self.engine = engine
        self.phase = "playing"
        self._ended_sent = False
        self._last_version = -1
        self._broadcast_room()
        self._broadcast({"op": "game_started", "config": dict(self.config)})
        engine.start()
        self._push_states()

    def _handle_action(self, m: Member, action: dict):
        if self.phase != "playing" or self.engine is None or m.spectator:
            return
        err = self.engine.handle(m.seat, action)
        if err:
            self._send(m, {"op": "error", "key": err})

    def _handle_kick(self, m: Member, seat):
        if not m.host or self.phase != "lobby":
            return
        try:
            seat = int(seat)
        except (TypeError, ValueError):
            return
        target = self.seats.get(seat)
        if target and target is not m:
            self._remove_member(target, notify=True, kicked=True)
            self._broadcast_room()

    def _handle_leave(self, m: Member):
        host = m.host
        self._remove_member(m, notify=True)
        self._broadcast_room()
        if host:
            self._close_room("host_left")

    def _remove_member(self, m: Member, notify: bool = False, kicked: bool = False):
        with self.lock:
            self.members.pop(m.token, None)
            if m.spectator:
                self.bench.pop(m.seat, None)
            else:
                self.seats.pop(m.seat, None)
        if m.peer:
            if notify:
                m.peer.send({"op": "kicked" if kicked else "left"})
            m.peer.close()

    def _handle_restart(self, m: Member):
        if not m.host or self.phase not in ("ended", "playing"):
            return
        self.engine = None
        self.phase = "lobby"
        self._ended_sent = False
        self._broadcast_room()
        self._broadcast({"op": "back_to_room"})

    def _on_peer_closed(self, token: str, peer=None):
        m = self.members.get(token)
        if not m:
            return
        # A reconnecting client replaces its peer; the *old* socket's close event
        # must not clear the fresh connection (that used to drop the guest a few
        # seconds after every reconnect).
        if peer is not None and m.peer is not None and m.peer is not peer:
            try:
                from . import applog

                applog.log(f"stale close ignored for {m.name}#{m.seat}", "PEER")
            except Exception:  # noqa: BLE001
                pass
            return
        try:
            from . import applog

            reason = getattr(peer, "close_reason", "") if peer is not None else ""
            applog.log(
                f"peer closed {m.name}#{m.seat} host={m.host} "
                f"spectator={m.spectator} phase={self.phase} reason={reason or 'unknown'}",
                "PEER",
            )
        except Exception:  # noqa: BLE001
            pass
        m.connected = False
        m.peer = None
        self._broadcast_room()
        if m.host and self._host_gone_at is None:
            self._host_gone_at = time.time()
        if self.phase == "lobby" and not m.host:
            self._remove_member(m)

    # ------------------------------------------------------------------ loop
    def _tick_loop(self):
        while self.alive:
            time.sleep(0.12)
            try:
                self._tick()
            except Exception:  # noqa: BLE001
                pass

    def _tick(self):
        if self._host_gone_at is not None:
            if time.time() - self._host_gone_at > HOST_GRACE:
                self._close_room("host_left")
                return
        if self.engine is None:
            return
        if not self.engine.over:
            self.engine.tick()
        if self.phase == "playing" and self.engine.over:
            self.phase = "ended"
            self._broadcast_room()
            if not self._ended_sent:
                self._ended_sent = True
                self._broadcast({"op": "ended", "results": self.engine.results})
            return
        if self.phase == "ended":
            return
        version = self.engine.version
        now = time.time()
        if version != self._last_version or (now - self._last_push) > 1.0:
            self._last_version = version
            self._last_push = now
            self._push_states()

    def _push_states(self):
        if self.engine is None:
            return
        with self.lock:
            members = list(self.members.values())
        for m in members:
            self._send_state(m)

    def _send_state(self, m: Member):
        if self.engine is None or not m.peer:
            return
        seat = None if m.spectator else m.seat
        try:
            snap = self.engine.snapshot(seat)
        except Exception:  # noqa: BLE001
            return
        snap["spectator"] = m.spectator
        m.peer.send({"op": "state", "snap": snap})

    def _voice_channel(self, token: str) -> str | None:
        m = self.members.get(token)
        if not m:
            return None
        if self.phase != "playing" or self.engine is None:
            return "room"
        if m.spectator or self._is_dead(m):
            return "dead"
        return "day"
