"""H1 diagnostics against GT point labels (diagnostics only; the heatmap itself never sees GT).

    diag_scene(Z, gtlab) -> dict of per-scene counts / sums; aggregate with eval.heat_report.

GT class of a fused point = its nearest GT point's label within 5 mm (eval.heat_field --gtlab): an item id -> its name, 252 / 253 / 254 (table, clutter,
container) -> the background class, farther than 5 mm -> ignored.  Predictions compared:
  p       the cross-name normalised posterior (default H1 config), argmax over names + background
  rescale the same with a per-name rescale of the evidence (a_k / its 95th percentile over the food points)
  raw     argmax of the un-normalised evidence a_k and b (identical argmax to p: the softmax is monotone; reported so the equality is explicit, its Brier differs)
  h0      the baseline hard co-vote label (name of the lifted instance, 'food' / unnamed = wrong)
"""
from __future__ import annotations

import json

import numpy as np
from scipy.spatial import cKDTree

from eval import heat_core as H

BAND_M = 0.006


def gt_classes(Z: dict, G: dict) -> tuple[np.ndarray, list[str]]:
    names = Z["names"]
    gn = {int(k): v for k, v in json.loads(str(G["names"])).items()}
    lab = G["label"]
    y = np.full(len(lab), -1, np.int64)
    for i, n in gn.items():
        if n in names:
            y[lab == i] = names.index(n)
    y[(lab >= 252) & (lab <= 254)] = len(names)
    return y, names


def auc(score: np.ndarray, pos: np.ndarray) -> float:
    """Rank AUC of `score` for pos vs ~pos (Mann-Whitney), nan if one side is empty."""
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    from scipy.stats import rankdata
    r = rankdata(score)
    return float((r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def diag_scene(Z: dict, G: dict, rescaled_p: np.ndarray | None = None, rescaled_cfg: dict | None = None) -> dict:
    y, names = gt_classes(Z, G)
    K = len(names)
    p = Z["p"]
    ev = Z["ev"].astype(np.float32)
    r = H.class_scores(ev, Z["prompts"], names, 0.3)
    ok = y >= 0
    food = ok & (y < K)
    bg = ok & (y == K)
    out = {"scene_n": int(ok.sum()), "n_food": int(food.sum()), "n_bg": int(bg.sum()), "K": K}
    pred = p.argmax(1)
    out["acc_all_p"] = float((pred[ok] == y[ok]).mean()) if ok.any() else float("nan")
    out["acc_food_p"] = float((pred[food] == y[food]).mean()) if food.any() else float("nan")           # incl. 'predicted background' = wrong
    q = H.food_names(p)
    out["acc_food_names_only_p"] = float((q.argmax(1)[food] == y[food]).mean()) if food.any() else float("nan")
    out["acc_bg_p"] = float((pred[bg] == y[bg]).mean()) if bg.any() else float("nan")
    out["acc_food_raw"] = float((r.argmax(1)[food] == y[food]).mean()) if food.any() else float("nan")
    rr = r[:, :-1]
    out["acc_food_names_only_raw"] = float((rr.argmax(1)[food] == y[food]).mean()) if food.any() else float("nan")
    # probability quality on the labelled points
    if ok.any():
        Y = np.eye(K + 1)[y[ok]]
        out["nll_p"] = float(-np.log(np.clip(p[ok][np.arange(ok.sum()), y[ok]], 1e-6, 1)).mean())
        out["brier_p"] = float(((p[ok] - Y) ** 2).sum(1).mean())
        out["brier_raw"] = float(((np.clip(r[ok], 0, 1) - Y) ** 2).sum(1).mean())           # no cross-name normalisation: each class' evidence as its own probability
        out["nll_uniform"] = float(np.log(K + 1))
    if rescaled_p is not None and food.any():
        out["acc_food_rescale"] = float((rescaled_p.argmax(1)[food] == y[food]).mean())
        out["acc_food_names_only_rescale"] = float((H.food_names(rescaled_p).argmax(1)[food] == y[food]).mean())
    # baseline hard label
    lab0 = Z["h0_label"]
    h0n = json.loads(str(Z["h0_names"]))
    pred0 = np.full(len(lab0), K, np.int64)
    for i in np.unique(lab0[(lab0 > 0) & (lab0 < 252)]):
        pred0[lab0 == i] = names.index(h0n[str(i)]) if h0n.get(str(i)) in names else -2
    out["acc_food_h0"] = float((pred0[food] == y[food]).mean()) if food.any() else float("nan")
    out["acc_bg_h0"] = float((pred0[bg] == y[bg]).mean()) if bg.any() else float("nan")
    out["acc_all_h0"] = float((pred0[ok] == y[ok]).mean()) if ok.any() else float("nan")
    # discriminativeness: AUC of a_k and of normalised p_k, GT-k vs other food points
    aucs = {}
    for k, n in enumerate(names):
        pos = y[food] == k
        if 0 < pos.sum() < food.sum():
            aucs[n] = {"auc_a": auc(rr[food][:, k], pos), "auc_p": auc(q[food][:, k], pos), "n_pos": int(pos.sum()), "n_neg": int((~pos).sum()),
                       "mean_a_pos": float(rr[food][pos, k].mean()), "mean_a_neg": float(rr[food][~pos, k].mean())}
    out["aucs"] = aucs
    # touching foods: boundary band = labelled food points within BAND_M of a point of another food name
    xyz = Z["xyz"]
    if food.sum() > 10 and K >= 2:
        idx = np.nonzero(food)[0]
        tree = cKDTree(xyz[idx])
        near = tree.query_ball_point(xyz[idx], BAND_M)
        band = np.array([bool((y[idx][nb] != y[idx][i]).any()) for i, nb in enumerate(near)])
        bi = idx[band]
        out["n_band"] = int(band.sum())
        out["acc_band_p"] = float((q.argmax(1)[bi] == y[bi]).mean()) if band.any() else float("nan")
        out["acc_interior_p"] = float((q.argmax(1)[idx[~band]] == y[idx[~band]]).mean()) if (~band).any() else float("nan")
        out["acc_band_h0"] = float((pred0[bi] == y[bi]).mean()) if band.any() else float("nan")
        out["acc_interior_h0"] = float((pred0[idx[~band]] == y[idx[~band]]).mean()) if (~band).any() else float("nan")
        conf = np.zeros((K, K))
        np.add.at(conf, (y[bi], q.argmax(1)[bi]), 1)
        out["band_confusion"] = conf.tolist()
    # entropy calibration on food points: accuracy per entropy tercile / correlation
    if food.any():
        e = Z["entropy"][food]
        corr = (q.argmax(1)[food] == y[food]).astype(float)
        out["ent_food"] = e.tolist()[::7]
        out["correct_food"] = corr.tolist()[::7]
    return out
