"""Opt-in fix estimates vs the deterministic default.  fixcells.py nv3d RAW GT d|c  |  fixcells.py mf3d OUT GTROOT"""
import json, re, sys
import numpy as np
from pathlib import Path


def boot(a, b, n=10000):
    rng = np.random.default_rng(0)
    a, b = np.asarray(a), np.asarray(b)
    ix = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return np.median(b) - np.median(a), *np.percentile(d, [2.5, 97.5])


def table(tag, names, E, mask=None):
    if mask is not None:
        E = E[mask]
    out = [f"\n{tag} (n={len(E)})\n| variant | median APE | median signed | mean APE | d median APE vs default [95% CI] | d mean APE | scans worse / better by >2 pp |\n|---|---|---|---|---|---|---|"]
    for i, n in enumerate(names):
        if i == 0:
            out.append(f"| {n} | {np.median(abs(E[:, 0])):.2f} | {np.median(E[:, 0]):+.2f} | {np.mean(abs(E[:, 0])):.2f} | - | - | - |")
        else:
            d, lo, hi = boot(abs(E[:, 0]), abs(E[:, i]))
            dd = abs(E[:, i]) - abs(E[:, 0])
            out.append(f"| {n} | {np.median(abs(E[:, i])):.2f} | {np.median(E[:, i]):+.2f} | {np.mean(abs(E[:, i])):.2f} | {d:+.2f} [{lo:+.2f}, {hi:+.2f}] | {dd.mean():+.2f} | {int((dd > 2).sum())} / {int((dd < -2).sum())} |")
    return "\n".join(out)


def ld(p):
    p = Path(p)
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    return None if "error" in j else j["result"]


VARS = ["default (hard switch)", "shell taper 0.5 mm", "shell taper 1 mm", "margin cap 4.5 + taper 1"]
if sys.argv[1] == "nv3d":
    raw, gtd, s = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    names = [f"g_{s}_det" if s == "d" else "g_c_det", f"g_{s}_t05", f"g_{s}_t1", f"g_{s}_cap"]
    rows, marg = [], []
    for f in sorted(gtd.glob("*.json")):
        g = json.loads(f.read_text())
        if g["truth_src"] == "ref":
            continue
        R = [ld(raw / n / "A/orbit" / f.name) for n in names]
        if any(r is None for r in R):
            continue
        rows.append([100 * (r["totals"]["volume_ml"] - g["vol_gt"]) / g["vol_gt"] for r in R]); marg.append(R[0]["support"]["carve"]["margin_mm"])
    E, M = np.array(rows), np.array(marg)
    lab = "NV-3D drifted" if s == "d" else "NV-3D clean"
    print(table(lab + ": all", VARS, E))
    print(table(lab + ": default margin within 0.5 mm of 4.5", VARS, E, np.abs(M - 4.5) < 0.5))
    print(table(lab + ": default margin > 4.5 (no shell)", VARS, E, M > 4.5))
    print(table(lab + ": default margin <= 4.5 (shell)", VARS, E, M <= 4.5))
else:
    out, gtr = Path(sys.argv[2]), Path(sys.argv[3])
    names = ["det", "t05", "t1", "cap"]
    rows, cats = [], []
    for f in sorted((out / "det/A/orbit").glob("*.json")):
        R = [ld(out / n / "A/orbit" / f.name) for n in names]
        gt = json.loads((gtr / f.stem / "gt.json").read_text())
        if any(r is None for r in R) or gt["bowl"] or not gt["watertight"]:
            continue
        v = lambda r: sum(i.get("volume_ml") or 0.0 for i in r["items"] if i["volume_envelope_ml"] > 0)
        rows.append([100 * (v(r) - gt["mesh_vol"]) / gt["mesh_vol"] for r in R])
        cats.append(re.sub(r"\(bowl\)", "", gt["category"]).strip().lower())
    E, cats = np.array(rows), np.array(cats)
    uc = sorted(set(cats)); dev = {c for i, c in enumerate(uc) if i % 2 == 0}
    held = np.array([c not in dev for c in cats])
    print(table("MF3D all", VARS, E)); print(table("MF3D held-out", VARS, E, held))
