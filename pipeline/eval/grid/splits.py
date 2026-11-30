"""Grouped TUNE/TEST key lists for the generalization-safe grid (results/grid/GRID_PREREG.md). Deterministic; writes results/grid/keys/*.txt.

    cd pipeline && python -m eval.grid.splits
Groups: MF3D / NV-3D / mass = category; seg dev = connected component of scenes sharing an NV-3D asset; fusion = E1's category-held-out split.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import zlib
from pathlib import Path

R = Path(__file__).resolve().parents[3] / "results"
KEYS = R / "grid" / "keys"
HE = R / "error_budget" / "hull_excess"
SEG = R / "seg_upgrade" / "cluster_pull_2026-11-29" / "dev06ff8224" / "runs" / "C1"   # dev sets only (gtrain,gval,v3train,v3val); v5 and v6 are never read


def h(s: str) -> int:
    return zlib.crc32(s.encode()) % 2


def mf3d() -> dict:
    rows = list(csv.DictReader(open(HE / "mf3d.csv")))
    fit_cats = {r["category"] for r in rows if r["dev"] == "1" and r["watertight"] == "1"}      # categories of the 62-key fit set of the hidden-volume constant
    out = {}
    for r in rows:
        c = r["category"]
        out[r["key"]] = dict(group=c, split="TUNE" if (c in fit_cats or h(c) == 0) else "TEST",
                             heavy=int(r["dev"] == "1" and r["watertight"] == "1"), wt=int(r["watertight"]))
    return out


def nv3d() -> dict:
    rows = list(csv.DictReader(open(HE / "nvc.csv")))
    return {r["key"]: dict(group=r["category"], split="TUNE" if h(r["category"]) == 0 else "TEST",
                           heavy=int(h(r["key"]) == 0)) for r in rows}                      # heavy = NV-3D dev half (pose-refine tuning), crc32(key)%2==0


def seg() -> dict:
    sc = {}
    for f in sorted(glob.glob(str(SEG / "*" / "*.json"))):
        j = json.load(open(f))
        sc[f"{j['set']}:{j['scene']}"] = {g["asset"] for g in j["gt_match"]["gt_items"] if g["asset"]}
    par = {}

    def find(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for k, a in sc.items():
        for x in a:
            par[find(("s", k))] = find(("a", x))
        find(("s", k))
    comp = collections.defaultdict(list)
    for k in sc:
        comp[find(("s", k))].append(k)
    out = {}
    big = max(comp.values(), key=len)
    for cs in comp.values():
        gid = min(cs)
        sp = "TUNE" if cs is big else ("TUNE" if h(gid) == 0 else "TEST")        # the one giant component (82 scenes) goes to TUNE: conservative
        for k in cs:
            out[k] = dict(group=gid, split=sp, heavy=1)                              # every dev scene was seen in the seg track
    return out


def write(name: str, d: dict) -> None:
    KEYS.mkdir(parents=True, exist_ok=True)
    with open(KEYS / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["key", "split", "group", "heavy"] + (["wt"] if "wt" in next(iter(d.values())) else []))
        for k, v in sorted(d.items()):
            w.writerow([k, v["split"], v["group"], v["heavy"]] + ([v["wt"]] if "wt" in v else []))
    c = collections.Counter(v["split"] for v in d.values())
    g = collections.Counter(v["split"] for v in {x["group"]: x for x in d.values()}.values())
    print(name, dict(c), "groups", dict(g))


if __name__ == "__main__":
    write("mf3d", mf3d())
    write("nv3d", nv3d())
    write("seg_dev", seg())
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from eval.user_hints import e1b
    dev, held = e1b.split()
    write("fusion", {**{r["key"]: dict(group=r["cat"], split="TUNE", heavy=1) for r in dev}, **{r["key"]: dict(group=r["cat"], split="TEST", heavy=1) for r in held}})
