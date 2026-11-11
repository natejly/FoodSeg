"""Scoring helpers: APE statistics and paired bootstrap of the change in median APE (resampling items; scenes when `groups` is given)."""
from __future__ import annotations

import numpy as np


def ape(est, truth):
    est, truth = np.asarray(est, float), np.asarray(truth, float)
    return np.abs(est / truth - 1) * 100


def signed(est, truth):
    return (np.asarray(est, float) / np.asarray(truth, float) - 1) * 100


def summarize(est, truth) -> dict:
    a, s = ape(est, truth), signed(est, truth)
    return dict(n=int(len(a)), med_ape=float(np.median(a)), med_signed=float(np.median(s)), mean_signed=float(np.mean(s)), mean_ape=float(np.mean(a)),
                p90=float(np.percentile(a, 90)), lt5=float((a < 5).mean() * 100), iqr_signed=float(np.percentile(s, 75) - np.percentile(s, 25)))


def boot_delta(est_a, est_b, truth, groups=None, n_boot: int = 10000, seed: int = 0):
    """(delta, lo, hi): median APE(a) - median APE(b), 95 % paired bootstrap CI. Negative = a better than b."""
    aa, ab = ape(est_a, truth), ape(est_b, truth)
    rng = np.random.default_rng(seed)
    if groups is None:
        idx = rng.integers(0, len(aa), (n_boot, len(aa)))
        d = np.median(aa[idx], 1) - np.median(ab[idx], 1)
    else:
        g = np.asarray(groups)
        ug = np.unique(g)
        members = [np.nonzero(g == u)[0] for u in ug]
        d = np.empty(n_boot)
        for i in range(n_boot):
            pick = rng.integers(0, len(ug), len(ug))
            ix = np.concatenate([members[p] for p in pick])
            d[i] = np.median(aa[ix]) - np.median(ab[ix])
    return float(np.median(aa) - np.median(ab)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def fmt_row(name, est, truth, ref=None, groups=None) -> str:
    s = summarize(est, truth)
    cells = [name, str(s["n"]), f"{s['med_ape']:.2f}", f"{s['med_signed']:+.2f}", f"{s['mean_signed']:+.2f}", f"{s['mean_ape']:.2f}", f"{s['p90']:.1f}", f"{s['lt5']:.0f}"]
    for r in (ref or []):
        d, lo, hi = boot_delta(est, r, truth, groups)
        cells.append(f"{d:+.2f} [{lo:+.2f}, {hi:+.2f}]")
    return "| " + " | ".join(cells) + " |"
