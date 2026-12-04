#!/usr/bin/env python3
"""Builds results/par_claims/posefix.json and posefix.md (claims audit of docs/POSE_DEPTH_REFINE.md).

Every quote is a list of (document line, verbatim text) segments; the script ASSERTS that each segment is a substring of that line of the document,
so a quote cannot drift from the document.  Plate-only numbers are formatted from results/par_claims/posefix_recompute/01_plates_only.json
(written by posefix_01_plates_only.py), not typed.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/posefix_build_claims.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOC_PATH = "docs/POSE_DEPTH_REFINE.md"
DOC = (ROOT / DOC_PATH).read_text().splitlines()
RC = ROOT / "results" / "par_claims" / "posefix_recompute"
P = json.load(open(RC / "01_plates_only.json"))
T = json.load(open(RC / "02_table_trace.json"))
S01 = "results/par_claims/scripts/posefix_01_plates_only.py"
S02 = "results/par_claims/scripts/posefix_02_table_trace.py"
J01 = "results/par_claims/posefix_recompute/01_plates_only.json"
J02 = "results/par_claims/posefix_recompute/02_table_trace.json"


def f(t, d=2):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def quote(segs):
    out = []
    for ln, txt in segs:
        assert txt in DOC[ln - 1], f"segment not verbatim at line {ln}: {txt[:60]!r}"
        out.append(txt)
    return " [...] ".join(out)


A = P["A_volume_step1"]
Bp = P["B_pose_step1"]
C = P["C_spearman_step1"]
D = P["D_residual_step3a"]
E = P["E_step2_ratios"]
F = P["F_section8_rungB_by_dish"]
nplate_sc, nbowl_sc = P["scene_counts"]["plate"], P["scene_counts"]["bowl"]
nplate_it, nbowl_it = A["plate"]["n_items"], A["bowl"]["n_items"]
tok = T["token_totals"]
t7 = sum(r["tokens"] for r in T["section7_vs_report_dev"])
m7 = sum(r["matched"] for r in T["section7_vs_report_dev"])
t82 = sum(r["tokens"] for r in T["section8_2_vs_json"])
m82 = sum(r["matched"] for r in T["section8_2_vs_json"])

claims = []


def add(**kw):
    kw["id"] = f"posefix-C{len(claims) + 1:02d}"
    kw["doc"] = DOC_PATH
    claims.append(kw)


# ---------------------------------------------------------------------------------------------------------------------------- C01 status line
add(line=3,
    quote=quote([(3, "Status: written before any arm was scored (2026-12-02). Sections 1 and 2 are measured (steps 1 to 3a); section 3 is frozen: arm ids, methods, fixed hyper-parameters and the small grids that may be tuned on DEV, the metric, the selection rule. Anything not listed in section 3 that is later run is reported as post hoc.")]),
    numbers=["pre-registration commit eb7394e3 (2026-12-02 22:32): 'posefix step 3a: pre-registration', residual analysis, harness validation, half-rotation baseline",
             "first arm runs: ident 2026-12-03 09:39, a_icp grid 10:05-10:35, first arm volume run 10:42 (local STATUS_local.md)",
             "document 309 lines; lines 133-309 (sections 6, 7, 8) appended after the pre-registration commit"],
    source_file="git history of docs/POSE_DEPTH_REFINE.md (git log; git diff -U0 eb7394e3 HEAD); /home/nate/data/foodseg_main/posefix/STATUS_local.md; results/par_claims/studies.json (stale_header: true); docs/CLEANUP_PLAN.md line 59",
    source_key="git diff -U0 eb7394e3 HEAD -- docs/POSE_DEPTH_REFINE.md: exactly one hunk '@@ -132,0 +133,177 @@'; STATUS_local.md timestamps",
    value_in_file="The header and sections 1 to 5 are byte-identical to the pre-registration commit; the only change since is 177 appended lines (133-309: sections 6, 7, 8).",
    recomputed={"value": "git diff of the document since eb7394e3 has one hunk (lines 133-309 appended); 10 commits touch the file, the last at 2026-12-03 16:12", "script": "none (plain git commands, diff kept in scratch)"},
    plates_only="n/a (status line)",
    later_fate="The document now holds results (section 7: all arms null, TEST run once), a post-registration arm (section 6) and a sensor-shift check (section 8), but its header was never updated. results/par_claims/studies.json marks it stale_header. docs/CLEANUP_PLAN.md line 59 plans a top note ('frame ~2 deg off up is a simulator artefact (POSE_DEPTH_REFINE 6.4, SURFACE_BIAS)'). Section 3.5 'TEST ... is NOT run' (line 102) is superseded by section 7 (TEST, 29 scenes, run once).",
    verdict="SUPERSEDED",
    reason="As a record of the pre-registration the line is true and verified: no edit to sections 1 to 5 since 2026-12-02 22:32, arms first scored the next morning. As a status of the document it is stale: sections 6 to 8 hold the results, a post-registration arm and a sensor-shift check, and two section-2 findings (4.4 mm plane error, 2-degree tilt) were corrected in section 6.4. A reader of the top of the file would not learn that every arm is null.",
    proposed_banner="Status 2026-12-04: closed, null result. Sections 6 to 8 report the arm results (all null against shipped B on the mixed DEV set); the 4.4 mm plane error and the 2-degree frame tilt of section 2 are superseded by 6.4 (raw-frame value, simulator artefact); section 3.5 'TEST not run' is superseded by section 7.")

# ---------------------------------------------------------------------------------------------------------------------------- C02 step 1
a, pl = A["all"], A["plate"]
add(line=15,
    quote=quote([(15, "| rigid translation, median (mm) | 7.82 [6.46, 10.16] | 1.31 [1.19, 1.58] |"),
                 (17, "| rigid rotation, median (deg) | 2.30 [1.67, 2.62] | 0.41 [0.34, 0.60] |"),
                 (22, "The gate accepted the refinement on 23 of 25 scenes; the paired change of the per-scene rigid translation error is -5.61 [-8.44, -4.81] mm (92 % of scenes improve)."),
                 (22, "The refinement removes the relative (rigid-aligned) error; the raw frame-0 anchored error is not reduced (13.55 vs 12.76 mm), i.e. the world frame as a whole is still offset from the true one, which volume does not see."),
                 (26, "Volume (per-item strict median APE, 79 items): B 15.0 [11.0, 23.3]; exported poses with refinement off 19.7 [13.9, 28.9]; GT poses (refinement off) 11.0 [8.8, 16.5]."),
                 (26, "Paired differences against B are all inside their CIs except the hybrid gtrot."),
                 (26, "Rank correlation of pose error with per-item APE is weak: exported poses, item level, rigid rotation median rho 0.40 [0.12, 0.63] (n = 79 items, 25 scenes), rigid translation median 0.29 [-0.03, 0.53]; for the B run against the poses it used, at item level, every rho CI includes 0 except the number and total size of detected jumps (0.33 [0.09, 0.51], 0.36 [0.04, 0.62]).")]),
    numbers=["lines 15-26 (step 1): rigid translation median 7.82 [6.46, 10.16] -> 1.31 [1.19, 1.58] mm, p90 13.34 -> 2.24; rigid rotation 2.30 [1.67, 2.62] -> 0.41 [0.34, 0.60] deg, p90 3.48 -> 0.83",
             "raw (frame-0 anchored) translation 12.76 [10.97, 14.85] -> 13.55 [8.89, 16.12] mm; rotation 2.67 [1.81, 3.62] -> 2.45 [1.70, 3.38] deg",
             "gate accepted 23 of 25; paired change -5.61 [-8.44, -4.81] mm, 92 % improve; orbit closure 0 of 25",
             "oracle decomposition (exported, each alone): rotation drift 5.51 mm / 1.78 deg, smooth translation 2.62 mm / 0.99 deg, jumps 2.49 mm / 0.51 deg",
             "volume, 79 items: B 15.0 [11.0, 23.3]; refinement off 19.7 [13.9, 28.9]; GT poses 11.0 [8.8, 16.5]; jumps only 10.7, no jumps 17.7, rotation only 18.7, smooth only 18.9; hybrids 38.3 / 21.3; only cf_gtrot vs B excludes 0 (23.3 [6.1, 46.6])",
             "Spearman item level: exported rigid rotation 0.40 [0.12, 0.63], translation 0.29 [-0.03, 0.53]; B run: n_jumps 0.33 [0.09, 0.51], jump_total 0.36 [0.04, 0.62], other CIs include 0"],
    source_file="results/posefix/step1/report.md; results/posefix/step1/posefix_poseerr.json; results/posefix/step1/scene_table.csv; results/posefix/step1/item_scatter.csv",
    source_key="report.md: 'Pose error' table (raw / rigid, med / p90, exported vs refined), 'Accepted by the gate', 'Paired change', 'Oracle decomposition' comp_*, 'Volume arms' rows B / noref / GT / cf_*, 'Spearman' tables (noref run vs exported-pose error; B run vs poses it used)",
    value_in_file="every quoted value equals the file (rigid t 7.82 [6.46, 10.16] / 1.31 [1.19, 1.58]; rotation 2.30 / 0.41; raw 12.76 / 13.55 mm and 2.67 / 2.45 deg; paired -5.61 [-8.44, -4.81], 0.92 improved; B 15.0 [11.0, 23.3], noref 19.7 [13.9, 28.9], GT 11.0 [8.8, 16.5]; cf_gtrot vs B 23.3 [6.1, 46.6] is the only CI excluding 0; the Spearman rows as quoted)",
    recomputed={"value": f"From scene_table.csv and item_scatter.csv with the study's own estimators (5000 draws, seed 0) the mixed-set numbers reproduce to the printed digit: B {f(a['B'])}, refinement off {f(a['noref_exported_refinement_off'])}, GT {f(a['GT_poses'])}; rigid t {f(Bp['all']['ref_rigid_t_med'])}; rho {C['all']['noref_vs_exported_rigid_rot_med'][0]:.3f} [{C['all']['noref_vs_exported_rigid_rot_med'][1]:.3f}, {C['all']['noref_vs_exported_rigid_rot_med'][2]:.3f}] and {C['all']['noref_vs_exported_rigid_t_med'][0]:.3f}; jump correlations {C['all']['B_vs_used_n_jumps'][0]:.3f} [{C['all']['B_vs_used_n_jumps'][1]:.3f}, {C['all']['B_vs_used_n_jumps'][2]:.3f}] and {C['all']['B_vs_used_jump_total_mm'][0]:.3f} [{C['all']['B_vs_used_jump_total_mm'][1]:.3f}, {C['all']['B_vs_used_jump_total_mm'][2]:.3f}]. pytest of test_posefix_harness / _resid / _arm_level: 26 passed.",
                "script": f"{S01}; pytest log results/par_claims/posefix_recompute/03_pytest_posefix.txt"},
    plates_only=(f"N = {nplate_sc} plate scenes / {nplate_it} items of the 25 scenes / 79 items ({nbowl_sc} bowl scenes, {nbowl_it} items). Pose error after the refinement {f(Bp['plate']['ref_rigid_t_med'])} mm / {f(Bp['plate']['ref_rigid_r_med'])} deg "
                 f"(exported {f(Bp['plate']['exp_rigid_t_med'])} mm / {f(Bp['plate']['exp_rigid_r_med'])} deg); refinement accepted on {Bp['plate']['refine_accepted']} of {nplate_sc}; paired change {f(Bp['plate']['rigid_t_change_ref_minus_exp'])} mm, {Bp['plate']['share_scenes_improved_rigid_t']:.0%} improve; "
                 f"raw frame {f(Bp['plate']['ref_raw_t_med'])} mm / {f(Bp['plate']['ref_raw_r_med'])} deg after vs {f(Bp['plate']['exp_raw_t_med'])} / {f(Bp['plate']['exp_raw_r_med'])} before. "
                 f"Volume on plate items: B {f(pl['B'], 1)}, refinement off {f(pl['noref_exported_refinement_off'], 1)}, GT poses {f(pl['GT_poses'], 1)}; paired GT - B {f(pl['GT_minus_B'], 1)}, off - B {f(pl['noref_minus_B'], 1)}. "
                 f"Spearman on plates: exported rigid rotation {C['plate']['noref_vs_exported_rigid_rot_med'][0]:.2f} [{C['plate']['noref_vs_exported_rigid_rot_med'][1]:.2f}, {C['plate']['noref_vs_exported_rigid_rot_med'][2]:.2f}], translation {C['plate']['noref_vs_exported_rigid_t_med'][0]:.2f} [{C['plate']['noref_vs_exported_rigid_t_med'][1]:.2f}, {C['plate']['noref_vs_exported_rigid_t_med'][2]:.2f}]; "
                 f"the two jump correlations vanish ({C['plate']['B_vs_used_n_jumps'][0]:.2f} [{C['plate']['B_vs_used_n_jumps'][1]:.2f}, {C['plate']['B_vs_used_n_jumps'][2]:.2f}], {C['plate']['B_vs_used_jump_total_mm'][0]:.2f} [{C['plate']['B_vs_used_jump_total_mm'][1]:.2f}, {C['plate']['B_vs_used_jump_total_mm'][2]:.2f}]; "
                 f"bowls carry them, total jump size {C['bowl']['B_vs_used_jump_total_mm'][0]:.2f} [{C['bowl']['B_vs_used_jump_total_mm'][1]:.2f}, {C['bowl']['B_vs_used_jump_total_mm'][2]:.2f}]). "
                 f"The counterfactual rows (jumps only, no jumps, rotation only, smooth only, hybrids) cannot be filtered: their per-item rows are not committed. Source: {J01} (A_volume_step1, B_pose_step1, C_spearman_step1)."),
    later_fate="Not corrected. Two qualifications elsewhere: (1) 'volume is invariant to a rigid motion of all poses' (line 9) and 'which volume does not see' (line 22) hold for the volume integral but not for the 2-degree gravity gate, which reads world +Y (section 6.1 and 6.4: 12 of 25 fallbacks in the simulation, a simulator artefact; 0 of 70 on the real scans, docs/REAL_CHECK.md 160); re-levelling the frame did not change volume (6.4). (2) The gt_poses bug of COORDINATION.md L398-404 / docs/GS_RECON.md 212 does not touch these rows (G exact on the 25 c1 scenes).",
    verdict="HOLDS",
    reason=("Every number of the step 1 tables, the oracle decomposition, the volume counterfactuals and the correlations is in the committed files and reproduces from row-level data. The only paired CI against B that excludes 0 is the hybrid gtrot, as stated. "
            "Wording: 'weak' for rho 0.40 [0.12, 0.63] (CI excludes 0) is the author's judgement; the two jump correlations that exclude 0 are 2 of the 20 features of that table, exploratory, and vanish on plates. "
            "On plates the pose-attributable gap B - GT poses is 2.7 points, not 4.1, with the same sign and the same inference (CI contains 0)."),
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C03 step 2
Eall, Epl, Ebo = E["all"], E["plate"], E["bowl"]
add(line=39,
    quote=quote([(39, "Reading: the real scans show the same translation inconsistency as the simulated exported poses (ICP translation ratio 1.13 [0.93, 1.41] against D) and clearly more than the GT-pose floor (2.86), but about half of the rotation correction (0.48 [0.26, 0.94]) and of the table-normal spread (0.42 [0.33, 0.51]). N = 2 real scans: this is a consistency check, not an estimate of the real error.")]),
    numbers=["table lines 32-37, real vs synthetic D (exported poses, noisy depth), N = 2 real scans, 25 scenes x 4 conditions, 24 frames: ICP translation 3.41 vs 3.01 mm, ratio 1.13 [0.93, 1.41]; ICP rotation 0.224 vs 0.462 deg, 0.48 [0.26, 0.94]; table-normal spread 0.789 vs 1.89 deg, 0.42 [0.33, 0.51]; table-height std 4.12 vs 4.32 mm, 0.95 [0.19, 2.67]; first-vs-last gap t 4.91 vs 7.24 mm, 0.68 [0.51, 0.98]; first-vs-last gap r 0.847 vs 0.702 deg, 1.21 [0.72, 1.66]",
             "real / G (GT poses, noisy depth): 2.86 [2.35, 3.50], 2.52 [1.29, 4.80], 1.53 [0.54, 2.87], 2.99 [0.38, 12.40], 2.00 [1.39, 2.62], 7.45 [4.46, 15.04]"],
    source_file="results/posefix/step2/agg_n24.md; results/posefix/step2/agg_n24.json; results/posefix/step2/real/*.R.n24.json; results/posefix/step2/synth/*.json",
    source_key="agg_n24.md rows 'ICP translation correction', 'ICP rotation correction', 'table-normal spread RMS', 'table-height spread std', 'first-vs-last gap t / r' (columns real, synth D, synth G, real/D, real/G); agg_n24.json ratios['real/D'][key]; per_real_scan",
    value_in_file="identical in all 6 rows x 5 columns",
    recomputed={"value": f"The two-stage ratio bootstrap (4000 reps, seed 0) over the 2 real and 25 synthetic scans reproduces real/D: translation {Eall['real/D t_mm'][2]:.3f} [{Eall['real/D t_mm'][3]:.3f}, {Eall['real/D t_mm'][4]:.3f}], rotation {Eall['real/D r_deg'][2]:.3f} [{Eall['real/D r_deg'][3]:.3f}, {Eall['real/D r_deg'][4]:.3f}], table-normal spread {Eall['real/D plane.normal_rms_deg'][2]:.3f} [{Eall['real/D plane.normal_rms_deg'][3]:.3f}, {Eall['real/D plane.normal_rms_deg'][4]:.3f}], first-vs-last rotation gap {Eall['real/D summary.gap_first_last_r_deg'][2]:.3f} [{Eall['real/D summary.gap_first_last_r_deg'][3]:.3f}, {Eall['real/D summary.gap_first_last_r_deg'][4]:.3f}]. Per real scan (agg_n24.json per_real_scan): rotation correction 0.306 and 0.138 deg, table-height std 7.36 and 0.88 mm.",
                "script": f"{S01}; {S02}"},
    plates_only=(f"The real side is one plate scan and one paper-towel scan of the same meal and session (docs/REAL_CHECK.md line 5). Simulated side restricted to the {nplate_sc} plate scenes, real / D: translation {f(Epl['real/D t_mm'][2:])}, rotation {f(Epl['real/D r_deg'][2:])}, "
                 f"table-normal spread {f(Epl['real/D plane.normal_rms_deg'][2:])}, height std {f(Epl['real/D plane.height_std_mm'][2:])}, gap t {f(Epl['real/D summary.gap_first_last_t_mm'][2:])}, gap r {f(Epl['real/D summary.gap_first_last_r_deg'][2:])} "
                 f"(bowl scenes: {Ebo['real/D t_mm'][2]:.2f}, {Ebo['real/D r_deg'][2]:.2f}, {Ebo['real/D plane.normal_rms_deg'][2]:.2f}, {Ebo['real/D plane.height_std_mm'][2]:.2f}, {Ebo['real/D summary.gap_first_last_t_mm'][2]:.2f}, {Ebo['real/D summary.gap_first_last_r_deg'][2]:.2f}). Same reading on plates. Source: {J01} (E_step2_ratios)."),
    later_fate="Quoted downstream as 'rotation inconsistency about twice the real one' (COORDINATION.md L923, docs/CONFIRM_PREREG.md 380 and B7 (g) at 454, docs/POSE_DEPTH_REFINE.md 309; see claim posefix-C15) and paired with ROT_SCALE = 0.5 in recipe v2 (docs/POSE_REALISTIC.md 30 and 128; docs/SIM_V2.md 59 checks the scaling on 6 scenes). docs/POSE_REALISTIC.md 68 (iii) adds what the Reading leaves out: the three rotation statistics disagree (0.48 and 0.42 against 1.21 [0.72, 1.66] for the first-vs-last rotation gap), the two real scans differ by a factor 2.2 in the rotation correction (0.306, 0.138 deg), and a 6-scene check of rot x 0.5 moves two statistics toward and two away from the real values.",
    verdict="HOLDS",
    reason="Numbers trace and reproduce; the CIs are those of a bootstrap over 2 scans (the text says N = 2, a consistency check, not an estimate). The Reading is hedged and correct for the three rows it quotes, and the table itself carries the contradicting row (first-vs-last rotation gap 1.21 [0.72, 1.66]). 'About half' is a pooled value over one plate and one towel scan whose own rotation corrections differ 2.2-fold (0.306 / 0.138 deg). The stronger downstream wording is audited in posefix-C15.",
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C04 section 2 composition and scale
Dp = D["plate"]
add(line=62,
    quote=quote([(53, "after the refinement it is mostly jitter: translation smooth share 0.33 [0.26, 0.38] (RMS smooth 0.87, jitter 1.26 mm), rotation 0.48 [0.39, 0.60] (RMS smooth 0.36, jitter 0.39 deg), tilt vector 0.64 [0.55, 0.77]."),
                 (62, "After the shipped refinement the largest pose residual component is the rotation about the table normal (about 1.8 mm equivalent at the median depth) together with lateral translation (1.3 mm), the vertical components are smallest, and the residual is mostly per-frame jitter, not a consistent bias."),
                 (62, "Cloud scale error (0.15 %, about 0.4 % in volume) is negligible and comes mostly from the sensor.")]),
    numbers=["lines 49-54: total translation 1.31 [1.19, 1.58] mm, rotation 0.41 [0.34, 0.60] deg; lateral 1.26 [1.13, 1.52] vs table-normal 0.20 [0.16, 0.26] mm; yaw 0.36 [0.30, 0.48] deg = 1.77 [1.45, 2.24] mm at 0.27 m; image axes 1.44 [1.20, 1.61]; roll 1.43 [0.96, 1.73]; tilt 0.75 [0.69, 0.99] mm",
             "smooth share: translation 0.33 [0.26, 0.38], rotation 0.48 [0.39, 0.60], tilt vector 0.64 [0.55, 0.77]; exported 0.93 / 0.98",
             "mean rotation-error vector 0.12 [0.10, 0.16] deg vs 0.41 total; mean signed yaw -0.03 [-0.09, 0.10]",
             "line 58: cloud scale error 0.145 [0.079, 0.199] % abs, 0.040 [-0.079, 0.155] signed; with GT poses and the same noisy depth 0.122 %"],
    source_file="results/posefix/step3/residual.md; results/posefix/step3/residual.json",
    source_key="residual.md 'Pose residual after refinement' table (refined (used) column), 'Equivalent displacement' table, fused-cloud table rows cloud_used/used_noisy and cloud_used/gt_noisy; residual.json aggregate.pose_used.*, aggregate.rotation_equivalent_displacement_at_median_depth",
    value_in_file="all quoted values equal the file",
    recomputed={"value": f"From the 25 per-scene records of residual.json: total t {f(D['all']['t_total_med_mm'], 3)}, lateral {f(D['all']['t_lateral_med_mm'], 3)}, yaw equivalent {f(D['all']['equiv_mm_yaw'], 3)} mm, rotation smooth share {f(D['all']['r_smooth_share'], 3)}, scale error abs {f(D['all']['cloud_scale_err_abs_pct'], 3)} % and signed {f(D['all']['cloud_scale_err_signed_pct'], 3)} % reproduce the committed numbers.", "script": S01},
    plates_only=(f"{nplate_sc} plate scenes: {f(Dp['t_total_med_mm'])} mm / {f(Dp['r_total_med_deg'])} deg; lateral {f(Dp['t_lateral_med_mm'])}, table-normal {f(Dp['t_normal_med_mm'])} mm; yaw {Dp['r_yaw_med_deg'][0]:.2f} deg = {f(Dp['equiv_mm_yaw'])} mm, image axes {f(Dp['equiv_mm_image_axes'])}, roll {f(Dp['equiv_mm_roll'])}, tilt {f(Dp['equiv_mm_tilt'])} mm; "
                 f"smooth share translation {f(Dp['t_smooth_share'])}, rotation {f(Dp['r_smooth_share'])}, tilt vector {f(Dp['r_tilt_xy_smooth_share'])}; scale error abs {f(Dp['cloud_scale_err_abs_pct'], 3)} %. Same picture. Source: {J01} (D_residual_step3a.plate)."),
    later_fate="Not corrected in section 2. docs/SURFACE_BIAS.md 0.9b (line 91) quotes the same numbers as 'only about a third i.i.d. jitter; the rest is temporally SMOOTH', which reverses the figure: 0.33 is the smooth share, jitter is two thirds of the translation energy (RMS 1.26 vs 0.87 mm).",
    verdict="OVERSTATED",
    reason="Numbers trace and reproduce. 'Largest component is yaw' is a point estimate: yaw 1.77 [1.45, 2.24] mm against image axes 1.44 [1.20, 1.61], roll 1.43 [0.96, 1.73] and lateral translation 1.26 [1.13, 1.52] overlap; only 'the vertical components are smallest' is separated (0.20 mm; tilt 0.75 mm). 'Mostly per-frame jitter' holds for translation (smooth share 0.33), is half and half for rotation (0.48 [0.39, 0.60], contains 0.5) and fails for the tilt vector (0.64 smooth), the part that matters for the support plane. 'Not a consistent bias' is supported (mean error vector 0.12 deg against 0.41). The scale statement holds.",
    proposed_banner="After the shipped refinement the translation residual is mostly jitter (smooth share 0.33), but the rotation residual is about half smooth (0.48) and its tilt part mostly smooth (0.64); yaw is the largest component by point estimate only.")

# ---------------------------------------------------------------------------------------------------------------------------- C05 section 2 plane
add(line=62,
    quote=quote([(59, "its fit disagrees with gravity by 1.95 [1.18, 2.43] deg on the shipped poses"),
                 (59, "the gravity fallback (fit more than 2 deg off gravity, replaced by the horizontal plane through the lowest band) fires on 12 of 25 scenes (48 %; exported poses 8; GT poses 0). Its height at the dish centre differs from the GT-geometry plane by 4.39 [2.59, 5.57] mm absolute"),
                 (60, "the observed (estimate - GT) regressed on the first-order prediction has slope 0.41 [-0.07, 0.87] (Spearman 0.36 [0.05, 0.58], 78 items, 25 scenes): a partial, noisy propagation."),
                 (62, "The volume-relevant systematic effect is not in the rigid-aligned residual but in the frame: the refined cloud's table stays about 2 deg off gravity, the pipeline's gravity fallback then fits the plane to a tilted table, and the support-plane height error reaches 4.4 mm (8 times the GT-pose value) with random sign.")]),
    numbers=["fit vs gravity 1.95 [1.18, 2.43] deg (GT poses 0.03 [0.02, 0.06], exported 1.58 [1.18, 2.68]); fallback 12 of 25 (exported 8, GT 0)",
             "height offset at the dish centre vs GT-geometry plane, RAW frame: abs 4.39 [2.59, 5.57] mm (GT poses 0.54 [0.43, 0.68], exported 2.92 [1.80, 7.28]), 4.84 in fallback scenes (n = 12), 2.74 where the fit was kept (n = 13); signed 0.20 [-2.58, 2.77], 48 % negative",
             "first-order effect: 5.49 % per mm, 4.11 % per deg; slope 0.41 [-0.07, 0.87] (file: [-0.06, 0.86]); Spearman 0.36 [0.05, 0.58] (file: 0.04); true plane at full strength 26.6 vs 15.0, paired +11.6 [4.5, 18.7]; damped by 0.41: 16.3 [11.3, 24.0], paired +1.3 [-4.6, 5.6] (file [-4.7, 5.8]); tilt only 0.0 [-2.0, 1.7] (file 1.6)"],
    source_file="results/posefix/step3/residual.md; results/posefix/step3/residual.json; results/posefix/step3b/estimator.md (the correction)",
    source_key="residual.md 'support plane the PIPELINE fits' rows pipe_used / pipe_gt / pipe_exported; 'Does the support-plane error reach the volume?' (slope, Spearman, what-if table); residual.json aggregate.pipeline_plane, aggregate.volume_plane_effect",
    value_in_file="headline values equal; four interval ends differ from the committed file in the first or second decimal (slope CI [-0.06, 0.86]; Spearman lower end 0.04; damped what-if +1.3 [-4.7, 5.8]; tilt-only 0.0 [-2.0, 1.6]): the document was written from an earlier bootstrap, no conclusion depends on it",
    recomputed={"value": f"The raw-frame offsets reproduce from the per-scene records: used {f(D['all']['pipe_used_raw_frame_height_offset_abs_mm'], 3)}, fallback scenes {f(D['all']['pipe_used_raw_frame_height_offset_abs_mm_fallback_scenes'], 3)}, kept {f(D['all']['pipe_used_raw_frame_height_offset_abs_mm_fit_kept_scenes'], 3)}, exported {f(D['all']['pipe_exported_raw_frame_height_offset_abs_mm'], 3)}, GT {f(D['all']['pipe_gt_raw_frame_height_offset_abs_mm'], 3)}; fallback 12 of 25, exported 8, GT 0.", "script": S01},
    plates_only=(f"{nplate_sc} plate scenes: fallback fires on {Dp['pipe_used_gravity_fallback'][0]} of {Dp['pipe_used_gravity_fallback'][1]} (exported {Dp['pipe_exported_gravity_fallback'][0]}; bowls 7 of 12), fit vs gravity {f(Dp['pipe_used_fit_tilt_vs_gravity_deg'])} deg, raw-frame height offset abs {f(Dp['pipe_used_raw_frame_height_offset_abs_mm'])} mm (GT poses {f(Dp['pipe_gt_raw_frame_height_offset_abs_mm'])}). "
                 f"The first-order slope and the what-if are per-item and not committed at item level: no plate-only value. Source: {J01} (D_residual_step3a.plate)."),
    later_fate="Corrected in the same document, section 6.4 (line 165): the 4.39 mm was measured in the raw frame, includes the frame's translation offset (a gauge), and in the aligned frame the same plane is 0.84 [0.57, 2.06] mm (hard gate; 0.57 with the gate off), results/posefix/step3b/estimator.md. COORDINATION.md L138-147 (CORRECTION entries): the '~2 deg off true up' is a SIMULATOR ARTEFACT (perturb_poses has no gravity anchor, read in pipeline/synth/lidar.py:204-229); real scans 0.18-0.79 deg, gate fired 0 of 70 (docs/REAL_CHECK.md 159-160). The earlier numbers are still carried by COORDINATION.md L64 and docs/GS_RECON.md 37; docs/CLEANUP_PLAN.md 59 plans a note. Section 2 itself carries no pointer to the correction.",
    verdict="SUPERSEDED",
    reason="The numbers are in the file, but the conclusion drawn from them does not stand. The 4.4 mm is a raw-frame number that includes the frame's translation gauge (0.84 mm aligned, 0.57 mm with the gate off); the 2-degree frame tilt is a property of the simulator's pose model, not of the shipped pipeline; and the first-order analysis used the raw-frame plane error as its predictor, so its slope 0.41 [-0.06, 0.86] and the what-if (+11.6 [4.5, 18.7] for the true plane at full strength) do not measure how a real plane error reaches the volume. The direct experiments of section 6 (re-levelling, anchoring) found no volume effect. Nothing in section 2 marks this.",
    proposed_banner="SUPERSEDED by section 6.4: the 4.4 mm is a raw-frame value that includes the frame's translation offset (0.84 mm in the aligned frame); the 2-degree frame tilt is a simulator artefact (real scans 0.2 to 0.8 deg, gate fired 0 of 70); the first-order analysis below uses the raw-frame value.")

# ---------------------------------------------------------------------------------------------------------------------------- C06 rot-scale 0.5
add(line=130,
    quote=quote([(130, "Rotation-halved scans (`--rot-scale 0.5`, `$S/posefix/half/`): B on them over the 25 DEV scenes, `results/posefix/step3/half_vs_full/score.md`: per-item strict median APE 13.4 [8.7, 17.1] % against 15.0 [11.0, 23.3] % on the full-rotation scans, paired -1.6 [-8.3, 1.4]"),
                 (130, "but after the shipped refinement the poses used by the fusion are the same as on the full-rotation scans (1.27 [0.98, 1.39] mm, 0.43 [0.34, 0.50] deg vs 1.31 mm, 0.41 deg): the refinement erases the difference in rotation drift, and the volume difference is within noise.")]),
    numbers=["B on rotation-halved scans 13.4 [8.7, 17.1] vs 15.0 [11.0, 23.3], paired -1.6 [-8.3, 1.4]; per-name 11.0 [8.4, 16.6] vs 13.8, -2.8 [-7.3, 0.9]; per-scan 8.5 [4.5, 16.1] vs 10.0, -1.4 [-7.7, 6.6]",
             "pose given to the pipeline 5.25 [4.41, 6.97] mm / 1.59 [1.29, 1.89] deg; used by the fusion 1.27 [0.98, 1.39] mm / 0.43 [0.34, 0.50] deg (full rotation 1.31 / 0.41)",
             "section 7 (line 231): b_pg 13.1 (-0.3 [-2.5, 3.4]), e_dn 13.9 (+0.6 [-3.1, 3.0]), f1 14.7 (+1.4 [-2.8, 4.3]) against B-halved 13.4"],
    source_file="results/posefix/step3/half_vs_full/score.md and score.json; results/posefix/step3c/report_rot05_full.md; report_rot05_half.md",
    source_key="score.md rows B (Bhalf) and pose table 'Bhalf'; report_rot05_full.md ident_rot0.5; report_rot05_half.md b_pg_rot0.5, e_dn_rot0.5, f1_rot0.5",
    value_in_file="equal (13.4 [8.7, 17.1]; -1.6 [-8.3, 1.4]; 11.0 [8.4, 16.6], -2.8 [-7.3, 0.9]; 8.5 [4.5, 16.1], -1.4 [-7.7, 6.6]; pose in 5.25 [4.41, 6.97] / 1.59 [1.29, 1.89]; used 1.27 [0.98, 1.39] / 0.43 [0.34, 0.50]; section 7 deltas equal report_rot05_half.md)",
    recomputed=None,
    plates_only=f"not computable: the per-item rows of the rotation-halved B run are not committed (cluster scratch; the local run directories are gone). For orientation, the full-rotation baseline B is {f(pl['B'], 1)} on the {nplate_it} plate items against 15.0 on all 79 ({J01}).",
    later_fate="Recipe v2 uses ROT_SCALE = 0.5 (docs/POSE_REALISTIC.md 30 and 128); 'the refinement erases the difference' is quoted in docs/POSE_REALISTIC.md 80 and 89. docs/POSE_REALISTIC.md 68 (iii): the 6-scene check of rot x 0.5 moves two consistency statistics toward the real values and two away. The gt_poses bug (COORDINATION.md L398-404) does not touch the rot-scaled copies (their source_of is the unperturbed scan; docs/GS_RECON.md 212).",
    verdict="HOLDS",
    reason="Values equal the files; the paired CI contains 0 on all three metrics and the text says 'within noise'. The reason the halved scans are not better (the refinement re-gauges to the input's mean rotation and removes the relative error) is the document's reading, not tested in isolation; the pose-used numbers (1.27 vs 1.31 mm, 0.43 vs 0.41 deg) are equal within their CIs.",
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C07 section 6.4 correction and artefact
add(line=165,
    quote=quote([(165, "the mean over frames of the exported frame's up error is 2.05 [1.26, 2.46] deg (RMS per frame 2.48, max per frame 3.68)"),
                 (165, "So on this synthetic data the fallback should NOT fire: the fit is right, the frame's +Y is wrong. Correction of an earlier number: the 4.39 mm dish-centre height error of section 2 was measured in the raw frame (true plane point taken from the GT frame), so it includes the frame's translation offset, which is a gauge; in the aligned frame the same plane is 0.84 mm (hard gate) off."),
                 (183, "Real counterpart, N = 2 real scans, no GT (`real_up.json`, exported poses, table normal against +Y; includes the real table's own tilt and the plane-fit error, so it is an upper bound of the frame's up error): per-frame median 0.74 deg (292 frames, p90 1.05) and 0.70 deg (207 frames, p90 1.24); fused coarse plane 0.79 and 0.35 deg; g1 ring plane 1.57 and 0.37 deg.")]),
    numbers=["exported frame up error 2.05 [1.26, 2.46] deg, RMS per frame 2.48 [1.64, 3.09], max 3.68; R0 mean 2.05 [1.26, 2.46], RMS 2.06, 99 % one coherent rotation",
             "R0, gate behaviour (aligned frame, 25 scenes): hard gate 12 fallbacks, normal 1.90 [0.14, 2.57] deg, height 0.84 [0.57, 2.06] mm; gate off 0 fallbacks, 0.11 [0.07, 0.15] deg, 0.57 [0.32, 1.27] mm; shrink 0.11 deg, 0.56 mm",
             "raw-frame 4.39 mm (section 2) vs aligned 0.84 mm",
             "real_up.json: per-frame median 0.74 / 0.70 deg, p90 1.05 / 1.24, fused coarse 0.79 / 0.35, g1 1.57 / 0.37"],
    source_file="results/posefix/step3b/estimator.md; estimator.json; results/posefix/step3b/real_up.json; code: pipeline/synth/lidar.py:204-229 (perturb_poses), pipeline/foodscan/run_meal.py:41 (ARKIT_UP), pipeline/foodscan/volume.py:118-152, 159 (hard gate, max_tilt_deg 2.0), pipeline/eval/posefix_resid.py:179-200 (pipeline_plane, RAW frame)",
    source_key="estimator.md 'GT diagnostic' table (exported, R0), 'R0: what the pipeline's plane does with the gate' table (hard / fit / shrink); real_up.json[*].per_frame_median, per_frame_p90, fused_coarse_deg, fused_g1_deg",
    value_in_file="all quoted values equal the files (2.05 [1.26, 2.46]; 2.48; 3.68; 1.90 [0.14, 2.57]; 0.84 [0.57, 2.06]; 0.11 [0.07, 0.15]; 0.57 [0.32, 1.27]; real_up 0.7395 / 0.70, p90 1.048 / 1.24, 0.787 / 0.351, 1.569 / 0.365)",
    recomputed={"value": "Code read, nothing re-run: perturb_poses accumulates a world-frame rotation random walk R_d = Rodrigues(v_r) R_d with D_0 = I and no gravity term; run_meal.ARKIT_UP = [0, 1, 0] is a constant; the hard gate replaces a fit more than max_tilt_deg = 2.0 off +Y by the horizontal plane; posefix_resid.pipeline_plane measures in the raw frame against the GT-frame plane point. estimator.json holds aggregates only.", "script": "none (code reading)"},
    plates_only="not computable: estimator.json and real_up.json hold aggregates / 2 real scans only (one plate, one towel scan). The raw-frame 4.39 mm on plates alone is 3.86 [1.33, 5.40] mm (13 scenes, posefix-C05).",
    later_fate="COORDINATION.md L138-147 carries this correction ('the fused frame ~2 deg off true up is a SIMULATOR ARTEFACT'; 'the 4.4 mm dish-centre height error was measured in the raw frame'); docs/REAL_CHECK.md 159-160 and docs/POSE_DEPTH_REFINE.md 183 / 196 add the real-scan evidence (N = 2). Not carried: section 2 of this document, docs/GS_RECON.md 37 and COORDINATION.md L64 still state the 4.4 mm and 2 degrees. docs/REAL_CHECK.md (lines 140-142) gives per-frame medians 0.81 / 0.81 deg for the same two scans (another per-frame estimator); the fused values agree (0.79 / 0.35).",
    verdict="HOLDS",
    reason="Numbers equal the files; the mechanism is verified in code (the simulator's pose model has no gravity anchor, the volume stage uses a constant +Y and a 2-degree gate), so for the simulation the correction is right: the fit is right, the frame is wrong. The status 'artefact' rests on that construction plus 2 real scans (0.18-0.79 deg, an upper bound, the table assumed level); the document says it supports 'smaller than in the simulation', not a measurement. 'Mean over frames of the up error' is the angle of the mean implied up vector (per-frame median 2.00 deg).",
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C08 frame fixes
add(line=181,
    quote=quote([(181, "Finding: **no detectable difference at N = 79 items / 25 scenes** on the primary metric. The frame is fixed (up error 2.10 -> 0.15 deg, fallbacks 12 -> 5, 1 with the post hoc cap) and the plane is now fitted instead of replaced by a horizontal one, yet the volume does not improve, as the first-order what-if of section 2 predicted: the plane height was already within about 1 mm in the aligned frame, and the item volumes are referenced to item-local support."),
                 (181, "Learned correction ON (secondary, flagged: the learned features include the in-run refinement diagnostics, which are absent for every pose arm, so it is not comparable with the stored corrected B): g_level g1 15.8 vs B-corrected 18.0, paired -2.2 [-6.2, 3.3]; g1_cap8 -3.0 [-7.8, 2.9]."),
                 (196, "Share of the pose-related per-item gap (B 15.0 to GT poses 11.0) closed by anchoring alone: 0.36 [-1.94, 2.31] (g_level on the anchored scans: -0.15 [-3.24, 2.46]); N = 25 scenes / 79 items."),
                 (196, "Learned correction ON (secondary, flagged as before): B anchored 13.6 vs standard corrected B 18.0, paired -4.4 [-9.0, 2.2].")]),
    numbers=["g_level (g1) 15.8 [10.6, 20.7], paired +0.8 [-4.1, 3.4]; cap8 15.0 [10.0, 20.0], 0.0 [-6.5, 2.6]; g2 17.3 +2.3 [-2.3, 4.5]; g3 14.6 -0.4 [-5.3, 3.0]; g4 = g1; B 15.0 [11.0, 23.3]; gap closed (B - NP) -0.10 [-0.57, 0.45]; up error 2.10 -> 0.15 deg; fallbacks 12 -> 5 / 1 / 5 / 6 / 5 (g1 / cap8 / g2 / g3 / g4)",
             "anchored: B anchored 13.6 [9.1, 18.3], -1.4 [-8.3, 1.8]; g_level anchored 15.6 [9.0, 19.7], +0.6 [-6.8, 2.9]; share of the B -> P gap 0.36 [-1.94, 2.31] and -0.15 [-3.24, 2.46]; fallbacks 12 -> 2 and 1 of 25",
             "learned correction ON rows: g1 15.8 vs corrected B 18.0 paired -2.2 [-6.2, 3.3]; cap8 -3.0 [-7.8, 2.9]; B anchored vs corrected B -4.4 [-9.0, 2.2]"],
    source_file="results/posefix/step3b/score_raw/score.md, score.json; estimator.md; fallback_after.json; grav_raw/score.md; grav_gap_vs_P.txt; score_corr/score.json; grav_corr/score.json",
    source_key="score_raw rows g_level_g1..g4, g_level_g1_cap8, B, NP; fallback_after.json fallback counts; grav_raw rows B_grav, g_level_grav; grav_gap_vs_P.txt 'Bg' and 'Gg'; score_corr / grav_corr arms[*].item, name, scan, bias_item",
    value_in_file="every quoted value equals the files (0.36 [-1.94, 2.31] and -0.15 [-3.24, 2.46] in grav_gap_vs_P.txt; fallbacks 12 / 5 / 1 / 5 / 6 / 5 in fallback_after.json). Section 7 line 233 prints the same anchor share as 0.35 (file value 0.36). The anchored-condition fallback counts (2 / 25, 1 / 25, 0 / 25) have no committed file (run jsons are on the cluster).",
    recomputed={"value": f"{tok['doc_numeric_tokens_compared']} numeric tokens of the document's tables in sections 6.4, 6.5, 7, 8.2 were matched in order against the committed files, {tok['matched']} matched (6.4: 6 rows, 6.5: 4 rows). Learned-correction-ON check: in score_corr.json and grav_corr/score.json the item, name, scan medians and the bias of every pose arm (g_level g1-g4, cap8, B anchored, g_level anchored) are identical to the raw rows to 1e-12, while stored B, P, NP change (B 15.03 -> 18.03).", "script": f"{S02}; {J02} (learned_correction_on_vs_raw)"},
    plates_only=f"not computable: per-item rows of the g_level arms, of B anchored and of NP are not committed. Same-set references on plates: B {f(pl['B'], 1)} and GT poses {f(pl['GT_poses'], 1)} ({nplate_it} items / {nplate_sc} scenes), so the B -> P gap that the 0.36 is a share of is 2.7 points on plates, not 4.0 ({J01}).",
    later_fate="Real-data side: docs/REAL_CHECK.md 159-160 (up error 0.18-0.79 deg, gate 0 of 70; pose arms a_icp, e_dn, b_pg, g1 on the real scans move volume -1.3..+4.2 % vs the shipped refinement, inside noise: COORDINATION.md L179-181), so the motivation for g_level is a simulator artefact (posefix-C07). docs/GS_RECON.md 37 repeats that re-levelling does not change volume.",
    verdict="HOLDS",
    reason=("The primary (raw-volume) comparisons are in the files and every paired CI contains 0. Three qualifications. (1) 'as the first-order what-if of section 2 predicted' is loose: the full-strength what-if of section 2 predicted +11.6 for the true plane, only the damped version (+1.3) agrees, and its input was the raw-frame plane error (posefix-C05). "
            "(2) The learned-correction-ON rows are not results about the arms: for every pose arm the corrected medians equal the raw ones to 1e-12, so 'paired -2.2 / -3.0 / -4.4' is the raw arm minus the corrected stored B, i.e. the cost of the correction on B (15.0 -> 18.0), not an effect of levelling or anchoring; the document flags non-comparability but gives a different cause (features) and does not say the numbers equal the raw ones. "
            "(3) 0.35 (line 233) vs 0.36 (file)."),
    proposed_banner="The learned-correction-ON rows of the pose arms equal their raw rows (the correction had no effect in these runs); only the raw comparison is a result.")

# ---------------------------------------------------------------------------------------------------------------------------- C09 pre-registration integrity
add(line=74,
    quote=quote([(74, "Only the small grids listed per arm, on the 25 DEV scenes, chosen by the arm's own pose error (rigid translation + rotation rank sum) or depth error against GT (`gt/depth_clean`), NOT by volume APE."),
                 (101, "**Selection rule**: the arm (or combination) with the lowest primary median on DEV; ties (difference below 0.5 percentage points) broken by lower runtime."),
                 (200, "Tuning grids were run by pose / depth error against GT only (`results/posefix/step3c/grid/*.md`, `.json`), volume was not used."),
                 (205, "The TSDF render uses a plane intersection with the nearest zero-crossing instead of Open3D `ray_cast`, which hung intermittently in this environment (commit 9d456c23); the pre-registered method (depth rendered from the all-frame TSDF, accepted within 8 mm) is otherwise unchanged.")]),
    numbers=["sections 1-5 unchanged since commit eb7394e3 (2026-12-02 22:32); first arm run 2026-12-03 09:39-10:42",
             "grids committed: a_icp 9 points (all 1.31-1.39 mm, 0.416-0.442 deg, 1-2 refused), b_pg 3 (angle30 chosen, refuses 21 / 11 / 6 of 25), e_dn none + K4 / K6 / K10 median 1.22 / 1.19 / 1.15 + tsdf 1.12 [1.01, 1.31] vs 1.36 mm; e_bias (4 points, chosen grid32x24 smooth1, 1.22 [1.13, 1.46]) and c_col (1 point) exist only in /home/nate/data/foodseg_main/posefix/grid",
             "selection: unrounded medians f1 13.150, b_pg 13.199, e_dn 13.223, e_bias 13.420 (all within 0.5 pp of f1); runtimes f1 67.3, b_pg 15.9, e_dn 14.9, e_bias 200.5 s -> e_dn",
             "disclosed deviations: TSDF render (commit 9d456c23), d_dish not implemented, c_col one grid point (s901000: 2 updates kept, 70 rejected of 72), b_pg setting refuses 21 of 25, TEST run locally (section 3.5 said a GPU dump was needed)"],
    source_file="git history of docs/POSE_DEPTH_REFINE.md; /home/nate/data/foodseg_main/posefix/STATUS_local.md; results/posefix/step3c/grid/a_icp.md, b_pg.md, e_dn.md (+ .json); results/posefix/step3c/report_dev.json; /home/nate/data/foodseg_main/posefix/grid/e_bias/*.md and grid/c_col/s901000.json (uncommitted)",
    source_key="report_dev.json arms[*].item[0], runtime_incl_components_s; grid md tables ('chosen' rows, rank sum, refused); c_col s901000.json info.updates_kept / updates_rejected",
    value_in_file="grid tables and report_dev.json equal the document (a_icp passes2_frac0.3 chosen rank sum 2; b_pg angle30 chosen, refused 21 / 11 / 6; e_dn tsdf chosen 1.12 [1.01, 1.31]); e_bias grid file (local, uncommitted) gives grid32x24_smooth1 chosen 1.22 [1.13, 1.46]; c_col s901000.json: updates_kept 2, updates_rejected 70",
    recomputed={"value": "git diff -U0 eb7394e3 HEAD on the document: one appended hunk; tie rule re-applied to the unrounded medians of report_dev.json: four arms (f1, b_pg, e_dn, e_bias) lie within 0.5 pp of the lowest (f1 13.150); lowest runtime among them e_dn (14.9 s vs b_pg 15.9 s).", "script": "none (git; report_dev.json read directly)"},
    plates_only="n/a (procedure)",
    later_fate="Not changed. The e_bias and c_col grid summaries were never copied into results/posefix (only a_icp, b_pg, e_dn grids are committed; the other worktree state-of-work-and-fixes has the same tree). TEST was then run once for the frozen e_dn (section 7, posefix-C10).",
    verdict="HOLDS",
    reason="Verified: the registered section 3 is unchanged since the pre-registration commit and arms were first scored the next morning; every grid was chosen by pose or depth error, never by volume (grid files); the selection rule applied to the unrounded medians gives e_dn; deviations are disclosed in the text (TSDF render, d_dish not built, c_col single point, b_pg refuses 21 of 25 because the rank-sum rule prefers it). The DEV medians of the arm the rule selects are selection winners, so they are optimistic, but no benefit is claimed. Not traceable to any committed file: 'a_icp started from the GT poses on one scene ends at 1.3-1.8 mm after 1-2 passes' (line 229).",
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C10 section 7 results
add(line=229,
    quote=quote([(229, "Every arm's paired CI against B includes 0: no detectable difference at N = 79 items / 25 scenes (the selection rule's wording)."),
                 (229, "**No pose arm lowers the pose error the fusion used**: a_icp 1.31 mm / 0.43 deg, c_col 1.32 / 0.43, e_bias 1.37 / 0.43, b_pg 1.44 / 0.48 against R0 1.31 / 0.41"),
                 (229, "**Selection by the pre-registered rule**: the lowest medians are f1 13.15, b_pg 13.20, e_dn 13.22, e_bias 13.42 (all within 0.5 pp, a tie); the lowest runtime among them is e_dn (15 s), so **e_dn (TSDF method) is the selected arm; it is not better than B (-1.8 [-6.4, 0.6])**."),
                 (235, "TEST (29 scenes with N % 4 in 2, 3, run once, frozen e_dn, local; `report_test_e_dn.md`): e_dn 11.1 [7.2, 16.1] against B 11.3 [7.0, 15.8] (the stored TEST B 11.3 is reproduced exactly by the local `ident` run), paired -0.2 [-3.3, 4.6]; per-name -0.4 [-4.2, 4.2], per-scan +1.5 [-2.4, 8.4]; pose error unchanged (1.10 mm / 0.38 deg), depth error 1.47 -> 1.17 mm. No detectable difference.")]),
    numbers=["DEV, 25 scenes / 79 items, learned correction off: B 15.0 [11.0, 23.3]; a_icp 14.4 (-0.7 [-4.9, 1.1]); a_icp_E 18.9 (+3.9 [-2.1, 8.1], 12 refused); b_pg 13.2 (-1.8 [-6.0, 0.1], 21 refused); c_col 14.0 (-1.0 [-5.8, 1.2]); e_dn 13.2 (-1.8 [-6.4, 0.6]); e_bias 13.4 (-1.6 [-7.7, 0.1]); f1 13.2 (-1.9 [-7.2, 0.5]); f2 15.7 (+0.6); f3 14.0 (-1.1); f4 13.8 (-1.2); P 11.0; NP 7.4 [5.3, 13.6]",
             "pose used by the fusion: a_icp 1.31 / 0.43, c_col 1.32 / 0.43, e_bias 1.37 / 0.43, b_pg 1.44 / 0.48 vs ident 1.31 / 0.41; depth e_dn 1.36 -> 1.12 mm",
             "TEST (29 scenes): e_dn 11.1 [7.2, 16.1] vs B 11.3 [7.0, 15.8], paired -0.2 [-3.3, 4.6]; per-name -0.4 [-4.2, 4.2]; per-scan +1.5 [-2.4, 8.4]; pose 1.10 mm / 0.38 deg; depth 1.47 -> 1.17 mm"],
    source_file="results/posefix/step3c/report_dev.md and report_dev.json; report_test_e_dn.md and .json; score_ident_local.md",
    source_key="report_dev.md three tables (scores, pose / depth, runtime and refused) rows ident, a_icp ... f4, P, NP; report_test_e_dn.md rows e_dn, B, Bstored",
    value_in_file=f"all {m7} of {t7} numeric tokens of the 13 rows of the section 7 table match; text numbers equal (13.15 / 13.199 / 13.223 / 13.420 unrounded; runtime e_dn 14.9 s, b_pg 15.9 s); TEST rows equal; ident 15.0 [11.0, 22.9] in score_ident_local.md (2000-draw CI) as stated",
    recomputed={"value": f"Table trace: {t7} tokens of the 13 rows of the section 7 table compared, {m7} matched. Of the 30 paired CIs against B in report_dev.json (10 arms x per-item, per-name, per-scan) the only one that excludes 0 is a_icp_E per-name (+3.76 [0.06, 8.71], the bad side; not in the document's table). The B, refinement-off and GT-pose medians reproduce from item_scatter.csv (posefix-C02).", "script": S02},
    plates_only=f"not computable: per-item rows of the arm runs are not committed and the local run directories (/home/nate/data/foodseg_main/posefix/runs) no longer exist. Plate-only B is {f(pl['B'], 1)} ({nplate_it} items / {nplate_sc} scenes) against 15.0 mixed. TEST (29 scenes) mixes plates and bowls too; no plate split is committed.",
    later_fate="docs/FROZEN_CONFIG.md 235 lists 'extra pose / depth arms (ICP, depth odometry, pose-graph, COLMAP SfM, gravity anchor, smoother depth)' as 'better poses or depth edges do not lower volume error; the shipped refinement stays' (cites this section). Real scans: pose arms inside noise (COORDINATION.md L181). docs/GS_RECON.md: a differentiable-SDF method does lower the pose residual (1.31 -> 0.84 mm, 0.41 -> 0.21 deg) with no volume change, so 'no pose arm lowers the pose error' is true of the registered arms only (the document says so at line 237).",
    verdict="HOLDS",
    reason="Every table value matches the files, the selection rule is applied correctly (tie within 0.5 pp, lowest runtime) and the text claims no benefit: all primary paired CIs contain 0 on DEV and TEST (-0.2 [-3.3, 4.6]). Selection and DEV scoring use the same scenes, so the selected arm's 13.2 is optimistic; TEST is a clean single run of the frozen arm. Note: the e_dn depth gain (1.36 -> 1.12 mm) is real in depth and does not reach volume. Scope: mixed plates and bowls, N = 79 items / 25 scenes, simulation only.",
    proposed_banner=None)

# ---------------------------------------------------------------------------------------------------------------------------- C11 H_anchor
Fn, Fi, Fl, Fh, Fz = F["v3b_nom"], F["iphone_v2"], F["v3b_low"], F["v3b_high"], F["noise_free"]
add(line=272,
    quote=quote([(272, "**Verdict on H_anchor: not supported.** At v3b_nom the anchor closes 0.48 of the B -> P signed-bias gap (point estimate just below the pre-declared 0.5) with a CI of [-0.45, 1.00], and the paired difference of the signed medians B_grav - B is -5.2 [-9.9, 2.2], which includes 0: the pre-declared condition (fraction >= 0.5 AND CI of the paired difference excluding 0) fails on both counts at N = 29 scenes.")]),
    numbers=["tdsim DEV 29 scenes / 93 items, GT masks, correction off, v3b_nom signed bias: B +13.5 [6.4, 19.8], B_grav +8.3 [2.4, 19.2], P +2.8 [-1.2, 9.4]; gap closed 0.48 [-0.45, 1.00]; paired B_grav - B -5.2 [-9.9, 2.2]; B_grav - P +5.5 [0.0, 11.0]",
             "other sensors: iphone_v2 1.19 [-2.73, 7.14], v3b_low 0.34 [-0.41, 1.03], v3b_high 3.69 [-8.83, 9.79]",
             "pre-declared rule (line 253): fraction >= 0.5 AND CI of paired signed difference excludes 0"],
    source_file="results/posefix/step3c/v3b/anchor.json and anchor.md",
    source_key="anchor.json[v3b_nom].arms.{B,B_grav,P}.signed; .paired['signed B_grav - B']; .gap_closed_signed_bias",
    value_in_file="equal: 0.48 [-0.45, 1.00]; -5.2 [-9.9, 2.2]; B 13.5 / B_grav 8.3 / P 2.8; rule evaluated from the file: fraction >= 0.5 False, CI excludes 0 False, tilt B_grav <= half of B False, plane height error lower False",
    recomputed={"value": f"Rung B rows of the 29 DEV scenes (results/corrfit_policy/sensor_*_items.csv, stock pipeline, GT masks, correction off) reproduce the B column of the table exactly on all 93 items: signed {f(Fi['all']['B_signed_median'], 1)} / {f(Fl['all']['B_signed_median'], 1)} / {f(Fn['all']['B_signed_median'], 1)} / {f(Fh['all']['B_signed_median'], 1)} / {f(Fz['all']['B_signed_median'], 1)} (iphone_v2, v3b_low, v3b_nom, v3b_high, noise-free). B_grav and P rows are not committed per item, so the fraction itself is not recomputed.", "script": f"{S01}; {S02}"},
    plates_only=(f"B_grav and P are not committed per item: the fraction cannot be recomputed on plates. Rung B alone on the {Fn['plate']['n_items']} plate items / {Fn['plate']['n_scenes']} plate scenes: signed bias iphone_v2 {f(Fi['plate']['B_signed_median'], 1)}, v3b_low {f(Fl['plate']['B_signed_median'], 1)}, v3b_nom {f(Fn['plate']['B_signed_median'], 1)}, v3b_high {f(Fh['plate']['B_signed_median'], 1)}, noise-free {f(Fz['plate']['B_signed_median'], 1)} "
                 f"(mixed +17.6 / +11.3 / +13.5 / +13.9 / +9.2; bowls {Fi['bowl']['B_signed_median'][0]:+.1f} / {Fl['bowl']['B_signed_median'][0]:+.1f} / {Fn['bowl']['B_signed_median'][0]:+.1f} / {Fh['bowl']['B_signed_median'][0]:+.1f} / {Fz['bowl']['B_signed_median'][0]:+.1f}); same point estimates as the lidarsim audit (results/par_claims/lidarsim.json C38 / C43; its CIs use 10000 draws, mine 5000)."
                 f"So the 10.7-point B -> P gap the anchor is measured against is smaller on plates. Source: {J01} (F_section8_rungB_by_dish)."),
    later_fate="Quoted as established in docs/POSE_REALISTIC.md 90, docs/SURFACE_BIAS.md 83 and COORDINATION.md L617-618, L749. gsrecon's 'mechanism (consistent, not separately tested)' that the over-estimate follows the global frame error (COORDINATION.md L607; docs/GS_RECON.md sec 10) is what this test did not support. The 'gap' used here is a difference of medians (13.5 - 2.8 = 10.7); docs/SURFACE_BIAS.md 0.9c reports the B - P gap as +7.7 points (median of paired differences), under which the anchor's share would differ (not recomputable: no rows).",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Trace is exact and the pre-declared rule is applied correctly: the fraction 0.48 is just under 0.5 and the CI of the paired difference [-9.9, 2.2] contains 0. 'Not supported' is the right wording and is not 'refuted': the CI of the fraction [-0.45, 1.00] is compatible with 0 and with 1. The gap itself is a mixed-set statement: on the 50 plate items the rung-B signed bias at v3b_nom is +9.2 [5.2, 18.6], not +13.5, and +0.4 [-5.2, 7.8] under noise-free depth, with the bowls at +14.5 and +25.7. P on plates is not committed, so the plate-only fraction cannot be given.",
    proposed_banner="Mixed plates and bowls (29 scenes / 93 items): on the 50 plate items alone rung B at v3b_nom is +9.2 [5.2, 18.6], not +13.5; B_grav and P are not available per item, so the 0.48 cannot be recomputed on plates.")

# ---------------------------------------------------------------------------------------------------------------------------- C12 mechanism reading
add(line=272,
    quote=quote([(272, "The mechanism check also fails: the anchor lowers the global frame error (13.6 -> 10.7 mm, 2.30 -> 1.77 deg) and halves the gravity fallbacks, but the median plane tilt and the plane height error at the dish centre (about 4.5 mm against 0.5 mm for P) do not move."),
                 (272, "The residual B -> P difference sits where the section 2 analysis found it: the support-plane height at the dish centre (4.4 mm vs 0.5 mm) is not repaired by re-levelling, and the per-frame jitter after the shipped refinement (1.9 mm, 0.64 deg here) is untouched by the anchor.")]),
    numbers=["v3b_nom: frame error B 13.6 mm / 2.30 deg, B_grav 10.7 mm / 1.77 deg; gravity fallback 38 % -> 17 % (P 0 %); plane tilt vs true up B 0.97 [0.00, 1.43], B_grav 0.97 [0.36, 1.20], P 0.05 deg; plane height error at the dish centre abs B 4.46 [2.82, 8.61], B_grav 4.64 [3.11, 7.23], P 0.50 [0.39, 0.68] mm; rigid residual 1.87 vs 1.88 mm, 0.64 deg"],
    source_file="results/posefix/step3c/v3b/anchor.json and anchor.md; code pipeline/eval/posefix_arm_v3b.py:97, 249-250 and pipeline/eval/posefix_resid.py:179-200",
    source_key="anchor.json[v3b_nom].arms.{B,B_grav,P}.plane_tilt_deg, plane_offset_mm_abs, gravity_fallback_share, pose_raw_t_med, pose_raw_r_med; posefix_arm_v3b.py line 97 met['plane'] = RS.pipeline_plane(...); posefix_resid.pipeline_plane docstring 'in the RAW world frame (no alignment)'",
    value_in_file="all values equal the file (4.46 [2.82, 8.61], 4.64 [3.11, 7.23], 0.50 [0.39, 0.68]; tilt 0.97 / 0.97 / 0.05; fallback 0.38 / 0.17 / 0.00; frame error 13.6 / 10.7 mm, 2.30 / 1.77 deg)",
    recomputed={"value": "Code read: plane_offset_mm_* of anchor.json are computed by posefix_resid.pipeline_plane, which measures the fitted plane in the raw (unaligned) world frame against the GT-frame table point at the dish centre; the frame's translation offset (13.6 mm unaligned, 10.7 mm after anchoring) therefore enters the 'height error'. Section 6.4 of the same document states that this is how the 4.39 mm of section 2 arose and that the aligned value is 0.84 mm. The anchor rotates about the dish-centre point, so apart from a changed gate decision it does not move this number.", "script": "none (code reading)"},
    plates_only="not computable (aggregates only; B_grav rows not committed per item).",
    later_fate="Section 6.4 of the same document (line 165) and COORDINATION.md L143 call the raw-frame dish-centre height error 'mostly an irrelevant frame offset' (aligned: 0.84 mm). Section 8.2b of the same document (post hoc b_aligned, which removes the whole frame error incl. translation) then shows the gap does not sit in the frame, so the 8.1 sentence 'sits where the section 2 analysis found it' is superseded within the document; line 272 does not carry that.",
    verdict="OVERSTATED",
    reason="The pre-declared mechanism check is reported correctly (tilt and height do not move; the fraction and CI fail). The reading drawn from it is not supported: the 'plane height error at the dish centre' of 8.1 is the same raw-frame, gauge-contaminated quantity that section 6.4 corrected (4.39 mm raw vs 0.84 mm aligned), the anchor pivots about that very point, and the tilt median is hidden by the horizontal fallback planes (the text says so). So '4.4 mm vs 0.5 mm is not repaired by re-levelling' and 'the residual B -> P difference sits where the section 2 analysis found it' have no support here; section 8.2b points the other way.",
    proposed_banner="The 4.5 mm / 0.5 mm plane heights are raw-frame values that include the frame's translation offset (section 6.4: 0.84 mm aligned); they do not show where the B -> P gap sits (see 8.2b).")

# ---------------------------------------------------------------------------------------------------------------------------- C13 section 8.2 frozen arms x sensors
add(line=300,
    quote=quote([(300, "(i) **At v3b_nom no arm closes a real part of the B -> P gap**: the largest fraction of the signed-bias gap is 0.25 (a_icp, f4), every CI contains 0, no paired APE CI excludes 0 on the good side (b_pg's +1.1 [0.0, 6.8] touches 0 on the bad side), no arm lowers the rigid pose error the fusion used"),
                 (300, "(ii) The only paired CI that excludes 0 on the good side in the whole table is f4 under iphone_v2 (-4.0 [-6.8, -0.2]); it is one of 45 paired comparisons (9 arms x 5 sensors) at the 95 % level, so about two such CIs are expected by chance; it is not treated as an effect."),
                 (300, "(iii) The depth arms lower the depth error against clean under iphone_v2 (e_dn 1.40 -> 1.10 mm) but not under v3b_low (1.18 -> 1.41 mm), v3b_nom (1.64 -> 1.71 mm) or v3b_high (3.53 -> 3.25 mm, lower): the denoising settings tuned on iphone_v2 do not transfer to the calibrated noise structure."),
                 (300, "(iv) Under noise-free depth the shipped refinement is nearly exact (0.21 mm / 0.07 deg) yet the signed bias is +9.2 against +2.5 at P.")]),
    numbers=["9 arms x 5 sensors on 29 tdsim DEV scenes / 93 items, iphone_v2-tuned settings frozen, GT masks, correction off; v3b_nom signed-bias gap closed a_icp 0.25 [-0.22, 0.70], f4 0.25 [-0.31, 1.07], others <= 0.17; rigid pose B 1.87 mm / 0.64 deg, a_icp 1.87 / 0.61, e_bias 2.03",
             "only paired APE CI vs B excluding 0: f4 iphone_v2 -3.98 [-6.85, -0.18]; 1 of 45 arm x sensor comparisons",
             "depth error ident -> e_dn: iphone_v2 1.40 -> 1.10, v3b_low 1.18 -> 1.41, v3b_nom 1.64 -> 1.71, v3b_high 3.53 -> 3.25 mm; b_pg refused 21 / 26 / 26 / 23 / 13 of 29",
             "noise-free: B pose 0.21 mm / 0.07 deg, signed +9.2 vs P +2.5"],
    source_file="results/posefix/step3c/v3b/score_frozen_arms.json and .md",
    source_key="score_frozen_arms.json[sensor].arms[arm].signed_bias_median, delta_vs_B, gap_closed_signed, pose_final_rigid_t_med / _r_med, depth_med_abs_mm, refused",
    value_in_file=f"the document's section 8.2 table (11 arms x 5 sensors = 55 cells) matches the file: {m82} of {t82} numeric tokens; CI scan of the file: exactly one of 45 paired CIs excludes 0 (f4, iphone_v2, -3.98 [-6.85, -0.18]); no gap-closed CI excludes 0",
    recomputed={"value": f"Rung B of the 29 DEV scenes from rows: plate items {Fn['plate']['n_items']} / {Fn['plate']['n_scenes']} scenes; B signed {f(Fi['plate']['B_signed_median'], 1)} (iphone_v2), {f(Fl['plate']['B_signed_median'], 1)} (v3b_low), {f(Fn['plate']['B_signed_median'], 1)} (v3b_nom), {f(Fh['plate']['B_signed_median'], 1)} (v3b_high), {f(Fz['plate']['B_signed_median'], 1)} (noise-free).", "script": f"{S01}; {S02}"},
    plates_only=(f"arm rows (a_icp ... f4, P) are cluster-only: no plate-only arm value. Rung B alone on {Fn['plate']['n_items']} plate items / {Fn['plate']['n_scenes']} scenes: signed bias {Fi['plate']['B_signed_median'][0]:+.1f} / {Fl['plate']['B_signed_median'][0]:+.1f} / {Fn['plate']['B_signed_median'][0]:+.1f} / {Fh['plate']['B_signed_median'][0]:+.1f} / {Fz['plate']['B_signed_median'][0]:+.1f} (iphone_v2 / v3b_low / v3b_nom / v3b_high / noise-free) against the mixed +17.6 / +11.3 / +13.5 / +13.9 / +9.2; strict APE {Fi['plate']['B_strict_ape_median'][0]:.1f} / {Fl['plate']['B_strict_ape_median'][0]:.1f} / {Fn['plate']['B_strict_ape_median'][0]:.1f} / {Fh['plate']['B_strict_ape_median'][0]:.1f} / {Fz['plate']['B_strict_ape_median'][0]:.1f}. "
                 f"Statement (iv) is a bowl effect: under noise-free depth the plate-only B is {Fz['plate']['B_signed_median'][0]:+.1f}, the bowls {Fz['bowl']['B_signed_median'][0]:+.1f}. Source: {J01} (F_section8_rungB_by_dish)."),
    later_fate="COORDINATION.md L748 repeats the null; docs/GS_RECON.md sec 10 reports the same null for the gsr arm under v3b (signed bias stays +13.4 %). docs/LIDAR_SIM_V3.md audit (results/par_claims/lidarsim.json C38 / C43) already gives the plate-only rung B values used here.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Table, CI scan, depth numbers and refusal counts equal the files and the 45-comparison argument is correct (one CI excludes 0, as expected by chance). Wording: in (iii) 'but not under ... v3b_high (3.53 -> 3.25 mm, lower)' is self-contradictory: the depth error does fall at v3b_high; the non-transfer holds for v3b_low and v3b_nom only. Scope: (iv) and the whole 'B -> P gap' premise are mixed-set statements: with noise-free depth the plate-only rung B signed bias is +0.4 [-5.2, 7.8] (bowls +25.7), so the over-estimate that survives an exact refinement is a bowl effect; arms and P cannot be filtered to plates.",
    proposed_banner="Mixed plates and bowls: on plates alone rung B is +9.2 at v3b_nom and +0.4 under noise-free depth (mixed +13.5 / +9.2); statement (iv) is a bowl effect; arm rows are not available per item.")

# ---------------------------------------------------------------------------------------------------------------------------- C14 section 8.2b
add(line=304,
    quote=quote([(304, "Result (29 scenes, 93 items): iphone_v2 signed +15.7 (B +17.6, P +13.0; gap closed 0.40 [-4.97, 3.64]); v3b_nom +11.4 [6.7, 18.5] (B +13.5, P +2.8; gap closed 0.19 [-1.27, 0.51]); noise-free +5.8 (B +9.2, P +2.5; gap closed 0.51 [-1.95, 2.44])."),
                 (304, "this says: the over-estimate that GT poses remove is not carried by the global frame; it goes with the per-frame residual of the shipped poses (1.87 mm / 0.64 deg under v3b_nom), which none of the arms of section 3 lowers"),
                 (304, "Consistent with, but not shown by, this: per-frame jitter of about 2 mm thickens the fused surfaces and inflates the carved volume. The one experiment that would show it: poses = GT plus synthetic per-frame jitter of the measured size (1.9 mm, 0.64 deg; `surfbias_run --rungs PJ` exists for this) against P, on these scenes under v3b_nom (proposed, not run).")]),
    numbers=["b_aligned (R0 aligned rigidly to GT): signed +15.7 (iphone_v2), +11.4 [6.7, 18.5] (v3b_nom), +5.8 (noise-free); signed gap closed 0.40 [-4.97, 3.64], 0.19 [-1.27, 0.51], 0.51 [-1.95, 2.44]; APE gap closed (not quoted) 0.58 [-2.22, 1.77], 0.57 [-6.10, 7.68], 0.98 [-3.93, 5.35]",
             "-2.1 pp of the 10.7 pp B -> P gap at v3b_nom"],
    source_file="results/posefix/step3c/v3b/score_post_hoc_b_aligned.json and .md; docs/SURFACE_BIAS.md (3b, 0.9b, 0.9c) and COORDINATION.md L791-794 (the later experiment)",
    source_key="score_post_hoc_b_aligned.json[sensor].arms.b_aligned.signed_bias_median, gap_closed_signed, gap_closed_volume",
    value_in_file="b_aligned numbers equal the file (+15.7, +11.4 [6.7, 18.5], +5.8; 0.40 [-4.97, 3.64], 0.19 [-1.27, 0.51], 0.51 [-1.95, 2.44]); the APE gap-closed values (0.58, 0.57, 0.98) are in the file and not in the document",
    recomputed={"value": "none recomputed (b_aligned rows are cluster-only). Later experiment read from docs/SURFACE_BIAS.md 3b: i.i.d. jitter of 1.9 mm / 0.64 deg closes -0.06 [-0.43, 0.37] of the B - P gap at v3b_nom (H_jit not supported); the shipped residual aligned to the GT frame (PA) reproduces 0.73 [0.45, 1.03] of it, located in hidden +1.9 and far +1.9 points.", "script": "none"},
    plates_only="not computable (b_aligned rows are not committed per item). Rung B alone on plates is +9.2 at v3b_nom and +0.4 noise-free (posefix-C11, C13), so the B -> P gap that the frame / residual split divides is smaller on plates.",
    later_fate="The experiment the paragraph calls 'proposed, not run' WAS run, by MAIN/surfbias (docs/SURFACE_BIAS.md 0.9, 3b; COORDINATION.md L791-794): i.i.d. jitter of the measured size does not reproduce the gap (-0.06 [-0.43, 0.37]) and erodes top and side surfaces while the carve margin widens (jitter does not 'thicken the fused surfaces and inflate the carved volume'); smooth error of that size is also null; the real residual (PA = b_aligned) does reproduce it (0.73 [0.45, 1.03]), in blind-spot volume, and the mechanism is 'not identified'. docs/POSE_DEPTH_REFINE.md still says 'proposed, not run'.",
    verdict="SUPERSEDED",
    reason="The b_aligned numbers are right and the later PA run on the same scenes confirms them (+11.4 reproduced). The jitter mechanism offered as 'consistent with' was tested by surfbias and rejected, and the experiment 'proposed, not run' was run there; the document does not say so. The headline inference 'not carried by the global frame' rests on a CI [-1.27, 0.51] that contains 0.5 (and on signed bias only: the APE gap closed by b_aligned is 0.57 at v3b_nom and 0.98 under noise-free depth, CIs spanning 0 to 1 and beyond); surfbias's PA result (0.73 [0.45, 1.03]) supports it more tightly.",
    proposed_banner="Superseded by docs/SURFACE_BIAS.md 3b: the jitter experiment was run (H_jit not supported: -0.06 [-0.43, 0.37] of the gap; jitter erodes surfaces), the real residual reproduces 0.73 [0.45, 1.03] of the gap in hidden and far volume, and the mechanism is not identified.")

# ---------------------------------------------------------------------------------------------------------------------------- C15 section 8.3
add(line=309,
    quote=quote([(309, "The simulator's exported poses have a rigid translation error of 7.82 mm [6.46, 10.16] and 2.30 deg [1.67, 2.62] per frame, an unaligned frame error of 13.55 mm / 2.67 deg (section 1)"),
                 (309, "Reading: the simulated global tilt (about 2 deg) is 3 to 10 times the real up deviation (0.2-0.8 deg, an upper bound), and the simulated rotation inconsistency is about twice the real one, while the translation inconsistency matches"),
                 (309, "the gsrecon fit moved the real poses by 4-5 mm / 0.75-3.9 deg (`docs/GS_RECON.md`), which indicates a real pose error of at least that order in an unconstrained fit but does not measure it.")]),
    numbers=["7.82 [6.46, 10.16] mm and 2.30 [1.67, 2.62] deg (exported, rigid)",
             "'unaligned frame error of 13.55 mm / 2.67 deg (section 1)': section 1 has exported raw 12.76 mm / 2.67 deg and refined raw 13.55 mm / 2.45 deg",
             "fused plane 1.95 [1.18, 2.43] deg off +Y after refinement; exported frame mean up error 2.05 [1.26, 2.46] deg; v3b B 13.6 mm / 2.30 deg unaligned, 1.87 mm / 0.64 deg rigid",
             "real: fused table normal 0.79 / 0.35 deg raw, 0.18 / 0.28 refined, third scan's cloud 0.74 / 0.69; gate fired 0 of 70; table height SD 6.9 mm (range 22.5) and 0.8 mm; gsrecon fit moved real poses 4-5 mm / 0.75-3.9 deg",
             "ratios real / D: translation 1.13 [0.93, 1.41], rotation 0.48 [0.26, 0.94], table-normal spread 0.42 [0.33, 0.51], first-vs-last rotation gap 1.21 [0.72, 1.66]"],
    source_file="results/posefix/step1/report.md (raw rows); results/posefix/step3b/estimator.md; results/posefix/step3c/v3b/anchor.json; results/posefix/step2/agg_n24.md; docs/REAL_CHECK.md 140-142, 159-161; docs/GS_RECON.md 10, 89-92",
    source_key="step1 report.md 'raw translation med' and 'raw rotation med' rows (exported vs refined); anchor.json[v3b_nom].arms.B.pose_raw_t_med / pose_raw_r_med / pose_rigid_*; REAL_CHECK.md tables and bullets Up error / Gate / Per-frame consistency",
    value_in_file="all numbers equal the files except the pair '13.55 mm / 2.67 deg': for the exported poses section 1 / report.md give 12.76 [10.97, 14.85] mm and 2.67 [1.81, 3.62] deg; 13.55 [8.89, 16.12] mm / 2.45 [1.70, 3.38] deg is the pair AFTER the shipped refinement (docs/POSE_REALISTIC.md 46 quotes it correctly). REAL_CHECK numbers equal (0.79 / 0.35, 0.18 / 0.28, 0 of 70, 6.92 mm / 22.5, 0.82 mm; GS_RECON 4-5 mm / 0.75-3.9 deg).",
    recomputed={"value": "Raw-frame pair recomputed from scene_table.csv: exported 12.756 [10.968, 14.855] mm and 2.674 [1.806, 3.624] deg; refined 13.550 [8.895, 16.119] mm and 2.451 [1.700, 3.375] deg. real/D ratios reproduce (posefix-C03).", "script": S01},
    plates_only="n/a (2 real scans, one plate and one towel; simulated pose statistics: same on plates, posefix-C02, C03). Exported raw frame error on plates: 12.29 [9.14, 14.86] mm / 2.00 [1.72, 4.27] deg.",
    later_fate="'About twice' went into COORDINATION.md L923 ('Correction of an earlier MAIN statement'), docs/CONFIRM_PREREG.md 380 and B7 (g) at 454, docs/POSE_REALISTIC.md 70. docs/POSE_REALISTIC.md 68 (iii) records that the three rotation statistics disagree (0.48, 0.42 against 1.21 [0.72, 1.66]) and that the 6-scene rot x 0.5 check moves two statistics toward and two away from the real values. docs/GS_RECON.md 92 reads the same gsrecon movement as 'not plausible corrections' (scale -3.3 %, 3.7-3.9 deg), not as evidence of real pose error. The 13.55 / 2.67 pair is not repeated elsewhere (POSE_REALISTIC 46 has the correct pairs).",
    verdict="WRONG",
    reason="One number pair is wrong: the unaligned frame error of the exported poses is 12.76 mm / 2.67 deg; 13.55 mm / 2.45 deg is the refined one (mixes the two columns of the step 1 table). The reading is overstated in two places: 'about twice' holds for 2 of 3 rotation statistics from 2 real scans (one plate, one towel; per-scan rotation corrections 0.306 and 0.138 deg), the third statistic says 1.21 [0.72, 1.66], and 0.48 [0.26, 0.94] barely excludes 1; and the gsrecon movement is read as 'indicates a real pose error of at least that order', which docs/GS_RECON.md 92 reads as implausible corrections (scale change), i.e. a fit problem. The remaining numbers trace; '3 to 10 times' (2.05 / 0.2-0.8) is arithmetic on upper bounds from N = 2 scans, as stated.",
    proposed_banner="Correct to: unaligned frame error of the exported poses 12.76 mm / 2.67 deg (13.55 mm / 2.45 deg after the shipped refinement). 'About twice' rests on 2 of 3 rotation statistics from 2 real scans (first-vs-last rotation gap 1.21 [0.72, 1.66]); the gsrecon fit movement is not evidence of real pose error (docs/GS_RECON.md 92).")

# ---------------------------------------------------------------------------------------------------------------------------- write
STATUS = "null result"
ONE_LINE = "No pose/depth arm beats shipped B (25 mixed DEV scenes, CIs contain 0). The 2-degree frame tilt is a simulator artefact; the 4.4 mm plane error is superseded."
assert len(ONE_LINE.split()) <= 30, len(ONE_LINE.split())
cnt = Counter(c["verdict"] for c in claims)
order = ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]
keys = ["id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner"]
out = {"study": "posefix", "docs": [DOC_PATH], "status": STATUS, "one_line": ONE_LINE, "claims": [{k: c[k] for k in keys} for c in claims]}
(ROOT / "results" / "par_claims" / "posefix.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


def esc(x):
    if x is None:
        return "-"
    if isinstance(x, dict):
        x = f"{x['value']} (script: {x['script']})" if x.get("script") else x["value"]
    if isinstance(x, list):
        x = "; ".join(str(v) for v in x)
    return str(x).replace("|", "\\|").replace("\n", " ")


counts = ", ".join(f"{v} {cnt.get(v, 0)}" for v in order)
non_holds = [c for c in claims if c["verdict"] != "HOLDS"]
md = ["# posefix: claims audit (docs/POSE_DEPTH_REFINE.md)", ""]
md.append(f"1. Status: **{STATUS}**. {ONE_LINE}")
md.append(f"2. Counts over {len(claims)} claims: {counts}. Traced: {tok['matched']} of {tok['doc_numeric_tokens_compared']} numeric tokens of the document's volume tables (sections 6.4, 6.5, 7, 8.2) match the committed files; the step 1, step 2, step 3a and section 8.1 numbers were recomputed from row-level files with the study's own bootstrap estimators (mixed-set values reproduce to the printed digit); 26 posefix unit tests pass; the gate mechanism and the raw-frame plane metric were read in code.")
md.append("3. Stands: every pose and depth arm is null against shipped B on the mixed DEV set (paired CIs contain 0; TEST once for e_dn: -0.2 [-3.3, 4.6]); the shipped refinement leaves 1.31 mm / 0.41 deg (plates 1.35 / 0.34); re-levelling and gravity anchoring do not move volume; H_anchor is not supported; the pre-registration is intact (sections 1-5 unchanged since the 2026-12-02 commit).")
md.append("4. Does not stand as written: C05 (4.4 mm plane error and 2-degree tilt: a raw-frame value and a simulator artefact, corrected only in 6.4), C14 (jitter mechanism 'proposed, not run': run and rejected by surfbias), C01 (stale status line), C04 and C12 (overstated: 'mostly jitter', plane-height reading of the anchor test), C15 (WRONG number pair in 8.3, 'about twice' overstated), C11 and C13 (mixed set: plate-only rung B at v3b_nom is +9.2, noise-free +0.4, not +13.5 / +9.2).")
md.append(f"5. Plates only (owner rule): {nplate_sc} plate scenes / {nplate_it} items of the 25 DEV scenes / 79 items, 15 plate scenes / 50 items of the 29 tdsim scenes; computed where row-level data exist. Not checkable: per-item rows of every arm, of B_grav and of P under v3b (not committed, local runs gone), the anchored-condition fallback counts (2 / 25, 1 / 25, 0 / 25), 'a_icp from GT poses ends at 1.3-1.8 mm'; e_bias / c_col grid summaries exist only under /home/nate/data/foodseg_main/posefix/grid (uncommitted). Sealed-run results: not referenced, not audited.")
md += ["", "| id | doc:line | quote | numbers | source (file : key) | value in file | recomputed | plates only | later fate | verdict | reason | proposed banner |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for c in claims:
    md.append("| " + " | ".join([c["id"], f"{c['doc']}:{c['line']}", esc(c["quote"]), esc(c["numbers"]), esc(c["source_file"]) + " : " + esc(c["source_key"]), esc(c["value_in_file"]), esc(c["recomputed"]),
                                   esc(c["plates_only"]), esc(c["later_fate"]), c["verdict"], esc(c["reason"]), esc(c["proposed_banner"])]) + " |")
(ROOT / "results" / "par_claims" / "posefix.md").write_text("\n".join(md) + "\n")
print(counts)
print("not HOLDS:", [(c["id"], c["verdict"]) for c in non_holds])
