"""naming claims audit, script 7: the Madima23 real-food check of docs/NAME_3D.md (lines 276-278) with the independent unit (the MEAL) as bootstrap cluster.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_07_madima_clusters.py

The 20 scenes are 10 real-food meals (Meal10-19) photographed at two camera distances (40 and 60 cm): the 34 scored cells are 17 distinct items, each counted
twice.  The committed numbers (results/name3d/madima/madima_table.md) use the scene as cluster (20 clusters).  This script recomputes the paired
differences of the retrieval arms to the model's own B0 with the meal as cluster (10 clusters) and counts the distinct items.
Reads the local per-item records /home/nate/data/foodseg_main/name3d/score/madima/score_real.json (NOT committed; summary committed as madima_table.md).
Writes naming_recompute/07_madima_clusters.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

d = json.loads((K.N3D_LOCAL / "score/madima/score_real.json").read_text())
rec = d["records"]
out = {"top_keys": list(d.keys()), "rec_keys": {c: list(v.keys())[:8] for c, v in rec.items()}}
gt = rec["gt"]
MODELS = {"q8": "Qwen3-VL-8B", "q4": "Qwen3-VL-4B", "q2": "Qwen3-VL-2B", "q35": "Qwen3.5-2B", "mcpm": "MiniCPM-V 4.6"}
b0 = {m: gt[m]["c4.T0.Cj"] for m in MODELS if m in gt}
n_scenes = len({r[0] for r in b0["q8"]})
meals = {r[0].split("_")[1] for r in b0["q8"]}
items = {(r[0].split("_")[1], r[2]) for r in b0["q8"]}
out["design"] = {"scored_cells": len(b0["q8"]), "scenes": n_scenes, "meals": len(meals), "distinct_items_meal_x_true_name": len(items)}
print("design", out["design"])
res = {}
for m in MODELS:
    if m not in gt:
        continue
    for arm in ("C2.R.k5.K10.T0", "C2.R.k5.K30.T0", "C2.U.k5.K10.T0"):
        if arm not in gt[m]:
            continue
        a, b = gt[m][arm], b0[m]
        x = np.array([ra[6] - rb[6] for ra, rb in zip(a, b)], float)
        sc_scene = [ra[0] for ra in a]
        sc_meal = [ra[0].split("_")[1] for ra in a]
        res[f"{m}:{arm}"] = {"d_price_scene_cluster": K.boot_ci(x, sc_scene), "d_price_meal_cluster": K.boot_ci(x, sc_meal), "price_arm": float(np.mean([r[6] for r in a])),
                             "price_b0": float(np.mean([r[6] for r in b])), "mcnemar_cells": K.mcnemar([r[6] for r in a], [r[6] for r in b])}
        # distinct items: collapse the two distances by taking the item once per (meal, name) using the 40 cm cell
        keep = [i for i, ra in enumerate(a) if ra[0].endswith("_40")]
        xi = x[keep]
        res[f"{m}:{arm}"]["d_price_17_items_40cm_only_meal_cluster"] = K.boot_ci(xi, [sc_meal[i] for i in keep])
        res[f"{m}:{arm}"]["n_items_40cm"] = len(keep)
out["paired_vs_own_B0"] = res
K.dump(out, "07_madima_clusters.json")
for k, v in res.items():
    s, mm = v["d_price_scene_cluster"], v["d_price_meal_cluster"]
    print(f"{k:26s} d price {100*s[0]:+.1f} scene-cluster [{100*s[1]:+.1f},{100*s[2]:+.1f}] | meal-cluster [{100*mm[1]:+.1f},{100*mm[2]:+.1f}] | 17 items (40 cm cells) {100*v['d_price_17_items_40cm_only_meal_cluster'][0]:+.1f} [{100*v['d_price_17_items_40cm_only_meal_cluster'][1]:+.1f},{100*v['d_price_17_items_40cm_only_meal_cluster'][2]:+.1f}]")
