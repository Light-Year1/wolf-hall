"""Headless engine simulation: random bots play many games to shake out rule bugs."""

from __future__ import annotations

import random
import sys
import time
from collections import Counter

sys.path.insert(0, ".")

from wolfgame.engine import Game  # noqa: E402


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def step(self, dt=0.5):
        self.t += dt


def bot(game, seat, snap, rng):
    act = snap.get("action")
    if not act:
        return None
    kind = act["kind"]
    if kind in ("guard", "wolf", "seer", "hunter"):
        targets = act.get("targets") or []
        if not targets:
            return {"type": kind, "target": None}
        if kind == "wolf":
            # prefer non-wolves, which the engine already filtered
            return {"type": "wolf", "target": rng.choice(targets)}
        if kind == "guard":
            return {"type": "guard", "target": rng.choice(targets)}
        if kind == "seer":
            return {"type": "seer", "target": rng.choice(targets)}
        return {"type": "hunter", "target": rng.choice(targets)}
    if kind == "witch":
        victim = act.get("victim")
        if victim is not None and act.get("heal_left", 0) > 0 and rng.random() < 0.7:
            return {"type": "witch", "heal": True, "poison": None}
        return {"type": "witch", "heal": False, "poison": None}
    if kind == "cupid":
        targets = list(act.get("targets") or [])
        if len(targets) >= 2:
            return {"type": "cupid", "lovers": rng.sample(targets, 2)}
        return {"type": "cupid", "lovers": []}
    if kind == "gravekeeper":
        return {"type": "gravekeeper"}
    if kind in ("knight", "wwk"):
        targets = act.get("targets") or []
        if not targets or rng.random() < 0.3:
            return None
        return {"type": kind, "target": rng.choice(targets)}
    if kind == "vote":
        targets = act.get("targets") or []
        return {"type": "vote", "target": rng.choice(targets) if targets else None}
    return None


def play(n_players, wolves, gods, seed, verbose=False):
    rng = random.Random(seed)
    clock = FakeClock()
    names = [f"P{i}" for i in range(1, n_players + 1)]
    game = Game(
        names,
        wolves,
        gods,
        clock=clock,
        timings={"night": 5, "dawn": 1, "discussion": 2, "vote": 3, "last_words": 2, "hunter": 2},
        rng=rng,
    )
    game.start()
    guard = 0
    while not game.over and guard < 4000:
        guard += 1
        snap = None
        for seat in list(game.players):
            snap = game.snapshot(seat)
            if snap.get("action"):
                a = bot(game, seat, snap, rng)
                if a:
                    game.handle(seat, a)
            if game.over:
                break
        if game.over:
            break
        snap = game.snapshot(1)
        if snap.get("speaker") is not None:
            sp = snap["speaker"]
            game.handle(sp, {"type": "end_speak"})
        clock.step(0.6)
        game.tick()
        if verbose and guard % 20 == 0:
            print(guard, game.step, game.round_no, game.over)
    return game, guard


def main():
    results = Counter()
    fails = 0
    for seed in range(300):
        n = random.Random(seed).choice([4, 5, 6, 8, 9, 10, 12, 15])
        wolves = max(1, n // 4)
        gods = min(5, max(0, n - wolves - 1))
        if n - wolves - gods < 0:
            gods = n - wolves
        try:
            game, guard = play(n, wolves, gods, seed)
        except Exception as exc:  # noqa: BLE001
            fails += 1
            print(f"seed {seed} n={n} w={wolves} g={gods} CRASH {type(exc).__name__}: {exc}")
            import traceback

            traceback.print_exc()
            if fails > 3:
                break
            continue
        if not game.over:
            fails += 1
            print(f"seed {seed} n={n} w={wolves} g={gods} DID NOT FINISH step={game.step} round={game.round_no}")
            continue
        results[game.winner] += 1
        assert game.results and len(game.results["rows"]) == n, "bad results"
        for row in game.results["rows"]:
            assert 0 <= row["score"] <= 100, row
    print("winners:", dict(results), "fails:", fails)


if __name__ == "__main__":
    main()
