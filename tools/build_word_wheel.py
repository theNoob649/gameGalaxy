"""Build the Word Wheel daily puzzles.

Word sources (downloaded at build time, nothing is stored in the repo except
the generated puzzles):
  * ENABLE (public domain), the dictionary every accepted word must be in
  * google 20k most-common English words, so answers are familiar words
  * LDNOOBW English blocklist (CC BY 4.0), so no offensive answers

Rules: 7 distinct letters, no S (it makes plurals trivial), one center letter
every word must use, words of 4+ letters, at least one word using all seven
letters. Puzzles with 15-50 words are kept, in a fixed shuffled order.
Short words (4-5 letters) must also be in the top-10k list, and EXCLUDE drops
names, brands, abbreviations and words that don't belong in a cozy game.

Run: python tools/build_word_wheel.py
"""

import json
import os
import random
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "static", "games", "word-wheel", "puzzles.js")

ENABLE_URL = "https://raw.githubusercontent.com/dolph/dictionary/master/enable1.txt"
COMMON_URL = "https://raw.githubusercontent.com/first20hours/google-10000-english/master/20k.txt"
TOP_URL = ("https://raw.githubusercontent.com/first20hours/google-10000-english/"
           "master/google-10000-english-no-swears.txt")

# Common-list entries that are really names, brands or abbreviations.
EXCLUDE = set("""
latino latina nite tion lite devel evite vail linn ebony eden elian alan alice alex
anna anne annie dana dell ella ellen elena eric erin gina hilton kent
lena leon lloyd marc maria marie mario nato nina noel nokia tina
toni tony ladd dodd dion diana dale cindy cathy carl intel
tran tron todd lott lind lima kano kara karl karen kate katie kelly kenny kevin
batman condom pantie peeing rectal virgin booty damned babe xerox honda apache
gentoo cayman beth bethel laura regina nancy randy terry perry henry harry billie
billy bobby bonnie tommy matt mike rick ralph roger colin logan morgan marcel
merlin newton hector donna jane kirk troy medina geneva panama congo laguna
dorado rancho quinta ultima gage keno devon linden dalton bailey harper warner
parker mercer barker draper bender decker madden garner leone apollo anime midi
ciao cant blah yeah anti comp temp para poly mono meta euro carb prep exec
cation ligand micron larvae cyclic planar herein thence thou thee unto chad lang
hong rand cole hart chile pointe
abigail alameda arcadia clarence colleen langley lambert tiffany valencia morocco
principe recherche prentice underwood greenwood riviera diazepam carcinoma
erectile genocide lingerie murder murdered abortion preteen initialization
phenotype peptide creatine
""".split())
BLOCK_URL = ("https://raw.githubusercontent.com/LDNOOBW/"
             "List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words/master/en")

N_PUZZLES = 400          # about 13 months of dailies
MIN_WORDS, MAX_WORDS = 15, 50


def fetch(url):
    print("Fetching", url, file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": "game-galaxy-build/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    enable = {w.strip().lower() for w in fetch(ENABLE_URL).split()}
    common = [w.strip().lower() for w in fetch(COMMON_URL).split()]
    top = {w.strip().lower() for w in fetch(TOP_URL).split()}
    block = {w.strip().lower() for w in fetch(BLOCK_URL).splitlines() if w.strip() and " " not in w.strip()}

    def bad(w):
        return w in block or any(w.startswith(b) for b in block if len(b) >= 4)

    words = sorted({
        w for w in common
        if len(w) >= 4 and w.isalpha() and w.isascii() and "s" not in w
        and w in enable and len(set(w)) <= 7 and not bad(w) and w not in EXCLUDE
        and (len(w) >= 6 or w in top)
    })
    print(len(words), "candidate words", file=sys.stderr)

    by_letters = {}
    for w in words:
        by_letters.setdefault(frozenset(w), []).append(w)
    pangram_sets = [s for s in by_letters if len(s) == 7]
    print(len(pangram_sets), "seven-letter sets", file=sys.stderr)

    puzzles = []
    for letters in pangram_sets:
        pool = [w for w in words if set(w) <= letters]
        best = None
        for center in sorted(letters):
            ws = [w for w in pool if center in w]
            vowels = sum(1 for ch in letters if ch in "aeiou")
            if not (MIN_WORDS <= len(ws) <= MAX_WORDS) or vowels < 2:
                continue
            score = abs(len(ws) - 28)
            if best is None or score < best[0]:
                best = (score, center, ws)
        if best:
            _, center, ws = best
            outer = sorted(letters - {center})
            puzzles.append({"c": center, "o": "".join(outer), "w": sorted(ws)})

    rng = random.Random(20261202)
    rng.shuffle(puzzles)
    puzzles = puzzles[:N_PUZZLES]
    print(len(puzzles), "puzzles kept", file=sys.stderr)

    compact = [p["c"] + p["o"] + "|" + " ".join(p["w"]) for p in puzzles]
    body = json.dumps(compact, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// Generated by tools/build_word_wheel.py. Do not edit by hand.\n")
        f.write("// Each entry: center + 6 outer letters, '|', then every accepted word.\n")
        f.write(f"window.WHEEL_PUZZLES={body};\n")
    print("Wrote", OUT, os.path.getsize(OUT), "bytes", file=sys.stderr)


if __name__ == "__main__":
    main()
