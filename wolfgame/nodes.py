"""Rendezvous nodes used by the mesh (EasyTier public/community nodes + custom).

A node is only a meeting point: players exchange their addresses through it and
then talk directly whenever NAT allows.  Listing a node here does not make it
trusted; it may rate-limit or vanish, so users can add their own.

EasyTier accepts full URIs, and several of the community nodes only listen on
``wss://`` / ``https://`` (some with a path), so a node is stored as a URI and
not just as a TCP host.

The built-in list mirrors the one Campfire ships (``Link/PublicNodes.cs``): the
same nine EasyTier community nodes, with the same transports.
"""

from __future__ import annotations

DEFAULT_PORT = 11010

# (scheme, default port) — wss/https nodes usually listen on 443.
_SCHEMES = {
    "tcp": 11010,
    "udp": 11010,
    "ws": 80,
    "wss": 443,
    "http": 80,
    "https": 443,
}

# Same nodes and transports as Campfire's built-in public list.
BUILTIN_NODES: list[dict] = [
    {"name": "上海 · 电信", "uri": "tcp://225284.xyz:11010"},
    {"name": "厦门 · 电信", "uri": "tcp://easytier.weiai.org.cn:11010"},
    {"name": "重庆 · 移动", "uri": "tcp://183.230.36.171:11010"},
    {"name": "郑州 · BGP", "uri": "udp://et.basd1.de:11010"},
    {"name": "上海 · BGP", "uri": "tcp://et.sumnight.top:11010", "limited": True},
    {"name": "北京 · EdgeOne", "uri": "wss://et.chinokou.cn"},
    {"name": "昆明 · 联通", "uri": "https://et-public.lctn.top"},
    {"name": "美国 · Cloudflare", "uri": "wss://et.xn--6kr850c.com"},
    {"name": "美国 · Cloudflare 2", "uri": "https://etnode.zkitefly.eu.org/node2"},
]


def parse_uri(text: str) -> dict | None:
    """Split ``scheme://host[:port][/path]`` into its parts (no validation)."""
    raw = str(text or "").strip()
    if "://" not in raw:
        return None
    scheme, _, rest = raw.partition("://")
    scheme = scheme.lower()
    if scheme not in _SCHEMES or not rest:
        return None
    host, _, path = rest.partition("/")
    path = "/" + path if path else ""
    port_text = ""
    if host.startswith("["):  # [ipv6]:port
        end = host.find("]")
        if end < 0:
            return None
        port_text = host[end + 1 :].lstrip(":")
        host = host[: end + 1]
    elif ":" in host:
        host, _, port_text = host.rpartition(":")
    port = _SCHEMES[scheme]
    if port_text:
        try:
            port = int(port_text)
        except ValueError:
            return None
    if not (1 <= port <= 65535):
        return None
    return {"scheme": scheme, "host": host, "port": port, "path": path}


def build_uri(scheme: str, host: str, port: int, path: str = "") -> str:
    """Turn the parts back into a URI, leaving out well-known ports."""
    scheme = (scheme or "tcp").lower()
    # Only web transports have a meaningful "well-known" port; tcp/udp always
    # show theirs so the URI we hand to EasyTier is exactly what the feed said.
    hide = scheme in ("ws", "wss", "http", "https") and port == _SCHEMES[scheme]
    shown = "" if hide else f":{port}"
    return f"{scheme}://{host}{shown}{path or ''}"


def node_uri(node: dict) -> str:
    """The ``scheme://host:port/path`` string EasyTier expects."""
    uri = str(node.get("uri") or "").strip()
    if uri:
        return uri
    return build_uri(
        node.get("scheme") or "tcp",
        str(node.get("host", "")).strip(),
        int(node.get("port") or DEFAULT_PORT),
        str(node.get("path") or ""),
    )


def normalize_node(raw: dict | None) -> dict | None:
    """Validate a node (dict, URI string, or host:port); None when unusable."""
    if isinstance(raw, str):
        raw = {"uri": raw}
    if not isinstance(raw, dict):
        return None

    uri = str(raw.get("uri") or raw.get("url") or "").strip()
    parts = parse_uri(uri) if uri else None
    if parts is None and uri:
        return None
    if parts is None:
        host = str(raw.get("host", "")).strip()
        port_raw = raw.get("port", DEFAULT_PORT)
        try:
            port = int(port_raw or DEFAULT_PORT)
        except (TypeError, ValueError):
            return None
        parts = {"scheme": "tcp", "host": host, "port": port, "path": ""}
    host = parts["host"]
    if not host or any(c.isspace() for c in host) or "/" in host:
        return None
    port = parts["port"]
    if not (1 <= port <= 65535):
        return None
    full = build_uri(parts["scheme"], host, port, parts["path"])
    name = str(raw.get("name") or host).strip()[:32] or host
    node = {"name": name, "host": host, "port": port, "scheme": parts["scheme"], "uri": full}
    if parts["path"]:
        node["path"] = parts["path"]
    if raw.get("limited"):
        node["limited"] = True
    return node


def node_key(node: dict) -> str:
    return node_uri(node)


def all_nodes(custom: list[dict] | None = None, feed: list[dict] | None = None) -> list[dict]:
    """Built-ins first, then the subscribed list, then the user's own.

    De-duplicated by URI, so a node that both ships with the app and appears in
    the remote feed is listed once (as a built-in).
    """
    out: list[dict] = []
    seen: set[str] = set()
    groups = (
        ("builtin", BUILTIN_NODES),
        ("feed", feed or []),
        ("custom", custom or []),
    )
    for source, nodes in groups:
        for node in nodes:
            norm = normalize_node(node)
            if not norm:
                continue
            key = node_key(norm)
            if key in seen:
                continue
            seen.add(key)
            norm["source"] = source
            out.append(norm)
    return out


def find_node(nodes: list[dict], name: str) -> dict | None:
    for node in nodes:
        if node.get("name") == name:
            return node
    return None
