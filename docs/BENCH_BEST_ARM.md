# Benchmark sheet of the best volume arm, T2(C1), next to the shipped configuration

Status (2026-12-07, first version with numbers): in progress. Written by the generator and committed: the identity checks (section 1), the benchmark tables of populations 1 and 2 (sections 2 and 3), bands and families (section 4) and the expectations (section 9). Not yet written: repeat captures (5), true masks (6), calories (7), single foods and weighed real scans (8), limits and label (10), and the tests of the generator with deliberate defects.

**Read this first.** The numbers in this sheet are development evidence: every plate has been looked at before, and the confirming test (the second sealed test) has not run. The thin-sheet cap acts almost only on one food: under the iPhone LiDAR model it changes 54 of the 1209 items of the first sealed set, 50 of them tortilla chips (food family Tortilla_Chips), 49 items under the second sensor model, and 0 of the 381 validation items. So the gain of T2(C1) over C1 is large in the mean (per item, 34.1 % to 27.2 %) and small in the median (15.7 % to 15.1 %), and the gain over the shipped volume R0 (36.9 % mean, 19.6 % median) comes from the blend C1, not from the cap. All scans are simulated; no real scan enters the tables.

## 0. Declaration (planner's text of 2026-12-07 01:47 CST; committed before any number of this sheet was computed)

**Why this sheet exists.** The owner asked on 2026-12-07 for the benchmarks of the best arm the project has. The best volume arm by the development studies is T2(C1): the owner's blend (0.75 plane closing and 0.25 carving, in log volume) with the thin-sheet cap of stage 4 of the full plates. Its numbers are spread over four documents and exist only for parts of the plate sets. This sheet puts them in one place, next to the shipped configuration, and adds the read-outs that are missing (all items of the first sealed set, per-plate totals, shares within 10 and 20 %).

**What it is not.** Nothing is fitted, selected or decided here. No arm is added and no parameter is touched: every arm is the one stage 4 defined, computed by the committed module `pipeline/eval/fullplates_thin.py` on the frozen prior table, both unchanged. Every plate of this sheet has been looked at before, so every number is DEVELOPMENT evidence. The confirmatory number for this arm is the second sealed test's, which has not run. Nothing of the second sealed set is opened.

**Arms.** R0 = the shipped gate (the reported volume of frozen configuration 1). C1 = the blend. T2(C1) = the blend with the thin-sheet cap, class S2. For context only: C2 = plane closing, CV = carving.

**Populations (automatic chain: the chain's own masks and names, low-ring capture).**

1. The first sealed set, all scored items (285 plates, 1209 items), under the iPhone LiDAR model and under the second sensor model (nominal). This is the population of the first sealed test's primary hypothesis. Its two parts are also given separately, as in stages 2 and 4: the items outside the 11 held-out families (695) and the items of the held-out families (514). The held-out families were never used for fitting or selection; this is one more read-out of rows that were scored before (the count of uses is stated in the limits section from the documents).
2. The validation plates (95 plates, 381 items), iPhone LiDAR model; and their two repeat captures where the committed rows hold what the arm needs.
3. With the true masks and names, as a ceiling for the masks: the same sets, and the two older development sets if the committed rows hold what the arm needs. Where they do not, the sheet says "no rows" and nothing is run to make them.

**Measures, for each population and arm.** Plates, items, found and missed items. Per item, strict (a missed item counts 100 %): median absolute error in percent with the scene-clustered 95 % percentile interval (B = 10 000, the first scorer's routine and seed); mean, 75th and 90th percentile; signed median of the found items; share of items within 10 % and within 20 %. Per plate: error of the plate's total volume (median, interval), with the definition stage 2 used on the validation plates; and the pooled absolute error (sum of absolute errors in mL over the sum of true volumes). Paired differences T2(C1) minus R0 and C1 minus R0 with scene-clustered intervals, and the share of items improved and worse. By true-volume band and by food family as tables. Calories: the numbers of stage 5 are quoted, nothing is computed. Single foods and the two weighed real scans: the committed numbers are quoted with their sources, nothing is computed.

**Identity checks first; the sheet stops if one fails.** (i) R0 on population 1 under the iPhone model gives the sealed value of frozen configuration 1 as printed (19.6 %, 1209 items, 285 plates), and its per-item values equal the first scorer's. (ii) T2(C1), C1 and C2 on the 695 items and on the validation plates equal the committed values of stage 4 (`results/fullplates/thin/`), and on the 514 held-out items those of its held-out step. (iii) The module and the prior table have the registered sha256.

**My expectations, written before the numbers.**

* (a) T2(C1) on all 1209 items: median error between 14.3 and 15.6 % under the iPhone model and between 16.8 and 18.3 % under the second sensor model.
* (b) Paired difference T2(C1) minus R0 on all 1209 items, iPhone model: between -6.0 and -3.5 points, scene-clustered interval excluding 0.
* (c) Share of items within 10 %, iPhone model, all 1209 items: from 29.8 % (R0, the sealed value) to between 33 and 40 % (T2(C1)).
* (d) Error of the plate's total volume on the first sealed set, iPhone model: R0 at the sealed 14.1 %; T2(C1) between 9.0 and 12.5 %.
* (e) Mean error per item on all 1209 items, iPhone model: T2(C1) at least 8 points below R0.
* (f) On the validation plates the cap changes no item, so T2(C1) equals C1 there (7.8 % per item, 5.3 % per plate total).

**Label.** Development, descriptive. Simulated scans only.


## 0.A1 Amendment A1 to the declaration (planner's text of 2026-12-07 02:01 CST; written before any number of the rows it adds was computed; numbers of the populations 1 and 2 may exist by now and are not changed by it)

The owner asked on 2026-12-07 whether the benchmarks also hold full-pipeline results, and named the single foods. The declaration only quotes the single-food numbers (section 8). This amendment adds one population and changes nothing else.

**Population 4: the single-food development scenes** (one food alone on a plate). The pipeline benchmark of the set has 51 scenes in 22 categories; 46 of them, in 21 categories, were used by the rounds of the volume-dial study in which the owner chose the blend's weights, so the blend is in-sample on those 46 and the sheet says so next to every number. With the pipeline's own masks and names, at the standard and at the low-ring capture, under the iPhone LiDAR model and the second sensor model where the committed rows hold them; and with the true masks as the ceiling for the masks. Arms R0, C2, C1 and T2(C1); the count of items the cap changes is printed. Measures as for the plates; intervals with food categories as clusters, as the single-food studies used, and with scenes as clusters next to them.

**Only committed rows.** If the committed rows of the volume-dial study or of the single-food pipeline benchmark hold the three volumes for the pipeline's masks, the arms are computed from them. If they do not, the sheet says "no rows" for that cell and nothing is run to make them; the planner then decides whether a replay on the single-food scenes is worth a cluster run.

**The 28 held-out single-food objects are not touched.** They were scored once on 2026-12-05 with the blend frozen beforehand. That scoring is quoted from `docs/VOL_DIAL.md` with its label, and no file of it is opened (`results/voldial/test*`, `results/s3deasy/test_*`).

**My expectations, written before the numbers.**

* (g) Identity: with the true masks at the standard capture the sheet reproduces the committed scores of the volume-dial study on the 46 scenes (the score is the larger of the two sensor models' medians: shipped gate 16.1, plane closing 7.7, blend 7.0).
* (h) With the pipeline's masks the blend is within 2 points of its true-mask value at each capture, and at the low-ring capture it lies between 7 and 10 %, below the 12.6 % of frozen configuration 1 on the 51 scenes.
* (i) The cap changes no item, or at most 2.

**Label.** Development, descriptive; the blend's weights were chosen on 46 of these scenes.

**Addendum of 2026-12-07 02:04 CST (planner's text; still before any number of population 4).** The owner asked to queue the cluster run. So the paragraph "Only committed rows" changes in one point: if the committed rows do not hold the three volumes for the pipeline's masks on the single-food development scenes, the development three-volume replay is run on those scenes (the 51 development scenes only, never the 28 held-out ones), its rows are checked against the published volumes of the chain (identity) and committed, and the sheet computes the arms from them. Nothing else of the amendment changes; the expectations (g) to (i) stand as written.

## 1. Identity checks and their results

The declaration of section 0 was committed as `a937c1c6` (2026-12-07 01:47:41 CST), before any number of this sheet was computed. Every table below is written by the generator `pipeline/tools/bench_best_arm.py` from committed
files only (the sources are listed at the end of this section, each with the commit that last changed it). The generator computes the arms by importing the committed module `pipeline/eval/fullplates_thin.py` unchanged, and the
intervals with the first scorer's routines (`boot1`, `boot2` of `pipeline/eval/frozen_score.py`); nothing is fitted, selected or decided, and no arm and no parameter is added. The identity checks of the declaration run first: if
one fails, the generator stops and writes no table. They all passed in the run that wrote this document (`results/bench_best_arm/identity.json`).

Terms used below. A **plate** is one simulated scan of a plated meal; an **item** is one food on a plate. The **automatic chain** is the project's own segmentation and naming of the scan (the chain's own masks and names),
scanned with the low-ring capture (called T2 in the studies). An item is **found** when the chain matched it to a true item and **missed** otherwise; a missed item has volume 0 and counts as an error of 100 %. The two **sensor models**
are the iPhone LiDAR model (`iphone_v2`) and the second sensor model (`lidar_v3b`, nominal). The **held-out families** are the 11 food families that were never used for fitting or selection (`results/frozen2/hold_families.txt`);
**outside** them are 695 items of the first sealed set and **inside** them 514 items. R0, C1, T2(C1), C2 and CV are the arms of the declaration (section 0). The **strict error** of an item is 100 |V / V_true - 1| in percent,
V being the arm's volume and V_true the true volume of the item.

<!-- block: bench_s2 -->
The cap of T2 applies only to items whose chain name is in class S2 of the frozen prior table (stage 4): "crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips" (5 names). For such an item whose size is that of one piece the volume is at most its footprint times the typical thickness of the sheet; every other item keeps the blend's volume.
<!-- end: bench_s2 -->

### 1.1 The checks

Check (i) of the declaration is `i.*`: R0 against the first scorer's published rows and the sealed summary. Check (ii) is `ii.*`: the arms against stage 4's committed values. Check (iii) is `iii.*`: the registered sha256 of
the module and of the prior table. The checks `iv.*` are the generator's own: the populations have the declared sizes and the two parts partition the first sealed set.
In the descriptions, `K/ip`, `K/v3b` and `K/val` are stage 4's labels for the chain's own masks and names (K) under the iPhone model (ip), under the second sensor model (v3b) and on the validation plates (val).

<!-- block: bench_identity -->
| Check | What is compared | Result |
|---|---|---|
| iii.module | pipeline/eval/fullplates_thin.py has the sha256 that docs/FULL_PLATES_THIN.md registers | passed |
| iii.table | the prior table has the sha256 that docs/FULL_PLATES_THIN.md registers and the module's constant TABLE_SHA256 | passed |
| iv.counts | the populations have the declared sizes: 285 plates and 1209 items (695 outside + 514 inside the 11 held-out families) per sensor model; 95 validation plates with 381 items | passed |
| iv.partition_ip | the two parts partition the first sealed set under the ip model (disjoint, 695 + 514 = 1209) and every arm's volumes on the parts are those on the whole | passed |
| iv.partition_v3b | the two parts partition the first sealed set under the v3b model (disjoint, 695 + 514 = 1209) and every arm's volumes on the parts are those on the whole | passed |
| i.items_ip | R0 per item equals the first scorer's published rows (results/confirm/main): same 1209 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| i.plates_ip | R0 per plate total equals the first scorer's published tot_v_ape (results/confirm/main): 285 plates, absolute difference at most 1e-09 | passed |
| i.sealed_ip | R0 on 1209 items and 285 plates equals the sealed value of frozen configuration 1 (results/confirm/main/summary.json): median and its interval, share within 10 %, mean (cap 100), 90th percentile, signed median of found items, median plate-total error and its interval, to 1e-9 (the intervals come from the same bootstrap, B = 10 000) | passed |
| i.printed_ip | the values the documents print for this set (stage 2's PRINTED tables: median, signed median, plate-total median, missed share, share within 10 %, 90th percentile) are the rounded values of this R0 | passed |
| i.items_v3b | R0 per item equals the first scorer's published rows (results/confirm/v3b_nom): same 1209 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| i.plates_v3b | R0 per plate total equals the first scorer's published tot_v_ape (results/confirm/v3b_nom): 285 plates, absolute difference at most 1e-09 | passed |
| i.sealed_v3b | R0 on 1209 items and 285 plates equals the sealed value of frozen configuration 1 (results/confirm/v3b_nom/summary.json): median and its interval, share within 10 %, mean (cap 100), 90th percentile, signed median of found items, median plate-total error and its interval, to 1e-9 (the intervals come from the same bootstrap, B = 10 000) | passed |
| i.printed_v3b | the values the documents print for this set (stage 2's PRINTED tables: median, signed median, plate-total median, missed share, share within 10 %, 90th percentile) are the rounded values of this R0 | passed |
| i.items_val | R0 per item equals the first scorer's published rows (results/frozen/val): same 381 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| i.plates_val | R0 per plate total equals the first scorer's published tot_v_ape (results/frozen/val): 95 plates, absolute difference at most 1e-09 | passed |
| i.sealed_val | R0 on 381 items and 95 plates equals the sealed value of frozen configuration 1 (results/frozen/val/summary.json): median and its interval, share within 10 %, mean (cap 100), 90th percentile, signed median of found items, median plate-total error and its interval, to 1e-9 (the intervals come from the same bootstrap, B = 10 000) | passed |
| i.printed_val | the values the documents print for this set (stage 2's PRINTED tables: median, signed median, plate-total median, missed share, share within 10 %, 90th percentile) are the rounded values of this R0 | passed |
| ii.cells_fit | C1, C2, T2(C1), T2(C2) on K/ip, K/v3b, K/val: n, found, affected, median / mean / 90th percentile / signed median of base and arm and the statistics on the affected items equal the committed rows (the 695 items and the validation plates (cells4.csv)) | passed |
| ii.rows_thin | R0, C2, C1 and T2(C1) per item on the 695 items of each sensor model and on the 381 validation items equal stage 4's committed rows (rows_thin.csv.gz), relative difference at most 1e-9, same affected flags | passed |
| ii.val_plates | the plate totals of the 95 validation plates (R0, C2, C1, T2(C1)): number, median, signed median and mean equal stage 4's committed table (plates4_K_val.csv) | passed |
| ii.cells_hold | C1, C2, T2(C1), T2(C2) on K/ip, K/v3b: n, found, affected, median / mean / 90th percentile / signed median of base and arm and the statistics on the affected items equal the committed rows (the 514 held-out items (hold4_cells.csv)) | passed |
| ii.hold_plates | the plate totals of all 285 plates of the first sealed set (R0, C2, C1, T2(C1), both sensor models): true total, estimated total and error equal the committed held-out step (hold4_plates.csv) | passed |
| ii.hold_affected | the held-out items that T2(C1) changes (same plates, names, errors before and after) equal the committed list (hold4_affected.csv) | passed |
<!-- end: bench_identity -->

The values behind each check (the differences found, in the order of the table) are in `results/bench_best_arm/identity.json`. The check on the sealed summary reproduces the sealed median and its interval with the same bootstrap
(B = 10 000), which also shows that the cluster unit (plates), the seed and the routine are those of the first scorer.

### 1.2 Source files

<!-- block: bench_sources -->
| File | Last commit | sha256 (first 16 characters) |
|---|---|---|
| `results/fullplates/stage2/rows_chain.csv.gz` | 3f39f613 | aeefc96b74e19825 |
| `results/fullplates/stage2/rows_chain_nonrow.csv.gz` | 3f39f613 | ef71d3f3386a58a1 |
| `results/fullplates/stage2/identity2.json` | 3f39f613 | 6529960ab633b47c |
| `results/fullplates/stage2/tv_rows_s1_main.csv` | 7bd78239 | 3d31414fc75285f3 |
| `results/fullplates/stage2/tv_rows_s1_v3b.csv` | 7bd78239 | 1e109bffe8c9a508 |
| `results/fullplates/stage2/tv_rows_val.csv` | dbd6b361 | eaa5ea23efc9cb6b |
| `results/frozen2/hold_families.txt` | 4b9329bd | 74d8cef2e540c6d6 |
| `results/fullplates/thin/prior_table.csv` | 4991aeaf | 2a18de742cd440a0 |
| `results/fullplates/thin/rows_thin.csv.gz` | f725f671 | 90755883c513a24e |
| `results/fullplates/thin/cells4.csv` | f725f671 | a4df897040363fb9 |
| `results/fullplates/thin/plates4_K_val.csv` | f725f671 | a69432b5ff493264 |
| `results/fullplates/thin/hold4_cells.csv` | 7ee69592 | 1f7e5b4b961e9a85 |
| `results/fullplates/thin/hold4_plates.csv` | 7ee69592 | 5ee2564c08099832 |
| `results/fullplates/thin/hold4_affected.csv` | 7ee69592 | 31bb49c51b2abf03 |
| `results/confirm/main/rows_items.csv` | 8e9187b6 | 7b1d207840b53166 |
| `results/confirm/main/rows_scenes.csv` | 8e9187b6 | 2280a5071d893f68 |
| `results/confirm/main/summary.json` | 8e9187b6 | 5ac46ba3dcf92504 |
| `results/confirm/v3b_nom/rows_items.csv` | 8e9187b6 | 8b439b7660cd2eba |
| `results/confirm/v3b_nom/rows_scenes.csv` | 8e9187b6 | fc16402fa9b616f9 |
| `results/confirm/v3b_nom/summary.json` | 8e9187b6 | 057ab7dcd8641f13 |
| `results/frozen/val/rows_items.csv` | a8683386 | 3985a242d0e061d8 |
| `results/frozen/val/rows_scenes.csv` | a8683386 | 6a09cee28ee123bd |
| `results/frozen/val/summary.json` | a8683386 | ea7fb47e69e11504 |
| `pipeline/eval/fullplates_thin.py` | 44e7c8ed | f6d0406b62cb9e55 |
| `pipeline/eval/fullplates_chain.py` | 9e3d9e89 | 40f2102da3577519 |
| `pipeline/eval/fullplates_blend.py` | 4af5fe64 | 26031b1a007ee4ec |
| `pipeline/eval/frozen_score.py` | 13bebcba | 7fd1362cb517510c |
| `pipeline/eval/size_policy.py` | fc541bd1 | b73dd3d9ede88c90 |
| `pipeline/eval/size_policy_study.py` | b33f0b11 | e95d70b4f2e3a455 |
| `pipeline/eval/szp_meta.py` | fc541bd1 | 240a9a25fc8556fb |
| `pipeline/eval/thinprior.py` | e3c07249 | 6b60a718ed41bac6 |
| `docs/FULL_PLATES_THIN.md` | 50990f58 | 8c2f4b3faca6cbb5 |
<!-- end: bench_sources -->

## 2. Headline table: the populations of the declaration by arm

Population 1 is the first sealed set (285 plates, 1209 items, the population of the first sealed test's primary hypothesis), under both sensor models, and in its two parts. Population 2 is the validation plates (95 plates,
381 items, iPhone LiDAR model). All rows are DEVELOPMENT evidence: every plate has been looked at before, and the confirmatory test of this arm (the second sealed test) has not run.

<!-- block: bench_headline -->
Automatic chain: the chain's own masks and names, low-ring capture (T2). Arms: R0 = the shipped gate, C1 = the blend (0.75 plane closing, 0.25 carving, in log volume), T2(C1) = the blend with the thin-sheet cap, class S2 (stage 4). Rows of the three tables below are the populations 1 and 2 of the declaration.

**Population 1, the first sealed set, all scored items, iPhone LiDAR model** (285 plates, 1209 items; the cap changes 54 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 285 | 1209 (1207 / 2) | 19.6 [17.8, 21.8] | 36.9 | 40.7 | 83.8 | 15.2 | 29.8 % | 50.5 % |
| C1 (blend) | 285 | 1209 (1207 / 2) | 15.7 [14.2, 17.3] | 34.1 | 33.5 | 79.6 | 10.1 | 35.8 % | 57.9 % |
| T2(C1) (blend with thin-sheet cap) | 285 | 1209 (1207 / 2) | 15.1 [13.5, 16.6] | 27.2 | 30.8 | 68.2 | 7.7 | 37.1 % | 59.6 % |

**Population 1, the first sealed set, all scored items, second sensor model (nominal)** (285 plates, 1209 items; the cap changes 49 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 285 | 1209 (1203 / 6) | 21.7 [19.9, 23.7] | 39.4 | 45.5 | 89.3 | 11.8 | 27.0 % | 46.8 % |
| C1 (blend) | 285 | 1209 (1203 / 6) | 18.7 [16.8, 20.2] | 37.5 | 41.6 | 90.3 | 11.3 | 30.5 % | 52.8 % |
| T2(C1) (blend with thin-sheet cap) | 285 | 1209 (1203 / 6) | 17.2 [15.7, 18.9] | 29.8 | 37.0 | 70.3 | 9.3 | 32.0 % | 55.1 % |

**Population 2, the validation plates, iPhone LiDAR model** (95 plates, 381 items; the cap changes 0 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 95 | 381 (381 / 0) | 9.6 [8.3, 10.5] | 12.1 | 15.6 | 25.6 | 0.9 | 52.2 % | 82.7 % |
| C1 (blend) | 95 | 381 (381 / 0) | 7.8 [6.8, 9.0] | 10.6 | 13.4 | 22.7 | -4.0 | 59.1 % | 88.2 % |
| T2(C1) (blend with thin-sheet cap) | 95 | 381 (381 / 0) | 7.8 [6.8, 9.0] | 10.6 | 13.4 | 22.7 | -4.0 | 59.1 % | 88.2 % |
<!-- end: bench_headline -->

### 2.1 The two parts of population 1

The same arms on the items outside and inside the 11 held-out families, as stages 2 and 4 gave them. A plate can hold items of both parts, so the plate counts of the two parts do not add up to the 285 plates of the set.

<!-- block: bench_parts -->
**Population 1, part outside the 11 held-out families, iPhone LiDAR model** (270 plates, 695 items; the cap changes 52 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 270 | 695 (694 / 1) | 20.8 [17.9, 24.6] | 40.4 | 42.0 | 85.0 | 16.7 | 28.3 % | 48.9 % |
| C1 (blend) | 270 | 695 (694 / 1) | 17.0 [15.1, 18.6] | 38.1 | 32.6 | 81.9 | 12.6 | 32.2 % | 56.3 % |
| T2(C1) (blend with thin-sheet cap) | 270 | 695 (694 / 1) | 15.8 [13.9, 17.3] | 26.4 | 29.3 | 54.2 | 8.7 | 34.5 % | 59.3 % |

**Population 1, part inside the 11 held-out families, iPhone LiDAR model** (243 plates, 514 items; the cap changes 2 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 243 | 514 (513 / 1) | 18.5 [16.8, 21.3] | 32.3 | 38.9 | 82.9 | 13.1 | 31.7 % | 52.7 % |
| C1 (blend) | 243 | 514 (513 / 1) | 13.9 [11.9, 16.4] | 28.7 | 36.2 | 76.7 | 6.4 | 40.7 % | 60.1 % |
| T2(C1) (blend with thin-sheet cap) | 243 | 514 (513 / 1) | 13.9 [11.9, 16.4] | 28.4 | 36.2 | 75.5 | 6.2 | 40.7 % | 60.1 % |

**Population 1, part outside the 11 held-out families, second sensor model** (270 plates, 695 items; the cap changes 47 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 270 | 695 (691 / 4) | 23.3 [20.5, 26.4] | 43.7 | 49.2 | 95.2 | 18.1 | 24.9 % | 44.2 % |
| C1 (blend) | 270 | 695 (691 / 4) | 21.3 [19.3, 23.3] | 43.0 | 43.4 | 99.8 | 17.6 | 26.9 % | 47.8 % |
| T2(C1) (blend with thin-sheet cap) | 270 | 695 (691 / 4) | 19.3 [17.3, 21.3] | 29.8 | 37.0 | 68.0 | 13.2 | 29.5 % | 51.8 % |

**Population 1, part inside the 11 held-out families, second sensor model** (243 plates, 514 items; the cap changes 2 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 243 | 514 (512 / 2) | 19.8 [17.6, 22.4] | 33.6 | 40.6 | 86.7 | 3.1 | 30.0 % | 50.4 % |
| C1 (blend) | 243 | 514 (512 / 2) | 15.3 [13.0, 17.2] | 30.0 | 37.0 | 80.2 | 3.5 | 35.4 % | 59.5 % |
| T2(C1) (blend with thin-sheet cap) | 243 | 514 (512 / 2) | 15.3 [13.0, 17.2] | 29.8 | 37.0 | 77.2 | 3.4 | 35.4 % | 59.5 % |
<!-- end: bench_parts -->

### 2.2 Paired differences and shares of items improved and worse

<!-- block: bench_paired -->
Paired on the same items (the arm minus the reference): the difference of the two medians of the strict error with its scene-clustered 95 % interval and p (the first scorer's `boot2`), the median of the item-wise differences with its interval, and the shares of items whose error is lower (improved), higher (worse) or equal. Negative differences favour the first arm.

| Population | Comparison | Items | Plates | Difference of medians, points [95 % interval] | Median of item differences, points [95 % interval] | Improved | Worse | Equal |
|---|---|---|---|---|---|---|---|---|
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | T2(C1) minus R0 | 1209 | 285 | -4.5 [-6.3, -3.1] | -3.4 [-4.3, -2.5] | 62.0 % | 37.8 % | 0.2 % |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | C1 minus R0 | 1209 | 285 | -3.9 [-5.4, -2.4] | -2.7 [-3.7, -2.0] | 60.0 % | 39.9 % | 0.2 % |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | T2(C1) minus C1 | 1209 | 285 | -0.7 [-1.4, -0.2] | 0.0 [0.0, 0.0] | 4.0 % | 0.5 % | 95.5 % |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | T2(C1) minus R0 | 1209 | 285 | -4.5 [-6.1, -2.8] | -2.3 [-3.5, -1.1] | 57.9 % | 41.6 % | 0.5 % |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | C1 minus R0 | 1209 | 285 | -3.0 [-4.7, -1.7] | -1.5 [-2.7, -0.6] | 55.5 % | 44.0 % | 0.5 % |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | T2(C1) minus C1 | 1209 | 285 | -1.4 [-2.1, -0.5] | 0.0 [0.0, 0.0] | 3.7 % | 0.3 % | 95.9 % |
| Population 1, part outside the 11 held-out families, iPhone LiDAR model | T2(C1) minus R0 | 695 | 270 | -5.0 [-7.7, -2.7] | -3.8 [-4.9, -2.7] | 65.9 % | 34.0 % | 0.1 % |
| Population 1, part outside the 11 held-out families, iPhone LiDAR model | C1 minus R0 | 695 | 270 | -3.8 [-6.3, -1.6] | -2.8 [-4.0, -2.2] | 62.3 % | 37.6 % | 0.1 % |
| Population 1, part outside the 11 held-out families, iPhone LiDAR model | T2(C1) minus C1 | 695 | 270 | -1.2 [-2.3, -0.4] | 0.0 [0.0, 0.0] | 6.6 % | 0.9 % | 92.5 % |
| Population 1, part inside the 11 held-out families, iPhone LiDAR model | T2(C1) minus R0 | 514 | 243 | -4.6 [-6.5, -2.8] | -2.3 [-3.8, -0.3] | 56.8 % | 43.0 % | 0.2 % |
| Population 1, part inside the 11 held-out families, iPhone LiDAR model | C1 minus R0 | 514 | 243 | -4.6 [-6.5, -2.8] | -2.3 [-3.8, -0.3] | 56.8 % | 43.0 % | 0.2 % |
| Population 1, part inside the 11 held-out families, iPhone LiDAR model | T2(C1) minus C1 | 514 | 243 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.4 % | 0.0 % | 99.6 % |
| Population 1, part outside the 11 held-out families, second sensor model | T2(C1) minus R0 | 695 | 270 | -4.0 [-6.8, -1.8] | -2.6 [-3.9, -0.8] | 57.3 % | 42.2 % | 0.6 % |
| Population 1, part outside the 11 held-out families, second sensor model | C1 minus R0 | 695 | 270 | -2.1 [-4.5, -0.1] | -0.8 [-2.7, 0.4] | 53.2 % | 46.2 % | 0.6 % |
| Population 1, part outside the 11 held-out families, second sensor model | T2(C1) minus C1 | 695 | 270 | -1.9 [-3.4, -0.8] | 0.0 [0.0, 0.0] | 6.2 % | 0.6 % | 93.2 % |
| Population 1, part inside the 11 held-out families, second sensor model | T2(C1) minus R0 | 514 | 243 | -4.5 [-7.0, -2.7] | -2.0 [-3.5, -1.1] | 58.8 % | 40.9 % | 0.4 % |
| Population 1, part inside the 11 held-out families, second sensor model | C1 minus R0 | 514 | 243 | -4.5 [-7.0, -2.7] | -2.0 [-3.2, -1.1] | 58.6 % | 41.1 % | 0.4 % |
| Population 1, part inside the 11 held-out families, second sensor model | T2(C1) minus C1 | 514 | 243 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.4 % | 0.0 % | 99.6 % |
| Population 2, the validation plates, iPhone LiDAR model | T2(C1) minus R0 | 381 | 95 | -1.8 [-3.1, -0.2] | -2.2 [-3.7, 0.3] | 55.4 % | 44.6 % | 0.0 % |
| Population 2, the validation plates, iPhone LiDAR model | C1 minus R0 | 381 | 95 | -1.8 [-3.1, -0.2] | -2.2 [-3.7, 0.3] | 55.4 % | 44.6 % | 0.0 % |
| Population 2, the validation plates, iPhone LiDAR model | T2(C1) minus C1 | 381 | 95 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 % | 0.0 % | 100.0 % |
<!-- end: bench_paired -->

### 2.3 The context arms

<!-- block: bench_context -->
The two arms below are context only (C2 = plane closing, CV = carving); the blend C1 is built from them.

**Population 1, the first sealed set, all scored items, iPhone LiDAR model, context arms** (285 plates, 1209 items; the cap changes 54 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 285 | 1209 (1207 / 2) | 19.6 [17.8, 21.8] | 36.9 | 40.7 | 83.8 | 15.2 | 29.8 % | 50.5 % |
| C2 (plane closing) | 285 | 1209 (1207 / 2) | 14.8 [13.8, 16.1] | 33.5 | 32.0 | 81.6 | 6.9 | 36.0 % | 60.0 % |
| CV (carving) | 285 | 1209 (1207 / 2) | 24.0 [21.8, 26.8] | 41.2 | 44.3 | 90.5 | 20.9 | 25.1 % | 44.0 % |

**Population 1, the first sealed set, all scored items, second sensor model (nominal), context arms** (285 plates, 1209 items; the cap changes 49 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 285 | 1209 (1203 / 6) | 21.7 [19.9, 23.7] | 39.4 | 45.5 | 89.3 | 11.8 | 27.0 % | 46.8 % |
| C2 (plane closing) | 285 | 1209 (1203 / 6) | 17.1 [15.7, 18.6] | 36.9 | 38.1 | 90.7 | 10.1 | 33.7 % | 56.0 % |
| CV (carving) | 285 | 1209 (1203 / 6) | 28.4 [25.9, 30.6] | 45.2 | 52.7 | 96.0 | 19.0 | 20.2 % | 37.5 % |

**Population 2, the validation plates, iPhone LiDAR model, context arms** (95 plates, 381 items; the cap changes 0 of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).

| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |
|---|---|---|---|---|---|---|---|---|---|
| R0 (shipped gate) | 95 | 381 (381 / 0) | 9.6 [8.3, 10.5] | 12.1 | 15.6 | 25.6 | 0.9 | 52.2 % | 82.7 % |
| C2 (plane closing) | 95 | 381 (381 / 0) | 10.2 [8.8, 11.4] | 11.8 | 15.6 | 22.4 | -7.3 | 49.3 % | 86.9 % |
| CV (carving) | 95 | 381 (381 / 0) | 10.3 [8.6, 11.9] | 14.3 | 19.4 | 31.7 | 7.0 | 48.8 % | 76.6 % |
<!-- end: bench_context -->

## 3. Per plate

<!-- block: bench_plates -->
Per plate: the error of the plate's total volume, 100 |sum V / sum V_true - 1| over all kept chain items of the plate (extras included, a missed item adds 0) against the plate's true total, as stage 2 defined it on the validation plates; the interval resamples plates. The pooled absolute error is the sum over plates of |estimated total - true total| over the sum of the true totals. The plates of the first sealed set hold items of both parts (inside and outside the held-out families), so a plate total exists for the whole set only.

| Population | Arm | Plates | Median plate-total error, % [95 % interval] | Mean, % | 90th percentile, % | Signed median, % | Pooled absolute error, % |
|---|---|---|---|---|---|---|---|
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | R0 (shipped gate) | 285 | 14.1 [12.2, 16.1] | 17.7 | 38.5 | 12.5 | 14.3 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | C2 (plane closing) | 285 | 9.0 [7.7, 10.3] | 12.7 | 26.8 | 3.2 | 9.8 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | C1 (blend) | 285 | 9.1 [8.1, 10.3] | 13.7 | 29.8 | 6.9 | 10.2 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | T2(C1) (blend with thin-sheet cap) | 285 | 8.2 [7.6, 9.4] | 12.5 | 26.7 | 5.1 | 9.5 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | R0 (shipped gate) | 285 | 14.8 [12.8, 17.6] | 20.4 | 45.5 | 11.9 | 17.0 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | C2 (plane closing) | 285 | 11.3 [9.6, 13.5] | 16.4 | 38.7 | 8.7 | 12.5 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | C1 (blend) | 285 | 11.9 [9.9, 14.9] | 18.0 | 41.8 | 9.6 | 14.0 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | T2(C1) (blend with thin-sheet cap) | 285 | 10.7 [9.5, 12.7] | 16.5 | 36.9 | 9.3 | 13.1 |
| Population 2, the validation plates, iPhone LiDAR model | R0 (shipped gate) | 95 | 6.2 [4.4, 7.4] | 7.6 | 15.7 | 1.4 | 7.2 |
| Population 2, the validation plates, iPhone LiDAR model | C2 (plane closing) | 95 | 7.4 [6.3, 8.9] | 8.2 | 14.3 | -7.1 | 8.3 |
| Population 2, the validation plates, iPhone LiDAR model | C1 (blend) | 95 | 5.3 [4.2, 6.3] | 6.6 | 12.2 | -3.8 | 6.5 |
| Population 2, the validation plates, iPhone LiDAR model | T2(C1) (blend with thin-sheet cap) | 95 | 5.3 [4.2, 6.3] | 6.6 | 12.2 | -3.8 | 6.5 |

Paired differences of the plate-total error (the arm minus the reference, difference of medians over plates):

| Population | Comparison | Plates | Difference, points [95 % interval] |
|---|---|---|---|
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | T2(C1) minus R0 | 285 | -5.8 [-7.2, -4.1] |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | C1 minus R0 | 285 | -5.0 [-6.4, -3.4] |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | T2(C1) minus C1 | 285 | -0.9 [-1.5, -0.2] |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | T2(C1) minus R0 | 285 | -4.2 [-6.6, -2.3] |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | C1 minus R0 | 285 | -2.9 [-5.4, -0.7] |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | T2(C1) minus C1 | 285 | -1.2 [-2.9, -0.2] |
| Population 2, the validation plates, iPhone LiDAR model | T2(C1) minus R0 | 95 | -0.9 [-2.7, 1.4] |
| Population 2, the validation plates, iPhone LiDAR model | C1 minus R0 | 95 | -0.9 [-2.7, 1.4] |
| Population 2, the validation plates, iPhone LiDAR model | T2(C1) minus C1 | 95 | 0.0 [0.0, 0.0] |
<!-- end: bench_plates -->

The per-plate values behind the table are in `results/bench_best_arm/plates_per_plate.csv` (one row per plate and population: true total, estimated total, error and signed error of each arm).

## 4. By true-volume band and by food family

The bands are the true-volume bands of stage 1 (edges 10, 20, 40 and 80 mL; an edge belongs to the upper band). Only point values are given here (medians and counts); the intervals of a single band or family rest on a few
plates. The complete tables for every band and every family, for all three populations, are `results/bench_best_arm/bands.csv` and `results/bench_best_arm/families.csv`.

### 4.1 Bands

<!-- block: bench_bands -->
| Population | Band | Items | Cap changes | Median R0, % | Median C1, % | Median T2(C1), % | T2(C1) minus R0, points |
|---|---|---|---|---|---|---|---|
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | <10 | 310 | 50 | 38.1 | 37.0 | 28.2 | -9.9 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | 10-20 | 336 | 2 | 26.9 | 22.2 | 22.2 | -4.7 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | 20-40 | 234 | 2 | 16.9 | 10.7 | 10.7 | -6.2 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | 40-80 | 146 | 0 | 14.7 | 9.9 | 9.9 | -4.7 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | >=80 | 183 | 0 | 7.8 | 7.8 | 7.8 | 0.0 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | <10 | 310 | 46 | 38.4 | 36.2 | 26.8 | -11.6 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | 10-20 | 336 | 2 | 29.7 | 25.6 | 25.6 | -4.2 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | 20-40 | 234 | 1 | 18.5 | 15.6 | 15.7 | -2.8 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | 40-80 | 146 | 0 | 16.3 | 13.7 | 13.7 | -2.6 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | >=80 | 183 | 0 | 8.6 | 6.6 | 6.6 | -2.0 |
| Population 2, the validation plates, iPhone LiDAR model | 10-20 | 46 | 0 | 21.1 | 18.9 | 18.9 | -2.2 |
| Population 2, the validation plates, iPhone LiDAR model | 20-40 | 201 | 0 | 9.9 | 8.1 | 8.1 | -1.9 |
| Population 2, the validation plates, iPhone LiDAR model | 40-80 | 70 | 0 | 8.5 | 6.0 | 6.0 | -2.5 |
| Population 2, the validation plates, iPhone LiDAR model | >=80 | 64 | 0 | 6.9 | 7.7 | 7.7 | 0.8 |
<!-- end: bench_bands -->

### 4.2 Families in which the cap changes at least one item (first sealed set, both sensor models)

The cap acts on very few families. The column "Cap changes" counts the items of the family whose volume T2(C1) changes against C1; the family Tortilla_Chips carries almost all of them, and almost all changed items lie in the lowest true-volume band (section 4.1). So the gain of T2(C1) over the blend C1 (large in the mean error, small in the median error: see section 2) is a gain on that one family, while the gain of C1 over R0 does not come from the cap. A reader who quotes this arm should say so.

<!-- block: bench_families -->
| Population | Family | Items | Cap changes | Median R0, % | Median C1, % | Median T2(C1), % | T2(C1) minus R0, points |
|---|---|---|---|---|---|---|---|
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | French_Fry | 33 | 2 | 128.5 | 122.7 | 118.0 | -10.5 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | Gyoza | 76 | 2 | 29.0 | 24.0 | 24.0 | -5.0 |
| Population 1, the first sealed set, all scored items, iPhone LiDAR model | Tortilla_Chips | 75 | 50 | 151.0 | 166.1 | 29.9 | -121.1 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 67 | 1 | 22.5 | 20.5 | 21.7 | -0.8 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | French_Fry | 33 | 2 | 150.5 | 148.8 | 148.8 | -1.7 |
| Population 1, the first sealed set, all scored items, second sensor model (nominal) | Tortilla_Chips | 75 | 46 | 142.3 | 160.3 | 29.2 | -113.1 |
<!-- end: bench_families -->

## 5. Repeat captures

The validation plates were captured three times: the original capture and two repeats of the same plates (the committed rows call them valrep2 and valrep3). This section gives T2(C1) next to R0 and C1 on the repeats, with the chain's own masks and names (K) and with the true masks and names (G). K on a repeat is built from the committed three-volume rows of stage 2 for the repeat and the first scorer's published rows of the repeat by the committed module's own join (`eval.fullplates_chain.join_root`, unchanged) and then the committed arms; its identity checks are at the end of the block. The original capture's K row is copied from section 2 for comparison. Label: DEVELOPMENT, descriptive, simulated scans. Error: strict per item and the plate-total error of section 2.

<!-- block: bench_rep -->
| Population | Plates | Items | Arm | Median error per item, % [95 % interval] | Mean, % | Within 10 % | Median error of the plate total, % [95 % interval] |
|---|---|---|---|---|---|---|---|
| chain's masks: validation plates, original capture (section 2) | 95 | 381 | R0 (shipped gate) | 9.6 [8.3, 10.5] | 12.1 | 52.2 % | 6.2 [4.4, 7.4] |
|  |  |  | C1 (blend) | 7.8 [6.8, 9.0] | 10.6 | 59.1 % | 5.3 [4.2, 6.3] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 7.8 [6.8, 9.0] | 10.6 | 59.1 % | 5.3 [4.2, 6.3] |
| chain's masks: validation plates, repeat capture 2 | 93 | 371 | R0 (shipped gate) | 9.6 [8.6, 11.1] | 14.2 | 52.6 % | 7.6 [6.1, 8.9] |
|  |  |  | C1 (blend) | 8.8 [7.8, 10.1] | 12.3 | 55.8 % | 5.2 [4.1, 6.3] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.8 [7.8, 10.1] | 12.3 | 55.8 % | 5.2 [4.1, 6.3] |
| chain's masks: validation plates, repeat capture 3 | 93 | 372 | R0 (shipped gate) | 9.6 [8.5, 10.9] | 13.6 | 52.7 % | 6.7 [4.4, 7.6] |
|  |  |  | C1 (blend) | 8.6 [7.4, 9.3] | 11.7 | 58.6 % | 5.5 [4.8, 6.6] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.6 [7.4, 9.3] | 11.7 | 58.6 % | 5.5 [4.8, 6.6] |
| true masks: validation plates | 95 | 381 | R0 (shipped gate) | 9.2 [7.6, 10.5] | 11.8 | 53.5 % | 6.5 [5.0, 7.9] |
|  |  |  | C1 (blend) | 7.5 [6.4, 8.2] | 9.5 | 63.0 % | 4.7 [3.9, 5.7] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 7.5 [6.4, 8.2] | 9.5 | 63.0 % | 4.7 [3.9, 5.7] |
| true masks: validation plates, repeat capture 2 | 93 | 371 | R0 (shipped gate) | 9.8 [8.4, 10.8] | 12.3 | 50.7 % | 7.2 [6.1, 8.4] |
|  |  |  | C1 (blend) | 8.0 [7.0, 8.9] | 10.2 | 62.5 % | 4.4 [3.7, 5.2] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.0 [7.0, 8.9] | 10.2 | 62.5 % | 4.4 [3.7, 5.2] |
| true masks: validation plates, repeat capture 3 | 93 | 372 | R0 (shipped gate) | 9.2 [8.1, 10.9] | 12.9 | 53.0 % | 6.4 [5.4, 8.1] |
|  |  |  | C1 (blend) | 8.2 [7.0, 8.8] | 10.9 | 59.9 % | 5.0 [4.2, 5.8] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.2 [7.0, 8.8] | 10.9 | 59.9 % | 5.0 [4.2, 5.8] |

| Population | T2(C1) minus R0, points [95 % interval] | C1 minus R0 | T2(C1) minus C1 | Plate total: T2(C1) minus R0 | Items the cap changes |
|---|---|---|---|---|---|
| chain's masks: validation plates, original capture (section 2) | -1.8 [-3.1, -0.2] | -1.8 [-3.1, -0.2] | 0.0 [0.0, 0.0] | -0.9 [-2.7, 1.4] | 0 of 381 |
| chain's masks: validation plates, repeat capture 2 | -0.8 [-2.2, 0.7] | -0.8 [-2.2, 0.7] | 0.0 [0.0, 0.0] | -2.4 [-4.2, -0.5] | 0 of 371 |
| chain's masks: validation plates, repeat capture 3 | -1.0 [-2.4, 0.2] | -1.0 [-2.4, 0.2] | 0.0 [0.0, 0.0] | -1.3 [-2.5, 1.6] | 0 of 372 |
| true masks: validation plates | -1.6 [-3.3, 0.1] | -1.6 [-3.3, 0.1] | 0.0 [0.0, 0.0] | -1.8 [-3.5, 0.3] | 0 of 381 |
| true masks: validation plates, repeat capture 2 | -1.8 [-3.1, -0.2] | -1.8 [-3.1, -0.2] | 0.0 [0.0, 0.0] | -2.9 [-4.2, -1.2] | 0 of 371 |
| true masks: validation plates, repeat capture 3 | -1.0 [-2.7, 0.4] | -1.0 [-2.7, 0.4] | 0.0 [0.0, 0.0] | -1.4 [-3.5, 0.2] | 0 of 372 |

Join facts of the chain rows on the repeats (from `FC.join_root`): repeat 2: scored items 371, found 371, missed 0, hold items 0, plates 93, chain rows 390, chain rows that are rows 371, nonrow chain rows 19, items whose chain row failed the stage2 identity test 0; repeat 3: scored items 372, found 372, missed 0, hold items 0, plates 93, chain rows 390, chain rows that are rows 372, nonrow chain rows 18, items whose chain row failed the stage2 identity test 0.

Identity checks of the repeats (the generator stops if one fails):

| Check | What is compared | Result |
|---|---|---|
| r.items_rep2 | R0 per item on repeat 2 equals the first scorer's published rows (results/valrep/pipe/rep2/score_rows): same 371 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| r.plates_rep2 | R0 per plate total on repeat 2 equals the first scorer's published tot_v_ape: 93 plates, absolute difference at most 1e-09 | passed |
| r.join_rep2 | the join of the chain rows of repeat 2 to the published rows is complete: every published item found and has a stage-1 row, no item of a HOLD family, every chain row is a row or a non-row item | passed |
| r.same_items_rep2 | the true-mask rows and the chain rows of repeat 2 hold the same items | passed |
| r.items_rep3 | R0 per item on repeat 3 equals the first scorer's published rows (results/valrep/pipe/rep3/score_rows): same 372 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| r.plates_rep3 | R0 per plate total on repeat 3 equals the first scorer's published tot_v_ape: 93 plates, absolute difference at most 1e-09 | passed |
| r.join_rep3 | the join of the chain rows of repeat 3 to the published rows is complete: every published item found and has a stage-1 row, no item of a HOLD family, every chain row is a row or a non-row item | passed |
| r.same_items_rep3 | the true-mask rows and the chain rows of repeat 3 hold the same items | passed |
<!-- end: bench_rep -->

## 6. True masks (ceiling for the masks)

True masks and true names (stage 1 of the full plates): every scored item of a plate is present, none is missed and none is extra, so these rows are the ceiling of what better masks could bring. Arms and definitions of error are those of section 2 (the arm names the declaration gives). The sets are the committed stage-1 rows by their cell tags: the first sealed set (FIT and HOLD rows of the cell, as the held-out step read them), the validation plates, and the older development sets B and D; a set the rows lack would be printed as 'no rows'. Every set has been looked at before: DEVELOPMENT. Intervals: 95 % percentile bootstrap with plates as clusters (the first scorer's routine and seed). The second table is the cost of the automatic masks, from this section's G rows and the K rows of sections 2 and 5; the true-mask set of the first sealed set holds fewer items than the chain's set where the stage-1 rows lack an item (the item counts are printed).

<!-- block: bench_g -->
| Population | Plates | Items | Arm | Median error per item, % [95 % interval] | Mean, % | Within 10 % | Median error of the plate total, % [95 % interval] |
|---|---|---|---|---|---|---|---|
| true masks: first sealed set, iPhone model | 285 | 1208 | R0 (shipped gate) | 19.6 [17.2, 21.9] | 37.2 | 28.4 % | 15.1 [12.7, 17.1] |
|  |  |  | C1 (blend) | 15.7 [13.8, 17.4] | 33.9 | 37.5 % | 9.3 [7.9, 10.7] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 14.3 [12.7, 16.4] | 24.4 | 39.5 % | 8.6 [7.1, 9.7] |
| true masks: first sealed set, second sensor model | 285 | 1207 | R0 (shipped gate) | 19.9 [17.8, 21.7] | 36.3 | 29.0 % | 14.3 [12.1, 17.0] |
|  |  |  | C1 (blend) | 16.7 [14.9, 18.4] | 34.6 | 34.4 % | 11.2 [9.0, 14.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 15.5 [14.1, 17.0] | 25.9 | 36.0 % | 10.1 [8.3, 12.3] |
| true masks: validation plates | 95 | 381 | R0 (shipped gate) | 9.2 [7.6, 10.5] | 11.8 | 53.5 % | 6.5 [5.0, 7.9] |
|  |  |  | C1 (blend) | 7.5 [6.4, 8.2] | 9.5 | 63.0 % | 4.7 [3.9, 5.7] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 7.5 [6.4, 8.2] | 9.5 | 63.0 % | 4.7 [3.9, 5.7] |
| true masks: older development set B, iPhone model | 118 | 397 | R0 (shipped gate) | 10.7 [9.1, 12.2] | 13.9 | 47.4 % | 7.7 [6.2, 9.4] |
|  |  |  | C1 (blend) | 8.4 [7.1, 9.4] | 11.5 | 60.5 % | 4.7 [3.6, 6.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.4 [7.1, 9.4] | 11.5 | 60.5 % | 4.7 [3.6, 6.0] |
| true masks: older development set B, second sensor model | 118 | 397 | R0 (shipped gate) | 13.1 [11.3, 14.6] | 17.5 | 41.8 % | 8.9 [7.7, 10.3] |
|  |  |  | C1 (blend) | 9.0 [7.5, 10.7] | 13.2 | 52.6 % | 5.4 [4.3, 6.4] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 9.0 [7.5, 10.7] | 13.2 | 52.6 % | 5.4 [4.3, 6.4] |
| true masks: older development set D, low-ring capture | 21 | 65 | R0 (shipped gate) | 11.3 [6.9, 18.0] | 14.7 | 46.2 % | 5.8 [1.6, 11.7] |
|  |  |  | C1 (blend) | 8.9 [7.4, 11.9] | 11.0 | 56.9 % | 6.7 [5.0, 9.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.9 [7.4, 11.9] | 11.0 | 56.9 % | 6.7 [5.0, 9.0] |
| true masks: older development set D, standard capture | 21 | 65 | R0 (shipped gate) | 13.6 [10.0, 19.6] | 20.0 | 35.4 % | 11.2 [7.1, 18.8] |
|  |  |  | C1 (blend) | 9.1 [5.4, 11.7] | 12.0 | 52.3 % | 4.8 [3.3, 8.6] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 9.1 [5.4, 11.7] | 12.0 | 52.3 % | 4.8 [3.3, 8.6] |

| Population | T2(C1) minus R0, points [95 % interval] | C1 minus R0 | T2(C1) minus C1 | Plate total: T2(C1) minus R0 | Items the cap changes |
|---|---|---|---|---|---|
| true masks: first sealed set, iPhone model | -5.3 [-7.1, -3.4] | -3.9 [-5.7, -2.2] | -1.4 [-2.3, -0.5] | -6.6 [-8.4, -4.5] | 73 of 1208 |
| true masks: first sealed set, second sensor model | -4.4 [-6.1, -2.6] | -3.2 [-4.8, -1.6] | -1.2 [-2.1, -0.5] | -4.2 [-6.7, -2.1] | 72 of 1207 |
| true masks: validation plates | -1.6 [-3.3, 0.1] | -1.6 [-3.3, 0.1] | 0.0 [0.0, 0.0] | -1.8 [-3.5, 0.3] | 0 of 381 |
| true masks: older development set B, iPhone model | -2.4 [-3.8, -0.8] | -2.4 [-3.8, -0.8] | 0.0 [0.0, 0.0] | -3.0 [-4.9, -0.9] | 0 of 397 |
| true masks: older development set B, second sensor model | -4.1 [-5.8, -2.2] | -4.1 [-5.8, -2.2] | 0.0 [0.0, 0.0] | -3.5 [-5.2, -1.9] | 0 of 397 |
| true masks: older development set D, low-ring capture | -2.5 [-7.9, 2.1] | -2.5 [-7.9, 2.1] | 0.0 [0.0, 0.0] | 0.9 [-6.3, 5.7] | 0 of 65 |
| true masks: older development set D, standard capture | -4.5 [-12.1, -1.5] | -4.5 [-12.1, -1.5] | 0.0 [0.0, 0.0] | -6.5 [-14.1, 0.1] | 0 of 65 |

Cost of the automatic masks (median error per item, %; true masks / chain's masks):

| Set | Items, true masks / chain's masks | R0 median error, %, true masks / chain's | C1 | T2(C1) |
|---|---|---|---|---|
| first sealed set, iPhone model | 1208 / 1209 | 19.6 / 19.6 | 15.7 / 15.7 | 14.3 / 15.1 |
| first sealed set, second sensor model | 1207 / 1209 | 19.9 / 21.7 | 16.7 / 18.7 | 15.5 / 17.2 |
| validation plates | 381 / 381 | 9.2 / 9.6 | 7.5 / 7.8 | 7.5 / 7.8 |
| validation plates, repeat capture 2 | 371 / 371 | 9.8 / 9.6 | 8.0 / 8.8 | 8.0 / 8.8 |
| validation plates, repeat capture 3 | 372 / 372 | 9.2 / 9.6 | 8.2 / 8.6 | 8.2 / 8.6 |

Identity checks of the true-mask rows (the generator stops if one fails):

| Check | What is compared | Result |
|---|---|---|
| g.cells_fit | C1, C2, T2(C1), T2(C2) on G/ip, G/v3b, G/val, G/D_T0, G/D_T2: n, found, affected, median / mean / 90th percentile / signed median of base and arm and the statistics on the affected items equal the committed rows (true masks: stage 4's cells4.csv) | passed |
| g.cells_hold | C1, C2, T2(C1), T2(C2) on G/ip, G/v3b: n, found, affected, median / mean / 90th percentile / signed median of base and arm and the statistics on the affected items equal the committed rows (true masks, held-out families: stage 4's hold4_cells.csv) | passed |
| g.hold_plates | the plate totals of the first sealed set under true masks (R0, C1, T2(C1), both sensor models, FIT and HOLD rows): true total, estimated total and error equal the committed held-out step (hold4_plates.csv) | passed |
<!-- end: bench_g -->

## 7. Calories (quoted from stage 5)

Not yet written in this version.

## 8. Single foods and the two weighed real scans (quoted)

Not yet written in this version.

## 9. The planner's expectations (a) to (f) against what came out

Judged mechanically by the generator on the unrounded values, ranges inclusive, as written in section 0. The table gives the values the verdict rests on.

<!-- block: bench_expect -->
| Expectation | Statement | Values | Verdict |
|---|---|---|---|
| (a) | T2(C1) on all 1209 items: median error 14.3 to 15.6 % (iPhone model) and 16.8 to 18.3 % (second sensor model) | T2(C1) median, iPhone model 15.06, T2(C1) median, second sensor model 17.23 | held |
| (b) | paired difference T2(C1) minus R0 on all 1209 items, iPhone model: between -6.0 and -3.5 points, scene-clustered interval excluding 0 | difference of medians -4.54, interval low -6.28, interval high -3.10 | held |
| (c) | share of items within 10 % (iPhone model, 1209 items): R0 at the sealed 29.8 %, T2(C1) between 33 and 40 % | R0 within 10 % 29.78, T2(C1) within 10 % 37.14 | held |
| (d) | error of the plate's total volume, first sealed set, iPhone model: R0 at the sealed 14.1 %, T2(C1) between 9.0 and 12.5 % | R0 plate-total median 14.07, T2(C1) plate-total median 8.24 | failed; the arm's value, 8.24 %, lies below the declared range of 9.0 to 12.5 %: the plate total improved more than the planner expected |
| (e) | mean error per item on all 1209 items, iPhone model: T2(C1) at least 8 points below R0 | R0 mean 36.95, T2(C1) mean 27.23, fall 9.72, R0 mean capped at 100 30.15, T2(C1) mean capped at 100 24.35 | not decidable as declared: it holds with the mean of stages 2 and 4 (uncapped; the planner derived the expectation from those tables), a fall of 9.72 points, and fails with the first scorer's mean capped at 100, a fall of 5.80 points |
| (f) | on the validation plates the cap changes no item, so T2(C1) equals C1 there (7.8 % per item, 5.3 % per plate total) | items changed by the cap 0, C1 median per item 7.78, T2(C1) median per item 7.78, C1 plate-total median 5.26, T2(C1) plate-total median 5.26 | held |
<!-- end: bench_expect -->

## 10. Limits and label

Not yet written in this version. Label of every number above: development, descriptive; simulated scans only; the confirmatory number for this arm is the second sealed test's, which has not run.
