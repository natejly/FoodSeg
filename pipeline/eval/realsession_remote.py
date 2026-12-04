"""Cluster side of the real-session chain (scripts/bouchet/rs_cpu.sbatch, STAGE collect).  Standard library only.

    python -m eval.realsession_remote collect --root R --m-root RM --out DIR --logs LOGDIR --jobs ID,ID,... --caps R00,R01

Gathers what the local machine needs from a finished (or failed) chain into DIR, so that ONE stream (tar over the sanctioned ssh form) brings it back and nothing large is copied:
  DIR/root/runs/<arm>/<set>/<scan>.json      the automatic-order result files (the `.lift.npz` and the saved `.masks` stay on the cluster)
  DIR/root_m/runs/<arm>/<set>/<scan>.json    the masks-first-order result files
  DIR/kcal_cache.json, kcal_cache_m.json     the kcal fallback answers of both roots
  DIR/stage_status.json                      per scan: which stage artifact exists (prep, names8b, dump, pass A, bundle, A5, pass B, run, masks, run M) and the first one that is missing
  DIR/stage_times.csv                        seconds per (stage, scan) read from the job logs of the chain (the stages print them; nothing else of a log is copied)
  DIR/accounting.psv                         sacct of the chain's jobs (elapsed, GPU, MaxRSS, state)
  DIR/sizes.json                             bytes of every stage directory (for the disk projection)
  DIR/DONE                                   written last, atomically (also when stages failed: the local side reads the status files)
Nothing here reads a volume, mass or kcal number into a log: only counts, names of files and seconds.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STAGES = ("prep", "names8b", "dump", "pass_a", "bundle", "a5", "dumpb", "run", "masks", "run_m")
ARM = "FROZEN1"

LOG_PATTERNS = [
    ("prep", re.compile(r"^prep (\S+) (\S+) .*?(\d+(?:\.\d+)?)s\s*$")),
    ("dump", re.compile(r"^dump (\S+) (\S+) (\d+(?:\.\d+)?)s \d+ prompts")),
    ("lift-a", re.compile(r"^lift-a (\S+) (\S+) \d+ items (\d+(?:\.\d+)?)s")),
    ("bundle", re.compile(r"^bundle (\S+) (\S+) \d+ instances (\d+(?:\.\d+)?)s")),
    ("dumpb", re.compile(r"^dumpb (\S+) (\S+) \[.*\] (\d+(?:\.\d+)?)s")),
    ("run", re.compile(r"^run \S+ (\S+) (\S+) \S+ (\d+(?:\.\d+)?)s items")),
    ("run-M", re.compile(r"^run-M \S+ (\S+) (\S+) \S+ (\d+(?:\.\d+)?)s items")),
]


def read_lists(root: Path, caps: list[str]) -> list[tuple[str, str, Path]]:
    out = []
    for cap in caps:
        f = root / "lists" / f"{cap}.txt"
        if not f.exists():
            continue
        for ln in f.read_text().splitlines():
            if ln.strip():
                sset, d = ln.split("\t")[:2]
                out.append((cap, sset, Path(d.strip())))
    return out


def _json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def stage_status(root: Path, m_root: Path, caps: list[str]) -> dict:
    """{scan: {"cap", "set", stage: bool..., "first_missing": stage | None, "run_status", "run_error", "run_m_status", "run_m_error"}}"""
    res: dict = {}
    a5_names: dict[str, dict] = {}
    for cap in caps:
        a5_names[cap] = _json(root / "a5" / cap / "names.json") or {}
    for cap, sset, sd in read_lists(root, caps):
        sc = sd.name
        f_run = root / "runs" / ARM / sset / f"{sc}.json"
        f_m = m_root / "runs" / ARM / sset / f"{sc}.json"
        rj, mj = _json(f_run), _json(f_m)
        st = {"cap": cap, "set": sset,
              "prep": (root / "prep" / cap / sc / "crops.npz").exists(),
              "names8b": (root / "names8b" / cap / f"{sc}.json").exists(),
              "dump": (root / "dump" / cap / f"{sc}.npz").exists(),
              "pass_a": (root / "a" / cap / sc / "pass_a.json").exists(),
              "bundle": (root / "bundle" / cap / "sam" / sc / "meta.json").exists(),
              "a5": sc in a5_names[cap],
              "dumpb": (root / "dumpb" / cap / f"{sc}.npz").exists(),
              "run": rj is not None,
              "masks": (root / "runs" / ARM / sset / f"{sc}.masks" / "instances.json").exists(),
              "run_m": mj is not None}
        # pass B holds only the A5 names that pass A did not prompt: a missing file is normal when there was none, so it is not counted as a missing stage
        st["first_missing"] = next((s for s in STAGES if s != "dumpb" and not st[s]), None)
        st["run_status"] = None if rj is None else ("error" if "error" in rj else rj.get("status"))
        st["run_error"] = None if rj is None or "error" not in rj else str(rj["error"])[:200]
        st["run_m_status"] = None if mj is None else ("error" if "error" in mj else mj.get("status"))
        st["run_m_error"] = None if mj is None or "error" not in mj else str(mj["error"])[:200]
        nf = root / "names8b_failed" / cap / f"{sc}.json"
        if nf.exists():
            d = _json(nf) or {}
            st["names8b_failed"] = str(d.get("error"))[:200]
        res[sc] = st
    return res


def dir_bytes(p: Path) -> int:
    tot = 0
    for dp, _, fns in os.walk(p):
        for fn in fns:
            try:
                tot += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return tot


def sizes(root: Path, m_root: Path) -> dict:
    out = {}
    for tag, r in (("root", root), ("root_m", m_root)):
        if not r.exists():
            continue
        for d in sorted(p for p in r.iterdir() if p.is_dir()):
            out[f"{tag}/{d.name}"] = dir_bytes(d)
    return out


def log_files(logs: Path, jobs: list[str]) -> list[Path]:
    fs = []
    for j in jobs:
        fs += sorted(logs.glob(f"rs_*-{j}.out")) + sorted(logs.glob(f"rs_*-{j}_*.out"))
    return fs


def stage_times(logs: Path, jobs: list[str]) -> list[dict]:
    rows = []
    for f in log_files(logs, jobs):
        try:
            lines = f.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for ln in lines:
            for stage, rx in LOG_PATTERNS:
                m = rx.match(ln)
                if m:
                    rows.append({"stage": stage, "cap": m.group(1), "scan": m.group(2), "seconds": float(m.group(3)), "log": f.name})
                    break
    return rows


def gpu_markers(logs: Path, jobs: list[str]) -> list[str]:
    out = []
    for f in log_files(logs, jobs):
        if not f.name.startswith("rs_gpu"):
            continue
        try:
            for ln in f.read_text(errors="replace").splitlines():
                if re.match(r"^(stage \w+:|NVIDIA|[A-Za-z0-9 ]+, \d+ MiB)", ln):
                    out.append(f"{f.name}: {ln}")
        except OSError:
            pass
    return out


def accounting(jobs: list[str]) -> str:
    if not jobs:
        return ""
    cmd = ["sacct", "-P", "-n", "-j", ",".join(jobs), "--format=JobID,JobName,Partition,AllocTRES%80,ElapsedRaw,TotalCPU,MaxRSS,State,ExitCode,Start,End,NodeList"]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"sacct failed: {e}\n"


def collect(root: Path, m_root: Path, out: Path, logs: Path, jobs: list[str], caps: list[str]) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for tag, r in (("root", root), ("root_m", m_root)):
        dst = out / tag / "runs"
        shutil.rmtree(dst, ignore_errors=True)
        for f in sorted((r / "runs").glob("*/*/*.json")) if (r / "runs").exists() else []:
            if f.name.endswith(".lift.json"):
                continue
            t = dst / f.parent.parent.name / f.parent.name
            t.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t / f.name)
    for src, name in ((root / "kcal_cache.json", "kcal_cache.json"), (m_root / "kcal_cache.json", "kcal_cache_m.json")):
        if src.exists():
            shutil.copy2(src, out / name)
    status = stage_status(root, m_root, caps)
    (out / "stage_status.json").write_text(json.dumps(status, indent=1))
    rows = stage_times(logs, jobs)
    with (out / "stage_times.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "cap", "scan", "seconds", "log"])
        w.writeheader()
        w.writerows(rows)
    (out / "gpu_markers.txt").write_text("\n".join(gpu_markers(logs, jobs)) + "\n")
    (out / "accounting.psv").write_text(accounting(jobs))
    (out / "sizes.json").write_text(json.dumps(sizes(root, m_root), indent=1))
    summary = {"scans": len(status), "first_missing": {s: v["first_missing"] for s, v in status.items() if v["first_missing"]},
               "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "jobs": jobs}
    tmp = out / "DONE.tmp"
    tmp.write_text(json.dumps(summary, indent=1))
    os.replace(tmp, out / "DONE")
    print(f"collected {len(status)} scans; {len(summary['first_missing'])} with a missing stage; {len(rows)} stage timings; DONE written")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--root", type=Path, required=True)
    c.add_argument("--m-root", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--logs", type=Path, required=True)
    c.add_argument("--jobs", default="")
    c.add_argument("--caps", required=True)
    a = ap.parse_args(argv)
    collect(a.root, a.m_root, a.out, a.logs, [j for j in a.jobs.split(",") if j], [c for c in a.caps.split(",") if c])
    return 0


if __name__ == "__main__":
    sys.exit(main())
