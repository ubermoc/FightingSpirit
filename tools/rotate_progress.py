"""Keep loop/progress.md small: the last N entries stay, older ones move to loop/archive/progress-archive.md.

Usage: python tools/rotate_progress.py loop/progress.md loop/archive [--keep 40]
An entry starts at a line beginning with '## '. Text before the first entry (the file header) always stays.
Prints "ROTATE moved=<n> kept=<k>".
"""
import argparse
import os
import sys


def split_entries(text):
    head, entries, cur = [], [], None
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            if cur is not None:
                entries.append("".join(cur))
            cur = [line]
        elif cur is None:
            head.append(line)
        else:
            cur.append(line)
    if cur is not None:
        entries.append("".join(cur))
    return "".join(head), entries


def rotate(path, archive_dir, keep=40):
    if not os.path.isfile(path):
        return 0, 0
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    head, entries = split_entries(text)
    if len(entries) <= keep:
        return 0, len(entries)
    old, new = entries[:-keep], entries[-keep:]
    os.makedirs(archive_dir, exist_ok=True)
    arc = os.path.join(archive_dir, "progress-archive.md")
    with open(arc, "a", encoding="utf-8") as f:
        for e in old:
            f.write(e if e.endswith("\n") else e + "\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "".join(new))
    return len(old), len(new)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("progress")
    ap.add_argument("archive_dir")
    ap.add_argument("--keep", type=int, default=40)
    a = ap.parse_args(argv)
    moved, kept = rotate(a.progress, a.archive_dir, a.keep)
    print(f"ROTATE moved={moved} kept={kept}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
