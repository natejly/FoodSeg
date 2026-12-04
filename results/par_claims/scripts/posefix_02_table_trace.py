#!/usr/bin/env python3
"""Claims audit of docs/POSE_DEPTH_REFINE.md (study posefix): trace of the document's result TABLES against the committed result files.

For each table row of the document the numeric tokens are extracted and matched, in order, against the numeric tokens of the rows with the same
arm name in the committed markdown / json (tolerance = half a unit of the last printed digit of the document token).  Tables traced:

  * section 6.4 volume table (g_level)           vs results/posefix/step3b/score_raw/score.md + fallback_after.json
  * section 6.5 anchored table                    vs results/posefix/step3b/grav_raw/score.md + grav_gap_vs_P.txt
  * section 7 DEV table                           vs results/posefix/step3c/report_dev.md  (3 tables: scores, pose/depth, runtime / refused)
  * section 8.2 frozen arms x 5 sensors           vs results/posefix/step3c/v3b/score_frozen_arms.json (+ the CI scan the text relies on)
  * section 8.1 table                             vs results/posefix/step3c/v3b/anchor.json
  * section 8.2b b_aligned numbers                vs results/posefix/step3c/v3b/score_post_hoc_b_aligned.json

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/posefix_02_table_trace.py

Output: results/par_claims/posefix_recompute/02_table_trace.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "posefix"
OUT = ROOT / "results" / "par_claims" / "posefix_recompute"
DOC = (ROOT / "docs" / "POSE_DEPTH_REFINE.md").read_text().splitlines()
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")


def toks(cell: str):
    """numeric tokens with their number of decimals; '(26 of 29 refused)' style remarks are dropped."""
    cell = re.sub(r"\([^)]*\)", "", cell)
    return [(float(m), len(m.split(".")[1]) if "." in m else 0) for m in NUM.findall(cell)]


def md_rows(path: Path):
    rows: dict[str, list] = {}
    for ln in path.read_text().splitlines():
        if ln.startswith("|") and not ln.startswith("|---"):
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            rows.setdefault(c[0], []).extend(toks(" ".join(c[1:])))
    return rows


def subseq(doc_t, file_t):
    """greedy in-order match; returns (n matched, unmatched doc tokens)"""
    j, miss = 0, []
    for v, dec in doc_t:
        tol = 0.5 * 10 ** (-dec) + 1e-9
        k = j
        while k < len(file_t) and abs(file_t[k][0] - v) > tol:
            k += 1
        if k < len(file_t):
            j = k + 1
        else:
            miss.append(v)
    return len(doc_t) - len(miss), miss


def doc_table(start, end):
    """rows (list of cells) of the markdown table between document lines start..end (1-based, inclusive)"""
    rows = []
    for ln in DOC[start - 1:end]:
        if ln.startswith("|") and not ln.startswith("|---"):
            rows.append([x.strip() for x in ln.strip().strip("|").split("|")])
    return rows


out: dict = {}


def trace(name, rows, md_path, alias=None, skip_first=1, drop_last=0):
    mr = md_rows(md_path)
    res = []
    for c in rows[1:]:
        arm = c[0]
        key = (alias or {}).get(arm, arm)
        if key not in mr:
            res.append({"arm": arm, "status": "no row in file", "key": key})
            continue
        cells = c[skip_first:len(c) - drop_last] if drop_last else c[skip_first:]
        n, miss = subseq(toks(" ".join(cells)), mr[key])
        res.append({"arm": arm, "tokens": len(toks(" ".join(cells))), "matched": n, "unmatched": miss})
    out[name] = res


# section 7 (document lines 213-227), against report_dev.md; the file has B / NP / P rows with names B, NP, P and arm names
trace("section7_vs_report_dev", doc_table(213, 227), RES / "step3c" / "report_dev.md")
# section 6.4 (lines 171-179); the file names the arms g_level_g1 ...
trace("section6_4_vs_score_raw", doc_table(171, 178), RES / "step3b" / "score_raw" / "score.md",
      alias={"g_level (g1)": "g_level_g1", "g1_cap8 (post hoc)": "g_level_g1_cap8", "g2": "g_level_g2", "g3 (oracle IMU)": "g_level_g3", "g4": "g_level_g4"}, drop_last=1)
# section 6.5 (lines 189-194)
trace("section6_5_vs_grav_raw", doc_table(189, 194), RES / "step3b" / "grav_raw" / "score.md",
      alias={"standard B": "B", "B anchored": "B_grav", "g_level anchored": "g_level_grav", "GT poses (P)": "P"}, drop_last=1)
fa = json.load(open(RES / "step3b" / "fallback_after.json"))
out["section6_4_fallbacks"] = {k: [v["fallback"], v["n"]] for k, v in fa.items()}

# ---- section 8.2 table (lines 286-298) against score_frozen_arms.json
fz = json.load(open(RES / "step3c" / "v3b" / "score_frozen_arms.json"))
col = {"iphone_v2": ("lidar", 1), "v3b_nom": ("v3b_nom", 2), "v3b_low": ("v3b_low", 3), "v3b_high": ("v3b_high", 4), "noise-free": ("lidclean", 5)}
armkey = {"B (ident)": "ident", "P (GT poses)": "oracle_pose"}
res82 = []
for c in doc_table(286, 298)[1:]:
    arm = armkey.get(c[0], c[0])
    for sname, (sk, ci) in col.items():
        a = fz[sk]["arms"][arm]
        exp = [a["signed_bias_median"][0]]
        d = a.get("delta_vs_B")
        if d:
            exp += list(d[:3])
        if sname == "v3b_nom":
            g = a.get("gap_closed_signed")
            if g:
                exp += list(g[:3])
            exp += [a["pose_final_rigid_t_med"][0]] if "pose_final_rigid_t_med" in a else []
        got = toks(c[ci])
        # the doc prints signed to 1 decimal, deltas 1 decimal, gap closed 2 decimals, mm 2 decimals
        n, miss = subseq(got, [(v, 9) for v in exp])
        res82.append({"arm": c[0], "sensor": sname, "tokens": len(got), "matched": n, "unmatched": miss})
out["section8_2_vs_json"] = res82

# the CI scan the section-8.2 reading relies on: any paired APE CI against B that excludes 0, per arm and sensor (P excluded)
scan = []
for sk, sd in fz.items():
    for arm, a in sd["arms"].items():
        d = a.get("delta_vs_B")
        if d and arm != "oracle_pose":
            if d[2] < 0 or d[1] > 0:
                scan.append({"sensor": sk, "arm": arm, "delta": [round(v, 2) for v in d[:3]], "side": "good" if d[2] < 0 else "bad"})
out["section8_2_paired_APE_CIs_excluding_0"] = scan
n_cmp = sum(1 for sk, sd in fz.items() for arm, a in sd["arms"].items() if a.get("delta_vs_B") and arm != "oracle_pose")
out["section8_2_n_paired_comparisons_arm_x_sensor"] = n_cmp
# gap-closed (signed) CIs that exclude 0
gc = []
for sk, sd in fz.items():
    for arm, a in sd["arms"].items():
        g = a.get("gap_closed_signed")
        if g and arm != "oracle_pose" and (g[1] > 0 or g[2] < 0):
            gc.append({"sensor": sk, "arm": arm, "gap_closed_signed": [round(v, 2) for v in g[:3]]})
out["section8_2_gap_closed_signed_CIs_excluding_0"] = gc
# depth error, B vs e_dn per sensor (text claim iii) and refused counts (b_pg 26 of 29)
out["section8_2_depth_med_abs_mm_ident_vs_e_dn"] = {sk: [round(sd["arms"]["ident"]["depth_med_abs_mm"][0], 2), round(sd["arms"]["e_dn"]["depth_med_abs_mm"][0], 2)] for sk, sd in fz.items()}
out["section8_2_refused"] = {sk: {arm: a.get("refused") for arm, a in sd["arms"].items() if a.get("refused")} for sk, sd in fz.items()}
out["section8_2_rigid_pose_final_B_vs_arms_v3b_nom"] = {arm: [round(a["pose_final_rigid_t_med"][0], 2), round(a["pose_final_rigid_r_med"][0], 2)] for arm, a in fz["v3b_nom"]["arms"].items() if "pose_final_rigid_t_med" in a}
out["section8_2_noise_free_ident_pose"] = [round(fz["lidclean"]["arms"]["ident"]["pose_final_rigid_t_med"][0], 2), round(fz["lidclean"]["arms"]["ident"]["pose_final_rigid_r_med"][0], 2)]

# ---- section 8.1 / 8.2b key numbers from anchor.json and b_aligned
an = json.load(open(RES / "step3c" / "v3b" / "anchor.json"))
n = an["v3b_nom"]
out["section8_1_v3b_nom"] = {
    "signed B/B_grav/P": [round(n["arms"][a]["signed"][0], 1) for a in ("B", "B_grav", "P")],
    "gap_closed_signed": [round(v, 2) for v in n["gap_closed_signed_bias"]],
    "paired signed B_grav-B": [round(v, 1) for v in n["paired"]["signed B_grav - B"]],
    "plane_tilt B/B_grav/P": [round(n["arms"][a]["plane_tilt_deg"][0], 2) for a in ("B", "B_grav", "P")],
    "plane_offset_abs_mm B/B_grav/P (RAW frame, posefix_resid.pipeline_plane)": [round(n["arms"][a]["plane_offset_mm_abs"][0], 2) for a in ("B", "B_grav", "P")],
    "gravity_fallback_share B/B_grav/P": [round(n["arms"][a]["gravity_fallback_share"], 2) for a in ("B", "B_grav", "P")],
    "frame_err raw_t mm B/B_grav": [round(n["arms"][a]["pose_raw_t_med"][0], 1) for a in ("B", "B_grav")],
    "frame_err raw_r deg B/B_grav": [round(n["arms"][a]["pose_raw_r_med"][0], 2) for a in ("B", "B_grav")],
    "rigid t mm B/B_grav": [round(n["arms"][a]["pose_rigid_t_med"][0], 2) for a in ("B", "B_grav")],
}
out["section8_1_h_anchor_rule"] = {"fraction >= 0.5": n["gap_closed_signed_bias"][0] >= 0.5, "CI of paired signed diff excludes 0": not (n["paired"]["signed B_grav - B"][1] <= 0 <= n["paired"]["signed B_grav - B"][2]),
                                   "tilt B_grav <= half of B": n["arms"]["B_grav"]["plane_tilt_deg"][0] <= 0.5 * n["arms"]["B"]["plane_tilt_deg"][0],
                                   "abs plane height error B_grav < B": n["arms"]["B_grav"]["plane_offset_mm_abs"][0] < n["arms"]["B"]["plane_offset_mm_abs"][0]}
ba = json.load(open(RES / "step3c" / "v3b" / "score_post_hoc_b_aligned.json"))
out["section8_2b_b_aligned"] = {sk: {"signed": round(ba[sk]["arms"]["b_aligned"]["signed_bias_median"][0], 1), "gap_closed_signed": [round(v, 2) for v in ba[sk]["arms"]["b_aligned"]["gap_closed_signed"][:3]],
                                       "gap_closed_APE": [round(v, 2) for v in ba[sk]["arms"]["b_aligned"]["gap_closed_volume"][:3]]} for sk in ("lidar", "v3b_nom", "lidclean") if sk in ba}

# ---- learned-correction-ON rows of the pose arms (sections 6.4 / 6.5): are they different from the raw rows at all?
same = {}
for raw_dir, corr_dir in (("score_raw", "score_corr"), ("grav_raw", "grav_corr")):
    r = json.load(open(RES / "step3b" / raw_dir / "score.json"))["arms"]
    c = json.load(open(RES / "step3b" / corr_dir / "score.json"))["arms"]
    for arm in r:
        if arm in c:
            ident = all(abs(a - b) < 1e-12 for k in ("item", "name", "scan", "bias_item") for a, b in zip(r[arm][k][:3], c[arm][k][:3]))
            same[f"{raw_dir}/{arm}"] = {"raw_item_median": round(r[arm]["item"][0], 3), "corrected_item_median": round(c[arm]["item"][0], 3), "identical_item_name_scan_bias": bool(ident)}
out["learned_correction_on_vs_raw"] = same

# ---- real-scan up deviation (real_up.json) and per-real-scan consistency statistics (agg_n24.json)
ru = json.load(open(RES / "step3b" / "real_up.json"))
out["real_up_json"] = [{"scan": e["scan"], "n_frames": e["n_frames"], "per_frame_median_deg": round(e["per_frame_median"], 3), "per_frame_p90_deg": round(e["per_frame_p90"], 3),
                        "fused_coarse_deg": round(e["fused_coarse_deg"], 3), "fused_g1_deg": round(e["fused_g1_deg"], 3)} for e in ru]
ag = json.load(open(RES / "step2" / "agg_n24.json"))
out["step2_per_real_scan"] = {k: {"icp_t_mm": round(v["summary"]["icp_t_mm_median"], 3), "icp_r_deg": round(v["summary"]["icp_r_deg_median"], 3), "normal_rms_deg": round(v["plane"]["normal_rms_deg"], 3),
                                  "height_std_mm": round(v["plane"]["height_std_mm"], 3), "gap_first_last_r_deg": round(v["summary"]["gap_first_last_r_deg"], 3)} for k, v in ag["per_real_scan"].items()}

tot = sum(r.get("tokens", 0) for k in ("section7_vs_report_dev", "section6_4_vs_score_raw", "section6_5_vs_grav_raw", "section8_2_vs_json") for r in out[k])
mat = sum(r.get("matched", 0) for k in ("section7_vs_report_dev", "section6_4_vs_score_raw", "section6_5_vs_grav_raw", "section8_2_vs_json") for r in out[k])
out["token_totals"] = {"doc_numeric_tokens_compared": tot, "matched": mat}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "02_table_trace.json").write_text(json.dumps(out, indent=1, default=float))
print("tokens", tot, "matched", mat)
for k in ("section7_vs_report_dev", "section6_4_vs_score_raw", "section6_5_vs_grav_raw", "section8_2_vs_json"):
    bad = [r for r in out[k] if r.get("status") or r.get("unmatched")]
    print(k, "rows", len(out[k]), "rows with unmatched tokens or missing:", [(r["arm"], r.get("sensor"), r.get("unmatched", r.get("status"))) for r in bad])
