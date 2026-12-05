# par_blindscore: independent recomputation of the CONFIRM scoring

Rows: `/home/nate/data/foodseg_par/blindscore/val` (variant `iphone_v2`), label `-`; seed 0, B = 10000; N = 95 scenes, 381 scored GT items; **UNDERPOWERED (N < 100, 6.4)**.
Script sha256 `e2403e7753ea2ce2`; switches in force: exact_source=recomputed, name_norm=literal, rnri_basis=items, missed_share_basis=scenes, pct_method=linear, label_precedence=supported, mass_suspect_source=published, item_kcal_scope=items, found_only_clusters=all, item_values=recomputed, subset_clusters=scenes_with_items, tie_tol=0.0, s4_unknown=not_true, exploratory=False, family=True, sensitivity=True, force=False.

## Hypotheses (section 4, labels of section 7)

| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |
|---|---|---|---|---|---|---|
| H1 | -1.29 | [-2.97, -0.41] |  |  |  | SUPPORTED |
| H2 | -1.76 | [-3.39, -0.20] | 0.0316 | 0.0632 |  | NOT SHOWN (GTM diagnostic arms) |
| H3a | 0.076 | [0.016, 0.134] | 0.0156 | 0.0468 | 0.058 [0.011, 0.103] | SUPPORTED |
| H3b | -0.67 | [-1.78, -0.18] |  |  |  | NO HARM |
| H4 | 0.010 | [-0.029, 0.049] | 0.6345 | 0.6345 | 0.045 [-0.005, 0.093] | NOT SHOWN |
| H5 | -26.73 | [-32.31, -15.62] | 0.0002 | 0.0008 |  | SUPPORTED |

H1 family-clustered interval (B2, sensitivity): [-5.21, -0.17] -> SUPPORTED.

## Harm criteria (7.3) and what ships (7.4)

* FROZEN1 against BASE: no harm flag
* CAP against BASE: no harm flag
* SEG against BASE: no harm flag
* Ships: **FROZEN1** (H1 SUPPORTED and no harm flag).
* CAP: not admitted by the component rule (median strict APE 10.23).
* SEG: admitted by the component rule (median strict APE 10.24).

## Notes

* 5 S3 S3_fresh_families: empty subset

## Data checks (published derived columns against the recomputation)

| check | description | n checked | n disagree | max abs diff |
|---|---|---|---|---|
| M0_truth_agrees_across_arms | truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal) | 4191 | 0 |  |
| ape | published ape vs 100 abs(V_hat/V_g - 1) (found rows) | 3429 | 0 | 0 |
| signed | published signed vs 100(V_hat/V_g - 1) (found rows) | 3429 | 0 | 0 |
| exact | published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows) | 3429 | 0 | 0 |
| k_ape | published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows) | 3429 | 0 | 0 |
| missed_share | published per-scene missed_share vs missed items / scored items | 855 | 0 | 0 |
| kcal_pop | published kcal_pop vs kcal_ok and not any_mass_suspect (3.4) | 855 | 0 | 0 |
| n_scored | published n_scored vs number of scored GT items of the scene | 855 | 0 | 0 |
| tot_v_sgn | published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only) | 802 | 0 | 4.62e-14 |
| tot_k_sgn | published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only) | 802 | 0 | 4.26e-14 |
| leftover_v | volume implied for extras + absorbed fragments by tot_v_sgn is not negative | 855 | 1 | 0.551 |
| leftover_k | kcal implied for extras + absorbed fragments by tot_k_sgn is not negative | 855 | 0 | 1.14e-13 |
| n_items | n_items = found rows + absorbed fragments + extras | 855 | 0 | 0 |
| abs_v | tot_v_ape = abs(tot_v_sgn) | 855 | 0 | 0 |
| abs_k | tot_k_ape = abs(tot_k_sgn) | 855 | 0 | 0 |
| row_item_unique | a kept item is the row of at most one GT item (row_item unique within arm and scene) | 3429 | 0 | 0 |
| price_ge_exact | an item that is exact also carries price = 1 (3.3 M9: price = exact or ...) | 1982 | 0 | 0 |
| crash_published | published per-scan APE of a crash cell is 100 (8.4) | 0 | 0 | 0 |
| crash_found_rows | a crash cell has no found item rows (8.4) | 0 | 0 | 0 |
| extra_vol_share | published extra_vol_share vs the share implied by tot_v_sgn and the row volumes (cells without absorbed fragments) | 855 | 1 | 0.00334 |
| kcal_pop_finite | every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4) | 495 | 0 | 0 |
| item_rows_absent | every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2) | 3429 | 0 | 0 |
| price_closure | rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price') | 3429 | 0 |  |
| convex | published convex flag vs convexity >= 0.8411 (3.2 M8) | 381 | 0 |  |
| crash_rows_csv | cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8) | 0 | 0 |  |

## All quantities

| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |
|---|---|---|---|---|---|---|---|---|
| 3.2 M5 / 3.6 | BASE | all | vol_ape_median | 10.91 | [9.90, 12.77] | 95 | 381 |  |
| 3.2 M6 / 3.6 | BASE | all | signed_found_median | 5.11 | [2.15, 8.45] | 95 | 381 |  |
| 3.2 M6 (secondary) | BASE | all | signed_all_median | 5.11 | [2.15, 8.45] | 95 | 381 |  |
| 3.6 | BASE | all | ape_le10_share | 0.446 | [0.391, 0.504] | 95 | 381 |  |
| 3.6 | BASE | all | ape_capped_mean | 15.44 | [13.81, 17.12] | 95 | 381 |  |
| 3.6 | BASE | all | ape_p90 | 36.78 | [30.76, 40.22] | 95 | 381 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | BASE | all | rnri_exact | 0.213 | [0.164, 0.264] | 95 | 381 |  |
| 3.3 M9 | BASE | all | rnri_price | 0.333 | [0.276, 0.392] | 95 | 381 |  |
| 3.3 M9 | BASE | all | name_acc_found_exact | 0.213 | [0.164, 0.264] | 95 | 381 |  |
| 3.3 M9 | BASE | all | name_acc_found_price | 0.333 | [0.276, 0.392] | 95 | 381 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_median | 53.72 | [42.39, 61.87] | 95 | 335 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_mean | 69.16 | [55.87, 87.64] | 95 | 335 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_median | 8.51 | [6.62, 10.22] | 95 | 381 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_mean | 10.15 | [8.64, 11.68] | 95 | 381 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_median | 53.02 | [43.98, 56.21] | 55 | 226 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_mean | 52.46 | [44.69, 61.12] | 55 | 226 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_sgn_median | -50.50 | [-55.80, -39.09] | 55 | 226 |  |
| 3.1 M2 / 3.6 | BASE | all | extras_per_scene | 0.24 | [0.14, 0.35] | 95 | 381 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | BASE | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | BASE | all | extra_volume_share_mean | 0.022 | [0.013, 0.032] | 95 | 381 | source: published |
| B2 | BASE | all/family-clustered | vol_ape_median__family_clustered | 10.91 | [9.19, 15.37] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | BASE | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | BASE | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | BASE | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | BASE | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | BASE | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | BASE | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | BASE | all | runtime_mean_s | 90.99 |  | 95 |  |  |
| 3.6 | BASE | all | runtime_median_s | 97.60 |  | 95 |  |  |
| 3.2 M5 / 3.6 | CAP | all | vol_ape_median | 10.23 | [9.16, 11.47] | 95 | 381 |  |
| 3.2 M6 / 3.6 | CAP | all | signed_found_median | 0.26 | [-2.86, 1.88] | 95 | 381 |  |
| 3.2 M6 (secondary) | CAP | all | signed_all_median | 0.26 | [-2.86, 1.88] | 95 | 381 |  |
| 3.6 | CAP | all | ape_le10_share | 0.491 | [0.434, 0.551] | 95 | 381 |  |
| 3.6 | CAP | all | ape_capped_mean | 14.24 | [12.73, 15.75] | 95 | 381 |  |
| 3.6 | CAP | all | ape_p90 | 33.88 | [30.13, 39.02] | 95 | 381 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | CAP | all | rnri_exact | 0.223 | [0.176, 0.272] | 95 | 381 |  |
| 3.3 M9 | CAP | all | rnri_price | 0.344 | [0.293, 0.396] | 95 | 381 |  |
| 3.3 M9 | CAP | all | name_acc_found_exact | 0.223 | [0.176, 0.272] | 95 | 381 |  |
| 3.3 M9 | CAP | all | name_acc_found_price | 0.344 | [0.293, 0.396] | 95 | 381 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_median | 53.00 | [42.49, 62.76] | 95 | 335 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_mean | 68.85 | [56.16, 84.21] | 95 | 335 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_median | 6.50 | [4.71, 7.79] | 95 | 381 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_mean | 7.65 | [6.44, 8.91] | 95 | 381 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_median | 52.49 | [47.68, 63.29] | 55 | 226 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_mean | 51.55 | [44.26, 58.96] | 55 | 226 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_sgn_median | -49.37 | [-56.16, -36.82] | 55 | 226 |  |
| 3.1 M2 / 3.6 | CAP | all | extras_per_scene | 0.41 | [0.23, 0.65] | 95 | 381 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | CAP | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | CAP | all | extra_volume_share_mean | 0.025 | [0.015, 0.035] | 95 | 381 | source: published |
| B2 | CAP | all/family-clustered | vol_ape_median__family_clustered | 10.23 | [8.42, 13.02] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | CAP | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | CAP | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | CAP | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | CAP | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | CAP | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | CAP | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | CAP | all | runtime_mean_s | 127.80 |  | 95 |  |  |
| 3.6 | CAP | all | runtime_median_s | 136.50 |  | 95 |  |  |
| 3.2 M5 / 3.6 | SEG | all | vol_ape_median | 10.24 | [8.95, 11.82] | 95 | 381 |  |
| 3.2 M6 / 3.6 | SEG | all | signed_found_median | 6.04 | [2.74, 9.53] | 95 | 381 |  |
| 3.2 M6 (secondary) | SEG | all | signed_all_median | 6.04 | [2.74, 9.53] | 95 | 381 |  |
| 3.6 | SEG | all | ape_le10_share | 0.480 | [0.423, 0.538] | 95 | 381 |  |
| 3.6 | SEG | all | ape_capped_mean | 13.82 | [12.27, 15.45] | 95 | 381 |  |
| 3.6 | SEG | all | ape_p90 | 28.87 | [26.22, 37.41] | 95 | 381 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | SEG | all | rnri_exact | 0.270 | [0.225, 0.315] | 95 | 381 |  |
| 3.3 M9 | SEG | all | rnri_price | 0.409 | [0.362, 0.458] | 95 | 381 |  |
| 3.3 M9 | SEG | all | name_acc_found_exact | 0.270 | [0.225, 0.315] | 95 | 381 |  |
| 3.3 M9 | SEG | all | name_acc_found_price | 0.409 | [0.362, 0.458] | 95 | 381 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_median | 31.31 | [25.56, 38.83] | 95 | 335 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_mean | 46.51 | [41.51, 51.96] | 95 | 335 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_median | 8.42 | [6.62, 10.22] | 95 | 381 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_mean | 10.23 | [8.69, 11.78] | 95 | 381 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_median | 27.38 | [20.16, 34.83] | 55 | 226 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_mean | 30.29 | [25.68, 34.95] | 55 | 226 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_sgn_median | -22.06 | [-32.66, -17.58] | 55 | 226 |  |
| 3.1 M2 / 3.6 | SEG | all | extras_per_scene | 0.01 | [0.00, 0.03] | 95 | 381 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | SEG | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | SEG | all | extra_volume_share_mean | 0.002 | [0.000, 0.005] | 95 | 381 | source: published |
| B2 | SEG | all/family-clustered | vol_ape_median__family_clustered | 10.24 | [9.19, 11.67] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | SEG | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | SEG | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | SEG | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | SEG | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | SEG | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | SEG | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | SEG | all | runtime_mean_s | 137.69 |  | 95 |  |  |
| 3.6 | SEG | all | runtime_median_s | 121.10 |  | 95 |  |  |
| 3.2 M5 / 3.6 | FROZEN1 | all | vol_ape_median | 9.62 | [8.26, 10.49] | 95 | 381 |  |
| 3.2 M6 / 3.6 | FROZEN1 | all | signed_found_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.2 M6 (secondary) | FROZEN1 | all | signed_all_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_le10_share | 0.522 | [0.465, 0.581] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_capped_mean | 12.10 | [10.83, 13.44] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_p90 | 25.60 | [22.48, 31.69] | 95 | 381 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | rnri_exact | 0.291 | [0.246, 0.338] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | rnri_price | 0.420 | [0.372, 0.469] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_exact | 0.291 | [0.246, 0.338] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_price | 0.420 | [0.372, 0.469] | 95 | 381 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_median | 30.68 | [24.99, 37.67] | 95 | 335 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_mean | 45.91 | [41.07, 51.12] | 95 | 335 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_median | 6.18 | [4.41, 7.37] | 95 | 381 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_mean | 7.55 | [6.29, 8.86] | 95 | 381 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_median | 26.29 | [22.68, 32.43] | 55 | 226 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_mean | 30.36 | [25.60, 35.20] | 55 | 226 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_sgn_median | -22.68 | [-31.34, -13.61] | 55 | 226 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | extras_per_scene | 0.11 | [0.00, 0.32] | 95 | 381 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | FROZEN1 | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | FROZEN1 | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 95 | 381 | source: published |
| B2 | FROZEN1 | all/family-clustered | vol_ape_median__family_clustered | 9.62 | [8.29, 10.36] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | FROZEN1 | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | FROZEN1 | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | FROZEN1 | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | FROZEN1 | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | FROZEN1 | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | FROZEN1 | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | FROZEN1 | all | runtime_mean_s | 200.34 |  | 95 |  |  |
| 3.6 | FROZEN1 | all | runtime_median_s | 173.40 |  | 95 |  |  |
| 3.2 M5 / 3.6 | NAM8 | all | vol_ape_median | 9.62 | [8.24, 10.49] | 95 | 381 |  |
| 3.2 M6 / 3.6 | NAM8 | all | signed_found_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.2 M6 (secondary) | NAM8 | all | signed_all_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.6 | NAM8 | all | ape_le10_share | 0.522 | [0.465, 0.581] | 95 | 381 |  |
| 3.6 | NAM8 | all | ape_capped_mean | 12.10 | [10.83, 13.44] | 95 | 381 |  |
| 3.6 | NAM8 | all | ape_p90 | 25.60 | [22.48, 31.69] | 95 | 381 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | NAM8 | all | rnri_exact | 0.247 | [0.198, 0.296] | 95 | 381 |  |
| 3.3 M9 | NAM8 | all | rnri_price | 0.409 | [0.359, 0.459] | 95 | 381 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_exact | 0.247 | [0.198, 0.296] | 95 | 381 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_price | 0.409 | [0.359, 0.459] | 95 | 381 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_median | 36.57 | [27.71, 43.02] | 95 | 335 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_mean | 53.97 | [47.17, 62.37] | 95 | 335 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_median | 6.18 | [4.41, 7.37] | 95 | 381 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_mean | 7.55 | [6.29, 8.86] | 95 | 381 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_median | 47.67 | [30.98, 51.23] | 55 | 226 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_mean | 42.37 | [35.82, 48.99] | 55 | 226 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_sgn_median | -45.18 | [-50.72, -29.73] | 55 | 226 |  |
| 3.1 M2 / 3.6 | NAM8 | all | extras_per_scene | 0.11 | [0.00, 0.32] | 95 | 381 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | NAM8 | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | NAM8 | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 95 | 381 | source: published |
| B2 | NAM8 | all/family-clustered | vol_ape_median__family_clustered | 9.62 | [8.29, 10.30] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | NAM8 | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | NAM8 | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | NAM8 | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | NAM8 | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | NAM8 | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | NAM8 | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | NAM8 | all | runtime_mean_s | 115.48 |  | 95 |  |  |
| 3.6 | NAM8 | all | runtime_median_s | 100.70 |  | 95 |  |  |
| 3.2 M5 / 3.6 | GTM_T0 (diagnostic) | all | vol_ape_median | 10.95 | [8.99, 12.76] | 95 | 381 |  |
| 3.2 M6 / 3.6 | GTM_T0 (diagnostic) | all | signed_found_median | 7.48 | [5.12, 11.06] | 95 | 381 |  |
| 3.2 M6 (secondary) | GTM_T0 (diagnostic) | all | signed_all_median | 7.48 | [5.12, 11.06] | 95 | 381 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_le10_share | 0.472 | [0.412, 0.534] | 95 | 381 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_capped_mean | 14.12 | [12.54, 15.77] | 95 | 381 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_p90 | 29.93 | [26.51, 36.75] | 95 | 381 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_median | 14.98 | [12.81, 17.47] | 95 | 335 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_mean | 19.37 | [17.25, 21.65] | 95 | 335 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_median | 8.96 | [7.26, 10.93] | 95 | 381 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_mean | 10.67 | [9.18, 12.18] | 95 | 381 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 9.76 | [5.91, 11.48] | 55 | 226 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 11.48 | [9.03, 14.18] | 55 | 226 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 5.45 | [-0.06, 10.85] | 55 | 226 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 95 | 381 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | GTM_T0 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 95 | 381 | source: published |
| B2 | GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 10.95 | [8.80, 12.06] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T0 (diagnostic) | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | GTM_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_mean_s | 99.89 |  | 95 |  |  |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_median_s | 98.00 |  | 95 |  |  |
| 3.2 M5 / 3.6 | GTM_T2 (diagnostic) | all | vol_ape_median | 9.19 | [7.63, 10.49] | 95 | 381 |  |
| 3.2 M6 / 3.6 | GTM_T2 (diagnostic) | all | signed_found_median | 2.40 | [-0.64, 4.06] | 95 | 381 |  |
| 3.2 M6 (secondary) | GTM_T2 (diagnostic) | all | signed_all_median | 2.40 | [-0.64, 4.06] | 95 | 381 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_le10_share | 0.535 | [0.478, 0.593] | 95 | 381 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_capped_mean | 11.82 | [10.60, 13.10] | 95 | 381 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_p90 | 24.67 | [21.45, 29.58] | 95 | 381 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_median | 16.33 | [13.32, 18.39] | 95 | 335 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_mean | 19.44 | [17.70, 21.37] | 95 | 335 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_median | 6.50 | [4.99, 7.90] | 95 | 381 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_mean | 7.71 | [6.48, 9.04] | 95 | 381 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 7.63 | [5.72, 9.38] | 55 | 226 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 9.75 | [7.65, 12.09] | 55 | 226 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 2.34 | [-0.54, 5.47] | 55 | 226 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 95 | 381 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | GTM_T2 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 95 | 381 | source: published |
| B2 | GTM_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 9.19 | [7.71, 9.90] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T2 (diagnostic) | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | GTM_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_mean_s | 148.00 |  | 95 |  |  |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_median_s | 145.80 |  | 95 |  |  |
| 3.2 M5 / 3.6 | ORN_T0 (diagnostic) | all | vol_ape_median | 10.24 | [8.95, 11.82] | 95 | 381 |  |
| 3.2 M6 / 3.6 | ORN_T0 (diagnostic) | all | signed_found_median | 5.94 | [2.74, 9.53] | 95 | 381 |  |
| 3.2 M6 (secondary) | ORN_T0 (diagnostic) | all | signed_all_median | 5.94 | [2.74, 9.53] | 95 | 381 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_le10_share | 0.480 | [0.423, 0.538] | 95 | 381 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_capped_mean | 13.81 | [12.27, 15.45] | 95 | 381 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_p90 | 28.87 | [26.22, 37.41] | 95 | 381 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_exact | 0.979 | [0.957, 0.995] | 95 | 381 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_exact | 0.979 | [0.957, 0.995] | 95 | 381 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_median | 15.55 | [13.58, 18.11] | 95 | 335 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_mean | 19.68 | [17.64, 21.89] | 95 | 335 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_median | 8.42 | [6.62, 10.22] | 95 | 381 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_mean | 10.23 | [8.69, 11.78] | 95 | 381 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 8.73 | [5.69, 9.40] | 55 | 226 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 10.64 | [8.24, 13.31] | 55 | 226 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 4.36 | [0.14, 9.16] | 55 | 226 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | extras_per_scene | 0.02 | [0.00, 0.05] | 95 | 381 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | ORN_T0 (diagnostic) | all | extra_volume_share_mean | 0.002 | [-0.000, 0.005] | 95 | 381 | source: published |
| B2 | ORN_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 10.24 | [9.19, 11.67] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T0 (diagnostic) | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | ORN_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_mean_s | 76.26 |  | 95 |  |  |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_median_s | 66.40 |  | 95 |  |  |
| 3.2 M5 / 3.6 | ORN_T2 (diagnostic) | all | vol_ape_median | 9.65 | [8.27, 10.49] | 95 | 381 |  |
| 3.2 M6 / 3.6 | ORN_T2 (diagnostic) | all | signed_found_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.2 M6 (secondary) | ORN_T2 (diagnostic) | all | signed_all_median | 0.87 | [-1.59, 2.96] | 95 | 381 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_le10_share | 0.525 | [0.466, 0.585] | 95 | 381 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_capped_mean | 12.11 | [10.84, 13.46] | 95 | 381 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_p90 | 25.60 | [22.48, 31.69] | 95 | 381 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_exact | 0.979 | [0.958, 0.995] | 95 | 381 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_exact | 0.979 | [0.958, 0.995] | 95 | 381 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 95 | 381 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_median | 16.65 | [13.93, 18.70] | 95 | 335 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_mean | 19.54 | [17.81, 21.45] | 95 | 335 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_median | 6.18 | [4.41, 7.37] | 95 | 381 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_mean | 7.54 | [6.29, 8.85] | 95 | 381 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 7.50 | [5.41, 9.00] | 55 | 226 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 9.65 | [7.51, 12.03] | 55 | 226 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 1.15 | [-2.37, 4.29] | 55 | 226 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | extras_per_scene | 0.12 | [0.00, 0.33] | 95 | 381 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | ORN_T2 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 95 | 381 | source: published |
| B2 | ORN_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 9.65 | [8.29, 10.36] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T2 (diagnostic) | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | ORN_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_mean_s | 112.78 |  | 95 |  |  |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_median_s | 97.10 |  | 95 |  |  |
| 6.4 | list | all | N_scenes | 95.00 |  | 95 | 381 | scenes of the list with at least one scored GT item (B9.3) |
| 6.4 | list | all | UNDERPOWERED | UNDERPOWERED |  | 95 |  |  |
| 6.4 | list | kcal_pop | N_scenes_kcal_population | 55.00 |  | 55 |  | kcal_ok and not any_mass_suspect (3.4) |
| 5 S7 | list | kcal_ok | N_scenes_kcal_ok | 95.00 |  | 95 |  |  |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_median_delta | -1.29 | [-2.97, -0.41] | 95 | 381 | p_boot=0.0058 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta | -4.25 | [-6.85, -1.82] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_all_median_delta | -4.25 | [-6.85, -1.82] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_exact_delta | 0.079 | [0.034, 0.123] | 95 | 381 | p_boot=0.0008 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_price_delta | 0.087 | [0.030, 0.140] | 95 | 381 | p_boot=0.0040 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | extras_per_scene_delta | -0.14 | [-0.32, 0.12] | 95 | 381 | p_boot=0.2500 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | scan_vol_ape_median_delta | -2.32 | [-4.21, -0.36] | 95 | 381 | p_boot=0.0254 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_median_delta | -26.73 | [-32.31, -15.62] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_sgn_median_delta | 27.82 | [14.48, 36.65] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta_ownset | -4.25 | [-6.85, -1.82] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_paired_item_diff_median | -1.65 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_improved | 0.614 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_worse | 0.386 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -18.17 |  | 55 | 55 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.782 |  | 55 |  |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.218 |  | 55 |  |  |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -1.29 | [-5.21, -0.17] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.087 | [-0.041, 0.278] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1666 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.079 | [-0.006, 0.160] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | vol_ape_median_delta | -0.68 | [-2.30, 0.26] | 95 | 381 | p_boot=0.1336 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta | -4.85 | [-7.94, -2.48] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_all_median_delta | -4.85 | [-7.94, -2.48] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_exact_delta | 0.010 | [-0.018, 0.039] | 95 | 381 | p_boot=0.5315 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_price_delta | 0.010 | [-0.032, 0.050] | 95 | 381 | p_boot=0.6311 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | extras_per_scene_delta | 0.17 | [0.03, 0.40] | 95 | 381 | p_boot=0.0066 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | scan_vol_ape_median_delta | -2.00 | [-4.11, 0.10] | 95 | 381 | p_boot=0.0656 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_median_delta | -0.53 | [-5.79, 9.71] | 55 | 226 | p_boot=0.9627 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_sgn_median_delta | 1.13 | [-9.82, 10.54] | 55 | 226 | p_boot=0.9995 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta_ownset | -4.85 | [-7.94, -2.48] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C2 | C2: CAP - BASE | all | vol_ape_paired_item_diff_median | -0.99 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_improved | 0.572 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_worse | 0.428 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | 0.33 |  | 55 | 55 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.400 |  | 55 |  |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.600 |  | 55 |  |  |
| B2 C2 | C2: CAP - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -0.68 | [-2.35, -0.18] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.010 | [-0.037, 0.052] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7423 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.010 | [-0.006, 0.031] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4018 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | vol_ape_median_delta | -0.67 | [-1.78, -0.18] | 95 | 381 | p_boot=0.0006 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta | 0.92 | [0.07, 2.38] | 95 | 381 | p_boot=0.0172 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_all_median_delta | 0.92 | [0.07, 2.38] | 95 | 381 | p_boot=0.0172 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_exact_delta | 0.058 | [0.011, 0.103] | 95 | 381 | p_boot=0.0158 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_price_delta | 0.076 | [0.016, 0.134] | 95 | 381 | p_boot=0.0156 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | extras_per_scene_delta | -0.23 | [-0.34, -0.13] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | scan_vol_ape_median_delta | -0.09 | [-0.87, 0.87] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_median_delta | -25.64 | [-34.78, -14.52] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_sgn_median_delta | 28.44 | [12.18, 34.81] | 55 | 226 | p_boot=0.0010 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta_ownset | 0.92 | [0.07, 2.38] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0172 |
| 3.5 C3 | C3: SEG - BASE | all | vol_ape_paired_item_diff_median | 0.00 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_improved | 0.094 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_worse | 0.034 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_tied | 0.871 |  | 95 | 381 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -18.16 |  | 55 | 55 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.800 |  | 55 |  |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.200 |  | 55 |  |  |
| B2 C3 | C3: SEG - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -0.67 | [-3.54, 0.00] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6307 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.076 | [-0.050, 0.262] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2578 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.058 | [-0.012, 0.124] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_median_delta | -0.61 | [-1.38, -0.11] | 95 | 381 | p_boot=0.0038 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta | 0.60 | [0.16, 2.08] | 95 | 381 | p_boot=0.0020 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_all_median_delta | 0.60 | [0.16, 2.08] | 95 | 381 | p_boot=0.0020 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_exact_delta | 0.068 | [0.024, 0.113] | 95 | 381 | p_boot=0.0034 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_price_delta | 0.076 | [0.029, 0.125] | 95 | 381 | p_boot=0.0028 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | extras_per_scene_delta | -0.31 | [-0.42, -0.20] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | scan_vol_ape_median_delta | -0.32 | [-1.70, 0.93] | 95 | 381 | p_boot=0.7503 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_median_delta | -26.20 | [-37.27, -17.10] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_sgn_median_delta | 26.70 | [13.39, 37.48] | 55 | 226 | p_boot=0.0004 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta_ownset | 0.60 | [0.16, 2.08] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0020 |
| 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_paired_item_diff_median | 0.00 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_improved | 0.152 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_worse | 0.079 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_tied | 0.769 |  | 95 | 381 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_paired_diff_median | -20.34 |  | 55 | 55 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_improved | 0.818 |  | 55 |  |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_worse | 0.182 |  | 55 |  |  |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | vol_ape_median_delta__family_clustered | -0.61 | [-3.06, 0.09] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4082 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_price_delta__family_clustered | 0.076 | [-0.036, 0.259] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2072 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_exact_delta__family_clustered | 0.068 | [0.000, 0.139] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_median_delta | -0.61 | [-1.99, 0.42] | 95 | 381 | p_boot=0.2066 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta | -5.17 | [-7.86, -3.02] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_all_median_delta | -5.17 | [-7.86, -3.02] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_exact_delta | 0.021 | [0.005, 0.037] | 95 | 381 | p_boot=0.0068 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_price_delta | 0.010 | [-0.005, 0.027] | 95 | 381 | p_boot=0.2664 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | extras_per_scene_delta | 0.09 | [-0.02, 0.31] | 95 | 381 | p_boot=0.4722 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | scan_vol_ape_median_delta | -2.24 | [-4.42, -0.48] | 95 | 381 | p_boot=0.0182 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_median_delta | -1.09 | [-6.13, 6.45] | 55 | 226 | p_boot=0.8469 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_sgn_median_delta | -0.62 | [-5.92, 9.23] | 55 | 226 | p_boot=0.9793 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta_ownset | -5.17 | [-7.86, -3.02] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_paired_item_diff_median | -1.23 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_improved | 0.583 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_worse | 0.417 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_paired_diff_median | 1.22 |  | 55 | 55 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_improved | 0.382 |  | 55 |  |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_worse | 0.618 |  | 55 |  |  |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | vol_ape_median_delta__family_clustered | -0.61 | [-1.71, -0.17] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0046 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_price_delta__family_clustered | 0.010 | [0.005, 0.018] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0014 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_exact_delta__family_clustered | 0.021 | [0.003, 0.041] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0242 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_median_delta | -1.76 | [-3.39, -0.20] | 95 | 381 | p_boot=0.0316 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta | -5.08 | [-8.32, -3.38] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_all_median_delta | -5.08 | [-8.32, -3.38] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_exact_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_price_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | scan_vol_ape_median_delta | -2.46 | [-4.48, -0.84] | 95 | 381 | p_boot=0.0088 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median_delta | -2.13 | [-4.07, 1.91] | 55 | 226 | p_boot=0.3122 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median_delta | -3.10 | [-6.96, 0.20] | 55 | 226 | p_boot=0.0628 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta_ownset | -5.08 | [-8.32, -3.38] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_paired_item_diff_median | -1.16 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_improved | 0.583 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_worse | 0.417 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_paired_diff_median | -1.88 |  | 55 | 55 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 55 |  |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 55 |  |  |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median_delta__family_clustered | -1.76 | [-3.23, -0.48] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0002 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_price_delta__family_clustered | 0.000 | [0.000, 0.000] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_exact_delta__family_clustered | 0.000 | [0.000, 0.000] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_median_delta | 0.00 | [0.00, 0.08] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta | 0.00 | [-0.00, 0.00] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_all_median_delta | 0.00 | [-0.00, 0.00] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_exact_delta | 0.045 | [-0.005, 0.093] | 95 | 381 | p_boot=0.0854 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_price_delta | 0.010 | [-0.029, 0.049] | 95 | 381 | p_boot=0.6345 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | scan_vol_ape_median_delta | 0.00 | [0.00, 0.00] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_median_delta | -21.39 | [-25.83, -4.16] | 55 | 226 | p_boot=0.0108 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_sgn_median_delta | 22.51 | [6.61, 30.46] | 55 | 226 | p_boot=0.0026 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta_ownset | 0.00 | [-0.00, 0.00] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=1.0000 |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_paired_item_diff_median | 0.00 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_improved | 0.010 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_worse | 0.010 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_tied | 0.979 |  | 95 | 381 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_paired_diff_median | -7.65 |  | 55 | 55 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_improved | 0.709 |  | 55 |  |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_worse | 0.291 |  | 55 |  |  |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | vol_ape_median_delta__family_clustered | 0.00 | [0.00, 0.06] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_price_delta__family_clustered | 0.010 | [-0.066, 0.172] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.8671 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_exact_delta__family_clustered | 0.045 | [-0.067, 0.211] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6753 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | vol_ape_median_interaction | 0.07 | [-0.77, 1.21] | 95 | 381 | p_boot=0.7109 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_price_interaction | 0.000 | [-0.043, 0.045] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_exact_interaction | 0.010 | [-0.024, 0.045] | 95 | 381 | p_boot=0.5627 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | scan_vol_ape_median_interaction | -0.24 | [-1.92, 1.15] | 95 | 381 | p_boot=0.7315 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | kcal_pop | kcal_scan_ape_median_interaction | -0.56 | [-12.98, 9.26] | 55 | 226 | p_boot=0.8635 |
| 4 / 7 | H1 | all | estimate_median_ape_diff | -1.29 | [-2.97, -0.41] | 95 | 381 |  |
| 4 / 7 | H1 | all | ci_half_width | 1.28 |  | 95 |  | (U - L) / 2, as quoted in appendix B6 |
| 4 / 7 | H1 | all | estimate_median_ape_diff__family_clustered | -1.29 | [-5.21, -0.17] | 95 |  |  |
| 4 / 7 | H1 | all | label__family_clustered | SUPPORTED |  | 95 |  |  |
| 4 / 7 | H1 | all | label | SUPPORTED |  | 95 |  |  |
| 4 / 7 | H2 (diagnostic) | all | estimate | -1.76 | [-3.39, -0.20] | 95 |  | C6 vol_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H2 (diagnostic) | all | p_boot | 0.0316 |  | 95 |  |  |
| 4 / 7 | H2 (diagnostic) | all | p_holm | 0.0632 |  | 95 |  |  |
| 4 / 7 | H2 (diagnostic) | all | label | NOT SHOWN |  | 95 |  |  |
| 4 / 7 | H3a | all | estimate | 0.08 | [0.02, 0.13] | 95 |  | C3 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H3a | all | p_boot | 0.0156 |  | 95 |  |  |
| 4 / 7 | H3a | all | p_holm | 0.0468 |  | 95 |  |  |
| 4 / 7 | H3a | all | label | SUPPORTED |  | 95 |  |  |
| 4 / 7 | H4 | all | estimate | 0.01 | [-0.03, 0.05] | 95 |  | C7 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H4 | all | p_boot | 0.6345 |  | 95 |  |  |
| 4 / 7 | H4 | all | p_holm | 0.6345 |  | 95 |  |  |
| 4 / 7 | H4 | all | label | NOT SHOWN |  | 95 |  |  |
| 4 / 7 | H5 | all | estimate | -26.73 | [-32.31, -15.62] | 95 |  | C1 kcal_scan_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H5 | all | p_boot | 0.0002 |  | 95 |  |  |
| 4 / 7 | H5 | all | p_holm | 0.0008 |  | 95 |  |  |
| 4 / 7 | H5 | all | label | SUPPORTED |  | 95 |  |  |
| 4 / 7 | H3a | all | estimate_exact_level | 0.06 | [0.01, 0.10] | 95 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H4 | all | estimate_exact_level | 0.04 | [-0.01, 0.09] | 95 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H3b | all | estimate | -0.67 | [-1.78, -0.18] | 95 |  | C3 median strict APE; upper bound vs +2.0 |
| 4 / 7 | H3b | all | label | NO HARM |  | 95 |  |  |
| 7.3 | FROZEN1 | all | harm_flag_count | 0.00 |  | 95 |  | none |
| 7.3 | FROZEN1 | all | harmful | no harm flag |  | 95 |  |  |
| 7.3 | CAP | all | harm_flag_count | 0.00 |  | 95 |  | none |
| 7.3 | CAP | all | harmful | no harm flag |  | 95 |  |  |
| 7.3 | SEG | all | harm_flag_count | 0.00 |  | 95 |  | none |
| 7.3 | SEG | all | harmful | no harm flag |  | 95 |  |  |
| 7.4 | CAP | all | admitted_by_component_rule | not admitted |  | 95 |  |  |
| 7.4 | SEG | all | admitted_by_component_rule | admitted |  | 95 |  |  |
| 7.4 | ship | all | ships | FROZEN1 |  | 95 |  | H1 SUPPORTED and no harm flag |
| 5 S3 | BASE | S3_seen_families | vol_ape_median | 10.91 | [9.90, 12.77] | 95 | 381 |  |
| 5 S3 | FROZEN1 | S3_seen_families | vol_ape_median | 9.62 | [8.26, 10.49] | 95 | 381 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_seen_families | vol_ape_median_delta | -1.29 | [-2.97, -0.41] | 95 | 381 | p_boot=0.0058 |
| 5 S3 | list | family_status=fresh_only | n_scenes | 0.00 |  | 0 |  | counts only |
| 5 S3 | list | family_status=mixed | n_scenes | 0.00 |  | 0 |  | counts only |
| 5 S3 | list | family_status=seen_only | n_scenes | 95.00 |  | 95 |  | counts only |
| 5 S4 | BASE | S4_scenes_without_old_pool_mesh | vol_ape_median | 13.01 | [10.86, 14.50] | 37 | 140 |  |
| 5 S4 | FROZEN1 | S4_scenes_without_old_pool_mesh | vol_ape_median | 10.38 | [8.50, 11.91] | 37 | 140 |  |
| 5 S4 | C1: FROZEN1 - BASE | S4_scenes_without_old_pool_mesh | vol_ape_median_delta | -2.63 | [-4.41, -0.68] | 37 | 140 | p_boot=0.0064 |
| 5 S5 | BASE | S5_convex_items | vol_ape_median | 10.33 | [8.95, 11.95] | 95 | 315 |  |
| 5 S5 | FROZEN1 | S5_convex_items | vol_ape_median | 8.55 | [7.25, 10.10] | 95 | 315 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_convex_items | vol_ape_median_delta | -1.78 | [-3.10, -0.48] | 95 | 315 | p_boot=0.0070 |
| 5 S5 | BASE | S5_concave_items | vol_ape_median | 17.29 | [12.19, 22.02] | 49 | 66 |  |
| 5 S5 | FROZEN1 | S5_concave_items | vol_ape_median | 14.50 | [10.56, 20.29] | 49 | 66 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_concave_items | vol_ape_median_delta | -2.79 | [-6.38, 2.46] | 49 | 66 | p_boot=0.3060 |
| 5 S6 | BASE | S6_recipe_v1 | vol_ape_median | 10.20 | [8.81, 12.27] | 50 | 197 |  |
| 5 S6 | FROZEN1 | S6_recipe_v1 | vol_ape_median | 8.74 | [7.34, 10.23] | 50 | 197 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v1 | vol_ape_median_delta | -1.46 | [-2.84, -0.33] | 50 | 197 | p_boot=0.0198 |
| 5 S6 | BASE | S6_recipe_v2 | vol_ape_median | 12.78 | [9.95, 15.26] | 45 | 184 |  |
| 5 S6 | FROZEN1 | S6_recipe_v2 | vol_ape_median | 10.38 | [8.38, 12.21] | 45 | 184 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v2 | vol_ape_median_delta | -2.39 | [-4.26, 0.05] | 45 | 184 | p_boot=0.0604 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 54.26 | [49.83, 57.77] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 31.11 | [24.91, 37.02] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median_delta | -23.15 | [-29.90, -15.87] | 95 | 381 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -51.59 | [-55.80, -43.98] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -26.19 | [-32.50, -20.21] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median_delta | 25.40 | [15.46, 32.20] | 95 | 381 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 51.86 | [46.39, 57.69] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 32.30 | [28.56, 36.15] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean_delta | -19.56 | [-26.31, -12.92] | 95 | 381 | p_boot=0.0002 |
| 5 S8 | BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median | 11.20 | [10.00, 13.11] | 89 | 359 |  |
| 5 S8 | FROZEN1 | S8_scenes_with_repaired_mesh_item | vol_ape_median | 9.38 | [8.24, 10.57] | 89 | 359 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median_delta | -1.82 | [-3.29, -0.44] | 89 | 359 | p_boot=0.0028 |
| 5 S8 | BASE | S8_welded_only_scenes | vol_ape_median | 9.92 | [7.27, 17.16] | 6 | 22 |  |
| 5 S8 | FROZEN1 | S8_welded_only_scenes | vol_ape_median | 9.80 | [5.89, 19.73] | 6 | 22 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_welded_only_scenes | vol_ape_median_delta | -0.12 | [-6.73, 10.49] | 6 | 22 | p_boot=0.8729 |
| 5 S11 | BASE | S11_identity_bit_exact_scenes | vol_ape_median | 10.91 | [9.71, 12.66] | 80 | 317 |  |
| 5 S11 | FROZEN1 | S11_identity_bit_exact_scenes | vol_ape_median | 9.38 | [7.98, 10.46] | 80 | 317 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_bit_exact_scenes | vol_ape_median_delta | -1.53 | [-3.16, -0.46] | 80 | 317 | p_boot=0.0030 |
| 5 S11 | BASE | S11_identity_roundoff_only_scenes | vol_ape_median | 11.90 | [7.84, 15.39] | 15 | 64 |  |
| 5 S11 | FROZEN1 | S11_identity_roundoff_only_scenes | vol_ape_median | 10.38 | [7.41, 12.52] | 15 | 64 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_roundoff_only_scenes | vol_ape_median_delta | -1.52 | [-4.55, 1.97] | 15 | 64 | p_boot=0.4600 |
| B15 | BASE | primary vs masks-first (family M) | refine_mode_differs_share | 0.053 |  | 95 |  | scenes whose refine_mode differs between the automatic order and the masks-first order |
| B15 | BASE | primary vs masks-first (family M) | refine_mode_differs_count | 5.00 |  | 95 |  |  |
| B15 | BASE | primary vs masks-first (family M) | refine_accepted_in_one_order_only_share | 0.053 |  | 95 |  | a refine_mode that counts as accepted ('accept' in it, or 'refine...') in exactly one of the two orders |
| B15 | BASE | transition primary -> M | refine_mode refine -> refine | 90.00 |  | 90 |  |  |
| B15 | BASE | transition primary -> M | refine_mode refine -> refused | 1.00 |  | 1 |  |  |
| B15 | BASE | transition primary -> M | refine_mode refused -> refine | 4.00 |  | 4 |  |  |
| B15 | BASE | primary vs masks-first (family M) | carve_used_differs_share | 0.011 |  | 95 |  | carve-gate disagreement between the two orders |
| B15 | BASE | primary vs masks-first (family M) | items_volume_changed_gt_2pct_share | 0.241 |  |  | 381 | items found in both runs whose V_hat differs by more than 2 % |
| B15 | BASE | primary vs masks-first (family M) | items_volume_changed_gt_2pct_count | 92.00 |  |  | 381 |  |
| B15 | CAP | primary vs masks-first (family M) | refine_mode_differs_share | 0.063 |  | 95 |  | scenes whose refine_mode differs between the automatic order and the masks-first order |
| B15 | CAP | primary vs masks-first (family M) | refine_mode_differs_count | 6.00 |  | 95 |  |  |
| B15 | CAP | primary vs masks-first (family M) | refine_accepted_in_one_order_only_share | 0.063 |  | 95 |  | a refine_mode that counts as accepted ('accept' in it, or 'refine...') in exactly one of the two orders |
| B15 | CAP | transition primary -> M | refine_mode refine -> refine | 89.00 |  | 89 |  |  |
| B15 | CAP | transition primary -> M | refine_mode refine -> refused | 3.00 |  | 3 |  |  |
| B15 | CAP | transition primary -> M | refine_mode refused -> refine | 3.00 |  | 3 |  |  |
| B15 | CAP | primary vs masks-first (family M) | carve_used_differs_share | 0.011 |  | 95 |  | carve-gate disagreement between the two orders |
| B15 | CAP | primary vs masks-first (family M) | items_volume_changed_gt_2pct_share | 0.307 |  |  | 381 | items found in both runs whose V_hat differs by more than 2 % |
| B15 | CAP | primary vs masks-first (family M) | items_volume_changed_gt_2pct_count | 117.00 |  |  | 381 |  |
| B15 | SEG | primary vs masks-first (family M) | refine_mode_differs_share | 0.053 |  | 95 |  | scenes whose refine_mode differs between the automatic order and the masks-first order |
| B15 | SEG | primary vs masks-first (family M) | refine_mode_differs_count | 5.00 |  | 95 |  |  |
| B15 | SEG | primary vs masks-first (family M) | refine_accepted_in_one_order_only_share | 0.053 |  | 95 |  | a refine_mode that counts as accepted ('accept' in it, or 'refine...') in exactly one of the two orders |
| B15 | SEG | transition primary -> M | refine_mode refine -> refine | 90.00 |  | 90 |  |  |
| B15 | SEG | transition primary -> M | refine_mode refine -> refused | 1.00 |  | 1 |  |  |
| B15 | SEG | transition primary -> M | refine_mode refused -> refine | 4.00 |  | 4 |  |  |
| B15 | SEG | primary vs masks-first (family M) | carve_used_differs_share | 0.011 |  | 95 |  | carve-gate disagreement between the two orders |
| B15 | SEG | primary vs masks-first (family M) | items_volume_changed_gt_2pct_share | 0.236 |  |  | 381 | items found in both runs whose V_hat differs by more than 2 % |
| B15 | SEG | primary vs masks-first (family M) | items_volume_changed_gt_2pct_count | 90.00 |  |  | 381 |  |
| B15 | FROZEN1 | primary vs masks-first (family M) | refine_mode_differs_share | 0.063 |  | 95 |  | scenes whose refine_mode differs between the automatic order and the masks-first order |
| B15 | FROZEN1 | primary vs masks-first (family M) | refine_mode_differs_count | 6.00 |  | 95 |  |  |
| B15 | FROZEN1 | primary vs masks-first (family M) | refine_accepted_in_one_order_only_share | 0.063 |  | 95 |  | a refine_mode that counts as accepted ('accept' in it, or 'refine...') in exactly one of the two orders |
| B15 | FROZEN1 | transition primary -> M | refine_mode refine -> refine | 89.00 |  | 89 |  |  |
| B15 | FROZEN1 | transition primary -> M | refine_mode refine -> refused | 3.00 |  | 3 |  |  |
| B15 | FROZEN1 | transition primary -> M | refine_mode refused -> refine | 3.00 |  | 3 |  |  |
| B15 | FROZEN1 | primary vs masks-first (family M) | carve_used_differs_share | 0.011 |  | 95 |  | carve-gate disagreement between the two orders |
| B15 | FROZEN1 | primary vs masks-first (family M) | items_volume_changed_gt_2pct_share | 0.318 |  |  | 381 | items found in both runs whose V_hat differs by more than 2 % |
| B15 | FROZEN1 | primary vs masks-first (family M) | items_volume_changed_gt_2pct_count | 121.00 |  |  | 381 |  |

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
