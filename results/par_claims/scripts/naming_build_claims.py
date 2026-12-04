"""naming claims audit: writes results/par_claims/naming.json and naming.md from the claim table below.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_build_claims.py

Every quote is checked against the document (substring of the stated line, found by search); the numbers that come from the recompute scripts are read
from results/par_claims/naming_recompute/*.json and asserted against the values typed into the text, so that the text cannot drift from the files.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

DOCS = {"docs/CROP_NAMING.md": (K.DOCS / "CROP_NAMING.md").read_text().splitlines(), "docs/NAME_3D.md": (K.DOCS / "NAME_3D.md").read_text().splitlines()}
R = K.OUT
S = "results/par_claims/scripts/"
rc = {p.name: json.loads(p.read_text()) for p in R.glob("0*.json")}


def find_line(doc, segs):
    lines = DOCS[doc]
    hits = [i + 1 for i, ln in enumerate(lines) if all(s in ln for s in segs)]
    assert len(hits) == 1, (doc, segs[0][:50], hits)
    return hits[0]


# ----------------------------------------------------------------------------- numeric self-checks against the recompute outputs
c2 = rc["02_cropname_checks.json"]
c4 = rc["04_name3d_recompute.json"]
c5 = rc["05_misc_checks.json"]
c7 = rc["07_madima_clusters.json"]
assert all(v["doc_matches_rule"] for k, v in c2["A_selection"].items() if not k.startswith("FR1/N4"))
assert abs(c2["G_n0_split_shift"]["n0_exact_if_DEV_rates_on_TEST_mix"] - 0.2751) < 5e-4 and abs(c2["G_n0_split_shift"]["n0_exact_if_TEST_rates_on_DEV_mix"] - 0.1523) < 5e-4
assert c4["freeze_replication"]["n_eligible"] == 74 and c4["freeze_replication"]["frozen"] == "mcpm / C2.R.k5.K10.T0"
assert round(100 * c4["paired"]["dev:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["plate"]["price"]["d"][0], 1) == 19.7
assert round(100 * c4["paired"]["test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["plate"]["price"]["d"][0], 1) == 5.3
assert round(100 * c4["paired"]["test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["plate"]["exact"]["d"][0], 1) == -1.8
assert round(100 * c4["recall_paired"]["5 views minus 1 view (pooling), @30"]["all"]["exact"]["d"][0], 1) == 5.7
assert round(c5["kcal_gap_closed"]["test"]["arms"]["mcpm:C2.R.k5.K10.T0"]["closes_pct_of_gap"], 0) == 29
assert c7["design"]["distinct_items_meal_x_true_name"] == 17 and c7["design"]["meals"] == 10

CLAIMS = []


def add(**kw):
    CLAIMS.append(kw)


# ============================================================================= docs/CROP_NAMING.md
add(doc="docs/CROP_NAMING.md",
    quote=["Status: DONE 2026-12-03 (DEV tuned, frozen, TEST run once). The pre-declaration and its amendments were committed before the TEST generation; results follow them."],
    numbers="First committed version of the document (pre-declaration plus the DEV amendments, 37 lines): bebf7232, 2026-12-03 00:18:25 -0600. Final document and results: 61b11c42, 00:58:43. TEST jobs 35542731 and 35544632 (doc L131). Frozen set: 8 arms plus N0, ORACLE, 8 GT-mask controls and 1 ceiling arm.",
    source_file="results/par_claims/naming_recompute/08_git_order_cropname.txt (git log of docs/CROP_NAMING.md and results/cropname); results/cropname/dev_all_arms.json; results/cropname/test_frozen.json",
    source_key="dev_all_arms.json: keys '<model>:sam:<arm>' (128 deployable SAM arms in 9 model x family pools, 260 keys in all); test_frozen.json: arms (19 keys), n_scenes, n_items",
    value_in_file="Commit order as in the numbers field; test_frozen.json holds 19 arms (N0, ORACLE, 8 frozen, 8 controls, q32_896:sam:C-dim-o), n_scenes 29, n_items 101.",
    recomputed={"value": "The declared selection rule (price, then exact, then per-scan kcal; per model and family; '-o' ceiling arms and ensembles excluded) applied to dev_all_arms.json returns 8 of 8 frozen arms. Margin of the winner over the runner-up in DEV price: 0.0 points (8B open joint, 8B closed, Food-R1 closed) and 0.8 to 3.3 points for the other five; 10 of the 20 8B closed-list candidates lie within 3 points of the winner.",
                "script": S + "naming_02_cropname_checks.py"},
    plates_only="n/a (process claim)",
    later_fate="The 29 TEST scenes were scored again by later studies (docs/NAME_3D.md section 1: heat phase 1 / Part A, dishfit, corrfit TEST29, a Gemini naming arm, then name3d), so TEST is not a fresh set for them (docs/CONFIRM_PREREG.md deviations row 2). The first commit already holds the DEV amendments, so the heading 'Pre-declaration (before any scoring)' (L8) can be checked against TEST only. The submission times of the TEST jobs are not in the repository; their job ids precede corrfit_run 35543072, logged at 01:30 EST = 00:30 CST (COORDINATION.md L95-96).",
    verdict="HOLDS",
    reason="The commit order matches the sentence: the document with pre-declaration and amendments (00:18:25) precedes the commit with results (00:58:43), and the frozen arm list is reproducible from the DEV file by the declared rule. Limits: the pre-declaration was not committed before the DEV rounds, and the submission times of the TEST jobs cannot be read from the repository.",
    proposed_banner="TEST was run once by this study; the same 29 TEST scenes were scored again by later studies (docs/NAME_3D.md section 1).")

add(doc="docs/CROP_NAMING.md",
    quote=["**Per-instance multi-view crop naming roughly doubles to triples exact accuracy and doubles lenient (price) accuracy; the kcal gain is small and not significant.** TEST, exact: N0 10.9 [5.7, 16.8] -> 22-36 % (best deployable: Qwen3-VL-8B closed a30 at 896 px, 35.6 [25.0, 46.7], paired +24.8 [15.8, 34.3]); price: 24.8 -> 36-52 % (paired +10 to +27, every CI excludes 0). DEV shows the same direction (price +11 to +19)."],
    numbers="TEST (101 items, 29 scenes): N0 exact 10.9 [5.7, 16.8], price 24.8; 8B closed a30 at 896 px (N2) exact 35.6 [25.0, 46.7], paired +24.8 [15.8, 34.3]. Eight frozen arms: exact 21.8 to 35.6, price 34.7 to 51.5, paired price +9.9 to +26.7. DEV paired price +2.5 to +18.9.",
    source_file="results/cropname/test_frozen.json; results/cropname/dev_frozen.json",
    source_key="test_frozen.json arms['N0'].exact; arms['q8_896:sam:C-dim-a30'].exact / .d_exact / .d_price; the same keys of the other 7 frozen arms; dev_frozen.json arms[...].d_price / .d_exact",
    value_in_file="N0 exact [0.1089, 0.0571, 0.1685]; q8_896:sam:C-dim-a30 exact [0.3564, 0.2500, 0.4673], d_exact [0.2475, 0.1584, 0.3435]. Lower CI bound of d_price over the 8 arms: 7 above 0, one (q32_896:sam:P-O-dim-sc, 9.9 [0.0, 19.15]) exactly 0.0. DEV: d_price 2.5 (Food-R1 open) to 18.9 (32B open); the DEV d_exact CI excludes 0 for 1 of 8 arms (8B plate pass).",
    recomputed={"value": "All 342 cells of the DEV, TEST and control tables (2 x 19 rows x 9 columns) equal the strings the scorer's formatter gives for the committed JSON (0 differences). Ranges above computed from the same JSON.",
                "script": S + "naming_01_trace_cropname.py; " + S + "naming_02_cropname_checks.py"},
    plates_only="TEST plates, N = 57 items / 15 scenes (strata of the committed JSON, unpaired CIs): N0 exact 10.5 [3.4, 18.6], price 22.8 [12.7, 33.3]; 8B closed a30 exact 31.6 [16.1, 48.1], price 45.6 [29.2, 62.8] (+21.1 / +22.8 points); 8B open joint exact 22.8, price 45.6. DEV plates, N = 66 / 21 scenes: N0 exact 34.8, price 47.0; closed a30 37.9 / 53.0 (+3.1 / +6.0). Paired plate-only CIs cannot be recomputed: the per-item rows of these arms are on the cluster, not committed.",
    later_fate="The same arm is B0 of docs/NAME_3D.md (its re-run reproduces 125 of 129 DEV names). The GEMINI TEST run (docs/GEMINI_NAMING_TEST.md on branch exp/gemini-naming-test, COORDINATION.md L368-374) re-uses these TEST numbers as its reference (exact 35.6 [25.0, 46.7], price 47.5). Not adopted into FROZEN-1 (claim C06).",
    verdict="HOLDS",
    reason="Every number traces. Two small slips: 'every CI excludes 0' fails for the 32B plate pass (lower bound exactly 0.0) and the price range is 34.7 to 51.5, not 36 to 52. The size of the gain is specific to TEST (claim C05): N0 is 10.9 % there against 35.2 % on DEV, and on DEV the same arm gains +5.7 [-6.2, +17.1] exact points (the exact CI includes 0 for 7 of the 8 arms). On plates the TEST gain is of the same size (about +21 exact, +23 price points).",
    proposed_banner="TEST only (101 items, 57 of them on plates): N0 is unusually low there (10.9 %, DEV 35.2 %), so the gain of +24.8 exact points is TEST-specific; the same arm gains +5.7 [-6.2, +17.1] on DEV.")

add(doc="docs/CROP_NAMING.md",
    quote=["Kcal: per-scan total -2 to -10 points (best 8B N1 -9.0 [-21.3, +0.7], N2 -8.6 [-24.2, +4.0]) but no deployable frozen arm has a paired CI excluding 0 on TEST, and per-item kcal does not move on TEST (-3.6 to +3.2, CIs about +-10). The pre-declared adoption bar (a TEST kcal CI excluding 0) is therefore NOT met; naming accuracy is the supported claim. Even the ORACLE name on every instance gives only per-scan 18.2 [12.5, 26.3] (TEST) / 11.2 (DEV), so names alone cannot reach the 10 % target; the best arms capture about half of the per-scan oracle gain on TEST and about 40 % on DEV."],
    numbers="TEST paired per-scan kcal -1.7 to -9.5 points (8 frozen arms), per-item -3.6 to +3.2, no CI excludes 0; ORACLE per-scan 18.2 [12.5, 26.3] TEST, 11.2 [6.3, 18.2] DEV; N0 35.2 TEST, 42.8 DEV; oracle-gain share of the best three arms 51 to 56 % (TEST), 35 to 44 % (DEV).",
    source_file="results/cropname/test_frozen.json; results/cropname/dev_frozen.json",
    source_key="arms[k].d_kcal_scan / .d_kcal_item / .kcal_scan; arms['ORACLE'].kcal_scan; arms['N0'].kcal_scan",
    value_in_file="TEST d_kcal_scan from -9.52 to -1.73, none of the 16 scan / item CIs excludes 0; ORACLE kcal_scan TEST [18.23, 12.49, 26.30], DEV [11.19, 6.30, 18.17]; N0 kcal_scan TEST 35.19, DEV 42.77.",
    recomputed={"value": "Oracle-gain share from the committed medians, O-dim-j / C-dim-a30 / 32B O-dim-sc: TEST 0.53 / 0.51 / 0.56, DEV 0.35 / 0.44 / 0.41.", "script": S + "naming_02_cropname_checks.py"},
    plates_only="n/a: kcal is not stratified by vessel in the committed files; per-scan APE needs the re-priced stored runs, which are on the cluster only.",
    later_fate="Consistent with the re-pricing in docs/NAME_3D.md (results/name3d/test/kcal_test_sam.md: N0 35.2 / 45.3, true names 18.2 / 27.2, 8B B0 23.1 / 44.5). FROZEN-1 does not use this arm (claim C06).",
    verdict="HOLDS",
    reason="All paired kcal intervals include 0 on TEST, so the adoption bar is not met as written. One wording point: the DEV oracle interval [6.3, 18.2] contains 10 %, so 'names alone cannot reach the 10 % target' is shown on TEST (interval above 10) and not on DEV.",
    proposed_banner=None)

add(doc="docs/CROP_NAMING.md",
    quote=["Foods that are 0 % exact and price in EVERY tabulated Qwen arm including the GT-mask controls (DEV+TEST): gyoza (24 items), falafel (21), crab cake (10), quickbread, meatloaf, melons, tomato.",
           "the problem is the scanned MetaFood3D textures themselves, which no crop or white balance fixes"],
    numbers="Oracle label space: exact 73.0 (32B, DEV, SAM crops; GT-mask version also 73.0), 64.8 (8B, DEV, 448 px; GT-mask 65.6), 67.3 (32B, TEST, SAM crops only). TEST controls against their SAM arms (L104, 'within 1-3 points'): exact gaps 0 to -3.0, price gaps -7.9 to +3.0 (2 of 16 beyond 3 points). Zero list: gyoza 13 + 11, falafel 7 + 14, crab cake 4 + 6 (DEV + TEST items).",
    source_file="results/cropname/dev_frozen.json, test_frozen.json (strata[arm].food, arms[...]); results/cropname/dev_all_arms.json (qwen8b:gt:C-dim-o, qwen32b:gt:C-dim-o)",
    source_key="strata[k].food[name].exact / .price over the 15 DEV and 13 TEST Qwen arms of the tables (controls included, ceiling arm separate)",
    value_in_file="Deployable Qwen arms: exact and price are 0 for gyoza (24 items), falafel (21), crab cake (10), quickbread (5), melons (5) and tomato (6). Meatloaf: q32_896:sam:C-dim-a10 on DEV has price 0.5 of 2 items (exact 0). The 32B label-space ceiling arm (tabulated) names gyoza, falafel and meatloaf right in some cases; only crab cake, melons, quickbread and tomato stay at 0 there. Control gaps (TEST, control minus SAM arm), 8 arms in the order of the table: price 0.0, +1.0, +3.0, -4.0, -7.9, +3.0, -2.0, -3.0; exact 0.0, 0.0, -2.0, -1.0, -3.0, -1.0, 0.0, -2.0.",
    recomputed={"value": "Zero-food and control-gap tables from the committed strata and arm values; food strata are item-level over plates and bowls (no vessel split of the food table).", "script": S + "naming_02_cropname_checks.py"},
    plates_only="Label-space ceiling on plates (32B C-dim-o at 896 px): DEV exact 71.2 [59.0, 82.9] (N = 66), TEST exact 61.4 [49.1, 72.4] (N = 57), against 73.0 / 67.3 on all items. The food-level zero list is not available by vessel.",
    later_fate="docs/NAME_3D.md section 8 (H-A) replaced the texture attribution ('not an established fact'; a claim from a 20-failure single-rater inspection and 4 real-photo items) and the GEMINI note (COORDINATION.md L505-508) says the DEV / TEST contrast cannot isolate a render effect and that the measured cap is the a30 shortlist (recall@30 54.1 % DEV, 45.5 % TEST, equal to shortlist_recall_*.json). In NAME_3D F2 (results/name3d/dev/F2_q8_gt_price.md) a retrieval arm names 8 of 13 DEV gyoza right, G arms 2 of 7 falafel; clean splat renders (arm E) are worse than camera crops (-9.0 [-15.8, -2.3] for the 8B B0), which neither supports nor tests the texture story. NAME_3D D6 (L230) repeats the zero list from 38 pooled arms ('26 items are missed by every arm ... falafel 7 / 7'); the committed F2 file pools 41 arms including the three G arms: 24 items missed by every arm, falafel 5 of 7 (two fixed by G1 arms; totals: any arm right 98, doc 96). The 20-failure sheet (L105) was not kept: UNTRACEABLE (results/cropname is identical in the state-of-work worktree).",
    verdict="OVERSTATED",
    reason="The ceiling rates hold and about a third of the instances stay wrong even with the 52-name label space, also on GT-mask crops on DEV (65.6 / 73.0). Three statements go beyond the files: (1) 'within 1-3 points' (L104): 2 of the 16 TEST comparisons (8 arms, exact and price) differ by more, both on price (32B closed a10 -7.9, 32B open -4.0), where the GT-mask control is the lower one; the conclusion that GT masks do not help stands, and the DEV controls ran at 448 px against 896 px arms; (2) the zero list: meatloaf is not at 0 % in every arm, and the tabulated ceiling arm names gyoza and falafel in some cases; (3) the cause 'the textures themselves' rests on a single-rater inspection that was not kept and on no clean-render test, and NAME_3D withdrew it as an established fact.",
    proposed_banner="The texture explanation is not established (docs/NAME_3D.md section 8, H-A and Amendment A1): the label-space ceiling still misses a third of the items, a retrieval arm names 8 of 13 DEV gyoza, and meatloaf is not at 0 % in every arm.")

add(doc="docs/CROP_NAMING.md",
    quote=["**Winner's curse and split shift.** TEST N0 is much worse than DEV N0 (exact 10.9 vs 35.2): TEST holds more gyoza / falafel / crab cake / tomato items, which every arm gets wrong; absolute TEST accuracies of the frozen arms are lower than their DEV selection values (e.g. 8B open joint price 59.8 -> 46.5), the paired deltas to N0 are the transferable quantity."],
    numbers="N0 exact 35.2 (DEV) to 10.9 (TEST), price 45.1 to 24.8. Frozen arms lose 8.2 to 21.9 points of price from DEV to TEST (8B open joint 59.8 to 46.5). Paired exact delta to N0 of 8B closed a30: +5.7 [-6.2, +17.1] (DEV) and +24.8 [+15.8, +34.3] (TEST).",
    source_file="results/cropname/dev_frozen.json; results/cropname/test_frozen.json (arms and strata[arm].food)",
    source_key="arms[k].exact / .price / .d_exact / .d_price; strata['N0'].food[name].n / .exact",
    value_in_file="All 8 frozen arms are lower on TEST in absolute price (shifts -8.2 to -21.9, N0 -20.3). Paired deltas to N0 are higher on TEST for 7 of 8 arms in price (e.g. 8B closed +10.7 to +22.8, 32B open +18.9 to +26.7) and for 8 of 8 in exact (-3.3 to +12.3 on DEV, +10.9 to +24.8 on TEST). Foods at 0 % in every deployable arm are 25.4 % of the DEV items (31 of 122) and 39.6 % of the TEST items (40 of 101). N0 exact on the other foods: 47.3 % (n = 91) on DEV, 18.0 % (n = 61) on TEST.",
    recomputed={"value": "Direct standardisation of N0's per-food exact rates: DEV rates on the TEST food mix give 27.5 %, TEST rates on the DEV mix give 15.2 %, so the food mix explains 4.3 to 7.7 of the 24.4-point fall. Largest within-food falls of N0: muffin 7 of 11 to 2 of 16, egg 7 of 7 to 1 of 3, broccoli 10 of 11 to 1 of 3, tofu 3 of 5 to 1 of 7.",
                "script": S + "naming_02_cropname_checks.py"},
    plates_only="Same shift on plates: N0 exact 34.8 (N = 66) on DEV, 10.5 (N = 57) on TEST; 8B closed a30 exact 37.9 to 31.6, price 53.0 to 45.6.",
    later_fate="The GEMINI note (COORDINATION.md L505-506) calls the DEV / TEST difference of an arm noise or selection at n = 122 / 101; docs/NAME_3D.md Amendment A1 item 6 refuses to reason from it. The sentence itself was not corrected in CROP_NAMING.",
    verdict="OVERSTATED",
    reason="The absolute drop and the N0 collapse are right. The explanation is partial: the larger share of foods that no arm names explains 4 to 8 of the 24 points; the rest is N0 failing on foods it named on DEV (muffin, egg, broccoli, tofu). 'The paired deltas to N0 are the transferable quantity' is not what the files show: the deltas change a lot between splits because N0 moved. Only the eight frozen arms were scored on TEST, so the selection bias of the DEV winners against the other arms of their pools is not measured in this document.",
    proposed_banner="N0 falls from 35.2 % (DEV) to 10.9 % (TEST); the food mix explains 4 to 8 of those 24 points. The paired deltas to N0 are not stable between splits (exact +5.7 on DEV, +24.8 on TEST for C-dim-a30).")

add(doc="docs/CROP_NAMING.md",
    quote=["It lifts exact accuracy 10.9 -> 35.6 % and lenient accuracy 24.8 -> 47.5 % on TEST (paired CIs exclude 0), costs about 23x the calls and 29x the prompt tokens of N0, and moves kcal by -8.6 [-24.2, +4.0] per scan and -2.1 [-12.7, +6.9] per item: a naming improvement, not a demonstrated calorie improvement."],
    numbers="C-dim-a30 (Qwen3-VL-8B, dim crops, 896 px, 4 views, open names then a 30-label closed list) on TEST: exact 35.6 [25.0, 46.7], price 47.5 [37.1, 58.7], paired +24.8 [15.8, 34.3] / +22.8 [13.6, 33.0], kcal -8.6 [-24.2, +4.0] per scan and -2.1 [-12.7, +6.9] per item; 23 calls and about 40 k prompt tokens per scan against 1 call and about 1.4 k for N0.",
    source_file="results/cropname/test_frozen.json; results/name3d/dev/costs_dev.json (cost cross-check); docs/FROZEN_CONFIG.md rows 5 and 5b",
    source_key="test_frozen.json arms['q8_896:sam:C-dim-a30'].exact / .price / .d_exact / .d_price / .d_kcal_scan / .d_kcal_item; costs_dev.json q8.b0_prompt_tokens_per_instance",
    value_in_file="exact [0.3564, 0.25, 0.4673], price [0.4752, 0.3708, 0.5872], d_price [0.2277, 0.1359, 0.3297], d_kcal_scan [-8.63, -24.23, 4.04], d_kcal_item [-2.14, -12.73, 6.94]. Cost cross-check: costs_dev.json gives 10,420 prompt tokens and 6 calls per instance for this recipe on the 8B, times 3.8 instances per scan = 39.6 k tokens and 22.8 calls (matches '23 calls, about 40 k').",
    recomputed=None,
    plates_only="Accuracy on TEST plates, N = 57: exact 31.6 [16.1, 48.1], price 45.6 [29.2, 62.8] (strata; N0 10.5 / 22.8). Kcal by vessel: n/a (not stratified, rows on the cluster).",
    later_fate="SUPERSEDED as the recommended namer. After name3d, FROZEN-1 names with A5 (C2.R.k5.K10.T0: MiniCPM-V 4.6 choosing among a SigLIP 2 So400m top-10 shortlist over 5 views; docs/FROZEN_CONFIG.md row 5, docs/NAME_3D.md D8). A5 is +5.0 [-1.0, +12.2] above this arm's re-run on TEST (not significant) with 1 VLM call per instance instead of 6. FROZEN-1's comparison namer is the shipped naming.name_scan, 'NOT this namer' (FROZEN_CONFIG row 5b). docs/INDEX.md lists cropname as not adopted. On the two real scans (docs/REAL_CHECK.md T10, N = 4 items) this recipe is 2 of 4 strict (the closed list picks 'kiwifruit'), the open joint answer 4 of 4. CONFIRM results: sealed, not audited.",
    verdict="SUPERSEDED",
    reason="The numbers hold and the 8B recipe stays the strongest 8B baseline, but the recommendation did not reach the frozen configuration: A5 replaced it. The cost ratio cannot be fully traced: the N0 side (1 call, about 1.4 k tokens, 0.17 s) and the GPU seconds (1.9 s per scan; 32B 2.3 times, L109 and L114) come from usage.json files on the cluster ($S/cropname/out*/<tag>/<split>/usage.json), not committed and not in the state-of-work worktree (results/cropname is identical there): UNTRACEABLE for those parts.",
    proposed_banner="Superseded for the frozen configuration by A5 (docs/NAME_3D.md D8, docs/FROZEN_CONFIG.md row 5): this 8B closed-list recipe is B0 of NAME_3D and the strongest 8B baseline, not the recommended namer.")

# ============================================================================= docs/NAME_3D.md
add(doc="docs/NAME_3D.md",
    quote=["Status: PRE-DECLARATION, written and committed BEFORE any naming score of a new arm was computed (2026-12-03)."],
    numbers="Commit order (author time, -0600): pre-declaration 1d8c474b 13:03:04 ('no naming score yet'); A1 / A2 ce27f0c9 13:11:03 ('no scores yet'); A3 70818c07 14:19:23; A4 1357fedc 14:42:18 ('before any VLM arm was scored'); A5 180e02bb 15:39:14 (post hoc, flagged); freeze record 61566951 15:44:42; DEV results e20185cb 16:12:25; TEST result fb64295e 16:45:40; final results 9b4583f3 19:54:21.",
    source_file="results/par_claims/naming_recompute/08_git_order_name3d.txt (git log of docs/NAME_3D.md and results/name3d)",
    source_key="git log --format='%h %ad %s' of docs/NAME_3D.md results/name3d",
    value_in_file="As in the numbers field. The document now holds the DEV, TEST, real-scan, nightgen, arm E and Madima23 results and a summary (L173-284).",
    recomputed=None,
    plates_only="n/a (status line)",
    later_fate="docs/INDEX.md marks the header as stale. The 'EST' times in the amendment headings (A1 ~14:30, A3 ~15:30, A4 ~16:05, A5 ~16:50) are 11 to 23 minutes later than the commits converted to EST (14:11, 15:19, 15:42, 16:39), so only the commit order is evidence. A5 was adopted into FROZEN-1 (docs/FROZEN_CONFIG.md row 5).",
    verdict="SUPERSEDED",
    reason="As a status the line is out of date: the file is complete and its own RESULTS sections and SUMMARY AND ANSWER (L173-284) supersede it. As a statement about order it is true: the pre-declaration commit says no score yet, the A5 amendment and the freeze record precede the TEST run (17:35-17:45 EST = 16:35-16:45 CST), and the amendment A5 itself is labelled post hoc after the DEV grid.",
    proposed_banner="Status: FINAL. Null result for 3D-scene input; A5 (C2.R.k5.K10.T0) adopted into FROZEN-1. Sections 0-8 and Amendments A1-A5 are the pre-declaration as written; results are in the RESULTS sections.")

add(doc="docs/NAME_3D.md",
    quote=["D1. Main answer on the 8B: nothing in the pre-declared arms beats B0 (GT-DEV, Qwen3-VL-8B; B0 `price` 56.6, `exact` 41.0)"],
    numbers="B0 price 56.6 [46.0, 66.4], exact 41.0; paired price vs B0: A2-5 +2.5 [-1.7, +6.7], B +2.5 [-0.8, +6.3], B+A +2.5 [-1.6, +6.8], C2 R top-10 -1.6 [-10.8, +7.5], C2 union top-10 +4.9 [-5.0, +14.9], scene prompt -10.7 [-20.9, -1.6], G1.both +7.4 [0.0, +14.4]; family p / Holm: A 1.0 / 1.0, B 0.45 / 1.0, AB 0.51 / 1.0, C 1.0 / 1.0, D 0.077 / 0.46, G 0.32 / 1.0; 'no arm qualified' under the original rule.",
    source_file="results/name3d/dev/report_dev.md (section 1, GT q8); results/name3d/dev/freeze_narrow_rule.md / .json",
    source_key="report_dev.md rows c4.T0.Cj, n1.T0.Cj, n5.T0.Cj, n5.T0.Cmaj, c4.T1.Cj, n5.T1.Cj, C2.R.k5.K10.T0, C2.U.k5.K10.T0, S0.open, G1.both, n5.T0.Oj; freeze_narrow_rule.md decision and family line",
    value_in_file="All D1 rows equal report_dev.md (price, exact, d price [CI], b/c); decision 'no arm qualified'; families D 0.0766 / 0.4598, G 0.3233 / 1.0, B 0.4531 / 1.0, AB 0.5078 / 1.0, A 1.0 / 1.0, C 1.0 / 1.0.",
    recomputed={"value": "The GT-condition arms re-scored from the committed raw names agree with the study's per-item records (23 arms, 0 items differ) and reproduce the committed paired values; plate-only paired values below.", "script": S + "naming_04_name3d_recompute.py"},
    plates_only="DEV plates (even-numbered scenes), N = 66 items / 21 scenes, paired price vs the 8B B0: A2-5 +3.0 [-4.3, +10.8], B +3.0 [-2.8, +9.5], B+A +4.5 [-1.5, +11.5], C2 R top-10 +6.1 [-6.9, +19.3], C2 union +13.6 [0.0, +28.3], scene prompt -4.5 [-17.1, +8.6], open name 5 views +9.1 [+1.5, +17.2] (secondary); G1.both +13.6 [+2.9, +25.0] is in-sample (tau, kappa were fitted on the even-numbered scenes, which are the plate scenes).",
    later_fate="The nightgen-val check (results/name3d/ng/ng_table.md, 383 items, 8B, GT instances) agrees: 3D views -0.3 [-1.4, +0.8], size text 0.0 [-1.1, +1.0]. The secondary open-name arm is positive there too (+10.4 [+7.8, +13.2]). The scene prompt changes sign (claim C14).",
    verdict="HOLDS",
    reason="Numbers, the decision and the family p-values equal the committed files; no pre-declared 8B arm has a CI that excludes 0 (G1.both's lower bound is 0.0 and it fails its own odd-scene clause). Plates alone give the same null. One caution: in these scenes the even / odd split used by A4 and A5 is the plate / bowl split (all 36 even-numbered scenes are plates, all 33 odd-numbered ones bowls), so 'fitted on even, checked on odd' is a fit on plates checked on bowls.",
    proposed_banner="The 66 DEV plate items give the same null for the 8B arms (A2-5 +3.0 [-4.3, +10.8]); G1.both on plates (+13.6 [+2.9, +25.0]) is in-sample. The even / odd DEV halves are the plate / bowl halves.")

add(doc="docs/NAME_3D.md",
    quote=["the owner's literal idea (\"give a 3D scene to a scene-understanding model and let it name the foods\") does not work with the open point-cloud models of 2023-24"],
    numbers="DEV, GT instances, N = 122: Uni3D top-1 price 0.8 to 5.7 % over the 10 V1 configurations (B, swapyz 5.7, exact 1.6), hit@10 price up to 32.8 %; PointLLM 7B v1.2 with the food prompt price 16.4 %, exact 0 %, 65 of 122 answers 'a boiled egg', 15 'yellow fruit / lemon', 9 'broccoli', 8 'red onion'; 8B B0 56.6 %. Summary item (1) (L282): 0 / 4 on the real scans.",
    source_file="results/name3d/dev/pllm_uni3d_score_dev.md; results/name3d/dev/pointllm_answers_dev.json.gz; results/name3d/real/real_cells.md",
    source_key="pllm_uni3d_score_dev.md section 'gt / retrieval' rows R.uni3d.*.V1.top1 / .hit10 and section 'gt / pllm' rows D.pointllm.P1 / P2; pointllm_answers_dev.json.gz gt.D.pointllm.P2.swapyz",
    value_in_file="Uni3D V1 top-1 price: min 0.8 (b-no-lvis asis), max 5.7 (b swapyz); hit@10 max 32.8; PointLLM P2 price 16.4 [10.5, 23.5], exact 0.0; P1 0.0; answer counts 65 / 15 / 9 / 8 reproduce exactly.",
    recomputed={"value": "Parsed per condition from the committed md and the committed answers file; plate-only from the per-item records.", "script": S + "naming_05_misc_checks.py; " + S + "naming_06_pure3d_plates.py"},
    plates_only="DEV plates, N = 66: Uni3D-B swapyz top-1 price 7.6 [1.4, 15.9], hit@10 37.9 [26.4, 50.0]; PointLLM P2 price 19.7 [10.9, 29.8], exact 0; 8B B0 on the same items 53.0 [39.3, 67.2].",
    later_fate="docs/INDEX.md states the headline as '3D scene input does not name foods'. No later document tests a scene-level 3D model; the A5 arm uses 3D only to choose and pool 2D views.",
    verdict="OVERSTATED",
    reason="The numbers hold, on plates too. The sentence is wider than the test: two object-level point-cloud models of 2023-24 were run on 10 k-point instance clouds built from simulated iphone_v2 depth and GT masks. No scene-level 3D model was run (the whole-scene arm D2 is an image prompt with set-of-marks), and the explanation 'the geometry carries too little appearance' was not tested (no run on a noise-free or mesh-derived cloud is reported).",
    proposed_banner="Scope: two object-level point-cloud models (Uni3D, PointLLM 7B) fail on the DEV plates and bowls (top-1 price 0.8 to 5.7 %, 16.4 %; plates 7.6 %, 19.7 %); no scene-level 3D model was tested, and why they fail is not established.")

add(doc="docs/NAME_3D.md",
    quote=["naming alone closes about 75-80 % of the per-scan gap between the stored names (42.8) and the true names (11.2) on DEV, against 42 % for B0 (the per-scan CIs against B0 include 0)"],
    numbers="DEV, SAM instances, per-scan median APE: N0 42.8, true names 11.2, 8B B0 29.5, 8B / 4B / MiniCPM-V retrieval top-10 arms 18.1 / 17.3 / 19.0. TEST (SAM): N0 35.2, true names 18.2, 8B B0 23.1, A5 30.2.",
    source_file="results/name3d/dev/kcal_models_dev_sam.md; results/name3d/test/kcal_test_sam.md",
    source_key="kcal_models_dev_sam.md rows N0, ORACLE, q8:c4.T0.Cj, q8:C2.R.k5.K10.T0, q4:C2.R.k5.K10.T0, mcpm:C2.R.k5.K10.T0; kcal_test_sam.md rows N0, ORACLE, q8:c4.T0.Cj, mcpm:C2.R.k5.K10.T0",
    value_in_file="DEV per-scan 42.8 [24.8, 51.3], 11.2 [6.3, 18.2], 29.5 [18.0, 40.5], 18.1 [11.2, 34.5], 17.3 [14.3, 33.1], 19.0 [11.2, 27.0]; d scan vs B0 -11.5 [-21.0, +4.4] (8B), -10.5 [-22.2, +1.9] (MiniCPM-V). TEST per-scan 35.2, 18.2, 23.1 [15.2, 31.4], 30.2 [21.7, 40.2]; A5 minus B0 +7.1 [-3.7, +20.6].",
    recomputed={"value": "Share of the N0-to-true-names gap closed: DEV 78.2 / 80.7 / 75.3 % (8B / 4B / MiniCPM-V retrieval arms), 42.1 % (8B B0); TEST A5 29.4 %, 8B B0 71.2 %, MiniCPM-V B0 -8.2 %.", "script": S + "naming_05_misc_checks.py"},
    plates_only="n/a: per-scan kcal is not stratified by vessel in the committed files; the re-priced runs are on the cluster.",
    later_fate="The document's own TEST reading (L251 (4)) reports 'no kcal gain either' for A5. The DEV claim stays in D7 without that contrast. FROZEN-1's DEV dry run (21 plates; tuning data) has per-plate kcal APE 21.8 against 32.0 for BASE, not resolved (docs/FROZEN_CONFIG.md L200). CONFIRM kcal results: sealed, not audited.",
    verdict="OVERSTATED",
    reason="On DEV the shares are right and the CI caveat is stated. Beyond DEV they fail: the MiniCPM-V arm is A5, selected on DEV by price, and on TEST it closes 29 % of the per-scan gap while the 8B B0 closes 71 % (A5 minus B0 +7.1 [-3.7, +20.6]). A reader who quotes '75-80 %' without the TEST row gets a ranking of the two namers for calories that the TEST row does not support.",
    proposed_banner="DEV only, and the MiniCPM-V arm was selected on DEV: on TEST A5 closes 29 % of the per-scan kcal gap (the 8B B0 71 %); A5 minus B0 is +7.1 [-3.7, +20.6].")

add(doc="docs/NAME_3D.md",
    quote=["The configuration does NOT beat the 8B B0 on TEST: `price` +5.0 [-1.0, +12.2] (GT) and +3.0 [-2.9, +8.8] (SAM), `exact` 5-7 points BELOW the 8B's; the DEV gain of +13.1 [+3.3, +23.4] (+5.4 on the odd half) shrank as the odd-half estimate predicted (winner's curse and split shift; the crop-naming study notes that TEST holds more gyoza / falafel / crab cake / tomato items)."],
    numbers="A5 = `C2.R.k5.K10.T0`: MiniCPM-V 4.6 (1.30 B) chooses among the SigLIP 2 So400m top-10 shortlist (V1, 2404 labels) pooled over 5 3D-chosen views, no size text (2.44 B with the embedder). Selected on DEV among 363 (VLM, arm) configurations (74 eligible); DEV price 69.7, exact 54.1; DEV paired vs 8B B0 +13.1 [+3.3, +23.4], even half +19.7, odd half +5.4, SAM +12.3. TEST (29 scenes, 101 items): A5 price 53.5 [44.7, 61.6], vs 8B B0 +5.0 [-1.0, +12.2] (8 / 3, p = 0.23), exact -5.0 [-17.2, +7.0]; SAM +3.0 [-2.9, +8.8], exact -6.9 [-18.3, +3.5]. In NAME_3D, 'A2-5' and 'A1-5' (D1) are family-A arms, not A5; 'Amendment A5' is the freeze rule.",
    source_file="results/name3d/test/score_test_summary.json (+ score_test.md); results/name3d/dev/freeze_A5.json (+ freeze_A5.md)",
    source_key="score_test_summary.json arms.gt.mcpm['C2.R.k5.K10.T0'].dref_price / .dref_exact / .mcref_price and arms.sam.mcpm[...]; freeze_A5.json frozen_row.d / .d_even / .d_odd / .d_odd_ci / .d_sam, n_configs, n_eligible",
    value_in_file="TEST GT dref_price [0.0495, -0.0098, 0.1215], dref_exact [-0.0495, -0.1717, 0.0700], mcref_price b/c 8 / 3; SAM d +3.0 [-2.9, +8.8]. DEV frozen_row d [0.1311, 0.0333, 0.2339], d_even 0.1970, d_odd 0.0536 with CI [-0.0678, 0.1800], d_sam 0.1230; n_configs 363, n_eligible 74.",
    recomputed={"value": "Re-scored from the committed raw names (23 arms, 0 differing items against the study's records) and re-bootstrapped (2000 draws, seed 0): every TEST and DEV value above is reproduced to the last digit. Freeze rule re-applied to the 363 rows: 74 eligible, best q4 / C2.U.k5.K30.T0 (75.4), 21 within reach, frozen mcpm / C2.R.k5.K10.T0 (smallest, 2.436 B; nothing smaller within reach); it ranks 10th of 363 by DEV price. In the 69 scenes every even-numbered scene is a plate and every odd-numbered one a bowl, so 'even half' = plates, 'odd half' = bowls.",
                "script": S + "naming_04_name3d_recompute.py"},
    plates_only="DEV plates (even half), N = 66 / 21 scenes: A5 price 72.7 against 53.0 for the 8B B0, paired +19.7 [+4.8, +34.4] (17 / 4; SAM +21.2 [+7.7, +35.6]), exact +22.7 [+9.1, +37.3]. TEST plates, N = 57 / 15 scenes: A5 52.6 against 47.4, +5.3 [-3.5, +14.5] (6 / 3; SAM +5.3 [-3.5, +13.5]); exact -1.8 [-18.7, +11.5] (SAM -1.8 [-19.2, +11.1]); against its own B0 (28.1) +24.6 [+14.0, +35.3]. Bowls: DEV +5.4 [-6.8, +18.0], TEST +4.5 [0.0, +15.4], exact -9.1 [-25.5, +11.1].",
    later_fate="A5 was kept after its TEST result was known (docs/CONFIRM_PREREG.md deviations row 2; docs/FROZEN_CONFIG.md row 5; COORDINATION.md L719, L865). FROZEN-1 DEV dry run on 21 plates (66 items, tuning data): right name on the right item (price) 71.2 % against 56.1 % for the shipped 8B namer inside the same chain, H4 +15.2 pp [+3.0, +28.3], Holm 0.063, NOT SHOWN (docs/FROZEN_CONFIG.md L194, L198). Real scans: A5 names the kiwi 'mango' in both (price-equivalent, exact wrong; COORDINATION.md L976). The re-test of A5 on unseen scenes: sealed, not audited.",
    verdict="HOLDS_PLATES_DIFFER",
    reason="Numbers equal the committed files and the TEST sentence is right on the mixed set (A5 does not beat the 8B B0; +5.0 [-1.0, +12.2]). Plate-only values differ where the sentence is specific: 'exact 5-7 points BELOW the 8B's' is -1.8 on the 57 plate items (CI [-18.7, +11.5]), the deficit sits on bowls (-9.1 GT, -13.6 SAM); the DEV gain on plates was +19.7, so the drop to TEST plates (+5.3) is larger than the mixed +13.1 to +5.0; and 'the odd-half estimate predicted the shrinkage' compares plates with bowls, not two random halves. A5 was chosen among 363 configurations after the rule was widened post hoc (amendment A5), the closed vocabulary V1 contains the benchmark's own category names (27 of 28, CROP_NAMING L106), and the TEST scenes had been scored by earlier studies.",
    proposed_banner="A5 = C2.R.k5.K10.T0 (MiniCPM-V 4.6 choosing among a SigLIP 2 top-10 shortlist, 5 views), selected on DEV among 363 configurations: DEV +13.1 [+3.3, +23.4] over the 8B B0 (plates +19.7 [+4.8, +34.4], bowls +5.4 [-6.8, +18.0]); TEST +5.0 [-1.0, +12.2] (plates +5.3 [-3.5, +14.5]); exact on TEST -5.0 [-17.2, +7.0] (plates -1.8 [-18.7, +11.5]).")

add(doc="docs/NAME_3D.md",
    quote=["i.e. the shortlist closes about 3/4 of the gap to the 8B (-16.8 -> +5.0) with 1.3 B instead of 8.8 B VLM parameters and 1 instead of 6 VLM calls per instance"],
    numbers="TEST, GT instances: price MiniCPM-V B0 31.7, 8B B0 48.5, A5 53.5 (gain +21.8, gap 16.8); exact 19.8, 35.6, 30.7 (gain +10.9, gap 15.8). SAM: price 30.7, 48.5, 51.5 (+20.8 of 17.8); exact 18.8, 36.6, 29.7 (+10.9 of 17.8).",
    source_file="results/name3d/test/score_test_summary.json; results/name3d/test/score_test.md",
    source_key="arms.gt.mcpm['c4.T0.Cj'].price / .exact; arms.gt.mcpm['C2.R.k5.K10.T0'].price / .exact / .d_price; arms.gt.q8['c4.T0.Cj'].price / .exact",
    value_in_file="price 0.3168, 0.4851, 0.5347; exact 0.1980, 0.3564, 0.3069; dref_price of MiniCPM-V B0 -16.8 [-22.9, -10.6], d_price of A5 +21.8 [+13.9, +30.3].",
    recomputed={"value": "Share of the price gap to the 8B closed by A5: 130 % (GT), 117 % (SAM); of the exact gap 69 % (GT), 61 % (SAM). On plates (GT): gap 47.4 - 28.1 = 19.3, gain +24.6 = 127 %.", "script": S + "naming_04_name3d_recompute.py"},
    plates_only="TEST plates, N = 57: MiniCPM-V B0 28.1, 8B B0 47.4, A5 52.6; A5 minus own B0 +24.6 [+14.0, +35.3] (16 / 2), exact +14.0 [+3.4, +25.5]; A5 minus 8B B0 +5.3 [-3.5, +14.5].",
    later_fate="Not corrected. The parenthesis '(-16.8 -> +5.0)' is right; the word 'about 3/4' is not.",
    verdict="WRONG",
    reason="The sentence contradicts its own numbers: the shortlist adds +21.8 price points to a MiniCPM-V B0 that is 16.8 below the 8B, so it closes the whole gap (130 %) and ends 5.0 above the 8B (not significant). 'About 3/4' fits only the exact accuracy (69 %). Also, the 1.3 B counts the VLM only; with the SigLIP 2 embedder the configuration is 2.44 B, which D8 states.",
    proposed_banner="The shortlist lifts MiniCPM-V from 31.7 to 53.5 price on TEST (+21.8 [+13.9, +30.3]), more than the 16.8-point gap to the 8B B0 (A5 minus 8B B0 +5.0 [-1.0, +12.2]); on exact it closes 69 % of the gap. Size 1.3 B VLM + 1.1 B embedder.")

add(doc="docs/NAME_3D.md",
    quote=["on real photographs of real meals the direction of the synthetic result holds for all five models (the retrieval shortlist adds +6 to +18 points, 8B included, which it did not on the renders), with N = 34 items and CIs of +-12-15 points, so it is supporting evidence, not an estimate"],
    numbers="Madima23 real-food bundle: 20 scenes, 34 scored cells. Retrieval top-30 + own VLM, paired price vs own B0: 8B +11.8 [+2.9, +23.5], 4B +5.9 [-3.3, +18.2], 2B +17.6 [+6.1, +31.2], Qwen3.5-2B +17.6 [+6.1, +29.4], MiniCPM-V +17.6 [-2.9, +37.5]; A5's own top-10 for MiniCPM-V +11.8 [-7.9, +31.2].",
    source_file="results/name3d/madima/madima_table.md; results/name3d/madima/score_real_summary.json; docs/MADIMA23.md",
    source_key="madima_table.md rows C2.R.k5.K30.T0 and C2.R.k5.K10.T0 per model; MADIMA23.md data card",
    value_in_file="The five top-30 deltas and the MiniCPM-V top-10 delta equal the table. The 20 scenes are Meal10-19, each at 40 cm and 60 cm; the two scenes of a meal hold the same foods (docs/MADIMA23.md, COORDINATION.md L768: Meal10-19 real food, 17 items).",
    recomputed={"value": "17 distinct items (meal x true name), 10 meals. With the meal as bootstrap cluster (10 clusters): 8B +11.8 [0.0, +25.0], 4B +5.9 [-5.3, +17.9], 2B +17.6 [+5.9, +31.2], Qwen3.5-2B +17.6 [+5.3, +34.2], MiniCPM-V +17.6 [-11.1, +44.1], MiniCPM-V top-10 (A5) +11.8 [-15.6, +35.3]. With one cell per item (40 cm only): 4B top-10 -11.8 [-26.3, 0.0], top-30 -5.9 [-17.7, 0.0]; 8B top-30 +11.8 [0.0, +27.8]. The scene-cluster values reproduce the committed ones.",
                "script": S + "naming_07_madima_clusters.py"},
    plates_only="same: the Madima23 meals are on plates (docs/MADIMA23.md title), no vessel split exists.",
    later_fate="Report-only data (no tuning allowed on it). No later document revises the table. On the two own real scans A5 names the kiwi 'mango' (exact wrong; FROZEN_CONFIG L218; COORDINATION.md L976).",
    verdict="OVERSTATED",
    reason="The table is right and the document calls it supporting evidence. The count is not: 34 cells are 17 distinct foods photographed at two distances, and the bootstrap clusters are scenes, not meals. With 10 meals as clusters the intervals widen (8B lower bound 0.0, MiniCPM-V [-11.1, +44.1]), and with one cell per item the 4B delta is negative, so 'the direction holds for all five models' is true for the 34-cell point estimates only.",
    proposed_banner="N = 17 real-food items from 10 meals, each photographed at 40 and 60 cm (34 cells). With the meal as cluster the retrieval gain is +11.8 [0.0, +25.0] for the 8B and +17.6 [-11.1, +44.1] for MiniCPM-V (top-30).")

add(doc="docs/NAME_3D.md",
    quote=["(2) A VLM given the whole plate with numbered markers (and the measured sizes) is worse than naming each item from its own crops (-10.7 [-20.9, -1.6] without sizes)."],
    numbers="DEV GT, 8B: scene prompt open S0.open -10.7 [-20.9, -1.6] (7 / 20, McNemar p 0.019); S1.open -6.6 [-15.3, +1.6]; S1.closed -4.9 [-13.8, +3.2]; S0.closed -6.6 [-18.1, +3.7]. SAM: S0.open -7.4 [-16.5, +1.7], S1.open -9.0 [-17.6, -1.5]. Family D: p 0.077, Holm 0.46. Nightgen-val (383 items): S0.open +5.5 [+1.3, +9.5], S1.open +5.0 [+0.5, +9.2].",
    source_file="results/name3d/dev/report_dev.md; results/name3d/dev/freeze_narrow_rule.md; results/name3d/ng/ng_table.md",
    source_key="report_dev.md rows S0.open, S1.open, S1.closed (GT and SAM); freeze_narrow_rule.md families line and rows S0.closed, S0.open; ng_table.md rows S0.open, S1.open",
    value_in_file="As in the numbers field.",
    recomputed={"value": "Plate / bowl split of the S0.open difference from the per-item records.", "script": S + "naming_04_name3d_recompute.py"},
    plates_only="DEV plates, N = 66: S0.open vs B0 -4.5 [-17.1, +8.6] (5 gains / 8 losses; SAM -4.5 [-19.4, +11.3]). Bowls, N = 56: -17.9 [-33.9, -3.7] (SAM -10.7 [-20.4, -3.3]). The interval that excludes 0 comes from bowls.",
    later_fate="The nightgen-val result has the opposite sign; the document says so (L270 'the opposite sign to DEV's -10.7') but the SUMMARY does not carry it.",
    verdict="OVERSTATED",
    reason="Of the four scene-prompt arms only S0.open has a CI excluding 0 on DEV, as the smallest p of a family whose Holm-adjusted p is 0.46. On plates the difference is -4.5 [-17.1, +8.6], and on 383 further items it is +5.5 [+1.3, +9.5]. The data support 'not better than per-instance crops' and no more.",
    proposed_banner="The scene prompt is not better than per-instance crops on DEV (S0.open -10.7 [-20.9, -1.6], Holm-adjusted p 0.46; plates -4.5 [-17.1, +8.6]); on 383 nightgen-val items it is +5.5 [+1.3, +9.5].")

add(doc="docs/NAME_3D.md",
    quote=["(3) The 3D reconstruction helps indirectly: (a) it lets the system pool 2D image-text features over the views of one instance, which raises the recall of the true name on the shortlist from 56.6 % exact / 73.8 % price-equivalent @30 (the study's text-based builder) to 91.8 / 94.3 (SigLIP 2 So400m, 5 views), and 1 -> 5 views raises recall @10 from 79.5 to 86.1"],
    numbers="DEV GT, N = 122, true name on the list @30 (exact / price): frozen text builder (8B) 56.6 / 73.8; SigLIP 2 one view 86.1 / 89.3; five views 91.8 / 94.3. @10 exact: builder 54.9, one view 79.5, five views 86.1.",
    source_file="results/name3d/dev/report_dev.md (section 2); results/name3d/E and ng tables for the replication",
    source_key="report_dev.md rows 'frozen builder, B0 views (c4.T0), Qwen3-VL-8B', 'siglip2_so400m pooled retrieval, n1 / n5, V1'",
    value_in_file="All five numbers equal the table (56.6, 73.8, 91.8, 94.3, 79.5, 86.1).",
    recomputed={"value": "Paired recall differences (scene-clustered, 2000 draws), exact @30: one-view SigLIP 2 minus text builder +29.5 [+20.2, +40.0] (36 / 0); five views minus one view +5.7 [+2.5, +9.4] (8 / 1); five views minus builder +35.2 [+25.6, +45.6] (43 / 0), so 84 % of the lift needs no multi-view pooling. @10: +24.6 [+15.3, +34.4] and +6.6 [+0.8, +12.4].",
                "script": S + "naming_04_name3d_recompute.py"},
    plates_only="DEV plates, N = 66, exact @30: builder 54.5, one view 87.9, five views 90.9; pooling +3.0 [0.0, +7.2] (3 / 1); replacing the builder +33.3 [+19.6, +47.3] (22 / 0). @10 pooling +4.5 [-1.8, +12.3].",
    later_fate="Madima23 (one real frame per scene, no 3D at all) shows the retrieval shortlist gain too (8B +11.8; docs/NAME_3D.md L278), and the nightgen-val retrieval top-1 beats B0 without a VLM (+8.1 [+5.6, +10.8] price). The A1 decomposition ('a better shortlist can add up to 30 points of price, a better chooser at most about 15', L118) is contradicted by F3 (L207): with the true name on the list the 8B scores 54.9 (GT) / 52.5 (SAM) against 56.6 / 54.1 for B0, so a perfect list adds nothing for this chooser and its headroom is about 45 points, not 15.",
    verdict="OVERSTATED",
    reason="The numbers hold. The attribution does not: nearly all of the recall lift comes from replacing the text-neighbourhood builder by image-text retrieval of a single crop (+29.5 of +35.2 points at @30); pooling over the 3D-chosen views adds +5.7 [+2.5, +9.4] (plates +3.0 [0.0, +7.2]). The closed vocabulary V1 also contains the benchmark's own category names (27 of 28; CROP_NAMING L106), which favours any retrieval list on this benchmark.",
    proposed_banner="Most of the shortlist gain comes from image-text retrieval of one crop (exact recall@30 56.6 to 86.1); pooling 1 to 5 views adds +5.7 [+2.5, +9.4] (plates +3.0 [0.0, +7.2]). The vocabulary holds the benchmark's own food names.")

# ----------------------------------------------------------------------------- finish: line numbers, ids, checks
out_claims = []
for i, c in enumerate(CLAIMS, 1):
    lines = [find_line(c["doc"], [seg]) for seg in c["quote"]]
    assert len(set(lines)) == 1, (c["quote"][0][:40], lines)
    q = " [...] ".join(c["quote"])
    out_claims.append({"id": f"naming-C{i:02d}", "doc": c["doc"], "line": lines[0], "quote": q, "numbers": c["numbers"], "source_file": c["source_file"], "source_key": c["source_key"],
                       "value_in_file": c["value_in_file"], "recomputed": c["recomputed"], "plates_only": c["plates_only"], "later_fate": c["later_fate"], "verdict": c["verdict"],
                       "reason": c["reason"], "proposed_banner": c["proposed_banner"]})
VERDICTS = ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]
assert all(c["verdict"] in VERDICTS for c in out_claims)
counts = {v: sum(c["verdict"] == v for c in out_claims) for v in VERDICTS}
ONE_LINE = "A5 (small VLM + SigLIP 2 shortlist) adopted; TEST gain over the 8B is +5.0 [-1.0, +12.2], DEV gain shrank. Crop naming lifts accuracy, not kcal; 3D point-cloud models fail."
assert len(ONE_LINE.split()) <= 30, len(ONE_LINE.split())
doc = {"study": "naming", "docs": ["docs/CROP_NAMING.md", "docs/NAME_3D.md"], "status": "adopted", "one_line": ONE_LINE, "claims": out_claims}
(K.RES / "par_claims" / "naming.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
print("claims", len(out_claims), counts)


# ----------------------------------------------------------------------------- markdown
def cell(s, n=None):
    if s is None:
        return "-"
    if isinstance(s, dict):
        s = s["value"] + (f" ({s['script']})" if s.get("script") else "")
    s = str(s).replace("|", "\\|").replace("\n", " ")
    return s if n is None or len(s) <= n else s[: n - 3] + "..."


L = []
L.append("# naming claims audit (docs/CROP_NAMING.md, docs/NAME_3D.md)")
L.append("")
L.append(f"1. Status: **adopted**. A5 (the MiniCPM-V 4.6 + SigLIP 2 top-10 arm `C2.R.k5.K10.T0` of docs/NAME_3D.md) is part of FROZEN-1; the crop-naming recipe of docs/CROP_NAMING.md is not. One line: {ONE_LINE}")
L.append(f"2. Counts over {len(out_claims)} claims: HOLDS {counts['HOLDS']}, HOLDS_PLATES_DIFFER {counts['HOLDS_PLATES_DIFFER']}, OVERSTATED {counts['OVERSTATED']}, WRONG {counts['WRONG']}, WITHDRAWN {counts['WITHDRAWN']}, SUPERSEDED {counts['SUPERSEDED']}, UNTRACEABLE {counts['UNTRACEABLE']}. Traced: all 342 cells of the CROP_NAMING DEV, TEST and control tables equal the committed JSON; 23 name3d arms re-scored from the committed raw names agree with the study's per-item records (0 items differ) and reproduce the A5 statistics on DEV and TEST to the last digit; the crop-naming selection rule returns the 8 frozen arms from dev_all_arms.json and the A5 freeze rule returns the frozen configuration from the 363 rows.")
L.append("3. What stands: per-instance naming raises TEST exact accuracy (10.9 to 35.6 [25.0, 46.7]) and does not move kcal (no interval excludes 0); no 8B arm qualified under the original rule and plates give the same null; the small VLM gains a lot over its own B0 (TEST +21.8 [+13.9, +30.3]); A5 does not beat the 8B B0 on TEST (+5.0 [-1.0, +12.2], plates +5.3 [-3.5, +14.5]); the point-cloud models fail on DEV.")
L.append("4. Errors a thesis would copy: 'closes about 3/4 of the gap' (the shortlist closes all of the price gap, C12); the +24.8 and the N0 collapse (35.2 % DEV, 10.9 % TEST) are explained by food mix for only 4 to 8 of 24 points (C05); the 'odd half' that predicted A5's shrinkage is the bowl half, because in these 69 scenes every even-numbered scene is a plate and every odd-numbered one a bowl (C08, C11); 34 Madima23 cells are 17 foods (C13); 'the textures are the limit' is not established (C04); the 3D credit for the shortlist gain is 5.7 of 35.2 recall points (C15); the F2 totals in D6 (38 arms, falafel 7 / 7) are the committed file's (41 arms, falafel 5 of 7) without the three G arms.")
L.append("5. Not audited: CONFIRM and the H4 re-test of A5 on unseen scenes (sealed, not audited). Not recomputable: per-item rows of the crop-naming arms and every kcal value by vessel (cluster only), so plate-only paired CIs of CROP_NAMING and plate-only kcal are missing; cost per scan (N0 side and GPU seconds), the arm set recall of L104 (36.6) and the 20-failure sheet (L105) are UNTRACEABLE (not committed, not in the state-of-work worktree). Not re-derived: the real-scan cell counts (L255-265) and the Uni3D parameter counts. The plate-only and Madima values of NAME_3D come from per-item records outside the repository (/home/nate/data/foodseg_main/name3d/score); the GT-condition arms were re-scored from committed names and match them, and the SAM-condition all-item statistics match the committed summaries.")
L.append("")
L.append("## Claims")
L.append("")
L.append("| id | line | claim (quote) | verdict | evidence in files / recomputed | plates only | later fate | reason | proposed banner |")
L.append("|---|---|---|---|---|---|---|---|---|")
for c in out_claims:
    ev = f"{c['source_file']} :: {c['source_key']} :: {c['value_in_file']}" + (f"  RECOMPUTED: {cell(c['recomputed'])}" if c["recomputed"] else "")
    L.append(f"| {c['id']} | {c['doc'].split('/')[-1]} L{c['line']} | {cell(c['quote'], 260)} | **{c['verdict']}** | {cell(ev)} | {cell(c['plates_only'])} | {cell(c['later_fate'])} | {cell(c['reason'])} | {cell(c['proposed_banner'])} |")
L.append("")
L.append("## Which arm is A5")
L.append("")
L.append("- docs/CROP_NAMING.md has no A5. Its arms are N0 to N5 and the names `<stage>-<variant>-<kind>`; the arm that docs/NAME_3D.md calls B0 and the frozen crop-naming configuration is `C-dim-a30` of the 8B at 896 px (`c4.T0.Cj` in NAME_3D, re-run there: 125 of 129 DEV names reproduce).")
L.append("- docs/NAME_3D.md: 'Amendment A5' (L163-171) is the freeze rule over (VLM, arm) configurations, written post hoc after the DEV grid. 'A5' as a configuration (TEST table L242-249, D8, FROZEN_CONFIG row 5) is `C2.R.k5.K10.T0`: MiniCPM-V 4.6 (1.30 B) chooses once among the 10 labels nearest to the mean-pooled SigLIP 2 So400m embedding of 5 visibility-chosen views, no size text; size 2.44 B with the embedder. The bold row of the TEST table is this arm. 'A2-5' and 'A1-5' in D1 are family-A arms (`n5.T0.Cj`, `n5.T0.Cmaj`), not A5. The 8B with the same R list (`C2.R.k5.K10.T0` on q8, D1 row 'C2 SigLIP 2 top-10 + 5 views (8B chooser)') is not A5.")
L.append("- docs/FROZEN_CONFIG.md: 'A5' = the same `C2.R.k5.K10.T0`, run on the pass-A SAM 3 instances of the T2 scans; 'A1' there is the heat-map label transfer, not NAME_3D's amendment A1 or arm A1-k. In COORDINATION.md 'A5' also names an amendment of the unrelated GROK-N5K track (L818-822).")
L.append("")
L.append("## Smaller points found while tracing (not claims)")
L.append("")
L.append("- CROP_NAMING L6: the baseline numbers (23.3 % = 52 / 223, per-scan 39.4 / 28.6 / 13.9) equal docs/KCAL_E2E_BASELINE.md L70-76 and L106; L38 re-scores N0 with plural folding, 54 / 223 = 24.2 % (results/cropname/cpu_analyses_boot500.json n0.all), also traced. The decomposition of L104 (143 items = 64.1 % not price-equivalent, 15 % near-misses, 85 % recognition) equals the same file.")
L.append("- CROP_NAMING L104: 'C-dim-a30 TEST set recall 36.6' is not in a committed file (`set_recall` is null for every arm except N0). L106: the DEV recall ranges 'exact 53-62 % (price 69-75 %)' match neither the dim lists at 896 px (54.1-61.5 / 70.5-75.4) nor the six plain and dim lists (50.8-61.5 / 65.6-77.9); the TEST ranges (43-53 / 61-71) and the 'b' list recall (15-36 %) match; 27 of 28 true names are in the vocabulary (only cinnamon roll is not).")
L.append("- NAME_3D D3 (L219): Qwen3.5-2B 'kiwi for 35 of 122 B0 items'; the committed names give 37 of 122 (GT instances). The counts '12 / 7 / 5 of its 53 wrong B0 answers' (8B) are right.")
L.append("- NAME_3D D6 (L230) and summary item (5): the pooled F2 totals are those of the committed file without its three G arms (see C04); with them falafel is named by G1 arms in 2 of 7 DEV items.")
L.append("- NAME_3D A1 (L118): the 36 misses with a wrong guess and no price-equivalent label are listed by food as gyoza 13, falafel 7, egg 6, quickbread 3, meatloaf 2, cookies 3, tomato 1, chicken nugget 1 (sum 36); the committed per-truth recall gives 2 cookie misses at @30 (5 items, recall 0.6) and the split of the causes by food is in no committed file.")
L.append("- NAME_3D D4: arm G was fitted on the even-numbered DEV scenes (plates) and checked on the odd ones (bowls): 'the gain is fit optimism' (odd half 0.0 [-9.4, +8.3]) cannot be separated from a plate-to-bowl shift. On plates G1.both is +13.6 [+2.9, +25.0] in-sample; no held-out plate evidence exists because G was not run on TEST.")
L.append("")
L.append("## Selected on DEV, held on TEST")
L.append("")
L.append("| arm | selected by | DEV price / exact | TEST price / exact | DEV paired price | TEST paired price | baseline |")
L.append("|---|---|---|---|---|---|---|")
B = c2["B_dev_to_test"]


def b(k, f, w):
    return f"{B[k][f][w]:.1f}"


for lab, k in [("8B N1 O-dim-j@896", "8B N1 O-dim-j@896"), ("8B N2 C-dim-a30@896 (B0 of NAME_3D)", "8B N2 C-dim-a30@896"), ("8B N4 P-C-dim-c@448", "8B N4 P-C-dim-c@448"),
               ("32B N1 O-dim-sc@896", "32B N1 O-dim-sc@896"), ("32B N2 C-dim-a10@896", "32B N2 C-dim-a10@896"), ("32B N4 P-O-dim-sc@896", "32B N4 P-O-dim-sc@896"),
               ("Food-R1 open sc@448", "FR1 N1 O-plain-sc@448"), ("Food-R1 closed a10@448", "FR1 N2 C-plain-a10@448")]:
    L.append(f"| {lab} | best DEV price in its model x family pool (rule reproduced) | {b(k, 'price', 'dev')} / {b(k, 'exact', 'dev')} | {b(k, 'price', 'test')} / {b(k, 'exact', 'test')} | {B[k]['d_price']['dev']:+.1f} | {B[k]['d_price']['test']:+.1f} | N0 (stored scan-level names) |")
p = c4["paired"]
st = c4["stats"]
L.append(f"| A5 `C2.R.k5.K10.T0` (GT instances) | best of 363 configurations after gates; smallest within reach | {100*st['dev:gt:mcpm:C2.R.k5.K10.T0']['all']['price'][0]:.1f} / {100*st['dev:gt:mcpm:C2.R.k5.K10.T0']['all']['exact'][0]:.1f} | {100*st['test:gt:mcpm:C2.R.k5.K10.T0']['all']['price'][0]:.1f} / {100*st['test:gt:mcpm:C2.R.k5.K10.T0']['all']['exact'][0]:.1f} | {100*p['dev:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0']['all']['price']['d'][0]:+.1f} (plates {100*p['dev:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0']['plate']['price']['d'][0]:+.1f}) | {100*p['test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0']['all']['price']['d'][0]:+.1f} (plates {100*p['test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0']['plate']['price']['d'][0]:+.1f}) | 8B B0 (re-run, same recipe as the N2 row) |")
L.append("")
L.append("Paired deltas to N0 rose from DEV to TEST for the crop-naming arms because N0 fell by 20 points; for A5 the paired delta to the 8B B0 fell from +13.1 to +5.0 (exact +13.1 to -5.0). TEST plate items: 57 in 15 scenes; DEV plate items: 66 in 21 scenes.")
L.append("")
L.append("## Files")
L.append("")
L.append("Scripts: results/par_claims/scripts/naming_common.py, naming_01_trace_cropname.py, naming_02_cropname_checks.py, naming_03_number_screen.py, naming_04_name3d_recompute.py, naming_05_misc_checks.py, naming_06_pure3d_plates.py, naming_07_madima_clusters.py, naming_build_claims.py. Outputs: results/par_claims/naming_recompute/01 to 08 (json, txt). The number screen (03) finds 1746 of 1767 decimals of the RESULTS sections in the committed md files; its 21 misses are 2-decimal roundings, JSON-only values or derived numbers, listed in 03_number_screen.json.")
(K.RES / "par_claims" / "naming.md").write_text("\n".join(L) + "\n")
print("md written")
