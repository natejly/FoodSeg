"""corrfit claims audit, script 1: counts (B.1), mean y by split (B.3), estimator table (D.3, E.1), tau grid (F.2), SAM miss rate (E.6).

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_01_counts_estimators.py

Reads only committed files of results/corrfit and results/corrfit_dual.  Writes results/par_claims/corrfit_recompute/01_counts_estimators.json.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

R = K.RES
out = {}

# ---------------------------------------------------------------- B.1 counts, plates / bowls
it = pd.read_csv(R / "corrfit/main_items.csv", low_memory=False)
sc = pd.read_csv(R / "corrfit/main_scenes.csv")
c = {}
c["scenes_total"], c["items_total"], c["scenes_status_ok"] = int(len(sc)), int(len(it)), int((sc["status"] == "ok").sum())
c["errors"] = int(sc["error"].notna().sum())
for s in ("train", "val", "test"):
    d = it[it["split"] == s]
    c[s] = {"items": int(len(d)), "scenes": int(d["scene"].nunique()), "categories": int(d["category"].nunique()), "families": int(d["family"].nunique())}
    for dish in ("plate", "bowl"):
        dd = d[d["dish"] == dish]
        c[s][dish] = {"items": int(len(dd)), "scenes": int(dd["scene"].nunique()), "categories": int(dd["category"].nunique())}
c["recipe_scenes"] = {r: int(g["scene"].nunique()) for r, g in it.groupby("recipe")}
c["plate_scenes_total"] = int(it[it["dish"] == "plate"]["scene"].nunique())
c["bowl_scenes_total"] = int(it[it["dish"] == "bowl"]["scene"].nunique())
ho = it[it["split"] == "test"].copy()
ho["ape"] = 100 * np.abs(ho["geom_vol_ml"] / ho["true_vol_ml"] - 1)
ho["sgn"] = 100 * (ho["geom_vol_ml"] / ho["true_vol_ml"] - 1)
c["heldout_none"] = {"all": {"n": int(len(ho)), "mean_ape": float(ho.ape.mean()), "median_ape": float(ho.ape.median()), "signed_mean": float(ho.sgn.mean())}}
for dish in ("plate", "bowl"):
    d = ho[ho["dish"] == dish]
    c["heldout_none"][dish] = {"n": int(len(d)), "scenes": int(d["scene"].nunique()), "mean_ape": float(d.ape.mean()), "median_ape": float(d.ape.median()), "signed_mean": float(d.sgn.mean())}
c["mean_y"] = {f"{s}_{r}": float(g["y"].mean()) for (r, s), g in it.groupby(["recipe", "split"])}
tv = it[it["split"].isin(["train", "val"])]
c["median_y_trainval"] = float(tv["y"].median())
c["median_y_train"] = float(it[it["split"] == "train"]["y"].median())
out["B1"] = c

# ---------------------------------------------------------------- E.1 / D.3 estimators
def est_table(d: pd.DataFrame) -> dict:
    t = d["true_vol_ml"].to_numpy(float)
    ests = {"stock": d["geom_vol_ml"].to_numpy(float), "carve": d["dual_v_carve"].to_numpy(float), "plane": d["dual_v_plane"].to_numpy(float)}
    r = {"n_items": int(len(d)), "n_scenes": int(d["scene"].nunique())}
    for k, v in ests.items():
        e = v / t - 1
        r[k] = {"signed_mean": float(100 * e.mean()), "mean_ape": float(100 * np.abs(e).mean()), "median_ape": float(100 * np.median(np.abs(e))), "signed_median": float(100 * np.median(e))}
    return r


def est_block(d: pd.DataFrame) -> dict:
    pp = d["dual_path_plane"].to_numpy(float) > 0.5
    return {"all": est_table(d), "stock_path_carve": est_table(d[~pp]), "stock_path_plane": est_table(d[pp])}


g = pd.read_csv(R / "corrfit_dual/dual_gt_items.csv", low_memory=False)
gtv = g[g["split"].isin(["train", "val"])].reset_index(drop=True)
out["E1_nightgen_trainval"] = {"all_dishes": est_block(gtv), "plates_only": est_block(gtv[gtv["dish"] == "plate"]), "bowls_only": est_block(gtv[gtv["dish"] == "bowl"])}
out["E1_nightgen_trainval"]["share_items_carve_path"] = float((gtv["dual_path_plane"] < 0.5).mean())
out["E1_nightgen_trainval"]["share_items_carve_path_plates"] = float((gtv[gtv["dish"] == "plate"]["dual_path_plane"] < 0.5).mean())
out["E1_nightgen_trainval"]["plane_path_scenes"] = int(gtv[gtv["dual_path_plane"] > 0.5]["scene"].nunique())

dv = pd.read_csv(R / "corrfit_dual/dual_dev_items.csv", low_memory=False)
out["E1_dev40"] = {"all_dishes": est_block(dv), "plates_only": est_block(dv[dv["dish"] == "plate"]), "bowls_only": est_block(dv[dv["dish"] == "bowl"])}
dsc = pd.read_csv(R / "corrfit_dual/dual_dev_scenes.csv")
v = {}
pp = dv["dual_path_plane"].to_numpy(float) > 0.5
rel = lambda a, b: np.abs(a / b - 1)  # noqa: E731
v["gate_on_items"], v["gate_off_items"] = int((~pp).sum()), int(pp.sum())
v["gate_on_scenes"], v["gate_off_scenes"] = int(dv[~pp]["scene"].nunique()), int(dv[pp]["scene"].nunique())
v["carve_vs_stock_gate_on_max_rel"] = float(rel(dv["dual_v_carve"][~pp].to_numpy(float), dv["geom_vol_ml"][~pp].to_numpy(float)).max())
v["plane_vs_stock_gate_off_max_rel"] = float(rel(dv["dual_v_plane"][pp].to_numpy(float), dv["geom_vol_ml"][pp].to_numpy(float)).max())
sig = dv[pp].groupby("scene")["dual_sigma_mm"].first()
v["gate_off_sigma_mm_min_max"] = [float(sig.min()), float(sig.max())]
sig_on = dv[~pp].groupby("scene")["dual_sigma_mm"].first()
v["gate_on_sigma_mm_min_max"] = [float(sig_on.min()), float(sig_on.max())]
v["gate_off_reasons"] = sorted(set(dv[pp]["dual_gate_why"].astype(str).str.replace(r"[0-9.]+", "#", regex=True)))
v["gate_on_reasons"] = sorted(set(dv[~pp]["dual_gate_why"].astype(str).str.replace(r"[0-9.]+", "#", regex=True)))[:5]
out["D3_dev40_verification"] = v

# ---------------------------------------------------------------- F.2 tau grid on nightgen TRAIN
tr = g[g["split"] == "train"].reset_index(drop=True)
grid = {}
for tau in range(1, 13):
    carve = (tr["dual_path_plane"].to_numpy(float) < 0.5) & (tr["dual_sigma_mm"].to_numpy(float) <= tau)
    vol = np.where(carve, tr["dual_v_carve"].to_numpy(float), tr["dual_v_plane"].to_numpy(float))
    a = 100 * np.abs(vol / tr["true_vol_ml"].to_numpy(float) - 1)
    grid[tau] = {"mean_ape": float(a.mean()), "median_ape": float(np.median(a)), "share_carve": float(carve.mean())}
out["F2_tau_grid_train"] = {"n_items": int(len(tr)), "grid": grid, "argmin_mean": int(min(grid, key=lambda t: grid[t]["mean_ape"]))}
trp = tr[tr["dish"] == "plate"].reset_index(drop=True)
gp = {}
for tau in range(1, 13):
    carve = (trp["dual_path_plane"].to_numpy(float) < 0.5) & (trp["dual_sigma_mm"].to_numpy(float) <= tau)
    vol = np.where(carve, trp["dual_v_carve"].to_numpy(float), trp["dual_v_plane"].to_numpy(float))
    a = 100 * np.abs(vol / trp["true_vol_ml"].to_numpy(float) - 1)
    gp[tau] = {"mean_ape": float(a.mean()), "median_ape": float(np.median(a))}
out["F2_tau_grid_train_plates"] = {"n_items": int(len(trp)), "grid": gp, "argmin_mean": int(min(gp, key=lambda t: gp[t]["mean_ape"]))}

# ---------------------------------------------------------------- F.3 percentile of the real scans' gate statistic among nightgen TRAIN+VAL scenes
sg = gtv.drop_duplicates("scene")["dual_sigma_mm"].to_numpy(float)
out["F3_real_sigma_percentile_nightgen_trainval"] = {"n_scenes": int(len(sg)), "p10_p50_p90": [float(np.percentile(sg, q)) for q in (10, 50, 90)], "share_gt_12mm": float((sg > 12).mean()),
                                                      "pct_rank_of_2.297mm": float(100 * (sg < 2.297).mean()), "pct_rank_of_4.490mm": float(100 * (sg < 4.490).mean())}
print("F3 sigma percentile:", out["F3_real_sigma_percentile_nightgen_trainval"])

# ---------------------------------------------------------------- E.6 SAM replay: misses / orphans
ss = pd.read_csv(R / "corrfit_dual/dual_sam_scenes.csv")
q = ss[ss["split"].isin(["train", "val"])]
out["E6_sam_replay"] = {"scenes": int(len(ss)), "trainval_unmatched_gt": int(q["n_unmatched"].sum()), "trainval_gt_scored": int(q["n_gt_scored"].sum()),
                        "all_unmatched_gt": int(ss["n_unmatched"].sum()), "all_gt_scored": int(ss["n_gt_scored"].sum()), "all_orphans": int(ss["n_orphans"].sum()),
                        "plate_scenes_unmatched": int(ss[ss["dish"] == "plate"]["n_unmatched"].sum())}
sm = pd.read_csv(R / "corrfit_dual/dual_sam_items.csv", low_memory=False)
out["E6_sam_replay"]["items_rows"], out["E6_sam_replay"]["scored_rows"] = int(len(sm)), int(sm["scored"].astype(str).isin(["True", "1", "1.0"]).sum())

p = K.dump(out, "01_counts_estimators.json")
print("wrote", p)
for k in ("B1", "E1_nightgen_trainval", "E1_dev40", "D3_dev40_verification", "E6_sam_replay"):
    print("=====", k)
    print(out[k] if k not in ("E1_nightgen_trainval", "E1_dev40") else {kk: out[k][kk]["all"] if isinstance(out[k][kk], dict) and "all" in out[k][kk] else out[k][kk] for kk in out[k]})
print("===== F2 tau grid TRAIN", {t: (round(v["mean_ape"], 2), round(v["median_ape"], 2)) for t, v in grid.items()}, "argmin", out["F2_tau_grid_train"]["argmin_mean"])
print("===== F2 tau grid TRAIN plates", {t: (round(v["mean_ape"], 2), round(v["median_ape"], 2)) for t, v in gp.items()}, "argmin", out["F2_tau_grid_train_plates"]["argmin_mean"])
