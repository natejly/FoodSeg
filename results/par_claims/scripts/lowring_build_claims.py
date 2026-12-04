"""PAR/claims lowring audit: build results/par_claims/lowring.json and lowring.md from the claim records below.

Every quote is checked to be a verbatim substring of docs/LOW_RING.md (whitespace collapsed; segments separated by ' [...] ' must each occur in the
text of the lines line .. line+4).  The numbers in 'value_in_file' / 'recomputed' come from the files named there (see lowring_recompute/*.json).
Run:  python results/par_claims/scripts/lowring_build_claims.py   (from the work directory; numpy not needed)
"""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DOC = REPO / "docs" / "LOW_RING.md"
OUT_JSON = REPO / "results" / "par_claims" / "lowring.json"
OUT_MD = REPO / "results" / "par_claims" / "lowring.md"

STUDY = "lowring"
STATUS = "adopted"
ONE_LINE = ("Low ring T2 removes the simulated blind spot (hidden+far 9.6 to 4.7 %); volume gain not significant (B -2.3 [-9.9, 2.5]); "
            "declared rule INCONCLUSIVE; adopted by owner decision.")

RC = "results/par_claims/scripts/"
RO = "results/par_claims/lowring_recompute/"
SJ = "results/lowring/dev/summary.json"
SM = "results/lowring/dev/summary.md"
ICSV = "results/lowring/dev/items.csv"
UNC_ORACLE = "UNCOMMITTED /home/nate/data/foodseg_main/lowring/{oracle,cov,gtcheck,repro}/ (not in the state-of-work-and-fixes worktree either)"

CLAIMS = [
    # ------------------------------------------------------------------------------------------------ C01
    {
        "line": 3,
        "quote": "Section 0 (hypotheses, arms with exact parameters, metrics, design, strata, decision rule, fixed procedure) is committed BEFORE any arm is rendered; sections 1+ (results) are appended after the runs and never edit section 0 (amendments get their own dated entry at the end of section 0). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`); no real scan is involved; TrueDepth is not measured.",
        "numbers": ["pre-declaration commit 0cba9bd6, 2026-12-03 12:50:02 -0600; first amendment c3076b79 12:55:55 -0600", "pilot render array first recorded at 12:58 (uncommitted STATUS.md) and logged at 14:05 EST = 13:05 CST (COORDINATION.md L520), both after the commit", "6 later commits (c3076b79, e162f2f5, 0ae34200, d6aba2b1, 9d9de395, d6d766d6), last 20:05:56 -0600"],
        "source_file": "git history of docs/LOW_RING.md; COORDINATION.md L520-523 (pre-declaration logged before the pilot render), L589-597",
        "source_key": "git log --format='%h %ad' -- docs/LOW_RING.md; git diff 0cba9bd6 d6d766d6 -- docs/LOW_RING.md (diff saved in scratch); git log 0cba9bd6^..d6d766d6 -- pipeline/foodscan",
        "value_in_file": "Between the first and the last committed version of the document 173 lines are added and exactly 1 is removed (the placeholder '*Amendments to section 0 (dated, appended only):* none yet.'); no pre-declared line was edited. No commit in the window 0cba9bd6^..d6d766d6 touches pipeline/foodscan (empty git log). The document is unchanged since d6d766d6.",
        "recomputed": "git checks only (no numeric recomputation); outputs kept in scratch /home/nate/data/foodseg_par/claims/lowring/ (diff_first_last.txt, foodscan_window.txt)",
        "plates_only": "n/a",
        "later_fate": "The status line was never updated: the document carries no status, no decision and no banner. COORDINATION.md L883-890 (2026-12-03 20:25 CST): owner decision 'capture = stock ring + low ring (T2 geometry); hidden-volume setting = stock'; docs/FROZEN_CONFIG.md L44 puts T2 into FROZEN-1. The declared decision rule does NOT return ADOPT (claim C10). Scope was narrowed to plates by the owner rule (amendment 'late' of section 0, in the document).",
        "verdict": "HOLDS",
        "reason": "The pre-declaration predates the first render, section 0 was only appended to, nothing in foodscan was touched, and the study is simulation only. What the line does not carry is the outcome: a reader of the first page cannot tell that the declared rule gave INCONCLUSIVE and that T2 was adopted by decision, not by the rule.",
        "proposed_banner": "Status: closed 2026-12-03, plates only, simulation only. Declared decision label INCONCLUSIVE for T2, T6s and T6 on the 21 plate scenes (NULL on all 40 scenes); the T2 geometry was adopted into FROZEN-1 by owner decision on the mechanism result (hidden + far at NP 9.6 -> 4.7 %), not by the declared adoption rule.",
    },
    # ------------------------------------------------------------------------------------------------ C02
    {
        "line": 148,
        "quote": "| T2 | B | 66 | 11.3 (13.6) | **-2.3 [-9.9, 2.5]** | 2.0 (10.6) | -8.5 [-16.4, -2.2] |",
        "numbers": ["T2 vs T0, plates, rung B (shipped sensing), GT masks, learned correction off", "n = 66 items / 21 scenes", "median strict APE 11.3 vs 13.6, paired change -2.3 [-9.9, 2.5]", "median signed bias 2.0 vs 10.6, paired change -8.5 [-16.4, -2.2]", "H1 (primary hypothesis, doc L22) and 'At the shipped sensing (B) T2 is -2.3 [-9.9, 2.5] (not significant)' (L158)"],
        "source_file": SJ + "; " + SM + " (Arm x rung table); " + ICSV,
        "source_key": "summary.json paired.T2.B.ape.{arm,base,delta}, paired.T2.B.signed.{arm,base,delta}; items.csv rows arm in {T0,T2}, rung B",
        "value_in_file": "ape arm 11.336 [6.818, 16.250], base 13.617 [9.647, 19.247], delta -2.281 [-9.923, 2.463] (n 66, 21 scenes); signed arm 2.046 [-3.974, 8.610], base 10.567 [5.409, 17.159], delta -8.521 [-16.365, -2.175]; items improved 0.59 / worse 0.41",
        "recomputed": "yes: independent bootstrap (2000 scene resamples, seed 0) on items.csv; all 54 arm x rung triplets of section 1.1 (APE arm, T0, delta; signed arm, T0, delta) equal summary.json to one decimal. " + RC + "lowring_01_recompute_main.py -> " + RO + "01_main.json",
        "plates_only": "same (the study is plates: 21 scenes, 66 items). All-dish value (40 scenes, 121-122 items, pre-declared primary set): -2.1 [-7.4, 5.6] (recomputed, " + RO + "03_variants_aside.json).",
        "later_fate": "Independently recomputed by MAIN/prereg (docs/CONFIRM_PREREG.md 6.1, 33 of 33 quantities agree; COORDINATION.md L910). docs/FROZEN_CONFIG.md L165 gate g3: T2 at B median APE 11.34, signed +2.05, per-item volumes equal the stored rows to 5.7e-12 mL. docs/REAL_MASKS.md section 5 (L145-160): these rows are the masks-first volume path (the GTM arm); under the automatic ('live') stage order the same GT masks give median APE 12.74 (T0) / 10.20 (T2) and signed +5.69 / -0.25, the paired difference of medians stays about -2.5. FARFIX plane-path bug (COORDINATION.md L800-803): not affected, checked in the stored per-scene run files of the uncommitted scratch /home/nate/data/foodseg_main/lowring/out (kw None and no volume_pipeline_ml in any item of T0 / T2 / T6 / T6s and the variant arms, 120 files each; " + RO + "05_misc.json).",
        "verdict": "HOLDS",
        "reason": "Every number reproduces from row-level data and the document's own wording is correct ('not significant'; the interval contains 0, H1 is not demonstrated at the shipped sensing). Two things a thesis must keep with the number: the rung-B rows are the masks-first path of the harness, not the automatic chain (REAL_MASKS), and a refit of the stock frac gives the stock capture the same median APE (claim C09).",
        "proposed_banner": None,
    },
    # ------------------------------------------------------------------------------------------------ C03
    {
        "line": 158,
        "quote": "With GT poses (P) and with GT poses + clean depth (NP) the added views help a little and equally for T2, T6s and T6 (P: T2 -2.6, T6s -3.0, T6 -2.9 points, CIs excluding 0 at P only; NP -1.2 .. -1.4, CIs include 0); T6 vs T2 is -0.3 [-2.2, 1.2] at P and -0.2 [-1.0, 0.4] at NP: more frames than T2 buy nothing measurable.",
        "numbers": ["P: T2 -2.6 [-6.2, -0.6], T6s -3.0 [-8.2, -0.4], T6 -2.9 [-7.4, -0.4]", "NP: T2 -1.2 [-4.4, 1.2], T6s -1.2 [-4.4, 1.2], T6 -1.4 [-4.7, 0.8]", "T6 vs T2: P -0.3 [-2.2, 1.2], NP -0.2 [-1.0, 0.4], hidden + far at NP -0.6 [-1.3, 0.9]", "n = 66 items (T6s at B 65)"],
        "source_file": SJ + " (paired.*, contrasts.T6_vs_T2); " + SM + "; " + ICSV,
        "source_key": "paired.{T2,T6s,T6}.{P,NP}.ape.delta; contrasts.T6_vs_T2.{B,P,NP}",
        "value_in_file": "T2 P delta -2.618 [-6.215, -0.636], T2 NP delta -1.161 [-4.431, 1.167]; T6s P -3.0 [-8.2, -0.4], NP -1.2 [-4.4, 1.2]; T6 P -2.9 [-7.4, -0.4], NP -1.4 [-4.7, 0.8]; T6_vs_T2 P -0.3 [-2.2, 1.2], NP -0.2 [-1.0, 0.4], hidden+far@NP -0.6 [-1.3, 0.9]",
        "recomputed": "yes: all P / NP rows and the T6-vs-T2 and T6s-vs-T6 contrasts of section 1.3 equal the document (" + RC + "lowring_01_recompute_main.py, lowring_05_misc_checks.py -> " + RO + "01_main.json, 05_misc.json; 'contrasts_all_equal' true)",
        "plates_only": "same",
        "later_fate": "docs/FROZEN_CONFIG.md L237 repeats 'nothing over T2 on plates'. docs/BAYES_FUSION.md L296: the stock volume stage at the stop is not more accurate than at the 24 stock frames (paired +8.8 [-11.3, 17.2] at B), same direction. gt_poses bug (COORDINATION.md L450): T6s is a strided subset, but lowring uses the spec-based GT and its gate passes for all 40 scans of every arm (max translation error 3.7e-16 m, rotation 1.6e-14 deg; " + RO + "04_oracle_cov_gate.json), so rungs P / NP are not affected.",
        "verdict": "HOLDS",
        "reason": "Numbers reproduce; the wording is bounded by the intervals ('CIs excluding 0 at P only'). 'Buy nothing measurable' is right at NP (interval [-1.0, 0.4]); at P the interval [-2.2, 1.2] does not exclude a gain of 2 points. The P gain of T2 (-2.6) equals what a refit of frac alone gives the stock capture (claim C09), which the paragraph does not say.",
        "proposed_banner": None,
    },
    # ------------------------------------------------------------------------------------------------ C04
    {
        "line": 160,
        "quote": "### 1.2 Mechanism: the cavity is removed, to within about one point of the oracle ceiling [...] | T2 | 4.7 (9.6) | **-4.9 [-7.4, -2.5]** | -4.9 [-7.7, -2.7] | -0.3 / 0.1 (T0 -0.0 / 0.1) |",
        "numbers": ["hidden + far at rung NP, % of V_true: T2 4.7 vs T0 9.6, paired change -4.9 [-7.4, -2.5]; with bottom_vis -4.9 [-7.7, -2.7]", "T6s 3.9, T6 4.0 (changes -5.7 [-8.3, -2.4], -5.6 [-8.1, -2.3])", "support component at B / NP: T2 -0.3 / 0.1, T0 -0.0 / 0.1", "excess over the el >= 15 oracle ceiling (3.1 %): T2 0.9 [0.2, 2.0], T0 3.5 [1.7, 5.5]", "n = 66 items; H2 (mechanism) of section 0.2"],
        "source_file": SJ + " (paired.*.NP.mech, mech_with_bottom_vis; budget; oracle.gap_to_ceiling_np); " + ICSV,
        "source_key": "paired.T2.NP.mech.{arm,base,delta}; paired.T2.NP.mech_with_bottom_vis.delta; oracle.gap_to_ceiling_np.{T0,T2,T6s,T6}.excess_over_el15_median",
        "value_in_file": "T2 mech arm 4.664 [3.043, 5.990], base 9.610 [5.913, 12.832], delta -4.945 [-7.373, -2.459]; with bottom_vis delta -4.894 [-7.746, -2.709]; excess_over_el15 T2 0.9 [0.2, 2.0], T6s 0.8 [0.1, 1.3], T6 0.9 [0.3, 1.6], T0 3.5 [1.7, 5.5]",
        "recomputed": "yes: mechanism deltas, bottom_vis variant and support medians from items.csv equal the document; excess-over-ceiling recomputed from the uncommitted per-item oracle files (" + UNC_ORACLE + ") joined to items.csv: equal summary.json (" + RC + "lowring_01_recompute_main.py, lowring_04_oracle_cov_gate.py). New: volume-weighted hidden + far at NP is 14.7 % (T0), 10.6 % (T2), 10.0 % (T6s), 10.1 % (T6) of the summed V_true, against a pooled oracle residual of 12.7 %.",
        "plates_only": "same (all 66 items are plates). All-dish: hidden + far at NP 5.0 vs 10.3, -5.3 [-6.5, -2.2] (doc 1.8, recomputed).",
        "later_fate": "Supported from outside: COORDINATION.md L863 (MAIN/bayesfuse final entry: the predicted gain of the low ring tracks the actual drop of the unseen volume, rho 0.51) and docs/BAYES_FUSION.md L263 (true unseen-empty volume median 12.3 -> 7.1 % from 24 to 32 recorded frames). docs/SPLAT_FUSION.md Stage C table (L103-113): an oracle that removes hidden + far entirely gains only -1.5 [-3.3, -0.4] points of APE at NP on the even half (plates), i.e. the cavity is a small part of the NP error. Nothing contradicts the claim.",
        "verdict": "HOLDS",
        "reason": "H2 is pre-declared and supported (CI below 0 at NP). 'To within about one point of the ceiling' is the median of per-item differences (0.9); the difference of the medians is 1.6 (4.7 vs 3.1), and in volume-weighted terms T2's hidden + far (10.6 %) lies below the pooled oracle residual (12.7 %): the budget category and the oracle prism are different quantities, so the sentence holds for the median item only. The result is at rung NP (clean depth, GT poses), a diagnosis, not the shipped stack.",
        "proposed_banner": None,
    },
    # ------------------------------------------------------------------------------------------------ C05
    {
        "line": 167,
        "quote": "Concave plates carry the gain (T2 / T6s / T6 at NP: APE -5.0 [-8.0, -0.2] / -5.4 [-8.4, -0.7] / -5.6 [-8.5, -1.2]; hidden + far -7.8 .. -8.9 points) while convex plates do not move (APE +1.4 .. +1.8, CI includes 0; `results/lowring/dev/summary.md`, strata).",
        "numbers": ["concave plates (33 items, 18 scenes) at NP: APE -5.0 [-8.0, -0.2] (T2), -5.4 [-8.4, -0.7] (T6s), -5.6 [-8.5, -1.2] (T6)", "hidden + far at NP -7.8 .. -8.9", "convex plates (33 items, 21 scenes) at NP: APE +1.4 [-1.6, 3.1], +1.8 [-1.5, 3.2], +1.5 [-1.9, 2.8]", "10 heaviest-far items: hidden + far -2.5 [-23.5, -0.0] (T2), -3.4 [-22.2, 1.4], -2.9 [-21.8, 1.7]"],
        "source_file": SJ + " (paired.*.strata); " + SM + " (Strata); " + ICSV,
        "source_key": "paired.T2.strata['concave (< 0.84)']['ape@NP'].delta, ['convex (>= 0.84)'], ['10 heaviest far (T0, B; selected on T0)']['mech@NP'].delta",
        "value_in_file": "T2 concave ape@NP -5.0 [-8.0, -0.2]; T6s -5.4 [-8.4, -0.7]; T6 -5.6 [-8.5, -1.2]; T2 convex ape@NP 1.4 [-1.6, 3.1]; at B T2 concave -7.1 [-18.6, 4.1]",
        "recomputed": "yes: strata point estimates equal the file; my bootstrap bounds differ by up to 0.5 in these small strata (T2 concave NP -5.0 [-7.8, -0.3]; over all 27 stratum rows of the three arms, 18 have a CI bound that differs from summary.json by 0.06-1.7, the point estimates are equal). Concave-minus-convex difference of the paired change (scene-clustered, strata resampled jointly): NP T2 -6.4 [-9.7, -0.4], T6s -7.2 [-10.5, -1.1], T6 -7.0 [-10.1, -1.1]; at B T2 -7.3 [-16.9, 4.2]. " + RC + "lowring_01_recompute_main.py -> " + RO + "01_main.json (strata, interaction_concave_minus_convex_delta_ape)",
        "plates_only": "same",
        "later_fate": "Nothing contradicts it. The plates-versus-bowls part of H4 left the scope (COORDINATION.md L867-876).",
        "verdict": "HOLDS",
        "reason": "Strata and the hypothesis (H4: concave / undercut items gain more) were declared before data (section 0.5), the stratum sizes are shown, the selection of the 10 heaviest-far items on T0 is disclosed. The concave-versus-convex difference excludes 0 at NP (narrowly). It is not shown at the shipped sensing (B: concave -7.1 [-18.6, 4.1]), the overall NP change is not significant (T2 -1.2 [-4.4, 1.2]), and 3 arms x 9 strata x 3 outcomes are unadjusted.",
        "proposed_banner": "Concave-plate gain is shown at rung NP only (clean depth, GT poses); at the shipped sensing it is not significant, and strata are unadjusted for multiplicity.",
    },
    # ------------------------------------------------------------------------------------------------ C06
    {
        "line": 190,
        "quote": "The unseeable residual is small for the typical plate item (median 3.1 % of V_true at elevations >= 15 deg, 2.1 % at >= 0) and a heavy tail for a few piles / rolls / wings (the 10 heaviest-far items: about 55 %, pooled 12.7 %): those cavities are enclosed pockets that no camera of the upper hemisphere sees, so no number of views removes them; they need a shape prior or a hidden-volume model. T2 reaches the ceiling to within 0.9 [0.2, 2.0] points (median per-item excess of hidden + far at NP over the el >= 15 residual), T6s 0.8 [0.1, 1.3], T6 0.9 [0.3, 1.6]; the stock T0 is 3.5 [1.7, 5.5] above it.",
        "numbers": ["unseeable residual (O_env - V_true) / V_true, 66 plate items: median 3.1 [1.8, 3.8] (el >= 15), 2.1 [1.3, 2.5] (el >= 0); pooled 12.7 [7.2, 18.9] / 12.1 [6.5, 18.3]", "10 heaviest far items: median 55.5 / 54.8, pooled 44.9 / 44.5", "isolated 33 / touching 33 / stacked 0; seeable surface share 0.76 / 0.79", "gap to ceiling at NP: T2 0.9 [0.2, 2.0], T6s 0.8 [0.1, 1.3], T6 0.9 [0.3, 1.6], T0 3.5 [1.7, 5.5]", "direction-count insensitivity s902036 item 2: 55.0 / 54.2 / 54.1 % for 256 / 1024 / 2048 directions (doc L169)"],
        "source_file": SJ + " (oracle.strata, oracle.gap_to_ceiling_np); per-item rows: " + UNC_ORACLE,
        "source_key": "oracle.strata.{plate,isolated,touching,'10 heaviest far (T0, B)'}.{median_el0,median_el15,pooled_el0,pooled_el15}; oracle.gap_to_ceiling_np.*.excess_over_el15_median; /home/nate/data/foodseg_main/lowring/oracle/<scene>.json items[].residual_el{0,15}_pct",
        "value_in_file": "plate: median_el15 3.1 [1.8, 3.8], median_el0 2.1 [1.3, 2.5], pooled_el15 12.7 [7.2, 18.9], pooled_el0 12.1 [6.5, 18.3]; 10 heaviest far: median_el15 55.5 [27.9, 56.2], median_el0 54.8 [27.7, 55.8], pooled_el15 44.9 [28.2, 55.9]; stored per-item file for s902036 item 2 (256 directions): residual 54.7 % (el >= 0) / 55.6 % (el >= 15)",
        "recomputed": "yes from the uncommitted per-item oracle JSONs (66 items, gt_ml equal to items.csv): median, pooled and gap values and their CIs equal summary.json; n_dirs 256, 190 of them at el >= 15 as stated (L130). New: 14 of 66 items have a residual above 10 % (el >= 15) and hold 85.0 % of the unseeable volume; the 10 heaviest-far items (9 scenes) hold 76.5 %. " + RC + "lowring_04_oracle_cov_gate.py -> " + RO + "04_oracle_cov_gate.json",
        "plates_only": "same (the oracle table is plates; the 'all' and 'plate' rows are identical). All-dish figure of the log: 5.8 % median, bowls 10.1 % (COORDINATION.md L813).",
        "later_fate": "Used as the floor in docs/BAYES_FUSION.md L263 (the low-ring agent's envelope seen from every direction at >= 15 deg: median residual 5.8 % of V_true on all items, plates 3.1), consistent. No later result contradicts it. The empirical check the document names for the direction-set limit (T6x, rung NP) was not run.",
        "verdict": "HOLDS",
        "reason": "The tabulated residuals reproduce from the per-item files, but those files are not committed (only the aggregates in summary.json are). 'Enclosed pockets that no camera sees' reads the direction-sampled residual (256 directions, about 7 deg spacing) as the truth; the document itself calls it an upper bound. The sub-claim 'insensitive to the number of directions (55.0 / 54.2 / 54.1 %)' is UNTRACEABLE in committed files: only the uncommitted STATUS.md repeats it, the 1024 / 2048-direction runs are not stored, and the stored 256-direction value is 54.7 / 55.6 %, not 55.0 %. '(... about 55 %, pooled 12.7 %)' mixes the heaviest-ten median with the pooled value of all 66 items (heaviest-ten pooled: 44.9 %).",
        "proposed_banner": None,
    },
    # ------------------------------------------------------------------------------------------------ C07
    {
        "line": 213,
        "quote": "Item coverage saturates at the second rung of the protocol: 0.928 (T0) -> 0.990 (T2) -> 0.998 (T6s) -> 0.999 (T6). Items with coverage below 0.90 hold the large unseen volume (hidden + far 11 % at 0.80-0.90, 30 % below 0.80) and the large errors; above 0.95 the unseen volume is flat at 4-5 % (the ceiling): coverage >= 0.95 of the seeable surface is a usable stop criterion on these scans.",
        "numbers": ["item median coverage of the seeable surface (el >= 15): T0 0.928 [0.907, 0.960], T2 0.990 [0.983, 0.996], T6s 0.998 [0.995, 0.999], T6 0.999 [0.996, 1.000]", "bins pooled over the 4 arms (n 3 / 17 / 19 / 31 / 194): hidden + far at NP 29.8 / 11.1 / 5.9 / 5.2 / 4.2 %; APE NP 36.9 / 8.7 / 2.8 / 4.9 / 4.5; APE B 48.8 / 18.8 / 12.7 / 18.9 / 14.0", "within-arm Spearman cov15 vs hidden + far at NP: -0.08 (T0), 0.17, 0.22, 0.13; vs APE at B: -0.28, -0.21, -0.01, -0.17"],
        "source_file": SJ + " (coverage.*, coverage._binned); per-item rows: " + UNC_ORACLE,
        "source_key": "coverage.{T0,T2,T6s,T6}.{cov15_median, spearman_cov15_vs_hidden_far_NP, spearman_cov15_vs_ape_NP, spearman_cov15_vs_ape_B}; coverage._binned[*]",
        "value_in_file": "cov15_median T0 0.928 [0.907, 0.960], T2 0.990, T6s 0.998, T6 0.999; _binned: [0.7,0.8) n 3 hf 29.84 ape_NP 36.85 ape_B 48.78; [0.8,0.9) n 17 11.08 / 8.71 / 18.83; [0.9,0.95) n 19 5.91 / 2.84 / 12.68; [0.95,0.98) n 31 5.17 / 4.88 / 18.90; [0.98,1] n 194 4.19 / 4.48 / 14.00",
        "recomputed": "yes from the uncommitted per-item coverage files joined to items.csv: item medians, within-arm Spearman values and the bins equal summary.json. New: the low bins are populated by the stock capture only (bins 0.7-0.9: 20 of 20 observations are T0; bin >= 0.98: T0 17, T2 48, T6s 64, T6 65), so the pooled curve is mostly the T0-versus-added-views contrast; items at or above 0.95 vs below: hidden + far NP 4.3 vs 9.5, APE NP 4.5 vs 6.9, APE B 14.9 vs 17.2. " + RC + "lowring_04_oracle_cov_gate.py -> " + RO + "04_oracle_cov_gate.json",
        "plates_only": "same",
        "later_fate": "docs/BAYES_FUSION.md L264, L296, L301, L310: for its own stop rules 'No rule qualified' and 'the stop value is NOT validated' (different metrics: observation density and belief, not this coverage). docs/COVERAGE_UI.md L363-368: the app takes 'item coverage >= 0.95' from this paragraph as a provisional rule and shows 'surface covered', never 'complete'. No stopping experiment exists in the repository for the 0.95 coverage rule.",
        "verdict": "OVERSTATED",
        "reason": "The coverage numbers are right. 'A usable stop criterion' is not tested: nothing stops a scan at 0.95 and scores the result; the bins pool four arms and the same 66 items four times; the lowest bins are all stock-capture items; within an arm coverage does not predict unseen volume (rho +0.13 to +0.22, the wrong sign) and at rung B the error above 0.95 (14.0-18.9) is not lower than in the 0.90-0.95 bin (12.7), so 'the large errors' holds at NP only. The metric uses GT poses and clean depth and cannot be measured live. The document itself says the information is 'in the between-arm / low-coverage range'.",
        "proposed_banner": "Coverage >= 0.95 separates the stock capture from the added-view captures (unseen volume at NP 9.5 vs 4.3 %) but was not validated as a stop rule: no stopping experiment, pooled over arms, within-arm correlations of the wrong sign (docs/BAYES_FUSION.md: no stop value validated).",
    },
    # ------------------------------------------------------------------------------------------------ C08
    {
        "line": 236,
        "quote": "The cost shows at rung B only: B - P of the APE is 3.3 (T0), 3.6 (T2), 12.0 (T6s), 12.4 (T6) points, the signed bias at B goes to -12 / -13 % (surface erosion by misregistration, as docs/SURFACE_BIAS.md section 3 found for pose jitter), and the auto gate flips carve <-> plane-closing for 11 of 66 items (T2), 31 (T6s), 34 (T6): more frames make the carve gate decide differently on half of the items.",
        "numbers": ["B - P of the median APE: T0 3.3, T2 3.6, T6s 12.0, T6 12.4 points", "T6s / T6 vs T0 at B: +5.6 [-2.9, 18.8] / +6.1 [-3.9, 17.8]; T6 vs T2 at B +8.4 [0.7, 19.4]; signed bias at B -11.7 / -13.1", "path flips against T0: 11 of 66 (T2), 31 of 65 (T6s), 34 of 66 (T6)", "exported-pose error, median of scan medians: 14.1 / 17.2 / 28.8 / 29.1 mm (T0 / T2 / T6s / T6), rotation 3.26 / 3.83 / 5.10 / 5.14 deg", "L280: 'the longer walk of pose drift costs 8 points at the shipped sensing'; L281: 'the T6 / T6s B-rung degradation is the simulator's per-frame drift plus carve / plane flips (not a coverage effect)'"],
        "source_file": SM + " (Arm x rung, Budget per arm, Exported-pose error, Extra contrasts, Strata 'B path changes'); " + ICSV + "; pose rows: " + UNC_ORACLE,
        "source_key": "budget.*.B.ape / .P.ape; paired.{T2,T6s,T6}.path_changes_B; pose_error.*; contrasts.T6_vs_T2.B",
        "value_in_file": "budget medians APE B / P: T0 13.6 / 10.3, T2 11.3 / 7.7, T6s 19.2 / 7.2, T6 19.7 / 7.3; path_changes_B T2 11 of 66; pose_error T0 14.06 / 29.12 / 69.65 mm, T6 29.1 / 58.4 / 152.5 mm (median of medians / of maxima / max)",
        "recomputed": "yes: B - P gaps, path flips and the pose table (from the uncommitted gtcheck files, all 40 scans per arm, gate ok) reproduce. New: every flip is carve -> plane-closing (11, 31, 34 of 11, 31, 34; none plane -> carve); items on the plane path at B: T0 19, T2 30, T6s 50 (of 65), T6 53 (of 66). " + RC + "lowring_01_recompute_main.py, lowring_04_oracle_cov_gate.py",
        "plates_only": "same (pose table: 40 scans per arm, plates and bowls, raw frame-0-anchored error; the B/P rows are plates)",
        "later_fate": "docs/FROZEN_CONFIG.md L237 copies it ('8 points worse at rung B in the simulator (per-frame drift)'). docs/CONFIRM_PREREG.md L380: the simulator's tilt is 3-10 times the real up deviation and its rotation inconsistency about twice the real one (N = 2 real scans), 'the benefit of extra frames at the shipped sensing is probably understated'. docs/POSE_REALISTIC.md (PAR/posereal, pre-declaration only, no result as of 2026-12-04) was written to find out how much of the rung-B loss is the pose model; its section 1.3 states that no real scan has ground-truth poses. docs/SURFACE_BIAS.md L91: the synthetic-jitter test (H_jit) failed to reproduce the B-P gap for the v3b sensor.",
        "verdict": "OVERSTATED",
        "reason": "The numbers are right. The cause is stated more firmly than the data allow: the loss appears with exported poses and not with GT poses (P and NP: T6 vs T2 -0.3, -0.2), so it is not a coverage effect, but 'costs 8 points' of 'pose drift' contradicts the same document's 'cannot be separated at B without a drift-per-time model (not built)'. What changes at B is the estimator: all 31 / 34 flips go carve -> plane-closing (53 of 66 T6 items end on the plane path against 19 of 66 for T0; plane-closing is a different estimator, signed -8.4 % on the stock scans, docs/FROZEN_CONFIG.md L232), not 'carve <-> plane-closing'. 'Surface erosion by misregistration' and the statement that real ARKit drift is per unit time and gravity-anchored are not tested here (no real ground-truth poses).",
        "proposed_banner": "The rung-B loss of T6 / T6s is not attributed: with GT poses (P, NP) it vanishes; with exported poses every flip is carve -> plane-closing. The share due to the simulator's per-frame drift is the question of docs/POSE_REALISTIC.md (pre-declaration only).",
    },
    # ------------------------------------------------------------------------------------------------ C09
    {
        "line": 247,
        "quote": "the out-of-fold fitted k is unstable between halves (1.70 / 0.40 for T6) and no refit beats the stock at P. [...] Conclusion: keep the stock `frac` for plates under the shipped sensing even with complete coverage; it is the right size for the residual cavity that noisy depth plus a vote threshold leave, and nothing in the data supports scaling it.",
        "numbers": ["rung P pooled out-of-fold, APE / signed: T6 stock 7.3 / +1.5, off 9.1 / +7.9, fitted 9.1 / +4.5; T6s 7.2 / +1.0, 8.6 / +7.5, 8.4 / +3.5; T2 7.7 / +3.5, 10.5 / +9.9, 10.9 / +1.7", "k fitted on halves A / B for T6 at P: 1.70 / 0.40", "NP: stock signed -2.8 .. -3.5 %, fitted k 0.2 - 0.9, APE stock / off / fitted T6 4.2 / 4.4 / 4.5", "pre-declared grid k in [0, 2], held-out halves by scene id"],
        "source_file": SJ + " (frac.{B,P,NP}.*['pooled out-of-fold']); " + SM + " (frac interaction)",
        "source_key": "frac.P.T6['pooled out-of-fold'].{a_stock,b_off,c_fitted}; frac.P.T6.k_fit_on_A / k_fit_on_B; frac.NP.*",
        "value_in_file": "P T6: a_stock 7.3 [5.4, 9.8] / 1.5, b_off 9.1 [7.6, 12.8] / 7.9, c_fitted 9.1 [6.5, 11.6] / 4.5; k 1.70 / 0.40; P T2: 7.7 / 3.5, 10.5 / 9.9, 10.9 / 1.7; NP T6 4.2 / 4.4 / 4.5; for the STOCK capture T0: B k 2.00 / 2.00, stock 13.6, fitted 10.4; P k 2.00 / 1.85, stock 10.3, fitted 7.9",
        "recomputed": "yes: the whole frac study re-implemented (fit_k, even / odd scene halves, pooled out-of-fold, 12 arm x rung cells): k values, stock / off / fitted APE and signed bias equal summary.json in all 12 cells. New (stock capture and the estimator-only alternative): refit alone changes T0's median APE by -3.2 [-7.4, 0.0] at B and -2.4 [-5.7, 0.2] at P; T2 with the stock frac against T0 with its own out-of-fold refit: B +1.0 [-5.0, 5.2] (11.3 vs 10.4), P -0.2 [-2.6, 2.5] (7.7 vs 7.9), NP -0.4 [-4.9, 1.4]. " + RC + "lowring_01_recompute_main.py, lowring_05_misc_checks.py -> " + RO + "01_main.json, 05_misc.json",
        "plates_only": "same",
        "later_fate": "Owner decision COORDINATION.md L886-890: 'Stock frac stays (off or rescaled is worse with noisy depth)'; docs/FROZEN_CONFIG.md L49 keeps the stock frac. docs/SPLAT_FUSION.md Stage C table (L103-113): a global scale of 2.65 on frac was harmful at NP (+4.0 [-3.2, +6.7], even half). The extended grid and the T0-k transfer are in summary.md, as the document says.",
        "verdict": "HOLDS",
        "reason": "Holds for the added-view captures: no refit significantly beats the stock frac for T2, T6s or T6 at B, P or NP (all intervals contain 0; the point estimates favour the stock at P and for T2 at B, and favour the refit by 1.2-1.5 points for T6s / T6 at B). The wording 'nothing in the data supports scaling it' does not hold for the stock capture: there the fitted k sits at the bound of the declared grid (2.0) and a refit alone lowers the median APE by as much as the whole low ring (T2 stock vs T0 refit: B +1.0 [-5.0, 5.2], P -0.2 [-2.6, 2.5]). The pre-declared H6 (k below 1 for T2, about 1 for T0) holds at NP only (T2 0.70 / 0.25, T0 0.95 / 0.55); at B and P T0 wants k >= 1.85 and T2 at B 2.0 / 1.5. The document never states H6's outcome.",
        "proposed_banner": "'Keep the stock frac' applies to captures with the low ring. On the stock capture a refit (k about 2) lowers the median APE as much as the low ring does (T2 stock vs T0 refit: B +1.0 [-5.0, 5.2], P -0.2 [-2.6, 2.5]).",
    },
    # ------------------------------------------------------------------------------------------------ C10
    {
        "line": 256,
        "quote": "All three added-view arms are INCONCLUSIVE under the declared rule: the mechanism CI is below 0 for each, but only rung P has a CI below 0 for the APE (the B-rung CI is ±8 points wide: plate APE at B carries two independent sensing noise realisations, the drift walk and the carve / plane gate), so the shipped-stack gain is not demonstrated at 21 scenes. The label ADOPT WITH FRAC REFIT is not reached either (the held-out fitted variants are not better than T0's own refit).",
        "numbers": ["labels T2 / T6s / T6: INCONCLUSIVE; two-of-three rule False; rung verdicts B 0, P -, NP 0 for each", "Delta B -2.3 [-9.9, 2.5] / 5.6 [-2.9, 18.8] / 6.1 [-3.9, 17.8]", "bias move (|signed arm| - |signed T0| at B) -8.5 / 1.7 / 2.5 points", "refit rule False (T2 out-of-fold fitted vs T0's own refit at B: +1.1 [-5.6, 5.5])", "all-dish (40 scenes) logic: no rung CI below 0 -> NULL for every arm"],
        "source_file": SJ + " (decision); " + SM + " (Decision rule); results/lowring/aside_all_dishes/summary.json for the all-dish label",
        "source_key": "decision.{T2,T6s,T6}.{label, rule_two_of_three, rung_verdicts, delta_B, mech_ci_below_0, bias_move_pts, refit}; frac.B.T2['pooled out-of-fold'].delta_c_vs_T0c",
        "value_in_file": "T2: INCONCLUSIVE, rule_two_of_three false, rung_verdicts {B '0', P '-', NP '0'}, delta_B -2.281 [-9.923, 2.463], mech_ci_below_0 true, bias_move_pts -8.52, refit.rule false; T6s: delta_B 5.642 [-2.875, 18.768], bias_move 1.70; T6: 6.118 [-3.917, 17.836], 2.53",
        "recomputed": "yes: the label logic of section 0.9 (plus the amendment on the refit label) re-implemented on my own intervals gives the same rung verdicts, 'two-of-three' false, ADOPT false and NULL false for all three arms on plates; applied to the all-dish rows (recomputed from aside_all_dishes/items.csv) it gives NULL for T2 (no rung CI below 0), T6s and T6. " + RC + "lowring_01_recompute_main.py, lowring_03_variants_aside.py",
        "plates_only": "same: plates give INCONCLUSIVE; the pre-declared 40-scene set gives NULL (doc amendment (g) says so for T2).",
        "later_fate": "COORDINATION.md L883-890: the owner froze 'capture = stock ring + low ring (T2 geometry)' on the mechanism and coverage results; docs/CONFIRM_PREREG.md L50 and L285 quote the T2-vs-T0 change as DEV evidence and use the 2.0-point ADOPT threshold of section 0.9 as the NOT SUPPORTED boundary. FROZEN-1 DEV dry run (results/frozen/dev/summary.md C2, automatic chain): CAP (T2) minus BASE median APE -3.8 [-9.9, +0.6], also not significant.",
        "verdict": "HOLDS",
        "reason": "The label statements are correct. Four things the section does not say: (1) 'INCONCLUSIVE' is not one of the labels declared in section 0.9 (ADOPT, ADOPT WITH FRAC REFIT, NULL, HARMFUL); it is the residual category of the aggregation code (eval/lowring_agg.py decide); (2) the plates-only subset moves the label from NULL (pre-declared 40 scenes, all rungs n.s.) to INCONCLUSIVE because rung P excludes 0; (3) under the declared rule T2 is not ADOPT (two-of-three fails), so its adoption rests on the owner decision, not on the rule; (4) the hypotheses H1-H7 get no explicit outcome: H1 not demonstrated (B -2.3 [-9.9, 2.5]), H2 supported (NP -4.9 [-7.4, -2.5]), H3 and H5 untested (T1, T4 / T5 not scored), H4 (bowl part out of scope), H6 partly (claim C09), H7 untested here (claim C15).",
        "proposed_banner": "Under the declared rule (0.9) none of T2, T6s, T6 is ADOPT: label INCONCLUSIVE on the 21 plates (NULL on all 40 scenes). T2 was adopted by owner decision on the mechanism and coverage results.",
    },
    # ------------------------------------------------------------------------------------------------ C11
    {
        "line": 269,
        "quote": "On plates the support fit is not the problem (`_so` changes nothing beyond 0.9 points; the +20 mL support error found on the interim bowl scene is a bowl effect, out of scope). The vote threshold matters for the cavity but not for the error: min_votes 2 lowers hidden + far at NP to 2.9 - 3.0 % (below the el >= 15 ceiling median 3.1 %, i.e. it also carves voxels the ceiling keeps), and the APE gets WORSE by +1.5 [0.5, 3.5] (P) / +1.6 [0.5, 2.4] (NP) for T6 and +1.2 [0.1, 1.8] at NP for T6s, because with the tighter hull the stock `frac` over-subtracts more (signed -4.1 / -4.2 % at NP). So the shipped vote fraction 0.05 is not what limits complete coverage.",
        "numbers": ["table 1.7 (plates, 66 items): T0_so, T2_so, T6s_so, T6_so, T6s_v2, T6_v2 at B / P / NP (APE / signed), hidden + far at NP, change vs T0 at P, change vs the same scans with the shipped setting at P / NP", "_so vs shipped, APE: P 0.2 / 0.0 / -0.8 / -0.1, NP 0.9 / 0.6 / 0.1 / 0.3 (T0 / T2 / T6s / T6)", "_v2 vs shipped: T6 P +1.5 [0.5, 3.5], NP +1.6 [0.5, 2.4]; T6s NP +1.2 [0.1, 1.8]; hidden + far at NP 2.9 / 3.0 %", "exploratory by declaration (second amendment): no decision label"],
        "source_file": "results/lowring/dev_variants/summary.md (Arm x rung, Mechanism, Extra contrasts); results/lowring/dev_variants/summary.json; results/lowring/dev_variants/items.csv",
        "source_key": "Arm x rung table rows T0_so .. T6_v2; Extra contrasts rows T*_so_vs_T*, T6s_v2_vs_T6s, T6_v2_vs_T6 at P / NP",
        "value_in_file": "T6_v2_vs_T6: B 4.7 [0.0, 9.5], P 1.5 [0.5, 3.5], NP 1.6 [0.5, 2.4]; T6s_v2_vs_T6s NP 1.2 [0.1, 1.8]; T2_so_vs_T2 B -1.8 [-4.5, 1.8], P 0.0 [-2.3, 1.3], NP 0.6 [-0.8, 1.8], signed NP +3.1 [1.1, 5.1], hidden+far NP +1.8 [1.2, 3.7]; T6s_so_vs_T6s B -4.4 [-9.1, 8.2]",
        "recomputed": "yes: all 6 variant rows of table 1.7 (B / P / NP APE and signed, hidden + far, change vs T0 at P, change vs the shipped setting at P and NP, with CIs) reproduce exactly from dev_variants/items.csv; zero mismatches. " + RC + "lowring_03_variants_aside.py -> " + RO + "03_variants_aside.json",
        "plates_only": "same",
        "later_fate": "No later change. The oracle-support control is the one defined in docs/DISH_SURFACE.md; docs/FROZEN_CONFIG.md keeps the shipped vote fraction (L49).",
        "verdict": "HOLDS",
        "reason": "Numbers reproduce and the final conclusion follows from them. Wording to fix before quoting: 'matters for the cavity but not for the error' is contradicted by the same sentence and the file (the error gets significantly worse: T6 +1.5 [0.5, 3.5] at P, +1.6 [0.5, 2.4] at NP; T6 at B +4.7 [0.0, 9.5]); 'changes nothing beyond 0.9 points' is the APE at P and NP only: at B the support oracle moves T2 by -1.8 and T6s by -4.4 (intervals contain 0, not tabulated), and at NP it moves the signed bias by +2.9 to +3.1 and hidden + far by +1.8 to +2.0 with intervals excluding 0 (the oracle floor exposes the carve's positive bias).",
        "proposed_banner": "Exploratory (no decision label). Vote fraction: min_votes 2 lowers hidden + far at NP to 2.9-3.0 % and makes the APE worse (T6 +1.5 [0.5, 3.5] at P). Support oracle: no change of APE at P / NP (largest 0.9 points).",
    },
    # ------------------------------------------------------------------------------------------------ C12
    {
        "line": 271,
        "quote": "### 1.8 Aside: all dishes (plates + bowls, 40 scenes), computed before the scope change, shown once [...] | T2 | 14.5 (16.6) -2.1 [-7.4, 5.6] / 5.8 | 11.5 (10.9) 0.6 [-4.7, 5.3] / 9.7 | 6.3 (7.1) -0.8 [-3.4, 1.1] / -1.7 | 5.0 (10.3) -5.3 [-6.5, -2.2] |",
        "numbers": ["all dishes, 40 scenes, 121-122 items: T2 B 14.5 (16.6) -2.1 [-7.4, 5.6] / signed 5.8; P 11.5 (10.9) 0.6 [-4.7, 5.3] / 9.7; NP 6.3 (7.1) -0.8 [-3.4, 1.1] / -1.7; hidden + far at NP 5.0 (10.3) -5.3 [-6.5, -2.2]", "T6s: B +8.9 [-1.1, 18.3], P +0.4 [-5.4, 4.9], NP -0.8 [-3.7, 1.6]", "T6: B +8.2 [-2.3, 18.5], P -0.3 [-6.6, 3.2], NP -1.0 [-4.1, 1.3]"],
        "source_file": "results/lowring/aside_all_dishes/summary.md; results/lowring/aside_all_dishes/summary.json; results/lowring/aside_all_dishes/items.csv",
        "source_key": "Arm x rung and Mechanism tables (arms T2, T6s, T6; rungs B, P, NP)",
        "value_in_file": "equal to the document in all 3 arms x 3 rungs plus the mechanism column (APE arm, APE T0, Delta with CI, signed arm, hidden + far)",
        "recomputed": "yes: all 12 cells of table 1.8 reproduce exactly from aside_all_dishes/items.csv (zero mismatches); its plate rows equal results/lowring/dev (791 of 791 rows, max |total_ml| difference 0.0 mL). " + RC + "lowring_03_variants_aside.py -> " + RO + "03_variants_aside.json (table_1_8_all_dishes, aside_split_by_kind)",
        "plates_only": "T2 on the 21 plates (66 items): B -2.3 [-9.9, 2.5], P -2.6 [-6.2, -0.6] (all dishes +0.6 [-4.7, 5.3]), NP -1.2 [-4.4, 1.2], hidden + far at NP -4.9 [-7.4, -2.5]; T6s P -3.0 [-8.2, -0.4], B +5.6 [-2.9, 18.8]; T6 P -2.9 [-7.4, -0.4], B +6.1 [-3.9, 17.8]. Bowls only (recomputed, out of scope): T2 at P 26.7 vs T0 15.3, change +11.4 [-1.8, 19.4] (n 56). Label: plates INCONCLUSIVE, all dishes NULL.",
        "later_fate": "COORDINATION.md L760 reports the same all-dish numbers (T0 vs T2) before the scope change; L867-876 (owner rule: bowls out of scope) and the document's own amendment make the plate table the result.",
        "verdict": "HOLDS_PLATES_DIFFER",
        "reason": "True on the mixed set (and labelled as an aside), but the mixed rung-P value hides a plate gain and a bowl loss: on plates T2 at P is -2.6 [-6.2, -0.6] (CI excludes 0) against +0.6 [-4.7, 5.3] on all dishes, and the declared label differs (INCONCLUSIVE vs NULL). The all-dish set is the pre-declared primary set of section 0.",
        "proposed_banner": "All-dish aside (40 scenes, the pre-declared primary set): label NULL for every arm. The plate-only table (section 1.1) is the reportable result; bowls are out of scope.",
    },
    # ------------------------------------------------------------------------------------------------ C13
    {
        "line": 280,
        "quote": "**Capture protocol (plates, simulated iphone_v2 LiDAR).** Scan the usual steep ring and add a LOW ring: about 8 frames at about 20 deg elevation over the full azimuth (the T2 geometry, camera 0.30-0.38 m from the dish centre so that the nearest rim stays >= 0.20 m away) is enough to observe the blind spot: coverage of the seeable surface 0.928 -> 0.990, hidden + far at NP 9.6 -> 4.7 % of V_true against an oracle ceiling of 3.1 % (median, plates), and the gain concentrates on concave items. [...] Keep the stock `frac` and the stock carve vote fraction. Expect small APE gains from the views alone (P -2.6 [-6.2, -0.6], NP -1.2 [-4.4, 1.2], B not significant)",
        "numbers": ["T2 geometry: 8 frames at 20 deg elevation, camera 0.30-0.38 m from the dish centre, nearest rim >= 0.20 m", "coverage 0.928 -> 0.990; hidden + far at NP 9.6 -> 4.7 vs ceiling 3.1", "beyond T2: coverage +0.008 (T6s - T2; T6 - T2 is +0.009), hidden + far -0.6 [-1.3, 0.9] (T6), APE -0.3 [-2.2, 1.2] (rung P, unlabelled)", "T2 APE change P -2.6 [-6.2, -0.6], NP -1.2 [-4.4, 1.2], B -2.3 [-9.9, 2.5]"],
        "source_file": SJ + "; " + SM + "; results/lowring/pilot/dry_summary_partial.json (camera facts)",
        "source_key": "see claims C02-C06; dry_summary_partial.json T2[*].{dist_low_med, n_low, raised, dropped, blocked_first}",
        "value_in_file": "per-scene median low-frame distance over the 21 plate scenes 0.308-0.385 m (median 0.340); 40 scenes: 320 low frames, 284 raised for the 0.20 m rim clearance, 0 dropped, 2 moved for clutter; stock median distance 0.270 m; stock orbit median elevation 47.9 deg, minimum 28.4 deg (T0 entries)",
        "recomputed": "yes: all quoted numbers trace to the files above (" + RC + "lowring_02_dry_pilot.py -> " + RO + "02_dry_pilot.json, plus C02-C06). Not a recomputation: 'enough' and 'about 8 frames at about 20 deg' rest on ONE tested geometry (T2); T3 (30 deg) and T1 (swap) were never scored.",
        "plates_only": "same",
        "later_fate": "Adopted: docs/FROZEN_CONFIG.md L44 (capture row of FROZEN-1), COORDINATION.md L883-890. Later findings not in the document: (a) results/frozen/dev/summary.md C2 (automatic chain, 21 plates): the T2 capture gives volume -3.8 [-9.9, +0.6] but per-plate kcal APE 40.8 against 32.0 (+8.8 [-21.3, +15.0], n.s.); COORDINATION.md L982-983 explains it by the stock over-estimate partly cancelling a density under-estimate; (b) docs/VAL_CAPTURE.md L56-69, L96-105: on the 107 development validation scenes 12 (11.2 %) T2 captures have a low frame with visible geometry closer than 0.06 m (tall table objects: mugs, glasses, bottles; low camera at 0.26-0.41 m from the plate axis, 8-19 cm high), the stock frames never closer than 0.10 m; the DEV clutter rule moved 2 of 320 low frames and dropped none; the same gate on the sealed set: sealed, not audited; (c) T2 on steep recipe-v2 scenes (= T5) was never scored (docs/CONFIRM_PREREG.md L402, threat 9).",
        "verdict": "HOLDS",
        "reason": "Every number traces and the paragraph is hedged ('small APE gains', 'B not significant'). What it rests on is the mechanism and coverage result, not on the declared rule (claim C10), and on one tested geometry. Unlabelled mixes: '0.008 coverage' is T6s - T2 and '-0.3' APE is rung P. The camera-distance specification comes from the simulator's clearance rule; the later validation-scene QA shows tall table objects can come within 6 cm of the low path, which the DEV run did not meet.",
        "proposed_banner": "Adopted in FROZEN-1 as the capture (owner decision 2026-12-03). Evidence: blind-spot removal (hidden + far at NP 9.6 -> 4.7 %); accuracy gain not demonstrated at the shipped sensing (B -2.3 [-9.9, 2.5]); a frac refit alone gives the stock capture the same median APE (claim C09); 11 % of the validation scenes have tall objects within 6 cm of the low path (docs/VAL_CAPTURE.md).",
    },
    # ------------------------------------------------------------------------------------------------ C14
    {
        "line": 280,
        "quote": "The remaining error after complete coverage is the unseeable residual (median 3 %, heavy tail up to about 55 % on piles / rolls / wings), which is a shape-prior problem, not a coverage problem.",
        "numbers": ["median APE of the complete-coverage arm T6: NP 4.2, P 7.3, B 19.7 %; of T2: 4.4 / 7.7 / 11.3 %", "unseeable residual (el >= 15): median 3.1 %, 10 heaviest-far items median 55.5 %", "14 of 66 items hold 85.0 % of the unseeable volume (recomputed)"],
        "source_file": SJ + " (budget, oracle); " + ICSV + "; per-item oracle rows: " + UNC_ORACLE,
        "source_key": "budget.T6.{NP,P,B}.ape; oracle.strata.plate.median_el15; oracle.strata['10 heaviest far (T0, B)']",
        "value_in_file": "budget T6 ape NP 4.2, P 7.3, B 19.7; T2 4.4 / 7.7 / 11.3; oracle plate median_el15 3.1 [1.8, 3.8]",
        "recomputed": "yes: medians from items.csv equal the budget table; tail share from the per-item oracle files (" + RC + "lowring_01_recompute_main.py, lowring_04_oracle_cov_gate.py)",
        "plates_only": "same",
        "later_fate": "The shape-prior route tried afterwards did not help plates: docs/SPLAT_FUSION.md Stage C table (L103-113): blind-spot completion with SAM 3D inputs is neutral on plates at NP (Idish -0.1 [-1.4, +0.6], even half) and at B equals what one global scale gives; COORDINATION.md L874-876: 'the SAM 3D underside completion gained only on bowls ... no supporting evidence left'; results/sam3d_plated/RESULTS.md: SAM 3D volume +11.8 points worse on TEST. FROZEN_CONFIG.md L234 lists them as not adopted.",
        "verdict": "OVERSTATED",
        "reason": "Holds at rung NP only (clean depth, GT poses): median APE 4.2-4.4 against a residual of 3.1. With noisy depth (P) the median error of the same scans is 7.3-7.7 % and at the shipped sensing (B) 11.3-19.7 %, two to six times the residual: under the shipped sensing most of the remaining error is sensing and pose, not unseeable volume. 'A shape-prior problem' is a diagnosis nothing in this study tests (no shape-prior arm), and the shape-prior route tried later was neutral on plates.",
        "proposed_banner": "Holds at rung NP only (median APE 4.2-4.4 vs residual 3.1 %); at P and B the median error is 7-20 %, mostly sensing and pose. No shape prior was tested here; blind-spot completion tested later was neutral on plates (docs/SPLAT_FUSION.md Stage C).",
    },
    # ------------------------------------------------------------------------------------------------ C15
    {
        "line": 281,
        "quote": "T0 reproduction of the stock scans verified on 3 scenes by re-render and on all 40 by the shared frames of T2 (masks differ by <= 4 pixels in 20 scenes, clean depth up to 0.064 m at one edge pixel). [...] T5 + T4 (steep v2 orbit, with and without the low ring; 10 of 40 scenes rendered, plates only needed), T6x (96 frames), T1 swap (1 scene) and T3 (30 deg add) dropped by the priority order; the SAM-mask replay (T0 replay done: `$S/lowring/vol_sam/sam_T0`; T2 / T6 dumps and replays not run: H7 untested)",
        "numbers": ["declared gate (0.6.2): clean depth within 1e-4 m anywhere and identical masks, else all T0 numbers come from a re-render", "re-render of 3 scenes: clean depth max |diff| 8.0e-5 (s902000), 5.0e-5 (s902004), 1.0e-5 m (bowl s902001), masks identical", "T2 shared frames vs stock, 40 scenes: 34 above 1e-4 m, max 0.0640 m; 20 with mask differences (max 4 pixels); 6 of 40 'reproduces true'; exported poses and item volumes identical in all 40", "T5 / T4: 10 of 40 scenes rendered; T6x, T1 (1 scene), T3 not run; SAM replay T0 only", "document-marked supersession: amendment (i) of 2026-12-03 (L115, T0 = the RE-RENDER of every scene) is superseded by the amendment of 2026-12-03 15:25 (L122, T0 = the stock scans)"],
        "source_file": "results/lowring/pilot/qa_T0_*.json, qa_T2_*.json (3 scenes, committed); " + UNC_ORACLE + " (repro/T2.json, 40 scenes); COORDINATION.md L812 (T4 / T5 '10 scenes'); items.csv (arms present)",
        "source_key": "qa_T0_s902000.json vs_stock.depth_clean_max_abs_diff_m etc.; repro/T2.json[*].{depth_clean_max_abs_diff_m, mask_diff_pixels, reproduces}; items.csv arm column",
        "value_in_file": "qa_T0: 8.01e-05 / 4.98e-05 / 9.95e-06 m, mask_diff_pixels 0, reproduces true; repro/T2.json over 40 scenes: max depth diff 0.06398 m, 34 scenes above 1e-4 m, 20 scenes with 1-4 mask-pixel differences, 6 reproduce; items.csv holds only arms T0, T2, T6s, T6 (no T1, T3, T4, T5, T6x row)",
        "recomputed": "yes: the 40-scene shared-frame numbers and the 3-scene QA were recomputed from the files (" + RC + "lowring_02_dry_pilot.py, lowring_04_oracle_cov_gate.py -> " + RO + "02_dry_pilot.json, 04_oracle_cov_gate.json)",
        "plates_only": "same",
        "later_fate": "H7 (SAM masks) was not tested here but is partly answered by results/frozen/dev/summary.md C2: under the automatic SAM-mask chain on the same 21 plates the T2 capture changes the median APE by -3.8 [-9.9, +0.6] (not worse). docs/CONFIRM_PREREG.md L218 and L402 (threat 9) record T2 on steep recipe-v2 scenes (= T5) as never scored on DEV and as an untested geometry; COORDINATION.md L443: real scans look down at a median of 62 and 77 deg, the stock DEV orbit at 48 deg.",
        "verdict": "OVERSTATED",
        "reason": "The 3-scene re-render meets the declared gate. The 40-scene shared-frame check does not: 34 of 40 scenes exceed 1e-4 m, 20 have mask differences, 6 of 40 reproduce. The document reports these numbers, but 'verified' applies a looser criterion than the one it declared (0.6.2), and the effect of the differing edge pixels on volume is not measured (exported poses and item volumes are identical). The document itself marks its first T0 rule (amendment (i), L115: T0 = re-render of every scene) as superseded by the 15:25 amendment (L122: T0 = the stock scans), so the paired contrast compares stock scans with new renders and includes render-job differences (independent per-frame noise, L119), which the CIs include. The not-run list is accurate; T4 / T5 '10 of 40' and T1 '1 scene' are traced to the log and uncommitted scratch only.",
        "proposed_banner": "T0 = the stock scans; the T2 shared frames reproduce them to <= 4 mask pixels and 0.064 m at an edge pixel, not within the declared 1e-4 m. T4 / T5 were never scored (steep orbit + low ring untested); H7 was not tested here.",
    },
]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def validate_quotes():
    lines = DOC.read_text().split("\n")
    bad = []
    for c in CLAIMS:
        window = norm(" ".join(lines[c["line"] - 1:c["line"] + 4]))
        for seg in c["quote"].split(" [...] "):
            if norm(seg) not in window:
                bad.append((c["line"], seg[:80]))
    return bad


def md_cell(x):
    if x is None:
        return "-"
    if isinstance(x, list):
        x = "; ".join(str(v) for v in x)
    return str(x).replace("|", "\\|").replace("\n", " ")


def main():
    bad = validate_quotes()
    if bad:
        raise SystemExit(f"quote not verbatim: {bad}")
    claims = []
    for i, c in enumerate(CLAIMS, 1):
        d = {"id": f"{STUDY}-C{i:02d}", "doc": "docs/LOW_RING.md"}
        d.update(c)
        claims.append(d)
    out = {"study": STUDY, "docs": ["docs/LOW_RING.md"], "status": STATUS, "one_line": ONE_LINE, "claims": claims}
    assert len(ONE_LINE.split()) <= 30, len(ONE_LINE.split())
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    counts = {}
    for c in claims:
        counts[c["verdict"]] = counts.get(c["verdict"], 0) + 1
    order = ["HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "WRONG", "WITHDRAWN", "SUPERSEDED", "UNTRACEABLE"]
    cnt = ", ".join(f"{v} {counts.get(v, 0)}" for v in order)
    not_holds = [c for c in claims if c["verdict"] != "HOLDS"]

    L = [f"# {STUDY}: claims audit (docs/LOW_RING.md)", ""]
    L.append(f"1. Status: **{STATUS}**. {ONE_LINE} (docs/INDEX.md lists it as 'final'; adopted into FROZEN-1: docs/FROZEN_CONFIG.md L44.)")
    L.append(f"2. Counts over {len(claims)} claims: {cnt}. Evidence: every number of the tables of sections 1.1-1.9 was compared with `results/lowring/{{dev,dev_variants,aside_all_dishes}}/summary.{{md,json}}` and recomputed from the row-level `items.csv` files with an independent bootstrap (90 comparisons of point estimates and CIs; all 63 headline ones equal to rounding; of the 27 stratum rows 18 have a CI bound that differs by up to 1.7, point estimates equal); oracle, coverage, GT-pose gate and T2 shared-frame numbers were recomputed from the study's per-item files, which are NOT committed (MAIN scratch); read at HEAD 1dafe636.")
    L.append("3. The numbers are right; the problems are scope and wording. A thesis must not say that T2 passed the study's adoption rule: the declared rule gives INCONCLUSIVE on the 21 plates (NULL on the pre-declared 40 scenes; volume gain at the shipped sensing -2.3 [-9.9, 2.5]), the adoption is an owner decision on the mechanism (hidden + far at clean depth 9.6 -> 4.7 %), and a refit of the stock `frac` gives the stock capture the same median APE as T2 (T2 stock vs T0 refit: B +1.0 [-5.0, 5.2], P -0.2 [-2.6, 2.5]).")
    L.append("4. Not safe to quote as written: " + "; ".join(f"{c['id'].split('-')[1]} ({c['verdict']})" for c in not_holds) + ". C07 coverage >= 0.95 as a 'usable stop criterion' (never tested as one; BAYES_FUSION validated no stop value), C08 the rung-B loss of long scans blamed on simulated per-frame drift (not separated; all flips are carve -> plane-closing; POSE_REALISTIC pre-declared only), C14 'remaining error is the unseeable residual' (true at clean depth only; 7-20 % median error under the shipped sensing), C15 T0 'verified' (declared 1e-4 m gate fails on 34 of 40 shared-frame scenes), C12 the all-dish aside (plates differ: P -2.6 [-6.2, -0.6] vs +0.6 [-4.7, 5.3]).")
    L.append("5. Later fate not carried in the document: B-rung rows are the masks-first path (docs/REAL_MASKS.md section 5: live order T0 12.74 / T2 10.20 median APE); T2 captures of 11.2 % of the validation scenes have a low frame within 6 cm of tall table objects (docs/VAL_CAPTURE.md; the sealed-set rate: sealed, not audited); the T2 capture alone makes per-plate kcal APE worse in the FROZEN-1 DEV dry run (+8.8 [-21.3, +15.0], n.s.); steep orbit + low ring (T5) never scored. Not checked: the sealed run (sealed, not audited), the T0 SAM replay (uncommitted, no number quoted), the T4 / T5 / T1 renders (log and scratch only), the direction-count test of the oracle (untraceable).")
    L.append("")
    L.append("## Claims")
    L.append("")
    L.append("| id | doc:line | quote | numbers | source (file : key) | value in file | recomputed | plates only | later fate | verdict | reason | proposed banner |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in claims:
        row = [c["id"], f"{c['doc']}:{c['line']}", c["quote"], c["numbers"], f"{c['source_file']} : {c['source_key']}", c["value_in_file"], c["recomputed"],
               c["plates_only"], c["later_fate"], f"**{c['verdict']}**", c["reason"], c["proposed_banner"]]
        L.append("| " + " | ".join(md_cell(x) for x in row) + " |")
    OUT_MD.write_text("\n".join(L) + "\n")
    print("claims", len(claims), "counts", counts)
    print("json bytes", OUT_JSON.stat().st_size, "md bytes", OUT_MD.stat().st_size, "one_line words", len(ONE_LINE.split()))


if __name__ == "__main__":
    main()
