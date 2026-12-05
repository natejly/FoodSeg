# compare: official VAL summary against the blind recomputation

Official: `results/par_blindscore/val/official_summary.json`; blind: `results/par_blindscore/val/blind.json` (frozen scorer, seed 0, B = 10000); interval ends and p-values are judged MC against the spread of the blind value over 21 seeds (0 and 1..20).

**Counts: EXACT 1214, MC 0, DIFFERENT 0** over 1214 compared numbers, labels and flags (1185 numbers, 29 labels / flags / booleans).

Largest absolute difference among the EXACT numbers: 0 (EXACT means <= 1e-9 max(1, |official|)).
Coverage: the official summary has 1214 leaves (numbers, labels, flags; `B`, `arms` and the prose list `mismatches` left out); 1214 are compared, 0 are listed below as not computed; 1214 - 1214 - 0 = 0 (0: no leaf is dropped silently).
Scale of the bootstrap noise, from the blind run itself: over 774 interval ends the spread (max - min) across 21 seeds has median 0.0157 and maximum 3.05; agreement of the official interval ends to <= 1e-9 therefore means the same resamples, not a coincidence.

## Every compared quantity (official | blind | absolute difference | verdict)

| quantity | official | blind | abs diff | verdict | note |
|---|---|---|---|---|---|
| abs BASE n_items | 381 | 381 | 0 | EXACT |  |
| abs BASE n_scenes | 95 | 95 | 0 | EXACT |  |
| abs BASE median_ape point | 10.90946164 | 10.90946164 | 0 | EXACT |  |
| abs BASE median_ape lo | 9.901094301 | 9.901094301 | 0 | EXACT |  |
| abs BASE median_ape hi | 12.76668379 | 12.76668379 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered point | 10.90946164 | 10.90946164 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered lo | 9.193480147 | 9.193480147 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered hi | 15.37107904 | 15.37107904 | 0 | EXACT |  |
| abs BASE median_signed_found point | 5.113107762 | 5.113107762 | 0 | EXACT |  |
| abs BASE median_signed_found lo | 2.154395288 | 2.154395288 | 0 | EXACT |  |
| abs BASE median_signed_found hi | 8.45079358 | 8.45079358 | 0 | EXACT |  |
| abs BASE median_signed_all point | 5.113107762 | 5.113107762 | 0 | EXACT |  |
| abs BASE median_signed_all lo | 2.154395288 | 2.154395288 | 0 | EXACT |  |
| abs BASE median_signed_all hi | 8.45079358 | 8.45079358 | 0 | EXACT |  |
| abs BASE missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs BASE share_ape_le_10 | 0.4461942257 | 0.4461942257 | 0 | EXACT |  |
| abs BASE mean_ape_cap100 | 15.44161079 | 15.44161079 | 0 | EXACT |  |
| abs BASE p90_ape | 36.77608034 | 36.77608034 | 0 | EXACT |  |
| abs BASE rnri_exact point | 0.2125984252 | 0.2125984252 | 0 | EXACT |  |
| abs BASE rnri_exact lo | 0.1644553397 | 0.1644553397 | 0 | EXACT |  |
| abs BASE rnri_exact hi | 0.2640025641 | 0.2640025641 | 0 | EXACT |  |
| abs BASE rnri_price point | 0.3333333333 | 0.3333333333 | 0 | EXACT |  |
| abs BASE rnri_price lo | 0.2755905512 | 0.2755905512 | 0 | EXACT |  |
| abs BASE rnri_price hi | 0.3922102897 | 0.3922102897 | 0 | EXACT |  |
| abs BASE name_acc_found_exact point | 0.2125984252 | 0.2125984252 | 0 | EXACT |  |
| abs BASE name_acc_found_exact lo | 0.1644553397 | 0.1644553397 | 0 | EXACT |  |
| abs BASE name_acc_found_exact hi | 0.2640025641 | 0.2640025641 | 0 | EXACT |  |
| abs BASE name_acc_found_price point | 0.3333333333 | 0.3333333333 | 0 | EXACT |  |
| abs BASE name_acc_found_price lo | 0.2755905512 | 0.2755905512 | 0 | EXACT |  |
| abs BASE name_acc_found_price hi | 0.3922102897 | 0.3922102897 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape point | 8.50558366 | 8.50558366 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape lo | 6.615138063 | 6.615138063 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape hi | 10.22406684 | 10.22406684 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape point | 53.01504726 | 53.01504726 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape lo | 43.97861834 | 43.97861834 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape hi | 56.20696741 | 56.20696741 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed point | -50.50105414 | -50.50105414 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed lo | -55.79964067 | -55.79964067 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed hi | -39.08666389 | -39.08666389 | 0 | EXACT |  |
| abs BASE extras_per_scene | 0.2421052632 | 0.2421052632 | 0 | EXACT |  |
| abs BASE missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs BASE crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs BASE extra_volume_share_mean | 0.02238256818 | 0.02238256818 | 0 | EXACT |  |
| abs BASE runtime_s_median | 97.6 | 97.6 | 0 | EXACT |  |
| abs CAP n_items | 381 | 381 | 0 | EXACT |  |
| abs CAP n_scenes | 95 | 95 | 0 | EXACT |  |
| abs CAP median_ape point | 10.22903536 | 10.22903536 | 0 | EXACT |  |
| abs CAP median_ape lo | 9.160434369 | 9.160434369 | 0 | EXACT |  |
| abs CAP median_ape hi | 11.47172608 | 11.47172608 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered point | 10.22903536 | 10.22903536 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered lo | 8.42470066 | 8.42470066 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered hi | 13.020457 | 13.020457 | 0 | EXACT |  |
| abs CAP median_signed_found point | 0.2627073645 | 0.2627073645 | 0 | EXACT |  |
| abs CAP median_signed_found lo | -2.860876822 | -2.860876822 | 0 | EXACT |  |
| abs CAP median_signed_found hi | 1.878663893 | 1.878663893 | 0 | EXACT |  |
| abs CAP median_signed_all point | 0.2627073645 | 0.2627073645 | 0 | EXACT |  |
| abs CAP median_signed_all lo | -2.860876822 | -2.860876822 | 0 | EXACT |  |
| abs CAP median_signed_all hi | 1.878663893 | 1.878663893 | 0 | EXACT |  |
| abs CAP missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs CAP share_ape_le_10 | 0.4908136483 | 0.4908136483 | 0 | EXACT |  |
| abs CAP mean_ape_cap100 | 14.24352961 | 14.24352961 | 0 | EXACT |  |
| abs CAP p90_ape | 33.88180789 | 33.88180789 | 0 | EXACT |  |
| abs CAP rnri_exact point | 0.2230971129 | 0.2230971129 | 0 | EXACT |  |
| abs CAP rnri_exact lo | 0.1755319149 | 0.1755319149 | 0 | EXACT |  |
| abs CAP rnri_exact hi | 0.2724935733 | 0.2724935733 | 0 | EXACT |  |
| abs CAP rnri_price point | 0.343832021 | 0.343832021 | 0 | EXACT |  |
| abs CAP rnri_price lo | 0.2928759894 | 0.2928759894 | 0 | EXACT |  |
| abs CAP rnri_price hi | 0.3956654059 | 0.3956654059 | 0 | EXACT |  |
| abs CAP name_acc_found_exact point | 0.2230971129 | 0.2230971129 | 0 | EXACT |  |
| abs CAP name_acc_found_exact lo | 0.1755319149 | 0.1755319149 | 0 | EXACT |  |
| abs CAP name_acc_found_exact hi | 0.2724935733 | 0.2724935733 | 0 | EXACT |  |
| abs CAP name_acc_found_price point | 0.343832021 | 0.343832021 | 0 | EXACT |  |
| abs CAP name_acc_found_price lo | 0.2928759894 | 0.2928759894 | 0 | EXACT |  |
| abs CAP name_acc_found_price hi | 0.3956654059 | 0.3956654059 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape point | 6.503480842 | 6.503480842 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape lo | 4.709182116 | 4.709182116 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape hi | 7.787178221 | 7.787178221 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape point | 52.48518545 | 52.48518545 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape lo | 47.67702087 | 47.67702087 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape hi | 63.2890575 | 63.2890575 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed point | -49.37184371 | -49.37184371 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed lo | -56.16133582 | -56.16133582 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed hi | -36.82007171 | -36.82007171 | 0 | EXACT |  |
| abs CAP extras_per_scene | 0.4105263158 | 0.4105263158 | 0 | EXACT |  |
| abs CAP missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs CAP crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs CAP extra_volume_share_mean | 0.02498478254 | 0.02498478254 | 0 | EXACT |  |
| abs CAP runtime_s_median | 136.5 | 136.5 | 0 | EXACT |  |
| abs FROZEN1 n_items | 381 | 381 | 0 | EXACT |  |
| abs FROZEN1 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs FROZEN1 median_ape point | 9.622099226 | 9.622099226 | 0 | EXACT |  |
| abs FROZEN1 median_ape lo | 8.258185128 | 8.258185128 | 0 | EXACT |  |
| abs FROZEN1 median_ape hi | 10.49227421 | 10.49227421 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered point | 9.622099226 | 9.622099226 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered lo | 8.292559351 | 8.292559351 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered hi | 10.36292725 | 10.36292725 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs FROZEN1 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 share_ape_le_10 | 0.5223097113 | 0.5223097113 | 0 | EXACT |  |
| abs FROZEN1 mean_ape_cap100 | 12.10161563 | 12.10161563 | 0 | EXACT |  |
| abs FROZEN1 p90_ape | 25.59577281 | 25.59577281 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact point | 0.2913385827 | 0.2913385827 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact lo | 0.2455231402 | 0.2455231402 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact hi | 0.3375959079 | 0.3375959079 | 0 | EXACT |  |
| abs FROZEN1 rnri_price point | 0.4199475066 | 0.4199475066 | 0 | EXACT |  |
| abs FROZEN1 rnri_price lo | 0.3715012723 | 0.3715012723 | 0 | EXACT |  |
| abs FROZEN1 rnri_price hi | 0.4692346939 | 0.4692346939 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact point | 0.2913385827 | 0.2913385827 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact lo | 0.2455231402 | 0.2455231402 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact hi | 0.3375959079 | 0.3375959079 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price point | 0.4199475066 | 0.4199475066 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price lo | 0.3715012723 | 0.3715012723 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price hi | 0.4692346939 | 0.4692346939 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape point | 6.18177673 | 6.18177673 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape lo | 4.414820804 | 4.414820804 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape hi | 7.365263598 | 7.365263598 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape point | 26.28653676 | 26.28653676 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape lo | 22.67650649 | 22.67650649 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape hi | 32.42501067 | 32.42501067 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed point | -22.67650649 | -22.67650649 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed lo | -31.33861783 | -31.33861783 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed hi | -13.6083803 | -13.6083803 | 0 | EXACT |  |
| abs FROZEN1 extras_per_scene | 0.1052631579 | 0.1052631579 | 0 | EXACT |  |
| abs FROZEN1 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 extra_volume_share_mean | 6.599388635e-05 | 6.599388635e-05 | 0 | EXACT |  |
| abs FROZEN1 runtime_s_median | 173.4 | 173.4 | 0 | EXACT |  |
| abs GTM_T0 n_items | 381 | 381 | 0 | EXACT |  |
| abs GTM_T0 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs GTM_T0 median_ape point | 10.95475476 | 10.95475476 | 0 | EXACT |  |
| abs GTM_T0 median_ape lo | 8.989234334 | 8.989234334 | 0 | EXACT |  |
| abs GTM_T0 median_ape hi | 12.76240014 | 12.76240014 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered point | 10.95475476 | 10.95475476 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered lo | 8.800687609 | 8.800687609 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered hi | 12.06216805 | 12.06216805 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found point | 7.476264017 | 7.476264017 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found lo | 5.116029156 | 5.116029156 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found hi | 11.0569707 | 11.0569707 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all point | 7.476264017 | 7.476264017 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all lo | 5.116029156 | 5.116029156 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all hi | 11.0569707 | 11.0569707 | 0 | EXACT |  |
| abs GTM_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 share_ape_le_10 | 0.4724409449 | 0.4724409449 | 0 | EXACT |  |
| abs GTM_T0 mean_ape_cap100 | 14.11980093 | 14.11980093 | 0 | EXACT |  |
| abs GTM_T0 p90_ape | 29.93392 | 29.93392 | 0 | EXACT |  |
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
| abs GTM_T0 per_scan_volume_ape point | 8.96301229 | 8.96301229 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape lo | 7.262756463 | 7.262756463 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape hi | 10.93285656 | 10.93285656 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape point | 9.75671808 | 9.75671808 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape lo | 5.909231949 | 5.909231949 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape hi | 11.48228512 | 11.48228512 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed point | 5.449240269 | 5.449240269 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed lo | -0.06097139365 | -0.06097139365 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed hi | 10.84851046 | 10.84851046 | 0 | EXACT |  |
| abs GTM_T0 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 runtime_s_median | 98 | 98 | 0 | EXACT |  |
| abs GTM_T2 n_items | 381 | 381 | 0 | EXACT |  |
| abs GTM_T2 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs GTM_T2 median_ape point | 9.19351815 | 9.19351815 | 0 | EXACT |  |
| abs GTM_T2 median_ape lo | 7.628628836 | 7.628628836 | 0 | EXACT |  |
| abs GTM_T2 median_ape hi | 10.48612218 | 10.48612218 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered point | 9.19351815 | 9.19351815 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered lo | 7.713851919 | 7.713851919 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered hi | 9.899596916 | 9.899596916 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found point | 2.397903822 | 2.397903822 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found lo | -0.6420744238 | -0.6420744238 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found hi | 4.05834587 | 4.05834587 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all point | 2.397903822 | 2.397903822 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all lo | -0.6420744238 | -0.6420744238 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all hi | 4.05834587 | 4.05834587 | 0 | EXACT |  |
| abs GTM_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 share_ape_le_10 | 0.5354330709 | 0.5354330709 | 0 | EXACT |  |
| abs GTM_T2 mean_ape_cap100 | 11.82413501 | 11.82413501 | 0 | EXACT |  |
| abs GTM_T2 p90_ape | 24.67210632 | 24.67210632 | 0 | EXACT |  |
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
| abs GTM_T2 per_scan_volume_ape point | 6.504049992 | 6.504049992 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape lo | 4.986083982 | 4.986083982 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape hi | 7.895632066 | 7.895632066 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape point | 7.626523344 | 7.626523344 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape lo | 5.718626579 | 5.718626579 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape hi | 9.383506533 | 9.383506533 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed point | 2.344390803 | 2.344390803 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed lo | -0.5407885052 | -0.5407885052 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed hi | 5.467888479 | 5.467888479 | 0 | EXACT |  |
| abs GTM_T2 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 runtime_s_median | 145.8 | 145.8 | 0 | EXACT |  |
| abs NAM8 n_items | 381 | 381 | 0 | EXACT |  |
| abs NAM8 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs NAM8 median_ape point | 9.622099226 | 9.622099226 | 0 | EXACT |  |
| abs NAM8 median_ape lo | 8.241919453 | 8.241919453 | 0 | EXACT |  |
| abs NAM8 median_ape hi | 10.49227421 | 10.49227421 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered point | 9.622099226 | 9.622099226 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered lo | 8.292559351 | 8.292559351 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered hi | 10.30374918 | 10.30374918 | 0 | EXACT |  |
| abs NAM8 median_signed_found point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs NAM8 median_signed_found lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs NAM8 median_signed_found hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs NAM8 median_signed_all point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs NAM8 median_signed_all lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs NAM8 median_signed_all hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs NAM8 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs NAM8 share_ape_le_10 | 0.5223097113 | 0.5223097113 | 0 | EXACT |  |
| abs NAM8 mean_ape_cap100 | 12.09912552 | 12.09912552 | 0 | EXACT |  |
| abs NAM8 p90_ape | 25.59577281 | 25.59577281 | 0 | EXACT |  |
| abs NAM8 rnri_exact point | 0.2467191601 | 0.2467191601 | 0 | EXACT |  |
| abs NAM8 rnri_exact lo | 0.1979434447 | 0.1979434447 | 0 | EXACT |  |
| abs NAM8 rnri_exact hi | 0.2960004975 | 0.2960004975 | 0 | EXACT |  |
| abs NAM8 rnri_price point | 0.4094488189 | 0.4094488189 | 0 | EXACT |  |
| abs NAM8 rnri_price lo | 0.3589024831 | 0.3589024831 | 0 | EXACT |  |
| abs NAM8 rnri_price hi | 0.4589754098 | 0.4589754098 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact point | 0.2467191601 | 0.2467191601 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact lo | 0.1979434447 | 0.1979434447 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact hi | 0.2960004975 | 0.2960004975 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price point | 0.4094488189 | 0.4094488189 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price lo | 0.3589024831 | 0.3589024831 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price hi | 0.4589754098 | 0.4589754098 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape point | 6.18177673 | 6.18177673 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape lo | 4.414820804 | 4.414820804 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape hi | 7.365263598 | 7.365263598 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape point | 47.67223728 | 47.67223728 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape lo | 30.97696431 | 30.97696431 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape hi | 51.22950243 | 51.22950243 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed point | -45.1825083 | -45.1825083 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed lo | -50.71797818 | -50.71797818 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed hi | -29.73161995 | -29.73161995 | 0 | EXACT |  |
| abs NAM8 extras_per_scene | 0.1052631579 | 0.1052631579 | 0 | EXACT |  |
| abs NAM8 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs NAM8 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs NAM8 extra_volume_share_mean | 6.599388635e-05 | 6.599388635e-05 | 0 | EXACT |  |
| abs NAM8 runtime_s_median | 100.7 | 100.7 | 0 | EXACT |  |
| abs ORN_T0 n_items | 381 | 381 | 0 | EXACT |  |
| abs ORN_T0 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs ORN_T0 median_ape point | 10.23572474 | 10.23572474 | 0 | EXACT |  |
| abs ORN_T0 median_ape lo | 8.946431997 | 8.946431997 | 0 | EXACT |  |
| abs ORN_T0 median_ape hi | 11.82366048 | 11.82366048 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered point | 10.23572474 | 10.23572474 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered lo | 9.193480147 | 9.193480147 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered hi | 11.66509255 | 11.66509255 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found point | 5.936377596 | 5.936377596 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found lo | 2.735636661 | 2.735636661 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found hi | 9.526767644 | 9.526767644 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all point | 5.936377596 | 5.936377596 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all lo | 2.735636661 | 2.735636661 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all hi | 9.526767644 | 9.526767644 | 0 | EXACT |  |
| abs ORN_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 share_ape_le_10 | 0.4803149606 | 0.4803149606 | 0 | EXACT |  |
| abs ORN_T0 mean_ape_cap100 | 13.80881418 | 13.80881418 | 0 | EXACT |  |
| abs ORN_T0 p90_ape | 28.8652972 | 28.8652972 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact point | 0.9790026247 | 0.9790026247 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact lo | 0.9573333333 | 0.9573333333 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact hi | 0.9948717949 | 0.9948717949 | 0 | EXACT |  |
| abs ORN_T0 rnri_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 rnri_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact point | 0.9790026247 | 0.9790026247 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact lo | 0.9573333333 | 0.9573333333 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact hi | 0.9948717949 | 0.9948717949 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape point | 8.419537809 | 8.419537809 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape lo | 6.615138063 | 6.615138063 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape hi | 10.22406684 | 10.22406684 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape point | 8.725446104 | 8.725446104 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape lo | 5.690666813 | 5.690666813 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape hi | 9.399150978 | 9.399150978 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed point | 4.359621843 | 4.359621843 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed lo | 0.1415888733 | 0.1415888733 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed hi | 9.159253889 | 9.159253889 | 0 | EXACT |  |
| abs ORN_T0 extras_per_scene | 0.02105263158 | 0.02105263158 | 0 | EXACT |  |
| abs ORN_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 extra_volume_share_mean | 0.001538492481 | 0.001538492481 | 0 | EXACT |  |
| abs ORN_T0 runtime_s_median | 66.4 | 66.4 | 0 | EXACT |  |
| abs ORN_T2 n_items | 381 | 381 | 0 | EXACT |  |
| abs ORN_T2 n_scenes | 95 | 95 | 0 | EXACT |  |
| abs ORN_T2 median_ape point | 9.651332889 | 9.651332889 | 0 | EXACT |  |
| abs ORN_T2 median_ape lo | 8.274448493 | 8.274448493 | 0 | EXACT |  |
| abs ORN_T2 median_ape hi | 10.49227421 | 10.49227421 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered point | 9.651332889 | 9.651332889 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered lo | 8.292559351 | 8.292559351 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered hi | 10.36292725 | 10.36292725 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all point | 0.8673663662 | 0.8673663662 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all lo | -1.586047474 | -1.586047474 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all hi | 2.963003766 | 2.963003766 | 0 | EXACT |  |
| abs ORN_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 share_ape_le_10 | 0.5249343832 | 0.5249343832 | 0 | EXACT |  |
| abs ORN_T2 mean_ape_cap100 | 12.11106736 | 12.11106736 | 0 | EXACT |  |
| abs ORN_T2 p90_ape | 25.59577281 | 25.59577281 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact point | 0.9790026247 | 0.9790026247 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact lo | 0.9576719577 | 0.9576719577 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact hi | 0.9948717949 | 0.9948717949 | 0 | EXACT |  |
| abs ORN_T2 rnri_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact point | 0.9790026247 | 0.9790026247 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact lo | 0.9576719577 | 0.9576719577 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact hi | 0.9948717949 | 0.9948717949 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape point | 6.18177673 | 6.18177673 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape lo | 4.414820804 | 4.414820804 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape hi | 7.365263598 | 7.365263598 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape point | 7.497706586 | 7.497706586 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape lo | 5.410788238 | 5.410788238 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape hi | 9.002789458 | 9.002789458 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed point | 1.154994913 | 1.154994913 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed lo | -2.371416239 | -2.371416239 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed hi | 4.28898031 | 4.28898031 | 0 | EXACT |  |
| abs ORN_T2 extras_per_scene | 0.1157894737 | 0.1157894737 | 0 | EXACT |  |
| abs ORN_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 extra_volume_share_mean | 6.930198397e-05 | 6.930198397e-05 | 0 | EXACT |  |
| abs ORN_T2 runtime_s_median | 97.1 | 97.1 | 0 | EXACT |  |
| abs SEG n_items | 381 | 381 | 0 | EXACT |  |
| abs SEG n_scenes | 95 | 95 | 0 | EXACT |  |
| abs SEG median_ape point | 10.23572474 | 10.23572474 | 0 | EXACT |  |
| abs SEG median_ape lo | 8.946431997 | 8.946431997 | 0 | EXACT |  |
| abs SEG median_ape hi | 11.82366048 | 11.82366048 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered point | 10.23572474 | 10.23572474 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered lo | 9.193480147 | 9.193480147 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered hi | 11.66509255 | 11.66509255 | 0 | EXACT |  |
| abs SEG median_signed_found point | 6.036104455 | 6.036104455 | 0 | EXACT |  |
| abs SEG median_signed_found lo | 2.735636661 | 2.735636661 | 0 | EXACT |  |
| abs SEG median_signed_found hi | 9.526767644 | 9.526767644 | 0 | EXACT |  |
| abs SEG median_signed_all point | 6.036104455 | 6.036104455 | 0 | EXACT |  |
| abs SEG median_signed_all lo | 2.735636661 | 2.735636661 | 0 | EXACT |  |
| abs SEG median_signed_all hi | 9.526767644 | 9.526767644 | 0 | EXACT |  |
| abs SEG missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs SEG share_ape_le_10 | 0.4803149606 | 0.4803149606 | 0 | EXACT |  |
| abs SEG mean_ape_cap100 | 13.81562731 | 13.81562731 | 0 | EXACT |  |
| abs SEG p90_ape | 28.8652972 | 28.8652972 | 0 | EXACT |  |
| abs SEG rnri_exact point | 0.2703412073 | 0.2703412073 | 0 | EXACT |  |
| abs SEG rnri_exact lo | 0.2245989305 | 0.2245989305 | 0 | EXACT |  |
| abs SEG rnri_exact hi | 0.315245478 | 0.315245478 | 0 | EXACT |  |
| abs SEG rnri_price point | 0.4094488189 | 0.4094488189 | 0 | EXACT |  |
| abs SEG rnri_price lo | 0.3622036604 | 0.3622036604 | 0 | EXACT |  |
| abs SEG rnri_price hi | 0.4576719577 | 0.4576719577 | 0 | EXACT |  |
| abs SEG name_acc_found_exact point | 0.2703412073 | 0.2703412073 | 0 | EXACT |  |
| abs SEG name_acc_found_exact lo | 0.2245989305 | 0.2245989305 | 0 | EXACT |  |
| abs SEG name_acc_found_exact hi | 0.315245478 | 0.315245478 | 0 | EXACT |  |
| abs SEG name_acc_found_price point | 0.4094488189 | 0.4094488189 | 0 | EXACT |  |
| abs SEG name_acc_found_price lo | 0.3622036604 | 0.3622036604 | 0 | EXACT |  |
| abs SEG name_acc_found_price hi | 0.4576719577 | 0.4576719577 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape point | 8.419537809 | 8.419537809 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape lo | 6.615138063 | 6.615138063 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape hi | 10.22406684 | 10.22406684 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape point | 27.37992576 | 27.37992576 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape lo | 20.16248836 | 20.16248836 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape hi | 34.82768126 | 34.82768126 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed point | -22.05857796 | -22.05857796 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed lo | -32.65636195 | -32.65636195 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed hi | -17.57768347 | -17.57768347 | 0 | EXACT |  |
| abs SEG extras_per_scene | 0.01052631579 | 0.01052631579 | 0 | EXACT |  |
| abs SEG missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs SEG crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs SEG extra_volume_share_mean | 0.001573653213 | 0.001573653213 | 0 | EXACT |  |
| abs SEG runtime_s_median | 121.1 | 121.1 | 0 | EXACT |  |
| C1 median_ape point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| C1 median_ape lo | -2.97038296 | -2.97038296 | 0 | EXACT |  |
| C1 median_ape hi | -0.4089582035 | -0.4089582035 | 0 | EXACT |  |
| C1 median_ape p | 0.005799420058 | 0.005799420058 | 0 | EXACT |  |
| C1 median_ape n | 381 | 381 | 0 | EXACT |  |
| C1 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 median_of_item_diffs | -1.649928405 | -1.649928405 | 0 | EXACT |  |
| C1 share_improved | 0.6141732283 | 0.6141732283 | 0 | EXACT |  |
| C1 share_worse | 0.3858267717 | 0.3858267717 | 0 | EXACT |  |
| C1 rnri_exact point | 0.07874015748 | 0.07874015748 | 0 | EXACT |  |
| C1 rnri_exact lo | 0.03412073491 | 0.03412073491 | 0 | EXACT |  |
| C1 rnri_exact hi | 0.1227154047 | 0.1227154047 | 0 | EXACT |  |
| C1 rnri_exact p | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| C1 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C1 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 rnri_price point | 0.08661417323 | 0.08661417323 | 0 | EXACT |  |
| C1 rnri_price lo | 0.02999728261 | 0.02999728261 | 0 | EXACT |  |
| C1 rnri_price hi | 0.1402116402 | 0.1402116402 | 0 | EXACT |  |
| C1 rnri_price p | 0.00399960004 | 0.00399960004 | 0 | EXACT |  |
| C1 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C1 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 median_ape_family_clustered point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| C1 median_ape_family_clustered lo | -5.209607496 | -5.209607496 | 0 | EXACT |  |
| C1 median_ape_family_clustered hi | -0.1714866624 | -0.1714866624 | 0 | EXACT |  |
| C1 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C1 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered point | 0.07874015748 | 0.07874015748 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered lo | -0.006134969325 | -0.006134969325 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered hi | 0.1602067183 | 0.1602067183 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered p | 0.1563843616 | 0.1563843616 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C1 rnri_price_family_clustered point | 0.08661417323 | 0.08661417323 | 0 | EXACT |  |
| C1 rnri_price_family_clustered lo | -0.04054054054 | -0.04054054054 | 0 | EXACT |  |
| C1 rnri_price_family_clustered hi | 0.2783882784 | 0.2783882784 | 0 | EXACT |  |
| C1 rnri_price_family_clustered p | 0.1665833417 | 0.1665833417 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C1 median_signed_all point | -4.245741396 | -4.245741396 | 0 | EXACT |  |
| C1 median_signed_all lo | -6.854045546 | -6.854045546 | 0 | EXACT |  |
| C1 median_signed_all hi | -1.818022853 | -1.818022853 | 0 | EXACT |  |
| C1 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C1 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 per_scan_volume_ape point | -2.32380693 | -2.32380693 | 0 | EXACT |  |
| C1 per_scan_volume_ape lo | -4.206015276 | -4.206015276 | 0 | EXACT |  |
| C1 per_scan_volume_ape hi | -0.3578502124 | -0.3578502124 | 0 | EXACT |  |
| C1 per_scan_volume_ape p | 0.02539746025 | 0.02539746025 | 0 | EXACT |  |
| C1 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C1 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 per_plate_kcal_ape point | -26.72851049 | -26.72851049 | 0 | EXACT |  |
| C1 per_plate_kcal_ape lo | -32.31106216 | -32.31106216 | 0 | EXACT |  |
| C1 per_plate_kcal_ape hi | -15.62332691 | -15.62332691 | 0 | EXACT |  |
| C1 per_plate_kcal_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C1 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C1 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C1 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 extras_per_scene point | -0.1368421053 | -0.1368421053 | 0 | EXACT |  |
| C1 extras_per_scene lo | -0.3157894737 | -0.3157894737 | 0 | EXACT |  |
| C1 extras_per_scene hi | 0.1157894737 | 0.1157894737 | 0 | EXACT |  |
| C1 extras_per_scene p | 0.2499750025 | 0.2499750025 | 0 | EXACT |  |
| C1 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C1 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C1 crash_share point | 0 | 0 | 0 | EXACT |  |
| C1 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C1 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C1 crash_share p | 1 | 1 | 0 | EXACT |  |
| C1 crash_share n | 95 | 95 | 0 | EXACT |  |
| C1 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 median_ape point | -0.6804262796 | -0.6804262796 | 0 | EXACT |  |
| C2 median_ape lo | -2.302320345 | -2.302320345 | 0 | EXACT |  |
| C2 median_ape hi | 0.2588265218 | 0.2588265218 | 0 | EXACT |  |
| C2 median_ape p | 0.1335866413 | 0.1335866413 | 0 | EXACT |  |
| C2 median_ape n | 381 | 381 | 0 | EXACT |  |
| C2 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 median_of_item_diffs | -0.9854102727 | -0.9854102727 | 0 | EXACT |  |
| C2 share_improved | 0.5721784777 | 0.5721784777 | 0 | EXACT |  |
| C2 share_worse | 0.4278215223 | 0.4278215223 | 0 | EXACT |  |
| C2 rnri_exact point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C2 rnri_exact lo | -0.01813471503 | -0.01813471503 | 0 | EXACT |  |
| C2 rnri_exact hi | 0.03875968992 | 0.03875968992 | 0 | EXACT |  |
| C2 rnri_exact p | 0.5315468453 | 0.5315468453 | 0 | EXACT |  |
| C2 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C2 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 rnri_price point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C2 rnri_price lo | -0.03157894737 | -0.03157894737 | 0 | EXACT |  |
| C2 rnri_price hi | 0.04950699615 | 0.04950699615 | 0 | EXACT |  |
| C2 rnri_price p | 0.6311368863 | 0.6311368863 | 0 | EXACT |  |
| C2 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C2 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 median_ape_family_clustered point | -0.6804262796 | -0.6804262796 | 0 | EXACT |  |
| C2 median_ape_family_clustered lo | -2.350622048 | -2.350622048 | 0 | EXACT |  |
| C2 median_ape_family_clustered hi | -0.1830412232 | -0.1830412232 | 0 | EXACT |  |
| C2 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C2 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered lo | -0.006134969325 | -0.006134969325 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered hi | 0.03118040089 | 0.03118040089 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered p | 0.401759824 | 0.401759824 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C2 rnri_price_family_clustered point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C2 rnri_price_family_clustered lo | -0.03680981595 | -0.03680981595 | 0 | EXACT |  |
| C2 rnri_price_family_clustered hi | 0.05167958656 | 0.05167958656 | 0 | EXACT |  |
| C2 rnri_price_family_clustered p | 0.7423257674 | 0.7423257674 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C2 median_signed_all point | -4.850400398 | -4.850400398 | 0 | EXACT |  |
| C2 median_signed_all lo | -7.944785152 | -7.944785152 | 0 | EXACT |  |
| C2 median_signed_all hi | -2.482809554 | -2.482809554 | 0 | EXACT |  |
| C2 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C2 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 per_scan_volume_ape point | -2.002102818 | -2.002102818 | 0 | EXACT |  |
| C2 per_scan_volume_ape lo | -4.109552357 | -4.109552357 | 0 | EXACT |  |
| C2 per_scan_volume_ape hi | 0.09610198703 | 0.09610198703 | 0 | EXACT |  |
| C2 per_scan_volume_ape p | 0.06559344066 | 0.06559344066 | 0 | EXACT |  |
| C2 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C2 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 per_plate_kcal_ape point | -0.5298618092 | -0.5298618092 | 0 | EXACT |  |
| C2 per_plate_kcal_ape lo | -5.78649266 | -5.78649266 | 0 | EXACT |  |
| C2 per_plate_kcal_ape hi | 9.710943562 | 9.710943562 | 0 | EXACT |  |
| C2 per_plate_kcal_ape p | 0.9627037296 | 0.9627037296 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C2 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C2 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C2 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 extras_per_scene point | 0.1684210526 | 0.1684210526 | 0 | EXACT |  |
| C2 extras_per_scene lo | 0.03157894737 | 0.03157894737 | 0 | EXACT |  |
| C2 extras_per_scene hi | 0.4 | 0.4 | 0 | EXACT |  |
| C2 extras_per_scene p | 0.006599340066 | 0.006599340066 | 0 | EXACT |  |
| C2 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C2 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C2 crash_share point | 0 | 0 | 0 | EXACT |  |
| C2 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C2 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C2 crash_share p | 1 | 1 | 0 | EXACT |  |
| C2 crash_share n | 95 | 95 | 0 | EXACT |  |
| C2 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 median_ape point | -0.673736898 | -0.673736898 | 0 | EXACT |  |
| C3 median_ape lo | -1.776090894 | -1.776090894 | 0 | EXACT |  |
| C3 median_ape hi | -0.1839961918 | -0.1839961918 | 0 | EXACT |  |
| C3 median_ape p | 0.000599940006 | 0.000599940006 | 0 | EXACT |  |
| C3 median_ape n | 381 | 381 | 0 | EXACT |  |
| C3 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C3 share_improved | 0.09448818898 | 0.09448818898 | 0 | EXACT |  |
| C3 share_worse | 0.03412073491 | 0.03412073491 | 0 | EXACT |  |
| C3 rnri_exact point | 0.05774278215 | 0.05774278215 | 0 | EXACT |  |
| C3 rnri_exact lo | 0.01069518717 | 0.01069518717 | 0 | EXACT |  |
| C3 rnri_exact hi | 0.1033614007 | 0.1033614007 | 0 | EXACT |  |
| C3 rnri_exact p | 0.01579842016 | 0.01579842016 | 0 | EXACT |  |
| C3 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C3 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 rnri_price point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C3 rnri_price lo | 0.0163923259 | 0.0163923259 | 0 | EXACT |  |
| C3 rnri_price hi | 0.1340213095 | 0.1340213095 | 0 | EXACT |  |
| C3 rnri_price p | 0.01559844016 | 0.01559844016 | 0 | EXACT |  |
| C3 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C3 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 median_ape_family_clustered point | -0.673736898 | -0.673736898 | 0 | EXACT |  |
| C3 median_ape_family_clustered lo | -3.537526483 | -3.537526483 | 0 | EXACT |  |
| C3 median_ape_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C3 median_ape_family_clustered p | 0.6307369263 | 0.6307369263 | 0 | EXACT |  |
| C3 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C3 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered point | 0.05774278215 | 0.05774278215 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered lo | -0.01226993865 | -0.01226993865 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered hi | 0.1240310078 | 0.1240310078 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered p | 0.1563843616 | 0.1563843616 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C3 rnri_price_family_clustered point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C3 rnri_price_family_clustered lo | -0.04954954955 | -0.04954954955 | 0 | EXACT |  |
| C3 rnri_price_family_clustered hi | 0.262086514 | 0.262086514 | 0 | EXACT |  |
| C3 rnri_price_family_clustered p | 0.2577742226 | 0.2577742226 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C3 median_signed_all point | 0.9229966933 | 0.9229966933 | 0 | EXACT |  |
| C3 median_signed_all lo | 0.07084469753 | 0.07084469753 | 0 | EXACT |  |
| C3 median_signed_all hi | 2.37748875 | 2.37748875 | 0 | EXACT |  |
| C3 median_signed_all p | 0.01719828017 | 0.01719828017 | 0 | EXACT |  |
| C3 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C3 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 per_scan_volume_ape point | -0.08604585105 | -0.08604585105 | 0 | EXACT |  |
| C3 per_scan_volume_ape lo | -0.8680422866 | -0.8680422866 | 0 | EXACT |  |
| C3 per_scan_volume_ape hi | 0.8711750744 | 0.8711750744 | 0 | EXACT |  |
| C3 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C3 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C3 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 per_plate_kcal_ape point | -25.6351215 | -25.6351215 | 0 | EXACT |  |
| C3 per_plate_kcal_ape lo | -34.77792115 | -34.77792115 | 0 | EXACT |  |
| C3 per_plate_kcal_ape hi | -14.52043468 | -14.52043468 | 0 | EXACT |  |
| C3 per_plate_kcal_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C3 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C3 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C3 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 extras_per_scene point | -0.2315789474 | -0.2315789474 | 0 | EXACT |  |
| C3 extras_per_scene lo | -0.3368421053 | -0.3368421053 | 0 | EXACT |  |
| C3 extras_per_scene hi | -0.1263157895 | -0.1263157895 | 0 | EXACT |  |
| C3 extras_per_scene p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C3 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C3 crash_share point | 0 | 0 | 0 | EXACT |  |
| C3 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C3 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C3 crash_share p | 1 | 1 | 0 | EXACT |  |
| C3 crash_share n | 95 | 95 | 0 | EXACT |  |
| C3 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 median_ape point | -0.6069361367 | -0.6069361367 | 0 | EXACT |  |
| C4 median_ape lo | -1.384933245 | -1.384933245 | 0 | EXACT |  |
| C4 median_ape hi | -0.1104225822 | -0.1104225822 | 0 | EXACT |  |
| C4 median_ape p | 0.003799620038 | 0.003799620038 | 0 | EXACT |  |
| C4 median_ape n | 381 | 381 | 0 | EXACT |  |
| C4 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C4 share_improved | 0.1522309711 | 0.1522309711 | 0 | EXACT |  |
| C4 share_worse | 0.07874015748 | 0.07874015748 | 0 | EXACT |  |
| C4 rnri_exact point | 0.06824146982 | 0.06824146982 | 0 | EXACT |  |
| C4 rnri_exact lo | 0.02356020942 | 0.02356020942 | 0 | EXACT |  |
| C4 rnri_exact hi | 0.1131117237 | 0.1131117237 | 0 | EXACT |  |
| C4 rnri_exact p | 0.003399660034 | 0.003399660034 | 0 | EXACT |  |
| C4 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C4 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 rnri_price point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C4 rnri_price lo | 0.02857142857 | 0.02857142857 | 0 | EXACT |  |
| C4 rnri_price hi | 0.1246614263 | 0.1246614263 | 0 | EXACT |  |
| C4 rnri_price p | 0.002799720028 | 0.002799720028 | 0 | EXACT |  |
| C4 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C4 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 median_ape_family_clustered point | -0.6069361367 | -0.6069361367 | 0 | EXACT |  |
| C4 median_ape_family_clustered lo | -3.063232888 | -3.063232888 | 0 | EXACT |  |
| C4 median_ape_family_clustered hi | 0.08742745834 | 0.08742745834 | 0 | EXACT |  |
| C4 median_ape_family_clustered p | 0.4081591841 | 0.4081591841 | 0 | EXACT |  |
| C4 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C4 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered point | 0.06824146982 | 0.06824146982 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered hi | 0.1385681293 | 0.1385681293 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered p | 0.1563843616 | 0.1563843616 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C4 rnri_price_family_clustered point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C4 rnri_price_family_clustered lo | -0.03603603604 | -0.03603603604 | 0 | EXACT |  |
| C4 rnri_price_family_clustered hi | 0.2593984962 | 0.2593984962 | 0 | EXACT |  |
| C4 rnri_price_family_clustered p | 0.2071792821 | 0.2071792821 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C4 median_signed_all point | 0.6046590017 | 0.6046590017 | 0 | EXACT |  |
| C4 median_signed_all lo | 0.1643880193 | 0.1643880193 | 0 | EXACT |  |
| C4 median_signed_all hi | 2.084569177 | 2.084569177 | 0 | EXACT |  |
| C4 median_signed_all p | 0.00199980002 | 0.00199980002 | 0 | EXACT |  |
| C4 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C4 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 per_scan_volume_ape point | -0.3217041115 | -0.3217041115 | 0 | EXACT |  |
| C4 per_scan_volume_ape lo | -1.702017355 | -1.702017355 | 0 | EXACT |  |
| C4 per_scan_volume_ape hi | 0.9297515813 | 0.9297515813 | 0 | EXACT |  |
| C4 per_scan_volume_ape p | 0.7503249675 | 0.7503249675 | 0 | EXACT |  |
| C4 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C4 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 per_plate_kcal_ape point | -26.19864868 | -26.19864868 | 0 | EXACT |  |
| C4 per_plate_kcal_ape lo | -37.27084742 | -37.27084742 | 0 | EXACT |  |
| C4 per_plate_kcal_ape hi | -17.10437314 | -17.10437314 | 0 | EXACT |  |
| C4 per_plate_kcal_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C4 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C4 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C4 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 extras_per_scene point | -0.3052631579 | -0.3052631579 | 0 | EXACT |  |
| C4 extras_per_scene lo | -0.4210526316 | -0.4210526316 | 0 | EXACT |  |
| C4 extras_per_scene hi | -0.2 | -0.2 | 0 | EXACT |  |
| C4 extras_per_scene p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C4 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C4 crash_share point | 0 | 0 | 0 | EXACT |  |
| C4 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C4 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C4 crash_share p | 1 | 1 | 0 | EXACT |  |
| C4 crash_share n | 95 | 95 | 0 | EXACT |  |
| C4 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 median_ape point | -0.6136255183 | -0.6136255183 | 0 | EXACT |  |
| C5 median_ape lo | -1.993802981 | -1.993802981 | 0 | EXACT |  |
| C5 median_ape hi | 0.4163368235 | 0.4163368235 | 0 | EXACT |  |
| C5 median_ape p | 0.2065793421 | 0.2065793421 | 0 | EXACT |  |
| C5 median_ape n | 381 | 381 | 0 | EXACT |  |
| C5 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 median_of_item_diffs | -1.225807423 | -1.225807423 | 0 | EXACT |  |
| C5 share_improved | 0.5826771654 | 0.5826771654 | 0 | EXACT |  |
| C5 share_worse | 0.4173228346 | 0.4173228346 | 0 | EXACT |  |
| C5 rnri_exact point | 0.02099737533 | 0.02099737533 | 0 | EXACT |  |
| C5 rnri_exact lo | 0.005361930295 | 0.005361930295 | 0 | EXACT |  |
| C5 rnri_exact hi | 0.03743315508 | 0.03743315508 | 0 | EXACT |  |
| C5 rnri_exact p | 0.006799320068 | 0.006799320068 | 0 | EXACT |  |
| C5 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C5 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 rnri_price point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C5 rnri_price lo | -0.005347593583 | -0.005347593583 | 0 | EXACT |  |
| C5 rnri_price hi | 0.02688353187 | 0.02688353187 | 0 | EXACT |  |
| C5 rnri_price p | 0.2663733627 | 0.2663733627 | 0 | EXACT |  |
| C5 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C5 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 median_ape_family_clustered point | -0.6136255183 | -0.6136255183 | 0 | EXACT |  |
| C5 median_ape_family_clustered lo | -1.707868441 | -1.707868441 | 0 | EXACT |  |
| C5 median_ape_family_clustered hi | -0.1714866624 | -0.1714866624 | 0 | EXACT |  |
| C5 median_ape_family_clustered p | 0.004599540046 | 0.004599540046 | 0 | EXACT |  |
| C5 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C5 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered point | 0.02099737533 | 0.02099737533 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered lo | 0.003236245955 | 0.003236245955 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered hi | 0.0412371134 | 0.0412371134 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered p | 0.02419758024 | 0.02419758024 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C5 rnri_price_family_clustered point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C5 rnri_price_family_clustered lo | 0.004807692308 | 0.004807692308 | 0 | EXACT |  |
| C5 rnri_price_family_clustered hi | 0.01831501832 | 0.01831501832 | 0 | EXACT |  |
| C5 rnri_price_family_clustered p | 0.001399860014 | 0.001399860014 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C5 median_signed_all point | -5.168738089 | -5.168738089 | 0 | EXACT |  |
| C5 median_signed_all lo | -7.862066112 | -7.862066112 | 0 | EXACT |  |
| C5 median_signed_all hi | -3.020141432 | -3.020141432 | 0 | EXACT |  |
| C5 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C5 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C5 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 per_scan_volume_ape point | -2.237761079 | -2.237761079 | 0 | EXACT |  |
| C5 per_scan_volume_ape lo | -4.422479464 | -4.422479464 | 0 | EXACT |  |
| C5 per_scan_volume_ape hi | -0.4759242158 | -0.4759242158 | 0 | EXACT |  |
| C5 per_scan_volume_ape p | 0.01819818018 | 0.01819818018 | 0 | EXACT |  |
| C5 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C5 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 per_plate_kcal_ape point | -1.093388994 | -1.093388994 | 0 | EXACT |  |
| C5 per_plate_kcal_ape lo | -6.131475184 | -6.131475184 | 0 | EXACT |  |
| C5 per_plate_kcal_ape hi | 6.445121227 | 6.445121227 | 0 | EXACT |  |
| C5 per_plate_kcal_ape p | 0.8469153085 | 0.8469153085 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C5 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C5 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C5 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 extras_per_scene point | 0.09473684211 | 0.09473684211 | 0 | EXACT |  |
| C5 extras_per_scene lo | -0.02105263158 | -0.02105263158 | 0 | EXACT |  |
| C5 extras_per_scene hi | 0.3052631579 | 0.3052631579 | 0 | EXACT |  |
| C5 extras_per_scene p | 0.4721527847 | 0.4721527847 | 0 | EXACT |  |
| C5 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C5 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C5 crash_share point | 0 | 0 | 0 | EXACT |  |
| C5 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C5 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C5 crash_share p | 1 | 1 | 0 | EXACT |  |
| C5 crash_share n | 95 | 95 | 0 | EXACT |  |
| C5 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 median_ape point | -1.761236608 | -1.761236608 | 0 | EXACT |  |
| C6 median_ape lo | -3.3926565 | -3.3926565 | 0 | EXACT |  |
| C6 median_ape hi | -0.2021572784 | -0.2021572784 | 0 | EXACT |  |
| C6 median_ape p | 0.03159684032 | 0.03159684032 | 0 | EXACT |  |
| C6 median_ape n | 381 | 381 | 0 | EXACT |  |
| C6 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 median_of_item_diffs | -1.159756747 | -1.159756747 | 0 | EXACT |  |
| C6 share_improved | 0.5826771654 | 0.5826771654 | 0 | EXACT |  |
| C6 share_worse | 0.4173228346 | 0.4173228346 | 0 | EXACT |  |
| C6 rnri_exact point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C6 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 rnri_price point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C6 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 median_ape_family_clustered point | -1.761236608 | -1.761236608 | 0 | EXACT |  |
| C6 median_ape_family_clustered lo | -3.228683764 | -3.228683764 | 0 | EXACT |  |
| C6 median_ape_family_clustered hi | -0.483520616 | -0.483520616 | 0 | EXACT |  |
| C6 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C6 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C6 rnri_price_family_clustered point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C6 median_signed_all point | -5.078360195 | -5.078360195 | 0 | EXACT |  |
| C6 median_signed_all lo | -8.321205882 | -8.321205882 | 0 | EXACT |  |
| C6 median_signed_all hi | -3.381454319 | -3.381454319 | 0 | EXACT |  |
| C6 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C6 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 per_scan_volume_ape point | -2.458962298 | -2.458962298 | 0 | EXACT |  |
| C6 per_scan_volume_ape lo | -4.478056323 | -4.478056323 | 0 | EXACT |  |
| C6 per_scan_volume_ape hi | -0.8371092735 | -0.8371092735 | 0 | EXACT |  |
| C6 per_scan_volume_ape p | 0.008799120088 | 0.008799120088 | 0 | EXACT |  |
| C6 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C6 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 per_plate_kcal_ape point | -2.130194736 | -2.130194736 | 0 | EXACT |  |
| C6 per_plate_kcal_ape lo | -4.069593467 | -4.069593467 | 0 | EXACT |  |
| C6 per_plate_kcal_ape hi | 1.911142091 | 1.911142091 | 0 | EXACT |  |
| C6 per_plate_kcal_ape p | 0.3121687831 | 0.3121687831 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C6 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C6 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C6 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C6 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C6 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C6 crash_share point | 0 | 0 | 0 | EXACT |  |
| C6 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C6 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C6 crash_share p | 1 | 1 | 0 | EXACT |  |
| C6 crash_share n | 95 | 95 | 0 | EXACT |  |
| C6 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 median_ape point | 0 | 0 | 0 | EXACT |  |
| C7 median_ape lo | 0 | 0 | 0 | EXACT |  |
| C7 median_ape hi | 0.08053131369 | 0.08053131369 | 0 | EXACT |  |
| C7 median_ape p | 1 | 1 | 0 | EXACT |  |
| C7 median_ape n | 381 | 381 | 0 | EXACT |  |
| C7 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C7 share_improved | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C7 share_worse | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C7 rnri_exact point | 0.04461942257 | 0.04461942257 | 0 | EXACT |  |
| C7 rnri_exact lo | -0.005102040816 | -0.005102040816 | 0 | EXACT |  |
| C7 rnri_exact hi | 0.09259259259 | 0.09259259259 | 0 | EXACT |  |
| C7 rnri_exact p | 0.08539146085 | 0.08539146085 | 0 | EXACT |  |
| C7 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C7 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 rnri_price point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C7 rnri_price lo | -0.02872062663 | -0.02872062663 | 0 | EXACT |  |
| C7 rnri_price hi | 0.04931506849 | 0.04931506849 | 0 | EXACT |  |
| C7 rnri_price p | 0.6345365463 | 0.6345365463 | 0 | EXACT |  |
| C7 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C7 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 median_ape_family_clustered point | 0 | 0 | 0 | EXACT |  |
| C7 median_ape_family_clustered lo | 0 | 0 | 0 | EXACT |  |
| C7 median_ape_family_clustered hi | 0.05917807392 | 0.05917807392 | 0 | EXACT |  |
| C7 median_ape_family_clustered p | 1 | 1 | 0 | EXACT |  |
| C7 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C7 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered point | 0.04461942257 | 0.04461942257 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered lo | -0.06691449814 | -0.06691449814 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered hi | 0.2113402062 | 0.2113402062 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered p | 0.6753324668 | 0.6753324668 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C7 rnri_price_family_clustered point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| C7 rnri_price_family_clustered lo | -0.06636155606 | -0.06636155606 | 0 | EXACT |  |
| C7 rnri_price_family_clustered hi | 0.1721611722 | 0.1721611722 | 0 | EXACT |  |
| C7 rnri_price_family_clustered p | 0.8671132887 | 0.8671132887 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C7 median_signed_all point | 0 | 0 | 0 | EXACT |  |
| C7 median_signed_all lo | -0.001488727776 | -0.001488727776 | 0 | EXACT |  |
| C7 median_signed_all hi | 0 | 0 | 0 | EXACT |  |
| C7 median_signed_all p | 1 | 1 | 0 | EXACT |  |
| C7 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C7 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 per_scan_volume_ape point | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape lo | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape hi | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C7 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C7 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 per_plate_kcal_ape point | -21.38570052 | -21.38570052 | 0 | EXACT |  |
| C7 per_plate_kcal_ape lo | -25.82822782 | -25.82822782 | 0 | EXACT |  |
| C7 per_plate_kcal_ape hi | -4.16417169 | -4.16417169 | 0 | EXACT |  |
| C7 per_plate_kcal_ape p | 0.01079892011 | 0.01079892011 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C7 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C7 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C7 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C7 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C7 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C7 crash_share point | 0 | 0 | 0 | EXACT |  |
| C7 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C7 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C7 crash_share p | 1 | 1 | 0 | EXACT |  |
| C7 crash_share n | 95 | 95 | 0 | EXACT |  |
| C7 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| C8 median_ape point | 0.06680076132 | 0.06680076132 | 0 | EXACT |  |
| C8 median_ape lo | -0.7721504648 | -0.7721504648 | 0 | EXACT |  |
| C8 median_ape hi | 1.208739388 | 1.208739388 | 0 | EXACT |  |
| C8 median_ape n | 381 | 381 | 0 | EXACT |  |
| C9 median_ape point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| C9 median_ape lo | -2.986544939 | -2.986544939 | 0 | EXACT |  |
| C9 median_ape hi | -0.4089582035 | -0.4089582035 | 0 | EXACT |  |
| C9 median_ape p | 0.005799420058 | 0.005799420058 | 0 | EXACT |  |
| C9 median_ape n | 381 | 381 | 0 | EXACT |  |
| C9 median_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 median_of_item_diffs | -1.649928405 | -1.649928405 | 0 | EXACT |  |
| C9 share_improved | 0.6141732283 | 0.6141732283 | 0 | EXACT |  |
| C9 share_worse | 0.3858267717 | 0.3858267717 | 0 | EXACT |  |
| C9 rnri_exact point | 0.03412073491 | 0.03412073491 | 0 | EXACT |  |
| C9 rnri_exact lo | -0.005050505051 | -0.005050505051 | 0 | EXACT |  |
| C9 rnri_exact hi | 0.07512953368 | 0.07512953368 | 0 | EXACT |  |
| C9 rnri_exact p | 0.09459054095 | 0.09459054095 | 0 | EXACT |  |
| C9 rnri_exact n | 381 | 381 | 0 | EXACT |  |
| C9 rnri_exact n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 rnri_price point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C9 rnri_price lo | 0.02313476369 | 0.02313476369 | 0 | EXACT |  |
| C9 rnri_price hi | 0.1303191489 | 0.1303191489 | 0 | EXACT |  |
| C9 rnri_price p | 0.006399360064 | 0.006399360064 | 0 | EXACT |  |
| C9 rnri_price n | 381 | 381 | 0 | EXACT |  |
| C9 rnri_price n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 median_ape_family_clustered point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| C9 median_ape_family_clustered lo | -5.209607496 | -5.209607496 | 0 | EXACT |  |
| C9 median_ape_family_clustered hi | -0.1714866624 | -0.1714866624 | 0 | EXACT |  |
| C9 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 median_ape_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C9 median_ape_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered point | 0.03412073491 | 0.03412073491 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered lo | -0.07474226804 | -0.07474226804 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered hi | 0.1538461538 | 0.1538461538 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered p | 0.5409459054 | 0.5409459054 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C9 rnri_price_family_clustered point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| C9 rnri_price_family_clustered lo | -0.01333333333 | -0.01333333333 | 0 | EXACT |  |
| C9 rnri_price_family_clustered hi | 0.1973684211 | 0.1973684211 | 0 | EXACT |  |
| C9 rnri_price_family_clustered p | 0.1469853015 | 0.1469853015 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n | 381 | 381 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n_scenes | 5 | 5 | 0 | EXACT |  |
| C9 median_signed_all point | -4.245741396 | -4.245741396 | 0 | EXACT |  |
| C9 median_signed_all lo | -6.854045546 | -6.854045546 | 0 | EXACT |  |
| C9 median_signed_all hi | -1.818022853 | -1.818022853 | 0 | EXACT |  |
| C9 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 median_signed_all n | 381 | 381 | 0 | EXACT |  |
| C9 median_signed_all n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 per_scan_volume_ape point | -2.32380693 | -2.32380693 | 0 | EXACT |  |
| C9 per_scan_volume_ape lo | -4.206015276 | -4.206015276 | 0 | EXACT |  |
| C9 per_scan_volume_ape hi | -0.3578502124 | -0.3578502124 | 0 | EXACT |  |
| C9 per_scan_volume_ape p | 0.02539746025 | 0.02539746025 | 0 | EXACT |  |
| C9 per_scan_volume_ape n | 95 | 95 | 0 | EXACT |  |
| C9 per_scan_volume_ape n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 per_plate_kcal_ape point | -5.342809971 | -5.342809971 | 0 | EXACT |  |
| C9 per_plate_kcal_ape lo | -20.97425681 | -20.97425681 | 0 | EXACT |  |
| C9 per_plate_kcal_ape hi | 1.262760817 | 1.262760817 | 0 | EXACT |  |
| C9 per_plate_kcal_ape p | 0.0897910209 | 0.0897910209 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n | 55 | 55 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n_scenes | 55 | 55 | 0 | EXACT |  |
| C9 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C9 missed_share_scene_mean n | 95 | 95 | 0 | EXACT |  |
| C9 missed_share_scene_mean n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 extras_per_scene point | -0.1368421053 | -0.1368421053 | 0 | EXACT |  |
| C9 extras_per_scene lo | -0.3157894737 | -0.3157894737 | 0 | EXACT |  |
| C9 extras_per_scene hi | 0.1157894737 | 0.1157894737 | 0 | EXACT |  |
| C9 extras_per_scene p | 0.2499750025 | 0.2499750025 | 0 | EXACT |  |
| C9 extras_per_scene n | 95 | 95 | 0 | EXACT |  |
| C9 extras_per_scene n_scenes | 95 | 95 | 0 | EXACT |  |
| C9 crash_share point | 0 | 0 | 0 | EXACT |  |
| C9 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C9 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C9 crash_share p | 1 | 1 | 0 | EXACT |  |
| C9 crash_share n | 95 | 95 | 0 | EXACT |  |
| C9 crash_share n_scenes | 95 | 95 | 0 | EXACT |  |
| H n_scenes | 95 | 95 | 0 | EXACT |  |
| H1 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H1 point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| H1 lo | -2.97038296 | -2.97038296 | 0 | EXACT |  |
| H1 hi | -0.4089582035 | -0.4089582035 | 0 | EXACT |  |
| H1 N_scenes | 95 | 95 | 0 | EXACT |  |
| H1 underpowered | True | True |  | EXACT |  |
| H2 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H2 point | -1.761236608 | -1.761236608 | 0 | EXACT |  |
| H2 lo | -3.3926565 | -3.3926565 | 0 | EXACT |  |
| H2 hi | -0.2021572784 | -0.2021572784 | 0 | EXACT |  |
| H2 p | 0.03159684032 | 0.03159684032 | 0 | EXACT |  |
| H2 p_holm | 0.06319368063 | 0.06319368063 | 0 | EXACT |  |
| H3a label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H3a point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| H3a lo | 0.0163923259 | 0.0163923259 | 0 | EXACT |  |
| H3a hi | 0.1340213095 | 0.1340213095 | 0 | EXACT |  |
| H3a p | 0.01559844016 | 0.01559844016 | 0 | EXACT |  |
| H3a p_holm | 0.04679532047 | 0.04679532047 | 0 | EXACT |  |
| H4 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H4 point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| H4 lo | -0.02872062663 | -0.02872062663 | 0 | EXACT |  |
| H4 hi | 0.04931506849 | 0.04931506849 | 0 | EXACT |  |
| H4 p | 0.6345365463 | 0.6345365463 | 0 | EXACT |  |
| H4 p_holm | 0.6345365463 | 0.6345365463 | 0 | EXACT |  |
| H5 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H5 point | -26.72851049 | -26.72851049 | 0 | EXACT |  |
| H5 lo | -32.31106216 | -32.31106216 | 0 | EXACT |  |
| H5 hi | -15.62332691 | -15.62332691 | 0 | EXACT |  |
| H5 p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H5 p_holm | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| H3b label | NO HARM | NO HARM |  | EXACT |  |
| H3b upper | -0.1839961918 | -0.1839961918 | 0 | EXACT |  |
| H1 family_clustered point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| H1 family_clustered lo | -5.209607496 | -5.209607496 | 0 | EXACT |  |
| H1 family_clustered hi | -0.1714866624 | -0.1714866624 | 0 | EXACT |  |
| H2 family_clustered point | -1.761236608 | -1.761236608 | 0 | EXACT |  |
| H2 family_clustered lo | -3.228683764 | -3.228683764 | 0 | EXACT |  |
| H2 family_clustered hi | -0.483520616 | -0.483520616 | 0 | EXACT |  |
| H2 family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H3a family_clustered point | 0.07611548556 | 0.07611548556 | 0 | EXACT |  |
| H3a family_clustered lo | -0.04954954955 | -0.04954954955 | 0 | EXACT |  |
| H3a family_clustered hi | 0.262086514 | 0.262086514 | 0 | EXACT |  |
| H3a family_clustered p | 0.2577742226 | 0.2577742226 | 0 | EXACT |  |
| H4 family_clustered point | 0.01049868766 | 0.01049868766 | 0 | EXACT |  |
| H4 family_clustered lo | -0.06636155606 | -0.06636155606 | 0 | EXACT |  |
| H4 family_clustered hi | 0.1721611722 | 0.1721611722 | 0 | EXACT |  |
| H4 family_clustered p | 0.8671132887 | 0.8671132887 | 0 | EXACT |  |
| H3b upper_family_clustered | 0 | 0 | 0 | EXACT |  |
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
| ships | FROZEN1 | FROZEN1 |  | EXACT |  |
| sens S3_seen_families BASE point | 10.90946164 | 10.90946164 | 0 | EXACT |  |
| sens S3_seen_families BASE lo | 9.901094301 | 9.901094301 | 0 | EXACT |  |
| sens S3_seen_families BASE hi | 12.76668379 | 12.76668379 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 point | 9.622099226 | 9.622099226 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 lo | 8.258185128 | 8.258185128 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 hi | 10.49227421 | 10.49227421 | 0 | EXACT |  |
| sens S3_seen_families paired point | -1.287362416 | -1.287362416 | 0 | EXACT |  |
| sens S3_seen_families paired lo | -2.97038296 | -2.97038296 | 0 | EXACT |  |
| sens S3_seen_families paired hi | -0.4089582035 | -0.4089582035 | 0 | EXACT |  |
| sens S3_seen_families paired p | 0.005799420058 | 0.005799420058 | 0 | EXACT |  |
| sens S3_seen_families paired n | 381 | 381 | 0 | EXACT |  |
| sens S3_seen_families paired n_scenes | 95 | 95 | 0 | EXACT |  |
| sens S3_seen_families n_items | 381 | 381 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE point | 13.00799862 | 13.00799862 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE lo | 10.86268381 | 10.86268381 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE hi | 14.49962976 | 14.49962976 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 point | 10.38143468 | 10.38143468 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 lo | 8.503520189 | 8.503520189 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 hi | 11.90510744 | 11.90510744 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired point | -2.626563936 | -2.626563936 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired lo | -4.406428262 | -4.406428262 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired hi | -0.6831024776 | -0.6831024776 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired p | 0.006399360064 | 0.006399360064 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n | 140 | 140 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n_scenes | 37 | 37 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh n_items | 140 | 140 | 0 | EXACT |  |
| sens S5_convex BASE point | 10.3326697 | 10.3326697 | 0 | EXACT |  |
| sens S5_convex BASE lo | 8.946431997 | 8.946431997 | 0 | EXACT |  |
| sens S5_convex BASE hi | 11.94757699 | 11.94757699 | 0 | EXACT |  |
| sens S5_convex FROZEN1 point | 8.552024853 | 8.552024853 | 0 | EXACT |  |
| sens S5_convex FROZEN1 lo | 7.248178217 | 7.248178217 | 0 | EXACT |  |
| sens S5_convex FROZEN1 hi | 10.09528459 | 10.09528459 | 0 | EXACT |  |
| sens S5_convex paired point | -1.780644847 | -1.780644847 | 0 | EXACT |  |
| sens S5_convex paired lo | -3.097755318 | -3.097755318 | 0 | EXACT |  |
| sens S5_convex paired hi | -0.4756738174 | -0.4756738174 | 0 | EXACT |  |
| sens S5_convex paired p | 0.00699930007 | 0.00699930007 | 0 | EXACT |  |
| sens S5_convex paired n | 315 | 315 | 0 | EXACT |  |
| sens S5_convex paired n_scenes | 95 | 95 | 0 | EXACT |  |
| sens S5_convex n_items | 315 | 315 | 0 | EXACT |  |
| sens S5_concave BASE point | 17.28777209 | 17.28777209 | 0 | EXACT |  |
| sens S5_concave BASE lo | 12.19236052 | 12.19236052 | 0 | EXACT |  |
| sens S5_concave BASE hi | 22.01619 | 22.01619 | 0 | EXACT |  |
| sens S5_concave FROZEN1 point | 14.50090019 | 14.50090019 | 0 | EXACT |  |
| sens S5_concave FROZEN1 lo | 10.56459442 | 10.56459442 | 0 | EXACT |  |
| sens S5_concave FROZEN1 hi | 20.29275618 | 20.29275618 | 0 | EXACT |  |
| sens S5_concave paired point | -2.786871899 | -2.786871899 | 0 | EXACT |  |
| sens S5_concave paired lo | -6.384128248 | -6.384128248 | 0 | EXACT |  |
| sens S5_concave paired hi | 2.462386488 | 2.462386488 | 0 | EXACT |  |
| sens S5_concave paired p | 0.3059694031 | 0.3059694031 | 0 | EXACT |  |
| sens S5_concave paired n | 66 | 66 | 0 | EXACT |  |
| sens S5_concave paired n_scenes | 49 | 49 | 0 | EXACT |  |
| sens S5_concave n_items | 66 | 66 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE point | 10.19704268 | 10.19704268 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE lo | 8.811165938 | 8.811165938 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE hi | 12.27263389 | 12.27263389 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 point | 8.737381005 | 8.737381005 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 lo | 7.336873504 | 7.336873504 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 hi | 10.22903536 | 10.22903536 | 0 | EXACT |  |
| sens S6_recipe_v1 paired point | -1.459661671 | -1.459661671 | 0 | EXACT |  |
| sens S6_recipe_v1 paired lo | -2.839113453 | -2.839113453 | 0 | EXACT |  |
| sens S6_recipe_v1 paired hi | -0.3251672681 | -0.3251672681 | 0 | EXACT |  |
| sens S6_recipe_v1 paired p | 0.0197980202 | 0.0197980202 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n | 197 | 197 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n_scenes | 50 | 50 | 0 | EXACT |  |
| sens S6_recipe_v1 n_items | 197 | 197 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE point | 12.77653056 | 12.77653056 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE lo | 9.94882194 | 9.94882194 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE hi | 15.26434456 | 15.26434456 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 point | 10.3845273 | 10.3845273 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 lo | 8.384579137 | 8.384579137 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 hi | 12.21343128 | 12.21343128 | 0 | EXACT |  |
| sens S6_recipe_v2 paired point | -2.392003259 | -2.392003259 | 0 | EXACT |  |
| sens S6_recipe_v2 paired lo | -4.26407586 | -4.26407586 | 0 | EXACT |  |
| sens S6_recipe_v2 paired hi | 0.04824798821 | 0.04824798821 | 0 | EXACT |  |
| sens S6_recipe_v2 paired p | 0.0603939606 | 0.0603939606 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n | 184 | 184 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n_scenes | 45 | 45 | 0 | EXACT |  |
| sens S6_recipe_v2 n_items | 184 | 184 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE point | 11.20014614 | 11.20014614 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE lo | 9.996549578 | 9.996549578 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE hi | 13.11001399 | 13.11001399 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 point | 9.375359544 | 9.375359544 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 lo | 8.241737019 | 8.241737019 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 hi | 10.56884148 | 10.56884148 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired point | -1.8247866 | -1.8247866 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired lo | -3.285770182 | -3.285770182 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired hi | -0.4371403793 | -0.4371403793 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired p | 0.002799720028 | 0.002799720028 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n | 359 | 359 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n_scenes | 89 | 89 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix n_items | 359 | 359 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE point | 9.924708503 | 9.924708503 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE lo | 7.274197289 | 7.274197289 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE hi | 17.15991549 | 17.15991549 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 point | 9.802968274 | 9.802968274 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 lo | 5.89483158 | 5.89483158 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 hi | 19.72780121 | 19.72780121 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired point | -0.1217402285 | -0.1217402285 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired lo | -6.727399795 | -6.727399795 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired hi | 10.4894347 | 10.4894347 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired p | 0.8729127087 | 0.8729127087 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n | 22 | 22 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n_scenes | 6 | 6 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld n_items | 22 | 22 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE point | 10.90946164 | 10.90946164 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE lo | 9.708120356 | 9.708120356 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE hi | 12.6644769 | 12.6644769 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 point | 9.375359544 | 9.375359544 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 lo | 7.982683133 | 7.982683133 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 hi | 10.46221136 | 10.46221136 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired point | -1.534102098 | -1.534102098 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired lo | -3.159663279 | -3.159663279 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired hi | -0.4611573542 | -0.4611573542 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired p | 0.00299970003 | 0.00299970003 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n | 317 | 317 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n_scenes | 80 | 80 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes n_items | 317 | 317 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE point | 11.89580374 | 11.89580374 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE lo | 7.838399508 | 7.838399508 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE hi | 15.39203118 | 15.39203118 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 point | 10.38018395 | 10.38018395 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 lo | 7.411044421 | 7.411044421 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 hi | 12.52082683 | 12.52082683 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired point | -1.515619786 | -1.515619786 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired lo | -4.548129054 | -4.548129054 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired hi | 1.965139689 | 1.965139689 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired p | 0.4599540046 | 0.4599540046 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n | 64 | 64 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n_scenes | 15 | 15 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes n_items | 64 | 64 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE point | 54.26418975 | 54.26418975 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE lo | 49.82715669 | 49.82715669 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE hi | 57.76728132 | 57.76728132 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 point | 31.11135429 | 31.11135429 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 lo | 24.91296655 | 24.91296655 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 hi | 37.02100887 | 37.02100887 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired point | -23.15283546 | -23.15283546 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired lo | -29.90412685 | -29.90412685 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired hi | -15.87105301 | -15.87105301 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n | 95 | 95 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n_scenes | 95 | 95 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes n_scenes | 95 | 95 | 0 | EXACT |  |

## Official quantities not computed (or not matched) by the blind scorer

| official quantity | official value | reason |
|---|---|---|
| sens S3_fresh_families | {} (empty in the official summary) | official empty |

## Blind quantities the official summary lacks

215 blind records have no counterpart in the official summary; by section and statistic (number of records):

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
| B15 | carve_used_differs_share | 4 |
| B15 | items_volume_changed_gt_2pct_count | 4 |
| B15 | items_volume_changed_gt_2pct_share | 4 |
| B15 | refine_accepted_in_one_order_only_share | 4 |
| B15 | refine_mode refine -> refine | 4 |
| B15 | refine_mode refine -> refused | 4 |
| B15 | refine_mode refused -> refine | 4 |
| B15 | refine_mode_differs_count | 4 |
| B15 | refine_mode_differs_share | 4 |

