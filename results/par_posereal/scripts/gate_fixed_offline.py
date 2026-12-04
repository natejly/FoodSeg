"""PAR / posereal side task: does the estimator gate, rather than pose drift, carry the rung-B loss of long scans?  Offline part (no render, no cluster).

Writes results/par_posereal/gate_fixed_offline.json and .md.  Run (from anywhere):

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_posereal/scripts/gate_fixed_offline.py [--lowring-root /home/nate/data/foodseg_main/lowring]

Question 1 (task 1).  Do the per-item rows of the lowring study (plates, arms T0 / T2 / T6s / T6, rungs B / P / NP) hold BOTH estimators' volumes?  The script answers from the files:
  * committed: results/lowring/dev/items.csv (+ summary.json), docs/LOW_RING.md, results/corrfit_dual/dual_dev_items.csv (the dual-estimator run of the 40 DEV scenes = the T0 scans);
  * uncommitted, read-only: <lowring-root>/out/<arm>/<rung>/<arm>/<scene>.json (the per-run JSONs of eval.lowring_run), <lowring-root>/gtcheck/<arm>.json (exported-pose drift).
Statistics are the ones of the lowring study, by import of eval.lowring_agg (boot_stat, paired_delta, by_scene, ape, signed; 2000 scene resamples, seed 0): nothing is re-implemented.
Every number in the .md comes from this script's output (the .json holds all of them); the file:line citations of the gate code are checked against the source at run time (`line_checks`).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve()
WT = HERE.parents[3]
sys.path.insert(0, str(WT / "pipeline"))
from eval import lowring_agg as LA  # noqa: E402

ARMS = ("T0", "T2", "T6s", "T6")
RUNGS = ("B", "P", "NP")
GATE_MM = 12.0                      # upper limit of the gate's sigma range, foodscan/volume.py:586
BOOT = 2000
ITEMS_CSV = WT / "results/lowring/dev/items.csv"
SUMMARY_JSON = WT / "results/lowring/dev/summary.json"
LOW_RING_MD = WT / "docs/LOW_RING.md"
DUAL_CSV = WT / "results/corrfit_dual/dual_dev_items.csv"
AUDIT_JSON = WT / "results/par_claims/lowring_recompute/01_main.json"
DEMO_DIR = WT / "results/par_posereal/gate_sigma_pilot_demo"
OUT_DIR = WT / "results/par_posereal"
# docs/POSE_REALISTIC.md:228 (section 7, runtime basis): median seconds per scan, rung B (refinement on) and rung P (no refinement)
S7_B = {"T0": 86, "T2": 81, "T6s": 86, "T6": 143}
S7_P = {"T0": 8, "T2": 8, "T6s": 13, "T6": 18}
S7_MARGIN = 1.25                    # docs/POSE_REALISTIC.md:228 / :241 (25 % margin on the totals)
N_SCENES = 21


def r2(x, d=2):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), d)


def trip(t, d=1):
    return None if t is None else [r2(t[0], d), r2(t[1], d), r2(t[2], d)]


def fmt(t, d=1):
    return LA.fmt(t, d)


# ---------------------------------------------------------------------------------------------------------- loading
def load_items(path: Path) -> dict:
    R = {a: {g: {} for g in RUNGS} for a in ARMS}
    for r in csv.DictReader(open(path)):
        row = dict(r)
        row["id"] = int(r["id"])
        for c in ("gt_ml", "total_ml", "convexity", "hidden", "far", "hidden_model", "shell"):
            row[c] = None if r[c] in ("", "None") else float(r[c])
        R[r["arm"]][r["rung"]][(r["scene"], row["id"])] = row
    return R


def load_runs(root: Path, scenes) -> dict:
    out = {}
    for a in ARMS:
        for g in RUNGS:
            for s in scenes:
                z = json.load(open(root / "out" / a / g / a / f"{s}.json"))
                out[(a, g, s)] = z
    return out


def check_line(rel: str, lineno: int, needle: str) -> bool:
    try:
        return needle in (WT / rel).read_text().splitlines()[lineno - 1]
    except Exception:                                                      # noqa: BLE001
        return False


LINE_CHECKS = [
    ("pipeline/foodscan/volume.py", 553, "def depth_noise_sigma(views, plane: Plane, stride: int = 3, band: float = 0.02)"),
    ("pipeline/foodscan/volume.py", 569, "np.abs(d - zp) < band"),
    ("pipeline/foodscan/volume.py", 572, "1.4826 * np.median(np.abs(r))) if len(r) > 2000"),
    ("pipeline/foodscan/volume.py", 585, "min_views: int = 8"),
    ("pipeline/foodscan/volume.py", 586, "max_gap_deg: float = 210.0, sigma_range=(0.0003, 0.012)"),
    ("pipeline/foodscan/volume.py", 588, "if len(views) < min_views"),
    ("pipeline/foodscan/volume.py", 594, "if gap > max_gap_deg"),
    ("pipeline/foodscan/volume.py", 596, "sigma is None or not sigma_range[0] <= sigma <= sigma_range[1]"),
    ("pipeline/foodscan/volume.py", 547, "CARVE_MARGIN_K = 1.0"),
    ("pipeline/foodscan/volume.py", 548, "CARVE_MARGIN_FLOOR = 0.001"),
    ("pipeline/foodscan/volume.py", 606, "sigma = depth_noise_sigma(views, plane)"),
    ("pipeline/foodscan/volume.py", 610, '(True, "forced") if mode == "carve"'),
    ("pipeline/foodscan/volume.py", 497, "def depth_views(scan, stride: int = 2, min_conf: int = 2, max_depth: float = 0.8)"),
    ("pipeline/foodscan/volume.py", 499, "f.masked_depth(min_conf=min_conf, max_depth=max_depth)"),
    ("pipeline/foodscan/volume.py", 159, "max_tilt_deg: float = 2.0"),
    ("pipeline/foodscan/run_meal.py", 143, "carve_view_stride = carve_view_stride if carve_view_stride is not None else 2 if carve_legacy else 1"),
    ("pipeline/foodscan/run_meal.py", 161, 'if pose_refine and volume != "plane"'),
    ("pipeline/foodscan/run_meal.py", 182, "fit_support_plane_info(pts"),
    ("pipeline/foodscan/run_meal.py", 274, "depth_views(scan, stride=carve_view_stride, min_conf=f_conf)"),
    ("pipeline/foodscan/run_meal.py", 279, "carve_all, carve_views = carve_views, (carve_views if use else None)"),
    ("pipeline/foodscan/run_meal.py", 299, "if carve_views is None"),
    ("pipeline/foodscan/run_meal.py", 193, 'and (volume == "plane" or container)'),
    ("pipeline/foodscan/volume.py", 896, "def item_volume_result"),
    ("pipeline/foodscan/volume.py", 915, "underside_corrected_ml(volume_envelope_ml, item_pts, ref)"),
    ("pipeline/eval/surfbias_run.py", 305, "if plane_path:"),
    ("pipeline/eval/surfbias_run.py", 359, '"items_run": [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_pipeline_ml", "carve_raw_ml"'),
    ("pipeline/foodscan/run_meal.py", 277, "carve_plan(volume, carve_views, plane,"),
    ("pipeline/foodscan/run_meal.py", 284, "def regate("),
    ("pipeline/foodscan/run_meal.py", 288, 'volume != "auto"'),
    ("pipeline/foodscan/run_meal.py", 291, "auto_carve(carve_all"),
    ("pipeline/foodscan/run_meal.py", 407, "regate(np.concatenate(fp)"),
    ("pipeline/foodscan/run_meal.py", 81, "STEP_MAX_DEG, CONF_MIN_KEEP = 3.0, 0.25"),
    ("pipeline/foodscan/loader.py", 205, 'tracking_state == "normal"'),
    ("pipeline/eval/volseg_run.py", 41, 'kw["pose_refine"] = False'),
    ("pipeline/eval/volseg_run.py", 43, 'kw["volume"] = "carve"'),
    ("pipeline/eval/volseg_run.py", 148, "kw = {**rung_spec(rung), **kw_extra}"),
    ("pipeline/eval/volseg_run.py", 167, '**{"volume": "auto", **kw}'),
    ("pipeline/eval/surfbias_run.py", 348, 'V.run_one(sd, sset, rung, "gt"'),
    ("pipeline/eval/surfbias_run.py", 376, 'ap.add_argument("--kw"'),
    ("pipeline/eval/surfbias_run.py", 392, "kw = json.loads(a.kw)"),
    ("pipeline/eval/lowring_run.py", 105, "surfbias_run.main(argv)"),
    ("pipeline/eval/par_posereal_run.py", 157, "LR.main(argv)"),
    ("pipeline/eval/corrfit_dual_run.py", 27, "def install_plane_capture"),
    ("pipeline/eval/corrfit_dual_run.py", 88, 'kw: dict = {"volume": volume}'),
    ("pipeline/eval/corrfit_dual_run.py", 102, "if not forced_rung and (force_all or not gate[\"used\"])"),
    ("pipeline/eval/corrfit_dual_run.py", 133, '"--force-all"'),
    ("scripts/bouchet/par_vol.sbatch", 32, "KW='{}'"),
    ("docs/POSE_REALISTIC.md", 228, "Runtime basis: median seconds per scan at rung B (refinement on) T0 86, T2 81, T6s 86, T6 143"),
    ("docs/POSE_REALISTIC.md", 234, "tier 1 `par_vol_t1`"),
    ("docs/LOW_RING.md", 236, "auto gate flips carve <-> plane-closing for 11 of 66 items (T2), 31 (T6s), 34 (T6)"),
]


# ---------------------------------------------------------------------------------------------------------- task 1
def sec_inventory(runs: dict, scenes) -> dict:
    keys_all: Counter = Counter()
    filled = {"carve": Counter(), "plane": Counter()}
    n_items = {"carve": 0, "plane": 0}
    kw_vals: Counter = Counter()
    items_run_keys: Counter = Counter()
    run_keys: Counter = Counter()
    top_keys: Counter = Counter()
    d_total, d_rem, d_cap, n_plane_rows, n_carve_rows = 0.0, 0.0, 0.0, 0, 0
    mixed = 0
    why_kinds: Counter = Counter()
    for (a, g, s), z in runs.items():
        top_keys.update(z.keys())
        run_keys.update(z["run"].keys())
        kw_vals[json.dumps(z.get("kw"))] += 1
        for it in z["run"]["items_run"]:
            items_run_keys.update(k for k, v in it.items() if v is not None)
        paths = {it["path"] for it in z["items"]}
        mixed += len(paths) > 1
        for it in z["items"]:
            p = it["path"]
            n_items[p] += 1
            keys_all.update(it.keys())
            filled[p].update(k for k, v in it.items() if v is not None)
            d_total = max(d_total, abs((it["v_final_ml"] - it["gt_ml"]) - it["total_ml"]))
            if p == "plane":
                n_plane_rows += 1
                d_rem = max(d_rem, abs(it["removed_by_carve_ml"]))
                d_cap = max(d_cap, abs(it["carve_raw_ml"] - it["survivors_ml"]))
            else:
                n_carve_rows += 1
    allk = sorted(keys_all)
    ml_keys = [k for k in allk if k.endswith("_ml") or k.startswith("ft_") and k.endswith("_ml")]
    return {
        "n_run_jsons": len(runs), "run_json_top_keys": sorted(top_keys), "run_keys": sorted(run_keys), "items_run_keys_filled": dict(items_run_keys),
        "kw_values_over_all_runs": dict(kw_vals), "n_item_rows": n_items, "n_item_keys": len(allk), "item_keys": allk, "ml_keys": ml_keys,
        "never_filled_carve_rows": [k for k in allk if filled["carve"][k] == 0], "never_filled_plane_rows": [k for k in allk if filled["plane"][k] == 0],
        "max_abs_diff_vfinal_minus_gt_vs_total_ml": d_total, "plane_rows_max_abs_removed_by_carve_ml": d_rem, "plane_rows_max_abs_carve_raw_minus_survivors_ml": d_cap,
        "scene_runs_with_mixed_paths": int(mixed),
        "has_plane_volume_on_carve_rows": any(k in allk for k in ("volume_plane_ml", "v_plane", "volume_envelope_ml", "v_env")),
        "has_carve_volume_on_plane_rows_other_than_cap_prism": False,
    }


def sec_reproduce(R: dict, scenes: set) -> dict:
    """Shipped gate = the rows as they are.  Reproduce docs/LOW_RING.md section 1.1 (paired against T0, scene-clustered bootstrap) and results/lowring/dev/summary.json exactly."""
    S = json.load(open(SUMMARY_JSON))
    docs = {}
    for ln in LOW_RING_MD.read_text().splitlines()[147:156]:
        m = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(m) == 7 and m[0] in ("T2", "T6s", "T6"):
            docs[(m[0], m[1])] = m
    out: dict = {"rows": {}, "max_abs_diff_vs_summary_json": 0.0, "docs_rows_checked": 0, "docs_row_mismatches": []}
    for arm in ("T2", "T6s", "T6"):
        for g in RUNGS:
            pa = LA.paired_delta(R, arm, g, "T0", scenes, LA.ape, n=BOOT)
            ps = LA.paired_delta(R, arm, g, "T0", scenes, LA.signed, n=BOOT)
            sj_a, sj_s = S["paired"][arm][g]["ape"], S["paired"][arm][g]["signed"]
            for mine, theirs in ((pa["arm"], sj_a["arm"]), (pa["base"], sj_a["base"]), (pa["delta"], sj_a["delta"]), (ps["arm"], sj_s["arm"]), (ps["base"], sj_s["base"]), (ps["delta"], sj_s["delta"])):
                out["max_abs_diff_vs_summary_json"] = max(out["max_abs_diff_vs_summary_json"], max(abs(x - y) for x, y in zip(mine, theirs)))
            line = [arm, g, str(pa["n"]), f"{pa['arm'][0]:.1f} ({pa['base'][0]:.1f})", f"**{fmt(pa['delta'])}**", f"{ps['arm'][0]:.1f} ({ps['base'][0]:.1f})", fmt(ps["delta"])]
            d = docs.get((arm, g))
            if d is not None:
                out["docs_rows_checked"] += 1
                if d != line:
                    out["docs_row_mismatches"].append({"mine": line, "docs": d})
            out["rows"][f"{arm}/{g}"] = {"n": pa["n"], "ape_arm": trip(pa["arm"]), "ape_T0": trip(pa["base"]), "delta_ape": trip(pa["delta"]), "signed_arm": trip(ps["arm"]), "signed_T0": trip(ps["base"]),
                                         "delta_signed": trip(ps["delta"]), "share_improved": r2(pa["share_improved"]), "md_row": line}
    # T0 itself (median APE / signed with scene-clustered intervals)
    out["T0"] = {}
    for g in RUNGS:
        ks = sorted(k for k in R["T0"][g] if k[0] in scenes)
        a = np.array([LA.ape(R["T0"][g][k]) for k in ks])
        s = np.array([LA.signed(R["T0"][g][k]) for k in ks])
        out["T0"][g] = {"n": len(ks), "ape": trip(LA.boot_stat(LA.by_scene(ks, a), lambda x: float(np.median(x[0])), BOOT)), "signed": trip(LA.boot_stat(LA.by_scene(ks, s), lambda x: float(np.median(x[0])), BOOT))}
    # the contrasts T6 - T2 (and T6s - T6) at every rung
    out["contrasts"] = {}
    for a_, b_ in (("T6", "T2"), ("T6s", "T6")):
        for g in RUNGS:
            pa = LA.paired_delta(R, a_, g, b_, scenes, LA.ape, n=BOOT)
            ps = LA.paired_delta(R, a_, g, b_, scenes, LA.signed, n=BOOT)
            sj = S["contrasts"][f"{a_}_vs_{b_}"][g]
            dd = max(max(abs(x - y) for x, y in zip(pa["delta"], sj["ape"]["delta"])), max(abs(x - y) for x, y in zip(ps["delta"], sj["signed"]["delta"])))
            out["max_abs_diff_vs_summary_json"] = max(out["max_abs_diff_vs_summary_json"], dd)
            out["contrasts"][f"{a_}-{b_}/{g}"] = {"n": pa["n"], "delta_ape": trip(pa["delta"]), "delta_signed": trip(ps["delta"])}
    return out


def sec_paths(R: dict, scenes: set) -> dict:
    out: dict = {"counts": {}, "flips_vs_T0_B": {}}
    for a in ARMS:
        for g in RUNGS:
            c = Counter(r["path"] for k, r in R[a][g].items() if k[0] in scenes)
            out["counts"][f"{a}/{g}"] = {"carve": c.get("carve", 0), "plane": c.get("plane", 0)}
    audit = json.load(open(AUDIT_JSON))["path_flips_B"] if AUDIT_JSON.exists() else {}
    for a in ("T2", "T6s", "T6"):
        ks = LA.matched(R, a, "B", "T0", scenes)
        c2p = sum(R[a]["B"][k]["path"] == "plane" and R["T0"]["B"][k]["path"] == "carve" for k in ks)
        p2c = sum(R[a]["B"][k]["path"] == "carve" and R["T0"]["B"][k]["path"] == "plane" for k in ks)
        out["flips_vs_T0_B"][a] = {"n": len(ks), "carve_to_plane": int(c2p), "plane_to_carve": int(p2c),
                                   "audit_01_main_json": {k: audit.get(a, {}).get(k) for k in ("n", "carve_to_plane", "plane_to_carve")} if audit else None,
                                   "equal_to_audit": bool(audit) and audit[a]["carve_to_plane"] == c2p and audit[a]["plane_to_carve"] == p2c and audit[a]["n"] == len(ks)}
    return out


def policy_stats(Rx: dict, arm: str, base: str, scenes: set) -> dict:
    ks = sorted(k for k in Rx[arm]["B"] if k[0] in scenes)
    a = np.array([LA.ape(Rx[arm]["B"][k]) for k in ks])
    s = np.array([LA.signed(Rx[arm]["B"][k]) for k in ks])
    out = {"n": len(ks), "ape": trip(LA.boot_stat(LA.by_scene(ks, a), lambda x: float(np.median(x[0])), BOOT)), "signed": trip(LA.boot_stat(LA.by_scene(ks, s), lambda x: float(np.median(x[0])), BOOT)),
           "mean_ape": r2(float(np.mean(a)))}
    if arm != base:
        pa = LA.paired_delta(Rx, arm, "B", base, scenes, LA.ape, n=BOOT)
        ps = LA.paired_delta(Rx, arm, "B", base, scenes, LA.signed, n=BOOT)
        out["delta_ape_vs_shipped"] = trip(pa["delta"])
        out["delta_signed_vs_shipped"] = trip(ps["delta"])
        out["share_items_improved_vs_shipped"] = r2(pa["share_improved"])
        out["share_items_worse_vs_shipped"] = r2(pa["share_worse"])
    return out


def sec_t0_policies(R: dict, scenes: set) -> dict:
    """T0 (the stock scans) at rung B under three estimator policies, from the committed dual-estimator run of the DEV-40 scenes (results/corrfit_dual/dual_dev_items.csv), plates only."""
    D = {(r["scene"], int(r["item_id"])): r for r in csv.DictReader(open(DUAL_CSV)) if r["dish"] == "plate"}
    T0 = R["T0"]["B"]
    ks = sorted(k for k in T0 if k[0] in scenes)
    miss = [k for k in ks if k not in D]
    dv, dg, npath, nname = 0.0, 0.0, 0, 0
    Rx = {"shipped": {"B": {}}, "carve": {"B": {}}, "plane": {"B": {}}}
    for k in ks:
        d = D[k]
        gt = T0[k]["gt_ml"]
        dv = max(dv, abs((T0[k]["total_ml"] + gt) - float(d["dual_v_stock"])))
        dg = max(dg, abs(gt - float(d["true_vol_ml"])))
        npath += (d["dual_path_plane"] in ("1", "1.0", "True")) != (T0[k]["path"] == "plane")
        nname += d["name"] != T0[k]["name"]
        for pol, col in (("shipped", "dual_v_stock"), ("carve", "dual_v_carve"), ("plane", "dual_v_plane")):
            Rx[pol]["B"][k] = {"total_ml": float(d[col]) - gt, "gt_ml": gt, "scene": k[0], "id": k[1]}
    out = {"n_items": len(ks), "unmatched": [list(k) for k in miss], "max_abs_diff_dual_v_stock_vs_T0_B_vfinal_ml": dv, "max_abs_diff_gt_ml": dg, "path_mismatches": int(npath), "name_mismatches": int(nname),
           "source": "results/corrfit_dual/dual_dev_items.csv (columns dual_v_stock, dual_v_carve, dual_v_plane, true_vol_ml; rung B, GT masks, oracle names, correction off, pipeline_version ff8cacd5...)"}
    if miss:
        return out
    out["policies"] = {pol: policy_stats(Rx, pol, "shipped", scenes) for pol in ("shipped", "carve", "plane")}
    out["policies"]["carve_vs_plane"] = None
    pa = LA.paired_delta(Rx, "plane", "B", "carve", scenes, LA.ape, n=BOOT)
    ps = LA.paired_delta(Rx, "plane", "B", "carve", scenes, LA.signed, n=BOOT)
    out["policies"]["carve_vs_plane"] = {"delta_ape_plane_minus_carve": trip(pa["delta"]), "delta_signed_plane_minus_carve": trip(ps["delta"]), "share_items_plane_better": r2(pa["share_improved"])}
    # by T0 gate branch
    out["by_branch"] = {}
    for br in ("carve", "plane"):
        kk = [k for k in ks if T0[k]["path"] == br]
        row = {"n_items": len(kk), "n_scenes": len({k[0] for k in kk})}
        for pol in ("shipped", "carve", "plane"):
            a = np.array([LA.ape(Rx[pol]["B"][k]) for k in kk])
            s = np.array([LA.signed(Rx[pol]["B"][k]) for k in kk])
            row[pol] = {"median_ape": r2(float(np.median(a))), "median_signed": r2(float(np.median(s)))}
        out["by_branch"][f"T0 gate chose {br}"] = row
    return out


def sec_stratified(R: dict, scenes: set) -> dict:
    """What the SHIPPED rows already show at rung B: items grouped by (path under T0, path under the arm).  The gate decides per scan, so a group is a set of whole scenes.  Descriptive: the groups are
    defined by an outcome of the gate (selection), so this is not the gate-fixed contrast."""
    out: dict = {}
    for arm in ("T2", "T6s", "T6"):
        A, B0 = R[arm]["B"], R["T0"]["B"]
        ks = LA.matched(R, arm, "B", "T0", scenes)
        cats = defaultdict(list)
        for k in ks:
            cats[(B0[k]["path"], A[k]["path"])].append(k)
        blk = {}
        for c, kk in sorted(cats.items()):
            a_ape = np.array([LA.ape(A[k]) for k in kk])
            b_ape = np.array([LA.ape(B0[k]) for k in kk])
            a_sg = np.array([LA.signed(A[k]) for k in kk])
            b_sg = np.array([LA.signed(B0[k]) for k in kk])
            dv = np.array([100.0 * (A[k]["total_ml"] - B0[k]["total_ml"]) / A[k]["gt_ml"] for k in kk])      # V_arm - V_T0 in % of V_gt (V_gt cancels in the difference of the signed errors)
            g = LA.by_scene(kk, a_ape, b_ape, a_sg, b_sg, dv, a_ape - b_ape)
            blk[f"{c[0]} -> {c[1]}"] = {
                "n_items": len(kk), "n_scenes": len({k[0] for k in kk}),
                "ape_arm": trip(LA.boot_stat(g, lambda x: float(np.median(x[0])), BOOT)), "ape_T0": trip(LA.boot_stat(g, lambda x: float(np.median(x[1])), BOOT)),
                "delta_ape": trip(LA.boot_stat(g, lambda x: float(np.median(x[0]) - np.median(x[1])), BOOT)),
                "signed_arm": trip(LA.boot_stat(g, lambda x: float(np.median(x[2])), BOOT)), "signed_T0": trip(LA.boot_stat(g, lambda x: float(np.median(x[3])), BOOT)),
                "item_median_volume_change_pct_of_Vgt": trip(LA.boot_stat(g, lambda x: float(np.median(x[4])), BOOT)),
                "item_median_ape_change": trip(LA.boot_stat(g, lambda x: float(np.median(x[5])), BOOT)),
                "share_items_worse": r2(float(np.mean(a_ape > b_ape))),
                "sum_item_ape_change_over_all_66_share": None}
        # contribution of each group to the arm's change of the SUM of item APEs (the median is not additive; the sum is)
        tot = sum(LA.ape(A[k]) - LA.ape(B0[k]) for k in ks)
        for c, kk in sorted(cats.items()):
            s_ = sum(LA.ape(A[k]) - LA.ape(B0[k]) for k in kk)
            blk[f"{c[0]} -> {c[1]}"]["sum_item_ape_change_over_all_66_share"] = r2(s_ / tot, 3) if tot else None
            blk[f"{c[0]} -> {c[1]}"]["sum_item_ape_change"] = r2(s_)
            blk[f"{c[0]} -> {c[1]}"]["mean_item_ape_change"] = r2(s_ / len(kk))
        blk["_total_sum_item_ape_change"] = r2(tot)
        out[arm] = blk
    return out


# ---------------------------------------------------------------------------------------------------------- task 2
def scene_vec(runs, a, g, scenes, f):
    return np.array([f(runs[(a, g, s)]) for s in scenes], float)


def sec_sigma(runs: dict, scenes, root: Path) -> dict:
    sig = {(a, g): scene_vec(runs, a, g, scenes, lambda z: z["run"]["carve"]["sigma_mm"]) for a in ARMS for g in RUNGS}
    used = {(a, g): scene_vec(runs, a, g, scenes, lambda z: float(bool(z["run"]["carve"]["used"]))) for a in ARMS for g in RUNGS}
    out: dict = {"per_arm_rung": {}, "paired_vs_T0": {}, "B_minus_P": {}, "gate_off_reasons": {}, "flipped_scenes": {}}

    def med_ci(v):
        return trip(LA.boot_stat([(np.array([x]),) for x in v], lambda s: float(np.median(s[0])), BOOT), 2)
    for a in ARMS:
        for g in RUNGS:
            v = sig[(a, g)]
            out["per_arm_rung"][f"{a}/{g}"] = {"n_scenes": len(v), "median": r2(float(np.median(v))), "median_ci": med_ci(v), "q25": r2(float(np.percentile(v, 25))), "q75": r2(float(np.percentile(v, 75))),
                                               "min": r2(float(v.min())), "max": r2(float(v.max())), "mean": r2(float(v.mean())), "n_above_12mm": int((v > GATE_MM).sum()), "n_gate_on": int(used[(a, g)].sum()),
                                               "n_gate_off": int(len(v) - used[(a, g)].sum()), "margin_mm_median": r2(float(np.median(scene_vec(runs, a, g, scenes, lambda z: z["run"]["carve"]["margin_mm"]))))}
    for a in ("T2", "T6s", "T6"):
        for g in RUNGS:
            d = sig[(a, g)] - sig[("T0", g)]
            out["paired_vs_T0"][f"{a}/{g}"] = {"median_diff_mm": med_ci(d), "n_scenes_arm_higher": int((d > 0).sum()), "n_scenes": len(d)}
    for a in ARMS:
        d = sig[(a, "B")] - sig[(a, "P")]
        out["B_minus_P"][a] = {"median_diff_mm": med_ci(d), "n_scenes_B_higher": int((d > 0).sum())}
    for a in ARMS:
        for g in ("B", "P"):
            why = Counter()
            for s in scenes:
                c = runs[(a, g, s)]["run"]["carve"]
                if not c["used"]:
                    w = c["why"]
                    why["sigma outside range" if w.startswith("depth noise estimate") else "azimuth gap" if w.startswith("largest azimuth gap") else "views" if "views <" in w else "other"] += 1
            out["gate_off_reasons"][f"{a}/{g}"] = dict(why)
    # scenes whose gate went carve (T0) -> plane (arm): their sigma
    for a in ("T2", "T6s", "T6"):
        rows = []
        for i, s in enumerate(scenes):
            if used[("T0", "B")][i] and not used[(a, "B")][i]:
                rows.append({"scene": s, "sigma_T0_B": r2(sig[("T0", "B")][i]), f"sigma_{a}_B": r2(sig[(a, "B")][i]), "sigma_T0_P": r2(sig[("T0", "P")][i]), f"sigma_{a}_P": r2(sig[(a, "P")][i])})
        out["flipped_scenes"][a] = rows
    # sigma against exported-pose drift (gtcheck) per scan
    gt = {}
    for a in ARMS:
        f = root / "gtcheck" / f"{a}.json"
        if f.exists():
            gt[a] = {x["scan"]: x for x in json.load(open(f))}
    if len(gt) == len(ARMS):
        out["sigma_B_vs_pose_drift"] = {}
        allS, allT, allR = [], [], []
        for a in ARMS:
            S_ = sig[(a, "B")]
            T_ = np.array([gt[a][s]["drift_t_mm_med"] for s in scenes])
            Rr = np.array([gt[a][s]["drift_rot_deg_med"] for s in scenes])
            out["sigma_B_vs_pose_drift"][a] = {"spearman_vs_drift_t_mm_med": r2(float(spearmanr(S_, T_).correlation)), "spearman_vs_drift_rot_deg_med": r2(float(spearmanr(S_, Rr).correlation)),
                                               "median_drift_t_mm": r2(float(np.median(T_))), "median_drift_rot_deg": r2(float(np.median(Rr)))}
            allS += list(S_); allT += list(T_); allR += list(Rr)
        out["sigma_B_vs_pose_drift"]["pooled_84_scans"] = {"spearman_vs_drift_t_mm_med": r2(float(spearmanr(allS, allT).correlation)), "spearman_vs_drift_rot_deg_med": r2(float(spearmanr(allS, allR).correlation))}
    return out


def sec_other_files() -> dict:
    """Header of every per-item CSV under results/lowring (committed): do any of them carry a second volume?"""
    ref = None
    out = {}
    for f in sorted((WT / "results/lowring").glob("*/items.csv")):
        hdr = next(csv.reader(open(f)))
        ref = ref or hdr
        out[str(f.relative_to(WT))] = {"same_columns_as_dev": hdr == ref, "n_columns": len(hdr), "columns_with_plane_or_carve_or_env": [c for c in hdr if any(t in c for t in ("plane", "carve", "env"))]}
    return out


def sec_tilt_t0(scenes, runs: dict) -> dict:
    """T0 plate scenes at rung B: tilt of the fitted support plane against gravity and the gravity fallback (|tilt| > 2 deg), from the committed dual DEV table, against the gate's sigma."""
    per = {}
    for r in csv.DictReader(open(DUAL_CSV)):
        if r["dish"] == "plate" and r["scene"] in scenes:
            per.setdefault(r["scene"], r)
    sc = sorted(per)
    sig_chk = max(abs(float(per[s]["f_s_carve_sigma_mm"]) - runs[("T0", "B", s)]["run"]["carve"]["sigma_mm"]) for s in sc)
    sig = np.array([float(per[s]["f_s_carve_sigma_mm"]) for s in sc])
    til = np.array([float(per[s]["f_s_plane_tilt_deg"]) for s in sc])
    fb = np.array([float(per[s]["f_s_plane_gravity_fallback"]) for s in sc])
    on = np.array([float(per[s]["f_s_carve_used"]) for s in sc])
    return {"n_scenes": len(sc), "max_abs_diff_sigma_dual_table_vs_lowring_T0_B_run_mm": sig_chk, "spearman_sigma_vs_tilt": r2(float(spearmanr(sig, til).correlation)), "n_gravity_fallback": int(fb.sum()),
            "median_sigma_fallback_mm": r2(float(np.median(sig[fb > 0]))) if (fb > 0).any() else None, "median_sigma_no_fallback_mm": r2(float(np.median(sig[fb == 0]))) if (fb == 0).any() else None,
            "gate_off_scenes": int((on == 0).sum()), "gate_off_scenes_with_fallback": int(((on == 0) & (fb > 0)).sum()), "fallback_scenes_with_gate_on": int(((on > 0) & (fb > 0)).sum()),
            "median_tilt_deg": r2(float(np.median(til))), "scenes_fallback": [s for s, f in zip(sc, fb) if f > 0],
            "source": "results/corrfit_dual/dual_dev_items.csv columns f_s_plane_tilt_deg, f_s_plane_gravity_fallback, f_s_carve_sigma_mm, f_s_carve_used"}


def sec_demo(runs: dict) -> dict:
    out: dict = {"rows": [], "source": "results/par_posereal/gate_sigma_pilot_demo/*.json (made by results/par_posereal/scripts/gate_sigma_pilot_demo.py on the local pilot plate scans)"}
    if not DEMO_DIR.exists():
        return out
    for f in sorted(DEMO_DIR.glob("*.json")):
        z = json.load(open(f))
        a, s, g = z["arm"], z["scene"], z["rung"]
        st = runs.get((a, g, s))
        stored = None if st is None else st["run"]["carve"]["sigma_mm"]
        pl = z.get("plane") or {}
        out["rows"].append({"arm": a, "scene": s, "rung": g, "n_views": z["n_views"], "sigma_local_mm": r2(z["sigma_hook_all_mm"], 3), "sigma_stored_cluster_run_mm": r2(stored, 3),
                            "diff_mm": None if stored is None else float(z["sigma_hook_all_mm"] - stored), "gate_on_local": z["gate_run"]["used"], "gate_on_stored": None if st is None else st["run"]["carve"]["used"],
                            "subset_sigma_mm": {k: r2(v, 2) for k, v in z["subset_sigma_mm"].items()}, "subset_n_frames": z["subset_n_frames"],
                            "plane_tilt_deg": r2(pl.get("tilt_deg"), 2), "gravity_fallback": pl.get("gravity_fallback"), "pose_refine_mode": z.get("pose_refine_mode"),
                            "per_view_sigma_mm_stock24_median": None, "seconds": z["seconds"]})
        pv = z["per_view"]
        if a == "T2":
            st24 = [1.4826 * x["med_abs_mm"] for x in pv[:24] if x["med_abs_mm"] is not None]
            lo8 = [1.4826 * x["med_abs_mm"] for x in pv[24:] if x["med_abs_mm"] is not None]
            out["rows"][-1]["per_view_sigma_mm_stock24_median"] = r2(float(np.median(st24)), 2)
            out["rows"][-1]["per_view_sigma_mm_low8_median"] = r2(float(np.median(lo8)), 2)
    return out


def sec_runtime(runs: dict, scenes) -> dict:
    out: dict = {"stored_seconds": {}, "twin_cost": {}, "completion_run_cost": {}}
    med = {}
    for a in ARMS:
        for g in RUNGS:
            v = scene_vec(runs, a, g, scenes, lambda z: z["run"]["seconds"])
            on = scene_vec(runs, a, g, scenes, lambda z: float(bool(z["run"]["carve"]["used"]))) > 0
            out["stored_seconds"][f"{a}/{g}"] = {"median": r2(float(np.median(v)), 1), "sum": r2(float(v.sum()), 0), "n_gate_off": int((~on).sum()), "sum_gate_off": r2(float(v[~on].sum()), 0)}
            med[(a, g)] = float(np.median(v))
    n_off = {a: out["stored_seconds"][f"{a}/B"]["n_gate_off"] for a in ARMS}
    # (1) twins of C0, G, RF on all four arms: one forced-carve run (refinement ON) per condition, arm and scene
    s7_scene = sum(S7_B.values())
    base_s = 3 * s7_scene * N_SCENES
    sur_s = 3 * sum(n_off[a] * S7_P[a] for a in ARMS)                       # carve time of the scenes whose shipped gate chose plane (P-rung times of section 7, gate-off counts of C0 at B)
    sur_up = 3 * sum(S7_P.values()) * N_SCENES                              # upper bound: every scene pays the carve
    out["twin_cost"] = {"runs_per_scene": 12, "runs_total": 12 * N_SCENES, "section7_B_seconds_per_scene_all_arms": s7_scene,
                        "base_task_hours": r2(base_s / 3600, 2), "carve_surcharge_task_hours": r2(sur_s / 3600, 2), "carve_surcharge_upper_task_hours": r2(sur_up / 3600, 2),
                        "total_task_hours": r2((base_s + sur_s) / 3600, 2), "total_task_hours_upper": r2((base_s + sur_up) / 3600, 2),
                        "total_task_hours_with_margin": r2((base_s + sur_s) * S7_MARGIN / 3600, 2), "total_task_hours_upper_with_margin": r2((base_s + sur_up) * S7_MARGIN / 3600, 2),
                        "gate_off_scenes_C0_B": n_off, "tier1_task_hours_section7": 7.5,
                        "measured_sum_B_seconds_per_condition_all_arms": r2(sum(out["stored_seconds"][f"{a}/B"]["sum"] for a in ARMS), 0),
                        "measured_basis_total_task_hours": r2(3 * sum(out["stored_seconds"][f"{a}/B"]["sum"] for a in ARMS) / 3600, 2),
                        "option_A2b_single_dual_capture_run_surcharge_task_hours": r2(sur_s / 3600, 2), "option_A2b_with_margin": r2(sur_s * S7_MARGIN / 3600, 2)}
    # (2) the run that completes task 1 for the shipped scans (arms T2, T6s, T6; C0 only): corrfit_dual_run, auto run with plane capture + forced-carve run on the gate-off scenes
    tot = 0.0
    det = {}
    for a in ("T2", "T6s", "T6"):
        auto_s = out["stored_seconds"][f"{a}/B"]["sum"]
        off_s = out["stored_seconds"][f"{a}/B"]["sum_gate_off"] + n_off[a] * S7_P[a]
        det[a] = {"auto_runs_s": auto_s, "forced_carve_runs_on_gate_off_scenes_s": r2(off_s, 0)}
        tot += auto_s + off_s
    out["completion_run_cost"] = {"detail": det, "task_hours": r2(tot / 3600, 2), "task_hours_with_margin": r2(tot * S7_MARGIN / 3600, 2),
                                  "basis": "stored run.seconds (plates) of the shipped rung-B runs: sum over scenes of the auto run, plus the gate-off scenes again with the carve time (section 7 P-rung times) added"}
    return out


# ---------------------------------------------------------------------------------------------------------- rendering
def md_table(head, rows):
    L = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    L += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return L


def tf(t, d=1):
    return "n/a" if t is None else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def render_summary(res: dict) -> list[str]:
    T1, T2, T3 = res["task1"], res["task2"], res["task3"]
    pol = T1["t0_three_policies_B"]["policies"]
    cs = T2["sigma"]["per_arm_rung"]
    tl, tc = T2["tilt_T0"], T3["runtime"]["twin_cost"]
    fl = T2["sigma"]["flipped_scenes"]
    maxP = max(r[f"sigma_{a}_P"] for a in fl for r in fl[a])
    nfl = sum(len(fl[a]) for a in fl)
    bp = T2["sigma"]["B_minus_P"]
    cc = T3["runtime"]["completion_run_cost"]
    st = T1["stratified_B"]
    n_off_runs = sum(v["n_gate_off"] for v in cs.values())
    mx_t2_demo = max(abs(r["diff_mm"]) for r in T2["pilot_demo"]["rows"] if r["arm"] == "T2")
    only_sigma = all(set(v) <= {"sigma outside range"} for v in T2["sigma"]["gate_off_reasons"].values())
    assert only_sigma and n_off_runs == sum(sum(v.values()) for v in T2["sigma"]["gate_off_reasons"].values())
    return ["## Summary", "",
            f"* **Task 1: the table cannot be computed offline for T2, T6s, T6 at rung B.** Every item row holds one volume, the one of the estimator the gate chose; no file holds the other (section 1). Only T0 has both (committed dual-estimator run of the same scans): median strict APE / signed bias at rung B, shipped gate {pol['shipped']['ape'][0]:.1f} / {pol['shipped']['signed'][0]:.1f}, always carve {pol['carve']['ape'][0]:.1f} / {pol['carve']['signed'][0]:.1f}, always plane {pol['plane']['ape'][0]:.1f} / {pol['plane']['signed'][0]:.1f} % (66 items, section 1.4). At rungs P and NP every item of every arm is on the carve path, so always carve = shipped there and the published contrasts (T6 - T2: P {tf(T1['reproduction_1_1']['contrasts']['T6-T2/P']['delta_ape'])}, NP {tf(T1['reproduction_1_1']['contrasts']['T6-T2/NP']['delta_ape'])}) are the always-carve contrasts without pose error.",
            f"* The reproduction gate holds: the shipped-gate rows through `eval.lowring_agg` equal `summary.json` (max difference {T1['reproduction_1_1']['max_abs_diff_vs_summary_json']:.0e}) and the {T1['reproduction_1_1']['docs_rows_checked']} rows of docs/LOW_RING.md section 1.1 as text.",
            f"* What the shipped rows already show at B (section 1.5, descriptive): the T2 scenes that flipped to plane gain ({st['T2']['carve -> plane']['ape_T0'][0]:.1f} -> {st['T2']['carve -> plane']['ape_arm'][0]:.1f} median APE); at T6 / T6s the scenes that stay on carve change little (median Delta {st['T6']['carve -> carve']['delta_ape'][0]:+.1f} / {st['T6s']['carve -> carve']['delta_ape'][0]:+.1f}, intervals include 0), the flipped scenes swap a {st['T6']['carve -> plane']['signed_T0'][0]:+.1f} % median bias for a {st['T6']['carve -> plane']['signed_arm'][0]:+.1f} % one (T6) with little change of the median APE ({st['T6']['carve -> plane']['ape_T0'][0]:.1f} -> {st['T6']['carve -> plane']['ape_arm'][0]:.1f}), and the scenes that were already plane under T0 and stay plane lose most (median item APE change {st['T6']['plane -> plane']['item_median_ape_change'][0]:+.1f} at T6, {st['T6s']['plane -> plane']['item_median_ape_change'][0]:+.1f} at T6s). The rows cannot say what carve would have done there.",
            f"* **Task 2, the gate** (`volume.py:585-598`): carve iff at least 8 views, largest azimuth gap about the food centre at most 210 deg, sigma in [0.3, 12] mm; one decision per scan; sigma (`volume.py:553-572`) = 1.4826 x median |observed - predicted table depth| about zero within +-20 mm of the fitted support plane, pooled over ALL frames after the in-run pose refinement, no elevation filter. Every gate-off scene ({n_off_runs} of the 252 runs, all at rung B) is off because of sigma.",
            f"* **Sigma per arm** (stored, median over 21 plate scenes): rung B {cs['T0/B']['median']:.2f} / {cs['T2/B']['median']:.2f} / {cs['T6s/B']['median']:.2f} / {cs['T6/B']['median']:.2f} mm for T0 / T2 / T6s / T6 ({cs['T0/B']['n_above_12mm']} / {cs['T2/B']['n_above_12mm']} / {cs['T6s/B']['n_above_12mm']} / {cs['T6/B']['n_above_12mm']} scenes above 12 mm); rung P (GT poses) {cs['T0/P']['median']:.2f} / {cs['T2/P']['median']:.2f} / {cs['T6s/P']['median']:.2f} / {cs['T6/P']['median']:.2f} mm, none above 12 mm. B - P: {bp['T0']['median_diff_mm'][0]:.1f} / {bp['T2']['median_diff_mm'][0]:.1f} / {bp['T6s']['median_diff_mm'][0]:.1f} / {bp['T6']['median_diff_mm'][0]:.1f} mm. All {nfl} flipped scene-arm cases have sigma at P below {maxP + 0.05:.1f} mm. So the low frames do not raise sigma with GT poses; the rise at B is the pose error acting on the estimate.",
            f"* On T0 (committed dual table) sigma follows the tilt of the fitted plane (Spearman {tl['spearman_sigma_vs_tilt']}); {tl['gate_off_scenes_with_fallback']} of {tl['gate_off_scenes']} gate-off scenes have the 2-deg gravity fallback (median sigma {tl['median_sigma_fallback_mm']} mm with it, {tl['median_sigma_no_fallback_mm']} without): the gate's sigma is mostly a pose-frame statistic.",
            f"* **Recompute for frame subsets**: possible without a render. A runtime hook on `foodscan.volume.depth_noise_sigma` reproduces the stored sigma (T2: to {mx_t2_demo:.0e} mm) and gives sigma for the stock 24, the low 8 or an elevation split; demonstrated on the local pilot plates (section 2.4).",
            f"* **Forcing the estimator**: `--kw '{{\"volume\": \"carve\"}}'` on `eval.lowring_run` / `surfbias_run` / `par_posereal_run`; the dual-estimator arm used `volume=carve` through `eval.corrfit_dual_run --force-all`. Never `volume=plane` for a plane twin (it turns off the pose refinement).",
            f"* **Cost**: the run that completes task 1 for the shipped scans (dual runner, T2 / T6s / T6) {cc['task_hours']:.1f} task-hours; the twins of A2 {tc['total_task_hours']:.1f} task-hours ({tc['total_task_hours_with_margin']:.1f} with the section 7 margin).", ""]


def render(res: dict) -> str:
    T1, T2, T3 = res["task1"], res["task2"], res["task3"]
    inv, rep, pth, t0p, strat = T1["inventory"], T1["reproduction_1_1"], T1["paths"], T1["t0_three_policies_B"], T1["stratified_B"]
    L = ["# Gate-fixed twins, offline part (PAR / posereal side task)", "",
         "Script: `results/par_posereal/scripts/gate_fixed_offline.py` (all numbers below are its output, `gate_fixed_offline.json` holds them; statistics by import of `eval.lowring_agg`: 2000 scene resamples, seed 0).",
         "Scope: plates only (21 scenes, 66 items), DEV, GT masks, correction off, simulated `iphone_v2`. Evidence labels: [C] committed file, [U] uncommitted read-only file (`/home/nate/data/foodseg_main/lowring/`), [S] committed copy of a local scratch run.", ""]
    L += render_summary(res)
    L += ["## 1. Task 1: can the shipped-gate / always-carve / always-plane table be computed offline?", "",
          "**No, not for T2, T6s and T6 at rung B.** The rows hold ONE final volume per item, the one of the estimator the gate chose; the other estimator was never run for that item. What exists:", ""]
    L += [f"* `results/lowring/dev/items.csv` [C]: columns `arm, rung, scene, id, name, kind, path, convexity, gt_ml, total_ml, ape, signed, hidden, far, bottom_vis, hidden_model, shell, top, side, support, neighbour, deep` (`total_ml` = V_final - V_gt of the shipped path; `path` = carve | plane). The other per-item files under `results/lowring/` ({', '.join(k.split('/')[2] for k in T1['other_files'])}: `items.csv`) have the same columns (flags: {', '.join(str(v['same_columns_as_dev']) for v in T1['other_files'].values())}; columns naming plane / carve / env: {sorted({c for v in T1['other_files'].values() for c in v['columns_with_plane_or_carve_or_env']})}); `pilot/` holds QA json and contact sheets only.",
          f"* The {inv['n_run_jsons']} plate run JSONs [U] (4 arms x 3 rungs x 21 scenes) carry {inv['n_item_keys']} fields per item; the volume fields are `v_final_ml` (= `total_ml` + `gt_ml` to {inv['max_abs_diff_vfinal_minus_gt_vs_total_ml']:.1e} mL), `carve_raw_ml`, `survivors_ml`, `removed_by_carve_ml`, `shell`, `hidden_model`, `mesh_closing`, and truth-side `true_grid_ml`, `hull_ml`, `true_prism_waste_ml` (+ shape features `ft_*`, camera features `v_minel, v_el5, v_frac40, v_n`).",
          f"  - on a carve-path item ({inv['n_item_rows']['carve']} rows): `v_final_ml` = the carved volume (`carve_raw_ml` + `shell` + `hidden_model`); `survivors_ml` + `removed_by_carve_ml` is the candidate prism. The plane-closing volume is NOT stored: no field `volume_plane_ml`, `volume_envelope_ml`, `v_plane` exists (`has_plane_volume_on_carve_rows` = {inv['has_plane_volume_on_carve_rows']}); `run_meal` computes the envelope for every item (`volume.py:896-920`) but `surfbias_run` keeps only `volume_ml` and the carve fields (`surfbias_run.py:359-361`).",
          f"  - on a plane-path item ({inv['n_item_rows']['plane']} rows): `v_final_ml` = underside-corrected plane-closing volume; `carve_raw_ml` = `survivors_ml` is the cell-max cap prism with EVERY candidate kept (`removed_by_carve_ml` = {inv['plane_rows_max_abs_removed_by_carve_ml']:.0f} on all of them; max |carve_raw - survivors| = {inv['plane_rows_max_abs_carve_raw_minus_survivors_ml']:.0f}), because the carve never ran: the gate sets `carve_views = None` (`run_meal.py:279, 298-300`) and `surfbias_run.score_scene` fills `carve_raw_ml` with the cap prism (`surfbias_run.py:305-308`). The envelope is `v_final_ml - hidden_model`; no carved volume exists.",
          f"  - `kw` is `{{}}` in all {inv['n_run_jsons']} runs: no run forced an estimator. The gate decides per scan: {inv['scene_runs_with_mixed_paths']} of {inv['n_run_jsons']} scene runs have mixed paths.",
          "* The rungs do not substitute: at P (GT poses) and NP (GT poses, clean depth, carve forced by the rung, `volseg_run.py:43`) every item is on the carve path in every arm (table 1.3), but those are other sensing conditions, not rung B.",
          "* Only T0 has both estimators at rung B: the dual-estimator run of the 40 DEV scenes (`results/corrfit_dual/dual_dev_items.csv` [C]) was made on the stock scans, which are the T0 scans; section 1.4.", ""]
    L += ["### 1.1 Reproduction gate: the shipped-gate rows through `eval.lowring_agg` reproduce docs/LOW_RING.md section 1.1", "",
          f"`paired_delta` / `boot_stat` on `items.csv` against `results/lowring/dev/summary.json`: max |difference| over every printed point and interval limit (arms vs T0 and the T6-T2, T6s-T6 contrasts, 3 rungs) = {rep['max_abs_diff_vs_summary_json']:.1e}; the {rep['docs_rows_checked']} rows of the table of docs/LOW_RING.md:148-156 compared as text: {len(rep['docs_row_mismatches'])} mismatches.", ""]
    rows = []
    for arm in ("T2", "T6s", "T6"):
        for g in RUNGS:
            rows.append(rep["rows"][f"{arm}/{g}"]["md_row"])
    L += md_table(["arm", "rung", "n", "APE arm (T0 on the same items)", "Delta APE [CI]", "signed arm (T0)", "Delta signed [CI]"], rows) + [""]
    L += ["### 1.2 Table: arm x gate policy (median strict APE % / signed bias %, scene-clustered 95 % intervals)", "",
          "Shipped gate = the rows of 1.1. Always carve and always plane need a second run per item; `NOT COMPUTABLE` means no file holds it.", ""]
    rowsT = []
    cnt = pth["counts"]
    for a in ARMS:
        for g in RUNGS:
            c = cnt[f"{a}/{g}"]
            if a == "T0":
                sh = rep["T0"][g]
                shp = f"{tf(sh['ape'])} / {tf(sh['signed'])}"
            else:
                r_ = rep["rows"][f"{a}/{g}"]
                shp = f"{tf(r_['ape_arm'])} / {tf(r_['signed_arm'])}"
            if g == "B" and a == "T0":
                pol = t0p["policies"]
                car = f"{tf(pol['carve']['ape'])} / {tf(pol['carve']['signed'])} [C]"
                pla = f"{tf(pol['plane']['ape'])} / {tf(pol['plane']['signed'])} [C]"
            elif g == "B":
                car = pla = "NOT COMPUTABLE"
            else:
                car = "= shipped (all items carve, no flip)"
                pla = "NOT COMPUTABLE"
            rowsT.append([a, g, c["carve"] + c["plane"], f"{c['carve']} / {c['plane']}", shp, car, pla])
    L += md_table(["arm", "rung", "n", "paths carve / plane", "shipped gate", "always carve", "always plane"], rowsT) + [""]
    L += ["Paired differences (points; negative = first arm better):", ""]
    cr = rep["contrasts"]
    rowsC = []
    for g in RUNGS:
        t2t0 = rep["rows"][f"T2/{g}"]
        t6t2 = cr[f"T6-T2/{g}"]
        same = "= shipped (no flip at this rung)" if g != "B" else "NOT COMPUTABLE"
        rowsC.append([f"T2 - T0", g, tf(t2t0["delta_ape"]), same, "NOT COMPUTABLE"])
        rowsC.append([f"T6 - T2", g, tf(t6t2["delta_ape"]), same, "NOT COMPUTABLE"])
    L += md_table(["contrast", "rung", "shipped gate: Delta APE [CI]", "always carve", "always plane"], rowsC) + [""]
    L += ["### 1.3 Path counts and flips against T0 (all flips are carve -> plane; they equal the audit `results/par_claims/lowring_recompute/01_main.json`)", ""]
    rowsP = []
    for a in ARMS:
        rowsP.append([a] + [f"{cnt[f'{a}/{g}']['carve']} / {cnt[f'{a}/{g}']['plane']}" for g in ("B", "P", "NP")] + ["-" if a == "T0" else f"{pth['flips_vs_T0_B'][a]['carve_to_plane']} carve->plane, {pth['flips_vs_T0_B'][a]['plane_to_carve']} plane->carve of {pth['flips_vs_T0_B'][a]['n']} (equal to audit: {pth['flips_vs_T0_B'][a]['equal_to_audit']})"])
    L += md_table(["arm", "B carve / plane", "P carve / plane", "NP carve / plane", "flips vs T0 at B"], rowsP) + [""]
    L += ["### 1.4 T0 at rung B under the three policies (the only arm with both estimators; 66 plate items)", "",
          f"Source {t0p['source']}. Reproduction: the dual run's stock volume equals the lowring T0 rung-B `v_final` to {t0p['max_abs_diff_dual_v_stock_vs_T0_B_vfinal_ml']:.1e} mL (max over {t0p['n_items']} items), same item set ({len(t0p['unmatched'])} unmatched), same path ({t0p['path_mismatches']} mismatches), same truth (max |diff| {t0p['max_abs_diff_gt_ml']:.1e} mL).", ""]
    pol = t0p["policies"]
    rowsA = []
    for p in ("shipped", "carve", "plane"):
        x = pol[p]
        rowsA.append([p, tf(x["ape"]), tf(x["signed"]), "-" if p == "shipped" else tf(x["delta_ape_vs_shipped"]), "-" if p == "shipped" else tf(x["delta_signed_vs_shipped"]),
                      "-" if p == "shipped" else f"{x['share_items_improved_vs_shipped']:.2f} / {x['share_items_worse_vs_shipped']:.2f}"])
    L += md_table(["policy", "median APE [CI]", "median signed [CI]", "Delta APE vs shipped [CI]", "Delta signed vs shipped [CI]", "items better / worse"], rowsA) + [""]
    rowsB = []
    for k, v in t0p["by_branch"].items():
        rowsB.append([k, v["n_items"], v["n_scenes"]] + [f"{v[p]['median_ape']:.1f} / {v[p]['median_signed']:.1f}" for p in ("shipped", "carve", "plane")])
    L += md_table(["T0 items where", "items", "scenes", "shipped APE / signed", "carve APE / signed", "plane APE / signed"], rowsB) + [""]
    L += ["On the stock scans the plane-closing estimator is not the worse one at rung B, and the gate sends plane-path scenes to it: forcing carve is not a neutral fix (it moves T0 itself); the twins isolate the gate, they do not repair it.", ""]
    L += ["### 1.5 What the shipped rows already show at rung B (descriptive; groups are outcomes of the gate, so not the gate-fixed contrast)", "",
          "Items grouped by (path under T0 -> path under the arm); the gate decides per scan, so every group is a set of whole scenes. APE medians with scene-clustered intervals (few scenes per group: wide); Delta = median APE arm - median APE T0 on the same items; volume change = 100 (V_arm - V_T0) / V_gt per item (median).", ""]
    rowsS = []
    for arm in ("T2", "T6s", "T6"):
        for grp, v in strat[arm].items():
            if grp.startswith("_"):
                continue
            rowsS.append([arm, grp, f"{v['n_items']} / {v['n_scenes']}", f"{tf(v['ape_arm'])} ({tf(v['ape_T0'])})", tf(v["delta_ape"]), f"{v['signed_arm'][0]:.1f} ({v['signed_T0'][0]:.1f})", tf(v["item_median_volume_change_pct_of_Vgt"]),
                          tf(v["item_median_ape_change"]), f"{v['share_items_worse']:.2f}", f"{v['sum_item_ape_change']:+.0f} ({100 * v['sum_item_ape_change_over_all_66_share']:.0f} %)"])
    L += md_table(["arm", "path T0 -> arm", "items / scenes", "APE arm (T0) [CI]", "Delta APE [CI]", "signed arm (T0)", "item volume change % of V_gt [CI]", "item APE change [CI]", "share items worse", "sum of item APE changes (share of the arm's total)"], rowsS) + [""]
    s2, s6s, s6 = strat["T2"], strat["T6s"], strat["T6"]
    L += ["Reading (descriptive, not a test; the groups are outcomes of the gate and differ in exported-pose tilt, section 2.3):",
          f"* T2: the {s2['carve -> plane']['n_scenes']} scenes whose gate flipped GAIN (median APE {s2['carve -> plane']['ape_T0'][0]:.1f} -> {s2['carve -> plane']['ape_arm'][0]:.1f} on those {s2['carve -> plane']['n_items']} items, signed {s2['carve -> plane']['signed_T0'][0]:+.1f} -> {s2['carve -> plane']['signed_arm'][0]:+.1f}), as 1.4 predicts for a switch to the plane estimator on stock-like frames; the scenes that were plane under T0 and stay plane lose a little ({s2['plane -> plane']['delta_ape'][0]:+.1f}).",
          f"* T6s and T6: the scenes that stay on the carve path change little (median Delta APE {s6s['carve -> carve']['delta_ape'][0]:+.1f} / {s6['carve -> carve']['delta_ape'][0]:+.1f} with intervals that include 0, mean item APE change {s6s['carve -> carve']['mean_item_ape_change']:+.1f} / {s6['carve -> carve']['mean_item_ape_change']:+.1f} points); the flipped scenes change the sign of the bias (carve over-estimates, plane under-estimates; volume change {s6['carve -> plane']['item_median_volume_change_pct_of_Vgt'][0]:.0f} % of V_gt at T6) with a small median APE change ({s6s['carve -> plane']['item_median_ape_change'][0]:+.1f} / {s6['carve -> plane']['item_median_ape_change'][0]:+.1f}) but a positive mean ({s6s['carve -> plane']['mean_item_ape_change']:+.1f} / {s6['carve -> plane']['mean_item_ape_change']:+.1f} per item); the scenes that were already plane under T0 and stay plane lose the most per item (median {s6s['plane -> plane']['item_median_ape_change'][0]:+.1f} / {s6['plane -> plane']['item_median_ape_change'][0]:+.1f}, mean {s6s['plane -> plane']['mean_item_ape_change']:+.1f} / {s6['plane -> plane']['mean_item_ape_change']:+.1f}). Shares of the summed item APE change (T6s / T6): flipped {100 * s6s['carve -> plane']['sum_item_ape_change_over_all_66_share']:.0f} / {100 * s6['carve -> plane']['sum_item_ape_change_over_all_66_share']:.0f} %, plane to plane {100 * s6s['plane -> plane']['sum_item_ape_change_over_all_66_share']:.0f} / {100 * s6['plane -> plane']['sum_item_ape_change_over_all_66_share']:.0f} %, carve to carve {100 * s6s['carve -> carve']['sum_item_ape_change_over_all_66_share']:.0f} / {100 * s6['carve -> carve']['sum_item_ape_change_over_all_66_share']:.0f} % ({s6s['plane -> plane']['n_items']} of {sum(v['n_items'] for k, v in s6s.items() if not k.startswith('_'))} / {s6['plane -> plane']['n_items']} of {sum(v['n_items'] for k, v in s6.items() if not k.startswith('_'))} items are plane to plane).",
          f"* So the plane-closing estimator is worse on the long scans than on T0 for the very scenes it already served under T0 (no flip involved: Delta APE {tf(s6s['plane -> plane']['delta_ape'])} at T6s, {tf(s6['plane -> plane']['delta_ape'])} at T6, {s6['plane -> plane']['n_scenes']} scenes), and a flip is not harmful in itself (T2). The rows cannot say whether always-carve would remove the T6 loss: that needs the second estimator's volume (1.6) or the twins.", ""]
    L += ["### 1.6 What run completes task 1", "",
          "One CPU run on the shipped scans of T2, T6s, T6 at rung B (T0 is done, 1.4): `eval.corrfit_dual_run --paths --list <set TAB scan dir, plates21> --out <one dir per arm> --poses pipeline --depth pipeline --masks gt` on `$S/lowring/arms/<arm>/scans/<scene>` (the output file is `<out>/<tag>/<scene>.json`, so one `--out` per arm). It runs the stock stage with `volume=auto` while recording `volume_plane_ml` (the plane-closing volume of every item, `corrfit_dual_run.py:27-49`) and a second run with `volume=carve` on every scene whose gate said plane (`--force-all`: on every scene), giving per item `v_stock`, `v_carve`, `v_plane`, `v_env` and the gate record (`corrfit_dual_run.py:96-108`); it reproduced the stock volume bit for bit on the 40 DEV scenes (`docs/CORRECTION_REFIT.md` D.3). The table of 1.2 and the flipped-item changes then follow from these rows with the same `eval.lowring_agg` calls. Cost: " +
          f"{T3['runtime']['completion_run_cost']['task_hours']:.1f} task-hours ({T3['runtime']['completion_run_cost']['task_hours_with_margin']:.1f} with the 25 % margin of section 7), from the stored run seconds ({T3['runtime']['completion_run_cost']['basis']}).", ""]
    # ---- task 2
    L += ["## 2. Task 2: how the gate decides, and what is stored", ""]
    L += ["| item | fact | source (checked against the source at run time: `line_checks`) |", "|---|---|---|"]
    for r in T2["gate_facts"]:
        L.append(f"| {r[0]} | {r[1]} | {r[2]} |")
    L += [""]
    cs = T2["sigma"]["per_arm_rung"]
    L += ["### 2.1 The gate's noise estimate per arm and rung (stored: `run.carve.sigma_mm` of every run JSON [U]; median over the 21 plate scenes with a scene-clustered interval; gate off = sigma above 12 mm)", ""]
    rowsG = []
    for a in ARMS:
        for g in RUNGS:
            c = cs[f"{a}/{g}"]
            rowsG.append([a, g, tf(c["median_ci"], 2), f"{c['q25']:.2f} - {c['q75']:.2f}", f"{c['min']:.2f} - {c['max']:.2f}", f"{c['n_above_12mm']} of {c['n_scenes']}", c["n_gate_on"], f"{c['margin_mm_median']:.2f}"])
    L += md_table(["arm", "rung", "sigma median [CI] mm", "IQR", "min - max", "scenes above 12 mm", "gate on (carve)", "carve margin mm (median)"], rowsG) + [""]
    pv = T2["sigma"]["paired_vs_T0"]
    L += ["Paired per-scene differences (mm; median over scenes [scene-clustered CI]); B - P is the part of sigma that exported poses add to the same scan:", ""]
    rowsD = []
    for a in ("T2", "T6s", "T6"):
        rowsD.append([f"{a} - T0"] + [f"{tf(pv[f'{a}/{g}']['median_diff_mm'], 2)} ({pv[f'{a}/{g}']['n_scenes_arm_higher']} of 21 higher)" for g in RUNGS])
    L += md_table(["contrast", "B", "P", "NP"], rowsD) + [""]
    bp = T2["sigma"]["B_minus_P"]
    L += md_table(["arm", "sigma_B - sigma_P, median [CI] mm", "scenes where B is higher"], [[a, tf(bp[a]["median_diff_mm"], 2), f"{bp[a]['n_scenes_B_higher']} of 21"] for a in ARMS]) + [""]
    gr = T2["sigma"]["gate_off_reasons"]
    L += ["Why the gate said plane (reason strings of `run.carve.why`): " + "; ".join(f"{k}: {v}" for k, v in gr.items() if v) + ". Every gate-off scene is off because sigma is above 12 mm, never the view count or the azimuth gap.", ""]
    L += ["Scenes whose gate flipped carve (T0) -> plane (arm) at rung B, with sigma at B and P (mm):", ""]
    rowsF = []
    for a in ("T2", "T6s", "T6"):
        for r in T2["sigma"]["flipped_scenes"][a]:
            rowsF.append([a, r["scene"], r["sigma_T0_B"], r[f"sigma_{a}_B"], r["sigma_T0_P"], r[f"sigma_{a}_P"]])
    L += md_table(["arm", "scene", "sigma T0 B", "sigma arm B", "sigma T0 P", "sigma arm P"], rowsF) + [""]
    dr = T2["sigma"].get("sigma_B_vs_pose_drift")
    if dr:
        L += ["### 2.2 Sigma at rung B against the exported-pose drift of the scan (`gtcheck/<arm>.json` [U], raw frame-0-anchored error; Spearman over the 21 scenes of each arm)", ""]
        L += md_table(["arm", "median drift translation mm", "median drift rotation deg", "rho(sigma_B, translation)", "rho(sigma_B, rotation)"],
                      [[a, dr[a]["median_drift_t_mm"], dr[a]["median_drift_rot_deg"], dr[a]["spearman_vs_drift_t_mm_med"], dr[a]["spearman_vs_drift_rot_deg_med"]] for a in ARMS] +
                      [["pooled (84 scans)", "", "", dr["pooled_84_scans"]["spearman_vs_drift_t_mm_med"], dr["pooled_84_scans"]["spearman_vs_drift_rot_deg_med"]]]) + [""]
    tl = T2["tilt_T0"]
    L += ["### 2.3 What sigma measures at rung B (T0, committed dual table)", "",
          f"Of the {tl['n_scenes']} plate scenes, {tl['n_gravity_fallback']} have a fitted support plane more than 2 deg off gravity, so `fit_support_plane_info` replaces it by the gravity-aligned plane through the lowest band (`volume.py:157-160`, `max_tilt_deg = 2.0`); median sigma {tl['median_sigma_fallback_mm']} mm with that fallback against {tl['median_sigma_no_fallback_mm']} mm without; Spearman(sigma, tilt) = {tl['spearman_sigma_vs_tilt']}; the {tl['gate_off_scenes']} gate-off scenes all have the fallback ({tl['gate_off_scenes_with_fallback']} of {tl['gate_off_scenes']}); {tl['fallback_scenes_with_gate_on']} fallback scenes still passed the gate (sigma below 12 mm). The residual that sigma measures is the table pixels' distance to a plane that no longer matches the tilted fused table: a pose-frame artefact (the simulator's poses have no gravity anchor; `docs/POSE_REALISTIC.md:27, 131`), not sensor noise (sigma at P is 3-4 mm). Source: {tl['source']}.", ""]
    dm = T2["pilot_demo"]
    L += ["### 2.4 Recompute for subsets of frames: demonstrated locally (CPU, no new render)", "",
          f"A runtime hook on `foodscan.volume.depth_noise_sigma` inside an otherwise unmodified rung-B / rung-P run of the local pilot plate scans records the per-view residuals of the very views and plane the gate used. {dm['source']}. Local sigma (all frames) against the stored cluster run: ", ""]
    rowsM = []
    for r in dm["rows"]:
        ss = r["subset_sigma_mm"]
        rowsM.append([r["arm"], r["scene"], r["rung"], r["n_views"], f"{r['sigma_local_mm']:.3f}", f"{r['sigma_stored_cluster_run_mm']:.3f}", f"{r['diff_mm']:+.4f}", f"{ss.get('all')}", ss.get("stock24 (frames 0-23)", "-"), ss.get("low8 (frames 24-31)", "-"),
                      ss.get("elev>=35", "-"), ss.get("elev<35", "-"), r["plane_tilt_deg"], r["gravity_fallback"], r["gate_on_local"]])
    L += md_table(["arm", "scene", "rung", "views", "sigma local mm", "sigma stored mm", "diff mm", "all", "stock 24", "low 8", "elev >= 35", "elev < 35", "plane tilt deg", "gravity fallback", "gate on"], rowsM) + [""]
    mx_t2 = max(abs(r["diff_mm"]) for r in dm["rows"] if r["arm"] == "T2")
    mx_t0 = max(abs(r["diff_mm"]) for r in dm["rows"] if r["arm"] == "T0")
    same_gate = all(r["gate_on_local"] == r["gate_on_stored"] for r in dm["rows"])
    L += [f"T2 rows reproduce the stored cluster value to {mx_t2:.0e} mm, so the local environment is faithful to the cluster run; the T0 rows differ by up to {mx_t0:.0e} mm, which then comes from the scan files (the local T0 pilot scan is the re-render of the stock scan the cluster run used, `docs/LOW_RING.md:115-122`). The gate verdict equals the stored one in all {len(dm['rows'])} runs: {same_gate}.", ""]
    # ---- task 3 inputs
    L += ["## 3. Cost of the twins and the draft amendment A2", ""]
    tc = T3["runtime"]["twin_cost"]
    L += [f"* Twins of C0, G, RF (refinement on) on T0, T2, T6s, T6 at rung B: {tc['runs_per_scene']} runs per scene, {tc['runs_total']} runs. Section 7 basis (`docs/POSE_REALISTIC.md:228`): {tc['section7_B_seconds_per_scene_all_arms']} s per scene and condition over the four arms -> 3 x {tc['section7_B_seconds_per_scene_all_arms']} s x 21 scenes = **{tc['base_task_hours']} task-hours**; plus the carve itself on the scenes whose shipped gate chose plane (section 7 rung-P times 8 / 8 / 13 / 18 s x the C0 gate-off scene counts {' / '.join(str(tc['gate_off_scenes_C0_B'][a_]) for a_ in ARMS)} (T0 / T2 / T6s / T6) x 3 conditions) {tc['carve_surcharge_task_hours']} h (upper bound if every scene paid it {tc['carve_surcharge_upper_task_hours']} h) = **{tc['total_task_hours']} task-hours** ({tc['total_task_hours_upper']} upper bound); with the 25 % margin of section 7: **{tc['total_task_hours_with_margin']}** ({tc['total_task_hours_upper_with_margin']}). Tier 1 is 7.5 task-hours, so the twins about double it. Cross-check with the measured sums of the stored runs: {tc['measured_basis_total_task_hours']} task-hours for the same 12 runs per scene without the surcharge.",
          f"* Option A2b (not in A2; needs a code change in `par_posereal_run.py`): one forced-carve run per condition that records `volume_plane_ml` through the `item_volume_result` wrapper (`corrfit_dual_run.py:27-49`) and the gate's would-be decision gives shipped, always-carve and always-plane for every item with no second run: only the carve surcharge, {tc['option_A2b_single_dual_capture_run_surcharge_task_hours']} task-hours ({tc['option_A2b_with_margin']} with margin), on top of tier 1 replaced by these runs.", ""]
    L += ["### Draft amendment A2 (text only; `docs/POSE_REALISTIC.md` is not edited)", ""]
    L += T3["amendment_A2"]
    L += ["", "## 4. What was not checked", ""]
    L += [f"* {x}" for x in res["not_checked"]]
    L += [""]
    return "\n".join(L)


def amendment_text(res: dict) -> list[str]:
    T1, T2, T3 = res["task1"], res["task2"], res["task3"]
    tc = T3["runtime"]["twin_cost"]
    cs = T2["sigma"]["per_arm_rung"]
    t0p = T1["t0_three_policies_B"]["policies"]
    sig_all = {a: cs[f"{a}/B"] for a in ARMS}
    t = []
    t.append("**A2 (2026-12-04, planner request; written before any twin scan, job or number of this study exists: planner to confirm at commit).** Descriptive supplement; sections 4 and 5 and the labels are unchanged.")
    t.append("")
    cnt, fl_ = T1["paths"]["counts"], T1["paths"]["flips_vs_T0_B"]
    t.append(f"1. **Why.** At rung B the plane-closing path holds {cnt['T0/B']['plane']} of 66 items under T0, {cnt['T2/B']['plane']} under T2, {cnt['T6s/B']['plane']} of 65 under T6s and {cnt['T6/B']['plane']} of 66 under T6; the flips against T0 ({fl_['T2']['carve_to_plane']} for T2, {fl_['T6s']['carve_to_plane']} for T6s, {fl_['T6']['carve_to_plane']} for T6) are all carve -> plane (`results/par_claims/lowring_recompute/01_main.json`, `path_flips_B`; claim C08 of `results/par_claims/lowring.md`). The rows do not say whether the estimator switch or the pose error carries the loss: they hold one volume per item (`results/par_posereal/gate_fixed_offline.md` section 1). A2 adds the runs that can.")
    t.append("2. **Twins.** `C0c`, `Gc`, `RFc` = the conditions C0, G, RF of section 2.3 with the estimator fixed to carve, on T0, T2, T6s, T6, rung B, refinement on, same scans / variants / GT masks / oracle names / correction off / plates (12 runs per scene, 252 in total). Tag `<arm>__<cond>c`; results `$S/par/out/<arm>__<cond>c/B/...`.")
    t.append("3. **Exact runner option.** `--kw '{\"volume\": \"carve\"}'` on `eval.par_posereal_run` (in `par_vol.sbatch` the line `KW='{}'; [ \"$REFINE\" = off ] && ...` gets `KW='{\"volume\": \"carve\"}'` for a twin; refinement-off twins would be `{\"pose_refine\": false, \"volume\": \"carve\"}`). Path: `par_posereal_run.main` -> `lowring_run.main` -> `surfbias_run.main --kw` (`surfbias_run.py:376, 392`) -> `volseg_run.run_one`, `kw = {**rung_spec(rung), **kw_extra}` (`volseg_run.py:148`) -> `run(..., **{\"volume\": \"auto\", **kw})` (`:167`) -> `carve_plan` returns `(True, \"forced\")` (`volume.py:610`) and `regate()` returns at once (`run_meal.py:288`). The dual-estimator arm of `CORRECTION_REFIT.md` D used the same `volume=carve` (`corrfit_dual_run.py:88`, flag `--force-all`, `:102, :133`); `--force-all` belongs to that runner, not to this one. **Do not use `volume=plane` for a plane twin**: it also switches off pose refinement and support-local (`run_meal.py:161, 193-196`), so it is not the plane path of the shipped run. Code to touch: `eval.par_posereal plan` must emit the twin rows (a `c` suffix of the condition, `KW` chosen from it) and `par_vol.sbatch` read it; nothing in `foodscan/`, `eval.lowring_run`, `eval.surfbias_run` or `eval.volseg_run` changes.")
    t.append("4. **Gate G4 (graded like G2 / G3, no label).** On every scene whose shipped C0 / G / RF run chose carve, the twin's `total_ml` equals the shipped run's per item to 1e-6 mL (bit for bit on DEV-40, `CORRECTION_REFIT.md` D.3), every twin item has `path` carve, and the twin's `run.carve.sigma_mm` equals the shipped one. A failure stops the twin table (no number is read).")
    t.append("5. **Reported, descriptive only** (`eval.lowring_agg` by import, 2000 scene resamples, seed 0; no threshold, no label, no flag): per arm and condition the median APE and signed bias of the twin next to the shipped condition, with the paired difference twin - shipped on the same items; the share of items whose shipped path is plane (the only items a twin changes) and, for those items only, the per-item change of volume (mL, % of V_gt) and of APE; the contrasts T2 - T0, T6 - T2 and T6s - T6 within C0c, Gc, RFc next to the same contrasts under the shipped gate. The reading rule of section 5 reads the shipped conditions only.")
    t.append(f"6. **Gate noise estimate, steep frames against all frames (new table).** For every run (twins included) a runtime hook on `foodscan.volume.depth_noise_sigma` (module global read at call time inside `carve_plan`; no file of `foodscan/` edited; value returned unchanged; demonstrated in `results/par_posereal/scripts/gate_sigma_pilot_demo.py`) writes into the sidecar the residual histogram per view (|observed - predicted| table depth, 200 bins of 0.1 mm over 0-20 mm, pixel count) of the views and plane the gate used, the camera elevation of every view about the least-squares look-at point, and the plane's tilt against gravity and fallback flag. Per arm and condition the table gives, as median [scene-clustered CI] over the 21 scenes: sigma(all frames) (= the gate's value; checked against `run.carve.sigma_mm` to 0.05 mm), sigma(steep), sigma(low), the number of scenes above 12 mm with all frames and with steep frames only, and the paired difference sigma(all) - sigma(steep). Steep = T0 all 24 frames, T2 the stock 24 (frames 0-23, by construction of the arm), T6 and T6s (no stock frame) the frames at true elevation >= 35 deg (spec GT, `gsr_common.spec_gt_poses`; the 15 and 30 deg rings are below, the floor of the stock ring is `docs/LOW_RING.md:17`); low = the rest (T2: the 8 appended frames). For every arm the elevation split at 35 deg is reported as well (on the pilot plates it does not coincide with the stock 24 in every scene). No render is needed (scans under `$S/lowring/arms/<arm>/scans`, open item O10); the hook adds under 1 s per scan. Already known without any run (column all frames, C0 = stored rung B, `run.carve.sigma_mm`, 21 plate scenes): median sigma " + ", ".join(f"{a} {sig_all[a]['median']:.2f} mm ({sig_all[a]['n_above_12mm']} scenes above 12 mm)" for a in ARMS) + "; with GT poses (rung P) " + ", ".join(f"{a} {cs[f'{a}/P']['median']:.2f}" for a in ARMS) + " mm and no scene above 12 mm in any arm.")
    t.append(f"7. **Extra task-hours (runtimes of section 7).** Twins: 3 conditions x ({'+'.join(str(v) for v in S7_B.values())} = {sum(S7_B.values())} s) x 21 scenes = {tc['base_task_hours']} task-hours, plus {tc['carve_surcharge_task_hours']} h for the carve on scenes the shipped gate sends to plane closing (rung-P times 8 / 8 / 13 / 18 s, C0 gate-off scene counts {' / '.join(str(tc['gate_off_scenes_C0_B'][a_]) for a_ in ARMS)} for T0 / T2 / T6s / T6) = **{tc['total_task_hours']} task-hours** ({tc['total_task_hours_upper']} if every scene paid the carve), {tc['total_task_hours_with_margin']} with the 25 % margin of section 7: about the cost of tier 1 again (7.5). Same wall time as tier 1 (21 tasks, 16 concurrent, about 45 minutes), same `par_` job names with a `c` suffix, `--nice=2000`. The sigma table costs nothing extra (the hook rides on these runs; without them the steep / low split of the C0 scans would need its own pass over the original scans).")
    t.append(f"8. **What the twins can and cannot say.** Fixing carve is not a repair: on the stock scans at rung B the plane-closing estimator is not the worse one (T0 plates, shipped / always carve / always plane median APE {t0p['shipped']['ape'][0]:.1f} / {t0p['carve']['ape'][0]:.1f} / {t0p['plane']['ape'][0]:.1f} %, signed {t0p['shipped']['signed'][0]:.1f} / {t0p['carve']['signed'][0]:.1f} / {t0p['plane']['signed'][0]:.1f} %, `results/corrfit_dual/dual_dev_items.csv`), and a forced carve on a scene the shipped gate refuses is a pipeline output that no user gets. The twins say what the carve estimator does on the same drifted frames. How the numbers bear on the question, in words and not as a rule: if the T6 - T2 contrast of C0c keeps the sign and size of the shipped +8.4, the switch is not what carries the loss; if it shrinks toward 0, the gate is. Expected, not a result: G and RF should differ little from Gc and RFc (with GT poses no scan flipped at rung P in any arm, 66 of 66 items carve; on T0 every gate-off scene has the gravity fallback, which the anchor of RF should remove: section 2.3 of the offline note), so the twins matter mostly at C0.")
    t.append("9. **Option A2b (planner decision, not part of A2).** A forced-carve run that also records `volume_plane_ml` through the `item_volume_result` wrapper (`corrfit_dual_run.py:27-49`) and the gate's would-be decision (`auto_carve` called with the same arguments) gives shipped, always-carve and always-plane for every item from one run per condition; tier 1 could then be replaced by it at only the carve surcharge on top of tier 1 (" + f"{tc['option_A2b_single_dual_capture_run_surcharge_task_hours']} task-hours). It needs a hook in `par_posereal_run.py` and its own gate (shipped value reproduced from the recorded decision).")
    return t


def build_gate_facts(line_ok: dict) -> list:
    def ok(*keys):
        return "all lines verified" if all(line_ok[k] for k in keys) else "LINE CHECK FAILED: " + ", ".join(k for k in keys if not line_ok[k])
    V, M = "pipeline/foodscan/volume.py", "pipeline/foodscan/run_meal.py"
    return [
        ["decision", "carve is used only if (a) at least 8 views, (b) the largest azimuth gap of the camera positions about the item centre is at most 210 deg, (c) sigma lies in [0.0003, 0.012] m; any failure -> plane closing. The checks run in this order and the reason string says which failed.",
         f"`{V}:585-598` (`auto_carve`; 585 min_views = 8, 586 210.0 and (0.0003, 0.012), 588, 594, 596) " + ok(f"{V}:585", f"{V}:586", f"{V}:588", f"{V}:594", f"{V}:596")],
        ["scope", "one decision per SCAN: `carve_plan` decides once (`run_meal.py:277`), then `regate` re-evaluates it with the centre moved to the mean of the food points (`carve_gate_centre = food`, default), the sigma unchanged (`run_meal.py:284-294`, called at `:407`); all items of a scan share the path.",
         f"`{M}:277, 284-294, 407` " + ok(f"{M}:277", f"{M}:284", f"{M}:291", f"{M}:407")],
        ["sigma", "1.4826 x median |observed - predicted depth| (about ZERO, so pose jitter and tilt inflate it like noise) over table pixels within +-20 mm of the fitted support plane, every 3rd pixel, all views pooled, None below 2001 pixels. Predicted depth = where the ray meets the plane.",
         f"`{V}:553-572` " + ok(f"{V}:553", f"{V}:569", f"{V}:572")],
        ["use of sigma", "also the carve margin: max(1 mm, 1.0 x sigma), so a large sigma that still passes the gate widens the margin.", f"`{V}:547-548, 575-582` " + ok(f"{V}:547", f"{V}:548")],
        ["frames that enter", "ALL frames with tracking state normal (stride 1), pixels with confidence >= 2 (kept unless fewer than 25 % of the returns are, `view_policy`), depth <= 0.8 m, with the poses after the in-run refinement (the exported poses where the refinement refuses); no elevation / steepness filter: a low frame counts like any other. The plane is fitted to the fused cloud of all frames.",
         f"`{M}:143, 274` (stride 1), `loader.py:203-205`, `{V}:497-500`, `{M}:81, 161-182` " + ok(f"{M}:143", f"{M}:274", "pipeline/foodscan/loader.py:205", f"{V}:497", f"{V}:499", f"{M}:81", f"{M}:161", f"{M}:182")],
        ["plane", "a fit more than 2 deg off gravity is replaced by the gravity-aligned plane through the lowest band (flag `gravity_fallback`); on tilted exported poses this mismatches the table and inflates sigma (section 2.3).", f"`{V}:157-160` " + ok(f"{V}:159")],
        ["forcing", "`volume='carve'` -> `carve_plan` returns forced (True); no gate, `regate` is a no-op. `--kw '{\"volume\": \"carve\"}'` reaches it from `eval.lowring_run` / `surfbias_run` / `par_posereal_run`; rung N already sets it (`volseg_run.py:43`).",
         f"`{V}:610`, `{M}:288`, `pipeline/eval/surfbias_run.py:376, 392, 348`, `pipeline/eval/volseg_run.py:43, 148, 167`, `pipeline/eval/lowring_run.py:105`, `pipeline/eval/par_posereal_run.py:157` " +
         ok(f"{V}:610", f"{M}:288", "pipeline/eval/surfbias_run.py:376", "pipeline/eval/surfbias_run.py:392", "pipeline/eval/surfbias_run.py:348", "pipeline/eval/volseg_run.py:43", "pipeline/eval/volseg_run.py:148", "pipeline/eval/volseg_run.py:167", "pipeline/eval/lowring_run.py:105", "pipeline/eval/par_posereal_run.py:157")],
        ["dual runner", "`eval.corrfit_dual_run`: run 1 `volume=auto` with the `volume_plane_ml` wrapper, run 2 `volume=carve` on gate-off scenes, flag `--force-all` for every scene.",
         "`pipeline/eval/corrfit_dual_run.py:27-49, 88, 96-108, 133` " + ok("pipeline/eval/corrfit_dual_run.py:27", "pipeline/eval/corrfit_dual_run.py:88", "pipeline/eval/corrfit_dual_run.py:102", "pipeline/eval/corrfit_dual_run.py:133")],
        ["what is stored", "per scene, every arm x rung run JSON: `run.carve` = {mode, used, why, sigma_mm, margin_mm, gate_centre}; per item `sigma_mm`, `margin_mm`, `path`. NOT stored: the azimuth gap (only inside `why` when the gate passes or fails on it), per-view residuals, the plane's tilt and gravity-fallback flag (`run.support` keeps only the dish block; `par_posereal_run` adds them in its sidecar for new runs).",
         "`pipeline/eval/surfbias_run.py:321, 357-361`"],
    ]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lowring-root", type=Path, default=Path("/home/nate/data/foodseg_main/lowring"))
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    a = ap.parse_args(argv)
    R = load_items(ITEMS_CSV)
    scenes = LA.complete_scenes(R, ARMS, RUNGS)[0]
    scene_list = sorted(scenes)
    assert len(scene_list) == N_SCENES, len(scene_list)
    runs = load_runs(a.lowring_root, scene_list)
    line_ok = {f"{rel}:{ln}": check_line(rel, ln, needle) for rel, ln, needle in LINE_CHECKS}
    res: dict = {"script": "results/par_posereal/scripts/gate_fixed_offline.py", "scenes": scene_list, "n_items_per_arm_rung": {f"{x}/{g}": len([k for k in R[x][g] if k[0] in scenes]) for x in ARMS for g in RUNGS},
                 "line_checks": line_ok, "line_checks_all_ok": all(line_ok.values())}
    t1 = {"answer": "NO: one volume per item (the estimator the gate chose); the other estimator's volume is stored nowhere for T2, T6s, T6 at rung B",
          "inventory": sec_inventory(runs, scene_list), "reproduction_1_1": sec_reproduce(R, scenes), "paths": sec_paths(R, scenes), "t0_three_policies_B": sec_t0_policies(R, scenes), "stratified_B": sec_stratified(R, scenes)}
    t1["other_files"] = sec_other_files()
    t2 = {"gate_facts": build_gate_facts(line_ok), "sigma": sec_sigma(runs, scene_list, a.lowring_root), "tilt_T0": sec_tilt_t0(scenes, runs), "pilot_demo": sec_demo(runs)}
    t3 = {"runtime": sec_runtime(runs, scene_list)}
    res.update(task1=t1, task2=t2, task3=t3)
    res["task3"]["amendment_A2"] = amendment_text(res)
    res["not_checked"] = [
        "Always carve and always plane at rung B for T2, T6s, T6: no file holds them; the run of 1.6 would.",
        "The steep-only sigma for the 21 plate scenes: demonstrated on 2 local pilot plate scenes (T0, T2; rung B and P), not on the cluster scans (they are not in this checkout); T6 / T6s have no pilot plate scan.",
        "Nothing was run on the cluster; the scratch runs are local CPU runs of the shipped stage on the pilot scans (same pipeline fingerprint ff8cacd5..., T2 sigma reproduced to the 12th decimal).",
        "The gate-fixed twins' own numbers, and whether the plane-closing estimator degrades under drift for a reason other than the tilt (section 1.5 is selection-affected).",
        "Section 2.3's tilt table is T0 only (the committed dual table); tilt / fallback of the T2, T6s, T6 scans at rung B is not stored.",
    ]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "gate_fixed_offline.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "gate_fixed_offline.md").write_text(render(res))
    print("wrote", a.out / "gate_fixed_offline.json", "and .md;", "line checks ok:", res["line_checks_all_ok"],
          "| reproduction max diff vs summary.json:", res["task1"]["reproduction_1_1"]["max_abs_diff_vs_summary_json"], "| docs row mismatches:", len(res["task1"]["reproduction_1_1"]["docs_row_mismatches"]))


if __name__ == "__main__":
    main()
