"""Volume tables for the silhouette-term study: several configs of the same scans, paired bootstrap against two references.

    python -m eval.pose_refine2_report mf3d RAW GT_ROOT REF1 REF2 CFG [CFG ...] [--drift-gt GTCFG]
        RAW/<cfg>/A/orbit/<key>.json (mf3d_e2e_run A), GT_ROOT/<key>/gt.json (mf3d_gt); held-out = odd categories (cells.py rule)
    python -m eval.pose_refine2_report nv3d RAW GT_DIR REF1 REF2 CFG [CFG ...] [--only dev|test]
        RAW/vol/<cfg>/A/orbit/<key>.json, GT_DIR/<key>.json (results/nv3d/e2e/raw/gt), split dev if crc32(key) % 2 == 0
    python -m eval.pose_refine2_report synth RAW REF1 REF2 CFG [CFG ...]
        RAW/<cfg>/scans/<scene>/result.json (posecorr_split_run), scene-clustered bootstrap

Columns: n, accepted (refinement kept), median APE, median signed, mean APE, <5 %, >20 %, >50 %, d median APE vs REF1 and vs REF2 [95 % CI].
accepted: run_meal result support.pose_correct.refine.mode == 'refine' (synth: result pose_correct.mode).
"""
from __future__ import annotations

import json
import re
import sys
import zlib
from pathlib import Path

import numpy as np

from eval.pose_refine_report_sets import paired_boot


def split(k: str) -> str:
    return "dev" if zlib.crc32(k.encode()) % 2 == 0 else "test"


def _load(p: Path):
    try:
        j = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return None if "error" in j else j["result"]


def table(cfgs: dict, refs: list[str], groups=None, title="") -> str:
    """cfgs: {name: (keys->signed % error, keys->accepted bool)}; common keys across ALL cfgs."""
    keys = sorted(set.intersection(*[set(v[0]) for v in cfgs.values()]))
    out = [f"\n{title} (n = {len(keys)} common)", "| cfg | n | accepted | median APE | median signed | mean APE | <5% | >20% | >50% | d vs " + " | d vs ".join(refs) + " |",
           "|---|---|---|---|---|---|---|---|---|" + "---|" * len(refs)]
    g = [groups[k] for k in keys] if groups else None
    for name, (e, acc) in cfgs.items():
        x = np.array([e[k] for k in keys]); a = abs(x)
        ds = []
        for r in refs:
            if r == name:
                ds.append("-")
            else:
                d = paired_boot(np.array([abs(cfgs[r][0][k]) for k in keys]), a, g)
                ds.append("%+.2f [%+.2f, %+.2f]" % d)
        out.append(f"| {name} | {len(keys)} | {100 * np.mean([acc.get(k, False) for k in keys]):.0f}% | {np.median(a):.2f} | {np.median(x):+.2f} | {a.mean():.2f} | "
                   f"{100 * np.mean(a < 5):.0f}% | {100 * np.mean(a > 20):.0f}% | {100 * np.mean(a > 50):.0f}% | " + " | ".join(ds) + " |")
    return "\n".join(out)


def mf3d(raw: Path, gtr: Path, names: list[str]) -> str:
    meta = {}
    for d in sorted(gtr.iterdir()):
        if (d / "gt.json").exists():
            g = json.loads((d / "gt.json").read_text())
            if not g["bowl"] and g["watertight"]:
                meta[d.name] = (re.sub(r"\(bowl\)", "", g["category"]).strip().lower(), g["mesh_vol"])
    cats = sorted({m[0] for m in meta.values()}); held = {c for i, c in enumerate(cats) if i % 2 == 1}
    cfgs = {n: ({}, {}) for n in names}
    v = lambda r: sum(i.get("volume_ml") or 0.0 for i in r["items"] if i["volume_envelope_ml"] > 0)      # noqa: E731
    for k, (cat, mv) in meta.items():
        rs = {n: _load(raw / n / "A/orbit" / f"{k}.json") for n in names}
        if any(r is None for r in rs.values()):
            continue
        for n, r in rs.items():
            cfgs[n][0][k] = 100 * (v(r) / mv - 1)
            cfgs[n][1][k] = r["support"]["pose_correct"].get("refine", {}).get("mode") == "refine"
    out = []
    for title, sel in (("MF3D held-out categories", lambda k: meta[k][0] in held), ("MF3D all", lambda k: True)):
        sub = {n: ({k: x for k, x in e.items() if sel(k)}, a) for n, (e, a) in cfgs.items()}
        out.append(table(sub, names[:2], title=title))
    return "\n".join(out)


def nv3d(root: Path, gtd: Path, names: list[str], only: str | None) -> str:
    gt = {f.stem: json.loads(f.read_text()) for f in sorted(gtd.glob("*.json"))}
    gt = {k: g for k, g in gt.items() if g["truth_src"] != "ref"}
    cfgs = {n: ({}, {}) for n in names}
    for k, g in gt.items():
        if only and split(k) != only:
            continue
        rs = {n: _load(root / "vol" / n / "A/orbit" / f"{k}.json") for n in names}
        if any(r is None for r in rs.values()):
            continue
        for n, r in rs.items():
            cfgs[n][0][k] = 100 * (r["totals"]["volume_ml"] - g["vol_gt"]) / g["vol_gt"]
            cfgs[n][1][k] = r["support"].get("pose_correct", {}).get("refine", {}).get("mode") == "refine"
    return table(cfgs, names[:2], title=f"NV-3D {only or 'all'}")


def synth(raw: Path, names: list[str]) -> str:
    cfgs = {n: ({}, {}) for n in names}
    grp = {}
    for sd in sorted((raw / names[0] / "scans").iterdir()):
        rs = {n: (raw / n / "scans" / sd.name / "result.json") for n in names}
        if not all(p.exists() for p in rs.values()):
            continue
        rs = {n: json.loads(p.read_text()) for n, p in rs.items()}
        for i in rs[names[0]]["items"]:
            if not i.get("gt_ml") or i["gt_ml"] <= 1 or i.get("off_container"):
                continue
            m = {n: next((j for j in r["items"] if j["id"] == i["id"]), None) for n, r in rs.items()}
            if any(j is None for j in m.values()):
                continue
            key = f"{sd.name}:{i['id']}"
            grp[key] = sd.name
            for n, j in m.items():
                cfgs[n][0][key] = 100 * (j["ship_auto_ml"] / i["gt_ml"] - 1)
                cfgs[n][1][key] = rs[n].get("pose_correct", {}).get("mode") == "refine"
    return table(cfgs, names[:2], groups=grp, title=f"synth v4 ({len(set(grp.values()))} scenes, scene-clustered CI)")


if __name__ == "__main__":
    kind, root = sys.argv[1], Path(sys.argv[2])
    if kind == "mf3d":
        print(mf3d(root, Path(sys.argv[3]), sys.argv[4:]))
    elif kind == "nv3d":
        args = sys.argv[4:]
        only = None
        if "--only" in args:
            i = args.index("--only"); only = args[i + 1]; args = args[:i] + args[i + 2:]
        print(nv3d(root, Path(sys.argv[3]), args, only))
    else:
        print(synth(root, sys.argv[3:]))
