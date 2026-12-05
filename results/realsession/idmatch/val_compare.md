# Validation plates: registered matcher (R), geometry identity (G) and region identity (Z)

DEVELOPMENT data (results/frozen/val, 95 plate scenes, FROZEN1 = capture T2, generator sensor, ground truth known); nothing here is a test result. Amendment A5 of `docs/REAL_SESSION_PREREG.md`, point 9 (1). Error = 100 (V_item - V_g) / V_g of the item each identity assigns to a scored food. Z uses the click of the ground-truth rule (centroid of the true mask in the reference frame) and the saved label map of the reference frame; no volume or name enters it. Differences are paired by food, the intervals resample scenes (B = 10000, seed 20261203).

Clicks: 95 of 95 scenes annotated by the ground-truth rule; rank of the frame used (0 = the most overhead candidate): {0: 95}; not annotated: 0.

## Stage order: masks-first

Scenes left out of population A: {'predictions and scored foods not one-to-one': 5}.

**A. all one-to-one scenes (the replay's population)**: 90 scenes, 361 scored foods (80 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 361 of 361 | 9.38 | 3.74 | n/a | n/a | 9.38 | 3.74 |
| R registered matcher (hybrid) | 361 of 361 | 8.91 | 6.21 | -0.47 [-1.38, +0.80] | +2.47 [+0.51, +4.98] | 8.91 | 6.21 |
| Z region identity (ground-truth clicks) | 354 of 361 | 9.39 | 3.91 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.63 | 1.90 |
| G, restricted to the 354 foods that Z gives an item | 354 of 361 | 9.39 | 3.91 | | | | |
| ZF region identity + projection fallback (A5.2) | 361 of 361 | 9.38 | 3.74 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.38 | 3.74 |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 91 | 36 | 91 | 0 |
| Z against G | 7 | 2 | 0 | 7 |
| ZF against G | 0 | 0 | 0 | 0 |
| R against Z | 98 | 38 | 91 | 7 |

R against G by route: {'name': 23, 'competing leftovers by volume': 68}. Z minus R on the 354 foods both give an item: median abs +0.43 [-0.82, +1.39], mean signed -2.52 [-5.04, -0.55] points.
Z outcomes: matched 354, missing 7, ambiguous 0; merged items 0; extra items 7 (278.9 mL; by what G made of them: {"G's item of a food": 7}); Z against G on the foods G matched: {'same item': 354, 'Z missing': 7}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 361 foods 7 are missing under A5 (Z); the fallback assigns 7 by projection (the item is G's item for 7, another item for 0, G has no item for 0), 0 become ambiguous, 0 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 361, missing 0, ambiguous 0; merged items 0, extra items 0; ZF against G on the foods G matched: {'same item': 361}.
Descriptive, not a part of the rule: the projection alone on the 354 foods that have a mask claim: the same item as the mask in 341, another item in 0, no assignment in 13; the same item as G in 341, another item than G in 0.

**B. distinct food names (the replay's headline population)**: 62 scenes, 234 scored foods (56 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 234 of 234 | 8.99 | 4.24 | n/a | n/a | 8.99 | 4.24 |
| R registered matcher (hybrid) | 234 of 234 | 8.48 | 4.21 | -0.51 [-1.42, +0.00] | -0.03 [-0.14, +0.05] | 8.48 | 4.21 |
| Z region identity (ground-truth clicks) | 227 of 234 | 9.14 | 4.53 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.39 | 1.40 |
| G, restricted to the 227 foods that Z gives an item | 227 of 234 | 9.14 | 4.53 | | | | |
| ZF region identity + projection fallback (A5.2) | 234 of 234 | 8.99 | 4.24 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 8.99 | 4.24 |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 32 | 16 | 32 | 0 |
| Z against G | 7 | 2 | 0 | 7 |
| ZF against G | 0 | 0 | 0 | 0 |
| R against Z | 39 | 18 | 32 | 7 |

R against G by route: {'competing leftovers by volume': 31, 'name': 1}. Z minus R on the 227 foods both give an item: median abs +0.66 [+0.00, +1.45], mean signed +0.03 [-0.05, +0.14] points.
Z outcomes: matched 227, missing 7, ambiguous 0; merged items 0; extra items 7 (278.9 mL; by what G made of them: {"G's item of a food": 7}); Z against G on the foods G matched: {'same item': 227, 'Z missing': 7}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 234 foods 7 are missing under A5 (Z); the fallback assigns 7 by projection (the item is G's item for 7, another item for 0, G has no item for 0), 0 become ambiguous, 0 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 234, missing 0, ambiguous 0; merged items 0, extra items 0; ZF against G on the foods G matched: {'same item': 234}.
Descriptive, not a part of the rule: the projection alone on the 227 foods that have a mask claim: the same item as the mask in 216, another item in 0, no assignment in 11; the same item as G in 216, another item than G in 0.

**C. all scenes (Z only is meaningful here; R and G rows cover the scenes with a run)**: 95 scenes, 381 scored foods (85 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 381 of 381 | 9.97 | 0.85 | n/a | n/a | 9.97 | 0.85 |
| R registered matcher (hybrid) | 381 of 381 | 9.38 | 3.38 | -0.59 [-1.49, +0.73] | +2.53 [+0.62, +4.91] | 9.38 | 3.38 |
| Z region identity (ground-truth clicks) | 373 of 381 | 9.97 | 1.16 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 10.18 | -0.97 |
| G, restricted to the 373 foods that Z gives an item | 373 of 381 | 9.97 | 1.16 | | | | |
| ZF region identity + projection fallback (A5.2) | 380 of 381 | 9.93 | 1.04 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.97 | 0.78 |
| G, restricted to the 380 foods that ZF gives an item | 380 of 381 | 9.93 | 1.04 | | | | |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 98 | 39 | 98 | 0 |
| Z against G | 8 | 3 | 0 | 8 |
| ZF against G | 1 | 1 | 0 | 1 |
| R against Z | 106 | 42 | 98 | 8 |

R against G by route: {'name': 23, 'competing leftovers by volume': 75}. Z minus R on the 373 foods both give an item: median abs +0.59 [-0.74, +1.51], mean signed -2.59 [-5.02, -0.68] points.
Z outcomes: matched 373, missing 8, ambiguous 0; merged items 0; extra items 30 (372.7 mL; by what G made of them: {"G's item of a food": 8, 'extra': 22}); Z against G on the foods G matched: {'same item': 373, 'Z missing': 8}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 381 foods 8 are missing under A5 (Z); the fallback assigns 7 by projection (the item is G's item for 7, another item for 0, G has no item for 0), 0 become ambiguous, 1 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 380, missing 1, ambiguous 0; merged items 0, extra items 23; ZF against G on the foods G matched: {'same item': 380, 'ZF missing': 1}.
Descriptive, not a part of the rule: the projection alone on the 373 foods that have a mask claim: the same item as the mask in 359, another item in 0, no assignment in 14; the same item as G in 359, another item than G in 0.

**Items of non-positive volume (amendment A6): 2 item(s) in 2 scene(s).** Each takes no part in the volume pairing of the registered matcher (R, with the guard); `val_flagged.csv`.

| scene | in A / B | items in the run | item | name | volume mL | R (registered matcher) | G (geometry) | Z (region) | the registered matcher on the scene |
|---|---|---|---|---|---|---|---|---|---|
| s992223 | no / no | 11 | 4 | tomato slice | 0.0 | matched by name | G's item of a food | matched by region | scored |
| s992228 | no / no | 12 | 16 | dark chocolate candy with nuts | -0.09290117561361921 | extra | extra | extra | scored |

Descriptive check of the projection (A5.2; no click is used): of the 403 items with projected points, the median share of an item's points that fall on a label-map pixel with the item's own label is 0.71 (10th percentile 0.38, 90th 0.88, minimum 0.00; 344 items at 0.5 or above); median share on the background 0.05. Points hidden behind another item count against the item. `val_projection_check.csv`.

## Stage order: automatic

Scenes left out of population A: {'predictions and scored foods not one-to-one': 2}.

**A. all one-to-one scenes (the replay's population)**: 93 scenes, 374 scored foods (83 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 374 of 374 | 9.36 | 2.96 | n/a | n/a | 9.36 | 2.96 |
| R registered matcher (hybrid) | 374 of 374 | 9.19 | 5.32 | -0.17 [-1.03, +0.68] | +2.36 [+0.46, +4.72] | 9.19 | 5.32 |
| Z region identity (ground-truth clicks) | 366 of 374 | 9.37 | 3.10 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.67 | 0.90 |
| G, restricted to the 366 foods that Z gives an item | 366 of 374 | 9.37 | 3.10 | | | | |
| ZF region identity + projection fallback (A5.2) | 374 of 374 | 9.36 | 2.96 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.36 | 2.96 |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 88 | 35 | 88 | 0 |
| Z against G | 8 | 3 | 0 | 8 |
| ZF against G | 0 | 0 | 0 | 0 |
| R against Z | 95 | 37 | 87 | 8 |

R against G by route: {'competing leftovers by volume': 65, 'name': 23}. Z minus R on the 366 foods both give an item: median abs +0.15 [-0.75, +1.10], mean signed -2.42 [-4.83, -0.54] points.
Z outcomes: matched 366, missing 8, ambiguous 0; merged items 0; extra items 8 (317.3 mL; by what G made of them: {"G's item of a food": 8}); Z against G on the foods G matched: {'same item': 366, 'Z missing': 8}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 374 foods 8 are missing under A5 (Z); the fallback assigns 8 by projection (the item is G's item for 8, another item for 0, G has no item for 0), 0 become ambiguous, 0 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 374, missing 0, ambiguous 0; merged items 0, extra items 0; ZF against G on the foods G matched: {'same item': 374}.
Descriptive, not a part of the rule: the projection alone on the 366 foods that have a mask claim: the same item as the mask in 353, another item in 0, no assignment in 13; the same item as G in 353, another item than G in 0.

**B. distinct food names (the replay's headline population)**: 66 scenes, 251 scored foods (60 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 251 of 251 | 9.29 | 3.79 | n/a | n/a | 9.29 | 3.79 |
| R registered matcher (hybrid) | 251 of 251 | 8.74 | 3.72 | -0.55 [-1.07, +0.18] | -0.07 [-0.16, -0.01] | 8.74 | 3.72 |
| Z region identity (ground-truth clicks) | 243 of 251 | 9.36 | 4.03 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.62 | 0.71 |
| G, restricted to the 243 foods that Z gives an item | 243 of 251 | 9.36 | 4.03 | | | | |
| ZF region identity + projection fallback (A5.2) | 251 of 251 | 9.29 | 3.79 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 9.29 | 3.79 |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 26 | 13 | 26 | 0 |
| Z against G | 8 | 3 | 0 | 8 |
| ZF against G | 0 | 0 | 0 | 0 |
| R against Z | 33 | 15 | 25 | 8 |

R against G by route: {'competing leftovers by volume': 25, 'name': 1}. Z minus R on the 243 foods both give an item: median abs +0.77 [-0.18, +1.14], mean signed +0.06 [-0.01, +0.16] points.
Z outcomes: matched 243, missing 8, ambiguous 0; merged items 0; extra items 8 (317.3 mL; by what G made of them: {"G's item of a food": 8}); Z against G on the foods G matched: {'same item': 243, 'Z missing': 8}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 251 foods 8 are missing under A5 (Z); the fallback assigns 8 by projection (the item is G's item for 8, another item for 0, G has no item for 0), 0 become ambiguous, 0 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 251, missing 0, ambiguous 0; merged items 0, extra items 0; ZF against G on the foods G matched: {'same item': 251}.
Descriptive, not a part of the rule: the projection alone on the 243 foods that have a mask claim: the same item as the mask in 232, another item in 0, no assignment in 11; the same item as G in 232, another item than G in 0.

**C. all scenes (Z only is meaningful here; R and G rows cover the scenes with a run)**: 95 scenes, 381 scored foods (85 scenes with competing leftovers for the registered matcher).

| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |
|---|---|---|---|---|---|---|---|
| G geometry (published rows) | 381 of 381 | 9.62 | 2.63 | n/a | n/a | 9.62 | 2.63 |
| R registered matcher (hybrid) | 381 of 381 | 9.37 | 4.94 | -0.25 [-1.07, +0.64] | +2.31 [+0.45, +4.65] | 9.37 | 4.94 |
| Z region identity (ground-truth clicks) | 373 of 381 | 9.65 | 2.61 | +0.00 [+0.00, +0.00] | -0.14 [-0.45, +0.00] | 9.83 | 0.46 |
| G, restricted to the 373 foods that Z gives an item | 373 of 381 | 9.65 | 2.76 | | | | |
| ZF region identity + projection fallback (A5.2) | 381 of 381 | 9.62 | 2.49 | +0.00 [+0.00, +0.00] | -0.14 [-0.44, +0.00] | 9.62 | 2.49 |

| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |
|---|---|---|---|---|
| R against G | 92 | 37 | 92 | 0 |
| Z against G | 9 | 4 | 1 | 8 |
| ZF against G | 1 | 1 | 1 | 0 |
| R against Z | 100 | 39 | 92 | 8 |

R against G by route: {'competing leftovers by volume': 69, 'name': 23}. Z minus R on the 373 foods both give an item: median abs +0.18 [-0.73, +1.18], mean signed -2.51 [-4.88, -0.61] points.
Z outcomes: matched 373, missing 8, ambiguous 0; merged items 0; extra items 18 (331.6 mL; by what G made of them: {"G's item of a food": 9, 'extra': 9}); Z against G on the foods G matched: {'same item': 372, 'Z missing': 8, 'Z another item': 1}; scenes without a Z result: 0.

**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of 381 foods 8 are missing under A5 (Z); the fallback assigns 8 by projection (the item is G's item for 8, another item for 0, G has no item for 0), 0 become ambiguous, 0 stay missing. Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: 0. ZF outcomes: matched 381, missing 0, ambiguous 0; merged items 0, extra items 10; ZF against G on the foods G matched: {'same item': 380, 'ZF another item': 1}.
Descriptive, not a part of the rule: the projection alone on the 373 foods that have a mask claim: the same item as the mask in 359, another item in 0, no assignment in 14; the same item as G in 359, another item than G in 0.

**Items of non-positive volume (amendment A6): 3 item(s) in 1 scene(s).** Each takes no part in the volume pairing of the registered matcher (R, with the guard); `val_flagged.csv`.

| scene | in A / B | items in the run | item | name | volume mL | R (registered matcher) | G (geometry) | Z (region) | the registered matcher on the scene |
|---|---|---|---|---|---|---|---|---|---|
| s992241 | no / no | 13 | 13 | cookie | -0.4257144010067124 | extra | extra | extra | scored |
| s992241 | no / no | 13 | 12 | toast | -0.6655031828709392 | extra | extra | extra | scored |
| s992241 | no / no | 13 | 11 | toast | -1.2864359637181026 | extra | extra | extra | scored |

Descriptive check of the projection (A5.2; no click is used): of the 391 items with projected points, the median share of an item's points that fall on a label-map pixel with the item's own label is 0.71 (10th percentile 0.45, 90th 0.88, minimum 0.00; 346 items at 0.5 or above); median share on the background 0.05. Points hidden behind another item count against the item. `val_projection_check.csv`.

## Reproduction of the independent replay (item_matching_results.json)

| order / population | quantity | this code | replay | equal |
|---|---|---|---|---|
| masks-first / A_all_one_to_one | plates | 90 | 90 | yes |
| masks-first / A_all_one_to_one | items | 361 | 361 | yes |
| masks-first / A_all_one_to_one | plates_with_competing_leftovers | 80 | 80 | yes |
| masks-first / A_all_one_to_one | plates_with_changed_ids | 36 | 36 | yes |
| masks-first / A_all_one_to_one | changed_item_ids | 91 | 91 | yes |
| masks-first / A_all_one_to_one | changed_by_route_volume | 68 | 68 | yes |
| masks-first / A_all_one_to_one | changed_by_route_name | 23 | 23 | yes |
| masks-first / A_all_one_to_one | geometry_median_abs_pct | 9.3784 | 9.3784 | yes |
| masks-first / A_all_one_to_one | hybrid_median_abs_pct | 8.9066 | 8.9066 | yes |
| masks-first / A_all_one_to_one | geometry_mean_signed_pct | 3.7412 | 3.7412 | yes |
| masks-first / A_all_one_to_one | hybrid_mean_signed_pct | 6.2086 | 6.2086 | yes |
| masks-first / B_distinct | plates | 62 | 62 | yes |
| masks-first / B_distinct | items | 234 | 234 | yes |
| masks-first / B_distinct | plates_with_competing_leftovers | 56 | 56 | yes |
| masks-first / B_distinct | plates_with_changed_ids | 16 | 16 | yes |
| masks-first / B_distinct | changed_item_ids | 32 | 32 | yes |
| masks-first / B_distinct | changed_by_route_volume | 31 | 31 | yes |
| masks-first / B_distinct | changed_by_route_name | 1 | 1 | yes |
| masks-first / B_distinct | geometry_median_abs_pct | 8.9875 | 8.9875 | yes |
| masks-first / B_distinct | hybrid_median_abs_pct | 8.4799 | 8.4799 | yes |
| masks-first / B_distinct | geometry_mean_signed_pct | 4.2423 | 4.2423 | yes |
| masks-first / B_distinct | hybrid_mean_signed_pct | 4.2091 | 4.2091 | yes |
| automatic / A_all_one_to_one | plates | 93 | 93 | yes |
| automatic / A_all_one_to_one | items | 374 | 374 | yes |
| automatic / A_all_one_to_one | plates_with_competing_leftovers | 83 | 83 | yes |
| automatic / A_all_one_to_one | plates_with_changed_ids | 35 | 35 | yes |
| automatic / A_all_one_to_one | changed_item_ids | 88 | 88 | yes |
| automatic / A_all_one_to_one | changed_by_route_volume | 65 | 65 | yes |
| automatic / A_all_one_to_one | changed_by_route_name | 23 | 23 | yes |
| automatic / A_all_one_to_one | geometry_median_abs_pct | 9.3647 | 9.3647 | yes |
| automatic / A_all_one_to_one | hybrid_median_abs_pct | 9.1925 | 9.1925 | yes |
| automatic / A_all_one_to_one | geometry_mean_signed_pct | 2.9645 | 2.9645 | yes |
| automatic / A_all_one_to_one | hybrid_mean_signed_pct | 5.3221 | 5.3221 | yes |
| automatic / B_distinct | plates | 66 | 66 | yes |
| automatic / B_distinct | items | 251 | 251 | yes |
| automatic / B_distinct | plates_with_competing_leftovers | 60 | 60 | yes |
| automatic / B_distinct | plates_with_changed_ids | 13 | 13 | yes |
| automatic / B_distinct | changed_item_ids | 26 | 26 | yes |
| automatic / B_distinct | changed_by_route_volume | 25 | 25 | yes |
| automatic / B_distinct | changed_by_route_name | 1 | 1 | yes |
| automatic / B_distinct | geometry_median_abs_pct | 9.2852 | 9.2852 | yes |
| automatic / B_distinct | hybrid_median_abs_pct | 8.7374 | 8.7374 | yes |
| automatic / B_distinct | geometry_mean_signed_pct | 3.7929 | 3.7929 | yes |
| automatic / B_distinct | hybrid_mean_signed_pct | 3.7211 | 3.7211 | yes |

