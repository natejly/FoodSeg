"""corraudit step B3 (supplementary): all 36 categories, each predicted by a model that never saw it.

    cd pipeline && OMP_NUM_THREADS=1 nice -n 15 python eval/corrfit_audit_pool36.py [--B 2000]

TRAIN+VAL rows: the leave-one-category-out predictions of corrfit_audit_loco.py (results/corrfit_audit/loco_oof.csv).  Held-out rows: the TRAIN+VAL fit of the
same models that corrfit_extra.py section (b) already scored on held-out (no new model, no selection; frozen_old as shipped).  Category-clustered bootstrap over
the 36 categories (and over the 33 families).  Outputs results/corrfit_audit/pool36.{json,md}.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

import corrfit_audit_common as A
from corrfit_audit_common import C

MODELS = ["none", "bias_global", "bias_kind", "two_param", "small_gbm", "frozen_recipe_refit", "frozen_old"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=A.B_DEF)
    a = ap.parse_args(argv)
    df = A.load()
    tv = df[df["split"].isin(["train", "val"])].reset_index(drop=True)
    te = df[df["split"] == "test"].reset_index(drop=True)
    oof = pd.read_csv(A.OUT / "loco_oof.csv")
    assert (oof["scene"].to_numpy() == tv["scene"].to_numpy()).all()
    fz = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT)
    yte = {}
    for n in MODELS:
        if n == "frozen_old":
            yte[n] = fz.predict(te)
        else:
            m = C.make_model(n, with_q=False, features=list(C.SMALL_FEATURES)) if n == "small_gbm" else C.make_model(n, with_q=False)
            yte[n] = m.fit(tv).predict(te)
    allrows = pd.concat([tv, te], ignore_index=True)
    apes = {n: np.concatenate([A.ape(tv, oof[f"category__{n}"].to_numpy(float)), A.ape(te, yte[n])]) for n in MODELS}
    res = {"n_items": len(allrows), "n_categories": int(allrows["category"].nunique()), "n_families": int(allrows["fam"].nunique())}
    for cl in ("category", "fam"):
        res[cl] = A.cluster_boot(apes, allrows[cl].to_numpy(), a.B, 0, macro_by=allrows["category"].to_numpy())
    bc, bf = res["category"], res["fam"]
    md = [f"# corraudit B3: {len(allrows)} items, {res['n_categories']} categories ({res['n_families']} families), each predicted by a model that never saw its category", "",
          "TRAIN+VAL rows: LOCO out-of-fold; held-out rows: the TRAIN+VAL fit already scored by corrfit_extra (b).  Category / family-clustered bootstrap.", "",
          "| model | mean [cat CI] | median [cat CI] | macro [cat CI] | d mean vs none [cat] | d mean vs none [fam] | d median vs none [cat] | d mean vs bias_global [cat] | "
          "d mean vs bias_global [fam] | d median vs bias_global [cat] |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in MODELS:
        e, f = bc[n], bf[n]
        md.append(f"| {n} | {A.fmt_ci(e, 'mean')} | {A.fmt_ci(e, 'median')} | {A.fmt_ci(e, 'macro')} | {A.fmt_d(e, 'd_mean_vs_none')} | {A.fmt_d(f, 'd_mean_vs_none')} | "
                  f"{A.fmt_d(e, 'd_median_vs_none')} | {A.fmt_d(e, 'd_mean_vs_bias_global')} | {A.fmt_d(f, 'd_mean_vs_bias_global')} | {A.fmt_d(e, 'd_median_vs_bias_global')} |")
    pb = A.cluster_boot({"frozen_recipe_refit": apes["frozen_recipe_refit"], "small_gbm": apes["small_gbm"]}, allrows["category"].to_numpy(), a.B, 0, refs=("small_gbm",))
    res["refit_vs_small_gbm"] = pb["frozen_recipe_refit"]
    md += ["", f"refit minus small_gbm (category-clustered): d mean {A.fmt_d(pb['frozen_recipe_refit'], 'd_mean_vs_small_gbm')}, "
           f"d median {A.fmt_d(pb['frozen_recipe_refit'], 'd_median_vs_small_gbm')}"]
    A.jdump(res, A.OUT / "pool36.json")
    (A.OUT / "pool36.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "pool36.md")


if __name__ == "__main__":
    main()
