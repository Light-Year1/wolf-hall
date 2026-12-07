"""Rule-level unit tests with forced role assignments."""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

from wolfgame.engine import Game  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def step(self, dt=1.0):
        self.t += dt


PLAN_12 = {
    1: "wolf", 2: "wolf", 3: "wolf",
    4: "seer", 5: "witch", 6: "guard", 7: "hunter",
    8: "villager", 9: "villager", 10: "villager", 11: "idiot", 12: "villager",
}


def make(plan=None, n=12):
    plan = plan or PLAN_12
    clock = Clock()
    names = [f"P{i}" for i in range(1, n + 1)]
    g = Game(
        names,
        3,
        4,
        clock=clock,
        timings={"night": 30, "dawn": 4, "discussion": 30, "vote": 30, "last_words": 30, "hunter": 30},
    )
    g.start(forced_roles=dict(list(plan.items())[:n]))
    return g, clock


def to_dawn(g, guard_target=None, wolf_target=None, heal=False, poison=None):
    """Play the night steps with given choices."""
    assert g.step["t"] == "guard"
    if guard_target is not None:
        g.handle(6, {"type": "guard", "target": guard_target})
    else:
        g.handle(6, {"type": "guard", "target": None})
    assert g.step["t"] == "wolf", g.step
    for w in (1, 2, 3):
        g.handle(w, {"type": "wolf", "target": wolf_target})
    assert g.step["t"] == "witch", g.step
    g.handle(5, {"type": "witch", "heal": heal, "poison": poison})
    assert g.step["t"] == "seer", g.step
    g.handle(4, {"type": "seer", "target": 8})
    assert g.step["t"] == "dawn", g.step


def test_double_save_kills():
    g, clock = make()
    to_dawn(g, guard_target=9, wolf_target=9, heal=True)
    assert not g.players[9].alive, "同守同救 should still die"
    print("ok double save")


def test_guard_saves():
    g, clock = make()
    to_dawn(g, guard_target=9, wolf_target=9)
    assert g.players[9].alive
    assert g.players[6].guard_saves == 1
    print("ok guard save")


def test_witch_saves():
    g, clock = make()
    to_dawn(g, guard_target=10, wolf_target=9, heal=True)
    assert g.players[9].alive
    assert g.players[5].saves == 1
    print("ok witch save")


def test_poisoned_hunter_cannot_shoot():
    g, clock = make()
    to_dawn(g, guard_target=10, wolf_target=8, poison=7)
    clock.step(5)
    g.tick()  # dawn -> last words
    types = []
    for _ in range(5):
        types.append(g.step["t"])
        if g.step["t"] == "last_words":
            g.advance()
        else:
            break
    assert "hunter" not in types, types
    print("ok poisoned hunter silent")


def test_dead_hunter_shoots():
    g, clock = make()
    to_dawn(g, guard_target=10, wolf_target=7, heal=False)
    clock.step(5)
    g.tick()
    assert g.step["t"] == "hunter", g.step
    g.handle(7, {"type": "hunter", "target": 1})
    assert not g.players[1].alive
    print("ok hunter shot")


def reach_vote(g, clock):
    for _ in range(200):
        t = g.step["t"]
        if t == "vote":
            return
        if t == "discussion":
            g.handle(g.step["order"][g.step["idx"]], {"type": "end_speak"})
        elif t == "hunter":
            g.handle(g.step["seat"], {"type": "hunter", "target": None})
        elif t == "end":
            return
        else:
            clock.step(60)
            g.tick()
    raise AssertionError(f"never reached vote: {g.step}")


def test_idiot_survives_exile():
    g, clock = make()
    to_dawn(g, guard_target=10, wolf_target=8)
    reach_vote(g, clock)
    assert g.step["t"] == "vote", g.step
    for s in g.alive_seats():
        if s != 11:
            g.handle(s, {"type": "vote", "target": 11})
    # everyone but 11 votes 11 -> all voted? 11 still needs to vote
    if g.step["t"] == "vote":
        g.handle(11, {"type": "vote", "target": 1})
    assert g.players[11].alive
    assert g.players[11].idiot_revealed
    assert not g.players[11].can_vote
    print("ok idiot reveal")


def test_guard_cannot_repeat():
    g, clock = make()
    to_dawn(g, guard_target=9, wolf_target=12, heal=False)
    reach_vote(g, clock)
    assert g.step["t"] == "vote", g.step
    for s in list(g.alive_seats()):
        if g.step["t"] != "vote":
            break
        g.handle(s, {"type": "vote", "target": None})
    clock.step(5)
    g.tick()  # vote resolves -> next night
    assert g.step["t"] == "guard", g.step
    err = g.handle(6, {"type": "guard", "target": 9})
    assert err == "game.guard_rule", err
    g.handle(6, {"type": "guard", "target": 10})
    print("ok guard repeat blocked")


if __name__ == "__main__":
    test_double_save_kills()
    test_guard_saves()
    test_witch_saves()
    test_poisoned_hunter_cannot_shoot()
    test_dead_hunter_shoots()
    test_idiot_survives_exile()
    test_guard_cannot_repeat()
    print("all rule tests passed")
