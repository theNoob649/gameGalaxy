"""Pin Game Galaxy to a newer Brawlogy commit.

    python tools/bump_brawlogy.py [commit]

Game Galaxy installs Brawlogy with pip from its own repo,
https://github.com/theNoob649/Brawlogy, pinned to one commit in
requirements.txt. This rewrites that pin. With no commit given it uses the
latest commit on Brawlogy's main branch on GitHub, so push Brawlogy first.

Then reinstall locally (`pip install -r requirements.txt`, or keep
`pip install -e ../Brawlogy` while working on both) and commit
requirements.txt. Render installs the pinned commit on its next deploy.
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/theNoob649/Brawlogy"
REQS = Path(__file__).resolve().parent.parent / "requirements.txt"
PIN = re.compile(r"^brawlogy @ git\+" + re.escape(REPO) + r"(?:\.git)?@([0-9a-f]{7,40})\s*$", re.M)


def latest():
    out = subprocess.run(["git", "ls-remote", REPO, "refs/heads/main"],
                         capture_output=True, text=True, check=True).stdout.split()
    if not out:
        sys.exit(f"Couldn't read main from {REPO}")
    return out[0]


def main():
    sha = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        sys.exit(f"Not a commit hash: {sha}")
    text = REQS.read_text(encoding="utf-8")
    m = PIN.search(text)
    if not m:
        sys.exit(f"No 'brawlogy @ git+{REPO}@<commit>' line in {REQS.name}")
    if m.group(1) == sha:
        print("Brawlogy is already pinned to", sha[:7])
        return
    REQS.write_text(text[:m.start(1)] + sha + text[m.end(1):], encoding="utf-8", newline="")
    print(f"Brawlogy pin: {m.group(1)[:7]} -> {sha[:7]}")


if __name__ == "__main__":
    main()
