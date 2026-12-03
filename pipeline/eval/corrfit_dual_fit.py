"""corrfit dual-estimator study, fitting and evaluation (docs/CORRECTION_REFIT.md sections D and E; protocol of the audit docs/CORRECTION_REFIT_AUDIT.md).

Primary view: leave-one-FAMILY-out (LOFO) over TRAIN+VAL (family = SPLIT.json merged-family column `family`), family-clustered paired bootstrap, mean AND median per-item APE,
signed bias, share of families made worse; baseline = the single global bias.  Secondary view: fit on TRAIN, score VAL (selection rule of corrfit_fit).  Held-out and TEST are never read.

Label modes for the generator labels `kind` (SPLIT.json shape kind) and `dish` (manifest container kind): gt (as in section B), pred (classifiers trained on the TRAIN rows' labels from
pipeline features only, cross-fitted for the training rows, so the downstream model sees realistic label noise), none (constant).

Model names:  none, bias_global, two_param, blend_stock, blend_dual, blend_path, bias_kind[gt|pred], small_gbm[gt|pred|none], small_gbm_dual[gt|pred|none], refit, refit_dual,
and `+guard` variants (shrink toward the global bias with the distance from the TRAIN feature box).  `perm<seed>:<model>` = the same model trained on globally permuted training targets.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_fit as C  # noqa: E402

DUAL_SMALL = ["dual_log_vc", "dual_log_vp", "dual_lr_cp", "dual_path_plane", "dual_hidden_frac", "dual_hf_convexity", "dual_hf_fullness"]
GUARD_FEATURES = ["log_geom", "footprint_cm2", "height_mm", "dual_hf_aspect", "dual_hf_convexity", "dual_hf_fullness", "dual_log_vc"]
GUARD_LO, GUARD_HI, GUARD_FULL = 5.0, 95.0, 0.5       # TRAIN percentile box; the correction reverts fully to the global bias at an exceedance of 0.5 box widths
LABELS_NUM_EXCLUDE = ("f_dual_",)
PERM_SEEDS = (1000, 1001, 1002)


# ------------------------------------------------------------------ features
def add_dual_features(df: pd.DataFrame) -> pd.DataFrame:
    """f_dual_* columns from the dual_* columns of corrfit_dual_collect (inference-time quantities only)."""
    d = df.copy()
    lg = lambda v: np.log(np.maximum(pd.to_numeric(v, errors="coerce").to_numpy(float), 1.0))      # noqa: E731
    vc, vp, ve, vs = d["dual_v_carve"], d["dual_v_plane"], d["dual_v_env"], d["dual_v_stock"]
    d["f_dual_log_vc"], d["f_dual_log_vp"], d["f_dual_log_venv"] = lg(vc), lg(vp), lg(ve)
    d["f_dual_lr_cp"] = d["f_dual_log_vc"] - d["f_dual_log_vp"]
    d["f_dual_lr_sc"] = lg(vs) - d["f_dual_log_vc"]
    d["f_dual_path_plane"] = d["dual_path_plane"].astype(float)
    cm = d["dual_carve_model"].to_numpy(float)
    d["f_dual_hidden_frac"] = d["dual_hidden"].to_numpy(float) / np.maximum(cm, 1.0)
    d["f_dual_shell_frac"] = (d["dual_carve_raw"].to_numpy(float) - cm) / np.maximum(d["dual_carve_raw"].to_numpy(float), 1.0)
    d["f_dual_hf_convexity"], d["f_dual_hf_fullness"] = d["dual_hf_convexity"], d["dual_hf_fullness"]
    d["f_dual_hf_contact"], d["f_dual_hf_aspect"] = d["dual_hf_contact"], d["dual_hf_aspect"]
    return d


def dual_cols(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("f_dual_")]


# ------------------------------------------------------------------ label predictors (kind, dish from pipeline features only)
DISH_FEATS = ["sl_dish_dz_mm", "s_ds_deg", "s_ds_scale_mm", "s_ds_n_kept", "s_ds_n_band", "s_ds_h_med_mm", "s_ds_ok", "s_ds_rev", "s_ds_fallback", "s_ds_rim_h_mm", "s_ds_rim_r_mm",
              "s_ds_q", "s_ds_floor_mm", "s_ds_n_wall", "s_ds_n_rim", "s_ds_circle_mad_mm", "s_ds_food_edge_r_mm", "s_plane_n_inliers"]


def _stock_cols(df):
    return [c for c in df.columns if c.startswith("f_") and not c.startswith(LABELS_NUM_EXCLUDE)]


def _clf(seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=100, max_depth=3, learning_rate=0.1, min_samples_leaf=10, random_state=seed)


class LabelPredictor:
    """Predict `kind` (5 classes) and `dish` (plate / bowl) from pipeline features only.  fit(train) learns; cross_fit(train) returns out-of-fold predictions for the training rows."""

    def fit(self, df: pd.DataFrame):
        self.kcols = _stock_cols(df)
        self.dcols = [f"f_{c}" for c in DISH_FEATS if f"f_{c}" in df.columns]
        Xk, Xd = df[self.kcols].to_numpy(float), df[self.dcols].to_numpy(float)
        self.k = _clf().fit(Xk, df["kind"].astype(str)) if df["kind"].nunique() > 1 else None
        self.d = _clf().fit(Xd, df["dish"].astype(str)) if df["dish"].nunique() > 1 else None
        self.k0, self.d0 = df["kind"].astype(str).mode().iat[0], df["dish"].astype(str).mode().iat[0]
        return self

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["kind"] = self.k.predict(df[self.kcols].to_numpy(float)) if self.k is not None else self.k0
        out["dish"] = self.d.predict(df[self.dcols].to_numpy(float)) if self.d is not None else self.d0
        return out

    @classmethod
    def cross_fit(cls, df: pd.DataFrame, k: int = 5) -> pd.DataFrame:
        out = df.copy()
        for tr, te in C.grouped_folds(df, "family" if "family" in df.columns else "category", k, scene_disjoint=False):
            p = cls().fit(df.iloc[tr]).predict(df.iloc[te])
            out.iloc[te, out.columns.get_loc("kind")] = p["kind"].to_numpy()
            out.iloc[te, out.columns.get_loc("dish")] = p["dish"].to_numpy()
        return out


def with_labels(train: pd.DataFrame, test: pd.DataFrame, mode: str):
    """(train', test') with `kind` / `dish` replaced: gt = untouched, none = constants, pred = predicted (train cross-fitted)."""
    if mode == "gt":
        return train, test
    tr, te = train.copy(), test.copy()
    if mode == "none":
        for d in (tr, te):
            d["kind"], d["dish"] = "na", "na"
        return tr, te
    if mode == "pred":
        return LabelPredictor.cross_fit(train), LabelPredictor().fit(train).predict(test)
    raise ValueError(mode)


# ------------------------------------------------------------------ models
class Blend(C.CorrModel):
    """Learned geometric blend: log V_hat = a + sum_j w_j log v_j with w_j >= 0 and a free (centred non-negative least squares on log(true)).  yhat = log V_hat - log v_stock.
    by_path: separate (a, w) for the two stock paths.  cols: the log-volume columns used."""
    name = "blend"

    def __init__(self, cols=("f_dual_log_vc", "f_dual_log_vp"), by_path: bool = False, **kw):
        super().__init__(**kw)
        self.cols, self.by_path = list(cols), by_path

    def _X(self, df):
        X = np.column_stack([df[c].to_numpy(float) if c != "log_stock" else np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0)) for c in self.cols])
        # an estimator that could not be computed falls back to the stock volume
        stock = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0))
        return np.where(np.isfinite(X), X, stock[:, None])

    @staticmethod
    def _nnls(X, t):
        from scipy.optimize import nnls
        mx, mt = X.mean(0), t.mean()
        w, _ = nnls(X - mx, t - mt)
        return float(mt - mx @ w), w

    def _fit_one(self, df):
        X = self._X(df)
        t = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0)) + _yc(df)
        return self._nnls(X, t)

    def _fit(self, df):
        self.g = self._fit_one(df)
        if self.by_path:
            pp = df["f_dual_path_plane"].to_numpy(float) > 0.5
            self.gp = {k: (self._fit_one(df[m]) if m.sum() >= 8 else self.g) for k, m in (("plane", pp), ("carve", ~pp))}
        self._fit_resid_q(df)

    def _predict(self, df):
        X = self._X(df)
        stock = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0))
        if not self.by_path:
            a, w = self.g
            return a + X @ w - stock
        pp = df["f_dual_path_plane"].to_numpy(float) > 0.5
        out = np.empty(len(df))
        for k, m in (("plane", pp), ("carve", ~pp)):
            a, w = self.gp[k]
            out[m] = a + X[m] @ w - stock[m]
        return out


def _yc(df):
    return np.clip(df["y"].to_numpy(float), -C.CLIP, C.CLIP)


class Guard(C.CorrModel):
    """Do-no-harm guard: yhat = b + lambda (yhat_inner - b), b = the global bias (median of training y), lambda = max(0, 1 - d / GUARD_FULL), d = the largest exceedance of the item's guard
    features outside the TRAIN [p5, p95] box, in box widths (0 inside).  Nothing but pipeline quantities is used."""
    name = "guard"

    def __init__(self, inner: C.CorrModel, features=GUARD_FEATURES, **kw):
        super().__init__(with_q=False, **kw)
        self.inner, self.features = inner, list(features)

    def _g(self, df):
        out = []
        for f in self.features:
            col = "log_geom" if f == "log_geom" else f"f_{f}"
            if f == "log_geom":
                out.append(np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0)))
            elif col in df.columns:
                out.append(df[col].to_numpy(float))
        return np.column_stack(out)

    def _fit(self, df):
        self.inner.fit(df)
        self.b = float(np.median(_yc(df)))
        G = self._g(df)
        self.lo, self.hi = np.nanpercentile(G, GUARD_LO, axis=0), np.nanpercentile(G, GUARD_HI, axis=0)

    def lam(self, df):
        G = self._g(df)
        w = np.maximum(self.hi - self.lo, 1e-9)
        ex = np.maximum(np.maximum(self.lo - G, G - self.hi), 0.0) / w
        ex = np.where(np.isfinite(ex), ex, 0.0)
        return np.clip(1.0 - ex.max(1) / GUARD_FULL, 0.0, 1.0)

    def _predict(self, df):
        return self.b + self.lam(df) * (self.inner.predict(df) - self.b)


class Policy(C.CorrModel):
    """Zero- or one-parameter geometric policies: report the plane-closing (`plane`) or the forced-carve (`carve`) volume of every item instead of the stock choice, optionally with the global
    bias of that estimator (median of log(true / v_est) on the training rows).  An estimator that could not be computed falls back to the stock volume."""
    name = "policy"

    def __init__(self, est: str = "plane", bias: bool = False, **kw):
        super().__init__(with_q=False, **kw)
        self.est, self.bias = est, bias

    def _lv(self, df):
        stock = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0))
        v = df["f_dual_log_vp"].to_numpy(float) if self.est == "plane" else df["f_dual_log_vc"].to_numpy(float)
        return np.where(np.isfinite(v), v, stock), stock

    def _fit(self, df):
        lv, stock = self._lv(df)
        self.b = float(np.median(stock + _yc(df) - lv)) if self.bias else 0.0

    def _predict(self, df):
        lv, stock = self._lv(df)
        return lv + self.b - stock


class DropDual(C.CorrModel):
    """Wrap a model so that it never sees the f_dual_* columns (the stock-only comparator of a dual model)."""
    name = "dropdual"

    def __init__(self, inner: C.CorrModel, **kw):
        super().__init__(with_q=False, **kw)
        self.inner = inner

    def _fit(self, df):
        self.inner.fit(df.drop(columns=dual_cols(df)))

    def _predict(self, df):
        return self.inner.predict(df.drop(columns=dual_cols(df)))


def make(name: str):
    """name -> (model factory, label mode, base name).  Syntax: base[_dual][:gt|pred|none][+guard]; `perm` handled by the caller."""
    guard = name.endswith("+guard")
    base = name[:-6] if guard else name
    mode = "gt"
    if ":" in base:
        base, mode = base.split(":")
    small = list(C.SMALL_FEATURES)
    table = {
        "none": lambda: C.make_model("none", with_q=False),
        "bias_global": lambda: C.make_model("bias_global", with_q=False),
        "two_param": lambda: C.make_model("two_param", with_q=False),
        "bias_kind": lambda: C.make_model("bias_kind", with_q=False),
        "plane_only": lambda: Policy("plane", False),
        "plane_bias": lambda: Policy("plane", True),
        "carve_bias": lambda: Policy("carve", True),
        "blend_stock": lambda: Blend(cols=("log_stock",), with_q=False),
        "blend_dual": lambda: Blend(with_q=False),
        "blend_path": lambda: Blend(by_path=True, with_q=False),
        "small_gbm": lambda: C.make_model("small_gbm", with_q=False, features=small),
        "small_gbm_dual": lambda: C.make_model("small_gbm", with_q=False, features=small + DUAL_SMALL),
        "refit": lambda: DropDual(C.make_model("frozen_recipe_refit", with_q=False)),
        "refit_dual": lambda: C.make_model("frozen_recipe_refit", with_q=False),
    }
    f = table[base]
    if guard:
        g0 = f
        f = lambda: Guard(g0())                                                              # noqa: E731
    return f, mode, base


def fit_predict(name: str, train: pd.DataFrame, test: pd.DataFrame, perm_seed: int | None = None, cache: dict | None = None) -> np.ndarray:
    """Fit `name` on train, predict test.  `perm<seed>:<name>` = the same model on globally permuted training targets.  `cache` shares the (expensive, y-independent) label predictions."""
    if name.startswith("perm"):
        head, name = name.split(":", 1)
        perm_seed = int(head[4:])
    f, mode, base = make(name)
    if mode == "gt":
        tr, te = train, test
    else:
        cache = {} if cache is None else cache
        if mode not in cache:
            cache[mode] = with_labels(train, test, mode)
        tr, te = cache[mode]
    if perm_seed is not None:
        tr = tr.copy()
        tr["y"] = np.random.default_rng(perm_seed).permutation(tr["y"].to_numpy())
    return f().fit(tr.reset_index(drop=True)).predict(te.reset_index(drop=True))


# ------------------------------------------------------------------ LOFO
_G: dict = {}


def _init(train, test, names):
    _G.update(train=train, test=test, names=names)


def _fold(args):
    fam, perm_seed = args
    train, test, names = _G["train"], _G["test"], _G["names"]
    te = test[test["family"] == fam]
    tr = train[(train["family"] != fam) & (~train["scene"].isin(te["scene"].unique()))]
    out, cache = {}, {}
    for n in names:
        out[n] = fit_predict(n, tr, te, perm_seed, cache)
    return fam, te.index.to_numpy(), out


def lofo(train: pd.DataFrame, names: list[str], test: pd.DataFrame | None = None, workers: int = 5, perm_seed: int | None = None) -> dict:
    """Leave-one-family-out OOF predictions {name: yhat (len(test))}.  test defaults to train; a different `test` table (e.g. SAM-mask rows) is predicted family by family by models fitted on `train` rows
    (GT-trained -> SAM-deployed).  Rows of `train` from scenes that hold a test-family item are dropped."""
    test = train if test is None else test
    fams = sorted(test["family"].astype(str).unique())
    res = {n: np.full(len(test), np.nan) for n in names}
    train = train.reset_index(drop=True)
    test = test.reset_index(drop=True)
    if workers > 1:
        with ProcessPoolExecutor(workers, initializer=_init, initargs=(train, test, names)) as ex:
            outs = list(ex.map(_fold, [(f, perm_seed) for f in fams]))
    else:
        _init(train, test, names)
        outs = [_fold((f, perm_seed)) for f in fams]
    for fam, idx, out in outs:
        for n, y in out.items():
            res[n][idx] = y
    return res


# ------------------------------------------------------------------ metrics
def ape(df: pd.DataFrame, yhat) -> np.ndarray:
    return 100.0 * np.abs(df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(yhat, float)) / df["true_vol_ml"].to_numpy(float) - 1.0)


def signed(df: pd.DataFrame, yhat) -> np.ndarray:
    return 100.0 * (df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(yhat, float)) / df["true_vol_ml"].to_numpy(float) - 1.0)


def _ci(v):
    return [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]


def cluster_stats(df: pd.DataFrame, yhats: dict, cluster: str = "family", refs=("none", "bias_global"), pairs=(), B: int = 2000, seed: int = 0, extra_ape: dict | None = None) -> dict:
    """Mean / median APE and signed bias with cluster-bootstrap CIs (clusters resampled with replacement, draws shared by all models), paired deltas vs refs and explicit pairs
    [(a, b)] (a - b), share of clusters where a is worse than b."""
    cl = df[cluster].astype(str).to_numpy()
    ids = np.unique(cl)
    idx = [np.flatnonzero(cl == c) for c in ids]
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(ids), (B, len(ids)))
    A = {m: ape(df, y) for m, y in yhats.items()}
    S = {m: signed(df, y) for m, y in yhats.items()}
    for m, a in (extra_ape or {}).items():                  # precomputed per-item APE (e.g. the seed-average of the permuted-label controls)
        A[m], S[m] = np.asarray(a, float), np.full(len(df), np.nan)
    dist = {m: {"mean": np.empty(B), "median": np.empty(B)} for m in A}
    for b in range(B):
        rows = np.concatenate([idx[i] for i in picks[b]])
        for m, a in A.items():
            v = a[rows]
            dist[m]["mean"][b], dist[m]["median"][b] = v.mean(), np.median(v)
    out = {"n_clusters": int(len(ids)), "n_items": int(len(df)), "models": {}, "pairs": {}}
    for m, a in A.items():
        out["models"][m] = {"mean": float(a.mean()), "mean_ci": _ci(dist[m]["mean"]), "median": float(np.median(a)), "median_ci": _ci(dist[m]["median"]),
                            "signed_mean": float(S[m].mean()), "signed_median": float(np.median(S[m])),
                            "macro": float(pd.Series(a).groupby(cl).mean().mean())}
    plist = [(m, r) for m in A for r in refs if r in A and r != m] + [p for p in pairs if p[0] in A and p[1] in A]
    for m, r in plist:
        key = f"{m} - {r}"
        e = {}
        for s in ("mean", "median"):
            d = dist[m][s] - dist[r][s]
            e[s] = float(out["models"][m][s] - out["models"][r][s])
            e[s + "_ci"] = _ci(d)
        fm = pd.Series(A[m]).groupby(cl).mean()
        fr = pd.Series(A[r]).groupby(cl).mean()
        e["share_clusters_worse"] = float((fm > fr).mean())
        out["pairs"][key] = e
    return out


def select_on(df: pd.DataFrame, yhats: dict, order: list[str], tie: float = C.TIE_TOL_PP) -> dict:
    """Selection rule of corrfit_fit on VAL: lowest mean per-item APE, a more complex model must win by more than `tie` pp."""
    sc = {m: float(ape(df, yhats[m]).mean()) for m in order if m in yhats}
    best = order[0]
    for m in order[1:]:
        if m in sc and sc[m] < sc[best] - tie:
            best = m
    return {"selected": best, "scores": sc, "order": order}


def fmt(e: dict, k: str = "mean") -> str:
    lo, hi = e[f"{k}_ci"]
    return f"{e[k]:.1f} [{lo:.1f}, {hi:.1f}]"


def fmt_pair(p: dict, k: str = "mean") -> str:
    lo, hi = p[f"{k}_ci"]
    return f"{p[k]:+.2f} [{lo:+.2f}, {hi:+.2f}]"
