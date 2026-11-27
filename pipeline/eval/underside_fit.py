"""Underside study: fit k of volume.underside_corrected_ml on MF3D dev, report before/after on held-out data.

    python -m eval.underside_fit DUMP_ROOT [--k K]
DUMP_ROOT: mf3d/items/*.npz, synth/*.npz, real/*.npz (eval.underside_dump) + synth_rows_{val,test}.json.
Needs results/metafood3d/e2e/runs/{drift_v1/split.json, integrated_v1/per_object.csv}. Fit = grid search on the
pooled orbit+top1 dev items, minimising mean |log(pred / mesh volume)|; never sees held-out MF3D or synth.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from foodscan import volume as V

RUNS = Path(__file__).resolve().parents[2] / "results/metafood3d/e2e/runs"


class Ref:      # what underside_corrected_ml needs from a Plane / Support: the dumped heights above the support
    def __init__(self, z):
        self.plane = V.Plane(z["plane_n"], float(z["plane_d"]))
        self._h = z["h"].astype(float)

    def relative_height(self, pts):
        return self._h


def pred(f, k):
    z = np.load(f)
    return V.underside_corrected_ml(float(z["env_ml"]), z["pts"].astype(float), Ref(z), k=k), float(z["env_ml"])


def load(root: Path):
    split = json.loads((RUNS / "drift_v1/split.json").read_text())
    mesh = {x["key"]: float(x["mesh_vol_ml"]) for x in csv.DictReader(open(RUNS / "integrated_v1/per_object.csv"))
            if x["mode"] == "A" and x["mesh_vol_ml"] not in ("", "nan")}
    gts = {(r["scene"], r["item"]): r["gt_ml"] for sp in ("val", "test") for r in json.loads((root / f"synth_rows_{sp}.json").read_text())
           if r["gt_ml"] > 1 and not r.get("off_container")}
    rows = []
    for f in sorted((root / "mf3d/items").glob("*.npz")):
        v, rest = f.stem.split("__", 1)
        k = rest.rsplit("__", 1)[0]
        if k in mesh and not np.isnan(mesh[k]):
            rows.append(dict(set=f"MF3D {v}", split={"dev": "dev", "test": "held-out"}[split[k]], gt=mesh[k], f=f))
    for f in sorted((root / "synth").glob("*.npz")):
        sp, sc, i = f.stem.split("__")
        z = np.load(f)
        if (sc, int(i)) in gts and 0 <= float(z["stack_frac"]) < 0.10:
            rows.append(dict(set="synth non-stacked", split=sp, gt=gts[(sc, int(i))], f=f))
    return rows


def stats(p, g):
    e = 100 * (np.asarray(p) - np.asarray(g)) / np.asarray(g)
    return f"{np.median(e):+.1f} / {np.median(np.abs(e)):.1f} / {np.abs(e).mean():.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--k", type=float, default=None)
    a = ap.parse_args()
    rows = load(a.root)
    dev = [r for r in rows if r["set"].startswith("MF3D") and r["split"] == "dev"]
    if a.k is None:
        ks = np.arange(0, 0.601, 0.01)
        loss = [np.mean([abs(np.log(pred(r["f"], k)[0] / r["gt"])) for r in dev]) for k in ks]
        a.k = float(ks[int(np.argmin(loss))])
        print(f"fitted k = {a.k:.2f} on {len(dev)} dev items (loss {min(loss):.4f})")
    cs = np.arange(0.5, 1.001, 0.005)           # comparison: one scalar c x envelope, same dev fit
    c = float(cs[int(np.argmin([np.mean([abs(np.log(c * pred(r["f"], 0)[1] / r["gt"])) for r in dev]) for c in cs]))])
    print(f"scalar comparison c = {c:.3f}")
    print("\n| set | split | n | before: bias / med APE / mean APE % | after (rim shelf, k) | scalar c x envelope |\n|---|---|---|---|---|---|")
    groups = [(s, sp) for s in ("MF3D top1", "MF3D orbit") for sp in ("dev", "held-out")] + [("synth non-stacked", s) for s in ("val", "test")]
    for s, sp in groups + [("synth non-stacked", "val+test")]:
        rr = [r for r in rows if r["set"] == s and (r["split"] == sp or sp == "val+test")]
        P = [pred(r["f"], a.k) for r in rr]
        print(f"| {s} | {sp} | {len(rr)} | {stats([p[1] for p in P], [r['gt'] for r in rr])} | {stats([p[0] for p in P], [r['gt'] for r in rr])} | {stats([c * p[1] for p in P], [r['gt'] for r in rr])} |")
    print("\nreal scans (volume mL: before -> after):")
    for f in sorted((a.root / "real").glob("*.npz")):
        p, e = pred(f, a.k)
        print(f"  {f.stem}: {e:.1f} -> {p:.1f}")


if __name__ == "__main__":
    main()
