# Food matching: name -> FNDDS entry, kcal/g and bulk density (results)

Pre-registration `PREREG.md` (commit 90bfac55, before any method change); lookup pick `PICK.md` (before the lookup TEST score). Code: `pipeline/foodscan/matching.py` (levels L0-L4), `pipeline/eval/food_matching*.py`, `food_matching_vlm.py`; tests `pipeline/tests/test_matching_levels.py`. Tables: `lookup_tune.md`, `lookup_test.md`, `vlm_tune.md`, `vlm_test.md`; audit `AUDIT.md`; raw VLM outputs with picks, values and reasons `vlm_runs/`. TUNE = 139 MF3D objects (E1b dev), TEST = E1's 151 held-out objects (147 / 132 after dropping objects whose FNDDS code is not in the local table).

## Update 2026-11-30

L1 (with onion rings / corn stick / doughnut fixed) is now the default: `ADOPTED_L1.md`. Measured-density rows (level L1d) were built and tested, not adopted: `DENSITY_TABLE.md`. The verdict below is as of the first write-up.

## Verdict

**Nothing is adopted; `SETTINGS["matching"]` stays "L0" (the old lookup).** The bug-fix level L1 is available opt-in (`SETTINGS["matching"] = "L1"`). No lookup level and no VLM arm met the adoption rule on TEST: the rule needs top-1 retrieval or density APE to improve with a paired category-bootstrap CI excluding 0, and neither moved. Reasons, in order of size: (1) the density error on MF3D is a table and ground-truth spread floor (within-category sd of ln density 0.31, MASS_BUDGET), not a matching error; the mislabelled rows the audit finds touch few MF3D objects. (2) Top-1 exact-code retrieval is limited by granularity (MF3D codes are one of several equally defensible entries) and by the VLM name being wrong for about 40 % of objects; oracle names reach only 40.8 % top-1 on TEST. (3) The VLM arms do not beat the lookup on a table-independent endpoint, and composition arms (V4 / V5) are worse than the lookup on single foods.

## Failure classes (AUDIT.md, unique names; MF3D oracle 101 / MF3D VLM 153 / N5k ingredients 551)

| class (L0) | oracle | VLM | N5k | example |
|---|---|---|---|---|
| D1 proxy synonym (density row shares no word with the name) | 34 | 32 | 287 | corn dog, falafel, taco, gyoza -> burrito; pancake, waffle, french toast -> cornbread; mango, papaya -> peaches; pork chop -> steak; pudding -> yogurt |
| D2 fuzzy match to an unrelated row | 3 | 14 | 17 | apple cobbler -> cornbread, hash brown casserole -> lasagna |
| D3 generic mixture or wrong-class synonym | 0 | 0 | 4 | "vegetable(s)", "mixed vegetables" -> garlic; onion rings, cheeseburger -> burrito; lime -> vinegar |
| D4 no row (global or kind median) | 0 | 16 | 1 | crab legs, lobster tail / claw, mango puree |
| D5 bare food name resolved to a cut-up row (whole item vs sliced / chopped, envelope vs solid) | 14 | 17 | 62 | apple -> apple sliced 0.46, banana -> banana sliced, bell pepper -> chopped |
| F1 FNDDS: no entry | 3 | 3 | 24 | doughnut, donut (alias maps the wrong way), gyoza, quickbread |
| F2 FNDDS: matched description misses a query word | 8 | 49 | 53 | bell pepper, pork rib, french fry |
| F3 FNDDS: alias token not in the table | 6 | 24 | 42 | fries / chips (alias output was not re-singularised): french fries -> "French toast" |
| F4 FNDDS: raw entry for a food eaten cooked | 2 | 2 | 5 | egg -> "Egg, whole, raw" (GT boiled) |
| F5 FNDDS: query state word ignored | 0 | 7 | 0 | steamed broccoli -> raw, fried cashews |
| F6 modifier word (colour, size) not in the match | 0 | 9 | 2 | yellow cauliflower, white chocolate bar |
| F7 part word makes the wrong noun the head | 1 | 4 | 1 | lobster tail -> "Chicken, tail", crab legs -> "Frog legs", pineapple ring -> "Onion flavored rings" |
| C1 / C2 composite dish names (C2 = no FNDDS entry explains all words) | 14 / 1 | 23 / 7 | 43 / 8 | pasta mixed dishes -> "Potato only from Puerto Rican mixed dish", grilled cheese sandwich |

Raw vs cooked: GT-vs-match differences also come from NFS vs specific entries (Rice cooked NFS vs brown rice). Plurals and singulars are handled by `_sing` in both tables; the audit found no plural-only failure except the alias re-singularisation (F3). Units / envelope-vs-solid: D5 rows are the exposure; the kind rule (`infer_kind`) and `BULK_KIND_SCALE` carry a large share of the pipeline's density accuracy (see below), and they were not changed.

## Bugs fixed (L1, opt-in, each with a unit test)

1. Alias outputs re-singularised: "french fries" no longer resolves to "French toast, NFS" (273 kcal/100 g) but to "Potato, french fries, NFS" (225); "potato chips" 126 -> 532 (the right entry), "tortilla chips" "Tortilla, NFS" -> "Tortilla chips, plain". Open: "donut" / "doughnut" still resolve to nothing (the alias maps toward a word FNDDS does not use); not fixed (L1 frozen before the VLM run).
2. Part words stripped before the lookup (tail, claw, leg, ring, ...): lobster tail 454 -> 97, crab legs 220 -> 83, pineapple ring 499 -> 50. Side effect found by the audit and NOT fixed: "onion rings" now resolves to raw onion (38 kcal) instead of "Onion flavored rings" (499); both are wrong (fried rings are about 330), and "corn stick" is stripped to "corn".
3. Density synonyms dropped or moved: "vegetable(s)", "mixed vegetables", "vegetable medley", "root vegetables" no longer map to garlic; "onion rings" no longer to burrito; "cheeseburger(s)" to the ground-beef row; "lime" to the citrus row. Generic names (`naming.GENERIC`) get no row (the generic form rule had matched "vegetable" to "vegetable oil" -> olive oil).
4. Tried and not carried forward (L2-L4, worse on TUNE or TEST): idf-weighted FNDDS scorer, raw/cooked state agreement, containment-before-proxy for the density row (asparagus -> "asparagus cooked" 0.76 instead of green beans 0.53), composite fallback ("scrambled eggs with bell peppers" = 0.6 / 0.4 mix; fires for one MF3D name).

## Lookup benchmark (VLM names = the deployed condition; oracle names = category string). Paired differences vs L0, 95 % category-bootstrap CI

| split | level | names | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| TUNE | L0 | VLM | 22.7 | 28.8 | 19.4 / 51.4 | 20.1 / 28.6 |
| TUNE | L1 | VLM | 23.5 | 29.5 | 19.4 / 59.1 | 20.1 / 28.6 |
| TUNE | L0 | oracle | 26.5 | 50.0 | 2.7 / 13.0 | 16.8 / 23.1 |
| TUNE | L1 | oracle | 26.5 | 50.0 | 2.7 / 12.7 | 16.8 / 22.6 |
| TEST | L0 | VLM | 29.9 | 42.2 | 12.1 / 28.3 | 14.7 / 23.8 |
| TEST | L1 | VLM | 29.9 | 43.5 | 12.4 / 23.9 | 15.3 / 23.7 |
| TEST | L0 | oracle | 40.8 | 59.9 | 2.4 / 13.1 | 12.9 / 20.3 |
| TEST | L1 | oracle | 40.8 | 60.5 | 2.4 / 13.4 | 12.9 / 20.3 |

TEST, L1 minus L0 (VLM names): top-1 +0.0 [+0.0, +0.0]; top-5 +1.4 [+0.0, +3.4]; kcal/100 g APE +0.3 [+0.0, +5.5]; density APE +0.6 [+0.0, +1.2] (oracle names: all 0.0 except top-5 +0.7). Sensitivity, 38 alias-shaped categories removed (87 objects): identical conclusion (top-1 +0.0, density +0.0 [0.0, 0.0]). L2 / L3 / L4 on TEST: top-1 -4.1 [-10.2, 0.0] (VLM names), density +0.6 to +1.3, kcal +2.2: worse; L2-L4 had been excluded on TUNE already (oracle kcal APE +2.5 to +3.1). L3 also lowers L1's downstream numbers (below). L2 / L3 weights were fitted on TUNE by coordinate descent (the raw/cooked default prior was switched off by the fit).

Nutrition5k (c1), ingredient name -> kcal/g (551 ingredients, groups by head-noun hash): median APE L0 12.6 (TUNE) / 10.6 (TEST), L1 12.8 / 10.5, L2-L4 13.9 / 11.4-11.6. L1 is neutral; the better lexical scorer is worse.

## Downstream: MF3D end-to-end mass and kcal APE with stored volumes (E1 H0 conventions; VLM names)

| split | level | mass APE med / mean | kcal APE med / mean |
|---|---|---|---|
| TUNE | L0 / L1 | 20.7 / 35.8 and 20.7 / 35.7 | 32.2 / 65.0 and 32.2 / 62.5 |
| TEST | L0 | 19.6 / 30.5 | 27.1 / 44.6 |
| TEST | L1 | 19.6 / 30.4 | 26.5 / 37.9 (diff of medians -0.63 [-4.13, +0.00]) |
| TEST | L3 | 19.9 / 32.0 | 31.8 / 41.8 (+4.63 [+0.37, +12.35]) |

L0 reproduces E1b's H0 (20.7 / 32.2 on dev, 19.6 / 27.1 on held-out). L1 leaves mass unchanged and cuts the TEST kcal mean by 6.7 points (the French-fry / chip / tail bugs are tail events), the median by 0.6 (n.s.). That is the only visible benefit of the bug fixes and it is not significant on the pre-registered endpoints, so L1 is not the default.

## VLM arms (Qwen3-VL-8B, 1 job, 6.5 min wall, about 0.11 GPU-h of the 1.5 h cap; prompts frozen, retrieval at L1)

MF3D TEST (147 objects), VLM names unless stated; difference vs V0-L1 [CI]:

| arm | top-1 % | kcal/100 g APE med / mean | density APE med | kcal diff | density diff vs plain V x d lookup |
|---|---|---|---|---|---|
| V0 L1 (lookup) | 29.9 | 12.4 / 23.9 | 15.3 (plain V x d: 24.4) | - | - |
| V1 direct (crop + name, no table) | n/a | 29.0 / 48.1 | 39.7 | +16.5 [+5.7, +28.3] | +15.3 [+6.3, +25.0] |
| V2 retrieval + pick (top-5 FNDDS + top-5 density rows) | 28.6 | 9.3 / 23.6 | 26.1 | -3.2 [-8.5, +4.3] | +1.7 [-0.8, +5.4] |
| V2, oracle names | 34.7 (lookup 40.8) | 4.4 / 16.2 | 26.1 | +2.0 [-1.9, +5.1] | +2.9 [-1.0, +9.6] |
| V3 = V2 + simulated user (E1 MED) fused with F1 | 30.6 | 9.5 / 22.0 | 24.4 | -3.0 [-10.1, +4.4] | +0.0 [-5.8, +5.1] |
| V4 composition | 17.7 | 20.3 / 39.4 | 28.4 | +7.9 [+0.8, +16.0] | +4.0 [-1.2, +10.1] |
| V5 = V4 + up to 2 questions | 17.7 | 20.3 / 39.4 | 28.2 | +7.9 [+0.7, +15.9] | +3.8 |

- V2 is the one arm with a lower kcal APE (9.3 vs 12.4) and the density equals the plain lookup, but every CI contains 0 and top-1 does not rise; it keeps the table as anchor. The model almost always picks a candidate and copies its value: only 1 of 147 TEST kcal values (3 of 132 on TUNE) was adjusted by more than 3 %, none of the density values, so the calibration check ("adjusted further from truth than the candidate") is inconclusive (0 of 1 TEST; 1 of 3 TUNE). 45-48 of 147 V2p rows had no usable density pick (fallback to the lookup).
- The pipeline's own density path (kind rules, `BULK_KIND_SCALE`, envelope ratios) is worth about 9 median points over plain volume x table bulk density (15.3 vs 24.4); every VLM density number uses the plain formula, so the fair reference is the plain lookup.
- V4 calls 67 % of single-food MF3D items composite (98 / 146), splitting avocado into flesh and seed, a muffin into "base" and "topping"; its components are then retrieved against rows that are not those foods. This is the failure of composition on MF3D, whose GT is a single food. V5 asked at least one question for 18 % of all MF3D items (uncertainty rule: confidence < 0.6 or top-3 kcal spread > 1.5, applied to homogeneous calls only); the 48 homogeneous TEST items score median kcal APE 0.0 / 0.0 / 0.0 and mean 15.2 / 12.8 / 15.0 with 0 / 1 / 2 questions allowed: no measurable effect.
- Simulated-user arm V3 gains only where the simulated user typed the right name; the E1 simulator is assumed, not measured.

Nutrition5k composites, text only (truth = dish kcal / dish mass; 400 TEST dishes, 381 with all ingredients resolvable by the lookup; dishes are the first ones by sorted id, 2-5+ ingredients, mostly 3-4; N5k dish metadata kcal and mass were swapped in the first extract and fixed before TEST):

| method | dish kcal/g APE median / mean | vs C0 L1 [CI] |
|---|---|---|
| C0 equal weights over ingredient lookups (L0 = L1) | 17.6 / 61.5 | - |
| C* true masses, lookup values | 7.6 / 33.8 | -10.0 [-12.3, -7.9] |
| V4 (i) names only | 22.6 / 75.1 | +5.1 [+1.6, +9.4] |
| V4 (ii) names + noisy masses (sigma 0.34) | 16.9 / 53.5 | -0.6 [-3.1, +2.0] |
| V4 (iii) full description | 13.5 / 49.0 | -4.1 [-6.9, -1.4] |
| V5 (i) / (ii) / (iii) | 21.7 / 16.6 / 12.6 | +4.2 / -1.0 / -4.9 |

The model's own mass fractions are worse than equal weights (condition i); given masses it reaches 13.5 vs 7.6 for the lookup arithmetic on true masses, i.e. the VLM's component picks and unit handling cost about 6 points on top of the lookup. Component questions (V5) move the median 16.9 -> 16.6 -> 16.5 (pooled, TEST). Composite call vs ingredient count: 100 % (2), 99 % (3-4), 97 % (5+); the sample has no single-ingredient dishes, so the homogeneous side is only tested on MF3D (where it fails). TUNE gave the same ranking (`vlm_tune.md`).

## What this does NOT show

- Not that matching does not matter: MF3D has no per-ingredient truth, its kcal GT is the dataset's own FNDDS code (retrieval, not calories), and the density truth is dominated by within-category spread and a few implausible objects (3-5 of the 132-147 objects are excluded by the 0.2-1.6 g/mL filter). A bug that never occurs in these 101 categories cannot show up in them. The audit shows the buggy names exist (French fries, chips, tails); the benchmark cannot value them.
- Not a clean test: TEST (E1's held-out half) has now been used in E1, E1b, the naming studies and here; the aliases were shaped on MF3D, the proxies written to fit MF3D categories (38 of 101 categories are alias-shaped); the sensitivity analysis did not change any conclusion.
- No semantic embedding retrieval: sentence-transformers / transformers are not installed locally and no embedding model is cached, no external API was used. The "better lexical scorer" (idf weights) is the stand-in and it lost. Retrieval top-5 recall of the lexical scorer is 43 % (VLM names), 60 % (oracle) so a semantic ranker has headroom on retrieval, but not measured here.
- (d) plated dev GT (names with kcal) is cluster-only: not run. LLM re-rank beyond V2 not tried. Solid-vs-envelope handling was audited (D5, 62 N5k ingredients resolve to cut-up rows) but not changed: no truth separates it from the density table error in MF3D.
- The VLM arms were run once with one prompt per arm; unit confusion (the model copied the kcal/100 g number into a kcal_per_g field) was repaired in the scorer by reading values above 9.5 as per 100 g (decided before any accuracy number was seen); prompt wording selection on TUNE was not used. Calibration of adjustments is based on 1-3 adjusted values.
- No claim about the app on real food: all results are MF3D single items (stored volumes, stored names) and text-only N5k.

## Deviations from the pre-registration

1. During development the TEST half was printed by mistake: L0 / L1 / L3 (default weights) MF3D numbers, and both halves of the N5k ingredient benchmark. No choice depended on it (pick by rule on TUNE, L1 is the simplest arm and the rule's tie winner; see `PICK.md`).
2. Pick rule applied to L2-L4: all three had TUNE top-1 equal to L1 (23.5) and were excluded by the kcal clause with oracle names; the pre-registration did not say which name condition the clause refers to (applied to both).
3. N5k dish sample: 150 TUNE + 400 TEST (the PREREG said at most 400 per half); dish kcal / mass columns were swapped in the first committed extract (fixed, VLM runs unaffected). Selection by sorted id gave only 3-4 ingredient dishes in the first 150.
4. V5 in MF3D runs on the homogeneous branch only (composite items get no questions); N5k V5 uses only "which of A/B/C" questions about the top-uncertainty component, answers from the dish's own ingredient kcal/g; the "what's in it" and "fried / baked / raw" questions ran on MF3D only (answers from the true code's description and the E1 name channel).
5. Prompt wording 2 was not run; sensitivity (38 alias categories removed) was run for the lookup arms only.
6. Semantic embeddings: not installed (see above). Unit normalisation of kcal_per_g values (above).
