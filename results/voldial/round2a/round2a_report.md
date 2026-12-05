# Round 2a: tuning the existing estimators on DEV (docs/VOL_DIAL.md A4)

Scores are the worse of the two sensors' median APE in % (rung B); intervals are 95 % category-cluster bootstrap (B = 10 000, the same draws for every configuration); `*` = the paired interval excludes 0; LOCO = leave-one-category-out score of the rule applied inside the family; `const` = changed constants (docs/VOL_DIAL.md A4 readings item 6).

## 0. Identity and verification gates (`identity.json`)

```json
{
 "stock_identity_r2a_vs_round1": {
  "rows_r2a": 64,
  "rows_matched": 64,
  "columns": {
   "v_stock": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "v_carve": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "v_plane": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "v_env": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b_carve_raw_ml": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b_shell": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b_hidden_model": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b2_carve_raw_ml": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b2_shell": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b2_hidden_model": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b_total_ml": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   },
   "b2_total_ml": {
    "max_abs": 0.0,
    "nan_mismatch": 0
   }
  },
  "max_abs": 0.0,
  "gate_mismatch": 0
 },
 "f5_plane_unchanged": {
  "rows": 2024,
  "per_knob": {
   "mk0.25": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.25_vf0": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.25_vf0.1": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.5": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.5_vf0": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.5_vf0.1": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.75": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.75_vf0": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "mk0.75_vf0.1": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "vf0": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   },
   "vf0.1": {
    "rows": 184,
    "max_abs_plane": 0.0,
    "max_abs_env": 0.0,
    "max_abs_stock_plane_path": 0.0,
    "gate_changed_rows": 0
   }
  },
  "max_abs": 0.0
 },
 "f5_offline_identity_at_each_knob_set": {
  "vf0|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "vf0|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 2.842170943040401e-14,
   "gate_with_carve_vs_v_stock_max_abs": 2.842170943040401e-14
  },
  "vf0.1|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 8.526512829121202e-14,
   "gate_with_carve_vs_v_stock_max_abs": 8.526512829121202e-14
  },
  "vf0.1|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75_vf0|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75_vf0|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 1,
   "n_rows_without_terms": 1,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75_vf0.1|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.75_vf0.1|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.5_vf0|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.5_vf0|T6": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 1,
   "n_rows_without_terms": 1,
   "carve_f34_at_1_1_vs_v_carve_max_abs": 5.684341886080802e-14,
   "gate_with_carve_vs_v_stock_max_abs": 5.684341886080802e-14
  },
  "mk0.5|T2": {
   "rows": 92,
   "n_nonfinite": 0,
   "n_zero_carve_rows_without_terms": 0,
   "n_rows_without_terms": 0,
   "carve_f3
```

Offline identity at stock on every row (GT and SAM, three captures): ok = True.

Contexts built: {"T0": {"f9_skipped_k": [], "rows": 92}, "T2": {"f9_skipped_k": [], "sets": 11, "dropped": 0, "rows": 92}, "T6": {"f9_skipped_k": [], "sets": 11, "dropped": 0, "rows": 92}, "T0plane+T6carve": {"rows": 92, "a": "T0", "b": "T6", "x": "c"}, "T0plane+T6gate": {"rows": 92, "a": "T0", "b": "T6", "x": "g"}, "T0plane+T2plane": {"rows": 92, "a": "T0", "b": "T2", "x": "p"}}

## 2. ONE ranked list, all items (`ranked_all.csv`): the best setting of every family (rule of 0.7 in-sample) and the references of every capture, ranked by the leave-one-category-out score (the worse sensor's median APE of the held-out predictions; a reference has no fitted constant); `vs plane` = the paired difference of the LOCO score to plain plane closing at the same capture (two-scan blends: to plane closing of the first and of the later capture), `*` = interval excludes 0; guards on the LOCO predictions; SAM masks = the same configuration scored on the SAM-mask rows where they exist

| rank | capture | configuration | const | score [95 %] (LOCO) | ip / v3b | signed ip / v3b | vs plane | vs gate | G1 / G2 | G3 (real) | grid edge (best / folds) | SAM masks score [95 %] | SAM signed ip / v3b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6gate | T0plane+T6gate\|w0.5 (two-scan blend) | 2 | 7.3 [5.2, 11.6] | 7.3 / 6.6 | +0.1 / -0.2 | first: -0.4 [-3.0, +4.5] / later: -2.2 [-7.2, +2.0] | -3.4 [-8.1, +0.8] | yes / no |  |  | 12.8 [6.7, 16.1] | -2.3 / -4.1 |
| 2 | T0 | plane\|stock (F2 estimator, reference (plane)) | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | +0.0 [+0.0, +0.0] | -8.4 [-12.1, -3.5] * | yes / no | no |  | 7.9 [3.8, 13.4] | -0.2 / +0.4 |
| 4 | T0plane+T6carve | T0plane+T6carve\|w1 (two-scan blend) | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | first: +0.0 [+0.0, +0.0] / later: -1.8 [-8.2, +3.4] | -3.0 [-10.1, +2.8] | yes / no |  | w=1 (highest); w=1 (highest) | 7.9 [3.8, 13.4] | -0.2 / +0.4 |
| 5 | T2 | plane\|stock (F2 estimator, blend plane + carve, reference (plane)) | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | +0.0 [+0.0, +0.0] | -5.5 [-12.0, -0.7] * | no / no | no |  | 8.4 [7.1, 14.3] | -3.1 / -4.4 |
| 8 | T0 | plane\|stock (F9 underside k) | 1 | 7.9 [4.7, 12.1] | 7.9 / 6.0 | +1.4 / +0.4 | +0.3 [+0.0, +2.1] | -8.2 [-11.9, -3.3] * | yes / no | no |  | 7.9 [3.8, 13.4] | -0.2 / +0.4 |
| 9 | T0plane+T2plane | T0plane+T2plane\|w0 (two-scan blend) | 1 | 8.4 [4.7, 12.0] | 8.4 / 6.0 | +0.5 / -0.1 | first: +0.8 [-2.2, +2.9] / later: +0.7 [-1.9, +2.0] | -4.8 [-11.4, -0.3] * | yes / no |  | w=0 (lowest); w=0 (lowest), w=1 (highest) | 8.4 [7.1, 14.3] | -3.1 / -4.4 |
| 10 | T0 | blend\|w0.75 (blend plane + carve) | 2 | 8.5 [5.1, 14.8] | 8.5 / 6.3 | +3.6 / +1.0 | +0.8 [-0.6, +3.3] | -7.6 [-10.9, -2.4] * | no / yes | no |  | 8.1 [5.4, 15.4] | +3.0 / +3.2 |
| 11 | T2 | P5\|h20 (P5 h) | 2 | 9.0 [7.2, 12.1] | 8.5 / 9.0 | +3.8 / +1.5 | +1.3 [-1.8, +4.6] | -4.2 [-10.8, -0.1] * | no / no | yes | hh=20 (highest); hh=20 (highest) | 9.8 [8.1, 14.2] | +0.5 / -0.2 |
| 12 | T6 | plane\|stock (reference (plane)) | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | +0.0 [+0.0, +0.0] | -1.2 [-6.8, +5.1] | no / no | no |  | 13.5 [8.7, 18.3] | -10.4 / -5.6 |
| 13 | T6 | stock\|hs0.25_ss0 (F3 x F4 (offline)) | 2 | 9.5 [6.5, 15.5] | 7.0 / 9.5 | -2.7 / -3.4 | +0.0 [-6.4, +5.1] | -1.2 [-4.9, +2.5] | no / yes | yes | ss=0 (lowest); ss=0 (lowest) | 15.2 [11.5, 28.8] | -6.6 / -8.2 |
| 14 | T6 | stock\|hs0.25_ss0 (F5 x F3 x F4) | 2 | 9.5 [6.6, 15.5] | 7.0 / 9.5 | -2.3 / -3.4 | +0.0 [-6.4, +5.1] | -1.2 [-4.9, +2.5] | no / yes | yes | mk=1 (highest), ss=0 (lowest); mk=1 (highest), ss=0 (lowest) | 15.2 [11.5, 28.8] | -6.6 / -8.2 |
| 15 | T2 | plane\|uk0.75 (F9 underside k) | 2 | 9.9 [6.4, 12.5] | 9.9 / 6.4 | +1.9 / +0.4 | +2.1 [-0.6, +3.5] | -3.3 [-10.8, +0.5] | yes / no | no |  | 8.8 [5.2, 12.8] | +1.8 / -0.4 |
| 16 | T6 | P5\|h20 (P5 h) | 2 | 10.5 [8.0, 13.6] | 7.0 / 10.5 | -0.2 / -0.6 | +1.0 [-5.1, +3.6] | -0.1 [-5.2, +1.7] | yes / yes | yes | hh=20 (highest); hh=20 (highest) | 13.0 [8.9, 19.1] | -4.1 / -3.1 |
| 17 | T6 | stock\|stock (reference (gate)) | 0 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | +1.2 [-5.1, +6.8] | +0.0 [+0.0, +0.0] | yes / yes | yes |  | 20.0 [11.5, 27.4] | -3.8 / -6.9 |
| 18 | T2 | P3\|tau20 (P3 tau) | 2 | 11.0 [8.5, 15.6] | 9.4 / 11.0 | +4.6 / +2.6 | +3.3 [+0.0, +6.2] | -2.2 [-9.4, +1.0] | no / no | yes |  | 10.3 [8.0, 14.3] | +3.6 / -0.2 |
| 19 | T6 | plane\|stock (F2 estimator) | 1 | 11.1 [8.0, 14.6] | 11.1 / 10.5 | -4.7 / -3.5 | +1.6 [+0.0, +4.0] | +0.4 [-4.8, +5.5] | no / no | no |  | 13.5 [8.7, 18.3] | -10.4 / -5.6 |
| 20 | T6 | stock\|stock (F5 margin x votes) | 0 | 11.3 [8.0, 16.9] | 7.0 / 11.3 | -0.1 / -1.2 | +1.8 [-3.8, +6.9] | +0.6 [+0.0, +2.8] | yes / yes | yes | mk=1 (highest); mk=1 (highest) | 20.0 [11.5, 27.4] | -3.8 / -6.9 |
| 21 | T2 | stock\|hs1.5 (F3 x F4 (offline)) | 1 | 11.3 [9.2, 22.2] | 10.2 / 11.3 | +2.0 / -5.1 | +3.6 [-0.4, +14.0] | -1.9 [-2.8, +5.5] | no / yes | no | hs=1.5 (highest); hs=1.5 (highest) | 14.6 [9.6, 30.2] | -0.5 / -5.0 |
| 22 | T6 | P3\|tau15 (P3 tau) | 2 | 11.3 [8.1, 16.3] | 7.0 / 11.3 | -0.4 / -1.2 | +1.9 [-3.8, +5.7] | +0.7 [-2.4, +2.8] | yes / yes | yes |  | 15.0 [9.7, 23.0] | -3.3 / -2.0 |
| 23 | T6 | blend\|w0.5 (blend plane + carve) | 2 | 11.5 [9.3, 15.5] | 11.5 / 10.9 | +0.1 / -2.3 | +2.0 [-1.5, +4.8] | +0.8 [-4.6, +5.2] | no / no | no |  | 14.5 [10.8, 24.2] | -6.3 / -5.9 |
| 24 | T6 | plane\|stock (F9 underside k) | 1 | 11.6 [8.8, 14.3] | 11.6 / 10.5 | -2.4 / -3.5 | +2.1 [+0.0, +4.4] | +1.0 [-4.7, +5.6] | no / no | no |  | 13.5 [8.7, 18.3] | -10.4 / -5.6 |
| 25 | T2 | stock\|vf0.1 (F5 margin x votes) | 1 | 11.7 [10.4, 20.0] | 11.4 / 11.7 | +8.7 / +3.8 | +4.0 [+0.6, +10.0] * | -1.4 [-6.0, +3.8] | no / no | no | mk=1 (highest), vf=0.1 (highest); mk=1 (highest), vf=0.1 (highest) |  |  |
| 26 | T0 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 12.1 [7.1, 18.4] | 12.1 / 9.3 | +8.1 / +4.7 | +4.5 [+0.4, +8.5] * | -3.9 [-7.1, +0.5] | no / yes | no | hs=1.5 (highest), ss=0 (lowest); hs=1.5 (highest), ss=0 (lowest) | 13.3 [8.6, 19.0] | +8.1 / +5.0 |
| 27 | T0 | P3\|tau80 (P3 tau) | 2 | 12.9 [10.9, 19.1] | 12.9 / 11.2 | +11.2 / +10.4 | +5.2 [+2.5, +11.0] * | -3.2 [-6.1, +1.2] | no / yes | yes | tau=80 (highest); tau=80 (highest) | 14.4 [10.4, 20.4] | +10.5 / +9.8 |
| 28 | T2 | stock\|stock (reference (gate)) | 0 | 13.2 [8.9, 21.7] | 9.4 / 13.2 | +4.5 / -3.6 | +5.5 [+0.7, +12.0] * | +0.0 [+0.0, +0.0] | no / yes | yes |  | 14.5 [10.8, 26.2] | +4.2 / -2.9 |
| 29 | T2 | carve\|stock (reference (carve)) | 1 | 13.6 [9.6, 21.7] | 9.4 / 13.6 | +4.5 / -3.6 | +5.9 [+1.1, +12.7] * | +0.4 [+0.0, +3.9] | no / no |  |  | 15.0 [10.9, 26.2] | +4.2 / -2.9 |
| 30 | T6 | carve\|stock (reference (carve)) | 1 | 15.3 [10.2, 21.1] | 10.4 / 15.3 | +4.2 / +5.0 | +5.8 [-3.2, +12.1] | +4.6 [-0.4, +10.4] | no / no |  |  | 22.2 [13.6, 35.0] | -1.7 / -3.2 |
| 31 | T0 | P5\|h10 (P5 h) | 2 | 16.1 [10.9, 22.0] | 16.1 / 11.5 | +12.7 / +10.4 | +8.4 [+3.8, +11.9] * | +0.0 [-3.4, +3.1] | no / no | yes |  | 15.5 [10.6, 20.9] | +12.5 / +10.5 |
| 32 | T0 | stock\|stock (reference (gate)) | 0 | 16.1 [10.9, 22.7] | 16.1 / 12.3 | +12.7 / +10.5 | +8.4 [+3.5, +12.1] * | +0.0 [+0.0, +0.0] | no / yes | yes |  | 18.2 [11.2, 23.9] | +12.5 / +10.4 |
| 33 | T0 | carve\|stock (reference (carve)) | 1 | 16.5 [10.9, 23.5] | 16.5 / 12.8 | +12.9 / +10.7 | +8.8 [+3.8, +13.2] * | +0.4 [+0.0, +4.0] | no / no |  |  | 18.6 [12.4, 25.9] | +13.6 / +10.5 |
| 34 | T2 | stock\|hs1.5_ss2_mk0.75_vf0.1 (F5 x F3 x F4) | 4 | 16.7 [12.3, 22.3] | 10.0 / 16.7 | +6.5 / +2.2 | +9.0 [+3.4, +14.0] * | +3.5 [-0.6, +6.9] | no / no | no | vf=0.1 (highest), hs=1.5 (highest), ss=2 (highest); hs=1.5 (highest), mk=1 (highest), ss=2 (highest), vf=0.1 (highest) |  |  |

## 3. ONE ranked list, items of 20 mL and above (`ranked_all.csv`): the best setting of every family (rule of 0.7 in-sample) and the references of every capture, ranked by the leave-one-category-out score (the worse sensor's median APE of the held-out predictions; a reference has no fitted constant); `vs plane` = the paired difference of the LOCO score to plain plane closing at the same capture (two-scan blends: to plane closing of the first and of the later capture), `*` = interval excludes 0; guards on the LOCO predictions; SAM masks = the same configuration scored on the SAM-mask rows where they exist

| rank | capture | configuration | const | score [95 %] (LOCO) | ip / v3b | signed ip / v3b | vs plane | vs gate | G1 / G2 | G3 (real) | grid edge (best / folds) | SAM masks score [95 %] | SAM signed ip / v3b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0 | plane\|stock (F2 estimator, F9 underside k, reference (plane)) | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | +0.0 [+0.0, +0.0] | -7.0 [-12.8, -3.6] * | yes / no | no |  | 7.8 [3.5, 12.5] | -0.2 / +0.7 |
| 4 | T0plane+T6carve | T0plane+T6carve\|w1 (two-scan blend) | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | first: +0.0 [+0.0, +0.0] / later: -2.9 [-9.3, +1.6] | -3.9 [-10.5, +2.1] | yes / no |  | w=1 (highest); w=1 (highest) | 7.8 [3.5, 12.5] | -0.2 / +0.7 |
| 5 | T0plane+T2plane | T0plane+T2plane\|w1 (two-scan blend) | 1 | 6.1 [3.2, 11.2] | 6.1 / 4.7 | +0.6 / +0.3 | first: +0.2 [+0.0, +1.2] / later: -0.8 [-3.5, +1.7] | -5.2 [-9.0, -0.9] * | yes / no |  | w=1 (highest); w=1 (highest) | 7.8 [3.5, 12.5] | -0.2 / +0.7 |
| 6 | T0plane+T6gate | T0plane+T6gate\|w1 (two-scan blend) | 1 | 6.6 [5.3, 11.2] | 6.3 / 6.6 | +2.2 / +1.9 | first: +0.7 [-0.4, +4.7] / later: -2.2 [-8.3, +2.3] | -3.2 [-8.0, +1.9] | no / no |  | w=1 (highest); w=1 (highest) | 7.8 [3.5, 12.5] | -0.2 / +0.7 |
| 7 | T0 | plane\|stock (blend plane + carve) | 1 | 6.8 [4.5, 11.6] | 6.8 / 5.1 | +2.9 / +2.6 | +0.9 [-1.1, +2.4] | -6.2 [-12.1, -3.5] * | no / no | no |  | 7.8 [3.5, 12.5] | -0.2 / +0.7 |
| 8 | T2 | plane\|stock (F2 estimator, reference (plane)) | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | +0.0 [+0.0, +0.0] | -4.4 [-7.1, +0.9] | no / no | no |  | 7.7 [6.5, 12.3] | -3.2 / -4.2 |
| 9 | T2 | plane\|stock (blend plane + carve) | 1 | 6.9 [5.9, 12.0] | 6.9 / 6.2 | -0.3 / -1.3 | +0.0 [+0.0, +1.4] | -4.4 [-6.7, +0.9] | yes / no | no |  | 7.7 [6.5, 12.3] | -3.2 / -4.2 |
| 11 | T6 | stock\|hs0.5_ss0 (F3 x F4 (offline)) | 2 | 8.0 [6.2, 13.9] | 6.8 / 8.0 | -1.6 / -2.9 | -0.8 [-7.2, +5.3] | -1.8 [-5.5, +3.0] | no / yes | no | ss=0 (lowest); ss=0 (lowest) | 14.1 [8.6, 34.9] | -6.7 / -7.6 |
| 12 | T2 | plane\|uk0.75 (F9 underside k) | 2 | 8.4 [6.0, 11.9] | 8.4 / 6.3 | +1.3 / +0.7 | +1.5 [-1.5, +3.1] | -2.9 [-6.1, +1.3] | yes / no | no |  | 8.7 [5.0, 12.3] | +1.8 / -0.1 |
| 13 | T2 | P5\|h20 (P5 h) | 2 | 8.4 [6.2, 12.0] | 8.4 / 7.2 | +3.9 / +2.9 | +1.5 [-2.0, +5.4] | -2.9 [-5.6, +0.8] | no / no | yes | hh=20 (highest); hh=20 (highest) | 9.7 [8.0, 14.0] | +1.4 / +2.5 |
| 14 | T6 | stock\|hs0.5_ss0 (F5 x F3 x F4) | 2 | 8.5 [6.7, 13.9] | 6.8 / 8.5 | -1.4 / -2.9 | -0.4 [-7.0, +5.3] | -1.3 [-5.3, +3.1] | no / yes | no | mk=1 (highest), ss=0 (lowest); mk=1 (highest), ss=0 (lowest) | 14.1 [8.6, 34.9] | -6.7 / -7.6 |
| 15 | T2 | P3\|tau15 (P3 tau) | 2 | 8.7 [7.2, 13.4] | 8.7 / 8.5 | +4.7 / +2.9 | +1.7 [-1.3, +6.6] | -2.7 [-3.6, +0.0] | no / yes | yes |  | 10.9 [8.0, 14.6] | +4.5 / +2.5 |
| 16 | T6 | P5\|h20 (P5 h) | 2 | 8.8 [6.7, 12.2] | 6.7 / 8.8 | +0.3 / -2.0 | -0.1 [-6.0, +3.0] | -1.0 [-5.5, +2.3] | no / yes | yes | hh=20 (highest); hh=20 (highest) | 12.7 [8.4, 21.4] | -4.0 / -3.9 |
| 17 | T6 | plane\|stock (reference (plane)) | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | +0.0 [+0.0, +0.0] | -1.0 [-6.4, +6.3] | no / no | no |  | 12.8 [8.4, 18.3] | -12.5 / -6.2 |
| 18 | T2 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 9.4 [8.0, 14.9] | 8.6 / 9.4 | +1.8 / -6.7 | +2.5 [-0.9, +8.0] | -1.9 [-4.0, +3.7] | no / no | no | hs=1.5 (highest), ss=0 (lowest); hs=1.5 (highest), ss=0 (lowest) | 8.4 [7.4, 25.6] | -4.4 / -6.7 |
| 19 | T2 | stock\|hs0.5_ss0_mk0.5 (F5 x F3 x F4) | 3 | 9.4 [7.1, 14.9] | 7.3 / 9.4 | -1.5 / -6.7 | +2.5 [-1.1, +8.0] | -1.9 [-4.9, +4.5] | no / no | no | ss=0 (lowest); ss=0 (lowest) |  |  |
| 20 | T0 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 9.7 [6.6, 14.9] | 9.7 / 6.4 | +9.1 / +5.5 | +3.8 [+0.7, +8.1] * | -3.3 [-6.2, -0.8] * | no / no | no | hs=1.5 (highest), ss=0 (lowest); hs=1.5 (highest), ss=0 (lowest) | 11.7 [8.0, 15.8] | +8.6 / +5.9 |
| 21 | T6 | plane\|stock (F9 underside k) | 1 | 9.7 [7.7, 14.9] | 9.7 / 9.2 | -1.4 / -2.9 | +0.9 [-3.2, +3.7] | -0.0 [-4.7, +5.8] | no / no | no |  | 12.8 [8.4, 18.3] | -12.5 / -6.2 |
| 22 | T6 | stock\|stock (reference (gate)) | 0 | 9.8 [5.8, 16.9] | 6.6 / 9.8 | +1.2 / +1.5 | +1.0 [-6.3, +6.4] | +0.0 [+0.0, +0.0] | yes / yes | yes |  | 21.4 [9.7, 29.5] | -2.5 / -4.7 |
| 23 | T6 | plane\|stock (F2 estimator) | 1 | 10.8 [8.0, 14.6] | 9.8 / 10.8 | -4.1 / -3.5 | +1.9 [-1.9, +4.3] | +1.0 [-4.2, +6.2] | no / no | no |  | 12.8 [8.4, 18.3] | -12.5 / -6.2 |
| 24 | T6 | stock\|vf0.1 (F5 margin x votes) | 1 | 10.9 [6.6, 17.1] | 6.6 / 10.9 | +2.0 / +2.4 | +2.0 [-5.8, +7.8] | +1.1 [-1.6, +4.1] | no / no | no | mk=1 (highest), vf=0.1 (highest); mk=1 (highest), vf=0.1 (highest) | 13.7 [8.4, 21.4] | -0.0 / -1.3 |
| 25 | T6 | P3\|tau15 (P3 tau) | 2 | 11.1 [8.0, 14.8] | 6.7 / 11.1 | +0.3 / -0.5 | +2.2 [-5.7, +5.9] | +1.3 [-2.1, +3.3] | yes / yes | yes |  | 16.1 [8.4, 24.3] | -2.5 / -2.2 |
| 26 | T6 | plane\|stock (blend plane + carve) | 1 | 11.2 [10.9, 14.4] | 11.0 / 11.2 | -0.5 / -2.9 | +2.4 [-1.5, +4.6] | +1.4 [-4.3, +6.7] | no / no | no |  | 12.8 [8.4, 18.3] | -12.5 / -6.2 |
| 27 | T2 | stock\|stock (reference (gate)) | 0 | 11.3 [8.3, 13.6] | 8.7 / 11.3 | +4.7 / +2.3 | +4.4 [-0.9, +7.1] | +0.0 [+0.0, +0.0] | no / yes | yes |  | 11.4 [8.4, 19.5] | +4.5 / +0.9 |
| 28 | T2 | stock\|mk0.75_vf0.1 (F5 margin x votes) | 2 | 11.8 [9.3, 16.6] | 10.4 / 11.8 | +10.4 / +5.8 | +4.9 [+0.7, +8.2] * | +0.5 [-1.3, +4.7] | no / no | no | vf=0.1 (highest); vf=0.1 (highest) |  |  |
| 29 | T2 | carve\|stock (reference (carve)) | 1 | 11.8 [8.4, 13.7] | 8.7 / 11.8 | +4.7 / +2.9 | +4.9 [-0.6, +7.6] | +0.5 [+0.0, +2.4] | no / no |  |  | 13.3 [8.4, 19.5] | +4.5 / +3.9 |
| 30 | T6 | carve\|stock (reference (carve)) | 1 | 12.7 [9.8, 19.3] | 9.4 / 12.7 | +4.7 / +5.4 | +3.9 [-4.4, +11.1] | +2.9 [+0.0, +9.7] | no / no |  |  | 22.1 [13.5, 29.5] | -0.6 / -1.8 |
| 31 | T0 | P3\|tau80 (P3 tau) | 2 | 12.8 [9.8, 19.1] | 12.8 / 11.3 | +11.2 / +11.1 | +6.9 [+3.6, +11.9] * | -0.1 [-4.9, +2.3] | no / no | yes | tau=80 (highest); tau=80 (highest) | 14.6 [10.6, 19.9] | +11.5 / +10.5 |
| 32 | T0 | stock\|stock (reference (gate)) | 0 | 12.9 [10.5, 19.1] | 12.9 / 11.3 | +12.9 / +11.3 | +7.0 [+3.6, +12.8] * | +0.0 [+0.0, +0.0] | no / yes | yes |  | 15.3 [10.6, 21.5] | +12.7 / +10.6 |
| 33 | T0 | stock\|stock (P5 h) | 0 | 15.9 [10.5, 19.1] | 15.9 / 11.8 | +12.9 / +11.3 | +10.0 [+4.3, +12.9] * | +2.9 [-0.2, +3.7] | no / no | yes | hh=20 (highest) | 15.3 [10.6, 21.5] | +12.7 / +10.6 |
| 34 | T0 | carve\|stock (reference (carve)) | 1 | 15.9 [10.9, 20.3] | 15.9 / 11.8 | +15.9 / +11.8 | +10.0 [+3.8, +13.7] * | +2.9 [+0.0, +4.1] | no / no |  |  | 15.7 [10.6, 23.8] | +14.6 / +10.6 |

## 4. Best setting per family, masks gt, all items (`families_best.csv`)

| context | family | best (in-sample, rule of 0.7) | const | score [95 %] | ip / v3b | signed ip / v3b | vs gate | vs plane | LOCO [95 %] | LOCO vs gate | G1 / G2 (in-sample) | G1 / G2 (LOCO) | G3 (real) | grid edge | folds at stock / 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | F2 estimator | plane|stock | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | -8.4 [-12.1, -3.5] * | +0.0 [+0.0, +0.0] | 7.7 [4.1, 12.1] | -8.4 [-12.1, -3.5] * | yes / no | yes / no | no |  | 0 |
| T0 | F9 underside k | plane|stock | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | -8.4 [-12.1, -3.5] * | +0.0 [+0.0, +0.0] | 7.9 [4.7, 12.1] | -8.2 [-11.9, -3.3] * | yes / no | yes / no | no |  | 0 |
| T0 | blend plane + carve | blend|w0.75 | 2 | 7.0 [4.9, 14.8] | 7.0 / 6.0 | +3.6 / +2.3 | -9.1 [-11.3, -4.4] * | -0.7 [-2.5, +3.3] | 8.5 [5.1, 14.8] | -7.6 [-10.9, -2.4] * | no / yes | no / yes | no |  | 0 |
| T0 | F3 x F4 (offline) | stock|hs1.5_ss0 | 2 | 11.8 [8.1, 17.0] | 11.8 / 8.7 | +8.1 / +4.7 | -4.3 [-7.4, -0.3] * | +4.1 [+0.5, +7.8] * | 12.1 [7.1, 18.4] | -3.9 [-7.1, +0.5] | no / yes | no / yes | no | hs=1.5 (highest), ss=0 (lowest) | 0 |
| T0 | P3 tau | P3|tau80 | 2 | 12.4 [9.0, 19.1] | 12.4 / 11.0 | +10.7 / +8.2 | -3.7 [-6.9, +0.4] | +4.8 [+1.6, +10.6] * | 12.9 [10.9, 19.1] | -3.2 [-6.1, +1.2] | no / no | no / yes | yes | tau=80 (highest) | 0 |
| T0 | P5 h | P5|h10 | 2 | 12.9 [10.9, 19.8] | 12.9 / 11.2 | +12.1 / +10.5 | -3.2 [-5.1, +0.0] | +5.2 [+2.2, +11.3] * | 16.1 [10.9, 22.0] | +0.0 [-3.4, +3.1] | no / no | no / no | yes |  | 2 |
| T2 | F2 estimator | plane|stock | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | -5.5 [-12.0, -0.7] * | +0.0 [+0.0, +0.0] | 7.7 [6.0, 12.0] | -5.5 [-12.0, -0.7] * | no / no | no / no | no |  | 0 |
| T2 | F9 underside k | plane|uk0.75 | 2 | 7.2 [5.2, 10.9] | 7.2 / 5.8 | +3.2 / +1.8 | -6.0 [-11.6, -1.5] * | -0.6 [-2.7, +2.8] | 9.9 [6.4, 12.5] | -3.3 [-10.8, +0.5] | no / no | yes / no | no |  | 0 |
| T2 | blend plane + carve | plane|stock | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | -5.5 [-12.0, -0.7] * | +0.0 [+0.0, +0.0] | 7.7 [6.0, 12.0] | -5.5 [-12.0, -0.7] * | no / no | no / no | no |  | 0 |
| T2 | F3 x F4 (offline) | stock|hs1.5 | 1 | 11.3 [9.9, 22.2] | 10.0 / 11.3 | +1.3 / -6.8 | -1.9 [-3.2, +5.5] | +3.6 [-0.2, +14.0] | 11.3 [9.2, 22.2] | -1.9 [-2.8, +5.5] | no / yes | no / yes | no | hs=1.5 (highest) | 0 |
| T2 | P3 tau | P3|tau20 | 2 | 9.2 [8.3, 13.4] | 8.7 / 9.2 | +4.5 / +1.5 | -4.0 [-10.2, +0.0] | +1.5 [-1.8, +5.8] | 11.0 [8.5, 15.6] | -2.2 [-9.4, +1.0] | no / yes | no / no | yes |  | 0 |
| T2 | P5 h | P5|h20 | 2 | 9.0 [7.2, 12.1] | 8.5 / 9.0 | +3.8 / +1.5 | -4.2 [-10.8, -0.1] * | +1.3 [-1.8, +4.6] | 9.0 [7.2, 12.1] | -4.2 [-10.8, -0.1] * | no / no | no / no | yes | hh=20 (highest) | 0 |
| T2 | F5 margin x votes | stock|vf0.1 | 1 | 11.5 [10.4, 19.5] | 11.2 / 11.5 | +8.7 / +3.8 | -1.6 [-6.2, +3.6] | +3.8 [+0.6, +9.7] * | 11.7 [10.4, 20.0] | -1.4 [-6.0, +3.8] | no / no | no / no | no | mk=1 (highest), vf=0.1 (highest) | 0 |
| T2 | F5 x F3 x F4 | stock|hs1.5_ss2_mk0.75_vf0.1 | 4 | 11.0 [9.1, 17.4] | 9.7 / 11.0 | +8.5 / +3.7 | -2.2 [-7.5, +1.8] | +3.3 [-0.8, +7.4] | 16.7 [12.3, 22.3] | +3.5 [-0.6, +6.9] | no / no | no / no | no | vf=0.1 (highest), hs=1.5 (highest), ss=2 (highest) | 0 |
| T6 | F2 estimator | plane|stock | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | -1.2 [-6.8, +5.1] | +0.0 [+0.0, +0.0] | 11.1 [8.0, 14.6] | +0.4 [-4.8, +5.5] | no / no | no / no | no |  | 5 |
| T6 | F9 underside k | plane|stock | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | -1.2 [-6.8, +5.1] | +0.0 [+0.0, +0.0] | 11.6 [8.8, 14.3] | +1.0 [-4.7, +5.6] | no / no | no / no | no |  | 4 |
| T6 | blend plane + carve | blend|w0.5 | 2 | 9.1 [8.3, 13.6] | 9.1 / 9.1 | -1.9 / -0.0 | -1.5 [-5.8, +3.0] | -0.4 [-4.9, +4.3] | 11.5 [9.3, 15.5] | +0.8 [-4.6, +5.2] | yes / no | no / no | no |  | 0 |
| T6 | F3 x F4 (offline) | stock|hs0.25_ss0 | 2 | 8.1 [6.4, 13.9] | 7.7 / 8.1 | -2.9 / -3.4 | -2.6 [-5.7, +2.1] | -1.4 [-6.4, +4.8] | 9.5 [6.5, 15.5] | -1.2 [-4.9, +2.5] | no / yes | no / yes | yes | ss=0 (lowest) | 0 |
| T6 | P3 tau | P3|tau15 | 2 | 10.0 [6.8, 15.4] | 6.7 / 10.0 | +0.2 / +1.1 | -0.6 [-3.7, +0.0] | +0.5 [-5.7, +4.7] | 11.3 [8.1, 16.3] | +0.7 [-2.4, +2.8] | yes / yes | yes / yes | yes |  | 1 |
| T6 | P5 h | P5|h20 | 2 | 9.3 [6.9, 13.2] | 6.7 / 9.3 | -0.2 / -0.6 | -1.4 [-5.7, +1.2] | -0.2 [-5.5, +2.8] | 10.5 [8.0, 13.6] | -0.1 [-5.2, +1.7] | yes / yes | yes / yes | yes | hh=20 (highest) | 0 |
| T6 | F5 margin x votes | stock|stock | 0 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | +0.0 [+0.0, +0.0] | +1.2 [-5.1, +6.8] | 11.3 [8.0, 16.9] | +0.6 [+0.0, +2.8] | yes / yes | yes / yes | yes | mk=1 (highest) | 19 |
| T6 | F5 x F3 x F4 | stock|hs0.25_ss0 | 2 | 8.1 [6.4, 13.9] | 7.7 / 8.1 | -2.9 / -3.4 | -2.6 [-5.7, +2.1] | -1.4 [-6.4, +4.8] | 9.5 [6.6, 15.5] | -1.2 [-4.9, +2.5] | no / yes | no / yes | yes | mk=1 (highest), ss=0 (lowest) | 0 |
| T0plane+T6carve | two-scan blend | T0plane+T6carve|w1 | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | -3.0 [-10.1, +2.8] | first: +0.0 [+0.0, +0.0] / later: -1.8 [-8.2, +3.4] | 7.7 [4.1, 12.1] | -3.0 [-10.1, +2.8] | yes / no | yes / no |  | w=1 (highest) | 0 |
| T0plane+T6gate | two-scan blend | T0plane+T6gate|w0.5 | 2 | 6.8 [5.4, 15.6] | 6.3 / 6.8 | +0.8 / +0.5 | -3.8 [-7.7, +1.6] | first: -0.8 [-2.9, +6.1] / later: -2.6 [-7.5, +4.7] | 7.3 [5.2, 11.6] | -3.4 [-8.1, +0.8] | yes / yes | yes / no |  |  | 0 |
| T0plane+T2plane | two-scan blend | T0plane+T2plane|w0 | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | -5.5 [-12.0, -0.7] * | first: +0.0 [-2.8, +3.0] / later: +0.0 [+0.0, +0.0] | 8.4 [4.7, 12.0] | -4.8 [-11.4, -0.3] * | no / no | yes / no |  | w=0 (lowest) | 0 |

## 5. Best setting per family, masks gt, items of 20 mL and above (`families_best.csv`)

| context | family | best (in-sample, rule of 0.7) | const | score [95 %] | ip / v3b | signed ip / v3b | vs gate | vs plane | LOCO [95 %] | LOCO vs gate | G1 / G2 (in-sample) | G1 / G2 (LOCO) | G3 (real) | grid edge | folds at stock / 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | F2 estimator | plane|stock | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -7.0 [-12.8, -3.6] * | +0.0 [+0.0, +0.0] | 5.9 [3.1, 11.2] | -7.0 [-12.8, -3.6] * | yes / no | yes / no | no |  | 0 |
| T0 | F9 underside k | plane|stock | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -7.0 [-12.8, -3.6] * | +0.0 [+0.0, +0.0] | 5.9 [3.1, 11.2] | -7.0 [-12.8, -3.6] * | yes / no | yes / no | no |  | 0 |
| T0 | blend plane + carve | plane|stock | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -7.0 [-12.8, -3.6] * | +0.0 [+0.0, +0.0] | 6.8 [4.5, 11.6] | -6.2 [-12.1, -3.5] * | yes / no | no / no | no |  | 0 |
| T0 | F3 x F4 (offline) | stock|hs1.5_ss0 | 2 | 9.7 [6.6, 14.9] | 9.7 / 6.4 | +9.1 / +5.5 | -3.3 [-6.2, -0.8] * | +3.8 [+0.7, +8.1] * | 9.7 [6.6, 14.9] | -3.3 [-6.2, -0.8] * | no / no | no / no | no | hs=1.5 (highest), ss=0 (lowest) | 0 |
| T0 | P3 tau | P3|tau80 | 2 | 12.1 [8.2, 19.1] | 12.1 / 11.2 | +10.9 / +10.9 | -0.8 [-5.4, +1.7] | +6.2 [+3.0, +11.9] * | 12.8 [9.8, 19.1] | -0.1 [-4.9, +2.3] | no / no | no / no | yes | tau=80 (highest) | 1 |
| T0 | P5 h | stock|stock | 0 | 12.9 [10.5, 19.1] | 12.9 / 11.3 | +12.9 / +11.3 | +0.0 [+0.0, +0.0] | +7.0 [+3.6, +12.8] * | 15.9 [10.5, 19.1] | +2.9 [-0.2, +3.7] | no / yes | no / no | yes |  | 8 |
| T2 | F2 estimator | plane|stock | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | -4.4 [-7.1, +0.9] | +0.0 [+0.0, +0.0] | 6.9 [5.2, 12.0] | -4.4 [-7.1, +0.9] | no / no | no / no | no |  | 0 |
| T2 | F9 underside k | plane|uk0.75 | 2 | 6.4 [4.0, 10.1] | 6.4 / 5.5 | +2.5 / +1.9 | -4.9 [-7.9, +0.4] | -0.5 [-3.1, +2.7] | 8.4 [6.0, 11.9] | -2.9 [-6.1, +1.3] | no / no | yes / no | no |  | 0 |
| T2 | blend plane + carve | plane|stock | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | -4.4 [-7.1, +0.9] | +0.0 [+0.0, +0.0] | 6.9 [5.9, 12.0] | -4.4 [-6.7, +0.9] | no / no | yes / no | no |  | 0 |
| T2 | F3 x F4 (offline) | stock|hs1.5_ss0 | 2 | 8.6 [7.2, 18.5] | 8.3 / 8.6 | -2.8 / -7.4 | -2.7 [-5.4, +6.2] | +1.7 [-1.2, +9.5] | 9.4 [8.0, 14.9] | -1.9 [-4.0, +3.7] | no / no | no / no | no | hs=1.5 (highest), ss=0 (lowest) | 0 |
| T2 | P3 tau | P3|tau15 | 2 | 8.7 [7.2, 13.4] | 8.7 / 8.5 | +4.7 / +2.9 | -2.7 [-3.6, +0.0] | +1.7 [-1.3, +6.6] | 8.7 [7.2, 13.4] | -2.7 [-3.6, +0.0] | no / yes | no / yes | yes |  | 0 |
| T2 | P5 h | P5|h20 | 2 | 8.4 [6.2, 12.0] | 8.4 / 7.2 | +3.9 / +2.9 | -2.9 [-5.6, +0.8] | +1.5 [-2.0, +5.4] | 8.4 [6.2, 12.0] | -2.9 [-5.6, +0.8] | no / no | no / no | yes | hh=20 (highest) | 0 |
| T2 | F5 margin x votes | stock|mk0.75_vf0.1 | 2 | 10.3 [7.9, 16.5] | 9.3 / 10.3 | +9.3 / +6.1 | -1.0 [-3.1, +4.1] | +3.4 [-1.0, +7.2] | 11.8 [9.3, 16.6] | +0.5 [-1.3, +4.7] | no / no | no / no | no | vf=0.1 (highest) | 2 |
| T2 | F5 x F3 x F4 | stock|hs0.5_ss0_mk0.5 | 3 | 8.3 [7.1, 20.1] | 7.3 / 8.3 | -2.8 / -6.4 | -3.0 [-5.5, +7.8] | +1.4 [-1.3, +11.0] | 9.4 [7.1, 14.9] | -1.9 [-4.9, +4.5] | no / no | no / no | no | ss=0 (lowest) | 0 |
| T6 | F2 estimator | plane|stock | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | -1.0 [-6.4, +6.3] | +0.0 [+0.0, +0.0] | 10.8 [8.0, 14.6] | +1.0 [-4.2, +6.2] | no / no | no / no | no |  | 8 |
| T6 | F9 underside k | plane|stock | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | -1.0 [-6.4, +6.3] | +0.0 [+0.0, +0.0] | 9.7 [7.7, 14.9] | -0.0 [-4.7, +5.8] | no / no | no / no | no |  | 5 |
| T6 | blend plane + carve | plane|stock | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | -1.0 [-6.4, +6.3] | +0.0 [+0.0, +0.0] | 11.2 [10.9, 14.4] | +1.4 [-4.3, +6.7] | no / no | no / no | no |  | 4 |
| T6 | F3 x F4 (offline) | stock|hs0.5_ss0 | 2 | 7.0 [5.9, 13.9] | 6.8 / 7.0 | -2.6 / -2.9 | -2.7 [-6.1, +3.0] | -1.8 [-7.6, +5.3] | 8.0 [6.2, 13.9] | -1.8 [-5.5, +3.0] | no / yes | no / yes | no | ss=0 (lowest) | 0 |
| T6 | P3 tau | P3|tau15 | 2 | 8.8 [5.4, 14.6] | 6.6 / 8.8 | +1.2 / +1.5 | -1.0 [-3.2, +0.0] | -0.1 [-6.9, +5.4] | 11.1 [8.0, 14.8] | +1.3 [-2.1, +3.3] | yes / yes | yes / yes | yes |  | 2 |
| T6 | P5 h | P5|h20 | 2 | 8.3 [5.9, 12.2] | 6.6 / 8.3 | +0.3 / -2.0 | -1.5 [-5.7, +2.1] | -0.5 [-6.3, +2.6] | 8.8 [6.7, 12.2] | -1.0 [-5.5, +2.3] | no / yes | no / yes | yes | hh=20 (highest) | 0 |
| T6 | F5 margin x votes | stock|vf0.1 | 1 | 9.4 [5.0, 17.1] | 6.6 / 9.4 | +2.0 / +2.7 | -0.4 [-3.1, +4.0] | +0.6 [-7.7, +7.8] | 10.9 [6.6, 17.1] | +1.1 [-1.6, +4.1] | no / no | no / no | no | mk=1 (highest), vf=0.1 (highest) | 6 |
| T6 | F5 x F3 x F4 | stock|hs0.5_ss0 | 2 | 7.0 [5.9, 13.9] | 6.8 / 7.0 | -2.6 / -2.9 | -2.7 [-6.1, +3.0] | -1.8 [-7.6, +5.3] | 8.5 [6.7, 13.9] | -1.3 [-5.3, +3.1] | no / yes | no / yes | no | mk=1 (highest), ss=0 (lowest) | 0 |
| T0plane+T6carve | two-scan blend | T0plane+T6carve|w1 | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -3.9 [-10.5, +2.1] | first: +0.0 [+0.0, +0.0] / later: -2.9 [-9.3, +1.6] | 5.9 [3.1, 11.2] | -3.9 [-10.5, +2.1] | yes / no | yes / no |  | w=1 (highest) | 0 |
| T0plane+T6gate | two-scan blend | T0plane+T6gate|w1 | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -3.9 [-10.5, +2.1] | first: +0.0 [+0.0, +0.0] / later: -2.9 [-9.3, +1.6] | 6.6 [5.3, 11.2] | -3.2 [-8.0, +1.9] | yes / no | no / no |  | w=1 (highest) | 0 |
| T0plane+T2plane | two-scan blend | T0plane+T2plane|w1 | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | -5.4 [-9.1, -0.9] * | first: +0.0 [+0.0, +0.0] / later: -1.0 [-3.6, +1.7] | 6.1 [3.2, 11.2] | -5.2 [-9.0, -0.9] * | yes / no | yes / no |  | w=1 (highest) | 0 |

## 6. Best setting per family, masks sam, all items (`families_best.csv`)

| context | family | best (in-sample, rule of 0.7) | const | score [95 %] | ip / v3b | signed ip / v3b | vs gate | vs plane | LOCO [95 %] | LOCO vs gate | G1 / G2 (in-sample) | G1 / G2 (LOCO) | G3 (real) | grid edge | folds at stock / 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | F2 estimator | plane|stock | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -10.3 [-14.3, -3.2] * | +0.0 [+0.0, +0.0] | 7.9 [3.8, 13.4] | -10.3 [-14.3, -3.2] * | yes / yes | yes / yes | no |  | 0 |
| T0 | F9 underside k | plane|stock | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -10.3 [-14.3, -3.2] * | +0.0 [+0.0, +0.0] | 7.9 [3.8, 13.4] | -10.3 [-14.3, -3.2] * | yes / yes | yes / yes | no |  | 0 |
| T0 | blend plane + carve | plane|stock | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -10.3 [-14.3, -3.2] * | +0.0 [+0.0, +0.0] | 8.1 [3.8, 15.4] | -10.1 [-13.7, -2.9] * | yes / yes | yes / yes | no |  | 0 |
| T0 | F3 x F4 (offline) | stock|hs1.5_ss0 | 2 | 13.3 [8.6, 19.0] | 13.3 / 9.4 | +8.1 / +5.0 | -4.9 [-8.7, -0.4] * | +5.4 [+0.4, +9.6] * | 14.1 [8.8, 19.0] | -4.1 [-8.1, +0.3] | no / yes | no / yes | no | hs=1.5 (highest), ss=0 (lowest) | 0 |
| T0 | P3 tau | P3|tau60 | 2 | 14.4 [10.4, 20.4] | 14.4 / 12.4 | +10.5 / +9.8 | -3.9 [-8.3, +1.2] | +6.5 [+2.3, +10.8] * | 15.5 [10.6, 20.7] | -2.7 [-6.9, +1.9] | no / yes | no / yes |  |  | 0 |
| T0 | P5 h | P5|h20 | 2 | 13.4 [10.4, 19.9] | 13.4 / 11.2 | +10.9 / +8.3 | -4.8 [-8.9, +0.0] | +5.5 [+1.3, +10.2] * | 13.4 [10.4, 19.9] | -4.8 [-8.9, +0.0] | no / yes | no / yes | yes | hh=20 (highest) | 0 |
| T2 | F2 estimator | plane|stock | 1 | 8.4 [7.1, 14.3] | 8.4 / 7.4 | -3.1 / -4.4 | -6.1 [-16.7, -1.7] * | +0.0 [+0.0, +0.0] | 8.4 [7.1, 14.3] | -6.1 [-16.7, -1.7] * | no / no | no / no | no |  | 0 |
| T2 | F9 underside k | plane|stock | 1 | 8.4 [7.1, 14.3] | 8.4 / 7.4 | -3.1 / -4.4 | -6.1 [-16.7, -1.7] * | +0.0 [+0.0, +0.0] | 9.0 [7.2, 14.3] | -5.5 [-16.2, -1.6] * | no / no | no / no | no |  | 0 |
| T2 | blend plane + carve | plane|stock | 1 | 8.4 [7.1, 14.3] | 8.4 / 7.4 | -3.1 / -4.4 | -6.1 [-16.7, -1.7] * | +0.0 [+0.0, +0.0] | 8.4 [7.1, 14.3] | -6.1 [-16.7, -1.7] * | no / no | no / no | no |  | 0 |
| T2 | F3 x F4 (offline) | stock|hs0_ss0 | 2 | 13.1 [10.9, 31.6] | 12.4 / 13.1 | +3.4 / -4.4 | -1.4 [-4.4, +7.3] | +4.7 [+0.4, +21.1] * | 13.9 [10.5, 38.1] | -0.6 [-3.5, +11.9] | no / yes | no / yes |  | hs=0 (lowest), ss=0 (lowest) | 0 |
| T2 | P3 tau | P3|tau20 | 2 | 10.3 [8.0, 14.3] | 10.3 / 8.2 | +3.6 / -0.2 | -4.2 [-15.4, -0.2] * | +1.9 [-2.4, +5.8] | 10.7 [8.2, 14.8] | -3.8 [-14.9, +0.0] | no / yes | no / no | yes |  | 0 |
| T2 | P5 h | P5|h20 | 2 | 9.8 [8.1, 14.2] | 9.8 / 8.4 | +0.5 / -0.2 | -4.7 [-16.1, -0.2] * | +1.4 [-2.4, +5.2] | 9.8 [8.1, 14.2] | -4.7 [-16.1, -0.2] * | yes / no | yes / no | yes | hh=20 (highest) | 0 |
| T2 | F5 margin x votes | stock|stock | 0 | 14.5 [10.8, 26.2] | 13.6 / 14.5 | +4.2 / -2.9 | +0.0 [+0.0, +0.0] | +6.1 [+1.7, +16.7] * | 14.5 [10.8, 26.2] | +0.0 [+0.0, +0.0] | no / yes | no / yes | yes | mk=1 (highest) | 21 |
| T2 | F5 x F3 x F4 | stock|hs0_ss0 | 2 | 13.1 [10.9, 31.6] | 12.4 / 13.1 | +3.4 / -4.4 | -1.4 [-4.4, +7.3] | +4.7 [+0.4, +21.1] * | 13.9 [10.5, 38.1] | -0.6 [-3.5, +11.9] | no / yes | no / yes |  | mk=1 (highest), hs=0 (lowest), ss=0 (lowest) | 0 |
| T6 | F2 estimator | plane|stock | 1 | 13.5 [8.7, 18.3] | 13.5 / 9.2 | -10.4 / -5.6 | -6.5 [-14.1, +4.2] | +0.0 [+0.0, +0.0] | 13.5 [8.7, 18.3] | -6.5 [-14.1, +4.2] | no / no | no / no | no |  | 0 |
| T6 | F9 underside k | plane|stock | 1 | 13.5 [8.7, 18.3] | 13.5 / 9.2 | -10.4 / -5.6 | -6.5 [-14.1, +4.2] | +0.0 [+0.0, +0.0] | 16.0 [10.2, 18.5] | -3.9 [-12.6, +5.0] | no / no | no / no | no |  | 0 |
| T6 | blend plane + carve | blend|w0.75 | 2 | 12.8 [10.6, 17.1] | 12.8 / 11.1 | -9.3 / -6.7 | -7.1 [-12.6, +2.2] | -0.7 [-3.9, +3.2] | 13.7 [10.6, 17.5] | -6.3 [-12.5, +3.1] | no / no | no / no | no |  | 0 |
| T6 | F3 x F4 (offline) | stock|hs0_ss0 | 2 | 14.8 [10.3, 26.4] | 9.7 / 14.8 | -4.9 / -8.0 | -5.2 [-8.5, +2.2] | +1.3 [-4.7, +13.6] | 21.8 [16.3, 39.0] | +1.8 [-2.5, +11.4] | no / yes | no / no |  | hs=0 (lowest), ss=0 (lowest) | 0 |
| T6 | P3 tau | P3|tau60 | 2 | 12.8 [9.3, 19.6] | 9.9 / 12.8 | -3.7 / -3.1 | -7.2 [-13.0, +0.0] | -0.7 [-6.1, +7.2] | 12.8 [9.3, 19.6] | -7.2 [-13.0, +0.0] | no / no | no / no |  |  | 0 |
| T6 | P5 h | P5|h20 | 2 | 13.0 [8.9, 19.1] | 9.5 / 13.0 | -4.1 / -3.1 | -7.0 [-13.5, -0.2] * | -0.5 [-6.4, +5.4] | 13.3 [9.1, 19.6] | -6.6 [-13.0, -0.1] * | no / yes | no / yes | yes | hh=20 (highest) | 0 |
| T6 | F5 margin x votes | stock|vf0.1 | 1 | 15.0 [10.4, 21.4] | 8.1 / 15.0 | -1.2 / -4.2 | -5.0 [-9.5, +0.0] | +1.5 [-5.4, +8.5] | 15.0 [10.4, 21.4] | -5.0 [-9.5, +0.0] | no / yes | no / yes | no | mk=1 (highest), vf=0.1 (highest) | 0 |
| T6 | F5 x F3 x F4 | stock|hs0.5_ss2_vf0.1 | 3 | 12.3 [8.4, 21.1] | 7.8 / 12.3 | -0.6 / -1.9 | -7.6 [-12.9, -0.2] * | -1.2 [-7.4, +7.2] | 14.8 [10.2, 22.4] | -5.1 [-10.4, +3.6] | yes / yes | yes / no |  | mk=1 (highest), vf=0.1 (highest), ss=2 (highest) | 0 |
| T0plane+T6carve | two-scan blend | T0plane+T6carve|w1 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -12.1 [-20.0, -1.2] * | first: +0.0 [+0.0, +0.0] / later: -5.6 [-10.4, +1.3] | 7.9 [3.8, 13.4] | -12.1 [-20.0, -1.2] * | yes / no | yes / no |  | w=1 (highest) | 0 |
| T0plane+T6gate | two-scan blend | T0plane+T6gate|w1 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -12.1 [-20.0, -1.2] * | first: +0.0 [+0.0, +0.0] / later: -5.6 [-10.4, +1.3] | 7.9 [3.8, 13.4] | -12.1 [-20.0, -1.2] * | yes / no | yes / no |  | w=1 (highest) | 0 |
| T0plane+T2plane | two-scan blend | T0plane+T2plane|w1 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -6.6 [-17.0, -2.3] * | first: +0.0 [+0.0, +0.0] / later: -0.5 [-3.9, +3.1] | 9.0 [3.8, 14.3] | -5.5 [-16.9, -1.5] * | yes / yes | yes / no |  | w=1 (highest) | 0 |

## 7. Best setting per family, masks sam, items of 20 mL and above (`families_best.csv`)

| context | family | best (in-sample, rule of 0.7) | const | score [95 %] | ip / v3b | signed ip / v3b | vs gate | vs plane | LOCO [95 %] | LOCO vs gate | G1 / G2 (in-sample) | G1 / G2 (LOCO) | G3 (real) | grid edge | folds at stock / 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | F2 estimator | plane|stock | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -7.5 [-12.9, -2.1] * | +0.0 [+0.0, +0.0] | 7.8 [3.5, 12.5] | -7.5 [-12.9, -2.1] * | yes / yes | yes / yes | no |  | 0 |
| T0 | F9 underside k | plane|stock | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -7.5 [-12.9, -2.1] * | +0.0 [+0.0, +0.0] | 8.0 [3.6, 12.5] | -7.3 [-11.4, -2.1] * | yes / yes | yes / yes | no |  | 0 |
| T0 | blend plane + carve | blend|w0.75 | 2 | 7.2 [4.9, 14.5] | 7.2 / 5.6 | +2.2 / +3.7 | -8.1 [-11.7, -3.1] * | -0.6 [-2.8, +3.0] | 8.0 [4.9, 14.5] | -7.3 [-11.6, -2.6] * | no / yes | no / yes | no |  | 0 |
| T0 | F3 x F4 (offline) | stock|hs1.5_ss0 | 2 | 11.7 [8.0, 15.8] | 11.7 / 6.8 | +8.6 / +5.9 | -3.6 [-6.2, -0.3] * | +3.9 [+0.0, +8.2] * | 11.7 [8.0, 15.8] | -3.6 [-6.2, -0.3] * | no / no | no / no | no | hs=1.5 (highest), ss=0 (lowest) | 0 |
| T0 | P3 tau | P3|tau60 | 2 | 14.6 [10.6, 19.9] | 14.6 / 12.6 | +11.5 / +10.5 | -0.7 [-4.2, +3.0] | +6.8 [+2.6, +11.9] * | 15.7 [10.6, 21.5] | +0.4 [+0.0, +3.8] | no / yes | no / yes |  |  | 4 |
| T0 | P5 h | P5|h20 | 2 | 14.1 [10.6, 18.5] | 14.1 / 10.6 | +11.5 / +9.3 | -1.2 [-5.2, +1.9] | +6.3 [+2.1, +11.4] * | 14.6 [10.6, 19.2] | -0.7 [-3.9, +2.4] | no / yes | no / yes | yes | hh=20 (highest) | 1 |
| T2 | F2 estimator | plane|stock | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | +0.0 [+0.0, +0.0] | 7.7 [6.5, 12.3] | -3.7 [-10.4, -0.1] * | no / no | no / no | no |  | 0 |
| T2 | F9 underside k | plane|stock | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | +0.0 [+0.0, +0.0] | 10.4 [7.2, 12.9] | -1.0 [-9.1, +1.8] | no / no | no / no | no |  | 0 |
| T2 | blend plane + carve | plane|stock | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | +0.0 [+0.0, +0.0] | 7.7 [6.5, 12.3] | -3.7 [-10.4, -0.1] * | no / no | no / no | no |  | 0 |
| T2 | F3 x F4 (offline) | stock|hs0.75_ss0 | 2 | 8.5 [7.3, 18.3] | 8.5 / 8.4 | -0.3 / -2.8 | -2.9 [-6.3, +4.5] | +0.9 [-1.7, +10.5] | 10.6 [6.9, 23.5] | -0.8 [-6.2, +7.4] | no / no | no / no |  | ss=0 (lowest) | 0 |
| T2 | P3 tau | P3|tau20 | 2 | 9.9 [8.0, 14.0] | 9.9 / 7.8 | +4.5 / +2.5 | -1.5 [-8.6, +0.0] | +2.3 [-2.4, +6.2] | 12.6 [8.1, 16.4] | +1.2 [-6.3, +2.7] | no / yes | no / no | yes |  | 0 |
| T2 | P5 h | P5|h20 | 2 | 9.7 [8.0, 14.0] | 9.7 / 8.0 | +1.4 / +2.5 | -1.7 [-9.5, +0.6] | +2.0 [-2.4, +5.3] | 9.7 [8.0, 14.0] | -1.7 [-9.5, +0.6] | no / no | no / no | yes | hh=20 (highest) | 0 |
| T2 | F5 margin x votes | stock|stock | 0 | 11.4 [8.4, 19.5] | 10.9 / 11.4 | +4.5 / +0.9 | +0.0 [+0.0, +0.0] | +3.7 [+0.1, +10.4] * | 11.4 [8.4, 19.5] | +0.0 [+0.0, +0.0] | no / yes | no / yes | yes | mk=1 (highest) | 18 |
| T2 | F5 x F3 x F4 | stock|hs0.75_ss0 | 2 | 8.5 [7.3, 18.3] | 8.5 / 8.4 | -0.3 / -2.8 | -2.9 [-6.3, +4.5] | +0.9 [-1.7, +10.5] | 10.6 [6.9, 23.5] | -0.8 [-6.2, +7.4] | no / no | no / no |  | mk=1 (highest), ss=0 (lowest) | 0 |
| T6 | F2 estimator | plane|stock | 1 | 12.8 [8.4, 18.3] | 12.8 / 8.9 | -12.5 / -6.2 | -8.5 [-15.7, +4.8] | +0.0 [+0.0, +0.0] | 12.8 [8.4, 18.3] | -8.5 [-15.7, +4.8] | no / no | no / no | no |  | 0 |
| T6 | F9 underside k | plane|stock | 1 | 12.8 [8.4, 18.3] | 12.8 / 8.9 | -12.5 / -6.2 | -8.5 [-15.7, +4.8] | +0.0 [+0.0, +0.0] | 17.6 [15.6, 19.8] | -3.8 [-12.0, +8.8] | no / no | no / no | no |  | 0 |
| T6 | blend plane + carve | blend|w0.75 | 2 | 11.6 [10.6, 16.1] | 11.6 / 11.0 | -9.7 / -8.0 | -9.8 [-14.6, +2.2] | -1.2 [-4.4, +3.7] | 12.1 [10.6, 17.1] | -9.3 [-14.4, +3.4] | no / no | no / no | no |  | 0 |
| T6 | F3 x F4 (offline) | stock|ss0 | 1 | 13.8 [9.6, 38.8] | 10.3 / 13.8 | -7.8 / -10.0 | -7.5 [-10.6, +10.1] | +1.0 [-5.6, +23.7] | 17.0 [12.7, 38.8] | -4.4 [-7.4, +10.2] | no / yes | no / yes |  | ss=0 (lowest) | 0 |
| T6 | P3 tau | P3|tau60 | 2 | 12.0 [8.5, 21.4] | 9.3 / 12.0 | -2.2 / -3.9 | -9.4 [-15.6, +0.1] | -0.8 [-7.0, +9.0] | 13.2 [8.5, 21.4] | -8.1 [-15.6, +0.0] | no / no | no / no |  |  | 0 |
| T6 | P5 h | P5|h20 | 2 | 12.7 [8.4, 21.4] | 9.1 / 12.7 | -4.0 / -3.9 | -8.7 [-14.9, +0.0] | -0.1 [-7.4, +6.5] | 13.2 [8.5, 21.7] | -8.1 [-14.7, +0.0] | no / no | no / no | yes | hh=20 (highest) | 0 |
| T6 | F5 margin x votes | stock|vf0.1 | 1 | 13.7 [8.4, 21.4] | 7.8 / 13.7 | -0.0 / -1.3 | -7.7 [-10.7, +0.0] | +0.8 [-7.2, +10.0] | 13.7 [8.4, 21.4] | -7.7 [-10.7, +0.0] | yes / yes | yes / yes | no | mk=1 (highest), vf=0.1 (highest) | 0 |
| T6 | F5 x F3 x F4 | stock|ss2_vf0.1 | 2 | 12.0 [7.8, 23.0] | 7.2 / 12.0 | -0.4 / -0.7 | -9.4 [-12.5, -0.1] * | -0.8 [-8.1, +11.0] | 15.3 [8.4, 23.0] | -6.0 [-9.8, +1.3] | yes / yes | no / yes |  | mk=1 (highest), vf=0.1 (highest), ss=2 (highest) | 0 |
| T0plane+T6carve | two-scan blend | T0plane+T6carve|w1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -13.6 [-21.5, -1.7] * | first: +0.0 [+0.0, +0.0] / later: -5.0 [-11.3, +0.9] | 7.8 [3.5, 12.5] | -13.6 [-21.5, -1.7] * | yes / no | yes / no |  | w=1 (highest) | 0 |
| T0plane+T6gate | two-scan blend | T0plane+T6gate|w1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -13.6 [-21.5, -1.7] * | first: +0.0 [+0.0, +0.0] / later: -5.0 [-11.3, +0.9] | 9.4 [3.5, 12.8] | -11.9 [-20.9, -1.0] * | yes / no | yes / yes |  | w=1 (highest) | 0 |
| T0plane+T2plane | two-scan blend | T0plane+T2plane|w0 | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | first: -0.1 [-2.6, +4.2] / later: +0.0 [+0.0, +0.0] | 9.3 [3.5, 12.9] | -2.1 [-9.6, +1.1] | no / no | yes / no |  | w=0 (lowest) | 0 |

## 8. Ranked list, ground-truth masks, all items (`ranked.csv`; `rule` = position among the first three candidates of the rule of 0.7 with / without G1 and G2)

**T0**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | blend|w0.75 | BL | 2 | 7.0 [4.9, 14.8] | 7.0 / 6.0 | +3.6 / +2.3 | 35 / 33 | no | yes | 0 / 1 |
| 2 | plane|stock | BL,F2,F9 | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 2 |
| 3 | plane|uk0.75 | F9 | 2 | 7.9 [5.2, 17.3] | 7.9 / 6.4 | +5.4 / +4.9 | 34 / 30 | no | yes | 0 / 3 |
| 4 | plane|uk1.25 | F9 | 2 | 8.9 [7.7, 12.3] | 8.9 / 7.7 | -4.2 / -5.6 | 26 / 25 | no | no | 0 / 0 |
| 5 | blend|w0.5 | BL | 2 | 9.4 [5.7, 18.1] | 9.4 / 8.4 | +7.1 / +5.4 | 37 / 39 | no | yes | 0 / 0 |
| 6 | plane|uk0.5 | F9 | 2 | 11.2 [8.6, 19.4] | 11.2 / 10.8 | +11.0 / +10.0 | 39 / 36 | no | yes | 0 / 0 |
| 7 | stock|hs1.5_ss0 | F34 | 2 | 11.8 [8.1, 17.0] | 11.8 / 8.7 | +8.1 / +4.7 | 42 / 43 | no | yes | 0 / 0 |
| 8 | carve|hs1.5_ss0 | F34 | 3 | 12.1 [8.2, 19.1] | 12.1 / 10.4 | +8.3 / +4.8 | 42 / 43 | no | no | 0 / 0 |
| 9 | blend|w0.25 | BL | 2 | 12.3 [7.6, 20.7] | 12.3 / 10.6 | +10.1 / +8.1 | 40 / 43 | no | no | 0 / 0 |
| 10 | P3|tau80 | P3 | 2 | 12.4 [9.0, 19.1] | 12.4 / 11.0 | +10.7 / +8.2 | 36 / 29 | no | no | 0 / 0 |
| 11 | stock|hs1.5_ss0.5 | F34 | 2 | 12.4 [8.3, 16.0] | 12.4 / 9.0 | +8.9 / +6.2 | 41 / 45 | no | yes | 0 / 0 |

**T2**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | plane|uk0.75 | F9 | 2 | 7.2 [5.2, 10.9] | 7.2 / 5.8 | +3.2 / +1.8 | 31 / 23 | no | no | 0 / 1 |
| 2 | plane|stock | BL,F2,F9 | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | 26 / 22 | no | no | 0 / 2 |
| 3 | plane|uk0.5 | F9 | 2 | 8.3 [6.2, 16.7] | 8.3 / 8.0 | +8.1 / +6.4 | 35 / 27 | no | yes | 0 / 3 |
| 4 | P5|h20 | P5 | 2 | 9.0 [7.2, 12.1] | 8.5 / 9.0 | +3.8 / +1.5 | 26 / 22 | no | no | 0 / 0 |
| 5 | P3|tau20 | P3 | 2 | 9.2 [8.3, 13.4] | 8.7 / 9.2 | +4.5 / +1.5 | 26 / 23 | no | yes | 0 / 0 |
| 6 | P3|tau60 | P3 | 2 | 9.2 [8.4, 15.6] | 8.8 / 9.2 | +4.4 / +1.5 | 26 / 22 | no | no | 0 / 0 |
| 7 | plane|uk1.25 | F9 | 2 | 9.4 [7.9, 12.8] | 8.8 / 9.4 | -5.3 / -7.1 | 23 / 21 | no | no | 0 / 0 |
| 8 | blend|w0.75 | BL | 2 | 9.7 [6.6, 13.2] | 7.4 / 9.7 | +1.0 / -4.6 | 26 / 27 | no | no | 0 / 0 |
| 9 | P3|tau40 | P3 | 2 | 9.9 [8.4, 15.6] | 8.8 / 9.9 | +4.6 / +2.6 | 26 / 22 | no | no | 0 / 0 |
| 10 | P3|tau80 | P3 | 2 | 9.9 [8.4, 14.5] | 8.8 / 9.9 | +4.1 / +1.5 | 26 / 22 | no | no | 0 / 0 |
| 11 | P3|tau30 | P3 | 2 | 10.3 [8.4, 13.6] | 8.7 / 10.3 | +4.4 / +2.6 | 26 / 22 | no | no | 0 / 0 |

**T6**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | stock|hs0.25_ss0 | F34,F5F34 | 2 | 8.1 [6.4, 13.9] | 7.7 / 8.1 | -2.9 / -3.4 | 25 / 51 | no | yes | 0 / 1 |
| 2 | stock|hs0.5_ss0 | F34,F5F34 | 2 | 8.4 [6.8, 14.0] | 7.2 / 8.4 | -4.0 / -4.1 | 23 / 52 | no | yes | 0 / 0 |
| 3 | stock|hs0.25_ss0_mk0.5_vf0.1 | F5F34 | 4 | 8.5 [6.5, 17.3] | 7.2 / 8.5 | -0.7 / -1.8 | 29 / 54 | yes | yes | 1 / 0 |
| 4 | stock|hs1.5_ss0.5_mk0.25_vf0.1 | F5F34 | 4 | 8.5 [6.1, 18.0] | 7.1 / 8.5 | -2.4 / -3.2 | 28 / 59 | no | yes | 0 / 0 |
| 5 | stock|hs1.5_ss0.5_mk0.5_vf0.1 | F5F34 | 4 | 8.6 [6.6, 17.9] | 6.8 / 8.6 | -1.7 / -2.4 | 29 / 52 | no | yes | 0 / 0 |
| 6 | stock|ss0.5_mk0.75 | F5F34 | 2 | 8.6 [7.1, 16.5] | 7.6 / 8.6 | -1.7 / -3.1 | 25 / 54 | no | yes | 0 / 3 |
| 7 | stock|ss0.5 | F34,F5F34 | 1 | 8.6 [6.7, 15.5] | 7.1 / 8.6 | -2.1 / -3.1 | 24 / 52 | no | yes | 0 / 2 |
| 8 | stock|hs0_ss0 | F34,F5F34 | 2 | 8.7 [6.3, 14.1] | 7.3 / 8.7 | -1.6 / -2.8 | 23 / 51 | no | yes | 0 / 0 |
| 9 | stock|hs0.5_ss0_mk0.5_vf0.1 | F5F34 | 4 | 8.9 [6.7, 16.7] | 6.9 / 8.9 | -1.3 / -2.4 | 27 / 55 | no | yes | 0 / 0 |
| 10 | stock|hs0_ss0_mk0.5_vf0.1 | F5F34 | 4 | 8.9 [6.1, 16.7] | 7.1 / 8.9 | -0.2 / -0.7 | 30 / 53 | yes | yes | 0 / 0 |
| 11 | stock|hs1.5_ss2_vf0.1 | F5F34 | 3 | 9.1 [5.9, 17.2] | 6.4 / 9.1 | -1.0 / -0.2 | 27 / 42 | yes | yes | 3 / 0 |

**T0plane+T6carve**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6carve|w1 | TS | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 1 |
| 2 | T0plane+T6carve|w0.75 | TS | 2 | 8.4 [5.1, 12.5] | 8.4 / 6.6 | +1.2 / +0.1 | 27 / 26 | yes | no | 0 / 2 |
| 3 | T0plane+T6carve|w0.5 | TS | 2 | 9.6 [6.6, 17.2] | 9.3 / 9.6 | +3.8 / +0.8 | 29 / 32 | no | no | 0 / 3 |
| 4 | stock|stock | TS | 0 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | 27 / 47 | yes | yes | 1 / 0 |
| 5 | T0plane+T6carve|w0.25 | TS | 2 | 13.1 [9.1, 19.1] | 9.1 / 13.1 | +4.8 / +3.0 | 31 / 38 | no | no | 0 / 0 |
| 6 | T0plane+T6carve|w0 | TS | 1 | 15.3 [10.2, 21.1] | 10.4 / 15.3 | +4.2 / +5.0 | 32 / 47 | no | no | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 0 |
| 0 | T6plane|ref | REF | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | 22 / 32 | no | no | 0 / 0 |

**T0plane+T6gate**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6gate|w0.5 | TS | 2 | 6.8 [5.4, 15.6] | 6.3 / 6.8 | +0.8 / +0.5 | 27 / 29 | yes | yes | 1 / 1 |
| 2 | T0plane+T6gate|w0.75 | TS | 2 | 7.2 [4.5, 10.7] | 7.2 / 5.4 | +0.0 / -0.8 | 27 / 23 | yes | no | 0 / 2 |
| 3 | T0plane+T6gate|w1 | TS | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 3 |
| 4 | T0plane+T6gate|w0.25 | TS | 2 | 10.1 [6.6, 13.8] | 6.7 / 10.1 | +0.7 / +0.9 | 25 / 38 | yes | yes | 2 / 0 |
| 5 | stock|stock | TS | 0 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | 27 / 47 | yes | yes | 3 / 0 |
| 6 | T0plane+T6gate|w0 | TS | 1 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | 27 / 47 | yes | yes | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 0 |
| 0 | T6plane|ref | REF | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | 22 / 32 | no | no | 0 / 0 |

**T0plane+T2plane**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T2plane|w1 | TS | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 2 |
| 2 | T0plane+T2plane|w0 | TS | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | 26 / 22 | no | no | 0 / 1 |
| 3 | T0plane+T2plane|w0.25 | TS | 2 | 7.9 [6.0, 12.4] | 7.9 / 6.4 | -0.8 / -1.2 | 27 / 24 | yes | no | 0 / 3 |
| 4 | T0plane+T2plane|w0.75 | TS | 2 | 8.3 [4.6, 12.5] | 8.3 / 5.5 | -0.3 / -0.6 | 28 / 25 | yes | no | 0 / 0 |
| 5 | T0plane+T2plane|w0.5 | TS | 2 | 8.4 [4.8, 12.3] | 8.4 / 5.6 | -0.7 / -0.3 | 27 / 23 | yes | no | 0 / 0 |
| 6 | stock|stock | TS | 0 | 13.2 [8.9, 21.7] | 9.4 / 13.2 | +4.5 / -3.6 | 31 / 56 | no | yes | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | 30 / 27 | yes | no | 0 / 0 |
| 0 | T2plane|ref | REF | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | 26 / 22 | no | no | 0 / 0 |

## 9. Ranked list, ground-truth masks, items of 20 mL and above (`ranked.csv`; `rule` = position among the first three candidates of the rule of 0.7 with / without G1 and G2)

**T0**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | blend|w0.75 | BL | 2 | 5.9 [4.4, 10.6] | 5.9 / 4.9 | +4.3 / +4.2 | 33 / 26 | no | yes | 0 / 2 |
| 2 | plane|stock | BL,F2,F9 | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 1 |
| 3 | plane|uk0.75 | F9 | 2 | 7.4 [4.4, 12.7] | 7.4 / 6.2 | +5.7 / +5.2 | 34 / 30 | no | yes | 0 / 3 |
| 4 | blend|w0.5 | BL | 2 | 8.0 [5.1, 13.5] | 8.0 / 6.7 | +7.9 / +6.7 | 36 / 28 | no | yes | 0 / 0 |
| 5 | plane|uk1.25 | F9 | 2 | 8.8 [7.6, 11.9] | 8.8 / 7.0 | -3.9 / -4.4 | 24 / 21 | no | no | 0 / 0 |
| 6 | stock|hs1.5_ss0 | F34 | 2 | 9.7 [6.6, 14.9] | 9.7 / 6.4 | +9.1 / +5.5 | 38 / 26 | no | no | 0 / 0 |
| 7 | plane|uk0.5 | F9 | 2 | 11.0 [8.0, 17.4] | 11.0 / 10.2 | +11.0 / +10.2 | 39 / 35 | no | yes | 0 / 0 |
| 8 | blend|w0.25 | BL | 2 | 11.4 [7.1, 17.8] | 11.4 / 9.7 | +11.1 / +9.7 | 40 / 30 | no | no | 0 / 0 |
| 9 | carve|hs1.5_ss0 | F34 | 3 | 11.6 [7.5, 15.9] | 11.6 / 6.9 | +9.7 / +5.7 | 38 / 28 | no | no | 0 / 0 |
| 10 | stock|hs1.5_ss0.5 | F34 | 2 | 11.7 [8.0, 15.5] | 11.7 / 8.0 | +10.2 / +7.5 | 39 / 28 | no | yes | 0 / 0 |
| 11 | stock|ss0 | F34 | 1 | 11.7 [8.6, 18.6] | 11.7 / 8.1 | +11.0 / +8.1 | 41 / 29 | no | yes | 0 / 0 |

**T2**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | plane|uk0.75 | F9 | 2 | 6.4 [4.0, 10.1] | 6.4 / 5.5 | +2.5 / +1.9 | 28 / 24 | no | no | 0 / 1 |
| 2 | plane|uk0.5 | F9 | 2 | 6.8 [5.5, 14.1] | 6.5 / 6.8 | +6.3 / +6.4 | 33 / 29 | no | yes | 0 / 3 |
| 3 | plane|stock | BL,F2,F9 | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | 23 / 22 | no | no | 0 / 2 |
| 4 | blend|w0.5 | BL | 2 | 7.4 [5.9, 11.2] | 6.3 / 7.4 | +3.1 / +0.3 | 21 / 25 | no | yes | 0 / 0 |
| 5 | blend|w0.75 | BL | 2 | 7.4 [5.5, 11.0] | 5.9 / 7.4 | +0.6 / -2.1 | 22 / 19 | no | no | 0 / 0 |
| 6 | carve|hs0.5_ss0_mk0.25 | F5F34 | 4 | 8.1 [7.5, 19.4] | 7.4 / 8.1 | -3.9 / -7.6 | 16 / 37 | no | no | 0 / 0 |
| 7 | stock|hs0.5_ss0_mk0.25 | F5F34 | 3 | 8.1 [7.5, 22.4] | 7.4 / 8.1 | -3.9 / -7.6 | 16 / 37 | no | no | 0 / 0 |
| 8 | carve|hs0.5_ss0_mk0.25_vf0 | F5F34 | 5 | 8.1 [7.5, 19.4] | 7.4 / 8.1 | -3.9 / -7.6 | 16 / 37 | no | no | 0 / 0 |
| 9 | stock|hs0.5_ss0_mk0.25_vf0 | F5F34 | 4 | 8.1 [7.5, 22.4] | 7.4 / 8.1 | -3.9 / -7.6 | 16 / 37 | no | no | 0 / 0 |
| 10 | carve|hs0.5_ss0_mk0.5 | F5F34 | 4 | 8.3 [7.1, 20.1] | 7.3 / 8.3 | -2.8 / -6.4 | 15 / 34 | no | no | 0 / 0 |
| 11 | stock|hs0.5_ss0_mk0.5 | F5F34 | 3 | 8.3 [7.1, 20.1] | 7.3 / 8.3 | -2.8 / -6.4 | 15 / 34 | no | no | 0 / 0 |

**T6**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | stock|hs0.5_ss0 | F34,F5F34 | 2 | 7.0 [5.9, 13.9] | 6.8 / 7.0 | -2.6 / -2.9 | 14 / 45 | no | yes | 0 / 1 |
| 2 | stock|hs0.25_ss0 | F34,F5F34 | 2 | 7.2 [5.2, 13.4] | 6.7 / 7.2 | -1.7 / -2.7 | 14 / 45 | no | yes | 0 / 2 |
| 3 | stock|hs1.5_ss0.5_vf0.1 | F5F34 | 3 | 7.9 [5.5, 16.8] | 5.7 / 7.9 | +0.5 / +1.0 | 13 / 43 | yes | yes | 2 / 0 |
| 4 | stock|hs0.75_ss0_mk0.75_vf0.1 | F5F34 | 4 | 7.9 [5.6, 16.5] | 6.7 / 7.9 | +1.3 / +1.5 | 15 / 45 | yes | yes | 0 / 0 |
| 5 | stock|ss0.5 | F34,F5F34 | 1 | 8.0 [6.0, 13.9] | 6.7 / 8.0 | -1.2 / -2.7 | 13 / 47 | no | yes | 0 / 3 |
| 6 | stock|hs1.5_ss0.5 | F34,F5F34 | 2 | 8.0 [5.9, 14.8] | 6.7 / 8.0 | -2.5 / -2.9 | 15 / 48 | no | yes | 0 / 0 |
| 7 | stock|hs0.75_ss0 | F34,F5F34 | 2 | 8.0 [6.0, 14.8] | 6.7 / 8.0 | -3.4 / -3.2 | 14 / 45 | no | yes | 0 / 0 |
| 8 | stock|hs0_ss0 | F34,F5F34 | 2 | 8.0 [5.7, 13.0] | 6.7 / 8.0 | -0.5 / -2.1 | 15 / 45 | no | yes | 0 / 0 |
| 9 | stock|hs1.5_vf0.1 | F5F34 | 2 | 8.0 [5.1, 16.6] | 6.0 / 8.0 | +0.2 / +1.5 | 14 / 42 | yes | yes | 1 / 0 |
| 10 | stock|hs1.5_ss1.5_vf0.1 | F5F34 | 3 | 8.0 [5.3, 16.6] | 5.9 / 8.0 | -0.3 / +1.5 | 14 / 42 | yes | yes | 3 / 0 |
| 11 | stock|hs0_ss0_mk0.75 | F5F34 | 3 | 8.0 [6.1, 15.2] | 7.5 / 8.0 | -3.6 / -3.2 | 14 / 46 | no | yes | 0 / 0 |

**T0plane+T6carve**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6carve|w1 | TS | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 1 |
| 2 | T0plane+T6carve|w0.75 | TS | 2 | 7.1 [4.0, 10.3] | 7.1 / 4.9 | +2.3 / +0.4 | 23 / 22 | no | no | 0 / 2 |
| 3 | T0plane+T6carve|w0.5 | TS | 2 | 8.8 [5.6, 13.3] | 8.1 / 8.8 | +4.4 / +1.9 | 22 / 29 | no | no | 0 / 3 |
| 4 | stock|stock | TS | 0 | 9.8 [5.8, 16.9] | 6.6 / 9.8 | +1.2 / +1.5 | 14 / 46 | yes | yes | 1 / 0 |
| 5 | T0plane+T6carve|w0.25 | TS | 2 | 11.6 [7.4, 15.9] | 7.7 / 11.6 | +4.9 / +3.3 | 21 / 36 | no | no | 0 / 0 |
| 6 | T0plane+T6carve|w0 | TS | 1 | 12.7 [9.8, 19.3] | 9.4 / 12.7 | +4.7 / +5.4 | 22 / 46 | no | no | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 0 |
| 0 | T6plane|ref | REF | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | 20 / 25 | no | no | 0 / 0 |

**T0plane+T6gate**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6gate|w0.75 | TS | 2 | 5.6 [3.8, 10.0] | 5.6 / 4.5 | +2.1 / -0.2 | 21 / 20 | no | no | 0 / 2 |
| 2 | T0plane+T6gate|w1 | TS | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 1 |
| 3 | T0plane+T6gate|w0.5 | TS | 2 | 6.0 [5.2, 10.4] | 6.0 / 5.3 | +1.6 / +0.6 | 15 / 29 | yes | yes | 1 / 3 |
| 4 | T0plane+T6gate|w0.25 | TS | 2 | 7.3 [5.5, 13.8] | 6.1 / 7.3 | +1.2 / +1.5 | 14 / 36 | yes | yes | 2 / 0 |
| 5 | stock|stock | TS | 0 | 9.8 [5.8, 16.9] | 6.6 / 9.8 | +1.2 / +1.5 | 14 / 46 | yes | yes | 3 / 0 |
| 6 | T0plane+T6gate|w0 | TS | 1 | 9.8 [5.8, 16.9] | 6.6 / 9.8 | +1.2 / +1.5 | 14 / 46 | yes | yes | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 0 |
| 0 | T6plane|ref | REF | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | 20 / 25 | no | no | 0 / 0 |

**T0plane+T2plane**

| rank | configuration | families | const | score [95 %] | ip / v3b | signed ip / v3b | p90 ip / v3b | G1 | G2 | rule (guarded / not) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T2plane|w1 | TS | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 1 |
| 2 | T0plane+T2plane|w0.25 | TS | 2 | 6.6 [4.8, 11.4] | 6.6 / 6.1 | -1.1 / -0.9 | 24 / 22 | yes | no | 0 / 2 |
| 3 | T0plane+T2plane|w0 | TS | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | 23 / 22 | no | no | 0 / 3 |
| 4 | T0plane+T2plane|w0.5 | TS | 2 | 7.1 [4.4, 11.4] | 7.1 / 4.9 | -0.5 / -0.1 | 25 / 21 | yes | no | 0 / 0 |
| 5 | T0plane+T2plane|w0.75 | TS | 2 | 7.5 [3.3, 10.4] | 7.5 / 5.0 | +0.1 / -0.1 | 28 / 23 | yes | no | 0 / 0 |
| 6 | stock|stock | TS | 0 | 11.3 [8.3, 13.6] | 8.7 / 11.3 | +4.7 / +2.3 | 23 / 25 | no | yes | 0 / 0 |
| 0 | T0plane|ref | REF | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | 29 / 24 | yes | no | 0 / 0 |
| 0 | T2plane|ref | REF | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | 23 / 22 | no | no | 0 / 0 |

## 10. Guard G3 on the four real cells for every F5 knob set (hidden = shell = 1; `g3_f5_sets.csv`; error in % against the weighed truth, A = scan 20261017_212836, B = scan 20261017_213105)

| configuration | G3 | worst excess over stock (points) | kiwi (A) | sweet potato (A) | sweet potato (B) | kiwi (B) |
|---|---|---|---|---|---|---|
| stock\|vf0 | no | 6.75 | 3.4 | 9.1 | 2.1 | 2.4 |
| carve\|vf0 | no | 6.75 | 3.4 | 9.1 | 2.1 | 2.4 |
| stock\|vf0.1 | no | 4.95 | 14.1 | 6.1 | 0.5 | 0.5 |
| carve\|vf0.1 | no | 4.95 | 14.1 | 6.1 | 0.5 | 0.5 |
| stock\|mk0.75_vf0 | no | 6.34 | 2.8 | 8.7 | 1.0 | 4.6 |
| carve\|mk0.75_vf0 | no | 6.34 | 2.8 | 8.7 | 1.0 | 4.6 |
| stock\|mk0.75 | yes | 0.38 | 9.4 | 2.7 | 0.9 | 0.9 |
| carve\|mk0.75 | yes | 0.38 | 9.4 | 2.7 | 0.9 | 0.9 |
| stock\|mk0.75_vf0.1 | no | 4.78 | 14.0 | 6.2 | 0.4 | 0.5 |
| carve\|mk0.75_vf0.1 | no | 4.78 | 14.0 | 6.2 | 0.4 | 0.5 |
| stock\|mk0.5_vf0 | no | 6.21 | 2.5 | 8.6 | 1.5 | 6.0 |
| carve\|mk0.5_vf0 | no | 6.21 | 2.5 | 8.6 | 1.5 | 6.0 |
| stock\|mk0.5 | no | 2.36 | 9.9 | 3.1 | 0.4 | 2.9 |
| carve\|mk0.5 | no | 2.36 | 9.9 | 3.1 | 0.4 | 2.9 |
| stock\|mk0.5_vf0.1 | no | 5.08 | 14.3 | 6.4 | 0.1 | 1.5 |
| carve\|mk0.5_vf0.1 | no | 5.08 | 14.3 | 6.4 | 0.1 | 1.5 |
| stock\|mk0.25_vf0 | no | 6.73 | 2.4 | 8.3 | 2.9 | 7.2 |
| carve\|mk0.25_vf0 | no | 6.73 | 2.4 | 8.3 | 2.9 | 7.2 |
| stock\|mk0.25 | no | 4.22 | 10.3 | 3.1 | 2.4 | 4.7 |
| carve\|mk0.25 | no | 4.22 | 10.3 | 3.1 | 2.4 | 4.7 |
| stock\|mk0.25_vf0.1 | no | 5.14 | 14.3 | 6.5 | 1.6 | 3.5 |
| carve\|mk0.25_vf0.1 | no | 5.14 | 14.3 | 6.5 | 1.6 | 3.5 |
| shipped gate (stock) |  |  | 9.2 | 2.4 | 1.3 | 0.5 |

## 11. The whole procedure over every configuration of a context (information, nothing is chosen; `union_loco.csv`)

| masks | context | pop | configs | LOCO without guards | vs gate | LOCO with G1 / G2 | folds not stock (guarded) |
|---|---|---|---|---|---|---|---|
| gt | T0 | all | 89 | 8.5 [5.1, 14.8] | -7.6 [-10.9, -2.4] * | 16.1 | 1 |
| gt | T0 | ge20 | 89 | 6.8 [4.5, 11.6] | -6.2 [-12.1, -3.5] * | 12.9 | 1 |
| gt | T2 | all | 749 | 9.9 [6.4, 12.5] | -3.3 [-10.8, +0.5] | 13.2 | 0 |
| gt | T2 | ge20 | 749 | 8.4 [6.0, 11.9] | -2.9 [-6.1, +1.3] | 11.0 | 11 |
| gt | T6 | all | 749 | 11.5 [9.3, 16.1] | +0.8 [-3.8, +4.0] | 11.6 | 21 |
| gt | T6 | ge20 | 749 | 9.3 [7.0, 13.9] | -0.5 [-5.2, +3.2] | 10.2 | 18 |
| gt | T0plane+T6carve | all | 9 | 7.7 [4.1, 12.1] | -3.0 [-10.1, +2.8] | 10.7 | 0 |
| gt | T0plane+T6carve | ge20 | 9 | 5.9 [3.1, 11.2] | -3.9 [-10.5, +2.1] | 9.8 | 0 |
| gt | T0plane+T6gate | all | 9 | 7.3 [5.2, 11.6] | -3.4 [-8.1, +0.8] | 6.6 | 21 |
| gt | T0plane+T6gate | ge20 | 9 | 6.6 [5.3, 11.2] | -3.2 [-8.0, +1.9] | 6.4 | 17 |
| gt | T0plane+T2plane | all | 9 | 8.4 [4.7, 12.0] | -4.8 [-11.4, -0.3] * | 13.6 | 1 |
| gt | T0plane+T2plane | ge20 | 9 | 6.1 [3.2, 11.2] | -5.2 [-9.0, -0.9] * | 11.8 | 1 |

## 12. The short list with the chain's SAM masks (`sam_shortlist.csv`)

| context | pop | config | rule | changes | gt_masks_score | score | score_lo | score_hi | median_ip | median_v3b | signed_ip | signed_v3b | d_gate | d_gate_lo | d_gate_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | all | blend|w0.75 | unguarded #1 | 2 | 6.97 | 8.07 | 5.36 | 15.38 | 8.07 | 5.67 | 2.99 | 3.17 | -10.15 | -12.83 | -4.11 |
| T0 | all | plane|stock | unguarded #2 | 1 | 7.67 | 7.90 | 3.77 | 13.41 | 7.90 | 5.59 | -0.17 | 0.43 | -10.32 | -14.35 | -3.15 |
| T0 | all | plane|uk0.75 | unguarded #3 | 2 | 7.89 | 7.95 | 5.77 | 17.07 | 7.95 | 7.55 | 4.42 | 5.77 | -10.28 | -12.19 | -4.00 |
| T0 | all | stock|stock | reference | 0 | 16.09 | 18.22 | 11.16 | 23.90 | 18.22 | 13.59 | 12.55 | 10.39 | 0.00 | 0.00 | 0.00 |
| T0 | ge20 | plane|stock | unguarded #1 | 1 | 5.90 | 7.78 | 3.45 | 12.46 | 7.78 | 4.82 | -0.16 | 0.65 | -7.52 | -12.88 | -2.10 |
| T0 | ge20 | blend|w0.75 | unguarded #2 | 2 | 5.85 | 7.16 | 4.91 | 14.48 | 7.16 | 5.57 | 2.17 | 3.69 | -8.14 | -11.75 | -3.09 |
| T0 | ge20 | plane|uk0.75 | unguarded #3 | 2 | 7.39 | 7.70 | 5.55 | 13.58 | 7.70 | 7.16 | 4.33 | 5.89 | -7.60 | -10.82 | -3.18 |
| T0 | ge20 | stock|stock | reference | 0 | 12.92 | 15.30 | 10.57 | 21.49 | 15.30 | 12.59 | 12.69 | 10.58 | 0.00 | 0.00 | 0.00 |
| T2 | all | plane|uk0.75 | unguarded #1 | 2 | 7.15 | 8.77 | 5.20 | 12.83 | 8.77 | 6.17 | 1.82 | -0.38 | -5.72 | -17.23 | -2.08 |
| T2 | all | plane|stock | unguarded #2 | 1 | 7.71 | 8.40 | 7.06 | 14.28 | 8.40 | 7.43 | -3.08 | -4.36 | -6.09 | -16.66 | -1.73 |
| T2 | all | plane|uk0.5 | unguarded #3 | 2 | 8.33 | 8.59 | 7.16 | 14.83 | 8.59 | 8.49 | 6.97 | 3.83 | -5.90 | -16.03 | -1.02 |
| T2 | all | stock|stock | reference | 0 | 13.18 | 14.49 | 10.77 | 26.21 | 13.59 | 14.49 | 4.19 | -2.90 | 0.00 | 0.00 | 0.00 |
| T2 | ge20 | stock|hs1.5 | guarded #1 | 1 | 9.92 | 10.71 | 8.97 | 16.07 | 10.71 | 9.45 | -0.26 | -1.05 | -0.70 | -3.81 | 1.35 |
| T2 | ge20 | stock|hs1.5_vf0 | guarded #2 | 2 | 9.92 | 10.71 | 8.97 | 16.07 | 10.71 | 9.45 | -0.26 | -1.05 | -0.70 | -3.81 | 1.35 |
| T2 | ge20 | plane|uk0.75 | unguarded #1 | 2 | 6.45 | 8.73 | 5.01 | 12.33 | 8.73 | 5.06 | 1.75 | -0.08 | -2.69 | -10.73 | -0.59 |
| T2 | ge20 | plane|stock | unguarded #2 | 1 | 6.90 | 7.67 | 6.54 | 12.32 | 7.67 | 6.31 | -3.19 | -4.17 | -3.74 | -10.43 | -0.08 |
| T2 | ge20 | plane|uk0.5 | unguarded #3 | 2 | 6.80 | 8.57 | 6.16 | 12.61 | 8.57 | 8.20 | 4.95 | 4.17 | -2.84 | -10.57 | 0.66 |
| T2 | ge20 | stock|stock | reference | 0 | 11.31 | 11.41 | 8.43 | 19.48 | 10.85 | 11.41 | 4.52 | 0.92 | 0.00 | 0.00 | 0.00 |
| T6 | all | stock|hs0.25_ss0_mk0.5_vf0.1 | guarded #1 | 4 | 8.50 | 16.21 | 10.22 | 24.61 | 9.00 | 16.21 | -3.95 | -7.49 | -3.75 | -8.12 | 1.85 |
| T6 | all | blend|w0.75 | guarded #2 | 2 | 9.15 | 12.82 | 10.57 | 17.06 | 12.82 | 11.15 | -9.33 | -6.71 | -7.15 | -12.57 | 2.15 |
| T6 | all | stock|hs1.5_ss2_vf0.1 | guarded #3 | 3 | 9.09 | 16.67 | 10.33 | 20.23 | 9.77 | 16.67 | -4.46 | -6.68 | -3.30 | -8.97 | 1.94 |
| T6 | all | stock|hs0.25_ss0 | unguarded #1 | 2 | 8.06 | 15.20 | 11.52 | 28.83 | 10.25 | 15.20 | -6.58 | -8.23 | -4.77 | -8.16 | 3.32 |
| T6 | all | stock|ss0.5 | unguarded #2 | 1 | 8.64 | 15.76 | 12.57 | 29.68 | 10.51 | 15.76 | -7.59 | -9.48 | -4.21 | -7.32 | 4.51 |
| T6 | all | stock|ss0.5_mk0.75 | unguarded #3 | 2 | 8.61 | 16.82 | 11.26 | 31.56 | 10.73 | 16.82 | -7.99 | -8.06 | -3.14 | -6.27 | 6.18 |
| T6 | all | stock|stock | reference | 0 | 10.65 | 19.97 | 11.46 | 27.42 | 9.74 | 19.97 | -3.84 | -6.91 | 0.00 | 0.00 | 0.00 |
| T6 | ge20 | stock|hs1.5_vf0.1 | guarded #1 | 2 | 7.98 | 15.58 | 8.38 | 22.37 | 7.76 | 15.58 | -3.15 | -2.81 | -5.77 | -9.62 | 0.00 |
| T6 | ge20 | stock|hs1.5_ss0.5_vf0.1 | guarded #2 | 3 | 7.85 | 14.67 | 8.38 | 22.96 | 7.59 | 14.67 | -1.83 | -4.14 | -6.68 | -9.93 | 0.00 |
| T6 | ge20 | stock|hs1.5_ss1.5_vf0.1 | guarded #3 | 3 | 7.98 | 15.83 | 8.38 | 21.07 | 7.86 | 15.83 | -2.80 | -2.17 | -5.53 | -9.93 | 0.00 |
| T6 | ge20 | stock|hs0.5_ss0 | unguarded #1 | 2 | 7.04 | 14.11 | 8.58 | 34.91 | 9.57 | 14.11 | -6.75 | -7.63 | -7.25 | -10.21 | 7.15 |
| T6 | ge20 | stock|hs0.25_ss0 | unguarded #2 | 2 | 7.20 | 14.69 | 8.38 | 34.63 | 10.02 | 14.69 | -4.89 | -6.35 | -6.67 | -9.64 | 5.05 |
| T6 | ge20 | stock|ss0.5 | unguarded #3 | 1 | 7.98 | 15.59 | 9.58 | 32.89 | 9.58 | 15.59 | -6.72 | -6.58 | -5.77 | -8.27 | 4.55 |
| T6 | ge20 | stock|stock | reference | 0 | 9.79 | 21.36 | 9.67 | 29.55 | 8.63 | 21.36 | -2.49 | -4.73 | 0.00 | 0.00 | 0.00 |
| T0plane+T6carve | all | stock|stock | guarded #1 | 0 | 10.65 | 19.97 | 11.46 | 27.42 | 9.74 | 19.97 | -3.84 | -6.91 | 0.00 | 0.00 | 0.00 |
| T0plane+T6carve | all | T0plane+T6carve|w1 | unguarded #1 | 1 | 7.67 | 7.90 | 3.77 | 13.41 | 7.90 | 5.59 | -0.17 | 0.43 | -12.07 | -19.95 | -1.22 |
| T0plane+T6carve | all | T0plane+T6carve|w0.75 | unguarded #2 | 2 | 8.35 | 9.73 | 6.32 | 13.66 | 9.73 | 5.80 | -1.06 | -1.00 | -10.24 | -17.85 | -0.90 |
| T0plane+T6carve | all | T0plane+T6carve|w0.5 | unguarded #3 | 2 | 9.55 | 12.84 | 9.79 | 16.07 | 10.95 | 12.84 | -1.05 | -2.03 | -7.12 | -12.72 | 0.06 |
| T0plane+T6carve | ge20 | stock|stock | guarded #1 | 0 | 9.79 | 21.36 | 9.67 | 29.55 | 8.63 | 21.36 | -2.49 | -4.73 | 0.00 | 0.00 | 0.00 |
| T0plane+T6carve | ge20 | T0plane+T6carve|w1 | unguarded #1 | 1 | 5.90 | 7.78 | 3.45 | 12.46 | 7.78 | 4.82 | -0.16 | 0.65 | -13.57 | -21.50 | -1.66 |
| T0plane+T6carve | ge20 | T0plane+T6carve|w0.75 | unguarded #2 | 2 | 7.14 | 9.43 | 5.32 | 13.22 | 9.43 | 5.28 | -0.42 | -1.35 | -11.93 | -20.12 | -0.47 |
| T0plane+T6carve | ge20 | T0plane+T6carve|w0.5 | unguarded #3 | 2 | 8.81 | 11.13 | 8.99 | 15.75 | 10.65 | 11.13 | 0.71 | -1.35 | -10.23 | -14.97 | 1.11 |
| T0plane+T6gate | all | T0plane+T6gate|w0.5 | guarded #1 | 2 | 6.85 | 12.84 | 6.71 | 16.07 | 10.19 | 12.84 | -2.30 | -4.06 | -7.12 | -13.35 | -0.68 |
| T0plane+T6gate | all | T0plane+T6gate|w0.25 | guarded #2 | 2 | 10.12 | 16.93 | 10.54 | 19.73 | 8.13 | 16.93 | -2.80 | -5.66 | -3.04 | -7.44 | 0.88 |
| T0plane+T6gate | all | stock|stock | guarded #3 | 0 | 10.65 | 19.97 | 11.46 | 27.42 | 9.74 | 19.97 | -3.84 | -6.91 | 0.00 | 0.00 | 0.00 |
| T0plane+T6gate | all | T0plane+T6gate|w0.75 | unguarded #2 | 2 | 7.17 | 9.43 | 5.27 | 12.79 | 9.43 | 5.30 | -2.32 | -2.22 | -10.54 | -18.46 | -2.24 |
| T0plane+T6gate | all | T0plane+T6gate|w1 | unguarded #3 | 1 | 7.67 | 7.90 | 3.77 | 13.41 | 7.90 | 5.59 | -0.17 | 0.43 | -12.07 | -19.95 | -1.22 |
| T0plane+T6gate | ge20 | T0plane+T6gate|w0.5 | guarded #1 | 2 | 5.99 | 11.13 | 5.48 | 15.75 | 6.49 | 11.13 | -2.09 | -2.70 | -10.23 | -15.75 | -2.34 |
| T0plane+T6gate | ge20 | T0plane+T6gate|w0.25 | guarded #2 | 2 | 7.33 | 16.71 | 7.59 | 19.97 | 6.96 | 16.71 | -0.66 | -4.71 | -4.65 | -8.63 | -0.14 |
| T0plane+T6gate | ge20 | stock|stock | guarded #3 | 0 | 9.79 | 21.36 | 9.67 | 29.55 | 8.63 | 21.36 | -2.49 | -4.73 | 0.00 | 0.00 | 0.00 |
| T0plane+T6gate | ge20 | T0plane+T6gate|w1 | unguarded #1 | 1 | 5.90 | 7.78 | 3.45 | 12.46 | 7.78 | 4.82 | -0.16 | 0.65 | -13.57 | -21.50 | -1.66 |
| T0plane+T6gate | ge20 | T0plane+T6gate|w0.75 | unguarded #2 | 2 | 5.64 | 7.83 | 4.85 | 12.79 | 7.83 | 5.26 | -1.70 | -2.16 | -13.53 | -21.05 | -1.94 |
| T0plane+T2plane | all | T0plane+T2plane|w0 | unguarded #1 | 1 | 7.71 | 8.40 | 7.06 | 14.28 | 8.40 | 7.43 | -3.08 | -4.36 | -6.09 | -16.66 | -1.73 |
| T0plane+T2plane | all | T0plane+T2plane|w1 | unguarded #2 | 1 | 7.67 | 7.90 | 3.77 | 13.41 | 7.90 | 5.59 | -0.17 | 0.43 | -6.59 | -16.98 | -2.33 |
| T0plane+T2plane | all | T0plane+T2plane|w0.25 | unguarded #3 | 2 | 7.87 | 9.20 | 5.96 | 12.50 | 9.20 | 6.35 | -2.39 | -3.90 | -5.29 | -17.18 | -1.88 |
| T0plane+T2plane | all | stock|stock | reference | 0 | 13.18 | 14.49 | 10.77 | 26.21 | 13.59 | 14.49 | 4.19 | -2.90 | 0.00 | 0.00 | 0.00 |
| T0plane+T2plane | ge20 | T0plane+T2plane|w1 | unguarded #1 | 1 | 5.90 | 7.78 | 3.45 | 12.46 | 7.78 | 4.82 | -0.16 | 0.65 | -3.63 | -11.01 | -1.50 |
| T0plane+T2plane | ge20 | T0plane+T2plane|w0.25 | unguarded #2 | 2 | 6.59 | 7.83 | 5.80 | 12.42 | 7.83 | 5.28 | -3.00 | -3.85 | -3.59 | -10.50 | -0.20 |
| T0plane+T2plane | ge20 | T0plane+T2plane|w0 | unguarded #3 | 1 | 6.90 | 7.67 | 6.54 | 12.32 | 7.67 | 6.31 | -3.19 | -4.17 | -3.74 | -10.43 | -0.08 |
| T0plane+T2plane | ge20 | stock|stock | reference | 0 | 11.31 | 11.41 | 8.43 | 19.48 | 10.85 | 11.41 | 4.52 | 0.92 | 0.00 | 0.00 | 0.00 |

## 13. Descriptive only, NOT part of A4: the best (h, s) over a wider grid (`extended_f34.csv`)

| context | pop | est | best_h | best_s | score | median_ip | median_v3b | signed_ip | signed_v3b | grid |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | all | carve | 2.50 | 0.25 | 8.87 | 8.36 | 8.87 | 4.88 | 0.77 | h 0..4, s 0..4 step 0.25 |
| T0 | all | stock | 2.50 | 0.25 | 8.47 | 7.95 | 8.47 | 3.45 | 0.57 | h 0..4, s 0..4 step 0.25 |
| T0 | ge20 | carve | 3.75 | 0.50 | 7.43 | 7.36 | 7.43 | 0.14 | -3.54 | h 0..4, s 0..4 step 0.25 |
| T0 | ge20 | stock | 2.75 | 0.75 | 7.36 | 6.80 | 7.36 | 5.63 | 1.53 | h 0..4, s 0..4 step 0.25 |
| T2 | all | carve | 3.50 | 2.25 | 12.38 | 12.16 | 12.38 | -6.05 | -9.19 | h 0..4, s 0..4 step 0.25 |
| T2 | all | stock | 1.25 | 0.75 | 11.13 | 9.73 | 11.13 | 1.84 | -6.83 | h 0..4, s 0..4 step 0.25 |
| T2 | ge20 | carve | 2.00 | 0.50 | 8.16 | 8.02 | 8.16 | -3.43 | -6.50 | h 0..4, s 0..4 step 0.25 |
| T2 | ge20 | stock | 2.00 | 0.50 | 8.16 | 8.02 | 8.16 | -3.43 | -6.50 | h 0..4, s 0..4 step 0.25 |
| T6 | all | carve | 0.25 | 0.25 | 10.91 | 10.28 | 10.91 | 0.70 | 0.19 | h 0..4, s 0..4 step 0.25 |
| T6 | all | stock | 0.25 | 0.00 | 8.06 | 7.72 | 8.06 | -2.87 | -3.44 | h 0..4, s 0..4 step 0.25 |
| T6 | ge20 | carve | 1.25 | 0.50 | 8.96 | 8.96 | 8.58 | -0.76 | -0.91 | h 0..4, s 0..4 step 0.25 |
| T6 | ge20 | stock | 0.50 | 0.00 | 7.04 | 6.78 | 7.04 | -2.57 | -2.85 | h 0..4, s 0..4 step 0.25 |
