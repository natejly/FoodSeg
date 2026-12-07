#!/usr/bin/env python3
"""Refuse a commit that touches a file a CONFIRM seal hashes (pre-commit guard; stdlib only; run from the repo root).

    python3 scripts/c2_seal_check.py [--seal SEAL.json ...] [--staged] [PATH ...]

PATH may be a file or a directory (expanded to its files, tracked or not); --staged adds the files `git diff --cached` lists.  Seals read (the key `files` only): every --seal given, otherwise the CONFIRM-1 seal
results/confirm/sealed/SEAL.json and, when they exist, the CONFIRM-2 seal results/confirm2/sealed/SEAL2.json and its companion results/confirm2/sealed/s9seal/SEAL2_S9.json.
Exit 0 when none of the paths is listed under `files` of any seal, 1 otherwise (the offenders are printed with the seal that lists them), 2 on a usage error.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEALS = ("results/confirm/sealed/SEAL.json", "results/confirm2/sealed/SEAL2.json", "results/confirm2/sealed/s9seal/SEAL2_S9.json")


def main(argv) -> int:
    seals, paths, staged = [], [], False
    it = iter(argv)
    for a in it:
        if a == "--seal":
            seals.append(next(it, None))
        elif a == "--staged":
            staged = True
        else:
            paths.append(a)
    if None in seals:
        print("--seal needs a path")
        return 2
    if not seals:
        seals = [str(ROOT / s) for s in DEFAULT_SEALS if (ROOT / s).is_file()]
    if not seals:
        print("no seal found")
        return 2
    hashed = {}
    for s in seals:
        for k in json.loads(Path(s).read_text())["files"]:
            hashed.setdefault(k, Path(s).name)
    flat = []
    for a in paths:
        p = ROOT / a
        flat += [str(q.relative_to(ROOT)) for q in sorted(p.rglob("*")) if q.is_file()] if p.is_dir() else [str(Path(a))]
    if staged:
        flat += subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout.split()
    if not flat:
        print("no path to check")
        return 2
    bad = [p for p in flat if p in hashed]
    for p in bad:
        print(f"IN THE SEAL ({hashed[p]}):", p)
    print(f"checked {len(flat)} path(s) against {len(hashed)} sealed files of {len(seals)} seal(s): {'REFUSED' if bad else 'none of them is sealed'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
