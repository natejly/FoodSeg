"""PAR/claims samprompt2: builds results/par_claims/samprompt2.json and samprompt2.md from one data structure (the audit's claims, with the values found).

Run from the work tree root:  /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/samprompt2_build_claims.py
Every number below was read from a committed file (results/sp2 on branch worktree-state-of-work-and-fixes, commit 71dfb72e, or the docs named in the entry)
or produced by results/par_claims/scripts/samprompt2_recompute.py (outputs in results/par_claims/samprompt2_recompute/).
"""
import json
from collections import Counter

OUT = "results/par_claims/"
SCRIPT = "results/par_claims/scripts/samprompt2_recompute.py"
RECDIR = "results/par_claims/samprompt2_recompute/"
BR = "branch worktree-state-of-work-and-fixes, commit 71dfb72e (not on par-tracks)"
DOC = "docs/SAM_PROMPTING.md"

claims = []


def add(**k):
    k["doc"] = DOC
    claims.append(k)


add(line=3,
    quote="Pre-declaration, written 2026-12-03 BEFORE any arm was scored or any new dump was made (the existing P0 dump was not scored by the new metrics either).",
    numbers={"commits (2026-12-03, CST)": {"07a1c2ff pre-declaration": "00:32", "d49d86a5 Addendum 1": "09:39", "fd32388f Addendum 2": "10:42", "f015e864 freeze": "11:09", "a4af1e50 results": "11:49"}},
    source_file="git log of docs/SAM_PROMPTING.md; docs/SAM_PROMPTING.md lines 44-48 (Addendum 1); docs/INDEX.md line 49",
    source_key="commit times; Addendum 1 header and Disclosure paragraph",
    value_in_file="Line 44: Addendum 1 is 'written after the P0 2D metrics were seen, BEFORE any other arm was scored'; line 45 lists P0's DEV 2D metrics and the P0 chain results (own names 66.4 %, A1 94.3 %) as already computed. The file continues to line 108 with addenda 2-3 and the results. docs/INDEX.md lists the study as 'final (header stale)'.",
    recomputed=None,
    plates_only="n/a (process statement)",
    later_fate="Header never updated. docs/FROZEN_CONFIG.md (row 3b) and docs/FROZEN_AUDIT.md treat the study as closed and adopt P8a.",
    verdict="SUPERSEDED",
    reason="True of the 00:32 pre-declaration commit (arms P0-P7, metrics, adoption rule). Not true of the document as it now stands: Addendum 1 (09:39) added P8 after the P0 DEV 2D metrics and the P0 chain results had been seen, and P8 is the adopted arm; addenda 2-3 and the results follow. Superseded by lines 44-48 and 57-108 of the same file.",
    proposed_banner="Status: closed 2026-12-03 11:49 CST, P8a adopted (results from line 57); the pre-declaration below covers P0-P7 and the adoption rule, while P8 was added in Addendum 1 after the P0 DEV 2D metrics were seen (declared before any P8 scoring).")

add(line=19,
    quote="TEST = `$P/heat/lists/test_single.txt` (29 scenes, N % 4 in (2,3)), run ONCE with the frozen configuration after the freeze is written to `$P/sp2/STATUS.md` and committed. TEST scenes have been scored once by heat phase 1 / Part A / dishfit (reuse noted); no sp2 arm has seen TEST before the freeze.",
    numbers={"DEV": "40 scenes (21 plates, 19 bowls), 122 items", "TEST": "29 scenes (15 plates, 14 bowls), 101 items", "freeze commit": "f015e864 2026-12-03 11:09:06 CST", "TEST results commit": "a4af1e50 2026-12-03 11:49:22 CST"},
    source_file="git show --stat f015e864 (docs/SAM_PROMPTING.md +3 lines, scripts/bouchet/sp2_chain.sh, scripts/bouchet/sp2_score.sbatch; no result file); results/sp2/dev/ca.ids.txt, results/sp2/test/caT.ids.txt, TEST-arm files in dev/ and test/ (" + BR + ")",
    source_key="commit order; id lists; P0T / p8aT / caT files in dev/ and test/",
    value_in_file="The freeze commit precedes the results commit by 40 min and holds no result. 33 of 33 TEST-arm files are byte-identical in dev/ and test/ (one set of TEST outputs). Id lists have 40 and 29 scenes and equal the local lists all.txt and test_single.txt.",
    recomputed="33/33 identical, id lists and dish map checked: " + SCRIPT + " -> " + RECDIR + "checks.md",
    plates_only="DEV 21 plate scenes / 66 items; TEST 15 plate scenes / 57 items (results/lowring/aside_all_dishes/items.csv kind; results/corrfit/test_scenes.csv dish; the committed segbench kind groups give n = 66 and 57)",
    later_fate="No correction. TEST was reused as stated (heat Part A, dishfit; also the corrfit 'ext' set). DEV is the set on which A1 (25 of its 40 scenes) and the P7 / combination choices were made (docs/FROZEN_CONFIG.md line 61).",
    verdict="HOLDS",
    reason="Order of events confirmed from git: Addendum 3 (freeze) 11:09, TEST results 11:49, a single set of TEST outputs. 'No sp2 arm has seen TEST before the freeze' can only be checked by commit order (the document lets TEST dumps be generated before the freeze). TEST was not blind to the baseline: P0T own-name accuracy 60.4 was already in Part A (docs/HEATMAP_CONSENSUS.md line 295).",
    proposed_banner=None)

add(line=51,
    quote="Winners by the adoption rule: P3 / P3g / P3f / P3fg (3D mIoU, name wrong-area), P7b and the exploratory name-floor arms (mIoU), P8a / P8b / P8c (own-name accuracy +15..17 pp, mIoU, per-name volume with own names). Not adopted: P1, P2, P4, P4c, P4b (no-op), P6, P6p (3D mIoU -0.06..-0.08), P7a (mIoU CI includes 0; scene s? missing, rerun pending), P5 pending.",
    numbers={"rule (line 42)": "a primary metric improves with the scene-clustered CI excluding 0 AND per-item volume not worse than 2 points AND extras/scene not worse than +0.25",
             "pass the rule literally but listed as not adopted": {"P2": "own-name acc +5.7 [+0.8, +11.7]", "P6": "own-name acc +7.4 [+0.8, +14.5]", "P1": "aligned mIoU +0.0073 [+0.0003, +0.0163]", "P7a (after its rerun)": "aligned mIoU +0.0192 [+0.0097, +0.0304]"},
             "correctly not winners": "P4, P4c, P4b, P6p, P5 (per-item volume +26.0)"},
    source_file="results/sp2/dev/{p1,p2,p6,p7a}.names.json and .segb/summary.json, dev/report.md (" + BR + ")",
    source_key="units.own.acc, units.A1.acc, units.oracle.item_named; segb paired_vs_baseline.diff.mIoU",
    value_in_file="As in numbers; P3, P3g, P3f, P3fg, P7b, P7x3, P7x4, P8a, P8b, P8c and Ca / Cb pass the rule as listed.",
    recomputed="rule applied literally to all 24 non-reference DEV arms: " + SCRIPT + " -> " + RECDIR + "checks.md (section 'adoption rule, literal reading')",
    plates_only="DEV plates (21 scenes, 66 items): P8 family and Ca pass on own-name accuracy (P8a +18.2 [+7.8, +29.9]); the P3 family and the P7 arms pass only on name wrong-area; P1, P2, P6 pass nothing (own acc P2 +7.6 [-1.4, +18.2], P6 +7.6 [-2.9, +18.3]). Plate-only paired mIoU intervals are not computable (no per-scene rows committed).",
    later_fate="docs/FROZEN_AUDIT.md section 5 repeats 'the arm table marks P3 / P3fg and P8a / P8b / P8c all adopted'; nothing corrects the list.",
    verdict="OVERSTATED",
    reason="'Winners by the adoption rule ... Not adopted' is not what the pre-declared rule gives. The rule has no clause for harm on another metric, yet P2 and P6 (own-name accuracy CI above 0, guards hold) and P1 (mIoU lower bound +0.0003) are listed as not adopted, and P7a passes once its rerun is complete (line 107). They were left out for 3D harm or no effect, which is a judgement outside the rule. The P8 and P3 winner calls are right, and so is the exclusion of P4, P4c, P4b, P6p and P5.",
    proposed_banner="Applied literally, the pre-declared rule also passes P2 and P6 (own-name accuracy), P1 (mIoU lower bound +0.0003) and, after its rerun, P7a; they were left out for 3D harm or no effect, a criterion the rule does not contain.")

add(line=55,
    quote="By the pre-stated rule **Ca = P8a o P3fg is the FROZEN configuration**",
    numbers={"Ca own-name acc": "84.4 [76.8, 91.2]", "Cb": "80.3 [73.4, 86.8]", "P8a alone": 83.6, "P3fg alone": 73.8, "P0": 66.4},
    source_file="results/sp2/dev/{ca,cb,p8a,p3fg,P0}.names.json and dev/report.md (" + BR + ")",
    source_key="units.own.acc (mean over 122 items); report.md names table rows ca / p8a / p3fg / P0",
    value_in_file="report.md: ca 84.4 [77.0, 91.3], p8a 83.6, p3fg 73.8, P0 66.4 (B = 5000); cb 80.3 in cb.names.json.",
    recomputed="B = 2000, seed 0: Ca 84.4 [76.8, 91.2], Cb 80.3 [73.4, 86.8], the document's exact intervals; Ca minus P8a +0.8 [0.0, +2.6] = 1 item of 122 (" + SCRIPT + " -> " + RECDIR + "checks.md)",
    plates_only="DEV plates: Ca and P8a have identical own-name and A1 correctness on all 66 items (87.9 % and 97.0 %); TEST plates: 2 of 57 items differ, Ca minus P8a 0.0 [-5.4, +5.3].",
    later_fate="SUPERSEDED for FROZEN-1: the planner overrode this freeze on 2026-12-04 01:40 CST and FROZEN-1 keeps P8a alone (docs/FROZEN_AUDIT.md F1 line 26 and section 5; docs/CONFIRM_PREREG.md amendment B16 line 483; docs/FROZEN_CONFIG.md deviation 1 lines 76-77; COORDINATION.md lines 1011 and 1019). The sealed CONFIRM run itself: sealed, not audited.",
    verdict="SUPERSEDED",
    reason="The numbers are right (the document's own intervals reproduce at B = 2000). The decision was correct under the pre-stated rule but is not the configuration the project froze: FROZEN-1 has P8a alone and P3fg is not built into the chain, so 'the FROZEN configuration' here names Ca, not FROZEN-1. The results section (lines 95-96) already recommends P8a first, but Addendum 3 carries no pointer.",
    proposed_banner="Ca was this study's own freeze; FROZEN-1 uses P8a alone (planner override B16, 2026-12-04 01:40 CST, docs/FROZEN_AUDIT.md section 5), and Ca and P8a differ in 1 of 122 DEV items.")

add(line=60,
    quote="The 44 % figure is from other scene sets (procedural physics scenes); on the MetaFood3D plated scenes mask merging is not a problem, so P1, P2, P5, P6 could only be tested for harm here.",
    numbers={"P0 DEV (first sentence of the line)": "merged 0.1 [0.0, 0.3] % of 2928 frame-items, mean best IoU 0.973, FP masks 0.001 per item", "P0T": "merged 0.1 [0.0, 0.3] % of 2409 frame-items", "older sets": "44 % of frame-items"},
    source_file="results/sp2/dev/P0.m2d.json, results/sp2/test/P0T.m2d.json (summary) and the 2D tables of dev/report.md, test/report.md (" + BR + "); RESEARCH_HISTORY.md line 43 (par-tracks HEAD)",
    source_key="summary.merged_item_share, clean_share, mean_best_iou; masks_fp / items",
    value_in_file="DEV: merged 0.0010 [0.0, 0.0027], clean 0.999, IoU 0.9731 [0.9703, 0.9757], FP 0.0014 per item; TEST: merged 0.0008 [0.0, 0.0026], clean 0.9983, IoU 0.9698. RESEARCH_HISTORY.md line 43: '2D frames already merge touching items in 44 % of frame-items' (sam3_votes / sam3_variants / sam3_gap, October).",
    recomputed="2D summaries recomputed from the per-scene rows: max abs difference 0 (" + SCRIPT + " -> " + RECDIR + "checks.md)",
    plates_only="DEV plates (21 scenes, 1584 frame-items): merged 0.0 [0.0, 0.0] %, clean 100.0 %, IoU 0.976 [0.973, 0.979]; TEST plates (15 scenes, 1368 frame-items): merged 0.0 [0.0, 0.0] %, clean 99.9 %, IoU 0.972.",
    later_fate="No correction. The merge-targeted arms were still not run where merging occurs (line 101; COORDINATION.md line 387; no later entry found).",
    verdict="HOLDS",
    reason="Merging is absent on the DEV and TEST scenes, on plates as on the whole set, so P1, P2, P5 and P6 are tests of harm only. The 44 % traces to RESEARCH_HISTORY.md line 43 (older October scene sets); the label 'procedural physics scenes' is not stated there and was not verified. The nightgen-val half of line 60's first sentence is C03 (line 45).",
    proposed_banner=None)

add(line=45,
    quote="GT-merged share of frame-items 0.1 % / 0.0 %, mean best IoU 0.973 / 0.978, name-prompt area on the wrong food 34.8 % / 36.3 % (detections >= 0.2), top-scoring detection per (frame, name) on the right food 98.7 % / 90.3 %.",
    numbers={"nightgen-val (32 scenes)": {"GT-merged share": "0.0 %", "mean best IoU": 0.978, "name area on wrong food": "36.3 %", "top-1 detection on the right food": "90.3 %"}},
    source_file="none committed; the document names `$S/sp2/m2d/P0*.json` (cluster scratch)",
    source_key="n/a",
    value_in_file="Not found. results/sp2 on " + BR + " holds the 354 DEV and TEST files only; the state-of-work-and-fixes work tree holds the same 354 files and no more; the strings 'nightgen', 0.978, 36.3, 90.3 occur in no committed sp2 file. (The DEV halves, 0.1 %, 0.973, 34.8 %, 98.7 %, trace to results/sp2/dev/P0.m2d.json.)",
    recomputed=None,
    plates_only="n/a (nightgen-val scenes are in neither the DEV nor the TEST dish list)",
    later_fate="No later entry quotes these figures; the nightgen-val dumps were never scored beyond P0 2D (line 102).",
    verdict="UNTRACEABLE",
    reason="The nightgen-val figures exist only in cluster scratch; they are in no commit and in neither work tree. The same sentence's DEV figures are traced and correct.",
    proposed_banner="The nightgen-val figures (0.0 %, 0.978, 36.3 %, 90.3 %) rest on cluster files that are not committed (results/sp2 holds DEV and TEST only).")

add(line=60,
    quote="Name fire: 34.8 % [26.1, 42.6] of the area of name-prompt detections (>= 0.2) lies on a food of another name (TEST 44.4 % [34.6, 52.5]) although the top-scoring detection per (frame, name) is on the right food in 98.7 % of cases on DEV (TEST 91.8 %): the wrong-name mass is in the LOWER-scoring detections.",
    numbers={"DEV wrong-area share": "34.8 [26.1, 42.6]", "TEST wrong-area share": "44.4 [34.6, 52.5]", "top-1 right DEV / TEST": "98.7 / 91.8", "Question lines 7-9": "45 % of touching-food points, 63.3 % DEV / 60.4 % TEST own names (Part A)"},
    source_file="results/sp2/dev/P0.m2d.json, results/sp2/test/P0T.m2d.json (" + BR + "); docs/HEATMAP_CONSENSUS.md lines 90 and 295 (par-tracks HEAD)",
    source_key="summary.name_wrong_area_share, summary.top1_right_major_share",
    value_in_file="DEV 0.3477 [0.2614, 0.4261], top-1 right 0.9866 [0.9640, 0.9994]; TEST 0.4439 [0.3457, 0.5255], top-1 right 0.9179 [0.8410, 0.9797]. After P8a the share is 2.0 % (DEV) and 7.3 % (TEST) with the top-1 figures unchanged. HEATMAP_CONSENSUS: 45.5 % (line 90); H0 own names 63.3 DEV (25 scenes) and 60.4 TEST (line 295).",
    recomputed="same values from the per-scene rows, exact (" + SCRIPT + ")",
    plates_only="DEV plates (21 scenes): wrong-area 35.3 [22.9, 46.0], top-1 right 97.9 [94.2, 100.0]; TEST plates (15 scenes): 45.1 [32.5, 55.6], top-1 right 89.4 [77.6, 99.0].",
    later_fate="None found.",
    verdict="HOLDS",
    reason="Both shares and both top-1 figures match the files, and the plate-only values agree within the intervals. The inference follows from the numbers and from P8a, which keeps only the top-k detections and cuts the share to 2.0 % without changing the top-1 figures. Of the Question lines 7-9, 45 % and 63.3 / 60.4 trace to HEATMAP_CONSENSUS.md; the '64 %' of line 9 has no source in any file I could open.",
    proposed_banner=None)

add(line=75,
    quote="| **P8a / P8b / P8c** top-k name detections as evidence (k = oracle count / 1 / count and >= 0.5 x best) | **-32.7 [-38.0, -25.6]** | **+17.2 [+9.6, +25.9] / +15.6 / +17.2** | +3.3 [0.0, +7.4] (A1 97.5 %) | +0.019 [+0.010, +0.030] | -1.6 [-3.7, +0.4] | **adopted** (P8b needs no counts) |",
    numbers={"2D name wrong-area delta (pp)": "-32.7 [-38.0, -25.6]", "own-name accuracy delta (pp)": "+17.2 [+9.6, +25.9] / +15.6 (P8b) / +17.2 (P8c)", "A1 accuracy delta (pp)": "+3.3 [0.0, +7.4], A1 97.5 %", "aligned 3D mIoU delta": "+0.019 [+0.010, +0.030]", "per-item volume delta (points)": "-1.6 [-3.7, +0.4]"},
    source_file="results/sp2/dev/report.md and p8a / p8b / p8c .names.json, .m2d.json, .segb/summary.json, .vol.md/report.json (" + BR + ")",
    source_key="report.md rows p8a; names units.own.acc / units.A1.acc; segb paired_vs_baseline.diff.mIoU; vol report d_item",
    value_in_file="report.md (B = 5000): -32.7 [-38.2, -25.5]; +17.2 [+9.5, +25.8]; A1 +3.3 [+0.0, +7.4] (97.5); mIoU +0.019 [+0.010, +0.030]; per-item -1.6 [-3.7, +0.4]. The document's intervals reproduce at B = 2000. P8b own acc 82.0 (+15.6); P8c rows equal P8a.",
    recomputed="all 69 transcribed numeric cells of table lines 65-75 are within 0.2 pp (0.002 for mIoU) of the recompute; 307 of 308 report.md cells reproduced from the rows (" + SCRIPT + " -> " + RECDIR + "checks.md)",
    plates_only="DEV plates (21 scenes, 66 items): own-name acc 69.7 -> 87.9 (+18.2 [+7.8, +29.9]); A1 acc 92.4 -> 97.0 (+4.5 [0.0, +11.4]); name wrong-area 35.3 -> 3.1 (-32.3 [-39.0, -22.1]); per-item volume 13.5 -> 12.8 (-0.7 [-4.1, +0.4]); aligned mIoU 0.852 -> 0.873 (+0.021, point only, paired interval not computable); P8b = P8a (87.9).",
    later_fate="Adopted into FROZEN-1 as P8a alone (docs/FROZEN_CONFIG.md row 3b). Measured with oracle name prompts and oracle counts; docs/CONFIRM_PREREG.md line 34 and docs/FROZEN_CONFIG.md line 60 say the numbers do not transfer to the composed chain, which on 21 plate DEV scenes names the right item 59.1 % exact / 71.2 % price against 97.0-100 % with oracle names and counts (FROZEN_CONFIG section 8.2; its 97.0 equals the plate-only A1 value here). Sealed CONFIRM run: sealed, not audited.",
    verdict="HOLDS",
    reason="Every cell traces and reproduces, and plates show the same gains (own-name +18.2 against +17.2). Selection: P8 was designed after the P0 DEV 2D metrics were seen (Addendum 1) and DEV is where it passed the rule, so the TEST table (C10) is the confirmation. The wrong-area share falls because low-score detections are deleted, so it is not independent evidence of better naming; own-name accuracy is.",
    proposed_banner="DEV, oracle name prompts and oracle counts (P8a); the arm was added after the P0 DEV 2D metrics were seen, so the TEST table below is the confirmation, and plates alone give +18.2 pp own-name accuracy.")

add(line=76,
    quote="Per-item strict volume is not moved by any arm (-1.6 .. +1.2, every CI contains 0), as the oracle ladder predicted.",
    numbers={"range": "-1.6 .. +1.2", "P5 (rendered views)": "+26.0 [+9.3, +37.2]"},
    source_file="results/sp2/dev/report.md volume table, column 'd item'; p*.vol.md/report.json d_item (" + BR + ")",
    source_key="report.md volume table rows p1 ... p6, column d item",
    value_in_file="p5 +26.0 [+9.3, +37.2] (CI excludes 0, and the document's own table line 72 lists it); every other arm lies between -1.6 (p8a, p7b) and +1.2 (p2) with CIs containing 0 (ca -1.2 [-3.3, +1.2], p3fg -1.5 [-3.7, +0.5], p1 -0.6 [-2.8, +2.1], p4 +0.6 [-1.0, +4.2], p6 -1.3 [-4.0, +1.2]).",
    recomputed="p5 +26.0 [+9.6, +37.1] from the oracle item rows of names.json (" + SCRIPT + ")",
    plates_only="DEV plates (66 items): P5 +15.7 [+6.2, +34.6], CI excludes 0; every other arm contains 0 (P8a -0.7 [-4.1, +0.4], P2 +2.3 [-1.1, +6.0], P4 +0.0 [-2.2, +0.3], P6 +0.9 [-3.5, +2.2]).",
    later_fate="Consistent with later work for the arms that were kept: docs/FROZEN_CONFIG.md lines 190 and 197 (SEG minus BASE -0.5 [-3.1, +2.1] on 21 plates, 'the segmentation / naming package does not move volume') and COORDINATION.md line 1015 (mask configurations incl. P8a move volume <= 1.8 % on the real towel scan).",
    verdict="WRONG",
    reason="The sentence says no arm moves per-item volume with every CI containing 0. The document's own table and report.md give P5 (rendered views) +26.0 [+9.3, +37.2], a CI that excludes 0 (plates +15.7 [+6.2, +34.6]). The statement holds for every other arm (-1.6 to +1.2 on the mixed set, all CIs contain 0) and for P8a on plates.",
    proposed_banner="Per-item strict volume is not moved by any arm except the rejected P5 (+26.0 [+9.3, +37.2]); for all other arms it stays between -1.6 and +1.2 points with every CI containing 0.")

add(line=83,
    quote="| own-name accuracy % | 60.4 [51.5, 69.1] | 79.2 [71.3, 86.1] (+18.8 [+9.1, +28.3]) | 79.2 [71.6, 85.9] (+18.8 [+9.7, +27.8]) |",
    numbers={"own-name accuracy": "60.4 -> 79.2 (Ca +18.8 [+9.1, +28.3]; P8a +18.8 [+9.7, +27.8])", "A1 accuracy": "89.1 -> 94.1 / 95.0 (+5.0 [-2.3, +13.3] / +5.9 [-2.0, +14.6])", "per-name volume, own names": "88.9 -> 16.3 / 16.0", "per-name volume, A1 names": "13.9 -> 14.6 / 14.3", "per-item strict volume": "11.3 -> 11.7 / 11.3", "per-scan": "9.4 -> 9.5 / 9.6", "aligned mIoU": "0.831 -> 0.849 (+0.018 [+0.004, +0.032]) / 0.838 (+0.006 [-0.021, +0.026])", "pair-separated": "0.750 -> 0.875 / 0.850", "name wrong-area": "44.4 -> 7.5 / 7.3"},
    source_file="results/sp2/test/report.md (identical copy in dev/) (" + BR + ")",
    source_key="four tables, rows P0T / caT / p8aT",
    value_in_file="All nine rows of lines 83-91 match test/report.md cell for cell (own acc 60.4 [51.5, 69.1] / 79.2 [71.3, 86.1] / 79.2 [71.6, 85.9]; A1 89.1 / 94.1 / 95.0; per-name own 88.9 [37.6, 100.0] / 16.3 / 16.0; mIoU 0.831 / 0.849 / 0.838; wrong-area 44.4 / 7.5 / 7.3).",
    recomputed="TEST rows recomputed from names.json and m2d.json: identical to report.md (" + SCRIPT + " -> " + RECDIR + "recompute.json, plate_only.md)",
    plates_only="TEST plates (15 scenes, 57 items), P0T -> P8a (Ca): own-name acc 56.1 [44.2, 68.6] -> 82.5 [71.9, 91.2] (+26.3 [+13.0, +40.0]; Ca +26.3 [+11.9, +40.7]); A1 acc 91.2 -> 91.2 (+0.0 [-10.5, +10.3]; Ca 93.0, +1.8 [-8.8, +12.3]); per-name volume, own names 64.0 [19.0, 100.0] -> 17.2 [12.0, 25.5] (Ca 16.7); per-name volume, A1 names 13.9 -> 15.3 (+1.4 [-1.3, +6.7]); per-item strict volume 9.4 [5.5, 16.1] -> 10.0 [6.2, 16.7] (+0.6 [-1.6, +5.9]; Ca 11.0, +1.6 [-1.5, +7.1]); per-scan 7.8 -> 7.8 (Ca 9.5); aligned mIoU 0.843 -> 0.857 (Ca 0.859), points only; pair-separated (20 pairs) 0.700 -> 0.850 (Ca 0.850); name wrong-area 45.1 -> 9.0 (Ca 8.9).",
    later_fate="The P8a-alone column is what FROZEN-1 uses. docs/FROZEN_AUDIT.md section 5 and docs/CONFIRM_PREREG.md B16 separate the P8a-alone and Ca numbers and say the component numbers (all with oracle names and counts) do not transfer to the composed chain. Sealed CONFIRM run: sealed, not audited.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Every cell traces to test/report.md and the table is the single TEST run (33 of 33 TEST-arm files identical in dev/ and test/). Plate-only values differ materially: the own-name gain is larger (+26.3 against +18.8), the baseline per-name volume is 64.0 not 88.9, the baseline per-item volume is 9.4 not 11.3, the A1 change is +0.0 not +5.9, and P8a's mIoU gain is +0.014 (point) not +0.006. Only 15 plate scenes, so intervals are wide; the sign pattern of the mixed table survives.",
    proposed_banner="TEST, plates only (15 scenes, 57 items), oracle names and counts: own-name accuracy 56.1 -> 82.5 % (+26.3 [+13.0, +40.0]) with P8a, per-name volume with own names 64.0 -> 17.2 %, per-item volume 9.4 -> 10.0 % (+0.6 [-1.6, +5.9]), A1 accuracy unchanged (+0.0 [-10.5, +10.3]).")

add(line=92,
    quote="Runtime: P3fg (all prompts of the full frame again + exemplar sessions) 17 s per scene on TEST (DEV 60 s per scene for all 11 arms; crop pass +4 s, tiles +23 s, P3 on crop +9 s, full-frame +4.6 s); P6 12 s, P5 5 s (GPU) + CPU render; P8 is a CPU dump filter (seconds). All GPU numbers: one RTX PRO 6000 Blackwell.",
    numbers={"P3fg": "17 s per scene (TEST)", "all 11 arms": "60 s per scene (DEV)", "crop / tiles / P3 on crop / full frame": "+4 / +23 / +9 / +4.6 s", "P6 / P5": "12 s / 5 s GPU + CPU render"},
    source_file="none committed; the numbers are the `sp2_timing_s` field of the dump meta (written by pipeline/eval/sp2_dump.py) in cluster dumps under $S/sp2",
    source_key="n/a",
    value_in_file="Not found. 'sp2_timing_s' occurs only in docs/SAM_PROMPTING.md and pipeline/eval/sp2_dump.py on both branches; no file of results/sp2 (354 files) or of the state-of-work-and-fixes work tree holds a timing. COORDINATION.md line 126 (a log line, not a file) says 'smoke OK (54 s/scene for 11 arms)', the same order as the 60 s.",
    recomputed=None,
    plates_only="n/a (runtime)",
    later_fate="docs/FROZEN_AUDIT.md line 115 takes '17 s per scene per name set (TEST measurement, docs/SAM_PROMPTING.md)' to price building P3fg into the chain (about 7 GPU-h), a figure used in the P8a-alone decision (B16).",
    verdict="UNTRACEABLE",
    reason="The timings exist only in cluster dump metadata; no committed file on either branch and no file in the other work tree holds them, although a later cost estimate relies on the 17 s.",
    proposed_banner="Runtime figures come from dump metadata on the cluster (sp2_timing_s) and are not in any committed file.")

add(line=95,
    quote="**P8b/P8a (top-k name detections), CPU only**: for every oracle-name prompt keep only the best k detections per frame (k = the name's count, or simply 1: DEV 82.0 % vs 83.6 %, no oracle count needed), then run the unchanged lift and the frozen A1 assignment. This is the main finding: own-name accuracy 66 % -> 83 % DEV, 60 % -> 79 % TEST, per-name volume with the pipeline's own names 65-89 % -> 15-16 % (same as with the heatmap assignment or oracle identity), at no GPU cost.",
    numbers={"own-name accuracy": "66.4 -> 83.6 DEV (P8b 82.0), 60.4 -> 79.2 TEST", "per-name volume, own names": "64.9 -> 15.2 DEV, 88.9 -> 16.0 TEST", "heatmap / oracle per-name volume": "14.4-14.9 / 14.7"},
    source_file="results/sp2/dev/report.md, results/sp2/test/report.md, p8b.names.json (" + BR + ")",
    source_key="names and volume tables, rows P0 / p8a / P0T / p8aT; units.own.acc of p8b",
    value_in_file="DEV own acc 66.4 / 83.6 / P8b 82.0; per-name own-names APE 64.9 -> 15.2 (paired -49.7 [-84.6, -16.6]); TEST 60.4 -> 79.2 and 88.9 -> 16.0 (-72.9 [-84.8, -21.4]); A1 per-name 14.4-14.9, oracle 14.7.",
    recomputed="all of these reproduced from the rows (" + SCRIPT + " -> " + RECDIR + "recompute.json)",
    plates_only="Own-name accuracy: DEV 69.7 -> 87.9 (P8a = P8b, 21 plates), TEST 56.1 -> 82.5 (15 plates). Per-name volume with own names: DEV 36.5 [14.6, 63.6] -> 13.0 [8.4, 19.0] (-23.6 [-50.2, -3.9]), TEST 64.0 [19.0, 100.0] -> 17.2 [12.0, 25.5] (-46.8 [-86.1, -3.2]); heatmap / oracle per-name volume on DEV plates 12.6.",
    later_fate="Adopted as P8a alone in FROZEN-1. Every prompt was a GT name and, for P8a, k was the GT count; FROZEN-1 feeds A5 names and counts instead, and docs/CONFIRM_PREREG.md line 34 and docs/FROZEN_CONFIG.md line 60 state the 66 -> 83 % gain 'was measured with perfect prompts' and does not transfer (composed chain on 21 plate DEV scenes: 59.1 % exact / 71.2 % price, FROZEN_CONFIG section 8.2). Sealed CONFIRM run: sealed, not audited.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="The accuracy figures hold, with larger gains on plates. The 'before' of the volume figure does not: with the pipeline's own names P0 is 36.5 % (DEV) and 64.0 % (TEST) on plates, not 65 and 89 (bowls, median 100 % on DEV, carry the mixed value), so the plate-only improvement is -23.6 and -46.8 points rather than -50 and -73, although the 'after' values (13.0, 17.2) stay at the 15-16 quoted. The sentence does not say that every prompt is an oracle name and that P8a's k is the oracle count (P8b, k = 1, needs no counts: 82.0 against 83.6 on DEV, identical on plates).",
    proposed_banner="With oracle names (and oracle counts for P8a), plates only: own-name accuracy 69.7 -> 87.9 % DEV and 56.1 -> 82.5 % TEST, per-name volume with own names 36.5 -> 13.0 % and 64.0 -> 17.2 %; these do not transfer to the composed A5 -> P8a -> A1 chain (docs/FROZEN_CONFIG.md section 8.2).")

add(line=96,
    quote="Optional, weaker: P3fg exemplar refinement before P8 (+0.020 mIoU, pair-separated 0.86 -> 0.94 DEV / 0.75 -> 0.875 TEST, clean items 0.94 -> 1.00; +17 s per scene); its naming gain on top of P8a is not significant (+0.8 pp DEV, 0 on TEST), its mIoU gain is (TEST +0.018 [+0.004, +0.032] vs +0.006 n.s. for P8a alone).",
    numbers={"Ca mIoU vs P0 (DEV)": "+0.020 [+0.010, +0.032]", "P8a alone (DEV)": "+0.019 [+0.010, +0.030]", "pair-separated DEV": "P0 0.861, Ca 0.944, P8a 0.944", "pair-separated TEST": "P0T 0.750, Ca 0.875, P8a 0.850", "clean items DEV": "P0 0.943, Ca 1.000, P8a 1.000", "mIoU TEST": "Ca +0.018 [+0.004, +0.032], P8a +0.006 [-0.021, +0.026]"},
    source_file="results/sp2/dev/report.md, test/report.md, p8a / ca / p8aT / caT .segb/summary.json (" + BR + ")",
    source_key="3D tables; segb groups overall (mIoU, clean_rate, pair_separated)",
    value_in_file="Every printed number matches. No committed file holds a paired Ca-versus-P8a comparison of mIoU, clean items or pair-separation.",
    recomputed="Ca versus P8a: own-name correctness differs in 1 of 122 DEV items and 2 of 101 TEST items (own acc +0.8 [0.0, +2.6] DEV, 0.0 [-3.0, +2.9] TEST); per-item volume TEST +0.4 [-0.2, +1.8] (" + SCRIPT + " -> " + RECDIR + "checks.md)",
    plates_only="DEV plates: aligned mIoU P8a 0.873, Ca 0.872; own and A1 correctness identical on all 66 items; pair-separated 1.000 for P0, P8a and Ca (14 pairs). TEST plates: mIoU P8a 0.857, Ca 0.859 (+0.002); pair-separated (20 pairs) P0T 0.700, P8a 0.850, Ca 0.850.",
    later_fate="docs/FROZEN_CONFIG.md deviation 1 and docs/FROZEN_AUDIT.md section 5 leave P3fg out of FROZEN-1 on the same evidence; P3fg was not measured again.",
    verdict="OVERSTATED",
    reason="The listed gains (mIoU, pair-separation, clean items) are Ca against P0, and P8a alone already produces them on DEV (mIoU +0.019 against +0.020, pair-separated 0.944 both, clean items 1.000 both); on top of P8a, P3fg changes 1 of 122 DEV items in naming and adds +0.001 to mIoU. On TEST 'its mIoU gain is [significant]' compares an interval that excludes 0 (Ca) with one that includes it (P8a), which is not a test of P3fg on top of P8a (point difference +0.011, intervals overlap, no paired interval committed); on plates the difference is +0.002 (TEST) and -0.001 (DEV). The TEST pair-separation difference is one pair of 40.",
    proposed_banner="P3fg's mIoU, pair-separation and clean-item gains are Ca against P0 and are produced by P8a on DEV; on top of P8a it adds +0.011 mIoU on TEST (+0.002 on plates) with no paired interval.")

add(line=97,
    quote="Not recommended: native-resolution crop, tiles, negative boxes for the generic prompt, rendered views, 3D-consistent box prompts, name floors above the pipeline's 0.2 as a replacement for P8, mask NMS.",
    numbers={"aligned mIoU delta vs P0 (DEV, all)": {"P1": "+0.007 [0.000, +0.016]", "P2": "-0.044 [-0.067, -0.023]", "P4": "-0.053 [-0.095, -0.021]", "P4c": "-0.044 [-0.089, -0.009]", "P5 seg.npz": "0.697 vs 0.846, -0.154 [-0.197, -0.119] (line 72)", "P6": "-0.076 [-0.098, -0.059]", "P6p": -0.063}},
    source_file="results/sp2/dev/{p1,p2,p4,p4c,p5seg,p6,p6p}.segb/summary.json and dev/report.md (" + BR + ")",
    source_key="segb paired_vs_baseline.diff.mIoU; groups kind=plate / kind=bowl",
    value_in_file="P1 +0.0073 [+0.0003, +0.0163]; P2 -0.0436 [-0.0666, -0.0232]; P4 -0.053 [-0.095, -0.021]; P4c -0.044 [-0.089, -0.009]; P5 seg.npz 0.693 [0.652, 0.729], paired -0.154 [-0.197, -0.119] (the document says 0.697); P6 -0.076 [-0.098, -0.059]; P6p -0.063 [-0.081, -0.047].",
    recomputed="all 69 transcribed numeric cells of table lines 65-75 are within 0.2 pp (0.002 for mIoU) of the recompute (" + SCRIPT + " -> " + RECDIR + "plate_only.md)",
    plates_only="DEV plates (21 scenes), aligned mIoU points against P0 0.852 (paired interval not computable): P1 0.860, P2 0.791 (-0.060), P4 0.853 (+0.001), P4c 0.861 (+0.009), P5 seg.npz 0.704 (-0.148), P6 0.781 (-0.070), P6p 0.796 (-0.055). 2D clean share on plates: P4 88.4 [82.0, 93.5] (-11.6 [-18.1, -6.3]), P4c 97.6 [95.3, 99.2] (-2.4 [-4.6, -0.7]), while own-name acc +1.5 [-4.1, +9.2], A1 +0.0 and per-item volume +0.0 [-2.2, +0.3] for P4. The P4 harm is in the bowls (bowl mIoU 0.722 against 0.840, 2D clean share 51.0 %).",
    later_fate="None found; these arms were not revisited, and the plating set where merge arms matter was never used (line 101).",
    verdict="HOLDS_PLATES_DIFFER",
    reason="For tiles, rendered views and 3D-consistent box prompts the harm is as stated and as large or larger on plates. For negative boxes on the generic prompt the mixed-set mIoU loss (-0.053 / -0.044) comes from bowls: on plates the lifted aligned mIoU is unchanged (0.853 / 0.861 against 0.852) and naming and volume do not move, although the 2D clean share does fall (88.4 % and 97.6 %), so 'negative boxes harm' is not shown for plates at the 3D level. Smaller points: line 72 gives the P5 value as 0.697 where the file says 0.693 (the delta is right), and P1's 'no effect' is +0.007 with lower bound +0.0003.",
    proposed_banner="On plates only, negative boxes for the generic prompt cost 2D clean share (88.4 % / 97.6 %) but not lifted aligned mIoU (0.853 / 0.861 vs 0.852); the -0.053 comes from bowls, while tiles, rendered views and 3D box prompts harm plates too (-0.060, -0.148, -0.070).")

add(line=98,
    quote="Naming with the frozen A1 heatmap assignment stays the stronger/safer layer when names must be right (DEV 94.3 -> 98.4 %); P8 raises the pipeline's OWN names to near that level and also raises A1's evidence quality.",
    numbers={"A1 accuracy DEV": "94.3 -> 97.5 (P8a, +3.3 [0.0, +7.4]); 98.4 (Ca, +4.1 [0.0, +9.2])", "A1 accuracy TEST": "89.1 -> 95.0 (P8a, +5.9 [-2.0, +14.6]); 94.1 (Ca, +5.0 [-2.3, +13.3])", "A1 per-name volume delta": "DEV -0.5 [-3.2, +1.7], TEST +0.3 [-3.4, +3.8]"},
    source_file="results/sp2/dev/report.md and test/report.md names tables, rows ca / p8a / caT / p8aT (" + BR + ")",
    source_key="columns 'A1 acc %', 'd A1 acc vs ref (pp)', 'd A1 name APE vs ref'",
    value_in_file="As in numbers (report.md: ca +4.1 [+0.0, +9.2], p8a +3.3 [+0.0, +7.4]; caT +5.0 [-2.3, +13.3], p8aT +5.9 [-2.0, +14.6]).",
    recomputed="reproduced from the rows (" + SCRIPT + " -> " + RECDIR + "plate_only.md)",
    plates_only="A1 accuracy: DEV plates 92.4 -> 97.0 (P8a, +4.5 [0.0, +11.4]; Ca 97.0); TEST plates 91.2 -> 91.2 (P8a, +0.0 [-10.5, +10.3]; Ca 93.0, +1.8 [-8.8, +12.3]).",
    later_fate="docs/FROZEN_CONFIG.md line 61: A1 was selected on 25 single-dump DEV scenes (67 units, LOSO 91 %) of these same 40, so the DEV A1 figures are partly in-sample; docs/CONFIRM_PREREG.md line 34: the A1 and P8a numbers do not transfer to the composed chain. Line 104 of this document already says the TEST gain is not significant.",
    verdict="OVERSTATED",
    reason="'Also raises A1's evidence quality' is stronger than the intervals: the DEV gain has lower bound 0.0, the TEST gain includes 0 (and is +0.0 on TEST plates), and A1's per-name volume does not move. Line 104 states the TEST result correctly, so the document contradicts itself. The '98.4 %' is Ca; P8a alone reaches 97.5 %. The first half (A1 is the stronger layer) holds: A1 accuracy exceeds own-name accuracy for every arm and set.",
    proposed_banner="P8's effect on A1 accuracy is not established (DEV +3.3 [0.0, +7.4], TEST +5.9 [-2.0, +14.6], TEST plates +0.0 [-10.5, +10.3]); 98.4 % is Ca, P8a alone gives 97.5 %.")

# order by document line, then by insertion (stable)
order = sorted(range(len(claims)), key=lambda i: (claims[i]["line"], i))
claims = [claims[i] for i in order]
for n, c in enumerate(claims, 1):
    c["id"] = "samprompt2-C%02d" % n

study = {
    "study": "samprompt2",
    "docs": [DOC],
    "status": "adopted",
    "one_line": "P8a (top-k name detections) lifts own-name accuracy on TEST plates from 56 to 82 % with oracle names and counts, leaving volume unchanged; adopted. Other arms do not help.",
    "claims": [{k: c[k] for k in ("id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner")} for c in claims],
}
assert len(study["one_line"].split()) <= 30, len(study["one_line"].split())
assert len(claims) <= 15
with open(OUT + "samprompt2.json", "w") as f:
    json.dump(study, f, indent=1, ensure_ascii=False)
    f.write("\n")

cnt = Counter(c["verdict"] for c in claims)
verdicts = ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]
nothold = [c for c in claims if c["verdict"] != "HOLDS"]


def cell(x):
    if x is None:
        return "null"
    if not isinstance(x, str):
        x = json.dumps(x, ensure_ascii=False)
    return x.replace("|", "\\|").replace("\n", " ")


L = ["# samprompt2: SAM 3 prompting and input views (docs/SAM_PROMPTING.md)", ""]
L.append("- Status **adopted**: " + study["one_line"])
L.append("- Verdicts over %d claims: " % len(claims) + ", ".join("%s %d" % (v, cnt.get(v, 0)) for v in verdicts) + ".")
L.append("- Not HOLDS: " + "; ".join("%s (line %d) %s" % (c["id"].split("-")[1], c["line"], c["verdict"]) for c in nothold) + ".")
L.append("- Plates only (owner's rule): DEV is 21 plates + 19 bowls (66 / 56 items), TEST 15 + 14 (57 / 44); on plates P8a still lifts own-name accuracy (DEV 69.7 -> 87.9, TEST 56.1 -> 82.5) but the baseline per-name volume is 36.5 / 64.0 not 65 / 89, A1 does not move on TEST plates, and negative boxes do not harm lifted mIoU on plates.")
L.append("- Evidence: results/sp2/{dev,test} are committed only on branch worktree-state-of-work-and-fixes (commit 71dfb72e), read by git archive; 307 of 308 report.md cells and 69 of 69 document table cells reproduce from the row-level files (" + SCRIPT + "); not checkable: nightgen-val figures and runtimes (cluster only), plate-only paired intervals for mIoU and pair-separation (no per-scene rows), all numbers carry oracle names and counts.")
L.append("")
L.append("| id | line | verdict | quote | numbers | source file | source key | value in file | recomputed | plates only | later fate | reason | proposed banner |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for c in claims:
    L.append("| " + " | ".join(cell(x) for x in (c["id"], c["line"], c["verdict"], c["quote"], c["numbers"], c["source_file"], c["source_key"], c["value_in_file"], c["recomputed"], c["plates_only"], c["later_fate"], c["reason"], c["proposed_banner"])) + " |")
L.append("")
L.append("Other observations (not claims): the P7 sweep criterion is saturated (65 configs, 0.9956-0.9985), 8 configs tie exactly at rank 2 and eval.sp2_sweep_report breaks ties by the reverse-sorted config string, so the top-3 choice of P7a / P7b was arbitrary; P3 round 2 equals round 1 in own-name accuracy and mIoU but the name wrong-area share differs by 0.16 pp (25.33 vs 25.16 %); P0r reproduces P0 (mIoU 0.8461 both, own-name and A1 rows identical) though some item volumes differ by up to 3.6 points; the document's CIs come from B = 2000 bootstraps and report.md's from B = 5000 (endpoints differ by at most 0.2); the gt_poses bug of COORDINATION.md line 398 does not touch these scenes (exact for all 40 DEV and 29 TEST scenes).")
with open(OUT + "samprompt2.md", "w") as f:
    f.write("\n".join(L) + "\n")
print(cnt)
for c in claims:
    print(c["id"], c["line"], c["verdict"])
