"""Cluster side of the real-session chain (scripts/bouchet/rs_cpu.sbatch, rs_gpu.sbatch).  Standard library only.

    python -m eval.realsession_remote collect --root R --m-root RM [--tv-root TV] --out DIR --logs LOGDIR --jobs ID,ID,... --caps G00,F00
    python -m eval.realsession_remote needs --root R --m-root RM --caps G00 --what names8b|a5|price      exit 0 = a stage has work, 10 = nothing to do, anything else = treat as work

`collect` gathers what the local machine needs from a finished (or failed) chain into DIR, so that ONE stream (tar over the sanctioned ssh form) brings it back and nothing large is copied:
  DIR/root/runs/<arm>/<set>/<scan>.json      the automatic-order result files of every arm (the `.lift.npz` and the saved `.masks` stay on the cluster)
  DIR/root_m/runs/<arm>/<set>/<scan>.json    the masks-first-order result files
  DIR/tv/<order>/<arm>/<set>/<scan>.json     the three-volume readout of stage rs_tv (shipped gate, forced carving, plane closing per item; eval.realsession_threevol; amendment A3 point 6)
  DIR/kcal_cache.json, kcal_cache_m.json     the kcal fallback answers of both roots
  DIR/stage_status.json                      per scan: which stage artifact exists and the first one that is missing, for each pipeline (frozen: FROZEN1 / SEG, shipped: CAP / BASE)
  DIR/stage_times.csv                        seconds per (stage, arm, scan) read from the job logs of the chain (the stages print them; nothing else of a log is copied)
  DIR/accounting.psv                         sacct of the chain's jobs (elapsed, GPU, MaxRSS, state)
  DIR/sizes.json                             bytes of every stage directory (for the disk projection)
  DIR/DONE                                   written last, atomically (also when stages failed: the local side reads the status files)
Nothing here reads a volume, mass or kcal number into a log: only counts, names of files and seconds.

A capture tag (cap) holds scans of ONE mode: G00, G01, ... guided scans (arms FROZEN1 / CAP), F00, F01, ... free scans (arms SEG / BASE).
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

FAMILIES = {"frozen": ("FROZEN1", "SEG"), "shipped": ("CAP", "BASE")}          # (arm of a guided scan, arm of a free scan)
FROZEN_STAGES = ("prep", "names8b", "dump", "pass_a", "bundle", "a5", "run", "masks", "run_m")
SHIPPED_STAGES = ("prep", "names8b", "dump", "run", "masks", "run_m")

LOG_PATTERNS = [
    ("prep", re.compile(r"^prep (?P<cap>\S+) (?P<scan>\S+) .*?(?P<sec>\d+(?:\.\d+)?)s\s*$")),
    ("dump", re.compile(r"^dump (?P<cap>\S+) (?P<scan>\S+) (?P<sec>\d+(?:\.\d+)?)s \d+ prompts")),
    ("lift-a", re.compile(r"^lift-a (?P<cap>\S+) (?P<scan>\S+) \d+ items (?P<sec>\d+(?:\.\d+)?)s")),
    ("bundle", re.compile(r"^bundle (?P<cap>\S+) (?P<scan>\S+) \d+ instances (?P<sec>\d+(?:\.\d+)?)s")),
    ("dumpb", re.compile(r"^dumpb (?P<cap>\S+) (?P<scan>\S+) \[.*\] (?P<sec>\d+(?:\.\d+)?)s")),
    ("run", re.compile(r"^run (?P<arm>\S+) (?P<cap>\S+) (?P<scan>\S+) \S+ (?P<sec>\d+(?:\.\d+)?)s items")),
    ("run-M", re.compile(r"^run-M (?P<arm>\S+) (?P<cap>\S+) (?P<scan>\S+) \S+ (?P<sec>\d+(?:\.\d+)?)s items")),
]


def arm_of(cap: str, family: str) -> str:
    return FAMILIES[family][0 if cap.startswith("G") else 1]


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


def _status_of(j: dict | None) -> str | None:
    return None if j is None else ("error" if "error" in j else j.get("status"))


def stage_status(root: Path, m_root: Path, caps: list[str]) -> dict:
    """{scan: {"cap", "set", prep, names8b, dump, pass_a, bundle, a5, dumpb, "frozen": {...}, "shipped": {...}, "first_missing_frozen", "first_missing_shipped"}}"""
    res: dict = {}
    a5_names: dict[str, dict] = {}
    for cap in caps:
        a5_names[cap] = _json(root / "a5" / cap / "names.json") or {}
    for cap, sset, sd in read_lists(root, caps):
        sc = sd.name
        st = {"cap": cap, "set": sset,
              "prep": (root / "prep" / cap / sc / "crops.npz").exists(),
              "names8b": (root / "names8b" / cap / f"{sc}.json").exists(),
              "dump": (root / "dump" / cap / f"{sc}.npz").exists(),
              "pass_a": (root / "a" / cap / sc / "pass_a.json").exists(),
              "bundle": (root / "bundle" / cap / "sam" / sc / "meta.json").exists(),
              "a5": sc in a5_names[cap],
              "dumpb": (root / "dumpb" / cap / f"{sc}.npz").exists()}
        for fam in FAMILIES:
            arm = arm_of(cap, fam)
            rj = _json(root / "runs" / arm / sset / f"{sc}.json")
            mj = _json(m_root / "runs" / arm / sset / f"{sc}.json")
            st[fam] = {"arm": arm, "run": rj is not None, "masks": (root / "runs" / arm / sset / f"{sc}.masks" / "instances.json").exists(), "run_m": mj is not None,
                       "run_status": _status_of(rj), "run_error": None if rj is None or "error" not in rj else str(rj["error"])[:200],
                       "run_m_status": _status_of(mj), "run_m_error": None if mj is None or "error" not in mj else str(mj["error"])[:200]}
        # pass B holds only the A5 names that pass A did not prompt: a missing file is normal when there was none, so it is not counted as a missing stage
        for fam, stages in (("frozen", FROZEN_STAGES), ("shipped", SHIPPED_STAGES)):
            flat = {**st, **{k: st[fam][k] for k in ("run", "masks", "run_m")}}
            st[f"first_missing_{fam}"] = next((s for s in stages if not flat[s]), None)
        st["first_missing"] = st["first_missing_frozen"] or st["first_missing_shipped"]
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


JOB_PREFIXES = ("rs_", "rsub_")        # the chain's job names: rs_ (the session, realready), rsub_ (the frame-subsampling measurement, realsub; rs_chain.sh JOB_PREFIX)


def log_files(logs: Path, jobs: list[str]) -> list[Path]:
    fs = []
    for j in jobs:
        fs += sorted(f for f in list(logs.glob(f"*-{j}.out")) + list(logs.glob(f"*-{j}_*.out")) if f.name.startswith(JOB_PREFIXES))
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
                    g = m.groupdict()
                    rows.append({"stage": stage, "arm": g.get("arm") or "", "cap": g["cap"], "scan": g["scan"], "seconds": float(g["sec"]), "log": f.name})
                    break
    return rows


def namer_times(root: Path, caps: list[str]) -> list[dict]:
    """The 8B namer prints no time, but its result file records it (`seconds`)."""
    rows = []
    for cap, _, sd in read_lists(root, caps):
        j = _json(root / "names8b" / cap / f"{sd.name}.json")
        if j and isinstance(j.get("seconds"), (int, float)):
            rows.append({"stage": "names8b", "arm": "", "cap": cap, "scan": sd.name, "seconds": float(j["seconds"]), "log": f"names8b/{cap}/{sd.name}.json"})
    return rows


def gpu_markers(logs: Path, jobs: list[str]) -> list[str]:
    out = []
    for f in log_files(logs, jobs):
        if not f.name.startswith(tuple(p + "gpu" for p in JOB_PREFIXES)):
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


TV_ORDERS = ("automatic", "masks-first")


def collect_tv(tv_root: Path | None, out: Path) -> int:
    """The three-volume readout files of stage rs_tv (eval.realsession_threevol: TV/<order>/<arm>/<set>/<scan>.json, small) -> OUT/tv/...; the stage's work folder stays on the cluster."""
    dst = out / "tv"
    shutil.rmtree(dst, ignore_errors=True)
    n = 0
    if tv_root and Path(tv_root).exists():
        for f in sorted(Path(tv_root).glob("*/*/*/*.json")):
            rel = f.relative_to(tv_root)
            if rel.parts[0] not in TV_ORDERS:
                continue
            (dst / rel.parent).mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst / rel)
            n += 1
    return n


def collect(root: Path, m_root: Path, out: Path, logs: Path, jobs: list[str], caps: list[str], tv_root: Path | None = None) -> dict:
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
    n_tv = collect_tv(tv_root, out)
    status = stage_status(root, m_root, caps)
    (out / "stage_status.json").write_text(json.dumps(status, indent=1))
    rows = stage_times(logs, jobs) + namer_times(root, caps)
    with (out / "stage_times.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "arm", "cap", "scan", "seconds", "log"])
        w.writeheader()
        w.writerows(rows)
    (out / "gpu_markers.txt").write_text("\n".join(gpu_markers(logs, jobs)) + "\n")
    (out / "accounting.psv").write_text(accounting(jobs))
    (out / "sizes.json").write_text(json.dumps(sizes(root, m_root), indent=1))
    summary = {"scans": len(status), "first_missing": {s: [v["first_missing_frozen"], v["first_missing_shipped"]] for s, v in status.items() if v["first_missing"]},
               "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "jobs": jobs}
    tmp = out / "DONE.tmp"
    tmp.write_text(json.dumps(summary, indent=1))
    os.replace(tmp, out / "DONE")
    print(f"collected {len(status)} scans; {len(summary['first_missing'])} with a missing stage; {len(rows)} stage timings; {n_tv} three-volume readout file(s); DONE written")
    return summary


# ------------------------------------------------------------------------------------------------------------------------------ does a GPU stage have work?
def needs(root: Path, m_root: Path, caps: list[str], what: str) -> tuple[bool, str]:
    """names8b: a scan has crops but no dump yet (the 8B namer, then the SAM 3 dump, have work).  a5: a scan has a bundle but no A5 names yet.  price: an item of a run file of either root has the
    flagged generic nutrition (the stage asks the LLM for exactly those items).  Conservative: when in doubt the answer is 'work'."""
    units = read_lists(root, caps)
    if what == "names8b":
        todo = [sd.name for cap, _, sd in units if (root / "prep" / cap / sd.name / "crops.npz").exists() and not (root / "dump" / cap / f"{sd.name}.npz").exists()
                and not (root / "names8b" / cap / f"{sd.name}.json").exists()]
        return bool(todo), f"{len(todo)} scan(s) without the 8B names"
    if what == "a5":
        names = {cap: _json(root / "a5" / cap / "names.json") or {} for cap in caps}
        todo = [sd.name for cap, _, sd in units if (root / "bundle" / cap / "sam" / sd.name / "meta.json").exists() and sd.name not in names[cap]]
        return bool(todo), f"{len(todo)} scan(s) with a bundle and no A5 names"
    if what == "price":
        n = 0
        for r in (root, m_root):
            for f in sorted((r / "runs").glob("*/*/*.json")) if (r / "runs").exists() else []:
                if f.name.endswith(".lift.json"):
                    continue
                j = _json(f)
                for it in (j or {}).get("items", []) or []:
                    prov = (it.get("nutrition_provenance") or {}).get("kind")
                    if prov in ("generic", "none") and it.get("mass_g") is not None and it.get("name") != "food":
                        n += 1
        return n > 0, f"{n} item(s) priced with the generic fallback"
    raise ValueError(what)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--root", type=Path, required=True)
    c.add_argument("--m-root", type=Path, required=True)
    c.add_argument("--tv-root", type=Path, help="the three-volume readout root of stage rs_tv (optional)")
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--logs", type=Path, required=True)
    c.add_argument("--jobs", default="")
    c.add_argument("--caps", required=True)
    n = sub.add_parser("needs")
    n.add_argument("--root", type=Path, required=True)
    n.add_argument("--m-root", type=Path, required=True)
    n.add_argument("--caps", required=True)
    n.add_argument("--what", required=True, choices=["names8b", "a5", "price"])
    a = ap.parse_args(argv)
    caps = [c for c in a.caps.split(",") if c]
    if a.cmd == "collect":
        collect(a.root, a.m_root, a.out, a.logs, [j for j in a.jobs.split(",") if j], caps, a.tv_root)
        return 0
    todo, why = needs(a.root, a.m_root, caps, a.what)
    print(f"needs {a.what}: {'yes' if todo else 'no'} ({why})")
    return 0 if todo else 10


if __name__ == "__main__":
    sys.exit(main())
