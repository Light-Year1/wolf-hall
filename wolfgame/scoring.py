"""End-of-match scoring: five dimensions, 100 points total."""

from __future__ import annotations

from .config import side_of

DIMENSIONS = ["win", "skill", "vote", "survive", "join"]
MAX = {"win": 40.0, "skill": 30.0, "vote": 15.0, "survive": 10.0, "join": 5.0}


def _clamp(v: float, hi: float) -> float:
    return max(0.0, min(hi, v))


def _skill(p, game) -> float:
    role = p.role
    if role == "seer":
        if not p.checks:
            return 8.0 if p.alive else 4.0
        hits = sum(1 for c in p.checks if c["result"] == "wolf")
        return _clamp(hits / len(p.checks) * 30.0 + len(p.checks) * 1.5, 30.0)
    if role == "witch":
        score = p.saves * 12.0 + p.poison_wolf * 16.0
        return _clamp(score, 30.0)
    if role == "hunter":
        if p.shots:
            return 30.0 if p.shot_wolf else 10.0
        return 12.0 if p.alive else 6.0
    if role == "guard":
        return _clamp(p.guard_saves * 15.0 + (8.0 if p.alive else 0.0), 30.0)
    if role == "idiot":
        base = 12.0 if p.idiot_revealed else (6.0 if p.alive else 4.0)
        return base + min(10.0, p.votes_hit_wolf * 4.0)
    if role == "knight":
        if p.kills:
            return 30.0
        return 12.0 if p.alive else 5.0
    if role == "white_wolf_king":
        score = p.kills * 10.0 + (8.0 if p.alive else 0.0) + min(8.0, p.votes_hit_wolf * 2.0)
        return _clamp(score, 30.0)
    if role == "cupid":
        partner_alive = any(game.players.get(s) and game.players[s].alive for s in p.lovers)
        return _clamp(8.0 + (10.0 if partner_alive else 0.0) + (10.0 if p.alive else 0.0), 30.0)
    if role == "gravekeeper":
        return 18.0 if p.alive else (10.0 if p.death_round > 1 else 6.0)
    if role == "wolf":
        score = p.kills * 10.0 + (8.0 if p.alive else 0.0) + min(8.0, p.votes_hit_wolf * 2.0)
        return _clamp(score, 30.0)
    # villager
    score = 6.0 + min(12.0, p.votes_hit_wolf * 6.0)
    if p.alive:
        score += 6.0
    return _clamp(score, 30.0)


def score_match(game) -> dict:
    total_rounds = max(1, game.round_no)
    rows = []
    everyone = list(game.players.values())
    for p in everyone:
        if game.winner == "lovers":
            win = game.lover_of(p.seat) is not None
        else:
            win = side_of(p.role) == game.winner
        dims = {}
        dims["win"] = MAX["win"] if win else 0.0
        dims["skill"] = round(_skill(p, game), 1)
        if p.votes_cast:
            dims["vote"] = round(_clamp(p.votes_hit_wolf / p.votes_cast * MAX["vote"], MAX["vote"]), 1)
        else:
            dims["vote"] = 4.0 if p.alive else 2.0
        if p.alive:
            dims["survive"] = MAX["survive"]
        else:
            dims["survive"] = round(_clamp(p.death_round / total_rounds, 1.0) * 6.0, 1)
        engaged = p.chats + p.votes_cast
        dims["join"] = 5.0 if engaged >= 5 else (4.0 if engaged >= 2 else (2.5 if engaged >= 1 else 1.0))
        total = round(sum(dims.values()), 1)
        rows.append(
            {
                "seat": p.seat,
                "name": p.name,
                "role": p.role,
                "side": side_of(p.role),
                "alive": p.alive,
                "win": win,
                "score": total,
                "dims": dims,
            }
        )
    winners = [r for r in rows if r["win"]]
    pool = winners or rows
    mvp = max(pool, key=lambda r: r["score"])["seat"] if pool else None
    return {
        "winner": game.winner,
        "mvp": mvp,
        "rounds": game.round_no,
        "rows": sorted(rows, key=lambda r: (-r["score"], r["seat"])),
    }
