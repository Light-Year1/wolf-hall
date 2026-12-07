"""Desktop UI checks for the credits page and the rendezvous-node settings."""

from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, ".")

os.environ["WOLF_PROFILE_DIR"] = tempfile.mkdtemp(prefix="wolfset_")

from wolfgame.ui import screens_home  # noqa: E402
from wolfgame.ui.app import App  # noqa: E402


def pump(app, seconds=0.3):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def widgets(widget):
    out = [widget]
    for child in widget.winfo_children():
        out.extend(widgets(child))
    return out


def texts(widget) -> list[str]:
    found = []
    for w in widgets(widget):
        try:
            if "text" in w.keys():
                found.append(str(w.cget("text")))
        except Exception:  # noqa: BLE001
            continue
    return found


FAILS = []


def check(label, cond, ok):
    if not cond:
        FAILS.append(label)
        print("FAILED:", label)
    return ok and cond


def main():
    app = App()
    app.store.nickname = "测试员"
    app.geometry("1120x760+20+20")
    ok = True

    app.show(screens_home.SettingsScreen)
    pump(app, 0.5)
    labels = texts(app.screen)
    ok = check("L1", app.t("settings.credits") in labels, ok)
    ok = check("L2", app.t("settings.mesh") in labels, ok)
    ok = check("L3", app.t("settings.about") in labels, ok)
    print("settings entries:", [app.t(k) in labels for k in ("settings.about", "settings.mesh", "settings.credits")])

    # The three navigation cards must be clickable as a whole, not only via
    # their chevron: click a plain label inside the card and expect navigation.
    from wolfgame.ui.widgets import NavCard

    nav = [w for w in widgets(app.screen) if isinstance(w, NavCard)]
    ok = check("L4", len(nav) == 3, ok)
    titles = [n._title.cget("text") for n in nav]
    print("nav cards:", titles)
    for title, screen in zip(titles, (screens_home.AboutScreen, screens_home.NodeScreen, screens_home.CreditsScreen)):
        app.show(screens_home.SettingsScreen)
        pump(app, 0.3)
        fresh = [w for w in widgets(app.screen) if isinstance(w, NavCard)]
        pick = next(c for c in fresh if c._title.cget("text") == title)
        pick._title.event_generate("<Button-1>")
        pump(app, 0.4)
        landed = isinstance(app.screen, screen)
        ok = check("L5", landed, ok)
        print("click card ->", screen.__name__, landed)

    # About page states the AI model and links to the credits
    app.show(screens_home.AboutScreen)
    pump(app, 0.5)
    about_labels = texts(app.screen)
    from wolfgame.config import APP_VERSION

    ok = check("L6", app.t("about.model_value") in about_labels, ok)
    ok = check("L7", "deepseek-flash" in app.t("about.model_value"), ok)
    from wolfgame.ui.widgets import Chip

    chips = [str(w._text) for w in widgets(app.screen) if isinstance(w, Chip)]
    ok = check("L8", any(APP_VERSION in c for c in chips), ok)
    print("version chips:", chips)
    print("about shows model:", app.t("about.model_value"), "| version:", f"V{APP_VERSION}")

    # Role gallery lives in the tutorial and every role opens its own card
    from wolfgame.roles import ROLES

    app.show(screens_home.TutorialScreen, page=2)
    pump(app, 0.6)
    tiles = texts(app.screen)
    missing_roles = [r for r in ROLES if ROLES[r][app.lang]["name"] not in tiles]
    ok = check("L9", not missing_roles, ok)
    print("gallery roles:", len(ROLES), "missing:", missing_roles)
    app.screen._open_role("knight")
    pump(app, 0.4)
    tops = [w for w in app.winfo_children() if w.winfo_class() == "Toplevel"]
    ok = check("L10", bool(tops), ok)
    print("role window opened:", bool(tops))
    for win in tops:
        win.destroy()

    # ---------------------------------------------------------------- credits
    opened = []
    original_open = screens_home.open_url

    def fake_open(url):
        opened.append(url)

    screens_home.open_url = fake_open
    try:
        app.show(screens_home.CreditsScreen)
        pump(app, 0.6)
        labels = texts(app.screen)
        from wolfgame.credits import CREDITS

        missing = [c["name"] for c in CREDITS if c["name"] not in labels]
        ok = check("L11", not missing, ok)
        print("credits rows missing:", missing)
        urls = [c["url"] for c in CREDITS if c["url"] in labels]
        print("credits links rendered:", len(urls))
        ok = check("L12", len(urls) == len(CREDITS), ok)

        # clicking a link must go through the browser helper
        link = next(
            w for w in widgets(app.screen) if "text" in w.keys() and str(w.cget("text")).startswith("https://")
        )
        link.event_generate("<Button-1>")
        pump(app, 0.2)
        ok = check("L13", bool(opened) and opened[0].startswith("https://"), ok)
        print("link click opened:", opened[:1])
    finally:
        screens_home.open_url = original_open

    # ------------------------------------------------------------------ nodes
    app.show(screens_home.NodeScreen)
    pump(app, 0.6)
    labels = texts(app.screen)
    from wolfgame.nodes import BUILTIN_NODES

    ok = check("L14", BUILTIN_NODES[0]["name"] in labels, ok)
    print("node list shows builtin:", BUILTIN_NODES[0]["name"] in labels)

    # select the second builtin node
    target = BUILTIN_NODES[1]["name"]
    app.screen._select(BUILTIN_NODES[1])
    pump(app, 0.4)
    ok = check("L15", app.store.mesh_node == target, ok)
    ok = check("L16", app.t("nodes.in_use") in texts(app.screen), ok)
    print("selected node:", app.store.mesh_node)

    # add a custom node
    app.screen.host_entry.insert(0, "10.1.2.3")
    app.screen.port_entry.delete(0, "end")
    app.screen.port_entry.insert(0, "11010")
    app.screen.name_entry.insert(0, "自建节点")
    app.screen._add()
    pump(app, 0.5)
    custom = app.store.mesh_nodes
    ok = check("L17", len(custom) == 1 and custom[0]["host"] == "10.1.2.3", ok)
    print("custom nodes:", custom)
    ok = check("L18", "自建节点" in texts(app.screen), ok)

    # invalid input is rejected
    app.screen.host_entry.insert(0, "bad host/#")
    app.screen._add()
    pump(app, 0.3)
    ok = check("L19", app.screen.err.cget("text") == app.t("nodes.err"), ok)
    ok = check("L20", len(app.store.mesh_nodes) == 1, ok)
    print("invalid node rejected:", ascii(app.screen.err.cget("text")))

    # delete it again
    app.screen._delete(custom[0])
    pump(app, 0.4)
    ok = check("L21", app.store.mesh_nodes == [], ok)
    print("after delete:", app.store.mesh_nodes)

    print("RESULT:", "PASS" if ok else "FAIL", "| failures:", FAILS)
    pump(app, 0.2)
    app.destroy()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
