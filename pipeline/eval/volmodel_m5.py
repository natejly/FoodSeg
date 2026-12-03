"""M5 (b), tabular version: Qwen3-VL-8B frozen name embedding as extra inputs of the gradient-boosted M2, with the controls required for a memorisation-prone setting.

    python -m eval.volmodel_m5 --emb name_emb.npz --key group_food|group_asset [--ncomp 8]

Arms on the SAME folds: M2 (no semantics), M2+emb (PCA of the embedding, fitted on the TRAINING names of each fold only), and the name-only control (embedding PCA only, no geometry, no
geometric volume, direct log-volume target).  Folds held out by food name (`group_food`: a food never occurs in train and test, so nothing can be memorised) and by mesh (`group_asset`:
the same food name can appear in train through other meshes: memorisation possible).  The gap between the two folds of the name-only control is the memorisation measure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import volmodel_data as D
from eval import volmodel_fit as Fm


class QGBSem(Fm.QGB):
    def __init__(self, cols, emb: dict, ncomp: int = 8, only: bool = False, **kw):
        super().__init__(cols if not only else [], base_log=not only, **kw)
        self.emb, self.ncomp, self.only, self.base_cols = emb, ncomp, only, list(cols)

    def _aug(self, d):
        E = np.stack([self.emb[n] for n in d["name"].astype(str)])
        Z = (E - self.mu) @ self.V
        out = d.copy()
        for j in range(Z.shape[1]):
            out[f"qe{j}"] = Z[:, j]
        return out

    def fit(self, d):
        names = sorted(set(d["name"].astype(str)))
        E = np.stack([self.emb[n] for n in names])
        self.mu = E.mean(0)
        u, s, vt = np.linalg.svd(E - self.mu, full_matrices=False)
        k = min(self.ncomp, len(names) - 1)
        self.V = vt[:k].T / (s[:k] / np.sqrt(max(len(names) - 1, 1)) + 1e-6)        # whitened
        self.cols = ([] if self.only else list(self.base_cols)) + [f"qe{j}" for j in range(k)]
        return super().fit(self._aug(d))

    def predict(self, d):
        return super().predict(self._aug(d))


def run(a):
    z = np.load(a.emb, allow_pickle=False)
    ok = ~np.isnan(z["emb"]).any(1)
    emb = {n: e for n, e, o in zip(z["names"], z["emb"], ok) if o}
    pool, _ = Fm._tables(type("A", (), {"runs": a.runs, "pts": a.pts}))
    u = Fm._usable(pool)
    miss = sorted(set(u["name"].astype(str)) - set(emb))
    assert not miss, f"names without a valid embedding: {miss[:5]}"
    cols = D.model_columns(pool, True, False, extra=True)
    preds = {"M0": {"vol": pool["v_pipe"].to_numpy(float)}}
    preds["M2"] = Fm.cv_predict(pool, lambda: Fm.QGB(cols), a.key)
    preds["M2+qwen_name_emb"] = Fm.cv_predict(pool, lambda: QGBSem(cols, emb, a.ncomp), a.key)
    preds["name_only_control"] = Fm.cv_predict(pool, lambda: QGBSem([], emb, a.ncomp, only=True), a.key)
    preds["M3_volume_free"] = Fm.cv_predict(pool, lambda: Fm.QGB(D.model_columns(pool, True, True, extra=True), base_log=False), a.key)
    rows = {n: D.strict_rows(pool, Fm.fill_geo(pool, p["vol"]), n) for n, p in preds.items()}
    res = {"key": a.key, "ncomp": a.ncomp, "n_names": len(emb),
           "table": [Fm.table_row(n, r, rows["M2"] if n != "M2" else None) for n, r in rows.items()],
           "calibration": [Fm.calibration(pool, preds[n], n) for n in preds if "lo" in preds[n]]}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / f"m5_{a.key}.json").write_text(json.dumps(res, indent=1, default=float))
    for t in res["table"]:
        print(t["model"], round(t["strict_med_ape"], 3), [round(x, 3) for x in t["ci"]], t.get("paired_vs_base") and [round(x, 3) for x in t["paired_vs_base"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--emb", required=True)
    ap.add_argument("--key", default="group_food")
    ap.add_argument("--ncomp", type=int, default=8)
    ap.add_argument("--runs", default="/tmp/volmodel/runs")
    ap.add_argument("--pts", default="/tmp/volmodel/pts")
    ap.add_argument("--out", default="/tmp/volmodel/out")
    run(ap.parse_args())
