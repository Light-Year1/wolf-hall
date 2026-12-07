"""Room setup must never let the wolves outnumber the good side."""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

from wolfgame.config import max_wolves  # noqa: E402
from wolfgame.engine import Game  # noqa: E402
from wolfgame.server import RoomServer  # noqa: E402


def test_max_wolves_table():
    expected = {4: 1, 5: 2, 6: 2, 7: 3, 8: 3, 9: 4, 10: 4, 11: 5, 12: 5, 15: 7}
    for players, cap in expected.items():
        got = max_wolves(players)
        assert got == cap, (players, got, cap)
        assert got < players - got, "wolves must stay below the good side"
    print("ok max_wolves table", {p: max_wolves(p) for p in (4, 8, 12, 15)})


def test_normalize_clamps_wolves():
    for players in range(4, 16):
        cfg = RoomServer._normalize_config(players, players - 1, 1)
        assert cfg["wolves"] <= max_wolves(players), cfg
        assert cfg["wolves"] < players - cfg["wolves"], cfg
        assert cfg["gods"] >= 1, cfg
        assert cfg["villagers"] == players - cfg["wolves"] - cfg["gods"]
    # a sane setup is left untouched
    cfg = RoomServer._normalize_config(8, 2, 2)
    assert (cfg["wolves"], cfg["gods"], cfg["villagers"]) == (2, 2, 4), cfg
    print("ok room config clamp", RoomServer._normalize_config(8, 7, 1))


def test_engine_guards_setup():
    g = Game([f"P{i}" for i in range(1, 9)], 7, 4)
    g.start()
    wolves = [p for p in g.players.values() if p.side == "wolf"]
    good = [p for p in g.players.values() if p.side == "good"]
    assert len(wolves) <= max_wolves(8), len(wolves)
    assert len(good) > len(wolves), (len(good), len(wolves))
    assert not g.over, "the good side must not lose before the first dawn"
    print("ok engine guard", len(wolves), "wolves vs", len(good), "good")


def test_minimal_setups_can_play():
    for players, wolves, gods in ((4, 1, 1), (5, 2, 1), (6, 2, 2), (15, 7, 5)):
        g = Game([f"P{i}" for i in range(1, players + 1)], wolves, gods)
        g.start()
        assert not g.over, (players, wolves, gods)
        assert sum(1 for p in g.players.values() if p.side == "good") > sum(
            1 for p in g.players.values() if p.side == "wolf"
        )
    print("ok edge setups start playable")


def main():
    for fn in (test_max_wolves_table, test_normalize_clamps_wolves, test_engine_guards_setup,
               test_minimal_setups_can_play):
        fn()
    print("all setup tests passed")


if __name__ == "__main__":
    main()
