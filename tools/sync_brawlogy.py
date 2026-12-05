"""Copy Brawlogy into Game Galaxy from its own repo.

    python tools/sync_brawlogy.py [path/to/Brawlogy] [--check]

Brawlogy's home is https://github.com/theNoob649/Brawlogy. Game Galaxy
carries a copy of its `brawlogy/` package so it can mount the game at
/fun/brawlogy. This makes ./brawlogy match <Brawlogy repo>/brawlogy:
new and changed files are copied, files removed upstream are removed here.
Local databases and caches are left alone.

The Brawlogy repo defaults to a folder named Brawlogy next to this repo.
--check only lists the differences and exits 1 if there are any.
"""
import filecmp
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"__pycache__"}
SKIP_SUFFIXES = {".db", ".db-journal", ".db-wal", ".db-shm", ".sqlite3", ".pyc", ".log"}


def files(root):
    """Relative paths of the files under root that belong to the package."""
    out = set()
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if p.is_file() and not SKIP_DIRS.intersection(rel.parts) and p.suffix not in SKIP_SUFFIXES:
            out.add(rel)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    repo = Path(args[0]).resolve() if args else HERE.parent / "Brawlogy"
    src, dst = repo / "brawlogy", HERE / "brawlogy"
    if not (src / "__init__.py").is_file():
        sys.exit(f"No Brawlogy package at {src}. Pass the path to your Brawlogy checkout.")

    have, want = files(dst), files(src)
    added = sorted(want - have)
    changed = sorted(p for p in want & have if not filecmp.cmp(src / p, dst / p, shallow=False))
    removed = sorted(have - want)

    for tag, paths in (("+", added), ("~", changed), ("-", removed)):
        for p in paths:
            print(tag, p.as_posix())
    if not (added or changed or removed):
        print("brawlogy/ is already in sync with", src)
        return
    if check:
        sys.exit(1)

    for p in added + changed:
        (dst / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / p, dst / p)
    for p in removed:
        (dst / p).unlink()
    # Drop folders left empty by removals.
    for d in sorted((x for x in dst.rglob("*") if x.is_dir()), key=lambda x: len(x.parts), reverse=True):
        if d.name not in SKIP_DIRS and not any(d.iterdir()):
            d.rmdir()
    print(f"synced: {len(added)} added, {len(changed)} changed, {len(removed)} removed")


if __name__ == "__main__":
    main()
