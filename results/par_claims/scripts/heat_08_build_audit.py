"""PAR/claims, study heat: builds results/par_claims/heat.json and heat.md from the document (committed longer version, commit 9e32d07d of branch
worktree-state-of-work-and-fixes, extracted with `git show` to the scratch directory) and from the recomputation outputs results/par_claims/heat_recompute/*.json
(scripts heat_01 .. heat_07).  Quotes are sliced out of the document file by line number, so they are verbatim; every number in the plate-only and recomputed
fields is formatted from the recomputation JSON, not typed.

    nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_08_build_audit.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
LONG = Path("/home/nate/data/foodseg_par/claims/heat/long")
RC = REPO / "results/par_claims/heat_recompute"
doc = (LONG / "HEATMAP_CONSENSUS_9e32d07d.md").read_text().splitlines()
J1, J2, J3, J4, J5, J6, J7 = (json.loads((RC / f).read_text()) for f in ("01_names_plates.json", "02_phase1_plates.json", "03_h1_plates.json", "04_replication_check.json", "05_h6_plates.json", "06_pipeline_bias.json", "07_doc_vs_files.json"))
NGFULL = (LONG / "ng_full.md").read_text()
NGSNAP = (REPO / "results/heat/names/ng_snapshot1.md").read_text()

A1, A2 = "A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)"
HU, OW, OR, G0 = "H0 geometric Hungarian renaming (count stage alone)", "H0 own names", "H0 oracle identity (CEILING, uses GT)", "G0 own names"
H0O, H0P, G0P = "H0 (owner-named items)", "H0 (pipeline item names)", "G0 (pipeline names)"
H2, H3P = "H2-best (region allocation, soft)", "H3_l05 (pipeline item names = H3 names)"
BAR = "A1 + frozen pipeline volume"
H6I, BIAS, H6F = "H6-I corrected (GBM)", "bias-only correction", "H6-F gbmf_full"
ALLOWED = {"HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"}


def z(x):
    s = f"{x:.1f}"
    return "0.0" if s == "-0.0" else s


def c(t, n=False, d=1):
    s = f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"
    return s + (f" (n={t[3]})" if n else "")


def sg(t):
    return f"{z(t[0]) if abs(t[0]) < 0.05 else format(t[0], '+.1f')} [{z(t[1])}, {z(t[2])}]"


def quote(line: int, a: str, b: str | None = None) -> str:
    s = doc[line - 1]
    i = s.index(a)
    j = (s.index(b, i) + len(b)) if b else len(s)
    return s[i:j]


def ng_cell(block_re: str, table_marker: str, arm: str, col: int) -> str:
    m = re.search(block_re, NGFULL)
    blk = NGFULL[m.end():].split("\n## ")[0]
    blk = blk.split(table_marker)[1].split("###")[0]
    row = [ln for ln in blk.splitlines() if ln.startswith("| " + arm + " |")][0].split("|")
    return row[col].strip()


def snap_cell(block_re: str, table_marker: str, arm: str, col: int) -> str:
    m = re.search(block_re, NGSNAP)
    blk = NGSNAP[m.end():].split("\n## ")[0]
    blk = blk.split(table_marker)[1].split("###")[0]
    row = [ln for ln in blk.splitlines() if ln.startswith("| " + arm + " |")][0].split("|")
    return row[col].strip()


def pa(sp, sub, arm):          # Part A arm stats
    return J1[sp][sub]["arms"][arm]


def pp(sp, sub, a, b):         # Part A paired
    return J1[sp][sub]["paired"][f"{a} minus {b}"]


def p1(sp, sub, arm):          # phase 1 arm median
    return J2[sp][sub]["arms"][arm]["median"]


def p1d(sp, sub, a, b):
    return J2[sp][sub]["paired"][f"{a} minus {b}"]


def h6(cfg, sub, arm, key="median"):
    return J5[cfg][sub]["per_name"][arm][key]


def h6i(cfg, sub, arm, key="median"):
    return J5[cfg][sub]["per_item"][arm][key]


claims = []


def add(**kw):
    assert kw["verdict"] in ALLOWED, kw["verdict"]
    claims.append(kw)


NGDOC = "docs/HEATMAP_CONSENSUS.md@9e32d07d"
DOC = "docs/HEATMAP_CONSENSUS.md"

# ------------------------------------------------------------------------------------------------ C01 status line
add(doc=DOC, line=3, quote=quote(3, "Status:", "as they are produced."), numbers="-",
    source_file="docs/HEATMAP_CONSENSUS.md sections RESULTS (line 45), PHASE 2 (line 270), Full nightgen set (line 373); git log of the file: 6bdd94f3 (pre-declaration, 2026-12-02 21:18) before da1f3ce9 (phase-1 results, 22:18)",
    source_key="section headings; commit order",
    value_in_file="the document holds scored results for phase 1 (H1-H3 on DEV and TEST), phase 2 Part A (A1-A3 frozen on DEV, TEST once, nightgen), Part B (H6) and, in the longer version, the 550-scene section",
    recomputed=None, plates_only="n/a",
    later_fate="Never updated. The statement was true of commit 6bdd94f3 only. Current content: phase-1 verdict (line 228), Part A recommendation (line 310). A1 adopted into FROZEN-1 (docs/FROZEN_CONFIG.md step 9 and row 3c); A2 / H2 / H3 / H6 excluded there (docs/FROZEN_CONFIG.md line 238). docs/INDEX.md and results/par_claims/studies.json mark the header stale.",
    verdict="SUPERSEDED",
    reason="A pre-declaration header over a document that now reports every pre-declared arm; read literally it tells a thesis reader that nothing was scored. The pre-declaration itself is genuine (git order: 6bdd94f3 pre-declaration, then da1f3ce9 results; Part A pre-declaration 6b4b93a1 before its DEV tuning e17c2869 and TEST e0e77f6f).",
    proposed_banner="Status (2026-12-04): phase 1 (H1-H3, heatmap volume allocation: no gain over the baseline), phase 2 Part A (name assignment A1: adopted into FROZEN-1) and Part B (H6 learned correction: not robust, not adopted) are scored below; this header is the unchanged pre-declaration of 2026-12-02.")

# ------------------------------------------------------------------------------------------------ C02 replication check
rep = {k: J4[k] for k in ("single", "food", "test")}
add(doc=DOC, line=57, quote=quote(57, "For all 65 DEV scenes", "max relative deviation 4.4e-16."),
    numbers="65 DEV scene-dump pairs + 29 TEST scenes; cloud max deviation 0.0 m; max relative item-volume deviation 4.4e-16",
    source_file="none committed on either branch ('4.4e-16' occurs only in the document; checked results/ and docs/ on par-tracks and on worktree-state-of-work-and-fixes @ 9e32d07d). Per-scene records are in the local mirror /tmp/heat/{single,food,test/field}/<scene>.heat.json and on the cluster ($S/heat/field/...); not in /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes.",
    source_key="cloud_max_dev_m; baseline_check.{mine,ref}",
    value_in_file=f"in the mirror: cloud_max_dev_m = 0.0 in {sum(r['n_scene_files'] for r in rep.values())} of {sum(r['n_scene_files'] for r in rep.values())} files (25 single + 40 food + 29 TEST); max |mine/ref - 1| of the item volumes {rep['single']['max_rel_dev_item_volume']:.2e} (DEV single, {rep['single']['n_items_compared']} items), {rep['food']['max_rel_dev_item_volume']:.2e} (DEV food, {rep['food']['n_items_compared']} items), {rep['test']['max_rel_dev_item_volume']:.2e} (TEST, {rep['test']['n_items_compared']} items)",
    recomputed="aggregated from the mirror files (same files the reports were built from, so not independent): results/par_claims/scripts/heat_04_replication_check.py -> results/par_claims/heat_recompute/04_replication_check.json",
    plates_only="n/a (an implementation identity check, not a performance number)",
    later_fate="No correction found. The second half of the paragraph (region emulation deviates from the baseline item volume by a median 4.0 %, p90 19.2 % over 81 items) traces to results/heat/single/extras.md (items > 5 mL, DEV only). The identity check is what makes the H2-hard row land on H0 (-0.4 [-11.8, 7.5], results/heat/single/h2.md).",
    verdict="UNTRACEABLE",
    reason="No committed file carries 0.0 m or 4.4e-16. The values do exist in the cluster outputs mirrored in /tmp/heat and agree with the sentence (94 of 94 scene files: identical cloud; item volumes within 4.4e-16), so the statement is very probably right, but a thesis cannot cite a committed file for it.",
    proposed_banner="The per-scene validation values (cloud_max_dev_m, baseline_check) are in the cluster outputs $S/heat/field/*/<scene>.heat.json and are not committed; commit an aggregate before quoting 0.0 m / 4.4e-16.")

# ------------------------------------------------------------------------------------------------ C03 H1 AUC / Brier / entropy
h = J3
TER_DEV = " / ".join("%.1f" % (t["top1"] * 100) for t in J3["dev"]["plate"]["entropy_terciles"])
TER_TEST = " / ".join("%.1f" % (t["top1"] * 100) for t in J3["test"]["plate"]["entropy_terciles"])
add(doc=DOC, line=88, quote=quote(88, "Raw per-name evidence a_k separates", "GT food points)."),
    numbers="AUC raw 0.781 -> normalised 0.885 (medians 0.817 -> 0.924; 61 % >= 0.9, 7 % < 0.7); Brier 0.295 -> 0.173; top-1 64.4 % names-only with and without normalisation; line 91: entropy terciles 74.9 / 75.8 / 42.6 % (Spearman -0.29), TEST 72.0 / 61.8 / 57.7 % (-0.15)",
    source_file="results/heat/single/diag.md; results/heat/test/diag.md",
    source_key="line 'Per-(scene, name) AUC ... (67 names): raw a_k mean 0.781 (median 0.817); cross-name normalised p_k mean 0.885 (median 0.924); names with AUC_p >= 0.9: 61 %, < 0.7: 7 %'; rows acc_food_names_only_raw = acc_food_names_only_p = 0.644 (point-weighted); brier_raw 0.295, brier_p 0.173; entropy tercile table 74.9 / 75.8 / 42.6 %, Spearman -0.291; TEST 72.0 / 61.8 / 57.7 %, -0.152",
    value_in_file="all equal (the recomputation reproduces the committed AUC line, the point-weighted cells and the tercile tables exactly)",
    recomputed="per-scene diagnostics (/tmp/heat/rep/{single,test}/diag.json) re-aggregated for all / plate / bowl scenes: results/par_claims/scripts/heat_03_h1_plates.py -> heat_recompute/03_h1_plates.json; all-scene values reproduce diag.md",
    plates_only=(f"AUC raw -> normalised: DEV plates (13 scenes, {h['dev']['plate']['auc']['n_names']} names) {h['dev']['plate']['auc']['raw_mean']:.3f} -> {h['dev']['plate']['auc']['norm_mean']:.3f}; TEST plates (15 scenes, {h['test']['plate']['auc']['n_names']} names) {h['test']['plate']['auc']['raw_mean']:.3f} -> {h['test']['plate']['auc']['norm_mean']:.3f} (all scenes 0.781 -> 0.885 / 0.742 -> 0.847). "
                 f"Top-1 names-only {h['dev']['plate']['acc_food_names_only_p']['point_weighted'] * 100:.1f} % / {h['test']['plate']['acc_food_names_only_p']['point_weighted'] * 100:.1f} %. Brier ratio normalised / raw {h['dev']['plate']['brier_p']['point_weighted'] / h['dev']['plate']['brier_raw']['point_weighted']:.2f} / {h['test']['plate']['brier_p']['point_weighted'] / h['test']['plate']['brier_raw']['point_weighted']:.2f} on plates ({h['dev']['all']['brier_p']['point_weighted'] / h['dev']['all']['brier_raw']['point_weighted']:.2f} / {h['test']['all']['brier_p']['point_weighted'] / h['test']['all']['brier_raw']['point_weighted']:.2f} all). "
                 f"Entropy terciles (line 91) on plates: DEV {TER_DEV} (Spearman {h['dev']['plate']['spearman_entropy_correct']:.2f}), TEST {TER_TEST} (Spearman {h['test']['plate']['spearman_entropy_correct']:.2f}): not monotone on TEST."),
    later_fate="No later correction. The document itself calls the entropy calibration weak (lines 180, 243: Spearman 0.185 for H2-best, n = 67; 0.106 for H3 on TEST). The same posterior (per-name rescale on, beta 3) is the evidence of the adopted A1 (docs/FROZEN_CONFIG.md row 3c).",
    verdict="OVERSTATED",
    reason=(f"The AUC, the argmax invariance and the top-1 numbers trace exactly and hold on plates. 'The Brier score halves' is not what the file says: 0.295 -> 0.173 is -41 % (ratio 0.59; TEST 0.303 -> 0.165, ratio 0.55). "
            "The next bullet (line 91, 'Entropy is a usable confidence') is stronger than the TEST plate rows allow: the terciles are not monotone and the point-level Spearman is -0.13; the document's own per-food calibration (lines 180, 243) is weak."),
    proposed_banner="Brier 0.295 -> 0.173 (-41 %); entropy flags the least certain third of points on DEV, but on TEST plates the terciles are 74.0 / 50.9 / 60.8 % (not monotone); see Calibration (section 3) for the weak per-food association.")

# ------------------------------------------------------------------------------------------------ C04 phase-1 verdict
add(doc=DOC, line=228, quote=quote(228, "**The heatmap idea, as specified here, does not beat the baseline.**"),
    numbers="DEV per-name median APE: H2 29.5, H3 24.1 vs G0 18.8, H0 owner-named 13.8; TEST 41.1 / 40.2 vs 19.9 / 12.9; paired vs G0 +22.8 [4.1, 37.5] and +20.3 [4.5, 58.5]; H0 pipeline names 96.5 / 88.9; tuned DEV -> TEST 29.5 -> 41.1, 24.1 -> 40.2",
    source_file="results/heat/single/h2.md; results/heat/single/h3.md; results/heat/test/h3.md",
    source_key="rows H2-best (chosen path / region allocation, soft), H3_l05 (pipeline item names = H3 names), G0 (pipeline names), H0 (owner-named items), H0 (pipeline item names) of the 'Per-name volume APE' tables; tuning path row 'beta: LOSO' 37.02 in single/h2.md",
    value_in_file="all quoted numbers equal (Table 1, Table 2, TEST table: 0 mismatches over the 255 cells compared, heat_07); DEV H3 vs G0 +5.3 [-6.4, 24.0] already contains 0 on the mixed set." + " Data set / arm: DEV = the 25 single-dump scenes (67 (scene, name) units, 79 scored items), TEST = 29 scenes (84 units, 101 items); masks = stock SAM 3 'single food item' dump lifted by volseg_run --masks sam, rung B, variant raw (learned correction off).",
    recomputed="H0, G0, H2-best (chosen path) and H3_l05 re-run from the row level (/tmp/heat, committed code): all-scene cells reproduce results/heat/{single,test}/h3.md; plate and bowl subsets: results/par_claims/scripts/heat_02_phase1_plates.py -> heat_recompute/02_phase1_plates.json",
    plates_only=(f"DEV plates (13 scenes, 37 names): H2-best {c(p1('dev', 'plate', H2))}, H3 {c(p1('dev', 'plate', H3P))}, G0 own {c(p1('dev', 'plate', G0P))}, H0 owner-named {c(p1('dev', 'plate', H0O))}, H0 pipeline names {c(p1('dev', 'plate', H0P))}; "
                 f"paired H2 - G0 {sg(p1d('dev', 'plate', H2, G0P))}, H3 - G0 {sg(p1d('dev', 'plate', H3P, G0P))}, H2 - H0 owner {sg(p1d('dev', 'plate', H2, H0O))}, H3 - H0 owner {sg(p1d('dev', 'plate', H3P, H0O))}, H2 - H0 pipeline names {sg(p1d('dev', 'plate', H2, H0P))}, H3 - H0 pipeline names {sg(p1d('dev', 'plate', H3P, H0P))}. "
                 f"TEST plates (15 scenes, 47 names): H2 {c(p1('test', 'plate', H2))}, H3 {c(p1('test', 'plate', H3P))}, G0 {c(p1('test', 'plate', G0P))}, H0 owner-named {c(p1('test', 'plate', H0O))}, H0 pipeline {c(p1('test', 'plate', H0P))}; "
                 f"H2 - G0 {sg(p1d('test', 'plate', H2, G0P))}, H3 - G0 {sg(p1d('test', 'plate', H3P, G0P))}, H2 - H0 owner {sg(p1d('test', 'plate', H2, H0O))}, H3 - H0 owner {sg(p1d('test', 'plate', H3P, H0O))}, H2 - H0 pipeline {sg(p1d('test', 'plate', H2, H0P))}, H3 - H0 pipeline {sg(p1d('test', 'plate', H3P, H0P))}. "
                 f"Bowls carry the gaps vs G0 (TEST bowls: H2 - G0 {sg(p1d('test', 'bowl', H2, G0P))}, H3 - G0 {sg(p1d('test', 'bowl', H3P, G0P))})."),
    later_fate="Consistent with later work: docs/FROZEN_CONFIG.md line 238 excludes A2, H2, H3 and H6 ('heatmap volume arms worse than naming by heatmap'); G0's own naming was replaced by A1 (Part A) and then by the FROZEN-1 chain A5 + P8a + A1. No correction of these rows found in COORDINATION.md.",
    verdict="HOLDS_PLATES_DIFFER",
    reason=("The sentence traces cell by cell and 'does not beat' holds on plates: H2 and H3 are worse than the oracle-identity baseline with the interval above 0 on both DEV and TEST plates. But the two comparisons it quotes lose their statistics on plates: "
            f"the TEST paired deltas vs G0 (+22.8 [4.1, 37.5], +20.3 [4.5, 58.5]) become {sg(p1d('test', 'plate', H2, G0P))} and {sg(p1d('test', 'plate', H3P, G0P))}, and 'clearly better than the baseline's own naming' (H0 pipeline names) becomes {sg(p1d('dev', 'plate', H2, H0P))} on DEV plates and {sg(p1d('test', 'plate', H2, H0P))} on TEST plates (both intervals contain 0). "
            f"On the mixed DEV set H3 vs G0 is already unresolved (+5.3 [-6.4, 24.0]). The DEV -> TEST drift is mostly bowls: H2 plates {p1('dev', 'plate', H2)[0]:.1f} -> {p1('test', 'plate', H2)[0]:.1f} (bowls {p1('dev', 'bowl', H2)[0]:.1f} -> {p1('test', 'bowl', H2)[0]:.1f}); the in-sample DEV tuning is disclosed with its leave-one-scene-out value (line 238: 37.0 % after the beta step vs 29.5 % in-sample)."),
    proposed_banner="On plates only (DEV 13 / TEST 15 scenes) H2 and H3 are not resolved from G0's own naming (TEST paired +6.3 [-5.4, 29.9] / +14.2 [-5.4, 43.7]) and are worse than oracle identity; the large paired gaps of the mixed set come from bowls.")

# ------------------------------------------------------------------------------------------------ C05 where it helps
add(doc=DOC, line=232, quote=quote(232, "Where it helps:", "(entropy; weak)."),
    numbers="plate APE 24 % DEV (H2-best plates 24.4)",
    source_file="results/heat/single/h2.md; results/heat/single/h3.md; results/heat/test/h3.md",
    source_key="'Per-name median APE by stratum' row plate: H2-best 24.4 [17.0, 54.8] (n=37); G0 (pipeline names) 17.2 [10.8, 30.7]; H0 (owner-named items) 11.8 [7.2, 19.4]; TEST plate row: H2-best 27.8, G0 21.5, H0 owner-named 13.3",
    value_in_file="24.4 [17.0, 54.8] (single/h2.md); G0 plates 17.2 and H3 plates 20.9 (single/h3.md)",
    recomputed="paired plate-only deltas: results/par_claims/scripts/heat_02_phase1_plates.py -> heat_recompute/02_phase1_plates.json",
    plates_only=(f"DEV plates H2-best {c(p1('dev', 'plate', H2))} vs G0 own naming {c(p1('dev', 'plate', G0P))} (paired {sg(p1d('dev', 'plate', H2, G0P))}), vs oracle identity {c(p1('dev', 'plate', H0O))} ({sg(p1d('dev', 'plate', H2, H0O))}), vs H0 pipeline names {c(p1('dev', 'plate', H0P))} ({sg(p1d('dev', 'plate', H2, H0P))}); "
                 f"TEST plates {c(p1('test', 'plate', H2))} vs {c(p1('test', 'plate', G0P))} ({sg(p1d('test', 'plate', H2, G0P))}), vs {c(p1('test', 'plate', H0O))} ({sg(p1d('test', 'plate', H2, H0O))}), vs {c(p1('test', 'plate', H0P))} ({sg(p1d('test', 'plate', H2, H0P))})."),
    later_fate="Not revised. docs/FROZEN_CONFIG.md line 238 lists the heatmap volume arms as excluded.",
    verdict="OVERSTATED",
    reason=("'Where it helps' needs the heatmap volume arm to beat something on plates, and it does not: the plate point estimate is above G0's own naming and well above oracle identity on both splits (DEV 24.4 vs 17.2 vs 11.8; TEST 27.8 vs 21.5 vs 13.3, paired vs oracle identity +12.5 [5.8, 41.1] and +14.6 [7.8, 38.1]). "
            "'About the same level as the baseline's own naming' holds only if the baseline means G0 and the interval (+7.1 [-3.2, 31.0]) is read as a tie; against H0's pipeline names it is also unresolved (-19.5 [-62.2, 5.3]). The entropy half of the sentence is already hedged ('weak')."),
    proposed_banner="No arm of this study helps on plates: H2-best is 7 points above G0's own naming and 12 above oracle identity (DEV plates 24.4 / 17.2 / 11.8; TEST plates 27.8 / 21.5 / 13.3).")

# ------------------------------------------------------------------------------------------------ C06 adoption rule
add(doc=DOC, line=304, quote=quote(304, "Paired per-name APE deltas on TEST:", "DEV: A1 vs Hungarian -2.6 [-12.3, 0.2]."),
    numbers="TEST: A1 vs own names -74.9 [-87.7, -22.3]; A1 vs Hungarian -5.5 [-18.3, -1.0], accuracy +17.8 pp [4.2, 30.3]; A2 vs Hungarian -4.4 [-17.4, 0.4] (accuracy +15.8 [1.1, 29.4]); DEV A1 vs Hungarian -2.6 [-12.3, 0.2]",
    source_file="results/heat/names/test.md; results/heat/names/dev.md",
    source_key="test.md 'adoption rule (pre-declared)' lines for A1 / A2 and the 'd name vs ...' columns; dev.md column 'd name vs H0 geometric Hungarian renaming' row A1",
    value_in_file="all equal (-74.9 [-87.7, -22.3]; -5.5 [-18.3, -1.0]; accuracy 17.8 [4.2, 30.3]; A2 -4.4 [-17.4, 0.4], 15.8 [1.1, 29.4]; DEV -2.6 [-12.3, 0.2])",
    recomputed="frozen A1 / A2 / A3 and the comparators re-run on the 25 DEV and 29 TEST scenes with the committed code: TEST rows equal results/heat/names/test.json to 0.0 (all arms, all scene vectors), every cell of dev.md and test.md equal; plate subset: results/par_claims/scripts/heat_01_names_plates.py -> heat_recompute/01_names_plates.json",
    plates_only=(f"TEST plates (15 scenes; 57 items, 47 names): A1 - Hungarian per-name APE {sg(pp('test', 'plate', A1, HU)['name_ape_paired_delta_of_medians'])}, accuracy {sg(pp('test', 'plate', A1, HU)['acc_paired_delta_of_means_pp'])} pp (A1 {c(pa('test', 'plate', A1)['acc'])} vs Hungarian {c(pa('test', 'plate', HU)['acc'])}); "
                 f"A2 - Hungarian {sg(pp('test', 'plate', A2, HU)['name_ape_paired_delta_of_medians'])}, {sg(pp('test', 'plate', A2, HU)['acc_paired_delta_of_means_pp'])} pp; A1 - own names {sg(pp('test', 'plate', A1, OW)['name_ape_paired_delta_of_medians'])}. "
                 f"DEV plates (13 scenes; 43 items, 37 names): A1 - Hungarian {sg(pp('dev', 'plate', A1, HU)['name_ape_paired_delta_of_medians'])}, accuracy {sg(pp('dev', 'plate', A1, HU)['acc_paired_delta_of_means_pp'])} pp. "
                 f"TEST bowls: {sg(pp('test', 'bowl', A1, HU)['name_ape_paired_delta_of_medians'])}, accuracy {sg(pp('test', 'bowl', A1, HU)['acc_paired_delta_of_means_pp'])} pp (the TEST accuracy gain is carried by plates)."),
    later_fate="Rule met and A1 adopted (docs/FROZEN_CONFIG.md step 9). The same frozen A1 on the P8a-filtered dump: TEST 89.1 -> 94.1 % (+5.0 [-2.3, 13.3], n.s.), DEV (the 40-scene DEV set of that study) 94.3 -> 98.4 % (docs/SAM_PROMPTING.md lines 84, 98; COORDINATION.md line 386). TEST scenes were scored by several later studies and the planner saw them before composing FROZEN-1 (docs/CONFIRM_PREREG.md line 33); A1's own configuration was frozen before TEST (pre-declaration 6b4b93a1, DEV tuning e17c2869, TEST e0e77f6f).",
    verdict="HOLDS",
    reason=("Traces exactly and the plate-only recomputation is at least as strong: on TEST plates the paired APE interval still excludes 0 and the accuracy gain is larger (+29.8 pp) than on the mixed set (+17.8 pp). "
            "Selection: A1's configuration was chosen on the 25 DEV scenes (72-configuration grid, flat: spread 25.8-26.9 capped mean APE; leave-one-scene-out 91.1 % / 14.6 % in dev.md), so the DEV row is in-sample and says so; the adoption rule is evaluated on TEST, frozen and scored once. "
            "DEV alone is not significant for the APE delta (-2.6 [-12.3, 0.2]; plates -1.7 [-16.1, 0.0]), as the document states."),
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------ C07 Part A headline
add(doc=DOC, line=306, quote=quote(306, "(1) **The heatmap names the SAM instances almost as well as the oracle**", "the oracle-identity ceiling (13.8 / 12.9)."),
    numbers="name-to-instance accuracy 63 % -> 94 % DEV, 60 % -> 89 % TEST (ceiling 98.7 / 100); per-name APE 96.5 -> 14.5 DEV, 88.9 -> 13.9 TEST; ceiling 13.8 / 12.9",
    source_file="results/heat/names/dev.md; results/heat/names/test.md",
    source_key="arm table rows H0 own names, A1 (heatmap evidence, frozen), H0 oracle identity (CEILING): columns name-to-instance accuracy and per-name APE median",
    value_in_file="63.3 [53.0, 73.5] -> 93.7 [86.1, 100.0] (ceiling 98.7) DEV; 60.4 [51.5, 68.9] -> 89.1 [78.8, 97.2] (ceiling 100) TEST; 96.5 -> 14.5 [10.2, 22.9] (ceiling 13.8) DEV; 88.9 -> 13.9 [10.2, 18.3] (ceiling 12.9) TEST." + " Data set / arm: DEV = the 25 single-dump scenes (67 (scene, name) units, 79 scored items), TEST = 29 scenes (84 units, 101 items); masks = stock SAM 3 'single food item' dump lifted by volseg_run --masks sam, rung B, variant raw (learned correction off).",
    recomputed="same re-run as C06 (heat_01_names_plates.py): every cell reproduced, plate subset below",
    plates_only=(f"DEV plates (43 items, 37 names): accuracy {c(pa('dev', 'plate', OW)['acc'])} -> {c(pa('dev', 'plate', A1)['acc'])} (ceiling 100; A1 - ceiling {sg(pp('dev', 'plate', A1, OR)['acc_paired_delta_of_means_pp'])} pp), per-name APE {c(pa('dev', 'plate', OW)['name_ape_median'])} -> {c(pa('dev', 'plate', A1)['name_ape_median'])} (ceiling {pa('dev', 'plate', OR)['name_ape_median'][0]:.1f}; A1 - ceiling {sg(pp('dev', 'plate', A1, OR)['name_ape_paired_delta_of_medians'])}). "
                 f"TEST plates (57 items, 47 names): {c(pa('test', 'plate', OW)['acc'])} -> {c(pa('test', 'plate', A1)['acc'])} (A1 - ceiling {sg(pp('test', 'plate', A1, OR)['acc_paired_delta_of_means_pp'])} pp), APE {c(pa('test', 'plate', OW)['name_ape_median'])} -> {c(pa('test', 'plate', A1)['name_ape_median'])} (ceiling {pa('test', 'plate', OR)['name_ape_median'][0]:.1f}; A1 - ceiling {sg(pp('test', 'plate', A1, OR)['name_ape_paired_delta_of_medians'])})."),
    later_fate="All of it is conditional on the oracle name set and counts (the document says so at line 310; docs/FROZEN_CONFIG.md line 61: 'the 94 / 89 % are conditional on a correct set'). The accuracy convention (strict rows, missed = wrong, exact names) differs from the other studies' (docs/CONFIRM_PREREG.md line 144: 'not interchangeable').",
    verdict="HOLDS_PLATES_DIFFER",
    reason=("Every quoted number traces and A1's own level is the same on plates (13.0 / 13.9, within +1.2 / +0.6 points of the ceiling). What differs is the 'before' value: the pipeline's own names are right on 67.4 % / 56.1 % of plate items (not 63 / 60) and their per-name APE on plates is 43.8 % / 64.0 % (not 96.5 / 88.9), because nearly every bowl item is misnamed (bowl APE 100 / 89.7). "
            "'Almost as well as the oracle' is a volume statement: in accuracy A1 is 7.0 (DEV) and 8.8 (TEST) points below the ceiling on plates (paired interval up to 0.0), and the mean per-name APE (23.4 vs 19.1 on TEST) shows the swaps. DEV values are in-sample (LOSO 91.1 % / 14.6 %)."),
    proposed_banner="Plates only: the pipeline's own names are right on 67.4 % (DEV) / 56.1 % (TEST) of items with per-name APE 43.8 % / 64.0 %; A1 gets 93.0 % / 91.2 % and 13.0 % / 13.9 % (ceiling 11.8 % / 13.3 %), all with the oracle names and counts given.")

# ------------------------------------------------------------------------------------------------ C08 A2
add(doc=DOC, line=306, quote=quote(306, "(5) **The A2 priors do not help**", "Not recommended."),
    numbers="tuned A2 13.8 / 15.1 % APE at accuracy 86 / 87 %; A2 LOSO 84.8 % / 16.6 %; A2 grid median far above A1 (34.9 vs 25.8 capped mean)",
    source_file="results/heat/names/dev.md; results/heat/names/test.md",
    source_key="A2 rows (13.8 [10.2, 22.3] / 86.1; 15.1 [11.3, 25.3] / 87.1), 'A2 LOSO' row (84.8 / 16.6), 'A2 grid spread: min 25.7, median 34.9, max 41.9; zero-prior corner 25.8'",
    value_in_file="all equal",
    recomputed="plate subset of the same re-run (heat_01_names_plates.py)",
    plates_only=(f"A2 accuracy on plates DEV {c(pa('dev', 'plate', A2)['acc'])}, TEST {c(pa('test', 'plate', A2)['acc'])} vs A1 {pa('dev', 'plate', A1)['acc'][0]:.1f} / {pa('test', 'plate', A1)['acc'][0]:.1f}; median per-name APE A2 {c(pa('dev', 'plate', A2)['name_ape_median'])} DEV, {c(pa('test', 'plate', A2)['name_ape_median'])} TEST vs A1 {pa('dev', 'plate', A1)['name_ape_median'][0]:.1f} / {pa('test', 'plate', A1)['name_ape_median'][0]:.1f}; "
                 f"A2 - Hungarian on TEST plates {sg(pp('test', 'plate', A2, HU)['name_ape_paired_delta_of_medians'])}."),
    later_fate="FROZEN-1 uses A1 only (docs/FROZEN_CONFIG.md line 238). On nightgen A2 is behind on val (96.1 % vs 99.5 %) and nominally ahead on held-out (86.4 % vs 85.5 %, 20.4 vs 21.4 APE, intervals overlapping; results/heat/names/ng_full.md @ 9e32d07d), which line 387 reports.",
    verdict="HOLDS",
    reason="A2 is below A1 in accuracy on both DEV and TEST (also on plates) and not different in volume; its lower plate median APE on DEV (10.2 vs 13.0) rests on 37 names and wide intervals. The selection rule (in-sample capped mean APE) picked a lower-accuracy configuration, which the document reports (Deviations (b)). The later nightgen data do not overturn the decision (held-out A2 is nominally ahead, val behind).",
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------ C09 kcal
add(doc=DOC, line=308, quote=quote(308, "per-name kcal APE 83.0", "with the ceiling at 14.2 / 16.1)"),
    numbers="per-name kcal APE 83.0 -> 29.1 DEV, 74.5 -> 32.5 TEST (ceiling 24.2 / 31.1; Hungarian 34.0 / 35.7); per-scan kcal DEV 37.8 -> 15.4, TEST 19.2 -> 20.4 (ceiling 14.2 / 16.1)",
    source_file="results/heat/names/dev.md; results/heat/names/test.md",
    source_key="columns 'per-name kcal APE %' and 'per-scan kcal APE %' of the arm table (rows H0 own names, Hungarian, A1, ceiling)",
    value_in_file="83.0 [35.6, 100.0] -> 29.1 [21.3, 36.5], ceiling 24.2, Hungarian 34.0 (DEV); 74.5 -> 32.5 [25.8, 36.3], ceiling 31.1, Hungarian 35.7 (TEST); per-scan 37.8 -> 15.4, ceiling 14.2 (DEV); 19.2 -> 20.4, ceiling 16.1 (TEST)",
    recomputed="same re-run (heat_01_names_plates.py; kcal lookups read from /home/nate/Thesis/data, the work tree has no data/nutrition_local.csv): TEST per-name and per-scan kcal vectors equal results/heat/names/test.json to 0.0",
    plates_only=(f"per-name kcal APE on plates: DEV (37 names) own names {c(pa('dev', 'plate', OW)['kname_median'])} -> A1 {c(pa('dev', 'plate', A1)['kname_median'])} (ceiling {pa('dev', 'plate', OR)['kname_median'][0]:.1f}, Hungarian {pa('dev', 'plate', HU)['kname_median'][0]:.1f}; A1 - Hungarian {sg(pp('dev', 'plate', A1, HU)['kname_paired_delta_of_medians'])}); "
                 f"TEST (47 names) {c(pa('test', 'plate', OW)['kname_median'])} -> {c(pa('test', 'plate', A1)['kname_median'])} (ceiling {pa('test', 'plate', OR)['kname_median'][0]:.1f}, Hungarian {pa('test', 'plate', HU)['kname_median'][0]:.1f}; A1 - Hungarian {sg(pp('test', 'plate', A1, HU)['kname_paired_delta_of_medians'])})."),
    later_fate="docs/FROZEN_CONFIG.md 8.2 item 4: the kcal truth (MetaFood3D sheet) 'is circular with the FNDDS table', an optimistic number (paired differences between names are unaffected). End-to-end: per-plate kcal APE 21.8 % FROZEN1 vs 32.0 % BASE on the 21-plate DEV dry run, not resolved at N = 21 (docs/FROZEN_CONFIG.md 8.2).",
    verdict="HOLDS_PLATES_DIFFER",
    reason=("The cells trace exactly. On plates the own-names baseline is far less bad on DEV (34.0 % rather than 83.0 % per-name kcal APE) and A1's edge over the Hungarian renaming is within the interval on both splits (-6.0 [-14.4, 0.0] DEV, -2.1 [-16.4, 0.0] TEST); only the ranking against own names survives. "
            "The sentence 'Per-scan total kcal changes little (DEV 37.8 -> 15.4, ...)' contradicts its own DEV numbers (-22 points); the document's reading (own-names arm drops unassigned items, totals insensitive to swaps) fits TEST (19.2 -> 20.4) only."),
    proposed_banner="Per-name kcal APE on plates: own names 34.0 % DEV / 77.6 % TEST, A1 23.8 % / 30.9 %, Hungarian 29.9 % / 33.0 % (A1 - Hungarian not resolved); per-scan kcal changes by 22 points on DEV, so it is not a naming metric but not 'little' either.")

# ------------------------------------------------------------------------------------------------ C10 recommendation
add(doc=DOC, line=310, quote=quote(310, "**Recommendation: adopt A1**", "Not adopted: A2, the heatmap volume arms H2 / H3."),
    numbers="adopt A1; not A2, H2, H3; needs oracle names and per-name counts; about 4-6 minutes per scene",
    source_file="docs/FROZEN_CONFIG.md (step 9, row 3c, line 61, section 8.2, line 238); results/heat/names/frozen.json",
    source_key="FROZEN-1 step 9 'A1'; configuration row 3c {agg p, beta 3, d0 0, no bimodal split, no non-food threshold}; input-conditions row 'A1'; excluded-arms row 'A2 priors, H6 / H2 / H3 heatmap volume'",
    value_in_file="A1 is step 9 of FROZEN-1 on the P8a-filtered dump with the A5 name set and counts; A2, H2, H3, H6 are listed as excluded",
    recomputed=None,
    plates_only=(f"plate stratum supports the recommendation: TEST plates A1 {pa('test', 'plate', A1)['acc'][0]:.1f} % accuracy vs Hungarian {pa('test', 'plate', HU)['acc'][0]:.1f} % and own names {pa('test', 'plate', OW)['acc'][0]:.1f} %; DEV plates {pa('dev', 'plate', A1)['acc'][0]:.1f} % vs {pa('dev', 'plate', HU)['acc'][0]:.1f} % / {pa('dev', 'plate', OW)['acc'][0]:.1f} %; "
                 "the DEV dry run of the composed chain is plates only (21 plates, 66 items)."),
    later_fate=("Adopted: docs/FROZEN_CONFIG.md step 9, row 3c, hash of results/heat/names/frozen.json. Conditions changed: in FROZEN-1 the name set and counts come from the A5 namer, not the oracle (docs/FROZEN_CONFIG.md line 61: A1 'fixes placement, not naming'; the 94 / 89 % 'are conditional on a correct set'); on the 21-plate DEV dry run A5's name set equals the GT name set in 5 of 21 scenes, the oracle-name arms ORN_T0 / ORN_T2 (P8a + A1) reach 97.0 / 100 % right-name-on-right-item and the chain with A5 names 71.2 % (price) / 59.1 % (exact) (docs/FROZEN_CONFIG.md 8.2, results/frozen/dev). "
                "A1 also ran on real photos only in a simplified 2D form (docs/REAL_CHECK.md 3(e), 4 item-scan cells, correct). COORDINATION.md lines 69, 386, 911."),
    verdict="HOLDS",
    reason="The recommendation was adopted as written and the document states its precondition (oracle names and counts). The numbers behind it hold on plates (accuracy gain over the hard-vote renaming larger on TEST plates). The thesis must quote the accuracy together with that condition: the end-to-end chain does not have oracle names.",
    proposed_banner="Adopted as step 9 of FROZEN-1 (docs/FROZEN_CONFIG.md); the 94 % / 89 % are conditional on the oracle name set and counts, and in the DEV dry run of the composed chain (21 plates, 66 items) right-name-on-right-item is 71.2 % (price) with A5 names against 97-100 % with oracle names and counts.")

# ------------------------------------------------------------------------------------------------ C11 nightgen snapshot
s_val_pl = snap_cell(r"## nightgen val \(s92xxxx\): 60 scenes\n", "### name-to-instance accuracy % by stratum", A1, -3)
s_held_pl = snap_cell(r"## nightgen held-out \(s93xxxx\): 59 scenes\n", "### name-to-instance accuracy % by stratum", A1, -3)
add(doc=DOC, line=325, quote=quote(325, "Name accuracy (own names / Hungarian renaming", "100; held-out 41.4 / 66.2 / **87.3** [80.0, 93.6] / 100.") + " [...] " + quote(325, "So Part A's verdict holds on 119 fresh scenes", "weakly prompted names)."),
    numbers="val 72.4 / 78.5 / 100.0 [100, 100] / 100; held-out 41.4 / 66.2 / 87.3 [80.0, 93.6] / 100 (own / Hungarian / A1 / ceiling); 119 scenes",
    source_file="results/heat/names/ng_snapshot1.md (committed on both branches)",
    source_key="'nightgen val (s92xxxx): 60 scenes' and 'nightgen held-out (s93xxxx): 59 scenes' arm tables, accuracy column",
    value_in_file="72.4 / 78.5 / 100.0 [100.0, 100.0] / 100.0 (val, 181 items); 41.4 / 66.2 / 87.3 [80.0, 93.6] / 100.0 (held-out, 157 items); paired -2.8 [-5.2, -0.8] / -2.9 [-10.9, 1.9]; all equal to the quote",
    recomputed=None,
    plates_only=f"snapshot plate stratum: A1 accuracy val plates {s_val_pl}, held-out plates {s_held_pl}; full-set plate values in claim C14",
    later_fate="Superseded by the section 'Full nightgen set' (lines 373-387, commit 9e32d07d): the same frozen A1 on the complete sets gives 99.5 % (127 val scenes, 383 items) and 85.5 % (125 held-out scenes, 339 items); COORDINATION.md line 512. Line 325 carries no pointer to it.",
    verdict="SUPERSEDED",
    reason="The numbers are the snapshot's and trace exactly, but the snapshot covered 119 of the 252 val / held-out scenes; the complete sets are reported 60 lines further down and differ (held-out 87.3 -> 85.5, val 100.0 -> 99.5). A thesis must quote the full-set rows.",
    proposed_banner="Snapshot of 2026-12-03 (119 scenes); superseded by the full val / held-out sets in the section 'Full nightgen set' (A1 99.5 % and 85.5 % on 252 scenes).")

# ------------------------------------------------------------------------------------------------ C12 H6 bar not robustly beaten
add(doc=DOC, line=362, quote=quote(362, "(1) **The bar is not robustly beaten.**", "for the DEV-trained model, val."),
    numbers="H6-I vs bar: DEV leave-scene-out +0.5 [-6.8, 5.8] per name, per item -1.8 [-8.5, 2.0]; nightgen val (39-scene model) +2.8 [-0.1, 6.1]; held-out -10.8 [-14.8, -6.8] per name, -7.9 [-13.1, -5.4] per item; DEV-trained val -2.8 [-4.6, -0.6], held-out -11.1 [-14.6, -6.3]",
    source_file="results/heat/h6/dev.md; results/heat/h6/xfer_ngtrain39_to_nightgen.md; results/heat/h6/xfer_dev_to_nightgen_nn.md",
    source_key="dev.md 'leave-scene-out, dump single' H6-I row and per-item table; xfer_ngtrain39 blocks ngval / ngheld; xfer_dev_to_nightgen_nn blocks ngval / ngheld",
    value_in_file="all equal (dev.md single: 15.0 [10.7, 21.7], +0.5 [-6.8, 5.8], item -1.8 [-8.5, 2.0]; ng39: val 14.6 +2.8 [-0.1, 6.1], held-out 13.0 -10.8 [-14.8, -6.8], item -7.9 [-13.1, -5.4]; DEV-trained: val 9.0 -2.8 [-4.6, -0.6], held-out 12.9 -11.1 [-14.6, -6.3])",
    recomputed="H6 scorer (committed code) re-run from the sample pickles and frozen predictions: DEV pilot, TEST for the 39-scene, DEV-trained and 298-scene models, nightgen val / held-out for the 298-scene models: every committed cell equal; plate subsets: results/par_claims/scripts/heat_05_h6_plates.py -> heat_recompute/05_h6_plates.json (the 39-scene nightgen run's sample pickles were replaced by the full-set ones, so its plate rows cannot be rebuilt)",
    plates_only=(f"H6-I minus bar (per-name APE) on plates: DEV leave-scene-out (13 scenes, 37 names) {sg(h6('dev_single_loso', 'plate', H6I, 'paired_vs_bar'))} (bias-only {sg(h6('dev_single_loso', 'plate', BIAS, 'paired_vs_bar'))}); 298-scene models: nightgen val plates (64 scenes, 194 names) {sg(h6('ng298_ngval', 'plate', H6I, 'paired_vs_bar'))}, held-out plates (64 scenes, 168 names) {sg(h6('ng298_ngheld', 'plate', H6I, 'paired_vs_bar'))} (bias-only {sg(h6('ng298_ngheld', 'plate', BIAS, 'paired_vs_bar'))}); "
                 f"TEST plates (15 scenes, 47 names): 39-scene model {sg(h6('test29_ngtrain39', 'plate', H6I, 'paired_vs_bar'))}, DEV-trained {sg(h6('test29_devtrained', 'plate', H6I, 'paired_vs_bar'))}, 298-scene {sg(h6('test29_ng298', 'plate', H6I, 'paired_vs_bar'))}."),
    later_fate="FROZEN-1 keeps the learned correction off in every arm (docs/FROZEN_CONFIG.md section 9, first row; line 238 lists H6); the corrfit audit reaches the same reading (results/par_claims/corrfit.md: a global bias is the floor). COORDINATION.md lines 513, 555.",
    verdict="HOLDS",
    reason=(f"Cells trace exactly. The pre-declared rule (upper CI < 0) is met only on held-out and, for the DEV-trained model, val, as written; on plates the same pattern holds (unresolved on DEV, val and TEST, resolved on held-out where the bias-only constant already removes about 70 % of the gain). "
            f"'Worse than doing nothing on nightgen val (+2.8 [-0.1, 6.1])' is a point estimate: the interval touches 0. The held-out set is the shape-biased one: median ln(GT / frozen pipeline) is {J6['ng_heldout_full']['all']['median_ln_gt_over_pipeline']:.3f} on the full held-out set (plates {J6['ng_heldout_full']['plate']['median_ln_gt_over_pipeline']:.3f}) against {J6['ng_val_full']['all']['median_ln_gt_over_pipeline']:.3f} on val and {J6['dev_single']['all']['median_ln_gt_over_pipeline']:.3f} on DEV (recomputed, heat_06; the document's -0.18 / -0.04 / -0.05 appear at line 325 for the 59 / 60-scene snapshot and are in no committed file). "
            "The 'DEV-selected design' caveat is stated in the document (line 320)."),
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------ C13 H6 TEST not retrieved
add(doc=DOC, line=364, quote=quote(364, "**RESULT STATUS: NOT RETRIEVED.**", "no H6 number on TEST exists in this document."),
    numbers="no H6 number on TEST in the document",
    source_file="results/heat/h6/test_ngtrain.md and test_dev.md (commit 7a176626, 2026-12-03 09:40; the status text is commit c45cfba1, 2026-12-03 01:04); results/heat/h6/test_full_gbm.md and test_full_nn.md @ 9e32d07d",
    source_key="'test (29 scenes)' tables: row H6-I corrected (GBM), paired delta vs A1 + frozen pipeline volume",
    value_in_file="TEST (29 scenes, 84 names), H6-I minus bar: +2.1 [-4.1, 6.0] (nightgen-39-trained), +2.0 [-2.8, 8.4] (DEV-trained), -0.5 [-4.2, 4.5] (298-scene); per item +1.5 [-4.4, 5.5] / -0.2 [-4.5, 3.8] / -0.9 [-6.7, 4.8]",
    recomputed="all three TEST tables re-scored from the pickles and predictions: every cell equal (heat_05_h6_plates.py)",
    plates_only=(f"TEST plates (15 scenes, 47 names), H6-I minus bar: 39-scene model {sg(h6('test29_ngtrain39', 'plate', H6I, 'paired_vs_bar'))}, DEV-trained {sg(h6('test29_devtrained', 'plate', H6I, 'paired_vs_bar'))}, 298-scene model {sg(h6('test29_ng298', 'plate', H6I, 'paired_vs_bar'))}."),
    later_fate="The expectation in the same paragraph ('H6-I was neutral to slightly worse than the bar') matches the retrieved result. The longer version of the document reports the 298-scene TEST row (lines 395-400) but leaves this paragraph unchanged, so the document contradicts itself.",
    verdict="SUPERSEDED",
    reason="Results were committed about 8.5 hours after the status text was written (7a176626) and the 550-scene section (9e32d07d) reports one of the three TEST sets; the paragraph was never updated. None of the three TEST sets beats the bar.",
    proposed_banner="H6 TEST retrieved (results/heat/h6/test_{ngtrain,dev}.md): H6-I minus the bar, per-name APE, +2.1 [-4.1, 6.0] (nightgen-39-trained), +2.0 [-2.8, 8.4] (DEV-trained); -0.5 [-4.2, 4.5] for the 298-scene model (section 'Full nightgen set'): not better than A1 + frozen volume.")

# ------------------------------------------------------------------------------------------------ C14 full nightgen Part A
vp_a = ng_cell(r"## nightgen val, recipe all: 127 scenes\n", "### name-to-instance accuracy % by stratum", A1, -3)
vp_h = ng_cell(r"## nightgen val, recipe all: 127 scenes\n", "### name-to-instance accuracy % by stratum", HU, -3)
hp_a = ng_cell(r"## nightgen held-out, recipe all: 125 scenes\n", "### name-to-instance accuracy % by stratum", A1, -3)
hp_h = ng_cell(r"## nightgen held-out, recipe all: 125 scenes\n", "### name-to-instance accuracy % by stratum", HU, -3)
vp_n = ng_cell(r"## nightgen val, recipe all: 127 scenes\n", "### per-name volume APE median % by stratum", A1, -3)
vp_o = ng_cell(r"## nightgen val, recipe all: 127 scenes\n", "### per-name volume APE median % by stratum", OR, -3)
hp_n = ng_cell(r"## nightgen held-out, recipe all: 125 scenes\n", "### per-name volume APE median % by stratum", A1, -3)
hp_o = ng_cell(r"## nightgen held-out, recipe all: 125 scenes\n", "### per-name volume APE median % by stratum", OR, -3)
hp_hn = ng_cell(r"## nightgen held-out, recipe all: 125 scenes\n", "### per-name volume APE median % by stratum", HU, -3)
add(doc=NGDOC, line=387,
    quote=quote(387, "Accuracy gain over the Hungarian renaming:", "(held-out)") + " [...] " + quote(387, "A1 reaches the oracle-identity volume on val", "(21.4 vs 20.2).") + " [...] " + quote(387, "On fresh, much larger data than DEV / TEST", "85.5 held-out)."),
    numbers="accuracy gain over Hungarian +27.9 pp [21.3, 34.9] val, +18.3 pp [11.5, 24.9] held-out; A1 10.9 vs ceiling 10.9 (val), 21.4 vs 20.2 (held-out); A1 99.5 % val, 85.5 % held-out",
    source_file="results/heat/names/ng_full.md @ 9e32d07d",
    source_key="blocks 'nightgen val, recipe all: 127 scenes' and 'nightgen held-out, recipe all: 125 scenes': arm tables and the two 'A1 vs Hungarian renaming' lines",
    value_in_file="99.5 [98.3, 100.0] (383 items) and 85.5 [80.4, 90.4] (339 items); APE 10.9 [8.5, 12.5] = ceiling 10.9 [8.6, 12.3], held-out 21.4 [19.4, 25.9] vs ceiling 20.2 [16.5, 22.0]; +27.9 pp [21.3, 34.9], +18.3 pp [11.5, 24.9]; the log entry (COORDINATION.md line 512) repeats them",
    recomputed=None,
    plates_only=(f"val plates (64 scenes, 227 items, 194 names): A1 accuracy {vp_a} vs Hungarian {vp_h}; per-name APE A1 {vp_n} vs ceiling {vp_o}. Held-out plates (64 scenes, 202 items, 168 names): A1 {hp_a} vs Hungarian {hp_h}; per-name APE A1 {hp_n} vs ceiling {hp_o} (3.4 above, not 1.2) and Hungarian {hp_hn}. "
                 "Plate-only paired intervals cannot be recomputed: the nightgen heat fields exist only on cluster scratch (the local mirror holds the H6 sample pickles, not the fields)."),
    later_fate="COORDINATION.md line 512 repeats the numbers. P8a raises A1's evidence on the DEV / TEST scenes (docs/SAM_PROMPTING.md); FROZEN-1 runs A1 on the P8a dump.",
    verdict="HOLDS_PLATES_DIFFER",
    reason=("Every number traces (ng_full.md @ 9e32d07d; 0 differences against the log entry). A1 is frozen, never refit, and nightgen val / held-out were not used to select it (val was used to choose among H6 families only). 'Fresh' means new scenes of the same generator and asset pool, not new food categories (DEV categories overlap nightgen val / held-out, line 362) and synthetic. "
            "On plates the accuracy gain over the Hungarian renaming is larger than on the mixed set (held-out 84.2 vs 61.9 = 22.3 points, unpaired, against 18.3), but the gap to the oracle-identity volume on held-out plates is 3.4 points (23.7 vs 20.3), not 1.2."),
    proposed_banner="Held-out plates only: A1 84.2 % accuracy vs 61.9 % (Hungarian), per-name APE 23.7 % vs ceiling 20.3 % (the 1.2-point gap to the ceiling is for plates and bowls together).")

# ------------------------------------------------------------------------------------------------ C15 H6 298 scenes
add(doc=NGDOC, line=400, quote=quote(400, "**Same answer at 298 scenes as at 39", "does not transfer to val or TEST.**"),
    numbers="H6-I vs bar (per name): 298 scenes val -0.7 [-3.0, 2.2], held-out -8.1 [-11.8, -5.3], TEST -0.5 [-4.2, 4.5]; 39 scenes val +2.8, held-out -10.8",
    source_file="results/heat/h6/full_gbm_by_recipe.md; results/heat/h6/test_full_gbm.md; results/heat/h6/xfer_ngtrain39_to_nightgen.md (the first two @ 9e32d07d)",
    source_key="blocks 'ngval, recipe all (127 scenes)', 'ngheld, recipe all (125 scenes)', 'test (29 scenes)': row H6-I corrected (GBM) and bias-only correction",
    value_in_file="val 10.2 (-0.7 [-3.0, 2.2]), held-out 13.3 (-8.1 [-11.8, -5.3]), TEST 13.5 (-0.5 [-4.2, 4.5]); bias-only -0.6 / -5.7 / -0.2; per item val -1.1 [-3.3, 1.2], held-out -8.2 [-11.1, -5.6], TEST -0.9 [-6.7, 4.8]",
    recomputed="re-scored from the sample pickles and frozen predictions: every committed cell equal; plate subsets: heat_05_h6_plates.py -> heat_recompute/05_h6_plates.json",
    plates_only=(f"per-name on plates: val {sg(h6('ng298_ngval', 'plate', H6I, 'paired_vs_bar'))} (bias-only {sg(h6('ng298_ngval', 'plate', BIAS, 'paired_vs_bar'))}), held-out {sg(h6('ng298_ngheld', 'plate', H6I, 'paired_vs_bar'))} (bias-only {sg(h6('ng298_ngheld', 'plate', BIAS, 'paired_vs_bar'))}), TEST {sg(h6('test29_ng298', 'plate', H6I, 'paired_vs_bar'))} (bias-only {sg(h6('test29_ng298', 'plate', BIAS, 'paired_vs_bar'))}); "
                 f"per item (frozen -> H6-I) on plates: val {h6i('ng298_ngval', 'plate', 'frozen pipeline')[0]:.1f} -> {h6i('ng298_ngval', 'plate', 'H6-I corrected')[0]:.1f} ({sg(h6i('ng298_ngval', 'plate', 'H6-I corrected', 'paired_vs_frozen'))}), held-out {h6i('ng298_ngheld', 'plate', 'frozen pipeline')[0]:.1f} -> {h6i('ng298_ngheld', 'plate', 'H6-I corrected')[0]:.1f} ({sg(h6i('ng298_ngheld', 'plate', 'H6-I corrected', 'paired_vs_frozen'))}), TEST {h6i('test29_ng298', 'plate', 'frozen pipeline')[0]:.1f} -> {h6i('test29_ng298', 'plate', 'H6-I corrected')[0]:.1f} ({sg(h6i('test29_ng298', 'plate', 'H6-I corrected', 'paired_vs_frozen'))})."),
    later_fate="FROZEN-1 keeps the learned correction off (docs/FROZEN_CONFIG.md section 9 and line 238). COORDINATION.md line 513 repeats the numbers.",
    verdict="HOLDS",
    reason=("Traces exactly and reproduces from the row level. The 'bias repair that does not transfer' reading is supported on plates: gain on held-out only, none on val or TEST, and the bias-only constant has the same signs. "
            "Caveats: TEST was scored by every arm of the frozen families, more than the pre-declared 'selected model, once' (line 322; disclosed at line 400); the 'bias repair' explanation (shape-dependent over-estimate on held-out items) rests on one set, and the statement 'held-out set is 5 chicken-family categories out of 9' (line 362) could not be checked from committed files."),
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------ checks and output
assert len(claims) == 15, len(claims)
for i, cl in enumerate(claims, 1):
    cl["id"] = f"heat-C{i:02d}"
one_line = "A1 (heatmap name assignment, oracle names and counts) reaches 89-94 % name accuracy and is adopted in FROZEN-1; heatmap volume allocation and learned H6 correction do not beat the baseline."
assert len(one_line.split()) <= 30, len(one_line.split())
order = ["id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner"]
out = {"study": "heat",
       "docs": ["docs/HEATMAP_CONSENSUS.md (committed longer version: 433 lines, commit 9e32d07d on branch worktree-state-of-work-and-fixes; lines 1-371 are identical to the 371-line copy committed on par-tracks, lines 372-433 are the 'Full nightgen set' section)"],
       "status": "adopted",
       "one_line": one_line,
       "claims": [{k: cl[k] for k in order} for cl in claims]}
(REPO / "results/par_claims/heat.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

cnt = {v: sum(1 for cl in claims if cl["verdict"] == v) for v in ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]}
ncell = sum(v["cells_checked"] for v in J7.values())
nmis = sum(len(v["mismatches"]) for v in J7.values())
summary = [
    f"- heat (docs/HEATMAP_CONSENSUS.md, committed longer version @ 9e32d07d), status **adopted**: {one_line}",
    f"- 15 claims traced: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"; {ncell} cells of the document's result tables compared with the committed files ({nmis} mismatches) and the row-level numbers re-run with the committed code (TEST Part A rows equal to 0.0, every committed Part A, phase-1 and H6 cell reproduced; plate subsets recomputed in heat_recompute/).",
    "- Stands: A1 (name assignment with oracle names and counts: TEST 89.1 % vs 71.3 % hard-vote renaming, plates 91.2 % vs 61.4 %), its adoption rule, the nightgen replication (99.5 % val, 85.5 % held-out), the null results for the heatmap volume arms H2 / H3, A2 and H6 (no robust gain over A1 + frozen volume), and the decisions that follow (all consistent with docs/FROZEN_CONFIG.md).",
    "- Does not stand as written: C01 (status line, SUPERSEDED), C11 (119-scene snapshot, SUPERSEDED by C14's 252 scenes), C13 ('H6 TEST NOT RETRIEVED', SUPERSEDED by results/heat/h6/test_*.md), C02 (replication numbers 0.0 m / 4.4e-16, UNTRACEABLE in committed files), C03 ('Brier halves' is -41 %, entropy 'usable' not on TEST plates), C05 ('where it helps' on plates).",
    "- Plates only (owner rule): A1's gain holds and is larger on TEST plates (91.2 % vs 61.4 %, paired +29.8 pp [12.2, 44.8]); the phase-1 paired deltas vs G0 (+22.8 / +20.3) lose their intervals on plates (+6.3 [-5.4, 29.9] / +14.2 [-5.4, 43.7]) because bowls carry them; the pipeline's own-name baseline on plates is 43.8 % / 64.0 % per-name APE, not 96.5 / 88.9; the 550-scene gap to the ceiling on held-out plates is 3.4 points, not 1.2. Not checked: nightgen plate-only paired intervals and the 39-scene H6 plate rows (data not local), the 'gyoza / nugget 7 of 16' and '5 of 9 chicken-family categories' statements, the frozen-before-TEST timestamps in $P/heat/STATUS.md (cluster); the sealed run (not opened, sealed, not audited).",
]


def esc(s):
    return "" if s is None else str(s).replace("|", "\\|").replace("\n", " ")


lines = ["# heat: claims audit", ""] + summary + ["", "| id | doc:line | quote | numbers | source (file : key) | value in file | recomputed | plates only | later fate | verdict | reason | proposed banner |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for cl in claims:
    lines.append("| " + " | ".join(esc(x) for x in (cl["id"], f"{cl['doc']}:{cl['line']}", cl["quote"], cl["numbers"], f"{cl['source_file']} : {cl['source_key']}", cl["value_in_file"], cl["recomputed"], cl["plates_only"], cl["later_fate"], f"**{cl['verdict']}**", cl["reason"], cl["proposed_banner"])) + " |")
(REPO / "results/par_claims/heat.md").write_text("\n".join(lines) + "\n")
print(cnt, "cells", ncell, "mismatches", nmis, "one_line words", len(one_line.split()))
