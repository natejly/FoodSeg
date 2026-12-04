"""PAR/claims lowring audit, script 04: recompute the oracle-ceiling table, the gap-to-ceiling table, the coverage table, the exported-pose table and the T2
shared-frame reproduction numbers of docs/LOW_RING.md (1.2, 1.4, 1.9 'what failed') from the per-item / per-scan files the study produced.

INPUT STATUS: these files are NOT committed.  They sit in the MAIN session's scratch /home/nate/data/foodseg_main/lowring/{oracle,cov,gtcheck,repro}
(the document names the directory: 'STATUS.md' and section 1.9).  Only results/lowring/dev/items.csv (committed) is used for the volume side.
Read-only; writes results/par_claims/lowring_recompute/04_oracle_cov_gate.json.
"""
import json
from pathlib import Path

import numpy as np

import lowring_common as C

SC = Path("/home/nate/data/foodseg_main/lowring")
R = C.load("dev")
ARMS = ("T0", "T2", "T6s", "T6")
scenes = sorted(C.complete_scenes(R, ARMS))
S = json.load(open(C.RES / "dev" / "summary.json"))
out = {"script": "results/par_claims/scripts/lowring_04_oracle_cov_gate.py",
       "inputs": "UNCOMMITTED scratch /home/nate/data/foodseg_main/lowring/{oracle,cov,gtcheck,repro} + committed results/lowring/dev/items.csv"}


def ranks(x):
    x = np.asarray(x, float)
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[o[j + 1]] == x[o[i]]:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    return float(np.corrcoef(ra, rb)[0, 1])


# ---------------------------------------------------------------- oracle
orc = {}
for s in scenes:
    d = json.load(open(SC / "oracle" / f"{s}.json"))
    for it in d["items"]:
        orc[(s, int(it["id"]))] = it
keys = sorted(k for k in R["T0"]["NP"] if k[0] in scenes)
miss = [k for k in keys if k not in orc]
out["oracle_items_missing"] = miss
out["oracle_n_items"] = len(keys) - len(miss)
dgt = max(abs(orc[k]["gt_ml"] - R["T0"]["NP"][k]["gt_ml"]) for k in keys if k in orc)
out["max_abs_gt_ml_diff_oracle_vs_items_csv"] = dgt
res15 = np.array([orc[k]["residual_el15_pct"] for k in keys])
res0 = np.array([orc[k]["residual_el0_pct"] for k in keys])
env15 = np.array([orc[k]["env_el15_ml"] for k in keys])
env0 = np.array([orc[k]["env_el0_ml"] for k in keys])
gt = np.array([orc[k]["gt_ml"] for k in keys])
grp = C.groups_by_scene(keys, res0, res15, env0, env15, gt)
med0 = C.boot(grp, lambda s: float(np.median(s[0])))
med15 = C.boot(grp, lambda s: float(np.median(s[1])))
pool0 = C.boot(grp, lambda s: 100 * (s[2].sum() - s[4].sum()) / s[4].sum())
pool15 = C.boot(grp, lambda s: 100 * (s[3].sum() - s[4].sum()) / s[4].sum())
sj = S["oracle"]["strata"]["plate"]
out["oracle_plate"] = {"median_el0": C.r1(med0), "median_el15": C.r1(med15), "pooled_el0": C.r1(pool0), "pooled_el15": C.r1(pool15),
                       "seeable15_mean": round(float(np.mean([orc[k]["seeable15_frac"] for k in keys])), 2),
                       "seeable0_mean": round(float(np.mean([orc[k]["seeable0_frac"] for k in keys])), 2),
                       "summary_json": {"median_el0": C.r1(sj["median_el0"]), "median_el15": C.r1(sj["median_el15"]), "pooled_el0": C.r1(sj["pooled_el0"]), "pooled_el15": C.r1(sj["pooled_el15"])}}
cls = {}
for k in keys:
    cls[orc[k]["cls"]] = cls.get(orc[k]["cls"], 0) + 1
out["oracle_classes"] = cls
far = sorted(((R["T0"]["B"][k]["far"] or 0.0, k) for k in keys if k in R["T0"]["B"]), reverse=True)[:10]
f10 = [k for _, k in far]
out["oracle_far10"] = {"median_el15": round(float(np.median([orc[k]["residual_el15_pct"] for k in f10])), 1),
                       "median_el0": round(float(np.median([orc[k]["residual_el0_pct"] for k in f10])), 1),
                       "pooled_el15": round(100 * (sum(orc[k]["env_el15_ml"] for k in f10) - sum(orc[k]["gt_ml"] for k in f10)) / sum(orc[k]["gt_ml"] for k in f10), 1),
                       "share_of_total_unseeable_volume_el15": round(100 * sum(orc[k]["env_el15_ml"] - orc[k]["gt_ml"] for k in f10) / float(np.sum(env15 - gt)), 1),
                       "n_scenes": len({k[0] for k in f10}), "items": [[k[0], k[1], round(orc[k]["residual_el15_pct"], 1)] for k in f10]}
# share of items with residual above 10 % and the fraction of the total unseeable volume held by them
big = res15 > 10
out["oracle_tail"] = {"n_items_residual_el15_gt_10pct": int(big.sum()), "share_of_unseeable_volume_in_those_items_pct": round(100 * float(np.sum((env15 - gt)[big])) / float(np.sum(env15 - gt)), 1)}

gap = {}
for arm in ARMS:
    hf = np.array([C.mech(R[arm]["NP"][k]) for k in keys])
    grp2 = C.groups_by_scene(keys, hf, res15, hf - res15)
    gap[arm] = {"hidden_far_median": C.r1(C.boot(grp2, lambda s: float(np.median(s[0])))), "excess_over_el15_median": C.r1(C.boot(grp2, lambda s: float(np.median(s[2])))),
                "excess_summary_json": C.r1(S["oracle"]["gap_to_ceiling_np"][arm]["excess_over_el15_median"]),
                "pooled_hidden_far_pct_of_volume": round(100 * float(np.sum([(R[arm]["NP"][k]["hidden"] or 0) + (R[arm]["NP"][k]["far"] or 0) for k in keys])) / float(np.sum(gt)), 1)}
out["gap_to_ceiling_NP"] = gap

# ---------------------------------------------------------------- coverage
cov = {}
for arm in ARMS:
    c15, c0, hfv, apeNP, apeB, ks_ = [], [], [], [], [], []
    pooled15, pooled0 = [], []
    for s in scenes:
        d = json.load(open(SC / "cov" / arm / f"{s}.json"))
        pooled15.append(d["pooled"]["see15"])
        pooled0.append(d["pooled"]["see0"])
        for k in [k for k in keys if k[0] == s]:
            it = d["items"].get(str(k[1]))
            if it is None:
                continue
            ks_.append(k)
            c15.append(it["cov15"])
            c0.append(it["cov0"])
            hfv.append(C.mech(R[arm]["NP"][k]))
            apeNP.append(C.ape(R[arm]["NP"][k]))
            apeB.append(C.ape(R[arm]["B"][k]) if k in R[arm]["B"] else np.nan)
    c15, c0, hfv, apeNP, apeB = map(np.array, (c15, c0, hfv, apeNP, apeB))
    g = C.groups_by_scene(ks_, c15, c0)
    okB = ~np.isnan(apeB)
    cov[arm] = {"n_items": len(ks_), "n_scans": len(scenes), "item_median_cov15": C.r1(C.boot(g, lambda s: float(np.median(s[0]))), 3), "item_median_cov0": C.r1(C.boot(g, lambda s: float(np.median(s[1]))), 3),
                "scan_pooled_cov15_median": round(float(np.median(pooled15)), 3), "scan_pooled_cov0_median": round(float(np.median(pooled0)), 3),
                "spearman_cov15_vs_hidden_far_NP": round(spearman(c15, hfv), 2), "spearman_cov15_vs_ape_NP": round(spearman(c15, apeNP), 2),
                "spearman_cov15_vs_ape_B": round(spearman(c15[okB], apeB[okB]), 2),
                "summary_json": [round(S["coverage"][arm]["cov15_median"][0], 3), round(S["coverage"][arm]["spearman_cov15_vs_hidden_far_NP"], 2)]}
    cov[arm]["_arrays"] = None
    cov[arm]["_c15"], cov[arm]["_hf"], cov[arm]["_apeNP"], cov[arm]["_apeB"] = c15, hfv, apeNP, apeB
allc15 = np.concatenate([cov[a]["_c15"] for a in ARMS])
allhf = np.concatenate([cov[a]["_hf"] for a in ARMS])
allNP = np.concatenate([cov[a]["_apeNP"] for a in ARMS])
allB = np.concatenate([cov[a]["_apeB"] for a in ARMS])
bins = [(0.7, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 0.98), (0.98, 1.0001)]
binned = []
for lo, hi in bins:
    m = (allc15 >= lo) & (allc15 < hi)
    binned.append({"bin": [lo, hi], "n": int(m.sum()), "median_hidden_far_NP": round(float(np.median(allhf[m])), 1) if m.any() else None,
                   "median_ape_NP": round(float(np.median(allNP[m])), 1) if m.any() else None,
                   "median_ape_B": round(float(np.nanmedian(allB[m])), 1) if m.any() else None})
out["coverage"] = {a: {k: v for k, v in cov[a].items() if not k.startswith("_")} for a in ARMS}
out["coverage_binned_pooled_over_arms"] = binned
# which arms populate the bins (the same 66 items appear once per arm: the pooled bins are not independent)
arms_in_bin = {}
for lo, hi in bins:
    arms_in_bin[f"{lo}-{hi}"] = {a: int(((cov[a]["_c15"] >= lo) & (cov[a]["_c15"] < hi)).sum()) for a in ARMS}
out["coverage_bin_membership_by_arm"] = arms_in_bin
# within the pooled sample: an 'arm-free' check of the threshold 0.95 on the unseen volume and on APE (NP, B), items at/above vs below
for thr in (0.90, 0.95):
    m = allc15 >= thr
    out[f"coverage_threshold_{thr}"] = {"n_above": int(m.sum()), "n_below": int((~m).sum()),
                                        "median_hidden_far_NP_above": round(float(np.median(allhf[m])), 1), "median_hidden_far_NP_below": round(float(np.median(allhf[~m])), 1),
                                        "median_ape_NP_above": round(float(np.median(allNP[m])), 1), "median_ape_NP_below": round(float(np.median(allNP[~m])), 1),
                                        "median_ape_B_above": round(float(np.nanmedian(allB[m])), 1), "median_ape_B_below": round(float(np.nanmedian(allB[~m])), 1)}

# ---------------------------------------------------------------- GT-pose gate and exported-pose error (all 40 scans per arm)
gate = {}
for arm in ARMS:
    d = json.load(open(SC / "gtcheck" / f"{arm}.json"))
    gate[arm] = {"n_scans": len(d), "all_ok": all(x["ok"] for x in d), "max_t_err_m": max(x["max_t_err_m"] for x in d), "max_rot_err_deg": max(x["max_rot_err_deg"] for x in d),
                 "trans_mm_median_of_median": round(float(np.median([x["drift_t_mm_med"] for x in d])), 1), "trans_mm_median_of_max": round(float(np.median([x["drift_t_mm_max"] for x in d])), 1),
                 "trans_mm_max": round(max(x["drift_t_mm_max"] for x in d), 1), "rot_deg_median_of_median": round(float(np.median([x["drift_rot_deg_med"] for x in d])), 2),
                 "rot_deg_median_of_max": round(float(np.median([x["drift_rot_deg_max"] for x in d])), 2), "rot_deg_max": round(max(x["drift_rot_deg_max"] for x in d), 2),
                 "frames": sorted({x["n_frames"] for x in d})}
out["gt_pose_gate_and_drift"] = gate

# ---------------------------------------------------------------- T2 shared-frame reproduction of the stock scans (40 scenes)
rp = json.load(open(SC / "repro" / "T2.json"))
out["t2_shared_frame_repro"] = {"n_scenes": len(rp), "n_scenes_with_mask_diff": sum(1 for x in rp if x["mask_diff_pixels"] > 0), "max_mask_diff_pixels": max(x["mask_diff_pixels"] for x in rp),
                                "n_scenes_mask_diff_le_4": sum(1 for x in rp if 0 < x["mask_diff_pixels"] <= 4),
                                "max_depth_clean_abs_diff_m": max(x["depth_clean_max_abs_diff_m"] for x in rp),
                                "n_scenes_depth_clean_diff_gt_1e-4": sum(1 for x in rp if x["depth_clean_max_abs_diff_m"] > 1e-4),
                                "max_exported_pose_abs_diff": max(x["exported_pose_max_abs_diff"] for x in rp), "max_item_volume_abs_diff_ml": max(x["item_volume_max_abs_diff_ml"] for x in rp),
                                "n_reproduces_true": sum(1 for x in rp if x["reproduces"])}
json.dump(out, open(C.OUTDIR / "04_oracle_cov_gate.json", "w"), indent=1, default=lambda o: None)

print("oracle items", out["oracle_n_items"], "missing", len(miss), "gt diff", dgt)
print("oracle plate", json.dumps(out["oracle_plate"]))
print("classes", cls, "far10", json.dumps({k: v for k, v in out["oracle_far10"].items() if k != "items"}), "tail", out["oracle_tail"])
print("gap", json.dumps(gap))
print("coverage", json.dumps(out["coverage"]))
print("binned", json.dumps(binned))
print("membership", json.dumps(arms_in_bin))
print("thr", json.dumps({k: v for k, v in out.items() if k.startswith("coverage_threshold")}))
print("gate", json.dumps(gate))
print("repro", json.dumps(out["t2_shared_frame_repro"]))
