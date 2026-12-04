"""corrfit claims audit, script 7: small checks of statements of the audit document and of CORRECTION_REFIT.md that need only the committed item tables.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_07_misc_checks.py

(a) DEV-40 reuses the nightgen categories (audit section 2): count DEV-40 items whose name is a nightgen TRAIN / VAL / held-out category.
(b) the pipeline's own dish-fit flag s_ds_rev on the bowl scenes (audit section 1: "flags only 92 of 269 bowl scenes").
(c) held-out composition (audit section 2): item share by family and effective number of families.
(d) elongated stratum of the held-out set: which meshes / dishes.
(e) the 22 near-replicate Quickbread items: coefficient of variation of the true volume.
Writes results/par_claims/corrfit_recompute/07_misc_checks.json.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

R = K.RES
it = pd.read_csv(R / "corrfit/main_items.csv", low_memory=False)
dev = pd.read_csv(R / "corrfit/dev_items.csv", low_memory=False)
test = pd.read_csv(R / "corrfit/test_items.csv", low_memory=False)
out = {}

cat_split = it.groupby("category")["split"].first().to_dict()
nm = lambda s: str(s).strip().lower().replace(" ", "_")  # noqa: E731
cat_split_n = {nm(k): v for k, v in cat_split.items()}
fam_split_n = {nm(f): s for f, s in it.groupby("family")["split"].first().items()}
res = {}
for tag, d in (("DEV40", dev), ("TEST29", test)):
    sp = d["category"].map(lambda c: cat_split_n.get(nm(c), "not in nightgen"))
    byname = d["name"].map(lambda c: cat_split_n.get(nm(c), "not in nightgen"))
    res[tag] = {"n_items": int(len(d)), "by_category_column": sp.value_counts().to_dict(), "by_name_column": byname.value_counts().to_dict(), "n_distinct_names": int(d["name"].nunique())}
out["a_dev_overlap_with_nightgen"] = res
print("(a)", res)

# nightgen category split lookup, by item name used in the DEV scenes
names = sorted(set(map(nm, dev["name"])))
print("   DEV names not found among nightgen categories:", [n for n in names if n not in cat_split_n][:30])

# (a2) split integrity of the nightgen table (audit section 2): shared values between the splits, scene split == mesh split
dis = {}
for col in ("category", "family", "mesh", "name", "scene"):
    sets = {s: set(it[it["split"] == s][col].astype(str)) for s in ("train", "val", "test")}
    dis[col] = {f"{a}&{b}": len(sets[a] & sets[b]) for a, b in (("train", "val"), ("train", "test"), ("val", "test"))}
dis["rows_scene_split_equals_mesh_split"] = int((it["split"] == it["mesh_split"]).sum())
dis["n_rows"] = int(len(it))
out["a2_split_disjointness_shared_values"] = dis
print("(a2)", dis)

# (b) s_ds_rev on bowl scenes
sc = it.drop_duplicates("scene")
for col in ("f_s_ds_rev", "f_s_ds_ok", "f_s_ds_fallback"):
    if col in sc.columns:
        b = sc[sc["dish"] == "bowl"][col].astype(float)
        out[f"b_{col}_bowl_scenes"] = {"n_bowl_scenes": int(len(b)), "n_flagged_1": int((b > 0.5).sum())}
        print("(b)", col, out[f"b_{col}_bowl_scenes"], "| plate scenes flagged:", int((sc[sc["dish"] == "plate"][col].astype(float) > 0.5).sum()))

# (c) held-out composition
ho = it[it["split"] == "test"]
sh = ho.groupby("family").size() / len(ho)
out["c_heldout_family_share"] = sh.to_dict()
out["c_effective_families"] = float(1 / (sh ** 2).sum())
shc = ho.groupby("category").size() / len(ho)
out["c_effective_categories"] = float(1 / (shc ** 2).sum())
out["c_heldout_meshes"] = ho.groupby(["family", "category", "mesh"]).size().rename("n").reset_index().to_dict("records")
print("(c) held-out family shares", {k: round(v, 3) for k, v in sh.items()}, "effective families", round(out["c_effective_families"], 2), "effective categories", round(out["c_effective_categories"], 2))
hp = ho[ho["dish"] == "plate"]
shp = hp.groupby("family").size() / len(hp)
out["c_effective_families_plates"] = float(1 / (shp ** 2).sum())
out["c_heldout_family_share_plates"] = shp.to_dict()
print("    plates only: shares", {k: round(v, 3) for k, v in shp.items()}, "effective families", round(out["c_effective_families_plates"], 2))

# (d) elongated
el = it[it["kind"] == "elongated"]
out["d_elongated_by_split_dish"] = el.groupby(["split", "dish", "category"]).size().rename("n").reset_index().to_dict("records")
print("(d) elongated items by split / dish / category:")
print(el.groupby(["split", "dish", "category"]).size())
hel = ho[ho["kind"] == "elongated"]
out["d_heldout_elongated"] = {"n_items": int(len(hel)), "n_scenes": int(hel["scene"].nunique()), "meshes": sorted(hel["mesh"].unique().tolist()), "dishes": hel["dish"].value_counts().to_dict(), "share_of_heldout": float(len(hel) / len(ho))}
print("    held-out elongated:", out["d_heldout_elongated"])

# (e) near-replicates
q = ho[ho["kind"] == "elongated"]["true_vol_ml"]
out["e_quickbread_true_vol_cv"] = float(q.std(ddof=1) / q.mean())
print("(e) Quickbread true-volume CV:", round(out["e_quickbread_true_vol_cv"], 3))
p = K.dump(out, "07_misc_checks.json")
print("wrote", p)
