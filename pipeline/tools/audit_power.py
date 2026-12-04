"""DEV dry run -> interval width projection for the CONFIRM comparison (docs/CONFIRM_PREREG.md appendix B (f), docs/FROZEN_AUDIT.md).  numpy / csv / json only.

    python pipeline/tools/audit_power.py --rows results/frozen/dev/rows_items.csv --out results/frozen/audit/power_dev [--reps 200 --inner 400 --seed 1]

Source: the 66 scored items of the 21 DEV plate scenes in the fully automatic chain (SAM 3 masks, A5 names, no oracle; capture and segmentation both differ between the arms), i.e. the quantity H1 will
measure, unlike the GT-mask projection of the draft's section 6.2.  For each N the study draws N scenes with replacement from the 21 DEV scenes (a scene keeps its items; a scene drawn twice is two clusters),
computes the paired difference of medians (FROZEN1 - BASE, strict per-item APE) and its scene-clustered percentile interval (`inner` resamples), `reps` replicates per N.  Reported: the observed interval
at N = 21, the mean half-width (10-90 % range) per N, and the normal-approximation power (SE = half-width / 1.96) against true effects.  LABEL: DEV (21 scenes, one generator, seen families): a LOWER
bound on the width a held-out set will show, not a prediction of the CONFIRM effect.
"""
from __future__ import annotations

import argparse
import csv
import json
from math import erf, sqrt
from pathlib import Path

import numpy as np

NS = (21, 50, 100, 150, 200, 255, 300)
EFFECTS = (-1.0, -2.0, -3.0, -3.3, -5.0)


def phi(z: float) -> float:
    return 0.5 * (1 + erf(z / sqrt(2)))


def load(rows: Path, a: str, b: str):
    rs = list(csv.DictReader(open(rows)))
    def arm(name):
        return {(r["scene"], int(r["gid"])): float(r["ape"]) for r in rs if r["arm"] == name}
    A, Bm = arm(a), arm(b)
    keys = sorted(set(A) & set(Bm))
    scenes = sorted({k[0] for k in keys})
    per = {s: (np.array([A[k] for k in keys if k[0] == s]), np.array([Bm[k] for k in keys if k[0] == s])) for s in scenes}
    return per


def ci(clusters: list, inner: int, rng: np.random.Generator) -> tuple[float, float, float]:
    n = len(clusters)
    xs = [c[0] for c in clusters]
    ys = [c[1] for c in clusters]
    point = float(np.median(np.concatenate(xs)) - np.median(np.concatenate(ys)))
    d = np.empty(inner)
    for k in range(inner):
        idx = rng.integers(0, n, n)
        d[k] = np.median(np.concatenate([xs[i] for i in idx])) - np.median(np.concatenate([ys[i] for i in idx]))
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def run(rows: Path, out: Path, reps: int, inner: int, seed: int, a: str = "FROZEN1", b: str = "BASE") -> dict:
    per = load(rows, a, b)
    scenes = sorted(per)
    obs = ci([per[s] for s in scenes], 10000, np.random.default_rng(0))
    res = {"arms": f"{a} - {b}", "source": str(rows), "n_dev_scenes": len(scenes), "n_dev_items": int(sum(len(per[s][0]) for s in scenes)),
           "observed_N21": {"point": obs[0], "lo": obs[1], "hi": obs[2], "half_width": (obs[2] - obs[1]) / 2}, "label": "DEV (21 plate scenes, fully automatic chain): a lower bound on the width a held-out set will show", "by_N": {}}
    rng = np.random.default_rng(seed)
    for N in NS:
        hw = []
        for _ in range(reps):
            idx = rng.integers(0, len(scenes), N)
            p, lo, hi = ci([per[scenes[i]] for i in idx], inner, rng)
            hw.append((hi - lo) / 2)
        hw = np.array(hw)
        m = float(hw.mean())
        res["by_N"][str(N)] = {"mean_half_width": m, "p10": float(np.percentile(hw, 10)), "p90": float(np.percentile(hw, 90)), "min_detectable_effect_80pct": 2.8 * m / 1.96,
                               "power": {str(e): phi(abs(e) / (m / 1.96) - 1.96) for e in EFFECTS}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=1))
    L = [f"# Projected interval width of the H1 contrast from the DEV dry run ({res['arms']}; DEV only)", "",
         f"Observed at N = 21 (66 items): {obs[0]:+.2f} [{obs[1]:+.2f}, {obs[2]:+.2f}], half-width {res['observed_N21']['half_width']:.2f} points (B = 10000, seed 0).  Resampling: {reps} replicates per N, {inner} inner resamples, seed {seed}.", "",
         "| N scenes | mean CI half-width (10-90 %) | minimum detectable effect (80 % power) | power if the true effect is " + " / ".join(f"{e:+.1f}" for e in EFFECTS) + " |", "|---|---|---|---|"]
    for N in NS:
        r = res["by_N"][str(N)]
        L.append(f"| {N} | {r['mean_half_width']:.2f} ({r['p10']:.2f}-{r['p90']:.2f}) | {r['min_detectable_effect_80pct']:.2f} | " + " / ".join(f"{r['power'][str(e)]:.2f}" for e in EFFECTS) + " |")
    L += ["", res["label"] + ".  Power = normal approximation with SE = half-width / 1.96; it is not a prediction of the CONFIRM effect (winner's curse, section 10 threat 10)."]
    out.with_suffix(".md").write_text("\n".join(L) + "\n")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--inner", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    r = run(a.rows, a.out, a.reps, a.inner, a.seed)
    print(a.out.with_suffix(".md").read_text())


if __name__ == "__main__":
    main()
