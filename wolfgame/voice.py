"""Push-to-talk voice chat over a relay hosted by the room server."""

from __future__ import annotations

import json
import queue
import socket
import struct
import threading
import time

SAMPLE_RATE = 16000
FRAME_SAMPLES = 320  # 20 ms
FRAME_BYTES = FRAME_SAMPLES * 2


def _read_line(sock: socket.socket, buf: bytearray):
    while b"\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            return None, buf
        buf.extend(chunk)
    idx = buf.index(b"\n")
    line = bytes(buf[:idx])
    del buf[: idx + 1]
    return line, buf


class VoiceHost:
    """Relays audio frames between clients that share a voice channel."""

    def __init__(self, channel_of):
        self.channel_of = channel_of
        self.peers: dict[str, socket.socket] = {}
        self.lock = threading.Lock()
        self.port = 0
        self._sock: socket.socket | None = None
        self._running = False

    def start(self, preferred: int = 0) -> int:
        for candidate in ([preferred] if preferred else []) + [0]:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("0.0.0.0", candidate))
                s.listen(32)
                self._sock = s
                self.port = s.getsockname()[1]
                break
            except OSError:
                continue
        if not self._sock:
            return 0
        self._running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()
        return self.port

    def _accept_loop(self):
        while self._running:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            threading.Thread(target=self._client_loop, args=(conn,), daemon=True).start()

    def _client_loop(self, conn: socket.socket):
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        buf = bytearray()
        token = ""
        try:
            line, buf = _read_line(conn, buf)
            if line is None:
                conn.close()
                return
            info = json.loads(line.decode("utf-8"))
            token = str(info.get("token") or "")
            if not token:
                conn.close()
                return
            with self.lock:
                old = self.peers.get(token)
                self.peers[token] = conn
            if old is not None and old is not conn:
                try:
                    old.close()
                except OSError:
                    pass
            while self._running:
                while len(buf) < 4:
                    chunk = conn.recv(65536)
                    if not chunk:
                        return
                    buf.extend(chunk)
                size = struct.unpack("!I", bytes(buf[:4]))[0]
                if size <= 0 or size > 65536:
                    return
                while len(buf) < 4 + size:
                    chunk = conn.recv(65536)
                    if not chunk:
                        return
                    buf.extend(chunk)
                frame = bytes(buf[4 : 4 + size])
                del buf[: 4 + size]
                self._relay(token, frame)
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                if self.peers.get(token) is conn:
                    self.peers.pop(token, None)
            try:
                conn.close()
            except OSError:
                pass

    def _relay(self, sender_token: str, frame: bytes):
        channel = self.channel_of(sender_token)
        if not channel:
            return
        packet = struct.pack("!I", len(frame)) + frame
        with self.lock:
            items = list(self.peers.items())
        for token, conn in items:
            if token == sender_token:
                continue
            if self.channel_of(token) != channel:
                continue
            try:
                conn.sendall(packet)
            except OSError:
                pass

    def stop(self):
        self._running = False
        try:
            self._sock.close()
        except (OSError, AttributeError):
            pass


class VoiceClient:
    """Records while the talk button is held and plays whatever arrives."""

    def __init__(self, host: str, port: int, token: str):
        self.host = host
        self.port = port
        self.token = token
        self.available = False
        self.error = ""
        self.talking = False
        self._sock: socket.socket | None = None
        self._running = False
        self._out_bytes = bytearray()
        self._lock = threading.Lock()
        self._sendq: queue.Queue = queue.Queue(maxsize=40)
        self._inp = None
        self._out = None
        self._np = None

    # -------------------------------------------------------------- setup
    def start(self) -> bool:
        try:
            import numpy as np
            import sounddevice as sd
        except Exception as exc:  # noqa: BLE001
            self.error = f"audio libs: {exc}"
            return False
        self._np = np
        self._sd = sd
        try:
            sock = socket.create_connection((self.host, self.port), timeout=5)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(None)
            sock.sendall(json.dumps({"token": self.token}).encode() + b"\n")
            self._sock = sock
        except OSError as exc:
            self.error = f"voice connect: {exc}"
            return False
        self._running = True
        try:
            self._inp = sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=FRAME_SAMPLES,
                callback=self._mic_cb,
            )
            self._out = sd.RawOutputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=FRAME_SAMPLES,
                callback=self._spk_cb,
            )
            self._inp.start()
            self._out.start()
        except Exception as exc:  # noqa: BLE001
            self.error = f"audio device: {exc}"
            self._cleanup_audio()
            try:
                sock.close()
            except OSError:
                pass
            return False
        self.available = True
        threading.Thread(target=self._recv_loop, daemon=True).start()
        threading.Thread(target=self._send_loop, daemon=True).start()
        return True

    def _mic_cb(self, indata, frames, time_info, status):
        if not self.talking:
            return
        try:
            self._sendq.put_nowait(bytes(indata))
        except queue.Full:
            pass

    def _spk_cb(self, outdata, frames, time_info, status):
        np = self._np
        need = frames * 2
        with self._lock:
            data = bytes(self._out_bytes[:need])
            del self._out_bytes[:need]
        if len(data) < need:
            data = data + b"\x00" * (need - len(data))
        outdata[:] = data

    def _recv_loop(self):
        buf = bytearray()
        try:
            while self._running:
                chunk = self._sock.recv(65536)
                if not chunk:
                    break
                buf.extend(chunk)
                while len(buf) >= 4:
                    size = struct.unpack("!I", bytes(buf[:4]))[0]
                    if size <= 0 or size > 65536:
                        return
                    if len(buf) < 4 + size:
                        break
                    frame = bytes(buf[4 : 4 + size])
                    del buf[: 4 + size]
                    with self._lock:
                        if len(self._out_bytes) < SAMPLE_RATE * 2 * 2:
                            self._out_bytes.extend(frame)
        except OSError:
            pass

    def _send_loop(self):
        try:
            while self._running:
                try:
                    frame = self._sendq.get(timeout=0.5)
                except queue.Empty:
                    continue
                if not self._sock:
                    return
                self._sock.sendall(struct.pack("!I", len(frame)) + frame)
        except OSError:
            pass

    # -------------------------------------------------------------- api
    def set_talking(self, value: bool):
        self.talking = bool(value)

    def mute(self):
        self.talking = False

    def stop(self):
        self._running = False
        self._cleanup_audio()
        if self._sock:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _cleanup_audio(self):
        for stream in (self._inp, self._out):
            if stream is not None:
                try:
                    stream.stop()
                    stream.close()
                except Exception:  # noqa: BLE001
                    pass
        self._inp = None
        self._out = None
