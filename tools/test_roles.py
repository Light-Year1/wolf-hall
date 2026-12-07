"""Rule tests for the 0.0.5.1 roles: knight, white wolf king, cupid, gravekeeper."""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

from wolfgame.config import NIGHT_ORDER, is_wolf  # noqa: E402
from wolfgame.engine import Game  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def step(self, dt=1.0):
        self.t += dt


def make(plan, n=None):
    n = n or len(plan)
    clock = Clock()
    names = [f"P{i}" for i in range(1, n + 1)]
    g = Game(
        names,
        1,
        1,
        clock=clock,
        timings={"night": 30, "dawn": 4, "discussion": 30, "vote": 30, "last_words": 30, "hunter": 30},
    )
    g.start(forced_roles=dict(plan))
    return g, clock


def role_seat(g, role):
    for p in g.players.values():
        if p.role == role and p.alive:
            return p.seat
    return None


def first_alive(g, exclude=()):
    for seat in sorted(g.players):
        if g.players[seat].alive and seat not in exclude:
            return seat
    return None


def play_night(g, wolf_target=None, seer_target=None, lovers=None):
    """Drive every night step explicitly, then land on the day discussion."""
    while (g.step or {}).get("t") in NIGHT_ORDER:
        t = g.step["t"]
        seat = role_seat(g, t)
        if seat is None:
            g.advance()
            continue
        if t == "cupid":
            g.handle(seat, {"type": "cupid", "lovers": list(lovers or [])})
        elif t == "guard":
            g.handle(seat, {"type": "guard", "target": None})
        elif t == "wolf":
            for w in [p.seat for p in g.players.values() if is_wolf(p.role) and p.alive]:
                g.handle(w, {"type": "wolf", "target": wolf_target})
        elif t == "witch":
            g.handle(seat, {"type": "witch", "heal": False, "poison": None})
        elif t == "seer":
            target = seer_target or first_alive(g, exclude=(seat,))
            g.handle(seat, {"type": "seer", "target": target})
        elif t == "gravekeeper":
            g.handle(seat, {"type": "gravekeeper"})
    g.advance()  # dawn -> queue
    guard = 0
    while not g.over and (g.step or {}).get("t") in ("last_words", "hunter"):
        g.advance()
        guard += 1
        assert guard < 20
    return g.step


def to_vote(g):
    guard = 0
    while not g.over and (g.step or {}).get("t") in ("discussion", "last_words", "exile_words", "hunter"):
        step = g.step
        if step["t"] == "discussion":
            sp = g._speaker()
            g.handle(sp, {"type": "end_speak"})
        else:
            g.advance()
        guard += 1
        assert guard < 80, step
    return g.step


def vote_all(g, target):
    for p in list(g.players.values()):
        if p.alive and p.can_vote:
            g.handle(p.seat, {"type": "vote", "target": None if p.seat == target else target})
    guard = 0
    while not g.over and (g.step or {}).get("t") in ("exile_words", "last_words", "hunter"):
        g.advance()
        guard += 1
        assert guard < 20


# ------------------------------------------------------------------ tests
def test_white_wolf_king_assigned():
    g = Game([f"P{i}" for i in range(1, 13)], 3, 4, rng=None)
    g.start()
    wolves = [p.role for p in g.players.values() if is_wolf(p.role)]
    assert wolves.count("white_wolf_king") == 1, wolves
    assert wolves.count("wolf") == 2, wolves
    print("ok white wolf king assigned with 3 wolves")


def test_knight_duel_hit():
    plan = {1: "knight", 2: "wolf", 3: "seer", 4: "villager", 5: "villager", 6: "villager"}
    g, _ = make(plan)
    play_night(g, wolf_target=6)
    assert g.step["t"] == "discussion", g.step
    g.handle(1, {"type": "knight", "target": 2})
    assert not g.players[2].alive, "knight should kill the wolf"
    assert g.players[1].alive, "knight survives a hit"
    assert g.players[1].kills == 1
    # a second duel is refused
    assert g.handle(1, {"type": "knight", "target": 3}) == "err.generic"
    print("ok knight duel hits a wolf")


def test_knight_duel_miss():
    plan = {1: "knight", 2: "wolf", 3: "seer", 4: "villager", 5: "villager", 6: "villager"}
    g, _ = make(plan)
    play_night(g, wolf_target=6)
    g.handle(1, {"type": "knight", "target": 4})
    assert not g.players[1].alive, "knight dies on a miss"
    assert g.players[4].alive
    print("ok knight duel on a good player kills the knight")


def test_white_wolf_king_detonates():
    plan = {1: "white_wolf_king", 2: "wolf", 3: "seer", 4: "villager", 5: "villager", 6: "villager"}
    g, _ = make(plan)
    play_night(g, wolf_target=6)
    # the white wolf king sees itself as a wolf teammate holder
    assert g.snapshot(1)["teammates"] == [2]
    g.handle(1, {"type": "wwk", "target": 3})
    assert not g.players[1].alive and not g.players[3].alive
    assert g.handle(2, {"type": "wwk", "target": 4}) == "err.generic"
    print("ok white wolf king self-destructs and takes a target")


def test_lovers_die_together():
    plan = {
        1: "cupid", 2: "wolf", 3: "seer", 4: "villager",
        5: "villager", 6: "villager", 7: "villager", 8: "villager",
    }
    g, _ = make(plan)
    play_night(g, wolf_target=4, lovers=(3, 4))
    assert not g.players[4].alive, "wolf kill"
    assert not g.players[3].alive, "lover dies of grief"
    assert 3 in g.dead_tonight and 4 in g.dead_tonight
    assert g.players[3].death_cause == "grief"
    print("ok lovers die together")


def test_lovers_win_alone():
    plan = {1: "cupid", 2: "wolf", 3: "villager", 4: "seer", 5: "villager"}
    g, _ = make(plan)
    play_night(g, wolf_target=5, lovers=(2, 3))
    g.players[4].alive = False
    g.players[1].alive = False
    assert g._check_end()
    assert g.winner == "lovers", g.winner
    assert [r["seat"] for r in g.results["rows"] if r["win"]] == [2, 3]
    print("ok cross-camp lovers win when only they remain")


def test_gravekeeper_reads_the_grave():
    plan = {
        1: "gravekeeper", 2: "wolf", 3: "wolf", 4: "seer",
        5: "villager", 6: "villager", 7: "villager", 8: "villager", 9: "villager",
    }
    g, _ = make(plan)
    play_night(g, wolf_target=6)
    assert g.step["t"] == "discussion", g.step
    to_vote(g)
    vote_all(g, 2)  # exile the wolf
    assert g.last_exile == {"seat": 2, "wolf": True}
    # next night the gravekeeper learns it
    guard = 0
    while not g.over and (g.step or {}).get("t") != "gravekeeper":
        t = g.step["t"]
        if t == "wolf":
            for w in [p.seat for p in g.players.values() if is_wolf(p.role) and p.alive]:
                g.handle(w, {"type": "wolf", "target": 5})
        elif t == "seer":
            seat = role_seat(g, "seer")
            g.handle(seat, {"type": "seer", "target": first_alive(g, exclude=(seat,))})
        else:
            g.advance()
        guard += 1
        assert guard < 40
    assert g.step["t"] == "gravekeeper", g.step
    g.handle(1, {"type": "gravekeeper"})
    assert g.grave_info is True
    snap = g.snapshot(1)
    assert snap.get("grave") is True
    print("ok gravekeeper learns the last exile was a wolf")


def test_no_cupid_after_night_one():
    plan = {1: "cupid", 2: "wolf", 3: "seer", 4: "villager", 5: "villager", 6: "villager"}
    g, _ = make(plan)
    play_night(g, wolf_target=5, lovers=(3, 4))
    to_vote(g)
    vote_all(g, 6)
    guard = 0
    while not g.over and g.round_no == 1:
        g.advance()
        guard += 1
        assert guard < 40
    # round 2 never queues cupid again
    assert g.step["t"] != "cupid", g.step
    print("ok cupid only acts on the first night")


def main():
    tests = [
        test_white_wolf_king_assigned,
        test_knight_duel_hit,
        test_knight_duel_miss,
        test_white_wolf_king_detonates,
        test_lovers_die_together,
        test_lovers_win_alone,
        test_gravekeeper_reads_the_grave,
        test_no_cupid_after_night_one,
    ]
    for fn in tests:
        fn()
    print("all new-role tests passed")


if __name__ == "__main__":
    main()
