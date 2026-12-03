"""corraudit step B2: paired category-clustered deltas between LOCO arms (reads results/corrfit_audit/loco_oof.csv written by corrfit_audit_loco.py; no fitting).

    cd pipeline && python eval/corrfit_audit_pairs.py [--B 2000]

Pairs (a minus b; negative = a better): refit vs small_gbm, small_gbm vs bias_kind, small_gbm vs small_gbm_nometa, refit vs refit_safe / refit_noname /
refit_scalefree / refit_nomaskq, and each negative control vs its normal model (seed-averaged APE).  Outputs results/corrfit_audit/loco_pairs.{json,md}.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

import corrfit_audit_common as A

PAIRS = [("frozen_recipe_refit", "small_gbm"), ("frozen_recipe_refit", "bias_global"), ("small_gbm", "bias_kind"), ("small_gbm", "small_gbm_nometa"),
         ("small_gbm_nometa", "bias_global"), ("refit_safe", "frozen_recipe_refit"), ("refit_noname", "frozen_recipe_refit"),
         ("refit_scalefree", "frozen_recipe_refit"), ("refit_nomaskq", "frozen_recipe_refit"),
         ("frozen_recipe_refit__perm_scene", "frozen_recipe_refit"), ("small_gbm__perm_scene", "small_gbm"),
         ("frozen_recipe_refit__perm_global", "frozen_recipe_refit"), ("small_gbm__perm_global", "small_gbm"),
         ("frozen_recipe_refit__perm_global", "bias_global"), ("small_gbm__perm_global", "bias_global"),
         ("frozen_recipe_refit__xshuffle", "frozen_recipe_refit"), ("small_gbm__xshuffle", "small_gbm")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=A.B_DEF)
    a = ap.parse_args(argv)
    df = A.load()
    df = df[df["split"].isin(["train", "val"])].reset_index(drop=True)
    oof = pd.read_csv(A.OUT / "loco_oof.csv")
    assert (oof["scene"].to_numpy() == df["scene"].to_numpy()).all() and (oof["item_id"].to_numpy() == df["item_id"].to_numpy()).all()
    cols = [c for c in oof.columns if c.startswith("category__")]
    apes = {}
    for c in cols:
        k = c[len("category__"):]
        base = k.rsplit("__s", 1)[0] if "__s" in k and k.rsplit("__s", 1)[1].isdigit() else k
        apes.setdefault(base, []).append(A.ape(df, oof[c].to_numpy(float)))
    apes = {k: np.mean(v, axis=0) for k, v in apes.items()}            # seed-averaged per-item APE for the controls
    res, md = {}, ["# corraudit B2: paired LOCO deltas (a minus b, pp; category-clustered bootstrap over 27 categories; negative = a better)", "",
                   "| a | b | a mean | b mean | d mean [CI] | P(a better) | d median [CI] | d macro [CI] |", "|---|---|---|---|---|---|---|---|"]
    for x, y in PAIRS:
        bb = A.cluster_boot({x: apes[x], y: apes[y]}, df["category"].to_numpy(), a.B, 0, refs=(y,), macro_by=df["category"].to_numpy())
        e = bb[x]
        res[f"{x}__vs__{y}"] = e
        md.append(f"| {x} | {y} | {e['mean']:.1f} | {bb[y]['mean']:.1f} | {A.fmt_d(e, f'd_mean_vs_{y}')} | {e[f'd_mean_vs_{y}'][3]:.2f} | {A.fmt_d(e, f'd_median_vs_{y}')} | "
                  f"{A.fmt_d(e, f'd_macro_vs_{y}')} |")
    md += ["", "Negative-control arms are averaged over their seeds per item before the bootstrap."]
    A.jdump(res, A.OUT / "loco_pairs.json")
    (A.OUT / "loco_pairs.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "loco_pairs.md")


if __name__ == "__main__":
    main()
