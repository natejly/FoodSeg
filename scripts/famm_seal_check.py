#!/usr/bin/env python3
"""Refuse a commit that touches a file the sealed run hashes.

    python3 scripts/famm_seal_check.py PATH [PATH ...]        (repo-relative files or directories; run from the repo root)
    python3 scripts/famm_seal_check.py --staged [PATH ...]    (also the paths of `git diff --cached --name-only --no-renames`: what the next plain `git commit` commits;
                                                               a staged deletion or rename counts, and for a sealed path the output says whether the staged bytes are the sealed bytes)

Exit 0 when none of the paths (directories expanded to their files, tracked or not) is listed under "files" in results/confirm/sealed/SEAL.json, 1 otherwise (the offenders are printed).
Only the key names of the seal are read (the file list), nothing about the sealed run's outputs.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def staged_paths() -> list:
    run = subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--name-only", "--no-renames", "-z"], capture_output=True, text=True)
    if run.returncode != 0:
        sys.exit(f"git diff --cached failed: {run.stderr.strip()[:200]}")
    return [p for p in run.stdout.split("\0") if p]


def staged_note(path: str, sealed) -> str:
    """For a sealed path that is staged: are the staged bytes the sealed bytes (a restore) or not (an edit), or is the path deleted in the index."""
    run = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f":{path}"], capture_output=True)
    if run.returncode != 0:
        return "staged deletion"
    if sealed is None:
        return "sealed as absent, but staged"
    return "staged bytes are the sealed bytes" if hashlib.sha256(run.stdout).hexdigest() == sealed else "staged bytes DIFFER from the sealed bytes"


def main(argv) -> int:
    seal = json.loads((ROOT / "results" / "confirm" / "sealed" / "SEAL.json").read_text())["files"]
    staged = "--staged" in argv
    argv = [a for a in argv if a != "--staged"]
    paths = []
    for a in argv:
        p = (ROOT / a)
        paths += [str(q.relative_to(ROOT)) for q in sorted(p.rglob("*")) if q.is_file()] if p.is_dir() else [str(Path(a))]
    in_index = set(staged_paths()) if staged else set()
    paths += [p for p in sorted(in_index) if p not in paths]
    bad = [p for p in paths if p in seal]
    for p in bad:
        print("IN THE SEAL:", p, *([f"({staged_note(p, seal[p])})"] if p in in_index else []))
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", *paths], capture_output=True, text=True).stdout.splitlines() if paths else []
    print(f"checked {len(paths)} path(s) against {len(seal)} sealed files: {'REFUSED' if bad else 'none of them is sealed'}; {len(dirty)} of them are new / changed in the working tree")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
