"""Entry point for Wolf Hall (狼人酒馆)."""

from __future__ import annotations

import os
import sys
import traceback


def _enable_dpi_awareness():
    if os.name != "nt":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:  # noqa: BLE001
        pass


def _selftest(path: str) -> int:
    """Headless smoke test used by the packaging pipeline."""
    import json
    import time

    result = {"ok": False}
    try:
        from wolfgame.client import RoomClient
        from wolfgame.server import RoomServer

        server = RoomServer("selftest", 4, 1, 2)
        code = server.start()
        client = RoomClient("127.0.0.1", server.port, "selftest")
        client.connect()
        deadline = time.time() + 8
        welcome = None
        while time.time() < deadline and welcome is None:
            try:
                ev = client.events.get(timeout=0.2)
            except Exception:
                continue
            if ev.get("op") == "welcome":
                welcome = ev
        audio = False
        try:
            import sounddevice  # noqa: F401

            audio = True
        except Exception:  # noqa: BLE001
            pass
        result = {
            "ok": bool(welcome),
            "code": code,
            "port": server.port,
            "voice_port": server.voice_port,
            "seat": (welcome or {}).get("seat"),
            "sounddevice": audio,
        }
        client.leave()
        server.stop()
    except Exception as exc:  # noqa: BLE001
        result["error"] = repr(exc)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False)
    except OSError:
        pass
    return 0 if result.get("ok") else 1


def _mesh_selftest(path: str) -> int:
    """Headless check that the bundled EasyTier can start and join a node."""
    import json

    from wolfgame import mesh, mesh_code

    result = {
        "available": mesh.mesh_available(),
        "binary": str(mesh.binary_path() or ""),
        "frozen": bool(getattr(sys, "frozen", False)),
    }
    runner = None
    try:
        info = mesh_code.from_port(34567)
        runner = mesh.MeshRunner(info, "host", "tcp://225284.xyz:11010", ports=[34567])
        result["start"] = runner.start()
        result["ready"] = runner.wait_ready(30) if result["start"] else False
        result["state"] = runner.state
        result["error"] = runner.error
    except Exception as exc:  # noqa: BLE001
        result["error"] = repr(exc)
    finally:
        if runner is not None:
            runner.stop()
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False)
    except OSError:
        pass
    return 0 if result.get("ready") else 1


def main():
    if "--mesh-selftest" in sys.argv:
        idx = sys.argv.index("--mesh-selftest")
        out = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else "mesh_selftest.json"
        raise SystemExit(_mesh_selftest(out))
    if "--selftest" in sys.argv:
        idx = sys.argv.index("--selftest")
        out = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else "selftest.json"
        raise SystemExit(_selftest(out))
    _enable_dpi_awareness()
    try:
        from wolfgame.ui.app import App

        app = App()
        app.mainloop()
    except Exception:  # noqa: BLE001
        details = traceback.format_exc()
        try:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Wolf Hall", details[-2500:])
            root.destroy()
        except Exception:  # noqa: BLE001
            sys.stderr.write(details)


if __name__ == "__main__":
    main()
