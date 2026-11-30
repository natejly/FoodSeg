# Learned density / mass estimator vs the L1 table (MetaFood3D, out-of-fold by category)

Pre-registration `PREREG.md` (commit debc7729, before any fit). Code `pipeline/eval/mass_model.py` (item level; `--posthoc` for the extra mean test), `pipeline/eval/mass_model_dish.py` (dish composition). Outputs: `item_results.json`, `oof_rows.csv` (every out-of-fold prediction, repeat 0), `dish_results.json`, `posthoc_mean.json`. CPU only, `OMP_NUM_THREADS=4`, about 8 min.

## Answer

**No. A learned density or mass model does not beat the table out of fold, and a median error below 10 % is not reachable per item or per dish under any name condition we can build.** The pre-registered primary endpoint (end-to-end mass at the pipeline volume, VLM names, ridge on the full feature set, 290 objects) went the wrong way: table 19.9 % median APE, learned 23.4 %, difference **+3.5 [-0.7, +7.7]**. Nothing passed the rule. **No `SETTINGS` switch was added** (the rule required the primary endpoint to pass), so there is no new code path, no new test, and the laptop suite was not re-run for this change (only new eval scripts were added).

What the learned models do change is the tail: the mean APE of mass falls a few points (post-hoc, below) while the median does not move. The between-category and within-category density spread is not predictable from the name, the table value, the kind or the stored shape.

## Setup (as pre-registered)

290 MF3D non-bowl objects, 101 categories, L1 matching. Target D = ln(w / sheet volume) (282 plausible objects, as the matching benchmark); target M = ln(w / stored F carved volume) (all 290). Both are residuals on the table (f = 0 is the table). Features: effective table density, kind and rule one-hots, hashed name bag of words (32), pipeline shape (ln volume, aspect, compactness, envelope / carved, solid / carved, hidden / carved), and for set B the VLM's own density guesses (V1 unanchored, V2 retrieval pick). Meshes are not stored locally, so surface / volume is NOT in the shape set. Models: ridge and gradient boosting, nested grouped CV (outer 10 folds over categories, inner 5; the grid includes a very large ridge penalty that reproduces the table). Conditions: oracle names, stored VLM crop-vote names, F1 (the simulated user types one name, rule F1, MED noise, 5 seeds, 1,450 rows). The model of a condition is trained and scored on that condition's names. Bootstrap = 5,000 resamples of categories, paired.

## Item level: density (D, target at the sheet volume) and mass (M, at the pipeline volume), median / mean APE %

Diff = median(arm) - median(table) [95 % category-bootstrap CI]; negative is better. Ridge = S4 (the shippable arm, primary); GBM = S4 gradient boosting; + VLM = S5 (adds the VLM's density guesses).

| names | target | n | table | ridge | diff | GBM | diff | GBM + VLM guess | diff |
|---|---|---|---|---|---|---|---|---|---|
| oracle | D | 282 | 14.2 / 21.2 | 15.8 / 22.1 | +1.5 [-0.4, +2.9] | 15.0 / 21.7 | +0.8 [-2.3, +3.6] | 13.6 / 22.1 | -0.6 [-3.1, +2.1] |
| VLM | D | 282 | 16.4 / 26.2 | 19.9 / 29.4 | +3.4 [-1.2, +9.0] | 18.6 / 28.9 | +2.2 [-2.5, +6.9] | 17.7 / 24.7 | +1.3 [-2.9, +4.6] |
| F1 | D | 1410 rows | 18.4 / 26.8 | 18.9 / 29.3 | +0.5 [-2.7, +4.8] | 17.2 / 26.3 | -1.2 [-4.9, +3.3] | not run | |
| oracle | M | 290 | 19.3 / 30.1 | 19.5 / 27.9 | +0.2 [-2.1, +3.8] | 18.2 / 25.9 | -1.1 [-4.2, +4.8] | 18.1 / 26.2 | -1.2 [-4.6, +3.6] |
| **VLM (primary)** | M | 290 | **19.9 / 33.0** | **23.4 / 32.0** | **+3.5 [-0.7, +7.7]** | 19.6 / 30.9 | -0.3 [-5.5, +4.3] | 19.7 / 30.6 | -0.2 [-4.3, +4.5] |
| F1 | M | 1450 rows | 21.2 / 34.3 | 23.5 / 33.3 | +2.2 [-2.2, +6.1] | 19.5 / 29.2 | -1.8 [-6.5, +2.5] | not run | |

Every CI contains 0. The only intervals that exclude 0 are three ridge ablations that are WORSE than the table (S0 intercept-only, D, VLM names: +5.1 [+1.1, +7.9]; S0, D, F1: +3.3 [+0.3, +6.5]; S3 shape-only, M, VLM names: +5.5 [+0.7, +10.0]). Table numbers reproduce the earlier budgets (oracle names at oracle volume 14.2 vs MASS_BUDGET 14.2-15.9 depending on half; VLM names M 19.9 vs the E1 H0 19.6 TEST / 20.7 TUNE).

Stability: the primary ridge arm over three category shuffles gives median APE 19.5 / 17.3 / 17.2 (oracle M), 23.4 / 24.0 / 21.0 (VLM M), 23.5 / 22.8 / 20.6 (F1 M) against a table of 19.3 / 19.9 / 21.2: the ridge is sometimes slightly better than the table, sometimes worse, the spread across shuffles (3 to 4 points) is as big as any difference. GBM D / VLM: 18.6 / 18.7 / 19.2 vs table 16.4. Inner CV picks GBM over ridge in 8-10 of 10 outer folds (so best-of = GBM), ridge alphas 10-1000 (large).

kcal (mass x FNDDS kcal/g at L1; FLAGGED partly circular: the sheet kcal is the dataset's own weight x FNDDS value, so most of the kcal error is the mass error, plus the name's food-entry error). Median / mean APE %, learned minus table:

| names | target | table | ridge (diff of medians) | GBM (diff) |
|---|---|---|---|---|
| oracle | D (oracle volume) | 18.9 / 26.8 | 18.8 / 27.2 (-0.1 [-1.6, +2.3]) | 19.1 / 26.1 (+0.2 [-3.7, +3.2]) |
| VLM | D | 27.5 / 43.5 | 30.6 / 48.8 (+3.1 [-2.7, +9.5]) | 26.4 / 45.6 (-1.1 [-6.6, +5.1]) |
| F1 | D | 24.4 / 42.5 | 26.3 / 47.1 (+1.8 [-1.7, +7.4]) | 23.4 / 43.9 (-1.0 [-4.2, +3.1]) |
| oracle | M (pipeline volume) | 23.5 / 35.1 | 23.7 / 32.6 (+0.3 [-3.0, +2.9]) | 20.7 / 30.2 (-2.8 [-7.0, +0.5]) |
| VLM | M | 28.9 / 49.3 | 33.0 / 49.5 (+4.2 [-0.0, +9.0]) | 30.5 / 48.3 (+1.6 [-3.4, +6.3]) |
| F1 | M | 27.5 / 48.5 | 29.3 / 48.7 (+1.9 [-2.7, +5.5]) | 27.0 / 46.6 (-0.5 [-4.6, +3.8]) |

## Sensitivity (no decision attached)

- 35 alias-shaped categories removed from scoring (trained on all), primary ridge arm, median diff: oracle M +1.9 [-2.4, +5.3], VLM M +3.5 [-1.4, +9.9], F1 M +2.6 [-3.2, +8.3]; D: +1.2 / +3.3 / -0.4. Same conclusion; the table itself improves on the non-alias-shaped categories (VLM M 17.9, oracle D 13.5) because the alias tables were shaped on the others.
- Removed from training too: ridge D VLM +1.8 [-4.0, +8.3], M VLM +3.1 [-1.6, +9.9]. Same.
- Leave-one-category-out for the ridge: D oracle +1.1 [-0.8, +2.5], D VLM +3.8 [-0.7, +9.8], M VLM +2.9 [-1.4, +7.3]. Same.
- Plausible-GT subset for M (n = 282): ridge +0.3 [-2.3, +4.1] (oracle), +3.7 [-0.8, +7.7] (VLM), +1.9 [-2.4, +6.1] (F1).
- Ablations (ridge, median APE, M, VLM): S0 intercept only 19.6, S1 +kind 22.0, S2 +name words 22.2, S3 +shape 25.5, S4 all 23.4, S5 +VLM guesses 20.9. Adding features made the median worse, not better; the VLM's own guess (V1, unanchored; V2 mostly copies the table) helps only in D with GBM and oracle names (13.6 vs 14.2, n.s.).
- **Post-hoc, not pre-registered:** mean APE of mass M, paired category bootstrap (`posthoc_mean.json`): oracle ridge -2.1 [-3.9, -0.5], GBM -4.2 [-7.6, -1.1]; VLM ridge -1.0 [-4.1, +2.1], GBM -2.0 [-6.2, +2.3]; F1 ridge -1.0 [-4.0, +2.1], GBM -5.1 [-9.5, -0.8]. So the learned model trims the heavy tail of the table error in M (the correction is mostly a global shrink: S0 intercept-only already moves oracle M median 19.3 -> 17.5), with no median gain. Density D means: oracle ridge +0.9 [+0.2, +1.6] (worse), others n.s. Four of twelve post-hoc CIs exclude 0 (three better, the oracle D ridge worse); treat as a hypothesis, not a finding.

## Floors (the part that answers < 10 %)

Density of an object predicted from its OTHER category members' mean (perfect name, perfect volume, 2 peers per object): **10.0 % median APE** (VLM and oracle share this row because it uses no names). The in-sample category mean (it contains the object itself, so it leaks) is 6.5 %. The table at the same oracles is 14.2 %, and no learned arm got below 13.6 %. So even a perfect per-category entry reaches about 10 % at best on single items, and the learned models do not close any of the 4-point gap between the table and that floor out of fold, because the gap is the within-category spread of real foods (MASS_BUDGET: pooled sd of ln density 0.31).

## Dish level (model-based composition, NOT a measurement)

`compose.py` construction (STRATA.md s.5): each plated item gets its volume ratio (estimate / GT) times a density-name-kcal factor F drawn independently from the MF3D pool; here F comes from this study's out-of-fold D rows at the true volume (plausible objects, 282 / 1,410 rows) under (a) the table and (b) the learned model (ridge; GBM in `dish_results.json`), per name condition; true mass and kcal per mL are drawn jointly with F. 2,000 replicates resampling scenes and the pool. Independence of volume error and F is assumed (it overstated the error by about 3 points on single items in STRATA.md).

Volume sources: (1) dev C1 (174 scenes, 552 items, includes missed items as 100 %); (2) `run_meal` on the fresh held-out 89 scenes (245 matched items, no missed items, so optimistic); (3) the same scenes with the learned volume correction (`v_learned`). The "C1 + learned correction" volume errors on the dev scenes do not exist in `results/plated_volume/` (the correction was scored on the fresh set only), so (3) is the stand-in and is a different scene set from (1); all scenes are synthetic with oracle-name prompts.

Dish-total median APE % [95 % CI], mass / kcal, table vs ridge (headline rows). Ridge minus table CIs all straddle 0 (e.g. VLM names, C1: mass -0.9 [-6.4, +4.5], kcal -0.4 [-7.2, +6.5]).

| volume source | names | dish mass, table | dish mass, ridge | dish kcal, table | dish kcal, ridge |
|---|---|---|---|---|---|
| C1 dev | oracle | 22.7 [18.0, 28.3] | 22.4 [17.6, 27.9] | 27.8 [21.9, 34.7] | 27.5 [21.4, 34.1] |
| C1 dev | VLM | 25.7 [19.8, 32.2] | 24.6 [19.4, 30.9] | 34.5 [27.0, 42.6] | 34.0 [26.5, 42.3] |
| C1 dev | F1 | 25.7 [20.0, 31.9] | 24.4 [19.2, 30.1] | 32.0 [25.1, 39.8] | 31.5 [24.6, 39.4] |
| run_meal fresh | VLM | 24.6 [16.7, 34.6] | 24.4 [16.8, 33.3] | 33.0 [23.0, 45.6] | 33.5 [22.7, 46.0] |
| run_meal + learned vol. | oracle | 18.4 [12.2, 25.4] | 18.3 [12.3, 25.2] | 22.8 [15.9, 31.3] | 22.4 [15.4, 31.3] |
| run_meal + learned vol. | VLM | 21.5 [14.5, 30.2] | 21.6 [14.5, 30.2] | 29.8 [20.6, 40.7] | 30.5 [21.3, 42.4] |
| run_meal + learned vol. | F1 | 21.9 [14.5, 30.2] | 21.4 [14.5, 29.7] | 27.4 [19.2, 37.6] | 27.8 [19.3, 38.4] |

Stages made perfect (table density; dish mass / kcal): C1, volume perfect: oracle names 11.1 / 16.4, VLM 14.1 / 24.4, F1 14.5 / 21.2. Density perfect (VLM-name scenes, F = 1): C1 17.1 / 18.2; fresh run_meal 12.1 / 13.6; fresh + learned volume correction **10.0 / 10.2**. GBM is 0.5-1.5 points lower than ridge in several rows but never with a CI excluding 0 (C1 VLM kcal 32.8 [25.6, 40.9] vs table 34.5).

Reading: replacing the table by a learned density changes the dish error by about 1 point, inside the noise. Dish totals get below 20 % only with oracle names and the learned volume correction (18.4 % mass), and reach the 10 % line only when density is made PERFECT as well (10.0 % mass, 10.2 % kcal, a floor of the model, not an estimate).

## Is < 10 % median reachable?

| level | condition | measured | reachable? |
|---|---|---|---|
| item, mass | oracle names, oracle volume (table / best learned) | 14.2 / 13.6 | no; the peer-mean floor is 10.0 |
| item, mass | oracle names, pipeline volume | 19.3 / 18.2 | no |
| item, mass | VLM names, pipeline volume (deployed) | 19.9 / 19.6 | no |
| item, mass | F1 (user types the name once) | 21.2 / 19.5 | no (typed names are worse than the VLM's at D: 18.4 vs 16.4) |
| item, kcal | oracle / VLM / F1, pipeline volume | 23.5 / 28.9 / 27.5 (table), best learned 20.7 / 29.5 / 27.0 | no; kcal given the oracle mass is 2.6 % (nutrient floor), so it is all mass |
| dish, mass | oracle names, C1 volumes | 22.7 (learned 22.0-22.4) | no |
| dish, mass | VLM / F1 names, C1 volumes | 25.7 / 25.7 | no |
| dish, mass | oracle names + learned volume correction (fresh) | 18.4 | no |
| dish, kcal | any, C1 or fresh | 22.4-34.5 | no |
| dish | perfect density + learned volume correction | 10.0 mass / 10.2 kcal | at the line only with a perfect density stage |

Measured floor: about 14 % per item with a perfect name and perfect volume (13.6-14.2 at best, 10.0 for a peer-mean entry); about 19-20 % per item and 18-26 % per dish mass (oracle names to F1) in the deployed chain. Dish totals benefit from averaging across items, so they sit below the item errors, but the density error does not average out enough.

## Deviations and limits

1. The first full pass was run with `--quick` (one repeat of everything) to measure time, then the unchanged code ran in full (three repeats of the primary arms; GBM F1 one repeat). The repeat-0 predictions are byte-identical (`oof_rows.csv`); no choice was made after seeing a number.
2. S0 is intercept-only (no `x_tab` covariate; PREREG says every set includes `x_tab`, which holds for S1-S5). Set B enters as (ln guess - `x_tab`) with a missing flag, not the raw ln guess.
3. The mean-APE test and the dish GBM rows are post-hoc; the dish composition inherits all `compose.py` assumptions (independence, synthetic scenes, oracle-name prompts, volume and density never observed together).
4. F1 rows are five simulated name draws per object (assumed noise rates, not measured users); every CI bootstraps categories. Set B (VLM guesses) was not run for F1: the VLM never saw the typed names.
5. Dish "density perfect" and "volume perfect" are model floors by construction.
6. One dataset (single foods), 101 categories, 2-3 objects per category: peer-based floors and the learned spread are noisy; the table itself was shaped on 35 of these categories (alias tables), which flatters the table, not the learned model (the sensitivity runs show the same direction).
7. No switch was added, so no confirmation set was spent. If a switch is wanted later, the GBM arm (not ridge) is the only one that moved the median in the right direction (M: -0.3 / -1.1 / -1.8 for VLM / oracle / F1, all CI-straddling) and would need a pickled model.
