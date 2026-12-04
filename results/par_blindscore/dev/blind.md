# par_blindscore: independent recomputation of the CONFIRM scoring

Rows: `results/frozen/dev` (variant `iphone_v2`), label `-`; seed 0, B = 10000; N = 21 scenes, 66 scored GT items; **UNDERPOWERED (N < 100, 6.4)**.
Script sha256 `41df941464ba8c32`; switches in force: exact_source=recomputed, name_norm=literal, rnri_basis=items, missed_share_basis=scenes, pct_method=linear, label_precedence=supported, mass_suspect_source=published, item_kcal_scope=items, found_only_clusters=all, item_values=recomputed, subset_clusters=scenes_with_items, tie_tol=0.0, s4_unknown=not_true, exploratory=False, family=True, sensitivity=True, force=False.

## Hypotheses (section 4, labels of section 7)

| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |
|---|---|---|---|---|---|---|
| H1 | -3.31 | [-9.27, 1.84] |  |  |  | INCONCLUSIVE |
| H2 | -2.28 | [-9.99, 2.81] | 0.2806 | 0.2806 |  | NOT SHOWN (GTM diagnostic arms) |
| H3a | 0.242 | [0.092, 0.405] | 0.0042 | 0.0168 | 0.258 [0.104, 0.417] | SUPPORTED |
| H3b | -0.50 | [-3.11, 2.07] |  |  |  | HARM POSSIBLE |
| H4 | 0.152 | [0.030, 0.283] | 0.0210 | 0.0630 | 0.167 [0.048, 0.281] | NOT SHOWN |
| H5 | -10.23 | [-44.91, 1.92] | 0.0874 | 0.1748 |  | NOT SHOWN |

H1 family-clustered interval (B2, sensitivity): [-7.98, 0.35] -> INCONCLUSIVE.

## Harm criteria (7.3) and what ships (7.4)

* FROZEN1 against BASE: no harm flag
* CAP against BASE: no harm flag
* SEG against BASE: no harm flag
* Ships: **BASE** (component rule: no candidate admitted).
* CAP: not admitted by the component rule (median strict APE 9.46).
* SEG: not admitted by the component rule (median strict APE 12.81).

## Notes

* S3 not computed: family_fresh is empty in the rows
* S4: mesh_in_old_pool is empty in the rows, so no scene has an item with the flag true and the row equals the primary rows
* S8 not computed: volume_source is empty in the rows
* S11 not computed: identity_exact is empty / absent in the rows

## Data checks (published derived columns against the recomputation)

| check | description | n checked | n disagree | max abs diff |
|---|---|---|---|---|
| M0_truth_agrees_across_arms | truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal) | 726 | 0 |  |
| ape | published ape vs 100 abs(V_hat/V_g - 1) (found rows) | 594 | 0 | 0 |
| signed | published signed vs 100(V_hat/V_g - 1) (found rows) | 594 | 0 | 0 |
| exact | published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows) | 594 | 0 | 0 |
| k_ape | published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows) | 594 | 0 | 0 |
| missed_share | published per-scene missed_share vs missed items / scored items | 189 | 0 | 0 |
| kcal_pop | published kcal_pop vs kcal_ok and not any_mass_suspect (3.4) | 189 | 0 | 0 |
| n_scored | published n_scored vs number of scored GT items of the scene | 189 | 0 | 0 |
| tot_v_sgn | published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only) | 163 | 0 | 2.22e-14 |
| tot_k_sgn | published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only) | 163 | 0 | 2.22e-14 |
| leftover_v | volume implied for extras + absorbed fragments by tot_v_sgn is not negative | 189 | 1 | 0.0735 |
| leftover_k | kcal implied for extras + absorbed fragments by tot_k_sgn is not negative | 189 | 0 | 5.68e-14 |
| n_items | n_items = found rows + absorbed fragments + extras | 189 | 0 | 0 |
| abs_v | tot_v_ape = abs(tot_v_sgn) | 189 | 0 | 0 |
| abs_k | tot_k_ape = abs(tot_k_sgn) | 189 | 0 | 0 |
| row_item_unique | a kept item is the row of at most one GT item (row_item unique within arm and scene) | 594 | 0 | 0 |
| price_ge_exact | an item that is exact also carries price = 1 (3.3 M9: price = exact or ...) | 417 | 0 | 0 |
| crash_published | published per-scan APE of a crash cell is 100 (8.4) | 0 | 0 | 0 |
| crash_found_rows | a crash cell has no found item rows (8.4) | 0 | 0 | 0 |
| kcal_pop_finite | every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4) | 189 | 0 | 0 |
| item_rows_absent | every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2) | 594 | 0 | 0 |
| price_closure | rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price') | 594 | 0 |  |
| convex | published convex flag vs convexity >= 0.8411 (3.2 M8) | 66 | 0 |  |
| crash_rows_csv | cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8) | 0 | 0 |  |

## All quantities

| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |
|---|---|---|---|---|---|---|---|---|
| 3.2 M5 / 3.6 | BASE | all | vol_ape_median | 13.31 | [9.82, 18.89] | 21 | 66 |  |
| 3.2 M6 / 3.6 | BASE | all | signed_found_median | 4.70 | [-5.95, 10.16] | 21 | 66 |  |
| 3.2 M6 (secondary) | BASE | all | signed_all_median | 4.70 | [-5.95, 10.16] | 21 | 66 |  |
| 3.6 | BASE | all | ape_le10_share | 0.364 | [0.238, 0.500] | 21 | 66 |  |
| 3.6 | BASE | all | ape_capped_mean | 17.43 | [12.97, 22.34] | 21 | 66 |  |
| 3.6 | BASE | all | ape_p90 | 35.49 | [23.53, 51.25] | 21 | 66 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | BASE | all | rnri_exact | 0.348 | [0.206, 0.508] | 21 | 66 |  |
| 3.3 M9 | BASE | all | rnri_price | 0.470 | [0.311, 0.636] | 21 | 66 |  |
| 3.3 M9 | BASE | all | name_acc_found_exact | 0.348 | [0.206, 0.508] | 21 | 66 |  |
| 3.3 M9 | BASE | all | name_acc_found_price | 0.470 | [0.311, 0.636] | 21 | 66 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_median | 45.56 | [32.93, 59.25] | 21 | 66 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_mean | 60.53 | [43.71, 80.37] | 21 | 66 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_median | 6.64 | [4.96, 13.38] | 21 | 66 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_mean | 10.60 | [7.18, 14.27] | 21 | 66 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_median | 32.03 | [18.60, 66.71] | 21 | 66 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_mean | 39.02 | [27.36, 50.77] | 21 | 66 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_sgn_median | -31.93 | [-43.87, 4.88] | 21 | 66 |  |
| 3.1 M2 / 3.6 | BASE | all | extras_per_scene | 0.29 | [0.10, 0.48] | 21 | 66 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | BASE | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | BASE | all | extra_volume_share_mean | 0.024 | [0.005, 0.048] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | BASE | all/family-clustered | vol_ape_median__family_clustered | 13.31 | [10.25, 19.25] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | BASE | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | BASE | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | BASE | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | BASE | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | BASE | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | BASE | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | BASE | all | runtime_mean_s | 98.43 |  | 21 |  |  |
| 3.6 | BASE | all | runtime_median_s | 100.00 |  | 21 |  |  |
| 3.2 M5 / 3.6 | CAP | all | vol_ape_median | 9.46 | [5.79, 13.50] | 21 | 66 |  |
| 3.2 M6 / 3.6 | CAP | all | signed_found_median | -0.45 | [-5.77, 3.24] | 21 | 66 |  |
| 3.2 M6 (secondary) | CAP | all | signed_all_median | -0.45 | [-5.77, 3.24] | 21 | 66 |  |
| 3.6 | CAP | all | ape_le10_share | 0.530 | [0.414, 0.661] | 21 | 66 |  |
| 3.6 | CAP | all | ape_capped_mean | 13.31 | [10.24, 16.32] | 21 | 66 |  |
| 3.6 | CAP | all | ape_p90 | 33.76 | [23.37, 41.24] | 21 | 66 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | CAP | all | rnri_exact | 0.379 | [0.253, 0.524] | 21 | 66 |  |
| 3.3 M9 | CAP | all | rnri_price | 0.500 | [0.373, 0.636] | 21 | 66 |  |
| 3.3 M9 | CAP | all | name_acc_found_exact | 0.379 | [0.253, 0.524] | 21 | 66 |  |
| 3.3 M9 | CAP | all | name_acc_found_price | 0.500 | [0.373, 0.636] | 21 | 66 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_median | 37.84 | [32.82, 50.26] | 21 | 66 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_mean | 58.27 | [40.86, 81.98] | 21 | 66 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_median | 7.83 | [3.93, 14.89] | 21 | 66 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_mean | 11.86 | [7.26, 17.62] | 21 | 66 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_median | 40.84 | [23.25, 48.62] | 21 | 66 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_mean | 40.26 | [28.83, 52.63] | 21 | 66 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_sgn_median | -29.11 | [-45.38, -8.25] | 21 | 66 |  |
| 3.1 M2 / 3.6 | CAP | all | extras_per_scene | 0.52 | [0.24, 0.90] | 21 | 66 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | CAP | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | CAP | all | extra_volume_share_mean | 0.023 | [0.003, 0.051] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | CAP | all/family-clustered | vol_ape_median__family_clustered | 9.46 | [5.60, 13.50] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | CAP | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | CAP | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | CAP | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | CAP | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | CAP | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | CAP | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | CAP | all | runtime_mean_s | 138.62 |  | 21 |  |  |
| 3.6 | CAP | all | runtime_median_s | 134.00 |  | 21 |  |  |
| 3.2 M5 / 3.6 | SEG | all | vol_ape_median | 12.81 | [8.55, 19.42] | 21 | 66 |  |
| 3.2 M6 / 3.6 | SEG | all | signed_found_median | 6.02 | [-2.78, 12.19] | 21 | 66 |  |
| 3.2 M6 (secondary) | SEG | all | signed_all_median | 6.02 | [-2.78, 12.19] | 21 | 66 |  |
| 3.6 | SEG | all | ape_le10_share | 0.409 | [0.270, 0.559] | 21 | 66 |  |
| 3.6 | SEG | all | ape_capped_mean | 17.20 | [12.64, 22.03] | 21 | 66 |  |
| 3.6 | SEG | all | ape_p90 | 35.49 | [23.64, 51.07] | 21 | 66 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | SEG | all | rnri_exact | 0.606 | [0.478, 0.746] | 21 | 66 |  |
| 3.3 M9 | SEG | all | rnri_price | 0.712 | [0.561, 0.862] | 21 | 66 |  |
| 3.3 M9 | SEG | all | name_acc_found_exact | 0.606 | [0.478, 0.746] | 21 | 66 |  |
| 3.3 M9 | SEG | all | name_acc_found_price | 0.712 | [0.561, 0.862] | 21 | 66 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_median | 24.43 | [18.55, 35.14] | 21 | 66 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_mean | 44.05 | [24.27, 78.22] | 21 | 66 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_median | 7.66 | [5.44, 13.38] | 21 | 66 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_mean | 11.98 | [8.08, 16.15] | 21 | 66 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_median | 18.21 | [12.79, 28.53] | 21 | 66 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_mean | 20.97 | [15.79, 26.52] | 21 | 66 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_sgn_median | -8.56 | [-18.44, 7.24] | 21 | 66 |  |
| 3.1 M2 / 3.6 | SEG | all | extras_per_scene | 0.00 | [0.00, 0.00] | 21 | 66 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | SEG | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | SEG | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | SEG | all/family-clustered | vol_ape_median__family_clustered | 12.81 | [8.85, 19.07] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | SEG | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | SEG | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | SEG | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | SEG | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | SEG | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | SEG | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | SEG | all | runtime_mean_s | 184.73 |  | 21 |  |  |
| 3.6 | SEG | all | runtime_median_s | 185.80 |  | 21 |  |  |
| 3.2 M5 / 3.6 | FROZEN1 | all | vol_ape_median | 10.00 | [6.29, 15.26] | 21 | 66 |  |
| 3.2 M6 / 3.6 | FROZEN1 | all | signed_found_median | 0.06 | [-5.38, 4.29] | 21 | 66 |  |
| 3.2 M6 (secondary) | FROZEN1 | all | signed_all_median | 0.06 | [-5.38, 4.29] | 21 | 66 |  |
| 3.6 | FROZEN1 | all | ape_le10_share | 0.500 | [0.379, 0.629] | 21 | 66 |  |
| 3.6 | FROZEN1 | all | ape_capped_mean | 13.41 | [10.16, 16.70] | 21 | 66 |  |
| 3.6 | FROZEN1 | all | ape_p90 | 30.45 | [23.00, 39.21] | 21 | 66 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | FROZEN1 | all | rnri_exact | 0.591 | [0.457, 0.730] | 21 | 66 |  |
| 3.3 M9 | FROZEN1 | all | rnri_price | 0.712 | [0.563, 0.859] | 21 | 66 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_exact | 0.591 | [0.457, 0.730] | 21 | 66 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_price | 0.712 | [0.563, 0.859] | 21 | 66 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_median | 27.54 | [19.91, 33.29] | 21 | 66 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_mean | 44.33 | [25.52, 77.32] | 21 | 66 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_median | 7.83 | [3.11, 14.89] | 21 | 66 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_mean | 11.78 | [7.06, 17.65] | 21 | 66 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_median | 21.80 | [5.70, 31.53] | 21 | 66 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_mean | 20.15 | [13.25, 27.20] | 21 | 66 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_sgn_median | -2.94 | [-21.80, 1.50] | 21 | 66 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | extras_per_scene | 0.19 | [0.05, 0.38] | 21 | 66 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | FROZEN1 | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | FROZEN1 | all | extra_volume_share_mean | 0.013 | [0.000, 0.039] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | FROZEN1 | all/family-clustered | vol_ape_median__family_clustered | 10.00 | [5.71, 14.73] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | FROZEN1 | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | FROZEN1 | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | FROZEN1 | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | FROZEN1 | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | FROZEN1 | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | FROZEN1 | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | FROZEN1 | all | runtime_mean_s | 245.43 |  | 21 |  |  |
| 3.6 | FROZEN1 | all | runtime_median_s | 257.00 |  | 21 |  |  |
| 3.2 M5 / 3.6 | NAM8 | all | vol_ape_median | 10.00 | [6.29, 15.26] | 21 | 66 |  |
| 3.2 M6 / 3.6 | NAM8 | all | signed_found_median | 0.06 | [-5.38, 4.30] | 21 | 66 |  |
| 3.2 M6 (secondary) | NAM8 | all | signed_all_median | 0.06 | [-5.38, 4.30] | 21 | 66 |  |
| 3.6 | NAM8 | all | ape_le10_share | 0.500 | [0.379, 0.629] | 21 | 66 |  |
| 3.6 | NAM8 | all | ape_capped_mean | 13.39 | [10.15, 16.68] | 21 | 66 |  |
| 3.6 | NAM8 | all | ape_p90 | 29.97 | [23.00, 39.21] | 21 | 66 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | NAM8 | all | rnri_exact | 0.424 | [0.292, 0.574] | 21 | 66 |  |
| 3.3 M9 | NAM8 | all | rnri_price | 0.561 | [0.431, 0.703] | 21 | 66 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_exact | 0.424 | [0.292, 0.574] | 21 | 66 |  |
| 3.3 M9 | NAM8 | all | name_acc_found_price | 0.561 | [0.431, 0.703] | 21 | 66 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_median | 35.92 | [30.61, 47.17] | 21 | 66 |  |
| 3.4 (secondary) | NAM8 | all | kcal_item_ape_mean | 50.01 | [35.69, 68.09] | 21 | 66 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_median | 7.83 | [3.11, 14.89] | 21 | 66 |  |
| 3.2 M7 / 3.6 | NAM8 | all | scan_vol_ape_mean | 11.79 | [7.06, 17.66] | 21 | 66 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_median | 29.78 | [20.37, 49.32] | 21 | 66 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_ape_mean | 36.64 | [26.12, 47.16] | 21 | 66 |  |
| 3.4 M10 / 3.6 | NAM8 | kcal_pop | kcal_scan_sgn_median | -26.47 | [-49.32, -7.03] | 21 | 66 |  |
| 3.1 M2 / 3.6 | NAM8 | all | extras_per_scene | 0.19 | [0.05, 0.38] | 21 | 66 |  |
| 3.1 M2 / 3.6 | NAM8 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | NAM8 | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | NAM8 | all | extra_volume_share_mean | 0.013 | [0.000, 0.039] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | NAM8 | all/family-clustered | vol_ape_median__family_clustered | 10.00 | [5.71, 14.73] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | NAM8 | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | NAM8 | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | NAM8 | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | NAM8 | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | NAM8 | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | NAM8 | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | NAM8 | all | runtime_mean_s | 157.43 |  | 21 |  |  |
| 3.6 | NAM8 | all | runtime_median_s | 148.40 |  | 21 |  |  |
| 3.2 M5 / 3.6 | GTM_T0 (diagnostic) | all | vol_ape_median | 13.62 | [9.65, 19.28] | 21 | 66 |  |
| 3.2 M6 / 3.6 | GTM_T0 (diagnostic) | all | signed_found_median | 10.57 | [4.75, 18.76] | 21 | 66 |  |
| 3.2 M6 (secondary) | GTM_T0 (diagnostic) | all | signed_all_median | 10.57 | [4.75, 18.76] | 21 | 66 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_le10_share | 0.364 | [0.233, 0.508] | 21 | 66 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_capped_mean | 19.10 | [14.19, 23.94] | 21 | 66 |  |
| 3.6 | GTM_T0 (diagnostic) | all | ape_p90 | 41.21 | [27.27, 51.91] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T0 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_median | 19.19 | [16.51, 27.55] | 21 | 66 |  |
| 3.4 (secondary) | GTM_T0 (diagnostic) | all | kcal_item_ape_mean | 25.16 | [19.39, 32.02] | 21 | 66 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_median | 11.03 | [6.49, 17.55] | 21 | 66 |  |
| 3.2 M7 / 3.6 | GTM_T0 (diagnostic) | all | scan_vol_ape_mean | 14.16 | [9.72, 19.06] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 13.91 | [9.00, 19.81] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 16.71 | [12.42, 21.23] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 9.00 | [-4.14, 18.70] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | GTM_T0 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 13.62 | [9.84, 19.07] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T0 (diagnostic) | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | GTM_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | GTM_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | GTM_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_mean_s | 96.69 |  | 21 |  |  |
| 3.6 | GTM_T0 (diagnostic) | all | runtime_median_s | 95.50 |  | 21 |  |  |
| 3.2 M5 / 3.6 | GTM_T2 (diagnostic) | all | vol_ape_median | 11.34 | [6.85, 17.18] | 21 | 66 |  |
| 3.2 M6 / 3.6 | GTM_T2 (diagnostic) | all | signed_found_median | 2.05 | [-3.97, 8.32] | 21 | 66 |  |
| 3.2 M6 (secondary) | GTM_T2 (diagnostic) | all | signed_all_median | 2.05 | [-3.97, 8.32] | 21 | 66 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_le10_share | 0.470 | [0.338, 0.614] | 21 | 66 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_capped_mean | 14.52 | [10.77, 18.28] | 21 | 66 |  |
| 3.6 | GTM_T2 (diagnostic) | all | ape_p90 | 33.06 | [22.47, 42.59] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | GTM_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_median | 18.22 | [13.37, 22.79] | 21 | 66 |  |
| 3.4 (secondary) | GTM_T2 (diagnostic) | all | kcal_item_ape_mean | 22.63 | [18.07, 27.32] | 21 | 66 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_median | 5.16 | [1.44, 11.67] | 21 | 66 |  |
| 3.2 M7 / 3.6 | GTM_T2 (diagnostic) | all | scan_vol_ape_mean | 9.26 | [5.49, 13.49] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 9.64 | [5.19, 13.70] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 12.80 | [8.57, 17.50] | 21 | 66 |  |
| 3.4 M10 / 3.6 | GTM_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | -0.04 | [-5.06, 8.48] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 21 | 66 |  |
| 3.1 M2 / 3.6 | GTM_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | GTM_T2 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | GTM_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 11.34 | [6.82, 16.03] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | GTM_T2 (diagnostic) | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | GTM_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | GTM_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | GTM_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | GTM_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_mean_s | 142.00 |  | 21 |  |  |
| 3.6 | GTM_T2 (diagnostic) | all | runtime_median_s | 140.30 |  | 21 |  |  |
| 3.2 M5 / 3.6 | ORN_T0 (diagnostic) | all | vol_ape_median | 12.81 | [8.55, 19.42] | 21 | 66 |  |
| 3.2 M6 / 3.6 | ORN_T0 (diagnostic) | all | signed_found_median | 6.02 | [-2.78, 12.19] | 21 | 66 |  |
| 3.2 M6 (secondary) | ORN_T0 (diagnostic) | all | signed_all_median | 6.02 | [-2.78, 12.19] | 21 | 66 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_le10_share | 0.409 | [0.270, 0.559] | 21 | 66 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_capped_mean | 17.20 | [12.64, 22.03] | 21 | 66 |  |
| 3.6 | ORN_T0 (diagnostic) | all | ape_p90 | 35.49 | [23.64, 51.07] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_exact | 0.970 | [0.902, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | rnri_price | 0.970 | [0.902, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_exact | 0.970 | [0.902, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T0 (diagnostic) | all | name_acc_found_price | 0.970 | [0.902, 1.000] | 21 | 66 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_median | 20.22 | [17.29, 25.58] | 21 | 66 |  |
| 3.4 (secondary) | ORN_T0 (diagnostic) | all | kcal_item_ape_mean | 29.68 | [20.12, 45.58] | 21 | 66 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_median | 7.66 | [5.44, 13.38] | 21 | 66 |  |
| 3.2 M7 / 3.6 | ORN_T0 (diagnostic) | all | scan_vol_ape_mean | 11.98 | [8.08, 16.15] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median | 12.79 | [8.56, 17.63] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 13.54 | [10.08, 16.95] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 4.88 | [-4.04, 12.79] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | extras_per_scene | 0.00 | [0.00, 0.00] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T0 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | ORN_T0 (diagnostic) | all | extra_volume_share_mean | 0.000 | [0.000, 0.000] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | ORN_T0 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 12.81 | [8.85, 19.07] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T0 (diagnostic) | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | ORN_T0 (diagnostic) | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | ORN_T0 (diagnostic) | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T0 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | ORN_T0 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_mean_s | 102.51 |  | 21 |  |  |
| 3.6 | ORN_T0 (diagnostic) | all | runtime_median_s | 101.80 |  | 21 |  |  |
| 3.2 M5 / 3.6 | ORN_T2 (diagnostic) | all | vol_ape_median | 10.00 | [6.29, 15.26] | 21 | 66 |  |
| 3.2 M6 / 3.6 | ORN_T2 (diagnostic) | all | signed_found_median | 0.06 | [-5.38, 4.30] | 21 | 66 |  |
| 3.2 M6 (secondary) | ORN_T2 (diagnostic) | all | signed_all_median | 0.06 | [-5.38, 4.30] | 21 | 66 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_le10_share | 0.500 | [0.379, 0.629] | 21 | 66 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_capped_mean | 13.39 | [10.15, 16.68] | 21 | 66 |  |
| 3.6 | ORN_T2 (diagnostic) | all | ape_p90 | 29.97 | [23.00, 39.21] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_items | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | rnri_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_exact | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.3 M9 | ORN_T2 (diagnostic) | all | name_acc_found_price | 1.000 | [1.000, 1.000] | 21 | 66 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_median | 18.54 | [14.19, 22.68] | 21 | 66 |  |
| 3.4 (secondary) | ORN_T2 (diagnostic) | all | kcal_item_ape_mean | 22.28 | [18.48, 26.13] | 21 | 66 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_median | 7.83 | [3.11, 14.89] | 21 | 66 |  |
| 3.2 M7 / 3.6 | ORN_T2 (diagnostic) | all | scan_vol_ape_mean | 11.79 | [7.06, 17.66] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_median | 9.45 | [5.70, 16.66] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_ape_mean | 13.40 | [9.27, 17.94] | 21 | 66 |  |
| 3.4 M10 / 3.6 | ORN_T2 (diagnostic) | kcal_pop | kcal_scan_sgn_median | 0.33 | [-7.97, 5.70] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | extras_per_scene | 0.19 | [0.05, 0.38] | 21 | 66 |  |
| 3.1 M2 / 3.6 | ORN_T2 (diagnostic) | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crash_share | 0.000 | [0.000, 0.000] | 21 | 66 |  |
| B9.2 | ORN_T2 (diagnostic) | all | extra_volume_share_mean | 0.013 | [0.000, 0.039] | 21 | 66 | source: derived from the rows (cells without absorbed fragments) |
| B2 | ORN_T2 (diagnostic) | all/family-clustered | vol_ape_median__family_clustered | 10.00 | [5.71, 14.73] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | ORN_T2 (diagnostic) | all | n_scored_items | 66.00 |  | 21 | 66 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_found_items | 66.00 |  | 21 | 66 |  |
| 3.6 | ORN_T2 (diagnostic) | all | n_missed_items | 0.00 |  | 21 | 66 |  |
| 8.4 / 3.6 | ORN_T2 (diagnostic) | all | crashed_scenes | 0.000 |  | 21 | 66 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | ORN_T2 (diagnostic) | all | infra_rerun_ok_cells | 0.00 |  | 21 |  |  |
| 8.4 | ORN_T2 (diagnostic) | all | cells_absent_from_rows | 0.00 |  | 21 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_mean_s | 148.30 |  | 21 |  |  |
| 3.6 | ORN_T2 (diagnostic) | all | runtime_median_s | 147.60 |  | 21 |  |  |
| 6.4 | list | all | N_scenes | 21.00 |  | 21 | 66 | scenes of the list with at least one scored GT item (B9.3) |
| 6.4 | list | all | UNDERPOWERED | UNDERPOWERED |  | 21 |  |  |
| 6.4 | list | kcal_pop | N_scenes_kcal_population | 21.00 |  | 21 |  | kcal_ok and not any_mass_suspect (3.4) |
| 5 S7 | list | kcal_ok | N_scenes_kcal_ok | 21.00 |  | 21 |  |  |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_median_delta | -3.31 | [-9.27, 1.84] | 21 | 66 | p_boot=0.2096 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta | -4.64 | [-9.65, 4.56] | 21 | 66 | p_boot=0.2996 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_all_median_delta | -4.64 | [-9.65, 4.56] | 21 | 66 | p_boot=0.2996 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_exact_delta | 0.242 | [0.097, 0.388] | 21 | 66 | p_boot=0.0014 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_price_delta | 0.242 | [0.098, 0.397] | 21 | 66 | p_boot=0.0012 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | extras_per_scene_delta | -0.10 | [-0.29, 0.10] | 21 | 66 | p_boot=0.4452 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | scan_vol_ape_median_delta | 1.19 | [-6.20, 4.83] | 21 | 66 | p_boot=0.8257 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_median_delta | -10.23 | [-44.91, 1.92] | 21 | 66 | p_boot=0.0874 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_sgn_median_delta | 28.99 | [-6.82, 43.12] | 21 | 66 | p_boot=0.3366 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta_ownset | -4.64 | [-9.65, 4.56] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.2996 |
| 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_paired_item_diff_median | -1.93 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_improved | 0.591 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_worse | 0.409 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_tied | 0.000 |  | 21 | 66 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -13.80 |  | 21 | 21 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.714 |  | 21 |  |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.286 |  | 21 |  |  |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -3.31 | [-7.98, 0.35] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0758 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.242 | [0.113, 0.380] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0004 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.242 | [0.095, 0.388] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0020 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | vol_ape_median_delta | -3.84 | [-9.93, 0.61] | 21 | 66 | p_boot=0.0886 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta | -5.15 | [-10.78, 2.77] | 21 | 66 | p_boot=0.2046 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_all_median_delta | -5.15 | [-10.78, 2.77] | 21 | 66 | p_boot=0.2046 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_exact_delta | 0.030 | [-0.030, 0.089] | 21 | 66 | p_boot=0.4328 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_price_delta | 0.030 | [-0.046, 0.097] | 21 | 66 | p_boot=0.5257 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | extras_per_scene_delta | 0.24 | [0.05, 0.48] | 21 | 66 | p_boot=0.0232 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | scan_vol_ape_median_delta | 1.19 | [-6.15, 5.98] | 21 | 66 | p_boot=0.7323 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_median_delta | 8.81 | [-21.33, 15.05] | 21 | 66 | p_boot=0.9683 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_sgn_median_delta | 2.82 | [-33.98, 3.67] | 21 | 66 | p_boot=0.6733 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta_ownset | -5.15 | [-10.78, 2.77] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.2046 |
| 3.5 C2 | C2: CAP - BASE | all | vol_ape_paired_item_diff_median | -1.90 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_improved | 0.591 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_worse | 0.409 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_tied | 0.000 |  | 21 | 66 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -1.77 |  | 21 | 21 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.524 |  | 21 |  |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.476 |  | 21 |  |  |
| B2 C2 | C2: CAP - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -3.84 | [-9.40, -0.22] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0366 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.030 | [-0.027, 0.094] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4432 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.030 | [-0.027, 0.094] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4432 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | vol_ape_median_delta | -0.50 | [-3.11, 2.07] | 21 | 66 | p_boot=0.6389 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta | 1.33 | [0.00, 6.64] | 21 | 66 | p_boot=0.1968 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_all_median_delta | 1.33 | [0.00, 6.64] | 21 | 66 | p_boot=0.1968 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_exact_delta | 0.258 | [0.104, 0.417] | 21 | 66 | p_boot=0.0016 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_price_delta | 0.242 | [0.092, 0.405] | 21 | 66 | p_boot=0.0042 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | extras_per_scene_delta | -0.29 | [-0.48, -0.10] | 21 | 66 | p_boot=0.0018 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | scan_vol_ape_median_delta | 1.02 | [-0.62, 2.38] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_median_delta | -13.82 | [-49.07, 0.00] | 21 | 66 | p_boot=0.0546 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_sgn_median_delta | 23.37 | [-8.56, 45.87] | 21 | 66 | p_boot=0.2692 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta_ownset | 1.33 | [0.00, 6.64] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.1968 |
| 3.5 C3 | C3: SEG - BASE | all | vol_ape_paired_item_diff_median | 0.00 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_improved | 0.167 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_worse | 0.121 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_tied | 0.712 |  | 21 | 66 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -15.12 |  | 21 | 21 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.714 |  | 21 |  |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.238 |  | 21 |  |  |
| B2 C3 | C3: SEG - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -0.50 | [-3.35, 0.55] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6111 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.242 | [0.116, 0.371] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0004 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.258 | [0.114, 0.391] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0006 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_median_delta | 0.54 | [-1.38, 3.62] | 21 | 66 | p_boot=0.5369 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta | 0.51 | [-0.02, 3.65] | 21 | 66 | p_boot=0.2190 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_all_median_delta | 0.51 | [-0.02, 3.65] | 21 | 66 | p_boot=0.2190 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_exact_delta | 0.212 | [0.076, 0.352] | 21 | 66 | p_boot=0.0022 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_price_delta | 0.212 | [0.071, 0.364] | 21 | 66 | p_boot=0.0040 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | extras_per_scene_delta | -0.33 | [-0.57, -0.10] | 21 | 66 | p_boot=0.0022 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | scan_vol_ape_median_delta | 0.00 | [-3.70, 2.88] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_median_delta | -19.04 | [-36.40, 2.43] | 21 | 66 | p_boot=0.1456 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_sgn_median_delta | 26.17 | [4.87, 43.15] | 21 | 66 | p_boot=0.0252 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta_ownset | 0.51 | [-0.02, 3.65] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.2190 |
| 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_paired_item_diff_median | 0.00 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_improved | 0.152 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_worse | 0.212 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_tied | 0.636 |  | 21 | 66 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_paired_diff_median | -13.35 |  | 21 | 21 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_improved | 0.762 |  | 21 |  |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_worse | 0.190 |  | 21 |  |  |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | vol_ape_median_delta__family_clustered | 0.54 | [-0.19, 3.29] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4916 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_price_delta__family_clustered | 0.212 | [0.077, 0.359] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0010 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_exact_delta__family_clustered | 0.212 | [0.061, 0.370] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0064 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_median_delta | -2.81 | [-9.71, 3.36] | 21 | 66 | p_boot=0.3806 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta | -5.96 | [-11.75, 0.99] | 21 | 66 | p_boot=0.0942 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_all_median_delta | -5.96 | [-11.75, 0.99] | 21 | 66 | p_boot=0.0942 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_exact_delta | -0.015 | [-0.100, 0.060] | 21 | 66 | p_boot=0.8535 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_price_delta | 0.000 | [-0.046, 0.042] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | extras_per_scene_delta | 0.19 | [0.05, 0.38] | 21 | 66 | p_boot=0.0258 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | scan_vol_ape_median_delta | 0.17 | [-6.20, 4.21] | 21 | 66 | p_boot=0.9753 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_median_delta | 3.59 | [-13.25, 13.26] | 21 | 66 | p_boot=0.8695 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_sgn_median_delta | 5.62 | [-10.60, 16.59] | 21 | 66 | p_boot=0.6907 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta_ownset | -5.96 | [-11.75, 0.99] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0942 |
| 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_paired_item_diff_median | -1.39 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_improved | 0.591 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_worse | 0.409 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_tied | 0.000 |  | 21 | 66 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_paired_diff_median | -0.59 |  | 21 | 21 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_improved | 0.571 |  | 21 |  |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_worse | 0.429 |  | 21 |  |  |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | vol_ape_median_delta__family_clustered | -2.81 | [-8.06, 1.08] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1774 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_price_delta__family_clustered | 0.000 | [-0.044, 0.043] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_exact_delta__family_clustered | -0.015 | [-0.070, 0.034] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7573 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_median_delta | -2.28 | [-9.99, 2.81] | 21 | 66 | p_boot=0.2806 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta | -8.52 | [-16.23, -2.18] | 21 | 66 | p_boot=0.0206 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_all_median_delta | -8.52 | [-16.23, -2.18] | 21 | 66 | p_boot=0.0206 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_exact_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | rnri_price_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | scan_vol_ape_median_delta | -5.87 | [-11.77, 0.64] | 21 | 66 | p_boot=0.1438 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_median_delta | -4.28 | [-10.21, 0.85] | 21 | 66 | p_boot=0.0776 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_sgn_median_delta | -9.04 | [-17.51, 0.58] | 21 | 66 | p_boot=0.1946 |
| 2.2 / 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | signed_found_median_delta_ownset | -8.52 | [-16.23, -2.18] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0206 |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | vol_ape_paired_item_diff_median | -2.59 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_improved | 0.591 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_worse | 0.409 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all | share_items_tied | 0.000 |  | 21 | 66 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_ape_paired_diff_median | -3.95 |  | 21 | 21 |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_improved | 0.714 |  | 21 |  |  |
| 3.5 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | kcal_pop | kcal_scan_share_scenes_worse | 0.286 |  | 21 |  |  |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | vol_ape_median_delta__family_clustered | -2.28 | [-7.30, 0.50] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1336 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_price_delta__family_clustered | 0.000 | [0.000, 0.000] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C6 | C6: GTM_T2 - GTM_T0 (diagnostic) | all/family-clustered | rnri_exact_delta__family_clustered | 0.000 | [0.000, 0.000] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_median_delta | 0.00 | [-0.17, 0.00] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta | 0.00 | [-0.01, 0.03] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_all_median_delta | 0.00 | [-0.01, 0.03] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_exact_delta | 0.167 | [0.048, 0.281] | 21 | 66 | p_boot=0.0090 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | rnri_price_delta | 0.152 | [0.030, 0.283] | 21 | 66 | p_boot=0.0210 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | extras_per_scene_delta | 0.00 | [0.00, 0.00] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | crash_share_delta | 0.000 | [0.000, 0.000] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | scan_vol_ape_median_delta | 0.00 | [0.00, 0.00] | 21 | 66 | p_boot=1.0000 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_median_delta | -7.98 | [-38.34, 3.61] | 21 | 66 | p_boot=0.2012 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_sgn_median_delta | 23.52 | [0.06, 47.57] | 21 | 66 | p_boot=0.0472 |
| 2.2 / 3.5 C7 | C7: FROZEN1 - NAM8 | all | signed_found_median_delta_ownset | 0.00 | [-0.01, 0.03] | 21 | 66 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=1.0000 |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | vol_ape_paired_item_diff_median | 0.00 |  | 21 | 66 | median of the paired item differences (not the difference of medians) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_improved | 0.061 |  | 21 | 66 | share of items with APE(B) < APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_worse | 0.045 |  | 21 | 66 | share of items with APE(B) > APE(A) |
| 3.5 C7 | C7: FROZEN1 - NAM8 | all | share_items_tied | 0.894 |  | 21 | 66 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_ape_paired_diff_median | -13.09 |  | 21 | 21 |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_improved | 0.619 |  | 21 |  |  |
| 3.5 C7 | C7: FROZEN1 - NAM8 | kcal_pop | kcal_scan_share_scenes_worse | 0.190 |  | 21 |  |  |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | vol_ape_median_delta__family_clustered | 0.00 | [-0.17, 0.00] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=1.0000 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_price_delta__family_clustered | 0.152 | [0.000, 0.310] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0590 |
| B2 C7 | C7: FROZEN1 - NAM8 | all/family-clustered | rnri_exact_delta__family_clustered | 0.167 | [0.015, 0.333] | 25 | 66 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0442 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | vol_ape_median_interaction | 1.04 | [-1.55, 5.33] | 21 | 66 | p_boot=0.2976 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_price_interaction | -0.030 | [-0.127, 0.061] | 21 | 66 | p_boot=0.6033 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_exact_interaction | -0.045 | [-0.145, 0.048] | 21 | 66 | p_boot=0.4082 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | scan_vol_ape_median_interaction | -1.02 | [-5.12, 1.97] | 21 | 66 | p_boot=0.6465 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | kcal_pop | kcal_scan_ape_median_interaction | -5.22 | [-22.81, 25.81] | 21 | 66 | p_boot=0.9867 |
| 4 / 7 | H1 | all | estimate_median_ape_diff | -3.31 | [-9.27, 1.84] | 21 | 66 |  |
| 4 / 7 | H1 | all | ci_half_width | 5.56 |  | 21 |  | (U - L) / 2, as quoted in appendix B6 |
| 4 / 7 | H1 | all | estimate_median_ape_diff__family_clustered | -3.31 | [-7.98, 0.35] | 21 |  |  |
| 4 / 7 | H1 | all | label__family_clustered | INCONCLUSIVE |  | 21 |  |  |
| 4 / 7 | H1 | all | label | INCONCLUSIVE |  | 21 |  |  |
| 4 / 7 | H2 (diagnostic) | all | estimate | -2.28 | [-9.99, 2.81] | 21 |  | C6 vol_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H2 (diagnostic) | all | p_boot | 0.2806 |  | 21 |  |  |
| 4 / 7 | H2 (diagnostic) | all | p_holm | 0.2806 |  | 21 |  |  |
| 4 / 7 | H2 (diagnostic) | all | label | NOT SHOWN |  | 21 |  |  |
| 4 / 7 | H3a | all | estimate | 0.24 | [0.09, 0.41] | 21 |  | C3 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H3a | all | p_boot | 0.0042 |  | 21 |  |  |
| 4 / 7 | H3a | all | p_holm | 0.0168 |  | 21 |  |  |
| 4 / 7 | H3a | all | label | SUPPORTED |  | 21 |  |  |
| 4 / 7 | H4 | all | estimate | 0.15 | [0.03, 0.28] | 21 |  | C7 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H4 | all | p_boot | 0.0210 |  | 21 |  |  |
| 4 / 7 | H4 | all | p_holm | 0.0630 |  | 21 |  |  |
| 4 / 7 | H4 | all | label | NOT SHOWN |  | 21 |  |  |
| 4 / 7 | H5 | all | estimate | -10.23 | [-44.91, 1.92] | 21 |  | C1 kcal_scan_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H5 | all | p_boot | 0.0874 |  | 21 |  |  |
| 4 / 7 | H5 | all | p_holm | 0.1748 |  | 21 |  |  |
| 4 / 7 | H5 | all | label | NOT SHOWN |  | 21 |  |  |
| 4 / 7 | H3a | all | estimate_exact_level | 0.26 | [0.10, 0.42] | 21 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H4 | all | estimate_exact_level | 0.17 | [0.05, 0.28] | 21 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H3b | all | estimate | -0.50 | [-3.11, 2.07] | 21 |  | C3 median strict APE; upper bound vs +2.0 |
| 4 / 7 | H3b | all | label | HARM POSSIBLE |  | 21 |  |  |
| 7.3 | FROZEN1 | all | harm_flag_count | 0.00 |  | 21 |  | none |
| 7.3 | FROZEN1 | all | harmful | no harm flag |  | 21 |  |  |
| 7.3 | CAP | all | harm_flag_count | 0.00 |  | 21 |  | none |
| 7.3 | CAP | all | harmful | no harm flag |  | 21 |  |  |
| 7.3 | SEG | all | harm_flag_count | 0.00 |  | 21 |  | none |
| 7.3 | SEG | all | harmful | no harm flag |  | 21 |  |  |
| 7.4 | CAP | all | admitted_by_component_rule | not admitted |  | 21 |  |  |
| 7.4 | SEG | all | admitted_by_component_rule | not admitted |  | 21 |  |  |
| 7.4 | ship | all | ships | BASE |  | 21 |  | component rule: no candidate admitted |
| 5 S4 | BASE | S4_scenes_without_old_pool_mesh | vol_ape_median | 13.31 | [9.82, 18.89] | 21 | 66 |  |
| 5 S4 | FROZEN1 | S4_scenes_without_old_pool_mesh | vol_ape_median | 10.00 | [6.29, 15.26] | 21 | 66 |  |
| 5 S4 | C1: FROZEN1 - BASE | S4_scenes_without_old_pool_mesh | vol_ape_median_delta | -3.31 | [-9.27, 1.84] | 21 | 66 | p_boot=0.2096 |
| 5 S5 | BASE | S5_convex_items | vol_ape_median | 10.25 | [6.01, 14.62] | 21 | 33 |  |
| 5 S5 | FROZEN1 | S5_convex_items | vol_ape_median | 9.80 | [4.91, 14.69] | 21 | 33 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_convex_items | vol_ape_median_delta | -0.45 | [-5.43, 3.79] | 21 | 33 | p_boot=0.6375 |
| 5 S5 | BASE | S5_concave_items | vol_ape_median | 20.16 | [11.82, 30.74] | 18 | 33 |  |
| 5 S5 | FROZEN1 | S5_concave_items | vol_ape_median | 12.31 | [5.64, 16.71] | 18 | 33 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_concave_items | vol_ape_median_delta | -7.85 | [-18.07, 2.21] | 18 | 33 | p_boot=0.1562 |
| 5 S6 | BASE | S6_recipe_v1 | vol_ape_median | 13.31 | [9.82, 18.89] | 21 | 66 |  |
| 5 S6 | FROZEN1 | S6_recipe_v1 | vol_ape_median | 10.00 | [6.29, 15.26] | 21 | 66 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v1 | vol_ape_median_delta | -3.31 | [-9.27, 1.84] | 21 | 66 | p_boot=0.2096 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 32.03 | [18.60, 66.71] | 21 | 66 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 21.80 | [5.70, 31.53] | 21 | 66 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median_delta | -10.23 | [-44.91, 1.92] | 21 | 66 | p_boot=0.0874 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -31.93 | [-43.87, 4.88] | 21 | 66 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -2.94 | [-21.80, 1.50] | 21 | 66 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median_delta | 28.99 | [-6.82, 43.12] | 21 | 66 | p_boot=0.3366 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 39.02 | [27.36, 50.77] | 21 | 66 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 20.15 | [13.25, 27.20] | 21 | 66 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean_delta | -18.87 | [-30.13, -8.29] | 21 | 66 | p_boot=0.0002 |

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
* **A21** (B15): "how often the refinement decision differs from the automatic order (per arm and capture: scenes with refine_mode accepted in one order and refused / none in the other, the share, the items whose volume changes by more than 2 %, and the carve-gate agreement carve_used)" -- readings: (a) generic equality of the published refine_mode / carve_used strings between the two roots, 'accepted' = a refine_mode containing the word accept (case-insensitive), items = found in both runs with |V_hat(M) / V_hat(primary) - 1| > 2 % / (b) any other vocabulary of refine_mode. Default: (a); needs --m-rows, only the decision-agreement rows are computed (the family-M root itself is scored by a separate run). Switch: --m-rows DIR.
* **A22** (B9.2): "extra_vol_share: the volume of the extras divided by the volume of every kept item ... reported as the mean over the scenes where it is defined" -- readings: (a) the published column when the rows carry it; otherwise derived from the rows where no fragment was absorbed (kept volume K = (1 + tot_v_sgn / 100) sum V_g, extras = K - sum of row volumes) / (b) not reported when the column is absent. Default: (a). Switch: -.
* **A23** (3.7 (4)): "Compute statistics only from those CSVs" -- readings: (a) the per-item values are recomputed from the primitive columns of the CSV with exact (round-trip) float parsing / (b) the published ape / signed / k_ape columns are read as they are (they can differ from (a) in the last bits, which only matters for the tie counts of the bootstrap p-values). Default: (a). Switch: --item-values recomputed|published (diagnostic).
* **A24** (3.1 M0 / M2): "A scored GT item with a row is FOUND; one without a row is MISSED ... the scorer asserts equal ids, names and volumes for both captures" -- readings: (a) a scored GT item with no CSV row in an arm whose cell is not a crash cell is a MISSED item (APE 100, wrong name, kcal 0); the count of such rows is a data check (item_rows_absent) / (b) it is an assertion failure (the item set of a scene is a property of the scene). Default: (a). Switch: -.
* **A25** (3.5 / 5): "scenes drawn with replacement with all their items; subsets are fixed by files written before scoring" -- readings: (a) the clusters of an item-level subset row (S3, S5) are the scenes holding at least one item of the subset / (b) every scene of the list is a cluster (scenes without a subset item then draw nothing). Default: (a). Switch: --subset-clusters scenes_with_items|all_scenes.
* **A26** (3.5 / 3.6): "median" -- readings: (a) the median of an even number of units is the mean of the two middle values (numpy) / (b) the lower middle value. Default: (a). Switch: -.
* **A27** (B2 / B9.2): "the cluster = the food FAMILY of the item; ... not defined for a cell without kept items" -- readings: (a) items with an empty family form one extra cluster named ''; the extra volume share of a crash cell is undefined / (b) such items are dropped; a crash cell has share 0. Default: (a). Switch: -.
* **A28** (5 S4 / B9.5): "scenes with no item whose manifest mesh_in_old_pool is true" -- readings: (a) an unset (empty) flag is not true: a scene qualifies unless one of its items carries the flag true (the literal reading); with no flag in the rows every scene qualifies and S4 equals the primary rows / (b) a scene qualifies only if all its items carry the flag false; scenes with an unset flag are left out (S4 is then not computable without a manifest). Default: (a)  [changed after the freeze: the frozen default was (b); the official DEV summary computes S4 with every scene]. Switch: --s4-unknown not_true|exclude.
