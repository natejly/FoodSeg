"""corrfit claims audit, script 2: recompute the leave-one-family-out table (E.2), H_dual (E.3), labels / permuted controls (E.4) from the committed per-row
out-of-fold corrections, and the same statistics restricted to PLATE rows (owner scope, plates only).

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_02_lofo_E.py

Inputs (committed): results/corrfit_dual/study/lofo_oof_gt.csv (per-row log-corrections of every model, TRAIN+VAL, 26 families),
results/corrfit_dual/dual_gt_items.csv (geometric / true volume, dish), results/corrfit_dual/study/study.json (the committed statistics, for the comparison).
Plate-only = the same out-of-fold predictions restricted to rows whose scene has a plate (the models were trained on plates and bowls).
Writes results/par_claims/corrfit_recompute/02_lofo_E.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

R = K.RES
oof = pd.read_csv(R / "corrfit_dual/study/lofo_oof_gt.csv")
g = pd.read_csv(R / "corrfit_dual/dual_gt_items.csv", low_memory=False)
cols = ["scene", "item_id", "geom_vol_ml", "true_vol_ml", "dish", "kind", "recipe", "split", "dual_path_plane"]
df = oof.merge(g[cols], on=["scene", "item_id"], how="left", validate="one_to_one")
assert len(df) == 1246 and df["geom_vol_ml"].notna().all() and df["split"].isin(["train", "val"]).all()

MODELS = [c for c in oof.columns if c not in ("scene", "item_id", "family") and not c.startswith("perm")]
PERM_BASE = ["blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual"]
SEEDS = (1000, 1001, 1002)
PAIRS = [("blend_dual", "blend_stock"), ("blend_path", "blend_stock"), ("small_gbm_dual:pred", "small_gbm:pred"), ("small_gbm_dual:gt", "small_gbm:gt"), ("small_gbm_dual:none", "small_gbm:none"),
         ("refit_dual", "refit"), ("small_gbm_dual:pred+guard", "small_gbm:pred+guard"), ("refit_dual+guard", "refit+guard"), ("small_gbm:pred+guard", "small_gbm:pred"),
         ("refit+guard", "refit"), ("small_gbm_dual:pred+guard", "small_gbm_dual:pred"), ("refit_dual+guard", "refit_dual"), ("small_gbm:gt", "small_gbm:pred"), ("small_gbm:pred", "small_gbm:none"),
         ("blend_dual", "small_gbm:pred"), ("refit_dual", "small_gbm_dual:pred"), ("blend_dual", "plane_bias"), ("small_gbm_dual:pred", "plane_bias"),
         ("refit_dual", "plane_bias"), ("plane_bias", "bias_global"), ("plane_only", "none"), ("blend_dual", "bias_global")] + [(n, "permavg:" + n) for n in PERM_BASE]


def run(d: pd.DataFrame, label: str) -> dict:
    A = {m: K.ape(d["geom_vol_ml"], d["true_vol_ml"], d[m]) for m in MODELS}
    S = {m: K.signed(d["geom_vol_ml"], d["true_vol_ml"], d[m]) for m in MODELS}
    for n in PERM_BASE:
        A["permavg:" + n] = np.mean([K.ape(d["geom_vol_ml"], d["true_vol_ml"], d[f"perm{s}:{n}"]) for s in SEEDS], axis=0)
    res = K.cluster_boot(A, d["family"], pairs=PAIRS, refs=("none", "bias_global"))
    for m in MODELS:
        res["models"][m]["signed_mean"] = float(S[m].mean())
        res["models"][m]["signed_median"] = float(np.median(S[m]))
    res["label"] = label
    return res


all_rows = run(df, "all rows (plates + bowls), TRAIN+VAL LOFO")
plates = run(df[df["dish"] == "plate"].reset_index(drop=True), "plate rows only")
bowls = run(df[df["dish"] == "bowl"].reset_index(drop=True), "bowl rows only")
out = {"all_rows": all_rows, "plates_only": plates, "bowls_only": bowls}

# ------------------------------------------------ comparison with the committed study.json (all rows)
st = json.loads((R / "corrfit_dual/study/study.json").read_text())["lofo_gt"]
mx = {"models": 0.0, "pairs": 0.0}
for m, e in st["models"].items():
    if m not in all_rows["models"]:
        continue
    for k in ("mean", "median"):
        mx["models"] = max(mx["models"], abs(e[k] - all_rows["models"][m][k]))
        for j in (0, 1):
            mx["models"] = max(mx["models"], abs(e[k + "_ci"][j] - all_rows["models"][m][k + "_ci"][j]))
for p, e in st["pairs"].items():
    if p not in all_rows["pairs"]:
        continue
    for k in ("mean", "median"):
        mx["pairs"] = max(mx["pairs"], abs(e[k] - all_rows["pairs"][p][k]))
        for j in (0, 1):
            mx["pairs"] = max(mx["pairs"], abs(e[k + "_ci"][j] - all_rows["pairs"][p][k + "_ci"][j]))
out["max_abs_diff_vs_committed_study_json"] = mx
out["n_models_compared"] = len([m for m in st["models"] if m in all_rows["models"]])
out["n_pairs_compared"] = len([p for p in st["pairs"] if p in all_rows["pairs"]])

# ------------------------------------------------ share of families made worse (all rows)
fam = df.assign(**{m: K.ape(df["geom_vol_ml"], df["true_vol_ml"], df[m]) for m in MODELS}).groupby("family")[MODELS].mean()
out["share_families_worse_than_none"] = {m: float((fam[m] > fam["none"]).mean()) for m in ("bias_global", "plane_only", "small_gbm:pred", "refit", "refit_dual", "blend_dual")}
out["share_families_worse_than_bias_global"] = {m: float((fam[m] > fam["bias_global"]).mean()) for m in ("refit", "refit_dual", "small_gbm_dual:pred", "small_gbm:pred")}

p = K.dump(out, "02_lofo_E.json")
print("wrote", p)
print("max abs diff vs committed study.json (models, pairs):", mx, "| compared", out["n_models_compared"], "models,", out["n_pairs_compared"], "pairs")


def row(res, m, ref="bias_global"):
    e = res["models"][m]
    pp = res["pairs"].get(f"{m} - {ref}")
    s = f"{m:28s} mean {K.fmt(e)} median {K.fmt(e, 'median')} signed {e['signed_mean']:+.1f}"
    if pp:
        s += f" | d vs {ref} mean {K.fmt_pair(pp)} median {K.fmt_pair(pp, 'median')}"
    return s


for lab, res in (("ALL", all_rows), ("PLATES", plates), ("BOWLS", bowls)):
    print(f"=== {lab}: N items {res['n_items']}, clusters {res['n_clusters']}")
    for m in ("none", "bias_global", "plane_only", "plane_bias", "carve_bias", "small_gbm:gt", "small_gbm:pred", "small_gbm:none", "refit", "blend_dual", "small_gbm_dual:pred", "refit_dual", "refit_dual+guard"):
        print(row(res, m))
    print("  pairs:")
    for pr in ("blend_dual - blend_stock", "refit_dual - refit", "small_gbm_dual:pred - small_gbm:pred", "small_gbm_dual:gt - small_gbm:gt", "small_gbm_dual:none - small_gbm:none", "small_gbm:gt - small_gbm:pred",
               "blend_dual - plane_bias", "small_gbm_dual:pred - plane_bias", "refit_dual - plane_bias", "blend_dual - permavg:blend_dual", "small_gbm:pred - permavg:small_gbm:pred",
               "small_gbm_dual:pred - permavg:small_gbm_dual:pred", "refit - permavg:refit", "refit_dual - permavg:refit_dual", "refit+guard - refit", "refit_dual+guard - refit_dual", "plane_bias - bias_global"):
        e = res["pairs"].get(pr)
        if e:
            print(f"   {pr:55s} mean {K.fmt_pair(e)} median {K.fmt_pair(e, 'median')} worse {100 * e['share_clusters_worse']:.0f}%")
print("share of families worse than none:", out["share_families_worse_than_none"])
print("share of families worse than bias_global:", out["share_families_worse_than_bias_global"])
