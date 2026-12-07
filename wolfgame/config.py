"""Static game data: roles, camps, palette and app paths."""

from __future__ import annotations

import os
import sys

APP_NAME = "WolfHall"
APP_NAME_ZH = "狼人酒馆"
APP_VERSION = "0.0.6.0"

# Public MQTT broker used for the cross-network relay (option C).
# Override per install in settings; this default is a public test broker.
RELAY_BROKER_HOST = "broker.emqx.io"
RELAY_BROKER_PORT = 1883

# Tried in order when the configured broker cannot be reached (some mobile
# networks drop port 1883 to a given host, or DNS for it fails).
# Kept short on purpose: three attempts x 6 s must stay under the host watchdog.
RELAY_BROKERS = [
    "broker.emqx.io:1883",
    "broker.emqx.io:8883",
    "broker.hivemq.com:1883",
]

# ---------------------------------------------------------------- roles ----

# Role ids in the order they are handed out when the host raises the god count.
GOD_POOL = ["seer", "witch", "hunter", "guard", "idiot", "knight", "gravekeeper", "cupid"]

# Wolf-camp ids.  Kept separate from the role id so ordinary wolves stay "wolf".
WOLF_ROLES = ("wolf", "white_wolf_king")

# Night resolution order (Chinese Werewolf standard: cupid -> guard -> wolves -> witch -> seer).
# "cupid" only runs on the first night; "gravekeeper" only learns about the previous exile.
NIGHT_ORDER = ["cupid", "guard", "wolf", "witch", "seer", "gravekeeper"]

ROLE_TEAM = {
    "wolf": "wolf",
    "white_wolf_king": "wolf",
    "villager": "villager",
    "seer": "god",
    "witch": "god",
    "hunter": "god",
    "guard": "god",
    "idiot": "god",
    "knight": "god",
    "gravekeeper": "god",
    "cupid": "god",
}

TEAM_OF_TEAM = {"wolf": "wolf", "god": "good", "villager": "good"}

MAX_PLAYERS = 15
MIN_PLAYERS = 4
MAX_SPECTATORS = 4

# Ports below 1024 need root/administrator on most systems; 0 means "pick one".
PORT_MIN = 1024
PORT_MAX = 65535


def team_of(role: str) -> str:
    return ROLE_TEAM[role]


def max_wolves(players: int) -> int:
    """Wolves must stay a strict minority so the good camp can still win.

    With ``players`` seats the good side gets ``players - wolves`` players; a
    setup where ``wolves >= good`` would end the match on the first dawn, so
    the cap is ``(players - 1) // 2`` (e.g. 8 players -> at most 3 wolves).
    """
    return max(1, (int(players) - 1) // 2)


def is_wolf(role: str) -> bool:
    """True for every wolf-camp role (plain wolf and variants)."""
    return ROLE_TEAM.get(role) == "wolf"


def is_god(role: str) -> bool:
    return ROLE_TEAM.get(role) == "god"


def side_of(role: str) -> str:
    """Return 'wolf' or 'good'."""
    return "wolf" if is_wolf(role) else "good"


# --------------------------------------------------------------- palette ----
# Dark "tavern" theme shared by every screen.

C = {
    "bg": "#12101a",
    "bg2": "#191524",
    "card": "#221c31",
    "card2": "#2b2340",
    "line": "#3a3050",
    "text": "#f0ecf7",
    "muted": "#9c93b3",
    "dim": "#6f6686",
    "accent": "#e2455c",
    "accent2": "#ff6b7f",
    "gold": "#f3c46b",
    "green": "#3fbf8f",
    "blue": "#5aa9e6",
    "purple": "#a06bf0",
    "wolf": "#e2455c",
    "good": "#3fbf8f",
    "god": "#f3c46b",
    "villager": "#7fc7ff",
    "danger": "#ff5d5d",
}

SEAT_COLORS = [
    "#e2455c", "#f3a25c", "#f3c46b", "#b7d45c", "#5ad3a0", "#4fc3d9",
    "#5a9fe6", "#8f7bf0", "#c47bf0", "#e06bc4", "#e6785f", "#d0a05a",
    "#8fbf6a", "#5fc2b8", "#7f9ae6",
]


def _writable(path: str) -> bool:
    """True when we can actually create files there (ACLs can say no)."""
    probe = os.path.join(path, ".write_probe")
    try:
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("ok")
        os.unlink(probe)
        return True
    except OSError:
        return False


def app_dir() -> str:
    """Directory for user data (profile, settings, mesh files).

    A directory can exist yet be unwritable (broken ACLs, roaming profiles,
    portable installs), so every candidate is probed before it is trusted.
    """
    override = os.environ.get("WOLF_PROFILE_DIR")
    if override:
        os.makedirs(override, exist_ok=True)
        return override
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(os.environ.get("APPDATA") or home, APP_NAME),
        os.path.join(os.environ.get("LOCALAPPDATA") or home, APP_NAME),
        os.path.join(home, "." + APP_NAME.lower()),
        os.path.join(os.environ.get("TEMP") or home, APP_NAME),
    ]
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            continue
        if _writable(path):
            return path
    # Last resort: a fresh temp directory, still better than crashing.
    import tempfile

    fallback = os.path.join(tempfile.mkdtemp(prefix="wolfhall_"), APP_NAME)
    os.makedirs(fallback, exist_ok=True)
    return fallback


def resource_dir() -> str:
    """Directory of bundled resources (PyInstaller aware)."""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
