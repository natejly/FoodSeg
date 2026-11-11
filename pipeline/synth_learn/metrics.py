"""Shared volume-error metrics: APE summary, scene-clustered bootstrap (10000, seed 0), paired deltas, breakdown tables.  numpy / pandas only."""
from __future__ import annotations

import numpy as np
import pandas as pd

B_DEFAULT, SEED = 10000, 0


def summarize(est, gt) -> dict:
    """median APE, signed bias (median of est/gt-1), mean APE, p90 APE, share of items with APE < 5/10/20 %.  All in fractions."""
    est, gt = np.asarray(est, float), np.asarray(gt, float)
    rel = est / gt - 1
    a = np.abs(rel)
    if len(a) == 0:
        return {"n": 0}
    return {"n": int(len(a)), "med_ape": float(np.median(a)), "bias": float(np.median(rel)), "mean_ape": float(a.mean()),
            "p90_ape": float(np.percentile(a, 90)), "f5": float((a < .05).mean()), "f10": float((a < .10).mean()), "f20": float((a < .20).mean())}


def _scene_index(groups):
    g = np.asarray(groups)
    u, inv = np.unique(g, return_inverse=True)
    return [np.flatnonzero(inv == i) for i in range(len(u))]


def boot_idx(groups, B=B_DEFAULT, seed=SEED):
    """Yield B index arrays: scenes resampled with replacement, all items of a drawn scene kept (same stream for equal args => paired)."""
    sc = _scene_index(groups)
    rng = np.random.default_rng(seed)
    for _ in range(B):
        yield np.concatenate([sc[i] for i in rng.integers(0, len(sc), len(sc))])


def boot_ci(groups, fn, B=B_DEFAULT, seed=SEED):
    """fn(idx)->float; returns (point, lo, hi), 95 % percentile CI of the scene-clustered bootstrap."""
    pt = fn(np.arange(len(groups)))
    v = np.array([fn(ix) for ix in boot_idx(groups, B, seed)])
    return float(pt), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def med_ape_ci(est, gt, groups, B=B_DEFAULT, seed=SEED):
    a = np.abs(np.asarray(est, float) / np.asarray(gt, float) - 1)
    return boot_ci(groups, lambda ix: np.median(a[ix]), B, seed)


def paired_delta(est, base, gt, groups, B=B_DEFAULT, seed=SEED, stat="med_ape"):
    """est minus base on the same items (negative = est better): median APE, or stat='mean_ape'.  Returns (delta, lo, hi), paired scene-clustered bootstrap."""
    gt = np.asarray(gt, float)
    ae, ab = np.abs(np.asarray(est, float) / gt - 1), np.abs(np.asarray(base, float) / gt - 1)
    f = np.median if stat == "med_ape" else np.mean
    return boot_ci(groups, lambda ix: f(ae[ix]) - f(ab[ix]), B, seed)


def size_tercile(gt):
    q = np.quantile(gt, [1 / 3, 2 / 3])
    return np.where(gt <= q[0], "small", np.where(gt <= q[1], "mid", "large"))


def alt_gt(df) -> np.ndarray:
    """Alternative GT: envelope volume for leafy items (source procedural_leaves), the shipped solid volume otherwise."""
    return np.where(df["lbl_source"].astype(str) == "procedural_leaves", df["lbl_env_ml"], df["lbl_gt_ml"]).astype(float)


def breakdown(df: pd.DataFrame, est, name: str = "est") -> pd.DataFrame:
    """Rows: all / alt-GT / leaf / kinds / isolated vs stacked (n_neighbours == 0) / size tercile (of GT); columns of summarize()."""
    est = np.asarray(est, float)
    gt = df["lbl_gt_ml"].to_numpy(float)
    ones = np.ones(len(df), bool)
    leaf = (df["lbl_source"].astype(str) == "procedural_leaves").to_numpy()
    iso = (df["n_neighbours"].fillna(0) == 0).to_numpy()
    t = size_tercile(gt)
    rows = [("all", ones, gt), ("all_altGT", ones, alt_gt(df)), ("leaf_solidGT", leaf, gt), ("leaf_altGT", leaf, alt_gt(df)), ("non_leaf", ~leaf, gt)]
    rows += [(f"kind={k}", (df["kind"] == k).to_numpy(), gt) for k in sorted(df["kind"].unique())]
    rows += [("isolated", iso, gt), ("stacked", ~iso, gt), ("isolated_non_leaf", iso & ~leaf, gt), ("stacked_non_leaf", ~iso & ~leaf, gt)]
    rows += [(f"size={s}", t == s, gt) for s in ("small", "mid", "large")]
    return pd.DataFrame([{"name": name, "subset": lab, **summarize(est[m], g[m])} for lab, m, g in rows if m.sum()])
