# Switch table, SEALED rows

Scorer sha256 `039116d3975fd8f7`; default run: 543 records; official leaves compared per run: 1227 (the main summary, `summary.json`). Each alternative below is one run with the named switch and every other switch at its default.

| register | alternative reading | official leaves changed | hypothesis label / harm flag / ship decision | other blind quantities changed |
|---|---|---|---|---|
| A01 | missed share pooled over items (default: mean over scenes) (`--missed-share-basis items`) | 0 | none changes | 0 |
| A03 | 90th percentile, lower (`--pct-method lower`) | 9 | none changes | 13 |
| A03 | 90th percentile, higher (`--pct-method higher`) | 9 | none changes | 12 |
| A03 | 90th percentile, nearest (`--pct-method nearest`) | 9 | none changes | 10 |
| A03 | 90th percentile, midpoint (`--pct-method midpoint`) | 9 | none changes | 10 |
| A04 | RNRI as the mean of per-scene shares (default: pooled over items) (`--rnri-basis scenes`) | 103 | none changes | 14 |
| A05 | norm_name collapses blanks (`--name-norm collapse`) | 0 | none changes | 0 |
| A05 | exact flag as published (default: recomputed) (`--exact-source published`) | 0 | none changes | 0 |
| A06 | NOT SUPPORTED wins when U < 0 and L > -2.0 both hold (`--label-precedence not_supported`) | 0 | none changes | 0 |
| A09 | clusters of found-only statistics: scenes holding a unit (default: all scenes) (`--found-only-clusters nonempty`) | 0 | none changes | 33 |
| A10 | per-item kcal APE on the kcal population (default: all non-suspect items) (`--item-kcal-scope kcal_pop`) | 0 | none changes | 54 |
| A11 | any_mass_suspect = OR of the item flags (default: published column) (`--mass-suspect-source items`) | 0 | none changes | 0 |
| A16 | ties within 1e-9 (default: strict comparisons) (`--tie-tolerance 1e-9`) | 0 | none changes | 0 |
| A23 | published ape, signed and k_ape columns (default: recomputed) (`--item-values published`) | 0 | none changes | 0 |
| A25 | clusters of an item subset: every scene (default: scenes with items) (`--subset-clusters all_scenes`) | 22 | none changes | 0 |
| A28 | S4: a scene with unset mesh_in_old_pool is left out (default: it qualifies) (`--s4-unknown exclude`) | 0 | none changes | 0 |

## Every official leaf that an alternative reading changes

### A03: 90th percentile, lower

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| abs BASE p90_ape | 100.0482164 | 100.0482164 | 100 | EXACT | DIFFERENT |
| abs CAP p90_ape | 83.24502417 | 83.24502417 | 83.10480055 | EXACT | DIFFERENT |
| abs FROZEN1 p90_ape | 83.8481906 | 83.8481906 | 83.80591866 | EXACT | DIFFERENT |
| abs GTM_T0 p90_ape | 105.7595381 | 105.7595381 | 105.5502654 | EXACT | DIFFERENT |
| abs GTM_T2 p90_ape | 85.01315893 | 85.01315893 | 84.98387556 | EXACT | DIFFERENT |
| abs NAM8 p90_ape | 84.17488336 | 84.17488336 | 84.01727839 | EXACT | DIFFERENT |
| abs ORN_T0 p90_ape | 100.0566892 | 100.0566892 | 100 | EXACT | DIFFERENT |
| abs ORN_T2 p90_ape | 83.8481906 | 83.8481906 | 83.80591866 | EXACT | DIFFERENT |
| abs SEG p90_ape | 100.0566892 | 100.0566892 | 100 | EXACT | DIFFERENT |

### A03: 90th percentile, higher

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| abs BASE p90_ape | 100.0482164 | 100.0482164 | 100.2410818 | EXACT | DIFFERENT |
| abs CAP p90_ape | 83.24502417 | 83.24502417 | 83.80591866 | EXACT | DIFFERENT |
| abs FROZEN1 p90_ape | 83.8481906 | 83.8481906 | 84.01727839 | EXACT | DIFFERENT |
| abs GTM_T0 p90_ape | 105.7595381 | 105.7595381 | 106.5966291 | EXACT | DIFFERENT |
| abs GTM_T2 p90_ape | 85.01315893 | 85.01315893 | 85.1302924 | EXACT | DIFFERENT |
| abs NAM8 p90_ape | 84.17488336 | 84.17488336 | 84.80530327 | EXACT | DIFFERENT |
| abs ORN_T0 p90_ape | 100.0566892 | 100.0566892 | 100.2834462 | EXACT | DIFFERENT |
| abs ORN_T2 p90_ape | 83.8481906 | 83.8481906 | 84.01727839 | EXACT | DIFFERENT |
| abs SEG p90_ape | 100.0566892 | 100.0566892 | 100.2834462 | EXACT | DIFFERENT |

### A03: 90th percentile, nearest

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| abs BASE p90_ape | 100.0482164 | 100.0482164 | 100 | EXACT | DIFFERENT |
| abs CAP p90_ape | 83.24502417 | 83.24502417 | 83.10480055 | EXACT | DIFFERENT |
| abs FROZEN1 p90_ape | 83.8481906 | 83.8481906 | 83.80591866 | EXACT | DIFFERENT |
| abs GTM_T0 p90_ape | 105.7595381 | 105.7595381 | 105.5502654 | EXACT | DIFFERENT |
| abs GTM_T2 p90_ape | 85.01315893 | 85.01315893 | 84.98387556 | EXACT | DIFFERENT |
| abs NAM8 p90_ape | 84.17488336 | 84.17488336 | 84.01727839 | EXACT | DIFFERENT |
| abs ORN_T0 p90_ape | 100.0566892 | 100.0566892 | 100 | EXACT | DIFFERENT |
| abs ORN_T2 p90_ape | 83.8481906 | 83.8481906 | 83.80591866 | EXACT | DIFFERENT |
| abs SEG p90_ape | 100.0566892 | 100.0566892 | 100 | EXACT | DIFFERENT |

### A03: 90th percentile, midpoint

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| abs BASE p90_ape | 100.0482164 | 100.0482164 | 100.1205409 | EXACT | DIFFERENT |
| abs CAP p90_ape | 83.24502417 | 83.24502417 | 83.4553596 | EXACT | DIFFERENT |
| abs FROZEN1 p90_ape | 83.8481906 | 83.8481906 | 83.91159852 | EXACT | DIFFERENT |
| abs GTM_T0 p90_ape | 105.7595381 | 105.7595381 | 106.0734472 | EXACT | DIFFERENT |
| abs GTM_T2 p90_ape | 85.01315893 | 85.01315893 | 85.05708398 | EXACT | DIFFERENT |
| abs NAM8 p90_ape | 84.17488336 | 84.17488336 | 84.41129083 | EXACT | DIFFERENT |
| abs ORN_T0 p90_ape | 100.0566892 | 100.0566892 | 100.1417231 | EXACT | DIFFERENT |
| abs ORN_T2 p90_ape | 83.8481906 | 83.8481906 | 83.91159852 | EXACT | DIFFERENT |
| abs SEG p90_ape | 100.0566892 | 100.0566892 | 100.1417231 | EXACT | DIFFERENT |

### A04: RNRI as the mean of per-scene shares (default: pooled over items)

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| abs BASE rnri_exact point | 0.147229115 | 0.147229115 | 0.1468003342 | EXACT | DIFFERENT |
| abs BASE rnri_exact lo | 0.1230513599 | 0.1230513599 | 0.1227307853 | EXACT | MC |
| abs BASE rnri_exact hi | 0.1730773175 | 0.1730773175 | 0.1727249373 | EXACT | MC |
| abs BASE rnri_price point | 0.1803143093 | 0.1803143093 | 0.1849707602 | EXACT | DIFFERENT |
| abs BASE rnri_price lo | 0.1546039578 | 0.1546039578 | 0.1588205931 | EXACT | DIFFERENT |
| abs BASE rnri_price hi | 0.2071624663 | 0.2071624663 | 0.2124064327 | EXACT | DIFFERENT |
| abs CAP rnri_exact point | 0.1439205955 | 0.1439205955 | 0.1473600668 | EXACT | DIFFERENT |
| abs CAP rnri_exact lo | 0.1202688622 | 0.1202688622 | 0.1229565581 | EXACT | DIFFERENT |
| abs CAP rnri_exact hi | 0.1691422221 | 0.1691422221 | 0.1736854637 | EXACT | DIFFERENT |
| abs CAP rnri_price point | 0.1679073615 | 0.1679073615 | 0.1769340017 | EXACT | DIFFERENT |
| abs CAP rnri_price lo | 0.1435522133 | 0.1435522133 | 0.1514690894 | EXACT | DIFFERENT |
| abs CAP rnri_price hi | 0.194751057 | 0.194751057 | 0.2045781119 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_exact point | 0.2845326716 | 0.2845326716 | 0.304085213 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_exact lo | 0.2576985413 | 0.2576985413 | 0.2739763993 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_exact hi | 0.3113439773 | 0.3113439773 | 0.3340689223 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_price point | 0.3895781638 | 0.3895781638 | 0.4104427736 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_price lo | 0.3605884214 | 0.3605884214 | 0.378378655 | EXACT | DIFFERENT |
| abs FROZEN1 rnri_price hi | 0.418782624 | 0.418782624 | 0.4421975773 | EXACT | DIFFERENT |
| abs GTM_T2 rnri_exact point | 0.9991728701 | 0.9991728701 | 0.9994152047 | EXACT | DIFFERENT |
| abs GTM_T2 rnri_exact lo | 0.9974640744 | 0.9974640744 | 0.998245614 | EXACT | DIFFERENT |
| abs GTM_T2 rnri_price point | 0.9991728701 | 0.9991728701 | 0.9994152047 | EXACT | DIFFERENT |
| abs GTM_T2 rnri_price lo | 0.9974640744 | 0.9974640744 | 0.998245614 | EXACT | DIFFERENT |
| abs NAM8 rnri_exact point | 0.2373862696 | 0.2373862696 | 0.2424227235 | EXACT | DIFFERENT |
| abs NAM8 rnri_exact lo | 0.2078132591 | 0.2078132591 | 0.2122303676 | EXACT | DIFFERENT |
| abs NAM8 rnri_exact hi | 0.2689776214 | 0.2689776214 | 0.2738684211 | EXACT | DIFFERENT |
| abs NAM8 rnri_price point | 0.270471464 | 0.270471464 | 0.2790225564 | EXACT | DIFFERENT |
| abs NAM8 rnri_price lo | 0.2402273169 | 0.2402273169 | 0.2475265246 | EXACT | DIFFERENT |
| abs NAM8 rnri_price hi | 0.3023635226 | 0.3023635226 | 0.3118563074 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_exact point | 0.935483871 | 0.935483871 | 0.9404761905 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_exact lo | 0.9160670011 | 0.9160670011 | 0.9217291145 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_exact hi | 0.954211615 | 0.954211615 | 0.9583625731 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_price point | 0.9404466501 | 0.9404466501 | 0.946908939 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_price lo | 0.9214112197 | 0.9214112197 | 0.9293233083 | EXACT | DIFFERENT |
| abs ORN_T0 rnri_price hi | 0.9583673469 | 0.9583673469 | 0.9634586466 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_exact point | 0.9445822994 | 0.9445822994 | 0.9467335004 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_exact lo | 0.9272727273 | 0.9272727273 | 0.9288302005 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_exact hi | 0.9610169492 | 0.9610169492 | 0.9633082707 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_price point | 0.9511993383 | 0.9511993383 | 0.9549206349 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_price lo | 0.9351699762 | 0.9351699762 | 0.9387211779 | EXACT | DIFFERENT |
| abs ORN_T2 rnri_price hi | 0.9663872602 | 0.9663872602 | 0.969540518 | EXACT | DIFFERENT |
| abs SEG rnri_exact point | 0.2812241522 | 0.2812241522 | 0.3006934002 | EXACT | DIFFERENT |
| abs SEG rnri_exact lo | 0.2541663206 | 0.2541663206 | 0.2704757728 | EXACT | DIFFERENT |
| abs SEG rnri_exact hi | 0.3092436975 | 0.3092436975 | 0.3314887218 | EXACT | DIFFERENT |
| abs SEG rnri_price point | 0.3862696443 | 0.3862696443 | 0.4076524645 | EXACT | DIFFERENT |
| abs SEG rnri_price lo | 0.3569661995 | 0.3569661995 | 0.3757464495 | EXACT | DIFFERENT |
| abs SEG rnri_price hi | 0.4165961572 | 0.4165961572 | 0.4403515038 | EXACT | DIFFERENT |
| C1 rnri_exact point | 0.1373035567 | 0.1373035567 | 0.1572848789 | EXACT | DIFFERENT |
| C1 rnri_exact lo | 0.105737523 | 0.105737523 | 0.1231405597 | EXACT | DIFFERENT |
| C1 rnri_exact hi | 0.1684562693 | 0.1684562693 | 0.1911781537 | EXACT | DIFFERENT |
| C1 rnri_price point | 0.2092638544 | 0.2092638544 | 0.2254720134 | EXACT | DIFFERENT |
| C1 rnri_price lo | 0.1755273242 | 0.1755273242 | 0.189231203 | EXACT | DIFFERENT |
| C1 rnri_price hi | 0.2426298889 | 0.2426298889 | 0.2614047619 | EXACT | DIFFERENT |
| C2 rnri_exact point | -0.003308519438 | -0.003308519438 | 0.000559732665 | EXACT | DIFFERENT |
| C2 rnri_exact lo | -0.02015155684 | -0.02015155684 | -0.01535568087 | EXACT | DIFFERENT |
| C2 rnri_exact hi | 0.013136289 | 0.013136289 | 0.01684252297 | EXACT | DIFFERENT |
| C2 rnri_exact p | 0.7515248475 | 0.7515248475 | 0.9429057094 | EXACT | DIFFERENT |
| C2 rnri_price point | -0.01240694789 | -0.01240694789 | -0.008036758563 | EXACT | DIFFERENT |
| C2 rnri_price lo | -0.03005008347 | -0.03005008347 | -0.02553947368 | EXACT | DIFFERENT |
| C2 rnri_price hi | 0.005700441876 | 0.005700441876 | 0.009858604845 | EXACT | DIFFERENT |
| C2 rnri_price p | 0.1889811019 | 0.1889811019 | 0.3795620438 | EXACT | DIFFERENT |
| C3 rnri_exact point | 0.1339950372 | 0.1339950372 | 0.153893066 | EXACT | DIFFERENT |
| C3 rnri_exact lo | 0.10156863 | 0.10156863 | 0.1196144528 | EXACT | DIFFERENT |
| C3 rnri_exact hi | 0.1662531017 | 0.1662531017 | 0.1873688388 | EXACT | DIFFERENT |
| C3 rnri_price point | 0.205955335 | 0.205955335 | 0.2226817043 | EXACT | DIFFERENT |
| C3 rnri_price lo | 0.1724422442 | 0.1724422442 | 0.1873182957 | EXACT | DIFFERENT |
| C3 rnri_price hi | 0.2391675664 | 0.2391675664 | 0.2579371345 | EXACT | DIFFERENT |
| C4 rnri_exact point | 0.1406120761 | 0.1406120761 | 0.1567251462 | EXACT | DIFFERENT |
| C4 rnri_exact lo | 0.1081539128 | 0.1081539128 | 0.1211526734 | EXACT | DIFFERENT |
| C4 rnri_exact hi | 0.1719801234 | 0.1719801234 | 0.191512949 | EXACT | DIFFERENT |
| C4 rnri_price point | 0.2216708023 | 0.2216708023 | 0.2335087719 | EXACT | DIFFERENT |
| C4 rnri_price lo | 0.1878488028 | 0.1878488028 | 0.1973011696 | EXACT | DIFFERENT |
| C4 rnri_price hi | 0.2542814716 | 0.2542814716 | 0.2690227652 | EXACT | DIFFERENT |
| C5 rnri_exact point | 0.003308519438 | 0.003308519438 | 0.003391812865 | EXACT | DIFFERENT |
| C5 rnri_exact lo | -0.01420276633 | -0.01420276633 | -0.01627422723 | EXACT | DIFFERENT |
| C5 rnri_exact hi | 0.02044331353 | 0.02044331353 | 0.02280764411 | EXACT | DIFFERENT |
| C5 rnri_exact p | 0.7513248675 | 0.7513248675 | 0.7375262474 | EXACT | MC |
| C5 rnri_price point | 0.003308519438 | 0.003308519438 | 0.002790309106 | EXACT | DIFFERENT |
| C5 rnri_price lo | -0.01395730706 | -0.01395730706 | -0.01610714286 | EXACT | DIFFERENT |
| C5 rnri_price hi | 0.02069536424 | 0.02069536424 | 0.02160442774 | EXACT | DIFFERENT |
| C5 rnri_price p | 0.7487251275 | 0.7487251275 | 0.7683231677 | EXACT | MC |
| C6 rnri_exact point | -0.0008271298594 | -0.0008271298594 | -0.0005847953216 | EXACT | DIFFERENT |
| C6 rnri_exact lo | -0.002535925613 | -0.002535925613 | -0.001754385965 | EXACT | DIFFERENT |
| C6 rnri_price point | -0.0008271298594 | -0.0008271298594 | -0.0005847953216 | EXACT | DIFFERENT |
| C6 rnri_price lo | -0.002535925613 | -0.002535925613 | -0.001754385965 | EXACT | DIFFERENT |
| C7 rnri_exact point | 0.04714640199 | 0.04714640199 | 0.06166248956 | EXACT | DIFFERENT |
| C7 rnri_exact lo | 0.01697621336 | 0.01697621336 | 0.02925522139 | EXACT | DIFFERENT |
| C7 rnri_exact hi | 0.07672644936 | 0.07672644936 | 0.09355075188 | EXACT | DIFFERENT |
| C7 rnri_exact p | 0.00299970003 | 0.00299970003 | 0.000399960004 | EXACT | MC |
| C7 rnri_price point | 0.1191066998 | 0.1191066998 | 0.1314202172 | EXACT | DIFFERENT |
| C7 rnri_price lo | 0.08754971994 | 0.08754971994 | 0.09774331662 | EXACT | DIFFERENT |
| C7 rnri_price hi | 0.1504573836 | 0.1504573836 | 0.1648625731 | EXACT | DIFFERENT |
| C9 rnri_exact point | 0.09015715467 | 0.09015715467 | 0.09562238931 | EXACT | DIFFERENT |
| C9 rnri_exact lo | 0.06574646979 | 0.06574646979 | 0.0714352548 | EXACT | DIFFERENT |
| C9 rnri_exact hi | 0.1149522505 | 0.1149522505 | 0.120351086 | EXACT | DIFFERENT |
| C9 rnri_price point | 0.09015715467 | 0.09015715467 | 0.09405179616 | EXACT | DIFFERENT |
| C9 rnri_price lo | 0.06422745581 | 0.06422745581 | 0.06834565581 | EXACT | DIFFERENT |
| C9 rnri_price hi | 0.1167224875 | 0.1167224875 | 0.1204763993 | EXACT | DIFFERENT |
| H3a point | 0.205955335 | 0.205955335 | 0.2226817043 | EXACT | DIFFERENT |
| H3a lo | 0.1724422442 | 0.1724422442 | 0.1873182957 | EXACT | DIFFERENT |
| H3a hi | 0.2391675664 | 0.2391675664 | 0.2579371345 | EXACT | DIFFERENT |
| H4 point | 0.1191066998 | 0.1191066998 | 0.1314202172 | EXACT | DIFFERENT |
| H4 lo | 0.08754971994 | 0.08754971994 | 0.09774331662 | EXACT | DIFFERENT |
| H4 hi | 0.1504573836 | 0.1504573836 | 0.1648625731 | EXACT | DIFFERENT |

### A25: clusters of an item subset: every scene (default: scenes with items)

| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |
|---|---|---|---|---|---|
| sens S3_fresh_families FROZEN1 hi | 24.32460076 | 24.32460076 | 24.46356951 | EXACT | MC |
| sens S3_fresh_families paired lo | -6.415332516 | -6.415332516 | -6.409887024 | EXACT | MC |
| sens S3_fresh_families paired hi | -2.219735163 | -2.219735163 | -2.271517176 | EXACT | MC |
| sens S3_fresh_families paired p | 0.000199980002 | 0.000199980002 | 0.000599940006 | EXACT | MC |
| sens S3_fresh_families paired n_scenes | 282 | 282 | 285 | EXACT | DIFFERENT |
| sens S3_seen_families BASE hi | 23.55630964 | 23.55630964 | 23.61085777 | EXACT | MC |
| sens S3_seen_families paired lo | -9.392158682 | -9.392158682 | -9.379751342 | EXACT | MC |
| sens S3_seen_families paired hi | -2.982784373 | -2.982784373 | -2.965125027 | EXACT | MC |
| sens S3_seen_families paired p | 0.000399960004 | 0.000399960004 | 0.000199980002 | EXACT | MC |
| sens S3_seen_families paired n_scenes | 179 | 179 | 285 | EXACT | DIFFERENT |
| sens S5_convex BASE hi | 11.84336304 | 11.84336304 | 11.85811064 | EXACT | MC |
| sens S5_convex FROZEN1 lo | 7.774663967 | 7.774663967 | 7.779816978 | EXACT | MC |
| sens S5_convex paired lo | -2.930700084 | -2.930700084 | -2.903718084 | EXACT | MC |
| sens S5_convex paired hi | 0.2356428366 | 0.2356428366 | 0.2003925451 | EXACT | MC |
| sens S5_convex paired p | 0.1075892411 | 0.1075892411 | 0.103989601 | EXACT | MC |
| sens S5_convex paired n_scenes | 181 | 181 | 285 | EXACT | DIFFERENT |
| sens S5_concave BASE lo | 28.09145912 | 28.09145912 | 28.16231283 | EXACT | MC |
| sens S5_concave BASE hi | 33.57397318 | 33.57397318 | 33.57053089 | EXACT | MC |
| sens S5_concave FROZEN1 hi | 28.0829272 | 28.0829272 | 28.07019762 | EXACT | MC |
| sens S5_concave paired lo | -7.716563153 | -7.716563153 | -7.778891201 | EXACT | MC |
| sens S5_concave paired hi | -2.806221492 | -2.806221492 | -2.813314011 | EXACT | MC |
| sens S5_concave paired n_scenes | 277 | 277 | 285 | EXACT | DIFFERENT |

## Blind quantities outside the official main summary that an alternative reading changes (S1 / S2 / S9 rows listed, others counted)

### A03: 90th percentile, lower: 13 changed

other sections (number of changed fields): 3.6: 13

### A03: 90th percentile, higher: 12 changed

other sections (number of changed fields): 3.6: 12

### A03: 90th percentile, nearest: 10 changed

other sections (number of changed fields): 3.6: 10

### A03: 90th percentile, midpoint: 10 changed

other sections (number of changed fields): 3.6: 10

### A04: RNRI as the mean of per-scene shares (default: pooled over items): 14 changed

other sections (number of changed fields): 2.2 / 3.5 C8: 8, 4 / 7: 6

### A09: clusters of found-only statistics: scenes holding a unit (default: all scenes): 33 changed

other sections (number of changed fields): 3.4 (secondary): 33

### A10: per-item kcal APE on the kcal population (default: all non-suspect items): 54 changed

other sections (number of changed fields): 3.4 (secondary): 54

