"""corrfit: fitting / evaluation library for the in-domain volume-correction study.

Input: the stage-1 items CSV, one row per (recipe, item):
    scene, split (train/val/test), recipe (v1/v2), item_id, name, category, kind (bulky/elongated/floret/flat/piece), dish, true_vol_ml, geom_vol_ml,
    y (= log(true / geom)), then f_<feature> columns (the 119 rm_features columns of the frozen stack_sam_v2 as f_<name>, plus cheap extras).

Target and units
    y = log(true_vol / geom_vol).  A model predicts a log-correction yhat; the corrected volume is geom_vol * exp(yhat).
    APE = |pred / true - 1| (reported in percent).  Same definition as eval.honest_metric.ape (strict per-item APE) and
    eval.volmodel_data.strict_rows / scan_total_ape.  Published tables (docs/VOLUME_ORACLE_LABELS.md, KCAL_E2E_BASELINE.md) quote the MEDIAN APE; this
    module reports mean AND median for every level.  Levels:
        item  one unit per item (strict: every row of the CSV is a matched item, so there are no 100 % "missed" rows)
        name  one unit per (scene, name): sum of predicted volumes vs sum of true volumes (heat_h6_report / heat_score definition)
        scan  one unit per scene: sum of predicted vs sum of true volume over the scene's rows (volmodel_data.scan_total_ape; the truth here is the sum over
              the CSV rows, items the pipeline dropped are not in the CSV)
    CIs: scene-clustered bootstrap (resample scenes with replacement, B = 2000, fixed seed).  All models share the same draws, so deltas are paired.

Models (registry MODEL_NAMES; each: fit(df_train) -> self, predict(df) -> yhat, interval(df, method) -> (lo, hi) in log-correction units)
    none, bias_global, bias_kind, bias_dish, two_param, small_ridge, small_gbm, frozen_recipe_refit, frozen_old (score only, fit is a no-op, never refit)

Intervals (80 % by default)
    "conformal"  split-conformal on |y - yhat| (finite-sample corrected quantile); calibrated on VAL or on grouped-CV out-of-fold residuals of TRAIN
    "quantile"   raw q10 / q90 regression heads (HGB quantile loss, linear quantile regression, empirical quantiles for the bias models)
    "cqr"        the quantile heads recalibrated by CQR (Romano et al. 2019), the recipe of stack_sam_v2 (synth_learn.rm_model.cqr_q)

Selection (pre-declared): lowest mean per-item APE on VAL among refittable models; a model replaces a simpler one only if it is better by more than
TIE_TOL_PP percentage points (ties go to the simpler model, order = COMPLEXITY).

    python pipeline/eval/corrfit_fit.py --items items.csv --out results/corrfit/<tag>/
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

_PIPELINE = Path(__file__).resolve().parent.parent
if str(_PIPELINE) not in sys.path:
    sys.path.insert(0, str(_PIPELINE))

REPO = _PIPELINE.parent
DEFAULT_CKPT = REPO / "results" / "plated_volume" / "frozen" / "stack_sam_v2.pkl"
CLIP = 3.0                 # |y| clip used for TRAINING only (same as synth_learn.rm_model.CLIP)
FLOOR_ML = 1.0
ALPHA = 0.2
BOOT_B, BOOT_SEED = 2000, 0
TIE_TOL_PP = 0.5
# stack_sam_v2 item-model recipe (synth_learn.rm_model.Spec as stored in the pickle): squared error, lr 0.05, 200 iterations, depth 4, leaf 10, l2 1
RECIPE = dict(loss="squared_error", lr=0.05, n_iter=200, depth=4, leaf=10, l2=1.0, use_name=True)

# physical-ish features of small_gbm / small_ridge (names without the f_ prefix; missing ones are skipped)
SMALL_FEATURES = ["log_geom", "footprint_cm2", "height_mm", "height_max_mm", "d_fill", "d_peak_ratio", "hf_fullness", "hf_convexity", "hf_aspect", "hf_contact_ratio",
                  "n_points", "mask_score", "s_view_frac_conf_ge2", "s_view_frac_conf_ge1", "x_contact_frac", "x_nv_ge3_frac", "d_hidden_frac", "s_plane_tilt_deg"]
SMALL_MONOTONE = {"d_hidden_frac": 1}     # more hidden (carved-away) fraction can only raise the true / geometric ratio; everything else is left free

COMPLEXITY = ["none", "bias_global", "bias_kind", "bias_dish", "two_param", "small_ridge", "small_gbm", "frozen_recipe_refit"]
MODEL_NAMES = COMPLEXITY + ["frozen_old"]


# ------------------------------------------------------------------ data
REQUIRED = ["scene", "split", "recipe", "name", "category", "kind", "true_vol_ml", "geom_vol_ml"]


def load_items(path) -> pd.DataFrame:
    """Read the stage-1 items CSV, validate, add y if absent."""
    df = pd.read_csv(path)
    return prepare(df)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    miss = [c for c in REQUIRED if c not in df.columns]
    if miss:
        raise ValueError(f"items table lacks columns {miss}")
    df = df.copy().reset_index(drop=True)
    for c in ("scene", "name", "category", "kind", "split", "recipe"):
        df[c] = df[c].astype(str)
    if "dish" not in df.columns:
        df["dish"] = "unknown"
    df["dish"] = df["dish"].astype(str)
    if "item_id" not in df.columns:
        df["item_id"] = np.arange(len(df))
    df = df[(df["true_vol_ml"] > 0) & (df["geom_vol_ml"] > 0)].reset_index(drop=True)
    if "y" not in df.columns or df["y"].isna().any():
        df["y"] = np.log(df["true_vol_ml"] / df["geom_vol_ml"])
    return df


def feature_cols(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("f_")]


def split_df(df: pd.DataFrame, s: str) -> pd.DataFrame:
    return df[df["split"] == s].reset_index(drop=True)


def _yclip(df: pd.DataFrame) -> np.ndarray:
    return np.clip(df["y"].to_numpy(float), -CLIP, CLIP)


def to_pipeline_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Items CSV -> the item-table layout synth_learn.rm_model / rm_apply expect: f_<name> -> <name>, v_pipe = geom_vol_ml, name, scene.
    Gate column s_n_items is taken from f_s_n_items when present, else the number of rows of the scene."""
    out = pd.DataFrame({c[2:]: df[c].to_numpy(float) for c in feature_cols(df)}, index=df.index)
    out["v_pipe"] = df["geom_vol_ml"].to_numpy(float)
    out["scene"] = df["scene"].to_numpy()
    out["name"] = df["name"].to_numpy()
    if "s_n_items" not in out:
        out["s_n_items"] = df.groupby("scene")["scene"].transform("size").to_numpy(float)
    return out


def kind_levels(df: pd.DataFrame) -> list[str]:
    return sorted(df["kind"].astype(str).unique())


# ------------------------------------------------------------------ interval helpers
def conformal_q(scores: np.ndarray, alpha: float = ALPHA) -> float:
    """Finite-sample split-conformal quantile: the k-th smallest score, k = ceil((n+1)(1-alpha)) (rm_model.cqr_q uses the level k/n with method=higher, one order statistic more
    conservative; the difference vanishes for large n).  inf when n is too small for the level."""
    s = np.asarray(scores, float)
    s = s[np.isfinite(s)]
    n = len(s)
    if n == 0:
        return float("nan")
    k = math.ceil((n + 1) * (1 - alpha))
    return float("inf") if k > n else float(np.sort(s)[k - 1])


def cqr_scores(y, lo, hi) -> np.ndarray:
    return np.maximum(np.asarray(lo) - np.asarray(y), np.asarray(y) - np.asarray(hi))


# ------------------------------------------------------------------ models
class CorrModel:
    """Base class.  Subclasses implement _fit(df), _predict(df), _predict_q(df)."""
    name = "base"
    refit = True

    def __init__(self, with_q: bool = True, seed: int = 0, **kw):
        self.with_q, self.seed, self.params = with_q, seed, kw
        self.q_abs = None            # conformal radius on |y - yhat|
        self.q_cqr = None            # CQR inflation of the quantile heads
        self.fitted = False

    # -- public API
    def fit(self, df: pd.DataFrame) -> "CorrModel":
        self._fit(df)
        self.fitted = True
        self.q_abs = self.q_cqr = None
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return np.asarray(self._predict(df), float)

    def predict_q(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        lo, hi = self._predict_q(df)
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        return np.minimum(lo, hi), np.maximum(lo, hi)

    def set_calibration(self, y, yhat, qlo=None, qhi=None, alpha: float = ALPHA) -> "CorrModel":
        """Split-conformal radius from (y, yhat) pairs on calibration rows (VAL or grouped-CV out-of-fold)."""
        self.q_abs = conformal_q(np.abs(np.asarray(y) - np.asarray(yhat)), alpha)
        if qlo is not None:
            self.q_cqr = conformal_q(cqr_scores(y, qlo, qhi), alpha)
        return self

    def calibrate(self, df_cal: pd.DataFrame, alpha: float = ALPHA) -> "CorrModel":
        lo, hi = self.predict_q(df_cal) if self.with_q else (None, None)
        return self.set_calibration(df_cal["y"].to_numpy(float), self.predict(df_cal), lo, hi, alpha)

    def interval(self, df: pd.DataFrame, method: str = "conformal") -> tuple[np.ndarray, np.ndarray]:
        if method == "conformal":
            if self.q_abs is None:
                raise RuntimeError(f"{self.name}: conformal radius not calibrated")
            p = self.predict(df)
            return p - self.q_abs, p + self.q_abs
        lo, hi = self.predict_q(df)
        if method == "quantile":
            return lo, hi
        if method == "cqr":
            if self.q_cqr is None:
                raise RuntimeError(f"{self.name}: CQR not calibrated")
            return lo - self.q_cqr, hi + self.q_cqr
        raise ValueError(method)

    # -- to override
    def _fit(self, df): raise NotImplementedError
    def _predict(self, df): raise NotImplementedError

    def _predict_q(self, df):
        p = self._predict(df)
        return p + self._rq[0], p + self._rq[1]

    def _fit_resid_q(self, df):
        """Fallback quantile heads: yhat + empirical 10 / 90 % quantile of the training residuals."""
        r = _yclip(df) - self._predict(df)
        self._rq = (float(np.quantile(r, 0.1)), float(np.quantile(r, 0.9)))


class NoneModel(CorrModel):
    name = "none"

    def _fit(self, df):
        y = df["y"].to_numpy(float)
        self._rq = (float(np.quantile(y, 0.1)), float(np.quantile(y, 0.9)))

    def _predict(self, df):
        return np.zeros(len(df))


class BiasGlobal(CorrModel):
    """yhat = median (or mean) of y on TRAIN."""
    name = "bias_global"

    def __init__(self, stat: str = "median", **kw):
        super().__init__(stat=stat, **kw)
        self.stat = stat

    def _fit(self, df):
        y = _yclip(df)
        self.b = float(np.median(y) if self.stat == "median" else np.mean(y))
        self._fit_resid_q(df)

    def _predict(self, df):
        return np.full(len(df), self.b)


class BiasGroup(CorrModel):
    """Per-group bias with shrinkage to the global bias: b_g = (n_g * m_g + lam * b0) / (n_g + lam).  Unseen groups get b0."""
    name = "bias_kind"
    col = "kind"

    def __init__(self, lam: float = 5.0, stat: str = "mean", **kw):
        super().__init__(lam=lam, stat=stat, **kw)
        self.lam, self.stat = lam, stat

    def _agg(self, v):
        return float(np.median(v) if self.stat == "median" else np.mean(v))

    def _fit(self, df):
        y = _yclip(df)
        self.b0 = self._agg(y)
        g = df[self.col].astype(str).to_numpy()
        self.bg = {}
        for k in np.unique(g):
            v = y[g == k]
            self.bg[k] = (len(v) * self._agg(v) + self.lam * self.b0) / (len(v) + self.lam)
        self._fit_resid_q(df)

    def _predict(self, df):
        return np.array([self.bg.get(k, self.b0) for k in df[self.col].astype(str)], float)


class BiasDish(BiasGroup):
    name = "bias_dish"
    col = "dish"


def _small_sources(df: pd.DataFrame, features) -> list[str]:
    out = []
    for f in features:
        if f == "log_geom" or f"f_{f}" in df.columns:
            out.append(f)
    return out


def _col(df: pd.DataFrame, f: str) -> np.ndarray:
    if f == "log_geom":
        return np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), FLOOR_ML))
    return df[f"f_{f}"].to_numpy(float)


class LinearCorr(CorrModel):
    """Linear model of y on standardised features (+ optional kind dummies).  ridge = 0 -> OLS; robust -> Huber loss.  Linear quantile regression heads."""
    name = "linear"

    def __init__(self, features=("log_geom",), kind_dummies: bool = False, ridge: float = 0.0, robust: bool = False, qalpha: float = 0.0, **kw):
        super().__init__(features=list(features), kind_dummies=kind_dummies, ridge=ridge, robust=robust, qalpha=qalpha, **kw)
        self.features, self.kind_dummies, self.ridge, self.robust, self.qalpha = list(features), kind_dummies, ridge, robust, qalpha

    def _design(self, df, fit: bool = False):
        cols = self.cols if not fit else _small_sources(df, self.features)
        if fit:
            self.cols = cols
        X = np.column_stack([_col(df, c) for c in cols]) if cols else np.zeros((len(df), 0))
        if fit:
            self.med = np.nanmedian(X, axis=0) if X.shape[1] else np.zeros(0)
            Xi = np.where(np.isfinite(X), X, self.med)
            self.mu, self.sd = Xi.mean(0) if X.shape[1] else np.zeros(0), (Xi.std(0) + 1e-9) if X.shape[1] else np.zeros(0)
            if self.kind_dummies:
                self.levels = kind_levels(df)
        Xi = (np.where(np.isfinite(X), X, self.med) - self.mu) / self.sd if X.shape[1] else X
        if self.kind_dummies:
            K = np.column_stack([(df["kind"].astype(str).to_numpy() == k).astype(float) for k in self.levels])
            Xi = np.column_stack([Xi, K[:, 1:]])      # baseline level absorbed by the intercept
        return Xi

    def _fit(self, df):
        X, y = self._design(df, fit=True), _yclip(df)
        if self.robust:
            from sklearn.linear_model import HuberRegressor
            m = HuberRegressor(alpha=self.ridge, epsilon=1.35, max_iter=500).fit(X, y)
            self.coef, self.icpt = m.coef_.copy(), float(m.intercept_)
        else:
            A = np.column_stack([np.ones(len(X)), X])
            P = np.eye(A.shape[1]) * self.ridge
            P[0, 0] = 0.0
            w = np.linalg.solve(A.T @ A + P + 1e-10 * np.eye(A.shape[1]), A.T @ y)
            self.icpt, self.coef = float(w[0]), w[1:].copy()
        self._fit_resid_q(df)
        self._qr = None
        if self.with_q and len(y) >= 10:
            try:
                from sklearn.linear_model import QuantileRegressor
                self._qr = tuple(QuantileRegressor(quantile=q, alpha=self.qalpha, solver="highs").fit(X, y) for q in (0.1, 0.9))
            except Exception:                                    # pragma: no cover (solver unavailable)
                self._qr = None

    def _predict(self, df):
        return self.icpt + self._design(df) @ self.coef

    def _predict_q(self, df):
        if self._qr is None:
            return super()._predict_q(df)
        X = self._design(df)
        return self._qr[0].predict(X), self._qr[1].predict(X)

    def coef_ab(self):
        """(a, b) of y = a + b * log(geom) in raw units (only meaningful for features == ['log_geom'] without dummies)."""
        j = self.cols.index("log_geom")
        b = self.coef[j] / self.sd[j]
        return float(self.icpt - b * self.mu[j]), float(b)


class TwoParam(LinearCorr):
    """y = a + b * log(geom_vol).  OLS by default; robust=True for Huber."""
    name = "two_param"

    def __init__(self, robust: bool = False, **kw):
        super().__init__(features=("log_geom",), kind_dummies=False, ridge=0.0, robust=robust, **kw)


class SmallRidge(LinearCorr):
    name = "small_ridge"

    def __init__(self, features=None, ridge: float = 10.0, **kw):
        super().__init__(features=list(features or SMALL_FEATURES), kind_dummies=True, ridge=ridge, qalpha=1e-3, **kw)


class KindLogVol(LinearCorr):
    """Diagnostic stage: kind dummies + log geometric volume (variance-explained ladder)."""
    name = "kind_logvol"

    def __init__(self, **kw):
        super().__init__(features=("log_geom",), kind_dummies=True, ridge=0.0, **kw)


def _hgb(loss="squared_error", quantile=None, lr=0.05, n_iter=100, depth=2, leaf=20, l2=1.0, seed=0, monotonic_cst=None):
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    kw = dict(loss=loss, learning_rate=lr, max_iter=n_iter, max_depth=depth, min_samples_leaf=leaf, l2_regularization=l2, early_stopping=False, random_state=seed)
    if quantile is not None:
        kw.update(loss="quantile", quantile=quantile)
    if monotonic_cst is not None and any(monotonic_cst):
        kw["monotonic_cst"] = monotonic_cst
    return HGB(**kw)


class SmallGBM(CorrModel):
    """Few physical features, shallow HistGradientBoosting, optional monotone constraints, kind (+ dish when <= 6 levels) one-hots."""
    name = "small_gbm"

    def __init__(self, features=None, monotone=None, lr=0.05, n_iter=100, depth=2, leaf=20, l2=1.0, use_dish: bool = True, **kw):
        super().__init__(lr=lr, n_iter=n_iter, depth=depth, leaf=leaf, l2=l2, **kw)
        self.features = list(features or SMALL_FEATURES)
        self.monotone = dict(SMALL_MONOTONE if monotone is None else monotone)
        self.hp = dict(lr=lr, n_iter=n_iter, depth=depth, leaf=leaf, l2=l2)
        self.use_dish = use_dish

    def _design(self, df):
        X = [_col(df, c) for c in self.cols]
        for k in self.kinds:
            X.append((df["kind"].astype(str).to_numpy() == k).astype(float))
        for k in self.dishes:
            X.append((df["dish"].astype(str).to_numpy() == k).astype(float))
        return np.column_stack(X).astype(np.float32)

    def _fit(self, df):
        self.cols = [c for c in _small_sources(df, self.features) if np.nanstd(_col(df, c)) > 0]
        self.kinds = kind_levels(df)
        d = sorted(df["dish"].astype(str).unique())
        self.dishes = d if (self.use_dish and 1 < len(d) <= 6) else []
        mono = [int(self.monotone.get(c, 0)) for c in self.cols] + [0] * (len(self.kinds) + len(self.dishes))
        X, y = self._design(df), _yclip(df)
        self.point = _hgb(seed=self.seed, monotonic_cst=mono, **self.hp).fit(X, y)
        self.heads = tuple(_hgb(quantile=q, seed=self.seed, monotonic_cst=mono, **self.hp).fit(X, y) for q in (0.1, 0.9)) if self.with_q else None
        self._fit_resid_q(df)

    def _predict(self, df):
        return self.point.predict(self._design(df))

    def _predict_q(self, df):
        if self.heads is None:
            return super()._predict_q(df)
        X = self._design(df)
        return self.heads[0].predict(X), self.heads[1].predict(X)

    @property
    def used_cols(self):
        return list(self.cols) + ["kind"] + (["dish"] if self.dishes else [])


class FrozenRecipeRefit(CorrModel):
    """The stack_sam_v2 item-model recipe (rm_model.Spec: squared error, lr 0.05, 200 iterations, depth 4, leaf 10, l2 1; every f_ column that is non-constant in
    TRAIN) refit on in-domain data.  Quantile heads q10 / q90 with the same hyper-parameters (as rm_model.fit)."""
    name = "frozen_recipe_refit"

    def __init__(self, spec: dict | None = None, cols=None, **kw):
        super().__init__(**kw)
        self.spec = dict(RECIPE, **(spec or {}))
        self.cols_req = cols

    def _fit(self, df):
        from synth_learn import rm_model as M
        pf = to_pipeline_frame(df)
        want = self.cols_req or list(pf.columns.difference(["v_pipe", "scene", "name"]))
        want = [c for c in want if c in pf.columns]
        self.spec_obj = M.Spec(**self.spec)
        y = _yclip(df)
        if self.with_q:
            self.bundle = M.fit(self.spec_obj, pf, want, y, "v_pipe", self.seed)
        else:
            cols = [c for c in want if pf[c].nunique(dropna=True) > 1]
            X = M.design(pf, cols)
            self.bundle = M.Bundle(self.spec_obj, cols, "v_pipe", M._hgb(self.spec_obj, seed=self.seed).fit(X, y), None, None)
        self.cols = list(self.bundle.cols)

    def _predict(self, df):
        return self.bundle.point.predict(self._X(df))

    def _X(self, df):
        from synth_learn import rm_model as M
        return M.design(to_pipeline_frame(df), self.bundle.cols)

    def _predict_q(self, df):
        if self.bundle.lo is None:
            raise RuntimeError("fitted with with_q=False")
        X = self._X(df)
        return self.bundle.lo.predict(X), self.bundle.hi.predict(X)

    @property
    def used_cols(self):
        return [f"f_{c}" for c in self.cols]


class FrozenOld(CorrModel):
    """stack_sam_v2.pkl applied as is (item model).  Never refit: fit() only checks the checkpoint loads.  Gate: scenes with >= meta['gate_min_items'] kept items
    (f_s_n_items, else rows per scene) are corrected; the others get yhat = 0 (the stack leaves single-item scans at the geometric volume).
    Its stored 80 % interval is CQR-calibrated on its own training pool: interval(method='cqr') is that stored interval, 'quantile' the raw heads."""
    name = "frozen_old"
    refit = False

    def __init__(self, ckpt=DEFAULT_CKPT, **kw):
        super().__init__(**kw)
        self.ckpt = str(ckpt)
        self._load()

    def _load(self):
        from synth_learn import rm_model as M
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            models, self.meta = M.load_ckpt(self.ckpt)
        self.bundle = models["item"]
        self.gmin = int(self.meta.get("gate_min_items", 2))
        self.fitted = True

    def _fit(self, df):
        pass

    def fit(self, df):
        return self

    def _gate(self, pf):
        return pf["s_n_items"].to_numpy(float) >= self.gmin

    def _raw(self, df):
        pf = to_pipeline_frame(df)
        g = self._gate(pf)
        n = len(df)
        lr, lo, hi = np.zeros(n), np.full(n, np.nan), np.full(n, np.nan)
        if g.any():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p = self.bundle.predict(pf[g])
            lr[g], lo[g], hi[g] = p["lr"], p["lo_lr"], p["hi_lr"]
        return lr, lo, hi, g

    def _predict(self, df):
        return self._raw(df)[0]

    def _predict_q(self, df):
        _, lo, hi, _ = self._raw(df)
        return lo + self.bundle.cqr, hi - self.bundle.cqr         # undo the stored CQR -> raw q10 / q90 heads

    def interval(self, df, method="cqr"):
        if method == "cqr":
            _, lo, hi, _ = self._raw(df)
            return lo, hi
        return super().interval(df, method)

    def gate(self, df):
        return self._gate(to_pipeline_frame(df))


_REGISTRY = {"none": NoneModel, "bias_global": BiasGlobal, "bias_kind": BiasGroup, "bias_dish": BiasDish, "two_param": TwoParam, "small_ridge": SmallRidge,
             "small_gbm": SmallGBM, "frozen_recipe_refit": FrozenRecipeRefit, "frozen_old": FrozenOld, "kind_logvol": KindLogVol}


def make_model(name: str, **kw) -> CorrModel:
    return _REGISTRY[name](**kw)


def factory(name: str, **kw):
    return lambda: make_model(name, **kw)


# ------------------------------------------------------------------ grouped cross-validation
def grouped_folds(df: pd.DataFrame, group_col: str = "category", k: int = 5, scene_disjoint: bool = True):
    """GroupKFold over `group_col` -> [(train_idx, test_idx)] (positional).  With scene_disjoint, training rows whose scene also holds a test-fold item are dropped,
    so a fold shares neither category nor scene between train and test."""
    from sklearn.model_selection import GroupKFold
    g = df[group_col].astype(str).to_numpy()
    k = max(2, min(k, len(np.unique(g))))
    scene = df["scene"].to_numpy()
    out = []
    for tr, te in GroupKFold(n_splits=k).split(np.zeros(len(df)), groups=g):
        if scene_disjoint:
            tr = tr[~np.isin(scene[tr], np.unique(scene[te]))]
        out.append((tr, te))
    return out


def grouped_oof(make, df: pd.DataFrame, group_col: str = "category", k: int = 5, scene_disjoint: bool = True) -> dict:
    """Out-of-fold yhat (and raw quantile heads when the model has them) for every row of df, from grouped CV."""
    n = len(df)
    out = {"yhat": np.full(n, np.nan), "lo": np.full(n, np.nan), "hi": np.full(n, np.nan), "folds": []}
    for tr, te in grouped_folds(df, group_col, k, scene_disjoint):
        if len(tr) < 5:
            continue
        m = make().fit(df.iloc[tr].reset_index(drop=True))
        d = df.iloc[te].reset_index(drop=True)
        out["yhat"][te] = m.predict(d)
        if m.with_q:
            try:
                out["lo"][te], out["hi"][te] = m.predict_q(d)
            except RuntimeError:
                pass
        out["folds"].append((tr, te))
    return out


def fit_with_calibration(make, train: pd.DataFrame, cal: str = "cv", val: pd.DataFrame | None = None, group_col: str = "category", k: int = 5, alpha: float = ALPHA):
    """Fit on TRAIN and calibrate the intervals.  cal='cv': conformal radius from grouped-CV out-of-fold residuals of TRAIN (VAL stays untouched);
    cal='val': from the fitted model's residuals on VAL (then VAL is spent: evaluate coverage on TEST only).  Returns (model, oof or None)."""
    m = make().fit(train)
    oof = None
    if not m.refit:
        if cal == "val" and val is not None:
            m.calibrate(val, alpha)
        return m, oof
    if cal == "cv":
        oof = grouped_oof(make, train, group_col, k)
        ok = np.isfinite(oof["yhat"])
        y = train["y"].to_numpy(float)[ok]
        qlo = oof["lo"][ok] if np.isfinite(oof["lo"][ok]).all() and m.with_q else None
        qhi = oof["hi"][ok] if qlo is not None else None
        m.set_calibration(y, oof["yhat"][ok], qlo, qhi, alpha)
    elif cal == "val":
        if val is None:
            raise ValueError("cal='val' needs val")
        m.calibrate(val, alpha)
    else:
        raise ValueError(cal)
    return m, oof


# ------------------------------------------------------------------ scene-clustered bootstrap
class Boot:
    """Shared scene-resampling draws.  W[b, s] = how often scene s appears in draw b.  Every statistic of every model uses the same W, so differences are paired."""

    def __init__(self, scenes, B: int = BOOT_B, seed: int = BOOT_SEED):
        self.scenes, self.sid = np.unique(np.asarray(scenes, dtype=object).astype(str), return_inverse=True)
        self.S, self.B = len(self.scenes), B
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, self.S, (B, self.S))
        self.W = np.stack([np.bincount(r, minlength=self.S) for r in idx]).astype(np.float64)

    def sidx(self, scene_labels) -> np.ndarray:
        pos = {s: i for i, s in enumerate(self.scenes)}
        return np.array([pos[str(s)] for s in scene_labels], int)

    def mean(self, v, s) -> np.ndarray:
        v, s = np.asarray(v, float), np.asarray(s, int)
        sv = np.bincount(s, weights=v, minlength=self.S)
        c = np.bincount(s, minlength=self.S).astype(float)
        den = self.W @ c
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.W @ sv) / den

    def median(self, v, s, chunk: int = 250) -> np.ndarray:
        v, s = np.asarray(v, float), np.asarray(s, int)
        o = np.argsort(v, kind="stable")
        vs, ss = v[o], s[o]
        out = np.empty(self.B)
        for a in range(0, self.B, chunk):
            cw = np.cumsum(self.W[a:a + chunk][:, ss], axis=1)
            half = 0.5 * cw[:, -1]
            out[a:a + chunk] = vs[np.minimum((cw >= half[:, None]).argmax(1), len(vs) - 1)]
        return out

    def stat(self, v, s, how: str) -> np.ndarray:
        return self.mean(v, s) if how == "mean" else self.median(v, s)


def _ci(d: np.ndarray) -> tuple[float, float]:
    return float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))


def units(df: pd.DataFrame, yhat: np.ndarray, boot: Boot) -> dict:
    """Per level: (relative error signed e = pred/true - 1, scene idx).  item / name / scan, see module docstring."""
    pred = df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(yhat, float))
    true = df["true_vol_ml"].to_numpy(float)
    ok = np.isfinite(pred)
    d = pd.DataFrame({"scene": df["scene"].to_numpy(), "name": df["name"].to_numpy(), "pred": pred, "true": true})[ok]
    out = {"item": ((d["pred"] / d["true"] - 1).to_numpy(), boot.sidx(d["scene"]))}
    g = d.groupby(["scene", "name"], sort=False)[["pred", "true"]].sum().reset_index()
    out["name"] = ((g["pred"] / g["true"] - 1).to_numpy(), boot.sidx(g["scene"]))
    g = d.groupby("scene", sort=False)[["pred", "true"]].sum().reset_index()
    out["scan"] = ((g["pred"] / g["true"] - 1).to_numpy(), boot.sidx(g["scene"]))
    return out


STATS = {}
for _lv in ("item", "name", "scan"):
    STATS[f"{_lv}_mape"] = (_lv, "ape", "mean")
    STATS[f"{_lv}_medape"] = (_lv, "ape", "median")
    STATS[f"{_lv}_signed_mean"] = (_lv, "signed", "mean")
    STATS[f"{_lv}_signed_median"] = (_lv, "signed", "median")
PRIMARY = "item_mape"


def stat_dists(df: pd.DataFrame, yhat, boot: Boot, stats=None) -> dict:
    """{stat: (point, boot distribution (B,))}, percent."""
    u = units(df, yhat, boot)
    out = {}
    for k in (stats or STATS):
        lv, kind, how = STATS[k]
        e, s = u[lv]
        v = 100.0 * (np.abs(e) if kind == "ape" else e)
        point = float(np.mean(v) if how == "mean" else np.median(v))
        out[k] = (point, boot.stat(v, s, how))
    out["_n"] = {lv: int(len(u[lv][0])) for lv in u}
    return out


def score_models(df: pd.DataFrame, yhats: dict, boot: Boot | None = None, ref: str = "none", stats=None, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """Metrics with scene-clustered bootstrap CIs and PAIRED deltas vs `ref` (same draws).  -> {model: {stat: {est, lo, hi, delta, dlo, dhi, p_better}, n: {...}}}.
    delta = model - ref (negative = better for APE statistics); p_better = share of draws with delta < 0."""
    boot = boot or Boot(df["scene"], B, seed)
    dist = {m: stat_dists(df, yh, boot, stats) for m, yh in yhats.items()}
    res = {}
    for m, dm in dist.items():
        r = {"n": dict(dm["_n"], scenes=boot.S, rows=int(len(df)))}
        for k in dm:
            if k == "_n":
                continue
            pt, d = dm[k]
            lo, hi = _ci(d)
            e = {"est": pt, "lo": lo, "hi": hi}
            if ref in dist and m != ref:
                rp, rd = dist[ref][k]
                dd = d - rd
                e.update(delta=pt - rp, dlo=_ci(dd)[0], dhi=_ci(dd)[1], p_better=float(np.mean(dd < 0)))
            r[k] = e
        res[m] = r
    return res


def paired_delta(df: pd.DataFrame, yhat_a, yhat_b, boot: Boot | None = None, stat: str = PRIMARY, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """stat(a) - stat(b), paired scene-clustered bootstrap.  Negative = a better."""
    boot = boot or Boot(df["scene"], B, seed)
    pa, da = stat_dists(df, yhat_a, boot, [stat])[stat]
    pb, db = stat_dists(df, yhat_b, boot, [stat])[stat]
    lo, hi = _ci(da - db)
    return {"stat": stat, "delta": pa - pb, "lo": lo, "hi": hi, "p_better": float(np.mean((da - db) < 0))}


def interval_report(df: pd.DataFrame, lo, hi, boot: Boot | None = None, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """Empirical coverage of y (log scale == volume scale) by [lo, hi] with a scene-clustered CI, mean width (log) and median volume ratio hi/lo.  Rows with NaN bounds are skipped."""
    lo, hi, y = np.asarray(lo, float), np.asarray(hi, float), df["y"].to_numpy(float)
    ok = np.isfinite(lo) & np.isfinite(hi)
    if not ok.any():
        return {"n": 0}
    boot = boot or Boot(df["scene"], B, seed)
    sid = boot.sidx(df["scene"])[ok]
    cov = ((y[ok] >= lo[ok]) & (y[ok] <= hi[ok])).astype(float)
    w = hi[ok] - lo[ok]
    c = boot.mean(cov, sid)
    return {"n": int(ok.sum()), "coverage": float(cov.mean()), "cov_lo": _ci(c)[0], "cov_hi": _ci(c)[1], "mean_width_log": float(w.mean()), "median_ratio_hi_lo": float(np.exp(np.median(w))),
            "mean_width_ci": _ci(boot.mean(w, sid))}


# ------------------------------------------------------------------ selection
def select_model(val_scores: dict, candidates=None, tie_tol: float = TIE_TOL_PP, stat: str = PRIMARY) -> dict:
    """Pre-declared rule: minimise the mean per-item APE on VAL among refittable models; a more complex model must beat the best simpler one by > tie_tol pp, else the
    simpler wins.  Returns {selected, ranking, rule}."""
    cand = [m for m in (candidates or COMPLEXITY) if m in val_scores]
    cand.sort(key=COMPLEXITY.index)
    best = None
    for m in cand:                      # simplest first; replace only on a clear improvement
        v = val_scores[m][stat]["est"]
        if best is None or v < val_scores[best][stat]["est"] - tie_tol:
            best = m
    ranking = sorted(cand, key=lambda m: val_scores[m][stat]["est"])
    return {"selected": best, "ranking": ranking, "rule": f"min {stat} on VAL; ties (within {tie_tol} pp) go to the simpler model; order {cand}"}


# ------------------------------------------------------------------ learning curves
def learning_curve(train: pd.DataFrame, evals: dict, factories: dict, axis: str = "scenes", fracs=(0.1, 0.2, 0.4, 0.7, 1.0), repeats: int = 5, seed: int = 0,
                   group_col: str = "category", min_units: int = 2) -> pd.DataFrame:
    """Error vs amount of TRAIN data.  axis='scenes': random subsets of TRAIN scenes; axis='groups': random subsets of `group_col` values (categories).
    For every (frac, repeat) fit every model and score every eval set (mean / median per-item APE, percent)."""
    rng = np.random.default_rng(seed)
    key = "scene" if axis == "scenes" else group_col
    units_ = np.array(sorted(train[key].astype(str).unique()))
    rows = []
    for f in fracs:
        n = len(units_) if f >= 1 else max(min_units, int(round(f * len(units_))))
        for r in range(repeats if f < 1 else 1):
            keep = rng.choice(units_, n, replace=False) if f < 1 else units_
            sub = train[train[key].astype(str).isin(keep)].reset_index(drop=True)
            for name, mk in factories.items():
                m = mk().fit(sub)
                for en, ed in evals.items():
                    pred = ed["geom_vol_ml"].to_numpy(float) * np.exp(m.predict(ed))
                    ape = 100 * np.abs(pred / ed["true_vol_ml"].to_numpy(float) - 1)
                    rows.append({"axis": axis, "frac": float(f), "n_units": int(n), "n_rows": int(len(sub)), "rep": r, "model": name, "eval": en,
                                 "item_mape": float(ape.mean()), "item_medape": float(np.median(ape))})
    return pd.DataFrame(rows)


def summarize_curve(c: pd.DataFrame) -> pd.DataFrame:
    return (c.groupby(["axis", "model", "eval", "frac", "n_units"])
             .agg(n_rows=("n_rows", "mean"), item_mape=("item_mape", "mean"), item_mape_sd=("item_mape", "std"), item_medape=("item_medape", "mean"), reps=("rep", "size"))
             .reset_index())


# ------------------------------------------------------------------ diagnostics
def _r2(y, yhat):
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    sse = float(np.sum((y - yhat) ** 2))
    return {"r2_vs_none": 1.0 - sse / float(np.sum(y ** 2)), "r2_centered": 1.0 - sse / float(np.sum((y - y.mean()) ** 2)), "rmse": math.sqrt(sse / len(y))}


def variance_explained(train: pd.DataFrame, evals: dict, k: int = 5, group_col: str = "category") -> dict:
    """Share of the variance of y explained by: global bias, + kind, + kind and log-volume, two_param (log-volume only), full model (frozen_recipe_refit).
    Out-of-fold on TRAIN (grouped CV by category) and held-out on each eval set (fit on TRAIN).  r2_vs_none = 1 - SSE / sum(y^2) (relative to no correction),
    r2_centered = 1 - SSE / SST around the mean."""
    stages = {"bias_global": factory("bias_global", with_q=False), "bias_kind": factory("bias_kind", with_q=False), "kind_logvol": factory("kind_logvol", with_q=False),
              "two_param": factory("two_param", with_q=False), "full": factory("frozen_recipe_refit", with_q=False)}
    out = {}
    yt = train["y"].to_numpy(float)
    for n, mk in stages.items():
        r = {}
        oof = grouped_oof(mk, train, group_col, k)["yhat"]
        ok = np.isfinite(oof)
        r["oof_train"] = dict(_r2(yt[ok], oof[ok]), n=int(ok.sum()))
        m = mk().fit(train)
        for en, ed in evals.items():
            r[en] = dict(_r2(ed["y"].to_numpy(float), m.predict(ed)), n=int(len(ed)))
        out[n] = r
    return out


def permutation_importance(model: CorrModel, df: pd.DataFrame, cols=None, repeats: int = 5, seed: int = 0, top: int = 25) -> list[dict]:
    """Increase in squared error of y on `df` when one input column (f_<feature> / kind / dish) is permuted (mean over repeats).  A SHAP-free global importance."""
    rng = np.random.default_rng(seed)
    y = df["y"].to_numpy(float)
    base = float(np.mean((y - model.predict(df)) ** 2))
    cols = cols or getattr(model, "used_cols", feature_cols(df))
    res = []
    for c in cols:
        if c not in df.columns:
            continue
        inc = []
        for _ in range(repeats):
            d = df.copy()
            d[c] = rng.permutation(d[c].to_numpy())
            inc.append(float(np.mean((y - model.predict(d)) ** 2)) - base)
        res.append({"feature": c, "mse_increase": float(np.mean(inc)), "sd": float(np.std(inc))})
    res.sort(key=lambda r: -r["mse_increase"])
    return res[:top]


# ------------------------------------------------------------------ driver
def run_recipe(df: pd.DataFrame, out_models=None, ckpt=DEFAULT_CKPT, B: int = BOOT_B, seed: int = BOOT_SEED, k: int = 5, alpha: float = ALPHA, tie_tol: float = TIE_TOL_PP,
               lc_repeats: int = 5, lc: bool = True, test_all: bool = False, small_extra=(), log=print) -> dict:
    """The whole study for one recipe's rows.  Test rows are scored only for the selected model + none + frozen_old (+ all with test_all)."""
    tr, va, te = (split_df(df, s) for s in ("train", "val", "test"))
    if not len(tr) or not len(va):
        raise ValueError("need non-empty train and val splits")
    names = list(dict.fromkeys(["none"] + list(out_models or MODEL_NAMES)))
    feats = list(SMALL_FEATURES) + [c for c in small_extra if c not in SMALL_FEATURES]
    mk = {}
    for n in names:
        if n == "frozen_old":
            if Path(ckpt).exists():
                mk[n] = factory(n, ckpt=ckpt)
        elif n in ("small_gbm", "small_ridge"):
            mk[n] = factory(n, features=feats)
        else:
            mk[n] = factory(n)
    res = {"n_rows": {"train": len(tr), "val": len(va), "test": len(te)}, "n_scenes": {"train": tr["scene"].nunique(), "val": va["scene"].nunique(), "test": te["scene"].nunique() if len(te) else 0},
           "n_categories": {"train": tr["category"].nunique(), "val": va["category"].nunique(), "test": te["category"].nunique() if len(te) else 0}}
    # -- fit (conformal from CV on train) ----------------------------------------------------
    fitted, oofs = {}, {}
    for n, f in mk.items():
        log(f"fit {n}")
        fitted[n], oofs[n] = fit_with_calibration(f, tr, "cv", None, "category", k, alpha)
    # -- grouped CV scores on train -----------------------------------------------------------
    bt = Boot(tr["scene"], B, seed)
    cv_y = {n: np.nan_to_num(o["yhat"]) for n, o in oofs.items() if o is not None}
    cv_ok = np.all([np.isfinite(o["yhat"]) for o in oofs.values() if o is not None], axis=0) if cv_y else np.ones(len(tr), bool)
    cvdf = tr[cv_ok].reset_index(drop=True)
    res["cv_train"] = score_models(cvdf, {n: v[cv_ok] for n, v in cv_y.items()}, None, "none", B=B, seed=seed) if len(cvdf) else {}
    # -- VAL: selection + interval calibration quality -----------------------------------------
    bv = Boot(va["scene"], B, seed)
    yv = {n: m.predict(va) for n, m in fitted.items()}
    res["val"] = score_models(va, yv, bv, "none")
    res["selection"] = select_model(res["val"], [n for n in fitted if fitted[n].refit], tie_tol)
    sel = res["selection"]["selected"]
    res["val_intervals"] = {}
    for n, m in fitted.items():
        r = {}
        for meth in ("conformal", "quantile", "cqr"):
            try:
                lo, hi = m.interval(va, meth)
            except RuntimeError:
                continue
            r[meth] = interval_report(va, lo, hi, bv)
        res["val_intervals"][n] = r
    # -- TEST: selected + references (+ all) ---------------------------------------------------
    if len(te):
        tnames = list(fitted) if test_all else [n for n in dict.fromkeys(["none", sel, "frozen_old"]) if n in fitted]
        bte = Boot(te["scene"], B, seed)
        res["test"] = score_models(te, {n: fitted[n].predict(te) for n in tnames}, bte, "none")
        # intervals on test with VAL-calibrated conformal (val is spent after this) and CV-calibrated (already fitted)
        res["test_intervals"] = {}
        for n in tnames:
            r = {}
            for meth in ("conformal", "quantile", "cqr"):
                try:
                    lo, hi = fitted[n].interval(te, meth)
                    r[f"{meth}_cvcal"] = interval_report(te, lo, hi, bte)
                except RuntimeError:
                    pass
            mv = copy.deepcopy(fitted[n])
            if mv.refit or n == "frozen_old":
                mv.calibrate(va, alpha)
                for meth in ("conformal", "cqr"):
                    if n == "frozen_old" and meth == "cqr":
                        continue                       # its stored CQR does not use VAL
                    try:
                        r[f"{meth}_valcal"] = interval_report(te, *mv.interval(te, meth), bte)
                    except RuntimeError:
                        pass
            res["test_intervals"][n] = r
    # -- learning curves -----------------------------------------------------------------------
    if lc:
        lcm = {n: (factory(n, with_q=False, features=feats) if n == "small_gbm" else factory(n, with_q=False)) for n in ("bias_global", "small_gbm", "frozen_recipe_refit") if n in mk}
        ev = {"val": va}
        curves = [learning_curve(tr, ev, lcm, "scenes", repeats=lc_repeats, seed=seed), learning_curve(tr, ev, lcm, "groups", repeats=lc_repeats, seed=seed + 1)]
        res["learning_curve"] = summarize_curve(pd.concat(curves, ignore_index=True)).to_dict("records")
    # -- diagnostics ---------------------------------------------------------------------------
    ev = {"val": va}
    res["variance_explained"] = variance_explained(tr, ev, k)
    if "frozen_recipe_refit" in fitted:
        full = make_model("frozen_recipe_refit", with_q=False).fit(tr)
        res["permutation_importance"] = permutation_importance(full, va, seed=seed)
        if "two_param" in fitted:
            two = fitted["two_param"]
            ab = two.coef_ab() if hasattr(two, "coef_ab") else None
            res["two_param_coef"] = {"a": ab[0], "b": ab[1]} if ab else None
            res["two_param_vs_full"] = {"val": paired_delta(va, two.predict(va), full.predict(va), bv)}   # two_param - full; negative = two_param better
            if len(te):
                res["two_param_vs_full"]["test"] = paired_delta(te, two.predict(te), full.predict(te), Boot(te["scene"], B, seed))
    res["models"] = {n: {"refit": m.refit, "q_abs": m.q_abs, "q_cqr": m.q_cqr} for n, m in fitted.items()}
    if "bias_global" in fitted:
        res["models"]["bias_global"]["b"] = fitted["bias_global"].b
    if "bias_kind" in fitted:
        res["models"]["bias_kind"]["by_kind"] = fitted["bias_kind"].bg
    return res


# ------------------------------------------------------------------ markdown
def _f(x, p=1):
    return "nan" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{p}f}"


def _cell(e, with_delta=True):
    s = f"{_f(e['est'])} [{_f(e['lo'])}, {_f(e['hi'])}]"
    if with_delta and "delta" in e:
        s += f" ; d {_f(e['delta'], 2)} [{_f(e['dlo'], 2)}, {_f(e['dhi'], 2)}]"
    return s


def score_table(scores: dict, title: str) -> str:
    cols = ["item_mape", "item_medape", "name_mape", "scan_mape", "item_signed_mean", "scan_signed_mean"]
    L = [f"### {title}", "", "Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).", "",
         "| model | N items / names / scans / scenes | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    for m, r in scores.items():
        n = r["n"]
        L.append(f"| {m} | {n['item']} / {n['name']} / {n['scan']} / {n['scenes']} | " + " | ".join(_cell(r[c], c.endswith("mape")) for c in cols) + " |")
    return "\n".join(L)


def interval_table(rep: dict, title: str) -> str:
    L = [f"### {title}", "", "| model | method | n | coverage [CI] | mean width (log) | median hi/lo |", "|---|---|---|---|---|---|"]
    for m, r in rep.items():
        for meth, e in r.items():
            if e.get("n"):
                L.append(f"| {m} | {meth} | {e['n']} | {_f(100 * e['coverage'])} [{_f(100 * e['cov_lo'])}, {_f(100 * e['cov_hi'])}] | {_f(e['mean_width_log'], 2)} | {_f(e['median_ratio_hi_lo'], 2)} |")
    return "\n".join(L)


def markdown(res: dict, recipe: str) -> str:
    L = [f"# corrfit, recipe {recipe}", "", f"rows {res['n_rows']}, scenes {res['n_scenes']}, categories {res['n_categories']}", ""]
    if res.get("cv_train"):
        L += [score_table(res["cv_train"], "Grouped CV by category on TRAIN (out-of-fold)"), ""]
    L += [score_table(res["val"], "VAL (selection set)"), "", f"Selection: **{res['selection']['selected']}**.  {res['selection']['rule']}.  Ranking: {res['selection']['ranking']}", ""]
    if "test" in res:
        L += [score_table(res["test"], "TEST (selected model + references only unless --test-all)"), ""]
    L += [interval_table(res["val_intervals"], "80 % intervals on VAL (conformal / CQR calibrated on grouped-CV out-of-fold residuals of TRAIN)"), ""]
    if "test_intervals" in res:
        L += [interval_table(res["test_intervals"], "80 % intervals on TEST (cvcal = calibrated on TRAIN CV; valcal = calibrated on VAL)"), ""]
    if "learning_curve" in res:
        L += ["### Learning curves (mean per-item APE % on VAL, mean over repeats)", "", "| axis | model | frac | n units | rows | item_mape | sd |", "|---|---|---|---|---|---|---|"]
        for r in res["learning_curve"]:
            L.append(f"| {r['axis']} | {r['model']} | {r['frac']:.2f} | {r['n_units']} | {r['n_rows']:.0f} | {_f(r['item_mape'])} | {_f(r['item_mape_sd'])} |")
        L.append("")
    L += ["### Variance of y explained", "", "| stage | OOF train r2_vs_none | OOF train r2_centered | VAL r2_vs_none | VAL r2_centered |", "|---|---|---|---|---|"]
    for n, r in res["variance_explained"].items():
        L.append(f"| {n} | {_f(r['oof_train']['r2_vs_none'], 3)} | {_f(r['oof_train']['r2_centered'], 3)} | {_f(r['val']['r2_vs_none'], 3)} | {_f(r['val']['r2_centered'], 3)} |")
    L.append("")
    if "two_param_vs_full" in res:
        L += [f"two_param coefficients (y = a + b log geom): {res.get('two_param_coef')}", "", f"two_param minus full (item_mape, paired): {json.dumps(res['two_param_vs_full'])}", ""]
    if "permutation_importance" in res:
        L += ["### Permutation importance of the full model (MSE increase of y on VAL)", "", "| feature | mse increase | sd |", "|---|---|---|"]
        L += [f"| {r['feature']} | {r['mse_increase']:.4f} | {r['sd']:.4f} |" for r in res["permutation_importance"]]
    return "\n".join(L) + "\n"


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    return o


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--recipe", default="all", help="v1, v2 or all (default: every recipe in the CSV)")
    ap.add_argument("--models", default=",".join(MODEL_NAMES))
    ap.add_argument("--ckpt", default=str(DEFAULT_CKPT))
    ap.add_argument("--B", type=int, default=BOOT_B)
    ap.add_argument("--seed", type=int, default=BOOT_SEED)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--alpha", type=float, default=ALPHA)
    ap.add_argument("--tie-tol", type=float, default=TIE_TOL_PP)
    ap.add_argument("--lc-repeats", type=int, default=5)
    ap.add_argument("--skip-lc", action="store_true")
    ap.add_argument("--test-all", action="store_true", help="score every model on TEST (default: selected + none + frozen_old only)")
    ap.add_argument("--small-extra", default="", help="comma list of extra feature names (without f_) for small_gbm / small_ridge")
    a = ap.parse_args(argv)
    df = load_items(a.items)
    out = Path(a.out)
    recipes = sorted(df["recipe"].unique()) + ["pooled"] if a.recipe == "all" else [a.recipe]
    for rc in recipes:
        d = (df if rc == "pooled" else df[df["recipe"] == rc]).reset_index(drop=True)
        if not len(split_df(d, "train")) or not len(split_df(d, "val")):
            print(f"== recipe {rc}: {len(d)} rows, empty train or val split: skipped")
            continue
        print(f"== recipe {rc}: {len(d)} rows")
        res = run_recipe(d, a.models.split(","), a.ckpt, a.B, a.seed, a.k, a.alpha, a.tie_tol, a.lc_repeats, not a.skip_lc, a.test_all, [c for c in a.small_extra.split(",") if c])
        (out / rc).mkdir(parents=True, exist_ok=True)
        (out / rc / "results.json").write_text(json.dumps(_jsonable(res), indent=1))
        (out / rc / "report.md").write_text(markdown(res, rc))
        print(f"wrote {out / rc}  selected={res['selection']['selected']}")


if __name__ == "__main__":
    main()
