# corraudit A: held-out reproduction (models the study already scored on held-out; nothing new fitted or selected)

## train_fit (rows fitted: 863, categories 21)

Reproduction of the stored mean per-item APE: none 24.68 (stored 24.68), bias_global 17.24 (stored 17.24), bias_kind 19.08 (stored 19.08), two_param 18.52 (stored 18.52), small_gbm 17.20 (stored 17.20), frozen_recipe_refit 9.74 (stored 9.74)

| model | signed mean | mean by scene | median by scene | mean by category | median by category | mean by fam | median by fam | macro mean by category |
|---|---|---|---|---|---|---|---|---|
| none | +21.5 | 24.7 [22.2, 27.3] | 20.7 [17.0, 24.5] | 24.7 [14.8, 31.9] | 20.7 [10.4, 30.8] | 24.7 [9.2, 32.6] | 20.7 [6.0, 31.5] | 18.5 [13.0, 23.7] |
| bias_global | +9.3 | 17.2 [15.4, 19.1] | 14.2 [12.0, 16.3] | 17.2 [11.8, 21.7] | 14.2 [9.6, 18.6] | 17.2 [9.9, 22.3] | 14.2 [8.6, 19.2] | 14.0 [10.9, 16.7] |
| bias_kind | +11.0 | 19.1 [17.1, 21.2] | 14.4 [12.2, 17.7] | 19.1 [11.6, 25.9] | 14.4 [8.8, 22.5] | 19.1 [9.8, 26.8] | 14.4 [8.6, 24.3] | 15.5 [11.6, 18.8] |
| two_param | +9.9 | 18.5 [16.6, 20.4] | 16.2 [13.8, 17.6] | 18.5 [13.6, 23.4] | 16.2 [12.7, 20.2] | 18.5 [13.6, 24.3] | 16.2 [12.8, 21.7] | 16.1 [13.2, 19.1] |
| small_gbm | +6.2 | 17.2 [15.9, 18.6] | 15.1 [13.4, 17.0] | 17.2 [9.9, 22.1] | 15.1 [8.2, 21.4] | 17.2 [8.6, 23.3] | 15.1 [7.4, 23.0] | 13.3 [10.3, 16.1] |
| frozen_recipe_refit | +3.3 | 9.7 [8.8, 10.7] | 8.2 [7.2, 9.2] | 9.7 [7.6, 11.6] | 8.2 [5.9, 10.9] | 9.7 [8.0, 11.7] | 8.2 [6.0, 11.0] | 10.5 [7.9, 13.3] |
| frozen_old | +9.2 | 20.3 [18.0, 22.6] | 16.4 [14.1, 18.9] | 20.3 [14.3, 25.3] | 16.4 [13.0, 23.5] | 20.3 [15.1, 26.4] | 16.4 [13.5, 24.5] | 16.2 [12.7, 19.9] |

Paired deltas (pp; model minus reference; [95 % CI]; cluster = category | family | scene):

| model | d mean vs none (cat) | d median vs none (cat) | d mean vs none (fam) | d mean vs bias_global (cat) | d mean vs bias_global (fam) | d median vs bias_global (cat) | d mean vs none (scene) | d macro vs none (cat) |
|---|---|---|---|---|---|---|---|---|
| bias_global | -7.4 [-10.4, -3.0] | -6.5 [-12.0, -0.6] | -7.4 [-10.2, +0.8] |  |  |  | -7.4 [-8.6, -6.3] | -4.5 [-8.3, -0.9] |
| bias_kind | -5.6 [-7.8, -2.4] | -6.3 [-8.7, -1.2] | -5.6 [-6.7, +0.7] | +1.8 [-0.9, +4.2] | +1.8 [-0.4, +4.4] | +0.3 [-2.1, +4.8] | -5.6 [-6.7, -4.5] | -3.0 [-6.6, +0.6] |
| two_param | -6.2 [-9.9, +0.1] | -4.5 [-11.1, +4.1] | -6.2 [-8.6, +7.4] | +1.3 [-0.9, +3.4] | +1.3 [-0.4, +6.7] | +2.0 [-0.8, +5.1] | -6.2 [-7.3, -5.1] | -2.4 [-8.8, +3.8] |
| small_gbm | -7.5 [-11.3, -3.2] | -5.6 [-10.9, -0.9] | -7.5 [-9.4, -0.4] | -0.0 [-3.5, +1.0] | -0.0 [-1.8, +1.0] | +1.0 [-3.7, +3.7] | -7.5 [-9.8, -5.3] | -5.2 [-10.0, -0.3] |
| frozen_recipe_refit | -14.9 [-20.9, -5.5] | -12.5 [-21.1, -2.2] | -14.9 [-21.4, +0.3] | -7.5 [-10.5, -2.2] | -7.5 [-11.1, -0.2] | -5.9 [-9.3, -0.9] | -14.9 [-17.5, -12.5] | -7.9 [-13.8, -2.4] |
| frozen_old | -4.4 [-8.2, +1.1] | -4.3 [-10.0, +3.8] | -4.4 [-6.6, +8.0] | +3.1 [+0.1, +5.0] | +3.1 [+1.2, +7.6] | +2.3 [-0.5, +6.6] | -4.4 [-6.5, -2.2] | -2.3 [-7.9, +3.7] |

Clusters: 125 scenes, 9 categories, 6 families, 11 meshes; B = 2000.

Per category (mean APE / mean signed error, %):

| category | n_items | n_scenes | none_mean | none_signed | bias_global_mean | bias_global_signed | small_gbm_mean | small_gbm_signed | frozen_recipe_refit_mean | frozen_recipe_refit_signed | frozen_old_mean | frozen_old_signed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gyoza | 134 | 107 | 34.6 | 33.7 | 23.4 | 20.3 | 24.6 | 24.0 | 11.2 | 7.8 | 27.4 | 23.1 |
| Chicken_Nugget | 105 | 82 | 18.0 | 11.6 | 13.0 | 0.5 | 14.2 | -11.3 | 7.2 | -1.7 | 15.6 | 4.1 |
| Chicken_tender | 25 | 25 | 27.9 | 26.6 | 16.9 | 14.0 | 9.8 | 2.1 | 10.5 | 7.6 | 19.4 | 10.6 |
| Quickbread | 22 | 22 | 6.3 | 1.9 | 9.3 | -8.3 | 9.6 | -9.4 | 11.3 | -11.3 | 14.8 | -14.8 |
| Peach | 17 | 17 | 7.4 | 3.8 | 8.2 | -6.6 | 5.7 | -5.1 | 4.3 | 0.8 | 21.2 | -21.2 |
| Chicken_wings | 16 | 16 | 30.7 | 30.0 | 19.8 | 17.0 | 15.9 | 15.0 | 14.3 | 13.0 | 9.2 | 3.2 |
| Avocado | 15 | 15 | 21.6 | 15.4 | 15.0 | 3.8 | 12.3 | 8.8 | 13.6 | 8.6 | 14.8 | -0.7 |
| Chicken_breast | 4 | 4 | 14.4 | 14.4 | 5.0 | 2.9 | 8.2 | -8.2 | 2.6 | -2.6 | 2.6 | 1.5 |
| Pork_Chop | 1 | 1 | 5.5 | -5.5 | 14.9 | -14.9 | 19.7 | -19.7 | 20.1 | -20.1 | 20.9 | -20.9 |

Share of the refit's pooled gain (pp of the pooled mean per-item APE contributed by each category): Gyoza +9.25 vs none / +4.83 vs bias_global (n 134), Chicken_Nugget +3.34 vs none / +1.79 vs bias_global (n 105), Chicken_tender +1.28 vs none / +0.48 vs bias_global (n 25), Chicken_wings +0.78 vs none / +0.26 vs bias_global (n 16), Avocado +0.36 vs none / +0.07 vs bias_global (n 15), Peach +0.16 vs none / +0.19 vs bias_global (n 17), Chicken_breast +0.14 vs none / +0.03 vs bias_global (n 4), Pork_Chop -0.04 vs none / -0.02 vs bias_global (n 1), Quickbread -0.32 vs none / -0.13 vs bias_global (n 22)

By kind:

| kind | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| piece | 134 | 107 | 34.6 | 33.4 | 23.4 | 21.4 | 24.6 | 25.0 | 11.2 | 9.2 |
| flat | 131 | 100 | 19.8 | 17.3 | 13.8 | 10.3 | 13.4 | 12.1 | 7.9 | 6.3 |
| bulky | 52 | 42 | 19.2 | 14.0 | 13.5 | 12.0 | 10.9 | 10.8 | 9.9 | 7.9 |
| elongated | 22 | 22 | 6.3 | 5.0 | 9.3 | 8.7 | 9.6 | 8.3 | 11.3 | 11.2 |

By dish:

| dish | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| plate | 202 | 64 | 26.3 | 22.7 | 18.2 | 15.0 | 16.8 | 13.8 | 9.3 | 8.4 |
| bowl | 137 | 61 | 22.2 | 18.2 | 15.9 | 12.4 | 17.8 | 16.1 | 10.4 | 8.0 |

By rm_kind:

| rm_kind | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| pieces | 156 | 115 | 30.6 | 28.1 | 21.4 | 17.0 | 22.5 | 21.6 | 11.2 | 9.4 |
| solid | 151 | 114 | 20.8 | 17.7 | 14.2 | 10.4 | 13.5 | 12.1 | 8.5 | 6.8 |
| single | 32 | 30 | 14.1 | 10.4 | 11.4 | 9.7 | 8.8 | 6.1 | 8.6 | 7.1 |

By recipe:

| recipe | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 223 | 82 | 23.9 | 20.3 | 16.9 | 14.0 | 16.7 | 14.1 | 9.2 | 8.0 |
| v2 | 116 | 43 | 26.3 | 22.2 | 18.0 | 14.7 | 18.1 | 17.6 | 10.8 | 8.5 |

## trainval_fit (rows fitted: 1246, categories 27)

Reproduction of the stored mean per-item APE: none 24.68 (stored 24.68), bias_global 17.72 (stored 17.72), bias_kind 19.36 (stored 19.36), two_param 18.41 (stored 18.41), small_gbm 17.96 (stored 17.96), frozen_recipe_refit 12.94 (stored 12.94)

| model | signed mean | mean by scene | median by scene | mean by category | median by category | mean by fam | median by fam | macro mean by category |
|---|---|---|---|---|---|---|---|---|
| none | +21.5 | 24.7 [22.2, 27.3] | 20.7 [17.0, 24.5] | 24.7 [14.8, 31.9] | 20.7 [10.4, 30.8] | 24.7 [9.2, 32.6] | 20.7 [6.0, 31.5] | 18.5 [13.0, 23.7] |
| bias_global | +10.4 | 17.7 [15.8, 19.7] | 14.1 [12.3, 16.6] | 17.7 [11.8, 22.5] | 14.1 [9.4, 19.5] | 17.7 [9.5, 23.1] | 14.1 [7.7, 20.4] | 14.1 [11.0, 17.0] |
| bias_kind | +10.8 | 19.4 [17.3, 21.4] | 14.9 [12.6, 17.0] | 19.4 [11.9, 26.0] | 14.9 [9.6, 23.1] | 19.4 [10.5, 26.6] | 14.9 [8.6, 24.2] | 17.1 [12.7, 21.0] |
| two_param | +10.4 | 18.4 [16.5, 20.4] | 15.8 [13.9, 17.3] | 18.4 [13.4, 23.3] | 15.8 [12.8, 20.4] | 18.4 [13.7, 24.3] | 15.8 [12.9, 21.4] | 15.3 [12.4, 18.2] |
| small_gbm | +10.7 | 18.0 [16.4, 19.6] | 14.0 [12.2, 17.4] | 18.0 [9.2, 26.0] | 14.0 [6.3, 27.7] | 18.0 [7.8, 27.3] | 14.0 [5.4, 28.6] | 14.0 [9.5, 18.3] |
| frozen_recipe_refit | +8.5 | 12.9 [11.9, 13.9] | 11.6 [10.1, 12.7] | 12.9 [9.5, 15.7] | 11.6 [7.7, 14.6] | 12.9 [9.5, 16.1] | 11.6 [7.7, 15.3] | 12.0 [9.6, 14.6] |
| frozen_old | +9.2 | 20.3 [18.0, 22.6] | 16.4 [14.1, 18.9] | 20.3 [14.3, 25.3] | 16.4 [13.0, 23.5] | 20.3 [15.1, 26.4] | 16.4 [13.5, 24.5] | 16.2 [12.7, 19.9] |

Paired deltas (pp; model minus reference; [95 % CI]; cluster = category | family | scene):

| model | d mean vs none (cat) | d median vs none (cat) | d mean vs none (fam) | d mean vs bias_global (cat) | d mean vs bias_global (fam) | d median vs bias_global (cat) | d mean vs none (scene) | d macro vs none (cat) |
|---|---|---|---|---|---|---|---|---|
| bias_global | -7.0 [-9.6, -3.0] | -6.6 [-11.1, -1.0] | -7.0 [-9.4, +0.4] |  |  |  | -7.0 [-8.0, -5.9] | -4.3 [-7.8, -1.0] |
| bias_kind | -5.3 [-7.7, -1.5] | -5.8 [-9.0, -0.2] | -5.3 [-6.4, +1.6] | +1.6 [-1.0, +4.1] | +1.6 [-0.0, +3.6] | +0.8 [-1.3, +4.2] | -5.3 [-6.6, -4.1] | -1.4 [-5.1, +2.3] |
| two_param | -6.3 [-9.5, -1.0] | -4.9 [-10.9, +3.2] | -6.3 [-8.5, +5.0] | +0.7 [-1.0, +2.2] | +0.7 [-0.5, +4.7] | +1.7 [-0.7, +4.3] | -6.3 [-7.3, -5.2] | -3.2 [-8.9, +2.3] |
| small_gbm | -6.7 [-10.1, -4.3] | -6.7 [-9.8, -0.7] | -6.7 [-8.9, -1.1] | +0.2 [-3.8, +3.6] | +0.2 [-3.0, +4.2] | -0.1 [-4.5, +8.7] | -6.7 [-8.8, -4.7] | -4.5 [-9.3, +0.1] |
| frozen_recipe_refit | -11.7 [-16.5, -3.9] | -9.1 [-16.4, -0.5] | -11.7 [-16.6, +1.8] | -4.8 [-7.0, -0.7] | -4.8 [-7.2, +1.5] | -2.5 [-5.4, +1.4] | -11.7 [-14.0, -9.6] | -6.5 [-11.9, -1.4] |
| frozen_old | -4.4 [-8.2, +1.1] | -4.3 [-10.0, +3.8] | -4.4 [-6.6, +8.0] | +2.6 [-0.4, +4.8] | +2.6 [+0.9, +7.8] | +2.3 [-0.8, +6.3] | -4.4 [-6.5, -2.2] | -2.3 [-7.9, +3.7] |

Clusters: 125 scenes, 9 categories, 6 families, 11 meshes; B = 2000.

Per category (mean APE / mean signed error, %):

| category | n_items | n_scenes | none_mean | none_signed | bias_global_mean | bias_global_signed | small_gbm_mean | small_gbm_signed | frozen_recipe_refit_mean | frozen_recipe_refit_signed | frozen_old_mean | frozen_old_signed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gyoza | 134 | 107 | 34.6 | 33.7 | 24.3 | 21.5 | 29.0 | 28.7 | 16.4 | 15.4 | 27.4 | 23.1 |
| Chicken_Nugget | 105 | 82 | 18.0 | 11.6 | 13.2 | 1.4 | 10.5 | -5.7 | 9.7 | 4.5 | 15.6 | 4.1 |
| Chicken_tender | 25 | 25 | 27.9 | 26.6 | 17.9 | 15.1 | 9.8 | 2.2 | 12.0 | 10.0 | 19.4 | 10.6 |
| Quickbread | 22 | 22 | 6.3 | 1.9 | 8.7 | -7.4 | 7.2 | -6.5 | 13.5 | -13.5 | 14.8 | -14.8 |
| Peach | 17 | 17 | 7.4 | 3.8 | 7.7 | -5.7 | 4.5 | -1.4 | 4.5 | 1.0 | 21.2 | -21.2 |
| Chicken_wings | 16 | 16 | 30.7 | 30.0 | 20.4 | 18.1 | 21.6 | 21.6 | 14.9 | 14.2 | 9.2 | 3.2 |
| Avocado | 15 | 15 | 21.6 | 15.4 | 15.5 | 4.8 | 15.9 | 12.6 | 14.9 | 12.0 | 14.8 | -0.7 |
| Chicken_breast | 4 | 4 | 14.4 | 14.4 | 5.6 | 3.9 | 3.9 | -1.0 | 4.0 | -4.0 | 2.6 | 1.5 |
| Pork_Chop | 1 | 1 | 5.5 | -5.5 | 14.1 | -14.1 | 23.8 | -23.8 | 17.9 | -17.9 | 20.9 | -20.9 |

Share of the refit's pooled gain (pp of the pooled mean per-item APE contributed by each category): Gyoza +7.21 vs none / +3.13 vs bias_global (n 134), Chicken_Nugget +2.55 vs none / +1.07 vs bias_global (n 105), Chicken_tender +1.17 vs none / +0.43 vs bias_global (n 25), Chicken_wings +0.75 vs none / +0.26 vs bias_global (n 16), Avocado +0.30 vs none / +0.03 vs bias_global (n 15), Peach +0.15 vs none / +0.16 vs bias_global (n 17), Chicken_breast +0.12 vs none / +0.02 vs bias_global (n 4), Pork_Chop -0.04 vs none / -0.01 vs bias_global (n 1), Quickbread -0.46 vs none / -0.31 vs bias_global (n 22)

By kind:

| kind | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| piece | 134 | 107 | 34.6 | 33.4 | 24.3 | 22.6 | 29.0 | 30.0 | 16.4 | 15.4 |
| flat | 131 | 100 | 19.8 | 17.3 | 14.1 | 11.3 | 10.5 | 9.0 | 10.2 | 8.5 |
| bulky | 52 | 42 | 19.2 | 14.0 | 13.7 | 12.1 | 13.0 | 8.4 | 10.6 | 8.3 |
| elongated | 22 | 22 | 6.3 | 5.0 | 8.7 | 7.8 | 7.2 | 5.8 | 13.5 | 13.4 |

By dish:

| dish | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| plate | 202 | 64 | 26.3 | 22.7 | 18.7 | 14.8 | 17.7 | 13.9 | 13.3 | 12.3 |
| bowl | 137 | 61 | 22.2 | 18.2 | 16.3 | 13.2 | 18.4 | 14.2 | 12.3 | 10.3 |

By rm_kind:

| rm_kind | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| pieces | 156 | 115 | 30.6 | 28.1 | 22.1 | 17.6 | 25.9 | 27.9 | 16.0 | 14.7 |
| solid | 151 | 114 | 20.8 | 17.7 | 14.6 | 11.4 | 11.5 | 9.5 | 10.6 | 8.6 |
| single | 32 | 30 | 14.1 | 10.4 | 11.3 | 8.9 | 9.8 | 6.3 | 9.3 | 6.2 |

By recipe:

| recipe | n_items | n_scenes | none_mean | none_median | bias_global_mean | bias_global_median | small_gbm_mean | small_gbm_median | frozen_recipe_refit_mean | frozen_recipe_refit_median |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 223 | 82 | 23.9 | 20.3 | 17.3 | 13.7 | 17.1 | 12.5 | 12.8 | 11.5 |
| v2 | 116 | 43 | 26.3 | 22.2 | 18.5 | 15.0 | 19.7 | 17.4 | 13.2 | 12.3 |

## Pre-declared rule re-applied to the stored VAL scores

* item_mape: selected **small_gbm**; scores none 14.84, bias_global 12.31, bias_kind 11.38, bias_dish 12.53, two_param 13.18, small_ridge 10.67, small_gbm 9.66, frozen_recipe_refit 10.96
* item_medape: selected **bias_kind**; scores none 11.32, bias_global 9.87, bias_kind 8.66, bias_dish 10.33, two_param 11.24, small_ridge 8.81, small_gbm 8.28, frozen_recipe_refit 10.33

Mean y by split and recipe: train_v1 -0.090, train_v2 -0.169, val_v1 -0.061, val_v2 -0.119, test_v1 -0.165, test_v2 -0.201

