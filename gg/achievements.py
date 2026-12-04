"""Site-wide and secret achievements, plus helpers that merge them with the
per-game achievements defined in catalog.py.

Rules are evaluated in the browser (static/js/gg-core.js). The server only
checks that an unlocked id exists before storing it.
"""

from .catalog import GAMES, tracked_games


SITE = [
    ("tourist", "Tourist", "Play 5 different games.", {"t": "distinct", "n": 5}, "rocket"),
    ("explorer", "Explorer", "Play 15 different games.", {"t": "distinct", "n": 15}, "rocket"),
    ("completionist", "Completionist", "Play every game in the catalog at least once.", {"t": "distinct_all"}, "crown"),
    ("daily-grind", "Daily Grind", "Play on 7 days in a row.", {"t": "streak", "n": 7}, "flame"),
    ("devoted", "Devoted", "Play on 30 days in a row.", {"t": "streak", "n": 30}, "flame"),
    ("marathon", "Marathon", "Play for an hour in a single session.", {"t": "session", "n": 3600}, "clock"),
    ("pilgrim", "Pilgrim", "Play for 10 hours in total.", {"t": "total_time", "n": 36000}, "clock"),
    ("night-owl", "Night Owl", "Play a game between midnight and 4 AM.", {"t": "hour", "from": 0, "to": 4}, "moon"),
    ("early-bird", "Early Bird", "Play a game between 4 AM and 7 AM.", {"t": "hour", "from": 4, "to": 7}, "sun"),
    ("jack", "Jack of All Trades", "Earn an achievement in 10 different games.", {"t": "ach_games", "n": 10}, "medal"),
    ("hundred-club", "100 Club", "Earn 100 achievements.", {"t": "ach_count", "n": 100}, "trophy"),
    ("perfectionist", "Perfectionist", "Earn every achievement in any 3 games.", {"t": "perfect_games", "n": 3}, "star"),
]

SECRET = [
    ("konami", "Konami Code", "Entered the famous code on a game page.", {"t": "custom"}, "joystick"),
    ("purist", "Purist", "Changed the theme, then changed it back.", {"t": "custom"}, "palette"),
    ("gg", "GG", "Typed gg after losing a game.", {"t": "custom"}, "heart"),
    ("lost-in-space", "Lost in Space", "Scrolled all the way to the bottom of All Games.", {"t": "custom"}, "rocket"),
    ("idle-hands", "Idle Hands", "Spent 24 hours in Coal Clicker.", {"t": "game_time", "game": "coal-clicker", "n": 86400}, "coins"),
    ("hacker", "Hacker", "Found the console and ran the command.", {"t": "custom"}, "tv"),
    ("insomniac", "Insomniac", "Played a game at exactly 3:33 AM.", {"t": "minute", "h": 3, "m": 33}, "moon"),
    ("the-42", "The 42", "Looked at every single game in All Games in one visit.", {"t": "custom"}, "eye"),
]


def _site_defs():
    out = []
    for key, name, desc, rule, icon in SITE:
        out.append({"id": f"site.{key}", "key": key, "name": name, "desc": desc, "rule": rule,
                    "icon": icon, "game": None, "kind": "site", "secret": False})
    for key, name, desc, rule, icon in SECRET:
        out.append({"id": f"secret.{key}", "key": key, "name": name, "desc": desc, "rule": rule,
                    "icon": icon, "game": None, "kind": "secret", "secret": True})
    return out


SITE_DEFS = _site_defs()


def game_defs():
    out = []
    for g in tracked_games():
        for a in g["achievements"]:
            out.append({"id": a["id"], "key": a["key"], "name": a["name"], "desc": a["desc"],
                        "rule": a["rule"], "icon": "trophy", "game": g["slug"], "dir": g["dir"],
                        "kind": "game", "secret": a["secret"]})
    return out


ALL_DEFS = SITE_DEFS + game_defs()
DEFS_BY_ID = {a["id"]: a for a in ALL_DEFS}
VALID_IDS = frozenset(DEFS_BY_ID)


def total_count():
    return len(ALL_DEFS)


def client_defs():
    return [{k: v for k, v in a.items() if k != "key"} for a in ALL_DEFS]


def summarize(unlocked_ids):
    """Group unlocked ids for the profile pages."""
    unlocked = set(unlocked_ids)
    per_game = []
    for g in GAMES:
        if not g["tracked"]:
            continue
        ids = [a["id"] for a in g["achievements"]]
        per_game.append({"game": g, "total": len(ids), "earned": sum(1 for i in ids if i in unlocked)})
    return {
        "earned": len(unlocked & VALID_IDS),
        "total": len(ALL_DEFS),
        "site_earned": sum(1 for a in SITE_DEFS if a["kind"] == "site" and a["id"] in unlocked),
        "secret_earned": sum(1 for a in SITE_DEFS if a["kind"] == "secret" and a["id"] in unlocked),
        "secret_total": len(SECRET),
        "per_game": per_game,
    }
