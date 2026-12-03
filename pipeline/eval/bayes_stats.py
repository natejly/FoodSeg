"""Scene-clustered bootstrap helpers for the bayesfuse scoring (numpy / scipy only).

Every statistic is a function of per-item arrays; the unit of resampling is the SCENE (2000 resamples, seed 0, percentile 95 % CI, docs/BAYES_FUSION.md 0.1).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata, spearmanr

B_DEFAULT = 2000


def group_index(scenes) -> tuple[list, np.ndarray]:
    u, inv = np.unique(np.asarray(scenes), return_inverse=True)
    return list(u), inv


def boot(scenes, arrays: dict, fn, B: int = B_DEFAULT, seed: int = 0):
    """fn(**{name: concatenated resampled array}) -> float or tuple of floats; returns (point estimate, lo, hi) (each a float or tuple)."""
    u, inv = group_index(scenes)
    idx = [np.nonzero(inv == k)[0] for k in range(len(u))]
    rng = np.random.default_rng(seed)
    full = fn(**{k: np.asarray(v) for k, v in arrays.items()})
    vals = []
    for _ in range(B):
        pick = rng.integers(0, len(u), len(u))
        ii = np.concatenate([idx[p] for p in pick])
        try:
            vals.append(fn(**{k: np.asarray(v)[ii] for k, v in arrays.items()}))
        except Exception:                                                                       # noqa: BLE001
            vals.append(np.nan)
    V = np.array(vals, float)
    if V.ndim == 1:
        return float(full), float(np.nanpercentile(V, 2.5)), float(np.nanpercentile(V, 97.5))
    f = np.atleast_1d(full)
    return tuple(float(x) for x in f), tuple(float(x) for x in np.nanpercentile(V, 2.5, axis=0)), tuple(float(x) for x in np.nanpercentile(V, 97.5, axis=0))


def fmt(t, d: int = 1) -> str:
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def ape(est, gt):
    return 100.0 * np.abs(np.asarray(est) - np.asarray(gt)) / np.asarray(gt)


def signed(est, gt):
    return 100.0 * (np.asarray(est) - np.asarray(gt)) / np.asarray(gt)


def paired_table(scenes, a_est, b_est, gt, B: int = B_DEFAULT) -> dict:
    """A vs B estimates of the same items: median APE and signed bias of each, delta of medians (A - B), median of paired item differences, share improved."""
    ap_a, ap_b = ape(a_est, gt), ape(b_est, gt)
    sg_a, sg_b = signed(a_est, gt), signed(b_est, gt)
    out = {"n": int(len(gt)), "n_scenes": int(len(set(scenes)))}
    out["ape_a"] = boot(scenes, {"x": ap_a}, lambda x: np.median(x), B)
    out["ape_b"] = boot(scenes, {"x": ap_b}, lambda x: np.median(x), B)
    out["sg_a"] = boot(scenes, {"x": sg_a}, lambda x: np.median(x), B)
    out["sg_b"] = boot(scenes, {"x": sg_b}, lambda x: np.median(x), B)
    out["d_ape"] = boot(scenes, {"a": ap_a, "b": ap_b}, lambda a, b: np.median(a) - np.median(b), B)
    out["d_ape_item"] = boot(scenes, {"a": ap_a, "b": ap_b}, lambda a, b: np.median(a - b), B)
    out["d_ape_mean"] = boot(scenes, {"a": ap_a, "b": ap_b}, lambda a, b: np.mean(a - b), B)
    out["d_sg"] = boot(scenes, {"a": sg_a, "b": sg_b}, lambda a, b: np.median(a) - np.median(b), B)
    out["improved"] = float(np.mean(ap_a < ap_b))
    return out


def rule_verdict(deltas: list[tuple[float, float, float]], tie_pts: float = 3.0) -> str:
    """SURFACE_BIAS 0.4 rule over the rungs: beats = CI excludes 0 on the improving (negative) side at >= 2 of the rungs and no rung significantly worse among the rest;
    worse = CI excludes 0 on the worsening side at >= 2 rungs; tie = every CI includes 0 and |delta| < tie_pts; else mixed."""
    better = sum(1 for d in deltas if d[2] < 0)
    worse = sum(1 for d in deltas if d[1] > 0)
    if better >= 2 and worse == 0:
        return "beats"
    if worse >= 2 and better == 0:
        return "worse"
    if better == 0 and worse == 0 and all(abs(d[0]) < tie_pts for d in deltas):
        return "tie"
    return "mixed"


def auroc(score, label) -> float:
    s, y = np.asarray(score, float), np.asarray(label, bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = rankdata(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def spearman(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        return float("nan")
    return float(spearmanr(a[ok], b[ok]).statistic)


def prec_rec(flag, label) -> tuple[float, float]:
    f, y = np.asarray(flag, bool), np.asarray(label, bool)
    tp = int((f & y).sum())
    return (tp / max(int(f.sum()), 1), tp / max(int(y.sum()), 1))
