"""Learned per-item volume models on the synth_learn features.

Tabular: sklearn HistGradientBoosting on y = log(GT / base) (base = a geometric estimate; base=None -> y = log GT), point model + q10/q50/q90 quantile
models + optional scene-bootstrap bag.  kNN ambiguity probe.  Optional height-map CNN (torch, imported lazily).
"""
from __future__ import annotations

import hashlib
import pickle
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

from synth_learn.features import feature_columns

BASES = ["v_stack_ml", "v_r2_ml", "v_stack_noclass_ml", "v_env_ml", "hull_convex_ml", "plane_closed_ml", "carve_model_ml", None]
# columns that carry the frozen amodal U-Net / sauce constant (both fitted on v3 TRAIN rows: in-sample there, out-of-sample on val / test)
AMODAL_COLS = ["amodal_add_ml", "amodal_add_gated_ml", "v_r3_ml", "v_stack_ml", "v_stack_noclass_ml", "sauce_layer_ml", "a_obs_cm2"]
FALLBACK, FLOOR = "v_r2_ml", 0.1
NON_FEATURE = {"scene", "src_dir", "asset"}                       # columns added by data.load (strings / ids)


@dataclass
class Spec:
    base: str | None = "v_stack_ml"
    use_class: bool = True
    drop_amodal: bool = False
    loss: str = "squared_error"
    lr: float = 0.05
    n_iter: int = 150
    depth: int = 3
    leaf: int = 20
    l2: float = 1.0

    def cols(self, all_cols) -> list[str]:
        c = [x for x in feature_columns(list(all_cols), self.use_class) if x not in NON_FEATURE]
        return [x for x in c if not (self.drop_amodal and x in AMODAL_COLS)]

    def tag(self) -> str:
        return f"{self.base or 'direct'}|{'cls' if self.use_class else 'nocls'}|{'noamod' if self.drop_amodal else 'amod'}|{self.loss[:3]}"


def base_value(df: pd.DataFrame, base: str | None) -> np.ndarray:
    if base is None:
        return np.ones(len(df))
    b = df[base].to_numpy(float).copy()
    fb = df[FALLBACK].to_numpy(float)
    bad = ~np.isfinite(b) | (b <= 0)
    b[bad] = fb[bad]
    return np.maximum(np.nan_to_num(b, nan=1.0), FLOOR)


def target(df: pd.DataFrame, base: str | None) -> np.ndarray:
    return np.log(df["lbl_gt_ml"].to_numpy(float)) - np.log(base_value(df, base))


def design(df: pd.DataFrame, cols) -> np.ndarray:
    return df.reindex(columns=cols).to_numpy(np.float32)


def _hgb(spec: Spec, loss=None, quantile=None, seed=0):
    kw = dict(loss=loss or spec.loss, learning_rate=spec.lr, max_iter=spec.n_iter, max_depth=spec.depth, min_samples_leaf=spec.leaf,
              l2_regularization=spec.l2, early_stopping=False, random_state=seed)
    if quantile is not None:
        kw.update(loss="quantile", quantile=quantile)
    return HGB(**kw)


class Bundle:
    """Fitted tabular models of one Spec.  predict(df) -> dict(lr, vol, base, q10, q50, q90 (volumes), width (log q90-q10), std (bag std of lr))."""

    def __init__(self, spec, cols, point, quants, bag):
        self.spec, self.cols, self.point, self.quants, self.bag = spec, list(cols), point, quants, bag

    def predict(self, df: pd.DataFrame) -> dict:
        X, b = design(df, self.cols), base_value(df, self.spec.base)
        lr = self.point.predict(X)
        out = {"lr": lr, "base": b, "vol": b * np.exp(lr)}
        if self.bag:
            P = np.stack([m.predict(X) for m in self.bag])
            out.update(lr_bag=P.mean(0), std=P.std(0), vol_bag=b * np.exp(P.mean(0)))
        if self.quants:
            Q = np.sort(np.stack([self.quants[q].predict(X) for q in sorted(self.quants)]), 0)     # non-crossing
            for q, v in zip(sorted(self.quants), Q):
                out[f"q{int(round(q * 100))}"] = b * np.exp(v)
            out["width"] = Q[-1] - Q[0]
        return out


def fit_bundle(spec: Spec, df: pd.DataFrame, seed: int = 0, quantiles=(), n_bag: int = 0, cols=None) -> Bundle:
    cols = list(cols) if cols is not None else spec.cols(df.columns)
    X, y = design(df, cols), target(df, spec.base)
    point = _hgb(spec, seed=seed).fit(X, y)
    quants = {q: _hgb(spec, quantile=q, seed=seed).fit(X, y) for q in quantiles}
    bag = []
    if n_bag:
        rng = np.random.default_rng(seed)
        sc = df["scene"].to_numpy()
        us = np.unique(sc)
        rows = {s: np.flatnonzero(sc == s) for s in us}
        for m in range(n_bag):
            ix = np.concatenate([rows[s] for s in rng.choice(us, len(us))])
            bag.append(_hgb(spec, seed=seed + m + 1).fit(X[ix], y[ix]))
    return Bundle(spec, cols, point, quants, bag)


def cv_oof(df: pd.DataFrame, folds, spec: Spec, quantiles=(), n_bag: int = 0, seed: int = 0) -> dict:
    """Out-of-fold predictions (every item is tested once); arrays aligned with df."""
    out = {}
    for tr, te in folds:
        p = fit_bundle(spec, df.iloc[tr], seed=seed, quantiles=quantiles, n_bag=n_bag).predict(df.iloc[te])
        for k, v in p.items():
            out.setdefault(k, np.full(len(df), np.nan))[te] = v
    return out


def save_bundle(b: Bundle, path: str) -> str:
    blob = pickle.dumps({"spec": asdict(b.spec), "cols": b.cols, "point": b.point, "quants": b.quants, "bag": b.bag})
    open(path, "wb").write(blob)
    return hashlib.sha256(blob).hexdigest()


def load_bundle(path: str) -> Bundle:
    d = pickle.load(open(path, "rb"))
    return Bundle(Spec(**d["spec"]), d["cols"], d["point"], d["quants"], d["bag"])


# ------------------------------------------------------------------ kNN ambiguity probe
NN_LOG = ["fp_area_cm2", "h_max_mm", "h_mean_mm", "plane_closed_ml", "carve_model_ml", "hull_convex_ml", "v_r2_ml"]
NN_LIN = ["fp_circularity", "fp_elongation", "h_over_sqrt_area", "top_seen_ge3", "porosity", "contact_frac", "frac_under_nbr", "rough_mm"]


def nn_matrix(df: pd.DataFrame, with_kind: bool, kind_weight: float = 3.0) -> np.ndarray:
    Z = [np.log(np.maximum(df[c].to_numpy(float), 1e-3)) for c in NN_LOG] + [df[c].to_numpy(float) for c in NN_LIN]
    Z = np.stack(Z, 1)
    Z = np.where(np.isfinite(Z), Z, np.nanmedian(Z, 0, keepdims=True))
    Z = (Z - Z.mean(0)) / np.maximum(Z.std(0), 1e-9)
    if with_kind:
        Z = np.c_[Z, kind_weight * pd.get_dummies(df["kind"]).to_numpy(float)]
    return Z


def knn_probe(df: pd.DataFrame, folds, k: int = 5, with_kind: bool = True, Z=None) -> pd.DataFrame:
    """For each item the k nearest items among the fold's TRAIN side (other scenes, other mesh assets under mode='strict') in the standardised observable space.
    Columns: dist (mean of k), mad_lgt / iqr_lgt (spread of log GT among them), mad_lr (spread of log GT/v_r2), pred_ape (APE of the neighbours' median volume),
    own_dev (|log GT_item - median log GT of neighbours|)."""
    Z = nn_matrix(df, with_kind) if Z is None else Z
    lgt = np.log(df["lbl_gt_ml"].to_numpy(float))
    lr = lgt - np.log(base_value(df, "v_r2_ml"))
    rows = []
    for tr, te in folds:
        D = np.sqrt(((Z[te][:, None, :] - Z[tr][None]) ** 2).sum(2))
        nb = np.argsort(D, 1)[:, :k]
        for a, i in enumerate(te):
            j, g, r = tr[nb[a]], lgt[tr[nb[a]]], lr[tr[nb[a]]]
            rows.append({"idx": i, "dist": float(D[a, nb[a]].mean()), "mad_lgt": float(np.median(np.abs(g - np.median(g)))),
                         "iqr_lgt": float(np.subtract(*np.percentile(g, [75, 25]))), "mad_lr": float(np.median(np.abs(r - np.median(r)))),
                         "own_dev": float(abs(lgt[i] - np.median(g))), "pred_ape": float(abs(np.exp(np.median(g) - lgt[i]) - 1))})
    return pd.DataFrame(rows).set_index("idx").sort_index()


# ------------------------------------------------------------------ CNN on the 10 x 64 x 64 height-map grids + tabular features
class TabPrep:
    """signed log1p, NaN -> train median, z-score, clip +-5."""

    def fit(self, X):
        T = np.sign(X) * np.log1p(np.abs(X))
        self.med = np.nanmedian(T, 0)
        self.med = np.where(np.isfinite(self.med), self.med, 0.0)
        T = np.where(np.isfinite(T), T, self.med)
        self.mu, self.sd = T.mean(0), np.maximum(T.std(0), 1e-6)
        return self

    def __call__(self, X):
        T = np.sign(X) * np.log1p(np.abs(X))
        T = np.where(np.isfinite(T), T, self.med)
        return np.clip((T - self.mu) / self.sd, -5, 5).astype(np.float32)


def dihedral(x, t):
    """t in 0..7: rot90 k = t % 4, flip last axis if t >= 4; x (..., H, W) torch or numpy, same transform on all channels."""
    import torch
    x = torch.rot90(x, t % 4, dims=(-2, -1))
    return torch.flip(x, dims=(-1,)) if t >= 4 else x


def make_net(c_in: int, n_tab: int, w: int = 24, drop: float = 0.2):
    import torch
    import torch.nn as nn

    def blk(i, o):
        return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(blk(c_in, w), blk(w, 2 * w), blk(2 * w, 4 * w), blk(4 * w, 4 * w))
            self.tab = nn.Sequential(nn.Linear(n_tab, 64), nn.ReLU(), nn.Dropout(drop))
            self.head = nn.Sequential(nn.Linear(8 * w + 64, 64), nn.ReLU(), nn.Dropout(drop), nn.Linear(64, 1))

        def forward(self, g, t):
            f = self.conv(g)
            f = torch.cat([f.mean((2, 3)), f.amax((2, 3))], 1)
            return self.head(torch.cat([f, self.tab(t)], 1)).squeeze(-1)

    return Net()


def fit_cnn(G, T, y, epochs=60, bs=32, lr=2e-3, wd=1e-2, seed=0, dev="cpu", w=24):
    """G (n,C,64,64) float, T (n,F) float32 (prepped), y (n,) log-ratio.  Dihedral augmentation, Huber loss, cosine lr.  Returns the trained net."""
    import torch
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = make_net(G.shape[1], T.shape[1], w).to(dev)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    steps = epochs * int(np.ceil(len(y) / bs))
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps)
    Gt, Tt, yt = (torch.as_tensor(a).to(dev) for a in (G.astype(np.float32), T, y.astype(np.float32)))
    for _ in range(epochs):
        net.train()
        perm = rng.permutation(len(y))
        for s in range(0, len(y), bs):
            ix = perm[s:s + bs]
            if len(ix) < 2:
                continue
            g = Gt[ix]
            tt = rng.integers(0, 8, len(ix))
            g = torch.stack([dihedral(g[a], int(tt[a])) for a in range(len(ix))])
            loss = torch.nn.functional.huber_loss(net(g, Tt[ix]), yt[ix], delta=0.2)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sch.step()
    return net


def predict_cnn(net, G, T, dev="cpu"):
    """Mean over the 8 dihedral views."""
    import torch
    net.eval()
    g, t = torch.as_tensor(G.astype(np.float32)).to(dev), torch.as_tensor(T).to(dev)
    with torch.no_grad():
        return np.mean([net(dihedral(g, k), t).cpu().numpy() for k in range(8)], 0)
