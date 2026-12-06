#!/usr/bin/env python3
"""s3f_syn_fetch_b.py - fetch the parts of block B of the synthetic sweep from the cluster, for section 8 (track MAIN/s3dfit, stage 1e; docs/S3D_FIT_METHODS.md 3.8 item 6).

Block B's parts stay on the cluster and are not copied or opened before the freeze commit exists.  This script refuses to run without --freeze-commit <hash> naming a commit of this repository (the methods-freeze commit
of sections 4 to 7); it only counts and names scenes, never reads a part, checks every fetched file against the size and sha256 that the task wrote in its DONE marker, never replaces a file, and prints counts and scene
names only.   Run from the repo root:

    python3 scripts/bouchet/s3f_syn_fetch_b.py --freeze-commit <hash> [--out results/s3dfit/synth/parts_cluster_B]

Exit 0 = all scenes of block B fetched (70 of 70), 1 = some are missing (named: failed or still running tasks), 2 = refused or the cluster did not answer.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shlex
import subprocess
import sys
from pathlib import Path


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def remote(a, cmd: str, timeout: int = 300, stdout=None):
    if a.transport == "ssh":
        argv = ["ssh", "-o", "BatchMode=yes", "-o", "ControlMaster=no", "-o", f"ControlPath={os.path.expanduser('~')}/.ssh/cm/%r@%h:%p", "bouchet", cmd]
    else:
        argv = ["bash", "-c", cmd]
    return subprocess.run(argv, stdout=stdout if stdout is not None else subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--freeze-commit", required=True, help="a commit of this repository: the methods-freeze commit (sections 4 to 7 exist); block B is not touched before it")
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/synth/parts_cluster_B"))
    ap.add_argument("--tasks", type=Path, default=Path("results/s3dfit/synth/cluster_tasks_B.tsv"))
    ap.add_argument("--remote-root", default="/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/synth_cl")
    ap.add_argument("--transport", choices=["ssh", "local"], default="ssh")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args(argv)
    r = subprocess.run(["git", "-C", a.repo, "cat-file", "-e", f"{a.freeze_commit}^{{commit}}"], capture_output=True)
    if r.returncode != 0:
        print(f"refused: {a.freeze_commit} is not a commit of this repository", file=sys.stderr)
        return 2
    scenes = [f"{ln.split(chr(9))[0]}_{ln.split(chr(9))[1]}" for ln in a.tasks.read_text().splitlines() if ln.strip()]
    cmd = (f'R={a.remote_root}; for d in $R/B/*/; do [ -d "$d" ] || continue; n=$(basename "$d"); if [ -f "$d/DONE" ]; then echo "DONE $n $(cat "$d/DONE")"; '
           f'elif [ -f "$d/FAILED" ]; then echo "FAILED $n"; fi; done; echo "#END"')
    q = remote(a, cmd, 120)
    out = q.stdout.decode(errors="replace")
    if q.returncode != 0 or "#END" not in out:
        print("the cluster did not answer", file=sys.stderr)
        return 2
    done, failed = {}, []
    for ln in out.splitlines():
        f = ln.split(" ", 2)
        if f[0] == "DONE" and len(f) == 3:
            done[f[1]] = dict(x.split("=", 1) for x in f[2].split() if "=" in x)
        elif f[0] == "FAILED":
            failed.append(f[1])
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "FETCHED_AFTER_FREEZE_COMMIT.txt").write_text(f"{a.freeze_commit}\n")
    got, bad = 0, []
    for sc in scenes:
        dest = a.out / f"{sc}.csv"
        if dest.exists():
            got += 1
            continue
        mk = done.get(sc)
        if not mk or mk.get("rc") != "0":
            continue
        tmp = a.out / f".{sc}.csv.tmp{os.getpid()}"
        with open(tmp, "wb") as fh:
            rr = remote(a, f"cat {shlex.quote(f'{a.remote_root}/B/{sc}/parts/{sc}.csv')}", 600, stdout=fh)
        if rr.returncode == 0 and tmp.stat().st_size == int(mk.get("bytes", -1)) and sha256_file(tmp) == mk.get("sha256"):
            os.replace(tmp, dest)
            got += 1
        else:
            tmp.unlink(missing_ok=True)
            bad.append(sc)
    missing = [sc for sc in scenes if not (a.out / f"{sc}.csv").exists()]
    print(f"block B: {got} of {len(scenes)} parts in {a.out}; failed tasks {sorted(failed)}; bad transfers {bad}; missing {missing}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
