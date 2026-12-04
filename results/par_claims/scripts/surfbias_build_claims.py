"""PAR/claims audit of docs/SURFACE_BIAS.md (study `surfbias`): writes results/par_claims/surfbias.json and surfbias.md.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/surfbias_build_claims.py

Every number below was read from a committed file (named in the claim) or produced by results/par_claims/scripts/surfbias_recompute.py (outputs in results/par_claims/surfbias_recompute/).
The script (1) checks that each quoted fragment is verbatim in the document at the stated line, (2) checks that every recomputed number it quotes occurs in
surfbias_recompute/summary.txt, and (3) writes the two files.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WT = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
DOC = WT / "docs/SURFACE_BIAS.md"
SUMMARY = (WT / "results/par_claims/surfbias_recompute/summary.txt").read_text()
RC = json.load(open(WT / "results/par_claims/surfbias_recompute/recompute.json"))
SCRIPT = "results/par_claims/scripts/surfbias_recompute.py"
ROWS = "per-item rows /home/nate/data/foodseg_main/surfbias/{out,jit} (not in git)"

doc_lines = DOC.read_text().splitlines()


def f1(x, d=1):
    return f"{x:.{d}f}"


def ci(t, d=1):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


# ------------------------------------------------------------------ numbers pulled from the recompute
vs = RC["variance_support"]
sh = {k: vs[k] for k in vs if k.count("/") == 1 and k.split("/")[1] in ("all", "plate")}
unseen_all = {rg: sh[f"{rg}/all"]["share"]["hidden"] + sh[f"{rg}/all"]["share"]["far"] for rg in ("B", "P", "NP")}
unseen_pl = {rg: sh[f"{rg}/plate"]["share"]["hidden"] + sh[f"{rg}/plate"]["share"]["far"] for rg in ("B", "P", "NP")}
ratio_all = {rg: sh[f"{rg}/all"] for rg in ("B", "P", "NP")}
ratio_pl = {rg: sh[f"{rg}/plate"] for rg in ("B", "P", "NP")}
hv = RC["hidden_vs_total"]
rg_gap = RC["rung_gaps"]
hb = RC["hb_fix"]
jt = RC["joint"]
jp = RC["jitter_plates"]
dv = RC["doc_vs_files"]
pin = RC["pin_diff"]


def rr(x):
    return ci([x["ratio"], x["ratio_ci"][0], x["ratio_ci"][1]], 2)


def _d(a, b):
    return abs(a[0] - b[0]), max(abs(a[1] - b[1]), abs(a[2] - b[2]))


def repro_stats() -> dict:
    """max |difference| between the all-item recomputation from the rows and the committed jitter.json / dev_check.json / joint_dev.json: (point estimates, CI endpoints)."""
    out = {}
    cj = json.load(open(WT / "results/surfbias/jitter/jitter.json"))
    pt = ci_ = 0.0
    for sensor in ("v3b_nom", "lidar"):
        mine, com = jp[f"all/{sensor}"], cj[sensor]
        for label, v in mine.items():
            if label == "paired":
                continue
            for k in ("signed", "ape"):
                a, b = _d(v[k], com[label][k])
                pt, ci_ = max(pt, a), max(ci_, b)
        for label, v in mine["paired"].items():
            for k, t in v["ci"].items():
                a, b = _d(t, com["paired"][label]["ci"][k])
                pt, ci_ = max(pt, a), max(ci_, b)
            a, b = _d(v["gap_closed"], com["paired"][label]["gap_closed"])
            pt, ci_ = max(pt, a), max(ci_, b)
    out["jitter"] = (pt, ci_)
    cd = json.load(open(WT / "results/surfbias/fix/dev_check.json"))
    pt = ci_ = 0.0
    for rg in ("B", "P", "NP"):
        m, c = hb[f"all/{rg}"], cd[rg]["all"]
        for k1, k2 in (("fixed_ape", "ape"), ("fixed_signed", "signed"), ("paired_change", "delta_ape")):
            a, b = _d(m[k1], c[k2])
            pt, ci_ = max(pt, a), max(ci_, b)
    out["fix"] = (pt, ci_)
    cjn = json.load(open(WT / "results/surfbias/joint/joint_dev.json"))
    pt = ci_ = 0.0
    for rg in ("B", "P", "NP"):
        for mm in ("scale", "view"):
            m, c = jt[f"all/{rg}/{mm}"], cjn[f"ape/{mm}/{rg}"]
            for k1, k2 in (("ape", "ape"), ("signed", "signed"), ("paired_change", "delta_ape")):
                a, b = _d(m[k1], c[k2])
                pt, ci_ = max(pt, a), max(ci_, b)
    out["joint"] = (pt, ci_)
    return out


RS = repro_stats()


CLAIMS = []


def add(**k):
    CLAIMS.append(k)


# ============================================================================================================================================================
add(id="surfbias-C01", line="3, 107-108",
    quote="Reproduction check: the strict per-item median APE of this run's own volumes is B 16.6 (docs/DISH_SURFACE.md stock: 16.7), P 10.9 (10.9), NP 7.1 (7.1), so the runs are the stored pipeline. [...] | signed error, median | +12.0 [5.2, 18.8] | +9.6 [5.1, 16.6] | +3.0 [-0.6, 8.5] | [...] | strict per-item APE | 16.6 [12.6, 22.6] | 10.9 [9.2, 16.7] | 7.1 [5.3, 9.3] |",
    numbers=["rung B, 121 items / 40 scenes: signed +12.0 [5.2, 18.8] %, APE 16.6 [12.6, 22.6] %", "rung P, 122 items: +9.6 [5.1, 16.6] %, APE 10.9 [9.2, 16.7] %", "rung NP, 122 items: +3.0 [-0.6, 8.5] %, APE 7.1 [5.3, 9.3] %",
             "DISH_SURFACE.md stock: 16.7 / 10.9 / 7.1"],
    source_file="results/surfbias/dev/budget.json (and budget.md); docs/DISH_SURFACE.md lines 59-61, 72",
    source_key="B | P | NP -> all -> signed_pct, ape_pct [median, lo, hi]; B | P | NP -> strata -> plate",
    value_in_file="all items: B signed 12.05 [5.22, 18.83], APE 16.58 [12.59, 22.63] (n 121); P 9.57 [5.07, 16.60], 10.93 [9.22, 16.75] (n 122); NP 2.96 [-0.60, 8.49], 7.08 [5.31, 9.29] (n 122); DISH_SURFACE.md stock 16.7 [12.6, 22.6], 10.9 [9.2, 16.7], 7.1 [5.3, 9.4]",
    recomputed=f"{SCRIPT} (S1, S10) from the rows: the committed budget.json reproduces exactly (max |diff| 0.0, all 12 components + signed + APE, all items and plate stratum; CIs identical at 1000 resamples, strata 250; the document says 2000); "
               f"{dv['table2']['numbers_compared']} numbers of the section-2 table compared with budget.json, {len(dv['table2']['mismatches'])} differ; the 12 components sum to total_ml within {dv['check_sum']['max_abs_sum_components_minus_total_ml']:.1e} mL on {dv['check_sum']['rows']} rows (document: 1e-14).",
    plates_only="Plate stratum, N = 66 items in 21 scenes at every rung (budget.json strata.plate): B signed +10.6 [5.7, 17.8], APE 13.6 [9.5, 19.3]; P +9.3 [4.4, 13.8], 10.3 [8.8, 15.4]; NP +2.3 [-1.5, 7.5], 5.6 [3.7, 8.5]. Bowls (55-56 items): APE 19.2 / 15.3 / 9.5.",
    later_fate="docs/REAL_MASKS.md section 5 and COORDINATION.md L1003-1006, L1013-1015: the B rung of this study is the MASKS-FIRST stage order (GT masks given before the pose refinement); the 'stored' row of REAL_MASKS equals the plate B numbers here (+10.57 / 13.62). Under the shipped live order (maskless refinement, same GT masks) the same 66 plate items give median signed +5.69 % and APE 12.74 % (stock T0). docs/FROZEN_CONFIG.md line 66 records it; this document (last commit 2026-12-03 16:54) predates it and carries no note. P and NP use GT poses (no refinement) and are unaffected.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Every number traces to budget.json and reproduces from the rows; the reproduction check against DISH_SURFACE.md holds (B 16.6 vs 16.7; B has 121 items, one P / NP item is not scored at B). The table pools 66 plate and 55-56 bowl items: on plates APE is 13.6 / 10.3 / 5.6 and signed +10.6 / +9.3 / +2.3, i.e. 3.0 (B) and 1.5 (NP) points below the mixed values. Rung B is also the masks-first order, not the shipped main path (plates +5.7 % / 12.7 % there).",
    proposed_banner="Rung B here is the masks-first stage order; under the shipped live order the same 66 plate items give median signed +5.7 % and APE 12.7 % (docs/REAL_MASKS.md section 5). The table pools 66 plates and 55-56 bowls; plates alone are APE 13.6 / 10.3 / 5.6 and signed +10.6 / +9.3 / +2.3 % at B / P / NP.")

# ============================================================================================================================================================
add(id="surfbias-C02", line="3, 69, 80",
    quote="Section 0 (design, definitions, hypotheses, fix arms, decision rules) was committed (a3ace8fd) BEFORE any item was scored. [...] **FROZEN 2026-12-03 ~11:15 (written before `dev_check.md` was produced or read; `results/surfbias/fix/{cv,frozen}.json`).**",
    numbers=["a3ace8fd 2026-12-03 01:06:38 -0600 ('nothing scored yet'); earliest scored row file 02:33:01 CST", "freeze 04ee91c3 11:08:54 (cv.json, frozen.json) before the DEV check e0793cf2 11:10:14", "joint freeze 5d83b2c9 13:20:41 before 0beb574b 13:21:24"],
    source_file="git history (git log docs/SURFACE_BIAS.md; git show --stat a3ace8fd 04ee91c3 5d83b2c9; git diff 04ee91c3 HEAD and 5d83b2c9 HEAD on the frozen files); mtimes of the row files under /home/nate/data/foodseg_main/surfbias/{out,jit}",
    source_key="commit times; earliest row-file mtime per tag (find -printf %T+)",
    value_in_file="0 section: a3ace8fd 01:06:38; first row (out/stock/B/segbench/s901001.json) 02:33:01 CST. 0.7: 75e2cb7e 10:18:03; first ng / f1 row 10:38:19; freeze 04ee91c3 11:08:54 (adds cv.json, frozen.json); DEV check e0793cf2 11:10:14; frozen.json and cv.json at HEAD identical to the freeze commit. "
                  "0.8: c631cd94 12:36:15 ('before any ng2 / f2 row') but the first f2 row file is dated 12:35:26 (49 s earlier); freeze 5d83b2c9 13:20:41, DEV check 0beb574b 13:21:24, joint_cv.json at HEAD identical. 0.9: ea8f6094 16:15:17, first PJ row 16:16:43; 0.9b c3d59ab0 16:27:05, first PS row 16:27:44; 0.9c c7ad324e 16:30:41, first PA row 16:31:43.",
    recomputed=f"pytest of the 7 surfbias test files at HEAD: 22 passed (the status line says 12 tests in budget / run / agg / fix; those four files now hold 13, the 13th is the regression test of section 8). {SCRIPT} S10: committed CIs reproduce at 1000 resamples (document 0.1 says 2000).",
    plates_only="n/a",
    later_fate="Within the document: section 0.9c was re-timed by commit 133fbdfd ('correct the timing statement of 0.9c'). Not carried: the arms F1 (surface de-bias), F2 (footprint de-bias), F3 (accurate dish combined) and the TSDF voxel sweep declared in 0.4 were never scored and the text never says they were dropped (0.7 replaces them with the hidden / shell arms; the budget showed their premise, an inflated surface, false); the section 0.6 robustness (recipe v2, lidar_v3) and TEST are stated as not run (lines 3, 207, 223).",
    verdict="HOLDS",
    reason="All freeze-before-check claims are borne out by commit order and file times, and the frozen constants were not changed afterwards. Two small exceptions: the 0.8 commit message says 'before any ng2 / f2 row' but the first f2 row file is 49 s older than that commit (and the section heading says ~12:50 CST, the commit is 12:36), no sign that any row was read before the freeze; and the declared F1-F3 arms and voxel sweep silently disappear from the record.",
    proposed_banner="Declared in 0.4 but never scored: F1, F2, F3 and the TSDF voxel sweep (replaced by the 0.7 arms after the budget showed an uninflated surface); the budget tables use 1000 bootstrap resamples (plate strata 250), not 2000.")

# ============================================================================================================================================================
add(id="surfbias-C03", line="128",
    quote="**The fused / carved surface is not inflated.** The visible top sits -0.2 mm (NP), -0.6 mm (P) and -0.1 mm (B) from the truth, the lateral surface -0.3 / -0.4 / +0.5 mm",
    numbers=["top offset -0.17 [-0.23, -0.09] (NP), -0.60 [-0.77, -0.37] (P), -0.11 [-0.40, 0.20] (B) mm", "side offset -0.26 / -0.37 / +0.45 [0.11, 0.72] mm (NP / P / B)"],
    source_file="results/surfbias/dev/budget.json", source_key="B | P | NP -> all -> offset_top_mm, offset_side_mm; B_path_carve, B_path_plane",
    value_in_file="all items: top -0.17 [-0.23, -0.09], -0.60 [-0.77, -0.37], -0.11 [-0.40, 0.20]; side -0.26 [-0.31, -0.20], -0.37 [-0.52, -0.16], +0.45 [0.11, 0.72] mm (NP, P, B)",
    recomputed=f"{SCRIPT} S2 (rows, by path): B carve path, all items: top -0.33 [-0.65, 0.01], side +0.14 [-0.19, 0.51] mm; B plane-closing path, all items: top +0.25 [0.01, 0.55], side +1.42 [0.57, 1.64] mm (38 items).",
    plates_only="Plates, N = 66: top -0.20 [-0.30, -0.08] (NP), -0.58 [-0.85, -0.17] (P), -0.12 [-0.48, 0.22] (B) mm; side -0.28 / -0.39 [-0.56, 0.14] / +0.53 [-0.15, 0.80] mm. B carve path, 47 plate items: top -0.40 [-0.95, -0.09], side -0.10 [-0.39, 0.56]; B plane-closing path, 19 plate items: top +0.71 [0.26, 2.18], side +1.53 [0.76, 2.09] mm.",
    later_fate="Nothing contradicts it. The same document gives the plane-closing split in item 4 (line 131: side +10.8 % there); docs/LIDAR_SIM_V3.md section 11 finds the top eroded more under the calibrated sensor (P -9.3 % at v3b nominal vs -2.9 % iphone_v2), same direction.",
    verdict="HOLDS",
    reason="The offsets match budget.json and the plate values are the same. 'Not inflated' holds for the carve path, which is the wording of the INDEX headline; the pooled B lateral offset (+0.45 mm, CI excludes 0) hides a +1.4 mm widening on the plane-closing path (29-31 % of the B items), where the TSDF mesh prism is used.",
    proposed_banner="Carve path only: on the plane-closing path (19 of 66 plate items at B) the lateral surface is +1.5 mm [0.8, 2.1] wide and the top +0.7 mm [0.3, 2.2]; the pooled B offsets hide this.")

# ============================================================================================================================================================
conv = hv["NP/all/convexity"]
convp = hv["NP/plate/convexity"]
convB = hv["B/all/convexity"]
convBp = hv["B/plate/convexity"]
add(id="surfbias-C04", line="129",
    quote="**The error is the hidden volume.** At every rung the survivors hold a median +7 to +9 % of the item's volume in the unseen underside / occluded sides (about 1.4-1.8 mm beyond the true hidden surface). [...] NP strata: convex items (convexity >= 0.84) hidden + hidden_model = 4.2 - 4.8 = -0.6 %, concave / irregular 10.5 - 6.6 = +3.9 %",
    numbers=["hidden median +7.5 [5.9, 10.3] / +9.3 [7.1, 11.0] / +7.1 [5.1, 9.8] % (B / P / NP)", "hidden offset 1.50 / 1.83 / 1.42 mm", "net hidden group (hidden + hidden_model) -0.2 [-3.3, 1.7] / +2.5 [1.0, 4.9] / +0.9 [-0.1, 3.0] %",
             "Spearman(hidden, total) 0.86 and Spearman(hidden, hidden_model) -0.68 at NP"],
    source_file="results/surfbias/dev/budget.json (and budget.md Spearman matrices, strata)",
    source_key="B | P | NP -> all -> hidden.pct, hidden_model.pct, groups, offset_hidden_mm; strata -> convex / concave",
    value_in_file="all hidden +7.5 [5.9, 10.3] / +9.3 [7.1, 11.0] / +7.1 [5.1, 9.8]; offsets 1.50 [1.04, 1.93] / 1.83 [1.53, 2.13] / 1.42 [1.18, 1.64] mm; budget.md NP Spearman hidden-TOTAL 0.86, hidden-hidden_model -0.68; the stated numbers all match",
    recomputed=f"{SCRIPT} S3, S11 (rows). Spearman of each component with the total, all items B / P / NP: hidden {hv['B/all']['rho_hidden_total']:.2f} / {hv['P/all']['rho_hidden_total']:.2f} / {hv['NP/all']['rho_hidden_total']:.2f}; at B shell {hv['B/all']['rho_with_total']['shell']:.2f} and support {hv['B/all']['rho_with_total']['support']:.2f} correlate more strongly with the total than hidden. "
               f"Share of Var(total) (Cov(component, total) / Var(total)), all items B / P / NP: hidden {sh['B/all']['share']['hidden']:.2f} / {sh['P/all']['share']['hidden']:.2f} / {sh['NP/all']['share']['hidden']:.2f}, far {sh['B/all']['share']['far']:.2f} / {sh['P/all']['share']['far']:.2f} / {sh['NP/all']['share']['far']:.2f}, "
               f"support {sh['B/all']['share']['support']:.2f} / {sh['P/all']['share']['support']:.2f} / {sh['NP/all']['share']['support']:.2f}; hidden + far {unseen_all['B']:.2f} / {unseen_all['P']:.2f} / {unseen_all['NP']:.2f}. "
               f"Convex vs concave at NP, per-item median of hidden + hidden_model: convex {ci(conv['convex']['hidden_group'])}, concave {ci(conv['concave']['hidden_group'])}, difference {ci(conv['diff_concave_minus_convex_hidden_group'])} (the document's -0.6 / +3.9 are differences of medians).",
    plates_only=f"Plates, N = 66: hidden +7.2 [5.9, 10.7] / +8.2 [6.7, 11.4] / +6.4 [4.9, 10.0] % (so '+6 to +8'), offsets 1.57 / 1.90 / 1.41 mm; net hidden group +0.7 [-8.5, 2.9] / +2.6 [0.9, 4.9] / +0.6 [-0.1, 3.0]; Spearman(hidden, total) {hv['B/plate']['rho_hidden_total']:.2f} / {hv['P/plate']['rho_hidden_total']:.2f} / {hv['NP/plate']['rho_hidden_total']:.2f}; "
                f"share of Var(total) hidden {sh['B/plate']['share']['hidden']:.2f} / {sh['P/plate']['share']['hidden']:.2f} / {sh['NP/plate']['share']['hidden']:.2f}, hidden + far {unseen_pl['B']:.2f} / {unseen_pl['P']:.2f} / {unseen_pl['NP']:.2f}, support at B {sh['B/plate']['share']['support']:.2f}. "
                f"NP convex vs concave on plates: {ci(convp['convex']['hidden_group'])} vs {ci(convp['concave']['hidden_group'])}, difference {ci(convp['diff_concave_minus_convex_hidden_group'])}; at B the split is not resolved (all items {ci(convB['diff_concave_minus_convex_hidden_group'])}, plates {ci(convBp['diff_concave_minus_convex_hidden_group'])}).",
    later_fate="Same document, section 5b (lines 210-223): the unseen volume is hidden + far (FARFIX: 92 % of far is hidden-underside cavity, COORDINATION L416-438), and every correction of it is a compensation. docs/LOW_RING.md section 1.1 (plates): removing the blind spot by capture (hidden + far at NP 9.6 -> 4.7 %) moves the per-item APE little (B -2.3 [-9.9, 2.5], P -2.6 [-6.2, -0.6], NP -1.2 [-4.4, 1.2]). docs/MADIMA23.md (COORDINATION L771): on real GT meshes the hidden / undercut share is +3 % (IQR -3.5, +8.2) against +5 to +10 % in simulation.",
    verdict="OVERSTATED",
    reason="The numbers are right and the convex / concave contrast holds at NP (also on plates), but the headline is stronger than the table. After the `frac` subtraction the net hidden group is about 0 (-0.2 / +2.5 / +0.9 %; its CI includes 0 at B and NP), so the median bias is not the hidden volume. By variance share and rank correlation the hidden term leads only at P and NP (rho 0.75 / 0.86); at the shipped rung B it holds 0.17 of Var(total) (plates 0.15) behind support (0.41) and its rank correlation with the total (0.60) is below that of shell (0.64) and support (0.62). Hidden + far (the unseen volume of 5b) holds 0.36 / 0.64 / 0.70 (plates 0.30 / 0.57 / 0.66). Simulated geometry only.",
    proposed_banner="Simulated scans: the unseen underside (hidden, plus far, which section 5b shows is mostly the same cavity) carries the item-to-item error at P and NP (share of Var(total) 0.64 / 0.70) but not at the shipped rung B (0.36); after `frac` the net hidden term is about 0 (-0.2 / +2.5 / +0.9 %), so it is not the median bias.")

# ============================================================================================================================================================
add(id="surfbias-C05", line="130",
    quote="**Support is not the median lever but a heavy tail**: median support component 0, mean +2.7-3.1 % (one scene, s902005, has the plane 38 mm off: -21 to -37 mL on three items), support error +1.0 to +1.7 mm",
    numbers=["support median -0.0 [-0.5, 0.6] / 0.0 [0.0, 0.5] / 0.1 [0.0, 0.3] % (B / P / NP)", "support mean -0.39 / +2.65 / +2.76 % (B / P / NP)", "support error +1.68 / +0.98 / +0.95 mm"],
    source_file="results/surfbias/dev/budget.json; budget.md (mean % column)", source_key="B | P | NP -> all -> support.pct, support.mean_pct, support_err_mm",
    value_in_file="support median -0.0 [-0.5, 0.6], 0.0 [0.0, 0.5], 0.1 [0.0, 0.3]; mean_pct -0.39, +2.65, +2.76; support_err_mm 1.68 [0.98, 2.32], 0.98 [0.65, 1.43], 0.95 [0.70, 1.25]",
    recomputed=f"{SCRIPT} S11 (rows): all-item support mean +3.68 (PJ), +3.12 (NPJ), so '+2.7-3.1' spans P, NP and NPJ and is not a B value; s902005 is a BOWL scene (4 bowls): at B its items 1, 3, 4 are plane-path with support -20.9 / -36.8 / -29.9 mL (floor error 21.9-34.4 mm), at P and NP its support component is -0.0 to -0.2 mL. "
               "The positive P / NP tail comes from other bowls: largest NP support items s901007 item 2 (+41.2 mL), s902053 items 1 and 2 (+22.3, +13.9), s901011 item 1 (+20.0), all bowls.",
    plates_only="Plates, N = 66: support mean -0.20 % (B), +0.09 % (P), +0.24 % (NP), p90 1.7 / 1.5 / 1.5 %, largest +55.0 % at B (one 10.3 mL item, s902008 item 5) and +5.8 / +6.3 % at P / NP; support error +1.37 [0.96, 1.86] / +0.83 [0.58, 1.05] / +0.83 [0.62, 0.96] mm. Bowls (55-56 items): mean -0.62 / +5.67 / +5.73 %, p90 19.4 / 20.8 / 22.5 %.",
    later_fate="docs/MADIMA23.md and COORDINATION L771 (3): on real single views a flat ring plane is 5.8 mm above the item base and costs 35-40 points of volume, i.e. the support matters far more there than in these simulated multi-view scans; the plates-only rule (L867-871) makes the bowl tail out of scope.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Medians and support errors match budget.json, but the 'heavy tail' that gives the +2.7-3.1 % mean is a bowl phenomenon: on plates the support mean is -0.2 / +0.1 / +0.2 %. The sentence also puts a rung-B negative outlier (s902005, a bowl scene on the plane path, -21 to -37 mL) next to the positive P / NP mean, which it cannot explain (s902005 contributes about 0 at P / NP).",
    proposed_banner="The heavy support tail (mean +2.7-3.1 %) is a bowl effect: on the 66 plate items the support component has mean -0.2 / +0.1 / +0.2 % at B / P / NP; s902005 is a bowl scene whose -21 to -37 mL occur at rung B only.")

# ============================================================================================================================================================
pa = RC["path_split"]
add(id="surfbias-C06", line="131",
    quote="**At B 31 % of the items (38 of 121) are not carved at all** [...] So the B median (+12 %) is a mixture of two biased estimators of opposite sign, not one calibrated bias.",
    numbers=["plane path 38 items / 12 scenes: signed -8.4 %, APE 14.1 %, hidden_model -19.0 %, side +10.8 %", "carve path 83 items / 28 scenes: signed +18.8 %, APE 18.8 %", "same items at P / NP: carve +12.7 / +5.8, plane +2.4 / -2.5"],
    source_file="results/surfbias/dev/budget.json (and budget.md 'B items that took the carve / plane path')", source_key="B_path_carve, B_path_plane -> B | P | NP -> signed_pct, ape_pct; strata -> carve path, plane-closing path",
    value_in_file="B_path_plane B: signed -8.4 [-16.3, -1.3], APE 14.1, n 38; B_path_carve B: +18.8, 18.8, n 83; hidden_model plane median -18.97 %; mesh_closing mean -19.05 % over the 38 plane items (-5.98 % over all 121)",
    recomputed=f"{SCRIPT} S4 (rows): all numbers reproduce. Carve minus plane signed on plates: {ci(pa['plate_carve_minus_plane_signed'])}.",
    plates_only=f"Plates: carve path N = 47 items / 15 scenes signed +16.9 [11.0, 24.1], APE 17.2 [12.0, 24.1]; plane-closing path N = 19 / 6 scenes signed -7.0 [-9.6, 1.5], APE 9.6 [7.0, 14.0]; carve minus plane {ci(pa['plate_carve_minus_plane_signed'])}. The plane-path bias is not resolved from 0 on plates (CI includes 0).",
    later_fate="COORDINATION L470-473 (corrfit dual): on DEV-40 means (not medians) stock +13.3 / 24.3, carve +21.7 / 27.4, plane closing -1.3 / 16.7, so plane closing is nearly unbiased there; do not mix the statistics. L558-560 and docs/REAL_MASKS.md: on the real cells the stock gate chose carve. docs/REAL_MASKS.md section 5: under the live stage order 2 of 21 stock plate scenes flip the refinement decision, the carve / plane split of B was not re-measured. docs/CORRECTION_REFIT.md:138 and docs/FROZEN_CONFIG.md:232 quote the 83 / 38 split.",
    verdict="HOLDS",
    reason="Counts, signs and sizes reproduce, also on plates (carve +16.9 % vs plane -7.0 %). On plates the plane-closing bias alone is not distinguishable from 0 (19 items, 6 scenes); the difference between the estimators is (+23.8 [11.1, 33.2]). A wording slip: 'mesh_closing ... mean -6.0 %' is the mean over all 121 items; over the 38 plane items it is -19.1 %. Medians, masks-first rung B.",
    proposed_banner="Medians, rung B with masks first; on the 66 plates 47 carve items are +16.9 % and 19 plane-closing items -7.0 [-9.6, 1.5] % (6 scenes); the mean mesh_closing of -6.0 % is over all 121 items (-19 % over the plane items).")

# ============================================================================================================================================================
add(id="surfbias-C07", line="140",
    quote="**No cancellation to exploit.** var(total) / sum var(components) = 1.08 (B), 1.43 (P), 1.36 (NP) (> 1: the components are on balance positively correlated, not cancelling).",
    numbers=["variance ratio 1.08 (B), 1.43 (P), 1.36 (NP)"],
    source_file="results/surfbias/dev/budget.json (budget.md prints 'variance ratio ... (< 1: components cancel)')", source_key="B | P | NP -> cancellation -> ratio",
    value_in_file="ratio 1.0781 (B), 1.4295 (P), 1.3596 (NP); var_total 1035.5 / 537.2 / 453.0, sum_var_components 960.5 / 375.8 / 333.2",
    recomputed=f"{SCRIPT} S11 (rows, 2000 scene-clustered resamples): all items B {rr(ratio_all['B'])}, P {rr(ratio_all['P'])}, NP {rr(ratio_all['NP'])}: every interval includes 1.",
    plates_only=f"Plates, N = 66: B {rr(ratio_pl['B'])}, P {rr(ratio_pl['P'])}, NP {rr(ratio_pl['NP'])}: point estimates below 1 (partial cancellation) at all three rungs, intervals include 1.",
    later_fate="None. The generator text in budget.md says '(< 1: components cancel)' next to the value 1.08; docs/DISH_SURFACE.md (the signed-mean cancellation the sentence refers to) is not re-checked here.",
    verdict="OVERSTATED",
    reason="The three ratios reproduce exactly, but a ratio of 1.08-1.43 with intervals of [0.70, 1.36], [0.91, 1.90] and [0.61, 1.90] does not show that the components are not cancelling; on the 66 plates the ratios are 0.81 / 0.91 / 0.65, i.e. the opposite side of 1 (also with intervals that include 1). Neither 'cancelling' nor 'not cancelling' is established.",
    proposed_banner="The variance ratio is 1.08 / 1.43 / 1.36 on 121-122 items but its scene-clustered 95 % CI includes 1 at every rung (plates alone 0.81 / 0.91 / 0.65, CIs also include 1): cancellation between components is neither shown nor excluded.")

# ============================================================================================================================================================
gp = rg_gap
add(id="surfbias-C08", line="149-151",
    quote="APE: PJ 12.5 [8.2, 17.3] vs P 10.9; NPJ 10.6 [8.2, 14.7] vs NP 7.1. [...] The jitter alone costs +1.6 points of APE at P and +3.5 at NP (volume sign flips towards under-estimate on top of a +3 % bias).",
    numbers=["APE medians PJ 12.5 [8.2, 17.3] vs P 10.9 [9.2, 16.7]; NPJ 10.6 [8.2, 14.7] vs NP 7.1 [5.3, 9.3]", "paired signed change P -> PJ -1.6 [-2.8, -0.1], NP -> NPJ -2.0 [-3.4, 0.4]", "surface group -2.6 [-2.8, -1.8] / -3.9 [-5.0, -2.0]"],
    source_file="results/surfbias/dev_PJ/budget.json, dev_NPJ/budget.json (P->PJ, NP->NPJ groups and total); the APE medians PJ / NPJ / P / NP from the same files",
    source_key="P->PJ | NP->NPJ -> groups, total_ml.pct; PJ | NPJ | P | NP -> all -> ape_pct",
    value_in_file="groups surface -2.6 / -3.9, hidden 0.0 / +0.4, contamination +0.4 / +0.9, support 0.0, total -1.6 / -2.0 (point estimates reproduce exactly, S10); APE medians 12.5 / 10.6 vs 10.9 / 7.1. No paired APE change is in any committed file",
    recomputed=f"{SCRIPT} S5 (rows, per-item APE differences matched on (scene, item), median, scene-clustered CI): P -> PJ paired APE change {ci(gp['all/P->PJ']['paired_ape_change'])} (n {gp['all/P->PJ']['n_pairs']}); NP -> NPJ {ci(gp['all/NP->NPJ']['paired_ape_change'])} (n {gp['all/NP->NPJ']['n_pairs']}). The +1.6 / +3.5 are differences of two medians.",
    plates_only=f"Plates, N = 66: P -> PJ paired APE change {ci(gp['plate/P->PJ']['paired_ape_change'])} (APE median 10.3 -> 9.4); NP -> NPJ {ci(gp['plate/NP->NPJ']['paired_ape_change'])} (5.6 -> 7.9); surface group {ci(gp['plate/P->PJ']['groups']['surface (top+side+bottom_vis+shell)'])} (P -> PJ), {ci(gp['plate/NP->NPJ']['groups']['surface (top+side+bottom_vis+shell)'])} (NP -> NPJ).",
    later_fate="docs/POSE_REALISTIC.md:93 and docs/POSE_DEPTH_REFINE.md quote 'on DEV-40 the jitter alone costs +1.6 points of APE at P and +3.5 at NP' as established. The erosion itself is supported by docs/LOW_RING.md section 1.4 (long scans at B: signed -12 / -13 %, 'surface erosion by misregistration').",
    verdict="OVERSTATED",
    reason="The surface effect is solid (paired surface change -2.6 [-2.8, -1.8] at P, top -1.8, side -2.5, support and hidden unmoved), but the APE cost is not what the sentence says. At P the paired median change is +0.2 [-0.9, 1.8] (plates -0.4 [-1.3, 1.0]); at NP it is +2.4 [0.4, 4.0], not +3.5. The +1.6 and +3.5 are differences of medians whose own CIs overlap.",
    proposed_banner="Jitter erodes top and side (paired surface change -2.6 [-2.8, -1.8] at P); its APE cost is +0.2 [-0.9, 1.8] points at P and +2.4 [0.4, 4.0] at NP (paired medians, 122 items), not +1.6 / +3.5 (differences of medians).")

# ============================================================================================================================================================
add(id="surfbias-C09", line="151",
    quote="the exported-pose drift (smooth, 1-2 deg frame error, 93 % smooth; the attribution to drift is an inference, no drift-only arm was run) probably widens the carved footprint (side +3.2 vs -2.2 %), adds 'far' (+5.1 vs +2.9) and routes 31 % of items to plane closing. Jitter-like (random) pose error and drift-like (smooth) pose error have opposite signs here.",
    numbers=["side +3.2 (B) vs -2.2 % (P); far +5.1 vs +2.9 %", "section 3b: PS(full) side -1.0 [-2.0, -0.1], PS(part) +2.0 [-0.2, 3.6] (signed), PA side +0.3 [-0.2, 0.8], hidden +1.9, far +1.9"],
    source_file="results/surfbias/dev/budget.json (side, far at B and P); results/surfbias/jitter/jitter.json (PS, PA arms)", source_key="B | P -> all -> side.pct, far.pct; jitter.json v3b_nom -> paired -> PS(full), PS(part), PSJ, PA",
    value_in_file="side +3.2 / -2.2, far +5.1 / +2.9 (match); jitter.md v3b_nom: PS(full) paired signed -0.8 [-2.4, 2.3], side -1.0 [-2.0, -0.1]; PS(part) +2.0 [-0.2, 3.6]; PSJ -0.8 [-4.0, 1.3]; PA signed +5.6 [4.7, 7.8], top -1.6, side +0.3 [-0.2, 0.8], hidden +1.9, far +1.9",
    recomputed=f"{SCRIPT} S8: jitter.json reproduces from the rows (all 144 numbers of the document's 3b table equal jitter.json); plates see S8.",
    plates_only="same direction: v3b_nom plates (N = 50 items, 15 scenes) PS(full) paired side -1.6, PS(part) signed +1.0 [-0.8, 2.6], PA side +0.7, hidden +2.3 [0.9, 2.8], far +2.2 [1.3, 3.1]; under iphone_v2 all smooth arms negative (PS(full) -3.0 [-6.1, -1.0]).",
    later_fate="Superseded inside the document by section 3b (lines 176-178: 'Smooth pose error does not do it either', 'What the earlier B - P explanation therefore is'), and by docs/POSE_DEPTH_REFINE.md section 8 (posefix b_aligned: removing the whole global frame error closes only 0.19 [-1.27, 0.51] of the B - P gap, COORDINATION L749). Line 151 carries no pointer to it.",
    verdict="SUPERSEDED",
    reason="The inference was flagged as an inference, and 3b tested it: temporally smooth pose error of the measured size erodes the surface like i.i.d. jitter (PS(full) side -1.0 [-2.0, -0.1] at v3b_nom, all smooth arms negative under iphone_v2), so random and smooth error do not have opposite signs here; and the excess of B over P sits in hidden + far under the per-frame residual (PA), not in a widened footprint (PA side +0.3 [-0.2, 0.8]). Only about +2.1 of the +7.7 gap goes with the global frame.",
    proposed_banner="Superseded by section 3b (items 2-4): smooth pose error of the measured size also erodes the surface (PS(full) side -1.0 [-2.0, -0.1] at v3b_nom) and the B - P gap sits in hidden + far under the per-frame residual, not in a widened footprint.")

# ============================================================================================================================================================
pj_pl = jp["plate/v3b_nom"]["paired"]
add(id="surfbias-C10", line="175, 177",
    quote="**H_jit is NOT supported.** Under v3b_nom i.i.d. jitter of the shipped-residual size (PJ(b)) moves the signed bias by -0.5 [-2.8, +3.6] (gap closed -0.06 [-0.43, 0.37]) instead of the pre-declared >= 0.5 with a CI excluding 0 [...] **The REAL residual does, and where it sits is the blind spot (post hoc 0.9c; H_AL holds).** PA (the shipped poses with only their global frame error removed) keeps +5.6 [4.7, 7.8] of the +7.7 B - P gap (0.73 [0.45, 1.03]) at v3b_nom",
    numbers=["PJ(b) - P signed -0.5 [-2.8, 3.6], gap closed -0.06 [-0.43, 0.37] (v3b_nom, 93 items / 29 scenes)", "PA - P +5.6 [4.7, 7.8], gap closed 0.73 [0.45, 1.03]; hidden +1.9 [1.1, 2.4], far +1.9 [1.3, 2.4], top -1.6 [-2.5, -1.1], margin +0.22 [-0.03, 0.65] mm",
             "PA margin pinned +6.1 [4.7, 8.3]; margin and sigma pinned +4.7 [3.4, 6.2]"],
    source_file="results/surfbias/jitter/jitter.json (and jitter.md)", source_key="v3b_nom -> paired -> 'PJ(b) 1.9 mm / 0.64 deg', 'PA shipped residual aligned to GT (post hoc)', 'PA + margin pinned to P (post hoc)', 'PA + margin and sigma pinned to P (post hoc)' -> ci, gap_closed",
    value_in_file="PJ(b): signed -0.5 [-2.8, 3.6], gap_closed -0.06 [-0.43, 0.37]; PA: signed 5.6 [4.7, 7.8], gap_closed 0.73 [0.45, 1.03], hidden 1.9 [1.1, 2.4], far 1.9 [1.3, 2.4], margin +0.22 [-0.03, 0.65]; pinned 6.1 [4.7, 8.3] / 4.7 [3.4, 6.2]",
    recomputed=f"{SCRIPT} S8, S10, S12 (rows, monkey-patched around the study's own jit aggregation): all arms and paired deltas of both sensors reproduce jitter.json (point estimates and CIs equal to {RS['jitter'][0]:.1e} / {RS['jitter'][1]:.1e}); all 144 numbers of the document's 3b table equal jitter.json; paired difference PA minus the arm with margin and sigma pinned: {ci(pin['all/PA_minus_v3b_nom_pa_pinMS']['signed_diff'])} (the document's '0.9 points of 5.6' has no CI of its own and its interval touches 0).",
    plates_only=f"Plates (v3b_nom, N = 50 items in 15 scenes of the 29): B - P +8.0 [2.9, 12.5]; PJ(b) - P {ci(pj_pl['PJ(b) 1.9 mm / 0.64 deg']['ci']['signed'])}, gap closed {pj_pl['PJ(b) 1.9 mm / 0.64 deg']['gap_closed'][0]:.2f} [{pj_pl['PJ(b) 1.9 mm / 0.64 deg']['gap_closed'][1]:.2f}, {pj_pl['PJ(b) 1.9 mm / 0.64 deg']['gap_closed'][2]:.2f}]; "
                f"PA - P {ci(pj_pl['PA shipped residual aligned to GT (post hoc)']['ci']['signed'])}, gap closed {pj_pl['PA shipped residual aligned to GT (post hoc)']['gap_closed'][0]:.2f} [{pj_pl['PA shipped residual aligned to GT (post hoc)']['gap_closed'][1]:.2f}, {pj_pl['PA shipped residual aligned to GT (post hoc)']['gap_closed'][2]:.2f}], "
                f"hidden {ci(pj_pl['PA shipped residual aligned to GT (post hoc)']['ci']['hidden'])}, far {ci(pj_pl['PA shipped residual aligned to GT (post hoc)']['ci']['far'])}, margin {pj_pl['PA shipped residual aligned to GT (post hoc)']['ci']['margin_mm'][0]:+.2f} mm; margin and sigma pinned {ci(pj_pl['PA + margin and sigma pinned to P (post hoc)']['ci']['signed'])} (no change from PA).",
    later_fate="COORDINATION L747-750 (posefix): b_aligned +11.4 at v3b_nom was known BEFORE the PA declaration (the document says so in 0.9c), so H_AL is a replication, not a risky prediction. L780-786 and docs/MADIMA23.md: real plate-range persistent error is 2-10x larger than v3b low / nominal, only v3b_high matches; 'give v3b_high next to v3b_nom' (not run here). docs/CONFIRM_PREREG.md:380 / docs/POSE_DEPTH_REFINE.md 8.3: the simulator's rotation inconsistency is about twice the real one and its global tilt 3-10x. docs/REAL_MASKS.md: B is masks-first. docs/POSE_REALISTIC.md:93-94 restates both results.",
    verdict="HOLDS",
    reason="The numbers equal jitter.json and reproduce from the rows, on plates as well (PJ(b) - P -2.1 [-4.0, 3.1]; PA - P +6.3 [3.9, 10.9], hidden +2.3, far +2.2, margin -0.03). The null of H_jit and the blind-spot location of the PA excess stand. Wording and scope: 'REAL residual' means the residual the shipped refinement leaves on the SIMULATOR's drifting poses, not phone data; one sensor level (v3b nominal, v3b_high not run); H_AL is post hoc and replicates posefix; the margin / shell share of the PA excess ('about a sixth') is not resolved from 0.",
    proposed_banner="Simulation only (tdsim DEV, v3b nominal): 'real residual' means the residual the shipped refinement leaves on the simulator's poses, not phone data; PA replicates posefix's b_aligned (+11.4) and was post hoc; v3b_high (the level that matches real plate-range error) was not run.")

# ============================================================================================================================================================
add(id="surfbias-C11", line="180",
    quote="it would not by itself penalise a long scan under this sensor. (ii) What would penalise it is the effect that PA isolates: the real residual leaves 3.8 points more blind-spot volume (hidden + far)",
    numbers=["PA hidden +1.9 + far +1.9 = 3.8 points (jitter.json)", "docs/LOW_RING.md section 1.1: T6s / T6 at B APE +5.6 [-2.9, 18.8] / +6.1 [-3.9, 17.8] vs T0, T6 vs T2 +8.4 [0.7, 19.4], signed -11.7 / -13.1 %"],
    source_file="results/surfbias/jitter/jitter.json (the 3.8); docs/LOW_RING.md lines 145-158, 215-226, 227-240 (the later measurement)", source_key="jitter.json v3b_nom paired PA hidden, far; LOW_RING 1.1 table T6s / T6 rows B",
    value_in_file="hidden 1.9 + far 1.9 (jitter.json); LOW_RING.md: 'T6s | B | 65 | 19.2 (13.6) | 5.6 [-2.9, 18.8] | -11.7 (10.0)', 'T6 | B | 66 | 19.7 (13.6) | 6.1 [-3.9, 17.8] | -13.1 (10.6)', 'T6_vs_T2 | B | 66 | 8.4 [0.7, 19.4]', gate flips 11 / 31 / 34 of 66 items (T2 / T6s / T6)",
    recomputed=None,
    plates_only="n/a (a forecast; the later measurement it is compared with is already plates only: 66 items in 21 scenes).",
    later_fate="docs/LOW_RING.md sections 1.1, 1.3, 1.4 and COORDINATION L879-880, L888: 48 / 64-frame scans measured directly on plates. At the shipped sensing they are worse (T6 vs T2 +8.4 [0.7, 19.4]), the signed bias goes to -12 / -13 % (surface erosion by misregistration), the carve / plane gate flips for 31 / 34 of 66 items, and hidden + far at NP falls (9.6 -> 4.0 %); LOW_RING calls the penalty a simulator property (per-frame drift 14 -> 29 mm; real ARKit drift is per unit time and gravity-anchored).",
    verdict="SUPERSEDED",
    reason="The forecast was tested in simulation by the lowring track and the long scans ARE penalised at rung B, which statement (i) ('would not by itself penalise') does not allow for (its 'by itself' refers to the margin mechanism only); the mechanism (ii) predicted, more blind-spot volume, is not the one that appeared (erosion of the visible surface plus gate flips; hidden + far fell). The document's own mention that the gate could change path was the right caution.",
    proposed_banner="Measured since in docs/LOW_RING.md section 1 (plates): 48 / 64-frame scans are worse at rung B (T6 vs T2 +8.4 [0.7, 19.4], signed bias -13 %, gate flips on 34 of 66 items) through surface erosion, not blind-spot growth; a simulator property of per-frame pose drift.")

# ============================================================================================================================================================
add(id="surfbias-C12", line="181",
    quote="every simulation-fitted correction so far moved the real scans the wrong way (`results/corrfit_real/real_table.md`: the stock pipeline is within a median 1.8 % of the weighed items on the 4 real cells, with the gate at sigma 2.3-4.5 mm",
    numbers=["stock errors +9.2 / +2.4 / -1.3 / -0.5 %, median absolute 1.8 %", "gate sigma 2.30 and 4.49 mm", "plane closing median absolute 8.3 %"],
    source_file="results/corrfit_real/real_table.md; results/corrfit_real/real_cells.csv", source_key="four all-frame cells (kiwi, sweet potato; scans 20261017_212836 plate, 20261017_213105 towel): stock err %, sigma mm; 'Median absolute error over the four all-frame cells (N = 4, anecdote): stock 1.8 %, carve 1.8 %, plane 8.3 %'",
    value_in_file="stock 98.8 (+9.2) / 258.0 (+2.4) / 248.7 (-1.3) / 90.0 (-0.5) mL vs truth 90.5 / 252 / 252 / 90.5; sigma 2.30 / 2.30 / 4.49 / 4.49 mm; median absolute 1.8 % (stock), 8.3 % (plane); the file itself says 'N = 4, anecdote'",
    recomputed=None,
    plates_only="Two of the four cells are on a plate (+9.2 / +2.4 %), two on a paper towel (-1.3 / -0.5 %); corrfit audit (results/par_claims/corrfit.md C20): on the plate scan alone plane closing (median abs 3.5 %) is closer than stock (5.8 %).",
    later_fate="docs/REAL_MASKS.md and COORDINATION L1003-1006, L1013-1015: the four stock cells were run masks-first; under the shipped live order the same items are +12.19 / +3.61 / -13.19 / -11.00 % (results/realmask/factor_table.csv, row STORED,live), median absolute 11.6 % (the corrfit audit gives 11.7 %). results/par_claims/corrfit.md C23 is SUPERSEDED for this reason, C20 OVERSTATED / plates differ.",
    verdict="SUPERSEDED",
    reason="The cited numbers are in the file, but as a statement about the shipped pipeline the 1.8 % median error is superseded: it holds for the masks-first order; the shipped live order gives about 11.6 %. 'Every simulation-fitted correction' rests on N = 4 cells (2 scans, one on a paper towel), which the file itself calls an anecdote.",
    proposed_banner="Masks-first order, N = 4 cells (2 scans, one on a paper towel; 'anecdote' in the file itself): under the shipped live order the same items are +12.2 / +3.6 / -13.2 / -11.0 % (median absolute 11.6 %, docs/REAL_MASKS.md).")

# ============================================================================================================================================================
hba, hbp = hb["all/B"], hb["plate/B"]
add(id="surfbias-C13", line="204",
    quote="**Verdict by the 0.4 rule: NOT a fix, a compensation.** The paired CI excludes 0 at no rung (B touches 0, P includes +1.4), and the arm makes NP worse (+3.0, bias -6.2 %)",
    numbers=["B APE 16.6 -> 13.1, paired -5.5 [-7.0, 0.0]", "P 10.9 -> 10.8, paired -5.9 [-8.4, +1.4]", "NP 7.1 -> 9.8, paired +3.0 [-5.8, +5.9], signed 3.0 -> -6.2 %", "constants 2.62 mm plates / 3.27 mm bowls (stock 1.19)"],
    source_file="results/surfbias/fix/dev_check.json and dev_check.md; fix/frozen.json; fix/cv.json", source_key="B | P | NP -> all -> ape, signed, delta_ape; components before / after; strata",
    value_in_file="B: stock 16.6 [12.6, 22.6] -> 13.1 [9.4, 16.4], paired -5.5 [-7.0, 0.0], signed 12.0 -> 3.6; P: 10.9 -> 10.8 [7.8, 14.4], -5.9 [-8.4, 1.4]; NP: 7.1 -> 9.8 [7.4, 11.0], +3.0 [-5.8, 5.9], signed 3.0 -> -6.2 [-9.6, -1.0]; theta_h [2.6165, 3.2674]; per-scan APE 12.9 -> 8.4 / 11.1 -> 7.4 / 7.3 -> 6.0",
    recomputed=f"{SCRIPT} S6 (rows f1, `eval.surfbias_hfix` unchanged, frozen constants): all items reproduce dev_check.json (paired B {ci(hba['paired_change'])}, P {ci(hb['all/P']['paired_change'])}, NP {ci(hb['all/NP']['paired_change'])}; point estimates equal to {RS['fix'][0]:.1e}, CI endpoints within {RS['fix'][1]:.2f} because the study used 1000 resamples and this run 2000); rule 0.4: ns / ns / ns -> not a FIX. Freeze order verified in C02.",
    plates_only=f"Plates, N = 66: APE B {ci(hbp['stock_ape'])} -> {ci(hbp['fixed_ape'])}, paired {ci(hbp['paired_change'])}; P {ci(hb['plate/P']['stock_ape'])} -> {ci(hb['plate/P']['fixed_ape'])}, paired {ci(hb['plate/P']['paired_change'])}; NP {ci(hb['plate/NP']['stock_ape'])} -> {ci(hb['plate/NP']['fixed_ape'])}, paired {ci(hb['plate/NP']['paired_change'])}; "
                f"signed NP {ci(hb['plate/NP']['stock_signed'])} -> {ci(hb['plate/NP']['fixed_signed'])}; per-scan APE {hbp['per_scan_stock']:.1f} -> {hbp['per_scan_fixed']:.1f} (B), {hb['plate/P']['per_scan_stock']:.1f} -> {hb['plate/P']['per_scan_fixed']:.1f} (P), {hb['plate/NP']['per_scan_stock']:.1f} -> {hb['plate/NP']['per_scan_fixed']:.1f} (NP). Rule 0.4 on plates: B ns (upper end 0.0), P better, NP ns -> still not a FIX.",
    later_fate="COORDINATION L880 and L889 (owner decision 20:25 CST): 'Stock `frac` stays (off or rescaled is worse with noisy depth)'; docs/CONFIRM_PREREG.md:32 and docs/FROZEN_CONFIG.md use the stock `frac`. docs/LIDAR_SIM_V3.md section 11: under the calibrated sensor the net hidden group is -2.6 (stock frac already over-subtracts by ~3 points), consistent with a rung-dependent offset.",
    verdict="HOLDS",
    reason="The label stands on plates too. Two statements are weaker than written: 'excludes 0 at no rung' is true for the mixed set only (on plates P's CI excludes 0), and 'the arm makes NP worse (+3.0)' is a point estimate with CI [-5.8, 5.9] (its per-scan APE at NP improves 7.3 -> 6.0; only the signed bias, +3.0 -> -6.2 [-9.6, -1.0], clearly moves). The B result has an exact-zero upper bound because the 38 plane-path items are unchanged, so 'not a fix' rests on a CI that touches 0 at B and on NP.",
    proposed_banner="Plates alone: paired APE change B -5.5 [-6.8, 0.0], P -5.9 [-7.3, -0.7], NP +2.8 [-4.7, 5.3] (signed bias NP +2.3 -> -5.1 %): the CI excludes 0 at P only, so still not a FIX under the 2-of-3 rule, but 'excludes 0 at no rung' holds for the mixed set only.")

# ============================================================================================================================================================
jv, jvp = jt["all/B/view"], jt["plate/B/view"]
add(id="surfbias-C14", line="216, 219",
    quote="*The size claim changes.* On the joint target the stock `frac` is far too small: it under-predicts the unseen volume by a median 8.7 / 7.2 / 3.7 points of V_true (B / P / NP), against -1 to -2.5 on the band alone. [...] by the rule this is a COMPENSATION, not a fix, exactly as the earlier per-dish clearance.",
    numbers=["stock T1 signed median -8.7 / -7.2 / -3.7 (B n=83 carve items, P and NP n=122)", "frozen view: paired APE change B -5.2 [-7.2, 0.0], P -5.6 [-7.0, -1.7], NP +0.9 [-3.2, 2.7]", "global scale: -4.5 [-5.8, 0.0], -4.9 [-5.8, -2.9], -0.8 [-4.6, 3.3]", "band alone: -1.66 / -2.51 / -0.93"],
    source_file="results/surfbias/joint/joint_dev.json and joint_dev.md; joint_cv.json (frozen); fix/hidden_predictability.json (band alone)", source_key="T1/stock/B|P|NP -> signed; ape/view/B|P|NP -> delta_ape; ape/scale/*; hidden_predictability.json stock -> dev -> signed_pct",
    value_in_file="T1 stock signed -8.7 / -7.2 / -3.7; ape/view delta_ape B -5.2 [-7.2, 0.0], P -5.6 [-7.0, -1.7], NP 0.9 [-3.2, 2.7]; compensation line 'view: B ns, P better, NP ns'; hidden_predictability stock dev signed -1.66 / -2.51 / -0.93; joint_cv.json theta fp 0.2154, minel 0.2347, marg 0.0288, noview 0",
    recomputed=f"{SCRIPT} S7 (rows f2, ng2; `eval.surfbias_joint` unchanged): the refit of `view` on the 319 ng2 carve items equals the frozen theta (max abs diff {jt['theta_max_abs_diff']:.0e}); all-item results reproduce joint_dev.json (view paired B {ci(jv['paired_change'])}; point estimates equal to {RS['joint'][0]:.1e}, CI endpoints within {RS['joint'][1]:.2f}, resamples 1000 vs 2000); rule 0.4: view and scale B ns, P better, NP ns -> compensation.",
    plates_only=f"Plates: stock T1 signed median {jt['plate/B/stock_T1']['signed']:+.1f} (B, N = 47 carve items) / {jt['plate/P/stock_T1']['signed']:+.1f} (P, 66) / {jt['plate/NP/stock_T1']['signed']:+.1f} (NP, 66); frozen view paired APE change B {ci(jvp['paired_change'])}, P {ci(jt['plate/P/view']['paired_change'])}, NP {ci(jt['plate/NP/view']['paired_change'])}; "
                f"global scale B {ci(jt['plate/B/scale']['paired_change'])}, P {ci(jt['plate/P/scale']['paired_change'])}, NP {ci(jt['plate/NP/scale']['paired_change'])}; rule 0.4 on plates: P only -> compensation.",
    later_fate="Same document line 205 ('right-sized for the 4 mm band') is qualified by this section. COORDINATION L578-581 repeats it; L880 / L889: stock frac kept. docs/LOW_RING.md 1.5: under complete coverage the stock frac over-subtracts with clean depth (NP signed +2.3 -> -3 %). docs/MADIMA23.md (L771): the hidden / undercut share on real GT meshes is +3 % (IQR -3.5, +8.2), so the size of the unseen volume is a property of the simulated geometry.",
    verdict="HOLDS",
    reason="All numbers reproduce from the committed files and the rows, the frozen model equals its refit, and the plate values are the same or larger (stock under-prediction -10.2 / -7.9 / -3.7 on plates). The compensation reading stands on plates (improvement at P only). One inexact clause: for the global scale NP 'its point estimate is worse' applies to the median APE (7.1 -> 8.0) but not to the paired change (-0.8 [-4.6, 3.3]).",
    proposed_banner="Simulated scans: the stock `frac` under-predicts the unseen volume by 8.7 / 7.2 / 3.7 points of V_true (plates 10.2 / 7.9 / 3.7), yet no correction is a fix: the frozen view model improves the paired APE at P only (plates -5.9 [-7.8, -1.7]) and not at B or NP.")

# ============================================================================================================================================================
au = RC["audit_scan"]
add(id="surfbias-C15", line="237-250",
    quote="Old vs new numbers: nothing to re-aggregate (no affected run), so no published number changes.",
    numbers=["stock 200 files / 609 rows; a_p70 120 / 365; oracle_s 120 / 366; f1, f2 120 files; ng, ng2 105 files; jitter base tags 58 files, 16 arm tags 29 files", "FARFIX example cookies 57.714 vs 54.002 mL"],
    source_file="docs/SURFACE_BIAS.md section 8 table; pipeline/eval/surfbias_run.py (pipeline_volume, line 235, used at line 304 for both paths); pipeline/tests/test_surfbias_run.py:92; the stored run JSONs", source_key="kw keys, run.items_run[*].volume_pipeline_ml, rows scored_volume_field / learned_applied",
    value_in_file="surfbias_run.py:235-240 pipeline_volume(it) = volume_pipeline_ml if not None else volume_ml; score_scene:304 v_pipe used for carve and plane rows; regression test test_plane_path_budget_is_scored_on_the_pipeline_volume_with_a_correction_on at test_surfbias_run.py:92; out/stock/B/segbench/s901004.json run.items_run[0].volume_ml 54.0024",
    recomputed=f"{SCRIPT} S9 over {sum(v['files'] for v in au.values())} stored run JSONs of the study's own tags: files and rows equal the document's table (e.g. stock {au['out/stock']['files']} files / {au['out/stock']['rows']} rows, a_p70 {au['out/a_p70']['files']} / {au['out/a_p70']['rows']}, oracle_s {au['out/oracle_s']['files']} / {au['out/oracle_s']['rows']}, ng {au['out/ng']['files']}, ng2 {au['out/ng2']['files']}, f1 {au['out/f1']['files']}, f2 {au['out/f2']['files']}, jit/v3b_nom {au['jit/v3b_nom']['files']}); "
               f"no kw key at all (hence no learned_correction), no run item with volume_pipeline_ml, no row learned_applied; the rows carry no scored_volume_field, i.e. they predate the fix, as the text says. pytest of the 7 surfbias test files: 22 passed (includes the regression test).",
    plates_only="n/a (a process claim)",
    later_fate="COORDINATION L777 (FARFIX report: 57.7 vs 54.0 mL on s901004) and L800-804 (confirmation, fix, audit). Not checkable here: the audited runs of other tracks on cluster scratch (lidarsim sb/*, lowring out/*, bayes out/*, 2466 bayes files in the document's table), the reproduction with stack_sam_v2 (done in /tmp), FARFIX's own driver.",
    verdict="HOLDS",
    reason="The code fix and its regression test are in the tree and pass, and every stored row of the study's own tags was written with no correction, so the bug cannot have touched them; no published number of this study changes. The other tracks' statements rest on the document's audit of cluster files that are not available here.",
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------------------------------------------------------------------
STATUS = "report-only"
ONE_LINE = "Simulated error budget of the carve volume: surface not inflated, large unseen-underside term, fix arms only compensate. Core stands on plates; cancellation, jitter-cost, drift and long-scan statements do not."
assert len(ONE_LINE.split()) <= 30, len(ONE_LINE.split())


def check_quotes() -> list:
    text = "\n".join(doc_lines)
    bad = []
    for c in CLAIMS:
        for frag in c["quote"].split(" [...] "):
            if frag not in text:
                bad.append((c["id"], frag[:80]))
        ln = c["line"]
        nums = [int(x) for x in re.findall(r"\d+", ln)]
        if nums:
            lo, hi = min(nums), max(nums)
            seg = "\n".join(doc_lines[lo - 1:hi])
            first = c["quote"].split(" [...] ")[0]
            if first not in text:
                continue
            if first not in "\n".join(doc_lines[max(lo - 3, 0):hi + 2]):
                bad.append((c["id"], "quote not at stated line(s) " + ln))
    return bad


def check_numbers_in_summary() -> list:
    """every recomputed number that the claims quote from the recompute summary must be in summary.txt (spot check of the transcriptions)."""
    need = ["0.81 [0.38, 1.27]", "0.91 [0.47, 1.42]", "0.65 [0.25, 1.22]", "paired APE change 0.2 [-0.9, 1.8]", "paired APE change 2.4 [0.4, 4.0]", "paired APE change -0.4 [-1.3, 1.0]", "paired APE change 2.4 [0.2, 4.2]",
            "plate P  n=66: stock APE 10.3", "paired change -5.9 [-7.3, -0.7]", "carve minus plane signed (difference of medians, scene-clustered CI): 23.8 [11.1, 33.2]", "tdsim DEV: 15 scenes hold plate items (50 items)",
            "top 0.71 [0.26, 2.18] mm, side 1.53 [0.76, 2.09] mm", "plates NP:"]
    return [n for n in need if n not in SUMMARY]


def main():
    bad = check_quotes()
    miss = check_numbers_in_summary()
    if bad:
        print("QUOTE PROBLEMS:", bad)
    if miss:
        print("NUMBERS NOT FOUND IN summary.txt:", miss)
    counts: dict = {}
    for c in CLAIMS:
        counts[c["verdict"]] = counts.get(c["verdict"], 0) + 1
    order = ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]
    out = {"study": "surfbias", "docs": ["docs/SURFACE_BIAS.md"], "status": STATUS, "one_line": ONE_LINE, "claims": []}
    for c in CLAIMS:
        out["claims"].append({k: c.get(k) for k in ("id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner")}
                             | {"doc": "docs/SURFACE_BIAS.md"})
    (WT / "results/par_claims/surfbias.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    cnt = ", ".join(f"{k} {counts.get(k, 0)}" for k in order)
    lines = ["# surfbias claims audit (docs/SURFACE_BIAS.md)", "",
             f"1. Status: **{STATUS}**. {ONE_LINE}",
             f"2. Counts over {len(CLAIMS)} claims: {cnt}. Evidence traced: the document's section-2 table (135 numbers) and section-3b table (144 numbers) equal results/surfbias/dev/budget.json and jitter/jitter.json, and these files reproduce from the study's {sum(v['rows'] for v in au.values()):,} per-item rows (not in git: /home/nate/data/foodseg_main/surfbias; budget.json exactly, and the point estimates of jitter / fix / joint {'exactly' if max(v[0] for v in RS.values()) < 1e-9 else 'to ' + format(max(v[0] for v in RS.values()), '.0e')}, their CI endpoints to {max(v[1] for v in RS.values()):.1f} because the fix and joint files used 1000 resamples and this run 2000); the section-3 paired groups equal the committed paired files; 22 unit tests pass.",
             "3. Numbers are right, readings are the problem: plates alone give nearly the same budget (APE 13.6 / 10.3 / 5.6, signed +10.6 / +9.3 / +2.3 % at B / P / NP), the carved surface is not inflated, the fix arms are compensations (also on plates), the jitter null and the PA blind-spot result hold on plates; rung B is the masks-first stage order, not the shipped live path (plates +5.7 % / 12.7 % there).",
             "4. Errors a thesis would copy: 'the error is the hidden volume' (net hidden term about 0; hidden holds 0.17 of the error variance at B, 0.33 / 0.37 at P / NP); 'no cancellation' (variance ratio CI includes 1; plates 0.81 / 0.91 / 0.65); 'jitter costs +1.6 / +3.5 points of APE' (paired +0.2 [-0.9, 1.8] / +2.4 [0.4, 4.0]); the heavy support tail (a bowl effect: plates +0.1 / +0.2 % mean); the drift inference and the long-scan forecast (superseded by 3b and docs/LOW_RING.md); the 1.8 % real-scan accuracy (masks-first; live order about 11.6 %).",
             "5. Not carried in the document: stage order of rung B (docs/REAL_MASKS.md), long-scan measurement (docs/LOW_RING.md), v3b_high not run (docs/MADIMA23.md), F1-F3 never scored. Not audited: sealed run; not checked: the section-8 audit rows of lidarsim / lowring / bayes runs (cluster scratch), the 57.714 mL reproduction (done in /tmp), the section-1 code map (the constants and line numbers it cites in volume.py, hull_excess.py and density_table.py match; the run_meal.py references and the formulas were not checked). Left out of the 15: the section-4 dish arms (bowl effects, out of scope; plates are unchanged by a_p70 and within +-0.3 [CI covers 0] for oracle_s), section 6 H1, H2, H4 (marked wrong or partly wrong by the document itself), section 7 (a specification). Plate-only values of rows that are not committed come from the other session's per-item rows.",
             "", "## Claims", "",
             "| id | line | claim (quote) | verdict | evidence in files / recomputed | plates only | later fate | reason | proposed banner |", "|---|---|---|---|---|---|---|---|---|"]

    def cell(x):
        return ("" if x is None else str(x)).replace("|", "\\|").replace("\n", " ")
    for c in out["claims"]:
        ev = f"{c['source_file']} :: {c['source_key']} :: {c['value_in_file']}" + (f"  CHECKED / RECOMPUTED: {c['recomputed']}" if c["recomputed"] else "")
        lines.append(f"| {c['id']} | {c['doc'].split('/')[-1]}:{c['line']} | {cell(c['quote'])} | **{c['verdict']}** | {cell(ev)} | {cell(c['plates_only'])} | {cell(c['later_fate'])} | {cell(c['reason'])} | {cell(c['proposed_banner'])} |")
    (WT / "results/par_claims/surfbias.md").write_text("\n".join(lines) + "\n")
    print("claims", len(CLAIMS), counts, "quote problems", len(bad), "missing numbers", len(miss))


if __name__ == "__main__":
    main()
