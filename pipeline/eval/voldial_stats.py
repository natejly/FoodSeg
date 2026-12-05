"""voldial_stats: the statistics of the volume-dial study (docs/VOL_DIAL.md section 0.4).  numpy only.

Cluster bootstrap with the food CATEGORY as the cluster: 95 % percentile intervals, B = 10 000 replicates, seeded (default_rng(20261206)).  The draws are generated once for a category list (`Boot`) and the SAME draws serve
every configuration, every sensor and every statistic of a replicate, so differences are paired.  A replicate is a vector of integer multiplicities per category; a statistic of a replicate is computed from row weights
(the multiplicity of the row's category): the weighted median reproduces numpy's median of the pooled resampled sample exactly (middle element(s) of the weighted order statistic), means and through-origin slopes use
per-category sums.  `ape` / `signed` are the per-item errors of 0.4.
"""
from __future__ import annotations

import numpy as np

SEED = 20261206
B_DEFAULT = 10_000
BANDS = (0.0, 10.0, 20.0, 40.0, 80.0, 160.0, np.inf)
BAND_LABELS = ("[0,10)", "[10,20)", "[20,40)", "[40,80)", "[80,160)", "[160,inf)")
CHUNK = 250


def ape(v, vt):
    v, vt = np.asarray(v, float), np.asarray(vt, float)
    return 100.0 * np.abs(v - vt) / vt


def signed(v, vt):
    v, vt = np.asarray(v, float), np.asarray(vt, float)
    return 100.0 * (v - vt) / vt


def band_index(vt) -> np.ndarray:
    """Index of the size band of the TRUE volume (closed on the left)."""
    return np.searchsorted(np.asarray(BANDS[1:-1]), np.asarray(vt, float), side="right")


def band_label(vt) -> np.ndarray:
    return np.asarray(BAND_LABELS, dtype=object)[band_index(vt)]


def median(x) -> float:
    x = np.asarray(x, float)
    return float(np.median(x)) if len(x) else float("nan")


class Boot:
    """Category-cluster bootstrap draws for a fixed category list.  `cats` is the list of ALL clusters of the analysis (sorted unique labels); rows are mapped to a cluster index by `index(labels)`."""

    def __init__(self, cats, B: int = B_DEFAULT, seed: int = SEED):
        self.cats = sorted({str(c) for c in cats})
        self.pos = {c: i for i, c in enumerate(self.cats)}
        self.B, self.seed = int(B), int(seed)
        C = len(self.cats)
        if C == 0:
            raise ValueError("no categories")
        rng = np.random.default_rng(self.seed)
        draws = rng.integers(0, C, size=(self.B, C))
        M = np.zeros((self.B, C), dtype=np.int32)
        np.add.at(M, (np.arange(self.B)[:, None], draws), 1)
        self.M = M

    def index(self, labels) -> np.ndarray:
        return np.array([self.pos[str(c)] for c in labels], dtype=np.int64)

    # ---- statistics of every replicate
    def median(self, x, ci) -> np.ndarray:
        x = np.asarray(x, float)
        order = np.argsort(x, kind="stable")
        xs, cs = x[order], np.asarray(ci)[order]
        out = np.full(self.B, np.nan)
        for s in range(0, self.B, CHUNK):
            W = self.M[s:s + CHUNK][:, cs]
            cum = np.cumsum(W, axis=1)
            tot = cum[:, -1]
            k1, k2 = (tot + 1) // 2, tot // 2 + 1
            i1 = (cum >= k1[:, None]).argmax(axis=1)
            i2 = (cum >= k2[:, None]).argmax(axis=1)
            r = (xs[i1] + xs[i2]) / 2.0
            r[tot == 0] = np.nan
            out[s:s + CHUNK] = r
        return out

    def _sums(self, ci, *cols):
        C = len(self.cats)
        return [np.bincount(ci, weights=np.asarray(c, float), minlength=C) for c in cols]

    def mean(self, x, ci) -> np.ndarray:
        sx, n = self._sums(ci, x, np.ones(len(x)))
        den = self.M @ n
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.M @ sx) / den

    def slope_origin(self, x, y, ci) -> np.ndarray:
        """Through-origin least squares slope of y on x: sum(xy) / sum(xx), per replicate."""
        sxy, sxx = self._sums(ci, np.asarray(x, float) * np.asarray(y, float), np.asarray(x, float) ** 2)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.M @ sxy) / (self.M @ sxx)

    def slope_ols(self, x, y, ci) -> np.ndarray:
        """Ordinary least squares slope (with intercept) of y on x, per replicate."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        n, sx, sy, sxx, sxy = self._sums(ci, np.ones(len(x)), x, y, x * x, x * y)
        N, SX, SY, SXX, SXY = (self.M @ v for v in (n, sx, sy, sxx, sxy))
        with np.errstate(invalid="ignore", divide="ignore"):
            return (N * SXY - SX * SY) / (N * SXX - SX ** 2)

    def ratio_of_sums(self, num, den, ci) -> np.ndarray:
        a, b = self._sums(ci, num, den)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.M @ a) / (self.M @ b)


def interval(reps, level: float = 0.95) -> tuple[float, float]:
    r = np.asarray(reps, float)
    r = r[np.isfinite(r)]
    if len(r) < 10:
        return (float("nan"), float("nan"))
    a = (1 - level) / 2 * 100
    lo, hi = np.percentile(r, [a, 100 - a])
    return float(lo), float(hi)


def median_ci(boot: Boot, x, ci) -> tuple[float, float, float]:
    """(median, lo, hi) of x with the category-cluster interval."""
    return (median(x), *interval(boot.median(x, ci)))


def mean_ci(boot: Boot, x, ci) -> tuple[float, float, float]:
    x = np.asarray(x, float)
    return (float(x.mean()) if len(x) else float("nan"), *interval(boot.mean(x, ci)))


def diff_median_ci(boot: Boot, x, y, ci) -> tuple[float, float, float]:
    """Paired difference of the medians (x - y) over the same rows: (difference, lo, hi); the same draws for both."""
    d = median(x) - median(y)
    return (d, *interval(boot.median(x, ci) - boot.median(y, ci)))


def pct(x, q: float) -> float:
    x = np.asarray(x, float)
    return float(np.percentile(x, q)) if len(x) else float("nan")


def r2_origin(x, y) -> float:
    """1 - SS_res / SS_tot (about zero: sum of squares of y) of the through-origin fit of y on x; 0 for a degenerate x."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    sxx = float((x * x).sum())
    if sxx <= 0 or not len(y):
        return 0.0
    b = float((x * y).sum()) / sxx
    sst = float((y * y).sum())
    return float(1.0 - ((y - b * x) ** 2).sum() / sst) if sst > 0 else 0.0
