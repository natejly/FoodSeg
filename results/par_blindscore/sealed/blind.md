# par_blindscore: independent recomputation of the CONFIRM scoring

Rows: `/home/nate/data/foodseg_par/blindscore/sealed/main` (variant `iphone_v2`), label `-`; seed 0, B = 10000; N = 285 scenes, 1209 scored GT items; N >= 100.
Script sha256 `e2403e7753ea2ce2`; switches in force: exact_source=recomputed, name_norm=literal, rnri_basis=items, missed_share_basis=scenes, pct_method=linear, label_precedence=supported, mass_suspect_source=published, item_kcal_scope=items, found_only_clusters=all, item_values=recomputed, subset_clusters=scenes_with_items, tie_tol=0.0, s4_unknown=not_true, exploratory=False, family=True, sensitivity=True, force=False.

## Hypotheses (section 4, labels of section 7)

| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |
|---|---|---|---|---|---|---|
| H1 | -5.08 | [-6.69, -3.19] |  |  |  | SUPPORTED |
| H2 | -5.70 | [-7.35, -4.02] | 0.0002 | 0.0008 |  | SUPPORTED (GTM diagnostic arms) |
| H3a | 0.206 | [0.172, 0.239] | 0.0002 | 0.0008 | 0.134 [0.102, 0.166] | SUPPORTED |
| H3b | 0.23 | [-0.17, 1.34] |  |  |  | NO HARM |
| H4 | 0.119 | [0.088, 0.150] | 0.0002 | 0.0008 | 0.047 [0.017, 0.077] | SUPPORTED |
| H5 | -13.87 | [-23.18, -1.55] | 0.0294 | 0.0294 |  | SUPPORTED |

H1 family-clustered interval (B2, sensitivity): [-7.62, -2.51] -> SUPPORTED.

## Harm criteria (7.3) and what ships (7.4)

* FROZEN1 against BASE: no harm flag
* CAP against BASE: no harm flag
* SEG against BASE: no harm flag
* Ships: **FROZEN1** (H1 SUPPORTED and no harm flag).
* CAP: admitted by the component rule (median strict APE 19.14).
* SEG: admitted by the component rule (median strict APE 24.90).

## Data checks (published derived columns against the recomputation)

| check | description | n checked | n disagree | max abs diff |
|---|---|---|---|---|
| M0_truth_agrees_across_arms | truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal) | 13299 | 0 |  |
| ape | published ape vs 100 abs(V_hat/V_g - 1) (found rows) | 10870 | 0 | 0 |
| signed | published signed vs 100(V_hat/V_g - 1) (found rows) | 10870 | 0 | 0 |
| exact | published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows) | 10870 | 0 | 0 |
| k_ape | published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows) | 10582 | 0 | 0 |
| missed_share | published per-scene missed_share vs missed items / scored items | 2565 | 0 | 0 |
| kcal_pop | published kcal_pop vs kcal_ok and not any_mass_suspect (3.4) | 2565 | 0 | 0 |
| n_scored | published n_scored vs number of scored GT items of the scene | 2565 | 0 | 0 |
| tot_v_sgn | published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only) | 2199 | 0 | 7.11e-14 |
| tot_k_sgn | published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only) | 2151 | 0 | 1.14e-13 |
| leftover_v | volume implied for extras + absorbed fragments by tot_v_sgn is not negative | 2565 | 11 | 1.14 |
| leftover_k | kcal implied for extras + absorbed fragments by tot_k_sgn is not negative | 2502 | 0 | 2.27e-13 |
| n_items | n_items = found rows + absorbed fragments + extras | 2565 | 0 | 0 |
| abs_v | tot_v_ape = abs(tot_v_sgn) | 2565 | 0 | 0 |
| abs_k | tot_k_ape = abs(tot_k_sgn) | 2502 | 0 | 0 |
| row_item_unique | a kept item is the row of at most one GT item (row_item unique within arm and scene) | 10870 | 0 | 0 |
| price_ge_exact | an item that is exact also carries price = 1 (3.3 M9: price = exact or ...) | 6013 | 0 | 0 |
| crash_published | published per-scan APE of a crash cell is 100 (8.4) | 0 | 0 | 0 |
| crash_found_rows | a crash cell has no found item rows (8.4) | 0 | 0 | 0 |
| extra_vol_share | published extra_vol_share vs the share implied by tot_v_sgn and the row volumes (cells without absorbed fragments) | 2565 | 11 | 0.00376 |
| kcal_pop_finite | every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4) | 882 | 0 | 0 |
| item_rows_absent | every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2) | 10881 | 0 | 0 |
| price_closure | rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price') | 10881 | 0 |  |
| convex | published convex flag vs convexity >= 0.8411 (3.2 M8) | 1209 | 0 |  |
| crash_rows_csv | cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8) | 0 | 0 |  |

## All quantities

| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |
|---|---|---|---|---|---|---|---|---|
| 3.2 M5 / 3.6 | BASE | all | vol_ape_median | 24.68 | [22.64, 26.47] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | BASE | all | signed_found_median | 21.28 | [18.82, 23.97] | 285 | 1208 |  |
| 3.2 M6 (secondary) | BASE | all | signed_all_median | 21.25 | [18.77, 23.97] | 285 | 1209 |  |
| 3.6 | BASE | all | ape_le10_share | 0.238 | [0.213, 0.264] | 285 | 1209 |  |
| 3.6 | BASE | all | ape_capped_mean | 34.07 | [32.08, 36.16] | 285 | 1209 |  |
| 3.6 | BASE | all | ape_p90 | 100.05 | [82.03, 119.23] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_items | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 3.3 M9 | BASE | all | rnri_exact | 0.147 | [0.123, 0.173] | 285 | 1209 |  |
| 3.3 M9 | BASE | all | rnri_price | 0.180 | [0.155, 0.207] | 285 | 1209 |  |
| 3.3 M9 | BASE | all | name_acc_found_exact | 0.147 | [0.123, 0.173] | 285 | 1209 |  |
| 3.3 M9 | BASE | all | name_acc_found_price | 0.180 | [0.155, 0.207] | 285 | 1209 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_median | 46.72 | [43.41, 50.01] | 285 | 882 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_mean | 54.51 | [50.77, 58.58] | 285 | 882 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_median | 18.68 | [16.79, 21.39] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_mean | 28.43 | [22.72, 36.10] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_median | 37.22 | [27.11, 46.41] | 98 | 368 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_mean | 37.18 | [32.43, 42.23] | 98 | 368 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_sgn_median | -17.49 | [-29.06, -9.25] | 98 | 368 |  |
| 3.1 M2 / 3.6 | BASE | all | extras_per_scene | 0.46 | [0.33, 0.61] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_scenes | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 8.4 / 3.6 | BASE | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | BASE | all | extra_volume_share_mean | 0.035 | [0.022, 0.050] | 285 | 1209 | source: published |
| B2 | BASE | all/family-clustered | vol_ape_median__family_clustered | 24.68 | [18.16, 33.55] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | BASE | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | BASE | all | n_found_items | 1208.00 |  | 285 | 1209 |  |
| 3.6 | BASE | all | n_missed_items | 1.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | BASE | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | BASE | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | BASE | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | BASE | all | runtime_mean_s | 62.31 |  | 285 |  |  |
| 3.6 | BASE | all | runtime_median_s | 56.20 |  | 285 |  |  |
| 3.2 M5 / 3.6 | CAP | all | vol_ape_median | 19.14 | [17.55, 21.22] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | CAP | all | signed_found_median | 13.52 | [11.28, 15.90] | 285 | 1208 |  |
| 3.2 M6 (secondary) | CAP | all | signed_all_median | 13.51 | [11.19, 15.88] | 285 | 1209 |  |
| 3.6 | CAP | all | ape_le10_share | 0.309 | [0.281, 0.336] | 285 | 1209 |  |
| 3.6 | CAP | all | ape_capped_mean | 29.86 | [27.84, 31.92] | 285 | 1209 |  |
| 3.6 | CAP | all | ape_p90 | 83.25 | [73.89, 98.83] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_items | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 3.3 M9 | CAP | all | rnri_exact | 0.144 | [0.120, 0.169] | 285 | 1209 |  |
| 3.3 M9 | CAP | all | rnri_price | 0.168 | [0.144, 0.195] | 285 | 1209 |  |
| 3.3 M9 | CAP | all | name_acc_found_exact | 0.144 | [0.120, 0.169] | 285 | 1209 |  |
| 3.3 M9 | CAP | all | name_acc_found_price | 0.168 | [0.144, 0.195] | 285 | 1209 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_median | 48.83 | [45.65, 52.02] | 285 | 882 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_mean | 55.12 | [51.48, 58.93] | 285 | 882 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_median | 14.13 | [11.89, 15.61] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_mean | 21.77 | [17.33, 27.48] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_median | 43.17 | [35.35, 48.14] | 98 | 368 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_mean | 42.40 | [37.03, 48.63] | 98 | 368 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_sgn_median | -24.58 | [-41.42, -19.88] | 98 | 368 |  |
| 3.1 M2 / 3.6 | CAP | all | extras_per_scene | 0.68 | [0.52, 0.85] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_scenes | 0.001 | [0.000, 0.002] | 285 | 1209 |  |
| 8.4 / 3.6 | CAP | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | CAP | all | extra_volume_share_mean | 0.041 | [0.027, 0.056] | 285 | 1209 | source: published |
| B2 | CAP | all/family-clustered | vol_ape_median__family_clustered | 19.14 | [14.20, 26.77] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | CAP | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | CAP | all | n_found_items | 1208.00 |  | 285 | 1209 |  |
| 3.6 | CAP | all | n_missed_items | 1.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | CAP | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | CAP | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | CAP | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | CAP | all | runtime_mean_s | 92.47 |  | 285 |  |  |
| 3.6 | CAP | all | runtime_median_s | 83.50 |  | 285 |  |  |
| 3.2 M5 / 3.6 | SEG | all | vol_ape_median | 24.90 | [23.15, 27.66] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | SEG | all | signed_found_median | 22.98 | [20.11, 24.90] | 285 | 1208 |  |
| 3.2 M6 (secondary) | SEG | all | signed_all_median | 22.93 | [20.11, 24.86] | 285 | 1209 |  |
| 3.6 | SEG | all | ape_le10_share | 0.237 | [0.210, 0.263] | 285 | 1209 |  |
| 3.6 | SEG | all | ape_capped_mean | 34.34 | [32.31, 36.48] | 285 | 1209 |  |
| 3.6 | SEG | all | ape_p90 | 100.06 | [82.13, 119.40] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_items | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 3.3 M9 | SEG | all | rnri_exact | 0.281 | [0.254, 0.309] | 285 | 1209 |  |
| 3.3 M9 | SEG | all | rnri_price | 0.386 | [0.357, 0.417] | 285 | 1209 |  |
| 3.3 M9 | SEG | all | name_acc_found_exact | 0.281 | [0.254, 0.309] | 285 | 1209 |  |
| 3.3 M9 | SEG | all | name_acc_found_price | 0.387 | [0.357, 0.417] | 285 | 1209 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_median | 39.86 | [37.28, 42.84] | 285 | 882 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_mean | 52.92 | [48.87, 57.36] | 285 | 882 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_median | 18.72 | [16.94, 21.75] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_mean | 23.72 | [21.49, 26.05] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_median | 17.96 | [14.42, 27.66] | 98 | 368 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_mean | 28.11 | [23.35, 33.24] | 98 | 368 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_sgn_median | 6.70 | [-3.89, 11.63] | 98 | 368 |  |
| 3.1 M2 / 3.6 | SEG | all | extras_per_scene | 0.29 | [0.18, 0.42] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_scenes | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 8.4 / 3.6 | SEG | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | SEG | all | extra_volume_share_mean | 0.020 | [0.010, 0.031] | 285 | 1209 | source: published |
| B2 | SEG | all/family-clustered | vol_ape_median__family_clustered | 24.90 | [18.20, 34.04] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | SEG | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | SEG | all | n_found_items | 1208.00 |  | 285 | 1209 |  |
| 3.6 | SEG | all | n_missed_items | 1.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | SEG | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | SEG | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | SEG | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | SEG | all | runtime_mean_s | 147.32 |  | 285 |  |  |
| 3.6 | SEG | all | runtime_median_s | 123.50 |  | 285 |  |  |
| 3.2 M5 / 3.6 | FROZEN1 | all | vol_ape_median | 19.60 | [17.82, 21.81] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | FROZEN1 | all | signed_found_median | 15.19 | [12.98, 17.57] | 285 | 1207 |  |
| 3.2 M6 (secondary) | FROZEN1 | all | signed_all_median | 15.17 | [12.82, 17.54] | 285 | 1209 |  |
| 3.6 | FROZEN1 | all | ape_le10_share | 0.298 | [0.269, 0.327] | 285 | 1209 |  |
| 3.6 | FROZEN1 | all | ape_capped_mean | 30.15 | [28.10, 32.26] | 285 | 1209 |  |
| 3.6 | FROZEN1 | all | ape_p90 | 83.85 | [73.70, 100.00] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_items | 0.002 | [0.000, 0.004] | 285 | 1209 |  |
| 3.3 M9 | FROZEN1 | all | rnri_exact | 0.285 | [0.258, 0.311] | 285 | 1209 |  |
| 3.3 M9 | FROZEN1 | all | rnri_price | 0.390 | [0.361, 0.419] | 285 | 1209 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_exact | 0.285 | [0.258, 0.312] | 285 | 1209 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_price | 0.390 | [0.361, 0.419] | 285 | 1209 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_median | 38.44 | [35.58, 41.86] | 285 | 882 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_mean | 48.20 | [44.87, 51.77] | 285 | 882 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_median | 14.07 | [12.21, 16.08] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_mean | 17.69 | [15.86, 19.59] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_median | 23.35 | [20.72, 28.63] | 98 | 368 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_mean | 30.12 | [25.06, 35.61] | 98 | 368 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_sgn_median | -2.59 | [-12.05, 7.62] | 98 | 368 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | extras_per_scene | 0.40 | [0.26, 0.55] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_scenes | 0.001 | [0.000, 0.004] | 285 | 1209 |  |
| 8.4 / 3.6 | FROZEN1 | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | FROZEN1 | all | extra_volume_share_mean | 0.022 | [0.012, 0.033] | 285 | 1209 | source: published |
| B2 | FROZEN1 | all/family-clustered | vol_ape_median__family_clustered | 19.60 | [14.52, 27.28] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | FROZEN1 | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | FROZEN1 | all | n_found_items | 1207.00 |  | 285 | 1209 |  |
| 3.6 | FROZEN1 | all | n_missed_items | 2.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | FROZEN1 | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | FROZEN1 | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | FROZEN1 | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | FROZEN1 | all | runtime_mean_s | 204.75 |  | 285 |  |  |
| 3.6 | FROZEN1 | all | runtime_median_s | 175.50 |  | 285 |  |  |
| 3.2 M5 / 3.6 | NAM8 | all | vol_ape_median | 19.47 | [17.74, 21.76] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | NAM8 | all | signed_found_median | 15.17 | [12.83, 17.52] | 285 | 1207 |  |
| 3.2 M6 (secondary) | NAM8 | all | signed_all_median | 15.06 | [12.79, 17.35] | 285 | 1209 |  |
| 3.6 | NAM8 | all | ape_le10_share | 0.302 | [0.273, 0.331] | 285 | 1209 |  |
| 3.6 | NAM8 | all | ape_capped_mean | 30.18 | [28.11, 32.28] | 285 | 1209 |  |
| 3.6 | NAM8 | all | ape_p90 | 84.17 | [74.81, 99.29] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_items | 0.002 | [0.000, 0.004] | 285 | 1209 |  |
| 3.3 M9 | NAM8 | all | rnri_exact | 0.237 | [0.208, 0.269] | 285 | 1209 |  |
| 3.3 M9 | NAM8 | all | rnri_price | 0.270 | [0.240, 0.302] | 285 | 1209 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_exact | 0.238 | [0.208, 0.269] | 285 | 1209 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_price | 0.271 | [0.241, 0.303] | 285 | 1209 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_median | 44.51 | [40.79, 48.04] | 285 | 882 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_mean | 50.26 | [47.34, 53.26] | 285 | 882 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_median | 14.47 | [12.71, 16.20] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_mean | 22.32 | [17.87, 28.08] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_median | 37.46 | [27.95, 43.31] | 98 | 368 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_mean | 39.10 | [33.03, 46.10] | 98 | 368 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_sgn_median | -21.04 | [-33.87, -9.86] | 98 | 368 |  |
| 3.1 M2 / 3.6 | NAM8 | all | extras_per_scene | 0.41 | [0.27, 0.57] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_scenes | 0.001 | [0.000, 0.004] | 285 | 1209 |  |
| 8.4 / 3.6 | NAM8 | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | NAM8 | all | extra_volume_share_mean | 0.032 | [0.019, 0.047] | 285 | 1209 | source: published |
| B2 | NAM8 | all/family-clustered | vol_ape_median__family_clustered | 19.47 | [14.62, 27.12] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | NAM8 | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | NAM8 | all | n_found_items | 1207.00 |  | 285 | 1209 |  |
| 3.6 | NAM8 | all | n_missed_items | 2.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | NAM8 | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | NAM8 | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | NAM8 | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | NAM8 | all | runtime_mean_s | 129.65 |  | 285 |  |  |
| 3.6 | NAM8 | all | runtime_median_s | 136.20 |  | 285 |  |  |
| 3.2 M5 / 3.6 | GTM_T0 (diagnostic) | all | vol_ape_median | 25.36 | [22.99, 27.67] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | GTM_T0 (diagnostic) | all | signed_found_median | 24.16 | [21.92, 26.79] | 285 | 1209 |  |
| 3.2 M6 (secondary) | GTM_T0 (diagnostic) | all | signed_all_median | 24.16 | [21.92, 26.79] | 285 | 1209 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_le10_share | 0.222 | [0.196, 0.250] | 285 | 1209 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_capped_mean | 34.66 | [32.61, 36.73] | 285 | 1209 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_p90 | 105.76 | [86.92, 122.33] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_median | 33.78 | [31.02, 36.19] | 285 | 882 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_mean | 38.36 | [36.04, 40.83] | 285 | 882 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_median | 20.39 | [18.98, 22.83] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_mean | 25.04 | [22.83, 27.36] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 16.72 | [10.16, 24.13] | 98 | 368 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 22.97 | [18.80, 27.40] | 98 | 368 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 6.95 | [1.33, 13.73] | 98 | 368 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | GTM_T0 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 285 | 1209 | source: published |
| B2 | GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 25.36 | [18.54, 34.56] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T0 (diagnostic) | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_found_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | GTM_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_mean_s | 67.23 |  | 285 |  |  |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_median_s | 59.90 |  | 285 |  |  |
| 3.2 M5 / 3.6 | GTM_T2 (diagnostic) | all | vol_ape_median | 19.66 | [17.23, 21.97] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | GTM_T2 (diagnostic) | all | signed_found_median | 16.78 | [14.94, 19.74] | 285 | 1208 |  |
| 3.2 M6 (secondary) | GTM_T2 (diagnostic) | all | signed_all_median | 16.78 | [14.94, 19.70] | 285 | 1209 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_le10_share | 0.284 | [0.255, 0.313] | 285 | 1209 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_capped_mean | 30.16 | [28.16, 32.26] | 285 | 1209 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_p90 | 85.01 | [73.10, 103.56] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_items | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_exact | 0.999 | [0.997, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_price | 0.999 | [0.997, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 285 | 1209 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_median | 32.02 | [28.70, 35.05] | 285 | 882 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_mean | 37.74 | [35.51, 40.04] | 285 | 882 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_median | 15.12 | [12.66, 17.08] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_mean | 19.20 | [17.26, 21.32] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 16.89 | [12.45, 22.71] | 98 | 368 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 22.97 | [18.96, 27.11] | 98 | 368 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 1.79 | [-3.65, 12.45] | 98 | 368 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_scenes | 0.001 | [0.000, 0.002] | 285 | 1209 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | GTM_T2 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 285 | 1209 | source: published |
| B2 | GTM_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 19.66 | [14.40, 27.01] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T2 (diagnostic) | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_found_items | 1208.00 |  | 285 | 1209 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_missed_items | 1.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | GTM_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_mean_s | 100.62 |  | 285 |  |  |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_median_s | 90.00 |  | 285 |  |  |
| 3.2 M5 / 3.6 | ORN_T0 (diagnostic) | all | vol_ape_median | 24.88 | [23.04, 27.25] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | ORN_T0 (diagnostic) | all | signed_found_median | 22.86 | [19.98, 24.81] | 285 | 1208 |  |
| 3.2 M6 (secondary) | ORN_T0 (diagnostic) | all | signed_all_median | 22.83 | [19.89, 24.78] | 285 | 1209 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_le10_share | 0.237 | [0.211, 0.264] | 285 | 1209 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_capped_mean | 34.27 | [32.24, 36.39] | 285 | 1209 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_p90 | 100.06 | [82.12, 119.40] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_items | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_exact | 0.935 | [0.916, 0.954] | 285 | 1209 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_price | 0.940 | [0.921, 0.958] | 285 | 1209 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_exact | 0.936 | [0.917, 0.955] | 285 | 1209 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_price | 0.941 | [0.922, 0.959] | 285 | 1209 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_median | 35.63 | [32.45, 38.51] | 285 | 882 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_mean | 40.55 | [37.97, 43.38] | 285 | 882 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_median | 18.72 | [17.08, 21.75] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_mean | 23.49 | [21.31, 25.76] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 15.49 | [11.60, 22.88] | 98 | 368 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 22.71 | [18.94, 26.65] | 98 | 368 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 6.01 | [0.82, 12.21] | 98 | 368 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | extras_per_scene | 0.29 | [0.18, 0.42] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_scenes | 0.001 | [0.000, 0.003] | 285 | 1209 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | ORN_T0 (diagnostic) | all | extra_volume_share_mean | 0.020 | [0.010, 0.031] | 285 | 1209 | source: published |
| B2 | ORN_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 24.88 | [18.17, 33.89] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T0 (diagnostic) | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_found_items | 1208.00 |  | 285 | 1209 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_missed_items | 1.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | ORN_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_mean_s | 87.28 |  | 285 |  |  |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_median_s | 73.10 |  | 285 |  |  |
| 3.2 M5 / 3.6 | ORN_T2 (diagnostic) | all | vol_ape_median | 19.64 | [17.83, 21.81] | 285 | 1209 |  |
| 3.2 M6 / 3.6 | ORN_T2 (diagnostic) | all | signed_found_median | 15.49 | [13.19, 17.63] | 285 | 1207 |  |
| 3.2 M6 (secondary) | ORN_T2 (diagnostic) | all | signed_all_median | 15.43 | [13.13, 17.59] | 285 | 1209 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_le10_share | 0.298 | [0.269, 0.327] | 285 | 1209 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_capped_mean | 30.17 | [28.11, 32.28] | 285 | 1209 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_p90 | 83.85 | [73.70, 100.00] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_items | 0.002 | [0.000, 0.004] | 285 | 1209 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_exact | 0.945 | [0.927, 0.961] | 285 | 1209 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_price | 0.951 | [0.935, 0.966] | 285 | 1209 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_exact | 0.946 | [0.929, 0.962] | 285 | 1209 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_price | 0.953 | [0.937, 0.968] | 285 | 1209 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_median | 33.85 | [31.04, 37.45] | 285 | 882 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_mean | 39.24 | [36.91, 41.71] | 285 | 882 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_median | 14.11 | [12.38, 16.09] | 285 | 1209 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_mean | 17.76 | [15.93, 19.66] | 285 | 1209 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 16.03 | [12.43, 23.04] | 98 | 368 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 22.71 | [18.85, 26.66] | 98 | 368 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 0.91 | [-4.67, 8.17] | 98 | 368 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | extras_per_scene | 0.39 | [0.26, 0.55] | 285 | 1209 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_scenes | 0.001 | [0.000, 0.004] | 285 | 1209 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 285 | 1209 |  |
| B9.2 | ORN_T2 (diagnostic) | all | extra_volume_share_mean | 0.022 | [0.012, 0.033] | 285 | 1209 | source: published |
| B2 | ORN_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 19.64 | [14.79, 27.28] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T2 (diagnostic) | all | n_scored_items | 1209.00 |  | 285 | 1209 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_found_items | 1207.00 |  | 285 | 1209 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_missed_items | 2.00 |  | 285 | 1209 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 285 | 1209 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 285 |  |  |
| 8.4 | ORN_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 285 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_mean_s | 121.04 |  | 285 |  |  |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_median_s | 100.00 |  | 285 |  |  |
| 6.4 | list | all | N_scenes | 285.00 |  | 285 | 1209 | scenes of the list with at least one scored GT item (B9.3) |
| 6.4 | list | all | UNDERPOWERED | N >= 100 |  | 285 |  |  |
| 6.4 | list | kcal_pop | N_scenes_kcal_population | 98.00 |  | 98 |  | kcal_ok and not any_mass_suspect (3.4) |
| 5 S7 | list | kcal_ok | N_scenes_kcal_ok | 278.00 |  | 278 |  |  |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_median_delta | -5.08 | [-6.69, -3.19] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta | -6.11 | [-8.36, -4.09] | 285 | 1207 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_all_median_delta | -6.08 | [-8.35, -4.07] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_exact_delta | 0.137 | [0.106, 0.168] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_price_delta | 0.209 | [0.176, 0.243] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_scenes_delta | 0.001 | [0.000, 0.002] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_items_delta | 0.001 | [0.000, 0.003] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | extras_per_scene_delta | -0.07 | [-0.16, 0.03] | 285 | 1209 | p_boot=0.1926 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | scan_vol_ape_median_delta | -4.60 | [-7.01, -2.94] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_median_delta | -13.87 | [-23.18, -1.55] | 98 | 368 | p_boot=0.0294 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_sgn_median_delta | 14.90 | [5.91, 27.98] | 98 | 368 | p_boot=0.0014 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta_ownset | -6.08 | [-8.30, -4.06] | 285 | 1207 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_paired_item_diff_median | -3.51 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_improved | 0.652 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_worse | 0.347 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_tied | 0.001 |  | 285 | 1209 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -8.90 |  | 98 | 98 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.622 |  | 98 |  |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.378 |  | 98 |  |  |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -5.08 | [-7.62, -2.51] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.209 | [0.120, 0.301] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.137 | [0.061, 0.224] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | vol_ape_median_delta | -5.54 | [-7.08, -3.70] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta | -7.79 | [-10.00, -5.71] | 285 | 1207 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_all_median_delta | -7.73 | [-9.98, -5.71] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_exact_delta | -0.003 | [-0.020, 0.013] | 285 | 1209 | p_boot=0.7515 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_price_delta | -0.012 | [-0.030, 0.006] | 285 | 1209 | p_boot=0.1890 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_scenes_delta | -0.000 | [-0.003, 0.002] | 285 | 1209 | p_boot=0.9699 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_items_delta | 0.000 | [-0.002, 0.002] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | extras_per_scene_delta | 0.21 | [0.12, 0.32] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | scan_vol_ape_median_delta | -4.55 | [-7.00, -2.80] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_median_delta | 5.95 | [-1.87, 15.78] | 98 | 368 | p_boot=0.1228 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_sgn_median_delta | -7.10 | [-20.85, -0.61] | 98 | 368 | p_boot=0.0390 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta_ownset | -7.76 | [-10.00, -5.71] | 285 | 1208 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C2 | C2: CAP - BASE | all | vol_ape_paired_item_diff_median | -3.69 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_improved | 0.658 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_worse | 0.342 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_tied | 0.000 |  | 285 | 1209 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | 1.38 |  | 98 | 98 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.408 |  | 98 |  |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.592 |  | 98 |  |  |
| B2 C2 | C2: CAP - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -5.54 | [-8.08, -2.88] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_price_delta__family_clustered | -0.012 | [-0.031, 0.005] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1880 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_exact_delta__family_clustered | -0.003 | [-0.023, 0.016] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7927 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | vol_ape_median_delta | 0.23 | [-0.17, 1.34] | 285 | 1209 | p_boot=0.2064 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta | 1.71 | [0.57, 2.41] | 285 | 1208 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_all_median_delta | 1.69 | [0.57, 2.42] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_exact_delta | 0.134 | [0.102, 0.166] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_price_delta | 0.206 | [0.172, 0.239] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | extras_per_scene_delta | -0.17 | [-0.24, -0.12] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | scan_vol_ape_median_delta | 0.04 | [-0.16, 0.69] | 285 | 1209 | p_boot=0.6327 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_median_delta | -19.27 | [-28.60, -4.41] | 98 | 368 | p_boot=0.0052 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_sgn_median_delta | 24.19 | [14.14, 35.28] | 98 | 368 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta_ownset | 1.71 | [0.57, 2.41] | 285 | 1208 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C3 | C3: SEG - BASE | all | vol_ape_paired_item_diff_median | 0.00 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_improved | 0.139 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_worse | 0.173 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_tied | 0.688 |  | 285 | 1209 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -8.06 |  | 98 | 98 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.602 |  | 98 |  |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.378 |  | 98 |  |  |
| B2 C3 | C3: SEG - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | 0.23 | [-0.29, 1.56] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2184 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.206 | [0.114, 0.300] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.134 | [0.053, 0.226] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0004 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_median_delta | 0.46 | [-0.24, 1.44] | 285 | 1209 | p_boot=0.2454 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta | 1.68 | [0.69, 2.87] | 285 | 1207 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_all_median_delta | 1.65 | [0.69, 2.87] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_exact_delta | 0.141 | [0.108, 0.172] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_price_delta | 0.222 | [0.188, 0.254] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_scenes_delta | 0.001 | [0.000, 0.003] | 285 | 1209 | p_boot=0.7419 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_items_delta | 0.001 | [0.000, 0.003] | 285 | 1209 | p_boot=0.7419 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | extras_per_scene_delta | -0.28 | [-0.37, -0.21] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | scan_vol_ape_median_delta | -0.05 | [-0.92, 0.75] | 285 | 1209 | p_boot=0.8129 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_median_delta | -19.82 | [-26.27, -10.76] | 98 | 368 | p_boot=0.0006 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_sgn_median_delta | 22.00 | [13.17, 40.30] | 98 | 368 | p_boot=0.0004 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta_ownset | 1.68 | [0.72, 2.92] | 285 | 1207 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_paired_item_diff_median | 0.00 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_improved | 0.229 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_worse | 0.244 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_tied | 0.527 |  | 285 | 1209 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_paired_diff_median | -12.78 |  | 98 | 98 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_improved | 0.684 |  | 98 |  |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_worse | 0.306 |  | 98 |  |  |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | vol_ape_median_delta__family_clustered | 0.46 | [-0.50, 1.24] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2944 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_price_delta__family_clustered | 0.222 | [0.126, 0.317] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_exact_delta__family_clustered | 0.141 | [0.058, 0.230] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_median_delta | -5.30 | [-7.18, -3.72] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta | -7.84 | [-9.56, -5.68] | 285 | 1207 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_all_median_delta | -7.76 | [-9.58, -5.67] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_exact_delta | 0.003 | [-0.014, 0.020] | 285 | 1209 | p_boot=0.7513 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_price_delta | 0.003 | [-0.014, 0.021] | 285 | 1209 | p_boot=0.7487 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_scenes_delta | 0.001 | [0.000, 0.002] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_items_delta | 0.001 | [0.000, 0.003] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | extras_per_scene_delta | 0.11 | [0.03, 0.19] | 285 | 1209 | p_boot=0.0048 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | scan_vol_ape_median_delta | -4.65 | [-7.29, -3.06] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_median_delta | 5.39 | [-2.98, 10.28] | 98 | 368 | p_boot=0.2274 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_sgn_median_delta | -9.29 | [-15.87, 1.04] | 98 | 368 | p_boot=0.0862 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta_ownset | -7.79 | [-9.53, -5.63] | 285 | 1207 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_paired_item_diff_median | -3.63 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_improved | 0.658 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_worse | 0.341 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_tied | 0.001 |  | 285 | 1209 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_paired_diff_median | 0.90 |  | 98 | 98 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_improved | 0.449 |  | 98 |  |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_worse | 0.551 |  | 98 |  |  |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | vol_ape_median_delta__family_clustered | -5.30 | [-8.12, -2.87] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_price_delta__family_clustered | 0.003 | [-0.013, 0.018] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6845 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_exact_delta__family_clustered | 0.003 | [-0.012, 0.017] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6875 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_median_delta | -5.70 | [-7.35, -4.02] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta | -7.39 | [-9.04, -5.52] | 285 | 1208 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_all_median_delta | -7.39 | [-9.03, -5.52] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_exact_delta | -0.001 | [-0.003, 0.000] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_price_delta | -0.001 | [-0.003, 0.000] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_scenes_delta | 0.001 | [0.000, 0.002] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_items_delta | 0.001 | [0.000, 0.003] | 285 | 1209 | p_boot=0.7105 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | scan_vol_ape_median_delta | -5.27 | [-7.63, -3.77] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median_delta | 0.18 | [-2.76, 5.01] | 98 | 368 | p_boot=0.5087 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median_delta | -5.16 | [-8.24, -0.93] | 98 | 368 | p_boot=0.0348 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta_ownset | -7.38 | [-9.02, -5.50] | 285 | 1208 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_paired_item_diff_median | -3.47 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_improved | 0.677 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_worse | 0.323 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_tied | 0.000 |  | 285 | 1209 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_paired_diff_median | -0.02 |  | 98 | 98 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_improved | 0.500 |  | 98 |  |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_worse | 0.500 |  | 98 |  |  |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median_delta__family_clustered | -5.70 | [-8.86, -3.50] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_price_delta__family_clustered | -0.001 | [-0.003, 0.000] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7087 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_exact_delta__family_clustered | -0.001 | [-0.003, 0.000] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7087 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_median_delta | 0.13 | [-0.35, 0.80] | 285 | 1209 | p_boot=0.7971 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta | 0.03 | [-0.62, 0.91] | 285 | 1207 | p_boot=0.9847 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_all_median_delta | 0.10 | [-0.62, 0.91] | 285 | 1209 | p_boot=0.9887 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_exact_delta | 0.047 | [0.017, 0.077] | 285 | 1209 | p_boot=0.0030 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_price_delta | 0.119 | [0.088, 0.150] | 285 | 1209 | p_boot=0.0002 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | extras_per_scene_delta | -0.01 | [-0.04, 0.01] | 285 | 1209 | p_boot=0.3538 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | crash_share_delta | 0.000 | [0.000, 0.000] | 285 | 1209 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | scan_vol_ape_median_delta | -0.39 | [-1.16, 0.02] | 285 | 1209 | p_boot=0.2188 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_median_delta | -14.11 | [-20.07, -3.46] | 98 | 368 | p_boot=0.0032 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_sgn_median_delta | 18.46 | [6.90, 33.41] | 98 | 368 | p_boot=0.0024 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta_ownset | 0.03 | [-0.62, 0.91] | 285 | 1207 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.9847 |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_paired_item_diff_median | 0.00 |  | 285 | 1209 | median of the paired item differences (not the difference of medians) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_improved | 0.069 |  | 285 | 1209 | share of items with APE(B) < APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_worse | 0.073 |  | 285 | 1209 | share of items with APE(B) > APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_tied | 0.858 |  | 285 | 1209 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_paired_diff_median | -5.30 |  | 98 | 98 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_improved | 0.643 |  | 98 |  |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_worse | 0.347 |  | 98 |  |  |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | vol_ape_median_delta__family_clustered | 0.13 | [-0.31, 0.62] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6903 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_price_delta__family_clustered | 0.119 | [0.031, 0.211] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0072 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_exact_delta__family_clustered | 0.047 | [-0.049, 0.149] | 27 | 1209 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3584 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | vol_ape_median_interaction | 0.24 | [-1.04, 1.13] | 285 | 1209 | p_boot=0.9755 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_price_interaction | 0.016 | [-0.009, 0.041] | 285 | 1209 | p_boot=0.2246 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_exact_interaction | 0.007 | [-0.018, 0.032] | 285 | 1209 | p_boot=0.6295 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | scan_vol_ape_median_interaction | -0.10 | [-1.16, 0.64] | 285 | 1209 | p_boot=0.5381 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | kcal_pop | kcal_scan_ape_median_interaction | -0.56 | [-13.01, 7.92] | 98 | 368 | p_boot=0.7073 |
| 4 / 7 | H1 | all | estimate_median_ape_diff | -5.08 | [-6.69, -3.19] | 285 | 1209 |  |
| 4 / 7 | H1 | all | ci_half_width | 1.75 |  | 285 |  | (U - L) / 2, as quoted in appendix B6 |
| 4 / 7 | H1 | all | estimate_median_ape_diff__family_clustered | -5.08 | [-7.62, -2.51] | 285 |  |  |
| 4 / 7 | H1 | all | label__family_clustered | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H1 | all | label | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H2 (diagnostic) | all | estimate | -5.70 | [-7.35, -4.02] | 285 |  | C6 vol_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H2 (diagnostic) | all | p_boot | 0.0002 |  | 285 |  |  |
| 4 / 7 | H2 (diagnostic) | all | p_holm | 0.0008 |  | 285 |  |  |
| 4 / 7 | H2 (diagnostic) | all | label | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H3a | all | estimate | 0.21 | [0.17, 0.24] | 285 |  | C3 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H3a | all | p_boot | 0.0002 |  | 285 |  |  |
| 4 / 7 | H3a | all | p_holm | 0.0008 |  | 285 |  |  |
| 4 / 7 | H3a | all | label | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H4 | all | estimate | 0.12 | [0.09, 0.15] | 285 |  | C7 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H4 | all | p_boot | 0.0002 |  | 285 |  |  |
| 4 / 7 | H4 | all | p_holm | 0.0008 |  | 285 |  |  |
| 4 / 7 | H4 | all | label | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H5 | all | estimate | -13.87 | [-23.18, -1.55] | 285 |  | C1 kcal_scan_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H5 | all | p_boot | 0.0294 |  | 285 |  |  |
| 4 / 7 | H5 | all | p_holm | 0.0294 |  | 285 |  |  |
| 4 / 7 | H5 | all | label | SUPPORTED |  | 285 |  |  |
| 4 / 7 | H3a | all | estimate_exact_level | 0.13 | [0.10, 0.17] | 285 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H4 | all | estimate_exact_level | 0.05 | [0.02, 0.08] | 285 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H3b | all | estimate | 0.23 | [-0.17, 1.34] | 285 |  | C3 median strict APE; upper bound vs +2.0 |
| 4 / 7 | H3b | all | label | NO HARM |  | 285 |  |  |
| 7.3 | FROZEN1 | all | harm_flag_count | 0.00 |  | 285 |  | none |
| 7.3 | FROZEN1 | all | harmful | no harm flag |  | 285 |  |  |
| 7.3 | CAP | all | harm_flag_count | 0.00 |  | 285 |  | none |
| 7.3 | CAP | all | harmful | no harm flag |  | 285 |  |  |
| 7.3 | SEG | all | harm_flag_count | 0.00 |  | 285 |  | none |
| 7.3 | SEG | all | harmful | no harm flag |  | 285 |  |  |
| 7.4 | CAP | all | admitted_by_component_rule | admitted |  | 285 |  |  |
| 7.4 | SEG | all | admitted_by_component_rule | admitted |  | 285 |  |  |
| 7.4 | ship | all | ships | FROZEN1 |  | 285 |  | H1 SUPPORTED and no harm flag |
| 5 S3 | BASE | S3_fresh_families | vol_ape_median | 25.91 | [23.96, 28.69] | 282 | 952 |  |
| 5 S3 | FROZEN1 | S3_fresh_families | vol_ape_median | 21.75 | [19.14, 24.32] | 282 | 952 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_fresh_families | vol_ape_median_delta | -4.16 | [-6.42, -2.22] | 282 | 952 | p_boot=0.0002 |
| 5 S3 | BASE | S3_seen_families | vol_ape_median | 19.81 | [15.89, 23.56] | 179 | 257 |  |
| 5 S3 | FROZEN1 | S3_seen_families | vol_ape_median | 13.27 | [10.98, 16.42] | 179 | 257 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_seen_families | vol_ape_median_delta | -6.54 | [-9.39, -2.98] | 179 | 257 | p_boot=0.0004 |
| 5 S3 | list | family_status=fresh_only | n_scenes | 106.00 |  | 106 |  | counts only |
| 5 S3 | list | family_status=mixed | n_scenes | 176.00 |  | 176 |  | counts only |
| 5 S3 | list | family_status=seen_only | n_scenes | 3.00 |  | 3 |  | counts only |
| 5 S4 | BASE | S4_scenes_without_old_pool_mesh | vol_ape_median | 23.56 | [20.60, 25.99] | 224 | 939 |  |
| 5 S4 | FROZEN1 | S4_scenes_without_old_pool_mesh | vol_ape_median | 19.24 | [17.35, 22.05] | 224 | 939 |  |
| 5 S4 | C1: FROZEN1 - BASE | S4_scenes_without_old_pool_mesh | vol_ape_median_delta | -4.31 | [-5.94, -1.88] | 224 | 939 | p_boot=0.0010 |
| 5 S5 | BASE | S5_convex_items | vol_ape_median | 10.63 | [8.83, 11.84] | 181 | 271 |  |
| 5 S5 | FROZEN1 | S5_convex_items | vol_ape_median | 9.00 | [7.77, 10.50] | 181 | 271 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_convex_items | vol_ape_median_delta | -1.62 | [-2.93, 0.24] | 181 | 271 | p_boot=0.1076 |
| 5 S5 | BASE | S5_concave_items | vol_ape_median | 31.15 | [28.09, 33.57] | 277 | 938 |  |
| 5 S5 | FROZEN1 | S5_concave_items | vol_ape_median | 25.74 | [22.76, 28.08] | 277 | 938 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_concave_items | vol_ape_median_delta | -5.41 | [-7.72, -2.81] | 277 | 938 | p_boot=0.0002 |
| 5 S6 | BASE | S6_recipe_v1 | vol_ape_median | 21.26 | [18.77, 24.63] | 142 | 600 |  |
| 5 S6 | FROZEN1 | S6_recipe_v1 | vol_ape_median | 18.33 | [15.97, 21.29] | 142 | 600 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v1 | vol_ape_median_delta | -2.93 | [-5.47, -0.58] | 142 | 600 | p_boot=0.0158 |
| 5 S6 | BASE | S6_recipe_v2 | vol_ape_median | 27.94 | [24.68, 32.57] | 143 | 609 |  |
| 5 S6 | FROZEN1 | S6_recipe_v2 | vol_ape_median | 21.07 | [18.12, 24.91] | 143 | 609 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v2 | vol_ape_median_delta | -6.87 | [-10.22, -4.02] | 143 | 609 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 32.76 | [28.65, 37.39] | 278 | 1177 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 24.77 | [21.23, 28.93] | 278 | 1177 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median_delta | -7.98 | [-13.97, -2.40] | 278 | 1177 | p_boot=0.0080 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -13.10 | [-18.46, -6.32] | 278 | 1177 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | 8.54 | [-0.18, 13.90] | 278 | 1177 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median_delta | 21.64 | [10.85, 28.28] | 278 | 1177 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 51.42 | [39.77, 67.06] | 278 | 1177 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 44.08 | [36.77, 52.31] | 278 | 1177 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean_delta | -7.34 | [-24.36, 6.77] | 278 | 1177 | p_boot=0.3602 |
| 5 S8 | BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median | 24.62 | [22.39, 26.44] | 248 | 1074 |  |
| 5 S8 | FROZEN1 | S8_scenes_with_repaired_mesh_item | vol_ape_median | 19.60 | [17.74, 21.94] | 248 | 1074 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median_delta | -5.01 | [-6.47, -3.01] | 248 | 1074 | p_boot=0.0002 |
| 5 S8 | BASE | S8_welded_only_scenes | vol_ape_median | 27.94 | [18.26, 35.43] | 37 | 135 |  |
| 5 S8 | FROZEN1 | S8_welded_only_scenes | vol_ape_median | 17.91 | [13.67, 27.11] | 37 | 135 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_welded_only_scenes | vol_ape_median_delta | -10.03 | [-17.20, -0.13] | 37 | 135 | p_boot=0.0484 |
| 5 S11 | BASE | S11_identity_bit_exact_scenes | vol_ape_median | 24.35 | [21.77, 26.30] | 248 | 1050 |  |
| 5 S11 | FROZEN1 | S11_identity_bit_exact_scenes | vol_ape_median | 19.67 | [17.82, 22.05] | 248 | 1050 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_bit_exact_scenes | vol_ape_median_delta | -4.68 | [-6.10, -2.45] | 248 | 1050 | p_boot=0.0002 |
| 5 S11 | BASE | S11_identity_roundoff_only_scenes | vol_ape_median | 27.12 | [22.45, 35.20] | 37 | 159 |  |
| 5 S11 | FROZEN1 | S11_identity_roundoff_only_scenes | vol_ape_median | 18.45 | [14.15, 26.48] | 37 | 159 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_roundoff_only_scenes | vol_ape_median_delta | -8.67 | [-15.63, -1.96] | 37 | 159 | p_boot=0.0108 |
| 5 S1 | BASE [v3b_nom] | S1_v3b_nom_scenes_with_both_arms | vol_ape_median | 23.28 | [20.88, 25.40] | 285 | 1209 |  |
| 5 S1 | FROZEN1 [v3b_nom] | S1_v3b_nom_scenes_with_both_arms | vol_ape_median | 21.70 | [19.92, 23.66] | 285 | 1209 |  |
| 5 S1 | C1: FROZEN1 - BASE [v3b_nom] | S1_v3b_nom_scenes_with_both_arms | vol_ape_median_delta | -1.58 | [-3.27, 0.58] | 285 | 1209 | p_boot=0.1662 |
| 5 S1 | BASE [iphone_v2] | S1_iphone_v2_numbers_of_the_same_scenes | vol_ape_median | 24.68 | [22.64, 26.47] | 285 | 1209 |  |
| 5 S1 | FROZEN1 [iphone_v2] | S1_iphone_v2_numbers_of_the_same_scenes | vol_ape_median | 19.60 | [17.82, 21.81] | 285 | 1209 |  |
| 5 S1 | C1: FROZEN1 - BASE [iphone_v2] | S1_iphone_v2_numbers_of_the_same_scenes | vol_ape_median_delta | -5.08 | [-6.69, -3.19] | 285 | 1209 | p_boot=0.0002 |
| 5 S2 | BASE [v3b_high] | S2_v3b_high_scenes_with_both_arms | vol_ape_median | 26.48 | [24.48, 29.12] | 285 | 1209 |  |
| 5 S2 | FROZEN1 [v3b_high] | S2_v3b_high_scenes_with_both_arms | vol_ape_median | 25.96 | [24.26, 28.49] | 285 | 1209 |  |
| 5 S2 | C1: FROZEN1 - BASE [v3b_high] | S2_v3b_high_scenes_with_both_arms | vol_ape_median_delta | -0.52 | [-2.68, 1.73] | 285 | 1209 | p_boot=0.6871 |
| 5 S2 | BASE [iphone_v2] | S2_iphone_v2_numbers_of_the_same_scenes | vol_ape_median | 24.68 | [22.64, 26.47] | 285 | 1209 |  |
| 5 S2 | FROZEN1 [iphone_v2] | S2_iphone_v2_numbers_of_the_same_scenes | vol_ape_median | 19.60 | [17.82, 21.81] | 285 | 1209 |  |
| 5 S2 | C1: FROZEN1 - BASE [iphone_v2] | S2_iphone_v2_numbers_of_the_same_scenes | vol_ape_median_delta | -5.08 | [-6.69, -3.19] | 285 | 1209 | p_boot=0.0002 |
| 5 S9 | BASE | S9_excluded_scenes | vol_ape_median | 27.94 | [21.65, 31.22] | 23 | 95 |  |
| 5 S9 | BASE | included_scenes | vol_ape_median | 24.68 | [22.64, 26.47] | 285 | 1209 |  |
| 5 S9 | S9 - included: BASE | S9_excluded_vs_included | vol_ape_median_delta | 3.26 | [-3.86, 7.85] | 308 | 1304 | unpaired difference of medians, the two scene sets resampled independently p_boot=0.3586 |

## Ambiguities of the registered text and the switch that selects the alternative

* **A01** (3.1 M2 / 3.6 / 7.3(4)): "the extras per scene (mean over scenes) and the missed share are reported for every arm and are harm criteria (7.3)" -- readings: (a) mean over scenes of the per-scene missed share (the wording of 7.3 item 4: 'missed share (mean over scenes)') / (b) pooled share of missed items among all scored items. Default: (a). Switch: --missed-share-basis scenes|items (both are always reported; the switch picks the one that feeds harm criterion 4).
* **A02** (3.6 / M7 / M10): "per-scan volume APE (M7); per-plate kcal APE and signed (M10)" -- readings: (a) median over scenes (H5 is stated on medians) / (b) mean over scenes. Default: (a) for every label and contrast; (b) is reported as a separate statistic. Switch: -.
* **A03** (3.6): "90th percentile" -- readings: (a) linear interpolation (numpy default) / (b) another empirical-quantile definition. Default: (a). Switch: --pct-method linear|lower|higher|nearest|midpoint.
* **A04** (3.3 M9 / 3.5): "RNRI-exact and RNRI-price are shares of ALL scored GT items (missed = wrong) ... Paired difference of rates or means (RNRI, missed share, extras per scene, crash share)" -- readings: (a) pooled share over items, scenes resampled with all their items / (b) mean over scenes of the per-scene share. Default: (a). Switch: --rnri-basis items|scenes.
* **A05** (3.3 M9): "norm_name(pred) == norm_name(true) (lower case, _ and - to space, punctuation dropped, trailing plural s dropped except ss)" -- readings: (a) exactly these four steps, punctuation = ASCII string.punctuation, no whitespace collapsing, plural rule on the whole string / (b) as (a) plus collapsing runs of blanks and stripping before the plural rule. Default: (a); the exact flag is recomputed from true_name / pred_name. Switch: --name-norm literal|collapse ; --exact-source recomputed|published.
* **A06** (7.1): "SUPPORTED: U < 0 | NOT SUPPORTED: L > -2.0 ... A statistically SUPPORTED change smaller than 1 point is labelled SUPPORTED" -- readings: (a) SUPPORTED wins when U < 0 and L > -2.0 hold together (table order, last sentence) / (b) NOT SUPPORTED wins. Default: (a). Switch: --label-precedence supported|not_supported.
* **A07** (7.2 (H4)): "if the exact level shows the opposite sign with an interval excluding 0 the label is SUPPORTED WITH CAVEAT (exact reverses)" -- readings: (a) the caveat is added to a price-level SUPPORTED label; 'interval' = unadjusted 95 % CI of RNRI-exact(FROZEN1) - RNRI-exact(NAM8) with U < 0 / (b) any other use of the caveat (judged nonsensical: a label that is not SUPPORTED has no caveat). Default: (a). Switch: -.
* **A08** (3.5 / M6): "median over the common units of arm B - median of arm A; headline signed error = the median over FOUND items only" -- readings: (a) signed error, found-only: common units = items found in BOTH arms / (b) signed error over all items with missed = -100 (the 'secondary' of M6) / (c) found-only, each arm keeping its OWN found items (no common-unit restriction). Default: (a); (b) and (c) are reported as signed_all_median_delta and signed_found_median_delta_ownset. Switch: -.
* **A09** (3.5): "scenes drawn with replacement with all their items" -- readings: (a) every scene of the view is a cluster, also for statistics that skip some of its items (found-only signed error, name accuracy among found) / (b) only scenes holding at least one unit of that statistic are clusters. Default: (a). Switch: --found-only-clusters all|nonempty.
* **A10** (3.4): "Per-item kcal APE (k_ape) is secondary, on items not flagged mass_suspect" -- readings: (a) every item with mass_suspect false, in all scenes / (b) additionally restricted to the kcal-population scenes. Default: (a); median and mean are both reported. Switch: --item-kcal-scope items|kcal_pop.
* **A11** (3.4): "AND the manifest says any_mass_suspect is false" -- readings: (a) the published scene column any_mass_suspect / (b) OR over the item column mass_suspect of the scene. Default: (a). Switch: --mass-suspect-source published|items.
* **A12** (3.6): "crashed-scene count and runtime per scene" -- readings: (a) mean runtime over cells / (b) median runtime over cells. Default: both are reported. Switch: -.
* **A13** (5 S9): "BASE alone is run on those scenes after the primary scoring and compared (median APE, CI) with BASE on the included scenes" -- readings: (a) unpaired difference of medians (excluded - included), the two disjoint scene sets resampled independently (one generator: first the excluded group, then the included group) / (b) any other interval for two disjoint scene sets. Default: (a). Switch: -.
* **A14** (5 S1 / S2): "only those where both exist and carry identical lidar_params" -- readings: (a) the variant row directory is taken to hold only qualifying scenes; the scorer keeps the scenes where BASE and FROZEN1 both have a cell (the identity of lidar_params is not in the rows) / (b) a scene missing in one arm is a crash row (not used: section 5 says the row is computed on the scenes that have both). Default: (a). Switch: -.
* **A15** (6.4 / 7.1): "a result that would be NOT SUPPORTED is reported as INCONCLUSIVE" -- readings: (a) applied to H1 (the only hypothesis with a NOT SUPPORTED label) / (b) also to the secondaries (they have no such label). Default: (a). Switch: -.
* **A16** (3.6 / 3.5): "share of items with APE <= 10 %; the shares of items improved / worse" -- readings: (a) strict floating point comparisons: improved = APE(B) < APE(A), worse = APE(B) > APE(A), '<= 10' inclusive (the literal reading) / (b) 'tied' = |difference| <= 1e-9 (percent scale), so floating point noise (10.000000000000009 against 9.999999999999998) is a tie and counts for neither improved nor worse. Default: (a)  [changed after the freeze: the frozen default was (b); the official DEV summary counts a 6.4e-13 difference as 'worse', which is the literal reading]. Switch: --tie-tolerance X (1e-9 selects (b)).
* **A17** (7.4): "Ship the admitted non-BASE candidate with the lower point estimate of median strict APE (exact tie: CAP)" -- readings: (a) the absolute median strict APE of the two arms / (b) the C2 / C3 deltas (same order, same tie). Default: (a). Switch: -.
* **A18** (3.5 / B2): "np.random.default_rng(0) created afresh for each statistic, scenes drawn with replacement" -- readings: (a) one integer draw rng.integers(0, n, size=(B, n)) of a fresh generator, clusters in sorted order (scenes by string, families by string), the same draw for both arms of a paired statistic / (b) any other draw order (changes interval ends only, not point estimates). Default: (a). Switch: --seed.
* **A19** (3.1 M2 / 8.4): "A failed run has total 0, APE 100 ... a crashed scene is never dropped from the denominator" -- readings: (a) a crash cell has extras 0, per-scan volume / kcal APE 100 and signed -100, every scored item missed; an (arm, scene) cell absent from the rows is a crash cell / (b) drop it (forbidden by 8.4). Default: (a). Switch: -.
* **A20** (3.3 M9): "price: exact, or the same FNDDS / table row, or kcal per gram within 15 % AND density within 15 %" -- readings: (a) the published price flag is trusted (the tables are not in the rows) and closed under 'exact implies price' / (b) the published flag as it is. Default: (a); the number of rows changed by the closure is listed under checks. Switch: -.
* **A21** (B15): "how often the refinement decision differs from the automatic order (per arm and capture: scenes with refine_mode accepted in one order and refused / none in the other, the share, the items whose volume changes by more than 2 %, and the carve-gate agreement carve_used)" -- readings: (a) generic equality of the published refine_mode / carve_used strings between the two roots, 'accepted' = a refine_mode containing the word accept (case-insensitive) or beginning with 'refine' (the validation rows publish 'refine' and 'refused'), items = found in both runs with |V_hat(M) / V_hat(primary) - 1| > 2 % / (b) any other vocabulary of refine_mode. Default: (a); needs --m-rows, only the decision-agreement rows are computed (the family-M root itself is scored by a separate run). Switch: --m-rows DIR.
* **A22** (B9.2): "extra_vol_share: the volume of the extras divided by the volume of every kept item ... reported as the mean over the scenes where it is defined" -- readings: (a) the published column when the rows carry it; otherwise derived from the rows where no fragment was absorbed (kept volume K = (1 + tot_v_sgn / 100) sum V_g, extras = K - sum of row volumes) / (b) not reported when the column is absent. Default: (a). Switch: -.
* **A23** (3.7 (4)): "Compute statistics only from those CSVs" -- readings: (a) the per-item values are recomputed from the primitive columns of the CSV with exact (round-trip) float parsing / (b) the published ape / signed / k_ape columns are read as they are (they can differ from (a) in the last bits, which only matters for the tie counts of the bootstrap p-values). Default: (a). Switch: --item-values recomputed|published (diagnostic).
* **A24** (3.1 M0 / M2): "A scored GT item with a row is FOUND; one without a row is MISSED ... the scorer asserts equal ids, names and volumes for both captures" -- readings: (a) a scored GT item with no CSV row in an arm whose cell is not a crash cell is a MISSED item (APE 100, wrong name, kcal 0); the count of such rows is a data check (item_rows_absent) / (b) it is an assertion failure (the item set of a scene is a property of the scene). Default: (a). Switch: -.
* **A25** (3.5 / 5): "scenes drawn with replacement with all their items; subsets are fixed by files written before scoring" -- readings: (a) the clusters of an item-level subset row (S3, S5) are the scenes holding at least one item of the subset / (b) every scene of the list is a cluster (scenes without a subset item then draw nothing). Default: (a). Switch: --subset-clusters scenes_with_items|all_scenes.
* **A26** (3.5 / 3.6): "median" -- readings: (a) the median of an even number of units is the mean of the two middle values (numpy) / (b) the lower middle value. Default: (a). Switch: -.
* **A27** (B2 / B9.2): "the cluster = the food FAMILY of the item; ... not defined for a cell without kept items" -- readings: (a) items with an empty family form one extra cluster named ''; the extra volume share of a crash cell is undefined / (b) such items are dropped; a crash cell has share 0. Default: (a). Switch: -.
* **A28** (5 S4 / B9.5): "scenes with no item whose manifest mesh_in_old_pool is true" -- readings: (a) an unset (empty) flag is not true: a scene qualifies unless one of its items carries the flag true (the literal reading); with no flag in the rows every scene qualifies and S4 equals the primary rows / (b) a scene qualifies only if all its items carry the flag false; scenes with an unset flag are left out (S4 is then not computable without a manifest). Default: (a)  [changed after the freeze: the frozen default was (b); the official DEV summary computes S4 with every scene]. Switch: --s4-unknown not_true|exclude.
