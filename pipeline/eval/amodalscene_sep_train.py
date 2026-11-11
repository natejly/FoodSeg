"""Fit the learned separator on the train-pool rows written by amodalscene_prep.py, report row-level diagnostics on held-out scene groups and on the
val-pool rows, pickle the final (owner, void) models.

    python eval/amodalscene_sep_train.py --train DIR1 DIR2 ... --val DIRV ... --out model.pkl [--log log.json]

Selection protocol: none beyond fixed defaults (HistGradientBoosting 200 / 150 iterations, 31 leaves); 5-fold GroupKFold by scene on the train rows gives the
out-of-fold numbers, the val-pool scenes (v3 val + generated val fold) are never fit.
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:] = [str(HERE.parent)] + [p for p in sys.path if p not in ("", str(HERE))]
import numpy as np  # noqa: E402


def load(dirs):
    Xo, yo, Xv, yv, go, gv = [], [], [], [], [], []
    for d in dirs:
        for f in sorted(Path(d).glob("s*.npz")):
            z = np.load(f)
            Xo.append(z["Xo"]); yo.append(z["yo"]); Xv.append(z["Xv"]); yv.append(z["yv"])
            go.append(np.full(len(z["yo"]), len(go))); gv.append(np.full(len(z["yv"]), len(gv)))
    return (np.concatenate(Xo), np.concatenate(yo), np.concatenate(go), np.concatenate(Xv), np.concatenate(yv), np.concatenate(gv), len(Xo))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs="+", required=True)
    ap.add_argument("--val", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--log", default=None)
    a = ap.parse_args()
    from sklearn.metrics import log_loss, roc_auc_score
    from sklearn.model_selection import GroupKFold
    from amodal_scene.separator import fit
    Xo, yo, go, Xv, yv, gv, ns = load(a.train)
    Xo2, yo2, _, Xv2, yv2, _, ns2 = load(a.val)
    log = dict(train_scenes=ns, val_scenes=ns2, owner_rows=len(yo), void_rows=len(yv), owner_pos=float(yo.mean()), void_pos=float(yv.mean()))
    # out-of-fold on a subsample of folds (cost): 5-fold group
    oo, ov = np.zeros(len(yo)), np.zeros(len(yv))
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    for tr, te in GroupKFold(5).split(Xo, yo, go):
        oo[te] = H(max_iter=200, random_state=0).fit(Xo[tr], yo[tr]).predict_proba(Xo[te])[:, 1]
    for tr, te in GroupKFold(5).split(Xv, yv, gv):
        ov[te] = H(max_iter=150, random_state=0).fit(Xv[tr], yv[tr]).predict_proba(Xv[te])[:, 1]
    log["oof_owner_auc"] = float(roc_auc_score(yo, oo)); log["oof_owner_logloss"] = float(log_loss(yo, oo))
    log["oof_void_auc"] = float(roc_auc_score(yv, ov)); log["oof_void_logloss"] = float(log_loss(yv, ov))
    models = fit(Xo, yo, Xv, yv)
    po, pv = models[0].predict_proba(Xo2)[:, 1], models[1].predict_proba(Xv2)[:, 1]
    log["val_owner_auc"] = float(roc_auc_score(yo2, po)); log["val_owner_logloss"] = float(log_loss(yo2, po))
    log["val_void_auc"] = float(roc_auc_score(yv2, pv)); log["val_void_logloss"] = float(log_loss(yv2, pv))
    pickle.dump(models, open(a.out, "wb"))
    print(json.dumps(log, indent=1))
    if a.log:
        Path(a.log).write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
