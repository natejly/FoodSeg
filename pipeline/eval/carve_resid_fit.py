"""Fit / evaluate a post-carve shell correction (volume.carve_shell_corrected_ml) on dumped items.

    python -m eval.carve_resid_fit DUMP_ROOT DECOMP_DIR SYNTH_ROWS_DIR [--beta B] [--json OUT]
DUMP_ROOT = underside_v1/dump (mf3d/items/orbit__<key>__0.npz, synth/<split>__<scene>__<id>.npz), DECOMP_DIR = eval.carve_decomp output (v4,
margin_mm per MF3D object), SYNTH_ROWS_DIR = data/footprint2_synth/c0/G (rows_{val,test}.json: auto1.0_ml, auto1.0_margin_mm, gt_ml).
Fit on MF3D dev only: minimise mean |log(pred / mesh volume)|. Synth: gt_ml > 1, on the dish, stack_frac < 0.10; leaves reported apart.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from foodscan import volume as V

RUNS = Path(__file__).resolve().parents[2] / "results/metafood3d/e2e/runs"


class Ref:
    def __init__(self, z):
        self.plane = V.Plane(z["plane_n"], float(z["plane_d"]))
        self._h = z["h"].astype(float)

    def relative_height(self, pts):
        return self._h


def feats(f, v, m_mm):
    return {"V": v, "m": m_mm}


def load(a):
    split = json.loads((RUNS / "drift_v1/split.json").read_text())
    rows = []
    for f in sorted(Path(a.decomp).glob("*.json")):
        d = json.loads(f.read_text())
        if d["key"] not in split:
            continue
        z = Path(a.dump) / "mf3d/items" / f"orbit__{d['key']}__0.npz"
        if z.exists():
            rows.append(dict(set="MF3D orbit", split={"dev": "dev", "test": "held-out"}[split[d["key"]]], gt=d["v_gt"], leaf=False,
                             **feats(z, d["v4"], d["margin_mm"])))
    sr = {}
    for sp in ("val", "test"):
        for r in json.loads((Path(a.synth) / f"rows_{sp}.json").read_text()):
            sr[(r["scene"], r["item"])] = r
    for f in sorted((Path(a.dump) / "synth").glob("*.npz")):
        sp, sc, i = f.stem.split("__")
        z = np.load(f)
        r = sr.get((sc, int(i)))
        if r is None or r["gt_ml"] <= 1 or r.get("off_container") or not (0 <= float(z["stack_frac"]) < 0.10) or not r.get("auto1.0_used"):
            continue
        leaf = r["pipe_kind"] == "leaf"
        gt = r["gt_env_ml"] if leaf else r["gt_ml"]       # leaves: envelope GT (packing fraction 0.04-0.12), as nvsynth recommends
        rows.append(dict(set="synth leaf" if leaf else "synth non-stacked", split=sp, gt=gt, leaf=leaf, **feats(f, r["auto1.0_ml"], r["auto1.0_margin_mm"])))
    return rows


def pred(r, c):
    return V.carve_shell_corrected_ml(r["V"], r["m"], c)


def stats(p, g):
    e = 100 * (np.asarray(p) - np.asarray(g)) / np.asarray(g)
    return f"{np.median(e):+.1f} / {np.median(np.abs(e)):.1f} / {np.abs(e).mean():.1f}"


def boot(rows, c, n=2000, seed=0):
    """paired bootstrap of the change in median APE (pp), corrected - baseline."""
    rng = np.random.default_rng(seed)
    g = np.array([r["gt"] for r in rows])
    a0 = np.abs(np.array([r["V"] for r in rows]) / g - 1)
    a1 = np.abs(np.array([pred(r, c) for r in rows]) / g - 1)
    d = [100 * (np.median(a1[i]) - np.median(a0[i])) for i in (rng.integers(0, len(g), len(g)) for _ in range(n))]
    return 100 * (np.median(a1) - np.median(a0)), np.percentile(d, [2.5, 97.5]), int((a1 < a0).sum()), int((a1 > a0).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump"); ap.add_argument("decomp"); ap.add_argument("synth")
    ap.add_argument("--c", type=float, default=0.7, help="shell mm (fit on the pooled dev s1-s4 adaptive runs: 0.7)")
    a = ap.parse_args()
    rows = load(a)
    dev = [r for r in rows if r["set"] == "MF3D orbit" and r["split"] == "dev"]
    cs = np.arange(0, 2.01, 0.05)
    loss = [np.mean([abs(np.log(pred(r, c) / r["gt"])) for r in dev]) for c in cs]
    print(f"e2e dev-only best c = {cs[int(np.argmin(loss))]:.2f} mm (n={len(dev)}); using c={a.c}")
    print("| set | split | n | before bias/medAPE/meanAPE | after |\n|---|---|---|---|---|")
    for s, sp in [("MF3D orbit", "dev"), ("MF3D orbit", "held-out"), ("synth non-stacked", "val"), ("synth non-stacked", "test"), ("synth non-stacked", "val+test"), ("synth leaf", "val+test")]:
        rr = [r for r in rows if r["set"] == s and (r["split"] == sp or sp == "val+test")]
        if not rr:
            continue
        g = [r["gt"] for r in rr]
        line = f"| {s} | {sp} | {len(rr)} | {stats([r['V'] for r in rr], g)} | {stats([pred(r, a.c) for r in rr], g)} |"
        if s == "synth non-stacked":
            d, ci, nb, nw = boot(rr, a.c)
            line += f"  boot dMedAPE {d:+.1f}pp CI [{ci[0]:+.1f},{ci[1]:+.1f}] better {nb} worse {nw}"
        print(line)


if __name__ == "__main__":
    main()
