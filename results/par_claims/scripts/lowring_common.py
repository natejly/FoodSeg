"""PAR/claims lowring audit: shared helpers.

An independent re-implementation (numpy + csv only; nothing is imported from eval.lowring_agg) of the paired,
scene-clustered percentile bootstrap that docs/LOW_RING.md section 0.4 declares:
  2000 resamples, seed 0, scenes resampled with replacement, all compared arms resampled jointly,
  percentile 2.5 / 97.5 of the statistic over the resamples; the statistic is a difference of medians.
The random-number convention (np.random.default_rng(0); one rng.integers(0, m, m) draw per resample over the
sorted scene list) is the one the study declares, so that identical rows give identical intervals.
"""
import csv
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
RES = REPO / "results" / "lowring"
OUTDIR = REPO / "results" / "par_claims" / "lowring_recompute"

NUM = ("convexity", "gt_ml", "total_ml", "ape", "signed", "hidden", "far", "bottom_vis", "hidden_model",
       "shell", "top", "side", "support", "neighbour", "deep")
RUNGS = ("B", "P", "NP")
K_GRID = np.round(np.arange(0.0, 2.0001, 0.05), 2)


def load(name):
    """items.csv of results/lowring/<name> -> R[arm][rung][(scene, id)] = row dict (floats converted)."""
    R = {}
    with open(RES / name / "items.csv") as f:
        for r in csv.DictReader(f):
            for c in NUM:
                v = r.get(c)
                r[c] = float(v) if v not in (None, "", "None") else None
            R.setdefault(r["arm"], {}).setdefault(r["rung"], {})[(r["scene"], int(r["id"]))] = r
    return R


def ape(r):
    return 100.0 * abs(r["total_ml"]) / r["gt_ml"]


def signed(r):
    return 100.0 * r["total_ml"] / r["gt_ml"]


def mech(r, with_bottom=False):
    v = (r["hidden"] or 0.0) + (r["far"] or 0.0) + ((r["bottom_vis"] or 0.0) if with_bottom else 0.0)
    return 100.0 * v / r["gt_ml"]


def scene_num(s):
    return int(s.lstrip("s"))


def half_of(s):
    return "A" if (scene_num(s) // 4) % 2 == 0 else "B"


def complete_scenes(R, arms, rungs=RUNGS):
    per = [{k[0] for k in R[a][g]} for a in arms for g in rungs]
    return set.intersection(*per)


def matched(R, arm, rung, base, scenes):
    return sorted(k for k in R[arm][rung] if k in R[base][rung] and k[0] in scenes)


def groups_by_scene(keys, *series):
    sc = np.array([k[0] for k in keys])
    out = []
    for s in sorted(set(sc)):
        m = sc == s
        out.append(tuple(np.asarray(v, float)[m] for v in series))
    return out


def boot(groups, stat, n=2000, seed=0):
    """groups: per scene a tuple of arrays; stat(list of concatenated arrays) -> float.  -> (point, lo, hi)."""
    k = len(groups[0])
    pt = stat([np.concatenate([g[i] for g in groups]) for i in range(k)])
    rng = np.random.default_rng(seed)
    m = len(groups)
    est = np.empty(n)
    for b in range(n):
        pick = rng.integers(0, m, m)
        est[b] = stat([np.concatenate([groups[j][i] for j in pick]) for i in range(k)])
    return float(pt), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def med_delta(s):
    return float(np.median(s[0]) - np.median(s[1]))


def med_one(s):
    return float(np.median(s[0]))


def paired(R, arm, rung, base, scenes, fn, keys=None, n=2000):
    """median fn(arm) - median fn(base) over the matched items; scene-clustered bootstrap."""
    ks = keys if keys is not None else matched(R, arm, rung, base, scenes)
    a = np.array([fn(R[arm][rung][k]) for k in ks])
    b = np.array([fn(R[base][rung][k]) for k in ks])
    g = groups_by_scene(ks, a, b)
    return {"n": len(ks), "n_scenes": len(g),
            "arm": boot(g, med_one, n), "base": boot([(x[1],) for x in g], med_one, n),
            "delta": boot(g, med_delta, n),
            "share_improved": float(np.mean(a < b)), "share_worse": float(np.mean(a > b))}


def r1(t, d=1):
    return None if t is None else [round(float(x), d) for x in t]


def frac_ml(r):
    return 0.0 if r.get("path", "carve") == "plane" else -(r.get("hidden_model") or 0.0)


def v_err(r, k):
    return r["total_ml"] + (1.0 - k) * frac_ml(r)


def fit_k(rows, grid=K_GRID):
    if not rows:
        return 1.0
    sc = np.array([np.median([100 * abs(v_err(r, k)) / r["gt_ml"] for r in rows]) for k in grid])
    best = np.flatnonzero(sc <= sc.min() + 1e-12)
    return float(grid[best[np.argmin(np.abs(grid[best] - 1.0))]])
