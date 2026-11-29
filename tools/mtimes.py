"""File-time manifest, so that tests checking "pre-registered before results" by mtime also hold in a fresh clone.
    python tools/mtimes.py record    # working copy: write tools/mtime_manifest.json for every tracked file
    python tools/mtimes.py restore   # fresh clone: set each tracked file's mtime from the manifest
A clone sets every mtime to checkout time; the manifest carries the times the files had when they were verified.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, "tools", "mtime_manifest.json")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode()
    return [p for p in out.split("\0") if p and p != "tools/mtime_manifest.json"]


def record():
    m = {p: os.path.getmtime(os.path.join(ROOT, p)) for p in tracked() if os.path.exists(os.path.join(ROOT, p))}
    json.dump(m, open(MAN, "w"), indent=0, sort_keys=True)
    print(f"recorded {len(m)} files")


def restore():
    m = json.load(open(MAN))
    n = 0
    for p, t in m.items():
        f = os.path.join(ROOT, p)
        if os.path.exists(f):
            os.utime(f, (t, t))
            n += 1
    print(f"restored {n} of {len(m)} files")


if __name__ == "__main__":
    {"record": record, "restore": restore}[sys.argv[1]]()
