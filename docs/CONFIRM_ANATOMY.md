# Anatomy of the sealed CONFIRM result: exploratory, post hoc, not pre-registered

Status: 2026-12-04, a MAIN worker, after `docs/CONFIRM_RESULTS.md`. **Everything here is exploratory, post hoc, not pre-registered**: no new verdict, no re-labelling of a registered hypothesis (the published result is untouched). Plates only; committed rows only. Intervals: 95 % scene-clustered percentile bootstrap, B = 10 000, as the frozen scorer (reproduced to 1e-9 by `pipeline/tests/test_confirm_anatomy.py`). **Slices looked at: 411 cells with an interval in 17 tables, 12 slicing variables (size, convexity, family, recipe, mesh origin, old-pool mesh, family status, layout, stratum, items per plate, estimator path, pose refinement), no multiplicity adjustment, plus a few unlogged first looks: read every difference as a hypothesis.** Tables: `results/confirm_anatomy/`; regenerate: `python3 -I pipeline/tools/confirm_anatomy.py`. n.r. = not recorded; APE in %, differences in points.

## Conclusions (exploratory, post hoc, not pre-registered)

1. **The doubled error is mostly who the items are.** 53 % of sealed items are below 20 mL (validation 12 %, older dev 6 %), 78 % are concave (17 %, 50 %); convex items err alike in all three sets (BASE 10.6 / 10.3 / 10.2). At the validation set's size-by-convexity mix the sealed BASE / FROZEN-1 errors would be 15.5 / 11.4 (validation 10.9 / 9.6), 67 % / 83 % of the gap. Five thin families (27 % of items) carry 50 % of FROZEN-1's summed error and 60 % of its over-estimate; items below 20 mL, 73 % and 81 %.
2. **The gain is not an estimator switch.** 32 of 285 plates (11 %) change estimator between the captures; with the path held equal the gain is -5.0 [-6.5, -3.1] against -5.1, 91 % of it on plates that carve in both captures, on concave items below 80 mL.
3. **On both other sensor models that carve-carve gain is gone** (-0.9, -0.9 against -5.5); BASE's over-estimate shrinks (+21.3 to +16.6 / +14.2), FROZEN-1's less. The gate's noise estimates are not in the rows.
4. **SEG's calorie lead is a cancellation, within noise:** volume term +14.1 / +10.2 and kcal-per-mL term -5.7 / -7.3 (SEG / FROZEN-1); with exact kcal per mL FROZEN-1 would be 14.6, SEG 17.3. A global density factor from the development sets would worsen FROZEN-1 to 27.5 (23.3), as a what-if.
5. **Next:** a thin-item fix on the carve path, a median over repeat captures, a food-conditional kcal-per-mL calibration (section 5). The sealed set is now a development set.

## 1. Why about twice the development-set error (exploratory, post hoc, not pre-registered)

| exploratory, post hoc, not pre-registered | sealed (285 plates) | validation (95) | older dev (21) |
|---|---|---|---|
| items (per plate); true volume mL, median (p10-p90) | 1209 (4.2); 18.9 (4.3-111) | 381 (4.0); 34.6 (16.9-96) | 66 (3.1); 43.2 (22.5-95) |
| items below 20 mL; convex items | 53.4 %; 22.4 % | 12.1 %; 82.7 % | 6.1 %; 50.0 % |
| held-out ("fresh") family items; foods | 78.7 %; 33 | 0 %; 6 | n.r.; 25 |
| recipe v2; welded mesh; old-pool mesh; crowded plates | 50; 11; 6; 76 % | 48; 6; 23; 75 % | 0; n.r.; n.r.; n.r. |
| space carving BASE / FROZEN-1; refinement accepted | 83.5 / 77.2 %; 94.7 / 95.8 % | 83.2 / 75.8 %; 95.8 / 96.8 % | n.r. |
| median APE BASE / FROZEN-1 | 24.7 [22.6, 26.5] / 19.6 [17.8, 21.8] | 10.9 [9.9, 12.8] / 9.6 [8.3, 10.5] | 13.3 [9.8, 18.9] / 10.0 [6.3, 15.3] |
| convex items BASE / FROZEN-1 | 10.6 / 9.0 | 10.3 / 8.6 | 10.2 / 9.8 |
| concave items BASE / FROZEN-1 | 31.1 / 25.7 | 17.3 / 14.5 | 20.2 / 12.3 |
| sealed re-weighted to this set's size x convexity mix | - | 15.5 [13.0, 16.3] / 11.4 [8.5, 13.6] | 15.8 [14.0, 16.9] / 12.5 [10.9, 13.7] |

| sealed set, exploratory, post hoc, not pre-registered | items % | FROZEN-1 APE | FROZEN-1 signed | share of summed APE | share of summed signed |
|---|---|---|---|---|---|
| five thin families (322 items, no convex item) | 26.6 | 52.3 [42.7, 63.0] | +47.6 [+36.2, +59.7] | 50.1 % | 60.3 % |
| other 22 families (887 items) | 73.4 | 14.5 [13.2, 16.5] | +10.3 [+8.7, +12.4] | 49.9 % | 39.7 % |
| below 10 mL / 10-20 mL | 25.6 / 27.8 | 38.1 [32.5, 47.8] / 26.9 [22.8, 30.0] | +32.2 / +24.1 | 41.4 / 31.3 % | 43.7 / 37.3 % |
| 20-40 mL / 40-80 mL | 19.4 / 12.1 | 16.9 [13.7, 19.4] / 14.7 [12.4, 17.5] | +13.2 / +12.0 | 13.6 / 8.6 % | 13.4 / 4.3 % |
| 80 mL and above | 15.1 | 7.8 [6.5, 8.7] | +2.2 [-0.2, +4.4] | 5.1 % | 1.3 % |

Re-weighting the sealed items to the validation (older dev) mix closes 67 / 83 % (78 / 74 %) of the gap for BASE / FROZEN-1; the reverse (validation re-weighted to the sealed mix: 14.0 / 12.4) closes only 22 / 28 %, because 25.6 % of the sealed mix (items below 10 mL) has no validation counterpart and the validation set's concave items are easier (17.3 against 31.1): what remains is the kind of food. The five families (chosen on the sealed rows, so a description) have FROZEN-1 median errors of 151 (tortilla chips), 34 (asparagus), 129 (French fries), 29 (green beans) and 42 (bell pepper), and the error in mL grows only as volume^0.5 [0.4, 0.6], the signature of a fixed surface layer on thin items. Path share, refinement acceptance, layout, stratum and missed items (0.1 / 0 / 0 %) do not differ between the sets; spurious items do (BASE 0.46 / 0.24 / 0.29 per plate) but do not enter per-item error; the depth-noise estimate and mask quality are not in the sealed rows. Of the 10 % goal only items of 80 mL and above (7.8 [6.5, 8.7]) and convex items (9.0 [7.8, 10.5]) are at or under it today.

## 2. Where FROZEN-1's gain over BASE sits (exploratory, post hoc, not pre-registered; sealed, 285 plates)

| path BASE > FROZEN-1 | plates / items | BASE APE | FROZEN-1 APE | difference | share of summed gain |
|---|---|---|---|---|---|
| carve > carve | 213 / 892 | 25.9 | 20.4 | -5.5 [-7.4, -3.4] | 90.9 % |
| plane > plane | 40 / 174 | 15.7 | 15.4 | -0.3 [-2.8, +3.1] | -0.1 % |
| carve > plane | 25 / 107 | 28.2 | 17.5 | -10.6 [-18.6, -3.6] | 15.0 % |
| plane > carve | 7 / 36 | 22.1 | 35.3 | +13.1 [-18.4, +47.3] | -5.7 % |
| path held equal | 253 / 1066 | 24.4 | 19.4 | -5.0 [-6.5, -3.1] | 90.8 % |
| path changed | 32 / 143 | 28.1 | 21.4 | -6.7 [-15.5, +4.0] | 9.2 % |
| all plates | 285 / 1209 | 24.7 | 19.6 | -5.1 [-6.7, -3.2] | 100 % |

32 plates (11 %) move estimator, 25 from space carving to plane closing and 7 back; the gate follows the capture, not the segmentation (BASE and SEG, CAP and FROZEN-1 have identical paths plate by plate; with GT masks the equal-path gain is -5.0 [-6.7, -3.5] on 256 plates). The development-plate pattern, a gain that coincides with moving to the second estimator, is not reproduced: the 25 plates that move to plane closing gain most (-10.6), but all changers together carry 9 % of the sum. The gain sits on carve plates (signed error BASE +24.0, FROZEN-1 +17.9; plane closing +8.6, +5.1) and on small concave items: 10-20 mL -7.1 [-10.8, -3.5], below 10 mL -4.7 [-10.1, +2.9], 20-80 mL about -3.3, 80 mL and above -0.8 [-2.2, +0.9]; concave -5.4 [-7.7, -2.8], convex -1.6 [-2.9, +0.2]; the thin families improve by 10-23 (wide intervals), green beans not (+0.6).

## 3. Why the gain shrinks on the two calibrated sensor models (exploratory, post hoc, not pre-registered; 285 plates each)

| sensor model | carving BASE / F1 | signed BASE / F1 | gain all | gain, path equal | gain, carve > carve | plates changing path |
|---|---|---|---|---|---|---|
| iphone_v2 | 83.5 / 77.2 % | +21.3 / +15.2 | -5.1 [-6.7, -3.2] | -5.0 [-6.5, -3.1] | -5.5 [-7.4, -3.4] | 32 |
| lidar_v3b nominal | 79.3 / 71.9 % | +16.6 / +11.8 | -1.6 [-3.3, +0.6] | -0.7 [-2.8, +1.1] | -0.9 [-2.9, +1.9] | 31 |
| lidar_v3b high | 78.2 / 70.9 % | +14.2 / +13.9 | -0.5 [-2.7, +1.7] | -0.5 [-2.6, +2.0] | -0.9 [-3.1, +1.5] | 47 |

The noise estimates behind the gate are not in the rows, so only their consequences can be compared: fewer plates carve, and the gain on carve-carve plates, 91 % of the whole, is gone. BASE's over-estimate shrinks on both models (signed -4.7, -7.1) while FROZEN-1's APE worsens (+2.1 [-0.3, +4.4], +6.4 [+4.2, +8.9]; BASE -1.4 [-3.8, +0.9], +1.8 [-0.4, +4.6]); FROZEN-1's pose refinement is refused on 8.1 % and 16.5 % of plates (4.2 % on iphone_v2). The items that lose the gain are the concave ones (-5.4 on iphone_v2, -0.9 nominal, +0.1 high), the 10-20 mL ones (-7.1, -3.1, 0.0) and the carve-carve plates; convex and large items never had it.

## 4. Calories: why SEG (18.0) beats FROZEN-1 (23.3) per plate (exploratory, post hoc, not pre-registered; 98 plates)

| exploratory, post hoc, not pre-registered; medians over plates | SEG | FROZEN-1 |
|---|---|---|
| per-plate kcal APE (published) / signed | 18.0 [14.4, 27.7] / +6.7 [-3.9, +11.6] | 23.3 [20.7, 28.6] / -2.6 [-12.1, +7.6] |
| volume term V (kcal-weighted volume error) | +14.1 [+9.6, +19.5] | +10.2 [+6.9, +15.7] |
| kcal-per-mL term R (density x kcal per g x names) | -5.7 [-13.0, +0.6] | -7.3 [-14.8, -0.9] |
| APE if volume were exact (oracle) | 19.1 [15.4, 24.0] | 22.0 [17.7, 29.2] |
| APE if kcal per mL were exact (oracle) | 17.3 [11.4, 19.8] | 14.6 [9.7, 17.5] |
| WHAT-IF, not a result: one global density factor from the development sets (f = 1.288 / 1.274): APE / signed | 39.0 [31.3, 44.2] / +37.4 | 27.5 [22.1, 39.0] / +24.2 |

The terms add exactly to the scorer's signed error (checked to 1e-6, all arms, all three sets); the cross term is -2.9 / -1.8, missed and spurious items are 0 in the median (non-zero on 7 / 9 plates). The naming package acts on R only (SEG minus BASE: V +1.2 [0.0, +4.8], R +17.7 [+6.7, +30.9], APE -19.3 [-28.6, -4.4]); the capture changes V by -3.9 [-8.2, +0.5] and the APE by +5.4 [-3.0, +10.3] (FROZEN-1 minus SEG), both intervals include 0. Both arms over-estimate volume and under-estimate kcal per mL, SEG more on volume, so its net error is smaller; with exact kcal per mL the order flips, and with exact volume nothing improves, because 66 % of the true kcal sits in items of 80 mL and above, where the volume error is +3.9 (FROZEN-1) and +6.2 (SEG). Density and kcal per gram separate only on the development rows (they hold mass): FROZEN-1's density ratio is 0.777 on validation (0.975 for right names, 0.705 for wrong) and 0.831 on the 21 plates (1.020, 0.771), kcal per gram 0.953 and 1.000, so there the deficit is a density deficit conditional on the name. On the sealed rows the kcal-per-mL ratio is 0.84 for right and wrong names alike (0.836 [0.798, 0.917], 0.862), so a factor from elsewhere over-corrects (from right names only, f = 1.025, FROZEN-1 would be 24.6).

## 5. What follows (exploratory, post hoc, not pre-registered; proposals, none tested)

| exploratory, post hoc, not pre-registered: change | evidence above | test first on | look at |
|---|---|---|---|
| A. Thin-item fix on the carve path (thickness-aware margin, or plane closing, below about 20 mL) | carve-path signed error +32 (BASE +38) below 10 mL, +4 (+6) at 80 mL and above; -10 to -1 from 20 mL on plane closing (FROZEN-1); five thin families hold 60 % of the over-estimate | train development set (150 plates, 29 families, both captures and sensor variants) if its size table shows enough items below 20 mL (planned families are chunky); validation as no-harm check (9.6 must not rise) | signed and absolute error below 20 mL by path; items of 80 mL and above unchanged |
| B. Median over repeat captures (volumes and gate decision) | gate flips on 11 % of plates between the stock and low-ring captures, 6-13 % between sensor models; carve-carve gain -5.5, then -0.9 on both others; refinement refusals 4 to 17 % | repeat captures (92 validation plates, three T2 captures, rule pre-declared in `docs/VAL_REPEAT.md`) | between-capture spread against total error; median of three against one |
| C. Food-conditional kcal-per-mL calibration, together with A | a global factor worsens (23.3 to 27.5); kcal-per-mL ratio differs by set (0.84 / 0.88 / 0.94); right names have density ratio 0.98-1.02 on validation and dev; volume and density errors cancel | train development set, family-wise cross-validation; then validation kcal population (55 plates, five foods) | a 2 x 2 (A on / off, calibration on / off), signed and absolute per-plate error |

**What the sealed set can no longer be used for.** It was opened and this note read its rows: no threshold, margin, factor, family list or gate rule chosen after looking at it can be confirmed on it, and nothing fitted on it (the thin-family list included) can be tested on it again. It remains usable as a development or diagnostic set, declared as such, and as a fixed regression reference for FROZEN-1; the registered result stays as published. A confirmatory claim for a later configuration needs a new sealed set (new seeds, held-out families, both sensor models) with thin and small foods, which validation and the train development set barely hold; check the pool for unused thin families first.
