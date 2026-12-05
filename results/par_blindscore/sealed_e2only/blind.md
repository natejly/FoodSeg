# par_blindscore: independent recomputation of the CONFIRM scoring

Rows: `/home/nate/data/foodseg_par/blindscore/sealed/e2only` (variant `iphone_v2`), label `S10_e2only`; seed 0, B = 10000; N = 22 scenes, 91 scored GT items; **UNDERPOWERED (N < 100, 6.4)**.
Script sha256 `e2403e7753ea2ce2`; switches in force: exact_source=recomputed, name_norm=literal, rnri_basis=items, missed_share_basis=scenes, pct_method=linear, label_precedence=supported, mass_suspect_source=published, item_kcal_scope=items, found_only_clusters=all, item_values=recomputed, subset_clusters=scenes_with_items, tie_tol=0.0, s4_unknown=not_true, exploratory=True, family=True, sensitivity=True, force=False.

**EXPLORATORY ROOT (B12 / B15 / S9): the labels below are not decisions, no label of section 7 is attached to this root and nothing in it changes a verdict.**

**The H1 contrast on the S11 bit-exact scenes (+1.13 [-7.11, +18.64]) disagrees in sign with the primary (-3.75) (B19.7).**

## Hypotheses (section 4, labels of section 7)

| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |
|---|---|---|---|---|---|---|
| H1 | -3.75 | [-8.56, 9.23] |  |  |  | no label (exploratory): INCONCLUSIVE |
| H2 | -1.16 | [-6.74, 2.05] | 0.3144 | 0.6287 |  | no label (exploratory): NOT SHOWN (GTM diagnostic arms) |
| H3a | 0.231 | [0.120, 0.333] | 0.0002 | 0.0008 | 0.198 [0.110, 0.293] | no label (exploratory): SUPPORTED |
| H3b | 0.68 | [-0.45, 3.14] |  |  |  | no label (exploratory): HARM POSSIBLE |
| H4 | 0.132 | [0.032, 0.226] | 0.0198 | 0.0594 | 0.110 [0.013, 0.195] | no label (exploratory): NOT SHOWN |
| H5 | -15.73 | [-46.31, 41.41] | 0.6281 | 0.6287 |  | no label (exploratory): NOT SHOWN |

H1 family-clustered interval (B2, sensitivity): [-6.59, 3.87] -> INCONCLUSIVE.

## Harm criteria (7.3) and what ships (7.4)

* FROZEN1 against BASE: no harm flag
* CAP against BASE: no harm flag
* SEG against BASE: no harm flag
* Ships: **BASE** (component rule: no candidate admitted).
* CAP: not admitted by the component rule (median strict APE 24.08).
* SEG: not admitted by the component rule (median strict APE 27.94).

## Data checks (published derived columns against the recomputation)

| check | description | n checked | n disagree | max abs diff |
|---|---|---|---|---|
| M0_truth_agrees_across_arms | truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal) | 1001 | 0 |  |
| ape | published ape vs 100 abs(V_hat/V_g - 1) (found rows) | 816 | 0 | 0 |
| signed | published signed vs 100(V_hat/V_g - 1) (found rows) | 816 | 0 | 0 |
| exact | published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows) | 816 | 0 | 0 |
| k_ape | published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows) | 780 | 0 | 0 |
| missed_share | published per-scene missed_share vs missed items / scored items | 198 | 0 | 0 |
| kcal_pop | published kcal_pop vs kcal_ok and not any_mass_suspect (3.4) | 198 | 0 | 0 |
| n_scored | published n_scored vs number of scored GT items of the scene | 198 | 0 | 0 |
| tot_v_sgn | published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only) | 159 | 0 | 4.44e-14 |
| tot_k_sgn | published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only) | 151 | 0 | 5.68e-14 |
| leftover_v | volume implied for extras + absorbed fragments by tot_v_sgn is not negative | 198 | 0 | 5.68e-14 |
| leftover_k | kcal implied for extras + absorbed fragments by tot_k_sgn is not negative | 189 | 0 | 5.68e-14 |
| n_items | n_items = found rows + absorbed fragments + extras | 198 | 0 | 0 |
| abs_v | tot_v_ape = abs(tot_v_sgn) | 198 | 0 | 0 |
| abs_k | tot_k_ape = abs(tot_k_sgn) | 189 | 0 | 0 |
| row_item_unique | a kept item is the row of at most one GT item (row_item unique within arm and scene) | 816 | 0 | 0 |
| price_ge_exact | an item that is exact also carries price = 1 (3.3 M9: price = exact or ...) | 440 | 0 | 0 |
| crash_published | published per-scan APE of a crash cell is 100 (8.4) | 0 | 0 | 0 |
| crash_found_rows | a crash cell has no found item rows (8.4) | 0 | 0 | 0 |
| extra_vol_share | published extra_vol_share vs the share implied by tot_v_sgn and the row volumes (cells without absorbed fragments) | 198 | 0 | 3.5e-16 |
| kcal_pop_finite | every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4) | 45 | 0 | 0 |
| item_rows_absent | every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2) | 819 | 0 | 0 |
| price_closure | rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price') | 819 | 0 |  |
| convex | published convex flag vs convexity >= 0.8411 (3.2 M8) | 91 | 0 |  |
| crash_rows_csv | cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8) | 0 | 0 |  |

## All quantities

| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |
|---|---|---|---|---|---|---|---|---|
| 3.2 M5 / 3.6 | BASE | all | vol_ape_median | 27.25 | [21.35, 30.96] | 22 | 91 |  |
| 3.2 M6 / 3.6 | BASE | all | signed_found_median | 24.70 | [13.00, 29.60] | 22 | 91 |  |
| 3.2 M6 (secondary) | BASE | all | signed_all_median | 24.70 | [13.00, 29.60] | 22 | 91 |  |
| 3.6 | BASE | all | ape_le10_share | 0.187 | [0.099, 0.290] | 22 | 91 |  |
| 3.6 | BASE | all | ape_capped_mean | 33.49 | [26.83, 40.69] | 22 | 91 |  |
| 3.6 | BASE | all | ape_p90 | 72.03 | [52.87, 131.13] | 22 | 91 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | BASE | all | rnri_exact | 0.110 | [0.060, 0.163] | 22 | 91 |  |
| 3.3 M9 | BASE | all | rnri_price | 0.143 | [0.085, 0.209] | 22 | 91 |  |
| 3.3 M9 | BASE | all | name_acc_found_exact | 0.110 | [0.060, 0.163] | 22 | 91 |  |
| 3.3 M9 | BASE | all | name_acc_found_price | 0.143 | [0.085, 0.209] | 22 | 91 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_median | 56.66 | [43.93, 69.71] | 22 | 60 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_mean | 61.44 | [50.87, 73.49] | 22 | 60 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_median | 15.94 | [8.47, 25.16] | 22 | 91 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_mean | 23.45 | [14.57, 33.37] | 22 | 91 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_median | 39.19 | [12.28, 62.77] | 5 | 19 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_mean | 37.16 | [17.79, 56.53] | 5 | 19 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_sgn_median | 12.28 | [-58.96, 62.77] | 5 | 19 |  |
| 3.1 M2 / 3.6 | BASE | all | extras_per_scene | 0.59 | [0.09, 1.41] | 22 | 91 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | BASE | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | BASE | all | extra_volume_share_mean | 0.021 | [0.002, 0.046] | 22 | 91 | source: published |
| B2 | BASE | all/family-clustered | vol_ape_median__family_clustered | 27.25 | [19.67, 35.65] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | BASE | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | BASE | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | BASE | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | BASE | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | BASE | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | BASE | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | BASE | all | runtime_mean_s | 97.47 |  | 22 |  |  |
| 3.6 | BASE | all | runtime_median_s | 94.55 |  | 22 |  |  |
| 3.2 M5 / 3.6 | CAP | all | vol_ape_median | 24.08 | [17.06, 37.27] | 22 | 91 |  |
| 3.2 M6 / 3.6 | CAP | all | signed_found_median | 12.97 | [1.08, 22.16] | 22 | 90 |  |
| 3.2 M6 (secondary) | CAP | all | signed_all_median | 12.28 | [0.97, 22.10] | 22 | 91 |  |
| 3.6 | CAP | all | ape_le10_share | 0.209 | [0.116, 0.322] | 22 | 91 |  |
| 3.6 | CAP | all | ape_capped_mean | 33.63 | [25.15, 43.29] | 22 | 91 |  |
| 3.6 | CAP | all | ape_p90 | 91.68 | [51.60, 125.11] | 22 | 91 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_items | 0.011 | [0.000, 0.037] | 22 | 91 |  |
| 3.3 M9 | CAP | all | rnri_exact | 0.099 | [0.044, 0.163] | 22 | 91 |  |
| 3.3 M9 | CAP | all | rnri_price | 0.165 | [0.095, 0.244] | 22 | 91 |  |
| 3.3 M9 | CAP | all | name_acc_found_exact | 0.100 | [0.045, 0.165] | 22 | 91 |  |
| 3.3 M9 | CAP | all | name_acc_found_price | 0.167 | [0.096, 0.245] | 22 | 91 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_median | 57.88 | [49.06, 82.16] | 22 | 60 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_mean | 64.51 | [50.77, 82.19] | 22 | 60 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_median | 10.45 | [7.22, 21.16] | 22 | 91 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_mean | 23.95 | [12.59, 39.02] | 22 | 91 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_median | 30.52 | [23.60, 73.60] | 5 | 19 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_mean | 39.47 | [27.65, 56.75] | 5 | 19 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_sgn_median | -23.60 | [-39.36, 73.60] | 5 | 19 |  |
| 3.1 M2 / 3.6 | CAP | all | extras_per_scene | 0.95 | [0.41, 1.68] | 22 | 91 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_scenes | 0.023 | [0.000, 0.068] | 22 | 91 |  |
| 8.4 / 3.6 | CAP | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | CAP | all | extra_volume_share_mean | 0.069 | [0.022, 0.134] | 22 | 91 | source: published |
| B2 | CAP | all/family-clustered | vol_ape_median__family_clustered | 24.08 | [15.86, 36.61] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | CAP | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | CAP | all | n_found_items | 90.00 |  | 22 | 91 |  |
| 3.6 | CAP | all | n_missed_items | 1.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | CAP | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | CAP | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | CAP | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | CAP | all | runtime_mean_s | 91.86 |  | 22 |  |  |
| 3.6 | CAP | all | runtime_median_s | 91.30 |  | 22 |  |  |
| 3.2 M5 / 3.6 | SEG | all | vol_ape_median | 27.94 | [21.96, 35.65] | 22 | 91 |  |
| 3.2 M6 / 3.6 | SEG | all | signed_found_median | 24.99 | [13.20, 29.60] | 22 | 91 |  |
| 3.2 M6 (secondary) | SEG | all | signed_all_median | 24.99 | [13.20, 29.60] | 22 | 91 |  |
| 3.6 | SEG | all | ape_le10_share | 0.198 | [0.108, 0.301] | 22 | 91 |  |
| 3.6 | SEG | all | ape_capped_mean | 33.62 | [26.88, 40.85] | 22 | 91 |  |
| 3.6 | SEG | all | ape_p90 | 71.55 | [53.74, 131.13] | 22 | 91 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | SEG | all | rnri_exact | 0.308 | [0.218, 0.407] | 22 | 91 |  |
| 3.3 M9 | SEG | all | rnri_price | 0.374 | [0.278, 0.474] | 22 | 91 |  |
| 3.3 M9 | SEG | all | name_acc_found_exact | 0.308 | [0.218, 0.407] | 22 | 91 |  |
| 3.3 M9 | SEG | all | name_acc_found_price | 0.374 | [0.278, 0.474] | 22 | 91 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_median | 48.92 | [23.84, 62.17] | 22 | 60 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_mean | 48.47 | [38.13, 58.95] | 22 | 60 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_median | 16.06 | [8.47, 28.66] | 22 | 91 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_mean | 23.89 | [14.99, 33.72] | 22 | 91 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_median | 12.19 | [5.29, 70.33] | 5 | 19 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_mean | 21.44 | [6.99, 45.92] | 5 | 19 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_sgn_median | 12.19 | [-5.29, 70.33] | 5 | 19 |  |
| 3.1 M2 / 3.6 | SEG | all | extras_per_scene | 0.41 | [0.00, 1.18] | 22 | 91 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | SEG | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | SEG | all | extra_volume_share_mean | 0.012 | [0.000, 0.033] | 22 | 91 | source: published |
| B2 | SEG | all/family-clustered | vol_ape_median__family_clustered | 27.94 | [19.66, 37.08] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | SEG | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | SEG | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | SEG | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | SEG | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | SEG | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | SEG | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | SEG | all | runtime_mean_s | 218.37 |  | 22 |  |  |
| 3.6 | SEG | all | runtime_median_s | 214.15 |  | 22 |  |  |
| 3.2 M5 / 3.6 | FROZEN1 | all | vol_ape_median | 23.50 | [17.35, 36.61] | 22 | 91 |  |
| 3.2 M6 / 3.6 | FROZEN1 | all | signed_found_median | 14.89 | [4.00, 23.50] | 22 | 91 |  |
| 3.2 M6 (secondary) | FROZEN1 | all | signed_all_median | 14.89 | [4.00, 23.50] | 22 | 91 |  |
| 3.6 | FROZEN1 | all | ape_le10_share | 0.209 | [0.110, 0.329] | 22 | 91 |  |
| 3.6 | FROZEN1 | all | ape_capped_mean | 33.08 | [24.83, 42.53] | 22 | 91 |  |
| 3.6 | FROZEN1 | all | ape_p90 | 83.44 | [51.17, 123.12] | 22 | 91 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | FROZEN1 | all | rnri_exact | 0.275 | [0.198, 0.361] | 22 | 91 |  |
| 3.3 M9 | FROZEN1 | all | rnri_price | 0.341 | [0.256, 0.432] | 22 | 91 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_exact | 0.275 | [0.198, 0.361] | 22 | 91 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_price | 0.341 | [0.256, 0.432] | 22 | 91 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_median | 37.86 | [20.08, 51.84] | 22 | 60 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_mean | 44.62 | [35.05, 54.14] | 22 | 60 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_median | 11.53 | [6.17, 24.62] | 22 | 91 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_mean | 20.84 | [12.78, 29.97] | 22 | 91 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_median | 23.45 | [13.46, 54.00] | 5 | 19 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_mean | 26.81 | [16.66, 41.02] | 5 | 19 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_sgn_median | 13.46 | [-23.45, 54.00] | 5 | 19 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | extras_per_scene | 0.55 | [0.09, 1.27] | 22 | 91 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | FROZEN1 | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | FROZEN1 | all | extra_volume_share_mean | 0.022 | [0.002, 0.051] | 22 | 91 | source: published |
| B2 | FROZEN1 | all/family-clustered | vol_ape_median__family_clustered | 23.50 | [17.34, 36.35] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | FROZEN1 | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | FROZEN1 | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | FROZEN1 | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | FROZEN1 | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | FROZEN1 | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | FROZEN1 | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | FROZEN1 | all | runtime_mean_s | 164.07 |  | 22 |  |  |
| 3.6 | FROZEN1 | all | runtime_median_s | 164.80 |  | 22 |  |  |
| 3.2 M5 / 3.6 | NAM8 | all | vol_ape_median | 23.96 | [17.34, 36.61] | 22 | 91 |  |
| 3.2 M6 / 3.6 | NAM8 | all | signed_found_median | 14.54 | [2.89, 23.26] | 22 | 89 |  |
| 3.2 M6 (secondary) | NAM8 | all | signed_all_median | 13.65 | [1.50, 22.65] | 22 | 91 |  |
| 3.6 | NAM8 | all | ape_le10_share | 0.198 | [0.098, 0.318] | 22 | 91 |  |
| 3.6 | NAM8 | all | ape_capped_mean | 33.61 | [25.06, 43.33] | 22 | 91 |  |
| 3.6 | NAM8 | all | ape_p90 | 91.68 | [51.32, 107.44] | 22 | 91 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_items | 0.022 | [0.000, 0.074] | 22 | 91 |  |
| 3.3 M9 | NAM8 | all | rnri_exact | 0.165 | [0.095, 0.250] | 22 | 91 |  |
| 3.3 M9 | NAM8 | all | rnri_price | 0.209 | [0.128, 0.302] | 22 | 91 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_exact | 0.169 | [0.097, 0.253] | 22 | 91 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_price | 0.213 | [0.131, 0.308] | 22 | 91 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_median | 55.94 | [42.62, 80.60] | 22 | 60 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_mean | 65.86 | [46.13, 93.26] | 22 | 60 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_median | 8.96 | [6.17, 24.62] | 22 | 91 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_mean | 24.69 | [12.55, 40.76] | 22 | 91 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_median | 34.13 | [9.12, 93.02] | 5 | 19 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_mean | 39.68 | [17.63, 68.23] | 5 | 19 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_sgn_median | 9.12 | [-34.13, 93.02] | 5 | 19 |  |
| 3.1 M2 / 3.6 | NAM8 | all | extras_per_scene | 0.73 | [0.18, 1.50] | 22 | 91 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_scenes | 0.045 | [0.000, 0.136] | 22 | 91 |  |
| 8.4 / 3.6 | NAM8 | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | NAM8 | all | extra_volume_share_mean | 0.071 | [0.007, 0.170] | 22 | 91 | source: published |
| B2 | NAM8 | all/family-clustered | vol_ape_median__family_clustered | 23.96 | [17.03, 36.35] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | NAM8 | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | NAM8 | all | n_found_items | 89.00 |  | 22 | 91 |  |
| 3.6 | NAM8 | all | n_missed_items | 2.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | NAM8 | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | NAM8 | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | NAM8 | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | NAM8 | all | runtime_mean_s | 161.60 |  | 22 |  |  |
| 3.6 | NAM8 | all | runtime_median_s | 169.45 |  | 22 |  |  |
| 3.2 M5 / 3.6 | GTM_T0 (diagnostic) | all | vol_ape_median | 28.07 | [21.94, 36.46] | 22 | 91 |  |
| 3.2 M6 / 3.6 | GTM_T0 (diagnostic) | all | signed_found_median | 26.62 | [17.86, 36.07] | 22 | 91 |  |
| 3.2 M6 (secondary) | GTM_T0 (diagnostic) | all | signed_all_median | 26.62 | [17.86, 36.07] | 22 | 91 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_le10_share | 0.209 | [0.111, 0.317] | 22 | 91 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_capped_mean | 35.06 | [28.40, 42.14] | 22 | 91 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_p90 | 68.09 | [63.97, 135.41] | 22 | 91 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_median | 26.65 | [18.18, 44.72] | 22 | 60 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_mean | 35.63 | [27.42, 44.67] | 22 | 60 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_median | 17.25 | [9.95, 30.56] | 22 | 91 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_mean | 25.87 | [16.78, 36.42] | 22 | 91 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 10.04 | [3.58, 65.18] | 5 | 19 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 29.92 | [7.01, 53.27] | 5 | 19 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 3.58 | [-10.04, 65.18] | 5 | 19 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 22 | 91 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | GTM_T0 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 22 | 91 | source: published |
| B2 | GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 28.07 | [19.47, 36.16] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T0 (diagnostic) | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | GTM_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_mean_s | 75.85 |  | 22 |  |  |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_median_s | 64.60 |  | 22 |  |  |
| 3.2 M5 / 3.6 | GTM_T2 (diagnostic) | all | vol_ape_median | 26.91 | [19.06, 34.03] | 22 | 91 |  |
| 3.2 M6 / 3.6 | GTM_T2 (diagnostic) | all | signed_found_median | 24.67 | [17.61, 32.36] | 22 | 91 |  |
| 3.2 M6 (secondary) | GTM_T2 (diagnostic) | all | signed_all_median | 24.67 | [17.61, 32.36] | 22 | 91 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_le10_share | 0.231 | [0.150, 0.323] | 22 | 91 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_capped_mean | 32.86 | [26.71, 39.75] | 22 | 91 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_p90 | 64.76 | [53.04, 111.25] | 22 | 91 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 22 | 91 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_median | 26.87 | [19.04, 42.13] | 22 | 60 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_mean | 35.70 | [27.64, 44.83] | 22 | 60 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_median | 15.01 | [9.64, 26.89] | 22 | 91 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_mean | 23.16 | [14.37, 33.98] | 22 | 91 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 18.81 | [5.55, 56.48] | 5 | 19 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 28.58 | [8.35, 48.82] | 5 | 19 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 5.91 | [-18.81, 56.48] | 5 | 19 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 22 | 91 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | GTM_T2 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 22 | 91 | source: published |
| B2 | GTM_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 26.91 | [17.61, 35.55] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T2 (diagnostic) | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | GTM_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_mean_s | 88.16 |  | 22 |  |  |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_median_s | 81.25 |  | 22 |  |  |
| 3.2 M5 / 3.6 | ORN_T0 (diagnostic) | all | vol_ape_median | 27.94 | [21.96, 35.91] | 22 | 91 |  |
| 3.2 M6 / 3.6 | ORN_T0 (diagnostic) | all | signed_found_median | 24.99 | [13.20, 29.60] | 22 | 91 |  |
| 3.2 M6 (secondary) | ORN_T0 (diagnostic) | all | signed_all_median | 24.99 | [13.20, 29.60] | 22 | 91 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_le10_share | 0.198 | [0.108, 0.301] | 22 | 91 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_capped_mean | 33.61 | [26.88, 40.83] | 22 | 91 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_p90 | 71.55 | [53.74, 131.13] | 22 | 91 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_exact | 0.934 | [0.854, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_price | 0.934 | [0.854, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_exact | 0.934 | [0.854, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_price | 0.934 | [0.854, 1.000] | 22 | 91 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_median | 31.06 | [20.12, 50.65] | 22 | 60 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_mean | 38.41 | [30.38, 47.08] | 22 | 60 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_median | 16.06 | [8.47, 28.62] | 22 | 91 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_mean | 23.89 | [15.00, 33.72] | 22 | 91 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 11.27 | [0.94, 64.07] | 5 | 19 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 27.92 | [3.80, 52.05] | 5 | 19 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 2.93 | [-11.27, 64.07] | 5 | 19 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | extras_per_scene | 0.36 | [0.00, 1.05] | 22 | 91 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | ORN_T0 (diagnostic) | all | extra_volume_share_mean | 0.011 | [0.000, 0.033] | 22 | 91 | source: published |
| B2 | ORN_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 27.94 | [19.66, 37.08] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T0 (diagnostic) | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | ORN_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_mean_s | 114.86 |  | 22 |  |  |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_median_s | 112.10 |  | 22 |  |  |
| 3.2 M5 / 3.6 | ORN_T2 (diagnostic) | all | vol_ape_median | 23.50 | [17.35, 36.61] | 22 | 91 |  |
| 3.2 M6 / 3.6 | ORN_T2 (diagnostic) | all | signed_found_median | 14.89 | [4.51, 23.50] | 22 | 91 |  |
| 3.2 M6 (secondary) | ORN_T2 (diagnostic) | all | signed_all_median | 14.89 | [4.51, 23.50] | 22 | 91 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_le10_share | 0.209 | [0.110, 0.329] | 22 | 91 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_capped_mean | 33.11 | [24.83, 42.52] | 22 | 91 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_p90 | 83.44 | [51.17, 123.12] | 22 | 91 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_exact | 0.945 | [0.865, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_price | 0.945 | [0.865, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_exact | 0.945 | [0.865, 1.000] | 22 | 91 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_price | 0.945 | [0.865, 1.000] | 22 | 91 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_median | 28.62 | [23.01, 35.14] | 22 | 60 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_mean | 36.27 | [29.67, 43.39] | 22 | 60 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_median | 11.53 | [6.17, 24.62] | 22 | 91 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_mean | 20.93 | [12.86, 30.03] | 22 | 91 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 14.39 | [0.87, 53.32] | 5 | 19 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 22.48 | [5.34, 40.75] | 5 | 19 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 5.27 | [-14.39, 53.32] | 5 | 19 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | extras_per_scene | 0.55 | [0.09, 1.27] | 22 | 91 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 22 | 91 |  |
| B9.2 | ORN_T2 (diagnostic) | all | extra_volume_share_mean | 0.022 | [0.002, 0.051] | 22 | 91 | source: published |
| B2 | ORN_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 23.50 | [17.34, 36.35] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T2 (diagnostic) | all | n_scored_items | 91.00 |  | 22 | 91 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_found_items | 91.00 |  | 22 | 91 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 22 | 91 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 22 | 91 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 22 |  |  |
| 8.4 | ORN_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 22 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_mean_s | 87.88 |  | 22 |  |  |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_median_s | 90.00 |  | 22 |  |  |
| 6.4 | list | all | N_scenes | 22.00 |  | 22 | 91 | scenes of the list with at least one scored GT item (B9.3) |
| 6.4 | list | all | UNDERPOWERED | UNDERPOWERED |  | 22 |  |  |
| 6.4 | list | kcal_pop | N_scenes_kcal_population | 5.00 |  | 5 |  | kcal_ok and not any_mass_suspect (3.4) |
| 5 S7 | list | kcal_ok | N_scenes_kcal_ok | 21.00 |  | 21 |  |  |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_median_delta | -3.75 | [-8.56, 9.23] | 22 | 91 | p_boot=0.5591 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta | -9.81 | [-14.18, -3.39] | 22 | 91 | p_boot=0.0022 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_all_median_delta | -9.81 | [-14.18, -3.39] | 22 | 91 | p_boot=0.0022 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_exact_delta | 0.165 | [0.084, 0.250] | 22 | 91 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_price_delta | 0.198 | [0.093, 0.297] | 22 | 91 | p_boot=0.0012 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | extras_per_scene_delta | -0.05 | [-0.23, 0.14] | 22 | 91 | p_boot=0.8211 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | scan_vol_ape_median_delta | -4.41 | [-9.96, 5.79] | 22 | 91 | p_boot=0.3438 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_median_delta | -15.73 | [-46.31, 41.41] | 5 | 19 | p_boot=0.6281 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_sgn_median_delta | 1.17 | [-79.23, 65.85] | 5 | 19 | p_boot=0.3874 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta_ownset | -9.81 | [-14.18, -3.39] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0022 |
| 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_paired_item_diff_median | -3.58 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_improved | 0.670 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_worse | 0.330 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_tied | 0.000 |  | 22 | 91 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -12.52 |  | 5 | 5 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 5 |  |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 5 |  |  |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -3.75 | [-6.59, 3.87] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4072 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.198 | [0.067, 0.321] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0042 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.165 | [0.054, 0.280] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0046 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | vol_ape_median_delta | -3.18 | [-8.84, 9.89] | 22 | 91 | p_boot=0.5309 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta | -10.62 | [-17.20, -4.72] | 22 | 90 | p_boot=0.0010 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_all_median_delta | -12.42 | [-18.04, -5.22] | 22 | 91 | p_boot=0.0004 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_exact_delta | -0.011 | [-0.073, 0.059] | 22 | 91 | p_boot=0.8287 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_price_delta | 0.022 | [-0.061, 0.111] | 22 | 91 | p_boot=0.7257 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_scenes_delta | 0.023 | [0.000, 0.068] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_items_delta | 0.011 | [0.000, 0.037] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | extras_per_scene_delta | 0.36 | [0.00, 0.73] | 22 | 91 | p_boot=0.0548 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | scan_vol_ape_median_delta | -5.48 | [-10.81, 2.37] | 22 | 91 | p_boot=0.1192 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_median_delta | -8.67 | [-32.50, 61.01] | 5 | 19 | p_boot=0.7611 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_sgn_median_delta | -35.88 | [-35.88, 61.01] | 5 | 19 | p_boot=0.8559 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta_ownset | -11.73 | [-17.45, -5.09] | 22 | 90 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0006 |
| 3.5 C2 | C2: CAP - BASE | all | vol_ape_paired_item_diff_median | -3.58 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_improved | 0.670 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_worse | 0.330 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_tied | 0.000 |  | 22 | 91 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -8.67 |  | 5 | 5 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 5 |  |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 5 |  |  |
| B2 C2 | C2: CAP - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -3.18 | [-6.97, 5.96] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4080 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.022 | [-0.048, 0.082] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6519 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_exact_delta__family_clustered | -0.011 | [-0.097, 0.061] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.8807 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | vol_ape_median_delta | 0.68 | [-0.45, 3.14] | 22 | 91 | p_boot=0.8781 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta | 0.29 | [-0.01, 4.20] | 22 | 91 | p_boot=0.6659 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_all_median_delta | 0.29 | [-0.01, 4.20] | 22 | 91 | p_boot=0.6659 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_exact_delta | 0.198 | [0.110, 0.293] | 22 | 91 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_price_delta | 0.231 | [0.120, 0.333] | 22 | 91 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | extras_per_scene_delta | -0.18 | [-0.36, -0.05] | 22 | 91 | p_boot=0.0244 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | scan_vol_ape_median_delta | 0.12 | [-0.00, 4.25] | 22 | 91 | p_boot=0.5963 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_median_delta | -27.00 | [-57.48, 57.74] | 5 | 19 | p_boot=0.6281 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_sgn_median_delta | -0.09 | [-68.06, 65.05] | 5 | 19 | p_boot=0.7425 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta_ownset | 0.29 | [-0.01, 4.20] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.6659 |
| 3.5 C3 | C3: SEG - BASE | all | vol_ape_paired_item_diff_median | 0.00 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_improved | 0.165 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_worse | 0.165 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_tied | 0.670 |  | 22 | 91 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -27.00 |  | 5 | 5 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 5 |  |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 5 |  |  |
| B2 C3 | C3: SEG - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | 0.68 | [-0.54, 3.01] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.8491 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.231 | [0.090, 0.368] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0022 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.198 | [0.061, 0.356] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0036 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_median_delta | -0.58 | [-4.05, 4.47] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta | 1.76 | [-0.00, 5.72] | 22 | 90 | p_boot=0.2472 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_all_median_delta | 2.61 | [0.00, 7.06] | 22 | 91 | p_boot=0.1144 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_exact_delta | 0.176 | [0.075, 0.277] | 22 | 91 | p_boot=0.0014 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_price_delta | 0.176 | [0.067, 0.283] | 22 | 91 | p_boot=0.0024 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_scenes_delta | -0.023 | [-0.068, 0.000] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_items_delta | -0.011 | [-0.037, 0.000] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | extras_per_scene_delta | -0.41 | [-0.77, -0.14] | 22 | 91 | p_boot=0.0020 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | scan_vol_ape_median_delta | 1.08 | [-3.12, 8.92] | 22 | 91 | p_boot=0.9135 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_median_delta | -7.06 | [-19.60, -3.85] | 5 | 19 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_sgn_median_delta | 37.05 | [-46.72, 57.19] | 5 | 19 | p_boot=0.6321 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta_ownset | 1.92 | [0.00, 6.29] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.1434 |
| 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_paired_item_diff_median | 0.00 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_improved | 0.286 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_worse | 0.165 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_tied | 0.549 |  | 22 | 91 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_paired_diff_median | -13.81 |  | 5 | 5 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_improved | 1.000 |  | 5 |  |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_worse | 0.000 |  | 5 |  |  |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | vol_ape_median_delta__family_clustered | -0.58 | [-3.71, 3.86] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_price_delta__family_clustered | 0.176 | [0.047, 0.318] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0054 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_exact_delta__family_clustered | 0.176 | [0.053, 0.317] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0042 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_median_delta | -4.44 | [-8.76, 8.59] | 22 | 91 | p_boot=0.4908 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta | -10.10 | [-15.15, -4.50] | 22 | 91 | p_boot=0.0006 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_all_median_delta | -10.10 | [-15.15, -4.50] | 22 | 91 | p_boot=0.0006 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_exact_delta | -0.033 | [-0.090, 0.022] | 22 | 91 | p_boot=0.3298 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_price_delta | -0.033 | [-0.090, 0.022] | 22 | 91 | p_boot=0.3298 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | extras_per_scene_delta | 0.14 | [-0.05, 0.32] | 22 | 91 | p_boot=0.2310 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | scan_vol_ape_median_delta | -4.53 | [-10.45, 5.36] | 22 | 91 | p_boot=0.2746 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_median_delta | 11.27 | [-16.33, 17.37] | 5 | 19 | p_boot=0.1102 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_sgn_median_delta | 1.27 | [-29.54, 14.48] | 5 | 19 | p_boot=0.7477 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta_ownset | -10.10 | [-15.15, -4.50] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0006 |
| 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_paired_item_diff_median | -3.58 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_improved | 0.681 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_worse | 0.319 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_tied | 0.000 |  | 22 | 91 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_paired_diff_median | 11.17 |  | 5 | 5 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_improved | 0.200 |  | 5 |  |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_worse | 0.800 |  | 5 |  |  |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | vol_ape_median_delta__family_clustered | -4.44 | [-7.00, 3.36] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3140 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_price_delta__family_clustered | -0.033 | [-0.118, 0.033] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4996 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_exact_delta__family_clustered | -0.033 | [-0.118, 0.033] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4996 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_median_delta | -1.16 | [-6.74, 2.05] | 22 | 91 | p_boot=0.3144 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta | -1.96 | [-7.03, 3.18] | 22 | 91 | p_boot=0.3786 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_all_median_delta | -1.96 | [-7.03, 3.18] | 22 | 91 | p_boot=0.3786 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_exact_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_price_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | scan_vol_ape_median_delta | -2.24 | [-7.69, 2.17] | 22 | 91 | p_boot=0.2320 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median_delta | 8.77 | [-9.02, 9.89] | 5 | 19 | p_boot=0.8609 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median_delta | 2.33 | [-9.89, 4.49] | 5 | 19 | p_boot=0.7437 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta_ownset | -1.96 | [-7.03, 3.18] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.3786 |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_paired_item_diff_median | -3.23 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_improved | 0.637 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_worse | 0.363 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_tied | 0.000 |  | 22 | 91 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_paired_diff_median | -4.49 |  | 5 | 5 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 5 |  |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 5 |  |  |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median_delta__family_clustered | -1.16 | [-6.26, 2.84] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3354 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_price_delta__family_clustered | 0.000 | [0.000, 0.000] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_exact_delta__family_clustered | 0.000 | [0.000, 0.000] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_median_delta | -0.46 | [-0.72, 0.97] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta | 0.03 | [-0.51, 2.81] | 22 | 89 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_all_median_delta | 1.24 | [-0.00, 7.07] | 22 | 91 | p_boot=0.4486 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_exact_delta | 0.110 | [0.013, 0.195] | 22 | 91 | p_boot=0.0312 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_price_delta | 0.132 | [0.032, 0.226] | 22 | 91 | p_boot=0.0198 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_scenes_delta | -0.045 | [-0.136, 0.000] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_items_delta | -0.022 | [-0.074, 0.000] | 22 | 91 | p_boot=0.7289 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | extras_per_scene_delta | -0.18 | [-0.50, 0.00] | 22 | 91 | p_boot=0.2506 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | crash_share_delta | 0.000 | [0.000, 0.000] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | scan_vol_ape_median_delta | 2.57 | [-0.11, 9.66] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_median_delta | -10.67 | [-39.02, 8.78] | 5 | 19 | p_boot=0.4902 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_sgn_median_delta | 4.34 | [-60.68, 44.56] | 5 | 19 | p_boot=0.7711 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta_ownset | 0.35 | [-0.18, 4.84] | 22 | 91 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.5555 |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_paired_item_diff_median | 0.00 |  | 22 | 91 | median of the paired item differences (not the difference of medians) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_improved | 0.132 |  | 22 | 91 | share of items with APE(B) < APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_worse | 0.110 |  | 22 | 91 | share of items with APE(B) > APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_tied | 0.758 |  | 22 | 91 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_paired_diff_median | -10.67 |  | 5 | 5 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_improved | 0.600 |  | 5 |  |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_worse | 0.400 |  | 5 |  |  |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | vol_ape_median_delta__family_clustered | -0.46 | [-0.72, 0.85] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_price_delta__family_clustered | 0.132 | [0.029, 0.235] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0114 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_exact_delta__family_clustered | 0.110 | [0.011, 0.222] | 25 | 91 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0352 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | vol_ape_median_interaction | -1.26 | [-4.95, 4.40] | 22 | 91 | p_boot=0.8233 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_price_interaction | -0.055 | [-0.149, 0.043] | 22 | 91 | p_boot=0.2982 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_exact_interaction | -0.022 | [-0.105, 0.056] | 22 | 91 | p_boot=0.6337 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | scan_vol_ape_median_interaction | 0.96 | [-3.91, 7.98] | 22 | 91 | p_boot=1.0000 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | kcal_pop | kcal_scan_ape_median_interaction | 19.93 | [-77.35, 45.81] | 5 | 19 | p_boot=0.6281 |
| 4 / 7 | H1 | all | estimate_median_ape_diff | -3.75 | [-8.56, 9.23] | 22 | 91 |  |
| 4 / 7 | H1 | all | ci_half_width | 8.90 |  | 22 |  | (U - L) / 2, as quoted in appendix B6 |
| 4 / 7 | H1 | all | estimate_median_ape_diff__family_clustered | -3.75 | [-6.59, 3.87] | 22 |  |  |
| 4 / 7 | H1 | all | label__family_clustered | INCONCLUSIVE |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H1 | all | label | INCONCLUSIVE |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H2 (diagnostic) | all | estimate | -1.16 | [-6.74, 2.05] | 22 |  | C6 vol_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H2 (diagnostic) | all | p_boot | 0.3144 |  | 22 |  |  |
| 4 / 7 | H2 (diagnostic) | all | p_holm | 0.6287 |  | 22 |  |  |
| 4 / 7 | H2 (diagnostic) | all | label | NOT SHOWN |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H3a | all | estimate | 0.23 | [0.12, 0.33] | 22 |  | C3 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H3a | all | p_boot | 0.0002 |  | 22 |  |  |
| 4 / 7 | H3a | all | p_holm | 0.0008 |  | 22 |  |  |
| 4 / 7 | H3a | all | label | SUPPORTED |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H4 | all | estimate | 0.13 | [0.03, 0.23] | 22 |  | C7 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H4 | all | p_boot | 0.0198 |  | 22 |  |  |
| 4 / 7 | H4 | all | p_holm | 0.0594 |  | 22 |  |  |
| 4 / 7 | H4 | all | label | NOT SHOWN |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H5 | all | estimate | -15.73 | [-46.31, 41.41] | 22 |  | C1 kcal_scan_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H5 | all | p_boot | 0.6281 |  | 22 |  |  |
| 4 / 7 | H5 | all | p_holm | 0.6287 |  | 22 |  |  |
| 4 / 7 | H5 | all | label | NOT SHOWN |  | 22 |  | [exploratory root: no label, B12] |
| 4 / 7 | H3a | all | estimate_exact_level | 0.20 | [0.11, 0.29] | 22 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H4 | all | estimate_exact_level | 0.11 | [0.01, 0.20] | 22 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H3b | all | estimate | 0.68 | [-0.45, 3.14] | 22 |  | C3 median strict APE; upper bound vs +2.0 |
| 4 / 7 | H3b | all | label | HARM POSSIBLE |  | 22 |  | [exploratory root: no label, B12] |
| 7.3 | FROZEN1 | all | harm_flag_count | 0.00 |  | 22 |  | none |
| 7.3 | FROZEN1 | all | harmful | no harm flag |  | 22 |  |  |
| 7.3 | CAP | all | harm_flag_count | 0.00 |  | 22 |  | none |
| 7.3 | CAP | all | harmful | no harm flag |  | 22 |  |  |
| 7.3 | SEG | all | harm_flag_count | 0.00 |  | 22 |  | none |
| 7.3 | SEG | all | harmful | no harm flag |  | 22 |  |  |
| 7.4 | CAP | all | admitted_by_component_rule | not admitted |  | 22 |  |  |
| 7.4 | SEG | all | admitted_by_component_rule | not admitted |  | 22 |  |  |
| 7.4 | ship | all | ships | BASE |  | 22 |  | component rule: no candidate admitted |
| 5 S3 | BASE | S3_fresh_families | vol_ape_median | 28.56 | [21.96, 37.09] | 22 | 76 |  |
| 5 S3 | FROZEN1 | S3_fresh_families | vol_ape_median | 28.36 | [18.39, 41.12] | 22 | 76 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_fresh_families | vol_ape_median_delta | -0.20 | [-8.52, 12.19] | 22 | 76 | p_boot=0.6947 |
| 5 S3 | BASE | S3_seen_families | vol_ape_median | 21.35 | [10.83, 27.94] | 10 | 15 |  |
| 5 S3 | FROZEN1 | S3_seen_families | vol_ape_median | 17.48 | [7.66, 25.57] | 10 | 15 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_seen_families | vol_ape_median_delta | -3.87 | [-13.41, 5.40] | 10 | 15 | p_boot=0.4472 |
| 5 S3 | list | family_status=fresh_only | n_scenes | 12.00 |  | 12 |  | counts only |
| 5 S3 | list | family_status=mixed | n_scenes | 10.00 |  | 10 |  | counts only |
| 5 S3 | list | family_status=seen_only | n_scenes | 0.00 |  | 0 |  | counts only |
| 5 S4 | BASE | S4_scenes_without_old_pool_mesh | vol_ape_median | 26.05 | [21.66, 30.34] | 17 | 66 |  |
| 5 S4 | FROZEN1 | S4_scenes_without_old_pool_mesh | vol_ape_median | 23.38 | [18.22, 42.61] | 17 | 66 |  |
| 5 S4 | C1: FROZEN1 - BASE | S4_scenes_without_old_pool_mesh | vol_ape_median_delta | -2.67 | [-7.94, 18.64] | 17 | 66 | p_boot=0.6473 |
| 5 S5 | BASE | S5_convex_items | vol_ape_median | 10.83 | [7.21, 18.02] | 14 | 19 |  |
| 5 S5 | FROZEN1 | S5_convex_items | vol_ape_median | 9.07 | [4.90, 17.34] | 14 | 19 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_convex_items | vol_ape_median_delta | -1.76 | [-4.96, 5.88] | 14 | 19 | p_boot=0.9053 |
| 5 S5 | BASE | S5_concave_items | vol_ape_median | 30.51 | [27.25, 42.22] | 21 | 72 |  |
| 5 S5 | FROZEN1 | S5_concave_items | vol_ape_median | 29.86 | [22.03, 43.58] | 21 | 72 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_concave_items | vol_ape_median_delta | -0.65 | [-11.27, 12.42] | 21 | 72 | p_boot=0.6647 |
| 5 S6 | BASE | S6_recipe_v1 | vol_ape_median | 28.00 | [15.10, 42.28] | 12 | 49 |  |
| 5 S6 | FROZEN1 | S6_recipe_v1 | vol_ape_median | 30.99 | [14.44, 54.58] | 12 | 49 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v1 | vol_ape_median_delta | 2.99 | [-11.76, 29.87] | 12 | 49 | p_boot=0.7567 |
| 5 S6 | BASE | S6_recipe_v2 | vol_ape_median | 26.50 | [17.34, 28.79] | 10 | 42 |  |
| 5 S6 | FROZEN1 | S6_recipe_v2 | vol_ape_median | 18.48 | [15.10, 22.23] | 10 | 42 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v2 | vol_ape_median_delta | -8.02 | [-11.23, -0.30] | 10 | 42 | p_boot=0.0370 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 51.73 | [39.13, 62.77] | 21 | 87 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 25.30 | [18.12, 40.19] | 21 | 87 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median_delta | -26.43 | [-40.45, -9.02] | 21 | 87 | p_boot=0.0084 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -29.15 | [-43.31, 33.67] | 21 | 87 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | 13.46 | [-16.46, 35.70] | 21 | 87 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median_delta | 42.61 | [-26.62, 65.85] | 21 | 87 | p_boot=0.2202 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 61.40 | [45.08, 80.28] | 21 | 87 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 116.30 | [26.94, 268.83] | 21 | 87 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean_delta | 54.90 | [-28.02, 195.81] | 21 | 87 | p_boot=0.5225 |
| 5 S8 | BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median | 26.05 | [19.67, 30.34] | 21 | 86 |  |
| 5 S8 | FROZEN1 | S8_scenes_with_repaired_mesh_item | vol_ape_median | 23.02 | [17.34, 37.44] | 21 | 86 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median_delta | -3.03 | [-8.56, 11.01] | 21 | 86 | p_boot=0.5651 |
| 5 S8 | BASE | S8_welded_only_scenes | vol_ape_median | 42.17 | [42.17, 42.17] | 1 | 5 |  |
| 5 S8 | FROZEN1 | S8_welded_only_scenes | vol_ape_median | 30.21 | [30.21, 30.21] | 1 | 5 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_welded_only_scenes | vol_ape_median_delta | -11.96 | [-11.96, -11.96] | 1 | 5 | p_boot=0.0002 |
| 5 S11 | BASE | S11_identity_bit_exact_scenes | vol_ape_median | 24.85 | [15.10, 37.08] | 18 | 72 |  |
| 5 S11 | FROZEN1 | S11_identity_bit_exact_scenes | vol_ape_median | 25.97 | [15.86, 41.89] | 18 | 72 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_bit_exact_scenes | vol_ape_median_delta | 1.13 | [-7.11, 18.64] | 18 | 72 | p_boot=0.9771 |
| 5 S11 | BASE | S11_identity_roundoff_only_scenes | vol_ape_median | 28.94 | [28.47, 38.12] | 4 | 19 |  |
| 5 S11 | FROZEN1 | S11_identity_roundoff_only_scenes | vol_ape_median | 22.77 | [19.37, 33.07] | 4 | 19 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_roundoff_only_scenes | vol_ape_median_delta | -6.16 | [-10.08, 4.60] | 4 | 19 | p_boot=0.0752 |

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
