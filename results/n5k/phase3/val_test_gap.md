# Why Nutrition5k test error (mean5 16.41) is far worse than val (11.2)

Post-hoc, read-only. Nothing retrained, re-selected or re-scored on test; Phase 3 numbers untouched.
Val = `phase1b/cnx80_log_s0+s1` (geo-mean ensemble, 275 val dishes; split reproduced exactly from split-seed 0, mean5 11.19 vs the logged 11.20). Test = `predictions_PRIMARY_ensemble_15.csv` (507 dishes). Metadata/splits rsynced from the cluster; analysis on the Mac (scratch script `/private/tmp/claude-501/n5k/an/a.py`). Error per dish = |err| / split mean of that target, so means of it equal the reported MAE %.

## Main conclusion

**Val is contaminated by capture-time siblings; test is not.** Nutrition5k dishes were scanned incrementally, so the same plate appears in several dish_ids a few seconds apart (dish_id = unix timestamp). The random 10 % val carve-out from `depth_train_ids` keeps its siblings in train; the official test split does not.

- Nearest train dish, by capture time: val median gap **36 s**, 82 % within 60 s, 97 % within 5 min. Test median **255 s**, 4 % within 60 s, 55 % within 5 min.
- Error by gap bin (mean5, % of split mean):

| nearest-train gap | n val | n test | val mean5 | test mean5 |
|---|---|---|---|---|
| < 60 s | 225 | 22 | 9.69 | 8.01 |
| 60 s - 10 min | 44 | 393 | 17.38 (+-3.3 boot SE) | 17.55 (+-1.1) |
| 10 min - 1 h | 5 | 66 | 25.99 | 15.14 |
| 1 h - 1 day | 1 | 26 | 3.2 | 9.43 |

- Within a gap bin val and test errors agree (<60 s: 9.7 vs 8.0; 60-600 s: 17.4 vs 17.6). Reweighting val to test's gap distribution: **mean5 17.4 (5 bins) / 17.9 (3 bins) vs test 16.41** (per-target 3-bin: mass 9.8, kcal 18.4, fat 27.0, carb 15.3, protein 19.2). Gap-reweighted val reaches test and slightly overshoots (only 50 val dishes carry weight, so +-3 noise). So **essentially the whole ~5-point gap (>=90 %) is sibling leakage**; the rest is noise.
- Ingredient-set sibling (train dish within 1 h whose ingredient set is a subset/superset): 95.6 % of val vs 65.7 % of test.
- Pre-existing: EXPERIMENTS.md already records the gap in earlier rounds (best val mass 7.35 % vs 9.45 % test; kcal 11.65 vs 13.61; "val dishes share incremental-capture siblings with train"). Phase 3 fat/carb/protein show it larger (carb 10.7 -> 19.4) because macros depend on composition, which a sibling gives away.

## Per hypothesis

**H1 Distribution / denominator.** Not the cause.

| | mass mean / med / std / skew | kcal mean | #ingr mean (med) | single-ingredient share |
|---|---|---|---|---|
| train (2755) | 218 / 179 / 163 / 2.85 | 255 | 7.36 (4) | 27 % |
| val | 211 / 178 / 156 / 1.16 | 242 | 7.09 (4) | 28 % |
| test | 199 / 161 / 152 / 1.33 | 255 | 7.06 (4) | 32 % |

Raw MAE (val -> test): mass 14.8 -> 18.9 g (x1.27), kcal 26.1 -> 32.8 (x1.26), fat 2.02 -> 2.64, carb 1.99 -> 3.82, protein 1.85 -> 3.44 g. The error rises in absolute terms too, so denominators explain at most ~1 point of mass (val mean 211 vs 199 is a 6 % effect). Cafe share: all depth dishes are cafe1 in both splits. (Train has a carb outlier of 845 g, absent from val and test; irrelevant here.)

**H2 Near-duplicate leakage (key).** By ingredient-set Jaccard to nearest train dish: val mean 0.89 (81 % >= 0.8, 48 % identical set) vs test 0.85 (68 % >= 0.8, 49 % identical). So the *ingredient* overlap is only mildly different; the *time-sibling* overlap (above) is the big difference. Error by Jaccard bin (val / test mean5): J<0.5 21.7 / 31.1; 0.5-0.8 16.7 / 23.7; >=0.8 9.8 / 12.8; identical set 7.1 / 9.8. Reweighting val to test's Jaccard distribution gives only 11.7, and a regression with is_test still leaves +4.2: Jaccard alone does not explain the gap, but the capture-time gap does (the same pooled regression: log10 gap coefficient -2.5, is_test +6.3, i.e. neither is clean; the binned comparison above is the more trustworthy read). Nearest 5-target-vector relative distance: median 0.073 for both; not discriminating.

**H3 Ingredient novelty.** Test has more rare-ingredient dishes: ingredient with <= 20 train occurrences 21 % of test vs 17 % of val (never-seen: 1.2 % vs 1.1 %). Their error is high (test 27.8 vs 13.3 rest; val 18.3 vs 9.7). Contributes roughly 0.5 point of the gap by composition (21 % vs 17 % at ~+14 points). Secondary.

**H4 Outliers.** Not dominant, same in both splits. Mean5 all / minus top 1 % / minus top 5 % of dishes: val 11.19 / 10.52 / 8.54; test 16.41 / 15.12 / 13.00. Top 5 % of dishes carry 27 % (val) / 25 % (test) of total error. The gap persists at every cut (median dish error 6.1 vs 9.8; p90 25.7 vs 39.3).

**H5 Input pipeline.** No evidence. Empty (mask_frac = 0): val 11 (4.0 %) vs test 13 (2.6 %); mask_frac < 2 %: 4.0 % vs 3.0 % (these tiny-food dishes have high relative error in both: 20.0 val, 30.4 test); plane-fallback dishes 4.7 % vs 5.5 % with test error 16.6 vs 16.4 for non-fallback (no effect). Source: `per_dish.jsonl` (geometry stage; the cache masks themselves were not re-inspected).

**H6 Selection optimism.** Negligible. cnx80_log_s0/s1: best-epoch mass+kcal val 8.84 / 9.38 vs last epoch 8.87 / 9.40 (0.02-0.03 point; curve is flat for the last 10 epochs, mean5 11.29 vs 11.34).

**H7 Literature.** NuNet (arXiv 2406.01938) reports test-only numbers in the repo docs (8.7 / 12.8 / 19.7 / 18.7 / 18.4, mean 15.65); no val number there. Our test fat/carb/protein (20-21 %) are in the same range as NuNet, which agrees with test being the honest, hard setting.

## Attribution of the ~5.2-point mean5 gap (16.41 - 11.19)

| factor | approx. points |
|---|---|
| capture-time sibling leakage (gap-reweighted val 17.4-17.9, +-3) | ~5+ (all of it, within noise) |
| ingredient novelty (more rare ingredients in test) | ~0.5, overlaps with the above |
| denominator / distribution (mass mean -6 %) | <= 0.5 |
| outliers, input pipeline, selection optimism | ~0 / ~0 / ~0.05 |

## Recommendations for a future val split

1. Group val by capture session: cluster `depth_train_ids` by timestamp (e.g. gaps > 10-15 min split groups; train-on-train nearest gap has median 31 s and 98 % within 5 min, test median 255 s) and use GroupKFold / whole-group hold-out. Check the val nearest-train gap distribution matches test's (median ~250 s, <5 % within 60 s) before registering.
2. Alternatively group by ingredient set plus time, so identical-recipe repeats on the same day also stay together.
3. Pre-register a leak diagnostic (share of val dishes with a train sibling within 60 s) next to the split seed; expect ~4 % on a faithful split vs 82 % now.
4. Val numbers are good for ranking only (rankings held across rounds); never quote absolute val MAE. A grouped val of ~275 dishes would also be noisier: use grouped k-fold if ranking differences below ~0.3 points matter.
