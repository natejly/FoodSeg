# compare: official SEALED summary against the blind recomputation

Official: `/home/nate/data/foodseg_par/blindscore/sealed/main/summary.json`; blind: `results/par_blindscore/sealed/blind.json` (frozen scorer, seed 0, B = 10000); interval ends and p-values are judged MC against the spread of the blind value over 21 seeds (0 and 1..20).

**Counts: EXACT 1227, MC 0, DIFFERENT 0** over 1227 compared numbers, labels and flags (1198 numbers, 29 labels / flags / booleans).

Largest absolute difference among the EXACT numbers: 1.56e-17 (EXACT means <= 1e-9 max(1, |official|)).
Coverage: the official summary has 1227 leaves (numbers, labels, flags; `B`, `arms` and the prose list `mismatches` left out); 1227 are compared, 0 are listed below as not computed; 1227 - 1227 - 0 = 0 (0: no leaf is dropped silently).
Scale of the bootstrap noise, from the blind run itself: over 780 interval ends the spread (max - min) across 21 seeds has median 0.0612 and maximum 2.6; agreement of the official interval ends to <= 1e-9 therefore means the same resamples, not a coincidence.

## Every compared quantity (official | blind | absolute difference | verdict)

| quantity | official | blind | abs diff | verdict | note |
|---|---|---|---|---|---|
| abs BASE n_items | 1209 | 1209 | 0 | EXACT |  |
| abs BASE n_scenes | 285 | 285 | 0 | EXACT |  |
| abs BASE median_ape point | 24.67529756 | 24.67529756 | 0 | EXACT |  |
| abs BASE median_ape lo | 22.63870006 | 22.63870006 | 0 | EXACT |  |
| abs BASE median_ape hi | 26.4651574 | 26.4651574 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered point | 24.67529756 | 24.67529756 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered lo | 18.1644863 | 18.1644863 | 0 | EXACT |  |
| abs BASE median_ape_family_clustered hi | 33.54988289 | 33.54988289 | 0 | EXACT |  |
| abs BASE median_signed_found point | 21.27632992 | 21.27632992 | 0 | EXACT |  |
| abs BASE median_signed_found lo | 18.82396953 | 18.82396953 | 0 | EXACT |  |
| abs BASE median_signed_found hi | 23.96877459 | 23.96877459 | 0 | EXACT |  |
| abs BASE median_signed_all point | 21.24597577 | 21.24597577 | 0 | EXACT |  |
| abs BASE median_signed_all lo | 18.77149124 | 18.77149124 | 0 | EXACT |  |
| abs BASE median_signed_all hi | 23.96687523 | 23.96687523 | 0 | EXACT |  |
| abs BASE missed_share_items | 0.0008271298594 | 0.0008271298594 | 7.81e-18 | EXACT |  |
| abs BASE share_ape_le_10 | 0.2382133995 | 0.2382133995 | 0 | EXACT |  |
| abs BASE mean_ape_cap100 | 34.0749029 | 34.0749029 | 0 | EXACT |  |
| abs BASE p90_ape | 100.0482164 | 100.0482164 | 0 | EXACT |  |
| abs BASE rnri_exact point | 0.147229115 | 0.147229115 | 0 | EXACT |  |
| abs BASE rnri_exact lo | 0.1230513599 | 0.1230513599 | 0 | EXACT |  |
| abs BASE rnri_exact hi | 0.1730773175 | 0.1730773175 | 0 | EXACT |  |
| abs BASE rnri_price point | 0.1803143093 | 0.1803143093 | 0 | EXACT |  |
| abs BASE rnri_price lo | 0.1546039578 | 0.1546039578 | 0 | EXACT |  |
| abs BASE rnri_price hi | 0.2071624663 | 0.2071624663 | 0 | EXACT |  |
| abs BASE name_acc_found_exact point | 0.1473509934 | 0.1473509934 | 0 | EXACT |  |
| abs BASE name_acc_found_exact lo | 0.1231398729 | 0.1231398729 | 0 | EXACT |  |
| abs BASE name_acc_found_exact hi | 0.1731608941 | 0.1731608941 | 0 | EXACT |  |
| abs BASE name_acc_found_price point | 0.1804635762 | 0.1804635762 | 0 | EXACT |  |
| abs BASE name_acc_found_price lo | 0.1547809557 | 0.1547809557 | 0 | EXACT |  |
| abs BASE name_acc_found_price hi | 0.2074011921 | 0.2074011921 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape point | 18.6781526 | 18.6781526 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape lo | 16.78990469 | 16.78990469 | 0 | EXACT |  |
| abs BASE per_scan_volume_ape hi | 21.38702135 | 21.38702135 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape point | 37.22377691 | 37.22377691 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape lo | 27.10589765 | 27.10589765 | 0 | EXACT |  |
| abs BASE per_plate_kcal_ape hi | 46.41441695 | 46.41441695 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed point | -17.48780647 | -17.48780647 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed lo | -29.06233588 | -29.06233588 | 0 | EXACT |  |
| abs BASE per_plate_kcal_signed hi | -9.254450965 | -9.254450965 | 0 | EXACT |  |
| abs BASE extras_per_scene | 0.4631578947 | 0.4631578947 | 0 | EXACT |  |
| abs BASE missed_share_scene_mean | 0.0008771929825 | 0.0008771929825 | 0 | EXACT |  |
| abs BASE crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs BASE extra_volume_share_mean | 0.03500864514 | 0.03500864514 | 0 | EXACT |  |
| abs BASE runtime_s_median | 56.2 | 56.2 | 0 | EXACT |  |
| abs CAP n_items | 1209 | 1209 | 0 | EXACT |  |
| abs CAP n_scenes | 285 | 285 | 0 | EXACT |  |
| abs CAP median_ape point | 19.13552584 | 19.13552584 | 0 | EXACT |  |
| abs CAP median_ape lo | 17.55038583 | 17.55038583 | 0 | EXACT |  |
| abs CAP median_ape hi | 21.22195763 | 21.22195763 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered point | 19.13552584 | 19.13552584 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered lo | 14.19837658 | 14.19837658 | 0 | EXACT |  |
| abs CAP median_ape_family_clustered hi | 26.77137467 | 26.77137467 | 0 | EXACT |  |
| abs CAP median_signed_found point | 13.51573264 | 13.51573264 | 0 | EXACT |  |
| abs CAP median_signed_found lo | 11.28302873 | 11.28302873 | 0 | EXACT |  |
| abs CAP median_signed_found hi | 15.89659956 | 15.89659956 | 0 | EXACT |  |
| abs CAP median_signed_all point | 13.51396207 | 13.51396207 | 0 | EXACT |  |
| abs CAP median_signed_all lo | 11.19024287 | 11.19024287 | 0 | EXACT |  |
| abs CAP median_signed_all hi | 15.88153423 | 15.88153423 | 0 | EXACT |  |
| abs CAP missed_share_items | 0.0008271298594 | 0.0008271298594 | 7.81e-18 | EXACT |  |
| abs CAP share_ape_le_10 | 0.3085194376 | 0.3085194376 | 0 | EXACT |  |
| abs CAP mean_ape_cap100 | 29.85925096 | 29.85925096 | 0 | EXACT |  |
| abs CAP p90_ape | 83.24502417 | 83.24502417 | 0 | EXACT |  |
| abs CAP rnri_exact point | 0.1439205955 | 0.1439205955 | 0 | EXACT |  |
| abs CAP rnri_exact lo | 0.1202688622 | 0.1202688622 | 0 | EXACT |  |
| abs CAP rnri_exact hi | 0.1691422221 | 0.1691422221 | 0 | EXACT |  |
| abs CAP rnri_price point | 0.1679073615 | 0.1679073615 | 0 | EXACT |  |
| abs CAP rnri_price lo | 0.1435522133 | 0.1435522133 | 0 | EXACT |  |
| abs CAP rnri_price hi | 0.194751057 | 0.194751057 | 0 | EXACT |  |
| abs CAP name_acc_found_exact point | 0.1440397351 | 0.1440397351 | 0 | EXACT |  |
| abs CAP name_acc_found_exact lo | 0.1204316741 | 0.1204316741 | 0 | EXACT |  |
| abs CAP name_acc_found_exact hi | 0.169291749 | 0.169291749 | 0 | EXACT |  |
| abs CAP name_acc_found_price point | 0.1680463576 | 0.1680463576 | 0 | EXACT |  |
| abs CAP name_acc_found_price lo | 0.1436873517 | 0.1436873517 | 0 | EXACT |  |
| abs CAP name_acc_found_price hi | 0.1949152542 | 0.1949152542 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape point | 14.12802626 | 14.12802626 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape lo | 11.88997212 | 11.88997212 | 0 | EXACT |  |
| abs CAP per_scan_volume_ape hi | 15.6076078 | 15.6076078 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape point | 43.17354454 | 43.17354454 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape lo | 35.35325905 | 35.35325905 | 0 | EXACT |  |
| abs CAP per_plate_kcal_ape hi | 48.14498566 | 48.14498566 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed point | -24.58430642 | -24.58430642 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed lo | -41.4188901 | -41.4188901 | 0 | EXACT |  |
| abs CAP per_plate_kcal_signed hi | -19.88479603 | -19.88479603 | 0 | EXACT |  |
| abs CAP extras_per_scene | 0.6771929825 | 0.6771929825 | 0 | EXACT |  |
| abs CAP missed_share_scene_mean | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| abs CAP crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs CAP extra_volume_share_mean | 0.04064015039 | 0.04064015039 | 0 | EXACT |  |
| abs CAP runtime_s_median | 83.5 | 83.5 | 0 | EXACT |  |
| abs FROZEN1 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs FROZEN1 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs FROZEN1 median_ape point | 19.5964241 | 19.5964241 | 0 | EXACT |  |
| abs FROZEN1 median_ape lo | 17.81591269 | 17.81591269 | 0 | EXACT |  |
| abs FROZEN1 median_ape hi | 21.81057006 | 21.81057006 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered point | 19.5964241 | 19.5964241 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered lo | 14.5210777 | 14.5210777 | 0 | EXACT |  |
| abs FROZEN1 median_ape_family_clustered hi | 27.27953535 | 27.27953535 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found point | 15.19408102 | 15.19408102 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found lo | 12.98093678 | 12.98093678 | 0 | EXACT |  |
| abs FROZEN1 median_signed_found hi | 17.56581016 | 17.56581016 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all point | 15.16748605 | 15.16748605 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all lo | 12.81568307 | 12.81568307 | 0 | EXACT |  |
| abs FROZEN1 median_signed_all hi | 17.5383564 | 17.5383564 | 0 | EXACT |  |
| abs FROZEN1 missed_share_items | 0.001654259719 | 0.001654259719 | 1.56e-17 | EXACT |  |
| abs FROZEN1 share_ape_le_10 | 0.2977667494 | 0.2977667494 | 0 | EXACT |  |
| abs FROZEN1 mean_ape_cap100 | 30.15111948 | 30.15111948 | 0 | EXACT |  |
| abs FROZEN1 p90_ape | 83.8481906 | 83.8481906 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact point | 0.2845326716 | 0.2845326716 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact lo | 0.2576985413 | 0.2576985413 | 0 | EXACT |  |
| abs FROZEN1 rnri_exact hi | 0.3113439773 | 0.3113439773 | 0 | EXACT |  |
| abs FROZEN1 rnri_price point | 0.3895781638 | 0.3895781638 | 0 | EXACT |  |
| abs FROZEN1 rnri_price lo | 0.3605884214 | 0.3605884214 | 0 | EXACT |  |
| abs FROZEN1 rnri_price hi | 0.418782624 | 0.418782624 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact point | 0.2850041425 | 0.2850041425 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact lo | 0.2581686421 | 0.2581686421 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_exact hi | 0.3120460098 | 0.3120460098 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price point | 0.3902236951 | 0.3902236951 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price lo | 0.3609271523 | 0.3609271523 | 0 | EXACT |  |
| abs FROZEN1 name_acc_found_price hi | 0.4193817878 | 0.4193817878 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape point | 14.0732156 | 14.0732156 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape lo | 12.20791802 | 12.20791802 | 0 | EXACT |  |
| abs FROZEN1 per_scan_volume_ape hi | 16.08389719 | 16.08389719 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape point | 23.34985111 | 23.34985111 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape lo | 20.72326042 | 20.72326042 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_ape hi | 28.63039757 | 28.63039757 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed point | -2.585790435 | -2.585790435 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed lo | -12.05056045 | -12.05056045 | 0 | EXACT |  |
| abs FROZEN1 per_plate_kcal_signed hi | 7.619823275 | 7.619823275 | 0 | EXACT |  |
| abs FROZEN1 extras_per_scene | 0.3964912281 | 0.3964912281 | 0 | EXACT |  |
| abs FROZEN1 missed_share_scene_mean | 0.001461988304 | 0.001461988304 | 0 | EXACT |  |
| abs FROZEN1 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs FROZEN1 extra_volume_share_mean | 0.02204776759 | 0.02204776759 | 0 | EXACT |  |
| abs FROZEN1 runtime_s_median | 175.5 | 175.5 | 0 | EXACT |  |
| abs GTM_T0 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs GTM_T0 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs GTM_T0 median_ape point | 25.35808141 | 25.35808141 | 0 | EXACT |  |
| abs GTM_T0 median_ape lo | 22.98627435 | 22.98627435 | 0 | EXACT |  |
| abs GTM_T0 median_ape hi | 27.67254576 | 27.67254576 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered point | 25.35808141 | 25.35808141 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered lo | 18.54244433 | 18.54244433 | 0 | EXACT |  |
| abs GTM_T0 median_ape_family_clustered hi | 34.56147934 | 34.56147934 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found point | 24.16466872 | 24.16466872 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found lo | 21.9236385 | 21.9236385 | 0 | EXACT |  |
| abs GTM_T0 median_signed_found hi | 26.79287699 | 26.79287699 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all point | 24.16466872 | 24.16466872 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all lo | 21.9236385 | 21.9236385 | 0 | EXACT |  |
| abs GTM_T0 median_signed_all hi | 26.79287699 | 26.79287699 | 0 | EXACT |  |
| abs GTM_T0 missed_share_items | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 share_ape_le_10 | 0.2224979322 | 0.2224979322 | 0 | EXACT |  |
| abs GTM_T0 mean_ape_cap100 | 34.66490838 | 34.66490838 | 0 | EXACT |  |
| abs GTM_T0 p90_ape | 105.7595381 | 105.7595381 | 0 | EXACT |  |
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
| abs GTM_T0 per_scan_volume_ape point | 20.38605861 | 20.38605861 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape lo | 18.97856317 | 18.97856317 | 0 | EXACT |  |
| abs GTM_T0 per_scan_volume_ape hi | 22.83027183 | 22.83027183 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape point | 16.71734212 | 16.71734212 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape lo | 10.16034976 | 10.16034976 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_ape hi | 24.12861259 | 24.12861259 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed point | 6.945079408 | 6.945079408 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed lo | 1.326442567 | 1.326442567 | 0 | EXACT |  |
| abs GTM_T0 per_plate_kcal_signed hi | 13.7328102 | 13.7328102 | 0 | EXACT |  |
| abs GTM_T0 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 missed_share_scene_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T0 runtime_s_median | 59.9 | 59.9 | 0 | EXACT |  |
| abs GTM_T2 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs GTM_T2 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs GTM_T2 median_ape point | 19.65926891 | 19.65926891 | 0 | EXACT |  |
| abs GTM_T2 median_ape lo | 17.23470933 | 17.23470933 | 0 | EXACT |  |
| abs GTM_T2 median_ape hi | 21.97299171 | 21.97299171 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered point | 19.65926891 | 19.65926891 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered lo | 14.40294514 | 14.40294514 | 0 | EXACT |  |
| abs GTM_T2 median_ape_family_clustered hi | 27.00932213 | 27.00932213 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found point | 16.78432306 | 16.78432306 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found lo | 14.94097421 | 14.94097421 | 0 | EXACT |  |
| abs GTM_T2 median_signed_found hi | 19.73768173 | 19.73768173 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all point | 16.777465 | 16.777465 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all lo | 14.93901115 | 14.93901115 | 0 | EXACT |  |
| abs GTM_T2 median_signed_all hi | 19.70010755 | 19.70010755 | 0 | EXACT |  |
| abs GTM_T2 missed_share_items | 0.0008271298594 | 0.0008271298594 | 7.81e-18 | EXACT |  |
| abs GTM_T2 share_ape_le_10 | 0.2837055418 | 0.2837055418 | 0 | EXACT |  |
| abs GTM_T2 mean_ape_cap100 | 30.16458094 | 30.16458094 | 0 | EXACT |  |
| abs GTM_T2 p90_ape | 85.01315893 | 85.01315893 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact point | 0.9991728701 | 0.9991728701 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact lo | 0.9974640744 | 0.9974640744 | 0 | EXACT |  |
| abs GTM_T2 rnri_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 rnri_price point | 0.9991728701 | 0.9991728701 | 0 | EXACT |  |
| abs GTM_T2 rnri_price lo | 0.9974640744 | 0.9974640744 | 0 | EXACT |  |
| abs GTM_T2 rnri_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_exact hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price point | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price lo | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 name_acc_found_price hi | 1 | 1 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape point | 15.11940883 | 15.11940883 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape lo | 12.66119562 | 12.66119562 | 0 | EXACT |  |
| abs GTM_T2 per_scan_volume_ape hi | 17.08441357 | 17.08441357 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape point | 16.89340936 | 16.89340936 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape lo | 12.44637734 | 12.44637734 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_ape hi | 22.70806253 | 22.70806253 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed point | 1.786094617 | 1.786094617 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed lo | -3.647174253 | -3.647174253 | 0 | EXACT |  |
| abs GTM_T2 per_plate_kcal_signed hi | 12.44637734 | 12.44637734 | 0 | EXACT |  |
| abs GTM_T2 extras_per_scene | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 missed_share_scene_mean | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| abs GTM_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 extra_volume_share_mean | 0 | 0 | 0 | EXACT |  |
| abs GTM_T2 runtime_s_median | 90 | 90 | 0 | EXACT |  |
| abs NAM8 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs NAM8 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs NAM8 median_ape point | 19.46647931 | 19.46647931 | 0 | EXACT |  |
| abs NAM8 median_ape lo | 17.74329958 | 17.74329958 | 0 | EXACT |  |
| abs NAM8 median_ape hi | 21.7561941 | 21.7561941 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered point | 19.46647931 | 19.46647931 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered lo | 14.61879035 | 14.61879035 | 0 | EXACT |  |
| abs NAM8 median_ape_family_clustered hi | 27.11869772 | 27.11869772 | 0 | EXACT |  |
| abs NAM8 median_signed_found point | 15.16520683 | 15.16520683 | 0 | EXACT |  |
| abs NAM8 median_signed_found lo | 12.82726888 | 12.82726888 | 0 | EXACT |  |
| abs NAM8 median_signed_found hi | 17.51868689 | 17.51868689 | 0 | EXACT |  |
| abs NAM8 median_signed_all point | 15.0637849 | 15.0637849 | 0 | EXACT |  |
| abs NAM8 median_signed_all lo | 12.78718123 | 12.78718123 | 0 | EXACT |  |
| abs NAM8 median_signed_all hi | 17.3489234 | 17.3489234 | 0 | EXACT |  |
| abs NAM8 missed_share_items | 0.001654259719 | 0.001654259719 | 1.56e-17 | EXACT |  |
| abs NAM8 share_ape_le_10 | 0.3019023987 | 0.3019023987 | 0 | EXACT |  |
| abs NAM8 mean_ape_cap100 | 30.17851144 | 30.17851144 | 0 | EXACT |  |
| abs NAM8 p90_ape | 84.17488336 | 84.17488336 | 0 | EXACT |  |
| abs NAM8 rnri_exact point | 0.2373862696 | 0.2373862696 | 0 | EXACT |  |
| abs NAM8 rnri_exact lo | 0.2078132591 | 0.2078132591 | 0 | EXACT |  |
| abs NAM8 rnri_exact hi | 0.2689776214 | 0.2689776214 | 0 | EXACT |  |
| abs NAM8 rnri_price point | 0.270471464 | 0.270471464 | 0 | EXACT |  |
| abs NAM8 rnri_price lo | 0.2402273169 | 0.2402273169 | 0 | EXACT |  |
| abs NAM8 rnri_price hi | 0.3023635226 | 0.3023635226 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact point | 0.2377796189 | 0.2377796189 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact lo | 0.2080867677 | 0.2080867677 | 0 | EXACT |  |
| abs NAM8 name_acc_found_exact hi | 0.2694859038 | 0.2694859038 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price point | 0.2709196355 | 0.2709196355 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price lo | 0.2406011961 | 0.2406011961 | 0 | EXACT |  |
| abs NAM8 name_acc_found_price hi | 0.3029568986 | 0.3029568986 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape point | 14.46509288 | 14.46509288 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape lo | 12.70883855 | 12.70883855 | 0 | EXACT |  |
| abs NAM8 per_scan_volume_ape hi | 16.19643684 | 16.19643684 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape point | 37.46036593 | 37.46036593 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape lo | 27.94859707 | 27.94859707 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_ape hi | 43.31116616 | 43.31116616 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed point | -21.04479717 | -21.04479717 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed lo | -33.87401351 | -33.87401351 | 0 | EXACT |  |
| abs NAM8 per_plate_kcal_signed hi | -9.855952798 | -9.855952798 | 0 | EXACT |  |
| abs NAM8 extras_per_scene | 0.4105263158 | 0.4105263158 | 0 | EXACT |  |
| abs NAM8 missed_share_scene_mean | 0.001461988304 | 0.001461988304 | 0 | EXACT |  |
| abs NAM8 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs NAM8 extra_volume_share_mean | 0.03232780788 | 0.03232780788 | 0 | EXACT |  |
| abs NAM8 runtime_s_median | 136.2 | 136.2 | 0 | EXACT |  |
| abs ORN_T0 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs ORN_T0 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs ORN_T0 median_ape point | 24.87513351 | 24.87513351 | 0 | EXACT |  |
| abs ORN_T0 median_ape lo | 23.03575659 | 23.03575659 | 0 | EXACT |  |
| abs ORN_T0 median_ape hi | 27.24824899 | 27.24824899 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered point | 24.87513351 | 24.87513351 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered lo | 18.17301136 | 18.17301136 | 0 | EXACT |  |
| abs ORN_T0 median_ape_family_clustered hi | 33.89333969 | 33.89333969 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found point | 22.86343004 | 22.86343004 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found lo | 19.98128183 | 19.98128183 | 0 | EXACT |  |
| abs ORN_T0 median_signed_found hi | 24.80992284 | 24.80992284 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all point | 22.83254565 | 22.83254565 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all lo | 19.88664178 | 19.88664178 | 0 | EXACT |  |
| abs ORN_T0 median_signed_all hi | 24.77985715 | 24.77985715 | 0 | EXACT |  |
| abs ORN_T0 missed_share_items | 0.0008271298594 | 0.0008271298594 | 7.81e-18 | EXACT |  |
| abs ORN_T0 share_ape_le_10 | 0.2373862696 | 0.2373862696 | 0 | EXACT |  |
| abs ORN_T0 mean_ape_cap100 | 34.26534988 | 34.26534988 | 0 | EXACT |  |
| abs ORN_T0 p90_ape | 100.0566892 | 100.0566892 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact point | 0.935483871 | 0.935483871 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact lo | 0.9160670011 | 0.9160670011 | 0 | EXACT |  |
| abs ORN_T0 rnri_exact hi | 0.954211615 | 0.954211615 | 0 | EXACT |  |
| abs ORN_T0 rnri_price point | 0.9404466501 | 0.9404466501 | 0 | EXACT |  |
| abs ORN_T0 rnri_price lo | 0.9214112197 | 0.9214112197 | 0 | EXACT |  |
| abs ORN_T0 rnri_price hi | 0.9583673469 | 0.9583673469 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact point | 0.9362582781 | 0.9362582781 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact lo | 0.9167360533 | 0.9167360533 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_exact hi | 0.9548128025 | 0.9548128025 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price point | 0.9412251656 | 0.9412251656 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price lo | 0.9222386748 | 0.9222386748 | 0 | EXACT |  |
| abs ORN_T0 name_acc_found_price hi | 0.9590842365 | 0.9590842365 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape point | 18.72005123 | 18.72005123 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape lo | 17.07970633 | 17.07970633 | 0 | EXACT |  |
| abs ORN_T0 per_scan_volume_ape hi | 21.7478721 | 21.7478721 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape point | 15.48926919 | 15.48926919 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape lo | 11.5964082 | 11.5964082 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_ape hi | 22.87913261 | 22.87913261 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed point | 6.005990299 | 6.005990299 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed lo | 0.8225042554 | 0.8225042554 | 0 | EXACT |  |
| abs ORN_T0 per_plate_kcal_signed hi | 12.20797813 | 12.20797813 | 0 | EXACT |  |
| abs ORN_T0 extras_per_scene | 0.2912280702 | 0.2912280702 | 0 | EXACT |  |
| abs ORN_T0 missed_share_scene_mean | 0.0008771929825 | 0.0008771929825 | 0 | EXACT |  |
| abs ORN_T0 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T0 extra_volume_share_mean | 0.01972540452 | 0.01972540452 | 0 | EXACT |  |
| abs ORN_T0 runtime_s_median | 73.1 | 73.1 | 0 | EXACT |  |
| abs ORN_T2 n_items | 1209 | 1209 | 0 | EXACT |  |
| abs ORN_T2 n_scenes | 285 | 285 | 0 | EXACT |  |
| abs ORN_T2 median_ape point | 19.63974915 | 19.63974915 | 0 | EXACT |  |
| abs ORN_T2 median_ape lo | 17.83049272 | 17.83049272 | 0 | EXACT |  |
| abs ORN_T2 median_ape hi | 21.80992895 | 21.80992895 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered point | 19.63974915 | 19.63974915 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered lo | 14.78837983 | 14.78837983 | 0 | EXACT |  |
| abs ORN_T2 median_ape_family_clustered hi | 27.2782766 | 27.2782766 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found point | 15.49457422 | 15.49457422 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found lo | 13.19323331 | 13.19323331 | 0 | EXACT |  |
| abs ORN_T2 median_signed_found hi | 17.63288684 | 17.63288684 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all point | 15.42578772 | 15.42578772 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all lo | 13.1316054 | 13.1316054 | 0 | EXACT |  |
| abs ORN_T2 median_signed_all hi | 17.5919247 | 17.5919247 | 0 | EXACT |  |
| abs ORN_T2 missed_share_items | 0.001654259719 | 0.001654259719 | 1.56e-17 | EXACT |  |
| abs ORN_T2 share_ape_le_10 | 0.2977667494 | 0.2977667494 | 0 | EXACT |  |
| abs ORN_T2 mean_ape_cap100 | 30.17003288 | 30.17003288 | 0 | EXACT |  |
| abs ORN_T2 p90_ape | 83.8481906 | 83.8481906 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact point | 0.9445822994 | 0.9445822994 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact lo | 0.9272727273 | 0.9272727273 | 0 | EXACT |  |
| abs ORN_T2 rnri_exact hi | 0.9610169492 | 0.9610169492 | 0 | EXACT |  |
| abs ORN_T2 rnri_price point | 0.9511993383 | 0.9511993383 | 0 | EXACT |  |
| abs ORN_T2 rnri_price lo | 0.9351699762 | 0.9351699762 | 0 | EXACT |  |
| abs ORN_T2 rnri_price hi | 0.9663872602 | 0.9663872602 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact point | 0.9461474731 | 0.9461474731 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact lo | 0.9289891395 | 0.9289891395 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_exact hi | 0.9624801183 | 0.9624801183 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price point | 0.9527754764 | 0.9527754764 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price lo | 0.9367813701 | 0.9367813701 | 0 | EXACT |  |
| abs ORN_T2 name_acc_found_price hi | 0.9677145285 | 0.9677145285 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape point | 14.11495497 | 14.11495497 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape lo | 12.38412426 | 12.38412426 | 0 | EXACT |  |
| abs ORN_T2 per_scan_volume_ape hi | 16.08591914 | 16.08591914 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape point | 16.03395669 | 16.03395669 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape lo | 12.43265694 | 12.43265694 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_ape hi | 23.03635676 | 23.03635676 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed point | 0.9121696662 | 0.9121696662 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed lo | -4.669590939 | -4.669590939 | 0 | EXACT |  |
| abs ORN_T2 per_plate_kcal_signed hi | 8.165838764 | 8.165838764 | 0 | EXACT |  |
| abs ORN_T2 extras_per_scene | 0.3929824561 | 0.3929824561 | 0 | EXACT |  |
| abs ORN_T2 missed_share_scene_mean | 0.001461988304 | 0.001461988304 | 0 | EXACT |  |
| abs ORN_T2 crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs ORN_T2 extra_volume_share_mean | 0.02185811928 | 0.02185811928 | 0 | EXACT |  |
| abs ORN_T2 runtime_s_median | 100 | 100 | 0 | EXACT |  |
| abs SEG n_items | 1209 | 1209 | 0 | EXACT |  |
| abs SEG n_scenes | 285 | 285 | 0 | EXACT |  |
| abs SEG median_ape point | 24.90050284 | 24.90050284 | 0 | EXACT |  |
| abs SEG median_ape lo | 23.15105069 | 23.15105069 | 0 | EXACT |  |
| abs SEG median_ape hi | 27.65941551 | 27.65941551 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered point | 24.90050284 | 24.90050284 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered lo | 18.20225206 | 18.20225206 | 0 | EXACT |  |
| abs SEG median_ape_family_clustered hi | 34.03651281 | 34.03651281 | 0 | EXACT |  |
| abs SEG median_signed_found point | 22.98332647 | 22.98332647 | 0 | EXACT |  |
| abs SEG median_signed_found lo | 20.10897467 | 20.10897467 | 0 | EXACT |  |
| abs SEG median_signed_found hi | 24.90050284 | 24.90050284 | 0 | EXACT |  |
| abs SEG median_signed_all point | 22.93225321 | 22.93225321 | 0 | EXACT |  |
| abs SEG median_signed_all lo | 20.10897467 | 20.10897467 | 0 | EXACT |  |
| abs SEG median_signed_all hi | 24.85521284 | 24.85521284 | 0 | EXACT |  |
| abs SEG missed_share_items | 0.0008271298594 | 0.0008271298594 | 7.81e-18 | EXACT |  |
| abs SEG share_ape_le_10 | 0.2365591398 | 0.2365591398 | 0 | EXACT |  |
| abs SEG mean_ape_cap100 | 34.34266467 | 34.34266467 | 0 | EXACT |  |
| abs SEG p90_ape | 100.0566892 | 100.0566892 | 0 | EXACT |  |
| abs SEG rnri_exact point | 0.2812241522 | 0.2812241522 | 0 | EXACT |  |
| abs SEG rnri_exact lo | 0.2541663206 | 0.2541663206 | 0 | EXACT |  |
| abs SEG rnri_exact hi | 0.3092436975 | 0.3092436975 | 0 | EXACT |  |
| abs SEG rnri_price point | 0.3862696443 | 0.3862696443 | 0 | EXACT |  |
| abs SEG rnri_price lo | 0.3569661995 | 0.3569661995 | 0 | EXACT |  |
| abs SEG rnri_price hi | 0.4165961572 | 0.4165961572 | 0 | EXACT |  |
| abs SEG name_acc_found_exact point | 0.2814569536 | 0.2814569536 | 0 | EXACT |  |
| abs SEG name_acc_found_exact lo | 0.2542924253 | 0.2542924253 | 0 | EXACT |  |
| abs SEG name_acc_found_exact hi | 0.3094254803 | 0.3094254803 | 0 | EXACT |  |
| abs SEG name_acc_found_price point | 0.386589404 | 0.386589404 | 0 | EXACT |  |
| abs SEG name_acc_found_price lo | 0.3572592323 | 0.3572592323 | 0 | EXACT |  |
| abs SEG name_acc_found_price hi | 0.4169464524 | 0.4169464524 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape point | 18.72005123 | 18.72005123 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape lo | 16.94258871 | 16.94258871 | 0 | EXACT |  |
| abs SEG per_scan_volume_ape hi | 21.7478721 | 21.7478721 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape point | 17.95845917 | 17.95845917 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape lo | 14.42317532 | 14.42317532 | 0 | EXACT |  |
| abs SEG per_plate_kcal_ape hi | 27.65866415 | 27.65866415 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed point | 6.703243318 | 6.703243318 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed lo | -3.892459017 | -3.892459017 | 0 | EXACT |  |
| abs SEG per_plate_kcal_signed hi | 11.63281969 | 11.63281969 | 0 | EXACT |  |
| abs SEG extras_per_scene | 0.2912280702 | 0.2912280702 | 0 | EXACT |  |
| abs SEG missed_share_scene_mean | 0.0008771929825 | 0.0008771929825 | 0 | EXACT |  |
| abs SEG crashed_scenes | 0 | 0 | 0 | EXACT |  |
| abs SEG extra_volume_share_mean | 0.01988877665 | 0.01988877665 | 0 | EXACT |  |
| abs SEG runtime_s_median | 123.5 | 123.5 | 0 | EXACT |  |
| C1 median_ape point | -5.078873465 | -5.078873465 | 0 | EXACT |  |
| C1 median_ape lo | -6.69492492 | -6.69492492 | 0 | EXACT |  |
| C1 median_ape hi | -3.194686767 | -3.194686767 | 0 | EXACT |  |
| C1 median_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C1 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 median_of_item_diffs | -3.510914304 | -3.510914304 | 0 | EXACT |  |
| C1 share_improved | 0.6517783292 | 0.6517783292 | 0 | EXACT |  |
| C1 share_worse | 0.3473945409 | 0.3473945409 | 0 | EXACT |  |
| C1 rnri_exact point | 0.1373035567 | 0.1373035567 | 0 | EXACT |  |
| C1 rnri_exact lo | 0.105737523 | 0.105737523 | 0 | EXACT |  |
| C1 rnri_exact hi | 0.1684562693 | 0.1684562693 | 0 | EXACT |  |
| C1 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C1 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 rnri_price point | 0.2092638544 | 0.2092638544 | 0 | EXACT |  |
| C1 rnri_price lo | 0.1755273242 | 0.1755273242 | 0 | EXACT |  |
| C1 rnri_price hi | 0.2426298889 | 0.2426298889 | 0 | EXACT |  |
| C1 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C1 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 median_ape_family_clustered point | -5.078873465 | -5.078873465 | 0 | EXACT |  |
| C1 median_ape_family_clustered lo | -7.621897666 | -7.621897666 | 0 | EXACT |  |
| C1 median_ape_family_clustered hi | -2.507411383 | -2.507411383 | 0 | EXACT |  |
| C1 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C1 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered point | 0.1373035567 | 0.1373035567 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered lo | 0.06069527698 | 0.06069527698 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered hi | 0.2242373428 | 0.2242373428 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C1 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C1 rnri_price_family_clustered point | 0.2092638544 | 0.2092638544 | 0 | EXACT |  |
| C1 rnri_price_family_clustered lo | 0.1203958217 | 0.1203958217 | 0 | EXACT |  |
| C1 rnri_price_family_clustered hi | 0.300654437 | 0.300654437 | 0 | EXACT |  |
| C1 rnri_price_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C1 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C1 median_signed_all point | -6.078489712 | -6.078489712 | 0 | EXACT |  |
| C1 median_signed_all lo | -8.354058137 | -8.354058137 | 0 | EXACT |  |
| C1 median_signed_all hi | -4.074810642 | -4.074810642 | 0 | EXACT |  |
| C1 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C1 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 per_scan_volume_ape point | -4.604937006 | -4.604937006 | 0 | EXACT |  |
| C1 per_scan_volume_ape lo | -7.00677527 | -7.00677527 | 0 | EXACT |  |
| C1 per_scan_volume_ape hi | -2.94154459 | -2.94154459 | 0 | EXACT |  |
| C1 per_scan_volume_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C1 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C1 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 per_plate_kcal_ape point | -13.87392581 | -13.87392581 | 0 | EXACT |  |
| C1 per_plate_kcal_ape lo | -23.18486255 | -23.18486255 | 0 | EXACT |  |
| C1 per_plate_kcal_ape hi | -1.550752049 | -1.550752049 | 0 | EXACT |  |
| C1 per_plate_kcal_ape p | 0.02939706029 | 0.02939706029 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C1 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C1 missed_share_scene_mean point | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| C1 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C1 missed_share_scene_mean hi | 0.001754385965 | 0.001754385965 | 0 | EXACT |  |
| C1 missed_share_scene_mean p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C1 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C1 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 extras_per_scene point | -0.06666666667 | -0.06666666667 | 0 | EXACT |  |
| C1 extras_per_scene lo | -0.1614035088 | -0.1614035088 | 0 | EXACT |  |
| C1 extras_per_scene hi | 0.03157894737 | 0.03157894737 | 0 | EXACT |  |
| C1 extras_per_scene p | 0.1925807419 | 0.1925807419 | 0 | EXACT |  |
| C1 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C1 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C1 crash_share point | 0 | 0 | 0 | EXACT |  |
| C1 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C1 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C1 crash_share p | 1 | 1 | 0 | EXACT |  |
| C1 crash_share n | 285 | 285 | 0 | EXACT |  |
| C1 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 median_ape point | -5.539771718 | -5.539771718 | 0 | EXACT |  |
| C2 median_ape lo | -7.076845133 | -7.076845133 | 0 | EXACT |  |
| C2 median_ape hi | -3.697883591 | -3.697883591 | 0 | EXACT |  |
| C2 median_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C2 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 median_of_item_diffs | -3.68614307 | -3.68614307 | 0 | EXACT |  |
| C2 share_improved | 0.6575682382 | 0.6575682382 | 0 | EXACT |  |
| C2 share_worse | 0.3424317618 | 0.3424317618 | 0 | EXACT |  |
| C2 rnri_exact point | -0.003308519438 | -0.003308519438 | 0 | EXACT |  |
| C2 rnri_exact lo | -0.02015155684 | -0.02015155684 | 0 | EXACT |  |
| C2 rnri_exact hi | 0.013136289 | 0.013136289 | 0 | EXACT |  |
| C2 rnri_exact p | 0.7515248475 | 0.7515248475 | 0 | EXACT |  |
| C2 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C2 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 rnri_price point | -0.01240694789 | -0.01240694789 | 0 | EXACT |  |
| C2 rnri_price lo | -0.03005008347 | -0.03005008347 | 0 | EXACT |  |
| C2 rnri_price hi | 0.005700441876 | 0.005700441876 | 0 | EXACT |  |
| C2 rnri_price p | 0.1889811019 | 0.1889811019 | 0 | EXACT |  |
| C2 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C2 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 median_ape_family_clustered point | -5.539771718 | -5.539771718 | 0 | EXACT |  |
| C2 median_ape_family_clustered lo | -8.081219779 | -8.081219779 | 0 | EXACT |  |
| C2 median_ape_family_clustered hi | -2.879909497 | -2.879909497 | 0 | EXACT |  |
| C2 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C2 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered point | -0.003308519438 | -0.003308519438 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered lo | -0.02321894302 | -0.02321894302 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered hi | 0.01578971825 | 0.01578971825 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered p | 0.7927207279 | 0.7927207279 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C2 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C2 rnri_price_family_clustered point | -0.01240694789 | -0.01240694789 | 0 | EXACT |  |
| C2 rnri_price_family_clustered lo | -0.0313343926 | -0.0313343926 | 0 | EXACT |  |
| C2 rnri_price_family_clustered hi | 0.004668643158 | 0.004668643158 | 0 | EXACT |  |
| C2 rnri_price_family_clustered p | 0.1879812019 | 0.1879812019 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C2 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C2 median_signed_all point | -7.732013698 | -7.732013698 | 0 | EXACT |  |
| C2 median_signed_all lo | -9.975965654 | -9.975965654 | 0 | EXACT |  |
| C2 median_signed_all hi | -5.707253084 | -5.707253084 | 0 | EXACT |  |
| C2 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C2 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 per_scan_volume_ape point | -4.550126346 | -4.550126346 | 0 | EXACT |  |
| C2 per_scan_volume_ape lo | -7.001245404 | -7.001245404 | 0 | EXACT |  |
| C2 per_scan_volume_ape hi | -2.797006344 | -2.797006344 | 0 | EXACT |  |
| C2 per_scan_volume_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C2 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 per_plate_kcal_ape point | 5.949767634 | 5.949767634 | 0 | EXACT |  |
| C2 per_plate_kcal_ape lo | -1.865105939 | -1.865105939 | 0 | EXACT |  |
| C2 per_plate_kcal_ape hi | 15.78493704 | 15.78493704 | 0 | EXACT |  |
| C2 per_plate_kcal_ape p | 0.1227877212 | 0.1227877212 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C2 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C2 missed_share_scene_mean point | -0.0002923976608 | -0.0002923976608 | 0 | EXACT |  |
| C2 missed_share_scene_mean lo | -0.002631578947 | -0.002631578947 | 0 | EXACT |  |
| C2 missed_share_scene_mean hi | 0.001754385965 | 0.001754385965 | 0 | EXACT |  |
| C2 missed_share_scene_mean p | 0.9699030097 | 0.9699030097 | 0 | EXACT |  |
| C2 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C2 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 extras_per_scene point | 0.2140350877 | 0.2140350877 | 0 | EXACT |  |
| C2 extras_per_scene lo | 0.1192982456 | 0.1192982456 | 0 | EXACT |  |
| C2 extras_per_scene hi | 0.3192982456 | 0.3192982456 | 0 | EXACT |  |
| C2 extras_per_scene p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C2 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C2 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C2 crash_share point | 0 | 0 | 0 | EXACT |  |
| C2 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C2 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C2 crash_share p | 1 | 1 | 0 | EXACT |  |
| C2 crash_share n | 285 | 285 | 0 | EXACT |  |
| C2 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 median_ape point | 0.2252052776 | 0.2252052776 | 0 | EXACT |  |
| C3 median_ape lo | -0.1653568972 | -0.1653568972 | 0 | EXACT |  |
| C3 median_ape hi | 1.337601716 | 1.337601716 | 0 | EXACT |  |
| C3 median_ape p | 0.2063793621 | 0.2063793621 | 0 | EXACT |  |
| C3 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C3 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C3 share_improved | 0.1389578164 | 0.1389578164 | 0 | EXACT |  |
| C3 share_worse | 0.1728701406 | 0.1728701406 | 0 | EXACT |  |
| C3 rnri_exact point | 0.1339950372 | 0.1339950372 | 0 | EXACT |  |
| C3 rnri_exact lo | 0.10156863 | 0.10156863 | 0 | EXACT |  |
| C3 rnri_exact hi | 0.1662531017 | 0.1662531017 | 0 | EXACT |  |
| C3 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C3 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 rnri_price point | 0.205955335 | 0.205955335 | 0 | EXACT |  |
| C3 rnri_price lo | 0.1724422442 | 0.1724422442 | 0 | EXACT |  |
| C3 rnri_price hi | 0.2391675664 | 0.2391675664 | 0 | EXACT |  |
| C3 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C3 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 median_ape_family_clustered point | 0.2252052776 | 0.2252052776 | 0 | EXACT |  |
| C3 median_ape_family_clustered lo | -0.2889633949 | -0.2889633949 | 0 | EXACT |  |
| C3 median_ape_family_clustered hi | 1.5630766 | 1.5630766 | 0 | EXACT |  |
| C3 median_ape_family_clustered p | 0.2183781622 | 0.2183781622 | 0 | EXACT |  |
| C3 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C3 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered point | 0.1339950372 | 0.1339950372 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered lo | 0.05345834943 | 0.05345834943 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered hi | 0.2255988997 | 0.2255988997 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered p | 0.000399960004 | 0.000399960004 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C3 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C3 rnri_price_family_clustered point | 0.205955335 | 0.205955335 | 0 | EXACT |  |
| C3 rnri_price_family_clustered lo | 0.114417275 | 0.114417275 | 0 | EXACT |  |
| C3 rnri_price_family_clustered hi | 0.2997200788 | 0.2997200788 | 0 | EXACT |  |
| C3 rnri_price_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C3 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C3 median_signed_all point | 1.686277443 | 1.686277443 | 0 | EXACT |  |
| C3 median_signed_all lo | 0.5687160049 | 0.5687160049 | 0 | EXACT |  |
| C3 median_signed_all hi | 2.41695678 | 2.41695678 | 0 | EXACT |  |
| C3 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C3 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 per_scan_volume_ape point | 0.04189862887 | 0.04189862887 | 0 | EXACT |  |
| C3 per_scan_volume_ape lo | -0.15729232 | -0.15729232 | 0 | EXACT |  |
| C3 per_scan_volume_ape hi | 0.6900809031 | 0.6900809031 | 0 | EXACT |  |
| C3 per_scan_volume_ape p | 0.6327367263 | 0.6327367263 | 0 | EXACT |  |
| C3 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C3 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 per_plate_kcal_ape point | -19.26531774 | -19.26531774 | 0 | EXACT |  |
| C3 per_plate_kcal_ape lo | -28.60254579 | -28.60254579 | 0 | EXACT |  |
| C3 per_plate_kcal_ape hi | -4.405962561 | -4.405962561 | 0 | EXACT |  |
| C3 per_plate_kcal_ape p | 0.005199480052 | 0.005199480052 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C3 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C3 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C3 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C3 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C3 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 extras_per_scene point | -0.1719298246 | -0.1719298246 | 0 | EXACT |  |
| C3 extras_per_scene lo | -0.2350877193 | -0.2350877193 | 0 | EXACT |  |
| C3 extras_per_scene hi | -0.1157894737 | -0.1157894737 | 0 | EXACT |  |
| C3 extras_per_scene p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C3 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C3 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C3 crash_share point | 0 | 0 | 0 | EXACT |  |
| C3 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C3 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C3 crash_share p | 1 | 1 | 0 | EXACT |  |
| C3 crash_share n | 285 | 285 | 0 | EXACT |  |
| C3 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 median_ape point | 0.4608982537 | 0.4608982537 | 0 | EXACT |  |
| C4 median_ape lo | -0.2422242374 | -0.2422242374 | 0 | EXACT |  |
| C4 median_ape hi | 1.435268586 | 1.435268586 | 0 | EXACT |  |
| C4 median_ape p | 0.2453754625 | 0.2453754625 | 0 | EXACT |  |
| C4 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C4 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C4 share_improved | 0.2291149711 | 0.2291149711 | 0 | EXACT |  |
| C4 share_worse | 0.2440033085 | 0.2440033085 | 0 | EXACT |  |
| C4 rnri_exact point | 0.1406120761 | 0.1406120761 | 0 | EXACT |  |
| C4 rnri_exact lo | 0.1081539128 | 0.1081539128 | 0 | EXACT |  |
| C4 rnri_exact hi | 0.1719801234 | 0.1719801234 | 0 | EXACT |  |
| C4 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C4 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 rnri_price point | 0.2216708023 | 0.2216708023 | 0 | EXACT |  |
| C4 rnri_price lo | 0.1878488028 | 0.1878488028 | 0 | EXACT |  |
| C4 rnri_price hi | 0.2542814716 | 0.2542814716 | 0 | EXACT |  |
| C4 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C4 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 median_ape_family_clustered point | 0.4608982537 | 0.4608982537 | 0 | EXACT |  |
| C4 median_ape_family_clustered lo | -0.5026671015 | -0.5026671015 | 0 | EXACT |  |
| C4 median_ape_family_clustered hi | 1.242670313 | 1.242670313 | 0 | EXACT |  |
| C4 median_ape_family_clustered p | 0.2943705629 | 0.2943705629 | 0 | EXACT |  |
| C4 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C4 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered point | 0.1406120761 | 0.1406120761 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered lo | 0.0583581408 | 0.0583581408 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered hi | 0.2299512566 | 0.2299512566 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C4 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C4 rnri_price_family_clustered point | 0.2216708023 | 0.2216708023 | 0 | EXACT |  |
| C4 rnri_price_family_clustered lo | 0.1259305284 | 0.1259305284 | 0 | EXACT |  |
| C4 rnri_price_family_clustered hi | 0.3173095088 | 0.3173095088 | 0 | EXACT |  |
| C4 rnri_price_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C4 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C4 median_signed_all point | 1.653523986 | 1.653523986 | 0 | EXACT |  |
| C4 median_signed_all lo | 0.6891279373 | 0.6891279373 | 0 | EXACT |  |
| C4 median_signed_all hi | 2.868770083 | 2.868770083 | 0 | EXACT |  |
| C4 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C4 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 per_scan_volume_ape point | -0.05481065948 | -0.05481065948 | 0 | EXACT |  |
| C4 per_scan_volume_ape lo | -0.9196974644 | -0.9196974644 | 0 | EXACT |  |
| C4 per_scan_volume_ape hi | 0.7520607196 | 0.7520607196 | 0 | EXACT |  |
| C4 per_scan_volume_ape p | 0.8129187081 | 0.8129187081 | 0 | EXACT |  |
| C4 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C4 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 per_plate_kcal_ape point | -19.82369344 | -19.82369344 | 0 | EXACT |  |
| C4 per_plate_kcal_ape lo | -26.2681603 | -26.2681603 | 0 | EXACT |  |
| C4 per_plate_kcal_ape hi | -10.76096085 | -10.76096085 | 0 | EXACT |  |
| C4 per_plate_kcal_ape p | 0.000599940006 | 0.000599940006 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C4 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C4 missed_share_scene_mean point | 0.0008771929825 | 0.0008771929825 | 0 | EXACT |  |
| C4 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C4 missed_share_scene_mean hi | 0.002631578947 | 0.002631578947 | 0 | EXACT |  |
| C4 missed_share_scene_mean p | 0.7419258074 | 0.7419258074 | 0 | EXACT |  |
| C4 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C4 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 extras_per_scene point | -0.2807017544 | -0.2807017544 | 0 | EXACT |  |
| C4 extras_per_scene lo | -0.3684210526 | -0.3684210526 | 0 | EXACT |  |
| C4 extras_per_scene hi | -0.2070175439 | -0.2070175439 | 0 | EXACT |  |
| C4 extras_per_scene p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C4 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C4 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C4 crash_share point | 0 | 0 | 0 | EXACT |  |
| C4 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C4 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C4 crash_share p | 1 | 1 | 0 | EXACT |  |
| C4 crash_share n | 285 | 285 | 0 | EXACT |  |
| C4 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 median_ape point | -5.304078742 | -5.304078742 | 0 | EXACT |  |
| C5 median_ape lo | -7.179966032 | -7.179966032 | 0 | EXACT |  |
| C5 median_ape hi | -3.7177353 | -3.7177353 | 0 | EXACT |  |
| C5 median_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C5 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C5 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 median_of_item_diffs | -3.626557166 | -3.626557166 | 0 | EXACT |  |
| C5 share_improved | 0.6583953681 | 0.6583953681 | 0 | EXACT |  |
| C5 share_worse | 0.3407775021 | 0.3407775021 | 0 | EXACT |  |
| C5 rnri_exact point | 0.003308519438 | 0.003308519438 | 0 | EXACT |  |
| C5 rnri_exact lo | -0.01420276633 | -0.01420276633 | 0 | EXACT |  |
| C5 rnri_exact hi | 0.02044331353 | 0.02044331353 | 0 | EXACT |  |
| C5 rnri_exact p | 0.7513248675 | 0.7513248675 | 0 | EXACT |  |
| C5 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C5 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 rnri_price point | 0.003308519438 | 0.003308519438 | 0 | EXACT |  |
| C5 rnri_price lo | -0.01395730706 | -0.01395730706 | 0 | EXACT |  |
| C5 rnri_price hi | 0.02069536424 | 0.02069536424 | 0 | EXACT |  |
| C5 rnri_price p | 0.7487251275 | 0.7487251275 | 0 | EXACT |  |
| C5 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C5 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 median_ape_family_clustered point | -5.304078742 | -5.304078742 | 0 | EXACT |  |
| C5 median_ape_family_clustered lo | -8.117432982 | -8.117432982 | 0 | EXACT |  |
| C5 median_ape_family_clustered hi | -2.870055693 | -2.870055693 | 0 | EXACT |  |
| C5 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C5 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C5 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered point | 0.003308519438 | 0.003308519438 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered lo | -0.01154301122 | -0.01154301122 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered hi | 0.01716794331 | 0.01716794331 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered p | 0.6875312469 | 0.6875312469 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C5 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C5 rnri_price_family_clustered point | 0.003308519438 | 0.003308519438 | 0 | EXACT |  |
| C5 rnri_price_family_clustered lo | -0.01297653276 | -0.01297653276 | 0 | EXACT |  |
| C5 rnri_price_family_clustered hi | 0.01782925693 | 0.01782925693 | 0 | EXACT |  |
| C5 rnri_price_family_clustered p | 0.6845315468 | 0.6845315468 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C5 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C5 median_signed_all point | -7.764767155 | -7.764767155 | 0 | EXACT |  |
| C5 median_signed_all lo | -9.575925652 | -9.575925652 | 0 | EXACT |  |
| C5 median_signed_all hi | -5.666867144 | -5.666867144 | 0 | EXACT |  |
| C5 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C5 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C5 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 per_scan_volume_ape point | -4.646835635 | -4.646835635 | 0 | EXACT |  |
| C5 per_scan_volume_ape lo | -7.292135343 | -7.292135343 | 0 | EXACT |  |
| C5 per_scan_volume_ape hi | -3.056638173 | -3.056638173 | 0 | EXACT |  |
| C5 per_scan_volume_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C5 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C5 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 per_plate_kcal_ape point | 5.391391939 | 5.391391939 | 0 | EXACT |  |
| C5 per_plate_kcal_ape lo | -2.981909446 | -2.981909446 | 0 | EXACT |  |
| C5 per_plate_kcal_ape hi | 10.27662427 | 10.27662427 | 0 | EXACT |  |
| C5 per_plate_kcal_ape p | 0.2273772623 | 0.2273772623 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C5 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C5 missed_share_scene_mean point | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| C5 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C5 missed_share_scene_mean hi | 0.001754385965 | 0.001754385965 | 0 | EXACT |  |
| C5 missed_share_scene_mean p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C5 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C5 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 extras_per_scene point | 0.1052631579 | 0.1052631579 | 0 | EXACT |  |
| C5 extras_per_scene lo | 0.03157894737 | 0.03157894737 | 0 | EXACT |  |
| C5 extras_per_scene hi | 0.1929824561 | 0.1929824561 | 0 | EXACT |  |
| C5 extras_per_scene p | 0.004799520048 | 0.004799520048 | 0 | EXACT |  |
| C5 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C5 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C5 crash_share point | 0 | 0 | 0 | EXACT |  |
| C5 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C5 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C5 crash_share p | 1 | 1 | 0 | EXACT |  |
| C5 crash_share n | 285 | 285 | 0 | EXACT |  |
| C5 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 median_ape point | -5.698812498 | -5.698812498 | 0 | EXACT |  |
| C6 median_ape lo | -7.354163622 | -7.354163622 | 0 | EXACT |  |
| C6 median_ape hi | -4.019394651 | -4.019394651 | 0 | EXACT |  |
| C6 median_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C6 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 median_of_item_diffs | -3.467344384 | -3.467344384 | 0 | EXACT |  |
| C6 share_improved | 0.676592225 | 0.676592225 | 0 | EXACT |  |
| C6 share_worse | 0.323407775 | 0.323407775 | 0 | EXACT |  |
| C6 rnri_exact point | -0.0008271298594 | -0.0008271298594 | 0 | EXACT |  |
| C6 rnri_exact lo | -0.002535925613 | -0.002535925613 | 0 | EXACT |  |
| C6 rnri_exact hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C6 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C6 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 rnri_price point | -0.0008271298594 | -0.0008271298594 | 0 | EXACT |  |
| C6 rnri_price lo | -0.002535925613 | -0.002535925613 | 0 | EXACT |  |
| C6 rnri_price hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C6 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C6 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 median_ape_family_clustered point | -5.698812498 | -5.698812498 | 0 | EXACT |  |
| C6 median_ape_family_clustered lo | -8.85952108 | -8.85952108 | 0 | EXACT |  |
| C6 median_ape_family_clustered hi | -3.496416737 | -3.496416737 | 0 | EXACT |  |
| C6 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C6 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered point | -0.0008271298594 | -0.0008271298594 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered lo | -0.002617858204 | -0.002617858204 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered p | 0.7087291271 | 0.7087291271 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C6 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C6 rnri_price_family_clustered point | -0.0008271298594 | -0.0008271298594 | 0 | EXACT |  |
| C6 rnri_price_family_clustered lo | -0.002617858204 | -0.002617858204 | 0 | EXACT |  |
| C6 rnri_price_family_clustered hi | 0 | 0 | 0 | EXACT |  |
| C6 rnri_price_family_clustered p | 0.7087291271 | 0.7087291271 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C6 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C6 median_signed_all point | -7.387203711 | -7.387203711 | 0 | EXACT |  |
| C6 median_signed_all lo | -9.031942283 | -9.031942283 | 0 | EXACT |  |
| C6 median_signed_all hi | -5.520277882 | -5.520277882 | 0 | EXACT |  |
| C6 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C6 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 per_scan_volume_ape point | -5.266649781 | -5.266649781 | 0 | EXACT |  |
| C6 per_scan_volume_ape lo | -7.625822354 | -7.625822354 | 0 | EXACT |  |
| C6 per_scan_volume_ape hi | -3.77026699 | -3.77026699 | 0 | EXACT |  |
| C6 per_scan_volume_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C6 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C6 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 per_plate_kcal_ape point | 0.1760672401 | 0.1760672401 | 0 | EXACT |  |
| C6 per_plate_kcal_ape lo | -2.758218606 | -2.758218606 | 0 | EXACT |  |
| C6 per_plate_kcal_ape hi | 5.007989384 | 5.007989384 | 0 | EXACT |  |
| C6 per_plate_kcal_ape p | 0.5087491251 | 0.5087491251 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C6 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C6 missed_share_scene_mean point | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| C6 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C6 missed_share_scene_mean hi | 0.001754385965 | 0.001754385965 | 0 | EXACT |  |
| C6 missed_share_scene_mean p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C6 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C6 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 extras_per_scene point | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene lo | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene hi | 0 | 0 | 0 | EXACT |  |
| C6 extras_per_scene p | 1 | 1 | 0 | EXACT |  |
| C6 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C6 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C6 crash_share point | 0 | 0 | 0 | EXACT |  |
| C6 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C6 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C6 crash_share p | 1 | 1 | 0 | EXACT |  |
| C6 crash_share n | 285 | 285 | 0 | EXACT |  |
| C6 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 median_ape point | 0.1299447865 | 0.1299447865 | 0 | EXACT |  |
| C7 median_ape lo | -0.3511467685 | -0.3511467685 | 0 | EXACT |  |
| C7 median_ape hi | 0.7997954224 | 0.7997954224 | 0 | EXACT |  |
| C7 median_ape p | 0.797120288 | 0.797120288 | 0 | EXACT |  |
| C7 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C7 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 median_of_item_diffs | 0 | 0 | 0 | EXACT |  |
| C7 share_improved | 0.06947890819 | 0.06947890819 | 0 | EXACT |  |
| C7 share_worse | 0.07278742763 | 0.07278742763 | 0 | EXACT |  |
| C7 rnri_exact point | 0.04714640199 | 0.04714640199 | 0 | EXACT |  |
| C7 rnri_exact lo | 0.01697621336 | 0.01697621336 | 0 | EXACT |  |
| C7 rnri_exact hi | 0.07672644936 | 0.07672644936 | 0 | EXACT |  |
| C7 rnri_exact p | 0.00299970003 | 0.00299970003 | 0 | EXACT |  |
| C7 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C7 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 rnri_price point | 0.1191066998 | 0.1191066998 | 0 | EXACT |  |
| C7 rnri_price lo | 0.08754971994 | 0.08754971994 | 0 | EXACT |  |
| C7 rnri_price hi | 0.1504573836 | 0.1504573836 | 0 | EXACT |  |
| C7 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C7 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C7 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 median_ape_family_clustered point | 0.1299447865 | 0.1299447865 | 0 | EXACT |  |
| C7 median_ape_family_clustered lo | -0.3119387842 | -0.3119387842 | 0 | EXACT |  |
| C7 median_ape_family_clustered hi | 0.6236677708 | 0.6236677708 | 0 | EXACT |  |
| C7 median_ape_family_clustered p | 0.6903309669 | 0.6903309669 | 0 | EXACT |  |
| C7 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C7 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered point | 0.04714640199 | 0.04714640199 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered lo | -0.04947387381 | -0.04947387381 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered hi | 0.1491938684 | 0.1491938684 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered p | 0.3583641636 | 0.3583641636 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C7 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C7 rnri_price_family_clustered point | 0.1191066998 | 0.1191066998 | 0 | EXACT |  |
| C7 rnri_price_family_clustered lo | 0.030858191 | 0.030858191 | 0 | EXACT |  |
| C7 rnri_price_family_clustered hi | 0.2110251334 | 0.2110251334 | 0 | EXACT |  |
| C7 rnri_price_family_clustered p | 0.007199280072 | 0.007199280072 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C7 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C7 median_signed_all point | 0.1037011586 | 0.1037011586 | 0 | EXACT |  |
| C7 median_signed_all lo | -0.6224789938 | -0.6224789938 | 0 | EXACT |  |
| C7 median_signed_all hi | 0.9058329334 | 0.9058329334 | 0 | EXACT |  |
| C7 median_signed_all p | 0.9887011299 | 0.9887011299 | 0 | EXACT |  |
| C7 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C7 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 per_scan_volume_ape point | -0.3918772851 | -0.3918772851 | 0 | EXACT |  |
| C7 per_scan_volume_ape lo | -1.158776734 | -1.158776734 | 0 | EXACT |  |
| C7 per_scan_volume_ape hi | 0.02399064643 | 0.02399064643 | 0 | EXACT |  |
| C7 per_scan_volume_ape p | 0.2187781222 | 0.2187781222 | 0 | EXACT |  |
| C7 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C7 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 per_plate_kcal_ape point | -14.11051483 | -14.11051483 | 0 | EXACT |  |
| C7 per_plate_kcal_ape lo | -20.06855402 | -20.06855402 | 0 | EXACT |  |
| C7 per_plate_kcal_ape hi | -3.463956326 | -3.463956326 | 0 | EXACT |  |
| C7 per_plate_kcal_ape p | 0.003199680032 | 0.003199680032 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C7 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C7 missed_share_scene_mean point | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean hi | 0 | 0 | 0 | EXACT |  |
| C7 missed_share_scene_mean p | 1 | 1 | 0 | EXACT |  |
| C7 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C7 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 extras_per_scene point | -0.01403508772 | -0.01403508772 | 0 | EXACT |  |
| C7 extras_per_scene lo | -0.04210526316 | -0.04210526316 | 0 | EXACT |  |
| C7 extras_per_scene hi | 0.01052631579 | 0.01052631579 | 0 | EXACT |  |
| C7 extras_per_scene p | 0.3537646235 | 0.3537646235 | 0 | EXACT |  |
| C7 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C7 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C7 crash_share point | 0 | 0 | 0 | EXACT |  |
| C7 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C7 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C7 crash_share p | 1 | 1 | 0 | EXACT |  |
| C7 crash_share n | 285 | 285 | 0 | EXACT |  |
| C7 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| C8 median_ape point | 0.2356929761 | 0.2356929761 | 0 | EXACT |  |
| C8 median_ape lo | -1.037154665 | -1.037154665 | 0 | EXACT |  |
| C8 median_ape hi | 1.129113331 | 1.129113331 | 0 | EXACT |  |
| C8 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C9 median_ape point | -5.208818251 | -5.208818251 | 0 | EXACT |  |
| C9 median_ape lo | -6.792392192 | -6.792392192 | 0 | EXACT |  |
| C9 median_ape hi | -3.357509929 | -3.357509929 | 0 | EXACT |  |
| C9 median_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 median_ape n | 1209 | 1209 | 0 | EXACT |  |
| C9 median_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 median_of_item_diffs | -3.5189689 | -3.5189689 | 0 | EXACT |  |
| C9 share_improved | 0.6476426799 | 0.6476426799 | 0 | EXACT |  |
| C9 share_worse | 0.3515301902 | 0.3515301902 | 0 | EXACT |  |
| C9 rnri_exact point | 0.09015715467 | 0.09015715467 | 0 | EXACT |  |
| C9 rnri_exact lo | 0.06574646979 | 0.06574646979 | 0 | EXACT |  |
| C9 rnri_exact hi | 0.1149522505 | 0.1149522505 | 0 | EXACT |  |
| C9 rnri_exact p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 rnri_exact n | 1209 | 1209 | 0 | EXACT |  |
| C9 rnri_exact n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 rnri_price point | 0.09015715467 | 0.09015715467 | 0 | EXACT |  |
| C9 rnri_price lo | 0.06422745581 | 0.06422745581 | 0 | EXACT |  |
| C9 rnri_price hi | 0.1167224875 | 0.1167224875 | 0 | EXACT |  |
| C9 rnri_price p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 rnri_price n | 1209 | 1209 | 0 | EXACT |  |
| C9 rnri_price n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 median_ape_family_clustered point | -5.208818251 | -5.208818251 | 0 | EXACT |  |
| C9 median_ape_family_clustered lo | -7.690096422 | -7.690096422 | 0 | EXACT |  |
| C9 median_ape_family_clustered hi | -2.502756835 | -2.502756835 | 0 | EXACT |  |
| C9 median_ape_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 median_ape_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C9 median_ape_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered point | 0.09015715467 | 0.09015715467 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered lo | 0.03862190323 | 0.03862190323 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered hi | 0.1540171583 | 0.1540171583 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C9 rnri_exact_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C9 rnri_price_family_clustered point | 0.09015715467 | 0.09015715467 | 0 | EXACT |  |
| C9 rnri_price_family_clustered lo | 0.03882502654 | 0.03882502654 | 0 | EXACT |  |
| C9 rnri_price_family_clustered hi | 0.1517785729 | 0.1517785729 | 0 | EXACT |  |
| C9 rnri_price_family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n | 1209 | 1209 | 0 | EXACT |  |
| C9 rnri_price_family_clustered n_scenes | 27 | 27 | 0 | EXACT |  |
| C9 median_signed_all point | -6.18219087 | -6.18219087 | 0 | EXACT |  |
| C9 median_signed_all lo | -8.461303506 | -8.461303506 | 0 | EXACT |  |
| C9 median_signed_all hi | -4.081442002 | -4.081442002 | 0 | EXACT |  |
| C9 median_signed_all p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 median_signed_all n | 1209 | 1209 | 0 | EXACT |  |
| C9 median_signed_all n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 per_scan_volume_ape point | -4.213059721 | -4.213059721 | 0 | EXACT |  |
| C9 per_scan_volume_ape lo | -6.697965821 | -6.697965821 | 0 | EXACT |  |
| C9 per_scan_volume_ape hi | -2.46993716 | -2.46993716 | 0 | EXACT |  |
| C9 per_scan_volume_ape p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| C9 per_scan_volume_ape n | 285 | 285 | 0 | EXACT |  |
| C9 per_scan_volume_ape n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 per_plate_kcal_ape point | 0.2365890219 | 0.2365890219 | 0 | EXACT |  |
| C9 per_plate_kcal_ape lo | -9.810757289 | -9.810757289 | 0 | EXACT |  |
| C9 per_plate_kcal_ape hi | 10.139549 | 10.139549 | 0 | EXACT |  |
| C9 per_plate_kcal_ape p | 0.9601039896 | 0.9601039896 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n | 98 | 98 | 0 | EXACT |  |
| C9 per_plate_kcal_ape n_scenes | 98 | 98 | 0 | EXACT |  |
| C9 missed_share_scene_mean point | 0.0005847953216 | 0.0005847953216 | 0 | EXACT |  |
| C9 missed_share_scene_mean lo | 0 | 0 | 0 | EXACT |  |
| C9 missed_share_scene_mean hi | 0.001754385965 | 0.001754385965 | 0 | EXACT |  |
| C9 missed_share_scene_mean p | 0.7105289471 | 0.7105289471 | 0 | EXACT |  |
| C9 missed_share_scene_mean n | 285 | 285 | 0 | EXACT |  |
| C9 missed_share_scene_mean n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 extras_per_scene point | -0.05263157895 | -0.05263157895 | 0 | EXACT |  |
| C9 extras_per_scene lo | -0.1438596491 | -0.1438596491 | 0 | EXACT |  |
| C9 extras_per_scene hi | 0.04561403509 | 0.04561403509 | 0 | EXACT |  |
| C9 extras_per_scene p | 0.2939706029 | 0.2939706029 | 0 | EXACT |  |
| C9 extras_per_scene n | 285 | 285 | 0 | EXACT |  |
| C9 extras_per_scene n_scenes | 285 | 285 | 0 | EXACT |  |
| C9 crash_share point | 0 | 0 | 0 | EXACT |  |
| C9 crash_share lo | 0 | 0 | 0 | EXACT |  |
| C9 crash_share hi | 0 | 0 | 0 | EXACT |  |
| C9 crash_share p | 1 | 1 | 0 | EXACT |  |
| C9 crash_share n | 285 | 285 | 0 | EXACT |  |
| C9 crash_share n_scenes | 285 | 285 | 0 | EXACT |  |
| H n_scenes | 285 | 285 | 0 | EXACT |  |
| H1 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H1 point | -5.078873465 | -5.078873465 | 0 | EXACT |  |
| H1 lo | -6.69492492 | -6.69492492 | 0 | EXACT |  |
| H1 hi | -3.194686767 | -3.194686767 | 0 | EXACT |  |
| H1 N_scenes | 285 | 285 | 0 | EXACT |  |
| H1 underpowered | False | False |  | EXACT |  |
| H2 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H2 point | -5.698812498 | -5.698812498 | 0 | EXACT |  |
| H2 lo | -7.354163622 | -7.354163622 | 0 | EXACT |  |
| H2 hi | -4.019394651 | -4.019394651 | 0 | EXACT |  |
| H2 p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H2 p_holm | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| H3a label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H3a point | 0.205955335 | 0.205955335 | 0 | EXACT |  |
| H3a lo | 0.1724422442 | 0.1724422442 | 0 | EXACT |  |
| H3a hi | 0.2391675664 | 0.2391675664 | 0 | EXACT |  |
| H3a p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H3a p_holm | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| H4 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H4 point | 0.1191066998 | 0.1191066998 | 0 | EXACT |  |
| H4 lo | 0.08754971994 | 0.08754971994 | 0 | EXACT |  |
| H4 hi | 0.1504573836 | 0.1504573836 | 0 | EXACT |  |
| H4 p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H4 p_holm | 0.000799920008 | 0.000799920008 | 0 | EXACT |  |
| H5 label | SUPPORTED | SUPPORTED |  | EXACT |  |
| H5 point | -13.87392581 | -13.87392581 | 0 | EXACT |  |
| H5 lo | -23.18486255 | -23.18486255 | 0 | EXACT |  |
| H5 hi | -1.550752049 | -1.550752049 | 0 | EXACT |  |
| H5 p | 0.02939706029 | 0.02939706029 | 0 | EXACT |  |
| H5 p_holm | 0.02939706029 | 0.02939706029 | 0 | EXACT |  |
| H3b label | NO HARM | NO HARM |  | EXACT |  |
| H3b upper | 1.337601716 | 1.337601716 | 0 | EXACT |  |
| H1 family_clustered point | -5.078873465 | -5.078873465 | 0 | EXACT |  |
| H1 family_clustered lo | -7.621897666 | -7.621897666 | 0 | EXACT |  |
| H1 family_clustered hi | -2.507411383 | -2.507411383 | 0 | EXACT |  |
| H2 family_clustered point | -5.698812498 | -5.698812498 | 0 | EXACT |  |
| H2 family_clustered lo | -8.85952108 | -8.85952108 | 0 | EXACT |  |
| H2 family_clustered hi | -3.496416737 | -3.496416737 | 0 | EXACT |  |
| H2 family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H3a family_clustered point | 0.205955335 | 0.205955335 | 0 | EXACT |  |
| H3a family_clustered lo | 0.114417275 | 0.114417275 | 0 | EXACT |  |
| H3a family_clustered hi | 0.2997200788 | 0.2997200788 | 0 | EXACT |  |
| H3a family_clustered p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| H4 family_clustered point | 0.1191066998 | 0.1191066998 | 0 | EXACT |  |
| H4 family_clustered lo | 0.030858191 | 0.030858191 | 0 | EXACT |  |
| H4 family_clustered hi | 0.2110251334 | 0.2110251334 | 0 | EXACT |  |
| H4 family_clustered p | 0.007199280072 | 0.007199280072 | 0 | EXACT |  |
| H3b upper_family_clustered | 1.5630766 | 1.5630766 | 0 | EXACT |  |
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
| sens S3_fresh_families BASE point | 25.90837992 | 25.90837992 | 0 | EXACT |  |
| sens S3_fresh_families BASE lo | 23.95548008 | 23.95548008 | 0 | EXACT |  |
| sens S3_fresh_families BASE hi | 28.69026593 | 28.69026593 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 point | 21.75211129 | 21.75211129 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 lo | 19.14474632 | 19.14474632 | 0 | EXACT |  |
| sens S3_fresh_families FROZEN1 hi | 24.32460076 | 24.32460076 | 0 | EXACT |  |
| sens S3_fresh_families paired point | -4.156268631 | -4.156268631 | 0 | EXACT |  |
| sens S3_fresh_families paired lo | -6.415332516 | -6.415332516 | 0 | EXACT |  |
| sens S3_fresh_families paired hi | -2.219735163 | -2.219735163 | 0 | EXACT |  |
| sens S3_fresh_families paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S3_fresh_families paired n | 952 | 952 | 0 | EXACT |  |
| sens S3_fresh_families paired n_scenes | 282 | 282 | 0 | EXACT |  |
| sens S3_fresh_families n_items | 952 | 952 | 0 | EXACT |  |
| sens S3_seen_families BASE point | 19.8136235 | 19.8136235 | 0 | EXACT |  |
| sens S3_seen_families BASE lo | 15.8924523 | 15.8924523 | 0 | EXACT |  |
| sens S3_seen_families BASE hi | 23.55630964 | 23.55630964 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 point | 13.27031163 | 13.27031163 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 lo | 10.98322587 | 10.98322587 | 0 | EXACT |  |
| sens S3_seen_families FROZEN1 hi | 16.42269959 | 16.42269959 | 0 | EXACT |  |
| sens S3_seen_families paired point | -6.543311867 | -6.543311867 | 0 | EXACT |  |
| sens S3_seen_families paired lo | -9.392158682 | -9.392158682 | 0 | EXACT |  |
| sens S3_seen_families paired hi | -2.982784373 | -2.982784373 | 0 | EXACT |  |
| sens S3_seen_families paired p | 0.000399960004 | 0.000399960004 | 0 | EXACT |  |
| sens S3_seen_families paired n | 257 | 257 | 0 | EXACT |  |
| sens S3_seen_families paired n_scenes | 179 | 179 | 0 | EXACT |  |
| sens S3_seen_families n_items | 257 | 257 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE point | 23.55630964 | 23.55630964 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE lo | 20.59690232 | 20.59690232 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh BASE hi | 25.99414428 | 25.99414428 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 point | 19.24390198 | 19.24390198 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 lo | 17.3489234 | 17.3489234 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh FROZEN1 hi | 22.04704663 | 22.04704663 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired point | -4.312407658 | -4.312407658 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired lo | -5.943032022 | -5.943032022 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired hi | -1.882483075 | -1.882483075 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired p | 0.00099990001 | 0.00099990001 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n | 939 | 939 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh paired n_scenes | 224 | 224 | 0 | EXACT |  |
| sens S4_scenes_without_an_old_pool_mesh n_items | 939 | 939 | 0 | EXACT |  |
| sens S5_convex BASE point | 10.62544976 | 10.62544976 | 0 | EXACT |  |
| sens S5_convex BASE lo | 8.832190064 | 8.832190064 | 0 | EXACT |  |
| sens S5_convex BASE hi | 11.84336304 | 11.84336304 | 0 | EXACT |  |
| sens S5_convex FROZEN1 point | 9.002927466 | 9.002927466 | 0 | EXACT |  |
| sens S5_convex FROZEN1 lo | 7.774663967 | 7.774663967 | 0 | EXACT |  |
| sens S5_convex FROZEN1 hi | 10.49659921 | 10.49659921 | 0 | EXACT |  |
| sens S5_convex paired point | -1.622522299 | -1.622522299 | 0 | EXACT |  |
| sens S5_convex paired lo | -2.930700084 | -2.930700084 | 0 | EXACT |  |
| sens S5_convex paired hi | 0.2356428366 | 0.2356428366 | 0 | EXACT |  |
| sens S5_convex paired p | 0.1075892411 | 0.1075892411 | 0 | EXACT |  |
| sens S5_convex paired n | 271 | 271 | 0 | EXACT |  |
| sens S5_convex paired n_scenes | 181 | 181 | 0 | EXACT |  |
| sens S5_convex n_items | 271 | 271 | 0 | EXACT |  |
| sens S5_concave BASE point | 31.14898633 | 31.14898633 | 0 | EXACT |  |
| sens S5_concave BASE lo | 28.09145912 | 28.09145912 | 0 | EXACT |  |
| sens S5_concave BASE hi | 33.57397318 | 33.57397318 | 0 | EXACT |  |
| sens S5_concave FROZEN1 point | 25.74073399 | 25.74073399 | 0 | EXACT |  |
| sens S5_concave FROZEN1 lo | 22.76104148 | 22.76104148 | 0 | EXACT |  |
| sens S5_concave FROZEN1 hi | 28.0829272 | 28.0829272 | 0 | EXACT |  |
| sens S5_concave paired point | -5.408252344 | -5.408252344 | 0 | EXACT |  |
| sens S5_concave paired lo | -7.716563153 | -7.716563153 | 0 | EXACT |  |
| sens S5_concave paired hi | -2.806221492 | -2.806221492 | 0 | EXACT |  |
| sens S5_concave paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S5_concave paired n | 938 | 938 | 0 | EXACT |  |
| sens S5_concave paired n_scenes | 277 | 277 | 0 | EXACT |  |
| sens S5_concave n_items | 938 | 938 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE point | 21.26113258 | 21.26113258 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE lo | 18.77149124 | 18.77149124 | 0 | EXACT |  |
| sens S6_recipe_v1 BASE hi | 24.62533072 | 24.62533072 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 point | 18.32619681 | 18.32619681 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 lo | 15.96679253 | 15.96679253 | 0 | EXACT |  |
| sens S6_recipe_v1 FROZEN1 hi | 21.29361265 | 21.29361265 | 0 | EXACT |  |
| sens S6_recipe_v1 paired point | -2.93493577 | -2.93493577 | 0 | EXACT |  |
| sens S6_recipe_v1 paired lo | -5.468916247 | -5.468916247 | 0 | EXACT |  |
| sens S6_recipe_v1 paired hi | -0.5750802317 | -0.5750802317 | 0 | EXACT |  |
| sens S6_recipe_v1 paired p | 0.01579842016 | 0.01579842016 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n | 600 | 600 | 0 | EXACT |  |
| sens S6_recipe_v1 paired n_scenes | 142 | 142 | 0 | EXACT |  |
| sens S6_recipe_v1 n_items | 600 | 600 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE point | 27.94213667 | 27.94213667 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE lo | 24.67529756 | 24.67529756 | 0 | EXACT |  |
| sens S6_recipe_v2 BASE hi | 32.57226882 | 32.57226882 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 point | 21.07251418 | 21.07251418 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 lo | 18.12320803 | 18.12320803 | 0 | EXACT |  |
| sens S6_recipe_v2 FROZEN1 hi | 24.90565108 | 24.90565108 | 0 | EXACT |  |
| sens S6_recipe_v2 paired point | -6.869622483 | -6.869622483 | 0 | EXACT |  |
| sens S6_recipe_v2 paired lo | -10.22031655 | -10.22031655 | 0 | EXACT |  |
| sens S6_recipe_v2 paired hi | -4.021018776 | -4.021018776 | 0 | EXACT |  |
| sens S6_recipe_v2 paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n | 609 | 609 | 0 | EXACT |  |
| sens S6_recipe_v2 paired n_scenes | 143 | 143 | 0 | EXACT |  |
| sens S6_recipe_v2 n_items | 609 | 609 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE point | 24.61593282 | 24.61593282 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE lo | 22.39243191 | 22.39243191 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix BASE hi | 26.44128407 | 26.44128407 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 point | 19.60391511 | 19.60391511 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 lo | 17.74329958 | 17.74329958 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix FROZEN1 hi | 21.94343171 | 21.94343171 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired point | -5.012017711 | -5.012017711 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired lo | -6.471222481 | -6.471222481 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired hi | -3.011236147 | -3.011236147 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n | 1074 | 1074 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix paired n_scenes | 248 | 248 | 0 | EXACT |  |
| sens S8_volume_source_mesh_repaired_meshfix n_items | 1074 | 1074 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE point | 27.94213667 | 27.94213667 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE lo | 18.25550073 | 18.25550073 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld BASE hi | 35.42798834 | 35.42798834 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 point | 17.91204196 | 17.91204196 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 lo | 13.67039601 | 13.67039601 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld FROZEN1 hi | 27.10918433 | 27.10918433 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired point | -10.0300947 | -10.0300947 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired lo | -17.2028806 | -17.2028806 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired hi | -0.1324896212 | -0.1324896212 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired p | 0.04839516048 | 0.04839516048 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n | 135 | 135 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld paired n_scenes | 37 | 37 | 0 | EXACT |  |
| sens S8_volume_source_mesh_weld n_items | 135 | 135 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE point | 24.34789439 | 24.34789439 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE lo | 21.76832879 | 21.76832879 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes BASE hi | 26.3001798 | 26.3001798 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 point | 19.67205975 | 19.67205975 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 lo | 17.82036218 | 17.82036218 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes FROZEN1 hi | 22.04749399 | 22.04749399 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired point | -4.675834647 | -4.675834647 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired lo | -6.102071678 | -6.102071678 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired hi | -2.451880458 | -2.451880458 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n | 1050 | 1050 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes paired n_scenes | 248 | 248 | 0 | EXACT |  |
| sens S11_identity_bit_exact_scenes n_items | 1050 | 1050 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE point | 27.12369642 | 27.12369642 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE lo | 22.44515479 | 22.44515479 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes BASE hi | 35.19735124 | 35.19735124 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 point | 18.45013352 | 18.45013352 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 lo | 14.15082917 | 14.15082917 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes FROZEN1 hi | 26.47570708 | 26.47570708 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired point | -8.6735629 | -8.6735629 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired lo | -15.62509825 | -15.62509825 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired hi | -1.95573376 | -1.95573376 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired p | 0.01079892011 | 0.01079892011 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n | 159 | 159 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes paired n_scenes | 37 | 37 | 0 | EXACT |  |
| sens S11_identity_roundoff_only_scenes n_items | 159 | 159 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE point | 32.75914425 | 32.75914425 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE lo | 28.65374621 | 28.65374621 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes BASE hi | 37.38907286 | 37.38907286 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 point | 24.77448265 | 24.77448265 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 lo | 21.23215903 | 21.23215903 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes FROZEN1 hi | 28.93021077 | 28.93021077 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired point | -7.984661601 | -7.984661601 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired lo | -13.96661803 | -13.96661803 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired hi | -2.399721791 | -2.399721791 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired p | 0.00799920008 | 0.00799920008 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n | 278 | 278 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes paired n_scenes | 278 | 278 | 0 | EXACT |  |
| sens S7_kcal_all_kcal_ok_scenes n_scenes | 278 | 278 | 0 | EXACT |  |

## Official quantities not computed (or not matched) by the blind scorer

none

## Blind quantities the official summary lacks

194 blind records have no counterpart in the official summary; by section and statistic (number of records):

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
| 5 S1 | vol_ape_median | 4 |
| 5 S1 | vol_ape_median_delta | 2 |
| 5 S2 | vol_ape_median | 4 |
| 5 S2 | vol_ape_median_delta | 2 |
| 5 S3 | n_scenes | 3 |
| 5 S7 | N_scenes_kcal_ok | 1 |
| 5 S7 | kcal_scan_ape_mean | 2 |
| 5 S7 | kcal_scan_ape_mean_delta | 1 |
| 5 S7 | kcal_scan_sgn_median | 2 |
| 5 S7 | kcal_scan_sgn_median_delta | 1 |
| 5 S9 | vol_ape_median | 2 |
| 5 S9 | vol_ape_median_delta | 1 |
| 6.4 | N_scenes_kcal_population | 1 |
| 6.4 | UNDERPOWERED | 1 |
| 7.3 | harm_flag_count | 3 |
| 7.3 | harmful | 3 |
| 7.4 | admitted_by_component_rule | 2 |
| 7.4 | ships | 1 |
| 8.4 | cells_absent_from_rows | 9 |
| 8.4 | infra_rerun_ok_cells | 9 |
| 8.4 / 3.6 | crash_share | 9 |

