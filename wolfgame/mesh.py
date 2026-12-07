"""EasyTier process management (TUN-less mode).

The room server binds a local TCP port.  In mesh mode two players join the same
virtual network through a rendezvous node, the host advertises its port via
``tcp_whitelist``, and each guest maps a local loopback port onto the host's
virtual address with ``[[port_forward]]``.  The rest of the app keeps talking to
``127.0.0.1`` and never learns that a tunnel exists.

No TUN device and no administrator rights are involved: EasyTier is started with
``no_tun = true`` and only forwards the ports we list.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .config import app_dir, resource_dir

STATE_OFF = "off"
STATE_STARTING = "starting"
STATE_UP = "up"
STATE_FAILED = "failed"

START_TIMEOUT = 35.0

BINARY_NAME = "easytier-core.exe" if os.name == "nt" else "easytier-core"


def debug_log(message: str) -> None:
    """Our own tracing, separate from EasyTier's stdout (which goes to mesh.log)."""
    try:
        path = os.path.join(app_dir(), "mesh_debug.log")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%H:%M:%S')} {message}\n")
    except OSError:
        pass


def bundled_binary() -> Path | None:
    """The copy that ships with the app (inside _MEIPASS when frozen)."""
    candidates = [
        Path(resource_dir()) / "easytier" / BINARY_NAME,
        Path(resource_dir()) / "assets" / "easytier" / BINARY_NAME,
        Path(resource_dir()) / "vendor" / "easytier" / BINARY_NAME,
        Path(__file__).resolve().parent.parent / "assets" / "easytier" / BINARY_NAME,
        Path(__file__).resolve().parent.parent / ".tools" / "easytier" / BINARY_NAME,
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def binary_path() -> Path | None:
    """A stable, writable copy of EasyTier outside any temp extraction dir.

    Running a 23 MB unsigned executable straight out of ``%TEMP%\\_MEIxxxx`` is
    exactly what antivirus heuristics like to block (the spawn then hangs with
    no error), so the binary is staged under the app data directory once and
    reused from there.
    """
    override = os.environ.get("WOLF_EASYTIER")
    if override and Path(override).is_file():
        return Path(override)
    source = bundled_binary()
    if source is None:
        return None
    try:
        target_dir = Path(app_dir()) / "easytier"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / BINARY_NAME
        stale = not target.is_file() or target.stat().st_size != source.stat().st_size
        if stale:
            shutil.copyfile(source, target)
            for extra in source.parent.iterdir():
                if extra.is_file() and extra.name != source.name:
                    dest = target_dir / extra.name
                    if not dest.is_file() or dest.stat().st_size != extra.stat().st_size:
                        shutil.copyfile(extra, dest)
            debug_log(f"staged easytier -> {target}")
        return target
    except OSError as exc:
        debug_log(f"staging failed ({exc}); falling back to bundled copy")
        return source


def mesh_available() -> bool:
    return binary_path() is not None


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def _quote(value: str) -> str:
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _peer_uris(node_uri) -> list[str]:
    """Accept one URI or a list of them; keep the order, drop blanks/dupes."""
    if not node_uri:
        return []
    items = [node_uri] if isinstance(node_uri, str) else list(node_uri)
    out: list[str] = []
    for item in items:
        uri = str(item or "").strip()
        if uri and uri not in out:
            out.append(uri)
    return out


def build_toml(
    info: dict,
    role: str,
    node_uri,
    ports=(),
    local_port: int = 0,
    instance_name: str = "",
    net_name: str = "",
    net_secret: str = "",
) -> str:
    """The EasyTier config both platforms feed to their copy of the core.

    Kept as a module function (not a method) so the Android build can produce
    byte-identical TOML without owning a :class:`MeshRunner`; the JNI library
    consumes the same ``run_network_instance`` config path as the CLI.
    """
    ports = [int(p) for p in ports if p]
    instance = instance_name or ("wolfhall-" + role)
    lines = [
        f"instance_name = {_quote(instance)}",
        f"hostname = {_quote(instance)}",
        f"ipv4 = {_quote(info['host_ip'] if role == 'host' else info['guest_ip'])}",
    ]
    if role == "host":
        lines.append('listeners = ["tcp://0.0.0.0:0", "udp://0.0.0.0:0"]')
        lines.append("tcp_whitelist = [" + ", ".join(_quote(str(p)) for p in ports) + "]")
        lines.append("udp_whitelist = []")
    else:
        lines.append("listeners = []")
        lines.append("tcp_whitelist = []")
        lines.append("udp_whitelist = []")
    lines += [
        "",
        "[network_identity]",
        f"network_name = {_quote(net_name or info['network_name'])}",
        f"network_secret = {_quote(net_secret or info['network_secret'])}",
        "",
    ]
    # Several rendezvous nodes: any one of them being reachable is enough, and
    # both sides get the same list so they meet in the same place.
    for uri in _peer_uris(node_uri):
        lines += ["[[peer]]", f"uri = {_quote(uri)}", ""]
    if role == "guest" and local_port:
        lines += [
            "[[port_forward]]",
            f"bind_addr = {_quote('127.0.0.1:' + str(local_port))}",
            f"dst_addr = {_quote(info['host_ip'] + ':' + str(info['port']))}",
            'proto = "tcp"',
            "",
        ]
    lines += [
        "[flags]",
        "no_tun = true",
        "latency_first = true",
        "enable_kcp_proxy = true",
        "enable_quic_proxy = true",
        "private_mode = true",
        "multi_thread = true",
    ]
    return "\n".join(lines) + "\n"


class MeshRunner:
    """One EasyTier instance (host or guest) tied to a room."""

    def __init__(self, info: dict, role: str, node_uri: str, ports=(), local_port: int = 0,
                 net_name: str = "", net_secret: str = ""):
        self.info = dict(info)
        self.role = role  # "host" or "guest"
        self.node_uri = node_uri
        self.ports = [int(p) for p in ports if p]
        self.local_port = int(local_port or 0)
        self.net_name = net_name
        self.net_secret = net_secret
        self.state = STATE_STARTING
        self.error = ""
        self.proc: subprocess.Popen | None = None
        self._toml_path: str = ""
        self._log = None
        self._lock = threading.RLock()
        self._ready = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopping = False

    # ------------------------------------------------------------------ api
    def toml(self) -> str:
        return build_toml(
            self.info,
            self.role,
            self.node_uri,
            ports=self.ports,
            local_port=self.local_port,
            net_name=self.net_name,
            net_secret=self.net_secret,
        )

    def start(self) -> bool:
        exe = binary_path()
        debug_log(f"start role={self.role} exe={exe} node={self.node_uri} port={self.info.get('port')}")
        if exe is None:
            self.state = STATE_FAILED
            self.error = "easytier binary missing"
            debug_log("binary missing; checked env WOLF_EASYTIER and bundled paths")
            return False
        if self._thread is not None:
            return self.state == STATE_UP
        self._thread = threading.Thread(target=self._run, args=(exe,), daemon=True, name="wolf-mesh")
        self._thread.start()
        threading.Thread(target=self._watchdog, daemon=True, name="wolf-mesh-wd").start()
        return True

    def _watchdog(self) -> None:
        """Never leave the UI on 'starting': fail loudly after START_TIMEOUT."""
        end = time.time() + START_TIMEOUT
        while time.time() < end and not self._stopping:
            if self.state != STATE_STARTING:
                return
            time.sleep(0.5)
        if self.state == STATE_STARTING and not self._stopping:
            self.error = f"timeout after {int(START_TIMEOUT)}s"
            self.state = STATE_FAILED
            debug_log(f"watchdog: {self.error}")
            self._ready.set()

    def wait_ready(self, timeout: float = 25.0) -> bool:
        return self._ready.wait(timeout)

    def stop(self) -> None:
        with self._lock:
            self._stopping = True
            proc = self.proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=4)
            except Exception:  # noqa: BLE001
                try:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        if self._log is not None:
            try:
                self._log.close()
            except Exception:  # noqa: BLE001
                pass
            self._log = None
        if self._toml_path:
            try:
                os.unlink(self._toml_path)
            except OSError:
                pass
            self._toml_path = ""
        self.state = STATE_OFF
        self._ready.clear()

    def snapshot(self) -> dict:
        return {"role": self.role, "state": self.state, "error": self.error}

    # ------------------------------------------------------------- internals
    def _run(self, exe: Path) -> None:
        try:
            handle = tempfile.NamedTemporaryFile(
                "w", suffix=".toml", delete=False, encoding="utf-8", dir=app_dir()
            )
            handle.write(self.toml())
            handle.close()
            self._toml_path = handle.name
            debug_log(f"toml written: {self._toml_path}")
            log_path = os.path.join(app_dir(), "mesh.log")
            self._log = open(log_path, "ab")
            try:
                self.proc = subprocess.Popen(
                    [str(exe), "-c", self._toml_path],
                    cwd=str(exe.parent),
                    stdout=self._log,
                    stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except OSError as exc:
                self.error = f"cannot start easytier: {exc}"
                self.state = STATE_FAILED
                debug_log(self.error)
                self._ready.set()
                return
            debug_log(f"spawned pid={self.proc.pid} cwd={exe.parent}")
            if not self._wait_ready():
                code = self.proc.poll()
                self.state = STATE_FAILED
                self.error = f"easytier exited ({code})" if code is not None else "mesh did not come up"
                debug_log(f"not ready: {self.error}")
                self._ready.set()
                return
            self.state = STATE_UP
            debug_log("state=up")
            self._ready.set()
            self._watch()
        except Exception as exc:  # noqa: BLE001 - never crash the hosting app
            self.state = STATE_FAILED
            self.error = str(exc)[:200]
            debug_log(f"exception: {self.error}")
            self._ready.set()

    def _wait_ready(self) -> bool:
        if self.role == "guest":
            deadline = time.time() + 22
            while time.time() < deadline and not self._stopping:
                if self.proc is not None and self.proc.poll() is not None:
                    return False
                try:
                    with socket.create_connection(("127.0.0.1", self.local_port), timeout=1):
                        return True
                except OSError:
                    time.sleep(0.5)
            return False
        # Host: nothing listens locally, give EasyTier a moment to reach the node.
        deadline = time.time() + 3.0
        while time.time() < deadline and not self._stopping:
            if self.proc is not None and self.proc.poll() is not None:
                return False
            time.sleep(0.3)
        return self.proc is not None and self.proc.poll() is None

    def _watch(self) -> None:
        while not self._stopping:
            if self.proc is not None and self.proc.poll() is not None:
                self.state = STATE_FAILED
                self.error = f"mesh exited ({self.proc.returncode})"
                return
            time.sleep(1.0)
