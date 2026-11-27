"""2x2 shell x pose-gate tables. usage: cells.py nv3d RAW_DIR GT_DIR SUF | cells.py mf3d OUT_DIR GT_ROOT
nv3d: SUF d|c ; dirs g_<SUF>_off (off,.7) g_<SUF>_o0 (off,0) g_<SUF>_g07 (gated,.7) g_<SUF> (gated,0)
mf3d: dirs off o0 g07 gate."""
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np

CELLS = ["OFF+0.7 (shipped)", "OFF+0", "GATED+0.7", "GATED+0"]


def boot(a, b, n=10000):
    rng = np.random.default_rng(0)
    a, b = np.asarray(a), np.asarray(b)
    ix = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return np.median(b) - np.median(a), *np.percentile(d, [2.5, 97.5])


def table(tag, E, applied):
    """E: (n,4) signed % in CELLS order; applied: bool (n,)"""
    out = []
    for lab, m in ((f"{tag}: all", np.ones(len(E), bool)), (f"{tag}: gate applied only", applied)):
        if m.sum() < 2:
            continue
        A = E[m]
        out.append(f"\n{lab} (n={m.sum()})\n| cell | median APE | median signed | mean APE | d median APE vs OFF+0.7 [95% CI] |\n|---|---|---|---|---|")
        for i, c in enumerate(CELLS):
            if i == 0:
                ci = "-"
            else:
                d, lo, hi = boot(abs(A[:, 0]), abs(A[:, i]))
                ci = f"{d:+.2f} [{lo:+.2f}, {hi:+.2f}]"
            out.append(f"| {c} | {np.median(abs(A[:, i])):.2f} | {np.median(A[:, i]):+.2f} | {np.mean(abs(A[:, i])):.2f} | {ci} |")
    return "\n".join(out)


def ld(p):
    p = Path(p)
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    return None if "error" in j else j["result"]


if sys.argv[1] == "nv3d":
    raw, gtd, suf = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    names = [f"g_{suf}_off", f"g_{suf}_o0", f"g_{suf}_g07", f"g_{suf}"]
    rows, ap = [], []
    for f in sorted(gtd.glob("*.json")):
        g = json.loads(f.read_text())
        if g["truth_src"] == "ref":
            continue
        R = [ld(raw / n / "A/orbit" / f.name) for n in names]
        if any(r is None for r in R):
            continue
        rows.append([100 * (r["totals"]["volume_ml"] - g["vol_gt"]) / g["vol_gt"] for r in R])
        ap.append(R[3]["support"]["pose_correct"]["mode"] == "feature")
    print(table(f"NV-3D {'drifted' if suf == 'd' else 'clean'}", np.array(rows), np.array(ap)))
else:
    out, gtr = Path(sys.argv[2]), Path(sys.argv[3])
    names = ["off", "o0", "g07", "gate"]
    rows, ap, cats = [], [], []
    for f in sorted((out / "off/A/orbit").glob("*.json")):
        R = [ld(out / n / "A/orbit" / f.name) for n in names]
        key = f.stem
        gt = json.loads((gtr / key / "gt.json").read_text())
        if any(r is None for r in R) or gt["bowl"] or not gt["watertight"]:
            continue
        v = lambda r: sum(i.get("volume_ml") or 0.0 for i in r["items"] if i["volume_envelope_ml"] > 0)
        rows.append([100 * (v(r) - gt["mesh_vol"]) / gt["mesh_vol"] for r in R])
        ap.append(R[3]["support"]["pose_correct"]["mode"] == "feature")
        cats.append(re.sub(r"\(bowl\)", "", gt["category"]).strip().lower())
    E, ap, cats = np.array(rows), np.array(ap), np.array(cats)
    uc = sorted(set(cats))
    dev = {c for i, c in enumerate(uc) if i % 2 == 0}
    held = np.array([c not in dev for c in cats])
    print(table("MF3D all", E, ap))
    print(table("MF3D held-out", E[held], ap[held]))
