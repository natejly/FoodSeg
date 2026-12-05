# compare: official S10_E2ONLY summary against the blind recomputation

Official: `/home/nate/data/foodseg_par/blindscore/sealed/off/results/confirm/e2only/summary.json`; blind: `results/par_blindscore/sealed_e2only/blind.json` (frozen scorer, seed 0, B = 10000); interval ends and p-values are judged MC against the spread of the blind value over 1 seeds (0 and 1..0).

**Counts: EXACT 1221, MC 0, DIFFERENT 6** over 1227 compared numbers, labels and flags (1198 numbers, 29 labels / flags / booleans).

Largest absolute difference among the EXACT numbers: 3.99e-17 (EXACT means <= 1e-9 max(1, |official|)).
Coverage: the official summary has 1227 leaves (numbers, labels, flags; `B`, `arms` and the prose list `mismatches` left out); 1227 are compared, 0 are listed below as not computed; 1227 - 1227 - 0 = 0 (0: no leaf is dropped silently).

## Every compared quantity (official | blind | absolute difference | verdict)

| quantity | official | blind | abs diff | verdict | note |
|---|---|---|---|---|---|
| abs BASE n_items | 91 | 91 | 0 | EXACT |  |
| abs BASE n_scenes | 22 | 22 | 0 | EXACT |  |
| abs BASE median_ape point | 27.25179836 | 27.25179836 | 0 | EXACT |  |
| abs BASE median_ape lo | 21.34530104 | 21.34530104 | 0 | EXACT |  |
| abs BASE median_ape hi | 30.95710746 | 30.95710746 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered point | 27.25179836 | 27.25179836 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered lo | 19.67295508 | 19.67295508 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered hi | 35.65248148 | 35.65248148 | 0 | EXACT |  |
| abs BASE median_signed_found point | 24.70475117 | 24.70475117 | 0 | EXACT |  |
| abs BASE median_signed_found lo | 12.99934521 | 12.99934521 | 0 | EXACT |  |
| abs BASE median_signed_found hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs BASE median_signed_all point | 24.70475117 | 24.70475117 | 0 | EXACT |  |
| abs BASE median_signed_all lo | 12.99934521 | 12.99934521 | 0 | EXACT |  |
| abs BASE median_signed_all hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs BASE missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs BASE share_ape_le_10 | 0.1868131868 | 0.1868131868 | 0 | EXACT |  |
| abs BASE mean_ape_cap100 | 33.48615707 | 33.48615707 | 0 | EXACT |  |
| abs BASE p90_ape | 72.02848383 | 72.02848383 | 0 | EXACT |  |
| abs BASE rnri_exact point | 0.1098901099 | 0.1098901099 | 0 | EXACT |  |
| abs BASE rnri_exact lo | 0.06 | 0.06 | 0 | EXACT |  |
| abs BASE rnri_exact hi | 0.163049024 | 0.163049024 | 0 | EXACT |  |
| abs BASE rnri_price point | 0.1428571429 | 0.1428571429 | 0 | EXACT |  |
| abs BASE rnri_price lo | 0.08510638298 | 0.08510638298 | 0 | EXACT |  |
| abs BASE rnri_price hi | 0.2093023256 | 0.2093023256 | 0 | EXACT |  |
| abs BASE name_acc_found_exact point | 0.1098901099 | 0.1098901099 | 0 | EXACT |  |
| abs BASE name_acc_found_exact lo | 0.06 | 0.06 | 0 | EXACT |  |
| abs BASE name_acc_found_exact hi | 0.163049024 | 0.163049024 | 0 | EXACT |  |
| abs BASE name_acc_found_price point | 0.1428571429 | 0.1428571429 | 0 | EXACT |  |
| abs BASE name_acc_found_price lo | 0.08510638298 | 0.08510638298 | 0 | EXACT |  |
| abs BASE name_acc_found_price hi | 0.2093023256 | 0.2093023256 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape point | 15.93807044 | 15.93807044 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape lo | 8.473729929 | 8.473729929 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape hi | 25.15971006 | 25.15971006 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape point | 39.18520776 | 39.18520776 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape lo | 12.28116315 | 12.28116315 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape hi | 62.77027804 | 62.77027804 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed point | 12.28116315 | 12.28116315 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed lo | -58.96197797 | -58.96197797 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed hi | 62.77027804 | 62.77027804 | 0 | EXACT |  |
| abs BASE extras_per_scene | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| abs BASE missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs BASE crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs BASE extra_volume_share_mean | 0.02076142277 | 0.02076142277 | 0 | EXACT |  |
| abs BASE runtime_s_median | 94.55 | 94.55 | 0 | EXACT |  |
| abs CAP n_items | 91 | 91 | 0 | EXACT |  |
| abs CAP n_scenes | 22 | 22 | 0 | EXACT |  |
| abs CAP median_ape point | 24.07602135 | 24.07602135 | 0 | EXACT |  |
| abs CAP median_ape lo | 17.05511658 | 17.05511658 | 0 | EXACT |  |
| abs CAP median_ape hi | 37.2705109 | 37.2705109 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered point | 24.07602135 | 24.07602135 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered lo | 15.86163595 | 15.86163595 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered hi | 36.61262281 | 36.61262281 | 0 | EXACT |  |
| abs CAP median_signed_found point | 12.97285153 | 12.97285153 | 0 | EXACT |  |
| abs CAP median_signed_found lo | 1.083198799 | 1.083198799 | 0 | EXACT |  |
| abs CAP median_signed_found hi | 22.15677099 | 22.15677099 | 0 | EXACT |  |
| abs CAP median_signed_all point | 12.28176182 | 12.28176182 | 0 | EXACT |  |
| abs CAP median_signed_all lo | 0.9686476924 | 0.9686476924 | 0 | EXACT |  |
| abs CAP median_signed_all hi | 22.09503609 | 22.09503609 | 0 | EXACT |  |
| abs CAP missed_share_items | 0.01098901099 | 0.01098901099 | 3.99e-17 | EXACT |  |
| abs CAP share_ape_le_10 | 0.2087912088 | 0.2087912088 | 0 | EXACT |  |
| abs CAP mean_ape_cap100 | 33.62615754 | 33.62615754 | 0 | EXACT |  |
| abs CAP p90_ape | 91.68363808 | 91.68363808 | 0 | EXACT |  |
| abs CAP rnri_exact point | 0.0989010989 | 0.0989010989 | 0 | EXACT |  |
| abs CAP rnri_exact lo | 0.04444444444 | 0.04444444444 | 0 | EXACT |  |
| abs CAP rnri_exact hi | 0.1630434783 | 0.1630434783 | 0 | EXACT |  |
| abs CAP rnri_price point | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| abs CAP rnri_price lo | 0.09473684211 | 0.09473684211 | 0 | EXACT |  |
| abs CAP rnri_price hi | 0.2439095292 | 0.2439095292 | 0 | EXACT |  |
| abs CAP name_acc_found_exact point | 0.1 | 0.1 | 0 | EXACT |  |
| abs CAP name_acc_found_exact lo | 0.04494382022 | 0.04494382022 | 0 | EXACT |  |
| abs CAP name_acc_found_exact hi | 0.1647058824 | 0.1647058824 | 0 | EXACT |  |
| abs CAP name_acc_found_price point | 0.1666666667 | 0.1666666667 | 0 | EXACT |  |
| abs CAP name_acc_found_price lo | 0.09574468085 | 0.09574468085 | 0 | EXACT |  |
| abs CAP name_acc_found_price hi | 0.2446808511 | 0.2446808511 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape point | 10.45363313 | 10.45363313 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape lo | 7.224794032 | 7.224794032 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape hi | 21.15680543 | 21.15680543 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape point | 30.51924164 | 30.51924164 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape lo | 23.59704306 | 23.59704306 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape hi | 73.60345931 | 73.60345931 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed point | -23.59704306 | -23.59704306 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed lo | -39.35958345 | -39.35958345 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed hi | 73.60345931 | 73.60345931 | 0 | EXACT |  |
| abs CAP extras_per_scene | 0.9545454545 | 0.9545454545 | 0 | EXACT |  |
| abs CAP missed_share_scene_mean | 0.02272727273 | 0.02272727273 | 0 | EXACT |  |
| abs CAP crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs CAP extra_volume_share_mean | 0.06914680542 | 0.06914680542 | 0 | EXACT |  |
| abs CAP runtime_s_median | 91.3 | 91.3 | 0 | EXACT |  |
| abs FROZEN1 n_items | 91 | 91 | 0 | EXACT |  |
| abs FROZEN1 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs FROZEN1 median_ape point | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs FROZEN1 median_ape lo | 17.35288439 | 17.35288439 | 0 | EXACT |  |
| abs FROZEN1 median_ape hi | 36.61262281 | 36.61262281 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered point | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered lo | 17.34070947 | 17.34070947 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered hi | 36.34650391 | 36.34650391 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found point | 14.89204318 | 14.89204318 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found lo | 4.003443521 | 4.003443521 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found hi | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all point | 14.89204318 | 14.89204318 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all lo | 4.003443521 | 4.003443521 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all hi | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs FROZEN1 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 share_ape_le_10 | 0.2087912088 | 0.2087912088 | 0 | EXACT |  |
| abs FROZEN1 mean_ape_cap100 | 33.08065886 | 33.08065886 | 0 | EXACT |  |
| abs FROZEN1 p90_ape | 83.43517638 | 83.43517638 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact point | 0.2747252747 | 0.2747252747 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact lo | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact hi | 0.3614457831 | 0.3614457831 | 0 | EXACT |  |
| abs FROZEN1 rnri_price point | 0.3406593407 | 0.3406593407 | 0 | EXACT |  |
| abs FROZEN1 rnri_price lo | 0.2558139535 | 0.2558139535 | 0 | EXACT |  |
| abs FROZEN1 rnri_price hi | 0.4318181818 | 0.4318181818 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact point | 0.2747252747 | 0.2747252747 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact lo | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact hi | 0.3614457831 | 0.3614457831 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price point | 0.3406593407 | 0.3406593407 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price lo | 0.2558139535 | 0.2558139535 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price hi | 0.4318181818 | 0.4318181818 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape point | 11.53187902 | 11.53187902 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape lo | 6.173178608 | 6.173178608 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape hi | 24.62194145 | 24.62194145 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape point | 23.45425235 | 23.45425235 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape lo | 13.45536447 | 13.45536447 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape hi | 53.99876061 | 53.99876061 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed point | 13.45536447 | 13.45536447 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed lo | -23.45425235 | -23.45425235 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed hi | 53.99876061 | 53.99876061 | 0 | EXACT |  |
| abs FROZEN1 extras_per_scene | 0.5454545455 | 0.5454545455 | 0 | EXACT |  |
| abs FROZEN1 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 extra_volume_share_mean | 0.02174511408 | 0.02174511408 | 0 | EXACT |  |
| abs FROZEN1 runtime_s_median | 164.8 | 164.8 | 0 | EXACT |  |
| abs GTM_T0 n_items | 91 | 91 | 0 | EXACT |  |
| abs GTM_T0 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs GTM_T0 median_ape point | 28.07284713 | 28.07284713 | 0 | EXACT |  |
| abs GTM_T0 median_ape lo | 21.93890472 | 21.93890472 | 0 | EXACT |  |
| abs GTM_T0 median_ape hi | 36.45640017 | 36.45640017 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered point | 28.07284713 | 28.07284713 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered lo | 19.46751685 | 19.46751685 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered hi | 36.16453272 | 36.16453272 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found point | 26.62359065 | 26.62359065 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found lo | 17.86075188 | 17.86075188 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found hi | 36.07028198 | 36.07028198 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all point | 26.62359065 | 26.62359065 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all lo | 17.86075188 | 17.86075188 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all hi | 36.07028198 | 36.07028198 | 0 | EXACT |  |
| abs GTM_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 share_ape_le_10 | 0.2087912088 | 0.2087912088 | 0 | EXACT |  |
| abs GTM_T0 mean_ape_cap100 | 35.05994201 | 35.05994201 | 0 | EXACT |  |
| abs GTM_T0 p90_ape | 68.09082647 | 68.09082647 | 0 | EXACT |  |
| abs GTM_T0 rnri_exact point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 rnri_exact lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 rnri_price point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 rnri_price lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_exact point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_exact lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape point | 17.25256849 | 17.25256849 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape lo | 9.951059784 | 9.951059784 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape hi | 30.5640275 | 30.5640275 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape point | 10.04343075 | 10.04343075 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape lo | 3.57764196 | 3.57764196 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape hi | 65.18219168 | 65.18219168 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed point | 3.57764196 | 3.57764196 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed lo | -10.04343075 | -10.04343075 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed hi | 65.18219168 | 65.18219168 | 0 | EXACT |  |
| abs GTM_T0 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 runtime_s_median | 64.6 | 64.6 | 0 | EXACT |  |
| abs GTM_T2 n_items | 91 | 91 | 0 | EXACT |  |
| abs GTM_T2 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs GTM_T2 median_ape point | 26.91190311 | 26.91190311 | 0 | EXACT |  |
| abs GTM_T2 median_ape lo | 19.0638749 | 19.0638749 | 0 | EXACT |  |
| abs GTM_T2 median_ape hi | 34.02735804 | 34.02735804 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered point | 26.91190311 | 26.91190311 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered lo | 17.60558885 | 17.60558885 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered hi | 35.54525201 | 35.54525201 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found point | 24.66606171 | 24.66606171 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found lo | 17.60558885 | 17.60558885 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found hi | 32.36093756 | 32.36093756 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all point | 24.66606171 | 24.66606171 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all lo | 17.60558885 | 17.60558885 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all hi | 32.36093756 | 32.36093756 | 0 | EXACT |  |
| abs GTM_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 share_ape_le_10 | 0.2307692308 | 0.2307692308 | 0 | EXACT |  |
| abs GTM_T2 mean_ape_cap100 | 32.86408421 | 32.86408421 | 0 | EXACT |  |
| abs GTM_T2 p90_ape | 64.75592057 | 64.75592057 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_price point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_price lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape point | 15.00889955 | 15.00889955 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape lo | 9.637550322 | 9.637550322 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape hi | 26.88602951 | 26.88602951 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape point | 18.8144015 | 18.8144015 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape lo | 5.554817045 | 5.554817045 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape hi | 56.47870953 | 56.47870953 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed point | 5.911258551 | 5.911258551 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed lo | -18.8144015 | -18.8144015 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed hi | 56.47870953 | 56.47870953 | 0 | EXACT |  |
| abs GTM_T2 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 runtime_s_median | 81.25 | 81.25 | 0 | EXACT |  |
| abs NAM8 n_items | 91 | 91 | 0 | EXACT |  |
| abs NAM8 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs NAM8 median_ape point | 23.96052452 | 23.96052452 | 0 | EXACT |  |
| abs NAM8 median_ape lo | 17.34070947 | 17.34070947 | 0 | EXACT |  |
| abs NAM8 median_ape hi | 36.61262281 | 36.61262281 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered point | 23.96052452 | 23.96052452 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered lo | 17.02527921 | 17.02527921 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered hi | 36.34650391 | 36.34650391 | 0 | EXACT |  |
| abs NAM8 median_signed_found point | 14.53879281 | 14.53879281 | 0 | EXACT |  |
| abs NAM8 median_signed_found lo | 3.740568231 | 2.890228762 | 0.85 | DIFFERENT |  |
| abs NAM8 median_signed_found hi | 23.37954099 | 23.26032428 | 0.119 | DIFFERENT |  |
| abs NAM8 median_signed_all point | 13.64709453 | 13.64709453 | 0 | EXACT |  |
| abs NAM8 median_signed_all lo | 1.504268492 | 1.504268492 | 0 | EXACT |  |
| abs NAM8 median_signed_all hi | 22.64681274 | 22.64681274 | 0 | EXACT |  |
| abs NAM8 missed_share_items | 0.02197802198 | 0.02197802198 | 3.12e-17 | EXACT |  |
| abs NAM8 share_ape_le_10 | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| abs NAM8 mean_ape_cap100 | 33.60841204 | 33.60841204 | 0 | EXACT |  |
| abs NAM8 p90_ape | 91.68363808 | 91.68363808 | 0 | EXACT |  |
| abs NAM8 rnri_exact point | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| abs NAM8 rnri_exact lo | 0.09523809524 | 0.09523809524 | 0 | EXACT |  |
| abs NAM8 rnri_exact hi | 0.25 | 0.25 | 0 | EXACT |  |
| abs NAM8 rnri_price point | 0.2087912088 | 0.2087912088 | 0 | EXACT |  |
| abs NAM8 rnri_price lo | 0.1276595745 | 0.1276595745 | 0 | EXACT |  |
| abs NAM8 rnri_price hi | 0.3023255814 | 0.3023255814 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact point | 0.1685393258 | 0.1685393258 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact lo | 0.09677419355 | 0.09708737864 | 0.000313 | DIFFERENT |  |
| abs NAM8 name_acc_found_exact hi | 0.2555555556 | 0.253164557 | 0.00239 | DIFFERENT |  |
| abs NAM8 name_acc_found_price point | 0.2134831461 | 0.2134831461 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price lo | 0.1279007917 | 0.1313131313 | 0.00341 | DIFFERENT |  |
| abs NAM8 name_acc_found_price hi | 0.309284487 | 0.3076923077 | 0.00159 | DIFFERENT |  |
| abs NAM8 per_scan_volume_ape point | 8.96312772 | 8.96312772 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape lo | 6.173178608 | 6.173178608 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape hi | 24.62194145 | 24.62194145 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape point | 34.12813158 | 34.12813158 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape lo | 9.11837105 | 9.11837105 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape hi | 93.0180889 | 93.0180889 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed point | 9.11837105 | 9.11837105 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed lo | -34.12813158 | -34.12813158 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed hi | 93.0180889 | 93.0180889 | 0 | EXACT |  |
| abs NAM8 extras_per_scene | 0.7272727273 | 0.7272727273 | 0 | EXACT |  |
| abs NAM8 missed_share_scene_mean | 0.04545454545 | 0.04545454545 | 0 | EXACT |  |
| abs NAM8 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs NAM8 extra_volume_share_mean | 0.07115617413 | 0.07115617413 | 0 | EXACT |  |
| abs NAM8 runtime_s_median | 169.45 | 169.45 | 0 | EXACT |  |
| abs ORN_T0 n_items | 91 | 91 | 0 | EXACT |  |
| abs ORN_T0 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs ORN_T0 median_ape point | 27.93617397 | 27.93617397 | 0 | EXACT |  |
| abs ORN_T0 median_ape lo | 21.95981106 | 21.95981106 | 0 | EXACT |  |
| abs ORN_T0 median_ape hi | 35.90893189 | 35.90893189 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered point | 27.93617397 | 27.93617397 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered lo | 19.66128593 | 19.66128593 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered hi | 37.08391107 | 37.08391107 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found point | 24.99104984 | 24.99104984 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found lo | 13.19995354 | 13.19995354 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all point | 24.99104984 | 24.99104984 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all lo | 13.19995354 | 13.19995354 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs ORN_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 share_ape_le_10 | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| abs ORN_T0 mean_ape_cap100 | 33.61368426 | 33.61368426 | 0 | EXACT |  |
| abs ORN_T0 p90_ape | 71.55048585 | 71.55048585 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact point | 0.9340659341 | 0.9340659341 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact lo | 0.8541666667 | 0.8541666667 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 rnri_price point | 0.9340659341 | 0.9340659341 | 0 | EXACT |  |
| abs ORN_T0 rnri_price lo | 0.8541666667 | 0.8541666667 | 0 | EXACT |  |
| abs ORN_T0 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact point | 0.9340659341 | 0.9340659341 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact lo | 0.8541666667 | 0.8541666667 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price point | 0.9340659341 | 0.9340659341 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price lo | 0.8541666667 | 0.8541666667 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape point | 16.05689325 | 16.05689325 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape lo | 8.465843274 | 8.465843274 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape hi | 28.61880807 | 28.61880807 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape point | 11.26561112 | 11.26561112 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape lo | 0.9369566513 | 0.9369566513 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape hi | 64.06840485 | 64.06840485 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed point | 2.931880641 | 2.931880641 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed lo | -11.26561112 | -11.26561112 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed hi | 64.06840485 | 64.06840485 | 0 | EXACT |  |
| abs ORN_T0 extras_per_scene | 0.3636363636 | 0.3636363636 | 0 | EXACT |  |
| abs ORN_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 extra_volume_share_mean | 0.01141347069 | 0.01141347069 | 0 | EXACT |  |
| abs ORN_T0 runtime_s_median | 112.1 | 112.1 | 0 | EXACT |  |
| abs ORN_T2 n_items | 91 | 91 | 0 | EXACT |  |
| abs ORN_T2 n_scenes | 22 | 22 | 0 | EXACT |  |
| abs ORN_T2 median_ape point | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs ORN_T2 median_ape lo | 17.35288439 | 17.35288439 | 0 | EXACT |  |
| abs ORN_T2 median_ape hi | 36.61262281 | 36.61262281 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered point | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered lo | 17.34070947 | 17.34070947 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered hi | 36.34650391 | 36.34650391 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found point | 14.89204318 | 14.89204318 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found lo | 4.508132762 | 4.508132762 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found hi | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all point | 14.89204318 | 14.89204318 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all lo | 4.508132762 | 4.508132762 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all hi | 23.4987577 | 23.4987577 | 0 | EXACT |  |
| abs ORN_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 share_ape_le_10 | 0.2087912088 | 0.2087912088 | 0 | EXACT |  |
| abs ORN_T2 mean_ape_cap100 | 33.10518811 | 33.10518811 | 0 | EXACT |  |
| abs ORN_T2 p90_ape | 83.43517638 | 83.43517638 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact point | 0.9450549451 | 0.9450549451 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact lo | 0.8645833333 | 0.8645833333 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price point | 0.9450549451 | 0.9450549451 | 0 | EXACT |  |
| abs ORN_T2 rnri_price lo | 0.8645833333 | 0.8645833333 | 0 | EXACT |  |
| abs ORN_T2 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact point | 0.9450549451 | 0.9450549451 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact lo | 0.8645833333 | 0.8645833333 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price point | 0.9450549451 | 0.9450549451 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price lo | 0.8645833333 | 0.8645833333 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape point | 11.53187902 | 11.53187902 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape lo | 6.173178608 | 6.173178608 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape hi | 24.62194145 | 24.62194145 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape point | 14.39372327 | 14.39372327 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape lo | 0.8740682046 | 0.8740682046 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape hi | 53.31593854 | 53.31593854 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed point | 5.266712993 | 5.266712993 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed lo | -14.39372327 | -14.39372327 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed hi | 53.31593854 | 53.31593854 | 0 | EXACT |  |
| abs ORN_T2 extras_per_scene | 0.5454545455 | 0.5454545455 | 0 | EXACT |  |
| abs ORN_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 extra_volume_share_mean | 0.02196156721 | 0.02196156721 | 0 | EXACT |  |
| abs ORN_T2 runtime_s_median | 90 | 90 | 0 | EXACT |  |
| abs SEG n_items | 91 | 91 | 0 | EXACT |  |
| abs SEG n_scenes | 22 | 22 | 0 | EXACT |  |
| abs SEG median_ape point | 27.93617397 | 27.93617397 | 0 | EXACT |  |
| abs SEG median_ape lo | 21.95981106 | 21.95981106 | 0 | EXACT |  |
| abs SEG median_ape hi | 35.65248148 | 35.65248148 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered point | 27.93617397 | 27.93617397 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered lo | 19.66128593 | 19.66128593 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered hi | 37.08391107 | 37.08391107 | 0 | EXACT |  |
| abs SEG median_signed_found point | 24.99104984 | 24.99104984 | 0 | EXACT |  |
| abs SEG median_signed_found lo | 13.19995354 | 13.19995354 | 0 | EXACT |  |
| abs SEG median_signed_found hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs SEG median_signed_all point | 24.99104984 | 24.99104984 | 0 | EXACT |  |
| abs SEG median_signed_all lo | 13.19995354 | 13.19995354 | 0 | EXACT |  |
| abs SEG median_signed_all hi | 29.59696145 | 29.59696145 | 0 | EXACT |  |
| abs SEG missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs SEG share_ape_le_10 | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| abs SEG mean_ape_cap100 | 33.62122469 | 33.62122469 | 0 | EXACT |  |
| abs SEG p90_ape | 71.55048585 | 71.55048585 | 0 | EXACT |  |
| abs SEG rnri_exact point | 0.3076923077 | 0.3076923077 | 0 | EXACT |  |
| abs SEG rnri_exact lo | 0.2183908046 | 0.2183908046 | 0 | EXACT |  |
| abs SEG rnri_exact hi | 0.4074074074 | 0.4074074074 | 0 | EXACT |  |
| abs SEG rnri_price point | 0.3736263736 | 0.3736263736 | 0 | EXACT |  |
| abs SEG rnri_price lo | 0.278336197 | 0.278336197 | 0 | EXACT |  |
| abs SEG rnri_price hi | 0.4736842105 | 0.4736842105 | 0 | EXACT |  |
| abs SEG name_acc_found_exact point | 0.3076923077 | 0.3076923077 | 0 | EXACT |  |
| abs SEG name_acc_found_exact lo | 0.2183908046 | 0.2183908046 | 0 | EXACT |  |
| abs SEG name_acc_found_exact hi | 0.4074074074 | 0.4074074074 | 0 | EXACT |  |
| abs SEG name_acc_found_price point | 0.3736263736 | 0.3736263736 | 0 | EXACT |  |
| abs SEG name_acc_found_price lo | 0.278336197 | 0.278336197 | 0 | EXACT |  |
| abs SEG name_acc_found_price hi | 0.4736842105 | 0.4736842105 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape point | 16.05689325 | 16.05689325 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape lo | 8.465843274 | 8.465843274 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape hi | 28.65922528 | 28.65922528 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape point | 12.18900191 | 12.18900191 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape lo | 5.287679109 | 5.287679109 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape hi | 70.33002052 | 70.33002052 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed point | 12.18900191 | 12.18900191 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed lo | -5.287679109 | -5.287679109 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed hi | 70.33002052 | 70.33002052 | 0 | EXACT |  |
| abs SEG extras_per_scene | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| abs SEG missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs SEG crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs SEG extra_volume_share_mean | 0.01150671083 | 0.01150671083 | 0 | EXACT |  |
| abs SEG runtime_s_median | 214.15 | 214.15 | 0 | EXACT |  |
| C1 median_ape point | -3.753040665 | -3.753040665 | 0 | EXACT |  |
| C1 median_ape lo | -8.562533202 | -8.562533202 | 0 | EXACT |  |
| C1 median_ape hi | 9.234766099 | 9.234766099 | 0 | EXACT |  |
| C1 median_ape p | 0.5591440856 | 0.5591440856 | 0 | EXACT |  |
| C1 median_ape n | 91 | 91 | 0 | EXACT |  |
| C1 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 median_of_item_diffs | -3.58482155 | -3.58482155 | 0 | EXACT |  |
| C1 share_improved | 0.6703296703 | 0.6703296703 | 0 | EXACT |  |
| C1 share_worse | 0.3296703297 | 0.3296703297 | 0 | EXACT |  |
| C1 rnri_exact point | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| C1 rnri_exact lo | 0.08421052632 | 0.08421052632 | 0 | EXACT |  |
| C1 rnri_exact hi | 0.25 | 0.25 | 0 | EXACT |  |
| C1 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C1 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 rnri_price point | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| C1 rnri_price lo | 0.09302325581 | 0.09302325581 | 0 | EXACT |  |
| C1 rnri_price hi | 0.297029703 | 0.297029703 | 0 | EXACT |  |
| C1 rnri_price p | 0.001199880012 | 0.001199880012 | 0 | EXACT |  |
| C1 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C1 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 median_ape_family_clustered point | -3.753040665 | -3.753040665 | 0 | EXACT |  |
| C1 median_ape_family_clustered lo | -6.59212327 | -6.59212327 | 0 | EXACT |  |
| C1 median_ape_family_clustered hi | 3.866086655 | 3.866086655 | 0 | EXACT |  |
| C1 median_ape_family_clustered p | 0.4071592841 | 0.4071592841 | 0 | EXACT |  |
| C1 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C1 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered point | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered lo | 0.05376344086 | 0.05376344086 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered hi | 0.2803766811 | 0.2803766811 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered p | 0.004599540046 | 0.004599540046 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C1 rnri_price_family_clustered point | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| C1 rnri_price_family_clustered lo | 0.06741573034 | 0.06741573034 | 0 | EXACT |  |
| C1 rnri_price_family_clustered hi | 0.3209876543 | 0.3209876543 | 0 | EXACT |  |
| C1 rnri_price_family_clustered p | 0.004199580042 | 0.004199580042 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C1 median_signed_all point | -9.812707983 | -9.812707983 | 0 | EXACT |  |
| C1 median_signed_all lo | -14.17822725 | -14.17822725 | 0 | EXACT |  |
| C1 median_signed_all hi | -3.390170135 | -3.390170135 | 0 | EXACT |  |
| C1 median_signed_all p | 0.002199780022 | 0.002199780022 | 0 | EXACT |  |
| C1 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C1 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 per_scan_volume_ape point | -4.406191417 | -4.406191417 | 0 | EXACT |  |
| C1 per_scan_volume_ape lo | -9.960128538 | -9.960128538 | 0 | EXACT |  |
| C1 per_scan_volume_ape hi | 5.789698587 | 5.789698587 | 0 | EXACT |  |
| C1 per_scan_volume_ape p | 0.3437656234 | 0.3437656234 | 0 | EXACT |  |
| C1 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C1 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 per_plate_kcal_ape point | -15.73095541 | -15.73095541 | 0 | EXACT |  |
| C1 per_plate_kcal_ape lo | -46.31178546 | -46.31178546 | 0 | EXACT |  |
| C1 per_plate_kcal_ape hi | 41.4094673 | 41.4094673 | 0 | EXACT |  |
| C1 per_plate_kcal_ape p | 0.6281371863 | 0.6281371863 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C1 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C1 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C1 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 extras_per_scene point | -0.04545454545 | -0.04545454545 | 0 | EXACT |  |
| C1 extras_per_scene lo | -0.2272727273 | -0.2272727273 | 0 | EXACT |  |
| C1 extras_per_scene hi | 0.1363636364 | 0.1363636364 | 0 | EXACT |  |
| C1 extras_per_scene p | 0.8211178882 | 0.8211178882 | 0 | EXACT |  |
| C1 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C1 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C1 crash_share point | 0 | 0 | 0 | EXACT |  |
| C1 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C1 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C1 crash_share p | 1 | 1 | 0 | EXACT |  |
| C1 crash_share n | 22 | 22 | 0 | EXACT |  |
| C1 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 median_ape point | -3.175777008 | -3.175777008 | 0 | EXACT |  |
| C2 median_ape lo | -8.843141039 | -8.843141039 | 0 | EXACT |  |
| C2 median_ape hi | 9.88635064 | 9.88635064 | 0 | EXACT |  |
| C2 median_ape p | 0.5309469053 | 0.5309469053 | 0 | EXACT |  |
| C2 median_ape n | 91 | 91 | 0 | EXACT |  |
| C2 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 median_of_item_diffs | -3.58482155 | -3.58482155 | 0 | EXACT |  |
| C2 share_improved | 0.6703296703 | 0.6703296703 | 0 | EXACT |  |
| C2 share_worse | 0.3296703297 | 0.3296703297 | 0 | EXACT |  |
| C2 rnri_exact point | -0.01098901099 | -0.01098901099 | 0 | EXACT |  |
| C2 rnri_exact lo | -0.07291666667 | -0.07291666667 | 0 | EXACT |  |
| C2 rnri_exact hi | 0.05882352941 | 0.05882352941 | 0 | EXACT |  |
| C2 rnri_exact p | 0.8287171283 | 0.8287171283 | 0 | EXACT |  |
| C2 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C2 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 rnri_price point | 0.02197802198 | 0.02197802198 | 0 | EXACT |  |
| C2 rnri_price lo | -0.06060606061 | -0.06060606061 | 0 | EXACT |  |
| C2 rnri_price hi | 0.1111111111 | 0.1111111111 | 0 | EXACT |  |
| C2 rnri_price p | 0.7257274273 | 0.7257274273 | 0 | EXACT |  |
| C2 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C2 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 median_ape_family_clustered point | -3.175777008 | -3.175777008 | 0 | EXACT |  |
| C2 median_ape_family_clustered lo | -6.968140608 | -6.968140608 | 0 | EXACT |  |
| C2 median_ape_family_clustered hi | 5.960685225 | 5.960685225 | 0 | EXACT |  |
| C2 median_ape_family_clustered p | 0.4079592041 | 0.4079592041 | 0 | EXACT |  |
| C2 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C2 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered point | -0.01098901099 | -0.01098901099 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered lo | -0.09708737864 | -0.09708737864 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered hi | 0.0612244898 | 0.0612244898 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered p | 0.8807119288 | 0.8807119288 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C2 rnri_price_family_clustered point | 0.02197802198 | 0.02197802198 | 0 | EXACT |  |
| C2 rnri_price_family_clustered lo | -0.04819277108 | -0.04819277108 | 0 | EXACT |  |
| C2 rnri_price_family_clustered hi | 0.08163265306 | 0.08163265306 | 0 | EXACT |  |
| C2 rnri_price_family_clustered p | 0.6519348065 | 0.6519348065 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C2 median_signed_all point | -12.42298934 | -12.42298934 | 0 | EXACT |  |
| C2 median_signed_all lo | -18.04214658 | -18.04214658 | 0 | EXACT |  |
| C2 median_signed_all hi | -5.218464172 | -5.218464172 | 0 | EXACT |  |
| C2 median_signed_all p | 0.000399960004 | 0.000399960004 | 0 | EXACT |  |
| C2 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C2 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 per_scan_volume_ape point | -5.484437306 | -5.484437306 | 0 | EXACT |  |
| C2 per_scan_volume_ape lo | -10.81434995 | -10.81434995 | 0 | EXACT |  |
| C2 per_scan_volume_ape hi | 2.365817615 | 2.365817615 | 0 | EXACT |  |
| C2 per_scan_volume_ape p | 0.1191880812 | 0.1191880812 | 0 | EXACT |  |
| C2 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C2 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 per_plate_kcal_ape point | -8.665966116 | -8.665966116 | 0 | EXACT |  |
| C2 per_plate_kcal_ape lo | -32.50491652 | -32.50491652 | 0 | EXACT |  |
| C2 per_plate_kcal_ape hi | 61.014166 | 61.014166 | 0 | EXACT |  |
| C2 per_plate_kcal_ape p | 0.7611238876 | 0.7611238876 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C2 missed_share_scene_mean point | 0.02272727273 | 0.02272727273 | 0 | EXACT |  |
| C2 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean hi | 0.06818181818 | 0.06818181818 | 0 | EXACT |  |
| C2 missed_share_scene_mean p | 0.7289271073 | 0.7289271073 | 0 | EXACT |  |
| C2 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C2 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 extras_per_scene point | 0.3636363636 | 0.3636363636 | 0 | EXACT |  |
| C2 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C2 extras_per_scene hi | 0.7272727273 | 0.7272727273 | 0 | EXACT |  |
| C2 extras_per_scene p | 0.05479452055 | 0.05479452055 | 0 | EXACT |  |
| C2 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C2 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C2 crash_share point | 0 | 0 | 0 | EXACT |  |
| C2 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C2 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C2 crash_share p | 1 | 1 | 0 | EXACT |  |
| C2 crash_share n | 22 | 22 | 0 | EXACT |  |
| C2 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 median_ape point | 0.6843756111 | 0.6843756111 | 0 | EXACT |  |
| C3 median_ape lo | -0.4528930651 | -0.4528930651 | 0 | EXACT |  |
| C3 median_ape hi | 3.138519225 | 3.138519225 | 0 | EXACT |  |
| C3 median_ape p | 0.8781121888 | 0.8781121888 | 0 | EXACT |  |
| C3 median_ape n | 91 | 91 | 0 | EXACT |  |
| C3 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C3 share_improved | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| C3 share_worse | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| C3 rnri_exact point | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| C3 rnri_exact lo | 0.1099972527 | 0.1099972527 | 0 | EXACT |  |
| C3 rnri_exact hi | 0.2926829268 | 0.2926829268 | 0 | EXACT |  |
| C3 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C3 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 rnri_price point | 0.2307692308 | 0.2307692308 | 0 | EXACT |  |
| C3 rnri_price lo | 0.1204819277 | 0.1204819277 | 0 | EXACT |  |
| C3 rnri_price hi | 0.3333333333 | 0.3333333333 | 0 | EXACT |  |
| C3 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C3 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 median_ape_family_clustered point | 0.6843756111 | 0.6843756111 | 0 | EXACT |  |
| C3 median_ape_family_clustered lo | -0.5413371947 | -0.5413371947 | 0 | EXACT |  |
| C3 median_ape_family_clustered hi | 3.006972008 | 3.006972008 | 0 | EXACT |  |
| C3 median_ape_family_clustered p | 0.8491150885 | 0.8491150885 | 0 | EXACT |  |
| C3 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C3 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered point | 0.1978021978 | 0.1978021978 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered lo | 0.06060606061 | 0.06060606061 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered hi | 0.3555649718 | 0.3555649718 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered p | 0.003599640036 | 0.003599640036 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C3 rnri_price_family_clustered point | 0.2307692308 | 0.2307692308 | 0 | EXACT |  |
| C3 rnri_price_family_clustered lo | 0.08973880597 | 0.08973880597 | 0 | EXACT |  |
| C3 rnri_price_family_clustered hi | 0.367816092 | 0.367816092 | 0 | EXACT |  |
| C3 rnri_price_family_clustered p | 0.002199780022 | 0.002199780022 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C3 median_signed_all point | 0.2862986722 | 0.2862986722 | 0 | EXACT |  |
| C3 median_signed_all lo | -0.01163790279 | -0.01163790279 | 0 | EXACT |  |
| C3 median_signed_all hi | 4.201494046 | 4.201494046 | 0 | EXACT |  |
| C3 median_signed_all p | 0.6659334067 | 0.6659334067 | 0 | EXACT |  |
| C3 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C3 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 per_scan_volume_ape point | 0.1188228115 | 0.1188228115 | 0 | EXACT |  |
| C3 per_scan_volume_ape lo | -0.003943327529 | -0.003943327529 | 0 | EXACT |  |
| C3 per_scan_volume_ape hi | 4.245904058 | 4.245904058 | 0 | EXACT |  |
| C3 per_scan_volume_ape p | 0.596340366 | 0.596340366 | 0 | EXACT |  |
| C3 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C3 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 per_plate_kcal_ape point | -26.99620585 | -26.99620585 | 0 | EXACT |  |
| C3 per_plate_kcal_ape lo | -57.48259894 | -57.48259894 | 0 | EXACT |  |
| C3 per_plate_kcal_ape hi | 57.74072721 | 57.74072721 | 0 | EXACT |  |
| C3 per_plate_kcal_ape p | 0.6281371863 | 0.6281371863 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C3 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C3 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C3 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 extras_per_scene point | -0.1818181818 | -0.1818181818 | 0 | EXACT |  |
| C3 extras_per_scene lo | -0.3636363636 | -0.3636363636 | 0 | EXACT |  |
| C3 extras_per_scene hi | -0.04545454545 | -0.04545454545 | 0 | EXACT |  |
| C3 extras_per_scene p | 0.02439756024 | 0.02439756024 | 0 | EXACT |  |
| C3 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C3 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C3 crash_share point | 0 | 0 | 0 | EXACT |  |
| C3 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C3 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C3 crash_share p | 1 | 1 | 0 | EXACT |  |
| C3 crash_share n | 22 | 22 | 0 | EXACT |  |
| C3 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 median_ape point | -0.5772636567 | -0.5772636567 | 0 | EXACT |  |
| C4 median_ape lo | -4.046479534 | -4.046479534 | 0 | EXACT |  |
| C4 median_ape hi | 4.471621621 | 4.471621621 | 0 | EXACT |  |
| C4 median_ape p | 1 | 1 | 0 | EXACT |  |
| C4 median_ape n | 91 | 91 | 0 | EXACT |  |
| C4 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C4 share_improved | 0.2857142857 | 0.2857142857 | 0 | EXACT |  |
| C4 share_worse | 0.1648351648 | 0.1648351648 | 0 | EXACT |  |
| C4 rnri_exact point | 0.1758241758 | 0.1758241758 | 0 | EXACT |  |
| C4 rnri_exact lo | 0.075 | 0.075 | 0 | EXACT |  |
| C4 rnri_exact hi | 0.2771084337 | 0.2771084337 | 0 | EXACT |  |
| C4 rnri_exact p | 0.001399860014 | 0.001399860014 | 0 | EXACT |  |
| C4 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C4 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 rnri_price point | 0.1758241758 | 0.1758241758 | 0 | EXACT |  |
| C4 rnri_price lo | 0.06741573034 | 0.06741573034 | 0 | EXACT |  |
| C4 rnri_price hi | 0.2828282828 | 0.2828282828 | 0 | EXACT |  |
| C4 rnri_price p | 0.002399760024 | 0.002399760024 | 0 | EXACT |  |
| C4 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C4 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 median_ape_family_clustered point | -0.5772636567 | -0.5772636567 | 0 | EXACT |  |
| C4 median_ape_family_clustered lo | -3.713801366 | -3.713801366 | 0 | EXACT |  |
| C4 median_ape_family_clustered hi | 3.86469772 | 3.86469772 | 0 | EXACT |  |
| C4 median_ape_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C4 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C4 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered point | 0.1758241758 | 0.1758241758 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered lo | 0.05263157895 | 0.05263157895 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered hi | 0.3170731707 | 0.3170731707 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered p | 0.004199580042 | 0.004199580042 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C4 rnri_price_family_clustered point | 0.1758241758 | 0.1758241758 | 0 | EXACT |  |
| C4 rnri_price_family_clustered lo | 0.04651162791 | 0.04651162791 | 0 | EXACT |  |
| C4 rnri_price_family_clustered hi | 0.3181818182 | 0.3181818182 | 0 | EXACT |  |
| C4 rnri_price_family_clustered p | 0.005399460054 | 0.005399460054 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C4 median_signed_all point | 2.610281358 | 2.610281358 | 0 | EXACT |  |
| C4 median_signed_all lo | 0 | 0 | 0 | EXACT |  |
| C4 median_signed_all hi | 7.06185769 | 7.06185769 | 0 | EXACT |  |
| C4 median_signed_all p | 0.1143885611 | 0.1143885611 | 0 | EXACT |  |
| C4 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C4 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 per_scan_volume_ape point | 1.078245889 | 1.078245889 | 0 | EXACT |  |
| C4 per_scan_volume_ape lo | -3.120237966 | -3.120237966 | 0 | EXACT |  |
| C4 per_scan_volume_ape hi | 8.922982712 | 8.922982712 | 0 | EXACT |  |
| C4 per_scan_volume_ape p | 0.9135086491 | 0.9135086491 | 0 | EXACT |  |
| C4 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C4 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 per_plate_kcal_ape point | -7.064989297 | -7.064989297 | 0 | EXACT |  |
| C4 per_plate_kcal_ape lo | -19.60469869 | -19.60469869 | 0 | EXACT |  |
| C4 per_plate_kcal_ape hi | -3.85216638 | -3.85216638 | 0 | EXACT |  |
| C4 per_plate_kcal_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C4 missed_share_scene_mean point | -0.02272727273 | -0.02272727273 | 0 | EXACT |  |
| C4 missed_share_scene_mean lo | -0.06818181818 | -0.06818181818 | 0 | EXACT |  |
| C4 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean p | 0.7289271073 | 0.7289271073 | 0 | EXACT |  |
| C4 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C4 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 extras_per_scene point | -0.4090909091 | -0.4090909091 | 0 | EXACT |  |
| C4 extras_per_scene lo | -0.7727272727 | -0.7727272727 | 0 | EXACT |  |
| C4 extras_per_scene hi | -0.1363636364 | -0.1363636364 | 0 | EXACT |  |
| C4 extras_per_scene p | 0.00199980002 | 0.00199980002 | 0 | EXACT |  |
| C4 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C4 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C4 crash_share point | 0 | 0 | 0 | EXACT |  |
| C4 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C4 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C4 crash_share p | 1 | 1 | 0 | EXACT |  |
| C4 crash_share n | 22 | 22 | 0 | EXACT |  |
| C4 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 median_ape point | -4.437416276 | -4.437416276 | 0 | EXACT |  |
| C5 median_ape lo | -8.760193721 | -8.760193721 | 0 | EXACT |  |
| C5 median_ape hi | 8.591127159 | 8.591127159 | 0 | EXACT |  |
| C5 median_ape p | 0.4907509249 | 0.4907509249 | 0 | EXACT |  |
| C5 median_ape n | 91 | 91 | 0 | EXACT |  |
| C5 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 median_of_item_diffs | -3.58482155 | -3.58482155 | 0 | EXACT |  |
| C5 share_improved | 0.6813186813 | 0.6813186813 | 0 | EXACT |  |
| C5 share_worse | 0.3186813187 | 0.3186813187 | 0 | EXACT |  |
| C5 rnri_exact point | -0.03296703297 | -0.03296703297 | 0 | EXACT |  |
| C5 rnri_exact lo | -0.09 | -0.09 | 0 | EXACT |  |
| C5 rnri_exact hi | 0.02222222222 | 0.02222222222 | 0 | EXACT |  |
| C5 rnri_exact p | 0.3297670233 | 0.3297670233 | 0 | EXACT |  |
| C5 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C5 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 rnri_price point | -0.03296703297 | -0.03296703297 | 0 | EXACT |  |
| C5 rnri_price lo | -0.09 | -0.09 | 0 | EXACT |  |
| C5 rnri_price hi | 0.02222222222 | 0.02222222222 | 0 | EXACT |  |
| C5 rnri_price p | 0.3297670233 | 0.3297670233 | 0 | EXACT |  |
| C5 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C5 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 median_ape_family_clustered point | -4.437416276 | -4.437416276 | 0 | EXACT |  |
| C5 median_ape_family_clustered lo | -7.002095504 | -7.002095504 | 0 | EXACT |  |
| C5 median_ape_family_clustered hi | 3.35521393 | 3.35521393 | 0 | EXACT |  |
| C5 median_ape_family_clustered p | 0.3139686031 | 0.3139686031 | 0 | EXACT |  |
| C5 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C5 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered point | -0.03296703297 | -0.03296703297 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered lo | -0.118426628 | -0.118426628 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered hi | 0.03297619048 | 0.03297619048 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered p | 0.499550045 | 0.499550045 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C5 rnri_price_family_clustered point | -0.03296703297 | -0.03296703297 | 0 | EXACT |  |
| C5 rnri_price_family_clustered lo | -0.118426628 | -0.118426628 | 0 | EXACT |  |
| C5 rnri_price_family_clustered hi | 0.03297619048 | 0.03297619048 | 0 | EXACT |  |
| C5 rnri_price_family_clustered p | 0.499550045 | 0.499550045 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C5 median_signed_all point | -10.09900666 | -10.09900666 | 0 | EXACT |  |
| C5 median_signed_all lo | -15.1489802 | -15.1489802 | 0 | EXACT |  |
| C5 median_signed_all hi | -4.503119553 | -4.503119553 | 0 | EXACT |  |
| C5 median_signed_all p | 0.000599940006 | 0.000599940006 | 0 | EXACT |  |
| C5 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C5 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 per_scan_volume_ape point | -4.525014228 | -4.525014228 | 0 | EXACT |  |
| C5 per_scan_volume_ape lo | -10.45432255 | -10.45432255 | 0 | EXACT |  |
| C5 per_scan_volume_ape hi | 5.361662145 | 5.361662145 | 0 | EXACT |  |
| C5 per_scan_volume_ape p | 0.2745725427 | 0.2745725427 | 0 | EXACT |  |
| C5 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C5 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 per_plate_kcal_ape point | 11.26525043 | 11.26525043 | 0 | EXACT |  |
| C5 per_plate_kcal_ape lo | -16.33125991 | -16.33125991 | 0 | EXACT |  |
| C5 per_plate_kcal_ape hi | 17.36987725 | 17.36987725 | 0 | EXACT |  |
| C5 per_plate_kcal_ape p | 0.1101889811 | 0.1101889811 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C5 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C5 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C5 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 extras_per_scene point | 0.1363636364 | 0.1363636364 | 0 | EXACT |  |
| C5 extras_per_scene lo | -0.04545454545 | -0.04545454545 | 0 | EXACT |  |
| C5 extras_per_scene hi | 0.3181818182 | 0.3181818182 | 0 | EXACT |  |
| C5 extras_per_scene p | 0.2309769023 | 0.2309769023 | 0 | EXACT |  |
| C5 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C5 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C5 crash_share point | 0 | 0 | 0 | EXACT |  |
| C5 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C5 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C5 crash_share p | 1 | 1 | 0 | EXACT |  |
| C5 crash_share n | 22 | 22 | 0 | EXACT |  |
| C5 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 median_ape point | -1.160944022 | -1.160944022 | 0 | EXACT |  |
| C6 median_ape lo | -6.739790531 | -6.739790531 | 0 | EXACT |  |
| C6 median_ape hi | 2.050290995 | 2.050290995 | 0 | EXACT |  |
| C6 median_ape p | 0.3143685631 | 0.3143685631 | 0 | EXACT |  |
| C6 median_ape n | 91 | 91 | 0 | EXACT |  |
| C6 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 median_of_item_diffs | -3.233660326 | -3.233660326 | 0 | EXACT |  |
| C6 share_improved | 0.6373626374 | 0.6373626374 | 0 | EXACT |  |
| C6 share_worse | 0.3626373626 | 0.3626373626 | 0 | EXACT |  |
| C6 rnri_exact point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C6 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 rnri_price point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C6 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 median_ape_family_clustered point | -1.160944022 | -1.160944022 | 0 | EXACT |  |
| C6 median_ape_family_clustered lo | -6.258675473 | -6.258675473 | 0 | EXACT |  |
| C6 median_ape_family_clustered hi | 2.844012322 | 2.844012322 | 0 | EXACT |  |
| C6 median_ape_family_clustered p | 0.3353664634 | 0.3353664634 | 0 | EXACT |  |
| C6 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C6 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C6 rnri_price_family_clustered point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C6 median_signed_all point | -1.95752893 | -1.95752893 | 0 | EXACT |  |
| C6 median_signed_all lo | -7.025309673 | -7.025309673 | 0 | EXACT |  |
| C6 median_signed_all hi | 3.175864454 | 3.175864454 | 0 | EXACT |  |
| C6 median_signed_all p | 0.3785621438 | 0.3785621438 | 0 | EXACT |  |
| C6 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C6 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 per_scan_volume_ape point | -2.24366894 | -2.24366894 | 0 | EXACT |  |
| C6 per_scan_volume_ape lo | -7.694941521 | -7.694941521 | 0 | EXACT |  |
| C6 per_scan_volume_ape hi | 2.167965572 | 2.167965572 | 0 | EXACT |  |
| C6 per_scan_volume_ape p | 0.2319768023 | 0.2319768023 | 0 | EXACT |  |
| C6 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C6 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 per_plate_kcal_ape point | 8.770970749 | 8.770970749 | 0 | EXACT |  |
| C6 per_plate_kcal_ape lo | -9.023715661 | -9.023715661 | 0 | EXACT |  |
| C6 per_plate_kcal_ape hi | 9.892272275 | 9.892272275 | 0 | EXACT |  |
| C6 per_plate_kcal_ape p | 0.8609139086 | 0.8609139086 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C6 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C6 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C6 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C6 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C6 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C6 crash_share point | 0 | 0 | 0 | EXACT |  |
| C6 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C6 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C6 crash_share p | 1 | 1 | 0 | EXACT |  |
| C6 crash_share n | 22 | 22 | 0 | EXACT |  |
| C6 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 median_ape point | -0.4617668247 | -0.4617668247 | 0 | EXACT |  |
| C7 median_ape lo | -0.7247978419 | -0.7247978419 | 0 | EXACT |  |
| C7 median_ape hi | 0.9695927701 | 0.9695927701 | 0 | EXACT |  |
| C7 median_ape p | 1 | 1 | 0 | EXACT |  |
| C7 median_ape n | 91 | 91 | 0 | EXACT |  |
| C7 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C7 share_improved | 0.1318681319 | 0.1318681319 | 0 | EXACT |  |
| C7 share_worse | 0.1098901099 | 0.1098901099 | 0 | EXACT |  |
| C7 rnri_exact point | 0.1098901099 | 0.1098901099 | 0 | EXACT |  |
| C7 rnri_exact lo | 0.01265427215 | 0.01265427215 | 0 | EXACT |  |
| C7 rnri_exact hi | 0.1951289599 | 0.1951289599 | 0 | EXACT |  |
| C7 rnri_exact p | 0.03119688031 | 0.03119688031 | 0 | EXACT |  |
| C7 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C7 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 rnri_price point | 0.1318681319 | 0.1318681319 | 0 | EXACT |  |
| C7 rnri_price lo | 0.03191489362 | 0.03191489362 | 0 | EXACT |  |
| C7 rnri_price hi | 0.2258064516 | 0.2258064516 | 0 | EXACT |  |
| C7 rnri_price p | 0.0197980202 | 0.0197980202 | 0 | EXACT |  |
| C7 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C7 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 median_ape_family_clustered point | -0.4617668247 | -0.4617668247 | 0 | EXACT |  |
| C7 median_ape_family_clustered lo | -0.7247978419 | -0.7247978419 | 0 | EXACT |  |
| C7 median_ape_family_clustered hi | 0.8482129903 | 0.8482129903 | 0 | EXACT |  |
| C7 median_ape_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C7 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C7 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered point | 0.1098901099 | 0.1098901099 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered lo | 0.01086664329 | 0.01086664329 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered hi | 0.2222222222 | 0.2222222222 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered p | 0.03519648035 | 0.03519648035 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C7 rnri_price_family_clustered point | 0.1318681319 | 0.1318681319 | 0 | EXACT |  |
| C7 rnri_price_family_clustered lo | 0.02941176471 | 0.02941176471 | 0 | EXACT |  |
| C7 rnri_price_family_clustered hi | 0.2345679012 | 0.2345679012 | 0 | EXACT |  |
| C7 rnri_price_family_clustered p | 0.01139886011 | 0.01139886011 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C7 median_signed_all point | 1.244948656 | 1.244948656 | 0 | EXACT |  |
| C7 median_signed_all lo | -6.589426071e-06 | -6.589426071e-06 | 0 | EXACT |  |
| C7 median_signed_all hi | 7.072997314 | 7.072997314 | 0 | EXACT |  |
| C7 median_signed_all p | 0.4485551445 | 0.4485551445 | 0 | EXACT |  |
| C7 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C7 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 per_scan_volume_ape point | 2.568751303 | 2.568751303 | 0 | EXACT |  |
| C7 per_scan_volume_ape lo | -0.1121054075 | -0.1121054075 | 0 | EXACT |  |
| C7 per_scan_volume_ape hi | 9.658005611 | 9.658005611 | 0 | EXACT |  |
| C7 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C7 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C7 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 per_plate_kcal_ape point | -10.67387923 | -10.67387923 | 0 | EXACT |  |
| C7 per_plate_kcal_ape lo | -39.01932829 | -39.01932829 | 0 | EXACT |  |
| C7 per_plate_kcal_ape hi | 8.778166931 | 8.778166931 | 0 | EXACT |  |
| C7 per_plate_kcal_ape p | 0.4901509849 | 0.4901509849 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C7 missed_share_scene_mean point | -0.04545454545 | -0.04545454545 | 0 | EXACT |  |
| C7 missed_share_scene_mean lo | -0.1363636364 | -0.1363636364 | 0 | EXACT |  |
| C7 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean p | 0.7289271073 | 0.7289271073 | 0 | EXACT |  |
| C7 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C7 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 extras_per_scene point | -0.1818181818 | -0.1818181818 | 0 | EXACT |  |
| C7 extras_per_scene lo | -0.5 | -0.5 | 0 | EXACT |  |
| C7 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene p | 0.2505749425 | 0.2505749425 | 0 | EXACT |  |
| C7 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C7 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C7 crash_share point | 0 | 0 | 0 | EXACT |  |
| C7 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C7 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C7 crash_share p | 1 | 1 | 0 | EXACT |  |
| C7 crash_share n | 22 | 22 | 0 | EXACT |  |
| C7 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| C8 median_ape point | -1.261639268 | -1.261639268 | 0 | EXACT |  |
| C8 median_ape lo | -4.948656772 | -4.948656772 | 0 | EXACT |  |
| C8 median_ape hi | 4.404092018 | 4.404092018 | 0 | EXACT |  |
| C8 median_ape n | 91 | 91 | 0 | EXACT |  |
| C9 median_ape point | -3.29127384 | -3.29127384 | 0 | EXACT |  |
| C9 median_ape lo | -8.562533202 | -8.562533202 | 0 | EXACT |  |
| C9 median_ape hi | 8.883098025 | 8.883098025 | 0 | EXACT |  |
| C9 median_ape p | 0.5507449255 | 0.5507449255 | 0 | EXACT |  |
| C9 median_ape n | 91 | 91 | 0 | EXACT |  |
| C9 median_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 median_of_item_diffs | -3.58482155 | -3.58482155 | 0 | EXACT |  |
| C9 share_improved | 0.6703296703 | 0.6703296703 | 0 | EXACT |  |
| C9 share_worse | 0.3296703297 | 0.3296703297 | 0 | EXACT |  |
| C9 rnri_exact point | 0.05494505495 | 0.05494505495 | 0 | EXACT |  |
| C9 rnri_exact lo | -0.02247191011 | -0.02247191011 | 0 | EXACT |  |
| C9 rnri_exact hi | 0.1447368421 | 0.1447368421 | 0 | EXACT |  |
| C9 rnri_exact p | 0.2165783422 | 0.2165783422 | 0 | EXACT |  |
| C9 rnri_exact n | 91 | 91 | 0 | EXACT |  |
| C9 rnri_exact n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 rnri_price point | 0.06593406593 | 0.06593406593 | 0 | EXACT |  |
| C9 rnri_price lo | -0.0125 | -0.0125 | 0 | EXACT |  |
| C9 rnri_price hi | 0.1590909091 | 0.1590909091 | 0 | EXACT |  |
| C9 rnri_price p | 0.1601839816 | 0.1601839816 | 0 | EXACT |  |
| C9 rnri_price n | 91 | 91 | 0 | EXACT |  |
| C9 rnri_price n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 median_ape_family_clustered point | -3.29127384 | -3.29127384 | 0 | EXACT |  |
| C9 median_ape_family_clustered lo | -6.632794628 | -6.632794628 | 0 | EXACT |  |
| C9 median_ape_family_clustered hi | 3.794403243 | 3.794403243 | 0 | EXACT |  |
| C9 median_ape_family_clustered p | 0.395160484 | 0.395160484 | 0 | EXACT |  |
| C9 median_ape_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C9 median_ape_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered point | 0.05494505495 | 0.05494505495 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered lo | -0.03296703297 | -0.03296703297 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered hi | 0.1300108696 | 0.1300108696 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered p | 0.2521747825 | 0.2521747825 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C9 rnri_price_family_clustered point | 0.06593406593 | 0.06593406593 | 0 | EXACT |  |
| C9 rnri_price_family_clustered lo | -0.01449808184 | -0.01449808184 | 0 | EXACT |  |
| C9 rnri_price_family_clustered hi | 0.1339308726 | 0.1339308726 | 0 | EXACT |  |
| C9 rnri_price_family_clustered p | 0.1415858414 | 0.1415858414 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n | 91 | 91 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n_scenes | 25 | 25 | 0 | EXACT |  |
| C9 median_signed_all point | -11.05765664 | -11.05765664 | 0 | EXACT |  |
| C9 median_signed_all lo | -17.89429793 | -17.89429793 | 0 | EXACT |  |
| C9 median_signed_all hi | -4.53268265 | -4.53268265 | 0 | EXACT |  |
| C9 median_signed_all p | 0.000599940006 | 0.000599940006 | 0 | EXACT |  |
| C9 median_signed_all n | 91 | 91 | 0 | EXACT |  |
| C9 median_signed_all n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 per_scan_volume_ape point | -6.97494272 | -6.97494272 | 0 | EXACT |  |
| C9 per_scan_volume_ape lo | -10.70156255 | -10.70156255 | 0 | EXACT |  |
| C9 per_scan_volume_ape hi | 4.630147655 | 4.630147655 | 0 | EXACT |  |
| C9 per_scan_volume_ape p | 0.201579842 | 0.201579842 | 0 | EXACT |  |
| C9 per_scan_volume_ape n | 22 | 22 | 0 | EXACT |  |
| C9 per_scan_volume_ape n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 per_plate_kcal_ape point | -5.057076184 | -5.057076184 | 0 | EXACT |  |
| C9 per_plate_kcal_ape lo | -24.8338464 | -24.8338464 | 0 | EXACT |  |
| C9 per_plate_kcal_ape hi | 80.42879559 | 80.42879559 | 0 | EXACT |  |
| C9 per_plate_kcal_ape p | 0.6455354465 | 0.6455354465 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n | 5 | 5 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n_scenes | 5 | 5 | 0 | EXACT |  |
| C9 missed_share_scene_mean point | 0.04545454545 | 0.04545454545 | 0 | EXACT |  |
| C9 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean hi | 0.1363636364 | 0.1363636364 | 0 | EXACT |  |
| C9 missed_share_scene_mean p | 0.7289271073 | 0.7289271073 | 0 | EXACT |  |
| C9 missed_share_scene_mean n | 22 | 22 | 0 | EXACT |  |
| C9 missed_share_scene_mean n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 extras_per_scene point | 0.1363636364 | 0.1363636364 | 0 | EXACT |  |
| C9 extras_per_scene lo | -0.1818181818 | -0.1818181818 | 0 | EXACT |  |
| C9 extras_per_scene hi | 0.5 | 0.5 | 0 | EXACT |  |
| C9 extras_per_scene p | 0.5371462854 | 0.5371462854 | 0 | EXACT |  |
| C9 extras_per_scene n | 22 | 22 | 0 | EXACT |  |
| C9 extras_per_scene n_scenes | 22 | 22 | 0 | EXACT |  |
| C9 crash_share point | 0 | 0 | 0 | EXACT |  |
| C9 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C9 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C9 crash_share p | 1 | 1 | 0 | EXACT |  |
| C9 crash_share n | 22 | 22 | 0 | EXACT |  |
| C9 crash_share n_scenes | 22 | 22 | 0 | EXACT |  |
| H n_scenes | 22 | 22 | 0 | EXACT |  |
| H1 label | INCONCLUSIVE | INCONCLUSIVE |  | EXACT |  |
| H1 point | -3.753040665 | -3.753040665 | 0 | EXACT |  |
| H1 lo | -8.562533202 | -8.562533202 | 0 | EXACT |  |
| H1 hi | 9.234766099 | 9.234766099 | 0 | EXACT |  |
| H1 N_scenes | 22 | 22 | 0 | EXACT |  |
| H1 underpowered | True | True |  | EXACT |  |
| H2 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H2 point | -1.160944022 | -1.160944022 | 0 | EXACT |  |
| H2 lo | -6.739790531 | -6.739790531 | 0 | EXACT |  |
| H2 hi | 2.050290995 | 2.050290995 | 0 | EXACT |  |
| H2 p | 0.3143685631 | 0.3143685631 | 0 | EXACT |  |
| H2 p_holm | 0.6287371263 | 0.6287371263 | 0 | EXACT |  |
| H3a label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H3a point | 0.2307692308 | 0.2307692308 | 0 | EXACT |  |
| H3a lo | 0.1204819277 | 0.1204819277 | 0 | EXACT |  |
| H3a hi | 0.3333333333 | 0.3333333333 | 0 | EXACT |  |
| H3a p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H3a p_holm | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| H4 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H4 point | 0.1318681319 | 0.1318681319 | 0 | EXACT |  |
| H4 lo | 0.03191489362 | 0.03191489362 | 0 | EXACT |  |
| H4 hi | 0.2258064516 | 0.2258064516 | 0 | EXACT |  |
| H4 p | 0.0197980202 | 0.0197980202 | 0 | EXACT |  |
| H4 p_holm | 0.05939406059 | 0.05939406059 | 0 | EXACT |  |
| H5 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H5 point | -15.73095541 | -15.73095541 | 0 | EXACT |  |
| H5 lo | -46.31178546 | -46.31178546 | 0 | EXACT |  |
| H5 hi | 41.4094673 | 41.4094673 | 0 | EXACT |  |
| H5 p | 0.6281371863 | 0.6281371863 | 0 | EXACT |  |
| H5 p_holm | 0.6287371263 | 0.6287371263 | 0 | EXACT |  |
| H3b label | HARM POSSIBLE | HARM POSSIBLE |  | EXACT |  |
| H3b upper | 3.138519225 | 3.138519225 | 0 | EXACT |  |
| H1 family_clustered point | -3.753040665 | -3.753040665 | 0 | EXACT |  |
| H1 family_clustered lo | -6.59212327 | -6.59212327 | 0 | EXACT |  |
| H1 family_clustered hi | 3.866086655 | 3.866086655 | 0 | EXACT |  |
| H2 family_clustered point | -1.160944022 | -1.160944022 | 0 | EXACT |  |
| H2 family_clustered lo | -6.258675473 | -6.258675473 | 0 | EXACT |  |
| H2 family_clustered hi | 2.844012322 | 2.844012322 | 0 | EXACT |  |
| H2 family_clustered p | 0.3353664634 | 0.3353664634 | 0 | EXACT |  |
| H3a family_clustered point | 0.2307692308 | 0.2307692308 | 0 | EXACT |  |
| H3a family_clustered lo | 0.08973880597 | 0.08973880597 | 0 | EXACT |  |
| H3a family_clustered hi | 0.367816092 | 0.367816092 | 0 | EXACT |  |
| H3a family_clustered p | 0.002199780022 | 0.002199780022 | 0 | EXACT |  |
| H4 family_clustered point | 0.1318681319 | 0.1318681319 | 0 | EXACT |  |
| H4 family_clustered lo | 0.02941176471 | 0.02941176471 | 0 | EXACT |  |
| H4 family_clustered hi | 0.2345679012 | 0.2345679012 | 0 | EXACT |  |
| H4 family_clustered p | 0.01139886011 | 0.01139886011 | 0 | EXACT |  |
| H3b upper_family_clustered | 3.006972008 | 3.006972008 | 0 | EXACT |  |
| harm FROZEN1 flags | [] | [] |  | EXACT | official flags list against blind flag strings |
| harm FROZEN1 criterion 1 | False | False |  | EXACT |  |
| harm FROZEN1 criterion 2 | False | False |  | EXACT |  |
| harm FROZEN1 criterion 3 | False | False |  | EXACT |  |
| harm FROZEN1 criterion 4 | False | False |  | EXACT |  |
| harm FROZEN1 criterion 5 | False | False |  | EXACT |  |
| harm FROZEN1 criterion 6 | False | False |  | EXACT |  |
| harm CAP flags | [] | [] |  | EXACT | official flags list against blind flag strings |
| harm CAP criterion 1 | False | False |  | EXACT |  |
| harm CAP criterion 2 | False | False |  | EXACT |  |
| harm CAP criterion 3 | False | False |  | EXACT |  |
| harm CAP criterion 4 | False | False |  | EXACT |  |
| harm CAP criterion 5 | False | False |  | EXACT |  |
| harm CAP criterion 6 | False | False |  | EXACT |  |
| harm SEG flags | [] | [] |  | EXACT | official flags list against blind flag strings |
| harm SEG criterion 1 | False | False |  | EXACT |  |
| harm SEG criterion 2 | False | False |  | EXACT |  |
| harm SEG criterion 3 | False | False |  | EXACT |  |
| harm SEG criterion 4 | False | False |  | EXACT |  |
| harm SEG criterion 5 | False | False |  | EXACT |  |
| harm SEG criterion 6 | False | False |  | EXACT |  |
| ships | BASE | BASE |  | EXACT |  |
| sens S3_fresh_families BASE point | 28.5607252 | 28.5607252 | 0 | EXACT |  |
| sens S3_fresh_families BASE lo | 21.95981106 | 21.95981106 | 0 | EXACT |  |
| sens S3_fresh_families BASE hi | 37.0945878 | 37.0945878 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 point | 28.35698516 | 28.35698516 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 lo | 18.38568456 | 18.38568456 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 hi | 41.12386935 | 41.12386935 | 0 | EXACT |  |
| sens S3_fresh_families paired point | -0.2037400445 | -0.2037400445 | 0 | EXACT |  |
| sens S3_fresh_families paired lo | -8.515803269 | -8.515803269 | 0 | EXACT |  |
| sens S3_fresh_families paired hi | 12.18974322 | 12.18974322 | 0 | EXACT |  |
| sens S3_fresh_families paired p | 0.6947305269 | 0.6947305269 | 0 | EXACT |  |
| sens S3_fresh_families paired n | 76 | 76 | 0 | EXACT |  |
| sens S3_fresh_families paired n_scenes | 22 | 22 | 0 | EXACT |  |
| sens S3_fresh_families n_items | 76 | 76 | 0 | EXACT |  |
| sens S3_seen_families BASE point | 21.34530104 | 21.34530104 | 0 | EXACT |  |
| sens S3_seen_families BASE lo | 10.82656901 | 10.82656901 | 0 | EXACT |  |
| sens S3_seen_families BASE hi | 27.93617397 | 27.93617397 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 point | 17.47785708 | 17.47785708 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 lo | 7.655999935 | 7.655999935 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 hi | 25.56930116 | 25.56930116 | 0 | EXACT |  |
| sens S3_seen_families paired point | -3.867443962 | -3.867443962 | 0 | EXACT |  |
| sens S3_seen_families paired lo | -13.41305805 | -13.41305805 | 0 | EXACT |  |
| sens S3_seen_families paired hi | 5.398858353 | 5.398858353 | 0 | EXACT |  |
| sens S3_seen_families paired p | 0.4471552845 | 0.4471552845 | 0 | EXACT |  |
| sens S3_seen_families paired n | 15 | 15 | 0 | EXACT |  |
| sens S3_seen_families paired n_scenes | 10 | 10 | 0 | EXACT |  |
| sens S3_seen_families n_items | 15 | 15 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE point | 26.04533042 | 26.04533042 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE lo | 21.66468944 | 21.66468944 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE hi | 30.3427522 | 30.3427522 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 point | 23.37954099 | 23.37954099 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 lo | 18.2173489 | 18.2173489 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 hi | 42.60590442 | 42.60590442 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired point | -2.665789431 | -2.665789431 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired lo | -7.938488274 | -7.938488274 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired hi | 18.64444967 | 18.64444967 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired p | 0.6473352665 | 0.6473352665 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n | 66 | 66 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n_scenes | 17 | 17 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh n_items | 66 | 66 | 0 | EXACT |  |
| sens S5_convex BASE point | 10.82656901 | 10.82656901 | 0 | EXACT |  |
| sens S5_convex BASE lo | 7.209551944 | 7.209551944 | 0 | EXACT |  |
| sens S5_convex BASE hi | 18.01674241 | 18.01674241 | 0 | EXACT |  |
| sens S5_convex FROZEN1 point | 9.066361641 | 9.066361641 | 0 | EXACT |  |
| sens S5_convex FROZEN1 lo | 4.901675275 | 4.901675275 | 0 | EXACT |  |
| sens S5_convex FROZEN1 hi | 17.34070947 | 17.34070947 | 0 | EXACT |  |
| sens S5_convex paired point | -1.760207368 | -1.760207368 | 0 | EXACT |  |
| sens S5_convex paired lo | -4.959916728 | -4.959916728 | 0 | EXACT |  |
| sens S5_convex paired hi | 5.883279934 | 5.883279934 | 0 | EXACT |  |
| sens S5_convex paired p | 0.9053094691 | 0.9053094691 | 0 | EXACT |  |
| sens S5_convex paired n | 19 | 19 | 0 | EXACT |  |
| sens S5_convex paired n_scenes | 14 | 14 | 0 | EXACT |  |
| sens S5_convex n_items | 19 | 19 | 0 | EXACT |  |
| sens S5_concave BASE point | 30.51119402 | 30.51119402 | 0 | EXACT |  |
| sens S5_concave BASE lo | 27.25179836 | 27.25179836 | 0 | EXACT |  |
| sens S5_concave BASE hi | 42.22357333 | 42.22357333 | 0 | EXACT |  |
| sens S5_concave FROZEN1 point | 29.85675729 | 29.85675729 | 0 | EXACT |  |
| sens S5_concave FROZEN1 lo | 22.0332946 | 22.0332946 | 0 | EXACT |  |
| sens S5_concave FROZEN1 hi | 43.57718526 | 43.57718526 | 0 | EXACT |  |
| sens S5_concave paired point | -0.6544367296 | -0.6544367296 | 0 | EXACT |  |
| sens S5_concave paired lo | -11.27099496 | -11.27099496 | 0 | EXACT |  |
| sens S5_concave paired hi | 12.42033523 | 12.42033523 | 0 | EXACT |  |
| sens S5_concave paired p | 0.6647335266 | 0.6647335266 | 0 | EXACT |  |
| sens S5_concave paired n | 72 | 72 | 0 | EXACT |  |
| sens S5_concave paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S5_concave n_items | 72 | 72 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE point | 28.00049574 | 28.00049574 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE lo | 15.10195659 | 15.10195659 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE hi | 42.2818384 | 42.2818384 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 point | 30.98580844 | 30.98580844 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 lo | 14.44004956 | 14.44004956 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 hi | 54.57552112 | 54.57552112 | 0 | EXACT |  |
| sens S6_recipe_v1 paired point | 2.985312699 | 2.985312699 | 0 | EXACT |  |
| sens S6_recipe_v1 paired lo | -11.75770945 | -11.75770945 | 0 | EXACT |  |
| sens S6_recipe_v1 paired hi | 29.87076995 | 29.87076995 | 0 | EXACT |  |
| sens S6_recipe_v1 paired p | 0.7567243276 | 0.7567243276 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n | 49 | 49 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n_scenes | 12 | 12 | 0 | EXACT |  |
| sens S6_recipe_v1 n_items | 49 | 49 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE point | 26.50033891 | 26.50033891 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE lo | 17.33849403 | 17.33849403 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE hi | 28.79486802 | 28.79486802 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 point | 18.48160678 | 18.48160678 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 lo | 15.09706186 | 15.09706186 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 hi | 22.22872431 | 22.22872431 | 0 | EXACT |  |
| sens S6_recipe_v2 paired point | -8.018732135 | -8.018732135 | 0 | EXACT |  |
| sens S6_recipe_v2 paired lo | -11.22632503 | -11.22632503 | 0 | EXACT |  |
| sens S6_recipe_v2 paired hi | -0.3005890649 | -0.3005890649 | 0 | EXACT |  |
| sens S6_recipe_v2 paired p | 0.03699630037 | 0.03699630037 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n | 42 | 42 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n_scenes | 10 | 10 | 0 | EXACT |  |
| sens S6_recipe_v2 n_items | 42 | 42 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE point | 26.04533042 | 26.04533042 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE lo | 19.67295508 | 19.67295508 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE hi | 30.3427522 | 30.3427522 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 point | 23.01714207 | 23.01714207 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 lo | 17.34070947 | 17.34070947 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 hi | 37.43698301 | 37.43698301 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired point | -3.028188351 | -3.028188351 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired lo | -8.562533202 | -8.562533202 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired hi | 11.00965805 | 11.00965805 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired p | 0.5651434857 | 0.5651434857 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n | 86 | 86 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix n_items | 86 | 86 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE point | 42.16530826 | 42.16530826 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE lo | 42.16530826 | 42.16530826 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE hi | 42.16530826 | 42.16530826 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 point | 30.20749131 | 30.20749131 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 lo | 30.20749131 | 30.20749131 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 hi | 30.20749131 | 30.20749131 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired point | -11.95781695 | -11.95781695 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired lo | -11.95781695 | -11.95781695 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired hi | -11.95781695 | -11.95781695 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n | 5 | 5 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n_scenes | 1 | 1 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld n_items | 5 | 5 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE point | 24.8479005 | 24.8479005 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE lo | 15.10195659 | 15.10195659 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE hi | 37.08391107 | 37.08391107 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 point | 25.97306438 | 25.97306438 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 lo | 15.86163595 | 15.86163595 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 hi | 41.89312498 | 41.89312498 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired point | 1.125163883 | 1.125163883 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired lo | -7.105334944 | -7.105334944 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired hi | 18.63776211 | 18.63776211 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired p | 0.9771022898 | 0.9771022898 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n | 72 | 72 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n_scenes | 18 | 18 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes n_items | 72 | 72 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE point | 28.93680873 | 28.93680873 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE lo | 28.46852308 | 28.46852308 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE hi | 38.12073035 | 38.12073035 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 point | 22.77395985 | 22.77395985 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 lo | 19.37364077 | 19.37364077 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 hi | 33.06981062 | 33.06981062 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired point | -6.162848872 | -6.162848872 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired lo | -10.07624097 | -10.07624097 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired hi | 4.601287542 | 4.601287542 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired p | 0.07519248075 | 0.07519248075 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n | 19 | 19 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n_scenes | 4 | 4 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes n_items | 19 | 19 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE point | 51.72956069 | 51.72956069 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE lo | 39.13418001 | 39.13418001 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE hi | 62.77027804 | 62.77027804 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 point | 25.29801537 | 25.29801537 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 lo | 18.11595467 | 18.11595467 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 hi | 40.19458887 | 40.19458887 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired point | -26.43154532 | -26.43154532 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired lo | -40.44674863 | -40.44674863 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired hi | -9.024747711 | -9.024747711 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired p | 0.008399160084 | 0.008399160084 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n | 21 | 21 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes n_scenes | 21 | 21 | 0 | EXACT |  |

## Official quantities not computed (or not matched) by the blind scorer

none

## Blind quantities the official summary lacks

179 blind records have no counterpart in the official summary; by section and statistic (number of records):

| section | statistic | records |
|---|---|---|
| 2.2 / 3.5 C1 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C1 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C1 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C1 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C2 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C2 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C2 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C2 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C3 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C3 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C3 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C3 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C4 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C4 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C4 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C4 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C5 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C5 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C5 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C5 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C6 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C6 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C6 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C6 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C7 | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C7 | missed_share_items_delta | 1 |
| 2.2 / 3.5 C7 | signed_found_median_delta | 1 |
| 2.2 / 3.5 C7 | signed_found_median_delta_ownset | 1 |
| 2.2 / 3.5 C8 | kcal_scan_ape_median_interaction | 1 |
| 2.2 / 3.5 C8 | rnri_exact_interaction | 1 |
| 2.2 / 3.5 C8 | rnri_price_interaction | 1 |
| 2.2 / 3.5 C8 | scan_vol_ape_median_interaction | 1 |
| 2.2 / 3.5 C9 (not registered) | kcal_scan_sgn_median_delta | 1 |
| 2.2 / 3.5 C9 (not registered) | missed_share_items_delta | 1 |
| 2.2 / 3.5 C9 (not registered) | signed_found_median_delta | 1 |
| 3.2 M7 / 3.6 | scan_vol_ape_mean | 9 |
| 3.4 (secondary) | kcal_item_ape_mean | 9 |
| 3.4 (secondary) | kcal_item_ape_median | 9 |
| 3.4 M10 / 3.6 | kcal_scan_ape_mean | 9 |
| 3.5 C1 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C1 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C1 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C1 | share_items_tied | 1 |
| 3.5 C2 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C2 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C2 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C2 | share_items_tied | 1 |
| 3.5 C3 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C3 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C3 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C3 | share_items_tied | 1 |
| 3.5 C4 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C4 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C4 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C4 | share_items_tied | 1 |
| 3.5 C5 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C5 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C5 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C5 | share_items_tied | 1 |
| 3.5 C6 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C6 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C6 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C6 | share_items_tied | 1 |
| 3.5 C7 | kcal_scan_ape_paired_diff_median | 1 |
| 3.5 C7 | kcal_scan_share_scenes_improved | 1 |
| 3.5 C7 | kcal_scan_share_scenes_worse | 1 |
| 3.5 C7 | share_items_tied | 1 |
| 3.6 | n_found_items | 9 |
| 3.6 | n_missed_items | 9 |
| 3.6 | runtime_mean_s | 9 |
| 4 / 7 | ci_half_width | 1 |
| 4 / 7 | estimate_exact_level | 2 |
| 4 / 7 | estimate_median_ape_diff__family_clustered | 1 |
| 4 / 7 | label__family_clustered | 1 |
| 5 S3 | n_scenes | 3 |
| 5 S7 | N_scenes_kcal_ok | 1 |
| 5 S7 | kcal_scan_ape_mean | 2 |
| 5 S7 | kcal_scan_ape_mean_delta | 1 |
| 5 S7 | kcal_scan_sgn_median | 2 |
| 5 S7 | kcal_scan_sgn_median_delta | 1 |
| 6.4 | N_scenes_kcal_population | 1 |
| 6.4 | UNDERPOWERED | 1 |
| 7.3 | harm_flag_count | 3 |
| 7.3 | harmful | 3 |
| 7.4 | admitted_by_component_rule | 2 |
| 7.4 | ships | 1 |
| 8.4 | cells_absent_from_rows | 9 |
| 8.4 | infra_rerun_ok_cells | 9 |
| 8.4 / 3.6 | crash_share | 9 |

