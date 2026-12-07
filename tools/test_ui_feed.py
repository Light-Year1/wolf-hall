"""Desktop UI: subscribing to a public node feed end to end."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolffeedui_")

from main import _enable_dpi_awareness  # noqa: E402

_enable_dpi_awareness()

from wolfgame.ui import screens_home  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402

FEED = {"nodes": [{"name": "测试社区节点", "host": "et.test.example", "port": 11010}]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = json.dumps(FEED).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def pump(app, seconds=0.4):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def texts(widget):
    out, stack = [], [widget]
    while stack:
        w = stack.pop()
        stack.extend(w.winfo_children())
        try:
            if "text" in w.keys():
                out.append(str(w.cget("text")))
        except Exception:  # noqa: BLE001
            continue
    return out


def main():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/nodes.json"

    app = App()
    app.store.nickname = "测试员"
    app.geometry("1180x760+20+20")
    ok = True

    def check(label, cond):
        nonlocal ok
        if not cond:
            print("FAILED:", label)
        ok = ok and bool(cond)

    app.store.node_feed_url = url
    app.show(screens_home.NodeScreen)
    pump(app, 0.4)
    screen = app.screen
    check("feed entry prefilled", screen.feed_entry.get() == url)

    screen._refresh(url)
    for _ in range(60):
        pump(app, 0.1)
        from wolfgame.node_feed import load_cache

        if load_cache().get("nodes"):
            break
    from wolfgame.node_feed import load_cache

    cache = load_cache()
    check("feed cached", bool(cache.get("nodes")))
    check("cached node name", cache["nodes"][0]["name"] == "测试社区节点")

    # the screen reloads itself after a successful refresh
    pump(app, 0.6)
    labels = texts(app.screen)
    check("subscribed section shown", app.t("nodes.feed_section") in labels)
    check("subscribed node listed", "测试社区节点" in labels)
    check("feed status rendered",
          any(("上次更新" in x) or ("已更新" in x) or ("Updated" in x) for x in labels))

    # picking it makes it the active node
    app.screen._select({"name": "测试社区节点", "host": "et.test.example", "port": 11010})
    pump(app, 0.4)
    check("selected feed node", app.store.mesh_node == "测试社区节点")
    check("in use shown", app.t("nodes.in_use") in texts(app.screen))

    # a broken url keeps the cache and reports the error
    app.screen._refresh("http://127.0.0.1:1/nodes.json")
    for _ in range(40):
        pump(app, 0.1)
        if "失败" in " ".join(texts(app.screen)) or "failed" in " ".join(texts(app.screen)):
            break
    labels = texts(app.screen)
    check("error surfaced", any("拉取失败" in x or "Fetch failed" in x for x in labels))
    check("cache survives", bool(load_cache().get("nodes")))

    server.shutdown()
    print("RESULT:", "PASS" if ok else "FAIL")
    pump(app, 0.2)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
