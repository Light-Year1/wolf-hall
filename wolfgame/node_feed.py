"""Remote node list ("公益节点订阅"), refreshed at most every six hours.

The list itself is just static JSON served over HTTPS, so it can live on GitHub,
Gitee, jsDelivr, an object bucket or any tiny web server::

    {
      "updated": "2026-12-05T12:00:00Z",
      "nodes": [
        {"name": "社区节点 A", "host": "et.example.com", "port": 11010}
      ]
    }

A bare array is accepted too.  Everything is validated with
:func:`wolfgame.nodes.normalize_node`, the download is size-capped and the
result is cached on disk, so an offline or hostile feed can never break the
node screen — it falls back to the built-in list.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .config import app_dir
from .nodes import DEFAULT_PORT, normalize_node

# The public list served by Campfire (the Minecraft launcher we took the node
# list from).  It returns EasyTier URIs plus region/provider metadata.  If it
# is unreachable the built-in list is used, so a dead feed never breaks a room.
DEFAULT_FEED_URL = "https://api.mccampfire.top/v1/nodes"

CACHE_NAME = "node_feed.json"
FEED_TTL = 6 * 3600          # seconds between automatic refreshes
MAX_BYTES = 256 * 1024       # never download more than this
MAX_NODES = 60
TIMEOUT = 8.0
USER_AGENT = "WolfHall/1.0 (+node-feed)"


def cache_path() -> str:
    return os.path.join(app_dir(), CACHE_NAME)


# ------------------------------------------------------------------ parsing
def _item_to_node(raw) -> dict | None:
    """One feed entry: Campfire's ``{url, provider, region, limited}`` or ours."""
    if isinstance(raw, str):
        text = raw.strip()
        if "://" in text:
            return normalize_node({"uri": text})
        # "host" or "host:port" shorthand
        host, _, port = text.partition(":")
        return normalize_node({"host": host, "port": int(port) if port.isdigit() else DEFAULT_PORT})
    if not isinstance(raw, dict):
        return None
    item = dict(raw)
    if not (item.get("uri") or item.get("url")) and item.get("host"):
        item.setdefault("port", DEFAULT_PORT)
    if not item.get("name"):
        region = item.get("region")
        label = ""
        if isinstance(region, dict):
            label = str(region.get("zh") or region.get("en") or "")
        item["name"] = label or str(item.get("provider") or "") or item.get("host") or item.get("url") or ""
    return normalize_node(item)


def parse(payload) -> list[dict]:
    """Accept ``{"nodes": [...]}`` or a bare list; drop anything unusable."""
    if isinstance(payload, dict):
        items = payload.get("nodes")
        if items is None:
            items = payload.get("servers")
    else:
        items = payload
    if not isinstance(items, list):
        raise ValueError("feed has no node list")
    out: list[dict] = []
    seen: set[str] = set()
    for raw in items[: MAX_NODES * 2]:
        node = _item_to_node(raw)
        if not node:
            continue
        key = node["uri"]
        if key in seen:
            continue
        seen.add(key)
        out.append(node)
        if len(out) >= MAX_NODES:
            break
    return out


def fetch(url: str, timeout: float = TIMEOUT) -> list[dict]:
    """Download and validate a feed.  Raises on any network/format problem."""
    url = (url or "").strip()
    if not url.startswith(("https://", "http://")):
        raise ValueError("feed url must start with http:// or https://")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as resp:  # noqa: S310 - scheme checked above
        raw = resp.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("feed is too large")
    try:
        payload = json.loads(raw.decode("utf-8", "replace"))
    except ValueError as exc:
        raise ValueError(f"feed is not valid JSON: {exc}") from exc
    nodes = parse(payload)
    if not nodes:
        raise ValueError("feed contains no usable node")
    return nodes


# ------------------------------------------------------------------- cache
def load_cache() -> dict:
    try:
        with open(cache_path(), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    nodes = parse(data.get("nodes") or [])
    if not nodes:
        return {}
    try:
        fetched = float(data.get("fetched_at") or 0)
    except (TypeError, ValueError):
        fetched = 0.0
    return {"url": str(data.get("url") or ""), "fetched_at": fetched, "nodes": nodes}


def save_cache(url: str, nodes: list[dict], now: float | None = None) -> dict:
    stamp = time.time() if now is None else now
    data = {"url": url, "fetched_at": stamp, "nodes": nodes}
    try:
        with open(cache_path(), "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return data


def is_stale(cache: dict, now: float | None = None, ttl: int = FEED_TTL) -> bool:
    if not cache.get("nodes"):
        return True
    stamp = float(cache.get("fetched_at") or 0)
    if stamp <= 0:
        return True
    return (time.time() if now is None else now) - stamp >= ttl


def age_text(cache: dict, lang: str = "zh") -> str:
    """Human readable age of the cached list ("3 小时前")."""
    stamp = float(cache.get("fetched_at") or 0)
    if stamp <= 0:
        return "—" if lang == "zh" else "—"
    delta = max(0, int(time.time() - stamp))
    if delta < 90:
        return "刚刚" if lang == "zh" else "just now"
    minutes = delta // 60
    if minutes < 60:
        return f"{minutes} 分钟前" if lang == "zh" else f"{minutes} min ago"
    hours = minutes // 60
    if hours < 48:
        return f"{hours} 小时前" if lang == "zh" else f"{hours} h ago"
    days = hours // 24
    return f"{days} 天前" if lang == "zh" else f"{days} d ago"


# ----------------------------------------------------------------- refresh
def refresh(url: str, force: bool = False) -> dict:
    """Fetch the feed when it is missing or stale.

    Returns ``{"nodes", "fetched_at", "error", "from_cache"}`` — never raises.
    """
    cache = load_cache()
    same_source = cache.get("url") == url
    if not force and same_source and not is_stale(cache):
        return {"nodes": cache["nodes"], "fetched_at": cache["fetched_at"], "error": "", "from_cache": True}
    nodes = None
    error: Exception | None = None
    # The public service is behind Cloudflare and occasionally drops the TLS
    # handshake; three short attempts are cheaper than one long timeout.
    for attempt in range(2):
        try:
            nodes = fetch(url, timeout=5.0)
            break
        except ValueError:
            error = ValueError("feed is not usable")
            break
        except (OSError, urllib.error.URLError) as exc:
            error = exc
            if attempt < 1:
                time.sleep(0.8)
    if nodes is None:
        exc = error or RuntimeError("feed fetch failed")
        return {
            "nodes": cache.get("nodes") or [],
            "fetched_at": cache.get("fetched_at") or 0.0,
            "error": str(exc),
            "from_cache": bool(cache.get("nodes")),
        }
    data = save_cache(url, nodes)
    return {"nodes": data["nodes"], "fetched_at": data["fetched_at"], "error": "", "from_cache": False}
