"""corraudit step A: reproduce the corrfit held-out numbers with the SAME models the study already scored there (no new model, no new selection).

    cd pipeline && OMP_NUM_THREADS=1 nice -n 15 python eval/corrfit_audit_heldout.py [--B 2000]

Fits exactly what corrfit_extra.py fitted (TRAIN fit and TRAIN+VAL fit of none / bias_global / bias_kind / two_param / small_gbm / frozen_recipe_refit, same
factories and hyper-parameters; point models only: with_q does not change the point model) plus the shipped frozen_old, predicts the held-out ('test')
rows, checks the mean per-item APE against results/corrfit/extra/extra.json, and re-reports mean AND median per-item APE with clusters = scene, category,
family (SPLIT.json merged families) and mesh, paired deltas vs none and vs bias_global, and per-category / mesh / kind / dish tables.
Also: the pre-declared selection rule re-applied to the stored VAL scores with the MEDIAN instead of the mean (fit/pooled/results.json; no refit).
Outputs results/corrfit_audit/heldout.{json,md} and heldout_by_*.csv.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

import corrfit_audit_common as A
from corrfit_audit_common import C

MODELS = ["none", "bias_global", "bias_kind", "two_param", "small_gbm", "frozen_recipe_refit"]


def fit_point(name: str, train: pd.DataFrame):
    f = C.factory(name, with_q=False, features=list(C.SMALL_FEATURES)) if name == "small_gbm" else C.factory(name, with_q=False)
    return f().fit(train)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=A.B_DEF)
    a = ap.parse_args(argv)
    df = A.load()
    tr, va, te = (C.split_df(df, s) for s in ("train", "val", "test"))
    te = te.copy()
    te["fam"] = te["family"].astype(str)
    tv = pd.concat([tr, va], ignore_index=True)
    ex = json.loads((A.REPO / "results/corrfit/extra/extra.json").read_text())
    res = {"n": {"train": len(tr), "val": len(va), "test": len(te)}, "fits": {}}
    md = ["# corraudit A: held-out reproduction (models the study already scored on held-out; nothing new fitted or selected)", ""]
    fz = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT)
    for fitname, train, refkey in (("train_fit", tr, "train_fit_test_by_recipe"), ("trainval_fit", tv, "trainval_fit_test")):
        yh = {n: fit_point(n, train).predict(te) for n in MODELS}
        yh["frozen_old"] = fz.predict(te)
        apes = {n: A.ape(te, v) for n, v in yh.items()}
        sg = {n: A.signed(te, v) for n, v in yh.items()}
        # reproduction check against the study's stored scores
        stored = ex[refkey]["pooled"]["scores"] if fitname == "train_fit" else ex[refkey]["scores"]
        chk = {n: {"mine": float(apes[n].mean()), "stored": stored[n]["item_mape"]["est"] if n in stored else None} for n in apes}
        for n, c in chk.items():
            if c["stored"] is not None:
                assert abs(c["mine"] - c["stored"]) < 0.05, (fitname, n, c)
        r = {"repro": chk, "signed_mean": {n: float(v.mean()) for n, v in sg.items()}}
        for cl in ("scene", "category", "fam", "mesh"):
            r[f"boot_{cl}"] = A.cluster_boot(apes, te[cl].to_numpy(), a.B, 0, macro_by=te["category"].to_numpy())
        # per-group tables
        for by in ("category", "mesh", "kind", "dish", "rm_kind", "recipe", "fam"):
            t = A.group_table(te, apes, sg, by)
            t.to_csv(A.OUT / f"heldout_{fitname}_by_{by}.csv", index=False)
            r[f"by_{by}"] = t.to_dict("records")
        # where does the refit gain come from: per-category share of the pooled per-item gain
        gain = (apes["none"] - apes["frozen_recipe_refit"])
        gsg = (apes["bias_global"] - apes["frozen_recipe_refit"])
        cat = te["category"].to_numpy()
        r["refit_gain_share_by_category"] = {c: {"n": int((cat == c).sum()), "gain_vs_none_pp_of_total": float(gain[cat == c].sum() / len(te)),
                                                 "gain_vs_bias_global_pp_of_total": float(gsg[cat == c].sum() / len(te))} for c in np.unique(cat)}
        res["fits"][fitname] = r
        # markdown
        md += [f"## {fitname} (rows fitted: {len(train)}, categories {train['category'].nunique()})", "",
               "Reproduction of the stored mean per-item APE: " + ", ".join(f"{n} {c['mine']:.2f} (stored {c['stored']:.2f})" for n, c in chk.items() if c["stored"] is not None), ""]
        md += ["| model | signed mean | " + " | ".join(f"{s} by {cl}" for cl in ("scene", "category", "fam") for s in ("mean", "median")) + " | macro mean by category |",
               "|---|---|" + "---|" * 7]
        for n in apes:
            cells = []
            for cl in ("scene", "category", "fam"):
                e = r[f"boot_{cl}"][n]
                cells += [A.fmt_ci(e, "mean"), A.fmt_ci(e, "median")]
            md.append(f"| {n} | {r['signed_mean'][n]:+.1f} | " + " | ".join(cells) + f" | {A.fmt_ci(r['boot_category'][n], 'macro')} |")
        md += ["", "Paired deltas (pp; model minus reference; [95 % CI]; cluster = category | family | scene):", "",
               "| model | d mean vs none (cat) | d median vs none (cat) | d mean vs none (fam) | d mean vs bias_global (cat) | d mean vs bias_global (fam) | d median vs bias_global (cat) | d mean vs none (scene) | d macro vs none (cat) |",
               "|---|---|---|---|---|---|---|---|---|"]
        for n in apes:
            if n == "none":
                continue
            bc, bf, bs = r["boot_category"][n], r["boot_fam"][n], r["boot_scene"][n]
            md.append(f"| {n} | {A.fmt_d(bc, 'd_mean_vs_none')} | {A.fmt_d(bc, 'd_median_vs_none')} | {A.fmt_d(bf, 'd_mean_vs_none')} | {A.fmt_d(bc, 'd_mean_vs_bias_global')} | "
                      f"{A.fmt_d(bf, 'd_mean_vs_bias_global')} | {A.fmt_d(bc, 'd_median_vs_bias_global')} | {A.fmt_d(bs, 'd_mean_vs_none')} | {A.fmt_d(bc, 'd_macro_vs_none')} |")
        md += ["", f"Clusters: {r['boot_scene']['n_clusters']} scenes, {r['boot_category']['n_clusters']} categories, {r['boot_fam']['n_clusters']} families, "
               f"{r['boot_mesh']['n_clusters']} meshes; B = {a.B}.", ""]
        t = pd.DataFrame(r["by_category"])
        cols = ["category", "n_items", "n_scenes"] + [f"{n}_{s}" for n in ("none", "bias_global", "small_gbm", "frozen_recipe_refit", "frozen_old") for s in ("mean", "signed")]
        md += ["Per category (mean APE / mean signed error, %):", "", A.md_table(t[cols]), ""]
        sh = r["refit_gain_share_by_category"]
        md += ["Share of the refit's pooled gain (pp of the pooled mean per-item APE contributed by each category): "
               + ", ".join(f"{c} {v['gain_vs_none_pp_of_total']:+.2f} vs none / {v['gain_vs_bias_global_pp_of_total']:+.2f} vs bias_global (n {v['n']})"
                           for c, v in sorted(sh.items(), key=lambda kv: -kv[1]["gain_vs_none_pp_of_total"])), ""]
        for by in ("kind", "dish", "rm_kind", "recipe"):
            t = pd.DataFrame(r[f"by_{by}"])
            cols = [by, "n_items", "n_scenes"] + [f"{n}_{s}" for n in ("none", "bias_global", "small_gbm", "frozen_recipe_refit") for s in ("mean", "median")]
            md += [f"By {by}:", "", A.md_table(t[cols]), ""]
    # selection rule with the median instead of the mean, on the stored VAL scores (no refit)
    rj = json.loads((A.REPO / "results/corrfit/fit/pooled/results.json").read_text())
    val = rj["val"]
    cand = [m for m in C.COMPLEXITY if m in val]
    sel = {}
    for stat in ("item_mape", "item_medape"):
        sel[stat] = C.select_model(val, cand, C.TIE_TOL_PP, stat)
        sel[stat]["scores"] = {m: val[m][stat]["est"] for m in cand}
    res["val_selection_by_stat"] = sel
    md += ["## Pre-declared rule re-applied to the stored VAL scores", ""]
    for stat, s in sel.items():
        md.append(f"* {stat}: selected **{s['selected']}**; scores " + ", ".join(f"{m} {v:.2f}" for m, v in s["scores"].items()))
    # mean y by split / recipe (doc B.3 spot check)
    res["mean_y"] = {f"{s}_{rc}": float(df[(df["split"] == s) & (df["recipe"] == rc)]["y"].mean()) for s in ("train", "val", "test") for rc in ("v1", "v2")}
    md += ["", "Mean y by split and recipe: " + ", ".join(f"{k} {v:+.3f}" for k, v in res["mean_y"].items()), ""]
    A.jdump(res, A.OUT / "heldout.json")
    (A.OUT / "heldout.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "heldout.md")


if __name__ == "__main__":
    main()
