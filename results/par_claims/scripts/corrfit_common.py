"""Shared helpers of the corrfit claims audit (results/par_claims/corrfit.json).

Nothing here fits a model.  Per-item APE = 100 |geom_vol * exp(yhat) / true_vol - 1|, the definition of eval.corrfit_fit / eval.corrfit_dual_fit.
Cluster bootstrap: clusters resampled with replacement, B draws shared by every model, draws from np.random.default_rng(seed).integers(0, K, (B, K))
over the SORTED cluster labels (the same draws as eval.corrfit_dual_fit.cluster_stats and eval.corrfit_audit_common.cluster_boot), so the numbers can be
compared with the committed ones to the last digit.

Run with  /home/nate/venvs/foodseg-cls/bin/python -I <script>  (the scripts add the repository root themselves).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
RES = REPO / "results"
OUT = REPO / "results" / "par_claims" / "corrfit_recompute"
B_DEF, SEED_DEF = 2000, 0


def ape(geom, true, yhat) -> np.ndarray:
    geom, true, yhat = (np.asarray(v, float) for v in (geom, true, yhat))
    return 100.0 * np.abs(geom * np.exp(yhat) / true - 1.0)


def signed(geom, true, yhat) -> np.ndarray:
    geom, true, yhat = (np.asarray(v, float) for v in (geom, true, yhat))
    return 100.0 * (geom * np.exp(yhat) / true - 1.0)


def pct(v):
    v = np.asarray(v, float)
    return [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]


def cluster_boot(apes: dict, clusters, pairs=(), refs=(), B: int = B_DEF, seed: int = SEED_DEF) -> dict:
    """apes {model: per-item APE (same rows)}.  Returns per model mean / median with CI, per pair (a, b) the paired delta a - b (mean and median) with CI."""
    cl = np.asarray(clusters).astype(str)
    ids = np.unique(cl)
    idx = [np.flatnonzero(cl == c) for c in ids]
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(ids), (B, len(ids)))
    dist = {m: {"mean": np.empty(B), "median": np.empty(B)} for m in apes}
    for b in range(B):
        rows = np.concatenate([idx[i] for i in picks[b]])
        for m, a in apes.items():
            v = a[rows]
            dist[m]["mean"][b] = v.mean()
            dist[m]["median"][b] = np.median(v)
    out = {"n_items": int(len(cl)), "n_clusters": int(len(ids)), "B": B, "models": {}, "pairs": {}}
    for m, a in apes.items():
        out["models"][m] = {"mean": float(a.mean()), "mean_ci": pct(dist[m]["mean"]), "median": float(np.median(a)), "median_ci": pct(dist[m]["median"])}
    plist = [(m, r) for m in apes for r in refs if r in apes and r != m] + [p for p in pairs if p[0] in apes and p[1] in apes]
    for a_, b_ in plist:
        e = {}
        for s in ("mean", "median"):
            e[s] = float(out["models"][a_][s] - out["models"][b_][s])
            e[s + "_ci"] = pct(dist[a_][s] - dist[b_][s])
        fa = pd.Series(apes[a_]).groupby(cl).mean()
        fb = pd.Series(apes[b_]).groupby(cl).mean()
        e["share_clusters_worse"] = float((fa > fb).mean())
        out["pairs"][f"{a_} - {b_}"] = e
    return out


def fmt(e: dict, k: str = "mean", d: int = 1) -> str:
    lo, hi = e[f"{k}_ci"]
    return f"{e[k]:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def fmt_pair(p: dict, k: str = "mean", d: int = 2) -> str:
    lo, hi = p[f"{k}_ci"]
    return f"{p[k]:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def dump(obj, name: str) -> Path:
    def conv(o):
        if isinstance(o, dict):
            return {str(k): conv(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [conv(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return None if not np.isfinite(o) else round(float(o), 6)
        if isinstance(o, np.integer):
            return int(o)
        return o
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(json.dumps(conv(obj), indent=1))
    return p
