"""M4 driver: point networks (PointNet / PointNet++-lite + height embedding / DGCNN) on the per-item point sets, asset-grouped CV folds and frozen OOD prediction.

    python -m eval.volmodel_m4 export --tables TABLES.pkl --pts PTSDIR --out DATA.npz         (local: builds the training array + folds from the item tables)
    python -m eval.volmodel_m4 run --data DATA.npz --arch dgcnn --fold 0 --seed 0 --mode residual --out OUT.npz     (CV fold k; --fold -1 = fit on the whole pool, predict OOD sets)

Rows are the usable (gated, scored, has points) SAM-arm rows.  Residual mode: y = log(true / geometric), geometric log-volume is a side input; direct mode: y = log(true), no geometric
input.  Calibration: 15 % of the training groups are held out of the fit and give the split-conformal (CQR) offset Q of the 80 % interval.
"""
from __future__ import annotations

import argparse
import glob
import pickle
import time
from pathlib import Path

import numpy as np

KINDS = ["pieces", "pile", "single", "solid", "puree", "liquid", "topping", "leaf"]


def export(a):
    import pandas as pd
    from eval import volmodel_data as D
    T = pickle.load(open(a.tables, "rb"))
    out = {}
    for name in ("pool_sam", "v7h", "pilot"):
        df, at = T[name]
        df.attrs.update(at)
        lab = {"pool_sam": ("v3train", "v3val", "gtrain", "gval"), "v7h": ("v7h",), "pilot": ("pilot",)}[name]
        df, P = D.attach_pts(df, sorted(sum([glob.glob(f"{a.pts}/{s}_*.npz") for s in lab], [])))
        m = ((df["gate"]) & (df["scored"]) & (df["has_pts"])).to_numpy()
        d = df[m].reset_index(drop=True)
        out[f"{name}_P"] = P[m]
        out[f"{name}_v"] = d["v_pipe"].to_numpy(float)
        out[f"{name}_t"] = d["target_ml"].to_numpy(float)
        out[f"{name}_nk"] = d["n_kept"].to_numpy(float)
        out[f"{name}_kind"] = d["kind"].to_numpy().astype(str)
        out[f"{name}_scene"] = d["scene"].to_numpy().astype(str)
        out[f"{name}_asset"] = d["group_asset"].to_numpy().astype(str)
        out[f"{name}_food"] = d["group_food"].to_numpy().astype(str)
        out[f"{name}_item"] = d["item_id"].to_numpy(int)
        print(name, len(d), flush=True)
        if name == "pool_sam":
            for key in ("group_asset", "group_food"):
                folds = D.group_folds(d, key, 5, 0)
                for k, (tr, te) in enumerate(folds):
                    out[f"fold_{key}_{k}_train"], out[f"fold_{key}_{k}_test"] = tr, te
    np.savez_compressed(a.out, **out)


def _side(v, nk, kind, residual):
    cols = [np.log(np.maximum(v, 1.0))] if residual else []
    cols.append(nk)
    S = np.stack(cols, 1)
    K = np.stack([(kind == k).astype(float) for k in KINDS], 1)
    return np.concatenate([S, K], 1).astype(np.float32)


def run(a):
    from synth_learn import volmodel_net as N
    z = np.load(a.data, allow_pickle=False)
    res = a.mode == "residual"
    P, v, t, nk, kind = z["pool_sam_P"], z["pool_sam_v"], z["pool_sam_t"], z["pool_sam_nk"], z["pool_sam_kind"]
    y = np.log(t) - (np.log(np.maximum(v, 1.0)) if res else 0.0)
    if res:
        y = np.clip(y, -3, 3)                                       # (clip the residual only; the direct log-volume target is not clipped)
    S = _side(v, nk, kind, res)
    if a.fold >= 0:
        tr, te = z[f"fold_{a.key}_{a.fold}_train"], z[f"fold_{a.key}_{a.fold}_test"]
    else:
        tr, te = np.arange(len(v)), np.zeros(0, int)
    rng = np.random.default_rng(1000 + a.seed)
    grp = z["pool_sam_asset"] if a.key == "group_asset" else z["pool_sam_food"]
    g = np.unique(grp[tr])
    cal_g = set(rng.choice(g, max(2, int(0.15 * len(g))), replace=False).tolist())
    # calibration rows = training rows of the held-out calibration GROUPS (group-disjoint from the fit rows; scenes may be shared: removing every scene that holds a
    # calibration item would delete most of the training rows)
    fit_idx = np.array([i for i in tr if grp[i] not in cal_g])
    cal_idx = np.array([i for i in tr if grp[i] in cal_g])
    evals = [(P[te], S[te]), (P[cal_idx], S[cal_idx])]
    if a.fold < 0:
        for nm in ("v7h", "pilot"):
            evals.append((z[f"{nm}_P"], _side(z[f"{nm}_v"], z[f"{nm}_nk"], z[f"{nm}_kind"], res)))
    t0 = time.time()
    outs, npar = N.fit_predict(a.arch, P[fit_idx], S[fit_idx], y[fit_idx], [e[0] for e in evals], [e[1] for e in evals], seed=a.seed, epochs=a.epochs, threads=a.threads, verbose=True, center=(a.mode == "direct"))
    ycal = y[cal_idx]                                              # (predictions are already shifted back by the training mean)
    lo, hi = outs[1][:, 0], outs[1][:, 2]
    s = np.maximum(lo - ycal, ycal - hi)
    n = len(s)
    Q = float(np.quantile(s, min(1.0, np.ceil((n + 1) * 0.8) / n), method="higher"))
    save = {"te": te, "pred_te": outs[0], "Q": Q, "n_fit": len(fit_idx), "n_cal": len(cal_idx), "n_params": npar, "seconds": time.time() - t0, "residual": res}
    if a.fold < 0:
        save.update(pred_v7h=outs[2], pred_pilot=outs[3])
    np.savez(a.out, **save)
    print("done", a.arch, a.fold, a.seed, "fit", len(fit_idx), "cal", len(cal_idx), "Q", Q, "params", npar, "s", round(time.time() - t0), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--tables", required=True)
    e.add_argument("--pts", required=True)
    e.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data", required=True)
    r.add_argument("--arch", required=True)
    r.add_argument("--fold", type=int, required=True)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--mode", default="residual", choices=["residual", "direct"])
    r.add_argument("--key", default="group_asset")
    r.add_argument("--epochs", type=int, default=30)
    r.add_argument("--threads", type=int, default=None)
    r.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    {"export": export, "run": run}[a.cmd](a)


if __name__ == "__main__":
    main()
