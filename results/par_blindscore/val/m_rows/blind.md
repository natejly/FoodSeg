# par_blindscore: independent recomputation of the CONFIRM scoring

Rows: `/home/nate/data/foodseg_par/blindscore/val/famm/m_rows` (variant `iphone_v2`), label `masks_first_M`; seed 0, B = 10000; N = 95 scenes, 381 scored GT items; **UNDERPOWERED (N < 100, 6.4)**.
Script sha256 `e2403e7753ea2ce2`; switches in force: exact_source=recomputed, name_norm=literal, rnri_basis=items, missed_share_basis=scenes, pct_method=linear, label_precedence=supported, mass_suspect_source=published, item_kcal_scope=items, found_only_clusters=all, item_values=recomputed, subset_clusters=scenes_with_items, tie_tol=0.0, s4_unknown=not_true, exploratory=True, family=True, sensitivity=True, force=False.

**EXPLORATORY ROOT (B12 / B15 / S9): the labels below are not decisions, no label of section 7 is attached to this root and nothing in it changes a verdict.**

**The scene-clustered (negative) and the family-clustered (undetermined) interval of H1 disagree about its sign (B2).**

## Hypotheses (section 4, labels of section 7)

| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |
|---|---|---|---|---|---|---|
| H1 | -1.90 | [-3.71, -0.08] |  |  |  | no label (exploratory): SUPPORTED |
| H2 |  |  | 1.0000 | 1.0000 |  | no label (exploratory): NOT TESTED (GTM diagnostic arms) |
| H3a | 0.076 | [0.016, 0.134] | 0.0156 | 0.0468 | 0.058 [0.011, 0.103] | no label (exploratory): SUPPORTED |
| H3b | -1.26 | [-2.35, -0.30] |  |  |  | no label (exploratory): NO HARM |
| H4 |  |  | 1.0000 | 1.0000 |  | no label (exploratory): NOT TESTED |
| H5 | -25.69 | [-30.90, -12.91] | 0.0002 | 0.0008 |  | no label (exploratory): SUPPORTED |

H1 family-clustered interval (B2, sensitivity): [-7.11, 0.78] -> INCONCLUSIVE.

## Harm criteria (7.3) and what ships (7.4)

* FROZEN1 against BASE: no harm flag
* CAP against BASE: HARMFUL: 5 extras per scene: L > 0 and estimate > +0.25
* SEG against BASE: no harm flag
* Ships: **FROZEN1** (H1 SUPPORTED and no harm flag).
* CAP: not admitted by the component rule (median strict APE 10.83).
* SEG: admitted by the component rule (median strict APE 10.61).

## Notes

* C6 (GTM_T2 - GTM_T0) not computed: arm absent
* C7 (FROZEN1 - NAM8) not computed: arm absent
* 5 S3 S3_fresh_families: empty subset

## Data checks (published derived columns against the recomputation)

| check | description | n checked | n disagree | max abs diff |
|---|---|---|---|---|
| M0_truth_agrees_across_arms | truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal) | 4191 | 0 |  |
| ape | published ape vs 100 abs(V_hat/V_g - 1) (found rows) | 1524 | 0 | 0 |
| signed | published signed vs 100(V_hat/V_g - 1) (found rows) | 1524 | 0 | 0 |
| exact | published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows) | 1524 | 0 | 0 |
| k_ape | published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows) | 1524 | 0 | 0 |
| missed_share | published per-scene missed_share vs missed items / scored items | 380 | 0 | 0 |
| kcal_pop | published kcal_pop vs kcal_ok and not any_mass_suspect (3.4) | 380 | 0 | 0 |
| n_scored | published n_scored vs number of scored GT items of the scene | 380 | 0 | 0 |
| tot_v_sgn | published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only) | 328 | 0 | 4.44e-14 |
| tot_k_sgn | published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only) | 328 | 0 | 4.26e-14 |
| leftover_v | volume implied for extras + absorbed fragments by tot_v_sgn is not negative | 380 | 0 | 1.14e-13 |
| leftover_k | kcal implied for extras + absorbed fragments by tot_k_sgn is not negative | 380 | 0 | 6.39e-14 |
| n_items | n_items = found rows + absorbed fragments + extras | 380 | 0 | 0 |
| abs_v | tot_v_ape = abs(tot_v_sgn) | 380 | 0 | 0 |
| abs_k | tot_k_ape = abs(tot_k_sgn) | 380 | 0 | 0 |
| row_item_unique | a kept item is the row of at most one GT item (row_item unique within arm and scene) | 1524 | 0 | 0 |
| price_ge_exact | an item that is exact also carries price = 1 (3.3 M9: price = exact or ...) | 380 | 0 | 0 |
| crash_published | published per-scan APE of a crash cell is 100 (8.4) | 0 | 0 | 0 |
| crash_found_rows | a crash cell has no found item rows (8.4) | 0 | 0 | 0 |
| extra_vol_share | published extra_vol_share vs the share implied by tot_v_sgn and the row volumes (cells without absorbed fragments) | 380 | 0 | 4.02e-16 |
| kcal_pop_finite | every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4) | 220 | 0 | 0 |
| item_rows_absent | every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2) | 1524 | 0 | 0 |
| price_closure | rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price') | 1524 | 0 |  |
| convex | published convex flag vs convexity >= 0.8411 (3.2 M8) | 381 | 0 |  |
| crash_rows_csv | cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8) | 0 | 0 |  |

## All quantities

| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |
|---|---|---|---|---|---|---|---|---|
| 3.2 M5 / 3.6 | BASE | all | vol_ape_median | 11.88 | [9.61, 13.48] | 95 | 381 |  |
| 3.2 M6 / 3.6 | BASE | all | signed_found_median | 6.47 | [3.45, 9.27] | 95 | 381 |  |
| 3.2 M6 (secondary) | BASE | all | signed_all_median | 6.47 | [3.45, 9.27] | 95 | 381 |  |
| 3.6 | BASE | all | ape_le10_share | 0.457 | [0.398, 0.517] | 95 | 381 |  |
| 3.6 | BASE | all | ape_capped_mean | 15.90 | [14.19, 17.65] | 95 | 381 |  |
| 3.6 | BASE | all | ape_p90 | 37.81 | [33.13, 41.41] | 95 | 381 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | BASE | all | rnri_exact | 0.213 | [0.164, 0.264] | 95 | 381 |  |
| 3.3 M9 | BASE | all | rnri_price | 0.333 | [0.276, 0.392] | 95 | 381 |  |
| 3.3 M9 | BASE | all | name_acc_found_exact | 0.213 | [0.164, 0.264] | 95 | 381 |  |
| 3.3 M9 | BASE | all | name_acc_found_price | 0.333 | [0.276, 0.392] | 95 | 381 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_median | 53.87 | [42.48, 60.96] | 95 | 335 |  |
| 3.4 (secondary) | BASE | all | kcal_item_ape_mean | 68.82 | [55.56, 87.19] | 95 | 335 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_median | 8.99 | [6.84, 10.23] | 95 | 381 |  |
| 3.2 M7 / 3.6 | BASE | all | scan_vol_ape_mean | 10.50 | [8.92, 12.12] | 95 | 381 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_median | 52.91 | [39.42, 55.96] | 55 | 226 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_ape_mean | 52.43 | [44.79, 60.96] | 55 | 226 |  |
| 3.4 M10 / 3.6 | BASE | kcal_pop | kcal_scan_sgn_median | -50.40 | [-55.62, -37.16] | 55 | 226 |  |
| 3.1 M2 / 3.6 | BASE | all | extras_per_scene | 0.24 | [0.14, 0.35] | 95 | 381 |  |
| 3.1 M2 / 3.6 | BASE | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | BASE | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | BASE | all | extra_volume_share_mean | 0.022 | [0.013, 0.033] | 95 | 381 | source: published |
| B2 | BASE | all/family-clustered | vol_ape_median__family_clustered | 11.88 | [8.19, 16.96] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | BASE | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | BASE | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | BASE | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | BASE | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | BASE | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | BASE | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | BASE | all | runtime_mean_s | 109.70 |  | 95 |  |  |
| 3.6 | BASE | all | runtime_median_s | 108.40 |  | 95 |  |  |
| 3.2 M5 / 3.6 | CAP | all | vol_ape_median | 10.83 | [9.14, 11.72] | 95 | 381 |  |
| 3.2 M6 / 3.6 | CAP | all | signed_found_median | -0.49 | [-3.48, 1.72] | 95 | 381 |  |
| 3.2 M6 (secondary) | CAP | all | signed_all_median | -0.49 | [-3.48, 1.72] | 95 | 381 |  |
| 3.6 | CAP | all | ape_le10_share | 0.475 | [0.419, 0.534] | 95 | 381 |  |
| 3.6 | CAP | all | ape_capped_mean | 16.18 | [13.59, 19.28] | 95 | 381 |  |
| 3.6 | CAP | all | ape_p90 | 40.46 | [32.26, 49.89] | 95 | 381 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | CAP | all | rnri_exact | 0.223 | [0.176, 0.272] | 95 | 381 |  |
| 3.3 M9 | CAP | all | rnri_price | 0.344 | [0.293, 0.396] | 95 | 381 |  |
| 3.3 M9 | CAP | all | name_acc_found_exact | 0.223 | [0.176, 0.272] | 95 | 381 |  |
| 3.3 M9 | CAP | all | name_acc_found_price | 0.344 | [0.293, 0.396] | 95 | 381 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_median | 57.53 | [43.58, 64.62] | 95 | 335 |  |
| 3.4 (secondary) | CAP | all | kcal_item_ape_mean | 70.28 | [57.44, 85.81] | 95 | 335 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_median | 7.20 | [5.22, 7.62] | 95 | 381 |  |
| 3.2 M7 / 3.6 | CAP | all | scan_vol_ape_mean | 9.23 | [7.15, 11.65] | 95 | 381 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_median | 52.90 | [47.98, 63.95] | 55 | 226 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_ape_mean | 52.87 | [45.58, 60.29] | 55 | 226 |  |
| 3.4 M10 / 3.6 | CAP | kcal_pop | kcal_scan_sgn_median | -49.79 | [-62.20, -42.99] | 55 | 226 |  |
| 3.1 M2 / 3.6 | CAP | all | extras_per_scene | 0.55 | [0.32, 0.83] | 95 | 381 |  |
| 3.1 M2 / 3.6 | CAP | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | CAP | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | CAP | all | extra_volume_share_mean | 0.037 | [0.021, 0.057] | 95 | 381 | source: published |
| B2 | CAP | all/family-clustered | vol_ape_median__family_clustered | 10.83 | [8.36, 13.22] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | CAP | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | CAP | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | CAP | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | CAP | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | CAP | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | CAP | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | CAP | all | runtime_mean_s | 152.79 |  | 95 |  |  |
| 3.6 | CAP | all | runtime_median_s | 150.20 |  | 95 |  |  |
| 3.2 M5 / 3.6 | SEG | all | vol_ape_median | 10.61 | [8.51, 12.50] | 95 | 381 |  |
| 3.2 M6 / 3.6 | SEG | all | signed_found_median | 7.29 | [4.82, 10.04] | 95 | 381 |  |
| 3.2 M6 (secondary) | SEG | all | signed_all_median | 7.29 | [4.82, 10.04] | 95 | 381 |  |
| 3.6 | SEG | all | ape_le10_share | 0.488 | [0.428, 0.549] | 95 | 381 |  |
| 3.6 | SEG | all | ape_capped_mean | 14.34 | [12.69, 16.04] | 95 | 381 |  |
| 3.6 | SEG | all | ape_p90 | 31.85 | [27.24, 38.24] | 95 | 381 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | SEG | all | rnri_exact | 0.270 | [0.225, 0.315] | 95 | 381 |  |
| 3.3 M9 | SEG | all | rnri_price | 0.409 | [0.362, 0.458] | 95 | 381 |  |
| 3.3 M9 | SEG | all | name_acc_found_exact | 0.270 | [0.225, 0.315] | 95 | 381 |  |
| 3.3 M9 | SEG | all | name_acc_found_price | 0.409 | [0.362, 0.458] | 95 | 381 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_median | 29.74 | [25.10, 38.27] | 95 | 335 |  |
| 3.4 (secondary) | SEG | all | kcal_item_ape_mean | 45.83 | [41.19, 50.72] | 95 | 335 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_median | 9.00 | [7.19, 10.90] | 95 | 381 |  |
| 3.2 M7 / 3.6 | SEG | all | scan_vol_ape_mean | 10.77 | [9.19, 12.38] | 95 | 381 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_median | 27.03 | [19.77, 35.57] | 55 | 226 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_ape_mean | 30.12 | [25.59, 34.70] | 55 | 226 |  |
| 3.4 M10 / 3.6 | SEG | kcal_pop | kcal_scan_sgn_median | -20.94 | [-31.30, -17.30] | 55 | 226 |  |
| 3.1 M2 / 3.6 | SEG | all | extras_per_scene | 0.01 | [0.00, 0.03] | 95 | 381 |  |
| 3.1 M2 / 3.6 | SEG | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | SEG | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | SEG | all | extra_volume_share_mean | 0.001 | [0.000, 0.004] | 95 | 381 | source: published |
| B2 | SEG | all/family-clustered | vol_ape_median__family_clustered | 10.61 | [8.19, 12.23] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | SEG | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | SEG | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | SEG | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | SEG | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | SEG | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | SEG | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | SEG | all | runtime_mean_s | 111.83 |  | 95 |  |  |
| 3.6 | SEG | all | runtime_median_s | 108.20 |  | 95 |  |  |
| 3.2 M5 / 3.6 | FROZEN1 | all | vol_ape_median | 9.97 | [8.27, 11.11] | 95 | 381 |  |
| 3.2 M6 / 3.6 | FROZEN1 | all | signed_found_median | 0.44 | [-2.53, 3.34] | 95 | 381 |  |
| 3.2 M6 (secondary) | FROZEN1 | all | signed_all_median | 0.44 | [-2.53, 3.34] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_le10_share | 0.507 | [0.449, 0.565] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_capped_mean | 14.17 | [11.67, 17.31] | 95 | 381 |  |
| 3.6 | FROZEN1 | all | ape_p90 | 30.67 | [22.85, 42.65] | 95 | 381 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_items | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | rnri_exact | 0.291 | [0.246, 0.338] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | rnri_price | 0.420 | [0.372, 0.469] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_exact | 0.291 | [0.246, 0.338] | 95 | 381 |  |
| 3.3 M9 | FROZEN1 | all | name_acc_found_price | 0.420 | [0.372, 0.469] | 95 | 381 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_median | 31.73 | [25.16, 42.02] | 95 | 335 |  |
| 3.4 (secondary) | FROZEN1 | all | kcal_item_ape_mean | 46.25 | [41.27, 51.58] | 95 | 335 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_median | 7.16 | [4.89, 8.07] | 95 | 381 |  |
| 3.2 M7 / 3.6 | FROZEN1 | all | scan_vol_ape_mean | 9.16 | [7.04, 11.62] | 95 | 381 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_median | 27.22 | [23.75, 34.82] | 55 | 226 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_ape_mean | 31.61 | [26.99, 36.33] | 55 | 226 |  |
| 3.4 M10 / 3.6 | FROZEN1 | kcal_pop | kcal_scan_sgn_median | -23.78 | [-32.20, -18.87] | 55 | 226 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | extras_per_scene | 0.23 | [0.02, 0.49] | 95 | 381 |  |
| 3.1 M2 / 3.6 | FROZEN1 | all | missed_share_scenes | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| 8.4 / 3.6 | FROZEN1 | all | crash_share | 0.000 | [0.000, 0.000] | 95 | 381 |  |
| B9.2 | FROZEN1 | all | extra_volume_share_mean | 0.012 | [0.000, 0.029] | 95 | 381 | source: published |
| B2 | FROZEN1 | all/family-clustered | vol_ape_median__family_clustered | 9.97 | [7.99, 10.85] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label |
| 3.6 | FROZEN1 | all | n_scored_items | 381.00 |  | 95 | 381 |  |
| 3.6 | FROZEN1 | all | n_found_items | 381.00 |  | 95 | 381 |  |
| 3.6 | FROZEN1 | all | n_missed_items | 0.00 |  | 95 | 381 |  |
| 8.4 / 3.6 | FROZEN1 | all | crashed_scenes | 0.000 |  | 95 | 381 | cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash |
| 8.4 | FROZEN1 | all | infra_rerun_ok_cells | 0.00 |  | 95 |  |  |
| 8.4 | FROZEN1 | all | cells_absent_from_rows | 0.00 |  | 95 |  | (arm, scene) cells with no rows at all, scored as crash cells |
| 3.6 | FROZEN1 | all | runtime_mean_s | 168.50 |  | 95 |  |  |
| 3.6 | FROZEN1 | all | runtime_median_s | 167.00 |  | 95 |  |  |
| 6.4 | list | all | N_scenes | 95.00 |  | 95 | 381 | scenes of the list with at least one scored GT item (B9.3) |
| 6.4 | list | all | UNDERPOWERED | UNDERPOWERED |  | 95 |  |  |
| 6.4 | list | kcal_pop | N_scenes_kcal_population | 55.00 |  | 55 |  | kcal_ok and not any_mass_suspect (3.4) |
| 5 S7 | list | kcal_ok | N_scenes_kcal_ok | 95.00 |  | 95 |  |  |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_median_delta | -1.90 | [-3.71, -0.08] | 95 | 381 | p_boot=0.0430 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta | -6.03 | [-8.63, -3.19] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_all_median_delta | -6.03 | [-8.63, -3.19] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_exact_delta | 0.079 | [0.034, 0.123] | 95 | 381 | p_boot=0.0008 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | rnri_price_delta | 0.087 | [0.030, 0.140] | 95 | 381 | p_boot=0.0040 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | extras_per_scene_delta | -0.01 | [-0.25, 0.27] | 95 | 381 | p_boot=0.9247 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | scan_vol_ape_median_delta | -1.83 | [-4.18, 0.22] | 95 | 381 | p_boot=0.0744 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_median_delta | -25.69 | [-30.90, -12.91] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_sgn_median_delta | 26.62 | [11.52, 33.22] | 55 | 226 | p_boot=0.0004 |
| 2.2 / 3.5 C1 | C1: FROZEN1 - BASE | all | signed_found_median_delta_ownset | -6.03 | [-8.63, -3.19] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C1 | C1: FROZEN1 - BASE | all | vol_ape_paired_item_diff_median | -1.10 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_improved | 0.559 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_worse | 0.441 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C1 | C1: FROZEN1 - BASE | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -18.40 |  | 55 | 55 |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.800 |  | 55 |  |  |
| 3.5 C1 | C1: FROZEN1 - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.200 |  | 55 |  |  |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -1.90 | [-7.11, 0.78] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3622 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.087 | [-0.041, 0.278] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1666 |
| B2 C1 | C1: FROZEN1 - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.079 | [-0.006, 0.160] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | vol_ape_median_delta | -1.05 | [-2.84, 0.63] | 95 | 381 | p_boot=0.1878 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta | -6.95 | [-9.91, -4.52] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_all_median_delta | -6.95 | [-9.91, -4.52] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_exact_delta | 0.010 | [-0.018, 0.039] | 95 | 381 | p_boot=0.5315 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | rnri_price_delta | 0.010 | [-0.032, 0.050] | 95 | 381 | p_boot=0.6311 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | extras_per_scene_delta | 0.31 | [0.09, 0.57] | 95 | 381 | p_boot=0.0004 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | scan_vol_ape_median_delta | -1.80 | [-4.12, 0.33] | 95 | 381 | p_boot=0.1110 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_median_delta | -0.01 | [-4.92, 12.72] | 55 | 226 | p_boot=0.7781 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_sgn_median_delta | 0.61 | [-13.01, 7.03] | 55 | 226 | p_boot=0.8803 |
| 2.2 / 3.5 C2 | C2: CAP - BASE | all | signed_found_median_delta_ownset | -6.95 | [-9.91, -4.52] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C2 | C2: CAP - BASE | all | vol_ape_paired_item_diff_median | -0.42 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_improved | 0.522 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_worse | 0.478 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C2 | C2: CAP - BASE | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | 0.53 |  | 55 | 55 |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.418 |  | 55 |  |  |
| 3.5 C2 | C2: CAP - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.582 |  | 55 |  |  |
| B2 C2 | C2: CAP - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -1.05 | [-4.53, 0.78] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3758 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.010 | [-0.037, 0.052] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.7423 |
| B2 C2 | C2: CAP - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.010 | [-0.006, 0.031] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.4018 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | vol_ape_median_delta | -1.26 | [-2.35, -0.30] | 95 | 381 | p_boot=0.0026 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta | 0.82 | [0.12, 2.09] | 95 | 381 | p_boot=0.0066 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_all_median_delta | 0.82 | [0.12, 2.09] | 95 | 381 | p_boot=0.0066 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_exact_delta | 0.058 | [0.011, 0.103] | 95 | 381 | p_boot=0.0158 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | rnri_price_delta | 0.076 | [0.016, 0.134] | 95 | 381 | p_boot=0.0156 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | extras_per_scene_delta | -0.23 | [-0.34, -0.13] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | scan_vol_ape_median_delta | 0.00 | [-0.70, 1.33] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_median_delta | -25.88 | [-34.95, -12.39] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_sgn_median_delta | 29.46 | [10.38, 35.35] | 55 | 226 | p_boot=0.0012 |
| 2.2 / 3.5 C3 | C3: SEG - BASE | all | signed_found_median_delta_ownset | 0.82 | [0.12, 2.09] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0066 |
| 3.5 C3 | C3: SEG - BASE | all | vol_ape_paired_item_diff_median | 0.00 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_improved | 0.121 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_worse | 0.087 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C3 | C3: SEG - BASE | all | share_items_tied | 0.793 |  | 95 | 381 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_ape_paired_diff_median | -18.26 |  | 55 | 55 |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_improved | 0.818 |  | 55 |  |  |
| 3.5 C3 | C3: SEG - BASE | kcal_pop | kcal_scan_share_scenes_worse | 0.182 |  | 55 |  |  |
| B2 C3 | C3: SEG - BASE | all/family-clustered | vol_ape_median_delta__family_clustered | -1.26 | [-4.83, 0.16] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.6097 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_price_delta__family_clustered | 0.076 | [-0.050, 0.262] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2578 |
| B2 C3 | C3: SEG - BASE | all/family-clustered | rnri_exact_delta__family_clustered | 0.058 | [-0.012, 0.124] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_median_delta | -0.86 | [-1.69, -0.08] | 95 | 381 | p_boot=0.0128 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta | 0.92 | [0.27, 2.56] | 95 | 381 | p_boot=0.0028 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_all_median_delta | 0.92 | [0.27, 2.56] | 95 | 381 | p_boot=0.0028 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_exact_delta | 0.068 | [0.024, 0.113] | 95 | 381 | p_boot=0.0034 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | rnri_price_delta | 0.076 | [0.029, 0.125] | 95 | 381 | p_boot=0.0028 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | extras_per_scene_delta | -0.32 | [-0.44, -0.20] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | scan_vol_ape_median_delta | -0.04 | [-1.39, 1.06] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_median_delta | -25.68 | [-37.83, -17.29] | 55 | 226 | p_boot=0.0002 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_sgn_median_delta | 26.01 | [15.08, 37.33] | 55 | 226 | p_boot=0.0008 |
| 2.2 / 3.5 C4 | C4: FROZEN1 - CAP | all | signed_found_median_delta_ownset | 0.92 | [0.27, 2.56] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0028 |
| 3.5 C4 | C4: FROZEN1 - CAP | all | vol_ape_paired_item_diff_median | 0.00 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_improved | 0.178 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_worse | 0.171 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C4 | C4: FROZEN1 - CAP | all | share_items_tied | 0.651 |  | 95 | 381 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_ape_paired_diff_median | -17.42 |  | 55 | 55 |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_improved | 0.818 |  | 55 |  |  |
| 3.5 C4 | C4: FROZEN1 - CAP | kcal_pop | kcal_scan_share_scenes_worse | 0.182 |  | 55 |  |  |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | vol_ape_median_delta__family_clustered | -0.86 | [-3.16, 0.29] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.5481 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_price_delta__family_clustered | 0.076 | [-0.036, 0.259] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.2072 |
| B2 C4 | C4: FROZEN1 - CAP | all/family-clustered | rnri_exact_delta__family_clustered | 0.068 | [0.000, 0.139] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.1564 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_median_delta | -0.64 | [-2.66, 1.10] | 95 | 381 | p_boot=0.4342 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta | -6.85 | [-9.50, -4.24] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_all_median_delta | -6.85 | [-9.50, -4.24] | 95 | 381 | p_boot=0.0002 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_exact_delta | 0.021 | [0.005, 0.037] | 95 | 381 | p_boot=0.0068 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | rnri_price_delta | 0.010 | [-0.005, 0.027] | 95 | 381 | p_boot=0.2664 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_scenes_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | missed_share_items_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | extras_per_scene_delta | 0.22 | [0.01, 0.48] | 95 | 381 | p_boot=0.0376 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | crash_share_delta | 0.000 | [0.000, 0.000] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | scan_vol_ape_median_delta | -1.83 | [-4.48, -0.21] | 95 | 381 | p_boot=0.0260 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_median_delta | 0.19 | [-5.03, 9.07] | 55 | 226 | p_boot=0.8409 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_sgn_median_delta | -2.84 | [-9.96, 7.64] | 55 | 226 | p_boot=0.6059 |
| 2.2 / 3.5 C5 | C5: FROZEN1 - SEG | all | signed_found_median_delta_ownset | -6.85 | [-9.50, -4.24] | 95 | 381 | difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required) p_boot=0.0002 |
| 3.5 C5 | C5: FROZEN1 - SEG | all | vol_ape_paired_item_diff_median | -0.52 |  | 95 | 381 | median of the paired item differences (not the difference of medians) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_improved | 0.530 |  | 95 | 381 | share of items with APE(B) < APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_worse | 0.470 |  | 95 | 381 | share of items with APE(B) > APE(A) |
| 3.5 C5 | C5: FROZEN1 - SEG | all | share_items_tied | 0.000 |  | 95 | 381 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_ape_paired_diff_median | 1.20 |  | 55 | 55 |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_improved | 0.345 |  | 55 |  |  |
| 3.5 C5 | C5: FROZEN1 - SEG | kcal_pop | kcal_scan_share_scenes_worse | 0.655 |  | 55 |  |  |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | vol_ape_median_delta__family_clustered | -0.64 | [-2.19, 0.66] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.3728 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_price_delta__family_clustered | 0.010 | [0.005, 0.018] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0014 |
| B2 C5 | C5: FROZEN1 - SEG | all/family-clustered | rnri_exact_delta__family_clustered | 0.021 | [0.003, 0.041] | 5 | 381 | clusters = food families (B2); sensitivity, decides no label p_boot=0.0242 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | vol_ape_median_interaction | 0.41 | [-0.72, 1.65] | 95 | 381 | p_boot=0.4816 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_price_interaction | 0.000 | [-0.043, 0.045] | 95 | 381 | p_boot=1.0000 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | rnri_exact_interaction | 0.010 | [-0.024, 0.045] | 95 | 381 | p_boot=0.5627 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | all | scan_vol_ape_median_interaction | -0.04 | [-1.90, 1.22] | 95 | 381 | p_boot=0.9671 |
| 2.2 / 3.5 C8 | C8: (FROZEN1 - SEG) - (CAP - BASE) | kcal_pop | kcal_scan_ape_median_interaction | 0.20 | [-14.29, 10.27] | 55 | 226 | p_boot=0.9151 |
| 4 / 7 | H1 | all | estimate_median_ape_diff | -1.90 | [-3.71, -0.08] | 95 | 381 |  |
| 4 / 7 | H1 | all | ci_half_width | 1.82 |  | 95 |  | (U - L) / 2, as quoted in appendix B6 |
| 4 / 7 | H1 | all | estimate_median_ape_diff__family_clustered | -1.90 | [-7.11, 0.78] | 95 |  |  |
| 4 / 7 | H1 | all | label__family_clustered | INCONCLUSIVE |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H1 | all | label | SUPPORTED |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H2 (diagnostic) | all | p_boot | 1.0000 |  | 95 |  |  |
| 4 / 7 | H2 (diagnostic) | all | p_holm | 1.0000 |  | 95 |  |  |
| 4 / 7 | H2 (diagnostic) | all | label | NOT TESTED |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H3a | all | estimate | 0.08 | [0.02, 0.13] | 95 |  | C3 rnri_price; unadjusted interval next to the adjusted p |
| 4 / 7 | H3a | all | p_boot | 0.0156 |  | 95 |  |  |
| 4 / 7 | H3a | all | p_holm | 0.0468 |  | 95 |  |  |
| 4 / 7 | H3a | all | label | SUPPORTED |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H4 | all | p_boot | 1.0000 |  | 95 |  |  |
| 4 / 7 | H4 | all | p_holm | 1.0000 |  | 95 |  |  |
| 4 / 7 | H4 | all | label | NOT TESTED |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H5 | all | estimate | -25.69 | [-30.90, -12.91] | 95 |  | C1 kcal_scan_ape_median; unadjusted interval next to the adjusted p |
| 4 / 7 | H5 | all | p_boot | 0.0002 |  | 95 |  |  |
| 4 / 7 | H5 | all | p_holm | 0.0008 |  | 95 |  |  |
| 4 / 7 | H5 | all | label | SUPPORTED |  | 95 |  | [exploratory root: no label, B12] |
| 4 / 7 | H3a | all | estimate_exact_level | 0.06 | [0.01, 0.10] | 95 |  | RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3) |
| 4 / 7 | H3b | all | estimate | -1.26 | [-2.35, -0.30] | 95 |  | C3 median strict APE; upper bound vs +2.0 |
| 4 / 7 | H3b | all | label | NO HARM |  | 95 |  | [exploratory root: no label, B12] |
| 7.3 | FROZEN1 | all | harm_flag_count | 0.00 |  | 95 |  | none |
| 7.3 | FROZEN1 | all | harmful | no harm flag |  | 95 |  |  |
| 7.3 | CAP | all | harm_flag_count | 1.00 |  | 95 |  | 5 extras per scene: L > 0 and estimate > +0.25 |
| 7.3 | CAP | all | harmful | HARMFUL |  | 95 |  |  |
| 7.3 | SEG | all | harm_flag_count | 0.00 |  | 95 |  | none |
| 7.3 | SEG | all | harmful | no harm flag |  | 95 |  |  |
| 7.4 | CAP | all | admitted_by_component_rule | not admitted |  | 95 |  |  |
| 7.4 | SEG | all | admitted_by_component_rule | admitted |  | 95 |  |  |
| 7.4 | ship | all | ships | FROZEN1 |  | 95 |  | H1 SUPPORTED and no harm flag |
| 5 S3 | BASE | S3_seen_families | vol_ape_median | 11.88 | [9.61, 13.48] | 95 | 381 |  |
| 5 S3 | FROZEN1 | S3_seen_families | vol_ape_median | 9.97 | [8.27, 11.11] | 95 | 381 |  |
| 5 S3 | C1: FROZEN1 - BASE | S3_seen_families | vol_ape_median_delta | -1.90 | [-3.71, -0.08] | 95 | 381 | p_boot=0.0430 |
| 5 S3 | list | family_status=fresh_only | n_scenes | 0.00 |  | 0 |  | counts only |
| 5 S3 | list | family_status=mixed | n_scenes | 0.00 |  | 0 |  | counts only |
| 5 S3 | list | family_status=seen_only | n_scenes | 95.00 |  | 95 |  | counts only |
| 5 S4 | BASE | S4_scenes_without_old_pool_mesh | vol_ape_median | 12.80 | [11.05, 15.81] | 37 | 140 |  |
| 5 S4 | FROZEN1 | S4_scenes_without_old_pool_mesh | vol_ape_median | 10.87 | [8.43, 14.20] | 37 | 140 |  |
| 5 S4 | C1: FROZEN1 - BASE | S4_scenes_without_old_pool_mesh | vol_ape_median_delta | -1.93 | [-5.39, 0.96] | 37 | 140 | p_boot=0.1220 |
| 5 S5 | BASE | S5_convex_items | vol_ape_median | 11.05 | [8.20, 12.96] | 95 | 315 |  |
| 5 S5 | FROZEN1 | S5_convex_items | vol_ape_median | 8.82 | [7.47, 10.46] | 95 | 315 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_convex_items | vol_ape_median_delta | -2.22 | [-3.79, 0.12] | 95 | 315 | p_boot=0.0684 |
| 5 S5 | BASE | S5_concave_items | vol_ape_median | 17.80 | [12.94, 22.35] | 49 | 66 |  |
| 5 S5 | FROZEN1 | S5_concave_items | vol_ape_median | 14.91 | [11.77, 19.31] | 49 | 66 |  |
| 5 S5 | C1: FROZEN1 - BASE | S5_concave_items | vol_ape_median_delta | -2.89 | [-6.51, 1.35] | 49 | 66 | p_boot=0.2342 |
| 5 S6 | BASE | S6_recipe_v1 | vol_ape_median | 10.41 | [7.95, 13.28] | 50 | 197 |  |
| 5 S6 | FROZEN1 | S6_recipe_v1 | vol_ape_median | 9.40 | [7.76, 11.50] | 50 | 197 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v1 | vol_ape_median_delta | -1.02 | [-3.41, 1.20] | 50 | 197 | p_boot=0.4022 |
| 5 S6 | BASE | S6_recipe_v2 | vol_ape_median | 13.20 | [9.75, 16.06] | 45 | 184 |  |
| 5 S6 | FROZEN1 | S6_recipe_v2 | vol_ape_median | 10.30 | [7.88, 11.77] | 45 | 184 |  |
| 5 S6 | C1: FROZEN1 - BASE | S6_recipe_v2 | vol_ape_median_delta | -2.90 | [-5.72, -0.37] | 45 | 184 | p_boot=0.0318 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 54.14 | [48.80, 57.51] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median | 31.04 | [25.90, 36.94] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_median_delta | -23.09 | [-28.75, -15.11] | 95 | 381 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -50.98 | [-55.62, -40.86] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median | -26.59 | [-34.82, -22.08] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_sgn_median_delta | 24.39 | [13.25, 30.58] | 95 | 381 | p_boot=0.0002 |
| 5 S7 | BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 51.76 | [46.35, 57.46] | 95 | 381 |  |
| 5 S7 | FROZEN1 | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean | 33.48 | [29.63, 37.36] | 95 | 381 |  |
| 5 S7 | C1: FROZEN1 - BASE | S7_kcal_ok_scenes_incl_mass_suspect | kcal_scan_ape_mean_delta | -18.28 | [-24.94, -11.86] | 95 | 381 | p_boot=0.0002 |
| 5 S8 | BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median | 11.88 | [9.60, 13.46] | 89 | 359 |  |
| 5 S8 | FROZEN1 | S8_scenes_with_repaired_mesh_item | vol_ape_median | 10.00 | [8.38, 11.31] | 89 | 359 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_scenes_with_repaired_mesh_item | vol_ape_median_delta | -1.88 | [-3.59, 0.14] | 89 | 359 | p_boot=0.0682 |
| 5 S8 | BASE | S8_welded_only_scenes | vol_ape_median | 11.98 | [3.41, 18.20] | 6 | 22 |  |
| 5 S8 | FROZEN1 | S8_welded_only_scenes | vol_ape_median | 7.81 | [4.49, 14.56] | 6 | 22 |  |
| 5 S8 | C1: FROZEN1 - BASE | S8_welded_only_scenes | vol_ape_median_delta | -4.17 | [-8.67, 2.23] | 6 | 22 | p_boot=0.3526 |
| 5 S11 | BASE | S11_identity_bit_exact_scenes | vol_ape_median | 11.88 | [9.57, 13.53] | 80 | 317 |  |
| 5 S11 | FROZEN1 | S11_identity_bit_exact_scenes | vol_ape_median | 9.89 | [8.05, 11.30] | 80 | 317 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_bit_exact_scenes | vol_ape_median_delta | -1.99 | [-3.92, 0.00] | 80 | 317 | p_boot=0.0510 |
| 5 S11 | BASE | S11_identity_roundoff_only_scenes | vol_ape_median | 12.12 | [7.12, 15.89] | 15 | 64 |  |
| 5 S11 | FROZEN1 | S11_identity_roundoff_only_scenes | vol_ape_median | 10.23 | [7.42, 13.74] | 15 | 64 |  |
| 5 S11 | C1: FROZEN1 - BASE | S11_identity_roundoff_only_scenes | vol_ape_median_delta | -1.89 | [-5.20, 2.67] | 15 | 64 | p_boot=0.4988 |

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
