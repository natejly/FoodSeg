# Hedging over the VLM's sampled name candidates: NOT ADOPTED

2026-11-30. Pre-registration `HEDGE_PREREG.md` (committed before scoring; TUNE pick committed before TEST). Code `pipeline/foodscan/name_hedge.py` (pure hedge functions, self-check), `pipeline/eval/food_matching_hedge.py`; tables `hedge_tune.md`, `hedge_test.md` (+ `_all32` sensitivity), per-object rows `hedge_runs/*.json`. CPU only, no GPU. Candidates per object: 8 joint samples + 3 per-view answers + stored top-1 (12.1 on average); all 290 MF3D objects use stored `naming/signals_*` outputs, nothing was re-queried. Level L1; v5-v7 not used.

## Result

H0 reproduces the published L1 rows exactly (TEST kcal/100 g 12.4 / 23.9, density 15.3 / 23.7, top-1 29.9, e2e kcal 26.5 / 37.9, TUNE e2e kcal 30.3 / 61.7). **No hedge arm improves the end-to-end kcal error.** Pick on TUNE (fixed rule, no arm beat H0; H1/H3/H4 tied within 0.5, mean tie-break) = H4. TEST adoption: e2e kcal APE median +0.00 [-3.38, +2.35], mean +0.01 [-1.05, +1.11] vs H0. Rule requires one of them to improve with a CI excluding 0: **not met. Nothing in `SETTINGS` changes, no runtime code was touched, so no suites were rerun.**

Arm table (VLM names; median / mean / p90 where given; n = 132 scored TUNE, 147 TEST; density and end-to-end masses at the stored carved volume with the L1 kind rules; TEST is a reused held-out):

| split | arm | kcal/100 g | density APE | e2e mass APE | e2e kcal APE | FNDDS top-1 % | oracle-entry % |
|---|---|---|---|---|---|---|---|
| TUNE | H0 | 16.7 / 57.7 / 117.4 | 20.1 / 28.6 / 61.0 | 20.7 / 35.7 / 76.0 | 30.3 / 61.7 / 89.7 | 23.5 | 49.6 |
| TUNE | H1 median | 15.9 / 58.0 / 117.4 | 18.6 / 26.4 / 50.8 | 22.0 / 35.0 / 66.7 | 32.4 / 63.6 / 101.4 | 22.0 | 47.5 |
| TUNE | H2 geomean | 19.4 / 54.0 / 116.4 | 17.6 / 25.9 / 55.4 | 20.7 / 32.5 / 59.3 | 34.4 / 56.8 / 90.1 | 21.2 | 46.0 |
| TUNE | H3 mode (4 ties) | 15.5 / 57.6 / 117.4 | 19.3 / 27.1 / 55.4 | 22.0 / 35.9 / 75.8 | 32.2 / 63.9 / 101.4 | 23.5 | 48.9 |
| TUNE | H4 trimmed (pick) | 14.9 / 58.0 / 117.4 | 17.6 / 26.3 / 50.8 | 22.0 / 34.9 / 66.7 | 32.4 / 63.4 / 101.4 | 21.2 | 47.5 |
| TEST | H0 | 12.4 / 23.9 / 71.6 | 15.3 / 23.7 / 55.3 | 19.6 / 30.4 / 64.5 | 26.5 / 37.9 / 82.4 | 29.9 | 49.7 |
| TEST | H1 | 12.1 / 23.0 / 69.7 | 15.6 / 23.7 / 55.3 | 19.5 / 30.2 / 66.2 | 26.5 / 37.8 / 82.4 | 29.9 | 48.3 |
| TEST | H2 | 12.9 / 22.2 / 66.6 | 16.4 / 23.0 / 49.3 | 20.1 / 29.7 / 65.8 | 22.4 / 36.7 / 82.8 | 28.6 | 47.0 |
| TEST | H3 (3 ties) | 12.1 / 22.9 / 69.7 | 15.6 / 23.9 / 55.3 | 19.5 / 30.6 / 67.3 | 26.5 / 38.0 / 82.4 | 29.9 | 48.3 |
| TEST | H4 (pick) | 10.5 / 22.8 / 70.2 | 15.6 / 23.7 / 55.3 | 19.5 / 30.3 / 66.2 | 26.5 / 37.9 / 82.4 | 29.9 | 48.3 |

Oracle names (unaffected by hedging, reference): TEST kcal/100 g 2.4 / 13.4, density 12.9 / 20.3, top-1 40.8; TUNE 2.6 / 11.4, density 16.8 / 22.6, top-1 26.5.

Paired category-bootstrap difference vs H0, TEST (95 % CI, points; negative is better): e2e kcal median H1 +0.0 [-3.4, +2.4], H2 -4.1 [-8.2, +3.2], H3 +0.0 [-4.0, +2.6], H4 +0.0 [-3.4, +2.4]; e2e kcal mean H1 -0.0 [-1.1, +1.0], H2 -1.1 [-3.4, +1.2], H3 +0.2 [-0.7, +1.1], H4 +0.0 [-1.1, +1.1]; kcal/100 g mean H1 -1.0 [-2.4, +0.2], H4 -1.1 [-2.7, +0.2]; density median +0.4 [+0.0, +1.5] (H1, H3, H4), +1.2 [-0.5, +4.7] (H2). Every CI contains 0 except none excluding it in the improving direction; the only CI touching the edge is density median (worse, +0.0 lower bound).

What did move: the tails. TEST kcal/100 g mean 23.9 -> 22.2-23.0 and p90 71.6 -> 66.6-70.2; density p90 55.3 -> 49.3 (H2); mass/density means fall by 0-1 point on TUNE (density mean 28.6 -> 25.9-26.4; e2e mass mean TUNE H2 35.7 -> 32.5, CI [-5.6, -1.2], the only CI excluding 0 on TUNE, in the improving direction for the mass mean). These are small and not what the adoption rule asks for.

## Why hedging does little here

The stored top-1 name is already the modal candidate for 91 % of objects (137/151 TEST + TUNE combined: 0.907 over 290), and on 142 of 151 TEST objects the H1 end-to-end kcal error is within 0.5 points of H0. When the model is wrong it is mostly wrong consistently (all samples say "fried chicken" for breaded fish), so more samples do not give the right entry; when it is split between two near neighbours, the median lands on one of them. Hit rate on the oracle entry falls slightly under hedging (49.7 -> 47.0-48.3 on TEST, 49.6 -> 46.0-48.9 on TUNE), because a hedged value is built from several entries and often picks a neighbour.

## Examples (TEST, H1 vs H0 e2e kcal APE)

Helped: Burrito (candidates bread x2, sunflower seed, grilled chicken breast, mussel...) 72 -> 33; Taco (tortilla x8, grilled chicken breast x4) 41 -> 9; Crab cake (fried chicken nugget x4, hash brown x3, potato patty x2) 25 -> 9; Breaded fish (fried chicken breast x5, fried chicken x2, fried fish fillet) 17 -> 2 (lucky: the wrong-name entries average to something near the right kcal).
Hurt: Beef stew (beef x7, beef stew x5) 123 -> 160 (the top-1 "beef stew" was closer than the median of "beef" entries); Tuna salad (chicken curry x3, curried meat, stewed meat) 134 -> 166 (all candidates wrong); Pudding (yellow pudding, yellow custard, custard) 20 -> 45; Cottage cheese (farmer's cheese x5, cottage cheese x3) 37 -> 43.
Gains come from wrong-name error cancellation as often as from recovering the right entry.

## Sensitivity: all 32 samples (descriptive, `hedge_test_all32.md`)

Per-view samples added (about 36 candidates). TEST e2e kcal median H0 26.5 vs H1 24.8, H2 25.9, H3 22.8, H4 22.8; adoption test for H4: median -3.64 [-5.14, +1.42], mean -0.18 [-2.14, +1.67], not met either (TUNE pick for this set would have been H2, not tested). Density p90 55.3 -> 45-48, kcal/100 g mean 23.9 -> 22.1-23.5. More samples help the tails slightly; no arm clears the rule.

## What this does NOT show

- Not that hedging cannot help: the pre-registered rule needs a significant gain in the median or mean e2e kcal APE and none appears; the CIs (about +-3 points on the median) cannot exclude a gain of 2-4 points either (the all-32 H3/H4 median drop of 3.6 has an upper bound of +1.4).
- Not generalisation: TEST is a reused held-out (E1, E1b, MASS_BUDGET, naming studies, L0-L4, semantic arms), MF3D renders only, single items only, no plated scenes, no real photos, the kcal truth is the dataset's own FNDDS code (retrieval error, not measured calories).
- Not a costed deployment: it needs N sampled answers at runtime (8 joint samples about 8x the naming-call cost; the 3 per-view answers are free in the crop-vote path), and the production naming stage does not return samples today (no sampling option exists), so none was added since the result is null.
- H0's name (the stored crop-vote answer) and the candidates (this run's samples) come from two executions; the stored names are not reproducible in today's environment (`NAMING_RESULTS.md`, Amendment 1), so H0 is slightly advantaged or disadvantaged by that mismatch in an unknown direction. 91 % modal agreement suggests it is small.
- Geometric mean uses a floor of 1 (kcal/100 g, g) so zero-kcal candidates do not collapse it; ties in H3 fall back to H1 (3 TEST, 4 TUNE).
- Not a clarification-policy result: hedging uses no user input and is not compared to asking.
