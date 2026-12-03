"""Can the hidden survivor volume (the budget's `hidden` component, from truth) be predicted from observable features?  Diagnostic behind the hidden-volume fix arms.

    python -m eval.surfbias_hpred --runs ROOT --train-tag ng --dev-tag f1 --out FILE.json

Target y = hidden component (mL; survivors in the unseen part of the truth).  Models = the H designs of eval.surfbias_hfix fitted to y / V_true (bounded >= 0, Huber), 5-fold CV grouped by food name
on nightgen train and out-of-sample on DEV-40.  Metrics per rung: Spearman(pred, y), median |pred - y| / V_true (%) and median signed (pred - y) / V_true; the stock `frac` prediction (hidden_ml) is the reference.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from eval import surfbias_agg as AG
from eval import surfbias_hfix as H


def metrics(rows, pred):
    y = np.array([r["hidden"] for r in rows])
    g = np.array([r["gt_ml"] for r in rows])
    return {"n": len(rows), "spearman": float(spearmanr(pred, y).correlation), "mae_pct": float(np.median(np.abs(pred - y) / g * 100)), "signed_pct": float(np.median((pred - y) / g * 100))}


def fit_y(rows, model):
    g = np.array([r["gt_ml"] for r in rows])
    y = np.array([r["hidden"] for r in rows])
    X = H.design_h(rows, model) / g[:, None]
    return H._irls(X, y / g, np.zeros(X.shape[1]), np.full(X.shape[1], np.inf))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--train-tag", default="ng")
    ap.add_argument("--dev-tag", default="f1")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rungs = ["B", "P", "NP"]
    tr = [r for rg in rungs for r in AG.load_rows(a.runs, a.train_tag, rg) if H.is_carve(r)]
    out = {}
    for m in ("stock",) + H.H_MODELS:
        res = {"cv_train": None, "dev": {}}
        pred = np.zeros(len(tr))
        for trf, te, idx in H.group_folds(tr, 5):
            pred[idx] = (np.array([-x["hidden_model"] for x in te]) if m == "stock" else H.design_h(te, m) @ fit_y(trf, m))
        res["cv_train"] = metrics(tr, pred)
        th = None if m == "stock" else fit_y(tr, m)
        res["theta"] = None if th is None else th.tolist()
        for rg in rungs:
            dev = [r for r in AG.load_rows(a.runs, a.dev_tag, rg) if H.is_carve(r)]
            p = np.array([-x["hidden_model"] for x in dev]) if m == "stock" else H.design_h(dev, m) @ th
            res["dev"][rg] = metrics(dev, p)
        out[m] = res
        print(m, "train-CV", {k: round(v, 2) for k, v in res["cv_train"].items()}, "DEV", {rg: {k: round(v, 2) for k, v in d.items()} for rg, d in res["dev"].items()})
    a.out.write_text(json.dumps(out, default=float, indent=1))


if __name__ == "__main__":
    main()
