#!/usr/bin/env python3
"""Claims audit of docs/POSE_DEPTH_REFINE.md (study posefix): PLATE-ONLY recomputation from row-level files.

Owner rule since 2026-12-03: plates only.  The 25 DEV scenes of the study (list c1, 79 scored items) mix plates and bowls;
the 29 tdsim DEV scenes of section 8 (93 items) too.  Row-level data committed in the repository:

  * results/posefix/step1/item_scatter.csv      per item: scene, ape_B, ape_noref, ape_GTposes + scene pose features  (79 rows)
  * results/posefix/step1/scene_table.csv       per scene: exported / refined pose errors                               (25 rows)
  * results/posefix/step3/residual.json         per scene: pose residual decomposition, pipeline plane, cloud scale     (25 scenes)
  * results/posefix/step2/{synth,real}/*.json   per scan: multi-view consistency statistics (per-frame lists)
  * results/corrfit/dev_scenes.csv              scene -> dish (plate | bowl)         (the same label as gtinfo.json 'container')
  * results/corrfit_policy/sensor_<s>_items.csv rung-B rows of the tdsim scenes per sensor (GT masks, correction off)

NOT available at row level (so no plate-only value can be given): the per-item rows of every pose / depth ARM (a_icp ... f4, g_level,
gravity-anchored B, rot-scale 0.5 B), of rung NP, and of B_grav / P of section 8 (cluster scratch only; the local run directories
/home/nate/data/foodseg_main/posefix/runs are gone, only summaries remain).

Estimators are the ones of the study: scene-clustered bootstrap of the median (eval.honest_metric.boot_median), paired difference of medians
(eval.volseg_score.paired), per-scene median then bootstrap over scenes (eval.posefix_poseerr.boot_median), clustered Spearman
(eval.posefix_poseerr.clustered_spearman), two-stage ratio bootstrap (eval.posefix_consist.boot_ratio / boot_ratio_scans).  The mixed-set
values are recomputed FIRST and compared with the committed ones, so a difference in a plate-only value is not an estimator difference.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/posefix_01_plates_only.py

Runs at nice 10, one process, about 1-3 minutes.  Output: results/par_claims/posefix_recompute/01_plates_only.json
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import numpy as np

try:
    os.nice(10)
except OSError:
    pass

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
OUT = RES / "par_claims" / "posefix_recompute"
B_DRAWS = 5000

out: dict = {"B_draws": B_DRAWS, "seed": 0}


# ----------------------------------------------------------------------------------------------------------------- estimators
def boot_item_median(vals, scenes, B=B_DRAWS, seed=0):
    """eval.honest_metric.boot_median: scene-clustered bootstrap of the item median -> (point, lo, hi)."""
    vals = np.asarray(vals, float)
    scenes = np.asarray(scenes, object)
    u, inv = np.unique(scenes, return_inverse=True)
    per = [vals[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(seed)
    d = np.array([np.median(np.concatenate([per[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(B)])
    return float(np.median(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired_median(a, b, scenes, B=B_DRAWS, seed=0):
    """eval.volseg_score.paired: median(a) - median(b) over the same items, scene-clustered bootstrap (scene order = sorted)."""
    a, b, scenes = np.asarray(a, float), np.asarray(b, float), np.asarray(scenes, object)
    sc = sorted(set(scenes))
    A = [a[scenes == s] for s in sc]
    Bv = [b[scenes == s] for s in sc]
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for k in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        d[k] = np.median(np.concatenate([A[i] for i in ix])) - np.median(np.concatenate([Bv[i] for i in ix]))
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_scene_median(per_scene, B=B_DRAWS, seed=0):
    """eval.posefix_poseerr.boot_median: median over scenes of a per-scene number, bootstrap over scenes -> (point, lo, hi, n)."""
    x = np.asarray(per_scene, float)
    x = x[np.isfinite(x)]
    rng = np.random.default_rng(seed)
    d = np.median(x[rng.integers(0, len(x), (B, len(x)))], axis=1)
    return float(np.median(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), int(len(x))


def spearman(x, y):
    from scipy.stats import rankdata
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return float("nan")
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def clustered_spearman(x: dict, y: dict, B=B_DRAWS, seed=0):
    sc = [s for s in x if s in y]
    X = [np.asarray(x[s], float) for s in sc]
    Y = [np.asarray(y[s], float) for s in sc]
    rho = spearman(np.concatenate(X), np.concatenate(Y))
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        r = spearman(np.concatenate([X[i] for i in ix]), np.concatenate([Y[i] for i in ix]))
        if np.isfinite(r):
            d.append(r)
    lo, hi = np.percentile(d, [2.5, 97.5])
    return rho, float(lo), float(hi), int(sum(len(a) for a in X)), len(sc)


def boot_ratio(A, B_, reps=4000, seed=0):
    """eval.posefix_consist.boot_ratio (two-stage bootstrap: scans, then frames)."""
    rng = np.random.default_rng(seed)
    A = [np.asarray(x, float)[np.isfinite(x)] for x in A]
    B_ = [np.asarray(x, float)[np.isfinite(x)] for x in B_]

    def draw(G):
        sc = rng.integers(0, len(G), len(G))
        return np.concatenate([rng.choice(G[i], len(G[i])) for i in sc])
    r = np.array([np.median(draw(A)) / max(np.median(draw(B_)), 1e-9) for _ in range(reps)])
    pa, pb = np.median(np.concatenate(A)), np.median(np.concatenate(B_))
    return dict(median_A=float(pa), median_B=float(pb), ratio=float(pa / pb), ci95=[float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))], nA=len(A), nB=len(B_))


def boot_ratio_scans(a, b, reps=4000, seed=0):
    """eval.posefix_consist.boot_ratio_scans (bootstrap over scans of a scan-level scalar)."""
    rng = np.random.default_rng(seed)
    a = np.array([x for x in a if x is not None], float)
    b = np.array([x for x in b if x is not None], float)
    r = np.array([np.median(rng.choice(a, len(a))) / max(np.median(rng.choice(b, len(b))), 1e-9) for _ in range(reps)])
    return dict(median_A=float(np.median(a)), median_B=float(np.median(b)), ratio=float(np.median(a) / np.median(b)),
                ci95=[float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))], nA=len(a), nB=len(b))


def r3(t):
    return [round(float(v), 3) if isinstance(v, (float, np.floating)) else v for v in t]


# ----------------------------------------------------------------------------------------------------------------- scene -> dish
dish = {r["scene"]: r["dish"] for r in csv.DictReader(open(RES / "corrfit" / "dev_scenes.csv"))}
scn = [r["scene"] for r in csv.DictReader(open(RES / "posefix" / "step1" / "scene_table.csv"))]
sets = {"all": scn, "plate": [s for s in scn if dish[s] == "plate"], "bowl": [s for s in scn if dish[s] == "bowl"]}
out["scene_counts"] = {k: len(v) for k, v in sets.items()}
out["dish_by_scene"] = {s: dish[s] for s in scn}
gt = Path("/home/nate/data/foodseg/mirror/volseg/gtinfo.json")
if gt.exists():
    g = json.load(open(gt))
    out["dish_agrees_with_gtinfo_container"] = all(g["segbench:" + s]["container"] == dish[s] for s in scn)

# ----------------------------------------------------------------------------------------------------------------- A: volume (step 1 volume table)
items = list(csv.DictReader(open(RES / "posefix" / "step1" / "item_scatter.csv")))
A: dict = {"n_items_total": len(items)}
for name, sc in sets.items():
    rows = [r for r in items if r["scene"] in set(sc)]
    sce = [r["scene"] for r in rows]
    B_ = [float(r["ape_B"]) for r in rows]
    N_ = [float(r["ape_noref"]) for r in rows]
    G_ = [float(r["ape_GTposes"]) for r in rows]
    A[name] = {"n_items": len(rows), "n_scenes": len(set(sce)),
               "B": r3(boot_item_median(B_, sce)), "noref_exported_refinement_off": r3(boot_item_median(N_, sce)), "GT_poses": r3(boot_item_median(G_, sce)),
               "noref_minus_B": r3(paired_median(N_, B_, sce)), "GT_minus_B": r3(paired_median(G_, B_, sce)),
               "share_items_B_better_than_GT": float(np.mean(np.array(B_) < np.array(G_)))}
out["A_volume_step1"] = A

# ----------------------------------------------------------------------------------------------------------------- B: pose error per scene (step 1 table)
st = {r["scene"]: r for r in csv.DictReader(open(RES / "posefix" / "step1" / "scene_table.csv"))}
Bq: dict = {}
keys = ["exp_rigid_t_med", "ref_rigid_t_med", "exp_rigid_t_p90", "ref_rigid_t_p90", "exp_rigid_r_med", "ref_rigid_r_med", "exp_rigid_r_p90", "ref_rigid_r_p90",
        "exp_raw_t_med", "ref_raw_t_med", "exp_raw_r_med", "ref_raw_r_med"]
for name, sc in sets.items():
    d = {k: r3(boot_scene_median([float(st[s][k]) for s in sc])) for k in keys}
    chg = np.array([float(st[s]["ref_rigid_t_med"]) - float(st[s]["exp_rigid_t_med"]) for s in sc])
    d["rigid_t_change_ref_minus_exp"] = r3(boot_scene_median(chg))
    d["share_scenes_improved_rigid_t"] = float(np.mean(chg < 0))
    d["refine_accepted"] = int(sum(str(st[s]["refine_accepted"]).lower() in ("true", "1") for s in sc))
    d["n_scenes"] = len(sc)
    Bq[name] = d
out["B_pose_step1"] = Bq

# ----------------------------------------------------------------------------------------------------------------- C: Spearman pose error vs item APE
C: dict = {}
for name, sc in sets.items():
    rows = [r for r in items if r["scene"] in set(sc)]
    by: dict = {}
    for r in rows:
        by.setdefault(r["scene"], []).append(r)

    def col(c):
        if c.startswith("scene_table:"):                  # scene-level feature of the poses the B run used (refined where accepted), repeated per item
            return {s: np.full(len(v), float(st[s][c.split(":")[1]])) for s, v in by.items()}
        return {s: np.array([float(r[c]) for r in v]) for s, v in by.items()}
    res = {}
    for label, xc, yc in [("noref_vs_exported_rigid_rot_med", "exp_rigid_r_med_deg", "ape_noref"), ("noref_vs_exported_rigid_t_med", "exp_rigid_t_med_mm", "ape_noref"),
                          ("B_vs_ref_n_jumps", "scene_table:ref_n_jumps", "ape_B"), ("B_vs_ref_jump_total_mm", "scene_table:ref_jump_total_mm", "ape_B"),
                          ("B_vs_used_n_jumps", "scene_table:used_n_jumps", "ape_B"), ("B_vs_used_jump_total_mm", "scene_table:used_jump_total_mm", "ape_B"),
                          ("B_vs_exp_n_jumps", "scene_table:exp_n_jumps", "ape_B"), ("B_vs_exp_jump_total_mm", "scene_table:exp_jump_total_mm", "ape_B"),
                          ("B_vs_used_rigid_t_med", "used_rigid_t_med_mm", "ape_B"), ("B_vs_used_rigid_r_med", "used_rigid_r_med_deg", "ape_B")]:
        res[label] = r3(clustered_spearman(col(xc), col(yc)))
    C[name] = res
out["C_spearman_step1"] = C

# ----------------------------------------------------------------------------------------------------------------- D: step 3a residual (per scene)
rj = json.load(open(RES / "posefix" / "step3" / "residual.json"))
rs = {s["scene"]: s for s in rj["scenes"]}
D: dict = {}
pk = ["t_total_med_mm", "r_total_med_deg", "t_lateral_med_mm", "t_normal_med_mm", "t_optical_med_mm", "t_image_med_mm", "r_yaw_med_deg", "r_tilt_med_deg",
      "r_roll_med_deg", "r_pan_med_deg", "t_smooth_share", "r_smooth_share", "r_tilt_xy_smooth_share", "r_mean_vec_deg", "r_yaw_mean_deg"]
for name, sc in sets.items():
    d = {k: r3(boot_scene_median([rs[s]["pose_used"][k] for s in sc])) for k in pk}
    depth = np.array([rs[s]["cloud_used"]["median_depth_m"] for s in sc])
    for comp, key in [("yaw", "r_yaw_med_deg"), ("tilt", "r_tilt_med_deg"), ("roll", "r_roll_med_deg"), ("image_axes", "r_pan_med_deg")]:
        eq = np.radians([rs[s]["pose_used"][key] for s in sc]) * depth * 1e3
        d[f"equiv_mm_{comp}"] = r3(boot_scene_median(eq))
    d["median_depth_m"] = r3(boot_scene_median(depth))
    pu = [rs[s]["pipe_used"] for s in sc]
    pg = [rs[s]["pipe_gt"] for s in sc]
    pe = [rs[s]["pipe_exported"] for s in sc]
    # height offset at the dish centre against the GT-geometry plane, RAW frame (posefix_resid.agg: offset_mm - cloud_used.gt_clean.plane.a_mm)
    ref = [rs[s]["cloud_used"]["gt_clean"]["plane"]["a_mm"] for s in sc]
    off_u = np.array([x["offset_mm"] - r for x, r in zip(pu, ref)])
    off_g = np.array([x["offset_mm"] - r for x, r in zip(pg, ref)])
    off_e = np.array([x["offset_mm"] - r for x, r in zip(pe, ref)])
    fb = np.array([bool(x["gravity_fallback"]) for x in pu])
    d["pipe_used_raw_frame_height_offset_abs_mm"] = r3(boot_scene_median(np.abs(off_u)))
    d["pipe_used_raw_frame_height_offset_signed_mm"] = r3(boot_scene_median(off_u))
    d["pipe_used_raw_frame_height_offset_abs_mm_fallback_scenes"] = r3(boot_scene_median(np.abs(off_u[fb]))) if fb.any() else None
    d["pipe_used_raw_frame_height_offset_abs_mm_fit_kept_scenes"] = r3(boot_scene_median(np.abs(off_u[~fb]))) if (~fb).any() else None
    d["pipe_exported_raw_frame_height_offset_abs_mm"] = r3(boot_scene_median(np.abs(off_e)))
    d["pipe_gt_raw_frame_height_offset_abs_mm"] = r3(boot_scene_median(np.abs(off_g)))
    d["pipe_used_fit_tilt_vs_gravity_deg"] = r3(boot_scene_median([x["fit_tilt_vs_gravity_deg"] for x in pu]))
    d["pipe_used_gravity_fallback"] = [int(fb.sum()), len(pu)]
    d["pipe_exported_gravity_fallback"] = [int(sum(bool(x["gravity_fallback"]) for x in pe)), len(pe)]
    d["pipe_gt_gravity_fallback"] = [int(sum(bool(x["gravity_fallback"]) for x in pg)), len(pg)]
    sce = [abs(rs[s]["cloud_used"]["used_noisy"]["scale_err_pct"]) for s in sc]
    sig = [rs[s]["cloud_used"]["used_noisy"]["scale_err_pct"] for s in sc]
    d["cloud_scale_err_abs_pct"] = r3(boot_scene_median(sce))
    d["cloud_scale_err_signed_pct"] = r3(boot_scene_median(sig))
    D[name] = d
out["D_residual_step3a"] = D

# ----------------------------------------------------------------------------------------------------------------- E: step 2 (real vs simulated consistency), plate-only simulated side
S2 = RES / "posefix" / "step2"


def load_group(sub, cond, only=None):
    recs = []
    for f in sorted((S2 / sub).glob(f"*.{cond}.n24.json")):
        r = json.loads(f.read_text())
        if "summary" in r and (only is None or r["scan"] in only):
            recs.append(r)
    return recs


FRAME_KEYS = ["t_mm", "r_deg", "resid_before_mm", "resid_after_mm", "t_vert_mm", "t_lat_mm"]
SCAN_KEYS = ["plane.normal_rms_deg", "plane.height_std_mm", "plane.height_mad_mm", "summary.gap_first_last_t_mm", "summary.gap_first_last_r_deg"]


def _get(r, path):
    for p in path.split("."):
        r = (r or {}).get(p)
    return r


real = load_group("real", "R")
E: dict = {"real_scans": [r["scan"] for r in real]}
for name, sc in sets.items():
    only = set(sc) if name != "all" else None
    res = {}
    for gname in ("D", "G"):
        grp = load_group("synth", gname, only)
        res[f"n_scans_{gname}"] = len(grp)
        for key in FRAME_KEYS:
            Ar = [[f[key] for f in r["frames"] if f.get(key) is not None] for r in real]
            Bs = [[f[key] for f in r["frames"] if f.get(key) is not None] for r in grp]
            res[f"real/{gname} {key}"] = r3([(lambda q: (q["median_A"], q["median_B"], q["ratio"], q["ci95"][0], q["ci95"][1]))(boot_ratio(Ar, Bs))][0])
        for key in SCAN_KEYS:
            q = boot_ratio_scans([_get(r, key) for r in real], [_get(r, key) for r in grp])
            res[f"real/{gname} {key}"] = r3([q["median_A"], q["median_B"], q["ratio"], q["ci95"][0], q["ci95"][1]])
    E[name] = res
out["E_step2_ratios"] = {"columns": "real median, synthetic median, ratio, ci lo, ci hi", **E}

# ----------------------------------------------------------------------------------------------------------------- F: section 8, rung B on the 29 tdsim DEV scenes, plates only
pol = RES / "corrfit_policy"
dev_scenes = {ln.strip().split(":")[-1] for ln in open(pol / "scenes_dev.txt") if ln.strip()}
SENS = {"iphone_v2": "lidar", "v3b_low": "v3b_low", "v3b_nom": "v3b_nom", "v3b_high": "v3b_high", "noise_free": "lidclean"}
F: dict = {"dev_scene_count": len(dev_scenes)}
for sname, tag in SENS.items():
    rows = [r for r in csv.DictReader(open(pol / f"sensor_{tag}_items.csv")) if r["scene"] in dev_scenes and str(r.get("scored", "True")).lower() in ("true", "1")]
    res = {}
    for dname in ("all", "plate", "bowl"):
        rr = [r for r in rows if dname == "all" or r["dish"] == dname]
        sce = [r["scene"] for r in rr]
        tv = np.array([float(r["true_vol_ml"]) for r in rr])
        gv = np.array([float(r["geom_vol_ml"]) for r in rr])
        ok = np.isfinite(gv) & (tv > 0)
        sg = 100.0 * (gv[ok] / tv[ok] - 1.0)
        sc_ = np.array(sce, object)[ok]
        res[dname] = {"n_items": int(ok.sum()), "n_scenes": len(set(sc_)), "B_signed_median": r3(boot_item_median(sg, sc_)), "B_strict_ape_median": r3(boot_item_median(np.abs(sg), sc_))}
    F[sname] = res
out["F_section8_rungB_by_dish"] = F

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "01_plates_only.json").write_text(json.dumps(out, indent=1, default=float))
print("wrote", OUT / "01_plates_only.json")
