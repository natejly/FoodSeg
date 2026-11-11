"""Pose-refine OFF vs ON on the untouched sets: MF3D A orbit and synth v4.

    python -m eval.pose_refine_report_sets mf3d  RAW/mf3d  GT_ROOT(mf3d_gt) OFF ON
    python -m eval.pose_refine_report_sets synth RAW/synth_off RAW/synth_on
    python -m eval.pose_refine_report_sets nv3d  RAW GT_DIR OFF ON            (NV-3D clean, same layout as eval.pose_refine_report)

mf3d: 125 watertight non-bowl keys, held-out = odd categories (cells.py rule); truth = gt.mesh_vol; est = sum of item volumes with envelope > 0.
synth: items with gt_ml > 1 and on the container, est = ship_auto_ml; bootstrap resamples SCENES (items within a scene are not independent).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np


def paired_boot(a, b, groups=None, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    if groups is None:
        ix = rng.integers(0, len(a), (n, len(a)))
        d = np.median(b[ix], 1) - np.median(a[ix], 1)
    else:
        g = np.asarray(groups); ug = np.unique(g); idx = [np.nonzero(g == u)[0] for u in ug]
        d = np.empty(n)
        for t in range(n):
            s = np.concatenate([idx[i] for i in rng.integers(0, len(ug), len(ug))])
            d[t] = np.median(b[s]) - np.median(a[s])
    return np.median(b) - np.median(a), *np.percentile(d, [2.5, 97.5])


def row(name, e0, e1, acc, groups=None):
    a0, a1 = abs(e0), abs(e1)
    d, lo, hi = paired_boot(a0, a1, groups)
    w = np.abs(a1 - a0)
    return (f"| {name} | {len(e0)} | {100 * acc:.0f}% | {np.median(a0):.2f} / {np.median(e0):+.2f} | {np.median(a1):.2f} / {np.median(e1):+.2f} | {d:+.2f} [{lo:+.2f}, {hi:+.2f}] | "
            f"{int(((a1 - a0) > 2).sum())} / {int(((a0 - a1) > 2).sum())} |")


HEAD = "| set | n | refine accepted | OFF median APE / signed | ON median APE / signed | d median APE ON-OFF [95% CI] | worse / better by >2 pp |\n|---|---|---|---|---|---|---|"


def load(p):
    j = json.loads(Path(p).read_text())
    return None if "error" in j else j["result"]


def mf3d(raw, gtr, off, on):
    rows = []
    for f in sorted((raw / off / "A/orbit").glob("*.json")):
        k = f.stem
        gt = json.loads((gtr / k / "gt.json").read_text())
        r0, r1 = load(f), load(raw / on / "A/orbit" / f"{k}.json")
        if r0 is None or r1 is None or gt["bowl"] or not gt["watertight"]:
            continue
        v = lambda r: sum(i.get("volume_ml") or 0.0 for i in r["items"] if i["volume_envelope_ml"] > 0)    # noqa: E731
        rows.append((re.sub(r"\(bowl\)", "", gt["category"]).strip().lower(), 100 * (v(r0) / gt["mesh_vol"] - 1), 100 * (v(r1) / gt["mesh_vol"] - 1),
                     r1["support"]["pose_correct"].get("refine", {}).get("mode") == "refine"))
    cats = sorted({r[0] for r in rows})
    held = {c for i, c in enumerate(cats) if i % 2 == 1}
    out = [HEAD]
    for name, sel in (("MF3D held-out categories", lambda r: r[0] in held), ("MF3D all", lambda r: True)):
        R = [r for r in rows if sel(r)]
        out.append(row(name, np.array([r[1] for r in R]), np.array([r[2] for r in R]), np.mean([r[3] for r in R])))
    print("\n".join(out))


def synth(off, on):
    items = []
    for sd in sorted((off / "scans").iterdir()):
        p0, p1 = sd / "result.json", on / "scans" / sd.name / "result.json"
        if not (p0.exists() and p1.exists()):
            continue
        r0, r1 = json.loads(p0.read_text()), json.loads(p1.read_text())
        acc = r1.get("pose_correct", {}).get("mode") == "refine"
        m1 = {i["id"]: i for i in r1["items"]}
        for i in r0["items"]:
            j = m1.get(i["id"])
            if j is None or not i.get("gt_ml") or i["gt_ml"] <= 1 or i.get("off_container"):
                continue
            items.append((sd.name, 100 * (i["ship_auto_ml"] / i["gt_ml"] - 1), 100 * (j["ship_auto_ml"] / i["gt_ml"] - 1), acc))
    e0, e1 = np.array([r[1] for r in items]), np.array([r[2] for r in items])
    sc = sorted({r[0] for r in items})
    acc_sc = np.mean([next(r[3] for r in items if r[0] == s) for s in sc])
    print(HEAD)
    print(row(f"synth v4 ({len(sc)} scenes, scene-clustered CI; accepted = scenes)", e0, e1, acc_sc, [r[0] for r in items]))


if __name__ == "__main__":
    if sys.argv[1] == "mf3d":
        mf3d(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5])
    elif sys.argv[1] == "synth":
        synth(Path(sys.argv[2]), Path(sys.argv[3]))
