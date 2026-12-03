# corraudit D: train on GT-mask features, deploy on SAM-mask features (old sam3_lora scenes; proxy, not nightgen)

SAM-arm scored rows 514 (174 scenes), GT-arm training pool 544 rows; scene-grouped 5-fold; scene-clustered bootstrap B = 2000.

| arm (scored on SAM-mask rows of held-out scenes) | mean [CI] | median [CI] | d mean vs none | d median vs none |
|---|---|---|---|---|
| none | 52.6 [43.6, 63.4] | 27.1 [23.9, 30.9] |  |  |
| bias_global__trainGT | 56.2 [46.3, 67.6] | 26.9 [24.7, 30.7] | +3.6 [+2.5, +4.7] | -0.2 [-2.6, +2.1] |
| bias_global__trainSAM | 56.7 [46.7, 68.2] | 27.1 [24.5, 30.9] | +4.1 [+2.9, +5.3] | -0.1 [-2.8, +2.5] |
| small_gbm__trainGT | 50.6 [42.2, 60.3] | 26.9 [24.6, 31.0] | -2.0 [-5.6, +1.6] | -0.3 [-3.4, +2.9] |
| small_gbm__trainSAM | 51.1 [42.7, 61.0] | 27.0 [23.4, 30.8] | -1.5 [-6.3, +3.8] | -0.1 [-3.3, +2.7] |
| frozen_recipe_refit__trainGT | 41.5 [34.6, 49.5] | 22.1 [19.5, 26.2] | -11.1 [-17.2, -5.2] | -5.1 [-8.8, -1.0] |
| frozen_recipe_refit__trainSAM | 39.2 [32.3, 47.6] | 21.3 [18.3, 24.4] | -13.4 [-20.2, -6.9] | -5.9 [-9.7, -2.8] |

Paired: fitted on GT-mask rows minus fitted on SAM-mask rows (same SAM test rows; positive = GT-trained is worse):

* bias_global: d mean -0.5 [-0.7, -0.3], d median -0.2 [-1.1, +1.3]
* small_gbm: d mean -0.5 [-3.8, +2.8], d median -0.1 [-2.2, +2.8]
* frozen_recipe_refit: d mean +2.3 [-2.1, +6.8], d median +0.8 [-1.4, +4.1]
