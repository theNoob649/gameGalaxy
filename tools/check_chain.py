"""Sanity-check static/games/daily-chain/puzzles.js.

Checks the structure of every puzzle: 4 groups of 4, 16 distinct words,
A-Z only, short enough for a tile. It can't judge whether a group is fair,
so read new puzzles out loud before adding them.

Run: python tools/check_chain.py
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "static", "games", "daily-chain", "puzzles.js")
MAX_LEN = 11


def main():
    text = open(SRC, encoding="utf-8").read()
    body = text[text.index("=") + 1:text.rindex(";")]
    body = re.sub(r",\s*]", "]", body)  # allow trailing commas
    puzzles = json.loads(body)
    problems = []
    seen_groups = {}
    for n, p in enumerate(puzzles, 1):
        if len(p) != 4:
            problems.append(f"#{n}: {len(p)} groups")
            continue
        words = []
        for g in p:
            name, _, ws = g.partition("|")
            ws = ws.split()
            if not name or len(ws) != 4:
                problems.append(f"#{n}: bad group {g!r}")
            for w in ws:
                if not re.fullmatch(r"[A-Z]+", w):
                    problems.append(f"#{n}: bad word {w!r}")
                if len(w) > MAX_LEN:
                    problems.append(f"#{n}: {w} is longer than {MAX_LEN}")
            key = " ".join(sorted(ws))
            if key in seen_groups:
                problems.append(f"#{n}: same group as #{seen_groups[key]}")
            seen_groups[key] = n
            words += ws
        dupes = {w for w in words if words.count(w) > 1}
        if dupes:
            problems.append(f"#{n}: repeated words {sorted(dupes)}")
    print(f"{len(puzzles)} puzzles checked")
    for p in problems:
        print("  ", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
