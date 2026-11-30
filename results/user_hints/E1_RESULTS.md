# E1 results: simulated user hints and clarification questions, MetaFood3D held-out, single items (CPU only)

Pre-registration: `E1_PREREG.md` (commit 946b8eb3, written before any arm was scored). Code: `pipeline/eval/user_hints/e1.py`; test: `pipeline/tests/test_user_hints.py`. Regenerate: `cd pipeline && python -m eval.user_hints.e1` (7.8 CPU-min, deterministic). Raw rows (profile x arm x object x seed): `results/user_hints/e1/rows.csv`; all tables: `e1/tables.md`; figure: `e1/curve_kcal_vs_questions.png`.

Setup in one paragraph: 151 non-bowl MetaFood3D objects in the 52 category-level held-out categories, 5 simulator seeds each (cluster = object), stored F carved volume re-priced under a simulated user's answers (pipeline unchanged). The user is simulated from ground truth with assumed noise (MED: name omitted 10 %, generic word 25 %, natural variant 20 %, wrong item 5 %, exact 40 %; portion hint log-normal sigma 0.34, slope 0.8, snapped to household units, don't-know 20 %). **Primary endpoint: per-object kcal APE, labelled "food-entry retrieval accuracy"**, because MF3D kcal GT is weight x FNDDS of the dataset's own code and the pipeline's table is that same FNDDS table. Negative diff = better than H0. CIs: scene(object)-clustered percentile bootstrap, 10,000 resamples, seed 0, `eval.synthstack_report.boot` / `eval.honest_metric.boot_median`.

## Headline

1. **H0 reproduces** the stored pipeline numbers exactly (mass per object equals `rows_after.csv`; medians 19.9 mass / 29.7 kcal on all 290, 21.5 / 29.3 on MASS_BUDGET's 147 mixed held-out split; on the E1 151 split 19.6 / 28.9). The briefing's "~34.6 % kcal" is not a MASS_BUDGET number: it is the end-to-end B-orbit median of `metafood3d/e2e/README.md` (a different run); `rows_before.csv` gives 21.1 / 31.9 (see PREREG). Nothing to stop on.
2. **The oracle-name gap is not significant on this half: H0 minus ORACLE kcal = +4.77 points [-2.12, +8.75]** (ORACLE diff -4.77 [-8.75, +2.12]). The pre-registered gate says "names cannot be shown to matter here"; it only becomes significant in the stratum where the VLM name is wrong (n = 51 objects: -24.0 [-34.8, -2.2]) and not in the stratum where it is right (n = 100: +0.7 [-1.2, +4.9]).
3. **The primary test is negative and the pre-registered expectation fails.** H1 (the simulated user types the name, MED noise) makes median kcal APE worse: 27.1 -> 32.4, diff **+5.31 [0.00, +12.80]** (expected -3 to -6). Mass: +4.36 [+1.20, +10.78]. FNDDS-code top-1 retrieval falls 29.9 % -> 25.0 %. The cause is the noise channel, not the mechanism: the VLM name is already right for 66 % of objects, and a typed generic word ("vegetable" for cucumber prices as unnamed food, 137 kcal/100 g generic fallback) or variant ("onion rings" for onion) is worse than the VLM's correct name. On the H0-correct stratum H1 is +10.8 [+4.5, +15.0]; on the H0-wrong stratum it is -13.2 [-25.9, +4.2] (n.s.). Under LOW noise H1 is -0.2 [-5.5, +6.6], under HIGH +12.5 [+6.2, +21.4].
4. **Asking only where the pipeline is uncertain helps; asking indiscriminately hurts.** Ask-when-uncertain (B = 1): 26.0 vs H0 27.1 (-1.12 [-5.92, +5.43], n.s. against H0) but **-4.75 [-7.72, -0.42] vs a random question** at the same budget (B2 -3.34 [-7.11, -0.16], B3 -4.47 [-7.46, -1.98]). Random B = 1 is +3.63 [-0.91, +9.49] vs H0. Nothing significantly beats H0 except the hindsight oracle.
5. **Hindsight oracle (not achievable; it selects on the outcome): 12.5 at B = 1 (-14.6 [-19.5, -8.5]), 11.7 at B = 2 and 3.** Much of that is selection on the simulated noise (it picks, per object and seed, whichever subset lands closest to the GT kcal, including by cancelling errors), so it bounds what a perfect question chooser could extract and is not an estimate of any policy.
6. **Portion hints are a modest median gain at MED noise, and partly circular:** H4 -1.91 [-5.85, +4.30] kcal, mass +1.79 [-1.00, +8.50] (worse), density at oracle volume 20.2 vs 15.9 (worse). The portion hint is a noisy copy of the GT mass, and the blend still does not beat volume x table on mass: consistent with DESIGN s.0 (human portion guesses are no better than the pipeline's ~20 % mass error).

## Tables (MED profile, 151 objects, 755 rows per arm)

Objects: 151 (primary, category held-out), x 5 simulator seeds = 755 rows per arm; clusters = objects.

### Arm table, MED profile, primary split (151 objects)

| arm | questions (mean) | kcal APE median [CI] | kcal diff vs H0 [CI] | mass APE median [CI] | mass diff vs H0 [CI] | density APE at oracle V median [CI] | FNDDS-code top-1 % | name matches % |
|---|---|---|---|---|---|---|---|---|
| H0 | 0.00 | 27.1 [20.5, 34.2] | - | 19.6 [12.5, 22.4] | - | 15.9 [12.0, 19.9] | 29.9 (n=147) | 66.2 |
| ORACLE | 0.00 | 22.4 [19.6, 28.9] | -4.77 [-8.75, 2.12] | 17.5 [11.4, 21.5] | -2.08 [-7.39, 2.42] | 13.5 [10.8, 16.6] | 40.8 (n=147) | 100.0 |
| H1 | 1.00 | 32.4 [27.1, 36.8] | 5.31 [0.00, 12.80] | 23.9 [19.9, 30.3] | 4.36 [1.20, 10.78] | 21.9 [17.3, 27.7] | 25.0 (n=147) | 72.6 |
| H4 | 1.00 | 25.2 [22.3, 31.0] | -1.91 [-5.85, 4.30] | 21.3 [19.5, 23.8] | 1.79 [-1.00, 8.50] | 20.2 [18.4, 23.0] (circular) | 29.9 (n=147) | 66.2 |
| P-all | 3.00 | 31.1 [27.1, 34.4] | 3.94 [-2.50, 11.13] | 23.1 [21.2, 25.9] | 3.54 [0.50, 10.46] | 21.9 [20.2, 24.4] (circular) | 25.0 (n=147) | 72.6 |
| Q-confirm | 1.00 | 29.0 [22.2, 36.8] | 1.93 [-1.65, 10.35] | 20.9 [13.3, 24.8] | 1.33 [-3.38, 6.10] | 17.9 [13.4, 23.0] | 29.9 (n=147) | 66.2 |
| Q-name | 1.00 | 32.4 [27.1, 36.8] | 5.31 [0.00, 12.80] | 23.9 [19.9, 30.3] | 4.36 [1.20, 10.78] | 21.9 [17.3, 27.7] | 25.0 (n=147) | 72.6 |
| Q-portion | 1.00 | 25.2 [22.3, 31.0] | -1.91 [-5.85, 4.30] | 21.3 [19.5, 23.8] | 1.79 [-1.00, 8.50] | 20.2 [18.4, 23.0] (circular) | 29.9 (n=147) | 66.2 |
| P-unc-B1 | 1.00 | 26.0 [22.5, 30.9] | -1.12 [-5.92, 5.43] | 21.8 [19.3, 24.1] | 2.30 [-0.47, 8.70] | 19.4 [17.0, 22.2] (circular) | 31.7 (n=147) | 78.8 |
| P-unc-B2 | 1.66 | 26.6 [22.8, 30.6] | -0.51 [-6.35, 5.99] | 22.2 [20.0, 24.0] | 2.63 [-0.17, 9.30] | 20.9 [18.8, 22.9] (circular) | 31.6 (n=147) | 80.5 |
| P-unc-B3 | 1.72 | 26.6 [22.8, 30.6] | -0.53 [-6.45, 5.90] | 22.3 [20.1, 24.1] | 2.74 [-0.18, 9.35] | 20.9 [18.8, 22.9] (circular) | 31.6 (n=147) | 80.5 |
| P-rand-B1 | 1.00 | 30.8 [25.0, 34.5] | 3.63 [-0.91, 9.49] | 21.5 [19.1, 24.9] | 1.93 [-0.10, 7.93] | 19.3 [16.7, 24.4] (circular) | 28.6 (n=147) | 68.5 |
| P-rand-B2 | 2.00 | 29.9 [25.4, 34.2] | 2.82 [-2.54, 9.92] | 21.9 [19.9, 25.2] | 2.38 [-0.05, 9.01] | 20.5 [18.4, 24.0] (circular) | 26.1 (n=147) | 71.0 |
| P-rand-B3 | 3.00 | 31.1 [27.1, 34.4] | 3.94 [-2.50, 11.13] | 23.1 [21.2, 25.9] | 3.54 [0.50, 10.46] | 21.9 [20.2, 24.4] (circular) | 25.0 (n=147) | 72.6 |
| P-hind-B1 | 0.55 | 12.5 [10.7, 16.7] | -14.59 [-19.49, -8.45] | 14.6 [11.4, 19.7] | -4.98 [-7.68, 0.24] | 13.6 [10.8, 17.0] (circular) | 32.4 (n=147) | 71.3 |
| P-hind-B2 | 0.69 | 11.7 [9.3, 13.7] | -15.45 [-21.56, -9.38] | 13.7 [11.3, 19.3] | -5.84 [-8.28, 0.07] | 12.8 [10.8, 16.4] (circular) | 31.8 (n=147) | 72.3 |
| P-hind-B3 | 0.69 | 11.7 [9.3, 13.7] | -15.45 [-21.56, -9.38] | 13.7 [11.3, 19.3] | -5.84 [-8.28, 0.07] | 12.8 [10.8, 16.4] (circular) | 31.8 (n=147) | 72.3 |

### H0 under MASS_BUDGET conventions (reproduction)

| set | n | mass median % | kcal median % (n) |
|---|---|---|---|
| all non-bowl | 290 | 19.9 | 29.7 (284) |
| 147 mixed split | 147 | 21.5 | 29.3 (143) |
| E1 151 split | 151 | 19.6 | 28.9 (149) |

### Headline curve: median kcal APE % [95 % CI] vs questions asked (budget), 151 objects, MED

| policy | 0 | 1 | 2 | 3 | mean questions actually asked at B = 1 / 2 / 3 |
|---|---|---|---|---|---|
| never ask | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] | - |
| ask when uncertain | 27.1 [20.5, 34.2] | 26.0 [22.5, 30.9] | 26.6 [22.8, 30.6] | 26.6 [22.8, 30.6] | 1.00 / 1.66 / 1.72 |
| random question | 27.1 [20.5, 34.2] | 30.8 [25.0, 34.5] | 29.9 [25.4, 34.2] | 31.1 [27.1, 34.4] | 1.00 / 2.00 / 3.00 |
| hindsight oracle | 27.1 [20.5, 34.2] | 12.5 [10.7, 16.7] | 11.7 [9.3, 13.7] | 11.7 [9.3, 13.7] | 0.55 / 0.69 / 0.69 |

Paired difference vs random at the same budget (unc minus rand, median kcal APE, points): B1: -4.75 [-7.72, -0.42]; B2: -3.34 [-7.11, -0.16]; B3: -4.47 [-7.46, -1.98]

### Per-question-type value (kcal APE, single question, paired vs H0)

| question | median [CI] | diff vs H0 [CI] | objects improved / worsened by > 5 pts |
|---|---|---|---|
| confirm | 29.0 [22.2, 36.8] | 1.93 [-1.65, 10.35] | 82 / 128 of 755 rows |
| name | 32.4 [27.1, 36.8] | 5.31 [0.00, 12.80] | 193 / 233 of 755 rows |
| portion | 25.2 [22.3, 31.0] | -1.91 [-5.85, 4.30] | 240 / 221 of 755 rows |

first question chosen by ask-when-uncertain at B1: portion 62 %, name 38 %

single question chosen by the hindsight oracle at B1 (lowest kcal APE; ties go to the first listed): confirm 45 %, portion 34 %, name 21 %

### Strata: is the VLM name (H0) correct? kcal APE median [CI] and diff vs H0, MED, 151 objects

| stratum | n objects | arm | median [CI] | diff vs H0 [CI] |
|---|---|---|---|---|
| H0 name correct | 100 | H0 | 20.2 [15.5, 27.1] | - |
| H0 name correct | 100 | ORACLE | 21.0 [17.1, 27.6] | 0.74 [-1.23, 4.86] |
| H0 name correct | 100 | H1 | 31.0 [23.0, 35.6] | 10.80 [4.52, 14.99] |
| H0 name correct | 100 | P-unc-B1 | 23.3 [21.0, 27.4] | 3.07 [-0.43, 7.03] |
| H0 name correct | 100 | P-unc-B3 | 23.6 [20.2, 27.5] | 3.39 [-0.57, 7.49] |
| H0 name correct | 100 | P-rand-B1 | 22.8 [20.1, 29.3] | 2.61 [0.58, 7.66] |
| H0 name correct | 100 | P-hind-B1 | 12.1 [9.3, 15.5] | -8.10 [-12.34, -4.73] |
| H0 name wrong | 51 | H0 | 50.5 [34.2, 62.1] | - |
| H0 name wrong | 51 | ORACLE | 26.5 [20.9, 37.5] | -24.02 [-34.77, -2.23] |
| H0 name wrong | 51 | H1 | 37.3 [26.5, 45.6] | -13.19 [-25.93, 4.24] |
| H0 name wrong | 51 | P-unc-B1 | 35.8 [25.9, 45.6] | -14.77 [-26.36, 3.16] |
| H0 name wrong | 51 | P-unc-B3 | 31.8 [25.9, 42.0] | -18.75 [-29.11, 0.54] |
| H0 name wrong | 51 | P-rand-B1 | 43.6 [38.4, 52.6] | -6.92 [-15.79, 10.24] |
| H0 name wrong | 51 | P-hind-B1 | 13.9 [10.9, 20.5] | -36.62 [-43.91, -20.79] |

### Noise profile sensitivity: kcal diff vs H0 [CI] (151 objects)

| arm | LOW | MED | HIGH |
|---|---|---|---|
| H1 | -0.23 [-5.52, 6.57] | 5.31 [0.00, 12.80] | 12.46 [6.15, 21.41] |
| H4 | -4.61 [-9.57, 1.44] | -1.91 [-5.85, 4.30] | 2.13 [-1.52, 8.94] |
| P-all | -3.56 [-9.53, 3.03] | 3.94 [-2.50, 11.13] | 14.45 [7.48, 23.06] |
| P-unc-B1 | -4.11 [-9.21, 2.34] | -1.12 [-5.92, 5.43] | 4.35 [-0.72, 12.03] |
| P-unc-B2 | -4.77 [-10.66, 1.66] | -0.51 [-6.35, 5.99] | 6.73 [0.20, 13.99] |
| P-rand-B1 | 0.00 [-4.47, 6.17] | 3.63 [-0.91, 9.49] | 6.95 [1.34, 13.10] |
| P-hind-B1 | -14.94 [-20.44, -9.12] | -14.59 [-19.49, -8.45] | -12.08 [-17.40, -6.19] |

### Sensitivity: the 147-object mixed split (MASS_BUDGET held-out), MED

| arm | questions (mean) | kcal APE median [CI] | kcal diff vs H0 [CI] | mass APE median [CI] | mass diff vs H0 [CI] | density APE at oracle V median [CI] | FNDDS-code top-1 % | name matches % |
|---|---|---|---|---|---|---|---|---|
| H0 | 0.00 | 29.0 [22.1, 35.9] | - | 21.5 [15.6, 26.1] | - | 15.9 [13.3, 22.9] | 28.9 (n=142) | 68.7 |
| ORACLE | 0.00 | 26.0 [19.9, 28.9] | -3.03 [-11.20, 0.00] | 21.5 [17.2, 25.1] | 0.00 [-3.95, 4.65] | 14.2 [12.3, 18.1] | 39.4 (n=142) | 100.0 |
| H1 | 1.00 | 31.0 [26.9, 35.9] | 1.96 [-4.04, 7.09] | 25.2 [21.7, 30.4] | 3.69 [0.71, 8.79] | 20.7 [15.9, 26.3] | 25.4 (n=142) | 71.6 |
| H4 | 1.00 | 29.2 [23.6, 35.4] | 0.19 [-5.53, 4.82] | 21.7 [19.6, 23.7] | 0.26 [-3.69, 5.06] | 20.6 [18.9, 23.6] (circular) | 28.9 (n=142) | 68.7 |
| P-all | 3.00 | 29.3 [26.1, 33.7] | 0.20 [-6.32, 6.29] | 22.6 [20.1, 24.7] | 1.10 [-3.12, 6.31] | 20.8 [19.0, 22.9] (circular) | 25.4 (n=142) | 71.6 |
| P-unc-B1 | 1.00 | 27.1 [23.7, 31.9] | -1.93 [-7.42, 3.89] | 22.0 [19.6, 24.2] | 0.52 [-3.08, 5.27] | 20.2 [17.9, 22.5] (circular) | 31.4 (n=142) | 77.3 |
| P-rand-B1 | 1.00 | 31.1 [26.5, 37.1] | 2.02 [-2.95, 6.83] | 22.4 [19.6, 26.1] | 0.87 [-1.72, 5.61] | 19.6 [16.7, 23.7] (circular) | 27.5 (n=142) | 69.9 |
| P-hind-B1 | 0.59 | 12.9 [10.5, 18.0] | -16.14 [-22.21, -10.37] | 18.7 [13.3, 21.0] | -2.83 [-7.33, 0.05] | 14.4 [12.6, 18.7] (circular) | 31.7 (n=142) | 72.4 |

### Failure cases: H1, the 8 objects whose kcal APE rises most vs H0 (mean over 5 seeds)

| object | H0 kcal APE | arm kcal APE | VLM name | arm name(s) priced |
|---|---|---|---|---|
| Onion__new_onion_3 | 17 | 801 | onion | [('vegetable', 2), ('onion rings', 2)] |
| Onion__new_onion_1 | 29 | 655 | onion | [('onion rings', 3), ('vegetable', 2)] |
| Asparagus__new_asparagus_4 | 138 | 485 | asparagus | [('asparagus', 3), ('vegetable', 1)] |
| Cucumber__new_cucumber_3 | 4 | 245 | cucumber | [('cucumber', 3), ('vegetable', 1)] |
| Cucumber__new_cucumber_1 | 3 | 199 | cucumber | [('cucumber slices', 2), ('vegetable', 2)] |
| Asparagus__new_asparagus_5 | 16 | 204 | asparagus | [('asparagus', 2), ('vegetable', 1)] |
| Lobster__new_lobster_1 | 12 | 107 | lobster claw | [('lobster', 2), ('seafood', 1)] |
| Cucumber__new_cucumber_2 | 7 | 100 | cucumber | [('cucumber', 3), ('cucumber slices', 1)] |

### Failure cases: P-unc-B3, the 8 objects whose kcal APE rises most vs H0 (mean over 5 seeds)

| object | H0 kcal APE | arm kcal APE | VLM name | arm name(s) priced |
|---|---|---|---|---|
| Onion__new_onion_3 | 17 | 772 | onion | [('vegetable', 2), ('onion rings', 2)] |
| Tomato__new_tomato_1 | 116 | 291 | orange | [('vegetable', 3), ('food', 1)] |
| Lobster__new_lobster_1 | 12 | 147 | lobster claw | [('lobster', 2), ('seafood', 1)] |
| Beans__baked_bean_2 | 0 | 73 | chili | [('beans', 4), ('baked beans', 1)] |
| Tuna_salad__new_tuna_salad_1 | 8 | 63 | chili | [('salad', 3), ('tuna salad', 2)] |
| Mango__new_mango_2 | 1 | 55 | mango | [('mango', 3), ('fruit', 2)] |
| Quickbread__quickbread_1 | 4 | 58 | yellow sponge | [('quickbread', 3), ('banana bread', 2)] |
| Quickbread__quickbread_3 | 3 | 56 | yellow candy bar | [('bread', 3), ('quickbread', 1)] |

- H1: worse by > 5 pts on 31 % of rows, better by > 5 on 26 %.
- P-unc-B3: worse by > 5 pts on 34 % of rows, better by > 5 on 38 %.
- P-all: worse by > 5 pts on 41 % of rows, better by > 5 on 36 %.
- Q-confirm: worse by > 5 pts on 17 % of rows, better by > 5 on 11 %.
- Q-portion: worse by > 5 pts on 29 % of rows, better by > 5 on 32 %.


![kcal APE vs questions asked](e1/curve_kcal_vs_questions.png)

Curve numbers (median kcal APE %, 151 objects) are in the "Headline curve" table above: never ask 27.1 at every budget; ask-when-uncertain 26.0 / 26.6 / 26.6 at B = 1 / 2 / 3 (mean questions actually asked 1.00 / 1.66 / 1.72: it stops once the name is verified or typed); random 30.8 / 29.9 / 31.1; hindsight 12.5 / 11.7 / 11.7. With only three question types every B = 3 policy that does not stop early asks the same set (P-all = P-rand-B3 = 31.1), so the curves can only separate at B = 1 and 2. The per-question table shows why: asking the name (+5.3) hurts under this noise, confirming the VLM name (+1.9) hurts slightly because a "no" turns a wrong-but-priced name into unnamed "food" (generic fallback), and portion (-1.9) is the only single question with a negative median, n.s. The ask-when-uncertain policy puts portion first for 62 % of objects and name first for 38 %, which is why it avoids the name channel's damage on objects whose VLM vote share is high. Note the hindsight B = 1 "first question" split (confirm 45 %) is mostly tie-breaking: when no question changes anything (VLM correct and confirmed), ties go to the first listed.

## Reading against the pre-registered expectation

| Expectation (PREREG s.6) | Observed | Verdict |
|---|---|---|
| H1: small median mass gain (<= 2 pt) and kcal gain 3-6 pt | mass +4.4 (worse), kcal +5.3 (worse) at MED; ~0 at LOW; worse at HIGH | contradicted |
| H4 not better than H0 on mass | mass +1.8 [-1.0, +8.5], density at oracle V worse; kcal -1.9 n.s. | consistent (mass); kcal not significant |
| ask-when-uncertain beats random at B = 1 | -4.75 [-7.72, -0.42] | confirmed (against random, not against H0) |
| hindsight B = 1 beats both | -14.6 vs H0 | confirmed (by construction) |

## What this does NOT show

- **Single items only.** One object per scan: no segmentation effect, no count hints, no multi-item scenes, no plated food. Whether hints help segmentation (the other place a user could help) is untested; that needs plated dev scenes (E2 in DESIGN.md).
- **kcal GT is circular.** It equals weight x FNDDS(the dataset's own code) and the pipeline's offline table is that FNDDS. The primary endpoint measures food-entry retrieval, not true calories; nothing here supports a statement about real energy intake. The non-circular numbers are density APE at oracle volume and mass APE, and they point the same way (H1 worse).
- **The noise model is assumed.** Every rate (omit 10 %, generic 25 %, variant 20 %, wrong 5 %, portion sigma 0.34, don't-know 10 / 20 %) is an invented assumption with no data behind it; the H1 result flips from neutral (LOW) to harmful (HIGH) across the sweep. A real user who sees the VLM's guess and corrects only when it looks wrong would behave very differently from this replace-the-name simulator; "merge hint with VLM evidence" is not studied here.
- **The hint replaces the VLM name and generic words price as unnamed food.** Part of H1's harm is the table: "vegetable" and similar GENERIC words fall to the 137 kcal/100 g generic fallback. A pipeline that kept the VLM name when the user's is generic would remove this failure (not tested, would be a design change after seeing results).
- **No ingredients, top-k or counts** (no GT / no stored alternatives / trivial on MF3D), so H3 is dropped. Only 3 question types exist, which limits the clarification curves.
- **Contaminated half for the pipeline pieces** (PREREG s.7): the density table, aliases and namer were looked at with the held-out keys in view, so H0 and ORACLE levels are somewhat flattered; the paired hint-versus-H0 contrasts share those pieces.
- The oracle-name gap is itself n.s. here; the power to detect a 3-5 point kcal difference at n = 151 objects is low (CI half-widths 5-10 points).
- Not tested: LLM paraphrase / voice notes (H5), the embedding or composite matcher of DESIGN s.10.2, wall-clock cost of questions.

## Deviations from the pre-registration

None in arms, rates, endpoints or statistics. Code fixes after the PREREG commit: the held-out key file is read line by line (keys contain spaces; first draft split on whitespace and silently dropped 12 objects, caught by the n = 151 assertion before any arm was scored); `P-hind-first` is stored as a string. One departure from DESIGN.md (declared in the PREREG): the primary split has 151 objects (category held-out), not 147; the 147 mixed split is reported as a sensitivity table. The briefing's "34.6 % kcal" H0 target is not a MASS_BUDGET number (see headline 1).

## Decision gate (DESIGN s.7 step 5)

H1 does not close a significant share of the H0-ORACLE kcal gap (the gap itself is n.s. on this half; in the H0-wrong stratum H1 closes (-13.2)/(-24.0) = 55 % with a CI spanning zero). Build the plated tier (E2) only with a hint channel that cannot overwrite a correct VLM name (confirm-first, or merge), and treat the next question to answer as that design, not as more noise sweeps. The thesis-safe claim from E1 is: "under assumed realistic typing noise, replacing VLM names with user names does not pay on single items; targeted questions beat random ones; a perfect chooser could help a lot, and is the thing to learn".
