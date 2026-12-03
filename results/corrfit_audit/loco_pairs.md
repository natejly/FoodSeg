# corraudit B2: paired LOCO deltas (a minus b, pp; category-clustered bootstrap over 27 categories; negative = a better)

| a | b | a mean | b mean | d mean [CI] | P(a better) | d median [CI] | d macro [CI] |
|---|---|---|---|---|---|---|---|
| frozen_recipe_refit | small_gbm | 14.2 | 12.7 | +1.5 [-0.1, +3.4] | 0.04 | +2.6 [-0.2, +5.7] | +2.3 [+0.1, +4.3] |
| frozen_recipe_refit | bias_global | 14.2 | 15.3 | -1.1 [-3.1, +1.1] | 0.85 | +0.9 [-1.5, +4.2] | +0.5 [-1.1, +2.0] |
| small_gbm | bias_kind | 12.7 | 13.8 | -1.1 [-2.6, +0.4] | 0.93 | -0.8 [-2.6, +1.1] | -0.4 [-2.0, +1.2] |
| small_gbm | small_gbm_nometa | 12.7 | 14.1 | -1.4 [-2.4, -0.3] | 0.99 | -1.6 [-2.7, -0.1] | -1.8 [-2.9, -0.6] |
| small_gbm_nometa | bias_global | 14.1 | 15.3 | -1.2 [-2.2, -0.2] | 0.99 | -0.2 [-1.6, +1.4] | -0.0 [-1.9, +2.0] |
| refit_safe | frozen_recipe_refit | 13.8 | 14.2 | -0.4 [-2.7, +1.6] | 0.61 | -0.6 [-3.9, +2.2] | -1.2 [-2.6, +0.3] |
| refit_noname | frozen_recipe_refit | 12.8 | 14.2 | -1.4 [-3.2, +0.3] | 0.94 | -1.6 [-4.3, +0.5] | -2.2 [-3.5, -0.7] |
| refit_scalefree | frozen_recipe_refit | 12.8 | 14.2 | -1.4 [-2.6, -0.3] | 0.99 | -1.3 [-3.2, +0.1] | -1.3 [-2.9, +0.2] |
| refit_nomaskq | frozen_recipe_refit | 15.0 | 14.2 | +0.8 [+0.1, +1.4] | 0.01 | +0.9 [+0.1, +1.8] | +0.3 [-0.2, +0.9] |
| frozen_recipe_refit__perm_scene | frozen_recipe_refit | 13.5 | 14.2 | -0.7 [-2.3, +0.8] | 0.82 | -1.4 [-3.3, +0.7] | -0.1 [-1.7, +1.5] |
| small_gbm__perm_scene | small_gbm | 13.6 | 12.7 | +0.9 [-0.0, +1.9] | 0.03 | +1.5 [-0.2, +3.0] | +1.7 [+0.5, +2.9] |
| frozen_recipe_refit__perm_global | frozen_recipe_refit | 15.9 | 14.2 | +1.7 [-0.1, +3.4] | 0.03 | -0.1 [-3.0, +1.9] | +0.4 [-1.3, +2.3] |
| small_gbm__perm_global | small_gbm | 15.3 | 12.7 | +2.6 [+1.7, +3.3] | 0.00 | +1.9 [+0.5, +2.9] | +1.7 [-0.3, +3.6] |
| frozen_recipe_refit__perm_global | bias_global | 15.9 | 15.3 | +0.6 [+0.1, +1.1] | 0.00 | +0.8 [-0.0, +1.4] | +0.9 [+0.2, +1.6] |
| small_gbm__perm_global | bias_global | 15.3 | 15.3 | -0.0 [-0.5, +0.4] | 0.56 | +0.2 [-0.6, +0.9] | -0.1 [-0.4, +0.3] |
| frozen_recipe_refit__xshuffle | frozen_recipe_refit | 19.4 | 14.2 | +5.2 [+3.9, +6.5] | 0.00 | +3.4 [+1.9, +4.6] | +3.1 [+2.2, +3.9] |
| small_gbm__xshuffle | small_gbm | 15.9 | 12.7 | +3.2 [+2.6, +3.8] | 0.00 | +2.5 [+1.2, +3.6] | +2.5 [+2.0, +3.0] |

Negative-control arms are averaged over their seeds per item before the bootstrap.
