non-bowl B scans, same scans before (baseline_rescored, new scorer) and after (robust_v1)

| set | run | scans | ok | failed | syn name match (of ok) | name 'food' | mean mask IoU | vol_env APE med | mass_pipe APE med/mean | kcal_predname APE med/mean |
|---|---|---|---|---|---|---|---|---|---|---|
| affected (164: empty names, no items, low volume) | baseline | 164 | 121 | 43 | 0% | 100% | 0.92 | 23.1 | 29.5 / 42.0 | 45.7 / 121.3 |
| | robust_v1 | 164 | 153 | 11 | 46% | 25% | 0.94 | 21.8 | 22.6 / 34.8 | 29.6 / 58.7 |
| control (60 random unaffected) | baseline | 58 | 58 | 0 | 57% | 22% | 0.87 | 30.1 | 39.3 / 72.9 | 36.3 / 87.6 |
| | robust_v1 | 58 | 58 | 0 | 57% | 22% | 0.87 | 27.9 | 36.3 / 71.5 | 38.2 / 85.5 |

paired affected: 121 scans ok in both, mass APE change median -1.4, mean -6.3 pts; worse by >10 pts: 14, better by >10: 46

paired control: 58 scans ok in both, mass APE change median -0.1, mean -1.4 pts; worse by >10 pts: 3, better by >10: 7

baseline failures (new definition): 43 -> robust: 12
recovered: 32 new failures: [('Pudding__new_pudding_3', 'orbit')]
remaining: [('Baked_Potato__potato_2', 'top1', 'no items'), ('Bell Pepper__new_bell_pepper_4', 'top1', 'no items'), ('Burrito__burrito_2', 'top1', 'no items'), ('Cake__last_cake_1', 'top1', 'no items'), ('Cottage cheese__new_cottage_cheese_1', 'top1', 'no items'), ('Cottage cheese__new_cottage_cheese_3', 'orbit', 'no items'), ('Egg__boiledegg1', 'orbit', 'volume<=0'), ('Guacamole__new_guacamole_1', 'orbit', 'volume<=0'), ('Guacamole__new_guacamole_1', 'top1', 'no items'), ('Pancake__new_pancake_4', 'top1', 'no items'), ('Pudding__new_pudding_3', 'orbit', 'no items'), ('Yogurt__new_yogurt_4', 'top1', 'no items')]

(relaxed, first_pass_status, status): count {(False, None, 'ok'): 566, (True, 'no food', 'no food'): 10, (True, 'no food', 'ok'): 19, (True, 'no usable volume', 'ok'): 1, (False, 'no usable volume', 'no usable volume'): 1, (True, 'no food', 'no usable volume'): 1}
