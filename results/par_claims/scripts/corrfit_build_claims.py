"""Builds results/par_claims/corrfit.json and corrfit.md (claims audit of the corrfit study) from the audit's own text and the recomputation outputs.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_build_claims.py

Two self-checks keep the text honest:
  (1) every quote segment must occur verbatim in the cited lines of the cited document (docs/CORRECTION_REFIT.md or docs/CORRECTION_REFIT_AUDIT.md);
  (2) every number string listed in CHECKS (value typed in the claim text) must equal the value recomputed in results/par_claims/corrfit_recompute/*.json AND occur in the claim.
The recomputation scripts are results/par_claims/scripts/corrfit_0*.py; run them first.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

REPO = K.REPO
RC = K.OUT
CR, CA = "docs/CORRECTION_REFIT.md", "docs/CORRECTION_REFIT_AUDIT.md"
DOCS = {CR: (REPO / CR).read_text().split("\n"), CA: (REPO / CA).read_text().split("\n")}
R = {p.stem: json.loads(p.read_text()) for p in sorted(RC.glob("*.json"))}


def ci(e, k="mean", d=1):
    lo, hi = e[k + "_ci"]
    return f"{e[k]:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def pp(p, k="mean", d=1):
    lo, hi = p[k + "_ci"]
    return f"{p[k]:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def f1(x):
    return f"{x:.1f}"


r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11 = (R[k] for k in ("01_counts_estimators", "02_lofo_E", "03_trainfit_platesonly", "04_loco_audit", "05_policy_real", "06_sam3d_stageA", "07_misc_checks",
                                                              "08_conditions_plates", "09_sam_replay_plates", "10_frozen_dev25_gtmask", "11_realmask_stage_order"))
S2P = "results/par_claims/scripts/"
STAGE = 'docs/REAL_MASKS.md sec 5 (COORDINATION L1005-1006): nightgen stage 1 gives the GT masks to run_meal before the pose refinement (volseg_run.run_one, GT arm: masks_dir, no segment), which is not the shipped order; in simulation the shipped order lowers the signed error by 2-5 points (21 DEV plate scenes, GT masks: median stock +10.6 -> +5.7 %) and flips the refinement decision in 2 of 21 scenes, so a correction or a gate rule fitted here meets less biased geometry on the live path.'
claims = []
CHECKS = []   # (claim id, actual, expected)


def add(**kw):
    claims.append(kw)


def chk(cid, actual, expected):
    CHECKS.append((cid, actual, expected))


# ===================================================================================================== C01
add(id="corrfit-C01", doc=CR, line=9, lines=[9, 10],
    quote=["Status: in progress. Section A is the pre-registration of the SAM 3D feature arm (written before any SAM 3D feature was scored).", "Results sections are appended below it after the runs."],
    numbers=[],
    source_file="docs/CORRECTION_REFIT.md (sections B-F); COORDINATION.md L330, L380, L470, L557",
    source_key="section headings B (main study), C (Stage A result), D / E (dual estimator, results), F.3-F.5 (results)",
    value_in_file="the same document holds finished results for A, B, C, D / E and F and an audit-outcome box; no section is open",
    recomputed=None,
    plates_only="n/a",
    later_fate="Never updated. COORDINATION.md: corrfit RESULTS entries L330 (main study), L470 (dual estimator), L557 (real scans / policy x sensor, the last corrfit entry); audit accepted and refit headline withdrawn L380; docs/CLEANUP_PLAN.md (Tier A table) lists the track as 'corrfit (withdrawn)'.",
    verdict="SUPERSEDED",
    reason="The line was written when only section A existed. The same document now reports results B-F and the audit box, and the study is closed, so 'in progress' is wrong. Quoting the study needs the box (refit headline withdrawn) and the plates-only caveat.",
    proposed_banner="Status: closed 2026-12-03 (sections A-F complete; recipe-refit headline withdrawn, see the audit box; simulation only, plates and bowls mixed).")

# ===================================================================================================== C02
h = r3["heldout_train_fit"]
pl, al = h["plate"], h["all"]
add(id="corrfit-C02", doc=CR, line=4, lines=[4],
    quote=["Quotable, pre-registered: on held-out unseen categories (GT masks, oracle names) the rule-selected `small_gbm` gives mean / median per-item APE 17.2 / 15.1 % against 24.7 / 20.7 % with no correction (CI below zero by scene, category and family).",
           "**A single global bias does as well on held-out (17.2 / 14.2)**, so the baseline to beat is the global bias, not \"no correction\"."],
    numbers=["small_gbm held-out mean / median per-item APE 17.2 / 15.1 %, none 24.7 / 20.7 %", "d mean -7.5 pp, CI by scene [-9.8, -5.3], category [-11.3, -3.2], family [-9.4, -0.4]", "global bias 17.2 / 14.2", "small_gbm minus global bias -0.04 [-1.6, +1.5] (B.3)",
             "held-out N = 339 items / 125 scenes / 9 categories / 6 families (B.1: 550 scenes, 1585 items; train 298 / 863 / 21, val 127 / 383 / 6)"],
    source_file="results/corrfit/fit/pooled/results.json; results/corrfit/fit/pooled/report.md; results/corrfit_audit/heldout.json; results/corrfit_audit/heldout.md; results/corrfit/extra/extra.json",
    source_key="fit/pooled/results.json: test.none / test.small_gbm .item_mape, .item_medape, .delta, .dlo, .dhi; heldout.json: fits.train_fit.boot_{scene,category,fam}.small_gbm.d_mean_vs_none; extra.json: train_fit_test_by_recipe.pooled.small_gbm_vs_bias_global",
    value_in_file="none 24.68 [22.2, 27.3] / median 20.7; small_gbm 17.2 [15.9, 18.6] / 15.1 [13.4, 17.0], d -7.48 [-9.75, -5.33] (scene), [-11.3, -3.2] (category), [-9.4, -0.4] (family); bias_global 17.24 / 14.2; small_gbm - bias_global -0.04 [-1.61, +1.47]",
    recomputed={"value": "Refit of none, bias_global, bias_kind, two_param, small_gbm, refit and the shipped frozen_old on TRAIN with the committed code reproduces every held-out mean (24.68, 17.24, 19.08, 18.52, 17.20, 9.74, 20.30) and the scene / family / category CIs; pre-registered per-recipe rows also reproduce (v1 small_gbm 16.9 [15.4, 18.5] vs none 23.9; v2 bias_kind 18.1 [14.9, 21.4] vs none 26.3). Counts: 550 scenes / 1585 items, splits as quoted, 0 shared categories, families, meshes, names or scenes between splits.",
                "script": S2P + "corrfit_03_trainfit_platesonly.py; " + S2P + "corrfit_01_counts_estimators.py; " + S2P + "corrfit_07_misc_checks.py"},
    plates_only=(f"N = 202 items / 64 scenes / 6 families (same models, trained on plates and bowls, scored on plate rows): small_gbm {ci(pl['scene']['models']['small_gbm'])} / {f1(pl['scene']['models']['small_gbm']['median'])} against none "
                 f"{ci(pl['scene']['models']['none'])} / {f1(pl['scene']['models']['none']['median'])} and global bias {f1(pl['scene']['models']['bias_global']['mean'])} / {f1(pl['scene']['models']['bias_global']['median'])}; "
                 f"d vs none {pp(pl['scene']['pairs']['small_gbm - none'])} by scene, {pp(pl['category']['pairs']['small_gbm - none'])} by category, {pp(pl['family']['pairs']['small_gbm - none'])} by family (6 clusters, includes 0); "
                 f"small_gbm minus global bias {pp(pl['scene']['pairs']['small_gbm - bias_global'])}. Source: results/par_claims/corrfit_recompute/03_trainfit_platesonly.json (heldout_train_fit.plate); same point values in results/corrfit_audit/heldout_train_fit_by_dish.csv."),
    later_fate="The audit verified the rule on the pre-data code snapshot (results/corrfit_audit/cluster_checks.txt) but the pooled recipe that produces 17.2 is NOT in that snapshot (diff lines 998-1005: 'pooled' added later); the strictly pre-registered rows are the per-recipe picks (v1 small_gbm, v2 bias_kind). E.2 (labels removed) and E.8.1 then say small_gbm is not worth shipping over the global bias; docs/FROZEN_CONFIG.md sec 9 keeps the learned correction OFF; heat H6-I (a nightgen-trained instance correction) on TEST-29 with SAM masks: -0.5 [-4.2, +4.5] (COORDINATION L513). " + STAGE + "",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Mixed-set numbers reproduce exactly and 'a global bias does as well' holds by CI. On plate rows the gain against no correction is larger (-9.6 vs -7.5 pp; none is 26.3, not 24.7) and the family-clustered CI of small_gbm against none reaches +0.1, so 'CI below zero by scene, category and family' fails for plates. 'Pre-registered' is true of the rule and the per-recipe fits, not of the pooled fit.",
    proposed_banner="Plates only (202 items, 64 scenes): small_gbm 16.8 / 13.8 against 26.3 / 22.7 with no correction and 18.2 / 15.0 with a global bias; family-clustered CI against none includes 0 (+0.1).")
chk("corrfit-C02", ci(pl["scene"]["models"]["small_gbm"]), "16.8 [14.9, 18.7]")
chk("corrfit-C02", ci(pl["scene"]["models"]["none"]), "26.3 [23.0, 29.8]")
chk("corrfit-C02", pp(pl["scene"]["pairs"]["small_gbm - none"]), "-9.6 [-12.4, -6.7]")
chk("corrfit-C02", pp(pl["category"]["pairs"]["small_gbm - none"]), "-9.6 [-14.0, -3.6]")
chk("corrfit-C02", pp(pl["family"]["pairs"]["small_gbm - none"]), "-9.6 [-12.5, +0.1]")
chk("corrfit-C02", pp(pl["scene"]["pairs"]["small_gbm - bias_global"]), "-1.4 [-3.3, +0.5]")
chk("corrfit-C02", pp(al["scene"]["pairs"]["small_gbm - bias_global"], d=2), "-0.04 [-1.61, +1.47]")

# ===================================================================================================== C03
gs = r3["refit_gain_share_held_out"]["by_family_pp"]
gsp = r3["refit_gain_share_held_out_plates"]
add(id="corrfit-C03", doc=CR, line=5, lines=[5],
    quote=["The recipe refit's 9.7 % held-out headline is WITHDRAWN: it is the best of 6 model families looked at on held-out after the rule had picked another model, 99 % of its gain comes from two of six held-out families (Gyoza 62 %), and its family-clustered CI against no correction is [-21.4, +0.3]."],
    numbers=["refit held-out mean per-item APE 9.7 [8.8, 10.7], d vs none -14.9 [-17.5, -12.5] (B.2 table, line 69; B.8.2 line 119)", "99 % of the gain from two of six families (Gyoza 62 %)", "family-clustered d vs none [-21.4, +0.3]", "refit fitted on TRAIN+VAL 12.9 [11.9, 13.9] (B.2)"],
    source_file="results/corrfit/fit/pooled/results.json; results/corrfit_audit/heldout.md; results/corrfit/extra/extra.md (section b)",
    source_key="heldout.md train_fit: line 'Share of the refit's pooled gain' (Gyoza +9.25 of 14.94 pp; Chicken_Nugget 3.34 + Chicken_tender 1.28 + Chicken_wings 0.78 + Chicken_breast 0.14), table 'Paired deltas' row frozen_recipe_refit, column 'd mean vs none (fam)' -14.9 [-21.4, +0.3]; extra.md (b) frozen_recipe_refit 12.9 [11.9, 13.9]",
    value_in_file="refit 9.74 [8.8, 10.7] / 8.2; gain share: Gyoza 9.25 of 14.94 pp (62 %), Chicken family 5.54 (37 %), other four families +0.16; family-clustered -14.9 [-21.4, +0.3]; TRAIN+VAL refit 12.94 [11.9, 13.9]",
    recomputed={"value": "refit held-out 9.74 [8.8, 10.7]; gain by family Gyoza 9.25 of 14.94 pp (61.9 %), Chicken_Nugget family 5.54 (37.1 %), rest +0.16; family-clustered -14.9 [-21.4, +0.3]; TRAIN+VAL refit 12.9 [11.9, 13.9]", "script": S2P + "corrfit_03_trainfit_platesonly.py"},
    plates_only=(f"refit on plate rows (N = 202): {ci(pl['scene']['models']['frozen_recipe_refit'])} / {f1(pl['scene']['models']['frozen_recipe_refit']['median'])}, d vs none {pp(pl['scene']['pairs']['frozen_recipe_refit - none'])} (scene), {pp(pl['family']['pairs']['frozen_recipe_refit - none'])} (family); "
                 f"Gyoza {gsp['by_family_pp']['Gyoza']:.1f} of {gsp['total_pp']:.1f} pp ({100 * gsp['by_family_pp']['Gyoza'] / gsp['total_pp']:.0f} %), Chicken family {gsp['by_family_pp']['Chicken_Nugget']:.1f} ({100 * gsp['by_family_pp']['Chicken_Nugget'] / gsp['total_pp']:.0f} %); "
                 f"TRAIN+VAL refit on plates {ci(r3['heldout_trainval_fit']['plate']['models']['frozen_recipe_refit'])}."),
    later_fate="Withdrawn by the audit (COORDINATION L360-364) and by corrfit itself (L380; commit c06be3f5); docs/CLEANUP_PLAN.md banner list: 'recipe-refit headline withdrawn (audit)'. The figure is still printed without a local banner in B.2 (table line 69), B.3, B.4, B.5, B.7 and B.8 point 2; the box asks the reader to read it before B.2 and B.8 only.",
    verdict="WITHDRAWN",
    reason="Every figure of the withdrawal reproduces, so the withdrawal is correct: 9.7 % is a post hoc best-of-six value on 9 categories (about 3 effective families) and 12.9 % was chosen with held-out in view. Leave-one-category-out gives 14.2 against 15.3 for a global bias (C04). On plates the headline is larger (9.3) and still carried by the same two families.",
    proposed_banner="WITHDRAWN (audit 2026-12-03): do not quote 9.7 % or 12.9 % as the performance of a learned correction; leave-one-category-out gives 14.2 against 15.3 for a global bias.")
chk("corrfit-C03", ci(pl["scene"]["models"]["frozen_recipe_refit"]), "9.3 [8.3, 10.3]")
chk("corrfit-C03", pp(pl["scene"]["pairs"]["frozen_recipe_refit - none"]), "-17.1 [-20.3, -13.9]")
chk("corrfit-C03", pp(pl["family"]["pairs"]["frozen_recipe_refit - none"]), "-17.1 [-27.2, +0.9]")
chk("corrfit-C03", ci(r3["heldout_trainval_fit"]["plate"]["models"]["frozen_recipe_refit"]), "13.3 [12.1, 14.7]")

# ===================================================================================================== C04
L = r4["all_rows"]["category"]
Lp = r4["plates_only"]["category"]
add(id="corrfit-C04", doc=CR, line=5, lines=[5],
    quote=["In leave-one-category-out over train+val (27 categories) it is no better than the global bias (14.2 vs 15.3 mean, -1.1 [-3.1, +1.1]; worse on the median, 12.0 vs 11.2); `small_gbm` is best there (12.7 / 9.4, -2.6 [-3.6, -1.6] vs the global bias)."],
    numbers=["refit 14.2 / 12.0 vs global bias 15.3 / 11.2; d mean -1.1 [-3.1, +1.1], d median +0.9 [-1.5, +4.2]", "small_gbm 12.7 / 9.4; d mean vs global bias -2.6 [-3.6, -1.6]", "27 categories, 26 families, 1246 items, 425 scenes", "36 categories (CA line 11): none 20.1 / 14.8, global bias 15.8 / 11.7, small_gbm 13.8 / 10.4, refit 13.9 / 12.0"],
    source_file="results/corrfit_audit/loco.md; loco.json; loco_pairs.md; loco_oof.csv; pool36.md; results/corrfit_dual/study/study.md (independent code, same quantities)",
    source_key="loco.json: category.boot.category.{frozen_recipe_refit,small_gbm,bias_global,none}.{mean,mean_ci,median,d_mean_vs_bias_global}; loco_pairs.md row frozen_recipe_refit vs bias_global; pool36.md table",
    value_in_file="refit 14.2 [11.3, 17.5] / 12.0 [9.7, 15.2]; bias_global 15.3 [12.0, 19.0] / 11.2 [9.4, 13.8]; refit - bias_global -1.1 [-3.1, +1.1] (median +0.9 [-1.5, +4.2]); small_gbm 12.7 [9.7, 16.1] / 9.4, d vs bias_global -2.6 [-3.6, -1.6]; 36 categories as quoted in CA line 11",
    recomputed={"value": "Category- and family-clustered bootstrap of the committed out-of-fold file reproduces loco.json for 14 arms to 2e-14 (refit 14.2 [11.3, 17.5], d vs bias_global -1.1 [-3.1, +1.1]; small_gbm -2.6 [-3.6, -1.6]); categories made worse than none: refit 9 of 27 (346 items), small_gbm 7, global bias 6, frozen_old 12.", "script": S2P + "corrfit_04_loco_audit.py"},
    plates_only=(f"LOCO plate rows (N = 783 items, 27 categories): none {f1(Lp['models']['none']['mean'])} / {f1(Lp['models']['none']['median'])}; global bias {ci(Lp['models']['bias_global'])} / {f1(Lp['models']['bias_global']['median'])}; "
                 f"small_gbm {ci(Lp['models']['small_gbm'])} / {f1(Lp['models']['small_gbm']['median'])}, d vs global bias {pp(Lp['pairs']['small_gbm - bias_global'])} (median {pp(Lp['pairs']['small_gbm - bias_global'], 'median')}); "
                 f"refit {ci(Lp['models']['frozen_recipe_refit'])} / {f1(Lp['models']['frozen_recipe_refit']['median'])}, d vs global bias {pp(Lp['pairs']['frozen_recipe_refit - bias_global'])} (median {pp(Lp['pairs']['frozen_recipe_refit - bias_global'], 'median')}). Same conclusion."),
    later_fate="Reproduced by an independent implementation: the dual study's leave-one-family-out code (E.2) gives the same numbers (refit 14.2 / 12.0; small_gbm with GT labels 12.7 / 9.4; same CIs). Caveat that travels with it: 'small_gbm is best' uses GT generator labels (C05); label-free small_gbm is 14.0 [10.7, 17.7], -1.3 [-2.4, -0.3] vs the global bias (E.2).",
    verdict="HOLDS",
    reason="Exact reproduction from committed out-of-fold predictions, with two implementations agreeing; the same conclusion holds on plate rows.",
    proposed_banner=None)
chk("corrfit-C04", ci(L["models"]["frozen_recipe_refit"]), "14.2 [11.3, 17.5]")
chk("corrfit-C04", pp(L["pairs"]["frozen_recipe_refit - bias_global"]), "-1.1 [-3.1, +1.1]")
chk("corrfit-C04", pp(L["pairs"]["small_gbm - bias_global"]), "-2.6 [-3.6, -1.6]")
chk("corrfit-C04", ci(Lp["models"]["bias_global"]), "14.0 [11.4, 17.1]")
chk("corrfit-C04", ci(Lp["models"]["small_gbm"]), "11.8 [9.3, 14.6]")
chk("corrfit-C04", pp(Lp["pairs"]["small_gbm - bias_global"]), "-2.2 [-3.5, -0.6]")
chk("corrfit-C04", pp(Lp["pairs"]["frozen_recipe_refit - bias_global"]), "-0.8 [-3.0, +1.8]")
chk("corrfit-C04", ci(Lp["models"]["frozen_recipe_refit"]), "13.2 [10.8, 15.8]")

# ===================================================================================================== C05
Lq = r4["plates_only"]
add(id="corrfit-C05", doc=CR, line=6, lines=[6],
    quote=["about half of its edge over the global bias comes from them. Held-out is effectively about 3 families; scene-level CIs are too narrow for a claim about new categories. Corrections hurt categories that were already well measured (the refit worsens 9 of 27; elongated +3.7 [+0.5, +6.4])."],
    numbers=["small_gbm without GT kind / dish 14.1 vs 12.7 (+1.4 [+0.3, +2.4]); edge over global bias -2.6 -> -1.2 [-2.2, -0.2]", "effective number of held-out families 2.77 (Chicken family 44 %, Gyoza 40 %); categories 3.72", "refit worse than none in 9 of 27 categories (346 of 1246 items)", "elongated +3.7 [+0.5, +6.4] (4 categories, 47 items)",
             "split integrity (CA Q2): 0 shared categories / families / meshes / names / scenes; scene split = mesh split for 1585 of 1585 rows"],
    source_file="results/corrfit_audit/loco_pairs.md; loco.md; split.md; results/par_claims/corrfit_recompute/07_misc_checks.json",
    source_key="loco_pairs.md rows small_gbm vs small_gbm_nometa (+1.4 as nometa minus small_gbm), small_gbm_nometa vs bias_global; split.md 'Effective number of families (1 / sum of squared item shares): 2.77'; loco.md 'Categories where the arm's mean APE is higher than no correction' and elongated stratum",
    value_in_file="small_gbm - small_gbm_nometa -1.4 [-2.4, -0.3]; small_gbm_nometa - bias_global -1.2 [-2.2, -0.2]; effective families 2.77, categories 3.72; refit worse in 9 of 27 (346 items); elongated refit vs none +3.7 [+0.5, +6.4]",
    recomputed={"value": "LOCO pairs reproduce (small_gbm - nometa -1.4 [-2.4, -0.3]); effective families 2.77 / categories 3.72 recomputed from main_items.csv; 346 items in the 9 worse categories; zero shared values between splits and scene split = mesh split on 1585 of 1585 rows; all 69 elongated items are in plate scenes, the held-out ones are one mesh (Quickbread).",
                "script": S2P + "corrfit_04_loco_audit.py; " + S2P + "corrfit_07_misc_checks.py"},
    plates_only=(f"small_gbm minus small_gbm_nometa on plate rows {pp(Lq['category']['pairs']['small_gbm - small_gbm_nometa'])} (about half of the plate edge {pp(Lq['category']['pairs']['small_gbm - bias_global'])}; CI includes 0); effective held-out families on plate rows {r7['c_effective_families_plates']:.2f} (not 2.77); "
                 "refit worse than none in 9 of 27 categories (204 plate items); all 47 elongated items are plates, so +3.7 [+0.5, +6.4] is already plate-only."),
    later_fate="The label effect is re-measured in E.4 with predicted labels (about 60 %) and E.2 (label-free models only 1.1-1.3 pp better than the global bias); the confirmation plan E.8.4 therefore uses predicted labels. Nothing later contradicts it.",
    verdict="HOLDS",
    reason="Numbers reproduce; the label effect, the ~3 effective families and the 9-of-27 count all hold, also on plate rows (the plate label effect has a CI that includes 0 at N = 783).",
    proposed_banner=None)
chk("corrfit-C05", pp(Lq["category"]["pairs"]["small_gbm - small_gbm_nometa"]), "-1.0 [-2.4, +0.3]")
chk("corrfit-C05", f"{r7['c_effective_families_plates']:.2f}", "3.23")
chk("corrfit-C05", str(r4["plates_only"]["categories_worse_than_none"]["frozen_recipe_refit"]["items_in_those"]), "204")

# ===================================================================================================== C06
add(id="corrfit-C06", doc=CR, line=83, lines=[83, 84],
    quote=["what transfers is kind-dependent: held-out items of kind piece are overestimated by +33.7 % (none), elongated by +1.9 %; the correction improves piece (34.6 -> 16.4) and bulky/flat but HURTS elongated items (6.3 -> 13.5 with the TRAIN+VAL refit, d +7.1 [+4.0, +10.3])",
           "`d_hidden_frac` is first by a factor of 2.7 (0.0035)", "consistent with the surfbias budget (the error is the unseen underside, shape dependent)."],
    numbers=["piece: none 34.6 -> TRAIN+VAL refit 16.4 (signed none +33.7)", "elongated: none 6.3 -> refit 13.5, d +7.1 [+4.0, +10.3] (22 items)", "d_hidden_frac permutation importance 0.0035, 2.7 x the next feature (VAL, 6 categories)"],
    source_file="results/corrfit/extra/extra.md ('held-out by shape kind' tables); results/corrfit/fit/pooled/report.md ('Permutation importance of the full model'); results/corrfit_audit/heldout.md (By kind); split.md; loco.md",
    source_key="extra.md: 'held-out by shape kind: elongated (TRAIN+VAL refit)' rows none 6.3 [4.1, 8.8], frozen_recipe_refit 13.5 [11.4, 15.5], d 7.13 [3.98, 10.30]; piece none 34.6, refit 16.4; report.md: f_d_hidden_frac 0.0035, f_carve_raw_ml 0.0013",
    value_in_file="elongated N 22 / 22 scenes: 6.3 -> 13.5, d +7.13 [+3.98, +10.30]; piece 34.6 -> 16.4, signed none +33.7; elongated signed none +1.9; f_d_hidden_frac 0.0035 vs f_carve_raw_ml 0.0013",
    recomputed={"value": "Table values reproduce (TRAIN+VAL refit elongated 13.5, piece 16.4); the held-out elongated stratum is ONE mesh (Quickbread: 22 items, 22 scenes, true-volume CV 0.084, all on plates, 6.5 % of held-out); multi-category check: LOCO elongated refit vs none +3.7 [+0.5, +6.4] over 4 categories / 47 items.", "script": S2P + "corrfit_07_misc_checks.py; " + S2P + "corrfit_04_loco_audit.py"},
    plates_only="Same rows: all elongated items (69 in the table, 22 in held-out) are plate scenes; piece / bulky / flat were not recomputed by dish.",
    later_fate="Audit Q4 / Q6: the refit trained on labels permuted within each scene does as well (13.5 vs 14.2, -0.7 [-2.3, +0.8]), so the item-level structure it learns does not transfer across categories, which contradicts reading d_hidden_frac as transferable shape knowledge (CORRECTION_REFIT_AUDIT.md section 4); LOCO elongated +3.7 [+0.5, +6.4] is about half of +7.1. COORDINATION L345: surfbias 'HIDDEN, shape-aware: NEGATIVE'. No banner at B.3.",
    verdict="OVERSTATED",
    reason="The numbers are right, but the +7.1 [+4.0, +10.3] interval is a scene-clustered CI on 22 near-identical items of one mesh; the multi-category estimate is +3.7 [+0.5, +6.4]. 'What transfers is kind-dependent' and 'consistent with the surfbias budget' are not supported by the audit's permuted-label control, and the importance ranking is a single VAL draw of 6 categories.",
    proposed_banner="Elongated rests on one mesh (22 items); over 4 categories the refit's harm is +3.7 [+0.5, +6.4] pp. d_hidden_frac importance is a VAL-only observation and did not transfer in the audit's within-scene permutation control.")

# ===================================================================================================== C07
lcs = {(r["axis"], r["model"], r["eval"], r["n_units"]): r for r in r3["B4_learning_curves"]}


def lc(axis, model, ev, n):
    return lcs[(axis, model, ev, n)]["item_mape"]


chk("corrfit-C07", " / ".join(f1(lc("groups", "frozen_recipe_refit", "val", n)) for n in (2, 4, 8, 15, 21)), "22.6 / 13.2 / 14.2 / 12.1 / 11.0")
chk("corrfit-C07", " / ".join(f1(lc("groups", "small_gbm", "val", n)) for n in (2, 4, 8, 15, 21)), "21.0 / 13.7 / 15.5 / 11.3 / 9.7")
chk("corrfit-C07", " / ".join(f1(lc("scenes", "frozen_recipe_refit", "val", n)) for n in (30, 60, 119, 209, 298)), "10.8 / 10.7 / 10.6 / 10.9 / 11.0")
chk("corrfit-C07", " / ".join(f1(lc("groups", "frozen_recipe_refit", "val_plates", n)) for n in (2, 4, 8, 15, 21)), "22.5 / 12.5 / 13.4 / 11.3 / 10.3")
chk("corrfit-C07", " / ".join(f1(lc("groups", "small_gbm", "val_plates", n)) for n in (2, 4, 8, 15, 21)), "20.1 / 14.4 / 14.7 / 11.0 / 9.6")
chk("corrfit-C07", " / ".join(f1(lc("groups", "bias_global", "val_plates", n)) for n in (2, 4, 8, 15, 21)), "12.9 / 11.9 / 11.8 / 11.8 / 11.6")
sd = {n: lcs[("groups", "frozen_recipe_refit", "val", n)]["item_mape_sd"] for n in (2, 4, 8, 15)}
add(id="corrfit-C07", doc=CR, line=87, lines=[87, 88],
    quote=["Number of training SCENES (fixed 21 categories): flat.", "More renders of the same meshes do not help beyond about 100 scenes.", "Number of training CATEGORIES (meshes): steep and not saturated.",
           "Gains are driven by category diversity. The poolwide track (more MetaFood3D meshes) is where further generation pays; more scenes per mesh is not."],
    numbers=["scenes (30 / 60 / 119 / 209 / 298): refit 10.8 / 10.7 / 10.6 / 10.9 / 11.0, small_gbm 10.6 / 10.2 / 9.7 / 9.7 / 9.7, global bias 12.6 -> 12.3", "categories (2 / 4 / 8 / 15 / 21): refit 22.6 / 13.2 / 14.2 / 12.1 / 11.0, small_gbm 21.0 / 13.7 / 15.5 / 11.3 / 9.7, global bias 13.6 -> 12.3",
             "mean per-item APE on VAL (6 categories), 5 random subsets per point"],
    source_file="results/corrfit/fit/pooled/report.md; results/corrfit/fit/pooled/results.json",
    source_key="report.md section 'Learning curves (mean per-item APE % on VAL, mean over repeats)' rows axis scenes / groups; results.json: learning_curve[]",
    value_in_file="all 30 cells equal the quoted figures; item_mape_sd (groups, refit) 9.4 / 2.5 / 5.2 / 2.8 for 2 / 4 / 8 / 15 categories; 21 categories and 298 scenes have no repeats (sd nan)",
    recomputed={"value": "corrfit_fit.learning_curve with the committed seeds reproduces every cell exactly (scenes and groups axes, 3 models, VAL).", "script": S2P + "corrfit_03_trainfit_platesonly.py"},
    plates_only="Curves re-scored on the 227 VAL plate items (models still trained on all rows): categories refit 22.5 / 12.5 / 13.4 / 11.3 / 10.3, small_gbm 20.1 / 14.4 / 14.7 / 11.0 / 9.6, global bias 12.9 / 11.9 / 11.8 / 11.8 / 11.6; scenes flat; same shape, including the non-monotone step at 8 categories. Source: 03_trainfit_platesonly.json (B4_learning_curves, eval val_plates).",
    later_fate="heat H6 (COORDINATION L513): 'limit is categories, not scenes (agrees with corrfit)' supports the scene half. The category half has not been tested by later work (the widened-pool nightgen2 / CONFIRM data exist; any result is sealed, not audited). Audit: with 26 training categories the refit is no better than a global bias (C04).",
    verdict="OVERSTATED",
    reason=f"The scene half holds (flat already at 30 scenes). The category half rests on VAL only (6 categories), 5 random subsets with sd up to {sd[2]:.1f} pp (2 categories) and {sd[8]:.1f} (8 categories), is non-monotone (4 -> 8 categories gets worse for both models) and its full-data point has no repeat; 'steep and not saturated' and 'driven by category diversity' are suggestions, and leave-one-category-out shows no clear gain from 26 categories over a global bias.",
    proposed_banner="Scenes: flat from 30 scenes. Categories: descriptive, VAL only (6 categories), noisy and non-monotone; not evidence that more meshes close the gap to the global bias.")

# ===================================================================================================== C08
b5d, b5t = r3["B5_segbench"]["DEV40"], r3["B5_segbench"]["TEST29"]
add(id="corrfit-C08", doc=CR, line=95, lines=[95, 96],
    quote=["| DEV-40 | 121 / 40 | 24.3 [18.8, 30.3] | 16.9 [13.1, 21.6], d -7.4 [-10.9, -3.9] | 13.7 [10.0, 18.4], d -10.6 [-14.6, -7.0] | 20.5 [15.3, 26.7], d -3.8 [-7.8, -0.3] |",
           "| TEST-29 (scored once: selected, none, frozen_old only) | 101 / 29 | 20.2 [15.3, 26.0] | 13.7 [10.8, 17.9], d -6.5 [-10.7, -2.4] | not scored | 14.9 [12.0, 18.0], d -5.3 [-9.0, -1.7] |"],
    numbers=["DEV-40 (121 items / 40 scenes): none 24.3, small_gbm 16.9 (d -7.4 [-10.9, -3.9]), refit 13.7 (d -10.6), frozen_old 20.5 (d -3.8 [-7.8, -0.3])", "TEST-29 (101 items / 29 scenes): none 20.2, small_gbm 13.7 (d -6.5 [-10.7, -2.4]), frozen_old 14.9 (d -5.3 [-9.0, -1.7])"],
    source_file="results/corrfit/cond/cond_pooled.md; results/corrfit/cond/cond_pooled.json",
    source_key="cond_pooled.md sections '### ext: DEV40' and '### ext_test: TEST29'; cond_pooled.json: ext, ext_test",
    value_in_file="DEV40: none 24.3 [18.8, 30.3]; small_gbm 16.9 [13.1, 21.6] d -7.37 [-10.92, -3.89]; refit 13.7 d -10.59; frozen_old 20.5 [15.3, 26.7] d -3.78 [-7.76, -0.29]. TEST29: none 20.2 [15.3, 26.0]; small_gbm 13.7 d -6.47 [-10.68, -2.37]; frozen_old 14.9 [12.0, 18.0] d -5.32 [-9.01, -1.72]",
    recomputed={"value": "Refit on TRAIN and scoring the committed DEV-40 / TEST-29 feature rows reproduces every cell; membership of the items in nightgen categories: DEV-40 64 TRAIN / 21 VAL / 36 held-out of 121, TEST-29 48 / 29 / 24 of 101.", "script": S2P + "corrfit_03_trainfit_platesonly.py; " + S2P + "corrfit_07_misc_checks.py"},
    plates_only=(f"DEV-40 plate rows (N = 66 items / 21 scenes): none {ci(b5d['plate']['models']['none'])}; small_gbm {f1(b5d['plate']['models']['small_gbm']['mean'])}, d {pp(b5d['plate']['pairs']['small_gbm - none'])}; refit {f1(b5d['plate']['models']['frozen_recipe_refit']['mean'])}, d {pp(b5d['plate']['pairs']['frozen_recipe_refit - none'])}; frozen_old {f1(b5d['plate']['models']['frozen_old']['mean'])}, d {pp(b5d['plate']['pairs']['frozen_old - none'])}. "
                 f"TEST-29 plate rows (N = 57 / 15 scenes): none {ci(b5t['plate']['models']['none'])}; small_gbm {f1(b5t['plate']['models']['small_gbm']['mean'])}, d {pp(b5t['plate']['pairs']['small_gbm - none'])}; refit {f1(b5t['plate']['models']['frozen_recipe_refit']['mean'])}, d {pp(b5t['plate']['pairs']['frozen_recipe_refit - none'])}; frozen_old {f1(b5t['plate']['models']['frozen_old']['mean'])}, d {pp(b5t['plate']['pairs']['frozen_old - none'])} "
                 f"(bowls carry the TEST-29 gain: small_gbm {pp(b5t['bowl']['pairs']['small_gbm - none'])} on 44 items)."),
    later_fate="Audit Q2: DEV-40 uses the nightgen meshes (every asset was also used to tune the pipeline constants), so neither row is an unseen-category test; TEST-29 had already been scored by cropname, heat, dishfit and name3d (docs/NAME_3D.md line 11); GT masks and oracle names only. heat H6-I, a nightgen-trained instance correction, on the same 29 TEST scenes with SAM masks: -0.5 [-4.2, +4.5] per name (COORDINATION L513, HEATMAP_CONSENSUS.md).",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Every cell reproduces. On plate rows only, TEST-29 shows no gain whose CI excludes 0 (small_gbm -3.2 [-7.9, +1.5], frozen_old -2.6 [-6.6, +1.5]) and DEV-40 shows none for frozen_old (-1.3 [-5.7, +3.2]); the mixed gains are carried by bowls. Both sets share meshes with the training categories and TEST-29 was used before.",
    proposed_banner="GT masks and oracle names; neither set is an unseen-category test. On plate rows only, TEST-29 (57 items) shows no gain with a CI excluding 0 (small_gbm -3.2 [-7.9, +1.5], frozen_old -2.6 [-6.6, +1.5]); DEV-40 plates: small_gbm -7.2 [-10.5, -3.8], frozen_old -1.3 [-5.7, +3.2].")
chk("corrfit-C08", ci(b5d["plate"]["models"]["none"]), "19.7 [14.3, 24.9]")
chk("corrfit-C08", pp(b5d["plate"]["pairs"]["small_gbm - none"]), "-7.2 [-10.5, -3.8]")
chk("corrfit-C08", pp(b5d["plate"]["pairs"]["frozen_old - none"]), "-1.3 [-5.7, +3.2]")
chk("corrfit-C08", ci(b5t["plate"]["models"]["none"]), "14.1 [9.5, 18.9]")
chk("corrfit-C08", pp(b5t["plate"]["pairs"]["small_gbm - none"]), "-3.2 [-7.9, +1.5]")
chk("corrfit-C08", pp(b5t["plate"]["pairs"]["frozen_old - none"]), "-2.6 [-6.6, +1.5]")
chk("corrfit-C08", pp(b5t["bowl"]["pairs"]["small_gbm - none"]), "-10.7 [-17.8, -4.4]")

# ===================================================================================================== C09
d25, d25p, d40p, oth = r10["DEV25 (first 25 scenes) | all"], r10["DEV25 (first 25 scenes) | plate"], r10["DEV40 | plate"], r10["other 15 DEV scenes | all"]
add(id="corrfit-C09", doc=CR, line=99, lines=[99],
    quote=["with SAM masks on 25 DEV scenes (78 matched items) the median per-item APE goes 14.8 -> 17.9 (hurts, as published); with GT masks on the 40 DEV scenes (121 items) it goes 16.6 -> 13.4 (helps; mean 24.3 -> 20.4). The harm is specific to the SAM-mask lift features, not to the plated domain as such."],
    numbers=["SAM masks, 25 DEV scenes / 78 matched items: median 14.8 -> 17.9 (mean 22.9 -> 22.0)", "GT masks, 40 DEV scenes / 121 items: median 16.6 -> 13.4, mean 24.3 -> 20.4", "B.8.1: 'with SAM masks it hurts (14.8 -> 17.9 median on DEV-25)'"],
    source_file="results/corrfit/frozen_check.txt",
    source_key="lines 3-5 and 8-9: 'gt masks: scenes 40 matched items 121 median APE raw 16.6 corr 13.4 | mean raw 24.3 corr 20.4'; 'sam masks: scenes 25 matched items 78 median APE raw 14.8 corr 17.9 | mean raw 22.9 corr 22.0'",
    value_in_file="as quoted; the same file gives the SAM-mask mean 22.9 -> 22.0 (it improves), which the text omits; line 2: geometric volumes match the stored run (mean / max relative difference 3.8e-15 / 3.8e-14, doc B.1 '4e-14') and the stack reproduces the stored corrected volume (median 1e-15, one of 121 items differs by 0.91, the gating item)",
    recomputed={"value": (f"The shipped stack applied to the committed GT-mask rows reproduces DEV-40 (median 16.6 -> 13.4, mean 24.3 -> 20.5). On the SAME 25 scenes as the SAM-mask figure (DEV-25 = first 25 scenes of the list, results/gsr/dev25; 78 items agree): "
                           f"median {d25['none']['median']:.1f} -> {d25['frozen_old']['median']:.1f} (d {pp(d25['delta'], 'median')}), mean {d25['none']['mean']:.1f} -> {d25['frozen_old']['mean']:.1f} (d {pp(d25['delta'])}); the GT-mask gain comes from the other 15 scenes (43 items): mean {oth['none']['mean']:.1f} -> {oth['frozen_old']['mean']:.1f} (d {pp(oth['delta'])})."),
                "script": S2P + "corrfit_10_frozen_dev25_gtmask.py"},
    plates_only=(f"GT-mask DEV-40 plate rows (N = 66 / 21 scenes): mean {d40p['none']['mean']:.1f} -> {d40p['frozen_old']['mean']:.1f}, d {pp(d40p['delta'])}, median {d40p['none']['median']:.1f} -> {d40p['frozen_old']['median']:.1f}; DEV-25 plate rows (N = 43 / 13 scenes): {d25p['none']['mean']:.1f} -> {d25p['frozen_old']['mean']:.1f}, d {pp(d25p['delta'])}. "
                 "SAM-mask plate-only: not computable (the stored volseg run JSONs are cluster-only; frozen_check.txt aggregates)."),
    later_fate="FARFIX re-read the stored runs independently and reproduced 16.6 -> 13.4 and 14.8 -> 17.9 (COORDINATION L777 item 4), so the two figures themselves stand. docs/FROZEN_CONFIG.md sec 9: learned correction OFF in every arm; docs/REAL_CHECK.md T2: with the correction ON all four real volumes are 21-31 % low. Stage order (docs/REAL_MASKS.md sec 5): by the code of pipeline/eval/volseg_run.py lines 163-167 (run_one) the SAM arm calls run_meal.run(segment=True, sam_replay=...), the live order, while the GT arm passes masks_dir without segment (masks first), so the two arms of frozen_check.txt also differ in stage order, not only in the masks.",
    verdict="OVERSTATED",
    reason="The two figures are on different scene sets (25 vs 40). On the 25 scenes of the SAM-mask figure the same stack with GT masks does not help either (median 14.9 -> 15.6; mean -1.4 [-6.4, +2.8]); the GT-mask gain comes from the other 15 scenes. 'Specific to the SAM-mask lift features' has no same-scene paired test (and the SAM and GT arms also differ in stage order), the 78-item SAM figure has no CI and its mean improves (22.9 -> 22.0). 'Do not ship' stands for other reasons (C11, REAL_CHECK).",
    proposed_banner="The SAM-mask (25 scenes) and GT-mask (40 scenes) figures use different scenes; on the same 25 scenes the frozen stack with GT masks gives median 14.9 -> 15.6 (no gain), so the harm cannot be pinned on the SAM masks.")
chk("corrfit-C09", pp(d25["delta"], "median"), "+0.7 [-5.5, +6.1]")
chk("corrfit-C09", pp(d25["delta"]), "-1.4 [-6.4, +2.8]")
chk("corrfit-C09", pp(oth["delta"]), "-8.0 [-13.5, -2.4]")
chk("corrfit-C09", pp(d40p["delta"]), "-1.3 [-5.7, +3.2]")
chk("corrfit-C09", pp(d25p["delta"]), "+0.3 [-5.4, +5.9]")
chk("corrfit-C09", f"{d25['none']['median']:.1f} -> {d25['frozen_old']['median']:.1f}", "14.9 -> 15.6")

# ===================================================================================================== C10
c6 = r3["B6_conditions"]
cp = {t: c6[t]["plate"]["pairs"] for t in ("B", "a_p70", "NP", "NP+a_p70")}
add(id="corrfit-C10", doc=CR, line=111, lines=[111, 120],
    quote=["The recipe refit is the only model that stays non-harmful in all four conditions. This reproduces the ladder study's observation.", "only the recipe refit survives the geometry fixes."],
    numbers=["B.6 table, d vs none on held-out v1 rows (223 items / 82 scenes): NP: bias_global -2.5 [-4.2, -0.8], two_param -2.0 [-3.3, -0.7], bias_kind -0.9 [-2.5, +0.6], small_gbm +1.4 [-0.6, +3.2], refit -2.9 [-5.0, -0.9], frozen_old +0.1 [-2.2, +2.3]",
             "NP + a_p70: bias_global -1.4 [-2.9, +0.1], two_param -1.1 [-2.3, +0.1], bias_kind +0.1 [-1.2, +1.5], small_gbm +3.3 [+1.7, +4.9], refit -1.3 [-3.0, +0.4], frozen_old +2.6 [+0.5, +4.6]"],
    source_file="results/corrfit/cond/cond_pooled.md; cond_pooled.json",
    source_key="cond_pooled.md sections '### cond: NP' and '### cond: NPap70', rows bias_global, bias_kind, two_param, frozen_recipe_refit, column item_mape 'd'; cond_pooled.json: cond",
    value_in_file="NPap70 item_mape d: bias_global -1.40 [-2.91, +0.15]; bias_kind +0.12 [-1.22, +1.52]; two_param -1.12 [-2.32, +0.11]; small_gbm +3.27 [+1.73, +4.86]; refit -1.27 [-2.96, +0.37]; frozen_old +2.57 [+0.50, +4.58]. No arm other than small_gbm and frozen_old has a CI entirely above 0 (harmful) in any condition",
    recomputed={"value": "All 4 conditions x 7 models of the table reproduce (TRAIN fit applied unchanged to the committed condition rows).", "script": S2P + "corrfit_03_trainfit_platesonly.py"},
    plates_only=(f"held-out v1 plate rows (N = 132 items / {c6['B']['plate']['n_clusters']} scenes; a_p70 changes plate volumes by a median 0.08 %): NP: small_gbm {pp(cp['NP']['small_gbm - none'])}, frozen_old {pp(cp['NP']['frozen_old - none'])}, refit {pp(cp['NP']['frozen_recipe_refit - none'])}, bias_global {pp(cp['NP']['bias_global - none'])}, two_param {pp(cp['NP']['two_param - none'])}, bias_kind {pp(cp['NP']['bias_kind - none'])}; "
                 f"NP + a_p70: small_gbm {pp(cp['NP+a_p70']['small_gbm - none'])}, frozen_old {pp(cp['NP+a_p70']['frozen_old - none'])}, refit {pp(cp['NP+a_p70']['frozen_recipe_refit - none'])}, bias_global {pp(cp['NP+a_p70']['bias_global - none'])}, two_param {pp(cp['NP+a_p70']['two_param - none'])}, bias_kind {pp(cp['NP+a_p70']['bias_kind - none'])}. The refit is not the only non-harmful model on plates either."),
    later_fate="Superseded inside the document: E.7 (line 229) says 'the earlier held-out reading of the old refit at NP + a_p70 (-1.3 [-3.0, +0.4], section B.6) was one draw of 9 categories; on VAL the same model is harmful (+2.40)' (+2.40 [+1.38, +3.44] in study_cond.md). The audit fixed only the two_param median sentence (c06be3f5); B.6 and B.8 point 3 carry no banner (the box names B.2 and B.8). The GT-pose bug of COORDINATION L398-404 does not touch corrfit (nightgen scans are full 24-view scans).",
    verdict="WRONG",
    reason="In the document's own table bias_global, two_param and bias_kind never have a CI above 0 in any of the four conditions (NP + a_p70: -1.4 [-2.9, +0.1], -1.1 [-2.3, +0.1], +0.1 [-1.2, +1.5]) and the refit itself reaches +0.4 there, so it is neither the only non-harmful model nor clearly non-harmful; on VAL scenes (E.7) it is harmful. The table's numbers reproduce, and 'small_gbm and frozen_old turn harmful' is right.",
    proposed_banner="Superseded by E.7: the refit is not the only non-harmful model (global bias, two_param and bias_kind are equally non-harmful in this table) and on VAL scenes it is harmful at NP + a_p70 (+2.40 [+1.38, +3.44]); the refit headline is withdrawn.")
chk("corrfit-C10", pp(cp["NP"]["small_gbm - none"]), "+3.5 [+1.3, +5.6]")
chk("corrfit-C10", pp(cp["NP"]["frozen_old - none"]), "+2.9 [+0.4, +5.3]")
chk("corrfit-C10", pp(cp["NP"]["frozen_recipe_refit - none"]), "-0.7 [-3.1, +1.7]")
chk("corrfit-C10", pp(cp["NP"]["bias_global - none"]), "-0.9 [-2.9, +1.2]")
chk("corrfit-C10", pp(cp["NP"]["two_param - none"]), "+0.4 [-1.2, +1.9]")
chk("corrfit-C10", pp(cp["NP"]["bias_kind - none"]), "+0.5 [-1.3, +2.4]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["small_gbm - none"]), "+3.7 [+1.6, +5.7]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["frozen_old - none"]), "+3.3 [+0.8, +5.8]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["frozen_recipe_refit - none"]), "-0.6 [-3.0, +1.7]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["bias_global - none"]), "-0.8 [-2.8, +1.4]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["two_param - none"]), "+0.6 [-1.1, +2.4]")
chk("corrfit-C10", pp(cp["NP+a_p70"]["bias_kind - none"]), "+0.5 [-1.3, +2.4]")
chk("corrfit-C10", pp(c6["NP+a_p70"]["all"]["pairs"]["bias_global - none"]), "-1.4 [-2.9, +0.1]")
chk("corrfit-C10", pp(c6["NP+a_p70"]["all"]["pairs"]["two_param - none"]), "-1.1 [-2.3, +0.1]")
chk("corrfit-C10", pp(c6["NP+a_p70"]["all"]["pairs"]["bias_kind - none"]), "+0.1 [-1.2, +1.5]")

# ===================================================================================================== C11
add(id="corrfit-C11", doc=CR, line=119, lines=[119],
    quote=["(WITHDRAWN in part by the audit; see the box at the top.) Adopt an in-domain correction instead of \"none\": the pre-registered, quotable result is small_gbm / global bias 17.2 vs 24.7 on held-out (B.2)."],
    numbers=["small_gbm / global bias 17.2 vs none 24.7 (held-out)"],
    source_file="results/corrfit/fit/pooled/results.json; results/corrfit_audit/heldout.md",
    source_key="as C02",
    value_in_file="small_gbm 17.2, bias_global 17.24, none 24.68 (held-out, TRAIN fit)",
    recomputed={"value": "numbers as C02; the recommendation is a decision, not a number", "script": S2P + "corrfit_03_trainfit_platesonly.py"},
    plates_only="plate rows: global bias 18.2, small_gbm 16.8, none 26.3 (see C02).",
    later_fate="Superseded in the same document: E.8.1 (refit and small_gbm not worth shipping over a global bias) and F.5.3 ('do NOT ship ... the global bias or small_gbm on simulated evidence alone'); on the real scans the global bias (volume x 0.909) is -6.9 % signed, 8.3 % median abs against stock 1.8 % (F.3); COORDINATION L560 'Do not ship a volume-lowering policy on simulated evidence'; docs/FROZEN_CONFIG.md sec 9: learned correction OFF in every arm.",
    verdict="SUPERSEDED",
    reason="The recommendation to adopt an in-domain correction (global bias or small_gbm) was replaced by do-not-ship in E.8.1, F.5.3 and the frozen configuration; the global bias also harms at NP (E.7) and on the real cells. The audit already struck the refit part.",
    proposed_banner="Superseded: no learned or fitted correction is adopted (E.8.1, F.5.3; the frozen configuration keeps the correction OFF).")

# ===================================================================================================== C12
g0, s0 = r6["arms"]["gt"], r6["arms"]["sam"]
add(id="corrfit-C12", doc=CR, line=133, lines=[130, 131, 133],
    quote=["| GT masks | -0.10 [-1.86, +1.76] | +0.07 [-1.71, +1.92] | -1.68 [-3.51, +0.26] | fail |", "| SAM masks | -1.41 [-4.61, +1.39] | -1.53 [-4.22, +1.12] | -2.19 [-6.05, +1.24] | fail (CI includes 0) |", "**Stage A is null by the pre-declared rule: no GPU job, Stage B not run.**"],
    numbers=["paired delta of mean per-item APE, refit with all 12 SAM 3D columns minus without, repeats 0 / 1 / 2: GT arm -0.10 [-1.86, +1.76] / +0.07 / -1.68; SAM arm -1.41 [-4.61, +1.39] / -1.53 / -2.19", "N: GT arm 513 items, SAM arm 484 items, 167 scenes; SAM 3D volume present for 99.4 % / 97.3 %",
             "secondary small_gbm: GT -12.0 [-23.7, -0.7], SAM -5.8 [-10.1, -1.7] on a poor base (mean 69.9 / 53.3 vs refit 31.0 / 41.1)"],
    source_file="results/corrfit/s3d/s3d.md; results/corrfit/s3d/s3d.json",
    source_key="s3d.json: arms.{gt,sam}.repeats.{0,1,2}.paired_vs_base['frozen_recipe_refit|all'].item_mape; decision.{gt,sam}; join.{gt,sam}.{n_items,sam3d_coverage}; s3d.md 'Paired delta' tables",
    value_in_file="decision.gt: repeat0_delta -0.101, CI [-1.861, 1.761], pass false; decision.sam: -1.409, [-4.607, 1.390], pass false; stage_b false; join n_items 513 / 484 (features rows 517 / 660 before the target > 1 mL filter), coverage 0.994 / 0.973, s0_vs_geom_rel_diff median 0 and p95 0 (doc B.1)",
    recomputed={"value": "Scene-grouped 5-fold x 3 repeats with the study's folds reproduce all six paired deltas and CIs exactly; the pre-declared rule fails in both arms.", "script": S2P + "corrfit_06_sam3d_stageA.py"},
    plates_only=(f"plate rows only (GT arm {g0['dish_counts']['plate']['items']} items / {g0['dish_counts']['plate']['scenes']} scenes, SAM arm {s0['dish_counts']['plate']['items']} / {s0['dish_counts']['plate']['scenes']}), delta all columns minus base, repeats 0 / 1 / 2: "
                 f"GT {pp(dict(mean=g0['repeats']['0']['plate']['delta_mean'], mean_ci=g0['repeats']['0']['plate']['delta_mean_ci']), d=2)} / {pp(dict(mean=g0['repeats']['1']['plate']['delta_mean'], mean_ci=g0['repeats']['1']['plate']['delta_mean_ci']), d=2)} / {pp(dict(mean=g0['repeats']['2']['plate']['delta_mean'], mean_ci=g0['repeats']['2']['plate']['delta_mean_ci']), d=2)}; "
                 f"SAM {pp(dict(mean=s0['repeats']['0']['plate']['delta_mean'], mean_ci=s0['repeats']['0']['plate']['delta_mean_ci']), d=2)} / {pp(dict(mean=s0['repeats']['1']['plate']['delta_mean'], mean_ci=s0['repeats']['1']['plate']['delta_mean_ci']), d=2)} / {pp(dict(mean=s0['repeats']['2']['plate']['delta_mean'], mean_ci=s0['repeats']['2']['plate']['delta_mean_ci']), d=2)}. "
                 "Rule not met in either arm (the committed s3d.md strata show the same repeat-0 plate numbers)."),
    later_fate="heat H6-I did not run its SAM 3D columns because of this result (COORDINATION L514; docs/HEATMAP_CONSENSUS.md); docs/FROZEN_CONFIG.md sec 9 and docs/SPLAT_FUSION.md cite it as null. Nothing contradicts it.",
    verdict="HOLDS",
    reason="Pre-registered rule, exact reproduction, and the null holds on plate rows (the one SAM-arm plate repeat whose CI excludes 0, -2.81, is not the pre-declared repeat 0 and the GT arm shows nothing). Scope limits that stay: old sam3_lora scenes whose pool trained the frozen stack, not nightgen or the plated benchmark; the refit base mean APE is 31-41 % there.",
    proposed_banner=None)
chk("corrfit-C12", pp(dict(mean=g0["repeats"]["0"]["plate"]["delta_mean"], mean_ci=g0["repeats"]["0"]["plate"]["delta_mean_ci"]), d=2), "+0.91 [-1.03, +2.99]")
chk("corrfit-C12", pp(dict(mean=s0["repeats"]["1"]["plate"]["delta_mean"], mean_ci=s0["repeats"]["1"]["plate"]["delta_mean_ci"]), d=2), "-2.81 [-5.56, -0.31]")
chk("corrfit-C12", pp(dict(mean=s0["repeats"]["0"]["plate"]["delta_mean"], mean_ci=s0["repeats"]["0"]["plate"]["delta_mean_ci"]), d=2), "-1.22 [-4.99, +2.01]")
chk("corrfit-C12", f"GT arm {g0['dish_counts']['plate']['items']} items / {g0['dish_counts']['plate']['scenes']} scenes", "GT arm 325 items / 100 scenes")
chk("corrfit-C12", f"SAM arm {s0['dish_counts']['plate']['items']} / {s0['dish_counts']['plate']['scenes']}", "SAM arm 311 / 100")

# ===================================================================================================== C13
e1, e1p, e1d, e1dp = r1["E1_nightgen_trainval"]["all_dishes"]["all"], r1["E1_nightgen_trainval"]["plates_only"]["all"], r1["E1_dev40"]["all_dishes"]["all"], r1["E1_dev40"]["plates_only"]["all"]
d3 = r1["D3_dev40_verification"]


def est(e, k):
    return f"{e[k]['signed_mean']:+.1f} / {e[k]['mean_ape']:.1f}"


add(id="corrfit-C13", doc=CR, line=187, lines=[187],
    quote=["Nightgen TRAIN+VAL, mean signed % / mean APE %: stock +13.6 / 18.9, forced carve +18.3 / 20.7, plane closing +0.1 / 13.9 (medians 13.5 / 15.0 / 10.8).", "DEV-40: stock +13.3 / 24.3, carve +21.7 / 27.4, plane -1.3 / 16.7. On both data sets the plane-closing volume is the least biased estimator and the stock gate sends most items to the more biased one."],
    numbers=["nightgen TRAIN+VAL (1246 items / 425 scenes): stock +13.6 / 18.9, carve +18.3 / 20.7, plane +0.1 / 13.9; medians 13.5 / 15.0 / 10.8", "carve path 1040 items (83 %): stock = carve +17.3 / 19.9, plane +1.2 / 14.0; plane path 206 items: stock = plane -5.3 / 13.5, carve +23.3 / 24.5", "DEV-40 (121 items): stock +13.3 / 24.3, carve +21.7 / 27.4, plane -1.3 / 16.7",
             "D.3 verification: forced carve = stock on 83 gate-on items, plane capture = stock on 38 gate-off items, max relative difference 0.0; gate-off sigma 12.6-16.1 mm",
             "D.3 means on DEV-40: gate-on items stock = carve +24.8 / 26.0, plane +3.5 / 15.0; gate-off items stock = plane -11.8 / 20.5, carve +14.9 / 30.5 (section D's motivation line 138 quotes the surfbias MEDIANS of the same split, +18.8 / 18.8 and -8.4 / 14.1, without saying so)"],
    source_file="results/corrfit_dual/estimators_nightgen_trainval.md; estimators_dev40.md; dual_dev_report.json; dual_gt_items.csv; dual_dev_items.csv",
    source_key="estimators_*.md table rows 'all', 'stock path = carve', 'stock path = plane closing'; dual_dev_report.json: verify.gate_on_carve_vs_stock / gate_off_plane_vs_stock .max_rel; dual_dev_scenes.csv gate_sigma_mm",
    value_in_file="nightgen: +13.6 / 18.9, +18.3 / 20.7, +0.1 / 13.9, medians 13.5 / 15.0 / 10.8; DEV-40: +13.3 / 24.3, +21.7 / 27.4, -1.3 / 16.7; verify n 83 and 38, max_rel 0.0",
    recomputed={"value": "All table cells recomputed from the per-item volumes (also the 83 % carve share, 66 plane-path scenes, 83 / 38 items and 28 / 12 scenes of DEV-40, max relative differences 0.0, gate-off sigma 12.6-16.1 mm for one reason string, tau grid of F.2).", "script": S2P + "corrfit_01_counts_estimators.py"},
    plates_only=(f"nightgen TRAIN+VAL plate rows (783 items / 217 scenes): stock {est(e1p, 'stock')}, carve {est(e1p, 'carve')}, plane {est(e1p, 'plane')} (medians {e1p['stock']['median_ape']:.1f} / {e1p['carve']['median_ape']:.1f} / {e1p['plane']['median_ape']:.1f}); 82 % of plate items on the carve path. "
                 f"DEV-40 plate rows (66 items / 21 scenes): stock {est(e1dp, 'stock')}, carve {est(e1dp, 'carve')}, plane {est(e1dp, 'plane')}."),
    later_fate="Simulation only. docs/MADIMA23.md 7.3(a) (COORDINATION L771, L787-788): the underside correction that makes plane closing 'better' in simulation is not validated by real GT meshes (hidden / undercut share +3 %, IQR -3.5 to +8.2, against +5 to +10 % in simulation) and plane closing is worse than the visible envelope on real single views; on the two real scans stock beats plane closing (F.3). The surfbias plane-path scoring bug of COORDINATION L800-803 (plane rows scored on the corrected volume when a correction is ON) does not touch corrfit: checked in the code, neither corrfit_run nor corrfit_dual_run calls surfbias_run.score_scene, and the correction is OFF. Stage order: GT-mask rows are masks-first (see C02), so the absolute biases here are not those of the shipped live path (REAL_MASKS sec 5).",
    verdict="HOLDS",
    reason="Descriptive and exact, including the bit-for-bit verification and the single gate-off reason; it also holds on plate rows (plane -1.2 / 12.0 against stock +13.3 / 17.7). It is a statement about the simulator. Mean and median figures of the same split sit side by side in D and D.3 / E.1 (e.g. +18.8 median vs +24.8 mean for the carve path); quote them with their statistic.",
    proposed_banner="Simulation only (nightgen, DEV-40 renders): not supported by real meshes (MADIMA23 7.3a) or by the two real scans (F.3).")
chk("corrfit-C13", est(e1, "stock"), "+13.6 / 18.9")
chk("corrfit-C13", est(e1, "carve"), "+18.3 / 20.7")
chk("corrfit-C13", est(e1, "plane"), "+0.1 / 13.9")
chk("corrfit-C13", est(e1d, "stock"), "+13.3 / 24.3")
dvp = r1["E1_dev40"]["all_dishes"]
chk("corrfit-C13", f"gate-on items stock = carve {est(dvp['stock_path_carve'], 'stock')}, plane {est(dvp['stock_path_carve'], 'plane')}; gate-off items stock = plane {est(dvp['stock_path_plane'], 'stock')}, carve {est(dvp['stock_path_plane'], 'carve')}",
    "gate-on items stock = carve +24.8 / 26.0, plane +3.5 / 15.0; gate-off items stock = plane -11.8 / 20.5, carve +14.9 / 30.5")
chk("corrfit-C13", est(e1d, "plane"), "-1.3 / 16.7")
chk("corrfit-C13", est(e1p, "stock"), "+13.3 / 17.7")
chk("corrfit-C13", est(e1p, "carve"), "+18.3 / 19.7")
chk("corrfit-C13", est(e1p, "plane"), "-1.2 / 12.0")
chk("corrfit-C13", est(e1dp, "stock"), "+13.6 / 19.7")
chk("corrfit-C13", est(e1dp, "carve"), "+22.0 / 23.2")
chk("corrfit-C13", est(e1dp, "plane"), "-1.8 / 12.4")
chk("corrfit-C13", f"{e1p['stock']['median_ape']:.1f} / {e1p['carve']['median_ape']:.1f} / {e1p['plane']['median_ape']:.1f}", "13.4 / 14.7 / 10.3")

# ===================================================================================================== C14
A_, P_ = r2["all_rows"], r2["plates_only"]
add(id="corrfit-C14", doc=CR, line=207, lines=[207, 208],
    quote=["### E.3 H_dual (section D.2 rule): NOT supported",
           "No family passes the full rule, because no dual model beats the global bias with a family CI that excludes 0 (blend -1.12 [-2.25, +0.05], refit_dual -1.57 [-3.39, +0.64], small_gbm_dual -1.12 [-2.23, +0.05])"],
    numbers=["LOFO, 26 families, 1246 items: dual minus stock-only mean APE: blend -1.26 [-1.86, -0.52], refit -0.44 [-0.91, -0.01], small_gbm (predicted labels) -0.04 [-0.43, +0.38]", "dual models vs global bias: blend -1.12 [-2.25, +0.05], refit_dual -1.57 [-3.39, +0.64], small_gbm_dual -1.12 [-2.23, +0.05]; vs plane_bias: -0.32 [-1.80, +1.09], -0.77 [-3.39, +1.97], -0.32 [-2.12, +1.26]",
             "E.2 table: none 18.9, global bias 15.3, plane_only 13.9, small_gbm GT / predicted / no labels 12.7 / 14.2 / 14.0, refit 14.2, blend_dual 14.2, refit_dual 13.7 (mean); medians 13.5, 11.2, 10.8, 9.4 / 11.3 / 10.9, 12.0, 10.9, 11.7"],
    source_file="results/corrfit_dual/study/study.md; study.json; lofo_oof_gt.csv",
    source_key="study.md '### Primary: LOFO over TRAIN+VAL' table and '### Paired comparisons' rows; study.json: lofo_gt.models.<model>, lofo_gt.pairs['a - b']",
    value_in_file="pairs: 'blend_dual - blend_stock' -1.26 [-1.86, -0.52]; 'refit_dual - refit' -0.44 [-0.91, -0.01]; 'small_gbm_dual:pred - small_gbm:pred' -0.04 [-0.43, +0.38]; model rows vs bias_global as quoted",
    recomputed={"value": "The family-clustered bootstrap of the committed out-of-fold corrections reproduces 28 models and 78 pairs of study.json to 3e-14 (none 18.9 [13.9, 24.4], bias_global 15.3, small_gbm:gt 12.7 [9.6, 16.0], refit 14.2, blend_dual 14.2, refit_dual 13.7 ...); the share of families worse than none (19 / 27 / 38 / 31 / 27 / 35 %) also reproduces.", "script": S2P + "corrfit_02_lofo_E.py"},
    plates_only=(f"plate rows (N = 783 items, 26 families): dual minus stock-only: blend {pp(P_['pairs']['blend_dual - blend_stock'], d=2)}, refit {pp(P_['pairs']['refit_dual - refit'], d=2)}, small_gbm_dual:pred {pp(P_['pairs']['small_gbm_dual:pred - small_gbm:pred'], d=2)}; "
                 f"vs global bias: blend_dual {pp(P_['pairs']['blend_dual - bias_global'], d=2)}, small_gbm_dual:pred {pp(P_['pairs']['small_gbm_dual:pred - bias_global'], d=2)}, refit_dual {pp(P_['pairs']['refit_dual - bias_global'], d=2)}; none beats plane_bias. H_dual not supported on plates either."),
    later_fate="Repeated in COORDINATION L472 ('H_dual NOT SUPPORTED'); nothing later contradicts it; the dual correction was not adopted (frozen configuration: learned correction OFF).",
    verdict="HOLDS",
    reason="Pre-registered rule applied as declared and reproduced exactly; not supported with or without bowls. The two dual-minus-stock-only gains that exclude 0 (blend, refit) are against weak comparators and are not gains over the global bias (blend_dual reaches +0.05, refit_dual +0.64).",
    proposed_banner=None)
chk("corrfit-C14", pp(A_["pairs"]["blend_dual - blend_stock"], d=2), "-1.26 [-1.86, -0.52]")
chk("corrfit-C14", pp(A_["pairs"]["refit_dual - refit"], d=2), "-0.44 [-0.91, -0.01]")
chk("corrfit-C14", pp(A_["pairs"]["small_gbm_dual:pred - small_gbm:pred"], d=2), "-0.04 [-0.43, +0.38]")
chk("corrfit-C14", pp(A_["pairs"]["blend_dual - bias_global"], d=2), "-1.12 [-2.25, +0.05]")
chk("corrfit-C14", pp(A_["pairs"]["refit_dual - bias_global"], d=2), "-1.57 [-3.39, +0.64]")
chk("corrfit-C14", pp(A_["pairs"]["small_gbm_dual:pred - bias_global"], d=2), "-1.12 [-2.23, +0.05]")
chk("corrfit-C14", pp(A_["pairs"]["blend_dual - plane_bias"], d=2), "-0.32 [-1.80, +1.09]")
chk("corrfit-C14", pp(P_["pairs"]["blend_dual - blend_stock"], d=2), "-1.67 [-2.10, -1.10]")
chk("corrfit-C14", pp(P_["pairs"]["refit_dual - refit"], d=2), "-0.54 [-1.01, -0.13]")
chk("corrfit-C14", pp(P_["pairs"]["small_gbm_dual:pred - small_gbm:pred"], d=2), "-0.14 [-0.50, +0.24]")
chk("corrfit-C14", pp(P_["pairs"]["blend_dual - bias_global"], d=2), "-1.17 [-2.54, +0.34]")
chk("corrfit-C14", pp(P_["pairs"]["small_gbm_dual:pred - bias_global"], d=2), "-1.11 [-2.25, +0.26]")
chk("corrfit-C14", pp(P_["pairs"]["refit_dual - bias_global"], d=2), "-1.38 [-3.61, +1.28]")

# ===================================================================================================== C15
add(id="corrfit-C15", doc=CR, line=211, lines=[211, 212],
    quote=["i.e. about 60 % of the model's edge over the global bias comes from labels that are not available at inference", "Real targets beat permuted ones in mean for three of five models, never clearly in the median."],
    numbers=["small_gbm GT labels minus predicted labels -1.55 [-2.74, -0.40] mean, -1.89 [-3.10, -0.34] median; edge over global bias -2.63 (GT labels) vs -1.08 (predicted) / -1.29 (none)", "real minus permuted (3 seeds): small_gbm pred -1.11 [-1.92, -0.24], small_gbm_dual -1.13 [-1.99, -0.23], refit -1.65 [-3.30, +0.37], refit_dual -2.05 [-3.67, -0.25], blend_dual +0.29 [-0.67, +1.49]"],
    source_file="results/corrfit_dual/study/study.md; study.json",
    source_key="study.md '### Paired comparisons' rows 'small_gbm:gt - small_gbm:pred' and '<model> - permavg:<model>'; study.json lofo_gt.pairs",
    value_in_file="small_gbm:gt - small_gbm:pred -1.55 [-2.74, -0.40] / -1.89 [-3.10, -0.34]; refit - permavg:refit -1.65 [-3.30, +0.37]; refit_dual - permavg:refit_dual -2.05 [-3.67, -0.25]; blend_dual - permavg +0.29 [-0.67, +1.49]",
    recomputed={"value": "All paired rows reproduce to 3e-14 from the committed out-of-fold file (permuted-target control = mean APE over seeds 1000-1002).", "script": S2P + "corrfit_02_lofo_E.py"},
    plates_only=(f"plate rows (N = 783): GT minus predicted labels {pp(P_['pairs']['small_gbm:gt - small_gbm:pred'], d=2)} mean, {pp(P_['pairs']['small_gbm:gt - small_gbm:pred'], 'median', 2)} median (CI includes 0; on bowls -2.14 [-2.85, -1.38]); "
                 f"real minus permuted: small_gbm pred {pp(P_['pairs']['small_gbm:pred - permavg:small_gbm:pred'], d=2)}, small_gbm_dual {pp(P_['pairs']['small_gbm_dual:pred - permavg:small_gbm_dual:pred'], d=2)}, refit {pp(P_['pairs']['refit - permavg:refit'], d=2)}, refit_dual {pp(P_['pairs']['refit_dual - permavg:refit_dual'], d=2)}, blend_dual {pp(P_['pairs']['blend_dual - permavg:blend_dual'], d=2)}: no model is credited (0 of 5, not 3 of 5)."),
    later_fate="Rows that need the label predictor (small_gbm:pred, small_gbm_dual:pred, +guard) did not re-fit identically here: up to 0.56 pp on the VAL condition tables (script 08; cause not identified, the kind classifier is only 47 % accurate); the LOFO rows used for this claim are reproduced from the committed out-of-fold file. Nothing later contradicts it.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Mixed-set numbers reproduce. On plate rows (N = 783) the label effect has a CI that includes 0 and no model beats its permuted-target version with a family CI excluding 0; the label effect and the 'three of five' credit come from the bowl rows.",
    proposed_banner="Plates only (783 items): GT minus predicted labels -1.20 [-2.72, +0.20]; no model beats its permuted-target version (0 of 5).")
chk("corrfit-C15", pp(A_["pairs"]["small_gbm:gt - small_gbm:pred"], d=2), "-1.55 [-2.74, -0.40]")
chk("corrfit-C15", pp(P_["pairs"]["small_gbm:gt - small_gbm:pred"], d=2), "-1.20 [-2.72, +0.20]")
chk("corrfit-C15", pp(P_["pairs"]["small_gbm:gt - small_gbm:pred"], "median", 2), "-1.53 [-2.91, +0.15]")
chk("corrfit-C15", pp(P_["pairs"]["small_gbm:pred - permavg:small_gbm:pred"], d=2), "-0.95 [-1.87, +0.11]")
chk("corrfit-C15", pp(P_["pairs"]["small_gbm_dual:pred - permavg:small_gbm_dual:pred"], d=2), "-1.02 [-1.96, +0.17]")
chk("corrfit-C15", pp(P_["pairs"]["refit - permavg:refit"], d=2), "-1.34 [-3.33, +1.03]")
chk("corrfit-C15", pp(P_["pairs"]["refit_dual - permavg:refit_dual"], d=2), "-1.81 [-3.91, +0.47]")
chk("corrfit-C15", pp(P_["pairs"]["blend_dual - permavg:blend_dual"], d=2), "+0.90 [-0.23, +2.16]")
chk("corrfit-C15", pp(r2["bowls_only"]["pairs"]["small_gbm:gt - small_gbm:pred"], d=2), "-2.14 [-2.85, -1.38]")

# ===================================================================================================== C16
sm, sg_ = r9["sam_trained"], r9["gt_trained_sam_deployed"]
add(id="corrfit-C16", doc=CR, line=220, lines=[220],
    quote=["The loss from training on GT masks and deploying on SAM masks is at most about 1 pp (refit 14.9 -> 15.9, refit_dual 14.7 -> 15.5); rankings and CIs are as in the GT-mask table."],
    numbers=["SAM-trained LOFO: none 18.8, global bias 16.7, blend_dual 15.6, small_gbm (pred) 15.3, refit 14.9, refit_dual 14.7 [11.4, 18.2] (vs global bias -2.00 [-3.88, +0.23])", "GT-trained, SAM-deployed: blend_dual 15.5, small_gbm 15.5, refit 15.9, refit_dual 15.5 (-0.97 [-3.05, +1.60] vs global bias), none 18.8, global bias 16.5", "0 of 1246 GT items missed; 119 orphan SAM detections over 550 scenes"],
    source_file="results/corrfit_dual/study/study.md; study.json; dual_sam_scenes.csv; dual_sam_items.csv",
    source_key="study.md '### SAM masks: LOFO trained and tested on SAM-mask rows' and '### SAM masks: trained on GT-mask rows, deployed on SAM-mask rows'; study.json lofo_sam_trained, lofo_gt_trained_sam_deployed, sam_miss; dual_sam_scenes.csv n_unmatched, n_orphans",
    value_in_file="refit 14.9 [11.6, 18.6] (SAM-trained) vs 15.9 [13.2, 18.7] (GT-trained); refit_dual 14.7 [11.4, 18.2] vs 15.5 [12.9, 18.1]; sam_miss unmatched_gt 0 of 1246",
    recomputed={"value": "Leave-one-family-out re-fitted with the committed code for none, bias_global, blend_stock, blend_dual, refit, refit_dual on the SAM table and on GT-train / SAM-test reproduces study.json to 2e-13 (the label-predictor models were not re-fitted); unmatched GT 0 of 1585 and orphans 119 recomputed from dual_sam_scenes.csv.", "script": S2P + "corrfit_09_sam_replay_plates.py; " + S2P + "corrfit_01_counts_estimators.py"},
    plates_only=(f"plate rows (N = 783): refit {sm['plate']['models']['refit']['mean']:.1f} (SAM-trained) -> {sg_['plate']['models']['refit']['mean']:.1f} (GT-trained), refit_dual {sm['plate']['models']['refit_dual']['mean']:.1f} -> {sg_['plate']['models']['refit_dual']['mean']:.1f}, blend_dual {sm['plate']['models']['blend_dual']['mean']:.1f} -> {sg_['plate']['models']['blend_dual']['mean']:.1f}; "
                 f"loss {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['refit']:.1f} / {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['refit_dual']:.1f} / {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['blend_dual']:.1f} pp (about 1.1-1.2 pp for the refit models). refit_dual vs global bias on plates {pp(sm['plate']['pairs']['refit_dual - bias_global'], d=2)} (SAM-trained), {pp(sg_['plate']['pairs']['refit_dual - bias_global'], d=2)} (GT-trained)."),
    later_fate="Replaces the audit's old-scene proxy (C22) after COORDINATION L364 recommended it; no later work re-ran SAM masks on nightgen. Limits that stay: oracle names are among the SAM prompts and 0 misses is a property of these synthetic scenes. The SAM rows come from the live stage order (volseg_run.run_one, SAM arm: segment=True, replay after the pose refinement) and the GT rows from masks-first (REAL_MASKS sec 5), so the contrast mixes mask source and stage order (stock signed mean +10.1 on SAM rows vs +13.6 on GT rows); as a deployment loss it stands.",
    verdict="HOLDS",
    reason="Exact reproduction (label-free models re-fitted, the rest from committed rows); on plate rows the loss of the two refit models is 1.1-1.2 pp, slightly above 'about 1 pp'. Oracle names and zero misses limit what it says about real SAM masks.",
    proposed_banner=None)
chk("corrfit-C16", f"{sm['all']['models']['refit']['mean']:.1f} -> {sg_['all']['models']['refit']['mean']:.1f}", "14.9 -> 15.9")
chk("corrfit-C16", f"{sm['all']['models']['refit_dual']['mean']:.1f} -> {sg_['all']['models']['refit_dual']['mean']:.1f}", "14.7 -> 15.5")
chk("corrfit-C16", f"refit {sm['plate']['models']['refit']['mean']:.1f} (SAM-trained) -> {sg_['plate']['models']['refit']['mean']:.1f} (GT-trained)", "refit 14.3 (SAM-trained) -> 15.5 (GT-trained)")
chk("corrfit-C16", f"refit_dual {sm['plate']['models']['refit_dual']['mean']:.1f} -> {sg_['plate']['models']['refit_dual']['mean']:.1f}", "refit_dual 13.9 -> 15.0")
chk("corrfit-C16", f"blend_dual {sm['plate']['models']['blend_dual']['mean']:.1f} -> {sg_['plate']['models']['blend_dual']['mean']:.1f}", "blend_dual 14.6 -> 14.8")
chk("corrfit-C16", f"loss {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['refit']:.1f} / {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['refit_dual']:.1f} / {r9['gt_trained_minus_sam_trained_mean_ape']['plate']['blend_dual']:.1f} pp", "loss 1.2 / 1.1 / 0.3 pp")

# ===================================================================================================== C17
n8 = {t: r8[t] for t in ("NP", "a_p70", "NP+a_p70")}


def d8(t, m, scope="plate"):
    return pp(n8[t][scope]["pairs"][f"{m} - none"], d=2)


add(id="corrfit-C17", doc=CR, line=229, lines=[229],
    quote=["With clean sensing the stock volume is already the best estimate (signed +4.2 % at NP against +9.9 % under stock sensing on the same VAL scenes), every fitted correction and the plane-only policy make it worse, and the global bias over-corrects (signed -6.2 %).",
           "A correction (or the plane-closing policy) fitted for noisy stock sensing must therefore be switched off or refit when the sensing improves."],
    numbers=["VAL scenes (383 items / 127 scenes), models fitted on TRAIN, d mean APE vs none: NP (none 8.0): global bias +2.40 [+1.20, +3.59], plane_only +2.07 [+0.93, +3.14], small_gbm_dual (pred) +1.82 [+0.42, +3.13], refit +1.05 [-0.23, +2.29], refit_dual +0.43 [-0.89, +1.70], blend_dual +3.77 [+2.36, +5.14]",
             "a_p70 (none 12.9): -1.20, -1.45, -2.80, -1.70, -2.51, -2.02; NP + a_p70 (none 7.2): +3.60, +3.12, +3.17, +2.40, +1.76, +4.94", "signed stock +4.2 % (NP) vs +9.9 %; global bias at NP -6.2 %"],
    source_file="results/corrfit_dual/study/study_cond.md; study_cond.json; study.md (stock sensing VAL row)",
    source_key="study_cond.md sections 'Robustness on VAL scenes, condition NP / ap70 / NPap70'; study_cond.json: cond.<condition>.models / pairs",
    value_in_file="NP: none 8.0 (signed +4.2); bias_global 10.4 (signed -6.2), d +2.40 [+1.20, +3.59]; plane_only d +2.07 [+0.93, +3.14]; refit +1.05 [-0.23, +2.29]; refit_dual +0.43 [-0.89, +1.70]; NPap70: refit +2.40 [+1.38, +3.44], refit_dual +1.76 [+0.74, +2.78]",
    recomputed={"value": "Re-fitted on TRAIN and applied to the committed VAL condition rows: none, global bias, plane_only, blend, refit, refit_dual reproduce study_cond.json exactly; the label-predictor models (small_gbm:pred, small_gbm_dual:pred, +guard) differ by up to 0.56 pp (e.g. small_gbm_dual NP +2.06 [+0.65, +3.38] vs +1.82 [+0.42, +3.13]).", "script": S2P + "corrfit_08_conditions_plates.py"},
    plates_only=(f"VAL plate rows (227 items / 64 scenes): stock signed {n8['NP']['plate']['models']['none']['signed_mean']:+.1f} % at NP (none {n8['NP']['plate']['models']['none']['mean']:.1f}) vs {r8['B (stock sensing, VAL)']['plate']['models']['none']['signed_mean']:+.1f} % under stock sensing. d vs none at NP: global bias {d8('NP', 'bias_global')}, plane_only {d8('NP', 'plane_only')}, "
                 f"small_gbm_dual (pred, local re-fit) {d8('NP', 'small_gbm_dual:pred')}, refit {d8('NP', 'refit')}, refit_dual {d8('NP', 'refit_dual')}, blend_dual {d8('NP', 'blend_dual')}; NP + a_p70: refit {d8('NP+a_p70', 'refit')}, refit_dual {d8('NP+a_p70', 'refit_dual')}. The NP harm is as large or larger on plates."),
    later_fate="COORDINATION L536 (MAIN/lidarsim 13:06, 'CORRECTION to my 10:43 entry') and docs/LIDAR_SIM_V3.md sec 10 reading (1): the headline '+15.9 -> +7.3 %' that E.7 and D.2 point 7 cite as corroboration 'does NOT survive calibration' (+10.5 / +12.1 / +13.9 % under v3b low / nominal / high). F.4 (same document) is the report-only sensor check that E.7 says was not run: on every tdsim sensor, noise-free depth included, the global bias still lowers mean APE against stock (DEV -6.2, -2.9, -4.8, -5.3, -5.8, -3.2 pp) and its signed median stays +1.1 to +3.5 % under v3b. NP = GT poses + clean depth is an oracle condition; the GT-pose bug of L398-404 does not touch these scans.",
    verdict="OVERSTATED",
    reason="The table reproduces and the NP / NP + a_p70 harm is real in simulation (and larger on plates). But 'every fitted correction ... makes it worse' ignores that refit (+1.05 [-0.23, +2.29]) and refit_dual (+0.43 [-0.89, +1.70]) include 0 at NP, and 'must be switched off when the sensing improves' generalises an oracle condition that the calibrated v3b and noise-free sensors of F.4 do not reproduce; the lidarsim figure cited as corroboration was superseded.",
    proposed_banner="NP is an oracle condition (GT poses + clean depth). On the calibrated lidar_v3b sensors (F.4) the global bias still lowers mean APE (DEV -4.8 to -5.8 pp); the cited lidarsim '+7.3 %' headline was corrected after calibration (+10.5 to +13.9 %, COORDINATION L536).")
chk("corrfit-C17", d8("NP", "bias_global"), "+3.82 [+2.45, +5.20]")
chk("corrfit-C17", d8("NP", "plane_only"), "+3.14 [+1.64, +4.37]")
chk("corrfit-C17", d8("NP", "refit"), "+1.29 [-0.13, +2.71]")
chk("corrfit-C17", d8("NP", "refit_dual"), "+0.53 [-0.96, +1.97]")
chk("corrfit-C17", d8("NP", "blend_dual"), "+6.10 [+4.35, +7.70]")
chk("corrfit-C17", d8("NP+a_p70", "refit"), "+1.39 [+0.04, +2.68]")
chk("corrfit-C17", d8("NP+a_p70", "refit_dual"), "+0.56 [-0.75, +1.84]")
chk("corrfit-C17", f"{n8['NP']['plate']['models']['none']['signed_mean']:+.1f}", "+2.9")
chk("corrfit-C17", f"{r8['B (stock sensing, VAL)']['plate']['models']['none']['signed_mean']:+.1f}", "+8.1")
chk("corrfit-C17", d8("NP", "small_gbm_dual:pred"), "+2.89 [+1.26, +4.40]")
chk("corrfit-C17", pp(n8["NP"]["all"]["pairs"]["small_gbm_dual:pred - none"], d=2), "+2.06 [+0.65, +3.38]")

# ===================================================================================================== C18
add(id="corrfit-C18", doc=CR, line=233, lines=[233],
    quote=["Nothing learned here is shown to beat a single global bias on the median with a family CI that excludes 0, once generator labels are removed; the best label-free learned models are about 1 to 2 pp better than the global bias in the mean (family CIs from just excluding 0 to including 0) and not better in the median. The recipe refit and `small_gbm` are not worth shipping over the global bias on this evidence."],
    numbers=["label-free models vs global bias, mean: small_gbm (pred) -1.08 [-2.18, -0.01], small_gbm (none) -1.29 [-2.39, -0.26], refit -1.13 [-3.07, +1.24], blend_dual -1.12 [-2.25, +0.05], refit_dual -1.57 [-3.39, +0.64]", "medians vs global bias: +0.11 [-1.62, +1.63], -0.27 [-1.87, +1.37], +0.78 [-1.51, +4.32], -0.29 [-2.02, +1.39], +0.53 [-1.87, +3.18]"],
    source_file="results/corrfit_dual/study/study.md; study.json",
    source_key="study.md primary table, columns 'd mean vs global bias' and 'd median vs global bias'",
    value_in_file="as quoted in numbers",
    recomputed={"value": "Same rows from the committed out-of-fold file (to 3e-14).", "script": S2P + "corrfit_02_lofo_E.py"},
    plates_only=(f"plate rows (N = 783) mean d vs global bias: small_gbm pred {pp(P_['pairs']['small_gbm:pred - bias_global'], d=2)}, small_gbm none {pp(P_['pairs']['small_gbm:none - bias_global'], d=2)}, refit {pp(P_['pairs']['refit - bias_global'], d=2)}, blend_dual {pp(P_['pairs']['blend_dual - bias_global'], d=2)}, refit_dual {pp(P_['pairs']['refit_dual - bias_global'], d=2)} (all CIs include 0); medians include 0. "
                 f"The post hoc zero- and one-parameter geometric policies do beat the global bias on plates: plane_only {pp(P_['pairs']['plane_only - bias_global'], d=2)}, plane_bias {pp(P_['pairs']['plane_bias - bias_global'], d=2)}, carve_bias {pp(P_['pairs']['carve_bias - bias_global'], d=2)} (all rows: carve_bias -1.31 [-1.75, -0.85])."),
    later_fate="docs/FROZEN_CONFIG.md sec 9 repeats the conclusion ('a single global bias does as well on held-out categories'; learned correction OFF in every arm). The confirmation set announced in E.8.4 exists but any result is sealed, not audited. Nothing contradicts it.",
    verdict="HOLDS",
    reason="Holds as worded for the learned (machine-learning) models, with and without bowls. Note that the one-parameter plane_bias and carve_bias (post hoc) do beat the global bias with family CIs excluding 0 (plane_bias on the median, -1.02 [-2.04, -0.06]; carve_bias on the mean), so 'a global bias' is not the floor for geometric policies.",
    proposed_banner=None)
chk("corrfit-C18", pp(P_["pairs"]["small_gbm:pred - bias_global"], d=2), "-0.97 [-2.09, +0.21]")
chk("corrfit-C18", pp(P_["pairs"]["small_gbm:none - bias_global"], d=2), "-1.20 [-2.28, +0.04]")
chk("corrfit-C18", pp(P_["pairs"]["refit - bias_global"], d=2), "-0.84 [-3.06, +1.98]")
chk("corrfit-C18", pp(P_["pairs"]["refit_dual - bias_global"], d=2), "-1.38 [-3.61, +1.28]")
chk("corrfit-C18", pp(P_["pairs"]["plane_only - bias_global"], d=2), "-2.06 [-4.42, -0.03]")
chk("corrfit-C18", pp(P_["pairs"]["plane_bias - bias_global"], d=2), "-1.68 [-2.75, -0.47]")
chk("corrfit-C18", pp(P_["pairs"]["carve_bias - bias_global"], d=2), "-1.41 [-1.99, -0.85]")
chk("corrfit-C18", pp(A_["pairs"]["plane_bias - bias_global"], "median", 2), "-1.02 [-2.04, -0.06]")
chk("corrfit-C18", pp(A_["pairs"]["carve_bias - bias_global"], d=2), "-1.31 [-1.75, -0.85]")

# ===================================================================================================== C19
add(id="corrfit-C19", doc=CR, line=234, lines=[234],
    quote=["on noisy sensing (nightgen stock, DEV-40) the plane-closing volume with the underside correction is nearly unbiased (+0.1 %) and beats the stock choice (13.9 vs 18.9 mean, 10.8 vs 13.5 median in LOFO), and a parameter-free `plane_only` policy matches every label-free learned model. It reverses with clean depth (carve better, E.7).",
           "This is post hoc and unconfirmed."],
    numbers=["plane closing +0.1 % signed, 13.9 / 10.8 vs stock 18.9 / 13.5 (LOFO, 1246 items)", "stock gate sends 83 % of items (1040 of 1246) to the carve branch: +17.3 % vs +1.2 % for plane closing on the same items", "plane_only 13.9 [10.8, 18.1] / 10.8 vs label-free learned 14.0-14.2 / 10.9-12.0", "'reverses with clean depth': NP none 8.0 vs plane_only +2.07 [+0.93, +3.14] worse"],
    source_file="results/corrfit_dual/estimators_nightgen_trainval.md; study/study.md; study/study_cond.md",
    source_key="estimators_nightgen_trainval.md rows 'all' and 'stock path = carve'; study.md primary table row plane_only; study_cond.md condition NP row plane_only",
    value_in_file="plane closing +0.1 / 13.9 (median 10.8); stock +13.6 / 18.9 (13.5); stock path = carve 1040 items: +17.3 / 19.9, plane +1.2 / 14.0; plane_only 13.9 [10.8, 18.1] / 10.8 [9.2, 12.4]; NP plane_only +2.07 [+0.93, +3.14]",
    recomputed={"value": "Estimator table and LOFO rows reproduce exactly (scripts 01, 02); NP row reproduces (script 08).", "script": S2P + "corrfit_01_counts_estimators.py; " + S2P + "corrfit_02_lofo_E.py; " + S2P + "corrfit_08_conditions_plates.py"},
    plates_only=(f"plate rows (783 items): plane closing {est(e1p, 'plane')} (median {e1p['plane']['median_ape']:.1f}) vs stock {est(e1p, 'stock')} (median {e1p['stock']['median_ape']:.1f}); 82 % of plate items on the carve path; plane_only {ci(P_['models']['plane_only'])} vs label-free learned 12.6-13.2. "
                 "F.4 DEV plate rows with noise-free depth (50 items): carve 6.9, stock 7.9, plane 8.5 (median APE), i.e. on plates 'reverses with clean depth' is consistent with F.4, whereas on the mixed rows F.5.1 says no sensor reverses it."),
    later_fate="Superseded as a recommendation: F.3 (two real scans: stock 1.8 % median abs error, plane closing 8.3 %), F.5.1-3 in the same document, docs/MADIMA23.md 7.3(a) (COORDINATION L771, L787-788: the underside correction is not validated by real meshes; plane closing is worse than the envelope on real single views), docs/FROZEN_CONFIG.md sec 9 (the carve / plane gate 'stays as shipped'). The numbers stand as a description of the simulator (run in the masks-first order, not the shipped live order: REAL_MASKS sec 5).",
    verdict="SUPERSEDED",
    reason="As simulation statistics the figures reproduce and also hold on plates. As the recommendation of the section (re-examine the 12 mm noise threshold, plane closing is the better estimator) it is overtaken by the real-scan and real-mesh evidence logged afterwards and by F.5.3 in the same document; 'reverses with clean depth' is true only for GT poses + clean depth (E.7) and conflicts with F.5.1 on the mixed rows.",
    proposed_banner="Simulation only and superseded: do not move the carve gate toward plane closing on this evidence (F.3, F.5.3; docs/MADIMA23.md 7.3a).")
chk("corrfit-C19", ci(P_["models"]["plane_only"]), "12.0 [10.2, 13.7]")

# ===================================================================================================== C20
rr = r5["F3_real"]
pc = rr["plate_scan_only"]
add(id="corrfit-C20", doc=CR, line=287, lines=[287, 320],
    quote=["On these four cells the stock estimator is the better one, the opposite of the simulated sensors (below), and every policy that the simulation prefers (plane, global bias, tau = 2 mm: 8.3 % median absolute error, mean signed -5.0 to -6.9 %) makes the real cells worse.",
           "Therefore: do NOT ship any of plane closing, the gate-threshold variant, the global bias or small_gbm on simulated evidence alone."],
    numbers=["stock (= forced carve) errors +9.2 / +2.4 / -1.3 / -0.5 %, median abs 1.8 %, mean signed +2.4 %", "plane closing +5.3 / -1.7 / -12.2 / -11.3 %, median abs 8.3 %, mean signed -5.0 %", "global bias (x 0.909, b = -0.0957): -0.8 / -7.0 / -10.3 / -9.6 %, 8.3 % / -6.9 %; gate tau = 2 mm = plane in all four cells",
             "N = 4 item-scan cells (kiwi 90.5 mL, sweet potato 252 mL, mass / handbook density); gate sigma 2.30 mm (plate), 4.49 mm (paper towel), limit 12 mm"],
    source_file="results/corrfit_real/real_cells.csv; real_table.md; real_policies.md; docs/REAL_CHECK.md (T2, truth)",
    source_key="real_cells.csv rows n == 'all' (stock_err_pct, plane_err_pct, carve_err_pct, sigma_mm); real_policies.md table; REAL_CHECK.md T2 (98.8 / 258.0 / 90.0 / 248.7 mL, truth 90.5 / 252)",
    value_in_file="stock_err_pct 9.17, 2.38, -1.29, -0.50; plane_err_pct 5.34, -1.72, -12.20, -11.33; real_policies.md: median abs 1.8 / 1.8 / 8.3 / 8.3 / 8.3 and mean signed +2.4 / +2.4 / -5.0 / -6.9 / -5.0",
    recomputed={"value": "All four cells, medians and means reproduce from real_cells.csv; b = median y of nightgen TRAIN+VAL = -0.0957 reproduces; stock volumes equal REAL_CHECK.md T2 (98.8 / 258.0 / 90.0 / 248.7 mL).", "script": S2P + "corrfit_05_policy_real.py"},
    plates_only=(f"the plate scan alone (20261017_212836, N = 2 cells, no inference possible): stock {pc['stock_err_pct']['errors']} (median abs {pc['stock_err_pct']['median_abs']:.1f} %), plane {pc['plane_err_pct']['errors']} ({pc['plane_err_pct']['median_abs']:.1f} %), global bias {pc['bias_err_pct']['errors']} ({pc['bias_err_pct']['median_abs']:.1f} %), gate tau = 2 mm = plane ({pc['tau2_err_pct']['median_abs']:.1f} %); "
                 f"the paper-towel scan (not a dish, outside the plate scope): stock {rr['towel_scan_only']['stock_err_pct']['errors']} ({rr['towel_scan_only']['stock_err_pct']['median_abs']:.1f} %), plane {rr['towel_scan_only']['plane_err_pct']['errors']} ({rr['towel_scan_only']['plane_err_pct']['median_abs']:.1f} %). n = 48 subsets (8 cells per scan): plate scan stock {rr['n48_per_scan']['20261017_212836']['stock_median_abs']:.1f} % vs plane {rr['n48_per_scan']['20261017_212836']['plane_median_abs']:.1f} %."),
    later_fate="docs/MADIMA23.md 7.3 says the real GT-mesh evidence 'agrees with the real scans (plane closing worse)' for single views and cannot settle carve vs plane closing (carve cannot run on one view); docs/REAL_CHECK.md: truth is weighed mass / handbook density (kiwi density 0.95-1.05 g/mL = +-5 % of truth by itself); COORDINATION L558-560 repeats the result for other tracks; docs/FROZEN_CONFIG.md sec 9 keeps the stock gate and the correction OFF. docs/REAL_MASKS.md (COORDINATION L1003-1006, L1013-1015, results/realmask/factor_table.csv): the stock cells here reproduce REAL_CHECK T2 / gate g1, i.e. the masks-first order; under the shipped live order the towel refinement is refused (gain 0.268 < 0.30) and the four stock volumes give +12.3 / +4.0 / -13.2 / -11.0 % (median abs 11.7 %, see C23); the carve and plane-closing columns were not recomputed under that order.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Every value reproduces (N = 4 cells, two scans). The reversal against the simulation is carried by the paper-towel scan, which is not a plate: on the plate scan alone plane closing, the tau policy and the global bias are closer to the handbook-density truth than stock (median abs 3.5 / 3.5 / 3.9 vs 5.8 %). With N = 2 nothing can be inferred either way; the recommendation not to ship on simulated evidence stands, but the real cells support it only through the towel scan, and they were run in the masks-first order, not the shipped one (C23).",
    proposed_banner="N = 4 cells; only 2 are on a plate and the runs are masks-first, not the shipped live order. On the plate scan alone plane closing (median abs 3.5 %) is closer to the handbook-density truth than stock (5.8 %); the real-cell reversal comes from the paper-towel scan.")
chk("corrfit-C20", f"median abs {pc['plane_err_pct']['median_abs']:.1f} / {pc['tau2_err_pct']['median_abs']:.1f} / {pc['bias_err_pct']['median_abs']:.1f} vs {pc['stock_err_pct']['median_abs']:.1f} %", "median abs 3.5 / 3.5 / 3.9 vs 5.8 %")
chk("corrfit-C20", f"median abs {rr['all_cells']['stock_err_pct']['median_abs']:.1f} %, mean signed {rr['all_cells']['stock_err_pct']['mean_signed']:+.1f} %", "median abs 1.8 %, mean signed +2.4 %")
chk("corrfit-C20", f"median abs {rr['all_cells']['plane_err_pct']['median_abs']:.1f} %, mean signed {rr['all_cells']['plane_err_pct']['mean_signed']:+.1f} %", "median abs 8.3 %, mean signed -5.0 %")
chk("corrfit-C20", f"{rr['all_cells']['bias_err_pct']['median_abs']:.1f} % / {rr['all_cells']['bias_err_pct']['mean_signed']:+.1f} %", "8.3 % / -6.9 %")
chk("corrfit-C20", f"({rr['towel_scan_only']['stock_err_pct']['median_abs']:.1f} %)", "(0.9 %)")
chk("corrfit-C20", f"({rr['towel_scan_only']['plane_err_pct']['median_abs']:.1f} %)", "(11.8 %)")
chk("corrfit-C20", f"plate scan stock {rr['n48_per_scan']['20261017_212836']['stock_median_abs']:.1f} % vs plane {rr['n48_per_scan']['20261017_212836']['plane_median_abs']:.1f} %", "plate scan stock 6.1 % vs plane 3.6 %")
chk("corrfit-C20", f"b = {rr['b_global_bias_logratio']:.4f}", "b = -0.0957")

# ===================================================================================================== C21
wd, wt = r5["F4_worst_case_median"]["dev_all"], r5["F4_worst_case_median"]["dev_plate"]
F4 = r5["F4_tables"]
SEN = ["iphone_v2", "lidar_v3_plate", "v3b_low", "v3b_nom", "v3b_high", "noise_free"]


def sm_(key, pol):
    return " / ".join(f"{F4[key][s]['models'][pol]['median']:.1f}" for s in SEN)


add(id="corrfit-C21", doc=CR, line=315, lines=[315, 318],
    quote=["Worst-case DEV median across the six sensors: stock 20.9, carve 24.4, global bias 17.2, plane 17.5, gate tau = 2 mm 17.5, small_gbm (no labels) 15.3 (all worst under v3b_high). Only small_gbm lies within 0.3 pp of the best, so the minimax policy is **small_gbm without labels (15.3)**, ahead of the 0-parameter plane closing (17.5).",
           "In every simulated sensor, including the calibrated v3b levels and the noise-free grid, the stock volume carries a signed median over-estimate of +7 to +18 %", "No sensor makes carve or stock the best policy, not even noise-free depth."],
    numbers=["tdsim DEV 29 scenes / 93 items, six sensors, median per-item APE: stock 20.2 / 17.6 / 18.3 / 17.1 / 20.9 / 13.5; plane 10.1 / 12.2 / 12.3 / 11.8 / 17.5 / 10.6; global bias 13.4 / 16.4 / 12.6 / 15.3 / 17.2 / 14.8; small_gbm no labels 8.5 / 15.0 / 12.1 / 12.7 / 15.3 / 9.8", "worst-case DEV median: stock 20.9, carve 24.4, global bias 17.2, plane 17.5, tau 17.5, small_gbm 15.3; minimax rule picks small_gbm",
             "stock signed median +17.6 / +7.2 / +11.3 / +13.5 / +13.9 / +9.2 %", "F.2: tau = 2 mm is the argmin on nightgen TRAIN (863 items): mean APE 14.91 / 14.90 / 15.36 / 16.32 ... 20.67 for tau = 1, 2, 3, 4 ... 12 mm", "sensor match: real sigma 3.21 mm, nearest lidar_v3 plate (0.28)"],
    source_file="results/corrfit_policy/policy.md; policy.json; results/corrfit_policy/sensor_*_items.csv; results/corrfit_dual/dual_gt_items.csv (tau grid)",
    source_key="policy.json: minimax_dev.worst_case_median, sensors.<sensor>.dev.models.<policy>.{median,mean,signed_median}, sensor_match, best_policy_under_match; policy.md 'DEV: median per-item APE %' and 'Decision rule (DEV, pre-declared)'",
    value_in_file="worst_case_median {stock 20.85, carve 24.37, plane 17.47, bias 17.19, small_gbm_nolabel 15.31, gate_tau 17.47}; recommended small_gbm_nolabel; sensor_match best lidar_v3_plate",
    recomputed={"value": "All 72 DEV / TEST cells (6 policies x 6 sensors x mean / median / CI) reproduce policy.json exactly (max difference 0.0, global bias and small_gbm re-fitted on nightgen TRAIN+VAL); tau grid on nightgen TRAIN reproduces (argmin 2 mm, 14.90 against 14.91 at 1 mm, i.e. a tie); sensor-match distances reproduce.", "script": S2P + "corrfit_05_policy_real.py; " + S2P + "corrfit_01_counts_estimators.py"},
    plates_only=(f"DEV plate rows only (50 items / 15 scenes; CIs are wide): worst-case median: stock {wt['stock']:.1f}, carve {wt['carve']:.1f}, plane {wt['plane']:.1f}, global bias {wt['bias']:.1f}, small_gbm no labels {wt['small_gbm_nolabel']:.1f}, gate tau {wt['gate_tau']:.1f}, so the pre-declared minimax pick is plane closing / tau (11.7; plane has 0 parameters), not small_gbm. "
                 f"Stock signed median {' / '.join('%+.1f' % F4['dev_plate'][s]['models']['stock']['signed_median'] for s in SEN)} % (not +7 to +18). Noise-free plate medians: stock {F4['dev_plate']['noise_free']['models']['stock']['median']:.1f}, carve {F4['dev_plate']['noise_free']['models']['carve']['median']:.1f}, plane {F4['dev_plate']['noise_free']['models']['plane']['median']:.1f}; "
                 f"paired mean delta vs stock with noise-free depth: plane {pp(F4['dev_plate']['noise_free']['pairs']['plane - stock'])}, small_gbm {pp(F4['dev_plate']['noise_free']['pairs']['small_gbm_nolabel - stock'])}, global bias {pp(F4['dev_plate']['noise_free']['pairs']['bias - stock'])}."),
    later_fate="docs/MADIMA23.md 7.3 (COORDINATION L771, L779-788): the simulated ranking (plane closing right) is not supported by real geometry, the simulated sensors move the volume in the opposite direction to the real one, and only v3b_high is consistent with the real persistent depth error; lidarsim found the v3 plate preset mis-calibrated (COORDINATION L536; it is the sensor nearest to the real sigma, the 'best match'). F.5.2-3 in the same document already withholds a recommendation. All tdsim and nightgen runs here are masks-first (GT masks given before the pose refinement), not the shipped live order (REAL_MASKS sec 5). TEST 'ranks the policies the same way' is not exact: global bias and plane swap (DEV bias 17.2 < plane 17.5; TEST plane 14.8 < bias 15.4).",
    verdict="HOLDS_PLATES_DIFFER",
    reason="All cells reproduce. Bowls drive the simulated advantage of the learned model and of plane closing: on the 50 plate items the minimax policy by the pre-declared rule is plane closing (11.7), small_gbm is at 15.0, the stock over-estimate is +0.4 to +13.4 % rather than +7 to +18 %, and with noise-free depth carve and stock are the best policies (6.9 / 7.9 vs plane 8.5).",
    proposed_banner="Mixed plates and bowls (29 DEV scenes, 93 items). On the 50 plate items the minimax policy is plane closing (worst-case median 11.7), not small_gbm (15.0); simulation-only ranking, not supported by real geometry (MADIMA23 7.3a).")
chk("corrfit-C21", f"stock {wt['stock']:.1f}, carve {wt['carve']:.1f}, plane {wt['plane']:.1f}, global bias {wt['bias']:.1f}, small_gbm no labels {wt['small_gbm_nolabel']:.1f}, gate tau {wt['gate_tau']:.1f}", "stock 16.1, carve 22.1, plane 11.7, global bias 12.8, small_gbm no labels 15.0, gate tau 11.7")
chk("corrfit-C21", f"stock {wd['stock']:.1f}, carve {wd['carve']:.1f}, global bias {wd['bias']:.1f}, plane {wd['plane']:.1f}, gate tau = 2 mm {wd['gate_tau']:.1f}, small_gbm (no labels) {wd['small_gbm_nolabel']:.1f}", "stock 20.9, carve 24.4, global bias 17.2, plane 17.5, gate tau = 2 mm 17.5, small_gbm (no labels) 15.3")
chk("corrfit-C21", " / ".join("%+.1f" % F4["dev_plate"][s]["models"]["stock"]["signed_median"] for s in SEN), "+13.2 / +2.0 / +6.5 / +9.2 / +13.4 / +0.4")
chk("corrfit-C21", " / ".join("%+.1f" % F4["dev_all"][s]["models"]["stock"]["signed_median"] for s in SEN), "+17.6 / +7.2 / +11.3 / +13.5 / +13.9 / +9.2")
chk("corrfit-C21", f"Noise-free plate medians: stock {F4['dev_plate']['noise_free']['models']['stock']['median']:.1f}, carve {F4['dev_plate']['noise_free']['models']['carve']['median']:.1f}, plane {F4['dev_plate']['noise_free']['models']['plane']['median']:.1f}", "Noise-free plate medians: stock 7.9, carve 6.9, plane 8.5")
chk("corrfit-C21", pp(F4["dev_plate"]["noise_free"]["pairs"]["plane - stock"]), "-0.9 [-4.4, +1.4]")
chk("corrfit-C21", pp(F4["dev_plate"]["noise_free"]["pairs"]["small_gbm_nolabel - stock"]), "-0.2 [-3.7, +2.8]")
chk("corrfit-C21", pp(F4["dev_plate"]["noise_free"]["pairs"]["bias - stock"]), "+0.9 [-2.1, +3.5]")
chk("corrfit-C21", sm_("dev_all", "stock"), "20.2 / 17.6 / 18.3 / 17.1 / 20.9 / 13.5")
chk("corrfit-C21", sm_("dev_all", "plane"), "10.1 / 12.2 / 12.3 / 11.8 / 17.5 / 10.6")
chk("corrfit-C21", sm_("dev_all", "bias"), "13.4 / 16.4 / 12.6 / 15.3 / 17.2 / 14.8")
chk("corrfit-C21", sm_("dev_all", "small_gbm_nolabel"), "8.5 / 15.0 / 12.1 / 12.7 / 15.3 / 9.8")
tg = r1["F2_tau_grid_train"]["grid"]
chk("corrfit-C21", " / ".join(f"{tg[str(t)]['mean_ape']:.2f}" for t in (1, 2, 3, 4)) + f" ... {tg['12']['mean_ape']:.2f}", "14.91 / 14.90 / 15.36 / 16.32 ... 20.67")

# ===================================================================================================== C22
mk = r9  # placeholder to keep names used
add(id="corrfit-C22", doc=CA, line=23, lines=[23],
    quote=["An old-scene proxy loses about 2 pp when training on GT masks and deploying on SAM masks."],
    numbers=["refit trained on GT-mask rows minus trained on SAM-mask rows, mean APE on SAM-mask test rows: +2.3 [-2.1, +6.8]", "none 52.6 / 27.1, refit GT-trained 41.5 / 22.1, refit SAM-trained 39.2 / 21.3", "bias_global -0.5 [-0.7, -0.3], small_gbm -0.5 [-3.8, +2.8]"],
    source_file="results/corrfit_audit/maskshift.md; maskshift.json",
    source_key="maskshift.md table 'arm (scored on SAM-mask rows of held-out scenes)' and 'Paired: fitted on GT-mask rows minus fitted on SAM-mask rows'; maskshift.json: gt_minus_sam_training",
    value_in_file="frozen_recipe_refit d mean +2.3 [-2.1, +6.8], d median +0.8 [-1.4, +4.1]; bias_global -0.5 [-0.7, -0.3]; small_gbm -0.5 [-3.8, +2.8]; 514 SAM rows, 174 scenes, scene-grouped 5-fold, old sam3_lora scenes",
    recomputed=None,
    plates_only="n/a (old sam3_lora scenes, dish strata not in the committed output); the nightgen replay that replaced it is C16, with plate rows.",
    later_fate="Replaced by the nightgen SAM-mask replay of E.6 (COORDINATION L364 recommended it, L471-472 report it): 0 of 1246 GT items missed, loss from training on GT masks about 1 pp (refit 14.9 -> 15.9, refit_dual 14.7 -> 15.5).",
    verdict="SUPERSEDED",
    reason="The proxy's 'about 2 pp' is the refit's point estimate with a CI that includes 0 ([-2.1, +6.8]) and the other two models go the other way (-0.5); it is on matched items of old, non-category-disjoint scenes. E.6 replaced it with the nightgen replay.",
    proposed_banner="Superseded by the nightgen SAM-mask replay (CORRECTION_REFIT.md E.6): loss from training on GT masks about 1 pp; the old-scene proxy (+2.3 [-2.1, +6.8]) is not significant.")


# ===================================================================================================== C23
mf, lv = r11["masks_first_stored_path_REAL_CHECK_g1"], r11["live_path_live_masks_BASE"]
lvs = r11["live_path_stored_masks"]
add(id="corrfit-C23", doc=CR, line=287, lines=[287, 319],
    quote=["Stock error +9.2 / +2.4 / -1.3 / -0.5 % (median absolute 1.8 %)", "stock = carve has +2.4 % mean signed error and 1.8 % median absolute error"],
    numbers=["stock (= forced carve) error on the four real item-scan cells +9.2 / +2.4 / -1.3 / -0.5 %, median absolute 1.8 %, mean signed +2.4 %", "stock volumes 98.8 / 258.0 (plate scan kiwi / sweet potato), 90.0 / 248.7 (towel scan) mL against 90.5 / 252 mL (mass / handbook density)"],
    source_file="results/corrfit_real/real_cells.csv; real_table.md; docs/REAL_CHECK.md (T2); results/realmask/factor_table.csv; docs/REAL_MASKS.md",
    source_key="real_cells.csv rows n == 'all', column stock_err_pct; realmask/factor_table.csv rows cell STORED / vp stored (masks first) and cell O_live / vp live (shipped order)",
    value_in_file="real_cells.csv stock_ml 98.80, 258.00, 90.05, 248.74 = factor_table.csv STORED / stored (masks supplied before the pose refinement); the same table gives, for the shipped live order, 101.5-101.7 / 261.1-262.2 (plate) and 78.57 / 224.3 (towel, refinement refused)",
    recomputed={"value": (f"F.3 stock cells equal the masks-first row of the realmask factor table (max difference {r11['max_abs_diff_F3_stock_vs_masks_first_row_ml']:.3f} mL: errors {mf['errors_pct']}, median abs {mf['median_abs_pct']:.1f} %, mean signed {mf['mean_signed_pct']:+.1f} %); "
                          f"the shipped live order with the live masks of the frozen run gives errors {lv['errors_pct']}, median abs {lv['median_abs_pct']:.1f} %, mean signed {lv['mean_signed_pct']:+.1f} % (stored masks, live order: {lvs['errors_pct']}, {lvs['median_abs_pct']:.1f} %)."),
                "script": S2P + "corrfit_11_realmask_stage_order.py"},
    plates_only=(f"plate scan only (N = 2 cells; refinement accepted in both orders): masks-first {mf['errors_pct'][:2]} (median abs {np.median(np.abs(mf['errors_pct'][:2])):.1f} %), shipped live order {lv['errors_pct'][:2]} (median abs {np.median(np.abs(lv['errors_pct'][:2])):.1f} %); "
                 "the towel scan (not a dish) carries the whole gap between the two orders."),
    later_fate="docs/REAL_MASKS.md (MAIN/realmask, COORDINATION L1003-1006, L1013-1015): the masks are not the cause; REAL_CHECK T2 / g1 give run_meal the masks before the pose refinement, the shipped run_meal.run(segment=True) runs SAM 3 after it, and on the towel scan the depth-only accept rule refuses the refinement (gain 0.268 < 0.30), so the carve volume is 10-13 % lower. FROZEN-1 is the live path. The same note says the learned correction (not used here) would be ON in the shipped plated stack and makes all four volumes 21-31 % low (REAL_CHECK T2).",
    verdict="SUPERSEDED",
    reason=f"As a statement about the shipped pipeline the 1.8 % median absolute error is superseded: the figures are exact for the masks-first order that REAL_CHECK and the corrfit real runner use, but the shipped live order gives {lv['median_abs_pct']:.1f} % median absolute and {lv['mean_signed_pct']:+.1f} % mean signed error on the same four items (towel scan 13 % and 11 % low). The F.3 columns for plane closing and carve were not recomputed under the live order, so the stock-versus-plane ranking (C20) is not established for the shipped path.",
    proposed_banner="Masks-first order (REAL_CHECK T2 / g1), not the shipped one: under the shipped live order the same four items are +12.3 / +4.0 / -13.2 / -11.0 % (median absolute 11.7 %, docs/REAL_MASKS.md).")
chk("corrfit-C23", f"errors {mf['errors_pct']}, median abs {mf['median_abs_pct']:.1f} %, mean signed {mf['mean_signed_pct']:+.1f} %", "errors [9.17, 2.38, -0.5, -1.29], median abs 1.8 %, mean signed +2.4 %")
chk("corrfit-C23", f"errors {lv['errors_pct']}, median abs {lv['median_abs_pct']:.1f} %, mean signed {lv['mean_signed_pct']:+.1f} %", "errors [12.34, 4.03, -13.19, -10.99], median abs 11.7 %, mean signed -2.0 %")
chk("corrfit-C23", f"{lv['median_abs_pct']:.1f} %", "11.7 %")
chk("corrfit-C23", f"{r11['max_abs_diff_F3_stock_vs_masks_first_row_ml']:.3f} mL", "0.003 mL")
chk("corrfit-C23", f"live order {lv['errors_pct'][:2]} (median abs {np.median(np.abs(lv['errors_pct'][:2])):.1f} %)", "live order [12.34, 4.03] (median abs 8.2 %)")

# =============================================================================================== self-checks
for c in claims:
    lines = c.pop("lines")
    text = "\n".join(DOCS[c["doc"]][ln - 1] for ln in lines)
    for seg in c["quote"]:
        assert seg in text, f"{c['id']}: quote segment not found verbatim in {c['doc']} lines {lines}: {seg[:80]}"
    c["quote"] = " [...] ".join(c["quote"])
bad = []
byid = {c["id"]: c for c in claims}
for cid, actual, expected in CHECKS:
    blob = json.dumps(byid[cid], ensure_ascii=False)
    if actual != expected:
        bad.append(f"{cid}: recomputed {actual!r} != typed {expected!r}")
    elif expected not in blob:
        bad.append(f"{cid}: typed value {expected!r} not present in the claim text")
assert not bad, "\n".join(bad)
print(f"quotes verified verbatim for {len(claims)} claims; {len(CHECKS)} typed numbers checked against the recomputation outputs")

ORDER = ["id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner"]
claims = [{k: c[k] for k in ORDER} for c in claims]
out = {"study": "corrfit", "docs": [CR, CA], "status": "null result",
       "one_line": "Learned volume correction refit on synthetic scenes: recipe-refit headline withdrawn, nothing beats a global bias without generator labels, SAM 3D features and dual estimators null; simulation only.",
       "claims": claims}
assert len(out["one_line"].split()) <= 30, len(out["one_line"].split())
(REPO / "results/par_claims/corrfit.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

# ---------------------------------------------------------------------------------------------- markdown
from collections import Counter  # noqa: E402

cnt = Counter(c["verdict"] for c in claims)
ids = lambda v: ", ".join(c["id"].replace("corrfit-", "") for c in claims if c["verdict"] == v)  # noqa: E731


def cell(x):
    if x is None:
        return "-"
    if isinstance(x, dict):
        x = f"{x['value']} [script: {x['script']}]"
    if isinstance(x, list):
        x = "; ".join(x) if x else "-"
    return str(x).replace("|", "\\|").replace("\n", " ")


summary = [
    f"- corrfit (docs/CORRECTION_REFIT.md, docs/CORRECTION_REFIT_AUDIT.md), status **{out['status']}**: {out['one_line']} (docs/CLEANUP_PLAN.md labels the track 'withdrawn', after the refit headline.)",
    f"- {len(claims)} claims traced: " + ", ".join(f"{v} {cnt[v]}" for v in ("HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE")) + "; every cited number was found in a committed file and almost all were recomputed from row-level data (28 models / 78 pairs of the LOFO study, the audit's LOCO table, the policy x sensor table and the real cells reproduce to 1e-13 or exactly).",
    f"- Stands: the pre-registered null results (SAM 3D features, dual estimators), the leave-one-category-out reading (a global bias is the floor; small_gbm only wins with GT generator labels), the audit's withdrawal of the 9.7 % refit headline, and the simulation-only estimator table; the 'do not ship' conclusions are consistent with the frozen configuration.",
    f"- Does not stand as written: {ids('WRONG')} (WRONG: 'refit is the only non-harmful model'), {ids('OVERSTATED')} (OVERSTATED: elongated / importance reading, learning curves, SAM-mask-specific harm, sensing-shift rule), {ids('SUPERSEDED')} (SUPERSEDED: status line, adopt-a-correction, plane-closing recommendation, audit's mask proxy, 1.8 % real-scan accuracy of the shipped pipeline), {ids('WITHDRAWN')} (WITHDRAWN: refit 9.7 %).",
    "- Plates only (owner rule): same models scored on plate rows (bowls are 40 % of the held-out items and 38 % of all 1585); five claims differ materially (C02 family CI reaches +0.1, C08 TEST-29 plates show no CI-excluding gain, C15 label effect and permuted-control credit vanish, C20 plate scan alone favours plane closing, C21 minimax flips to plane closing); the GT-mask and real-scan runs are masks-first, not the shipped stage order (docs/REAL_MASKS.md); not checked: SAM-mask DEV-25 per-item rows (cluster-only), plate-only training (not run), results of the sealed confirmation (sealed, not audited).",
]
cols = [("id", "id"), ("doc:line", None), ("quote", "quote"), ("numbers", "numbers"), ("source (file : key)", None), ("value in file", "value_in_file"), ("recomputed", "recomputed"), ("plates only", "plates_only"), ("later fate", "later_fate"), ("verdict", "verdict"), ("reason", "reason"), ("proposed banner", "proposed_banner")]
lines = ["# corrfit: claims audit", "", *summary, "", "| " + " | ".join(c[0] for c in cols) + " |", "|" + "---|" * len(cols)]
for c in claims:
    row = []
    for name, key in cols:
        if name == "doc:line":
            row.append(f"{c['doc']}:{c['line']}")
        elif name == "source (file : key)":
            row.append(cell(c["source_file"]) + " : " + cell(c["source_key"]))
        else:
            row.append(cell(c[key]))
    lines.append("| " + " | ".join(row) + " |")
(REPO / "results/par_claims/corrfit.md").write_text("\n".join(lines) + "\n")
print("wrote results/par_claims/corrfit.json and corrfit.md;", dict(cnt))
