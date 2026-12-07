# Stage 2 (docs/FULL_PLATES_CHAIN.md section 0), independent re-derivation by a second hand

Tool `pipeline/tools/fullplates_indep2.py` (numpy and pandas only), compare step `fullplates_indep2_compare.py`, this report `fullplates_indep2_report.py`. Commits: own numbers 9cd31f8a, own HOLD numbers 38f7562b, compare 5e039776. Inputs hashed in own_stamp.json. Tool sha256 of the run step: `a07ca6fce10e521612bcb67fe084d3e9d6056e8b23e13a2d4b5ad9a7491a4cf3`.

## 0. Verdict

**The verdict of the rule is reproduced.** C1 does not hold (fails condition 1 only: upper end of the family-clustered interval 0.3809, not below 0). C2 does not hold (fails conditions 3 and 5: condition 3 by 0.00131 points on `iphone_v2` at 80 mL and above, condition 5 by 0.2187 points). Neither arm is named primary for the chain's masks by 0.6.

Numbers compared with the first worker's committed result files: 69237 pairs against stage 2's files, of which 58768 numeric pairs equal to 1e-9 (largest absolute difference 9.66e-13), 10469 text or flag pairs equal, 0 equal only at a looser tolerance, **0 different**. Plus 720 self-checks of my compare-time code against my own committed numbers (all equal). Details in section 9; two readings of mine that first disagreed (intervals of strata, a tie rule) are listed there and are my slips, not errors of the first worker.

## 1. Discipline log (what was opened, what was not)

Read before my numbers were committed: docs/FULL_PLATES_CHAIN.md lines 1 to 94 (section 0 with amendment 0.10 A1), docs/FULL_PLATES.md section 0, docs/SIZE_POLICY.md 0.4, docs/CONFIRM_PREREG.md section 3; as data: tv_rows_{val,s1_main,s1_v3b}.csv, manifest_{val,s1_main,s1_v3b}.json, the published rows_items.csv / rows_scenes.csv of the three roots, rows_slim.csv.gz, results/frozen2/hold_families.txt, eval.szp_meta (source, and called), eval.voldial_r2a.log_blend (source, and called).

Not opened before the commit 9cd31f8a: pipeline/eval/fullplates_chain.py and its tests and mutation tool, docs/FULL_PLATES_CHAIN.md from section 1, STATUS_stage2_score.md, the COORDINATION entry, docs/CONFIRM_RESULTS.md, every other file under results/fullplates/stage2/. **Not opened at all, even afterwards:** pipeline/eval/fullplates_chain.py, its tests and mutation tool, docs/FULL_PLATES_CHAIN.md from section 1, STATUS_stage2_score.md, COORDINATION.md, docs/CONFIRM_RESULTS.md, TABLES_CHAIN.md, mutants_*.json, SOURCES.json. No graph query (graphify) was made, because a query could have returned text of the forbidden module. The skill `be-more-ambitious` is not in the skill list of this session and could not be invoked.

Slips and disclosures (none of them touched a forbidden file):
1. I loaded `results/fullplates/stage2/manifest.json` (a manifest of the three roots, not in the forbidden list) and printed its top-level keys only (`stage`, `roots`); I did not read its content.
2. I listed the NAMES of files in results/fullplates/indep_stage1, results/fullplates/indep_stage3 and pipeline/tools (an `ls`); I opened none of them and wrote my tool without any of them. The tool name `fullplates_indep3.py` told me the stage-3 check exists; nothing more.
3. The identity gate (point 2) needs R0 over every item of a root, HOLD items included (the published numbers are over every item); these R0-only aggregates (19.6, +15.2, plate-total median 14.1) were computed in the first step. They are the published numbers.
4. The alternative reading `nostage1_as_fit` of the first step puts the three scored items without a stage-1 row (family Edamame, a HOLD family: one on `main`, two on `v3b_nom`) into FIT medians. Asked for by the task; their errors were never printed one by one; no decision used it.
5. I saw the verdict of a first run (C1 fails 1, C2 fails 3 and 5) BEFORE I added to the tool the two cluster-universe readings (`family_K27`, `scene_K285`) and the brute-force check; the declared reading did not change, and both additions are readings the task asked to cover. No first-worker file was open at that time.
6. After the first commit I changed the tool once (cost_table got the parameter `missed_as_100`, default off, used only by the HOLD step, to find the population of the planner's numbers in 0.8 (i)); the run step of the changed tool reproduces the 19 committed files byte for byte (commit message of 38f7562b).
7. At compare time my first reading of the intervals of strata and subgroups differed from the first worker's in 779 of 1684 interval ends; a second reading (the unit's clusters and draws, the items restricted to the stratum) matches all (section 9). The one undeclared statistic `share_chain_worse` needed a tie tolerance of 1e-9 (6 values of hold2_cost.csv differed by one item without it). Both are slips of mine, found by the comparison, stated here.
8. After the three commits of my numbers I looked at the first 200 characters of three commit subjects of the first worker (`git log --oneline -3 -- results/fullplates/stage2`) to learn which files exist; they showed no number of a result.

## 2. Identity gate (0.3 and A1)

| root | plates | scored items | found / missed | kept chain rows | A1 rows | plates left out | point 1 | point 2 abs diff of median / of signed median | point 3 max rel | extras |
|---|---|---|---|---|---|---|---|---|---|---|
| val | 95 | 381 | 381 / 0 | 391 | 3 (3 plane-path, 0 carve-path) | 0 | 381/381, max rel 0.0e+00 | 1.8e-15 / 0.0e+00 | 9.3e-14 | 10 |
| main | 285 | 1209 | 1207 / 2 | 1320 | 11 (3 plane-path, 8 carve-path) | 0 | 1207/1207, max rel 0.0e+00 | 0.0e+00 / 4.3e-14 | 1.1e-13 | 113 |
| v3b | 285 | 1209 | 1203 / 6 | 1309 | 10 (2 plane-path, 8 carve-path) | 0 | 1203/1203, max rel 0.0e+00 | 0.0e+00 / 0.0e+00 | 8.1e-14 | 106 |

Every A1 row has an empty `v_plane` and `v_env` <= 0 (checked: `v_plane` empty exactly when `v_env` <= 0); none of them is a row of a scored item (extras only); the plane-path A1 rows (validation: 3 rows of plate s992241; `main`: 3 rows on plates s991424 and s991441; `v3b_nom`: 2 rows on plates s991490 and s991499) fail the collector's flags only because of the empty plane volume and pass the A1 test (`v_stock` equals `v_env`); the 8 carve-path A1 rows of each sealed-set root pass the collector's flags already (`v_stock` equals `v_carve`). Printed values: median APE of `main` 19.6 (declared 19.6), signed median 15.2 (declared +15.2), validation 9.6, plate-total median of `main` 14.1. The HOLD list re-derived by sha256(f + "frozen2-hold-v1") equals results/frozen2/hold_families.txt: True. eval.szp_meta.join_meta gives the published family for every item: True; eval.voldial_r2a.log_blend equals my blend exactly (max abs difference 0.0). The declaration says the FIT items come "from 285 plates"; they sit on 270 plates (the set has 285).

## 3. Arms: FIT (695 items per sensor model) and validation (381 items, 95 plates)

| arm | FIT median `iphone_v2` | FIT median `lidar_v3b` | score | signed median ip | signed median v3b | >= 80 mL ip (n=124) | >= 80 mL v3b (n=124) | validation median | validation per-plate total median |
|---|---|---|---|---|---|---|---|---|---|
| R0 | 20.7570 | 23.3142 | 23.3142 | 16.7109 | 18.0877 | 8.5327 | 8.6903 | 9.6221 | 6.1818 |
| CV | 26.7714 | 31.5099 | 31.5099 | 24.3284 | 26.4074 | 9.0524 | 11.7658 | 10.2926 | 7.2693 |
| C2 | 15.0819 | 19.0141 | 19.0141 | 9.1568 | 15.1507 | 9.5340 | 6.6042 | 10.2433 | 7.4005 |
| C1 | 16.9956 | 21.2594 | 21.2594 | 12.6078 | 17.5968 | 8.7034 | 7.3795 | 7.7821 | 5.2558 |
| B25 | 22.6858 | 27.1523 | 27.1523 | 19.9192 | 22.3642 | 7.7186 | 9.6566 | 8.5598 | 5.6530 |
| B50 | 19.0309 | 24.0497 | 24.0497 | 16.5212 | 19.0681 | 6.9275 | 7.6163 | 7.1980 | 4.3311 |

| arm | FIT ip mean | p90 | within 10 | FIT v3b mean | p90 | within 10 | val mean | p90 | within 10 |
|---|---|---|---|---|---|---|---|---|---|
| R0 | 40.378 | 84.994 | 0.283 | 43.705 | 95.186 | 0.249 | 12.102 | 25.596 | 0.522 |
| CV | 45.941 | 94.755 | 0.230 | 50.775 | 100.000 | 0.178 | 14.308 | 31.661 | 0.488 |
| C2 | 37.310 | 85.649 | 0.344 | 42.380 | 100.000 | 0.304 | 11.793 | 22.383 | 0.493 |
| C1 | 38.121 | 81.909 | 0.322 | 43.048 | 99.832 | 0.269 | 10.630 | 22.651 | 0.591 |
| B25 | 42.498 | 87.612 | 0.269 | 47.506 | 99.911 | 0.214 | 12.038 | 26.778 | 0.596 |
| B50 | 39.860 | 84.831 | 0.309 | 44.891 | 98.159 | 0.229 | 10.689 | 23.687 | 0.640 |

(Mean APE uncapped, p90 linear, within 10 = share of items with APE <= 10; missed items count 100.)

## 4. The rule of 0.6 for C1 and C2 (limits inclusive with 1e-9, condition 1 strict)

**C1: does not hold; failing conditions: ['1'].**

| condition | numbers | limit | margin (points) | passes |
|---|---|---|---|---|
| 1 | score difference -2.0548, family interval [-5.2405, 0.3809] | upper end < 0 | -0.3809 | False |
| 2 | validation median 7.7821 vs R0 9.6221: -1.8400 | <= 1.0 | 2.8400 | True |
| 3 | ip 0.1707, v3b -1.3108 | <= 1.0 each | 0.8293 | True |
| 4 | abs(signed) ip 12.6078 vs R0 16.7109; v3b 17.5968 vs R0 18.0877 | <= R0 each | 0.4909 | True |
| 5 | validation per-plate total median 5.2558 vs R0 6.1818: -0.9260 | <= 1.0 | 1.9260 | True |

**C2: does not hold; failing conditions: ['3', '5'].**

| condition | numbers | limit | margin (points) | passes |
|---|---|---|---|---|
| 1 | score difference -4.3001, family interval [-7.0951, -1.2413] | upper end < 0 | 1.2413 | True |
| 2 | validation median 10.2433 vs R0 9.6221: 0.6212 | <= 1.0 | 0.3788 | True |
| 3 | ip 1.0013, v3b -2.0861 | <= 1.0 each | -0.0013 | False |
| 4 | abs(signed) ip 9.1568 vs R0 16.7109; v3b 15.1507 vs R0 18.0877 | <= R0 each | 2.9370 | True |
| 5 | validation per-plate total median 7.4005 vs R0 6.1818: 1.2187 | <= 1.0 | -0.2187 | False |

Read-out, the rule applied to the other arms: CV fails 1,3,4,5; B25 fails 1,4; B50 fails 1,4.

## 5. Intervals (B = 10 000, linear percentiles, sorted labels, same draws for every arm) and the 100 seeds

| clusters | K | contrast | point | 95 % interval |
|---|---|---|---|---|
| family | K = 16 | score(C1) - score(R0) | -2.0548 | [-5.2405, 0.3809] |
| family | K = 16 | score(C2) - score(R0) | -4.3001 | [-7.0951, -1.2413] |
| family | K = 16 | score(C1) - score(C2) | 2.2453 | [-0.4183, 3.1921] |
| scene | K = 270 | score(C1) - score(R0) | -2.0548 | [-4.5273, -0.1755] |
| scene | K = 270 | score(C2) - score(R0) | -4.3001 | [-6.9554, -2.0260] |
| scene | K = 270 | score(C1) - score(C2) | 2.2453 | [0.7328, 3.3352] |

| clusters | arm | seeds | upper end below 0 | interval excludes 0 | upper end min | median | max |
|---|---|---|---|---|---|---|---|
| family | C1 | 100 | 0 | 0 | 0.2454 | 0.3552 | 0.4458 |
| family | C2 | 100 | 100 | 100 | -1.3576 | -1.2533 | -1.0869 |
| scene | C1 | 100 | 100 | 100 | -0.2258 | -0.1599 | -0.1146 |
| scene | C2 | 100 | 100 | 100 | -2.0787 | -2.0002 | -1.9637 |

Brute-force recomputation (explicit replicated resamples, np.median, loops): family interval of C1 [-5.2405, 0.3809], of C2 [-7.0951, -1.2413] equal to the vectorised ones; scene intervals C1 [-4.5273, -0.1755], C2 [-6.9554, -2.0260]; per-plate totals by loops equal (max abs diff 4.4e-14); the weighted median equals numpy.median of the replicated array in 3600 of 3600 trials ({'wmedian_higher_mismatches_of_1200': 0, 'wmedian_linear_mismatches_of_1200': 0, 'wmedian_lower_mismatches_of_1200': 0}).

## 6. The expectations (a) to (e) of 0.8, judged mechanically

| expectation | held | numbers |
|---|---|---|
| (a) | True | 0 plates left out in every root |
| (b) | depends on the population | p1_all: holds; p1_fit: fails; p2_all: holds; p2_fit: fails (p1 = found items with a stage-1 row, p2 = every item with a stage-1 row, missed = 100; fit = outside HOLD, all = every item). The first worker judged p2_fit. The largest violation: CV under `lidar_v3b`, 4.86 (p1_fit), 5.00 (p2_fit) against the limit 3.5; on all items 3.19 (inside) |
| (c) | False | C1: score difference -2.05 in range, interval [-5.24, 0.38] does not exclude 0; C2: -4.30 [-7.10, -1.24] in range and excludes 0 |
| (d) | False | C1 fails condition 4 under `lidar_v3b`: False (it passes); C1 passes conditions 1, 2, 3, 5: False (fails 1); C2 passes all five: False; C2's thinnest margin is condition 5 (-0.2187) |
| (e) | True | score(C1) - score(C2) = 2.245 in [1, 3.5]; validation median C2 - C1 = 2.461 in [1, 2.5] (0.04 inside the upper limit) |

## 7. Read-outs (no decision)

Cost of the masks (chain APE minus true-mask APE; difference of medians; found items with a stage-1 row; FIT items for `main` / `v3b_nom`, all validation items), then the same over every found item with a stage-1 row (HOLD included, from the HOLD step):

| root | population | R0 | CV | C2 | C1 | n |
|---|---|---|---|---|---|---|
| val | FIT items (validation: all) | 0.43 (paired median 0.04) | -0.16 (paired median -0.21) | 0.83 (paired median 0.50) | 0.23 (paired median 0.48) | 381 |
| val | every found item with a stage-1 row (HOLD incl.) | 0.43 (paired median 0.04) | -0.16 (paired median -0.21) | 0.83 (paired median 0.50) | 0.23 (paired median 0.48) | 381 |
| main | FIT items (validation: all) | -0.19 (paired median -0.76) | -0.31 (paired median -1.21) | -0.03 (paired median 0.00) | 0.07 (paired median -0.42) | 694 |
| main | every found item with a stage-1 row (HOLD incl.) | -0.07 (paired median -0.77) | -1.23 (paired median -1.21) | 0.07 (paired median 0.13) | -0.06 (paired median -0.26) | 1207 |
| v3b | FIT items (validation: all) | 2.55 (paired median 1.46) | 4.86 (paired median 1.91) | 2.80 (paired median 1.13) | 2.03 (paired median 1.42) | 691 |
| v3b | every found item with a stage-1 row (HOLD incl.) | 1.85 (paired median 1.07) | 3.19 (paired median 1.56) | 2.03 (paired median 0.79) | 1.84 (paired median 1.02) | 1202 |

Median APE by true-volume band (FIT, `iphone_v2` / `lidar_v3b`):

| band | n ip | R0 ip | C2 ip | C1 ip | n v3b | R0 v3b | C2 v3b | C1 v3b |
|---|---|---|---|---|---|---|---|---|
| band 0-10 | 79 | 146.36 | 157.13 | 157.60 | 79 | 133.51 | 163.55 | 159.28 |
| band 10-20 | 273 | 25.09 | 16.83 | 20.37 | 273 | 27.18 | 22.69 | 24.36 |
| band 20-40 | 131 | 19.37 | 11.66 | 13.37 | 131 | 22.26 | 18.95 | 20.11 |
| band 40-80 | 88 | 17.11 | 13.12 | 13.64 | 88 | 20.36 | 15.95 | 19.59 |
| band 80-inf | 124 | 8.53 | 9.53 | 8.70 | 124 | 8.69 | 6.60 | 7.38 |

By gate path (plate level) and by plates with / without a missed item (FIT items; the plate's missed flag from FIT items):

| population | stratum | n | R0 | C2 | C1 |
|---|---|---|---|---|---|
| fit_main | path carve | 522 | 23.33 | 15.07 | 16.60 |
| fit_main | path plane | 173 | 15.25 | 15.25 | 18.83 |
| fit_main | plate_with_missed | 3 | 13.83 | 13.83 | 27.49 |
| fit_main | plate_without_missed | 692 | 20.76 | 15.08 | 16.96 |
| fit_v3b | path carve | 487 | 26.34 | 19.39 | 20.58 |
| fit_v3b | path plane | 208 | 18.34 | 18.34 | 22.34 |
| fit_v3b | plate_with_missed | 10 | 40.51 | 33.78 | 33.37 |
| fit_v3b | plate_without_missed | 685 | 22.81 | 18.95 | 21.08 |
| val | path carve | 285 | 8.55 | 9.54 | 7.79 |
| val | path plane | 96 | 11.86 | 11.86 | 7.53 |
| val | plate_with_missed | 0 | - | - | - |
| val | plate_without_missed | 381 | 9.62 | 10.24 | 7.78 |

Missed items: validation 0 of 381; `main` 2 of 1209; `v3b_nom` 6 of 1209. Extras per plate: validation 0.105 (10 extras on 2 plates), `main` 0.396 (113), `v3b_nom` 0.372 (106); no plate has an absorbed fragment. Share of the plate volume in extras (pooled, per arm R0 / C2 / C1): validation 0.004 % / 0.001 % / 0.067 %, `main` 1.428 % / 1.770 % / 1.672 %, `v3b_nom` 1.850 % / 2.035 % / 1.992 %.

## 8. HOLD items and per-plate totals of the first sealed set (verification only, derived after the FIT and validation numbers were committed; nothing was chosen from them)

| arm | HOLD median ip (514) | HOLD median v3b (514) | signed ip | signed v3b | per-plate total median, 285 plates ip | v3b |
|---|---|---|---|---|---|---|
| R0 | 18.488 | 19.800 | 13.109 | 3.149 | 14.073 | 14.824 |
| CV | 21.277 | 23.872 | 16.879 | 9.792 | 17.336 | 21.307 |
| C2 | 14.077 | 14.820 | 3.907 | 2.425 | 8.970 | 11.337 |
| C1 | 13.865 | 15.292 | 6.432 | 3.478 | 9.099 | 11.907 |
| B25 | 18.649 | 19.860 | 13.209 | 7.289 | 14.229 | 17.429 |
| B50 | 15.467 | 16.643 | 9.977 | 5.399 | 10.856 | 14.481 |

The chain with every scored item as FIT item (not a reading of the declaration, which excludes HOLD): C1 holds (interval upper end -1.3911), C2 fails 3,5. So C1's failure of condition 1 comes with the exclusion of the 11 HOLD families (16 family clusters).

Population of the planner's numbers in 0.8 (i) (19.57 / 19.64, 21.69 / 19.88, 9.62 / 9.19): every scored item that has a stage-1 row, missed = 100 on the chain side: main: 19.57 / 19.64; v3b: 21.69 / 19.88; val: 9.62 / 9.19 (found items only: main: 19.55 / 19.62; v3b: 21.64 / 19.79; val: 9.62 / 9.19).

## 9. Comparison with the first worker's committed files

| file | pairs | numeric equal 1e-9 | text / flags equal | looser tolerance | different |
|---|---|---|---|---|---|
| cells2.csv | 312 | 312 | 0 | 0 | 0 |
| cost2.csv | 680 | 680 | 0 | 0 | 0 |
| decision2.json | 119 | 93 | 26 | 0 | 0 |
| extras2_val.csv | 60 | 60 | 0 | 0 | 0 |
| hold2.json | 162 | 162 | 0 | 0 | 0 |
| hold2_band.csv | 1040 | 1040 | 0 | 0 | 0 |
| hold2_cells.csv | 208 | 208 | 0 | 0 | 0 |
| hold2_cost.csv | 288 | 288 | 0 | 0 | 0 |
| hold2_extras.csv | 108 | 108 | 0 | 0 | 0 |
| hold2_path.csv | 416 | 416 | 0 | 0 | 0 |
| hold2_plate_totals.csv | 16532 | 15962 | 570 | 0 | 0 |
| hold2_plates.csv | 288 | 288 | 0 | 0 | 0 |
| identity2.json | 91 | 78 | 13 | 0 | 0 |
| plates2_val.csv | 144 | 144 | 0 | 0 | 0 |
| rows_chain.csv.gz | 41983 | 33556 | 8427 | 0 | 0 |
| rows_chain_nonrow.csv.gz | 1381 | 1149 | 232 | 0 | 0 |
| score2.json | 425 | 424 | 1 | 0 | 0 |
| seeds2_family.csv | 1200 | 600 | 600 | 0 | 0 |
| seeds2_scene.csv | 1200 | 600 | 600 | 0 | 0 |
| strata2_band.csv | 1456 | 1456 | 0 | 0 | 0 |
| strata2_missed.csv | 520 | 520 | 0 | 0 | 0 |
| strata2_path.csv | 624 | 624 | 0 | 0 | 0 |
| **total** | **69237** | **58768** | **10469** | **0** | **0** |

Sources of my side: 41065 pairs against my committed own_* files, 28172 against quantities that my files do not hold (intervals of single arms and strata, mean signed errors, counts of scenes and families, signed plate totals, volume of extras, `share_chain_worse`), computed from my committed item tables with my tool's functions under the declared definitions. Not compared: the first worker's mutation tests, SOURCES.json, TABLES_CHAIN.md, the document's prose.

Open readings (the declaration is silent), found at compare time and resolved: intervals of strata and subgroups (`strata2_*`, `hold2_band/path/plates`, `plates2_val`, `cost2`): my first reading drew the clusters present in the stratum and matched 905 of 1684 interval ends; the reading with the unit's clusters and draws (K of the whole cell, the same draws for every stratum and arm, items restricted to the stratum) matches 1684 of 1684. It is the reading of "the same draws for every arm"; mine was the slip. `share_chain_worse` (not declared): ties within float noise (identical volumes in both runs) need a tolerance of 1e-9. All else needed no reading. In the first compare run 785 of the 69957 pairs were not equal at 1e-9 (730 different, 55 equal only at 1e-3): 779 interval ends of strata and subgroups and 6 values of `share_chain_worse`, all explained by these two readings of mine; none is an error of the first worker.

## 10. Alternative readings, each a full chain to the verdict

| reading | what changes | C1 verdict (failing conditions) | C2 verdict (failing conditions) | C1 cond 1 upper end | C2 cond 3 margin | C2 cond 5 margin |
|---|---|---|---|---|---|---|
| declared | the declaration read literally (R1-R14) | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol_0 | tolerance at a limit 0 for conditions 2, 3, 5 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol_1e-06 | tolerance at a limit 1e-06 for conditions 2, 3, 5 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol_0.001 | tolerance at a limit 0.001 for conditions 2, 3, 5 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol_0.01 | tolerance at a limit 0.01 for conditions 2, 3, 5 | fails (1) | fails (5) | 0.381 | -0.0013 | -0.2187 |
| tol_0.1 | tolerance at a limit 0.1 for conditions 2, 3, 5 | fails (1) | fails (5) | 0.381 | -0.0013 | -0.2187 |
| tol4_0 | tolerance at the limit of condition 4 0 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol4_0.001 | tolerance at the limit of condition 4 0.001 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol4_0.1 | tolerance at the limit of condition 4 0.1 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| band_gt80 | '80 mL and above' as V_g > 80 | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| cond3_found_only | condition 3 on found items only (missed left out of the band) | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| cond3_any_sensor | condition 3 fails only if worse than 1.0 under BOTH sensor models | fails (1) | fails (5) | 0.381 | 3.0861 | -0.2187 |
| cond3_score_form | condition 3 as larger of the two medians (the form of the score) | fails (1) | fails (5) | 0.381 | 0.1563 | -0.2187 |
| median_lower | every median by the 'lower' method | fails (1) | fails (3,5) | 0.383 | -0.0464 | -0.2187 |
| median_higher | every median by the 'higher' method | fails (1) | fails (5) | 0.392 | 0.0437 | -0.2187 |
| score_each_sensor | condition 1 on each sensor model separately (both upper ends below 0) | fails (1) | fails (3,5) | 0.472 | -0.0013 | -0.2187 |
| score_mean_sensor | score = mean of the two sensor medians | holds | fails (3,5) | -1.188 | -0.0013 | -0.2187 |
| score_fixed_sensor | score = median under the sensor model where R0's median is larger | fails (1) | fails (3,5) | 0.472 | -0.0013 | -0.2187 |
| cond1_scene_clusters | condition 1 with scenes as clusters (seed 20261205) | holds | fails (3,5) | -0.176 | -0.0013 | -0.2187 |
| family_K27 | family clusters over all 27 family units of the sealed set (the 11 HOLD units carry no FIT item), K = 27 | fails (1) | fails (3,5) | 0.388 | -0.0013 | -0.2187 |
| scene_K285 | condition 1 with scene clusters over all 285 plates (plates without a FIT item carry no item), K = 285 | holds | fails (3,5) | -0.154 | -0.0013 | -0.2187 |
| upper_95pct | upper end = 95th percentile (one-sided 95 %) | holds | fails (3,5) | -0.056 | -0.0013 | -0.2187 |
| upper_99_5pct | upper end = 99.5th percentile (two-sided 99 %) | fails (1) | fails (1,3,5) | 1.267 | -0.0013 | -0.2187 |
| pct_nearest | interval percentiles by the 'nearest' method | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| unsorted_labels | cluster labels in order of first appearance, not sorted | fails (1) | fails (3,5) | 0.384 | -0.0013 | -0.2187 |
| B_2000 | B = 2000 | fails (1) | fails (3,5) | 0.354 | -0.0013 | -0.2187 |
| B_20000 | B = 20000 | fails (1) | fails (3,5) | 0.389 | -0.0013 | -0.2187 |
| drop_a1fail_plates | the plates whose A1 rows fail the flags are left out of every arm (per root) | fails (1) | fails (3,5) | 0.309 | -0.0013 | -0.0841 |
| drop_a1any_plates | every plate that holds an A1 row (empty v_plane) is left out (per root) | fails (1,4) | fails (3,5) | 0.195 | -0.0748 | -0.0841 |
| a1_zero | A1 rows get V_plane = 0 instead of the envelope | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| missed_dropped | missed items left out of the per-item statistics (found items only) | fails (1) | fails (3,5) | 0.380 | -0.0013 | -0.2187 |
| missed_dropped_den | missed items left out and their V_g left out of the per-plate denominator | fails (1) | fails (3,5) | 0.380 | -0.0013 | -0.2187 |
| c1_floor_0 | C1 (and blends) floored at 0 instead of 1 mL | fails (1) | fails (3,5) | 0.376 | -0.0013 | -0.2187 |
| nostage1_as_fit | the scored items without a stage-1 row are FIT items (own cluster label) | fails (1) | fails (3,5) | 0.311 | -0.0013 | -0.2187 |
| cond5_scored_only | condition 5 over the rows (found items) only in the numerator | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| cond5_scored_both | condition 5 over found items on both sides | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| cond5_mean_over_plates | condition 5 by the mean over plates instead of the median | fails (1) | fails (3) | 0.381 | -0.0013 | 0.3770 |
| cond4_missed_neg100 | condition 4 with missed items counted as -100 in the signed median | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| combo_both_sensor_floor0_tol0 | tolerance 0 with 'gt 80' | fails (1) | fails (3,5) | 0.381 | -0.0013 | -0.2187 |
| tol_0.25 (combination) | tolerance 0.25 at the limit of conditions 2, 3, 5 | fails (1) | holds | 0.381 | -0.0013 | -0.2187 |
| cond5_mean+tol_0.01 (combination) | condition 5 by the mean over plates and tolerance 0.01 | fails (1) | holds | 0.381 | -0.0013 | 0.3770 |
| cond5_mean+cond3_any (combination) | condition 5 by the mean over plates and condition 3 failing only if worse under both models | fails (1) | holds | 0.381 | 3.0861 | 0.3770 |
| cond5_mean+median_higher (combination) | condition 5 by the mean over plates and every median by the 'higher' method | fails (1) | holds | 0.392 | 0.0437 | 0.3770 |
| cond5_mean+cond3_score (combination) | condition 5 by the mean over plates and condition 3 in the form of the score | fails (1) | holds | 0.381 | 0.1563 | 0.3770 |
| scene_K285+tol_0.25 (combination) | scene clusters (K = 285) for condition 1 and tolerance 0.25 | holds | holds | -0.154 | -0.0013 | -0.2187 |
| scene_clusters+cond5_mean+cond3_any (combination) | scene clusters for condition 1, condition 5 by the mean, condition 3 'any' | holds | holds | -0.176 | 3.0861 | 0.3770 |

Notes: a two-sided 95 % interval's upper end is the 97.5th percentile, so "one-sided 97.5 %" is the declared reading itself; a one-sided 95 % upper end is the 95th percentile (`upper_95pct`). Tolerance rows apply to conditions 2, 3, 5 (`tol4_*` to condition 4). The three "HOLD" lines of section 8 are not readings of the declaration.

**Knife edges, and exactly which readings flip them (from the table):**

* C2, condition 3 (margin -0.00131: `iphone_v2`, 124 items at 80 mL and above, median APE 9.53398 against R0 8.53267). Flipped by: cond3_any_sensor, cond3_score_form, median_higher, and by any tolerance of at least 0.0013 (1e-9, 1e-6, 1e-3 do not flip; 0.01 does). NOT flipped by: > 80 instead of >= 80, found items only, the lower median, tolerance 0 to 1e-3, the score forms, the interval choices, A1 variants, floors, plate removals (the removal of the A1-row plates of `main` makes it worse, -0.0748).
* C2, condition 5 (margin -0.21874: median per-plate total 7.4005 against R0 6.1818; the median plate is s993247 for both). Flipped by: cond5_mean_over_plates (a different statistic), and by any tolerance of at least 0.2187. Not flipped by: dropping the A1 plate (margin -0.0841), A1 rows at 0, extras left out of the totals, the lower / higher median, tolerance up to 0.1.
* C1, condition 1 (upper end 0.3809; 0 of 100 seeds below 0, upper ends 0.2454 to 0.4458). Flipped by: score_mean_sensor, cond1_scene_clusters, scene_K285, upper_95pct. Not flipped by: B = 2000 / 20 000, the nearest percentile, unsorted labels, K = 27 family units, the lower / higher median, the floors, A1 variants, missed items left out, the items without a stage-1 row as FIT, each sensor separately. The deciding choice is the cluster unit (declared: family units, K = 16 FIT families).
* C2 never holds under a single reading; it holds only if two readings are combined (rows marked combination): tol_0.25, cond5_mean+tol_0.01, cond5_mean+cond3_any, cond5_mean+median_higher, cond5_mean+cond3_score, scene_K285+tol_0.25, scene_clusters+cond5_mean+cond3_any.
* C1 holds under a single reading that changes the cluster unit or the statistic of condition 1 (score_mean_sensor, cond1_scene_clusters, scene_K285, upper_95pct); under `drop_a1any_plates` it fails 1 and 4.

## 11. What I did not re-derive, what is fragile

Not re-derived: the replay on the cluster that produced the tv rows (taken as data; only their identity flags and the equality of `v_stock` with the published `V_hat` were checked); the published matching of chain items to ground-truth items (M1 to M3); L* (stage 3 named none); the train development set (no chain run); captures other than T2; the first worker's module, tests and mutation tests; TABLES_CHAIN.md and the prose of the document; the 0.7 read-out "C1 against C2 by size band, gate path, missed plates" is re-derived for R0, C2, C1 as medians (section 7), not as intervals except where compare checked the first worker's.

Fragile: (1) the C2 verdict hangs on two margins, condition 3 by 0.0013 point and condition 5 by 0.22 point, and on one statistic (a median over 124 items and a median over 95 plates); the first can be flipped by reading the limit with a tolerance of 0.0014 or the median by the 'higher' method, the second only by changing the median to a mean. (2) The C1 verdict hangs on the cluster unit of condition 1: 16 family clusters give an upper end of +0.38 in every one of 100 seeds, 270 scene clusters give -0.18 in every one of 100 seeds; the 695 FIT items rest on 16 families, of which two make up the band below 10 mL. (3) Expectation (b) depends on whether HOLD items and missed items are in the population; (e)'s validation clause is 0.04 inside its limit. (4) The FIT population excludes HOLD; with every item C1 would hold (section 8) - a read-out, not a reading. (5) Both hands read the same declaration; an error of the declaration itself (for instance "from 285 plates" where the FIT items sit on 270) is not something a second hand of the same text can find.

## 12. Reproducibility

A second run of the run step reproduces the 19 own_* files except own_stamp.json byte for byte (sha256 of the 19 files together 1cdf5ba786073edef2eda8354bdf946032bebae83aef17dd725c7c0becf39a44; the run step of the tool as changed after the first commit reproduces them again); a second run of the hold step reproduces its 16 files except own_hold_stamp.json (sha256 7b98862672764faead577875a97993f39d871824611c2c382ed785e712e86191); a second run of the compare step reproduces its four files byte for byte. Timings: run step 86.8 s, hold step 1.7 s (written in the stamps, not compared). Environment: python 3.10.12, numpy 2.2.6, pandas 2.3.3 (the cluster used numpy 2.5.3; no statistic here depends on it: the percentile and median routines gave equal results in the self-checks).
