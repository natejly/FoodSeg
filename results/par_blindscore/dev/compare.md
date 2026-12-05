# compare: official DEV summary against the blind recomputation

Official: `results/frozen/dev/summary.json`; blind: `results/par_blindscore/dev/blind.json` (frozen scorer, seed 0, B = 10000); interval ends and p-values are judged MC against the spread of the blind value over 21 seeds (0 and 1..20).

**Counts: EXACT 940, MC 0, DIFFERENT 0** over 940 compared numbers, labels and flags (911 numbers, 29 labels / flags / booleans).

Largest absolute difference among the EXACT numbers: 0 (EXACT means <= 1e-9 max(1, |official|)).
Coverage: the official summary has 940 leaves (numbers, labels, flags; `B`, `arms` and the prose list `mismatches` left out); 940 are compared, 0 are listed below as not computed; 940 - 940 - 0 = 0 (0: no leaf is dropped silently).
Scale of the bootstrap noise, from the blind run itself: over 732 interval ends the spread (max - min) across 21 seeds has median 0.007 and maximum 10.1; agreement of the official interval ends to <= 1e-9 therefore means the same resamples, not a coincidence.

## Every compared quantity (official | blind | absolute difference | verdict)

| quantity | official | blind | abs diff | verdict | note |
|---|---|---|---|---|---|
| abs BASE n_items | 66 | 66 | 0 | EXACT |  |
| abs BASE n_scenes | 21 | 21 | 0 | EXACT |  |
| abs BASE median_ape point | 13.30884017 | 13.30884017 | 0 | EXACT |  |
| abs BASE median_ape lo | 9.815992942 | 9.815992942 | 0 | EXACT |  |
| abs BASE median_ape hi | 18.88847321 | 18.88847321 | 0 | EXACT |  |
| abs BASE median_signed_found point | 4.697854856 | 4.697854856 | 0 | EXACT |  |
| abs BASE median_signed_found lo | -5.95454582 | -5.95454582 | 0 | EXACT |  |
| abs BASE median_signed_found hi | 10.16072516 | 10.16072516 | 0 | EXACT |  |
| abs BASE median_signed_all point | 4.697854856 | 4.697854856 | 0 | EXACT |  |
| abs BASE median_signed_all lo | -5.95454582 | -5.95454582 | 0 | EXACT |  |
| abs BASE median_signed_all hi | 10.16072516 | 10.16072516 | 0 | EXACT |  |
| abs BASE missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs BASE share_ape_le_10 | 0.3636363636 | 0.3636363636 | 0 | EXACT |  |
| abs BASE mean_ape_cap100 | 17.43025117 | 17.43025117 | 0 | EXACT |  |
| abs BASE p90_ape | 35.49432097 | 35.49432097 | 0 | EXACT |  |
| abs BASE rnri_exact point | 0.3484848485 | 0.3484848485 | 0 | EXACT |  |
| abs BASE rnri_exact lo | 0.2063492063 | 0.2063492063 | 0 | EXACT |  |
| abs BASE rnri_exact hi | 0.5081967213 | 0.5081967213 | 0 | EXACT |  |
| abs BASE rnri_price point | 0.4696969697 | 0.4696969697 | 0 | EXACT |  |
| abs BASE rnri_price lo | 0.3114754098 | 0.3114754098 | 0 | EXACT |  |
| abs BASE rnri_price hi | 0.6363636364 | 0.6363636364 | 0 | EXACT |  |
| abs BASE name_acc_found_exact point | 0.3484848485 | 0.3484848485 | 0 | EXACT |  |
| abs BASE name_acc_found_exact lo | 0.2063492063 | 0.2063492063 | 0 | EXACT |  |
| abs BASE name_acc_found_exact hi | 0.5081967213 | 0.5081967213 | 0 | EXACT |  |
| abs BASE name_acc_found_price point | 0.4696969697 | 0.4696969697 | 0 | EXACT |  |
| abs BASE name_acc_found_price lo | 0.3114754098 | 0.3114754098 | 0 | EXACT |  |
| abs BASE name_acc_found_price hi | 0.6363636364 | 0.6363636364 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape point | 6.643013221 | 6.643013221 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape lo | 4.960247329 | 4.960247329 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape hi | 13.38460277 | 13.38460277 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape point | 32.02833018 | 32.02833018 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape lo | 18.59684971 | 18.59684971 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape hi | 66.7064854 | 66.7064854 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed point | -31.92847091 | -31.92847091 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed lo | -43.87068828 | -43.87068828 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed hi | 4.875709224 | 4.875709224 | 0 | EXACT |  |
| abs BASE extras_per_scene | 0.2857142857 | 0.2857142857 | 0 | EXACT |  |
| abs BASE missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs BASE crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs BASE runtime_s_median | 100 | 100 | 0 | EXACT |  |
| abs CAP n_items | 66 | 66 | 0 | EXACT |  |
| abs CAP n_scenes | 21 | 21 | 0 | EXACT |  |
| abs CAP median_ape point | 9.464597316 | 9.464597316 | 0 | EXACT |  |
| abs CAP median_ape lo | 5.786924216 | 5.786924216 | 0 | EXACT |  |
| abs CAP median_ape hi | 13.49579383 | 13.49579383 | 0 | EXACT |  |
| abs CAP median_signed_found point | -0.4478464918 | -0.4478464918 | 0 | EXACT |  |
| abs CAP median_signed_found lo | -5.766145079 | -5.766145079 | 0 | EXACT |  |
| abs CAP median_signed_found hi | 3.240091378 | 3.240091378 | 0 | EXACT |  |
| abs CAP median_signed_all point | -0.4478464918 | -0.4478464918 | 0 | EXACT |  |
| abs CAP median_signed_all lo | -5.766145079 | -5.766145079 | 0 | EXACT |  |
| abs CAP median_signed_all hi | 3.240091378 | 3.240091378 | 0 | EXACT |  |
| abs CAP missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs CAP share_ape_le_10 | 0.5303030303 | 0.5303030303 | 0 | EXACT |  |
| abs CAP mean_ape_cap100 | 13.30512672 | 13.30512672 | 0 | EXACT |  |
| abs CAP p90_ape | 33.75861572 | 33.75861572 | 0 | EXACT |  |
| abs CAP rnri_exact point | 0.3787878788 | 0.3787878788 | 0 | EXACT |  |
| abs CAP rnri_exact lo | 0.2533333333 | 0.2533333333 | 0 | EXACT |  |
| abs CAP rnri_exact hi | 0.5238095238 | 0.5238095238 | 0 | EXACT |  |
| abs CAP rnri_price point | 0.5 | 0.5 | 0 | EXACT |  |
| abs CAP rnri_price lo | 0.3731343284 | 0.3731343284 | 0 | EXACT |  |
| abs CAP rnri_price hi | 0.6363636364 | 0.6363636364 | 0 | EXACT |  |
| abs CAP name_acc_found_exact point | 0.3787878788 | 0.3787878788 | 0 | EXACT |  |
| abs CAP name_acc_found_exact lo | 0.2533333333 | 0.2533333333 | 0 | EXACT |  |
| abs CAP name_acc_found_exact hi | 0.5238095238 | 0.5238095238 | 0 | EXACT |  |
| abs CAP name_acc_found_price point | 0.5 | 0.5 | 0 | EXACT |  |
| abs CAP name_acc_found_price lo | 0.3731343284 | 0.3731343284 | 0 | EXACT |  |
| abs CAP name_acc_found_price hi | 0.6363636364 | 0.6363636364 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape point | 7.829076635 | 7.829076635 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape lo | 3.930621806 | 3.930621806 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape hi | 14.89330406 | 14.89330406 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape point | 40.83653709 | 40.83653709 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape lo | 23.25195059 | 23.25195059 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape hi | 48.61928862 | 48.61928862 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed point | -29.10838983 | -29.10838983 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed lo | -45.37598954 | -45.37598954 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed hi | -8.246334092 | -8.246334092 | 0 | EXACT |  |
| abs CAP extras_per_scene | 0.5238095238 | 0.5238095238 | 0 | EXACT |  |
| abs CAP missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs CAP crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs CAP runtime_s_median | 134 | 134 | 0 | EXACT |  |
| abs FROZEN1 n_items | 66 | 66 | 0 | EXACT |  |
| abs FROZEN1 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs FROZEN1 median_ape point | 10.00055607 | 10.00055607 | 0 | EXACT |  |
| abs FROZEN1 median_ape lo | 6.292778509 | 6.292778509 | 0 | EXACT |  |
| abs FROZEN1 median_ape hi | 15.26233419 | 15.26233419 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found hi | 4.294195934 | 4.294195934 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all hi | 4.294195934 | 4.294195934 | 0 | EXACT |  |
| abs FROZEN1 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 share_ape_le_10 | 0.5 | 0.5 | 0 | EXACT |  |
| abs FROZEN1 mean_ape_cap100 | 13.40873531 | 13.40873531 | 0 | EXACT |  |
| abs FROZEN1 p90_ape | 30.45499214 | 30.45499214 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact point | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact lo | 0.4571428571 | 0.4571428571 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact hi | 0.7301587302 | 0.7301587302 | 0 | EXACT |  |
| abs FROZEN1 rnri_price point | 0.7121212121 | 0.7121212121 | 0 | EXACT |  |
| abs FROZEN1 rnri_price lo | 0.5633802817 | 0.5633802817 | 0 | EXACT |  |
| abs FROZEN1 rnri_price hi | 0.8591549296 | 0.8591549296 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact point | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact lo | 0.4571428571 | 0.4571428571 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact hi | 0.7301587302 | 0.7301587302 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price point | 0.7121212121 | 0.7121212121 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price lo | 0.5633802817 | 0.5633802817 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price hi | 0.8591549296 | 0.8591549296 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape point | 7.829076635 | 7.829076635 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape lo | 3.107658021 | 3.107658021 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape hi | 14.89330406 | 14.89330406 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape point | 21.7970527 | 21.7970527 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape lo | 5.700853382 | 5.700853382 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape hi | 31.53357253 | 31.53357253 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed point | -2.941782127 | -2.941782127 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed lo | -21.7970527 | -21.7970527 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed hi | 1.496997029 | 1.496997029 | 0 | EXACT |  |
| abs FROZEN1 extras_per_scene | 0.1904761905 | 0.1904761905 | 0 | EXACT |  |
| abs FROZEN1 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 runtime_s_median | 257 | 257 | 0 | EXACT |  |
| abs GTM_T0 n_items | 66 | 66 | 0 | EXACT |  |
| abs GTM_T0 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs GTM_T0 median_ape point | 13.61735728 | 13.61735728 | 0 | EXACT |  |
| abs GTM_T0 median_ape lo | 9.646558115 | 9.646558115 | 0 | EXACT |  |
| abs GTM_T0 median_ape hi | 19.28251894 | 19.28251894 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found point | 10.56683184 | 10.56683184 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found lo | 4.751510683 | 4.751510683 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found hi | 18.76279153 | 18.76279153 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all point | 10.56683184 | 10.56683184 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all lo | 4.751510683 | 4.751510683 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all hi | 18.76279153 | 18.76279153 | 0 | EXACT |  |
| abs GTM_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 share_ape_le_10 | 0.3636363636 | 0.3636363636 | 0 | EXACT |  |
| abs GTM_T0 mean_ape_cap100 | 19.10231827 | 19.10231827 | 0 | EXACT |  |
| abs GTM_T0 p90_ape | 41.21231077 | 41.21231077 | 0 | EXACT |  |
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
| abs GTM_T0 per_scan_volume_ape point | 11.03053526 | 11.03053526 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape lo | 6.486394624 | 6.486394624 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape hi | 17.55322981 | 17.55322981 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape point | 13.91169902 | 13.91169902 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape lo | 8.995000555 | 8.995000555 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape hi | 19.81129755 | 19.81129755 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed point | 8.995000555 | 8.995000555 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed lo | -4.143148739 | -4.143148739 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed hi | 18.69680202 | 18.69680202 | 0 | EXACT |  |
| abs GTM_T0 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 runtime_s_median | 95.5 | 95.5 | 0 | EXACT |  |
| abs GTM_T2 n_items | 66 | 66 | 0 | EXACT |  |
| abs GTM_T2 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs GTM_T2 median_ape point | 11.33599378 | 11.33599378 | 0 | EXACT |  |
| abs GTM_T2 median_ape lo | 6.850859932 | 6.850859932 | 0 | EXACT |  |
| abs GTM_T2 median_ape hi | 17.18473435 | 17.18473435 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found point | 2.045967136 | 2.045967136 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found lo | -3.973601546 | -3.973601546 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found hi | 8.318155887 | 8.318155887 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all point | 2.045967136 | 2.045967136 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all lo | -3.973601546 | -3.973601546 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all hi | 8.318155887 | 8.318155887 | 0 | EXACT |  |
| abs GTM_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 share_ape_le_10 | 0.4696969697 | 0.4696969697 | 0 | EXACT |  |
| abs GTM_T2 mean_ape_cap100 | 14.51804481 | 14.51804481 | 0 | EXACT |  |
| abs GTM_T2 p90_ape | 33.06119158 | 33.06119158 | 0 | EXACT |  |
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
| abs GTM_T2 per_scan_volume_ape point | 5.164567392 | 5.164567392 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape lo | 1.440994407 | 1.440994407 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape hi | 11.66598342 | 11.66598342 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape point | 9.63587675 | 9.63587675 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape lo | 5.190809757 | 5.190809757 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape hi | 13.70413168 | 13.70413168 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed point | -0.04144650594 | -0.04144650594 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed lo | -5.055299917 | -5.055299917 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed hi | 8.483784344 | 8.483784344 | 0 | EXACT |  |
| abs GTM_T2 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 runtime_s_median | 140.3 | 140.3 | 0 | EXACT |  |
| abs NAM8 n_items | 66 | 66 | 0 | EXACT |  |
| abs NAM8 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs NAM8 median_ape point | 10.00055607 | 10.00055607 | 0 | EXACT |  |
| abs NAM8 median_ape lo | 6.292778509 | 6.292778509 | 0 | EXACT |  |
| abs NAM8 median_ape hi | 15.26233419 | 15.26233419 | 0 | EXACT |  |
| abs NAM8 median_signed_found point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs NAM8 median_signed_found lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs NAM8 median_signed_found hi | 4.298467215 | 4.298467215 | 0 | EXACT |  |
| abs NAM8 median_signed_all point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs NAM8 median_signed_all lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs NAM8 median_signed_all hi | 4.298467215 | 4.298467215 | 0 | EXACT |  |
| abs NAM8 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs NAM8 share_ape_le_10 | 0.5 | 0.5 | 0 | EXACT |  |
| abs NAM8 mean_ape_cap100 | 13.39318662 | 13.39318662 | 0 | EXACT |  |
| abs NAM8 p90_ape | 29.97122907 | 29.97122907 | 0 | EXACT |  |
| abs NAM8 rnri_exact point | 0.4242424242 | 0.4242424242 | 0 | EXACT |  |
| abs NAM8 rnri_exact lo | 0.2923076923 | 0.2923076923 | 0 | EXACT |  |
| abs NAM8 rnri_exact hi | 0.5737704918 | 0.5737704918 | 0 | EXACT |  |
| abs NAM8 rnri_price point | 0.5606060606 | 0.5606060606 | 0 | EXACT |  |
| abs NAM8 rnri_price lo | 0.4307692308 | 0.4307692308 | 0 | EXACT |  |
| abs NAM8 rnri_price hi | 0.703125 | 0.703125 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact point | 0.4242424242 | 0.4242424242 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact lo | 0.2923076923 | 0.2923076923 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact hi | 0.5737704918 | 0.5737704918 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price point | 0.5606060606 | 0.5606060606 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price lo | 0.4307692308 | 0.4307692308 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price hi | 0.703125 | 0.703125 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape point | 7.829076635 | 7.829076635 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape lo | 3.107658021 | 3.107658021 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape hi | 14.89330406 | 14.89330406 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape point | 29.77892639 | 29.77892639 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape lo | 20.36910169 | 20.36910169 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape hi | 49.32429392 | 49.32429392 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed point | -26.46633943 | -26.46633943 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed lo | -49.32429392 | -49.32429392 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed hi | -7.027606364 | -7.027606364 | 0 | EXACT |  |
| abs NAM8 extras_per_scene | 0.1904761905 | 0.1904761905 | 0 | EXACT |  |
| abs NAM8 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs NAM8 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs NAM8 runtime_s_median | 148.4 | 148.4 | 0 | EXACT |  |
| abs ORN_T0 n_items | 66 | 66 | 0 | EXACT |  |
| abs ORN_T0 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs ORN_T0 median_ape point | 12.80840587 | 12.80840587 | 0 | EXACT |  |
| abs ORN_T0 median_ape lo | 8.550309129 | 8.550309129 | 0 | EXACT |  |
| abs ORN_T0 median_ape hi | 19.41831197 | 19.41831197 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found point | 6.024422879 | 6.024422879 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found lo | -2.776843209 | -2.776843209 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found hi | 12.19067456 | 12.19067456 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all point | 6.024422879 | 6.024422879 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all lo | -2.776843209 | -2.776843209 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all hi | 12.19067456 | 12.19067456 | 0 | EXACT |  |
| abs ORN_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 share_ape_le_10 | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| abs ORN_T0 mean_ape_cap100 | 17.20356369 | 17.20356369 | 0 | EXACT |  |
| abs ORN_T0 p90_ape | 35.49432097 | 35.49432097 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact point | 0.9696969697 | 0.9696969697 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact lo | 0.9016393443 | 0.9016393443 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 rnri_price point | 0.9696969697 | 0.9696969697 | 0 | EXACT |  |
| abs ORN_T0 rnri_price lo | 0.9016393443 | 0.9016393443 | 0 | EXACT |  |
| abs ORN_T0 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact point | 0.9696969697 | 0.9696969697 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact lo | 0.9016393443 | 0.9016393443 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price point | 0.9696969697 | 0.9696969697 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price lo | 0.9016393443 | 0.9016393443 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape point | 7.660734924 | 7.660734924 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape lo | 5.442809575 | 5.442809575 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape hi | 13.38460277 | 13.38460277 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape point | 12.79215013 | 12.79215013 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape lo | 8.557233154 | 8.557233154 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape hi | 17.63489478 | 17.63489478 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed point | 4.877718668 | 4.877718668 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed lo | -4.035776564 | -4.035776564 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed hi | 12.79215013 | 12.79215013 | 0 | EXACT |  |
| abs ORN_T0 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 runtime_s_median | 101.8 | 101.8 | 0 | EXACT |  |
| abs ORN_T2 n_items | 66 | 66 | 0 | EXACT |  |
| abs ORN_T2 n_scenes | 21 | 21 | 0 | EXACT |  |
| abs ORN_T2 median_ape point | 10.00055607 | 10.00055607 | 0 | EXACT |  |
| abs ORN_T2 median_ape lo | 6.292778509 | 6.292778509 | 0 | EXACT |  |
| abs ORN_T2 median_ape hi | 15.26233419 | 15.26233419 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found hi | 4.298467215 | 4.298467215 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all point | 0.05972665166 | 0.05972665166 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all lo | -5.377330982 | -5.377330982 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all hi | 4.298467215 | 4.298467215 | 0 | EXACT |  |
| abs ORN_T2 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 share_ape_le_10 | 0.5 | 0.5 | 0 | EXACT |  |
| abs ORN_T2 mean_ape_cap100 | 13.39318662 | 13.39318662 | 0 | EXACT |  |
| abs ORN_T2 p90_ape | 29.97122907 | 29.97122907 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape point | 7.829076635 | 7.829076635 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape lo | 3.107658021 | 3.107658021 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape hi | 14.89330406 | 14.89330406 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape point | 9.447770214 | 9.447770214 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape lo | 5.700853382 | 5.700853382 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape hi | 16.66468556 | 16.66468556 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed point | 0.3348536051 | 0.3348536051 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed lo | -7.96657858 | -7.96657858 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed hi | 5.700853382 | 5.700853382 | 0 | EXACT |  |
| abs ORN_T2 extras_per_scene | 0.1904761905 | 0.1904761905 | 0 | EXACT |  |
| abs ORN_T2 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 runtime_s_median | 147.6 | 147.6 | 0 | EXACT |  |
| abs SEG n_items | 66 | 66 | 0 | EXACT |  |
| abs SEG n_scenes | 21 | 21 | 0 | EXACT |  |
| abs SEG median_ape point | 12.80840587 | 12.80840587 | 0 | EXACT |  |
| abs SEG median_ape lo | 8.550309129 | 8.550309129 | 0 | EXACT |  |
| abs SEG median_ape hi | 19.41831197 | 19.41831197 | 0 | EXACT |  |
| abs SEG median_signed_found point | 6.024422879 | 6.024422879 | 0 | EXACT |  |
| abs SEG median_signed_found lo | -2.776843209 | -2.776843209 | 0 | EXACT |  |
| abs SEG median_signed_found hi | 12.19067456 | 12.19067456 | 0 | EXACT |  |
| abs SEG median_signed_all point | 6.024422879 | 6.024422879 | 0 | EXACT |  |
| abs SEG median_signed_all lo | -2.776843209 | -2.776843209 | 0 | EXACT |  |
| abs SEG median_signed_all hi | 12.19067456 | 12.19067456 | 0 | EXACT |  |
| abs SEG missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs SEG share_ape_le_10 | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| abs SEG mean_ape_cap100 | 17.20356369 | 17.20356369 | 0 | EXACT |  |
| abs SEG p90_ape | 35.49432097 | 35.49432097 | 0 | EXACT |  |
| abs SEG rnri_exact point | 0.6060606061 | 0.6060606061 | 0 | EXACT |  |
| abs SEG rnri_exact lo | 0.4775947187 | 0.4775947187 | 0 | EXACT |  |
| abs SEG rnri_exact hi | 0.746031746 | 0.746031746 | 0 | EXACT |  |
| abs SEG rnri_price point | 0.7121212121 | 0.7121212121 | 0 | EXACT |  |
| abs SEG rnri_price lo | 0.5606060606 | 0.5606060606 | 0 | EXACT |  |
| abs SEG rnri_price hi | 0.8615384615 | 0.8615384615 | 0 | EXACT |  |
| abs SEG name_acc_found_exact point | 0.6060606061 | 0.6060606061 | 0 | EXACT |  |
| abs SEG name_acc_found_exact lo | 0.4775947187 | 0.4775947187 | 0 | EXACT |  |
| abs SEG name_acc_found_exact hi | 0.746031746 | 0.746031746 | 0 | EXACT |  |
| abs SEG name_acc_found_price point | 0.7121212121 | 0.7121212121 | 0 | EXACT |  |
| abs SEG name_acc_found_price lo | 0.5606060606 | 0.5606060606 | 0 | EXACT |  |
| abs SEG name_acc_found_price hi | 0.8615384615 | 0.8615384615 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape point | 7.660734924 | 7.660734924 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape lo | 5.442809575 | 5.442809575 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape hi | 13.38460277 | 13.38460277 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape point | 18.21066763 | 18.21066763 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape lo | 12.79215013 | 12.79215013 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape hi | 28.52641013 | 28.52641013 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed point | -8.557233154 | -8.557233154 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed lo | -18.438105 | -18.438105 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed hi | 7.243163384 | 7.243163384 | 0 | EXACT |  |
| abs SEG extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs SEG missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs SEG crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs SEG runtime_s_median | 185.8 | 185.8 | 0 | EXACT |  |
| C1 median_ape point | -3.308284106 | -3.308284106 | 0 | EXACT |  |
| C1 median_ape lo | -9.273818341 | -9.273818341 | 0 | EXACT |  |
| C1 median_ape hi | 1.843732569 | 1.843732569 | 0 | EXACT |  |
| C1 median_ape p | 0.2095790421 | 0.2095790421 | 0 | EXACT |  |
| C1 median_ape n | 66 | 66 | 0 | EXACT |  |
| C1 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 median_of_item_diffs | -1.934748946 | -1.934748946 | 0 | EXACT |  |
| C1 share_improved | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| C1 share_worse | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| C1 rnri_exact point | 0.2424242424 | 0.2424242424 | 0 | EXACT |  |
| C1 rnri_exact lo | 0.09721102151 | 0.09721102151 | 0 | EXACT |  |
| C1 rnri_exact hi | 0.3880597015 | 0.3880597015 | 0 | EXACT |  |
| C1 rnri_exact p | 0.001399860014 | 0.001399860014 | 0 | EXACT |  |
| C1 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C1 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 rnri_price point | 0.2424242424 | 0.2424242424 | 0 | EXACT |  |
| C1 rnri_price lo | 0.09836065574 | 0.09836065574 | 0 | EXACT |  |
| C1 rnri_price hi | 0.3970588235 | 0.3970588235 | 0 | EXACT |  |
| C1 rnri_price p | 0.001199880012 | 0.001199880012 | 0 | EXACT |  |
| C1 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C1 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 median_signed_all point | -4.638128204 | -4.638128204 | 0 | EXACT |  |
| C1 median_signed_all lo | -9.646101023 | -9.646101023 | 0 | EXACT |  |
| C1 median_signed_all hi | 4.557372338 | 4.557372338 | 0 | EXACT |  |
| C1 median_signed_all p | 0.299570043 | 0.299570043 | 0 | EXACT |  |
| C1 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C1 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 per_scan_volume_ape point | 1.186063415 | 1.186063415 | 0 | EXACT |  |
| C1 per_scan_volume_ape lo | -6.204934422 | -6.204934422 | 0 | EXACT |  |
| C1 per_scan_volume_ape hi | 4.828026636 | 4.828026636 | 0 | EXACT |  |
| C1 per_scan_volume_ape p | 0.8257174283 | 0.8257174283 | 0 | EXACT |  |
| C1 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C1 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 per_plate_kcal_ape point | -10.23127749 | -10.23127749 | 0 | EXACT |  |
| C1 per_plate_kcal_ape lo | -44.90943271 | -44.90943271 | 0 | EXACT |  |
| C1 per_plate_kcal_ape hi | 1.919853959 | 1.919853959 | 0 | EXACT |  |
| C1 per_plate_kcal_ape p | 0.08739126087 | 0.08739126087 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C1 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C1 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 extras_per_scene point | -0.09523809524 | -0.09523809524 | 0 | EXACT |  |
| C1 extras_per_scene lo | -0.2857142857 | -0.2857142857 | 0 | EXACT |  |
| C1 extras_per_scene hi | 0.09523809524 | 0.09523809524 | 0 | EXACT |  |
| C1 extras_per_scene p | 0.4451554845 | 0.4451554845 | 0 | EXACT |  |
| C1 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C1 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C1 crash_share point | 0 | 0 | 0 | EXACT |  |
| C1 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C1 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C1 crash_share p | 1 | 1 | 0 | EXACT |  |
| C1 crash_share n | 21 | 21 | 0 | EXACT |  |
| C1 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 median_ape point | -3.844242856 | -3.844242856 | 0 | EXACT |  |
| C2 median_ape lo | -9.933988743 | -9.933988743 | 0 | EXACT |  |
| C2 median_ape hi | 0.6081440131 | 0.6081440131 | 0 | EXACT |  |
| C2 median_ape p | 0.08859114089 | 0.08859114089 | 0 | EXACT |  |
| C2 median_ape n | 66 | 66 | 0 | EXACT |  |
| C2 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 median_of_item_diffs | -1.899957971 | -1.899957971 | 0 | EXACT |  |
| C2 share_improved | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| C2 share_worse | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| C2 rnri_exact point | 0.0303030303 | 0.0303030303 | 0 | EXACT |  |
| C2 rnri_exact lo | -0.0303030303 | -0.0303030303 | 0 | EXACT |  |
| C2 rnri_exact hi | 0.08928571429 | 0.08928571429 | 0 | EXACT |  |
| C2 rnri_exact p | 0.4327567243 | 0.4327567243 | 0 | EXACT |  |
| C2 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C2 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 rnri_price point | 0.0303030303 | 0.0303030303 | 0 | EXACT |  |
| C2 rnri_price lo | -0.04615384615 | -0.04615384615 | 0 | EXACT |  |
| C2 rnri_price hi | 0.09722222222 | 0.09722222222 | 0 | EXACT |  |
| C2 rnri_price p | 0.5257474253 | 0.5257474253 | 0 | EXACT |  |
| C2 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C2 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 median_signed_all point | -5.145701347 | -5.145701347 | 0 | EXACT |  |
| C2 median_signed_all lo | -10.78455958 | -10.78455958 | 0 | EXACT |  |
| C2 median_signed_all hi | 2.767307067 | 2.767307067 | 0 | EXACT |  |
| C2 median_signed_all p | 0.204579542 | 0.204579542 | 0 | EXACT |  |
| C2 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C2 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 per_scan_volume_ape point | 1.186063415 | 1.186063415 | 0 | EXACT |  |
| C2 per_scan_volume_ape lo | -6.148172163 | -6.148172163 | 0 | EXACT |  |
| C2 per_scan_volume_ape hi | 5.975061303 | 5.975061303 | 0 | EXACT |  |
| C2 per_scan_volume_ape p | 0.7323267673 | 0.7323267673 | 0 | EXACT |  |
| C2 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C2 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 per_plate_kcal_ape point | 8.808206906 | 8.808206906 | 0 | EXACT |  |
| C2 per_plate_kcal_ape lo | -21.33049586 | -21.33049586 | 0 | EXACT |  |
| C2 per_plate_kcal_ape hi | 15.04648161 | 15.04648161 | 0 | EXACT |  |
| C2 per_plate_kcal_ape p | 0.9683031697 | 0.9683031697 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C2 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C2 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C2 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 extras_per_scene point | 0.2380952381 | 0.2380952381 | 0 | EXACT |  |
| C2 extras_per_scene lo | 0.04761904762 | 0.04761904762 | 0 | EXACT |  |
| C2 extras_per_scene hi | 0.4761904762 | 0.4761904762 | 0 | EXACT |  |
| C2 extras_per_scene p | 0.02319768023 | 0.02319768023 | 0 | EXACT |  |
| C2 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C2 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C2 crash_share point | 0 | 0 | 0 | EXACT |  |
| C2 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C2 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C2 crash_share p | 1 | 1 | 0 | EXACT |  |
| C2 crash_share n | 21 | 21 | 0 | EXACT |  |
| C2 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 median_ape point | -0.500434299 | -0.500434299 | 0 | EXACT |  |
| C3 median_ape lo | -3.114886369 | -3.114886369 | 0 | EXACT |  |
| C3 median_ape hi | 2.068881904 | 2.068881904 | 0 | EXACT |  |
| C3 median_ape p | 0.6389361064 | 0.6389361064 | 0 | EXACT |  |
| C3 median_ape n | 66 | 66 | 0 | EXACT |  |
| C3 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C3 share_improved | 0.1666666667 | 0.1666666667 | 0 | EXACT |  |
| C3 share_worse | 0.1212121212 | 0.1212121212 | 0 | EXACT |  |
| C3 rnri_exact point | 0.2575757576 | 0.2575757576 | 0 | EXACT |  |
| C3 rnri_exact lo | 0.1044630742 | 0.1044630742 | 0 | EXACT |  |
| C3 rnri_exact hi | 0.4166666667 | 0.4166666667 | 0 | EXACT |  |
| C3 rnri_exact p | 0.001599840016 | 0.001599840016 | 0 | EXACT |  |
| C3 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C3 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 rnri_price point | 0.2424242424 | 0.2424242424 | 0 | EXACT |  |
| C3 rnri_price lo | 0.09230769231 | 0.09230769231 | 0 | EXACT |  |
| C3 rnri_price hi | 0.4054151978 | 0.4054151978 | 0 | EXACT |  |
| C3 rnri_price p | 0.004199580042 | 0.004199580042 | 0 | EXACT |  |
| C3 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C3 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 median_signed_all point | 1.326568024 | 1.326568024 | 0 | EXACT |  |
| C3 median_signed_all lo | 0 | 0 | 0 | EXACT |  |
| C3 median_signed_all hi | 6.63698642 | 6.63698642 | 0 | EXACT |  |
| C3 median_signed_all p | 0.196780322 | 0.196780322 | 0 | EXACT |  |
| C3 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C3 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 per_scan_volume_ape point | 1.017721704 | 1.017721704 | 0 | EXACT |  |
| C3 per_scan_volume_ape lo | -0.6160792249 | -0.6160792249 | 0 | EXACT |  |
| C3 per_scan_volume_ape hi | 2.3788745 | 2.3788745 | 0 | EXACT |  |
| C3 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C3 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C3 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 per_plate_kcal_ape point | -13.81766255 | -13.81766255 | 0 | EXACT |  |
| C3 per_plate_kcal_ape lo | -49.07159063 | -49.07159063 | 0 | EXACT |  |
| C3 per_plate_kcal_ape hi | 0 | 0 | 0 | EXACT |  |
| C3 per_plate_kcal_ape p | 0.05459454055 | 0.05459454055 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C3 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C3 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 extras_per_scene point | -0.2857142857 | -0.2857142857 | 0 | EXACT |  |
| C3 extras_per_scene lo | -0.4761904762 | -0.4761904762 | 0 | EXACT |  |
| C3 extras_per_scene hi | -0.09523809524 | -0.09523809524 | 0 | EXACT |  |
| C3 extras_per_scene p | 0.001799820018 | 0.001799820018 | 0 | EXACT |  |
| C3 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C3 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C3 crash_share point | 0 | 0 | 0 | EXACT |  |
| C3 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C3 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C3 crash_share p | 1 | 1 | 0 | EXACT |  |
| C3 crash_share n | 21 | 21 | 0 | EXACT |  |
| C3 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 median_ape point | 0.5359587499 | 0.5359587499 | 0 | EXACT |  |
| C4 median_ape lo | -1.380801937 | -1.380801937 | 0 | EXACT |  |
| C4 median_ape hi | 3.620720581 | 3.620720581 | 0 | EXACT |  |
| C4 median_ape p | 0.5369463054 | 0.5369463054 | 0 | EXACT |  |
| C4 median_ape n | 66 | 66 | 0 | EXACT |  |
| C4 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C4 share_improved | 0.1515151515 | 0.1515151515 | 0 | EXACT |  |
| C4 share_worse | 0.2121212121 | 0.2121212121 | 0 | EXACT |  |
| C4 rnri_exact point | 0.2121212121 | 0.2121212121 | 0 | EXACT |  |
| C4 rnri_exact lo | 0.07575757576 | 0.07575757576 | 0 | EXACT |  |
| C4 rnri_exact hi | 0.3521126761 | 0.3521126761 | 0 | EXACT |  |
| C4 rnri_exact p | 0.002199780022 | 0.002199780022 | 0 | EXACT |  |
| C4 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C4 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 rnri_price point | 0.2121212121 | 0.2121212121 | 0 | EXACT |  |
| C4 rnri_price lo | 0.07142857143 | 0.07142857143 | 0 | EXACT |  |
| C4 rnri_price hi | 0.3636363636 | 0.3636363636 | 0 | EXACT |  |
| C4 rnri_price p | 0.00399960004 | 0.00399960004 | 0 | EXACT |  |
| C4 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C4 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 median_signed_all point | 0.5075731434 | 0.5075731434 | 0 | EXACT |  |
| C4 median_signed_all lo | -0.0231547223 | -0.0231547223 | 0 | EXACT |  |
| C4 median_signed_all hi | 3.647028261 | 3.647028261 | 0 | EXACT |  |
| C4 median_signed_all p | 0.2189781022 | 0.2189781022 | 0 | EXACT |  |
| C4 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C4 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 per_scan_volume_ape point | 0 | 0 | 0 | EXACT |  |
| C4 per_scan_volume_ape lo | -3.698851582 | -3.698851582 | 0 | EXACT |  |
| C4 per_scan_volume_ape hi | 2.882403341 | 2.882403341 | 0 | EXACT |  |
| C4 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C4 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C4 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 per_plate_kcal_ape point | -19.03948439 | -19.03948439 | 0 | EXACT |  |
| C4 per_plate_kcal_ape lo | -36.40159472 | -36.40159472 | 0 | EXACT |  |
| C4 per_plate_kcal_ape hi | 2.425182696 | 2.425182696 | 0 | EXACT |  |
| C4 per_plate_kcal_ape p | 0.1455854415 | 0.1455854415 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C4 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C4 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 extras_per_scene point | -0.3333333333 | -0.3333333333 | 0 | EXACT |  |
| C4 extras_per_scene lo | -0.5714285714 | -0.5714285714 | 0 | EXACT |  |
| C4 extras_per_scene hi | -0.09523809524 | -0.09523809524 | 0 | EXACT |  |
| C4 extras_per_scene p | 0.002199780022 | 0.002199780022 | 0 | EXACT |  |
| C4 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C4 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C4 crash_share point | 0 | 0 | 0 | EXACT |  |
| C4 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C4 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C4 crash_share p | 1 | 1 | 0 | EXACT |  |
| C4 crash_share n | 21 | 21 | 0 | EXACT |  |
| C4 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 median_ape point | -2.807849807 | -2.807849807 | 0 | EXACT |  |
| C5 median_ape lo | -9.712042419 | -9.712042419 | 0 | EXACT |  |
| C5 median_ape hi | 3.357033196 | 3.357033196 | 0 | EXACT |  |
| C5 median_ape p | 0.3805619438 | 0.3805619438 | 0 | EXACT |  |
| C5 median_ape n | 66 | 66 | 0 | EXACT |  |
| C5 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 median_of_item_diffs | -1.385068215 | -1.385068215 | 0 | EXACT |  |
| C5 share_improved | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| C5 share_worse | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| C5 rnri_exact point | -0.01515151515 | -0.01515151515 | 0 | EXACT |  |
| C5 rnri_exact lo | -0.1 | -0.1 | 0 | EXACT |  |
| C5 rnri_exact hi | 0.05970149254 | 0.05970149254 | 0 | EXACT |  |
| C5 rnri_exact p | 0.8535146485 | 0.8535146485 | 0 | EXACT |  |
| C5 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C5 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 rnri_price point | 0 | 0 | 0 | EXACT |  |
| C5 rnri_price lo | -0.04615384615 | -0.04615384615 | 0 | EXACT |  |
| C5 rnri_price hi | 0.04225352113 | 0.04225352113 | 0 | EXACT |  |
| C5 rnri_price p | 1 | 1 | 0 | EXACT |  |
| C5 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C5 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 median_signed_all point | -5.964696228 | -5.964696228 | 0 | EXACT |  |
| C5 median_signed_all lo | -11.75277182 | -11.75277182 | 0 | EXACT |  |
| C5 median_signed_all hi | 0.9943136788 | 0.9943136788 | 0 | EXACT |  |
| C5 median_signed_all p | 0.09419058094 | 0.09419058094 | 0 | EXACT |  |
| C5 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C5 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 per_scan_volume_ape point | 0.1683417107 | 0.1683417107 | 0 | EXACT |  |
| C5 per_scan_volume_ape lo | -6.204934422 | -6.204934422 | 0 | EXACT |  |
| C5 per_scan_volume_ape hi | 4.213434566 | 4.213434566 | 0 | EXACT |  |
| C5 per_scan_volume_ape p | 0.9753024698 | 0.9753024698 | 0 | EXACT |  |
| C5 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C5 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 per_plate_kcal_ape point | 3.586385067 | 3.586385067 | 0 | EXACT |  |
| C5 per_plate_kcal_ape lo | -13.24682325 | -13.24682325 | 0 | EXACT |  |
| C5 per_plate_kcal_ape hi | 13.26393206 | 13.26393206 | 0 | EXACT |  |
| C5 per_plate_kcal_ape p | 0.8695130487 | 0.8695130487 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C5 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C5 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 extras_per_scene point | 0.1904761905 | 0.1904761905 | 0 | EXACT |  |
| C5 extras_per_scene lo | 0.04761904762 | 0.04761904762 | 0 | EXACT |  |
| C5 extras_per_scene hi | 0.380952381 | 0.380952381 | 0 | EXACT |  |
| C5 extras_per_scene p | 0.02579742026 | 0.02579742026 | 0 | EXACT |  |
| C5 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C5 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C5 crash_share point | 0 | 0 | 0 | EXACT |  |
| C5 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C5 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C5 crash_share p | 1 | 1 | 0 | EXACT |  |
| C5 crash_share n | 21 | 21 | 0 | EXACT |  |
| C5 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 median_ape point | -2.281363503 | -2.281363503 | 0 | EXACT |  |
| C6 median_ape lo | -9.988339127 | -9.988339127 | 0 | EXACT |  |
| C6 median_ape hi | 2.809964824 | 2.809964824 | 0 | EXACT |  |
| C6 median_ape p | 0.2805719428 | 0.2805719428 | 0 | EXACT |  |
| C6 median_ape n | 66 | 66 | 0 | EXACT |  |
| C6 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 median_of_item_diffs | -2.587572297 | -2.587572297 | 0 | EXACT |  |
| C6 share_improved | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| C6 share_worse | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| C6 rnri_exact point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C6 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 rnri_price point | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price lo | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price p | 1 | 1 | 0 | EXACT |  |
| C6 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C6 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 median_signed_all point | -8.520864706 | -8.520864706 | 0 | EXACT |  |
| C6 median_signed_all lo | -16.23083756 | -16.23083756 | 0 | EXACT |  |
| C6 median_signed_all hi | -2.180602489 | -2.180602489 | 0 | EXACT |  |
| C6 median_signed_all p | 0.02059794021 | 0.02059794021 | 0 | EXACT |  |
| C6 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C6 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 per_scan_volume_ape point | -5.865967867 | -5.865967867 | 0 | EXACT |  |
| C6 per_scan_volume_ape lo | -11.77100909 | -11.77100909 | 0 | EXACT |  |
| C6 per_scan_volume_ape hi | 0.6417777862 | 0.6417777862 | 0 | EXACT |  |
| C6 per_scan_volume_ape p | 0.1437856214 | 0.1437856214 | 0 | EXACT |  |
| C6 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C6 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 per_plate_kcal_ape point | -4.275822268 | -4.275822268 | 0 | EXACT |  |
| C6 per_plate_kcal_ape lo | -10.21301767 | -10.21301767 | 0 | EXACT |  |
| C6 per_plate_kcal_ape hi | 0.8486380612 | 0.8486380612 | 0 | EXACT |  |
| C6 per_plate_kcal_ape p | 0.07759224078 | 0.07759224078 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C6 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C6 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C6 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C6 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C6 crash_share point | 0 | 0 | 0 | EXACT |  |
| C6 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C6 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C6 crash_share p | 1 | 1 | 0 | EXACT |  |
| C6 crash_share n | 21 | 21 | 0 | EXACT |  |
| C6 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 median_ape point | 0 | 0 | 0 | EXACT |  |
| C7 median_ape lo | -0.169942181 | -0.169942181 | 0 | EXACT |  |
| C7 median_ape hi | 0 | 0 | 0 | EXACT |  |
| C7 median_ape p | 1 | 1 | 0 | EXACT |  |
| C7 median_ape n | 66 | 66 | 0 | EXACT |  |
| C7 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C7 share_improved | 0.06060606061 | 0.06060606061 | 0 | EXACT |  |
| C7 share_worse | 0.04545454545 | 0.04545454545 | 0 | EXACT |  |
| C7 rnri_exact point | 0.1666666667 | 0.1666666667 | 0 | EXACT |  |
| C7 rnri_exact lo | 0.04761904762 | 0.04761904762 | 0 | EXACT |  |
| C7 rnri_exact hi | 0.28125 | 0.28125 | 0 | EXACT |  |
| C7 rnri_exact p | 0.00899910009 | 0.00899910009 | 0 | EXACT |  |
| C7 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C7 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 rnri_price point | 0.1515151515 | 0.1515151515 | 0 | EXACT |  |
| C7 rnri_price lo | 0.02983977173 | 0.02983977173 | 0 | EXACT |  |
| C7 rnri_price hi | 0.2833333333 | 0.2833333333 | 0 | EXACT |  |
| C7 rnri_price p | 0.02099790021 | 0.02099790021 | 0 | EXACT |  |
| C7 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C7 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 median_signed_all point | 0 | 0 | 0 | EXACT |  |
| C7 median_signed_all lo | -0.008542561716 | -0.008542561716 | 0 | EXACT |  |
| C7 median_signed_all hi | 0.03294604787 | 0.03294604787 | 0 | EXACT |  |
| C7 median_signed_all p | 1 | 1 | 0 | EXACT |  |
| C7 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C7 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 per_scan_volume_ape point | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape lo | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape hi | 0 | 0 | 0 | EXACT |  |
| C7 per_scan_volume_ape p | 1 | 1 | 0 | EXACT |  |
| C7 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C7 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 per_plate_kcal_ape point | -7.981873694 | -7.981873694 | 0 | EXACT |  |
| C7 per_plate_kcal_ape lo | -38.33750168 | -38.33750168 | 0 | EXACT |  |
| C7 per_plate_kcal_ape hi | 3.607301031 | 3.607301031 | 0 | EXACT |  |
| C7 per_plate_kcal_ape p | 0.201179882 | 0.201179882 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C7 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C7 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C7 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C7 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C7 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C7 crash_share point | 0 | 0 | 0 | EXACT |  |
| C7 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C7 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C7 crash_share p | 1 | 1 | 0 | EXACT |  |
| C7 crash_share n | 21 | 21 | 0 | EXACT |  |
| C7 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| C8 median_ape point | 1.036393049 | 1.036393049 | 0 | EXACT |  |
| C8 median_ape lo | -1.552086035 | -1.552086035 | 0 | EXACT |  |
| C8 median_ape hi | 5.333886993 | 5.333886993 | 0 | EXACT |  |
| C8 median_ape n | 66 | 66 | 0 | EXACT |  |
| C9 median_ape point | -3.308284106 | -3.308284106 | 0 | EXACT |  |
| C9 median_ape lo | -9.212080299 | -9.212080299 | 0 | EXACT |  |
| C9 median_ape hi | 1.843732569 | 1.843732569 | 0 | EXACT |  |
| C9 median_ape p | 0.2133786621 | 0.2133786621 | 0 | EXACT |  |
| C9 median_ape n | 66 | 66 | 0 | EXACT |  |
| C9 median_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 median_of_item_diffs | -1.963423713 | -1.963423713 | 0 | EXACT |  |
| C9 share_improved | 0.5909090909 | 0.5909090909 | 0 | EXACT |  |
| C9 share_worse | 0.4090909091 | 0.4090909091 | 0 | EXACT |  |
| C9 rnri_exact point | 0.07575757576 | 0.07575757576 | 0 | EXACT |  |
| C9 rnri_exact lo | -0.01388888889 | -0.01388888889 | 0 | EXACT |  |
| C9 rnri_exact hi | 0.1774193548 | 0.1774193548 | 0 | EXACT |  |
| C9 rnri_exact p | 0.1249875012 | 0.1249875012 | 0 | EXACT |  |
| C9 rnri_exact n | 66 | 66 | 0 | EXACT |  |
| C9 rnri_exact n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 rnri_price point | 0.09090909091 | 0.09090909091 | 0 | EXACT |  |
| C9 rnri_price lo | 0 | 0 | 0 | EXACT |  |
| C9 rnri_price hi | 0.1911764706 | 0.1911764706 | 0 | EXACT |  |
| C9 rnri_price p | 0.06259374063 | 0.06259374063 | 0 | EXACT |  |
| C9 rnri_price n | 66 | 66 | 0 | EXACT |  |
| C9 rnri_price n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 median_signed_all point | -4.638128204 | -4.638128204 | 0 | EXACT |  |
| C9 median_signed_all lo | -9.646101023 | -9.646101023 | 0 | EXACT |  |
| C9 median_signed_all hi | 4.557372338 | 4.557372338 | 0 | EXACT |  |
| C9 median_signed_all p | 0.299570043 | 0.299570043 | 0 | EXACT |  |
| C9 median_signed_all n | 66 | 66 | 0 | EXACT |  |
| C9 median_signed_all n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 per_scan_volume_ape point | 1.186063415 | 1.186063415 | 0 | EXACT |  |
| C9 per_scan_volume_ape lo | -6.204934422 | -6.204934422 | 0 | EXACT |  |
| C9 per_scan_volume_ape hi | 4.828026636 | 4.828026636 | 0 | EXACT |  |
| C9 per_scan_volume_ape p | 0.8257174283 | 0.8257174283 | 0 | EXACT |  |
| C9 per_scan_volume_ape n | 21 | 21 | 0 | EXACT |  |
| C9 per_scan_volume_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 per_plate_kcal_ape point | -2.249403793 | -2.249403793 | 0 | EXACT |  |
| C9 per_plate_kcal_ape lo | -21.34137735 | -21.34137735 | 0 | EXACT |  |
| C9 per_plate_kcal_ape hi | 15.20370671 | 15.20370671 | 0 | EXACT |  |
| C9 per_plate_kcal_ape p | 0.9199080092 | 0.9199080092 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n | 21 | 21 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C9 missed_share_scene_mean n | 21 | 21 | 0 | EXACT |  |
| C9 missed_share_scene_mean n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 extras_per_scene point | -0.09523809524 | -0.09523809524 | 0 | EXACT |  |
| C9 extras_per_scene lo | -0.2857142857 | -0.2857142857 | 0 | EXACT |  |
| C9 extras_per_scene hi | 0.09523809524 | 0.09523809524 | 0 | EXACT |  |
| C9 extras_per_scene p | 0.4451554845 | 0.4451554845 | 0 | EXACT |  |
| C9 extras_per_scene n | 21 | 21 | 0 | EXACT |  |
| C9 extras_per_scene n_scenes | 21 | 21 | 0 | EXACT |  |
| C9 crash_share point | 0 | 0 | 0 | EXACT |  |
| C9 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C9 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C9 crash_share p | 1 | 1 | 0 | EXACT |  |
| C9 crash_share n | 21 | 21 | 0 | EXACT |  |
| C9 crash_share n_scenes | 21 | 21 | 0 | EXACT |  |
| H n_scenes | 21 | 21 | 0 | EXACT |  |
| H1 label | INCONCLUSIVE | INCONCLUSIVE |  | EXACT |  |
| H1 point | -3.308284106 | -3.308284106 | 0 | EXACT |  |
| H1 lo | -9.273818341 | -9.273818341 | 0 | EXACT |  |
| H1 hi | 1.843732569 | 1.843732569 | 0 | EXACT |  |
| H1 N_scenes | 21 | 21 | 0 | EXACT |  |
| H1 underpowered | True | True |  | EXACT |  |
| H2 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H2 point | -2.281363503 | -2.281363503 | 0 | EXACT |  |
| H2 lo | -9.988339127 | -9.988339127 | 0 | EXACT |  |
| H2 hi | 2.809964824 | 2.809964824 | 0 | EXACT |  |
| H2 p | 0.2805719428 | 0.2805719428 | 0 | EXACT |  |
| H2 p_holm | 0.2805719428 | 0.2805719428 | 0 | EXACT |  |
| H3a label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H3a point | 0.2424242424 | 0.2424242424 | 0 | EXACT |  |
| H3a lo | 0.09230769231 | 0.09230769231 | 0 | EXACT |  |
| H3a hi | 0.4054151978 | 0.4054151978 | 0 | EXACT |  |
| H3a p | 0.004199580042 | 0.004199580042 | 0 | EXACT |  |
| H3a p_holm | 0.01679832017 | 0.01679832017 | 0 | EXACT |  |
| H4 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H4 point | 0.1515151515 | 0.1515151515 | 0 | EXACT |  |
| H4 lo | 0.02983977173 | 0.02983977173 | 0 | EXACT |  |
| H4 hi | 0.2833333333 | 0.2833333333 | 0 | EXACT |  |
| H4 p | 0.02099790021 | 0.02099790021 | 0 | EXACT |  |
| H4 p_holm | 0.06299370063 | 0.06299370063 | 0 | EXACT |  |
| H5 label | NOT SHOWN | NOT SHOWN |  | EXACT |  |
| H5 point | -10.23127749 | -10.23127749 | 0 | EXACT |  |
| H5 lo | -44.90943271 | -44.90943271 | 0 | EXACT |  |
| H5 hi | 1.919853959 | 1.919853959 | 0 | EXACT |  |
| H5 p | 0.08739126087 | 0.08739126087 | 0 | EXACT |  |
| H5 p_holm | 0.1747825217 | 0.1747825217 | 0 | EXACT |  |
| H3b label | HARM POSSIBLE | HARM POSSIBLE |  | EXACT |  |
| H3b upper | 2.068881904 | 2.068881904 | 0 | EXACT |  |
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
| sens S4_no_mesh_in_old_pool BASE point | 13.30884017 | 13.30884017 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool BASE lo | 9.815992942 | 9.815992942 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool BASE hi | 18.88847321 | 18.88847321 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool FROZEN1 point | 10.00055607 | 10.00055607 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool FROZEN1 lo | 6.292778509 | 6.292778509 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool FROZEN1 hi | 15.26233419 | 15.26233419 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired point | -3.308284106 | -3.308284106 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired lo | -9.273818341 | -9.273818341 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired hi | 1.843732569 | 1.843732569 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired p | 0.2095790421 | 0.2095790421 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired n | 66 | 66 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S4_no_mesh_in_old_pool n_items | 66 | 66 | 0 | EXACT |  |
| sens S5_convex BASE point | 10.24829452 | 10.24829452 | 0 | EXACT |  |
| sens S5_convex BASE lo | 6.008292772 | 6.008292772 | 0 | EXACT |  |
| sens S5_convex BASE hi | 14.62213854 | 14.62213854 | 0 | EXACT |  |
| sens S5_convex FROZEN1 point | 9.797544834 | 9.797544834 | 0 | EXACT |  |
| sens S5_convex FROZEN1 lo | 4.907682009 | 4.907682009 | 0 | EXACT |  |
| sens S5_convex FROZEN1 hi | 14.69237357 | 14.69237357 | 0 | EXACT |  |
| sens S5_convex paired point | -0.4507496906 | -0.4507496906 | 0 | EXACT |  |
| sens S5_convex paired lo | -5.429006952 | -5.429006952 | 0 | EXACT |  |
| sens S5_convex paired hi | 3.789252062 | 3.789252062 | 0 | EXACT |  |
| sens S5_convex paired p | 0.6375362464 | 0.6375362464 | 0 | EXACT |  |
| sens S5_convex paired n | 33 | 33 | 0 | EXACT |  |
| sens S5_convex paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S5_convex n_items | 33 | 33 | 0 | EXACT |  |
| sens S5_concave BASE point | 20.16218621 | 20.16218621 | 0 | EXACT |  |
| sens S5_concave BASE lo | 11.81764883 | 11.81764883 | 0 | EXACT |  |
| sens S5_concave BASE hi | 30.74414691 | 30.74414691 | 0 | EXACT |  |
| sens S5_concave FROZEN1 point | 12.30837637 | 12.30837637 | 0 | EXACT |  |
| sens S5_concave FROZEN1 lo | 5.643055648 | 5.643055648 | 0 | EXACT |  |
| sens S5_concave FROZEN1 hi | 16.71190576 | 16.71190576 | 0 | EXACT |  |
| sens S5_concave paired point | -7.853809843 | -7.853809843 | 0 | EXACT |  |
| sens S5_concave paired lo | -18.07207961 | -18.07207961 | 0 | EXACT |  |
| sens S5_concave paired hi | 2.205672034 | 2.205672034 | 0 | EXACT |  |
| sens S5_concave paired p | 0.1561843816 | 0.1561843816 | 0 | EXACT |  |
| sens S5_concave paired n | 33 | 33 | 0 | EXACT |  |
| sens S5_concave paired n_scenes | 18 | 18 | 0 | EXACT |  |
| sens S5_concave n_items | 33 | 33 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE point | 13.30884017 | 13.30884017 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE lo | 9.815992942 | 9.815992942 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE hi | 18.88847321 | 18.88847321 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 point | 10.00055607 | 10.00055607 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 lo | 6.292778509 | 6.292778509 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 hi | 15.26233419 | 15.26233419 | 0 | EXACT |  |
| sens S6_recipe_v1 paired point | -3.308284106 | -3.308284106 | 0 | EXACT |  |
| sens S6_recipe_v1 paired lo | -9.273818341 | -9.273818341 | 0 | EXACT |  |
| sens S6_recipe_v1 paired hi | 1.843732569 | 1.843732569 | 0 | EXACT |  |
| sens S6_recipe_v1 paired p | 0.2095790421 | 0.2095790421 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n | 66 | 66 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S6_recipe_v1 n_items | 66 | 66 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE point | 32.02833018 | 32.02833018 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE lo | 18.59684971 | 18.59684971 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE hi | 66.7064854 | 66.7064854 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 point | 21.7970527 | 21.7970527 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 lo | 5.700853382 | 5.700853382 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 hi | 31.53357253 | 31.53357253 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired point | -10.23127749 | -10.23127749 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired lo | -44.90943271 | -44.90943271 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired hi | 1.919853959 | 1.919853959 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired p | 0.08739126087 | 0.08739126087 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n | 21 | 21 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n_scenes | 21 | 21 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes n_scenes | 21 | 21 | 0 | EXACT |  |

## Official quantities not computed (or not matched) by the blind scorer

| official quantity | official value | reason |
|---|---|---|
| sens S3_fresh_families | {} (empty in the official summary) | official empty |
| sens S3_seen_families | {} (empty in the official summary) | official empty |

## Blind quantities the official summary lacks

218 blind records have no counterpart in the official summary; by section and statistic (number of records):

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
| B2 | vol_ape_median__family_clustered | 9 |
| B2 C1 | rnri_exact_delta__family_clustered | 1 |
| B2 C1 | rnri_price_delta__family_clustered | 1 |
| B2 C1 | vol_ape_median_delta__family_clustered | 1 |
| B2 C2 | rnri_exact_delta__family_clustered | 1 |
| B2 C2 | rnri_price_delta__family_clustered | 1 |
| B2 C2 | vol_ape_median_delta__family_clustered | 1 |
| B2 C3 | rnri_exact_delta__family_clustered | 1 |
| B2 C3 | rnri_price_delta__family_clustered | 1 |
| B2 C3 | vol_ape_median_delta__family_clustered | 1 |
| B2 C4 | rnri_exact_delta__family_clustered | 1 |
| B2 C4 | rnri_price_delta__family_clustered | 1 |
| B2 C4 | vol_ape_median_delta__family_clustered | 1 |
| B2 C5 | rnri_exact_delta__family_clustered | 1 |
| B2 C5 | rnri_price_delta__family_clustered | 1 |
| B2 C5 | vol_ape_median_delta__family_clustered | 1 |
| B2 C6 | rnri_exact_delta__family_clustered | 1 |
| B2 C6 | rnri_price_delta__family_clustered | 1 |
| B2 C6 | vol_ape_median_delta__family_clustered | 1 |
| B2 C7 | rnri_exact_delta__family_clustered | 1 |
| B2 C7 | rnri_price_delta__family_clustered | 1 |
| B2 C7 | vol_ape_median_delta__family_clustered | 1 |
| B2 C9 (not registered) | rnri_exact_delta__family_clustered | 1 |
| B2 C9 (not registered) | rnri_price_delta__family_clustered | 1 |
| B2 C9 (not registered) | vol_ape_median_delta__family_clustered | 1 |
| B9.2 | extra_volume_share_mean | 9 |

