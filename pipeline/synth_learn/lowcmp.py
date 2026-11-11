"""Low-elevation capture test on TRAIN-POOL data only: same scenes (same items, same GT) rendered with the standard camera ring (feats/gen_train rows) and with
low-elevation cameras (feats/low_train rows, synth_learn.lowelev).  Conditions on the matched items:
  A std      : standard-view features
  B low      : low-elevation-view features
  C std+low  : standard features + the low-view features as extra columns (prefix low_)
Metrics: (1) the raw geometric bases (carve_model, v_r2, plane-closed) per condition; (2) a small gradient-boosting model cross-validated by scene on the matched items only
(repeated scene-grouped 5-fold, OOF log-ratio averaged over repeats), paired scene-bootstrap difference vs A; (3) the FROZEN-protocol pool model (selection.json best_clean spec trained on
the other train-pool scenes) applied to the std and to the low rows of the matched scenes (transfer under the capture change); (4) the kNN ambiguity floor (model.knn_probe, strict folds)
in the A, B and C feature spaces.  No held-out data is read.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import metrics as M
from synth_learn.data import load, make_folds
from synth_learn.model import NN_LIN, NN_LOG, Spec, base_value, fit_bundle, knn_probe, nn_matrix, target

SMALL = dict(n_iter=100, depth=3, leaf=10, lr=0.05, loss="absolute_error")


def _match(S: pd.DataFrame, L: pd.DataFrame):
    ks = dict(zip(zip(S["scene_id"], S["item_id"].astype(int)), range(len(S))))
    pairs = [(ks[k], j) for j, k in enumerate(zip(L["scene_id"], L["item_id"].astype(int))) if k in ks]
    i, j = map(np.array, zip(*pairs))
    return S.iloc[i].reset_index(drop=True), L.iloc[j].reset_index(drop=True)


def _cv_oof(df, spec, reps=5, k=5):
    sc = df["scene"].to_numpy()
    us = np.unique(sc)
    P = np.zeros((reps, len(df)))
    for r in range(reps):
        rng = np.random.default_rng(r)
        f = dict(zip(us, rng.permutation(len(us)) % k))
        fo = np.array([f[s] for s in sc])
        for i in range(k):
            tr, te = np.flatnonzero(fo != i), np.flatnonzero(fo == i)
            P[r, te] = fit_bundle(spec, df.iloc[tr], seed=r).predict(df.iloc[te])["lr"]
    return base_value(df, spec.base) * np.exp(P.mean(0))


def run(std_dirs, low_dir, out, sel_json, B=10000):
    out = Path(out)
    df, _ = load(std_dirs)
    dl, _ = load([low_dir])
    S, L = _match(df, dl)
    S["scene"] = S["scene"]
    L["scene"] = S["scene"]
    res = {"n_scenes": int(S["scene"].nunique()), "n_items": len(S), "low_dir": str(low_dir)}
    gt, grp = S["lbl_gt_ml"].to_numpy(float), S["scene"]
    # (1) raw bases
    res["raw_bases"] = {}
    for b in ("carve_model_ml", "v_r2_ml", "plane_closed_ml", "hull_convex_ml", "v_stack_ml"):
        a, c = base_value(S, b), base_value(L, b)
        d, lo, hi = M.paired_delta(c, a, gt, grp, B)
        res["raw_bases"][b] = {"std": M.summarize(a, gt), "low": M.summarize(c, gt), "d_med_ape_low_minus_std": [d, lo, hi]}
    # (2) small CV model on the matched items
    C = S.copy()
    for c in Spec(drop_amodal=True).cols(L.columns):
        C["low_" + c] = L[c].to_numpy()
    spec = Spec(base="carve_model_ml", use_class=True, drop_amodal=True, **SMALL)
    conds = {"A_std": S, "B_low": L, "C_std+low": C}
    oof = {k: _cv_oof(v, spec) for k, v in conds.items()}
    res["small_cv"] = {"spec": asdict(spec), **{k: M.summarize(v, gt) for k, v in oof.items()}}
    for k in ("B_low", "C_std+low"):
        res["small_cv"][f"paired_{k}_minus_A"] = M.paired_delta(oof[k], oof["A_std"], gt, grp, B)
    # (3) pool model (frozen-protocol spec, trained without the matched scenes) on std vs low rows
    sel = json.loads(Path(sel_json).read_text())["best_clean"]
    sp = Spec(**{k: sel[k] for k in asdict(Spec())})
    pool = df[~df["scene_id"].isin(set(S["scene_id"]))]
    b = fit_bundle(sp, pool)
    ps, pl = b.predict(S)["vol"], b.predict(L)["vol"]
    res["pool_model"] = {"n_train_items": len(pool), "on_std": M.summarize(ps, gt), "on_low": M.summarize(pl, gt), "paired_low_minus_std": M.paired_delta(pl, ps, gt, grp, B)}
    # (4) kNN floor
    fo = make_folds(S, 5, 0, "strict")
    ZA, ZB = nn_matrix(S, True), nn_matrix(L, True)
    res["knn_floor"] = {}
    for name, Z in (("A_std", ZA), ("B_low", ZB), ("C_std+low", np.c_[ZA, ZB[:, : len(NN_LOG) + len(NN_LIN)]])):
        for kk in (3, 5):
            P = knn_probe(S, fo, kk, True, Z=Z)
            res["knn_floor"][f"{name}_k{kk}"] = {"median_dist": float(P["dist"].median()), "ape_equiv_mad_lgt": float(np.expm1(P["mad_lgt"].median())),
                                                 "ape_equiv_mad_lr": float(np.expm1(P["mad_lr"].median())), "knn_pred_med_ape": float(P["pred_ape"].median())}
    out.mkdir(parents=True, exist_ok=True)
    (out / "lowcmp.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float)[:3000])
    return res
