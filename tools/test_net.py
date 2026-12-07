"""End-to-end test: room server + N socket clients play a full match."""

from __future__ import annotations

import random
import sys
import threading
import time

sys.path.insert(0, ".")

from wolfgame.client import RoomClient  # noqa: E402
from wolfgame.server import RoomServer  # noqa: E402

SEATS = 6
RNG = random.Random(7)


def main():
    server = RoomServer("Host", SEATS, 2, 2, port_mapping=False)
    code = server.start()
    print("room", code, server.port, "voice", server.voice_port)
    clients = []
    for i in range(SEATS):
        c = RoomClient("127.0.0.1", server.port, f"Bot{i + 1}")
        c.connect()
        clients.append(c)
        time.sleep(0.05)

    states: dict[int, dict] = {}
    rooms = {}
    ended = threading.Event()
    results = {}

    deadline = time.time() + 20
    while time.time() < deadline:
        for idx, c in enumerate(clients):
            while True:
                try:
                    ev = c.events.get_nowait()
                except Exception:
                    break
                op = ev.get("op")
                if op == "room":
                    rooms[idx] = ev
                elif op == "state":
                    states[idx] = ev["snap"]
                elif op == "game_started":
                    print(f"client {idx} game started")
                elif op == "ended":
                    results[idx] = ev["results"]
                    ended.set()
                elif op == "error":
                    print(f"client {idx} error {ev}")
        if len(rooms) == SEATS and all(r.get("can_start") for r in rooms.values()):
            clients[0].start_game()
            print("start sent")
            break
        time.sleep(0.1)

    start = time.time()
    while time.time() < start + 180 and len(results) < SEATS:
        for idx, c in enumerate(clients):
            while True:
                try:
                    ev = c.events.get_nowait()
                except Exception:
                    break
                op = ev.get("op")
                if op == "state":
                    snap = ev["snap"]
                    states[idx] = snap
                    act = snap.get("action")
                    if act:
                        kind = act["kind"]
                        targets = act.get("targets") or []
                        if kind == "witch":
                            c.action({"type": "witch", "heal": False, "poison": None})
                        elif kind == "vote":
                            c.action({"type": "vote", "target": RNG.choice(targets) if targets else None})
                        else:
                            c.action({"type": kind, "target": RNG.choice(targets) if targets else None})
                    elif snap.get("phase") == "discussion" and snap.get("speaker") == snap.get("seat"):
                        c.action({"type": "end_speak"})
                elif op == "ended":
                    results[idx] = ev["results"]
                elif op == "error":
                    print(f"client {idx} error {ev}")
        time.sleep(0.1)

    ok = len(results) == SEATS
    print("clients with results:", len(results))
    if ok:
        sample = next(iter(results.values()))
        print("winner:", sample["winner"], "mvp:", sample["mvp"], "rows:", len(sample["rows"]))
        for row in sample["rows"][:3]:
            print("  ", row)
    for c in clients:
        c.leave()
    server.stop()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
