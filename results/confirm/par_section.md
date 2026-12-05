### Blind second scorer on the sealed rows

In this section "official" means the sealed scorer of this document (its values are those of `summary.json` and the published tables), and "blind scorer" means PAR's second scorer, written from the pre-registration text alone.

#### Freeze and what was opened

A second scorer (`pipeline/eval/par_blindscore.py`, sha256 `e2403e7753ea2ce21ed2c7ab654e38edef7ff431e2081e432223436a46c64d5e`, written from `docs/CONFIRM_PREREG.md` alone) scored the published rows of the sealed run first. Its output was frozen by commit `a6d4d3d28fd2d609eef17ffc50debf754965e6aa` on branch `par-tracks`, committed 2026-12-04 20:11:29 -06:00 (2026-12-05 02:11:29 UTC). The commit message says that it was written before any official summary of `results/confirm` was opened.

Opened before the freeze: `rows_items.csv`, `rows_scenes.csv` and `crash_rows.csv` of the roots main, v3b_nom, v3b_high, e2only and s9, and `rows.sha256` of the four roots that have one (the s9 root has none), exported file by file from commit `8e9187b6`. Each `rows.sha256` holds one line, the digest of `runs/`; none lists a row file. The 15 row files are identified by their git blob ids, which equal the ids in `8e9187b6` (15 of 15); their sha256 are in `results/par_blindscore/sealed/input_sha256.txt`.

Not opened before the freeze: any `summary.json` or `summary.md`, `results/confirm/variants`, `results/confirm/s9_report`, `results/confirm/recompute_main`, `results/confirm/accounting.md`, `results/confirm/post_run_jobs`, `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_ANATOMY.md`, `COORDINATION.md`, anything under `/home/nate/data/foodseg_main/`. Never opened, before or after: the official scorer `pipeline/eval/frozen_score.py`, its tests, any audit or recomputation code or output.

Opened after the freeze: `results/confirm/main/summary.json` and the `summary.json` of v3b_nom, v3b_high, s9 and e2only (commit `8e9187b6`); `variants.json`, `variants.md`, `s9.json` and `s9.md` (tip `7d74837c` of the branch `worktree-state-of-work-and-fixes`). The names of the other entries of `results/confirm` (`accounting.md`, `post_run_jobs`, `recompute_main`, `seal_check`) appeared in a directory listing; no content of them was read.

The masks-first rows (family M) were not published at the time of the run. They were not looked for and not scored. That part is pending.

#### Comparison with the official numbers

All sets are plate scenes. The main root has 285 scenes and 1209 scored GT items. Every leaf of each official file is either compared or listed (leaf coverage: official leaves minus compared minus listed).

| set | official file | EXACT | within bootstrap noise | DIFFERENT | official leaves | compared | listed | coverage gap |
|---|---|---|---|---|---|---|---|---|
| main root, committed defaults | `main/summary.json` | 1227 | 0 | 0 | 1227 | 1227 | 0 | 0 |
| S1, S2, S9 rows (published tables) | `variants.json`, `s9.json` | 65 | not available | 2 | 67 | 67 | 0 | 0 |
| S10 e2only root, committed defaults (22 scenes, 91 items, exploratory) | `e2only/summary.json` | 1221 | not available | 6 | 1227 | 1227 | 0 | 0 |
| S10 e2only root, `--found-only-clusters nonempty` (scorer of commit `978f758dee183b7daedf7bee90d703bd9bf57820`) | `e2only/summary.json` | 1227 | not available | 0 | 1227 | 1227 | 0 | 0 |

Main root: 1198 numbers and 29 labels or flags. The largest absolute difference among the EXACT numbers is 1.56e-17. The interval ends and p-values equal the official ones to 1e-9, so the bootstrap draws the same resamples. The labels H1, H2, H3a, H4 and H5 are SUPPORTED, H3b is NO HARM, the harm flags are empty, the ship decision is FROZEN1; the blind scorer's values equal the official ones.

The bound of the bootstrap noise (21 seeds) covers the main root only, so the published tables and the e2only root have no "within bootstrap noise" class.

Not compared leaf by leaf: the official summaries of v3b_nom (349 leaves), v3b_high (349 leaves) and s9 (53 leaves). The compare tool reads nine-arm roots only. Their S1, S2 and S9 rows are compared through the published tables (the 67 leaves above).

#### Every DIFFERENT value, with its class

Classes: (a) bug of the blind code; (b) two readings of the text; (c) no reading of the text gives the official number. There is no DIFFERENT in the main root.

| quantity | official | blind scorer (committed default) | class |
|---|---|---|---|
| S9, excluded minus included, interval low end | -3.752149084463203 | -3.8600074176038177 | (b) |
| S9, excluded minus included, interval high end | 8.139182670652488 | 7.847957714832204 | (b) |
| e2only, NAM8, median signed error of found items, low end | 3.740568230734076 | 2.8902287616112576 | (b) |
| e2only, NAM8, median signed error of found items, high end | 23.379540989300672 | 23.260324282713075 | (b) |
| e2only, NAM8, name accuracy among found items (exact), low end | 0.0967741935483871 | 0.0970873786407767 | (b) and (a) |
| e2only, NAM8, name accuracy among found items (exact), high end | 0.25555555555555554 | 0.25316455696202533 | (b) and (a) |
| e2only, NAM8, name accuracy among found items (price), low end | 0.12790079168728352 | 0.13131313131313133 | (b) and (a) |
| e2only, NAM8, name accuracy among found items (price), high end | 0.30928448699067246 | 0.3076923076923077 | (b) and (a) |

S9. The point estimate (3.2608764110098925) and both single-set intervals are EXACT. The text says only that BASE on the excluded scenes is "compared (median APE, CI)" with BASE on the included scenes; it fixes no draw order for two disjoint scene sets. Reading used by the blind scorer: one generator `default_rng(0)`, first the draw of the S9 set, then the draw of the included set. Reading the official interval follows: one generator, replicate by replicate first the draw of the included set, then the draw of the S9 set; it reproduces both interval ends with difference 0. The committed order and five other draw orders do not reproduce them (`results/par_blindscore/sealed/s9_draw_check.txt`). Over 21 seeds the blind scorer's two-set interval ends spread over [-3.95, -3.62] and [7.64, 9.18]; the official ends lie inside both ranges.

e2only, A09. The arm NAM8 has one scene with no found item (both items missed); no other (arm, scene) cell of any sealed root is like that. A09 asks whether the clusters of a found-only statistic are all scenes (the blind scorer's default) or the scenes that hold a unit. The official intervals follow the second reading: with the committed switch the two median leaves become EXACT. For the four ratio leaves (name accuracy among found items) the committed switch did not apply the second reading, because a missed item entered the ratio as a unit with denominator 0. That is a bug of the blind code in the switch (class (a)). It was fixed in commit `978f758dee183b7daedf7bee90d703bd9bf57820`, after the freeze, with the frozen outputs kept; the default outputs of the main and e2only roots are unchanged by the fix (records and summary equal to the frozen ones). A plain numpy recomputation (`results/par_blindscore/sealed_e2only/a09_ratio_check.txt`) with the 21 scenes that hold a found item reproduces the four official ends with difference 0. With the fix and the switch the e2only root is EXACT on 1227 of 1227 leaves.

#### Alternative readings of the register: switch table

Each line is one run of the blind scorer on the same roots (main root with the variant roots and S9) with one switch changed. Values marked ALTERNATIVE are not the blind scorer's default values. In every row below the blind scorer's default value equals the official value. The full list, with the secondary quantities that the official main summary does not report (counted per alternative), is `results/par_blindscore/sealed/switch_table.md` and `switch_changes.csv`.

| register | alternative reading (switch) | official leaves changed | hypothesis label, harm flag or ship decision | what the sealed rows say |
|---|---|---|---|---|
| A01 | missed share pooled over items (`--missed-share-basis items`) | 0 | none changes | not decidable |
| A03 | 90th percentile lower, higher, nearest, midpoint (`--pct-method`) | 9 each | none changes | the official 90th percentile is the linear one in all 9 arms; all four alternatives differ |
| A04 | RNRI as the mean of per-scene shares (`--rnri-basis scenes`) | 103 | none changes | the official RNRI is the pooled share over items |
| A05 | `norm_name` collapses blanks (`--name-norm collapse`) | 0 | none changes | not decidable |
| A05 | exact flag as published (`--exact-source published`) | 0 | none changes | not decidable |
| A06 | NOT SUPPORTED wins over SUPPORTED (`--label-precedence not_supported`) | 0 | none changes | not decidable |
| A09 | scenes holding a unit are the clusters (`--found-only-clusters nonempty`) | 0 in the main root | none changes | main root: not decidable; e2only root: the official follows this reading (see above) |
| A10 | per-item kcal APE on the kcal population (`--item-kcal-scope kcal_pop`) | 0 | none changes | not decidable: the official summary has no per-item kcal statistic (54 secondary quantities change) |
| A11 | `any_mass_suspect` as the OR of the item flags (`--mass-suspect-source items`) | 0 | none changes | not decidable |
| A16 | ties within 1e-9 (`--tie-tolerance 1e-9`) | 0 | none changes | not decidable |
| A23 | published `ape`, `signed`, `k_ape` columns (`--item-values published`) | 0 | none changes | not decidable |
| A25 | clusters of an item subset are all scenes (`--subset-clusters all_scenes`) | 22 | none changes | the official clusters are the scenes that hold a subset item |
| A28 | S4 leaves out scenes with unset `mesh_in_old_pool` (`--s4-unknown exclude`) | 0 | none changes | not decidable |

A03, the percentile definition. The 1209 scored items put the 90th percentile at position 1087.2 (linear) or 1087.5 (midpoint). The sealed rows separate the definitions. Values of the 90th percentile of the strict APE, per arm:

| 90th percentile of the strict APE | blind scorer = official (linear) | ALTERNATIVE lower | ALTERNATIVE higher | ALTERNATIVE nearest | ALTERNATIVE midpoint |
|---|---|---|---|---|---|
| BASE | 100.0482 | 100 | 100.2411 | 100 | 100.1205 |
| CAP | 83.24502 | 83.1048 | 83.80592 | 83.1048 | 83.45536 |
| FROZEN1 | 83.84819 | 83.80592 | 84.01728 | 83.80592 | 83.9116 |
| GTM_T0 | 105.7595 | 105.5503 | 106.5966 | 105.5503 | 106.0734 |
| GTM_T2 | 85.01316 | 84.98388 | 85.13029 | 84.98388 | 85.05708 |
| NAM8 | 84.17488 | 84.01728 | 84.8053 | 84.01728 | 84.41129 |
| ORN_T0 | 100.0567 | 100 | 100.2834 | 100 | 100.1417 |
| ORN_T2 | 83.84819 | 83.80592 | 84.01728 | 83.80592 | 83.9116 |
| SEG | 100.0567 | 100 | 100.2834 | 100 | 100.1417 |

A04, RNRI as the mean of per-scene shares (every changed leaf; labels H3a and H4 stay SUPPORTED):

| quantity | blind scorer = official | ALTERNATIVE |
|---|---|---|
| abs BASE rnri_exact point | 0.1472291 | 0.1468003 |
| abs BASE rnri_exact lo | 0.1230514 | 0.1227308 |
| abs BASE rnri_exact hi | 0.1730773 | 0.1727249 |
| abs BASE rnri_price point | 0.1803143 | 0.1849708 |
| abs BASE rnri_price lo | 0.154604 | 0.1588206 |
| abs BASE rnri_price hi | 0.2071625 | 0.2124064 |
| abs CAP rnri_exact point | 0.1439206 | 0.1473601 |
| abs CAP rnri_exact lo | 0.1202689 | 0.1229566 |
| abs CAP rnri_exact hi | 0.1691422 | 0.1736855 |
| abs CAP rnri_price point | 0.1679074 | 0.176934 |
| abs CAP rnri_price lo | 0.1435522 | 0.1514691 |
| abs CAP rnri_price hi | 0.1947511 | 0.2045781 |
| abs FROZEN1 rnri_exact point | 0.2845327 | 0.3040852 |
| abs FROZEN1 rnri_exact lo | 0.2576985 | 0.2739764 |
| abs FROZEN1 rnri_exact hi | 0.311344 | 0.3340689 |
| abs FROZEN1 rnri_price point | 0.3895782 | 0.4104428 |
| abs FROZEN1 rnri_price lo | 0.3605884 | 0.3783787 |
| abs FROZEN1 rnri_price hi | 0.4187826 | 0.4421976 |
| abs GTM_T2 rnri_exact point | 0.9991729 | 0.9994152 |
| abs GTM_T2 rnri_exact lo | 0.9974641 | 0.9982456 |
| abs GTM_T2 rnri_price point | 0.9991729 | 0.9994152 |
| abs GTM_T2 rnri_price lo | 0.9974641 | 0.9982456 |
| abs NAM8 rnri_exact point | 0.2373863 | 0.2424227 |
| abs NAM8 rnri_exact lo | 0.2078133 | 0.2122304 |
| abs NAM8 rnri_exact hi | 0.2689776 | 0.2738684 |
| abs NAM8 rnri_price point | 0.2704715 | 0.2790226 |
| abs NAM8 rnri_price lo | 0.2402273 | 0.2475265 |
| abs NAM8 rnri_price hi | 0.3023635 | 0.3118563 |
| abs ORN_T0 rnri_exact point | 0.9354839 | 0.9404762 |
| abs ORN_T0 rnri_exact lo | 0.916067 | 0.9217291 |
| abs ORN_T0 rnri_exact hi | 0.9542116 | 0.9583626 |
| abs ORN_T0 rnri_price point | 0.9404467 | 0.9469089 |
| abs ORN_T0 rnri_price lo | 0.9214112 | 0.9293233 |
| abs ORN_T0 rnri_price hi | 0.9583673 | 0.9634586 |
| abs ORN_T2 rnri_exact point | 0.9445823 | 0.9467335 |
| abs ORN_T2 rnri_exact lo | 0.9272727 | 0.9288302 |
| abs ORN_T2 rnri_exact hi | 0.9610169 | 0.9633083 |
| abs ORN_T2 rnri_price point | 0.9511993 | 0.9549206 |
| abs ORN_T2 rnri_price lo | 0.93517 | 0.9387212 |
| abs ORN_T2 rnri_price hi | 0.9663873 | 0.9695405 |
| abs SEG rnri_exact point | 0.2812242 | 0.3006934 |
| abs SEG rnri_exact lo | 0.2541663 | 0.2704758 |
| abs SEG rnri_exact hi | 0.3092437 | 0.3314887 |
| abs SEG rnri_price point | 0.3862696 | 0.4076525 |
| abs SEG rnri_price lo | 0.3569662 | 0.3757464 |
| abs SEG rnri_price hi | 0.4165962 | 0.4403515 |
| C1 rnri_exact point | 0.1373036 | 0.1572849 |
| C1 rnri_exact lo | 0.1057375 | 0.1231406 |
| C1 rnri_exact hi | 0.1684563 | 0.1911782 |
| C1 rnri_price point | 0.2092639 | 0.225472 |
| C1 rnri_price lo | 0.1755273 | 0.1892312 |
| C1 rnri_price hi | 0.2426299 | 0.2614048 |
| C2 rnri_exact point | -0.003308519 | 0.0005597327 |
| C2 rnri_exact lo | -0.02015156 | -0.01535568 |
| C2 rnri_exact hi | 0.01313629 | 0.01684252 |
| C2 rnri_exact p | 0.7515248 | 0.9429057 |
| C2 rnri_price point | -0.01240695 | -0.008036759 |
| C2 rnri_price lo | -0.03005008 | -0.02553947 |
| C2 rnri_price hi | 0.005700442 | 0.009858605 |
| C2 rnri_price p | 0.1889811 | 0.379562 |
| C3 rnri_exact point | 0.133995 | 0.1538931 |
| C3 rnri_exact lo | 0.1015686 | 0.1196145 |
| C3 rnri_exact hi | 0.1662531 | 0.1873688 |
| C3 rnri_price point | 0.2059553 | 0.2226817 |
| C3 rnri_price lo | 0.1724422 | 0.1873183 |
| C3 rnri_price hi | 0.2391676 | 0.2579371 |
| C4 rnri_exact point | 0.1406121 | 0.1567251 |
| C4 rnri_exact lo | 0.1081539 | 0.1211527 |
| C4 rnri_exact hi | 0.1719801 | 0.1915129 |
| C4 rnri_price point | 0.2216708 | 0.2335088 |
| C4 rnri_price lo | 0.1878488 | 0.1973012 |
| C4 rnri_price hi | 0.2542815 | 0.2690228 |
| C5 rnri_exact point | 0.003308519 | 0.003391813 |
| C5 rnri_exact lo | -0.01420277 | -0.01627423 |
| C5 rnri_exact hi | 0.02044331 | 0.02280764 |
| C5 rnri_exact p | 0.7513249 | 0.7375262 |
| C5 rnri_price point | 0.003308519 | 0.002790309 |
| C5 rnri_price lo | -0.01395731 | -0.01610714 |
| C5 rnri_price hi | 0.02069536 | 0.02160443 |
| C5 rnri_price p | 0.7487251 | 0.7683232 |
| C6 rnri_exact point | -0.0008271299 | -0.0005847953 |
| C6 rnri_exact lo | -0.002535926 | -0.001754386 |
| C6 rnri_price point | -0.0008271299 | -0.0005847953 |
| C6 rnri_price lo | -0.002535926 | -0.001754386 |
| C7 rnri_exact point | 0.0471464 | 0.06166249 |
| C7 rnri_exact lo | 0.01697621 | 0.02925522 |
| C7 rnri_exact hi | 0.07672645 | 0.09355075 |
| C7 rnri_exact p | 0.0029997 | 0.00039996 |
| C7 rnri_price point | 0.1191067 | 0.1314202 |
| C7 rnri_price lo | 0.08754972 | 0.09774332 |
| C7 rnri_price hi | 0.1504574 | 0.1648626 |
| C9 rnri_exact point | 0.09015715 | 0.09562239 |
| C9 rnri_exact lo | 0.06574647 | 0.07143525 |
| C9 rnri_exact hi | 0.1149523 | 0.1203511 |
| C9 rnri_price point | 0.09015715 | 0.0940518 |
| C9 rnri_price lo | 0.06422746 | 0.06834566 |
| C9 rnri_price hi | 0.1167225 | 0.1204764 |
| H3a point | 0.2059553 | 0.2226817 |
| H3a lo | 0.1724422 | 0.1873183 |
| H3a hi | 0.2391676 | 0.2579371 |
| H4 point | 0.1191067 | 0.1314202 |
| H4 lo | 0.08754972 | 0.09774332 |
| H4 hi | 0.1504574 | 0.1648626 |

A25, clusters of an item subset are all scenes (every changed leaf):

| quantity | blind scorer = official | ALTERNATIVE |
|---|---|---|
| sens S3_fresh_families FROZEN1 hi | 24.3246 | 24.46357 |
| sens S3_fresh_families paired lo | -6.415333 | -6.409887 |
| sens S3_fresh_families paired hi | -2.219735 | -2.271517 |
| sens S3_fresh_families paired p | 0.00019998 | 0.00059994 |
| sens S3_fresh_families paired n_scenes | 282 | 285 |
| sens S3_seen_families BASE hi | 23.55631 | 23.61086 |
| sens S3_seen_families paired lo | -9.392159 | -9.379751 |
| sens S3_seen_families paired hi | -2.982784 | -2.965125 |
| sens S3_seen_families paired p | 0.00039996 | 0.00019998 |
| sens S3_seen_families paired n_scenes | 179 | 285 |
| sens S5_convex BASE hi | 11.84336 | 11.85811 |
| sens S5_convex FROZEN1 lo | 7.774664 | 7.779817 |
| sens S5_convex paired lo | -2.9307 | -2.903718 |
| sens S5_convex paired hi | 0.2356428 | 0.2003925 |
| sens S5_convex paired p | 0.1075892 | 0.1039896 |
| sens S5_convex paired n_scenes | 181 | 285 |
| sens S5_concave BASE lo | 28.09146 | 28.16231 |
| sens S5_concave BASE hi | 33.57397 | 33.57053 |
| sens S5_concave FROZEN1 hi | 28.08293 | 28.0702 |
| sens S5_concave paired lo | -7.716563 | -7.778891 |
| sens S5_concave paired hi | -2.806221 | -2.813314 |
| sens S5_concave paired n_scenes | 277 | 285 |

A09 on the e2only root is in the section above (6 leaves). No other switch was run on the e2only root.

Entries without a switch (one line each; a figure comes from `results/par_blindscore/sealed/register_checks_no_switch.txt` or the compare files):

| register | what the sealed rows say |
|---|---|
| A02 | the official per-scan volume APE, per-plate kcal APE and per-plate signed kcal are medians (EXACT, all 9 arms); the mean has no official counterpart |
| A07 | H4 is SUPPORTED and its exact-level interval is [0.017, 0.077]; the caveat condition did not arise: not decidable |
| A08 | the official summary reports the signed-error contrast over all items (`median_signed_all` of C1 to C7 and C9, EXACT); the other two versions have no official counterpart |
| A12 | the official runtime is the median per scene (EXACT, all 9 arms); the mean has no official counterpart |
| A13 | see S9 above: an unpaired, independent resampling reproduces the official interval exactly once the draw order of the two sets is that of the official run |
| A14 | no scene of v3b_nom or v3b_high lacks BASE or FROZEN1 (285 scenes each): not decidable |
| A15 | the main root has N = 285. The e2only root has N = 22: official H1 INCONCLUSIVE, H2, H4 and H5 NOT SHOWN; the blind scorer's labels equal them, which is the reading "for H1 only" |
| A17 | the ship decision is FROZEN1 by the H1 rule, not by the component rule: not decidable |
| A18 | draw convention of the bootstrap: confirmed, all interval ends and p-values of the main root are EXACT |
| A19 | no crash cell in any sealed root (`crash_rows.csv` holds only its header): not decidable |
| A20 | 0 of 10881 item rows were closed by "exact implies price": not decidable |
| A21 | masks-first rows pending |
| A22 | the official mean extra volume share equals the mean of the published column (EXACT, all 9 arms); 11 of 2565 cells hold a published share that differs from the share implied by `tot_v_sgn` (largest 0.00376) |
| A24 | 0 of 10881 scored items lack a row in a live cell: not decidable |
| A26 | five arms (BASE, CAP, GTM_T2, ORN_T0, SEG) have an even number of found items with different middle values; the official median signed error of found items equals the mean of the two middle values (EXACT) |
| A27 | no item with an empty family and no crash cell: not decidable |

#### Answer

No alternative reading changes a hypothesis label, a harm flag or the ship decision: in all 16 runs on the main root the labels H1 to H5 and H3b, the harm flags and criteria of FROZEN1, CAP and SEG, and the ship decision FROZEN1 equal those of the blind scorer's default run, which equal the official ones.
