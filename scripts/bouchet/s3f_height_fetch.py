#!/usr/bin/env python3
"""s3f_height_fetch.py - fetch the parts of the height read-out run from the cluster (track MAIN/s3dfit, stage 1f; docs/S3D_FIT_METHODS.md section 4.4; array job 35978446, scripts/bouchet/s3f_height.sbatch).

Each task of the array wrote its part to $R/parts/<family>_<seed>.csv and, when the part was complete, the marker $R/markers/<family>_<seed>.DONE (one line: rc, rows, lines, bytes, sha256, wall time) or .FAILED.
This script asks the cluster ONE question (the markers), then fetches every finished part ONCE, one ssh stream per part, through a temporary name, checks it against the size and sha256 of its marker, never replaces a file,
and prints counts and scene names only (it never reads a value of a part).  Run from the repo root (the ssh form is the allowed one only):

    python3 scripts/bouchet/s3f_height_fetch.py [--out results/s3dfit/synth/height/parts]

Exit 0 = every scene of the task list fetched (70 of 70), 1 = some are missing (named: failed or still running tasks), 2 = the cluster did not answer.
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
        cp = f"{os.path.expanduser('~')}/.ssh/cm/%r@%h:%p"
        # the owner's shared connection is the only way in: without its master socket a call would be a fresh login attempt, which cannot succeed and is refused by the cluster as a failed login (repeated ones could get
        # the owner's account or address blocked).  `ssh -O check` only talks to the master socket and never logs in: when it fails nothing is sent.
        if subprocess.run(["ssh", "-O", "check", "-o", f"ControlPath={cp}", "bouchet"], capture_output=True).returncode != 0:
            return subprocess.CompletedProcess([], 255, b"", b"no ssh master socket: the owner's shared connection is not up; no login was attempted")
        argv = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "ControlMaster=no", "-o", f"ControlPath={cp}", "bouchet", cmd]
    else:
        argv = ["bash", "-c", cmd]
    return subprocess.run(argv, stdout=stdout if stdout is not None else subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/synth/height/parts"))
    ap.add_argument("--tasks", type=Path, default=Path("results/s3dfit/synth/cluster_tasks_A.tsv"))
    ap.add_argument("--remote-root", default="/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/synth_cl/height")
    ap.add_argument("--transport", choices=["ssh", "local"], default="ssh")
    a = ap.parse_args(argv)
    scenes = [f"{ln.split(chr(9))[0]}_{ln.split(chr(9))[1]}" for ln in a.tasks.read_text().splitlines() if ln.strip()]
    cmd = (f'R={a.remote_root}; for f in $R/markers/*.DONE; do [ -f "$f" ] || continue; n=$(basename "$f" .DONE); echo "DONE $n $(cat "$f")"; done; '
           f'for f in $R/markers/*.FAILED; do [ -f "$f" ] || continue; echo "FAILED $(basename "$f" .FAILED)"; done; echo "#END"')
    try:
        q = remote(a, cmd, 120)
    except subprocess.TimeoutExpired:
        print("the cluster did not answer (timeout)", file=sys.stderr)
        return 2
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
            rr = remote(a, f"cat {shlex.quote(f'{a.remote_root}/parts/{sc}.csv')}", 600, stdout=fh)
        if rr.returncode == 0 and tmp.stat().st_size == int(mk.get("bytes", -1)) and sha256_file(tmp) == mk.get("sha256"):
            os.replace(tmp, dest)
            got += 1
        else:
            tmp.unlink(missing_ok=True)
            bad.append(sc)
    missing = [sc for sc in scenes if not (a.out / f"{sc}.csv").exists()]
    print(f"height read-out: {got} of {len(scenes)} parts in {a.out}; failed tasks {sorted(failed)}; bad transfers {bad}; missing {missing}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
