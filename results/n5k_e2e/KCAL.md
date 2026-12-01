# N5k kcal/g and composition lever: decomposition and arms

2026-12-01, branch nov-checkpoint. Pre-registration `KCAL_PREREG.md` (committed, bd1df41b, before any arm was scored). Code `pipeline/eval/n5k_kcal.py` (`items`, `decomp`, `arms`). Raw: `kcal/tune_items.json` (per-item names, mass, L1 kcal/100 g for arms B0 and ON at floors S0 and S1), `kcal/tune_decomp.json`, `kcal/tune_arms.json`. TUNE only (100 dishes), CPU, stored SAM 3 label maps and depth, no GPU, no OpenAI, **TEST not touched**, nothing fit on N5k. "S0" below is the flat ring plane with the per-pixel volume code (the S1n control of SCATTER.md, 52.6 % vs B0 52.5 %); S1 is the local floor.

## Verdict

**The true-mass kcal error (30.6 % median on TUNE at S1) is not mainly a pricing problem we can fix by re-weighting items. About 11 points are a database floor, and most of the rest comes from segments that do not line up with ingredients. All three zero-shot arms fail the pre-registered rule, so nothing is adopted.** Best arm K1 (price unnamed fragments at the dish's own kcal/g): oracle-mass median 30.6 to 29.4 (gain 1.2, rule needs 2), end-to-end S1 median 42.3 to 39.7, mean 77.0 to 68.8, both inside the CIs. Shrinking toward a generic prior (K3) is worse. Even with true names, true ingredient masses and our lookup, the median is 11.1 %, so the database alone keeps the goal (< 10 %) out of reach until the lookup (or its values) changes.

## 1. Decomposition (TUNE, 100 dishes, S1 floor, B0 segments; kcal APE of true dish mass x kcal/g = APE of kcal/g)

All oracle rungs use GT and are diagnostics. ON = true N5k ingredient names as the SAM prompts and lookup names (stored `lab_ON`). Median APE and (mean), within 10 %:

| rung | what is made perfect | median (mean) | within 10 % |
|---|---|---|---|
| B0 | nothing | 30.6 (43.7) | 23 |
| B0, unnamed "food" fragments dropped from the kcal/g mean (= priced at the dish mean) | unnamed pricing | 27.5 (38.8) | 21 |
| ON | names (and the segments SAM draws for them) | 25.7 (45.5) | 22 |
| ON, each item at N5k's own kcal/g for that ingredient | + database for the named items | 17.8 (40.0) | 38 |
| O1: true masses of the ingredients that have an ON segment, our lookup | + allocation among segmented ingredients | 17.5 (34.9) | 36 |
| KA: all true ingredients and masses, our L1 lookup | + ingredients with no segment of their own | 11.1 (22.8) | 41 |
| truth | + database | 0 | 100 |

Log-ratio terms of the ladder (additive; median |log|, robust SD): naming + segment mix B0 to ON 0.15, 0.22; allocation + unnamed ON to O1 0.09, 0.13; ingredients without a segment O1 to KA 0.10, 0.15; database KA to truth 0.11, 0.14; total B0 to truth 0.31, 0.47. Order matters (rungs are not additive in medians); each row is also the standalone floor of its term (KA = database alone).

(a) **Database disagreement: the largest single term, 11.1 % alone** (10.6 % with L3 / L4 matching, 11.0 % with L0, so the matching level is not the lever). 791 ingredient rows: median |log(N5k kcal/g / ours)| 0.11 (agrees with the 10.5-12.6 % of `results/food_matching`), mass-weighted mean 0.31; 43 rows (5 %) have no match and take the generic 1.4. Mass-weighted bias: ours is higher than N5k's by 22 % (N5k lower). Largest offenders by mass x error: "fish" (N5k 0.90, ours 2.38 via "Fish, NFS"), "egg whites" (0.52 vs 1.55, matched "egg"), "chicken" (1.65 vs 2.24, matched "Chicken, meatless, NFS"), "squash" (0.21 vs 0.78, "Squash, winter, souffle"), "bok choy" (0.13 vs 1.4, no match), "corn on the cob" (1.06 vs 1.87, "Ham sandwich on white"). Several are lookup mistakes (a meatless chicken, a ham sandwich) rather than N5k-vs-USDA differences; fixing them is a table / matching job (`results/food_matching`) and was not done here (choosing fixes by looking at N5k names would be fitting on the benchmark). With the ON items repriced at N5k's own values the median goes 25.7 to 17.8: 8 points.
(b) **Allocation** (our per-item mass shares vs the true ingredient shares): total-variation distance between ON shares and true shares 0.40 median; unnamed fragments hold 12 % of B0 mass (20 % in ON). Allocation plus unnamed pricing is worth about 6 points on the ladder (25.7 to 17.5); the unnamed part alone about 3 (30.6 to 27.5 at B0; at ON it does not help, 25.7 to 28.0).
(c) **Naming**: B0 to ON 30.6 to 25.7 (5 points), confounded with the segments SAM draws for the true-name prompts. Consistent with `RESULTS.md` (ON does not help end to end).
(d) **Composite / missing segments**: the median dish has 78 % of its true mass in ingredients that have an ON segment named for them (median 7 true ingredients, 17-18 segments). Dishes with less than 70 % covered (46 of 100): B0 median 42.8 %; 70-90 % (14): 21.9 %; above 90 % (40): 16.5 %. Closing the gap from O1 to KA is worth about 6 points. Without GT masks I cannot separate "absorbed in a neighbouring composite segment" from "missed or too small"; the 150 px floor and generic prompt drop small ingredients (sauces, garnish, 2-5 g items) either way.
Spread: our dish kcal/g has a log SD of 0.84 against 0.72 for the truth, correlation of the logs 0.67; bias is small (median log ratio -0.04, ours lower).

So of the 30.6 points: about 11 are database, about 6 allocation / unnamed, about 6 ingredients without their own segment, about 5 naming (all order dependent). A pricing rule can act on the unnamed part only; the rest is segmentation and the table.

## 2. Arms (TUNE, B0 names and masks, item kcal/g from L1; dish kcal = predicted mass x kcalg arm; oracle-mass = GT mass x kcalg arm)

| arm | floor | e2e median | e2e mean | e2e within 10 % | oracle-mass median | oracle-mass mean | e2e paired mean vs K0 [95 % CI] | oracle-mass paired mean [CI] | oracle-mass median diff |
|---|---|---|---|---|---|---|---|---|---|
| K0 | S1 | 42.3 | 77.0 | 16 | 30.6 | 43.7 | | | |
| K1 unnamed at dish mean | S1 | 39.7 | 68.8 | 12 | 29.4 | 41.7 | -8.2 [-24.3, +2.3] | -2.0 [-8.3, +2.7] | -1.2 |
| K2 size-weighted (500 px) | S1 | 42.1 | 69.2 | 12 | 29.4 | 42.0 | -7.8 [-23.9, +2.8] | -1.7 [-8.0, +3.2] | -1.2 |
| K3 shrink 0.5 to 1.4 kcal/g | S1 | 47.2 | 84.0 | 12 | 34.1 | 50.8 | +7.0 [-6.1, +20.6] | +7.1 [-3.0, +16.5] | +3.4 |
| K0 | S0 | 52.6 | 82.7 | 15 | 31.4 | 44.9 | | | |
| K1 | S0 | 52.6 | 74.0 | 13 | 32.8 | 42.9 | -8.7 [-25.2, +2.5] | -2.0 [-8.5, +2.8] | +1.4 |
| K2 | S0 | 52.4 | 74.7 | 11 | 31.7 | 43.4 | -8.0 [-24.4, +3.4] | -1.5 [-8.0, +3.3] | +0.3 |
| K3 | S0 | 48.4 | 84.6 | 16 | 34.8 | 51.4 | +2.0 [-11.2, +15.2] | +6.5 [-3.9, +16.2] | +3.4 |

Sensitivity (labelled, not candidates; S1 oracle-mass median): K2 250 px 29.4, K2 1000 px 29.0, K3 weight 0.25 38.1 (worse, mean +24.7 [+9.5, +40.8]), K3 weight 0.75 30.4. All in `kcal/tune_arms.json`.

**Pick rule**: lowest S1 oracle-mass median is K1 (tied with K2 at 29.4); gain over K0 1.2 < 2 points, so **no arm adopted, no TEST look, `foodscan` defaults unchanged**. K1 is the only one that moves end-to-end numbers in the right direction (S1 median 42.3 to 39.7, mean 77.0 to 68.8, mass-weighted bias +12.5 to +7.9 %), always inside the CI, and K1 was effectively seen in the diagnostics before registration, so it is not independent evidence. K2's size weighting changes nothing beyond K1 (mass already scales with area). K3 fails because the prior (1.4 kcal/g) is above this rig's median true kcal/g (0.98); shrinking toward a value that is wrong for plated meals adds bias.

## 3. Distance to < 10 %

| | median dish kcal APE (TUNE) |
|---|---|
| goal | < 10 % |
| B0 | 52.5 |
| S1 (floor fix, no new arm) | 42.3 |
| **S1 + best kcal arm (K1), scored directly** | **39.7** (mean 68.8; not adopted by rule, CI includes 0) |
| true mass x K1 kcal/g (S1 segments) | 29.4 |
| true names + true masses through our lookup (database floor) | 11.1 |
| S1 mass error alone (true kcal/g) | 21.0 |

Combining S1 with the best kcal arm gives about 40 % on TUNE, nowhere near 10 %. Two floors each already exceed the goal on TUNE: the database (11 %) and the single-view mass (21 %); the composition error between them (segments that are not ingredients, 25-30 %) is the large one and no zero-shot re-pricing tried here touches it. On TEST (B0 true-mass floor 20.8 %, not 31 %) the same arms may look different, since TUNE is the harder subset.

## 4. What this does not show
- TUNE only, 100 dishes, one look at each arm; paired CIs on kcal differences are about +-10 to +-25 points. Effects under about 3 points are not detectable.
- The ladder is order dependent and mixes effects: ON also changes the segments (different prompts); "ingredients with no segment" cannot be split into absorbed versus missed without GT masks.
- "S0" is the flat-plane per-pixel code (S1n), not the original B0 grid volume; 52.6 vs 52.5 median.
- Database terms use N5k's own ingredient kcal, itself a table value, not calorimetry; the 11 % floor is disagreement between two tables, partly mapping errors on our side and partly N5k's cooked / recipe-specific entries.
- Zero-shot arms only. A fitted dish-level correction (e.g. a scale or a regression on N5k, or training a kcal/g head) would be allowed offline in other tracks but was not tried and is not claimed.
- Single overhead N5k frame, not the iPhone orbit.

## 5. What a TEST look needs (cluster, Duo login)
Nothing is pending on TEST for this stage because no arm was adopted. If K1 should still be looked at once (it is the only direction that helps end to end), it needs: `runs/test/seg` (stored SAM 3 label maps, 9.7 MB; B0, and ON if the decomposition is repeated) and the 507 TEST `depth_raw.png` (163 were copied before the denial), then `python -m eval.n5k_kcal items N5K DEPTH SEG test_ids.txt kcal/test_items.json` followed by `arms` on that file (TEST decomposition: `decomp` needs the ON labels). The S1 TEST look from `SCATTER.md` needs the same files, so both can run from one pull. Highest-value next steps are outside this stage: the lookup mistakes listed in (a) and the ingredients with no segment of their own.
