"""Tiny numpy helpers shared by the hull-excess fit / stats scripts (no pandas on the laptop)."""
from __future__ import annotations

import csv

import numpy as np


class T:
    """Column table from a CSV (floats where possible)."""

    def __init__(self, path=None, cols=None):
        if cols is not None:
            self.c = cols
            return
        rows = list(csv.DictReader(open(path)))
        self.c = {}
        for k in rows[0]:
            v = [r[k] for r in rows]
            try:
                self.c[k] = np.array([float(x) if x != "" else np.nan for x in v])
            except ValueError:
                self.c[k] = np.array(v, dtype=object)

    def __getitem__(self, k):
        return self.c[k]

    def __contains__(self, k):
        return k in self.c

    def __len__(self):
        return len(next(iter(self.c.values())))

    def where(self, m):
        m = np.asarray(m, bool)
        return T(cols={k: v[m] for k, v in self.c.items()})


def err(est, truth):
    return 100 * (np.asarray(est) - np.asarray(truth)) / np.asarray(truth)


def boot_diff(a, b, n=10000, seed=0):
    """Change in median APE b vs a (arrays of APE), paired bootstrap over items: (delta, lo, hi)."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    ix = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return float(np.median(b) - np.median(a)), *np.percentile(d, [2.5, 97.5])


def summary(e_new, e_ref=None):
    """Row dict: n, median APE, median signed, IQR of signed, frac APE<5, and paired stats vs e_ref (signed errors, %)."""
    e = np.asarray(e_new)
    ok = np.isfinite(e)
    r = {"n": int(ok.sum()), "medAPE": float(np.median(abs(e[ok]))), "bias": float(np.median(e[ok])),
         "iqr": float(np.subtract(*np.percentile(e[ok], [75, 25]))), "u5": float((abs(e[ok]) < 5).mean())}
    if e_ref is not None:
        er = np.asarray(e_ref)
        d, lo, hi = boot_diff(abs(er[ok]), abs(e[ok]))
        dd = abs(e[ok]) - abs(er[ok])
        r.update(d=d, lo=lo, hi=hi, worse=int((dd > 2).sum()), better=int((dd < -2).sum()))
    return r
