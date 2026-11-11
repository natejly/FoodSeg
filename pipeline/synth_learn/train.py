"""Experiment stages of the learned-volume pilot.  Every stage reads / writes <out>/*.json|csv; selection uses only train-pool folds (strict CV), val = held-out report.

Stages: select (base x columns x loss grid + hyper-parameter tuning) -> tab (headline, CI, paired, breakdowns, quantiles, calibration, flag rule)
        -> lc (learning curve + power-law extrapolation) -> nn (kNN ambiguity) -> cnn (height-map CNN, GPU).
"""
from __future__ import annotations

import itertools
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import metrics as M
from synth_learn.data import make_folds
from synth_learn.model import (AMODAL_COLS, BASES, Spec, TabPrep, base_value, cv_oof, design, fit_bundle, fit_cnn, knn_probe, predict_cnn, target)

QS = (0.1, 0.5, 0.9)
COLVARS = {"cls": (True, False), "nocls": (False, False), "cls_noamod": (True, True), "nocls_noamod": (False, True)}


def jdump(o, p):
    Path(p).write_text(json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)))


def _s(vol, df):
    d = M.summarize(vol, df["lbl_gt_ml"])
    d["log_mse"] = float(np.mean(np.log(np.asarray(vol, float) / df["lbl_gt_ml"].to_numpy(float)) ** 2))
    return d


# ---------------------------------------------------------------- select
def stage_select(df, dv, out, k=5, seed=0):
    fs, fc = make_folds(df, k, seed, "strict"), make_folds(df, k, seed, "scene")
    rows = []
    for base, (cv, (uc, da)), loss in itertools.product(BASES, COLVARS.items(), ("squared_error", "absolute_error")):
        if base in ("v_stack_ml",) and not uc:
            continue                                                # v_stack_ml is class-gated: not a no-class base
        sp = Spec(base=base, use_class=uc, drop_amodal=da, loss=loss)
        r = {"tag": sp.tag(), "base": base or "direct", "cols": cv, "loss": loss}
        for nm, f in (("strict", fs), ("scene", fc)):
            r.update({f"{nm}_{a}": b for a, b in _s(cv_oof(df, f, sp)["vol"], df).items() if a in ("med_ape", "bias", "mean_ape", "log_mse")})
        r.update({f"val_{a}": b for a, b in _s(fit_bundle(sp, df).predict(dv)["vol"], dv).items() if a in ("med_ape", "bias", "mean_ape", "log_mse")})
        rows.append(r)
        print(r["tag"], round(r["strict_med_ape"], 3), round(r["scene_med_ape"], 3), round(r["val_med_ape"], 3), flush=True)
    sel = pd.DataFrame(rows)
    # raw (unlearned) bases for reference
    raw = [{"tag": f"RAW {b}", "train_med_ape": _s(base_value(df, b), df)["med_ape"], "val_med_ape": _s(base_value(dv, b), dv)["med_ape"]} for b in BASES if b]
    sel.to_csv(out / "selection.csv", index=False)
    pd.DataFrame(raw).to_csv(out / "selection_raw_bases.csv", index=False)

    def best_of(m):
        return sel[m].sort_values("strict_med_ape").iloc[0]
    clean = sel["base"].isin(["v_r2_ml", "v_env_ml", "hull_convex_ml", "plane_closed_ml", "carve_model_ml", "direct"]) & sel["cols"].str.endswith("noamod")
    pick = {"best": best_of(sel.index >= 0), "best_clean": best_of(clean), "best_noclass": best_of(clean & (sel["cols"] == "nocls_noamod"))}   # noclass: ablation, amodal-free
    res = {}
    for name, row in pick.items():
        b = None if row["base"] == "direct" else row["base"]
        uc, da = COLVARS[row["cols"]]
        base_sp = Spec(base=b, use_class=uc, drop_amodal=da, loss=row["loss"])
        t = []
        for depth, (lr, it), leaf in itertools.product((2, 3, 4, 6), ((0.05, 100), (0.05, 300), (0.03, 300)), (10, 20, 40)):
            sp = Spec(**{**asdict(base_sp), "depth": depth, "lr": lr, "n_iter": it, "leaf": leaf})
            t.append({**asdict(sp), "strict_med_ape": _s(cv_oof(df, fs, sp)["vol"], df)["med_ape"]})
        T = pd.DataFrame(t).sort_values("strict_med_ape")
        T.to_csv(out / f"tuning_{name}.csv", index=False)
        res[name] = {k_: (v.item() if hasattr(v, "item") else v) for k_, v in T.iloc[0].items() if k_ in asdict(base_sp)}
        res[name]["strict_med_ape_tuned"] = float(T.iloc[0]["strict_med_ape"])
        res[name]["strict_med_ape_default"] = float(row["strict_med_ape"])
    jdump(res, out / "selection.json")
    return res


# ---------------------------------------------------------------- tab
def _calib(oof, df, dv, pv, tag, out):
    """Coverage of the q10-q90 band, one-sided tail rates, and the width flag rule (thresholds from OOF, applied unchanged to val)."""
    r = {}
    for nm, d, p in (("oof", df, oof), ("val", dv, pv)):
        gt = d["lbl_gt_ml"].to_numpy(float)
        r[nm] = {"cover_q10_q90": float(((gt >= p["q10"]) & (gt <= p["q90"])).mean()), "below_q10": float((gt < p["q10"]).mean()),
                 "below_q50": float((gt < p["q50"]).mean()), "below_q90": float((gt < p["q90"]).mean()), "n": len(gt)}
    w_o = oof["width"]
    flag = []
    for keep in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
        thr = np.quantile(w_o, keep)
        row = {"keep_frac_oof_rule": keep, "width_thr": float(thr)}
        for nm, d, p in (("oof", df, oof), ("val", dv, pv)):
            m = p["width"] <= thr
            s = M.summarize(p["vol"][m], d["lbl_gt_ml"].to_numpy(float)[m]) if m.sum() else {"n": 0}
            row.update({f"{nm}_kept": float(m.mean()), f"{nm}_n": s["n"], f"{nm}_med_ape": s.get("med_ape"), f"{nm}_f10": s.get("f10"), f"{nm}_f5": s.get("f5")})
        flag.append(row)
    pd.DataFrame(flag).to_csv(out / f"flag_{tag}.csv", index=False)
    r["flag_rule"] = flag
    # bag-std rule on val and OOF the same way
    if "std" in oof:
        thr = {q: float(np.quantile(oof["std"], q)) for q in (0.5, 0.7, 0.9)}
        r["bag_std_rule"] = {str(q): {nm: (lambda m: {"kept": float(m.mean()), "med_ape": float(M.summarize(p["vol"][m], d["lbl_gt_ml"].to_numpy(float)[m])["med_ape"]) if m.sum() else None})(p["std"] <= t)
                                      for nm, d, p in (("oof", df, oof), ("val", dv, pv))} for q, t in thr.items()}
    return r


def stage_tab(df, dv, out, B=10000, k=5, seed=0):
    sel = json.loads((out / "selection.json").read_text())
    specs = {name: Spec(**{x: d[x] for x in asdict(Spec())}) for name, d in sel.items()}
    specs["ref_stack_allcols"] = Spec(base="v_stack_ml")
    specs["ref_r2_noamodal"] = Spec(base="v_r2_ml", drop_amodal=True)
    specs["ref_direct_noamodal"] = Spec(base=None, drop_amodal=True)
    fs = make_folds(df, k, seed, "strict")
    gtv, gtt = dv["lbl_gt_ml"].to_numpy(float), df["lbl_gt_ml"].to_numpy(float)
    head, bds, preds, cal = [], [], {"oof": df[["scene", "item_id", "lbl_gt_ml", "kind"]].copy(), "val": dv[["scene", "item_id", "lbl_gt_ml", "kind"]].copy()}, {}
    for name, sp in specs.items():
        oof = cv_oof(df, fs, sp, quantiles=QS, n_bag=10, seed=seed)
        bun = fit_bundle(sp, df, seed=seed, quantiles=QS, n_bag=10)
        pv = bun.predict(dv)
        for nm, d, p, g in (("oof_strict", df, oof, gtt), ("val", dv, pv, gtv)):
            for est_name in ("vol", "vol_bag", "q50"):
                est = p[est_name]
                s = _s(est, d)
                pt, lo, hi = M.med_ape_ci(est, g, d["scene"], B, 0)
                row = {"spec": name, "tag": sp.tag(), "set": nm, "estimator": est_name, **s, "med_ape_lo": lo, "med_ape_hi": hi}
                for bn in ("v_stack_ml", "v_r2_ml", "v_r0_ml"):
                    if est_name == "vol":
                        dd, dlo, dhi = M.paired_delta(est, d[bn], g, d["scene"], B, 0)
                        row.update({f"d_vs_{bn}": dd, f"d_vs_{bn}_lo": dlo, f"d_vs_{bn}_hi": dhi})
                head.append(row)
            bds.append(M.breakdown(d, p["vol"], name).assign(set=nm))
        for bn in ("v_stack_ml", "v_r2_ml", "v_r0_ml"):
            for nm, d in (("oof_strict", df), ("val", dv)):
                bds.append(M.breakdown(d, d[bn], f"BASE:{bn}").assign(set=nm))
        preds["oof"][f"vol_{name}"], preds["val"][f"vol_{name}"] = oof["vol"], pv["vol"]
        if name in ("best", "best_clean", "best_noclass"):
            for q in ("q10", "q50", "q90", "width", "std"):
                preds["oof"][f"{q}_{name}"], preds["val"][f"{q}_{name}"] = oof[q], pv[q]
            cal[name] = _calib(oof, df, dv, pv, name, out)
        print(name, "oof", round(_s(oof["vol"], df)["med_ape"], 4), "val", round(_s(pv["vol"], dv)["med_ape"], 4), flush=True)
    pd.DataFrame(head).to_csv(out / "headline.csv", index=False)
    pd.concat(bds).drop_duplicates(["name", "subset", "set"]).to_csv(out / "breakdown.csv", index=False)
    preds["oof"].to_csv(out / "pred_oof.csv", index=False)
    preds["val"].to_csv(out / "pred_val.csv", index=False)
    jdump(cal, out / "calibration.json")


# ---------------------------------------------------------------- learning curve
def power_law(x, a, b, c):
    return a + b * np.power(x, -c)


def fit_power(x, y):
    from scipy.optimize import curve_fit
    x, y = np.asarray(x, float), np.asarray(y, float)
    try:
        p, _ = curve_fit(power_law, x, y, p0=[max(y.min() * 0.8, 0), y.max() - y.min() + 1e-3, 0.5], bounds=([0, 0, 0.05], [10, 50, 3]), maxfev=20000)
        return [float(v) for v in p]
    except Exception:                                                                 # noqa: BLE001
        return [float("nan")] * 3


def stage_lc(df, dv, out, reps=5, k=5, seed=0):
    sel = json.loads((out / "selection.json").read_text())
    rows, fs = [], make_folds(df, k, seed, "strict")
    n_all = df["scene"].nunique()
    Ns = sorted({n for n in (10, 20, 40, 80, 160, 320, 640, 1280) if n < n_all} | {n_all})
    for name in ("best", "best_clean"):
        sp = Spec(**{x: sel[name][x] for x in asdict(Spec())})
        for N in Ns:
            for rep in range(reps if N < n_all else 1):
                rng = np.random.default_rng([seed, N, rep])
                oof, used = np.full(len(df), np.nan), []
                for tr, te in fs:
                    sc = np.unique(df["scene"].to_numpy()[tr])
                    pick = rng.choice(sc, min(N, len(sc)), replace=False)
                    tr2 = tr[np.isin(df["scene"].to_numpy()[tr], pick)]
                    used.append(len(pick))
                    oof[te] = fit_bundle(sp, df.iloc[tr2], seed=rep).predict(df.iloc[te])["vol"]
                sc_all = np.unique(df["scene"])
                pick = rng.choice(sc_all, min(N, len(sc_all)), replace=False)
                vv = fit_bundle(sp, df[df["scene"].isin(pick)], seed=rep).predict(dv)["vol"]
                so, sv = _s(oof, df), _s(vv, dv)
                rows.append({"spec": name, "N_req": N, "rep": rep, "N_cv_used": float(np.mean(used)), "N_val_used": len(pick), "cv_med_ape": so["med_ape"],
                             "cv_log_mse": so["log_mse"], "val_med_ape": sv["med_ape"], "val_log_mse": sv["log_mse"]})
        print(name, "lc done", flush=True)
    L = pd.DataFrame(rows)
    L.to_csv(out / "lc.csv", index=False)
    fit = {}
    for name in L["spec"].unique():
        S = L[L["spec"] == name]
        for met, xc in (("cv_med_ape", "N_cv_used"), ("cv_log_mse", "N_cv_used"), ("val_med_ape", "N_val_used"), ("val_log_mse", "N_val_used")):
            g = S.groupby("N_req").agg(x=(xc, "mean"), y=(met, "mean"))
            p = fit_power(g["x"], g["y"])
            per_rep = [fit_power(S[S["rep"] == r].groupby("N_req")[xc].mean(), S[S["rep"] == r].groupby("N_req")[met].mean())[0] for r in range(reps)]
            fit[f"{name}/{met}"] = {"a_asymptote": p[0], "b": p[1], "c": p[2], "x_last": float(g["x"].iloc[-1]), "y_last": float(g["y"].iloc[-1]),
                                    "pred_at_2x_last": float(power_law(2 * g["x"].iloc[-1], *p)), "pred_at_10x_last": float(power_law(10 * g["x"].iloc[-1], *p)),
                                    "per_rep_asymptote": per_rep}
    jdump(fit, out / "lc_fit.json")


# ---------------------------------------------------------------- kNN ambiguity floor
def stage_nn(df, dv, out, k=5, seed=0):
    fs = make_folds(df, k, seed, "strict")
    res, tabs = {}, []
    for kk, wk in itertools.product((3, 5, 10), (True, False)):
        P = knn_probe(df, fs, kk, wk)
        P["bin"] = pd.qcut(P["dist"], 5, labels=False)
        g = P.groupby("bin").agg(dist=("dist", "median"), mad_lgt=("mad_lgt", "median"), iqr_lgt=("iqr_lgt", "median"), mad_lr=("mad_lr", "median"),
                                 pred_ape=("pred_ape", "median"), n=("dist", "size"))
        g["ape_equiv_mad_lgt"] = np.expm1(g["mad_lgt"])
        g["ape_equiv_mad_lr"] = np.expm1(g["mad_lr"])
        g["ape_equiv_halfiqr_lgt"] = np.expm1(g["iqr_lgt"] / 2)
        tag = f"k{kk}_{'kind' if wk else 'nokind'}"
        g.assign(cfg=tag).to_csv(out / f"nn_{tag}.csv")
        tabs.append(g.assign(cfg=tag))
        icp = np.polyfit(g["dist"], g["mad_lgt"], 1)[1], np.polyfit(g["dist"], g["mad_lr"], 1)[1]
        res[tag] = {"median_dist": float(P["dist"].median()), "median_mad_lgt": float(P["mad_lgt"].median()), "ape_equiv_overall": float(np.expm1(P["mad_lgt"].median())),
                    "ape_equiv_overall_lr": float(np.expm1(P["mad_lr"].median())), "median_knn_pred_ape": float(P["pred_ape"].median()),
                    "ape_equiv_nearest_quintile": float(g["ape_equiv_mad_lgt"].iloc[0]), "ape_equiv_nearest_quintile_lr": float(g["ape_equiv_mad_lr"].iloc[0]),
                    "intercept_mad_lgt_d0": float(icp[0]), "intercept_ape_equiv_d0": float(np.expm1(max(icp[0], 0))), "intercept_mad_lr_d0": float(icp[1]),
                    "intercept_ape_equiv_lr_d0": float(np.expm1(max(icp[1], 0)))}
    jdump(res, out / "nn_floor.json")


# ---------------------------------------------------------------- CNN
def stage_cnn(df, dgrid, dv, vgrid, out, k=5, seed=0, seeds=3, epochs=60):
    import torch
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    sel = json.loads((out / "selection.json").read_text())
    res, fs = {}, make_folds(df, k, seed, "strict")
    for name in ("best_clean",):                                  # primary spec only (cost)
        sp = Spec(**{x: sel[name][x] for x in asdict(Spec())})
        cols = sp.cols(df.columns)
        Xt, Xv = design(df, cols), design(dv, cols)
        yt = target(df, sp.base)
        bt, bv = base_value(df, sp.base), base_value(dv, sp.base)
        oof = np.full(len(df), np.nan)
        for tr, te in fs:
            prep = TabPrep().fit(Xt[tr])
            ps = [predict_cnn(fit_cnn(dgrid[tr].astype(np.float32), prep(Xt[tr]), yt[tr], epochs, seed=s, dev=dev), dgrid[te].astype(np.float32), prep(Xt[te]), dev) for s in range(seeds)]
            oof[te] = np.mean(ps, 0)
            print(name, "fold", len(te), flush=True)
        prep = TabPrep().fit(Xt)
        pv = np.mean([predict_cnn(fit_cnn(dgrid.astype(np.float32), prep(Xt), yt, epochs, seed=s, dev=dev), vgrid.astype(np.float32), prep(Xv), dev) for s in range(seeds)], 0)
        gb_oof = cv_oof(df, fs, sp)["lr"]
        gb_val = fit_bundle(sp, df).predict(dv)["lr"]
        r = {}
        for lab, lo_, lv_ in (("cnn", oof, pv), ("gbm", gb_oof, gb_val), ("blend", (oof + gb_oof) / 2, (pv + gb_val) / 2)):
            r[lab] = {"oof_strict": _s(bt * np.exp(lo_), df), "val": _s(bv * np.exp(lv_), dv)}
        res[name] = {"spec": sp.tag(), "device": dev, "epochs": epochs, "seeds": seeds, **r}
        pd.DataFrame({"scene": df["scene"], "item_id": df["item_id"], "vol_cnn": bt * np.exp(oof), "vol_blend": bt * np.exp((oof + gb_oof) / 2)}).to_csv(out / f"cnn_oof_{name}.csv", index=False)
        pd.DataFrame({"scene": dv["scene"], "item_id": dv["item_id"], "vol_cnn": bv * np.exp(pv), "vol_blend": bv * np.exp((pv + gb_val) / 2)}).to_csv(out / f"cnn_val_{name}.csv", index=False)
    jdump(res, out / "cnn.json")
