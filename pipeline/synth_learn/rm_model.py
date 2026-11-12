"""Gradient-boosted log-ratio correction of the run_meal volume with calibrated quantile intervals (item / class / scene level).

y = log(target / base),  base = max(pipeline volume, FLOOR_ML).  One point model (squared or absolute error) + q10 / q90 quantile heads (sklearn HistGradientBoosting).
The 80 % interval [q10, q90] is recalibrated by split-conformal quantile regression (CQR, Romano et al. 2019) on OUT-OF-FOLD predictions of the training pool:
    s_i = max(q10_i - y_i, y_i - q90_i),  Q = the ceil((n+1)(1-alpha))/n empirical quantile of s,  interval = [q10 - Q, q90 + Q]  (log scale)
so nominal coverage holds on exchangeable held-out data.  `width` = log(q90c / q10c) is the uncertainty used for selective prediction.
"""
from __future__ import annotations

import hashlib
import pickle
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

from synth_learn import rm_features as F

CLIP = 3.0
QLO, QHI = 0.1, 0.9


@dataclass
class Spec:
    loss: str = "squared_error"
    lr: float = 0.05
    n_iter: int = 150
    depth: int = 3
    leaf: int = 20
    l2: float = 1.0
    use_name: bool = True

    def tag(self) -> str:
        return f"{self.loss[:3]}|lr{self.lr}|n{self.n_iter}|d{self.depth}|l{self.leaf}|{'name' if self.use_name else 'noname'}"


def base_of(df: pd.DataFrame, col: str = "v_pipe") -> np.ndarray:
    return np.maximum(np.nan_to_num(df[col].to_numpy(float), nan=F.FLOOR_ML), F.FLOOR_ML)


def target_of(df: pd.DataFrame, tcol: str = "target_ml", base_col: str = "v_pipe", clip: bool = True) -> np.ndarray:
    y = np.log(df[tcol].to_numpy(float)) - np.log(base_of(df, base_col))
    return np.clip(y, -CLIP, CLIP) if clip else y


def design(df: pd.DataFrame, cols) -> np.ndarray:
    return df.reindex(columns=cols).to_numpy(np.float32)


def _hgb(spec: Spec, quantile=None, seed: int = 0):
    kw = dict(loss=spec.loss, learning_rate=spec.lr, max_iter=spec.n_iter, max_depth=spec.depth, min_samples_leaf=spec.leaf, l2_regularization=spec.l2, early_stopping=False, random_state=seed)
    if quantile is not None:
        kw.update(loss="quantile", quantile=quantile)
    return HGB(**kw)


def cqr_q(y, lo, hi, alpha: float = 0.2) -> float:
    s = np.maximum(lo - y, y - hi)
    n = len(s)
    return float(np.quantile(s, min(1.0, np.ceil((n + 1) * (1 - alpha)) / n), method="higher"))


class Bundle:
    """Fitted models of one Spec.  predict(df) -> dict(lr, vol, base, q10, q90 (calibrated volumes), q10_raw, q90_raw, width (log q90c / q10c))."""

    def __init__(self, spec: Spec, cols, base_col, point, lo, hi, cqr: float = 0.0, level: str = "item"):
        self.spec, self.cols, self.base_col, self.point, self.lo, self.hi, self.cqr, self.level = spec, list(cols), base_col, point, lo, hi, float(cqr), level

    def predict(self, df: pd.DataFrame) -> dict:
        X, b = design(df, self.cols), base_of(df, self.base_col)
        lr = self.point.predict(X)
        l, h = self.lo.predict(X), self.hi.predict(X)
        l, h = np.minimum(l, h), np.maximum(l, h)
        lc, hc = l - self.cqr, h + self.cqr
        return {"lr": lr, "base": b, "vol": b * np.exp(lr), "q10": b * np.exp(lc), "q90": b * np.exp(hc), "q10_raw": b * np.exp(l), "q90_raw": b * np.exp(h), "width": hc - lc,
                "lo_lr": lc, "hi_lr": hc}


def fit(spec: Spec, df: pd.DataFrame, cols, y, base_col: str = "v_pipe", seed: int = 0, level: str = "item") -> Bundle:
    cols = [c for c in cols if df[c].nunique(dropna=True) > 1]       # sklearn's binning fails on a column with < 2 distinct values in the training rows
    X = design(df, cols)
    return Bundle(spec, cols, base_col, _hgb(spec, seed=seed).fit(X, y), _hgb(spec, QLO, seed).fit(X, y), _hgb(spec, QHI, seed).fit(X, y), 0.0, level)


def oof(df: pd.DataFrame, folds, spec: Spec, cols, y, base_col: str = "v_pipe", seed: int = 0) -> dict:
    """Out-of-fold predictions (raw quantiles, no CQR) of every row that lands in a test fold (rows never tested stay NaN)."""
    n = len(df)
    out = {k: np.full(n, np.nan) for k in ("lr", "lo_lr", "hi_lr")}
    for tr, te in folds:
        b = fit(spec, df.iloc[tr], cols, y[tr], base_col, seed)
        X = design(df.iloc[te], b.cols)
        out["lr"][te] = b.point.predict(X)
        l, h = b.lo.predict(X), b.hi.predict(X)
        out["lo_lr"][te], out["hi_lr"][te] = np.minimum(l, h), np.maximum(l, h)
    return out


def calibrated(o: dict, y, alpha: float = 0.2) -> tuple[float, dict]:
    """CQR from the OOF predictions -> (Q, calibrated oof dict with lo_lr / hi_lr / width)."""
    m = np.isfinite(o["lr"]) & np.isfinite(y)
    Q = cqr_q(y[m], o["lo_lr"][m], o["hi_lr"][m], alpha)
    c = dict(o)
    c["lo_lr"], c["hi_lr"] = o["lo_lr"] - Q, o["hi_lr"] + Q
    c["width"] = c["hi_lr"] - c["lo_lr"]
    return Q, c


def with_cqr(b: Bundle, Q: float) -> Bundle:
    b.cqr = float(Q)
    return b


def save_ckpt(path, models: dict, meta: dict) -> str:
    """models: {name: Bundle}; meta: json-able provenance (commit, pipeline fingerprint, thresholds, gate, ...).  Returns sha256 of the pickle."""
    blob = pickle.dumps({"models": {k: {"spec": asdict(b.spec), "cols": b.cols, "base_col": b.base_col, "point": b.point, "lo": b.lo, "hi": b.hi, "cqr": b.cqr, "level": b.level}
                                    for k, b in models.items()}, "meta": meta})
    with open(path, "wb") as f:
        f.write(blob)
    return hashlib.sha256(blob).hexdigest()


def load_ckpt(path) -> tuple[dict, dict]:
    d = pickle.load(open(path, "rb"))
    return {k: Bundle(Spec(**v["spec"]), v["cols"], v["base_col"], v["point"], v["lo"], v["hi"], v["cqr"], v["level"]) for k, v in d["models"].items()}, d["meta"]


def file_sha256(path) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()
