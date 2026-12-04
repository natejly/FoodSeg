#!/usr/bin/env python3
"""Refuse a commit that touches a file the sealed run hashes.

    python3 scripts/famm_seal_check.py PATH [PATH ...]        (repo-relative files or directories; run from the repo root)

Exit 0 when none of the paths (directories expanded to their files, tracked or not) is listed under "files" in results/confirm/sealed/SEAL.json, 1 otherwise (the offenders are printed).
Only the key names of the seal are read (the file list), nothing about the sealed run's outputs.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv) -> int:
    seal = json.loads((ROOT / "results" / "confirm" / "sealed" / "SEAL.json").read_text())["files"]
    paths = []
    for a in argv:
        p = (ROOT / a)
        paths += [str(q.relative_to(ROOT)) for q in sorted(p.rglob("*")) if q.is_file()] if p.is_dir() else [str(Path(a))]
    bad = [p for p in paths if p in seal]
    for p in bad:
        print("IN THE SEAL:", p)
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", *paths], capture_output=True, text=True).stdout.splitlines() if paths else []
    print(f"checked {len(paths)} path(s) against {len(seal)} sealed files: {'REFUSED' if bad else 'none of them is sealed'}; {len(dirty)} of them are new / changed in the working tree")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
