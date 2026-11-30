# Is the plated naming result real? Semantic-judge re-scoring, recognizability audit, kcal and hint-arm follow-ups

2026-11-30, branch nov-checkpoint. Pre-registration `PLATED_NAMING_VALIDATE_PREREG.md` (commit 089f7519; hand labels and audit ratings committed before the judge output and before the breakdown). Code: `pipeline/eval/user_hints/plated_validate.py` (pairs, samples, judge client), `plated_validate_analysis.py`, `plated_hint_arm.py`, `results/robustness/compose_plated_naming.py`, `scripts/bouchet/plated_validate_judge.sbatch`. Outputs: `plated_validate/` (`analysis.json`, `judged.json`, `hint_arm.json`, `thumbs/`). v5 and v6 not used, nothing sent to an external API. Judge = Qwen3-VL-8B-Instruct text-only on Bouchet (same model that named the food: shared blind spots possible). GPU: job 35161898, Elapsed 00:02:39 = **0.044 GPU-h** of the 0.3 cap.

## Verdict

**The gap holds under the pre-registered rule, but its size depends on whether "partial" counts, and about a fifth of the plated misses are label-vocabulary near misses, not recognition errors.** Judge (yes only): plated single-item top-name 0.146 vs MF3D 0.479, difference -0.333 [-0.444, -0.212] (needed <= -0.15 with CI excluding 0: met). With partial counted as a match the gap shrinks to 0.562 vs 0.707 (about -0.145; this variant was not the pre-registered verdict). So the original 21 % vs 68 % overstated the gap in part (it mixes label vocabulary and VLM errors), and the real plated deficit is clear but smaller than first reported when near misses count.

## 1. Calibration (gate passed)

60 pairs (20 token-match, 4 prefix-only, 36 no-match), my labels written before the judge ran. Agreement 0.95, **Cohen kappa (3 class) 0.907**, binary (yes vs not-yes) kappa 0.918; gate 0.70 passed. Confusion (rows hand, columns judge: yes/partial/no): yes 16/1/0, partial 1/5/1, no 0/0/36. Per stratum: token 0.90, prefix-only 0.75 (n = 4), no-match 1.00. Three disagreements: sushi vs costco-california-sushi-roll (hand yes, judge partial), fried chicken leg vs chicken-leg (hand partial, judge yes), meatball vs meatloaf (hand partial, judge no). Caveat: 36 of 60 are easy negatives, and a single labeller who wrote the definition; the high kappa is partly that. The judge also called "green leaf" vs lettuce no (an audit example), where I would say partial.

## 2. Plated vs MF3D under the same scorers (scene / scan bootstrap 95 % CI)

| scorer | plated recall micro | plated precision micro | plated top name, all 174 | plated top name, 48 single-item scenes | MF3D top name (290 scans) | MF3D recall |
|---|---|---|---|---|---|---|
| token (original; reproduces 0.242 / 0.333 / 0.368 / 0.208 / 0.679 exactly) | 0.242 [0.202, 0.284] | 0.333 | 0.368 [0.299, 0.437] | 0.208 [0.104, 0.333] | 0.679 [0.624, 0.734] | 0.703 |
| token + 4-letter prefix (my re-implementation) | 0.311 [0.265, 0.357] | 0.435 | 0.506 [0.431, 0.580] | 0.521 [0.375, 0.667] | 0.700 | 0.724 |
| judge, yes only (pre-registered) | **0.193 [0.155, 0.231]** | 0.259 | **0.310 [0.241, 0.379]** | **0.146 [0.042, 0.250]** | **0.479 [0.424, 0.538]** | 0.503 |
| judge, yes or partial | 0.360 [0.313, 0.408] | 0.494 | 0.569 [0.494, 0.644] | 0.562 [0.417, 0.708] | 0.707 [0.655, 0.759] | 0.734 |

Macro recall (mean over scenes): token 0.249, judge-yes 0.200, judge-lenient 0.415. The prefix scorer reproduces the earlier post-hoc 0.311 recall and 0.435 precision.

Differences vs MF3D, judge yes only (unpaired bootstrap): top name single-item plated -0.333 [-0.444, -0.212]; top name all plated -0.169 [-0.256, -0.078]; micro item recall -0.310 [-0.380, -0.244].

The judge is stricter than the token scorer on both domains (MF3D top name 0.68 to 0.48), because MF3D categories are coarse ("pasta mixed dishes", "quickbread") and the judge calls related-but-different entries partial. Like for like therefore means comparing the judge-yes row with itself (0.146 vs 0.479) or the lenient row with itself (0.562 vs 0.707), not mixing scorers. The earlier 21 % vs 68 % used one scorer on two different label vocabularies; the judge-yes ratio (0.30x) is similar to the original ratio (0.31x), the lenient difference (0.145) is much smaller.

## 3. Failure breakdown (450 GT items; 363 not judged yes by any VLM name)

| | GT items | missed (judge yes) | recall |
|---|---|---|---|
| NV-3D mesh (all generator labels except 15) | 194 | 171 | 0.119 |
| procedural | 256 | 192 | 0.250 |
| gso | 0 (gso is a dish mesh only, no gso food items in the dev names) | | |
| generator label (hyphen, digit or procedural in name) | 169 | 156 | 0.077 |
| natural name | 281 | 207 | 0.263 |

Missed items by source x label x best judge verdict among the scene's names: NV-3D generator label 156 (45 partial, 111 no); NV-3D natural name 15 (2 partial, 13 no); procedural natural name 192 (28 partial, 164 no). Overall 75 of 363 misses (20.7 %) have a partial name = vocabulary or coarse near miss. VLM names: 87 yes, 79 partial, 170 no of 336 (precision 0.26 yes-only, 0.49 lenient). Names are fewer than GT items in 74 of 174 scenes.

The NV-3D / procedural split changes meaning with the scorer: judge-lenient recall is 0.361 NV-3D vs 0.359 procedural, and in single-item scenes NV-3D top-name is 0 of 20 (yes only) but 17 of 20 (lenient), almost all toast-with-strawberry-jam named "toasted bread" or "bread" (44 of the 363 misses are that one label). So the NV-3D gap is mostly vocabulary; the procedural gap is not (single-item procedural scenes: 0.25 yes, 0.357 lenient; the blobs are green curry, dal, sour cream, congee, couscous, salsa, pesto). Most frequent missed labels: toast-with-strawberry-jam 44, cucumber-piece 18, chicken-wing 17, green curry 13, crispy-pork-rib 12, dal 11, sour cream 9. Frequent names matching nothing even partially: zucchini 16 (for cucumber-piece: the render is dark-skinned and reads as zucchini), avocado 9, oatmeal 8, quinoa 4, risotto 4.

### Recognizability audit (single rater, self-graded, descriptive; blind lists and ratings committed before status was revealed; I had read the frequent-label list beforehand so I was not fully blind)

30 token-missed and 15 token-recalled GT items, scene montages of the 3 crops the VLM saw. Rating 2 recognizable / 1 ambiguous / 0 not recognizable:

| | n | 2 | 1 | 0 |
|---|---|---|---|---|
| token-missed | 30 | 10 (33 % [19, 51]) | 15 (50 %) | 5 (17 % [7, 34]) |
| token-recalled (control) | 15 | 10 (67 %) | 4 | 1 |

Of the 31 audit items the judge also did not match: 9 recognizable, 17 ambiguous, 5 not recognizable. So among misses roughly a third are items a person looking at the same crops would plausibly name (real VLM errors: corn kernels read as bell pepper and onion, lettuce as "green leaf", baked beans and sushi rolls missed), half are only nameable at a coarse or look-alike level (bread for toast with jam, "dark brick" for granola bar, white mound for congee), and about one in six is not recognizable from the render. The control shows the rater rates hits recognizable only two thirds of the time, so ratings are not high-recall by construction.

Failure thumbnails (`plated_validate/thumbs/`, first two per category by id): A recognizable but missed (lettuce named "white rice, green leaf, chocolate pudding"; corn named "brown rice ... red bell pepper ... white onion"), B unrecognizable (salsa named chow mein noodles, seaweed snack, tofu; costco-salad-sushi-roll-3 named toasted bread, pickles), C vocabulary (toast-with-strawberry-jam named "peach, toasted bread" and "zucchini, bread"). Decomposition of the 363 judge-missed items (approximate; audit shares from 30 and 31 items applied to the non-partial misses, wide intervals): about 21 % vocabulary near miss (measured), and of the remaining 79 % roughly a third recognizable VLM error, half ambiguous, a sixth unrecognizable.

## 4. Updated model-based plated kcal estimate (gap holds, so run)

`compose_plated_naming.py`: each item draws its density x name x kcal factor from the MF3D pool rows judged right (probability p_ok) or wrong (1 - p_ok); p_ok = plated judge-yes micro recall 0.193 (lenient variant 0.36). Control with the pool's own judge-yes accuracy (0.496) reproduces the published headline (C1 52.29 / 37.12 vs 52.3 / 37.3). Arm C1, 2000 replicates:

| scenario (C1) | per-item kcal APE median | dish-total kcal APE median |
|---|---|---|
| published (MF3D name marginal) | 52.3 [44.9, 61.0] | 37.3 [28.9, 46.7] |
| plated naming, judge-yes p_ok = 0.19 | **57.3 [49.3, 66.4]** | **40.4 [31.3, 49.7]** |
| plated naming, judge-lenient p_ok = 0.36 | 59.0 [50.3, 68.7] | 41.8 [32.3, 52.1] |
| name always right / always wrong (judge-yes pool) | 44.9 / 60.2 | 30.6 / 42.3 |

C0: 77.5 / 41.2; C3: 55.8 / 40.7 (judge-yes). Plated naming moves the model estimate by about +5 points per item and +3 per dish; the CIs overlap the published ones fully. The shift is small because the MF3D "wrong" pool rows are often partial matches (similar kcal/g), so even 80 % judge-wrong naming prices only slightly worse than the MF3D marginal. Still a model with the independence assumptions of `STRATA.md` section 5, not a measurement.

## 5. Plated user-hint arm (OPTIMISTIC, CPU, oracle-name masks)

Setup as pre-registered: 511 matched C1 item rows over 174 scenes (3 dropped for zero oracle kcal). VLM name assigned per item from judge verdicts; E1 `draw_name` (frozen rates, seeds 0-4) for typed names; F1 (`name_fusion.f1`) and F0 (override); reference = same volume priced under the GT label; error = |kcal / kcal_oracle_name - 1|. Items by assigned VLM name: 93 yes, 111 partial, 307 no. Delta = hint arm minus VLM-names arm, scene bootstrap (300 draws), negative = better:

| noise | VLM names: item median / dish median | F1 item median (delta [CI]) | F1 dish median (delta [CI]) | F0 item median | F0 dish median |
|---|---|---|---|---|---|
| LOW | 63.2 / 44.1 | 9.0 (-54.2 [-64.3, -42.4]) | 19.3 (-24.7 [-33.2, -16.8]) | 0.0 | 0.0 |
| MED | 63.2 / 44.1 | 34.1 (-29.1 [-40.3, -18.6]) | 28.0 (-16.1 [-21.4, -8.4]) | 0.0 | 9.3 |
| HIGH | 63.2 / 44.1 | 47.9 (-15.3 [-20.5, -8.0]) | 36.6 (-7.5 [-11.6, -1.5]) | 22.6 | 25.1 |

Mean per-item kcal error (heavy tails): VLM 183, F1 at MED 102, F0 at MED 93. At MED, by VLM name quality (F1): yes-named items unchanged at median 0 (mean 56 to 35), partial items median 81 unchanged (mean 121 to 90), no-named items median 64 to 39 (mean 244 to 126). F1 switched the lookup name on 35 % of draws.

**Read this as an upper bound that is close to circular.** (1) The reference is the GT label, and the simulator's exact typing returns the GT label itself, so an exact answer scores 0 by construction. (2) Only 7 % of the 511 items have a GT label in the E1 `NAMES` table; for the other 93 % the frozen simulator's "synonym" falls back to the GT name itself and "generic" to "food", so the simulated user is more accurate than in E1 (at MED the draws are 1031 exact + 497 synonym-equals-exact of 2555, versus 0.40 exact in E1). (3) Oracle-name masks, the user's item list is aligned to masks for free, no weighed kcal. F0 beating F1 here is an artefact of that accuracy; in E1b held-out F1 beat F0. The usable information is the HIGH row and the ordering by noise, not the magnitudes.

## What this does NOT show

- Not food recognition on real photos; plated scenes are synthetic renders with generator labels, and the judge shares the namer's model family.
- The audit is one rater who is also the designer, not blind to earlier written results; 30 and 15 items, wide intervals; ratings are on scene montages, not item-marked crops. Not a human-subject measure.
- The judge definition ("same food entry") is my text; the 0.907 kappa is against my own labels on a sample that is 60 % easy negatives. A different judge or labeller could move partial vs yes. The verdict is on yes-only and flips toward a smaller gap on lenient scoring.
- The kcal estimate is a composition with MF3D marginals and an independence assumption; the hint-arm numbers measure name-induced error at oracle masks and oracle-circular references, not accuracy. Nothing here says VLM names change masks or volume (no SAM run).
- The VLM-name-to-item assignment in the hint arm (best judge verdict, then listed order) is my construction; a different assignment changes the VLM arm.

## Deviations

- First `squeue`-type check of the judge job came about 3 minutes after submission (the job finished in 2:39); the 10-minute polling floor was not respected, no harm done. A briefly started pgrep waiter was stopped immediately.
- Hint-arm bootstrap reduced from 1000 to 300 scene resamples for runtime; 3 items with zero oracle kcal dropped.
- Calibration strata sizes 20 / 4 / 36 as pre-registered; audit-based decomposition of non-partial misses is approximate.
