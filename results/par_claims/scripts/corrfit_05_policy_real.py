"""corrfit claims audit, script 5: the real-scan cells (F.3) and the policy x sensor table (F.4) recomputed from the committed rows, plus the plate-only versions.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_05_policy_real.py

Inputs (committed): results/corrfit_real/real_cells.csv, results/corrfit_policy/sensor_*_items.csv (per-item stock / forced-carve / plane-closing volumes of the six tdsim
sensor arms), results/corrfit_policy/scenes_dev.txt, results/corrfit_dual/dual_gt_items.csv (nightgen TRAIN+VAL fit table of the global bias and of small_gbm without labels,
fitted with the repository's own eval.corrfit_dual_fit code), results/corrfit_policy/policy.json (the committed statistics).
Plate-only = rows whose container is a plate (real scans: only scan 20261017_212836 is on a plate; 20261017_213105 is a paper towel).
Writes results/par_claims/corrfit_recompute/05_policy_real.json.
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
import corrfit_dual_fit as D  # noqa: E402
import corrfit_dual_study as S  # noqa: E402

R = K.RES
out = {}

# ============================================================ F.3 real cells
rc = pd.read_csv(R / "corrfit_real/real_cells.csv")
b = float(pd.read_csv(R / "corrfit/main_items.csv", low_memory=False).query("split in ['train','val']")["y"].median())
allf = rc[rc["n"].astype(str) == "all"].copy()
allf["scan"] = allf["scan"].astype(str)
allf["bias_ml"] = allf["stock_ml"] * np.exp(b)
allf["bias_err_pct"] = 100 * (allf["bias_ml"] / allf["truth_ml"] - 1)
allf["tau2_ml"] = np.where(allf["sigma_mm"] <= 2.0, allf["carve_ml"], allf["plane_ml"])
allf["tau2_err_pct"] = 100 * (allf["tau2_ml"] / allf["truth_ml"] - 1)
pol = ["stock_err_pct", "carve_err_pct", "plane_err_pct", "bias_err_pct", "tau2_err_pct"]


def summ(d):
    return {p: {"median_abs": float(d[p].abs().median()), "mean_signed": float(d[p].mean()), "mean_abs": float(d[p].abs().mean()), "errors": [round(float(x), 2) for x in d[p]]} for p in pol}


real = {"b_global_bias_logratio": b, "volume_factor": float(np.exp(b)), "n_cells_all": int(len(allf)),
        "sigma_geomean_mm": float(np.sqrt(allf.drop_duplicates("scan")["sigma_mm"].prod())), "sigma_by_scan_mm": allf.drop_duplicates("scan").set_index("scan")["sigma_mm"].to_dict(),
        "all_cells": summ(allf), "plate_scan_only": summ(allf[allf["scan"] == "20261017_212836"]), "towel_scan_only": summ(allf[allf["scan"] == "20261017_213105"])}
# the n=48 frame subsets (4 phases each): per scan, median abs error of stock vs plane over the 8 cells of that scan
sub = rc[rc["n"].astype(str) == "48"]
real["n48_per_scan"] = {sc: {"cells": int(len(g)), "stock_median_abs": float(g["stock_err_pct"].abs().median()), "plane_median_abs": float(g["plane_err_pct"].abs().median()),
                               "stock_mean_signed": float(g["stock_err_pct"].mean()), "plane_mean_signed": float(g["plane_err_pct"].mean())} for sc, g in sub.groupby(sub["scan"].astype(str))}
real["gate_branch_all"] = {sc: sorted(set(g["gate_used"].astype(str))) for sc, g in allf.groupby("scan")}
real["truth_ml"] = sorted(set(map(float, allf["truth_ml"])))
out["F3_real"] = real
print("== F.3 real cells (all frames), b =", round(b, 4), "factor", round(float(np.exp(b)), 3))
for k in ("all_cells", "plate_scan_only", "towel_scan_only"):
    print(f"  {k}:", {p: (round(v['median_abs'], 1), round(v['mean_signed'], 1), v['errors']) for p, v in real[k].items()})
print("  n48 per scan:", {k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in real["n48_per_scan"].items()})

# ============================================================ F.4 policy x sensor table
fit = S.trval(S.load(R / "corrfit_dual/dual_gt_items.csv"))
dev = set((R / "corrfit_policy/scenes_dev.txt").read_text().split())
SENS = {"iphone_v2": "sensor_lidar_items.csv", "lidar_v3_plate": "sensor_v3p_items.csv", "v3b_low": "sensor_v3b_low_items.csv", "v3b_nom": "sensor_v3b_nom_items.csv", "v3b_high": "sensor_v3b_high_items.csv", "noise_free": "sensor_lidclean_items.csv"}
POL = ["stock", "carve", "plane", "bias", "small_gbm_nolabel", "gate_tau"]
TAU = 2.0


def policy_yhats(df):
    stock = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0))
    lc = np.where(np.isfinite(df["f_dual_log_vc"].to_numpy(float)), df["f_dual_log_vc"].to_numpy(float), stock)
    lp = np.where(np.isfinite(df["f_dual_log_vp"].to_numpy(float)), df["f_dual_log_vp"].to_numpy(float), stock)
    use_carve = (df["dual_path_plane"].to_numpy(float) < 0.5) & (df["dual_sigma_mm"].to_numpy(float) <= TAU)
    y = {"stock": np.zeros(len(df)), "carve": lc - stock, "plane": lp - stock, "gate_tau": np.where(use_carve, lc, lp) - stock}
    y["bias"] = D.fit_predict("bias_global", fit, df)
    y["small_gbm_nolabel"] = D.fit_predict("small_gbm:none", fit, df)
    return y


tab = {}
rows_by_sensor = {}
for sname, f in SENS.items():
    df = S.load(R / "corrfit_policy" / f)
    yh = policy_yhats(df)
    rows_by_sensor[sname] = (df, yh)
js = json.loads((R / "corrfit_policy/policy.json").read_text())
mx = 0.0
for split in ("dev", "test"):
    for scope in ("all", "plate"):
        key = f"{split}_{scope}"
        tab[key] = {}
        for sname, (df, yh) in rows_by_sensor.items():
            m = df["scene"].isin(dev).to_numpy() if split == "dev" else ~df["scene"].isin(dev).to_numpy()
            if scope == "plate":
                m = m & (df["dish"].to_numpy() == "plate")
            sub = df[m].reset_index(drop=True)
            A = {p: K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], yh[p][m]) for p in POL}
            res = K.cluster_boot(A, sub["scene"], pairs=[(p, "stock") for p in POL if p != "stock"], refs=())
            for p in POL:
                res["models"][p]["signed_median"] = float(np.median(K.signed(sub["geom_vol_ml"], sub["true_vol_ml"], yh[p][m])))
                res["models"][p]["signed_mean"] = float(K.signed(sub["geom_vol_ml"], sub["true_vol_ml"], yh[p][m]).mean())
            tab[key][sname] = res
            if scope == "all":
                st = js["sensors"][sname][split]
                for p in POL:
                    for s_ in ("mean", "median"):
                        mx = max(mx, abs(st["models"][p][s_] - res["models"][p][s_]), abs(st["models"][p][s_ + "_ci"][0] - res["models"][p][s_ + "_ci"][0]), abs(st["models"][p][s_ + "_ci"][1] - res["models"][p][s_ + "_ci"][1]))
out["F4_tables"] = tab
out["F4_max_abs_diff_vs_committed_policy_json_all_rows"] = mx
print("== F.4: max abs diff vs committed policy.json (all rows, DEV and TEST):", mx)


def worst_case(key):
    return {p: max(tab[key][s]["models"][p]["median"] for s in SENS) for p in POL}


out["F4_worst_case_median"] = {k: worst_case(k) for k in tab}
for k in tab:
    print(f"  worst-case median {k}: n_items per sensor {tab[k]['iphone_v2']['n_items']}, scenes {tab[k]['iphone_v2']['n_clusters']}:", {p: round(v, 1) for p, v in worst_case(k).items()})
print("  DEV medians by sensor (all rows):")
for p in POL:
    print("   ", p.ljust(18), [round(tab["dev_all"][s]["models"][p]["median"], 1) for s in SENS])
print("  DEV medians by sensor (PLATE rows):")
for p in POL:
    print("   ", p.ljust(18), [round(tab["dev_plate"][s]["models"][p]["median"], 1) for s in SENS])
print("  DEV mean paired delta vs stock, PLATE rows [scene CI]:")
for p in POL[1:]:
    print("   ", p.ljust(18), [K.fmt_pair(tab["dev_plate"][s]["pairs"][f"{p} - stock"], "mean", 1) for s in SENS])
print("  DEV mean paired delta vs stock, all rows [scene CI]:")
for p in POL[1:]:
    print("   ", p.ljust(18), [K.fmt_pair(tab["dev_all"][s]["pairs"][f"{p} - stock"], "mean", 1) for s in SENS])
print("  signed median stock, DEV all:", [round(tab["dev_all"][s]["models"]["stock"]["signed_median"], 1) for s in SENS], "| plates:", [round(tab["dev_plate"][s]["models"]["stock"]["signed_median"], 1) for s in SENS])

# sensor match rule (median per-scene sigma of the DEV scenes vs the real sigma)
sig = {s: np.nanmedian(rows_by_sensor[s][0][rows_by_sensor[s][0]["scene"].isin(dev)].drop_duplicates("scene")["dual_sigma_mm"].to_numpy(float)) for s in SENS}
sigp = {s: np.nanmedian(rows_by_sensor[s][0][rows_by_sensor[s][0]["scene"].isin(dev) & (rows_by_sensor[s][0]["dish"] == "plate")].drop_duplicates("scene")["dual_sigma_mm"].to_numpy(float)) for s in SENS}
rs = real["sigma_geomean_mm"]
out["F4_sensor_match"] = {"real_sigma": rs, "dev_median_sigma": sig, "abs_log_ratio": {s: float(abs(np.log(sig[s] / rs))) for s in SENS}, "dev_plate_median_sigma": sigp, "abs_log_ratio_plate": {s: float(abs(np.log(sigp[s] / rs))) for s in SENS}}
print("  sensor match (all DEV scenes):", {s: round(v, 2) for s, v in out["F4_sensor_match"]["abs_log_ratio"].items()})
print("  sensor match (DEV plate scenes):", {s: round(v, 2) for s, v in out["F4_sensor_match"]["abs_log_ratio_plate"].items()})

p = K.dump(out, "05_policy_real.json")
print("wrote", p)
