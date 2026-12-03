"""M0 - M3 of the learned volume model study (models pre-declared in docs/VOLUME_MODEL.md section 3), group-held-out cross-validation and frozen out-of-distribution scoring.

    python -m eval.volmodel_fit cv    --pool DIR... --out OUT     asset-grouped CV on the pool (M0, M1cv, M2, M3, + ablations), learning curve, calibration
    python -m eval.volmodel_fit ood   ...                         models fitted on the whole pool, frozen, scored on v7h / pilot (MetaFood3D plated)

Models (all predict per item; the geometric estimate is the run_meal `volume_ml` = `v_pipe`):
  M0   geometric, uncorrected.
  M1   frozen results/plated_volume/frozen/stack_sam_v2.pkl (trained on the whole pool: IN-SAMPLE on pool rows, honest only on out-of-pool sets).
  M1cv the same recipe as the stack (synth_learn.rm_model default Spec, squared-error point head, every pipeline column, name-aware, NO new features) refit inside each CV fold.
  M2   gradient-boosted quantile regression of y = log(true / geometric), q10 / q50 / q90, all pipeline columns + height-field columns (eval.volmodel_pts), CQR-calibrated.
  M3   the same learner, target log(true volume) directly, every volume-valued input removed (volume_free), so the geometric estimate is not an input.
Fixed hyper-parameters (declared before fitting, no tuning on any test fold): HistGradientBoosting depth 3, 200 iterations, lr 0.05, min leaf 20, l2 1.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

from eval import volmodel_data as D
from synth_learn import rm_apply as A
from synth_learn import rm_model as M

HP = dict(learning_rate=0.05, max_iter=200, max_depth=3, min_samples_leaf=20, l2_regularization=1.0, early_stopping=False)
QS = (0.1, 0.5, 0.9)
CLIP = 3.0
FLOOR = 1.0


class QGB:
    """Quantile gradient boosting with split-conformal (CQR) calibration from group-OOF predictions on the training rows."""

    def __init__(self, cols, base_log: bool = True, seed: int = 0, inner_key: str = "group_asset"):
        self.cols, self.base_log, self.seed, self.inner_key = cols, base_log, seed, inner_key

    def _y(self, d):
        t = np.log(np.maximum(d["target_ml"].to_numpy(float), 1e-3))
        return np.clip(t - self._b(d), -CLIP, CLIP) if self.base_log else t

    def _b(self, d):
        return np.log(np.maximum(np.nan_to_num(d["v_pipe"].to_numpy(float), nan=FLOOR), FLOOR)) if self.base_log else np.zeros(len(d))

    def _fit_heads(self, X, y):
        return {q: HGB(loss="quantile", quantile=q, random_state=self.seed, **HP).fit(X, y) for q in QS}

    def fit(self, d: pd.DataFrame):
        self.cols = [c for c in self.cols if d[c].nunique(dropna=True) > 1]
        X, y = d[self.cols].to_numpy(np.float32), self._y(d)
        self.heads = self._fit_heads(X, y)
        folds = D.group_folds(d.reset_index(drop=True), self.inner_key, 4, self.seed)
        lo, hi = np.full(len(d), np.nan), np.full(len(d), np.nan)
        for tr, te in folds:
            h = self._fit_heads(X[tr], y[tr])
            a, b = h[0.1].predict(X[te]), h[0.9].predict(X[te])
            lo[te], hi[te] = np.minimum(a, b), np.maximum(a, b)
        ok = np.isfinite(lo)
        s = np.maximum(lo[ok] - y[ok], y[ok] - hi[ok])
        n = len(s)
        self.Q = float(np.quantile(s, min(1.0, np.ceil((n + 1) * 0.8) / n), method="higher")) if n else 0.0
        return self

    def predict(self, d: pd.DataFrame) -> dict:
        X = d.reindex(columns=self.cols).to_numpy(np.float32)
        b = self._b(d)
        q10, q50, q90 = (self.heads[q].predict(X) for q in QS)
        lo, hi = np.minimum(q10, q90) - self.Q, np.maximum(q10, q90) + self.Q
        return {"vol": np.exp(b + q50), "lo": np.exp(b + lo), "hi": np.exp(b + hi), "width": hi - lo, "lr": q50}


def _usable(df):
    return df[(df["gate"]) & (df["scored"])]


def m1_predict(df: pd.DataFrame, ckpt: str) -> np.ndarray:
    """Frozen stack_sam_v2 on an item table (scene-wise gate inside predict_tables); returns the corrected volume per row (v_pipe where the gate is closed)."""
    models, meta = M.load_ckpt(ckpt)
    io, _, _ = A.predict_tables(models, meta, df)
    return io["v_learned"].to_numpy(float)


def cv_predict(df: pd.DataFrame, make, key: str = "group_asset", k: int = 5, seed: int = 0, train_frac_groups: float | None = None, rng=None) -> dict:
    """Group-held-out CV over the usable rows; returns arrays aligned with df (NaN outside usable rows)."""
    u = _usable(df)
    ui = u.index.to_numpy()
    folds = D.group_folds(u.reset_index(drop=True), key, k, seed)
    out = {n: np.full(len(df), np.nan) for n in ("vol", "lo", "hi", "width")}
    for tr, te in folds:
        dtr = u.iloc[tr]
        if train_frac_groups is not None:
            g = dtr[key].unique()
            keep = (rng or np.random.default_rng(seed)).choice(g, max(2, int(round(len(g) * train_frac_groups))) if train_frac_groups < 1 else len(g), replace=False)
            dtr = dtr[dtr[key].isin(keep)]
        mdl = make().fit(dtr)
        p = mdl.predict(u.iloc[te])
        for n in out:
            out[n][ui[te]] = p[n]
    return out


def fill_geo(df, est):
    """Geometric volume wherever the model gave no prediction (ungated scenes, orphans)."""
    e = np.asarray(est, float).copy()
    m = ~np.isfinite(e)
    e[m] = df["v_pipe"].to_numpy(float)[m]
    return e


def table_row(name, rows, base_rows=None):
    pt, lo, hi, n = D.boot_median(rows)
    mo = ~rows["unmatched"].to_numpy()
    mpt, mlo, mhi, mn = D.boot_median(rows, mask=mo)
    d = {"model": name, "n": n, "strict_med_ape": pt, "ci": (lo, hi), "matched_med_ape": mpt, "matched_ci": (mlo, mhi),
         "bias_med_signed": float(np.nanmedian(rows.loc[mo, "signed"]))}
    if base_rows is not None:
        d["paired_vs_base"] = D.paired_delta(rows, base_rows)
    return d


def calibration(df, p, name):
    """Coverage of the 80 % interval, sharpness (median hi/lo), and whether the width ranks the error (Spearman, top-20 % width flag lift)."""
    u = df[(df["gate"]) & (df["scored"])]
    idx = u.index.to_numpy()
    t = u["target_ml"].to_numpy(float)
    lo, hi, w, v = p["lo"][idx], p["hi"][idx], p["width"][idx], p["vol"][idx]
    ok = np.isfinite(lo) & np.isfinite(hi)
    cov = float(np.mean((t[ok] >= lo[ok]) & (t[ok] <= hi[ok])))
    err = np.abs(np.log(v[ok] / t[ok]))
    from scipy.stats import spearmanr
    rho = float(spearmanr(w[ok], err).statistic)
    thr = np.quantile(w[ok], 0.8)
    flag = w[ok] >= thr
    ape = np.abs(v[ok] / t[ok] - 1)
    return {"model": name, "coverage80": cov, "median_hi_over_lo": float(np.median(hi[ok] / lo[ok])), "spearman_width_vs_abs_logerr": rho,
            "median_ape_flagged_top20pct_width": float(np.median(ape[flag])), "median_ape_rest": float(np.median(ape[~flag])), "n": int(ok.sum())}


def breakdowns(rows_by_model: dict, df) -> list[dict]:
    out = []
    for name, rows in rows_by_model.items():
        m = ~rows["unmatched"].to_numpy()
        r = rows[m]
        tert = D.tertile_labels(r["target"].to_numpy())
        subsets = {"all_matched": np.ones(len(r), bool), "touching(GT touch>0.02)": (r["touch"] > 0.02).to_numpy(), "isolated": (r["touch"] <= 0.02).to_numpy(),
                   "sparse(<=3 kept)": (r["n_kept"] <= 3).to_numpy(), "crowded(>=5 kept)": (r["n_kept"] >= 5).to_numpy(),
                   "size small": tert == "small", "size mid": tert == "mid", "size large": tert == "large", "bowl": (r["container"] == "bowl").to_numpy(), "plate": (r["container"] == "plate").to_numpy()}
        for s, mk in subsets.items():
            if mk.sum() >= 5:
                pt, lo, hi, n = D.boot_median(r, mask=mk)
                out.append({"model": name, "subset": s, "n": n, "med_ape": pt, "ci": (lo, hi), "bias": float(np.median(r["signed"].to_numpy()[mk]))})
    return out


def build_models(df, use_extra=True):
    cols_all = D.model_columns(df, True, False, extra=use_extra)
    cols_pipe = D.model_columns(df, True, False, extra=False)
    cols_free = D.model_columns(df, True, True, extra=use_extra)
    return cols_all, cols_pipe, cols_free


class M1cv:
    """The stack's recipe (rm_model.Spec defaults, squared-error point head, quantile heads, CQR from group-OOF) on the pipeline columns only."""

    def __init__(self, cols, seed=0):
        self.cols, self.seed = cols, seed

    def fit(self, d):
        d = d.reset_index(drop=True)
        y = M.target_of(d)
        self.b = M.fit(M.Spec(), d, self.cols, y, "v_pipe", self.seed)
        folds = D.group_folds(d, "group_asset", 4, self.seed)
        o = M.oof(d, folds, M.Spec(), self.cols, y, "v_pipe", self.seed)
        Q, _ = M.calibrated(o, y)
        M.with_cqr(self.b, Q)
        return self

    def predict(self, d):
        p = self.b.predict(d.reset_index(drop=True))
        return {"vol": p["vol"], "lo": p["q10"], "hi": p["q90"], "width": p["width"]}


def run_cv(df: pd.DataFrame, out: Path, ckpt: str, tag: str, key: str = "group_asset", reps: int = 1, lc: bool = True) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    cols_all, cols_pipe, cols_free = build_models(df, use_extra="p_n_pts" in df.columns)
    res: dict = {"tag": tag, "key": key, "n_rows_usable": int(len(_usable(df))), "n_groups": int(_usable(df)[key].nunique()), "n_scenes": int(_usable(df)["scene"].nunique()),
                 "ncols": {"all": len(cols_all), "pipe": len(cols_pipe), "free": len(cols_free)}}
    preds = {}
    preds["M0"] = {"vol": df["v_pipe"].to_numpy(float)}
    preds["M1_frozen_INSAMPLE"] = {"vol": m1_predict(df, ckpt)}
    preds["M1cv"] = cv_predict(df, lambda: M1cv(cols_pipe), key)
    preds["M2"] = cv_predict(df, lambda: QGB(cols_all), key)
    preds["M2_pipecols"] = cv_predict(df, lambda: QGB(cols_pipe), key)
    preds["M3_volume_free"] = cv_predict(df, lambda: QGB(cols_free, base_log=False), key)
    rows = {n: D.strict_rows(df, fill_geo(df, p["vol"]), n) for n, p in preds.items()}
    base = rows["M1cv"]
    base0 = rows["M0"]
    res["table"] = [table_row(n, r, base if n not in ("M1cv",) else None) for n, r in rows.items()]
    res["table_vs_M0"] = [table_row(n, r, base0) for n, r in rows.items() if n != "M0"]
    res["breakdown"] = breakdowns(rows, df)
    res["calibration"] = [calibration(df, preds[n], n) for n in ("M1cv", "M2", "M2_pipecols", "M3_volume_free")]
    tot = {}
    for n, p in preds.items():
        s = D.scan_total_ape(df, fill_geo(df, p["vol"]))
        pt, lo, hi, nn = D.boot_median(s)
        tot[n] = {"scan_total_med_ape": pt, "ci": (lo, hi), "n_scenes": nn, "bias": float(np.median(s["signed"]))}
    res["scan_total"] = tot
    if lc:
        grp = _usable(df)[key].nunique()
        curve = []
        for frac in (0.1, 0.2, 0.4, 0.7, 1.0):
            vals = []
            for rep in range(3 if frac < 1 else 1):
                p = cv_predict(df, lambda: QGB(cols_all), key, seed=0, train_frac_groups=frac, rng=np.random.default_rng(100 + rep))
                r = D.strict_rows(df, fill_geo(df, p["vol"]), "lc")
                vals.append(D.boot_median(r, B=500)[0])
            curve.append({"train_group_frac": frac, "approx_train_groups": int(round(0.64 * grp * frac)), "M2_strict_med_ape_mean_over_reps": float(np.mean(vals)), "reps": [float(v) for v in vals]})
        res["learning_curve_M2"] = curve
    (out / f"cv_{tag}.json").write_text(json.dumps(res, indent=1, default=float))
    np.savez(out / f"cv_preds_{tag}.npz", **{f"{n}__{k}": np.asarray(v, float) for n, p in preds.items() for k, v in p.items()})
    pd.concat(rows.values()).to_csv(out / f"cv_rows_{tag}.csv", index=False)
    return res


def fit_all(df, cols_all, cols_pipe, cols_free):
    return {"M1cv": M1cv(cols_pipe).fit(_usable(df)), "M2": QGB(cols_all).fit(_usable(df)), "M3_volume_free": QGB(cols_free, base_log=False).fit(_usable(df))}


def m4_final_pred(test: pd.DataFrame, m4dir, arch: str, tag: str, seeds=(0, 1, 2), mode: str = "residual"):
    """Ensemble (mean over seeds) of the whole-pool point-network fits on a held-out set (`tag` = v7h | pilot), aligned with `test`; None if files are missing."""
    u = _usable(test)
    zs = []
    for sd in seeds:
        f = Path(m4dir) / f"{arch}_{mode}_group_asset_s{sd}_f-1.npz"
        if not f.exists():
            return None
        zs.append(np.load(f))
    q = np.mean([z[f"pred_{tag}"] for z in zs], 0)
    Q = float(np.mean([z["Q"] for z in zs]))
    if len(q) != len(u):
        return None
    b = np.log(np.maximum(u["v_pipe"].to_numpy(float), FLOOR))
    out = {n: np.full(len(test), np.nan) for n in ("vol", "lo", "hi", "width")}
    ix = u.index.to_numpy()
    out["vol"][ix], out["lo"][ix], out["hi"][ix], out["width"][ix] = np.exp(b + q[:, 1]), np.exp(b + q[:, 0] - Q), np.exp(b + q[:, 2] + Q), q[:, 2] - q[:, 0] + 2 * Q
    return out


def run_ood(pool: pd.DataFrame, test: pd.DataFrame, out: Path, ckpt: str, tag: str, m4dir=None) -> dict:
    cols_all, cols_pipe, cols_free = build_models(pool, use_extra="p_n_pts" in pool.columns)
    models = fit_all(pool, cols_all, cols_pipe, cols_free)
    preds = {"M0": {"vol": test["v_pipe"].to_numpy(float)}, "M1_frozen": {"vol": m1_predict(test, ckpt)}}
    for n, m in models.items():
        pr = m.predict(test)
        full = {k: np.where(((test["gate"]) & (test["scored"])).to_numpy(), v, np.nan) for k, v in pr.items()}
        preds[n] = full
    if m4dir:
        for arch in ("pointnet", "pn2h", "dgcnn"):
            p4 = m4_final_pred(test, m4dir, arch, tag)
            if p4 is not None:
                preds[f"M4_{arch}_ens3"] = p4
    rows = {n: D.strict_rows(test, fill_geo(test, p["vol"]), n) for n, p in preds.items()}
    res = {"tag": tag, "n_items": int(len(rows["M0"])), "n_scenes": int(rows["M0"]["scene"].nunique())}
    res["table"] = [table_row(n, r, rows["M1_frozen"] if n != "M1_frozen" else None) for n, r in rows.items()]
    res["table_vs_M0"] = [table_row(n, r, rows["M0"]) for n, r in rows.items() if n != "M0"]
    res["breakdown"] = breakdowns(rows, test)
    res["calibration"] = [calibration(test, preds[n], n) for n in preds if "lo" in preds[n]]
    res["scan_total"] = {}
    for n, p in preds.items():
        s = D.scan_total_ape(test, fill_geo(test, p["vol"]))
        pt, lo, hi, nn = D.boot_median(s)
        res["scan_total"][n] = {"scan_total_med_ape": pt, "ci": (lo, hi), "n_scenes": nn, "bias": float(np.median(s["signed"]))}
    (out / f"ood_{tag}.json").write_text(json.dumps(res, indent=1, default=float))
    pd.concat(rows.values()).to_csv(out / f"ood_rows_{tag}.csv", index=False)
    return res


def _tables(a):
    import glob
    pool = D.load_pool(a.runs, "sam")
    pool, _ = D.attach_pts(pool, sorted(sum([glob.glob(f"{a.pts}/{s}_*.npz") for s in ("v3train", "v3val", "gtrain", "gval")], [])))
    pool.attrs.update(D.load_pool(a.runs, "sam").attrs)
    ood = {}
    for nm in ("v7h", "pilot"):
        d = D.load_flat_dir(Path(a.runs) / "ood" / nm, nm)
        t, _ = D.attach_pts(d, sorted(glob.glob(f"{a.pts}/{nm}_*.npz")))
        t.attrs.update(d.attrs)
        ood[nm] = t
    return pool, ood


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["cv", "ood", "cvgt", "oodgt"])
    ap.add_argument("--gtruns", default="/tmp/volmodel/gtruns/gt")
    ap.add_argument("--runs", default="/tmp/volmodel/runs")
    ap.add_argument("--pts", default="/tmp/volmodel/pts")
    ap.add_argument("--ckpt", default="/home/nate/Thesis/results/plated_volume/frozen/stack_sam_v2.pkl")
    ap.add_argument("--out", type=Path, default=Path("/tmp/volmodel/out"))
    ap.add_argument("--key", default="group_asset")
    ap.add_argument("--lc", action="store_true")
    ap.add_argument("--m4dir", default=None)
    ap.add_argument("--trainarm", default="gt", choices=["gt", "sam"], help="oodgt: which pool arm the models are fitted on (the stack's checkpoint was fitted on the SAM arm)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "cvgt":
        gt = D.load_pool(a.runs, "gt")
        r = run_cv(gt, a.out, a.ckpt, f"pool_gt_{a.key}", a.key, lc=a.lc)
        print(json.dumps(r["table"], default=float)[:2000])
        return
    if a.cmd == "oodgt":                                              # GT-mask arm: models fitted on the pool's GT-mask runs, scored on the held-out sets' GT-mask runs
        gt = D.load_pool(a.runs, a.trainarm)
        for nm in ("pilot", "segbench", "v8"):
            d = Path(a.gtruns) / nm
            if not d.exists():
                continue
            t = D.load_flat_dir(d, nm)
            r = run_ood(gt, t, a.out, a.ckpt, f"gt_{nm}" if a.trainarm == "gt" else f"gt_{nm}_samtrain")
            print(nm, r["n_items"], r["n_scenes"], json.dumps(r["table"], default=float)[:1500])
        return
    pool, ood = _tables(a)
    if a.cmd == "cv":
        r = run_cv(pool, a.out, a.ckpt, f"pool_sam_{a.key}", a.key, lc=a.lc)
        print(json.dumps(r["table"], default=float)[:2000])
    else:
        for nm, t in ood.items():
            r = run_ood(pool, t, a.out, a.ckpt, nm, a.m4dir)
            print(nm, json.dumps(r["table"], default=float)[:1800])


if __name__ == "__main__":
    main()


# ------------------------------------------------------------------ M4 aggregation (outputs of eval.volmodel_m4 run)
def m4_oof(df: pd.DataFrame, outdir, arch: str, mode: str, key: str, seeds=(0,), k: int = 5) -> dict | None:
    """Assemble the CV predictions of the point network (mean over seeds of the quantile heads, per-fold CQR offset averaged) into arrays aligned with df."""
    u = _usable(df)
    ui = u.index.to_numpy()
    res = mode == "residual"
    out = {n: np.full(len(df), np.nan) for n in ("vol", "lo", "hi", "width")}
    for f in range(k):
        zs = []
        for s in seeds:
            p = Path(outdir) / f"{arch}_{mode}_{key}_s{s}_f{f}.npz"
            if not p.exists():
                return None
            zs.append(np.load(p))
        te = zs[0]["te"]
        q = np.mean([z["pred_te"] for z in zs], 0)
        Q = float(np.mean([z["Q"] for z in zs]))
        b = np.log(np.maximum(u["v_pipe"].to_numpy(float)[te], FLOOR)) if res else 0.0
        out["vol"][ui[te]] = np.exp(b + q[:, 1])
        out["lo"][ui[te]] = np.exp(b + q[:, 0] - Q)
        out["hi"][ui[te]] = np.exp(b + q[:, 2] + Q)
        out["width"][ui[te]] = q[:, 2] - q[:, 0] + 2 * Q
    return out


def m4_table(df: pd.DataFrame, outdir, key: str, seeds=(0,), base_preds=None) -> dict:
    """base_preds: {name: pred dict} of M0 / M1cv / M2 on the same folds (from cv_predict)."""
    preds = dict(base_preds or {})
    npar = {}
    for arch in ("pointnet", "pn2", "pn2h", "dgcnn"):
        for mode in ("residual", "direct"):
            p = m4_oof(df, outdir, arch, mode, key, seeds)
            if p is not None:
                preds[f"M4_{arch}_{mode}"] = p
    rows = {n: D.strict_rows(df, fill_geo(df, p["vol"]), n) for n, p in preds.items()}
    out = {"key": key, "table_vs_M1cv": [table_row(n, r, rows["M1cv"] if n != "M1cv" else None) for n, r in rows.items()],
           "table_vs_M2": [table_row(n, r, rows["M2"]) for n, r in rows.items() if n != "M2"],
           "calibration": [calibration(df, preds[n], n) for n in preds if "lo" in preds[n]],
           "scan_total": {}}
    for n, p in preds.items():
        s = D.scan_total_ape(df, fill_geo(df, p["vol"]))
        pt, lo, hi, nn = D.boot_median(s)
        out["scan_total"][n] = {"med": pt, "ci": (lo, hi), "n": nn}
    out["breakdown"] = breakdowns({n: r for n, r in rows.items() if n in ("M0", "M1cv", "M2") or "dgcnn_residual" in n}, df)
    return out


# ------------------------------------------------------------------ allocation arm: fractions of the group (scene) total, total kept from the geometric pipeline
def run_fraction_arm(df: pd.DataFrame, key: str = "group_asset", k: int = 5, seed: int = 0, extra: bool = True) -> dict:
    """For each scene with >= 2 scored items: predict every item's share of the scene's (scored-item) volume, keep the geometric scene total.
    y_i = log[(t_i / sum t) / (v_i / sum v)]; share_hat_i proportional to (v_i / sum v) exp(yhat_i), renormalised in the scene; est_i = share_hat_i * sum v.
    This reallocates volume between items and cannot change the scene total (it isolates the allocation term of LADDER.md)."""
    cols = D.model_columns(df, True, False, extra=extra and "p_n_pts" in df.columns)
    u = _usable(df).copy()
    cnt = u.groupby("scene")["item_id"].transform("size")
    u = u[cnt >= 2]
    ui = u.index.to_numpy()
    uu = u.reset_index(drop=True)
    sv = uu.groupby("scene")["v_pipe"].transform("sum").to_numpy(float)
    st = uu.groupby("scene")["target_ml"].transform("sum").to_numpy(float)
    y = np.clip(np.log((uu["target_ml"].to_numpy(float) / st) / (uu["v_pipe"].to_numpy(float) / sv)), -CLIP, CLIP)
    folds = D.group_folds(uu, key, k, seed)
    yhat = np.full(len(uu), np.nan)
    for tr, te in folds:
        c = [c for c in cols if uu.iloc[tr][c].nunique(dropna=True) > 1]
        m = HGB(loss="absolute_error", random_state=seed, **HP).fit(uu.iloc[tr][c].to_numpy(np.float32), y[tr])
        yhat[te] = m.predict(uu.iloc[te][c].to_numpy(np.float32))
    w = (uu["v_pipe"].to_numpy(float) / sv) * np.exp(yhat)
    wsum = pd.Series(w).groupby(uu["scene"].to_numpy()).transform("sum").to_numpy()
    est = np.full(len(df), np.nan)
    est[ui] = (w / wsum) * sv
    return {"vol": est}
