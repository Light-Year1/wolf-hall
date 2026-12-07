"""Application shell: window, navigation, networking glue and event pump."""

from __future__ import annotations

import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox

from ..client import RoomClient
from ..config import APP_NAME, C
from ..i18n import translate
from ..net import parse_address
from ..server import RoomServer
from ..storage import Store
from .theme import init_ttk, pick_fonts

class Screen(tk.Frame):
    def __init__(self, app, **kwargs):
        super().__init__(app, bg=C["bg"])
        self.app = app
        self.kwargs = kwargs

    @property
    def t(self):
        return self.app.t

    def on_event(self, ev: dict):
        return False

    def on_show(self):
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        pick_fonts()
        init_ttk(self)
        self.store = Store()
        self.lang = self.store.lang
        self.title(f"{APP_NAME} · 狼人酒馆")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        win_w = max(1024, min(1280, sw - 80))
        win_h = max(640, min(840, sh - 120))
        x = max(0, (sw - win_w) // 2)
        y = max(0, (sh - win_h) // 3)
        self.geometry(f"{win_w}x{win_h}+{x}+{y}")
        self.minsize(min(1024, win_w), min(640, win_h))
        self.configure(bg=C["bg"])
        self.screen: Screen | None = None
        self._screen_cls = None
        self._screen_kwargs: dict = {}
        self.client: RoomClient | None = None
        self.server: RoomServer | None = None
        self.room: dict | None = None
        self.snap: dict | None = None
        self.my_seat: int | None = None
        self.voice = None
        self.voice_on = True
        self.results = None
        self.mesh = None
        self.mesh_code = None
        self._pump_job = None
        self._ui_queue: queue.Queue = queue.Queue()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        from .screens_home import SplashScreen

        self.show(SplashScreen)
        self.bind_all("<MouseWheel>", self._route_wheel, add="+")
        self.after(120, self._polish_window)
        self.after(100, self._pump)
        self.after(300, self._bootstrap_feed)

    def _bootstrap_feed(self):
        """Refresh the subscribed public-node list when it is stale."""
        try:
            from ..node_feed import is_stale, load_cache

            if self.store.node_feed_url and is_stale(load_cache()):
                self.refresh_node_feed()
        except Exception:  # noqa: BLE001 - never block startup on a feed
            pass

    # ---------------------------------------------------------------- scroll
    def _route_wheel(self, event):
        """Send wheel events to the innermost ScrollFrame under the cursor."""
        from .widgets import ScrollFrame

        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (tk.TclError, KeyError):
            widget = None
        while widget is not None:
            if isinstance(widget, ScrollFrame):
                widget.scroll(event.delta)
                return "break"
            widget = getattr(widget, "master", None)
        return None

    # ------------------------------------------------------------------ i18n
    def t(self, key: str, **kw) -> str:
        return translate(self.lang, key, **kw)

    def role_text(self, role: str) -> dict:
        from ..roles import ROLES

        return ROLES[role][self.lang]

    def role_name(self, role: str) -> str:
        from ..roles import ROLES

        return ROLES[role][self.lang]["name"]

    def team_name(self, role: str) -> str:
        from ..roles import ROLES

        return ROLES[role][self.lang]["camp"]

    # ------------------------------------------------------------------ nav
    def show(self, cls, **kwargs):
        if self.screen is not None:
            self.screen.destroy()
        self._screen_cls = cls
        self._screen_kwargs = kwargs
        self.screen = cls(self, **kwargs)
        self.screen.pack(fill="both", expand=True)
        hook = getattr(self.screen, "on_show", None)
        if hook:
            hook()

    def rebuild(self):
        if self._screen_cls is not None:
            self.show(self._screen_cls, **self._screen_kwargs)

    def set_lang(self, lang: str):
        if lang not in ("zh", "en"):
            return
        self.lang = lang
        self.store.lang = lang
        self.rebuild()

    # ------------------------------------------------------------------ net
    # ------------------------------------------------------------------ mesh
    def current_node(self) -> dict:
        from ..node_feed import load_cache
        from ..nodes import all_nodes, find_node

        feed = (load_cache().get("nodes") or [])
        nodes = all_nodes(self.store.mesh_nodes, feed)
        if not nodes:
            return {}
        return find_node(nodes, self.store.mesh_node) or nodes[0]

    def refresh_node_feed(self, force: bool = False):
        """Best-effort background refresh of the subscribed public node list."""
        url = self.store.node_feed_url
        if not url:
            return None
        import threading

        from ..node_feed import refresh

        threading.Thread(target=lambda: refresh(url, force=force), daemon=True).start()
        return None

    def mesh_node_uri(self) -> str:
        from ..nodes import node_uri

        node = self.current_node()
        return node_uri(node) if node else ""

    def mesh_node_uris(self, limit: int = 4) -> list[str]:
        """The selected node first, then a few others as fallbacks.

        One unreachable rendezvous node used to mean "the room looks ready but
        nobody can reach it"; EasyTier accepts several ``[[peer]]`` entries and
        connects to all of them, so hand it the whole short list.
        """
        from ..node_feed import load_cache
        from ..nodes import all_nodes, node_uri

        nodes = all_nodes(self.store.mesh_nodes, (load_cache().get("nodes") or []))
        out: list[str] = []
        current = self.current_node()
        if current:
            out.append(node_uri(current))
        for node in nodes:
            uri = node_uri(node)
            if uri not in out:
                out.append(uri)
            if len(out) >= limit:
                break
        return out

    def create_room(self, players: int, wolves: int, gods: int) -> bool:
        self.close_room()
        from .. import mesh as mesh_mod

        use_relay = self.store.mesh_enabled and self.store.relay_enabled
        use_mesh = self.store.mesh_enabled and not use_relay and mesh_mod.mesh_available()
        try:
            self.server = RoomServer(
                self.store.nickname,
                players,
                wolves,
                gods,
                port_mapping=self.store.port_mapping and not (use_mesh or use_relay),
            )
            self.server.start(self.store.fixed_port)
        except OSError as exc:
            self.server = None
            messagebox.showerror(self.t("mp.title"), self.t("err.host", err=str(exc)))
            return False

        if use_relay:
            self.start_host_relay()
        elif use_mesh:
            self.start_host_mesh()
        try:
            host_key = (self.mesh_code or {}).get("network_secret", "") if (use_mesh or use_relay) else ""
            self.client = RoomClient(
                "127.0.0.1", self.server.port, self.store.nickname, key=host_key
            )
            self.client.connect()
        except OSError as exc:
            self.close_room()
            messagebox.showerror(self.t("mp.title"), self.t("err.net", err=str(exc)))
            return False
        self.my_seat = None
        self.room = None
        self.snap = None
        return True


    # ------------------------------------------------------------------ relay
    def _broker(self) -> tuple[str, int]:
        raw = self.store.relay_broker
        host, _, port = raw.partition(":")
        try:
            number = int(port or 1883)
        except ValueError:
            number = 1883
        return (host or "broker.emqx.io", number)

    def _broker_candidates(self) -> list[tuple[str, int, bool]]:
        """Configured broker, then the built-in fallbacks (with TLS on 8883)."""
        from ..config import RELAY_BROKERS

        raw = [self.store.relay_broker] + list(RELAY_BROKERS)
        out: list[tuple[str, int, bool]] = []
        for item in raw:
            host, _, port = str(item or "").partition(":")
            try:
                number = int(port or 1883)
            except ValueError:
                number = 1883
            triple = (host or "broker.emqx.io", number, number in (8883, 443))
            if triple not in out:
                out.append(triple)
        return out

    def start_host_relay(self):
        """Publish the room through the MQTT relay (cross-network, no server)."""
        from .. import mesh_code, mqtt_relay

        if self.server is None:
            return
        info = mesh_code.from_port(self.server.port)
        self.mesh_code = info
        self.server.key = info["network_secret"]
        relay = None
        for host, port, tls in self._broker_candidates():
            candidate = mqtt_relay.DirectHost(
                host, port, mqtt_relay.room_of(info["code"]), self.server, tls=tls
            )
            if candidate.start():
                relay = candidate
                break
            self.mesh = candidate  # state="failed", the lobby shows its error
        if relay is not None:
            self.mesh = relay
            self.relay_voice = None
            self.server.code = info["code"]
            try:
                self.server._broadcast_room()
            except Exception:  # noqa: BLE001
                pass
        else:
            # stay on the LAN code; the lobby shows why
            self.server.key = ""

    def _join_relay(self, code: str) -> bool:
        from .. import mesh_code, mqtt_relay

        info = mesh_code.parse(code)
        if not info:
            return False
        self.close_room()
        relay = None
        peer = None
        last_error = ""
        for host, port, tls in self._broker_candidates():
            candidate = mqtt_relay.DirectGuest(
                host, port, mqtt_relay.room_of(info["code"]), tls=tls
            )
            peer = candidate.start()
            if peer is not None:
                relay = candidate
                break
            last_error = candidate.error or "relay failed"
        if relay is None or peer is None:
            self.mesh = None
            messagebox.showerror(self.t("mp.title"), self.t("mp.join_fail", err=last_error))
            return False
        self.mesh = relay
        self.mesh_code = info
        try:
            self.client = RoomClient("mqtt", 0, self.store.nickname,
                                     key=info["network_secret"])
            self.client.connect_peer(peer)
        except Exception as exc:  # noqa: BLE001
            relay.stop()
            self.mesh = None
            self.client = None
            messagebox.showerror(self.t("mp.title"), self.t("mp.join_fail", err=str(exc)))
            return False
        self._watch_welcome(self.client, 25.0, self.t("mp.mesh_no_welcome"))
        self.room = None
        self.snap = None
        return True

    def start_host_mesh(self):
        """Advertise the room on the EasyTier virtual network (non-blocking)."""
        from .. import mesh as mesh_mod
        from .. import mesh_code

        if self.server is None:
            return
        info = mesh_code.from_port(self.server.port)
        runner = mesh_mod.MeshRunner(
            info,
            "host",
            self.mesh_node_uris(),
            ports=[self.server.port, self.server.voice_port],
        )
        self.mesh = runner
        runner.start()
        self.mesh_code = info
        # guests arriving through the tunnel must present the code's secret
        self.server.key = info["network_secret"]
        threading.Thread(target=self._mesh_publish, args=(runner, info), daemon=True).start()

    def _mesh_publish(self, runner, info):
        """Publish the mesh code once ready, or fall back to LAN + port mapping."""
        runner.wait_ready(40)
        if self.server is None or self.mesh is not runner:
            return
        if runner.state == "up":
            try:
                self.server.code = info["code"]
                self.server._broadcast_room()
            except Exception:  # noqa: BLE001
                pass
            return
        from ..net import encode_code

        try:
            self.server.code = encode_code(self.server.ip, self.server.port)
            self.server.enable_port_mapping()
            self.mesh = None
            self.server._broadcast_room()
        except Exception:  # noqa: BLE001
            pass

    def join_room(self, code: str) -> bool:
        from .. import mesh_code

        if mesh_code.looks_like_mesh(code):
            if self.store.relay_enabled:
                return self._join_relay(code)
            return self._join_mesh(code)
        addr = parse_address(code)
        if not addr:
            return False
        host, port = addr
        self.close_room()
        try:
            self.client = RoomClient(host, port, self.store.nickname)
            self.client.connect(timeout=6)
        except OSError as exc:
            self.client = None
            messagebox.showerror(self.t("mp.title"), self.t("mp.join_fail", err=str(exc)))
            return False
        self._watch_welcome(self.client, 9.0, self.t("mp.no_welcome"))
        self.room = None
        self.snap = None
        return True

    def _watch_welcome(self, client, timeout: float, message: str):
        """Never leave the room screen on "connecting to host" forever."""

        def run():
            deadline = time.time() + max(1.0, float(timeout))
            while time.time() < deadline:
                if client is not self.client or client.welcome is not None:
                    return
                if not client.connected and client.peer is None:
                    break
                time.sleep(0.2)
            if client is not self.client or client.welcome is not None:
                return
            self.call_soon(lambda: self._welcome_failed(client, message))

        threading.Thread(target=run, daemon=True, name="wolf-welcome").start()

    def _welcome_failed(self, client, message: str):
        if client is not self.client or client.welcome is not None:
            return
        self.close_room()
        messagebox.showerror(self.t("mp.title"), message)
        from .screens_room import JoinRoomScreen

        self.show(JoinRoomScreen)

    def _join_mesh(self, code: str) -> bool:
        from .. import mesh as mesh_mod
        from .. import mesh_code

        info = mesh_code.parse(code)
        if not info:
            return False
        self.close_room()
        local = mesh_mod.free_port()
        runner = mesh_mod.MeshRunner(info, "guest", self.mesh_node_uris(), local_port=local)
        self.mesh = runner
        self.mesh_code = info
        if not runner.start():
            self.mesh = None
            return False
        if not runner.wait_ready(28):
            runner.stop()
            self.mesh = None
            messagebox.showerror(self.t("mp.title"), self.t("mp.join_fail", err="mesh timeout"))
            return False
        try:
            self.client = RoomClient(
                "127.0.0.1", local, self.store.nickname, key=info["network_secret"]
            )
            self.client.connect(timeout=8)
        except OSError as exc:
            self.mesh.stop()
            self.mesh = None
            self.client = None
            messagebox.showerror(self.t("mp.title"), self.t("mp.join_fail", err=str(exc)))
            return False
        self._watch_welcome(self.client, 30.0, self.t("mp.mesh_no_welcome"))
        self.room = None
        self.snap = None
        return True

    def close_room(self):
        relay_voice = getattr(self, "relay_voice", None)
        if relay_voice is not None:
            try:
                relay_voice.stop()
            except Exception:  # noqa: BLE001
                pass
            self.relay_voice = None
            self.relay_voice_port = 0
        if getattr(self, "mesh", None) is not None:
            try:
                self.mesh.stop()
            except Exception:  # noqa: BLE001
                pass
            self.mesh = None
            self.mesh_code = None
        if self.client is not None:
            try:
                self.client.leave()
            except Exception:  # noqa: BLE001
                pass
            self.client = None
        if self.server is not None:
            try:
                self.server.stop()
            except Exception:  # noqa: BLE001
                pass
            self.server = None
        self.stop_voice()
        self.room = None
        self.snap = None
        self.results = None

    # ---------------------------------------------------------------- voice
    def start_voice(self, host: str, port: int):
        self.stop_voice()
        if getattr(self, "relay_voice_port", 0):
            host, port = "127.0.0.1", self.relay_voice_port
        if not self.voice_on or not self.client or not self.client.token or not port:
            return
        from ..voice import VoiceClient

        client = VoiceClient(host, port, self.client.token)
        if client.start():
            self.voice = client

    def stop_voice(self):
        if self.voice is not None:
            try:
                self.voice.stop()
            except Exception:  # noqa: BLE001
                pass
            self.voice = None

    # ---------------------------------------------------------------- events
    def call_soon(self, fn):
        """Run ``fn`` on the Tk thread (safe to call from a worker thread)."""
        self._ui_queue.put(fn)

    def _pump(self):
        try:
            while True:
                ev = self.client.events.get_nowait() if self.client else None
                if ev is None:
                    break
                self._dispatch(ev)
        except queue.Empty:
            pass
        try:
            while True:
                fn = self._ui_queue.get_nowait()
                try:
                    fn()
                except Exception:  # noqa: BLE001 - one bad callback must not stop the pump
                    pass
        except queue.Empty:
            pass
        self._pump_job = self.after(80, self._pump)

    def _dispatch(self, ev: dict):
        op = ev.get("op")
        if op == "welcome":
            self.my_seat = ev.get("seat")
        elif op == "room":
            self.room = ev
            self.my_seat = ev.get("you") if ev.get("you") is not None else self.my_seat
        elif op == "state":
            self.snap = ev.get("snap")
        elif op == "ended":
            self.results = ev.get("results")
        if self.screen is not None:
            try:
                if self.screen.on_event(ev):
                    return
            except Exception:  # noqa: BLE001
                pass
        if op == "closed" or op == "left":
            if self.screen is not None and getattr(self.screen, "is_room_screen", False):
                if op == "left":
                    messagebox.showinfo(self.t("room.title"), self.t("room.left"))
                else:
                    messagebox.showinfo(self.t("room.title"), self.t("room.closed"))
                self.close_room()
                from .screens_home import MenuScreen

                self.show(MenuScreen)

    def _polish_window(self):
        import os

        from ..config import resource_dir

        icon = os.path.join(resource_dir(), "assets", "wolf.ico")
        if os.path.exists(icon):
            try:
                self.iconbitmap(icon)
            except tk.TclError:
                pass
        if os.name != "nt":
            return
        try:
            import ctypes

            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            value = ctypes.c_int(1)
            for attr in (20, 19):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
        except Exception:  # noqa: BLE001
            pass

    def _on_close(self):
        try:
            self.close_room()
        finally:
            self.destroy()
