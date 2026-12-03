"""corraudit step B: leave-one-category-out (and leave-one-family-out) re-estimate of the corrfit models on TRAIN+VAL only (27 categories), with
negative controls and feature-group diagnostics.  The held-out split ('test') is never read.

    cd pipeline && OMP_NUM_THREADS=1 nice -n 15 python eval/corrfit_audit_loco.py [--workers 5] [--B 2000] [--seeds 3]

Folds: one category (LOCO) or one SPLIT.json family (LOFO) is the test fold; training rows from any scene that holds a test-fold item are dropped
(scene-disjoint, as corrfit_fit.grouped_folds).  Models: the corrfit registry with its own hyper-parameters (none, bias_global, bias_kind, bias_dish,
two_param, small_ridge, small_gbm, frozen_recipe_refit) + the shipped frozen_old (never refit).  Point models only (with_q does not change them).

Negative controls (refit, small_gbm, two_param; `--seeds` seeds each):
  perm_global  training y permuted across all training rows of the fold (marginal of y kept: a global bias survives, any x -> y link is destroyed)
  perm_scene   training y permuted within each training scene
  xshuffle     model fitted normally; at prediction the test-fold feature rows (all f_ columns + kind + dish) are shuffled across test items
               (geometric and true volume stay with their item)
Diagnostics (refit / small_gbm variants, same hyper-parameters, train+val only):
  refit_noname     refit without the name-derived columns (rm_features.NAME_COLS: kind_* one-hots, envelope_ratio, volume_solid_est_ml, mass_volume_ml) and x_n_same_name
  refit_nomaskq    refit without the mask-quality columns that are idealised under GT masks (mask_score, label_margin, agree_fraction, s_lift_agree_fraction,
                   crop_label_faces, s_mev_support_local, s_n_dropped, s_n_items)
  refit_safe       both removals
  refit_scalefree  refit without absolute-size columns (volumes, areas, heights, lengths, point counts, log_v_pipe): only ratios / fractions / sensing state
  small_gbm_nometa small_gbm with the GT-metadata one-hots removed (kind = SPLIT.json shape kind, dish = manifest container): both set to a constant
Outputs results/corrfit_audit/loco.{json,md}, loco_oof.csv (out-of-fold yhat per row and arm), loco_by_category.csv.
"""
from __future__ import annotations

import argparse
import os
from multiprocessing import Pool

import numpy as np
import pandas as pd

import corrfit_audit_common as A
from corrfit_audit_common import C

MAIN = ["none", "bias_global", "bias_kind", "bias_dish", "two_param", "small_ridge", "small_gbm", "frozen_recipe_refit"]
NC_MODELS = ["two_param", "small_gbm", "frozen_recipe_refit"]
NAME_DEP = ["kind_pieces", "kind_pile", "kind_single", "kind_solid", "kind_puree", "kind_liquid", "kind_topping", "kind_leaf",
            "envelope_ratio", "volume_solid_est_ml", "mass_volume_ml", "x_n_same_name"]
MASKQ = ["mask_score", "label_margin", "agree_fraction", "s_lift_agree_fraction", "crop_label_faces", "s_mev_support_local", "s_n_dropped", "s_n_items"]
SCALE = ["volume_envelope_ml", "volume_ml", "volume_solid_est_ml", "footprint_cm2", "height_mm", "height_max_mm", "volume_carved_ml", "mass_volume_ml",
         "carve_raw_ml", "carve_interface_cm2", "hf_V_ml", "hf_G_ml", "hf_area_cm2", "hf_au_side_cm2", "hf_au_up_cm2", "hf_au_dn_cm2", "hf_elev_lo", "hf_elev_hi",
         "hf_height_cm", "hf_footprint_cm2", "hf_size_cm", "hf_s_over_v_cm", "carve_model_ml", "hidden_ml", "n_points", "crop_faces", "crop_label_faces",
         "x_lift_pts", "x_nbr_vol_ml", "x_nbr_height_max_mm", "x_h_minus_nbr_mm", "x_ext_mm", "x_scene_vol_ml", "d_mean_h_mm", "log_v_pipe", "x_ctr_dist_mm"]


def make(name: str, **kw):
    if name in ("small_gbm", "small_ridge"):
        return C.make_model(name, with_q=False, features=list(C.SMALL_FEATURES), **kw)
    return C.make_model(name, with_q=False, **kw)


def folds(df: pd.DataFrame, group: str):
    g = df[group].astype(str).to_numpy()
    sc = df["scene"].to_numpy()
    out = []
    for v in sorted(np.unique(g)):
        te = np.flatnonzero(g == v)
        tr = np.flatnonzero(g != v)
        tr = tr[~np.isin(sc[tr], np.unique(sc[te]))]
        out.append((v, tr, te))
    return out


def _perm(y: np.ndarray, scenes: np.ndarray | None, rng) -> np.ndarray:
    if scenes is None:
        return rng.permutation(y)
    y2 = y.copy()
    for s in np.unique(scenes):
        ix = np.flatnonzero(scenes == s)
        y2[ix] = y[rng.permutation(ix)]
    return y2


def run_fold(args):
    df, allf, v, tr, te, full, seeds = args
    dtr, dte = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
    out = {}
    fitted = {}
    for n in MAIN:
        fitted[n] = make(n).fit(dtr)
        out[n] = fitted[n].predict(dte)
    out["frozen_old"] = FZ.predict(dte)
    if not full:
        return v, te, out
    # diagnostics
    out["refit_noname"] = make("frozen_recipe_refit", cols=[c for c in allf if c not in NAME_DEP]).fit(dtr).predict(dte)
    out["refit_nomaskq"] = make("frozen_recipe_refit", cols=[c for c in allf if c not in MASKQ]).fit(dtr).predict(dte)
    out["refit_safe"] = make("frozen_recipe_refit", cols=[c for c in allf if c not in NAME_DEP and c not in MASKQ]).fit(dtr).predict(dte)
    out["refit_scalefree"] = make("frozen_recipe_refit", cols=[c for c in allf if c not in SCALE]).fit(dtr).predict(dte)
    dtr0, dte0 = dtr.copy(), dte.copy()
    for d in (dtr0, dte0):
        d["kind"], d["dish"] = "x", "x"
    out["small_gbm_nometa"] = make("small_gbm").fit(dtr0).predict(dte0)
    # negative controls
    fcols = C.feature_cols(dte)
    for s in range(seeds):
        rng = np.random.default_rng(1000 + s)
        for how, scn in (("perm_global", None), ("perm_scene", dtr["scene"].to_numpy())):
            d2 = dtr.copy()
            d2["y"] = _perm(dtr["y"].to_numpy(float), scn, rng)
            for n in NC_MODELS:
                out[f"{n}__{how}__s{s}"] = make(n).fit(d2).predict(dte)
        p = rng.permutation(len(dte))
        d3 = dte.copy()
        d3[fcols] = dte[fcols].iloc[p].to_numpy(float)
        for c in ("kind", "dish"):
            d3[c] = dte[c].iloc[p].to_numpy()
        for n in NC_MODELS:
            out[f"{n}__xshuffle__s{s}"] = fitted[n].predict(d3)
    return v, te, out


FZ = None


def _init():
    global FZ
    FZ = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT)


def run(df, group, workers, full, seeds, allf):
    jobs = [(df, allf, v, tr, te, full, seeds) for v, tr, te in folds(df, group)]
    with Pool(workers, initializer=_init) as pool:
        res = pool.map(run_fold, jobs, chunksize=1)
    arms = list(res[0][2].keys())
    oof = {a: np.full(len(df), np.nan) for a in arms}
    for v, te, out in res:
        for a in arms:
            oof[a][te] = out[a]
    ntr = {v: len(tr) for v, tr, te in folds(df, group)}
    return oof, ntr


def summarise(df, oof, B, clusters=("category", "fam", "scene")):
    apes = {a: A.ape(df, y) for a, y in oof.items()}
    res = {c: A.cluster_boot(apes, df[c].to_numpy(), B, 0, macro_by=df["category"].to_numpy()) for c in clusters}
    return apes, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--B", type=int, default=A.B_DEF)
    ap.add_argument("--seeds", type=int, default=3)
    a = ap.parse_args(argv)
    full_df = A.load()
    df = full_df[full_df["split"].isin(["train", "val"])].reset_index(drop=True)      # held-out rows never enter
    assert (df["split"] != "test").all()
    allf = [c[2:] for c in C.feature_cols(df)]
    res = {"n_rows": len(df), "n_categories": int(df["category"].nunique()), "n_families": int(df["fam"].nunique()), "n_scenes": int(df["scene"].nunique())}
    md = [f"# corraudit B: leave-one-category-out on TRAIN+VAL ({len(df)} items, {res['n_categories']} categories, {res['n_families']} families, "
          f"{res['n_scenes']} scenes); held-out never read", ""]
    oof_all = pd.DataFrame({"scene": df["scene"], "item_id": df["item_id"], "category": df["category"], "fam": df["fam"], "kind": df["kind"], "dish": df["dish"],
                            "split": df["split"], "y": df["y"]})
    for group, full in (("category", True), ("fam", False)):
        oof, ntr = run(df, group, a.workers, full, a.seeds if full else 0, allf)
        for k, v in oof.items():
            oof_all[f"{group}__{k}"] = v
        apes, boots = summarise(df, oof, a.B)
        sg = {k: A.signed(df, v) for k, v in oof.items()}
        res[group] = {"boot": boots, "n_train_rows_per_fold": ntr, "signed_mean": {k: float(v.mean()) for k, v in sg.items()}}
        main_arms = ["none"] + [m for m in MAIN if m != "none"] + ["frozen_old"]
        bc, bf, bs = boots["category"], boots["fam"], boots["scene"]
        md += [f"## Leave-one-{'category' if group == 'category' else 'family'}-out", "",
               "Per-item APE % (pooled over the out-of-fold items). CIs: category-clustered (27) / family-clustered (26) / scene-clustered bootstrap, B = "
               f"{a.B}. macro = mean over categories of the category mean APE.", "",
               "| arm | signed mean | mean [cat CI] | median [cat CI] | macro [cat CI] | mean [scene CI] | d mean vs none [cat] | d mean vs none [fam] | d median vs none [cat] | "
               "d mean vs bias_global [cat] | d mean vs bias_global [fam] | d median vs bias_global [cat] | d macro vs none [cat] | d macro vs bias_global [cat] |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]

        def row(k):
            e, f_ = bc[k], bf[k]
            return (f"| {k} | {res[group]['signed_mean'][k]:+.1f} | {A.fmt_ci(e, 'mean')} | {A.fmt_ci(e, 'median')} | {A.fmt_ci(e, 'macro')} | {A.fmt_ci(bs[k], 'mean')} | "
                    f"{A.fmt_d(e, 'd_mean_vs_none')} | {A.fmt_d(f_, 'd_mean_vs_none')} | {A.fmt_d(e, 'd_median_vs_none')} | {A.fmt_d(e, 'd_mean_vs_bias_global')} | "
                    f"{A.fmt_d(f_, 'd_mean_vs_bias_global')} | {A.fmt_d(e, 'd_median_vs_bias_global')} | {A.fmt_d(e, 'd_macro_vs_none')} | {A.fmt_d(e, 'd_macro_vs_bias_global')} |")
        md += [row(k) for k in main_arms]
        if full:
            md += ["", "Diagnostics (same hyper-parameters; feature groups removed):", ""] + [row(k) for k in
                   ("refit_noname", "refit_nomaskq", "refit_safe", "refit_scalefree", "small_gbm_nometa")]
            md += ["", "Negative controls (mean over seeds of the pooled mean / median per-item APE; per-seed values in loco.json):", "",
                   "| model | normal | perm_global (train y permuted) | perm_scene (train y permuted within scene) | xshuffle (test feature rows shuffled) | bias_global |", "|---|---|---|---|---|---|"]
            nc = {}
            for n in NC_MODELS:
                r = {"normal": (bc[n]["mean"], bc[n]["median"])}
                for how in ("perm_global", "perm_scene", "xshuffle"):
                    ks = [k for k in apes if k.startswith(f"{n}__{how}__")]
                    r[how] = (float(np.mean([apes[k].mean() for k in ks])), float(np.mean([np.median(apes[k]) for k in ks])),
                              [float(apes[k].mean()) for k in ks])
                nc[n] = r
                md.append(f"| {n} | {r['normal'][0]:.1f} / {r['normal'][1]:.1f} | " + " | ".join(f"{r[h][0]:.1f} / {r[h][1]:.1f}" for h in ("perm_global", "perm_scene", "xshuffle"))
                          + f" | {bc['bias_global']['mean']:.1f} / {bc['bias_global']['median']:.1f} |")
            res[group]["negative_controls"] = nc
            # per-category table
            keep = ["none", "bias_global", "bias_kind", "small_gbm", "frozen_recipe_refit", "frozen_old", "refit_safe"]
            t = A.group_table(df, {k: apes[k] for k in keep}, {k: sg[k] for k in keep}, "category")
            t["kind"] = t["category"].map(df.groupby("category")["kind"].first())
            t["n_train_rows"] = t["category"].map(ntr)
            t.to_csv(A.OUT / "loco_by_category.csv", index=False)
            res[group]["by_category"] = t.to_dict("records")
            cols = ["category", "kind", "n_items", "n_train_rows"] + [f"{k}_mean" for k in keep] + ["none_signed", "frozen_recipe_refit_signed"]
            md += ["", "Per category (LOCO, mean APE %):", "", A.md_table(t[cols]), ""]
            worse = {k: t.loc[t[f"{k}_mean"] > t["none_mean"], "category"].tolist() for k in keep if k != "none"}
            res[group]["categories_worse_than_none"] = worse
            md += ["Categories where the arm's mean APE is higher than no correction: " + "; ".join(f"{k}: {len(v)} of {len(t)} ({', '.join(v)})" for k, v in worse.items()), ""]
            for by in ("kind", "dish"):
                tt = A.group_table(df, {k: apes[k] for k in keep}, {k: sg[k] for k in keep}, by)
                tt["n_categories"] = tt[by].map(df.groupby(by)["category"].nunique())
                res[group][f"by_{by}"] = tt.to_dict("records")
                cols = [by, "n_items", "n_categories"] + [f"{k}_{s}" for k in ("none", "bias_global", "small_gbm", "frozen_recipe_refit") for s in ("mean", "median")]
                md += [f"By {by} (LOCO):", "", A.md_table(tt[cols]), ""]
                # paired category-clustered delta of the refit vs none inside each stratum
                for g, ix in df.groupby(by).indices.items():
                    sub = df.iloc[ix]
                    bb = A.cluster_boot({k: apes[k][ix] for k in ("none", "bias_global", "frozen_recipe_refit", "small_gbm")}, sub["category"].to_numpy(), a.B, 0)
                    res[group].setdefault(f"strata_{by}", {})[g] = bb
                    md.append(f"* {by} = {g} (n {len(ix)}, {sub['category'].nunique()} categories): refit d mean vs none {A.fmt_d(bb['frozen_recipe_refit'], 'd_mean_vs_none')}, "
                              f"vs bias_global {A.fmt_d(bb['frozen_recipe_refit'], 'd_mean_vs_bias_global')}; small_gbm d vs none {A.fmt_d(bb['small_gbm'], 'd_mean_vs_none')}")
                md.append("")
    oof_all.to_csv(A.OUT / "loco_oof.csv", index=False)
    A.jdump(res, A.OUT / "loco.json")
    (A.OUT / "loco.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "loco.md")


if __name__ == "__main__":
    main()
