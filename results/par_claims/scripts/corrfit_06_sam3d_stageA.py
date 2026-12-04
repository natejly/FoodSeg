"""corrfit claims audit, script 6: Stage A of the SAM 3D feature arm (CORRECTION_REFIT.md sections A and C) re-derived from the committed tables, primary family only,
with the paired delta (all 12 SAM 3D columns minus base) on all rows and on PLATE rows only, for the three repeats of both arms.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_06_sam3d_stageA.py

Inputs (committed): results/corrfit/s3dgt_items.csv, s3dsam_items.csv (stage-1 rerun of the 167 old sam3_lora scenes with GT / SAM masks),
results/sam3d_plated/features/features_{gt,sam}.csv (the S3 features), results/corrfit/s3d/s3d.json (the committed statistics).
Uses the repository's table builder and fold function (eval.corrfit_sam3d.build_table, folds_by_scene, oof) so the folds are the study's; the bootstrap is the local one
(scene clusters, B = 2000, seed 0, same draws as corrfit_fit.Boot).  Decision rule of section A: delta <= -1.0 pp with CI excluding 0 in BOTH arms.
Writes results/par_claims/corrfit_recompute/06_sam3d_stageA.json.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

REPO = K.REPO
sys.path.insert(0, str(REPO / "pipeline" / "eval"))
sys.path.insert(0, str(REPO / "pipeline"))
import corrfit_sam3d as S3  # noqa: E402

R = K.RES
FAM = "frozen_recipe_refit"
out = {"arms": {}}
committed = json.loads((R / "corrfit/s3d/s3d.json").read_text())
for arm, (ic, fc) in {"gt": ("corrfit/s3dgt_items.csv", "sam3d_plated/features/features_gt.csv"), "sam": ("corrfit/s3dsam_items.csv", "sam3d_plated/features/features_sam.csv")}.items():
    df, info = S3.build_table(R / ic, R / fc)
    arm_res = {"info": info, "repeats": {}}
    n_sc = df["scene"].nunique()
    arm_res["dish_counts"] = {d: {"items": int((df["dish"] == d).sum()), "scenes": int(df[df["dish"] == d]["scene"].nunique())} for d in ("plate", "bowl")}
    for rep in S3.REPEATS:
        fold = S3.folds_by_scene(df, rep)
        y_base = S3.oof(df, FAM, "base", fold)
        y_all = S3.oof(df, FAM, "all", fold)
        r = {}
        for scope, msk in (("all", np.ones(len(df), bool)), ("plate", (df["dish"] == "plate").to_numpy()), ("bowl", (df["dish"] == "bowl").to_numpy())):
            sub = df[msk].reset_index(drop=True)
            A = {"base": K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], y_base[msk]), "all": K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], y_all[msk])}
            b = K.cluster_boot(A, sub["scene"], pairs=[("all", "base")], refs=())
            r[scope] = {"n_items": b["n_items"], "n_scenes": b["n_clusters"], "base_mean": b["models"]["base"]["mean"], "all_mean": b["models"]["all"]["mean"], "base_median": b["models"]["base"]["median"], "all_median": b["models"]["all"]["median"],
                        "delta_mean": b["pairs"]["all - base"]["mean"], "delta_mean_ci": b["pairs"]["all - base"]["mean_ci"], "delta_median": b["pairs"]["all - base"]["median"], "delta_median_ci": b["pairs"]["all - base"]["median_ci"]}
        arm_res["repeats"][str(rep)] = r
        c = committed["arms"][arm]["repeats"][str(rep)]["paired_vs_base"][f"{FAM}|all"]["item_mape"]
        r["committed_all_rows"] = {"delta": c["delta"], "lo": c["lo"], "hi": c["hi"]}
        print(f"{arm} repeat {rep}: all rows N {r['all']['n_items']} d {r['all']['delta_mean']:+.2f} {np.round(r['all']['delta_mean_ci'], 2).tolist()} (committed {c['delta']:+.2f} [{c['lo']:+.2f}, {c['hi']:+.2f}]) | "
              f"plates N {r['plate']['n_items']}/{r['plate']['n_scenes']} sc d {r['plate']['delta_mean']:+.2f} {np.round(r['plate']['delta_mean_ci'], 2).tolist()} | bowls N {r['bowl']['n_items']} d {r['bowl']['delta_mean']:+.2f} {np.round(r['bowl']['delta_mean_ci'], 2).tolist()}", flush=True)
    d_all = [arm_res["repeats"][str(rp)]["all"] for rp in S3.REPEATS]
    d_pl = [arm_res["repeats"][str(rp)]["plate"] for rp in S3.REPEATS]
    arm_res["rule_all_rows"] = {"repeat0_delta": d_all[0]["delta_mean"], "repeat0_ci": d_all[0]["delta_mean_ci"], "median_delta": float(np.median([d["delta_mean"] for d in d_all])), "pass": bool(d_all[0]["delta_mean_ci"][1] < 0 and d_all[0]["delta_mean"] <= -1 and np.median([d["delta_mean"] for d in d_all]) <= -1)}
    arm_res["rule_plates_only"] = {"repeat0_delta": d_pl[0]["delta_mean"], "repeat0_ci": d_pl[0]["delta_mean_ci"], "median_delta": float(np.median([d["delta_mean"] for d in d_pl])), "pass": bool(d_pl[0]["delta_mean_ci"][1] < 0 and d_pl[0]["delta_mean"] <= -1 and np.median([d["delta_mean"] for d in d_pl]) <= -1)}
    out["arms"][arm] = arm_res
    print(arm, "rule all rows:", arm_res["rule_all_rows"], "| plates only:", arm_res["rule_plates_only"], flush=True)
out["stage_b_all_rows"] = bool(all(a["rule_all_rows"]["pass"] for a in out["arms"].values()))
out["stage_b_plates_only"] = bool(all(a["rule_plates_only"]["pass"] for a in out["arms"].values()))
p = K.dump(out, "06_sam3d_stageA.json")
print("stage B triggered (all rows):", out["stage_b_all_rows"], "(plates only):", out["stage_b_plates_only"], "| wrote", p)
