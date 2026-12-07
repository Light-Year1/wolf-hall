"""The public-node feed: parsing, caching, TTL and merging."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, ".")
os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolffeed_")

from wolfgame import node_feed  # noqa: E402
from wolfgame.nodes import all_nodes  # noqa: E402

FEED = {
    "updated": "2026-12-05T12:00:00Z",
    "nodes": [
        {"name": "社区 A", "host": "et.example.com", "port": 11010},
        {"name": "dup", "host": "et.example.com", "port": 11010},
        {"host": "et2.example.com"},
        "et3.example.com:11011",
        {"host": "bad host", "port": 1},
        {"host": "225284.xyz", "port": 11010},
    ],
}


class Handler(BaseHTTPRequestHandler):
    payload = json.dumps(FEED).encode()
    status = 200

    def do_GET(self):  # noqa: N802
        self.send_response(self.status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(self.payload)

    def log_message(self, *args):  # silence the test server
        pass


def serve():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}/nodes.json"


def test_parse():
    nodes = node_feed.parse(FEED)
    hosts = [n["host"] for n in nodes]
    assert hosts == ["et.example.com", "et2.example.com", "et3.example.com", "225284.xyz"], hosts
    assert nodes[0]["port"] == 11010
    assert node_feed.parse([{"host": "a.b", "port": 11010}])[0]["name"] == "a.b"
    try:
        node_feed.parse({"nodes": "nope"})
    except ValueError:
        pass
    else:
        raise AssertionError("bad payload must raise")
    print("ok parse", hosts)


CAMPFIRE_FEED = {
    "nodes": [
        {"id": "sh-ct", "url": "tcp://225284.xyz:11010", "provider": "海尝",
         "region": {"zh": "上海 · 电信", "hant": "上海 · 電信", "en": "Shanghai · China Telecom"},
         "limited": False},
        {"id": "cn-eo", "url": "wss://et.chinokou.cn", "provider": "ChinoKou",
         "region": {"zh": "北京 · EdgeOne", "en": "Beijing · EdgeOne"}},
        {"id": "intl-wk", "url": "https://etnode.zkitefly.eu.org/node2", "provider": "zkitefly",
         "region": {"zh": "美国 · Cloudflare"}, "limited": True},
        {"id": "bad", "url": "ftp://nope", "provider": "x", "region": {"zh": "坏节点"}},
        {"id": "bad2", "url": "tcp://", "provider": "x", "region": {"zh": "坏节点"}},
    ]
}


def test_campfire_schema():
    nodes = node_feed.parse(CAMPFIRE_FEED)
    assert len(nodes) == 3, nodes
    assert nodes[0]["uri"] == "tcp://225284.xyz:11010"
    assert nodes[1]["uri"] == "wss://et.chinokou.cn", nodes[1]
    assert nodes[1]["name"] == "北京 · EdgeOne", nodes[1]["name"]
    assert nodes[2]["uri"] == "https://etnode.zkitefly.eu.org/node2"
    assert nodes[2].get("limited") is True
    print("ok campfire schema", [n["uri"] for n in nodes])


def test_builtin_matches_campfire():
    from wolfgame.nodes import BUILTIN_NODES, node_uri

    uris = [node_uri(n) for n in BUILTIN_NODES]
    assert "tcp://183.230.36.171:11010" in uris, uris
    assert "wss://et.chinokou.cn" in uris, uris
    assert "https://etnode.zkitefly.eu.org/node2" in uris, uris
    assert len(uris) == 9, uris
    print("ok builtin list", len(uris), "nodes")


def test_fetch_and_cache():
    server, url = serve()
    try:
        nodes = node_feed.fetch(url)
        assert len(nodes) == 4, nodes
        assert node_feed.is_stale({"nodes": [], "fetched_at": 0})
        cache = node_feed.save_cache(url, nodes)
        assert node_feed.load_cache()["nodes"] == nodes
        assert not node_feed.is_stale(cache)
        assert node_feed.is_stale(cache, now=cache["fetched_at"] + node_feed.FEED_TTL + 1)

        # a fresh cache is served without touching the network
        result = node_feed.refresh(url)
        assert result["from_cache"] and not result["error"], result

        # forcing a refresh hits the server again
        result = node_feed.refresh(url, force=True)
        assert not result["from_cache"] and len(result["nodes"]) == 4, result

        Handler.status = 500
        result = node_feed.refresh(url, force=True)
        assert result["error"], "500 must be reported"
        assert len(result["nodes"]) == 4, "cached nodes survive a failed refresh"
        Handler.status = 200
    finally:
        server.shutdown()
    print("ok fetch + cache + ttl")


def test_bad_urls():
    for url in ("", "ftp://x", "not a url"):
        try:
            node_feed.fetch(url)
        except ValueError:
            continue
        raise AssertionError(f"{url!r} must be rejected")
    result = node_feed.refresh("http://127.0.0.1:1/nodes.json", force=True)
    assert result["error"], "unreachable host must report an error"
    print("ok bad urls")


def test_merge():
    feed = [{"name": "社区 A", "host": "et.example.com", "port": 11010},
            {"name": "重复内置", "host": "225284.xyz", "port": 11010}]
    custom = [{"name": "我的", "host": "10.1.2.3", "port": 11010}]
    merged = all_nodes(custom, feed)
    sources = [(n["source"], n["host"]) for n in merged]
    assert ("feed", "et.example.com") in sources
    assert ("custom", "10.1.2.3") in sources
    assert ("builtin", "225284.xyz") in sources
    assert sum(1 for n in merged if n["host"] == "225284.xyz") == 1, "built-in wins the dedupe"
    print("ok merge", sources[:3], "...", len(merged), "nodes")


def test_age_text():
    now = time.time()
    assert node_feed.age_text({"fetched_at": now}) == "刚刚"
    assert "分钟" in node_feed.age_text({"fetched_at": now - 300})
    assert "小时" in node_feed.age_text({"fetched_at": now - 7200})
    assert "min" in node_feed.age_text({"fetched_at": now - 300}, "en")
    print("ok age text")


def test_default_when_blank():
    """A blank box must mean "default", not "subscription off"."""
    from wolfgame.storage import Store

    store = Store()
    assert store.node_feed_url == node_feed.DEFAULT_FEED_URL, "unset -> default"
    assert store.node_feed_is_default

    store.node_feed_url = "https://example.com/nodes.json"
    assert store.node_feed_url == "https://example.com/nodes.json"
    assert not store.node_feed_is_default

    store.node_feed_url = "   "
    assert store.node_feed_url == node_feed.DEFAULT_FEED_URL, "blank -> default"
    assert store.node_feed_is_default, "blank resets the flag"

    # the explicit default address is stored as "default" too, not as a value
    store.node_feed_url = node_feed.DEFAULT_FEED_URL
    assert store.node_feed_is_default
    print("ok blank means default")


def main():
    for fn in (test_parse, test_campfire_schema, test_builtin_matches_campfire,
               test_fetch_and_cache, test_bad_urls, test_merge, test_age_text,
               test_default_when_blank):
        fn()
    print("all node-feed tests passed")


if __name__ == "__main__":
    main()
