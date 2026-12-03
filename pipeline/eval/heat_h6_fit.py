"""H6 models and validation (cluster: needs scikit-learn; torch for the point / height-map models).  Writes predictions only; scoring is `eval.heat_h6_report` (numpy).

    python -m eval.heat_h6_fit dev  --pkl single=/p/single.pkl food=/p/food.pkl --out preds_dev.json [--nn] [--seeds 3]
    python -m eval.heat_h6_fit xfer --train tag=a.pkl [tag=b.pkl ..] --eval tag=c.pkl [..] --out preds_ng.json [--nn]

Models (docs/HEATMAP_CONSENSUS.md Part B):
  GBMI   instance-level residual estimator: gradient boosting on the instance feature vector (heatmap statistics of the instance's own and neighbouring points, frozen pipeline volume ...)
         -> ln(GT volume of the item / frozen pipeline volume); corrected volume = pipeline volume x exp(pred).  Baselines: zero (= the frozen pipeline), bias-only (training median).
  GBMF   per-food estimator on heatmap-weighted statistics (bar for the neural models): target ln(GT volume of the name / measured region total), V = total x exp(pred);
         ablations: hard (baseline hard-mask statistics instead of the heatmap), norb (no rival / background / entropy statistics), geom (geometry + name only); `cons` = sum-to-total consistency
         (the names' volumes are rescaled so that they sum to rho x the measured total, rho = training median of GT total / measured total).
  NNP    per-point allocation network on the whole-plate cloud: per point MLP + global context -> a_i in (0, 2); V_k = sum_i wv_i a_i (physical weights: the carved region volume spread over the
         food points); Gaussian head for ln V (heteroscedastic).  Channels per target k: xyz, height above dish, normals, colour, views, entropy, p(k | pt), rival max, background, fg flag.
         Ablations: hard (hard-mask channel instead of the heatmap), norb (no rival / background / entropy), geom (name embedding + geometry only).
  NNH    top-down height-map CNN (32 x 32 grid) with the same heat channels.
Validation protocols: loso (leave-scene-out, groups = scene name, both dumps of a scene held out together), loco (leave-food-category-out: train on scenes that do not contain the category, predict the
category's items / names), xfer (train on one set, predict others).
"""
from __future__ import annotations

import argparse
import json
import pickle
import time
from pathlib import Path

import numpy as np

SEEDS = 3


# ----------------------------------------------------------------------------- data access
def load(specs: list[str]) -> list[dict]:
    recs = []
    for sp in specs:
        tag, path = sp.split("=", 1)
        d = pickle.load(open(path, "rb"))
        for r in d["recs"]:
            r["uid"] = f"{tag}:{r['scene']}"
            r["group"] = r["scene"]
            r["tag"] = tag
            recs.append(r)
    return recs


def inst_xy(recs):
    X, y, ref = [], [], []
    for r in recs:
        for row in r["inst"]:
            X.append(row["F"])
            y.append(np.log(row["target"] / row["pipe"]) if row["target"] else np.nan)
            ref.append((r["uid"], row["id"]))
    return np.array(X, float).reshape(len(X), -1), np.array(y, float), ref


NAME_GROUPS = {"geom": ["c_k", "K", "n_total", "ln_corr_total", "ln_unit", "plane_mode", "bowl", "n_inst_A1"],
               "norb_drop": ["contact", "bg", "ent"]}


def name_xy(recs, variant: str, feats: list[str], hfeats: list[str]):
    cols_soft = list(range(len(feats)))
    if variant == "geom":
        cols_soft = [feats.index(f) for f in NAME_GROUPS["geom"]]
    elif variant == "norb":
        cols_soft = [i for i, f in enumerate(feats) if f not in NAME_GROUPS["norb_drop"]]
    elif variant == "hard":
        base = [feats.index(f) for f in ("c_k", "K", "n_total", "ln_corr_total", "ln_unit", "plane_mode", "bowl")]
        cols_soft = base
    X, y, ref, corr = [], [], [], []
    for r in recs:
        for row in r["name_rows"]:
            f = [row["F"][i] for i in cols_soft]
            if variant == "hard":
                f = f + list(row["FH"])
            X.append(f)
            y.append(np.log(row["gt"] / r["corr"]) if row["gt"] > 0 else np.nan)
            ref.append((r["uid"], row["name"]))
            corr.append(r["corr"])
    return np.array(X, float), np.array(y, float), ref, np.array(corr)


def gbr(loss="huber", alpha=None, seed=0):
    from sklearn.ensemble import GradientBoostingRegressor
    kw = dict(n_estimators=120, learning_rate=0.05, max_depth=2, subsample=0.8, min_samples_leaf=4, random_state=seed)
    if loss == "quantile":
        return GradientBoostingRegressor(loss="quantile", alpha=alpha, **kw)
    return GradientBoostingRegressor(loss="huber", alpha=0.9, **kw)


# ----------------------------------------------------------------------------- GBM models
def fit_predict_gbm(train: list[dict], test: list[dict], feats, hfeats, quantiles: bool = True) -> dict:
    out: dict = {"inst": {}, "name": {}}
    Xi, yi, ri = inst_xy(train)
    ok = np.isfinite(yi)
    Xt, _, rt = inst_xy(test)
    if len(Xt):
        if ok.sum() >= 10:
            m = gbr().fit(Xi[ok], yi[ok])
            pr = m.predict(Xt)
            q = [gbr("quantile", a).fit(Xi[ok], yi[ok]).predict(Xt) for a in (0.1, 0.9)] if quantiles else [pr, pr]
            bias = float(np.median(yi[ok]))
        else:
            pr, q, bias = np.zeros(len(Xt)), [np.zeros(len(Xt))] * 2, 0.0
        for k, (u, i) in enumerate(rt):
            out["inst"].setdefault(u, {})[str(i)] = {"gbmi": float(pr[k]), "q10": float(q[0][k]), "q90": float(q[1][k]), "bias": bias}
    # per-food
    rho = float(np.median([r["gt_total"] / r["corr"] for r in train if r["corr"] > 0])) if train else 1.0
    for var in ("full", "hard", "norb", "geom"):
        Xn, yn, rn, cn = name_xy(train, var, feats, hfeats)
        Xs, _, rs, cs = name_xy(test, var, feats, hfeats)
        ok = np.isfinite(yn)
        if not len(Xs):
            continue
        if ok.sum() >= 10:
            m = gbr().fit(Xn[ok], yn[ok])
            pr = m.predict(Xs)
            qq = [gbr("quantile", a).fit(Xn[ok], yn[ok]).predict(Xs) for a in (0.1, 0.9)] if quantiles else [pr, pr]
        else:
            pr = np.zeros(len(Xs))
            qq = [pr, pr]
        for k, (u, nm) in enumerate(rs):
            out["name"].setdefault(u, {}).setdefault(nm, {})[f"gbmf_{var}"] = {"v": float(cs[k] * np.exp(pr[k])), "lo": float(cs[k] * np.exp(qq[0][k])), "hi": float(cs[k] * np.exp(qq[1][k]))}
        out.setdefault("rho", {})[var] = rho
    return out


# ----------------------------------------------------------------------------- neural models
def _channels(r: dict, k: int, variant: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(points, C) channel matrix of the cloud for target k, per-point physical weights (mL), global scalars."""
    c = r["cloud"]
    n = len(c["h_dish"])
    qk = c["qn"][:, k]
    K = c["qn"].shape[1]
    riv = np.delete(c["qn"], k, axis=1).max(1) if K > 1 else np.zeros(n, np.float32)
    hardk = (c["hard"] == k).astype(np.float32)
    hardo = ((c["hard"] >= 0) & (c["hard"] != k)).astype(np.float32)
    geom = [c["local"][:, 0] / 0.1, c["local"][:, 1] / 0.1, c["h_dish"] / 0.03, c["normals"][:, 0], c["normals"][:, 1], c["normals"][:, 2], c["rgb"][:, 0], c["rgb"][:, 1], c["rgb"][:, 2],
            c["nviews"], c["fg"].astype(np.float32)]
    if variant == "full":
        ch = geom + [c["entropy"], qk, riv, c["pbg"]]
    elif variant == "hard":
        ch = geom + [hardk, hardo, c["pbg"]]
    elif variant == "norb":
        ch = geom + [qk]
    elif variant == "geom":
        ch = geom
    else:
        raise ValueError(variant)
    wv = c["wv"].astype(np.float32)
    ln_unit = np.log(r["unit"][k]) if "unit" in r else 4.0
    glob = np.array([r["counts"][k], len(r["names"]), np.log(max(r["corr"], 1e-3)), ln_unit, r["plane_mode"]], np.float32)
    return np.stack(ch, 1).astype(np.float32), wv, glob


def _grid(r: dict, k: int, variant: str, G: int = 32, half: float = 0.12) -> np.ndarray:
    c = r["cloud"]
    pt, wv, _ = _channels(r, k, variant)
    n = len(pt)
    ix = np.clip(((c["local"][:, 0] + half) / (2 * half) * G).astype(int), 0, G - 1)
    iy = np.clip(((c["local"][:, 1] + half) / (2 * half) * G).astype(int), 0, G - 1)
    flat = ix * G + iy
    nch = pt.shape[1]
    out = np.zeros((nch + 2, G, G), np.float32)
    cnt = np.bincount(flat, minlength=G * G).astype(np.float32)
    for ch in range(nch):
        s = np.bincount(flat, weights=pt[:, ch], minlength=G * G)
        out[ch] = (s / np.maximum(cnt, 1)).reshape(G, G)
    hm = np.full(G * G, 0.0, np.float32)
    np.maximum.at(hm, flat, c["h_dish"].astype(np.float32) / 0.03)
    out[nch] = hm.reshape(G, G)
    out[nch + 1] = np.bincount(flat, weights=wv, minlength=G * G).reshape(G, G) / max(float(wv.sum()), 1e-6) * G
    return out


def samples_nn(recs: list[dict], variant: str, grid: bool = False):
    S = []
    for r in recs:
        r["unit"] = [float(np.exp(row["F"][6])) for row in r["name_rows"]]
        for k, row in enumerate(r["name_rows"]):
            x, wv, g = _channels(r, k, variant)
            if grid:
                S.append((r["uid"], row["name"], _grid(r, k, variant), None, g, row["gt"], r["corr"]))
            else:
                S.append((r["uid"], row["name"], x, wv, g, row["gt"], r["corr"]))
    return S


def train_nn(train_S, test_S, variant: str, seed: int, grid: bool, epochs: int = 150, bs: int = 16):
    import torch
    import torch.nn as nn
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    C = train_S[0][2].shape[0 if grid else 1]
    GD = 5

    class Pt(nn.Module):
        def __init__(self):
            super().__init__()
            self.f = nn.Sequential(nn.Linear(C, 48), nn.ReLU(), nn.Linear(48, 48), nn.ReLU())
            self.g = nn.Sequential(nn.Linear(96 + GD, 48), nn.ReLU())
            self.a = nn.Linear(48 + 48, 1)
            self.s = nn.Linear(48, 1)

        def forward(self, x, wv, g):                                   # x (B, N, C), wv (B, N), g (B, GD)
            h = self.f(x)
            z = self.g(torch.cat([h.max(1)[0], h.mean(1), g], 1))
            a = 2 * torch.sigmoid(self.a(torch.cat([h, z[:, None, :].expand(-1, h.shape[1], -1)], 2))).squeeze(2)
            return torch.log((wv * a).sum(1) + 1e-3), self.s(z).squeeze(1)

    class Cn(nn.Module):
        def __init__(self):
            super().__init__()
            self.c = nn.Sequential(nn.Conv2d(C, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(16, 24, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(24, 32, 3, padding=1), nn.ReLU(),
                                   nn.AdaptiveAvgPool2d(1))
            self.h = nn.Sequential(nn.Linear(32 + GD, 32), nn.ReLU(), nn.Linear(32, 2))

        def forward(self, x, wv, g):                                   # x (B, C, G, G)
            o = self.h(torch.cat([self.c(x).flatten(1), g], 1))
            return o[:, 0] + g[:, 2], o[:, 1]                          # ln V = ln(measured total) + learned log-fraction

    net = Cn() if grid else Pt()
    opt = torch.optim.Adam(net.parameters(), lr=3e-3, weight_decay=1e-4)
    keep = [i for i, t in enumerate(train_S) if t[5] > 0]
    X = torch.tensor(np.stack([train_S[i][2] for i in keep]))
    W = None if grid else torch.tensor(np.stack([train_S[i][3] for i in keep]))
    G = torch.tensor(np.stack([train_S[i][4] for i in keep]))
    Y = torch.tensor(np.log(np.array([max(train_S[i][5], 1e-3) for i in keep], np.float32)))
    n = len(keep)
    for ep in range(epochs):
        perm = rng.permutation(n)
        for j in range(0, n, bs):
            ix = torch.tensor(perm[j:j + bs])
            mu, ls = net(X[ix], None if grid else W[ix], G[ix])
            ls = torch.clamp(ls, -3, 2)
            loss = (0.5 * ((mu - Y[ix]) / torch.exp(ls)) ** 2 + ls + 0.5 * nn.functional.smooth_l1_loss(mu, Y[ix], reduction="none")).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    out = {}
    net.eval()
    with torch.no_grad():
        Xt = torch.tensor(np.stack([t[2] for t in test_S]))
        Wt = None if grid else torch.tensor(np.stack([t[3] for t in test_S]))
        Gt = torch.tensor(np.stack([t[4] for t in test_S]))
        mu, ls = net(Xt, Wt, Gt)
        for (u, nm, *_), m, l in zip(test_S, mu.tolist(), ls.tolist()):
            sd = float(np.exp(np.clip(l, -3, 2)))
            out.setdefault(u, {})[nm] = {"v": float(np.exp(m)), "lo": float(np.exp(m - 1.2816 * sd)), "hi": float(np.exp(m + 1.2816 * sd))}
    return out


def fit_predict_nn(train: list[dict], test: list[dict], seeds: int, variants=("full", "hard", "norb", "geom"), cnn_variants=("full",)) -> dict:
    res: dict = {}
    for kind, vs, grid in (("nnp", variants, False), ("nnh", cnn_variants, True)):
        for var in vs:
            trS, teS = samples_nn(train, var, grid), samples_nn(test, var, grid)
            if not trS or not teS:
                continue
            acc: dict = {}
            for s in range(seeds):
                o = train_nn(trS, teS, var, s, grid)
                for u, d in o.items():
                    for nm, v in d.items():
                        acc.setdefault((u, nm), []).append((v["v"], v["lo"], v["hi"]))
            for (u, nm), vals in acc.items():
                a = np.array(vals)
                res.setdefault(u, {}).setdefault(nm, {})[f"{kind}_{var}"] = {"v": float(np.exp(np.mean(np.log(a[:, 0])))), "lo": float(np.exp(np.mean(np.log(a[:, 1])))), "hi": float(np.exp(np.mean(np.log(a[:, 2])))),
                                                                          "v_seeds": [float(x) for x in a[:, 0]]}
    return res


def merge(dst: dict, src: dict) -> None:
    for k, v in src.items():
        if isinstance(v, dict) and k in dst and isinstance(dst[k], dict):
            merge(dst[k], v)
        else:
            dst[k] = v


# ----------------------------------------------------------------------------- protocols
def run_dev(recs: list[dict], feats, hfeats, nn: bool, seeds: int, log, fold: int | None = None) -> dict:
    out: dict = {"loso": {}, "loco": {}}
    if fold is not None:                                                     # neural cross-validation fold only (array job)
        groups = sorted({r["group"] for r in recs})
        folds = np.array_split(np.random.default_rng(0).permutation(groups), 8)
        fg = set(folds[fold])
        res = fit_predict_nn([r for r in recs if r["group"] not in fg], [r for r in recs if r["group"] in fg], seeds)
        log(f"nn fold {fold} done")
        return {"cv_nn": res}
    groups = sorted({r["group"] for r in recs})
    t0 = time.time()
    for gi_, g in enumerate(groups):
        tr = [r for r in recs if r["group"] != g]
        te = [r for r in recs if r["group"] == g]
        merge(out["loso"], fit_predict_gbm(tr, te, feats, hfeats))
        if gi_ % 5 == 0:
            log(f"loso gbm {gi_ + 1}/{len(groups)} {time.time() - t0:.0f}s")
    # leave-category-out: for every category present, train on scenes without it; test on the scenes' rows of that category only (instances by GT name, names by name)
    cats = sorted({row["name"] for r in recs for row in r["name_rows"]})
    for c in cats:
        te = [r for r in recs if any(row["name"] == c for row in r["name_rows"])]
        tr = [r for r in recs if r["group"] not in {x["group"] for x in te}]
        if len(tr) < 4 or not te:
            continue
        part = fit_predict_gbm(tr, te, feats, hfeats)
        keep = {"inst": {}, "name": {}}
        for u, d in part["name"].items():
            if c in d:
                keep["name"].setdefault(u, {})[c] = d[c]
        for r in te:                                                                                      # instances: only those whose assigned name is the held-out category
            for row in r["inst"]:
                if row["name"] == c and r["uid"] in part["inst"]:
                    keep["inst"].setdefault(r["uid"], {})[str(row["id"])] = part["inst"][r["uid"]][str(row["id"])]
        merge(out["loco"], keep)
    log(f"loco gbm done {time.time() - t0:.0f}s ({len(cats)} categories)")
    if nn:
        folds = np.array_split(np.random.default_rng(0).permutation(groups), 8)
        out["cv_nn"] = {}
        for fi, fg in enumerate(folds):
            fg = set(fg)
            tr = [r for r in recs if r["group"] not in fg]
            te = [r for r in recs if r["group"] in fg]
            merge(out["cv_nn"], fit_predict_nn(tr, te, seeds))
            log(f"nn fold {fi + 1}/8 {time.time() - t0:.0f}s")
    return out


def run_lcurve(train: list[dict], evals: list[dict], feats, hfeats, sizes: list[int], reps: int, log) -> dict:
    """Learning curve of the gradient-boosting models: nested random subsets (by scene) of the training set; `reps` random orders for every size below the full set."""
    groups = sorted({r["group"] for r in train})
    out: dict = {}
    for n in sizes:
        nr = 1 if n >= len(groups) else reps
        for rep in range(nr):
            perm = np.random.default_rng(100 + rep).permutation(groups)
            sel = set(perm[:n])
            tr = [r for r in train if r["group"] in sel]
            out[f"n{min(n, len(groups))}_r{rep}"] = fit_predict_gbm(tr, evals, feats, hfeats, quantiles=False)
            log(f"lcurve n={n} rep={rep}: {len(tr)} train scenes")
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dev", "xfer", "lcurve"])
    ap.add_argument("--sizes", default="10,20,39,75,150,298")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--pkl", nargs="*")
    ap.add_argument("--train", nargs="*")
    ap.add_argument("--eval", nargs="*")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--nn", action="store_true")
    ap.add_argument("--seeds", type=int, default=SEEDS)
    ap.add_argument("--fold", type=int, default=None)
    a = ap.parse_args(argv)
    log = lambda s: print(s, flush=True)                 # noqa: E731
    d0 = pickle.load(open((a.pkl or a.train)[0].split("=", 1)[1], "rb"))
    feats, hfeats = d0["name_feats"], d0["hard_feats"]
    if a.cmd == "dev":
        res = run_dev(load(a.pkl), feats, hfeats, a.nn, a.seeds, log, a.fold)
    elif a.cmd == "lcurve":
        res = run_lcurve(load(a.train), load(a.eval), feats, hfeats, [int(x) for x in a.sizes.split(",")], a.reps, log)
    else:
        tr, te = load(a.train), load(a.eval)
        res = {"xfer": fit_predict_gbm(tr, te, feats, hfeats)}
        if a.nn:
            res["xfer_nn"] = fit_predict_nn(tr, te, a.seeds)
        log(f"train scenes {len(tr)}, eval scenes {len(te)}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
