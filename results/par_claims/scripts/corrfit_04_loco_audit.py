"""corrfit claims audit, script 4: recompute the audit's leave-one-category-out table (CORRECTION_REFIT_AUDIT.md section 4, audit box of CORRECTION_REFIT.md)
from the committed out-of-fold corrections results/corrfit_audit/loco_oof.csv, and the same statistics on PLATE rows only.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_04_loco_audit.py

Bootstrap: category-clustered (27), family-clustered (26), B = 2000, seed 0, draws shared by all arms (as the audit).  Plate-only = the same out-of-fold predictions
restricted to rows whose container is a plate (models were trained on plates and bowls).  Compared with results/corrfit_audit/loco.json.
Writes results/par_claims/corrfit_recompute/04_loco_audit.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

R = K.RES
oof = pd.read_csv(R / "corrfit_audit/loco_oof.csv")
it = pd.read_csv(R / "corrfit/main_items.csv", low_memory=False)[["scene", "item_id", "geom_vol_ml", "true_vol_ml"]]
df = oof.merge(it, on=["scene", "item_id"], how="left", validate="one_to_one")
assert len(df) == 1246 and df["geom_vol_ml"].notna().all()
ARMS = ["none", "bias_global", "bias_kind", "bias_dish", "two_param", "small_ridge", "small_gbm", "frozen_recipe_refit", "frozen_old", "small_gbm_nometa", "refit_noname", "refit_nomaskq", "refit_safe", "refit_scalefree"]
PAIRS = [("frozen_recipe_refit", "small_gbm"), ("frozen_recipe_refit", "bias_global"), ("small_gbm_nometa", "bias_global"), ("small_gbm", "small_gbm_nometa"), ("small_gbm", "bias_kind"),
         ("frozen_recipe_refit__perm_global", "frozen_recipe_refit"), ("small_gbm__perm_global", "small_gbm"), ("small_gbm__perm_global", "bias_global"), ("frozen_recipe_refit__perm_global", "bias_global"),
         ("frozen_recipe_refit__perm_scene", "frozen_recipe_refit"), ("small_gbm__perm_scene", "small_gbm"), ("frozen_recipe_refit__xshuffle", "frozen_recipe_refit"), ("small_gbm__xshuffle", "small_gbm")]


def build(d: pd.DataFrame):
    A = {m: K.ape(d["geom_vol_ml"], d["true_vol_ml"], d["category__" + m]) for m in ARMS}
    for base in ("two_param", "small_gbm", "frozen_recipe_refit"):
        for ctl in ("perm_global", "perm_scene", "xshuffle"):
            A[f"{base}__{ctl}"] = np.mean([K.ape(d["geom_vol_ml"], d["true_vol_ml"], d[f"category__{base}__{ctl}__s{s}"]) for s in (0, 1, 2)], axis=0)
    S = {m: float(K.signed(d["geom_vol_ml"], d["true_vol_ml"], d["category__" + m]).mean()) for m in ARMS}
    return A, S


out = {}
for label, d in (("all_rows", df), ("plates_only", df[df["dish"] == "plate"].reset_index(drop=True)), ("bowls_only", df[df["dish"] == "bowl"].reset_index(drop=True))):
    A, S = build(d)
    res = {}
    for cl in ("category", "fam"):
        res[cl] = K.cluster_boot(A, d[cl], pairs=PAIRS, refs=("none", "bias_global"))
        for m in ARMS:
            res[cl]["models"][m]["signed_mean"] = S[m]
    # categories made worse than no correction (per-category mean APE of the arm above the one of 'none')
    cat = pd.DataFrame({m: A[m] for m in ARMS}).groupby(d["category"].to_numpy()).mean()
    n_items = d.groupby("category").size()
    res["categories_worse_than_none"] = {m: {"n": int((cat[m] > cat["none"]).sum()), "of": int(len(cat)), "items_in_those": int(n_items[cat[m] > cat["none"]].sum())} for m in ("bias_global", "small_gbm", "frozen_recipe_refit", "frozen_old")}
    # kind strata (elongated), category-clustered, paired vs none and vs bias_global
    st = {}
    for kd in sorted(d["kind"].unique()):
        sub = d[d["kind"] == kd].reset_index(drop=True)
        if sub["category"].nunique() < 2:
            continue
        As, _ = build(sub)
        b = K.cluster_boot({m: As[m] for m in ("none", "bias_global", "small_gbm", "frozen_recipe_refit")}, sub["category"], refs=("none", "bias_global"))
        st[kd] = {"n_items": int(len(sub)), "n_categories": int(sub["category"].nunique()), "refit_vs_none": b["pairs"]["frozen_recipe_refit - none"], "refit_vs_bias_global": b["pairs"]["frozen_recipe_refit - bias_global"],
                  "small_gbm_vs_none": b["pairs"]["small_gbm - none"], "none_mean": b["models"]["none"]["mean"], "refit_mean": b["models"]["frozen_recipe_refit"]["mean"]}
    res["kind_strata"] = st
    out[label] = res

# --------------------------------------------------- comparison with the committed loco.json (all rows)
js = json.loads((R / "corrfit_audit/loco.json").read_text())["category"]["boot"]["category"]
mx = 0.0
cmp_n = 0
for m in ARMS:
    if m not in js:
        continue
    e = js[m]
    mine = out["all_rows"]["category"]["models"][m]
    for k in ("mean", "median"):
        mx = max(mx, abs(e[k] - mine[k]), abs(e[k + "_ci"][0] - mine[k + "_ci"][0]), abs(e[k + "_ci"][1] - mine[k + "_ci"][1]))
    cmp_n += 1
    for ref in ("none", "bias_global"):
        for s in ("mean", "median"):
            key = f"d_{s}_vs_{ref}"
            pp = out["all_rows"]["category"]["pairs"].get(f"{m} - {ref}")
            if key in e and pp:
                mx = max(mx, abs(e[key][0] - pp[s]), abs(e[key][1] - pp[s + "_ci"][0]), abs(e[key][2] - pp[s + "_ci"][1]))
out["max_abs_diff_vs_committed_loco_json"] = mx
out["n_arms_compared"] = cmp_n
p = K.dump(out, "04_loco_audit.json")
print("wrote", p, "| max abs diff vs committed loco.json:", mx, "over", cmp_n, "arms")

for label in ("all_rows", "plates_only", "bowls_only"):
    res = out[label]
    r = res["category"]
    print(f"=== LOCO {label}: N {r['n_items']}, categories {r['n_clusters']}")
    for m in ("none", "bias_global", "bias_kind", "small_gbm", "small_gbm_nometa", "frozen_recipe_refit", "frozen_old"):
        e = r["models"][m]
        s = f"  {m:22s} mean {K.fmt(e)} median {K.fmt(e, 'median')} signed {e['signed_mean']:+.1f}"
        for ref in ("none", "bias_global"):
            pp = r["pairs"].get(f"{m} - {ref}")
            if pp:
                s += f" | d vs {ref}: {K.fmt_pair(pp, 'mean', 1)} / med {K.fmt_pair(pp, 'median', 1)}"
        print(s)
    for pr in ("frozen_recipe_refit - small_gbm", "small_gbm - small_gbm_nometa", "small_gbm_nometa - bias_global", "small_gbm__perm_global - small_gbm", "frozen_recipe_refit__perm_global - frozen_recipe_refit", "frozen_recipe_refit__perm_scene - frozen_recipe_refit"):
        pp = r["pairs"].get(pr)
        if pp:
            print(f"   pair {pr:58s} mean {K.fmt_pair(pp, 'mean', 1)} median {K.fmt_pair(pp, 'median', 1)}")
    print("   categories worse than none:", res["categories_worse_than_none"])
    el = res["kind_strata"].get("elongated")
    if el:
        print("   elongated:", {k: (v if not isinstance(v, dict) else K.fmt_pair(v, 'mean', 1)) for k, v in el.items()})
    rf = res["fam"]
    for m in ("small_gbm", "frozen_recipe_refit"):
        pp = rf["pairs"].get(f"{m} - bias_global")
        print(f"   family-clustered ({rf['n_clusters']}) {m} vs bias_global: {K.fmt_pair(pp, 'mean', 1)} median {K.fmt_pair(pp, 'median', 1)}")
