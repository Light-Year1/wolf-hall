"""Authoritative Werewolf rules engine.

The host process owns one :class:`Game`.  Clients never receive more than the
information their own seat is allowed to know.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from .config import GOD_POOL, NIGHT_ORDER, is_god, is_wolf, max_wolves, side_of

# One minute per deciding step.  "dawn" is only a transition and "end" has no
# timer, so those keep their own values.
PHASE_LIMIT = 60.0

DEFAULT_TIMINGS = {
    "night": PHASE_LIMIT,
    "dawn": 4.0,
    "discussion": PHASE_LIMIT,
    "vote": PHASE_LIMIT,
    "last_words": PHASE_LIMIT,
    "hunter": PHASE_LIMIT,
    "end": 0.0,
}


@dataclass
class Player:
    seat: int
    name: str
    role: str = "villager"
    alive: bool = True
    connected: bool = True
    is_host: bool = False
    # role state -----------------------------------------------------
    heal_left: int = 1
    poison_left: int = 1
    antedote_used: int = 0
    poison_used: int = 0
    guard_last: int | None = None
    guard_saves: int = 0
    idiot_revealed: bool = False
    can_vote: bool = True
    duel_used: bool = False
    bomb_used: bool = False
    lovers: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    killed_night: bool = False
    # stats ----------------------------------------------------------
    chats: int = 0
    votes_cast: int = 0
    votes_hit_wolf: int = 0
    death_cause: str | None = None
    death_round: int = 0
    shots: int = 0
    shot_wolf: int = 0
    kills: int = 0
    saves: int = 0
    poison_wolf: int = 0

    @property
    def side(self) -> str:
        return side_of(self.role)


class Game:
    """A single match.  All methods are called from the server thread."""

    def __init__(
        self,
        names: list[str],
        n_wolves: int,
        n_gods: int,
        clock=time.monotonic,
        timings: dict | None = None,
        rng: random.Random | None = None,
        host_seat: int = 1,
    ):
        self.clock = clock
        self.rng = rng or random.Random()
        self.timings = dict(DEFAULT_TIMINGS)
        if timings:
            self.timings.update(timings)
        self.names = names
        self.n_wolves = n_wolves
        self.n_gods = n_gods
        self.n_players = len(names)
        self.host_seat = host_seat

        self.players: dict[int, Player] = {}
        for i, name in enumerate(names, start=1):
            self.players[i] = Player(seat=i, name=name)
        self.players[host_seat].is_host = True

        self.round_no = 0
        self.step: dict | None = None
        self.step_started = 0.0
        self.deadline = 0.0
        self.acted: set[int] = set()
        self.queue: list[dict] = []
        self.over = False
        self.winner: str | None = None
        self.started = False
        self.version = 0
        self.log: list[dict] = []
        self.night: dict = self._fresh_night()
        self.vote_result: dict | None = None
        self.dead_tonight: list[int] = []
        self.mvp: int | None = None
        self.results: dict | None = None
        self.votes: dict[int, int | None] = {}
        self.vote_counts: dict[int, int] = {}
        self._guard_choice: dict[int, int | None] = {}
        self._hunter_shot: int | None = None
        self.timeline: list[dict] = []
        self.last_exile: dict | None = None
        self.grave_info: bool | None = None

    # ------------------------------------------------------------ replay
    def _rp(self, kind: str, **data) -> None:
        """Append one structured replay event (seats only, no localised text)."""
        if len(self.timeline) >= 600:
            return
        event = {"kind": kind, "round": self.round_no}
        event.update(data)
        self.timeline.append(event)

    def add_chat_event(self, seat: int, name: str, text: str, channel: str) -> None:
        if not self.started or self.over:
            return
        text = (text or "").strip()[:200]
        if not text:
            return
        self._rp("chat", seat=seat, name=name, text=text, channel=channel)

    def replay_payload(self) -> dict:
        return {
            "version": 1,
            "created": time.time(),
            "config": {
                "players": self.n_players,
                "wolves": self.n_wolves,
                "gods": self.n_gods,
            },
            "winner": self.winner,
            "rounds": self.round_no,
            "players": [
                {"seat": p.seat, "name": p.name, "role": p.role}
                for p in sorted(self.players.values(), key=lambda x: x.seat)
            ],
            "events": list(self.timeline),
        }

    # ------------------------------------------------------------ helpers
    def _fresh_night(self) -> dict:
        return {
            "guard": None,
            "wolf_target": None,
            "wolf_votes": {},
            "heal_target": None,
            "poison_target": None,
            "healed": False,
            "guarded": False,
            "cupid": None,
            "lovers": [],
        }

    def alive(self) -> list[Player]:
        return [p for p in self.players.values() if p.alive]

    def alive_seats(self) -> list[int]:
        return [p.seat for p in self.players.values() if p.alive]

    def role_holders(self, role: str, alive_only: bool = True) -> list[Player]:
        return [
            p
            for p in self.players.values()
            if p.role == role and (p.alive or not alive_only)
        ]

    def wolf_holders(self, alive_only: bool = True) -> list[Player]:
        """Every wolf-camp role (plain wolves and the White Wolf King)."""
        return [
            p
            for p in self.players.values()
            if is_wolf(p.role) and (p.alive or not alive_only)
        ]

    def lover_of(self, seat: int) -> int | None:
        p = self.players.get(seat)
        if not p or not p.lovers:
            return None
        for other in p.lovers:
            if other != seat:
                return other
        return None

    def by_role(self, role: str) -> Player | None:
        holders = self.role_holders(role)
        return holders[0] if holders else None

    def touch(self):
        self.version += 1

    def add_log(self, key: str, **args):
        self.log.append({"k": key, "a": args, "ts": time.time()})
        if len(self.log) > 200:
            del self.log[:100]
        self.touch()

    def announce(self, key: str, **args):
        """Log entry that is also part of the public event feed."""
        self.add_log(key, **args)

    def remaining(self) -> float:
        return max(0.0, self.deadline - self.clock())

    # ------------------------------------------------------------ setup
    def start(self, forced_roles: dict[int, str] | None = None):
        if forced_roles:
            for seat, role in forced_roles.items():
                self.players[seat].role = role
            self.n_wolves = sum(1 for p in self.players.values() if is_wolf(p.role))
        else:
            # A match always needs at least one god, and the Seer is mandatory.
            # Wolves are capped so the good camp always outnumbers them — a
            # setup with wolves >= good would end the match on the first dawn.
            self.n_wolves = max(1, min(int(self.n_wolves), max_wolves(self.n_players)))
            max_gods = max(1, self.n_players - self.n_wolves)
            self.n_gods = max(1, min(len(GOD_POOL), max_gods, int(self.n_gods or 1)))
            seats = list(self.players.keys())
            self.rng.shuffle(seats)
            wolf_seats = seats[: self.n_wolves]
            god_seats = seats[self.n_wolves : self.n_wolves + self.n_gods]
            god_roles = GOD_POOL[: self.n_gods]
            if "seer" not in god_roles:
                god_roles = ["seer"] + god_roles[1:]
            for idx, seat in enumerate(wolf_seats):
                # Three or more wolves: the first one is the White Wolf King.
                self.players[seat].role = "white_wolf_king" if idx == 0 and self.n_wolves >= 3 else "wolf"
            for seat, role in zip(god_seats, god_roles):
                self.players[seat].role = role
        self.started = True
        self._begin_night()

    # ------------------------------------------------------------ steps
    def _enter(self, step: dict):
        self.step = step
        self.step_started = self.clock()
        self.acted = set()
        t = step["t"]
        self.deadline = self.step_started + self.timings.get(self._timing_key(t), 30.0)
        if t == "vote":
            self.votes = {}
            self.vote_counts = {}
        elif t == "hunter":
            self._hunter_shot = None
        self.touch()

    def _timing_key(self, t: str) -> str:
        if t in NIGHT_ORDER:
            return "night"
        return t

    def _next(self):
        if self.over:
            self.step = {"t": "end"}
            self.touch()
            return
        while self.queue:
            nxt = self.queue.pop(0)
            if self._skip(nxt):
                continue
            self._enter(nxt)
            self._on_enter(nxt)
            return
        if not self.over:
            # Defensive: a round always ends with a fresh night.
            self._begin_night()
            return
        self.step = {"t": "end"}
        self.touch()

    def _skip(self, step: dict) -> bool:
        t = step["t"]
        if t in NIGHT_ORDER:
            if t == "cupid":
                return self.round_no != 1 or not self.role_holders("cupid")
            return not self.role_holders(t)
        if t == "hunter":
            return not self.role_holders("hunter", alive_only=False)
        return False

    def _on_enter(self, step: dict):
        t = step["t"]
        if t == "dawn":
            self._resolve_dawn(step)
        elif t == "discussion":
            if not step.get("order"):
                alive = sorted(self.alive_seats())
                if not alive:
                    self._next()
                    return
                if self.dead_tonight:
                    anchor = min(self.dead_tonight)
                    after = [s for s in alive if s > anchor]
                    start = after[0] if after else alive[0]
                else:
                    start = alive[0]
                k = alive.index(start)
                step["order"] = alive[k:] + alive[:k]
                step["idx"] = 0
            order = step["order"]
            self.add_log("ev.speaking", name=self.players[order[0]].name, seat=order[0])
            self._rp("speech", seat=order[0])
        elif t == "vote":
            self.announce("ev.vote_start")
        elif t == "end":
            self._finish_game()

    def advance(self):
        """Finish the current step immediately (used by timers/actions)."""
        step = self.step
        if step is None or self.over:
            return
        t = step["t"]
        if t == "discussion":
            self._end_speaker()
            return
        if t == "dawn":
            self._queue_after_dawn()
        elif t in NIGHT_ORDER:
            self._finish_night_step(t)
        elif t == "vote":
            self._resolve_vote()
        elif t == "last_words":
            self._after_last_words()
        elif t == "hunter":
            self._finish_hunter(step)
        elif t == "exile_words":
            self._after_exile_words()
        elif t == "end":
            return

    # ------------------------------------------------------------ night
    def _begin_night(self):
        self.round_no += 1
        self.night = self._fresh_night()
        self.vote_result = None
        self.dead_tonight = []
        self._guard_choice = {}
        self._hunter_shot = None
        self.add_log("ev.night", n=self.round_no)
        self._rp("night", n=self.round_no)
        self.queue = [
            {"t": "cupid"},
            {"t": "guard"},
            {"t": "wolf"},
            {"t": "witch"},
            {"t": "seer"},
            {"t": "gravekeeper"},
            {"t": "dawn"},
        ]
        self._next()

    def _finish_night_step(self, t: str):
        if t == "guard":
            guard = self.by_role("guard")
            target = None
            if guard is not None:
                target = self._guard_choice.get(guard.seat)
            self.night["guard"] = target
            if target is not None:
                self._rp("guard", seat=guard.seat, target=target)
        elif t == "wolf":
            target = self._wolf_target()
            self.night["wolf_target"] = target
            votes = {str(k): v for k, v in self.night["wolf_votes"].items() if v is not None}
            self._rp("wolf", target=target, votes=votes)
            if target is not None:
                for seat, vote in self.night["wolf_votes"].items():
                    if vote == target and seat in self.players:
                        self.players[seat].kills += 1
        elif t == "witch":
            pass
        elif t == "seer":
            pass
        elif t == "cupid":
            targets = self.night.get("lovers") or []
            if targets:
                self._rp("cupid", lovers=list(targets))
                self.add_log("ev.cupid", a=targets[0], b=targets[1])
        elif t == "gravekeeper":
            keep = self.by_role("gravekeeper")
            if keep is not None:
                self._rp("grave", seat=keep.seat, info=self.grave_info)
        self._next()

    def _wolf_target(self) -> int | None:
        votes = self.night["wolf_votes"]
        if not votes:
            return None
        tally: dict[int, int] = {}
        for target in votes.values():
            if target is None:
                continue
            tally[target] = tally.get(target, 0) + 1
        if not tally:
            return None
        best = max(tally.values())
        top = [s for s, c in tally.items() if c == best]
        return self.rng.choice(sorted(top)) if len(top) > 1 else top[0]

    # ------------------------------------------------------------ dawn
    def _resolve_dawn(self, step: dict):
        self.dead_tonight = []
        kill = self.night["wolf_target"]
        healed = self.night["healed"]
        guarded = self.night["guard"] is not None and self.night["guard"] == kill
        if kill is not None and self.players[kill].alive:
            if guarded and healed:
                # 同守同救 -> still dies
                self._kill(kill, "wolf")
            elif guarded:
                guard = self.by_role("guard")
                if guard:
                    guard.guard_saves += 1
                self.add_log("ev.guard_saved")
            elif healed:
                witch = self.by_role("witch")
                if witch:
                    witch.saves += 1
            else:
                self._kill(kill, "wolf")
        poison = self.night["poison_target"]
        if poison is not None and self.players[poison].alive:
            if is_wolf(self.players[poison].role):
                witch = self.by_role("witch")
                if witch:
                    witch.poison_wolf += 1
            self._kill(poison, "poison")
        if self.dead_tonight:
            self.add_log("ev.deaths", seats=self.dead_tonight)
            self._rp("deaths", seats=list(self.dead_tonight))
        else:
            self.add_log("ev.peace")
            self._rp("peace")
        self.announce("ev.dawn", n=self.round_no)
        if self._check_end():
            return

    def _queue_after_dawn(self):
        deaths = [s for s in self.dead_tonight]
        q: list[dict] = []
        for seat in deaths:
            p = self.players[seat]
            if p.role == "hunter" and p.death_cause in ("wolf", "vote"):
                q.append({"t": "hunter", "seat": seat})
        if deaths:
            q.append({"t": "last_words", "seats": deaths, "kind": "night"})
        q.append({"t": "discussion"})
        q.append({"t": "vote"})
        self.queue = q + self.queue
        # drop anything left from the night sequence
        self._next()

    def _after_last_words(self):
        self._next()

    # ------------------------------------------------------------ actions
    def handle(self, seat: int, action: dict) -> str | None:
        """Apply a player action.  Returns an error key or None."""
        p = self.players.get(seat)
        if p is None or self.over:
            return "err.generic"
        t = (self.step or {}).get("t")
        kind = action.get("type")
        if kind == "chat":
            p.chats += 1
            self.touch()
            return None

        if kind == "end_speak":
            if t == "discussion" and self._speaker() == seat:
                self._end_speaker()
                return None
            return "err.generic"

        if t == "guard" and kind == "guard":
            if p.role != "guard" or not p.alive:
                return "err.generic"
            target = action.get("target")
            if target is not None:
                if target not in self.players or not self.players[target].alive:
                    return "err.generic"
                if target == p.guard_last:
                    return "game.guard_rule"
            self._guard_choice = getattr(self, "_guard_choice", {})
            self._guard_choice[p.seat] = target
            p.guard_last = target
            self.acted.add(seat)
            if not self._others_pending("guard"):
                self.advance()
            else:
                self.touch()
            return None

        if t == "wolf" and kind == "wolf":
            if not is_wolf(p.role) or not p.alive:
                return "err.generic"
            target = action.get("target")
            if target is not None:
                if target not in self.players or not self.players[target].alive:
                    return "err.generic"
                if is_wolf(self.players[target].role):
                    return "err.generic"
            self.night["wolf_votes"][seat] = target
            self.acted.add(seat)
            if not self._others_pending("wolf"):
                self.advance()
            else:
                self.touch()
            return None

        if t == "witch" and kind == "witch":
            if p.role != "witch" or not p.alive:
                return "err.generic"
            if seat in self.acted:
                return None
            heal = bool(action.get("heal"))
            poison = action.get("poison")
            if heal and poison:
                return "err.generic"
            victim = self.night["wolf_target"]
            if heal:
                if p.heal_left <= 0 or victim is None:
                    return "err.generic"
                if victim == seat and self.round_no > 1:
                    return "err.generic"
                p.heal_left -= 1
                self.night["heal_target"] = victim
                self.night["healed"] = True
                self.add_log("ev.witch_save")
                self._rp("witch_save", target=victim)
            if poison is not None:
                if p.poison_left <= 0:
                    return "err.generic"
                if poison not in self.players or not self.players[poison].alive:
                    return "err.generic"
                p.poison_left -= 1
                self.night["poison_target"] = poison
                self.add_log("ev.witch_poison")
                self._rp("witch_poison", target=poison)
            if not heal and poison is None:
                self._rp("witch_pass")
            self.acted.add(seat)
            self.advance()
            return None

        if t == "seer" and kind == "seer":
            if p.role != "seer" or not p.alive:
                return "err.generic"
            target = action.get("target")
            if target not in self.players or not self.players[target].alive or target == seat:
                return "err.generic"
            result = "wolf" if is_wolf(self.players[target].role) else "good"
            p.checks.append({"seat": target, "result": result, "round": self.round_no})
            self._rp("seer", seat=seat, target=target, result=result)
            self.acted.add(seat)
            self.advance()
            return None

        if t == "cupid" and kind == "cupid":
            if p.role != "cupid" or not p.alive:
                return "err.generic"
            pair = action.get("lovers") or []
            if len(pair) != 2 or pair[0] == pair[1]:
                return "err.generic"
            for s in pair:
                if s not in self.players or not self.players[s].alive:
                    return "err.generic"
            a, b = pair
            self.night["lovers"] = [a, b]
            self.players[a].lovers = [b]
            self.players[b].lovers = [a]
            self.acted.add(seat)
            self.advance()
            return None

        if t == "gravekeeper" and kind == "gravekeeper":
            if p.role != "gravekeeper" or not p.alive:
                return "err.generic"
            self.grave_info = bool(self.last_exile["wolf"]) if self.last_exile else None
            self.acted.add(seat)
            self.advance()
            return None

        # --- day powers -------------------------------------------------
        if kind == "knight" and t == "discussion":
            if p.role != "knight" or not p.alive or p.duel_used:
                return "err.generic"
            target = action.get("target")
            if target not in self.players or not self.players[target].alive or target == seat:
                return "err.generic"
            p.duel_used = True
            hit = is_wolf(self.players[target].role)
            self._rp("knight", seat=seat, target=target, hit=hit)
            if hit:
                self.add_log("ev.knight_hit", name=p.name, target=self.players[target].name)
                p.kills += 1
                self._kill(target, "duel")
            else:
                self.add_log("ev.knight_miss", name=p.name, target=self.players[target].name)
                self._kill(seat, "duel")
            if self._check_end():
                return None
            self._day_action_settle()
            return None

        if kind == "wwk" and t == "discussion":
            if p.role != "white_wolf_king" or not p.alive or p.bomb_used:
                return "err.generic"
            target = action.get("target")
            if target not in self.players or not self.players[target].alive or target == seat:
                return "err.generic"
            p.bomb_used = True
            self._rp("wwk", seat=seat, target=target)
            self.add_log("ev.wwk", name=p.name, target=self.players[target].name)
            self._kill(target, "wwk")
            self._kill(seat, "wwk")
            if self._check_end():
                return None
            self._day_action_settle()
            return None

        if t == "vote" and kind == "vote":
            if not p.alive or not p.can_vote or seat in self.acted:
                return "err.generic"
            target = action.get("target")
            if target is not None:
                if target not in self.players or not self.players[target].alive:
                    return "err.generic"
                if target == seat:
                    return "err.generic"
            self.votes[seat] = target
            self.acted.add(seat)
            if not self._others_pending("vote"):
                self.advance()
            else:
                self.touch()
            return None

        if t == "hunter" and kind == "hunter":
            if self.step.get("seat") != seat:
                return "err.generic"
            target = action.get("target")
            if target is not None:
                if target not in self.players or not self.players[target].alive:
                    return "err.generic"
                self._hunter_shot = target
            self.acted.add(seat)
            self.advance()
            return None

        return "err.generic"

    def _others_pending(self, step_t: str) -> bool:
        if step_t == "guard":
            return any(p.seat not in self.acted for p in self.role_holders("guard"))
        if step_t == "wolf":
            return any(p.seat not in self.acted for p in self.wolf_holders())
        if step_t == "vote":
            return any(
                p.seat not in self.acted for p in self.players.values() if p.alive and p.can_vote
            )
        return False

    # ------------------------------------------------------------ discussion
    def _speaker(self) -> int | None:
        step = self.step or {}
        if step.get("t") != "discussion":
            return None
        order = step.get("order") or []
        idx = step.get("idx", 0)
        if 0 <= idx < len(order):
            return order[idx]
        return None

    def _end_speaker(self):
        step = self.step
        if not step or step.get("t") != "discussion":
            return
        step["idx"] = step.get("idx", 0) + 1
        order = step["order"]
        idx = step["idx"]
        # Players who died mid-discussion (duel, self-destruct) are skipped.
        while idx < len(order) and not self.players[order[idx]].alive:
            idx += 1
        step["idx"] = idx
        if idx >= len(order):
            self._next()
            return
        self.step_started = self.clock()
        self.deadline = self.step_started + self.timings["discussion"]
        self.acted = set()
        self.add_log("ev.speaking", name=self.players[order[idx]].name, seat=order[idx])
        self._rp("speech", seat=order[idx])
        self.touch()

    def advance_tail(self):
        """Move past the discussion step into the vote."""
        self.advance()

    def _day_action_settle(self):
        """Keep the day moving after a duel or a self-destruct."""
        step = self.step or {}
        if step.get("t") == "discussion":
            cur = self._speaker()
            if cur is None:
                self.touch()
            elif not self.players[cur].alive:
                self._end_speaker()
            else:
                self.touch()
        else:
            self.touch()

    # ------------------------------------------------------------ vote
    def tick(self):
        now = self.clock()
        if self.over:
            return
        if now >= self.deadline:
            if (self.step or {}).get("t") in NIGHT_ORDER:
                self._auto_night()
            else:
                self.advance()

    def _auto_night(self):
        t = self.step["t"]
        if t == "cupid":
            cupid = self.by_role("cupid")
            seats = self.alive_seats()
            if cupid is not None and len(seats) >= 2:
                self.handle(cupid.seat, {"type": "cupid", "lovers": self.rng.sample(seats, 2)})
            else:
                self.advance()
        elif t == "gravekeeper":
            keep = self.by_role("gravekeeper")
            if keep is not None:
                self.handle(keep.seat, {"type": "gravekeeper"})
            else:
                self.advance()
        elif t == "guard":
            guard = self.by_role("guard")
            if guard and guard.seat not in self.acted:
                candidates = [s for s in self.alive_seats() if s != guard.guard_last]
                target = self.rng.choice(candidates) if candidates else None
                self.handle(guard.seat, {"type": "guard", "target": target})
            else:
                self.advance()
        elif t == "wolf":
            current = self.step
            for wolf in self.wolf_holders():
                if wolf.seat not in self.acted:
                    targets = [s for s in self.alive_seats() if not is_wolf(self.players[s].role)]
                    self.handle(
                        wolf.seat,
                        {"type": "wolf", "target": self.rng.choice(targets) if targets else None},
                    )
                    if self.step is not current:
                        return
            if self.step is current:
                self.advance()
        elif t == "witch":
            witch = self.by_role("witch")
            if witch:
                self.handle(witch.seat, {"type": "witch", "heal": False, "poison": None})
            else:
                self.advance()
        elif t == "seer":
            seer = self.by_role("seer")
            if seer:
                targets = [s for s in self.alive_seats() if s != seer.seat]
                if targets:
                    self.handle(seer.seat, {"type": "seer", "target": self.rng.choice(targets)})
                else:
                    self.advance()
            else:
                self.advance()

    def _resolve_vote(self):
        votes = self.votes
        tally: dict[int, int] = {}
        for target in votes.values():
            if target is not None:
                tally[target] = tally.get(target, 0) + 1
        for p in self.players.values():
            if p.seat in votes:
                p.votes_cast += 1
                tgt = votes[p.seat]
                if tgt is not None and is_wolf(self.players[tgt].role):
                    p.votes_hit_wolf += 1
        self.vote_counts = tally
        vote_map = {str(k): v for k, v in votes.items()}
        if not tally:
            self.vote_result = {"type": "tie", "counts": {}}
            self._rp("vote", votes=vote_map, counts={}, result="tie")
            self.add_log("ev.vote_tie")
            self.last_exile = None
            self._queue_next_night()
            return
        best = max(tally.values())
        top = sorted(s for s, c in tally.items() if c == best)
        if len(top) > 1:
            self.vote_result = {"type": "tie", "counts": tally, "top": top}
            self._rp("vote", votes=vote_map, counts={str(k): v for k, v in tally.items()}, result="tie", top=top)
            self.add_log("ev.vote_tie")
            self.last_exile = None
            self._queue_next_night()
            return
        seat = top[0]
        self.vote_result = {"type": "exile", "seat": seat, "counts": tally}
        self._rp("vote", votes=vote_map, counts={str(k): v for k, v in tally.items()}, result="exile", target=seat)
        p = self.players[seat]
        self.last_exile = {"seat": seat, "wolf": is_wolf(p.role)}
        if p.role == "idiot" and not p.idiot_revealed:
            p.idiot_revealed = True
            p.can_vote = False
            self.vote_result["type"] = "idiot"
            self._rp("idiot", seat=seat)
            self.add_log("game.idiot_reveal", n=seat)
            self._queue_next_night()
            return
        self._kill(seat, "vote")
        self._rp("exile", seat=seat)
        self.add_log("ev.vote_result", name=p.name, seat=seat)
        if self._check_end():
            return
        self.queue = [{"t": "exile_words", "seat": seat}] + self.queue
        self._next()

    def _queue_next_night(self):
        if self._check_end():
            return
        self.queue = []
        self._begin_night()

    def _after_exile_words(self):
        step = self.step or {}
        seat = step.get("seat")
        if seat is not None:
            p = self.players.get(seat)
            if p and p.role == "hunter" and p.death_cause == "vote":
                self.queue = [{"t": "hunter", "seat": seat}] + self.queue
        self._next()

    def _finish_hunter(self, step: dict):
        seat = step["seat"]
        target = getattr(self, "_hunter_shot", None)
        self._hunter_shot = None
        hunter = self.players[seat]
        if target is not None and self.players[target].alive:
            hunter.shots += 1
            if is_wolf(self.players[target].role):
                hunter.shot_wolf += 1
            self._rp("hunter", seat=seat, target=target)
            self.add_log("ev.hunter", name=hunter.name, target=self.players[target].name)
            self._kill(target, "hunter")
            if self._check_end():
                return
        else:
            self._rp("hunter_pass", seat=seat)
            self.add_log("ev.hunter_skip", name=hunter.name)
        self._next()

    # ------------------------------------------------------------ death
    def _kill(self, seat: int, cause: str, night: bool | None = None):
        p = self.players[seat]
        if not p.alive:
            return
        if night is None:
            night = cause in ("wolf", "poison")
        p.alive = False
        p.death_cause = cause
        p.death_round = self.round_no
        if cause == "wolf":
            p.killed_night = True
        if night and seat not in self.dead_tonight:
            self.dead_tonight.append(seat)
        self.touch()
        # A lover dies of grief with their partner (same night/day).
        other = self.lover_of(seat)
        if other is not None and self.players[other].alive:
            self.add_log("ev.grief", a=seat, b=other)
            self._kill(other, "grief", night=night)

    def _lover_pair_alive(self) -> bool:
        alive = [p for p in self.players.values() if p.alive]
        if len(alive) != 2:
            return False
        a, b = alive
        return self.lover_of(a.seat) == b.seat and side_of(a.role) != side_of(b.role)

    def _check_end(self) -> bool:
        if self.over:
            return True
        # Lovers from different camps win alone when they are the last two.
        if self._lover_pair_alive():
            self.over = True
            self.winner = "lovers"
            self.queue = []
            self.step = {"t": "end"}
            self.deadline = self.clock()
            self._finish_game()
            return True
        wolves = [p for p in self.players.values() if p.alive and is_wolf(p.role)]
        good = [p for p in self.players.values() if p.alive and not is_wolf(p.role)]
        gods_total = [p for p in self.players.values() if is_god(p.role)]
        villagers_total = [p for p in self.players.values() if p.role == "villager"]
        alive_gods = [p for p in gods_total if p.alive]
        alive_villagers = [p for p in villagers_total if p.alive]
        winner = None
        if not wolves:
            winner = "good"
        elif not good or len(wolves) >= len(good):
            winner = "wolf"
        elif gods_total and not alive_gods:
            winner = "wolf"
        elif villagers_total and not alive_villagers:
            winner = "wolf"
        if winner:
            self.over = True
            self.winner = winner
            self.queue = []
            self.step = {"t": "end"}
            self.deadline = self.clock()
            self._finish_game()
            return True
        return False

    def _finish_game(self):
        if self.results is not None:
            return
        from .scoring import score_match

        self._rp("end", winner=self.winner)
        self.results = score_match(self)
        self.results["replay"] = self.replay_payload()
        self.mvp = self.results.get("mvp")
        self.over = True
        self.touch()

    # ------------------------------------------------------------ views
    def god_view_for(self, seat: int | None) -> bool:
        if self.over:
            return True
        if seat is None:
            return True
        p = self.players.get(seat)
        return bool(p and not p.alive)

    def snapshot(self, seat: int | None) -> dict:
        me = self.players.get(seat) if seat else None
        god = self.god_view_for(seat)
        step = self.step or {"t": "end"}
        t = step["t"]
        players = []
        for p in self.players.values():
            entry = {
                "seat": p.seat,
                "name": p.name,
                "alive": p.alive,
                "connected": p.connected,
                "host": p.is_host,
                "voted": p.seat in self.acted if t == "vote" else False,
                "votes": 0,
            }
            if god or self.over:
                entry["role"] = p.role
            if p.idiot_revealed:
                entry["role"] = p.role
            players.append(entry)

        if t == "vote" and getattr(self, "vote_counts", None):
            for s, c in self.vote_counts.items():
                for entry in players:
                    if entry["seat"] == s:
                        entry["votes"] = c

        data = {
            "phase": t,
            "round": self.round_no,
            "remaining": round(self.remaining(), 2),
            "over": self.over,
            "winner": self.winner,
            "seat": seat,
            "players": players,
            "speaker": self._speaker(),
            "god_view": god,
            "acted": sorted(self.acted),
            "dead_tonight": list(self.dead_tonight),
            "vote_result": self.vote_result if (t == "vote" or t == "end" or self.vote_result) else None,
            "log": self.log[-40:],
            "mvp": self.mvp,
        }
        if me is not None:
            data["me"] = {
                "role": me.role,
                "alive": me.alive,
                "can_vote": me.can_vote,
                "heal_left": me.heal_left,
                "poison_left": me.poison_left,
                "guard_last": me.guard_last,
                "duel_used": me.duel_used,
                "bomb_used": me.bomb_used,
                "lovers": list(me.lovers),
            }
            if is_wolf(me.role):
                data["teammates"] = [
                    p.seat for p in self.players.values() if is_wolf(p.role) and p.seat != seat
                ]
            if me.role == "seer":
                data["checks"] = list(me.checks)
            if me.role == "gravekeeper":
                data["grave"] = self.grave_info
        # what can I do right now?
        action = None
        if not self.over and me is not None and me.alive:
            action = self._action_for(me, t, step)
        data["action"] = action
        if god:
            data["roles"] = {p.seat: p.role for p in self.players.values()}
        return data

    def _action_for(self, me: Player, t: str, step: dict) -> dict | None:
        alive = self.alive_seats()
        others = [s for s in alive if s != me.seat]
        if t == "cupid" and me.role == "cupid" and me.seat not in self.acted:
            return {"kind": "cupid", "targets": alive, "pick": 2, "self": True}
        if t == "gravekeeper" and me.role == "gravekeeper" and me.seat not in self.acted:
            return {"kind": "gravekeeper", "targets": [], "info": self.last_exile, "self": False}
        if t == "guard" and me.role == "guard" and me.seat not in self.acted:
            return {
                "kind": "guard",
                "targets": [s for s in alive if s != me.guard_last],
                "self": True,
                "tip": "game.guard_rule" if me.guard_last else "",
            }
        if t == "wolf" and is_wolf(me.role) and me.seat not in self.acted:
            return {
                "kind": "wolf",
                "targets": [s for s in others if not is_wolf(self.players[s].role)],
                "self": False,
            }
        if t == "witch" and me.role == "witch" and me.seat not in self.acted:
            victim = self.night["wolf_target"]
            return {
                "kind": "witch",
                "targets": alive,
                "victim": victim,
                "heal_left": me.heal_left,
                "poison_left": me.poison_left,
                "can_heal": me.heal_left > 0
                and victim is not None
                and (victim != me.seat or self.round_no == 1),
                "self": True,
            }
        if t == "seer" and me.role == "seer" and me.seat not in self.acted:
            return {"kind": "seer", "targets": [s for s in alive if s != me.seat], "self": False}
        if t == "vote" and me.alive and me.can_vote and me.seat not in self.acted:
            return {"kind": "vote", "targets": [s for s in alive if s != me.seat], "self": False}
        if t == "hunter" and step.get("seat") == me.seat:
            return {"kind": "hunter", "targets": others, "self": False}
        # Day powers: available while everyone is still talking.
        if t == "discussion" and me.role == "knight" and not me.duel_used:
            return {"kind": "knight", "targets": others, "self": False, "once": True}
        if t == "discussion" and me.role == "white_wolf_king" and not me.bomb_used:
            return {"kind": "wwk", "targets": others, "self": False, "once": True}
        return None
