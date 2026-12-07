"""Local profile persistence (nickname, language, stats, match history)."""

from __future__ import annotations

import json
import os
import threading
import time

from .config import app_dir

DEFAULT_PROFILE = {
    "nickname": "",
    "lang": "zh",
    "matches": [],
    "created": 0,
    "port_mapping": True,
    "fixed_port": 0,
    "mesh_node": "",
    "mesh_nodes": [],
    "mesh_enabled": True,
    "relay_enabled": True,
    "relay_broker": "broker.emqx.io:1883",
}


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.path.join(app_dir(), "profile.json")
        self._lock = threading.RLock()
        self.data = dict(DEFAULT_PROFILE)
        self.load()

    # ------------------------------------------------------------------
    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, dict):
                self.data.update(raw)
        except (OSError, ValueError):
            pass
        if not self.data.get("created"):
            self.data["created"] = int(time.time())
        if self.data.get("lang") not in ("zh", "en"):
            self.data["lang"] = "zh"
        if not isinstance(self.data.get("matches"), list):
            self.data["matches"] = []

    def save(self):
        with self._lock:
            tmp = self.path + ".tmp"
            try:
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(self.data, fh, ensure_ascii=False, indent=2)
                os.replace(tmp, self.path)
            except OSError:
                try:
                    with open(self.path, "w", encoding="utf-8") as fh:
                        json.dump(self.data, fh, ensure_ascii=False, indent=2)
                except OSError:
                    pass

    # ------------------------------------------------------------------
    @property
    def nickname(self) -> str:
        return (self.data.get("nickname") or "").strip()

    @nickname.setter
    def nickname(self, value: str):
        self.data["nickname"] = (value or "").strip()[:12]
        self.save()

    @property
    def lang(self) -> str:
        return self.data.get("lang", "zh")

    @lang.setter
    def lang(self, value: str):
        self.data["lang"] = "en" if value == "en" else "zh"
        self.save()

    # ------------------------------------------------------------------
    @property
    def port_mapping(self) -> bool:
        """Ask the router to forward the room port (on by default)."""
        return bool(self.data.get("port_mapping", True))

    @port_mapping.setter
    def port_mapping(self, value: bool):
        self.data["port_mapping"] = bool(value)
        self.save()

    # ------------------------------------------------------------------
    @property
    def fixed_port(self) -> int:
        """Port to host on, or 0 for a random one.

        A fixed port is what makes a hand-made router/ONT port-forward keep
        working across restarts.
        """
        from .config import PORT_MAX, PORT_MIN

        try:
            value = int(self.data.get("fixed_port") or 0)
        except (TypeError, ValueError):
            return 0
        if value == 0:
            return 0
        if PORT_MIN <= value <= PORT_MAX:
            return value
        return 0

    @fixed_port.setter
    def fixed_port(self, value):
        from .config import PORT_MAX, PORT_MIN

        try:
            value = int(value or 0)
        except (TypeError, ValueError):
            value = 0
        self.data["fixed_port"] = value if (value == 0 or PORT_MIN <= value <= PORT_MAX) else 0
        self.save()

    # ------------------------------------------------------------------
    @property
    def mesh_enabled(self) -> bool:
        """Use the peer-to-peer mesh instead of asking for a port forward."""
        return bool(self.data.get("mesh_enabled", True))

    @mesh_enabled.setter
    def mesh_enabled(self, value: bool):
        self.data["mesh_enabled"] = bool(value)
        self.save()

    @property
    def mesh_node(self) -> str:
        """Name of the rendezvous node to use; empty means the first built-in."""
        return str(self.data.get("mesh_node") or "")

    @mesh_node.setter
    def mesh_node(self, value: str):
        self.data["mesh_node"] = str(value or "")[:64]
        self.save()

    @property
    def mesh_nodes(self) -> list[dict]:
        from .nodes import normalize_node

        raw = self.data.get("mesh_nodes")
        out: list[dict] = []
        if isinstance(raw, list):
            for item in raw:
                norm = normalize_node(item)
                if norm:
                    out.append(norm)
        return out

    @mesh_nodes.setter
    def mesh_nodes(self, value):
        from .nodes import normalize_node

        cleaned = [n for n in (normalize_node(v) for v in (value or [])) if n]
        self.data["mesh_nodes"] = cleaned
        self.save()

    # ------------------------------------------------------------------
    @property
    def relay_enabled(self) -> bool:
        """Use the MQTT relay for cross-network play instead of EasyTier."""
        return bool(self.data.get("relay_enabled", True))

    @relay_enabled.setter
    def relay_enabled(self, value: bool):
        self.data["relay_enabled"] = bool(value)
        self.save()

    @property
    def relay_broker(self) -> str:
        return str(self.data.get("relay_broker") or "broker.emqx.io:1883").strip()[:80]

    @relay_broker.setter
    def relay_broker(self, value: str):
        from .config import RELAY_BROKER_HOST, RELAY_BROKER_PORT

        text = str(value or "").strip()[:80] or f"{RELAY_BROKER_HOST}:{RELAY_BROKER_PORT}"
        self.data["relay_broker"] = text
        self.save()

    # ------------------------------------------------------------------
    @property
    def node_feed_url(self) -> str:
        """URL of the subscribed public-node list.

        An unset or blank value both mean "use the default Campfire list": the
        subscription cannot be switched off by clearing the field, so a blank
        box behaves exactly like never having typed anything.
        """
        from .node_feed import DEFAULT_FEED_URL

        text = str(self.data.get("node_feed_url") or "").strip()[:300]
        return text or DEFAULT_FEED_URL

    @property
    def node_feed_is_default(self) -> bool:
        from .node_feed import DEFAULT_FEED_URL

        return self.node_feed_url == DEFAULT_FEED_URL

    @node_feed_url.setter
    def node_feed_url(self, value: str):
        from .node_feed import DEFAULT_FEED_URL

        text = str(value or "").strip()[:300]
        if not text or text == DEFAULT_FEED_URL:
            self.data.pop("node_feed_url", None)  # blank == default
        else:
            self.data["node_feed_url"] = text
        self.save()

    # ------------------------------------------------------------------
    def add_match(self, record: dict):
        with self._lock:
            matches = self.data.setdefault("matches", [])
            matches.insert(0, record)
            del matches[200:]
            # keep replays for the 30 most recent matches only
            for old in matches[30:]:
                old.pop("replay", None)
            self.save()

    def clear_matches(self):
        with self._lock:
            self.data["matches"] = []
            self.save()

    def stats(self) -> dict:
        matches = self.data.get("matches") or []
        total = len(matches)
        wins = sum(1 for m in matches if m.get("win"))
        rate = (wins / total * 100.0) if total else 0.0
        return {"total": total, "wins": wins, "rate": rate, "matches": matches}
