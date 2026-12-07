# Benchmark sheet of the best volume arm, T2(C1), next to the shipped configuration

Sources: `results/bench_best_arm`, `results/mf3d/tv`, `docs/FULL_PLATES_THIN.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/FULL_PLATES_KCAL.md`, `docs/S18_REHEARSAL.md`, `docs/VOL_DIAL.md`, `docs/FULL_PLATES.md`, `docs/MF3D_SINGLE.md`.

Status (2026-12-07): complete, as far as the committed rows allow; the numbers are development evidence and the confirming test (the second sealed test) has not run. Written and committed: the identity checks, the tests and the deliberate defects (section 1: the core generator and the generators of sections 2.4, 5 and 6), the headline and per-plate tables (2, 3), population 4 of amendment A1 with the pipeline's masks and with the true masks (2.4; expectation (g) held, (h) failed with its first half not decidable as declared, (i) held), bands and families (4), repeat captures (5), true masks (6), the quoted calories, with the rehearsal's calorie tables (7), and single foods (8), the expectations (9) and the limits (10). No rows: population 4 under the second sensor model with the chain's masks, and the true masks of five of the single-food development scenes (the development files of rounds 1 to 2b do not hold them; the study scored them after its freeze in the held-out scoring's folder, which this sheet does not open); see section 10.

**Read this first.** The numbers in this sheet are development evidence: every plate has been looked at before, and the confirming test (the second sealed test) has not run. The thin-sheet cap acts almost only on one food: under the iPhone LiDAR model it changes 54 of the 1209 items of the first sealed set, 50 of them tortilla chips (food family Tortilla_Chips), 49 items under the second sensor model (`P1_v3b_all`), and 0 of the 381 validation items. So the gain of `T2(C1)` over `C1` is large in the mean (per item, 34.1 % to 27.2 %) and small in the median (15.7 % to 15.1 %), and the gain over the shipped volume `R0` (36.9 % mean, 19.6 % median) comes from the blend `C1`, not from the cap. All scans are simulated; the only real scans, two weighed ones, are quoted in section 8 and not computed here. The single foods through the full pipeline (population 4, section 2.4) are in-sample for the blend's weights on most of their scenes.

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

The declaration of section 0 was committed as `a937c1c6` (2026-12-07 01:47 CST), before any number of this sheet was computed. Every table below is written by the generator `pipeline/tools/bench_best_arm.py` from committed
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

### 1.3 Tests and deliberate defects

The generator has 79 tests (`pipeline/tests/test_bench_best_arm.py`, 16 s) and 22 deliberate defects of its source, each a one-line change, all caught (`results/bench_best_arm/mutants.json`: 6 by an identity check run as a test, 16 by another test, none missed; the file lists every defect with the test that failed first). The headline table is re-derived by a second route that shares no code with the generator beyond reading the committed item rows: plain numpy for the medians, means, percentiles, shares and counts, and an own bootstrap with the first scorer's draw order at the full B = 10 000 (the document's headline rows are compared with it); the live populations are compared with the same route at a small B. The identity checks of section 1.1 run as tests, one per check, and a test fails if a check is missing. The defects cover the found flags, the class of the arm, the base of the cap, the carving arm, the cap flag, the dropped held-out items, the second model's root, the extras' root, the cluster unit, the share boundary, the capped mean, the 90th percentile, the interval ends, the pooled plate error, the paired sign, a vacuous hash check, a vacuous closeness test, a dropped identity check, an ignored failure, a splice that accepts a missing marker, the edge of expectation (b) and the decision rule of expectation (e). Sections 2.4, 5 and 6, and the S18 tables of section 7, are written by their own generators (`pipeline/tools/bench_best_arm_s.py`, `pipeline/tools/bench_best_arm_g.py`) with identity checks that stop them. These two generators have 45 tests of their own (`pipeline/tests/test_bench_best_arm_gs.py`, 7 s: the identity checks run as tests, second routes in plain numpy for the true-mask rows of population 4 and for the validation plates under true masks, the expectations of amendment A1 at their edges, hand-made plates, the quoted calorie tables of the S18 rehearsal read back from the csv files by a second route, and the sentence and verdict texts) and 21 deliberate defects of their sources, each a one-line change, all caught (`results/bench_best_arm/mutants_gs.json`, harness `pipeline/tools/bench_best_arm_gs_mutants.py`: 17 by a test, 4 by the generator's own identity check stopping it before the first test; none missed). The defects cover the carve volume of the true-mask rows, the sensor model of a true-mask cell, the larger of the two models' medians, the second half of (h), the sentence under the population-4 tables, the clusters of the category intervals, the in-sample part, the rounded means of the opening paragraph, the held-out rows of the first set, the second model's cell tag, the plate error, the cap flag, the cluster unit and the placement of a block, and, for the S18 tables, the row of the line on the wrong volume, path E read from the other step's file, a dropped row, the test for an interval that excludes 0, the sentence under the tables, and the readings of (h) (the first half, and the capture at which a reading fails). The quote of stage 5 and of the single foods (sections 7 and 8) is copied by script and is not covered by tests or defects; the S18 tables are written from the csv files and the stage 5 read-outs, and the generator itself stops on any difference from the rehearsal's own lines.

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

The same arms on the items outside and inside the 11 held-out families, as stages 2 and 4 gave them. A plate can hold items of both parts, so the plate counts of the two parts do not add up to the plates of the set.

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

### 2.4 Population 4 (amendment A1): the single-food development scenes through the full pipeline

Population 4 of amendment A1 (section 0.A1): the single-food development scenes (one food alone on a plate) through the full pipeline, with the chain's own masks and names, at the standard capture (the shipped chain, BASE) and at the low-ring capture (frozen configuration 1, FROZEN1), under the iPhone LiDAR model. The rows are the committed development replay in `results/mf3d/tv/` (its README says how they were made and checked) joined to the benchmark's published scorer rows `results/mf3d/arms/rows_items.csv`; the arms are computed by the committed module `eval.fullplates_thin` as on the plates, and amendment A1 of stage 2 (a plane volume that is empty where the envelope is not above zero) is applied by the committed join `eval.fullplates_chain.join_root`. **In-sample for the blend's weights:** the owner chose the blend's weights on the development scenes of the volume-dial study, and the scenes of its rows are the part marked in-sample; the other scenes were not used for the weights and are shown separately. Every scene has been looked at before: DEVELOPMENT, descriptive. Error as in section 2 (strict per item); intervals are 95 % percentile bootstrap intervals with scenes as clusters (the first scorer's routine) and, next to them, with food categories as clusters (as the single-food studies used). A scene holds one food, so the scene total differs from the item only where the chain kept an extra item. **Second sensor model: no rows** (no chain run exists under it). **True masks (the ceiling for the masks):** the volume-dial study's own true-mask rows (`results/voldial/round2b/r2b_items.csv`) hold the three volumes for the scenes of its rows (all but five of the development scenes), under both sensor models and both captures, and are computed below by the same module's true-mask route; **the five other scenes have no true-mask rows in these files** (the study scored them after its freeze, in files of the held-out scoring's folder, which this sheet does not open; nothing was run to make them). The held-out single-food objects are not touched; their one scoring is quoted in section 8.

<!-- block: bench_pop4 -->
**low-ring capture (T2), frozen configuration 1** (iPhone LiDAR model; chain's masks and names; DEVELOPMENT; in-sample for the blend's weights on the in-sample part)

| Part | Scenes (categories) | Items | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Median error of the scene total, % [scenes] | [categories] |
|---|---|---|---|---|---|---|---|---|---|
| all development scenes | 51 (22) | 51 | R0 (shipped gate) | 12.6 [8.4, 14.6] | [8.1, 14.9] | 16.4 | 45.1 % | 12.4 [8.1, 14.0] | [8.0, 14.0] |
|  |  |  | C2 (plane closing) | 9.1 [7.1, 12.9] | [6.9, 13.3] | 12.4 | 51.0 % | 9.5 [7.1, 12.3] | [6.9, 12.9] |
|  |  |  | C1 (blend) | 10.8 [6.5, 13.0] | [6.4, 13.2] | 12.9 | 43.1 % | 10.8 [6.5, 12.8] | [6.4, 13.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 10.8 [6.5, 13.0] | [6.4, 13.2] | 12.9 | 43.1 % | 10.8 [6.5, 12.8] | [6.4, 13.0] |
| the scenes of the volume-dial rows (in-sample for the blend's weights) | 46 (21) | 46 | R0 (shipped gate) | 12.7 [8.4, 15.1] | [8.0, 16.1] | 16.7 | 45.7 % | 11.7 [8.1, 14.6] | [8.0, 15.1] |
|  |  |  | C2 (plane closing) | 7.8 [6.5, 12.3] | [5.7, 12.3] | 12.1 | 56.5 % | 8.4 [6.5, 11.8] | [5.7, 12.3] |
|  |  |  | C1 (blend) | 10.3 [6.0, 13.0] | [5.2, 13.2] | 12.9 | 45.7 % | 10.3 [6.0, 12.7] | [5.2, 13.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 10.3 [6.0, 13.0] | [5.2, 13.2] | 12.9 | 45.7 % | 10.3 [6.0, 12.7] | [5.2, 13.0] |
| the scenes that are not in the volume-dial rows (not used for the weights) | 5 (5) | 5 | R0 (shipped gate) | 12.4 [5.3, 29.7] | [5.3, 29.7] | 13.3 | 40.0 % | 12.4 [5.3, 29.7] | [5.3, 29.7] |
|  |  |  | C2 (plane closing) | 13.3 [11.9, 18.5] | [11.9, 18.5] | 14.4 | 0.0 % | 13.3 [11.9, 18.5] | [11.9, 18.5] |
|  |  |  | C1 (blend) | 12.8 [6.4, 19.0] | [6.4, 19.0] | 13.0 | 20.0 % | 12.8 [6.4, 19.0] | [6.4, 19.0] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 12.8 [6.4, 19.0] | [6.4, 19.0] | 13.0 | 20.0 % | 12.8 [6.4, 19.0] | [6.4, 19.0] |

**standard capture (T0), the shipped chain** (iPhone LiDAR model; chain's masks and names; DEVELOPMENT; in-sample for the blend's weights on the in-sample part)

| Part | Scenes (categories) | Items | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Median error of the scene total, % [scenes] | [categories] |
|---|---|---|---|---|---|---|---|---|---|
| all development scenes | 51 (22) | 51 | R0 (shipped gate) | 16.7 [11.2, 23.6] | [10.9, 23.6] | 20.6 | 27.5 % | 15.7 [11.2, 20.2] | [10.9, 21.7] |
|  |  |  | C2 (plane closing) | 7.8 [5.2, 12.2] | [3.5, 12.8] | 12.7 | 54.9 % | 7.8 [5.2, 12.1] | [4.8, 12.5] |
|  |  |  | C1 (blend) | 7.8 [5.1, 14.5] | [5.1, 15.4] | 13.4 | 56.9 % | 7.8 [5.1, 13.2] | [5.1, 14.6] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 7.8 [5.1, 14.5] | [5.1, 15.4] | 13.4 | 56.9 % | 7.8 [5.1, 13.2] | [5.1, 14.6] |
| the scenes of the volume-dial rows (in-sample for the blend's weights) | 46 (21) | 46 | R0 (shipped gate) | 16.8 [10.8, 22.6] | [10.6, 23.6] | 20.3 | 28.3 % | 15.6 [10.9, 20.2] | [10.6, 21.9] |
|  |  |  | C2 (plane closing) | 7.8 [4.4, 12.1] | [3.4, 12.8] | 12.6 | 56.5 % | 7.8 [4.4, 11.2] | [3.5, 12.8] |
|  |  |  | C1 (blend) | 7.5 [5.2, 13.9] | [5.1, 15.4] | 13.4 | 56.5 % | 7.5 [5.1, 13.2] | [5.1, 14.7] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 7.5 [5.2, 13.9] | [5.1, 15.4] | 13.4 | 56.5 % | 7.5 [5.1, 13.2] | [5.1, 14.7] |
| the scenes that are not in the volume-dial rows (not used for the weights) | 5 (5) | 5 | R0 (shipped gate) | 16.7 [5.5, 52.7] | [5.5, 52.7] | 23.9 | 20.0 % | 16.7 [5.5, 52.7] | [5.5, 52.7] |
|  |  |  | C2 (plane closing) | 12.2 [0.7, 28.0] | [0.7, 28.0] | 13.3 | 40.0 % | 12.2 [0.7, 28.0] | [0.7, 28.0] |
|  |  |  | C1 (blend) | 8.0 [1.7, 33.8] | [1.7, 33.8] | 13.6 | 60.0 % | 8.0 [1.7, 33.8] | [1.7, 33.8] |
|  |  |  | T2(C1) (blend with thin-sheet cap) | 8.0 [1.7, 33.8] | [1.7, 33.8] | 13.6 | 60.0 % | 8.0 [1.7, 33.8] | [1.7, 33.8] |

At the standard capture the blend's median error is 7.8 % and at the low-ring capture 10.8 % on the same 51 scenes with the pipeline's masks, and the blend's weight (0.75 on plane closing, the rule of section 0.7 applied in-sample at the standard capture, after the owner had chosen the blend and that capture) was picked on 46 of them (`docs/VOL_DIAL.md`, amendment A7 item 2; `results/voldial/round2a/tables/ranked_all.csv` holds 46 items in 21 categories).

Paired differences of the medians (arm minus reference, points; scene-clustered 95 % interval, then the category-clustered one):

| Capture | Part | T2(C1) minus R0, points [scenes] ([categories]) | C1 minus R0 | T2(C1) minus C1 | Items the cap changes |
|---|---|---|---|---|---|
| low-ring capture (T2), frozen configuration 1 | all development scenes | -1.8 [-5.0, 2.0] ([-5.5, 2.0]) | -1.8 [-5.0, 2.0] ([-5.5, 2.0]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 51 |
| low-ring capture (T2), frozen configuration 1 | the scenes of the volume-dial rows (in-sample for the blend's weights) | -2.4 [-5.7, 1.4] ([-6.1, 1.5]) | -2.4 [-5.7, 1.4] ([-6.1, 1.5]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 46 |
| low-ring capture (T2), frozen configuration 1 | the scenes that are not in the volume-dial rows (not used for the weights) | 0.5 [-10.8, 9.3] ([-10.8, 9.3]) | 0.5 [-10.8, 9.3] ([-10.8, 9.3]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 5 |
| standard capture (T0), the shipped chain | all development scenes | -8.9 [-12.2, -4.4] ([-12.5, -3.6]) | -8.9 [-12.2, -4.4] ([-12.5, -3.6]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 51 |
| standard capture (T0), the shipped chain | the scenes of the volume-dial rows (in-sample for the blend's weights) | -9.3 [-12.4, -4.0] ([-12.7, -3.7]) | -9.3 [-12.4, -4.0] ([-12.7, -3.7]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 46 |
| standard capture (T0), the shipped chain | the scenes that are not in the volume-dial rows (not used for the weights) | -8.7 [-18.9, 2.5] ([-18.9, 2.5]) | -8.7 [-18.9, 2.5] ([-18.9, 2.5]) | 0.0 [0.0, 0.0] ([0.0, 0.0]) | 0 of 5 |

Items the cap changes are counted over the scored items; extras: scenes holding a kept extra item that the cap changes: none (low-ring capture (T2), frozen configuration 1); scenes holding a kept extra item that the cap changes: none (standard capture (T0), the shipped chain). R0 at the low-ring capture on all scenes: median 12.61 %; the document `docs/MF3D_SINGLE.md` (line 242) prints 12.6 [8.1, 14.9] for FROZEN1 (categories as clusters); this sheet's category-clustered interval is [8.1, 14.9] (section 10).

**True masks, the ceiling for the masks** (the 46 scenes of the volume-dial rows, which are in-sample for the blend's weights; ground-truth masks and names, rung B, stock knob set; DEVELOPMENT; the other 5 development scenes have no true-mask rows in the files this sheet reads, see section 10). A scene holds one item, so the scene total is the item.

| Capture | Sensor model | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Items the cap changes |
|---|---|---|---|---|---|---|---|
| standard capture (T0) | iPhone LiDAR model | R0 (shipped gate) | 16.1 [10.9, 21.3] | [10.7, 22.7] | 19.2 | 28.3 % |  |
|  |  | C2 (plane closing) | 7.7 [4.3, 11.4] | [3.1, 12.1] | 11.5 | 58.7 % |  |
|  |  | C1 (blend) | 7.0 [4.9, 13.7] | [4.4, 14.8] | 12.3 | 58.7 % |  |
|  |  | T2(C1) (blend with thin-sheet cap) | 7.0 [4.9, 13.7] | [4.4, 14.8] | 12.3 | 58.7 % | 0 |
| standard capture (T0) | second sensor model | R0 (shipped gate) | 12.3 [10.5, 16.0] | [10.4, 16.1] | 18.0 | 30.4 % |  |
|  |  | C2 (plane closing) | 5.8 [4.1, 8.0] | [3.6, 8.5] | 9.4 | 69.6 % |  |
|  |  | C1 (blend) | 6.0 [4.5, 7.9] | [4.4, 9.9] | 10.5 | 69.6 % |  |
|  |  | T2(C1) (blend with thin-sheet cap) | 6.0 [4.5, 7.9] | [4.4, 9.9] | 10.5 | 69.6 % | 0 |
| low-ring capture (T2) | iPhone LiDAR model | R0 (shipped gate) | 9.4 [6.9, 15.6] | [6.8, 17.3] | 13.7 | 52.2 % |  |
|  |  | C2 (plane closing) | 7.7 [5.2, 11.6] | [4.8, 12.0] | 10.6 | 58.7 % |  |
|  |  | C1 (blend) | 7.4 [5.5, 10.4] | [5.2, 12.5] | 10.7 | 63.0 % |  |
|  |  | T2(C1) (blend with thin-sheet cap) | 7.4 [5.5, 10.4] | [5.2, 12.5] | 10.7 | 63.0 % | 0 |
| low-ring capture (T2) | second sensor model | R0 (shipped gate) | 13.2 [8.5, 20.6] | [7.4, 21.7] | 20.8 | 37.0 % |  |
|  |  | C2 (plane closing) | 6.8 [5.6, 9.8] | [5.9, 9.5] | 9.2 | 67.4 % |  |
|  |  | C1 (blend) | 9.7 [5.9, 12.0] | [5.7, 12.3] | 11.8 | 50.0 % |  |
|  |  | T2(C1) (blend with thin-sheet cap) | 9.7 [5.9, 12.0] | [5.7, 12.3] | 11.8 | 50.0 % | 0 |

| Expectation (amendment A1) | Statement | Values | Verdict |
|---|---|---|---|
| (g) | identity: with the true masks at the standard capture the sheet reproduces the committed scores of the volume-dial study on the 46 scenes (the score is the larger of the two sensor models' medians: shipped gate 16.1, plane closing 7.7, blend 7.0) | shipped gate (R0), larger of the two models' medians 16.09, plane closing (C2) 7.67, blend (C1) 6.97 | held: with the true masks at the standard capture on the 46 scenes the larger of the two sensor models' medians is 16.09 % for the shipped gate, 7.67 % for plane closing and 6.97 % for the blend; the committed scores (`results/voldial/round2a/tables/ranked_all.csv`, ground-truth masks, T0, 46 items in 21 categories) are 16.09, 7.67 and 6.97; largest difference 0.0e+00 points; rounded to one decimal 16.1, 7.7, 7.0 (the amendment says 16.1, 7.7, 7.0) |
| (h) | with the pipeline's masks the blend is within 2 points of its true-mask value at each capture, and at the low-ring capture it lies between 7 and 10 %, below the 12.6 % of frozen configuration 1 on the 51 scenes | C1 median at the low-ring capture, all 51 scenes, pipeline masks 10.79, R0 median at the low-ring capture, all 51 scenes 12.61 | FAILED. Second half (at the low-ring capture the blend lies between 7 and 10 % and below R0's 12.61 %): FAILED: the blend's median is 10.79 %, ABOVE the declared range of 7 to 10 %; it is below R0's 12.61 %, so the condition 'below R0' holds and the condition 'between 7 and 10 %' fails. First half (within 2 points of its true-mask value at each capture): not decidable as declared: the amendment does not say which true-mask value is meant; of the three readings the sheet shows, it holds under one and fails at the low-ring capture under two. The three readings the sheet shows, as the blend's median with the pipeline's masks minus its true-mask value (standard capture / low-ring capture): (1) like-for-like (the iPhone model's true-mask median on the same 46 scenes): +0.53 / +2.97 points, more than 2 points off at the low-ring capture; (2) the study's own score (the larger of the two sensor models' true-mask medians), pipeline masks on the same 46 scenes: +0.53 / +0.64 points, within 2 points at both captures; (3) the pipeline's median on all 51 scenes against the iPhone true-mask median on 46: +0.87 / +3.44 points, more than 2 points off at the low-ring capture. Medians, standard capture / low-ring capture: pipeline masks on the 46 scenes 7.50 / 10.32 % (on all 51: 7.84 / 10.79 %); true masks, iPhone model 6.97 / 7.35 %, larger of the two models 6.97 / 9.68 %. |
| (i) | the cap changes no item, or at most 2 | items changed, low-ring capture, pipeline masks 0, items changed, standard capture, pipeline masks 0, items changed, true masks, largest of the four cells 0 | held for the pipeline's masks (the cap changes 0 of 51 scored items at the low-ring capture and 0 of 51 at the standard capture); with the true masks it changes 0 (T0 ip), 0 (T0 v3b), 0 (T2 ip), 0 (T2 v3b) of 46 items |

Identity checks of population 4 (the generator stops if one fails):

| Check | What is compared | Result |
|---|---|---|
| s.items_frozen1 | R0 per item of FROZEN1 equals the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv): same 51 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| s.roles_frozen1 | the join of FROZEN1's chain rows to the published rows has as many scored and extra items as the identity tool's role column (results/mf3d/tv/identity_items_single_frozen1.csv), every chain row is a scored or an extra item, and no item is of a held-out family | passed |
| s.items_base | R0 per item of BASE equals the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv): same 51 items, same found flags, strict error equal to 1e-09, volumes of found items equal (relative 1e-9) | passed |
| s.roles_base | the join of BASE's chain rows to the published rows has as many scored and extra items as the identity tool's role column (results/mf3d/tv/identity_items_single_base.csv), every chain row is a scored or an extra item, and no item is of a held-out family | passed |
| s.declared_counts | the two captures hold the same scored items; the scenes are the 51 development scenes in 22 categories, and the scenes of the volume-dial rows among them are 46 in 21 categories (amendment A1) | passed |
| s.r0_median_as_documented | R0 at the low-ring capture on the 51 development scenes has the median error that docs/MF3D_SINGLE.md prints for FROZEN1 (rounded to one decimal) | passed |
| s.r0_interval_as_documented | R0's category-clustered interval at the low-ring capture on the 51 development scenes is the one that docs/MF3D_SINGLE.md prints for FROZEN1 (both ends, one decimal): the same draws (B = 10 000, seed 0, the first scorer's boot1), the same 51 scenes and the same 22 category labels (those of results/mf3d/arms/cat/rows_items.csv) | passed |
| s.true_rows | each of the four true-mask cells (T0 and T2, both sensor models) holds the 46 scenes of the volume-dial rows in 21 categories, one scored item per scene, with the food categories of the pipeline-mask rows; the other 5 development scenes have no true-mask rows in these files (rounds 1 to 2b) | passed |
| s.true_round1 | round 1 of the volume-dial study (results/voldial/round1/r1_items.csv) holds the same true-mask cells with the same three volumes, truth, height and footprint as round 2b (stock knob set): a second derivation of the inputs | passed |
| s.true_arms | R0, C2 and C1 of the four cells equal the study's own estimators computed from the raw columns (stock volume; plane closing, the stock volume where it is missing; `eval.voldial_r2b.log_blend` of plane closing and the carve with weight 0.75 and floor 1 mL) | passed |
| s.true_cap_footprint | the rows hold no footprint column of the first scorer's kind, so the footprint enters the cap through a budget column (the surviving footprint); with each of the other two budget columns (true, candidate) T2(C1) and the items the cap changes are identical in all four cells | passed |
<!-- end: bench_pop4 -->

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

## 7. Calories (quoted from stage 5 and from the S18 rehearsal)

Stage 5 (`docs/FULL_PLATES_KCAL.md`) prices the volumes of every arm into calories per plate with two price paths: K, the chain's own prices (the item's name decides the price), and E, exact calories per mL of the true food. This section quotes stage 5's headline next to R0 and C1 for T2(C1): nothing is recomputed here, and the source's own labels stand (for instance 'sixth use of these rows' where the held-out families enter). The unit is the median per-plate calorie error in percent with a 95 % interval (scenes as clusters); the second table of each pair is the difference to R0 in points (arm minus R0, paired). Label: DEVELOPMENT, descriptive; simulated scans only; no calorie number of this sheet is a confirmatory number. After the stage 5 tables the sheet quotes the calorie tables of the rehearsal of the parallel session's calorie lines on the volumes of R0 and T2(C1) (`docs/S18_REHEARSAL.md`, section 4); they have a block of their own below, with their own sources.

<!-- block: bench_kcal -->
Sources: `docs/FULL_PLATES_KCAL.md` (commit 6f9c9cb3).

Quoted unchanged from `docs/FULL_PLATES_KCAL.md`, section 5 (heading "5. Headline and the expectations of 0.8"), lines 901 to 928 (only the heading lines, the table headers and the row of the validation plates of order step 1) with the source's own labels:

> **order step 1, path K (the chain's prices)**
> | cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|---|
> | validation plates (iphone_v2) | 55 | 26.3 [22.7, 32.4] | 28.6 [23.4, 37.3] | 28.1 [22.0, 33.8] | 29.3 [20.6, 33.5] | 29.3 [20.6, 33.5] | 28.1 [22.0, 33.8] |
> | cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|
> | validation plates (iphone_v2) | 55 | 2.3 [-3.8, 9.1] | 1.8 [-3.9, 6.7] | 3.0 [-4.5, 5.7] | 3.0 [-4.5, 5.7] | 1.8 [-3.9, 6.7] |
> **order step 1, path E (exact calories per mL)**
> | cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|---|
> | validation plates (iphone_v2) | 55 | 7.5 [4.7, 9.3] | 9.5 [6.5, 12.0] | 8.3 [5.1, 9.3] | 4.7 [3.8, 6.5] | 4.7 [3.8, 6.5] | 8.3 [5.1, 9.3] |
> | cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|
> | validation plates (iphone_v2) | 55 | 2.0 [0.1, 5.4] | 0.8 [-2.6, 4.2] | -2.9 [-4.8, 1.1] | -2.9 [-4.8, 1.1] | 0.8 [-2.6, 4.2] |

Quoted unchanged from `docs/FULL_PLATES_KCAL.md`, lines 929 to 951 (order step 2: all plates of the first sealed set; the held-out families enter; the source labels it 'sixth use of these rows'):

> **order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path K (the chain's prices)**
>
> | cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|---|
> | first sealed set, iphone_v2 | 98 | 23.3 [20.6, 28.5] | 23.4 [20.7, 28.9] | 23.5 [19.7, 26.6] | 23.0 [18.5, 27.1] | 23.2 [18.5, 26.1] | 23.0 [19.8, 27.9] |
> | first sealed set, lidar_v3b nominal | 98 | 20.3 [16.6, 24.6] | 22.0 [17.5, 30.4] | 20.5 [15.3, 24.6] | 19.1 [15.2, 26.1] | 19.1 [15.2, 24.7] | 20.3 [15.3, 23.9] |
>
> | cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|
> | first sealed set, iphone_v2 | 98 | 0.1 [-3.0, 3.9] | 0.1 [-4.7, 3.0] | -0.3 [-4.5, 2.2] | -0.2 [-4.7, 2.5] | -0.3 [-5.0, 3.1] |
> | first sealed set, lidar_v3b nominal | 98 | 1.7 [-0.1, 7.4] | 0.3 [-3.3, 3.6] | -1.2 [-3.4, 3.6] | -1.2 [-3.5, 3.1] | 0.0 [-3.8, 3.2] |
>
> **order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path E (exact calories per mL)**
>
> | cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|---|
> | first sealed set, iphone_v2 | 98 | 14.6 [9.7, 17.6] | 16.2 [13.7, 19.9] | 7.5 [5.8, 9.9] | 7.9 [6.7, 10.1] | 7.0 [5.8, 8.2] | 6.8 [5.4, 8.7] |
> | first sealed set, lidar_v3b nominal | 98 | 11.4 [9.6, 15.0] | 16.7 [12.5, 23.6] | 8.7 [6.3, 10.5] | 9.0 [7.3, 10.9] | 8.3 [6.2, 9.7] | 6.9 [4.8, 8.8] |
>
> | cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
> |---|---|---|---|---|---|---|
> | first sealed set, iphone_v2 | 98 | 1.6 [0.0, 6.3] | -7.1 [-9.7, -2.3] | -6.7 [-8.5, -2.1] | -7.6 [-10.2, -3.0] | -7.9 [-10.6, -3.1] |
> | first sealed set, lidar_v3b nominal | 98 | 5.2 [1.0, 10.2] | -2.8 [-6.4, -1.2] | -2.4 [-5.4, -0.7] | -3.2 [-6.7, -1.6] | -4.6 [-8.4, -2.3] |
<!-- end: bench_kcal -->

<!-- block: bench_s18_kcal -->
Sources: `docs/S18_REHEARSAL.md` (commit 83011bce), `results/s18/all/main/readout_plates.csv` (commit ab6eaf08), `results/s18/all/v3b_nom/readout_plates.csv` (commit ab6eaf08), `results/s18/fit/main/readout_plates.csv` (commit ab6eaf08), `results/s18/fit/v3b_nom/readout_plates.csv` (commit ab6eaf08), `results/s18/fit/val/readout_plates.csv` (commit ab6eaf08), `results/fullplates/kcal/readout5.json` (commit dab98272), `results/fullplates/kcal/readout5_all.json` (commit 2bae3346).

Quoted from `docs/S18_REHEARSAL.md`, section 4 (heading "4. The table for the benchmark sheet", lines 1274 to 1377): the calorie lines of the parallel session (`v2` and `loo`), priced on the volume of R0 (the shipped gate) and of T2(C1) (this sheet's best arm), against the chain's own calories, path K (the chain's prices) and path E (exact calories per mL). Nothing is computed here: every number is written by the generator from the csv files and the stage 5 read-outs named above, rounded to one decimal as the rehearsal rounds it, and the generator stops unless every row of every table and every line of paired differences equals the rehearsal's own line character for character (identity check, passed: 5 tables of 7 rows; the count of intervals that exclude 0 equals the one the csv gives). The rehearsal says that the first table, 4.1, is the one to copy; the sheet quotes all 5 tables of the section so that nothing is selected here: the three roots (validation plates; first sealed set under the iPhone model; first sealed set under the second sensor model), on all plates (step 2: tables 4.1, 4.2, in which the held-out families enter) and on the plates outside the held-out families or the validation plates (step 1: tables 4.3, 4.4, 4.5). The rehearsal's own description of its tables:

> Per-plate calorie error on the calorie population, for the chain's own calories, path K with T2(C1), the `v2` line on R0's volume and on T2(C1)'s volume, the `loo` line on T2(C1)'s volume, and path E quoted from stage 5. Rows (a) to (e) are the S18 read-outs (`readout_plates.csv`); row (f) is quoted from stage 5's committed read-out (`results/fullplates/kcal/readout5_all.json` for step 2, `results/fullplates/kcal/readout5.json` for step 1). The first table is the one to copy. On the first sealed set's rows row (a) is the published first-scorer number and path K the stage-5 number.

**4.1 first sealed set, iPhone model, all plates (step 2)**

> | calories per plate | median absolute error % [95 % interval] | plates |
> |---|---|---|
> | (a) the chain's own calories | 23.3 [20.7, 28.6] | 98 |
> | (b) path K with T2(C1) | 23.2 [18.5, 26.7] | 98 |
> | (c) `v2` line on R0's volume | 23.1 [20.7, 28.9] | 98 |
> | (d) `v2` line on T2(C1)'s volume | 23.8 [19.4, 27.8] | 98 |
> | (e) `loo` line on T2(C1)'s volume | 22.7 [18.9, 26.3] | 98 |
> | (f) path E (exact calories per mL), quoted from stage 5 | 7.0 [5.8, 8.2] | 98 |
> | (extra) `loo` line on R0's volume | 22.9 [17.9, 28.2] | 98 |
>
> Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.3 [-3.0, +2.8], p = 0.875; v2 T2C1: +0.7 [-1.7, +3.4], p = 0.575; loo R0: -0.5 [-4.4, +2.9], p = 0.673; loo T2C1: -0.5 [-2.9, +2.8], p = 0.962. Intervals that exclude 0: 0 of 4.

**4.2 first sealed set, second sensor model, all plates (step 2)**

> | calories per plate | median absolute error % [95 % interval] | plates |
> |---|---|---|
> | (a) the chain's own calories | 20.3 [16.6, 24.6] | 98 |
> | (b) path K with T2(C1) | 19.1 [15.2, 24.7] | 98 |
> | (c) `v2` line on R0's volume | 19.4 [16.3, 23.3] | 98 |
> | (d) `v2` line on T2(C1)'s volume | 19.0 [16.0, 23.4] | 98 |
> | (e) `loo` line on T2(C1)'s volume | 18.9 [15.1, 24.0] | 98 |
> | (f) path E (exact calories per mL), quoted from stage 5 | 8.3 [6.2, 9.7] | 98 |
> | (extra) `loo` line on R0's volume | 18.3 [15.7, 22.3] | 98 |
>
> Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.8 [-4.3, +2.6], p = 0.696; v2 T2C1: -0.1 [-3.9, +2.4], p = 0.734; loo R0: -2.0 [-5.2, +1.6], p = 0.354; loo T2C1: -0.2 [-4.0, +2.9], p = 0.715. Intervals that exclude 0: 0 of 4.

**4.3 first sealed set, iPhone model, plates outside the held-out families (step 1)**

> | calories per plate | median absolute error % [95 % interval] | plates |
> |---|---|---|
> | (a) the chain's own calories | 23.8 [20.7, 32.9] | 27 |
> | (b) path K with T2(C1) | 25.7 [18.4, 28.1] | 27 |
> | (c) `v2` line on R0's volume | 23.2 [20.9, 33.8] | 27 |
> | (d) `v2` line on T2(C1)'s volume | 25.2 [15.6, 36.4] | 27 |
> | (e) `loo` line on T2(C1)'s volume | 24.2 [16.3, 32.2] | 27 |
> | (f) path E (exact calories per mL), quoted from stage 5 | 7.1 [4.6, 11.8] | 27 |
> | (extra) `loo` line on R0's volume | 22.3 [11.7, 28.4] | 27 |
>
> Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.6 [-5.9, +4.7], p = 0.971; v2 T2C1: -0.5 [-8.1, +8.3], p = 0.839; loo R0: -1.5 [-11.2, +0.1], p = 0.177; loo T2C1: -1.5 [-7.4, +4.9], p = 0.861. Intervals that exclude 0: 0 of 4.

**4.4 first sealed set, second sensor model, plates outside the held-out families (step 1)**

> | calories per plate | median absolute error % [95 % interval] | plates |
> |---|---|---|
> | (a) the chain's own calories | 21.8 [12.0, 32.2] | 27 |
> | (b) path K with T2(C1) | 20.5 [14.0, 36.6] | 27 |
> | (c) `v2` line on R0's volume | 20.4 [12.4, 23.9] | 27 |
> | (d) `v2` line on T2(C1)'s volume | 19.3 [14.2, 24.7] | 27 |
> | (e) `loo` line on T2(C1)'s volume | 18.8 [14.0, 30.2] | 27 |
> | (f) path E (exact calories per mL), quoted from stage 5 | 13.0 [8.2, 21.0] | 27 |
> | (extra) `loo` line on R0's volume | 17.0 [12.4, 21.8] | 27 |
>
> Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -1.4 [-9.6, +6.4], p = 0.487; v2 T2C1: -1.2 [-11.9, +4.0], p = 0.705; loo R0: -4.8 [-10.9, +4.4], p = 0.179; loo T2C1: -1.8 [-10.2, +3.8], p = 0.552. Intervals that exclude 0: 0 of 4.

**4.5 validation plates (step 1)**

> | calories per plate | median absolute error % [95 % interval] | plates |
> |---|---|---|
> | (a) the chain's own calories | 26.3 [22.7, 32.4] | 55 |
> | (b) path K with T2(C1) | 29.3 [20.6, 33.5] | 55 |
> | (c) `v2` line on R0's volume | 25.2 [21.6, 34.4] | 55 |
> | (d) `v2` line on T2(C1)'s volume | 26.6 [21.0, 32.5] | 55 |
> | (e) `loo` line on T2(C1)'s volume | 26.6 [21.0, 32.5] | 55 |
> | (f) path E (exact calories per mL), quoted from stage 5 | 4.7 [3.8, 6.5] | 55 |
> | (extra) `loo` line on R0's volume | 25.8 [21.3, 34.8] | 55 |
>
> Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -1.1 [-5.9, +2.5], p = 0.636; v2 T2C1: -2.7 [-6.7, +1.6], p = 0.352; loo R0: -0.5 [-5.5, +2.7], p = 0.649; loo T2C1: -2.7 [-6.7, +1.6], p = 0.371. Intervals that exclude 0: 0 of 4.

The cautions that stand next to the tables in the rehearsal (quoted unchanged; the first stands above table 4.5; the second stands above tables 4.1, 4.2, 4.3, 4.4):

> Caution: on the validation plates the `v2` line is in-sample at object level (its rows were built from objects that include the development objects); `loo` is the line to read here.
>
> Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

Plain fact: none of the 20 paired plate-level differences that the rehearsal computes in these 5 tables (a calorie line minus the chain's own calories on R0's volume, or minus path K on T2(C1)'s volume) has an interval that excludes 0 (the rehearsal's own count under each table reads 'Intervals that exclude 0: 0 of 4'), and the rehearsal computes no paired difference against path E, whose error with exact calories per mL (path E, which is no pipeline) on the same plates is the value in row (f) of each table.
<!-- end: bench_s18_kcal -->

## 8. Single foods and the two weighed real scans (quoted)

The held-out single-food objects were scored once, with the blend frozen beforehand; that scoring is quoted from `docs/VOL_DIAL.md` with its label, and no file of it is opened by this sheet. The two weighed real scans (kiwi and sweet potato in two scans; truth = weighed mass over handbook density) are quoted from `docs/FULL_PLATES.md`. The arms there are R0 (the shipped gate), C2 (plane closing) and C1 (the blend). **T2(C1) has no rows on the held-out single foods and none on the real scans:** the thin-sheet cap was computed on simulated plates and on the single-food development scenes only (population 4, section 2.4).

<!-- block: bench_single_quote -->
Sources: `docs/VOL_DIAL.md` (commit 18e56698), `docs/FULL_PLATES.md` (commit e6ea0968).

**The held-out single-food objects** (the TEST scoring of the frozen arms, one event; quoted unchanged from `docs/VOL_DIAL.md`, lines 307, 750 and 754, under the headings "5.1 What was scored, and the gates" and "5.8 What the result does and does not show"; the numbers concern the blend C1 and the shipped gate R0, not T2(C1); nothing of this scoring is recomputed or opened here):

> **What was scored.** The 28 TEST scenes of `results/voldial/easy_split_v2.tsv`: one item each, 28 objects in the 11 TEST categories (among them the three re-drawn scenes s998010, s998019 and s998023). The 11 categories were not used for any choice of this track (section 0.2, A7 items 6 and 9); what "held-out" means here, and its limits, are in section 5.8. The arms, populations, endpoints, comparisons and statements are those of `results/voldial/frozen.json` (commit `9885bb87`, amendment A7), and nothing else. The one scoring run (`python3 -m tools.voldial_test_run score --split TEST`, B = 10 000, seed 20261206, categories as clusters) ran from 08:53:09 to 08:53:12 CST on 2026-12-05 (the time is in the message of commit `77e7ce37`) on the collected rows of the two TEST batches. It finished on its first run without a crash, so the scorer was not run again on the TEST rows and no definition, option, population or seed was changed after a TEST row was read (for the window between the scorer's last commit and the collection of the rows that rests on the session's log and not on git: see "Order of events" below). It printed 24 contexts and 0 empty contexts. In none of the 24 contexts was an item dropped for a missing F7 volume or a volume imputed with the stock volume (`contexts.json`: `n_dropped_missing_f7` 0, `counts` empty). The scorer's files are `arms.csv`, `comparisons.csv`, `statements.json`, `contexts.json`, `per_item.csv`, `meta.json` and `report.md` (the scorer's own rendering of the same tables), committed in `77e7ce37` as the scorer wrote them.
>
> 1. *Size of the error.* At T0 with GT masks the score of C1 is 10.2 [6.7, 20.3] over all 28 items in 11 categories and 7.5 [6.7, 17.9] for 20 mL and above (24 items in 10 categories) (`arms.csv`); with the chain's masks 9.3 [7.1, 19.6] and 8.0 [7.0, 18.9]. The shipped gate R0 scores 17.1 [8.9, 30.1] and 16.6 [7.4, 25.8] with GT masks, 16.0 [8.3, 30.9] and 15.6 [7.9, 27.7] with the chain's masks (`arms.csv`).
>
> 3. *Difference to the shipped gate* (statement (b), `comparisons.csv`): with GT masks the interval of C1 - R0 includes 0, for all items (28 items in 11 categories: -6.8 [-10.3, +0.1]) and for 20 mL and above (24 items in 10 categories: -9.1 [-10.3, +1.0]), so statement (b) is not made on TEST with GT masks (the scorer prints "does not hold"); the upper end for all items is +0.066. With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1]) and includes 0 for 20 mL and above (-7.6 [-10.2, +1.1]). These are the intervals as the scorer printed them and as A7 fixed the statements, and the registered verdicts stand. The two all-items rows of C1 - R0 (rung B, T0) are one borderline case, not a contrast between the mask sources: the exact bootstrap probability that the score difference is at or above 0 is 0.02513 with GT masks and 0.02501 with the chain's masks, against the tail of 0.025 that a 95 % interval leaves on each side (`results/voldial/test/indep/exact_comparisons.csv`), and a fresh run of 10 000 draws with another seed excludes 0 in about half of the seeds with both mask sources (98 of 200 further seeds with GT masks and 109 of 200 with the chain's masks; 6 of 20 and 7 of 20 in the first 20 seeds); the 20 mL and above rows are not borderline (their intervals include 0 in all 20 and all 200 seeds). *Plain reading:* on the held-out foods the owner's blend C1 scores about 7 points below the shipped gate R0 over all items (-6.8 with GT masks and -6.7 with the chain's masks, in percentage points of APE), which is at the edge of the 95 % threshold with both mask sources; the registered statement (b) is not established.

**The two weighed real scans** (quoted unchanged from `docs/FULL_PLATES.md`, lines 1800 and 1815 to 1821, only the columns cell, R0, C2 and C1 of the source's table):

> **Transfer check on the four real item-scan cells (7.7, 7.10 item 5): kiwi and sweet potato in two scans, truth = weighed mass over handbook density**
>
> APE in percent of every arm on the four cells (numbers fitted on all FIT rows next to R0)
>
> | cell | R0 | C2 | C1 |
> |---|---|---|---|
> | 20261017_212836 kiwi | 9.2 | 5.3 | 6.3 |
> | 20261017_212836 sweet potato | 2.4 | 1.7 | 0.7 |
> | 20261017_213105 kiwi | 0.5 | 11.3 | 8.7 |
> | 20261017_213105 sweet potato | 1.3 | 12.2 | 9.6 |

The source's limit of every report of C1 (`docs/FULL_PLATES.md`, line 1104):

> Limit of every report of C1: the only weighed real foods do not support the blend over the shipped gate.
<!-- end: bench_single_quote -->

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

**Readings, written without softening.** (a), (b), (c) and (f) held. (d) **failed**: the plate-total error of T2(C1) on the first sealed set under the iPhone model lies below the declared range, so the plate total improved more than the planner expected; as the expectation was written, it is not met. (e) is **not decidable as declared**: the declaration does not say which mean. With the mean of stages 2 and 4 (uncapped; the planner derived the expectation from those tables) the fall from R0 to T2(C1) meets "at least 8 points"; with the first scorer's mean, capped at 100, it does not; the table prints both falls and the sheet chooses neither. Expectations (g) to (i) of amendment A1 are judged in section 2.4: (g) held (the true-mask rows reproduce the committed scores of the volume-dial study exactly); (h) **failed** as a whole: its second half **failed**, because the blend's median with the pipeline's masks at the low-ring capture lies above the declared upper limit (it does lie below the median of frozen configuration 1, which is the other condition of that half); its first half is not decidable as declared: the amendment does not say which true-mask value is meant; of the three readings the sheet shows, it holds under one and fails at the low-ring capture under two (the row of section 2.4 prints the three readings with their numbers); (i) held.

## 10. Limits and label

**Label.** Every number of this sheet is development evidence, descriptive: it is computed on plates and scenes that were looked at before, nothing in it is fitted, selected or decided, and the confirmatory test of this arm (the second sealed test) has not run. All scans are simulated except the two weighed real scans of section 8, which are quoted and not computed here; for them the source's own limit stands: the only weighed real foods do not support the blend over the shipped gate (`docs/FULL_PLATES.md`).

**What the numbers do not say.** The thin-sheet cap acts almost only on one food (see the opening lines); a sentence of the thesis that says "the best configuration reaches X" has to name that, and has to name the blend as the source of the gain over the shipped volume. The first sealed set's numbers include the held-out families (section 2.1 gives the two parts separately), and the set has been used before for the design of other arms (the use count follows). Population 4 is in-sample for the blend's weights on most of its scenes (section 2.4), and the few scenes outside the volume-dial rows give wide intervals.

**Use of the first sealed set's rows, counted from the documents.** The set was scored on 2026-12-04 and has been development data since (`docs/S18_REHEARSAL.md`). The documents label later uses of its rows: stage 2 scored the held-out families once and calls it the "fourth use of these rows" (`docs/FULL_PLATES_CHAIN.md`); the held-out step of stage 4 the "fifth use of these rows" (`docs/FULL_PLATES_THIN.md`); the second order step of stage 5 the "sixth use of these rows" (`docs/FULL_PLATES_KCAL.md`); and the rehearsal of the second sealed test calls itself one more use (`docs/S18_REHEARSAL.md`). This sheet reads the rows of the whole first sealed set once more, the held-out families' rows included (sections 2 to 4): counted from the documents it is a use after the sixth. The first three uses are not labelled with that phrase in the documents searched.

**The rule conflict.** The shared rules for this work say that nothing new is computed on the rows of the held-out families; the planner's declaration of this sheet asks for the arm on them, as a read-out of the held-out step. The declaration governs here because nothing is fitted, selected or decided (the planner's decision of 2026-12-07), and the held-out part is printed separately in section 2.1.

**What could not be computed, and why.** (1) Population 4 under the second sensor model: no chain run exists under it, so the sheet says "no rows". (2) Population 4 with the true masks for the five development scenes that are not among the scenes of the volume-dial rows: the development files of rounds 1 to 2b do not hold their true-mask rows (the volume-dial study scored them after its freeze, in files of the held-out scoring's folder, which this sheet does not open: `docs/VOL_DIAL.md` section 5.6 names them), so the sheet says "no rows" for them (the other scenes are computed, section 2.4); the planner decided that these five scenes' rows are not read and that the sheet keeps "no rows" for them. (3) The chain's masks on the repeat captures under the second sensor model: no rows exist. (4) T2(C1) on the held-out single foods and on the real scans: no rows, and no file of the held-out scoring is opened. (5) The calories of T2(C1) are quoted from stage 5, not recomputed.

**The two intervals of R0 at the low-ring capture (population 4).**

<!-- block: bench_interval_note -->
R0 at the low-ring capture on the 51 development scenes is printed with two intervals in section 2.4: 12.6 [8.4, 14.6] with scenes as clusters (51 clusters) and 12.6 [8.1, 14.9] with food categories as clusters (22 clusters). `docs/MF3D_SINGLE.md` (line 242) prints 12.6 [8.1, 14.9] for FROZEN1, categories as clusters. **The two category-clustered intervals are the same, so there is no difference to explain** (identity check `s.r0_interval_as_documented`: the same draws, B = 10 000 and seed 0 of the first scorer's `boot1`, which the single-food study ran on rows relabelled by category with `eval.mfa_cat relabel`; the same 51 scenes; the same 22 category labels (those of `results/mf3d/arms/cat/rows_items.csv` equal the sheet's for every row); the same error values (identity check `s.items_frozen1`)). The pair [8.1, 14.6] (the lower end of the category-clustered interval with the upper end of the scene-clustered one) is not an interval of either document: it comes from reading the two columns of one row together. The two columns differ because the clusters differ ([8.4, 14.6] with 51 scene clusters, [8.1, 14.9] with 22 category clusters). Neither number was changed.
<!-- end: bench_interval_note -->

**How this sheet was checked.** The identity checks of section 1 stop the generator; the tests and the deliberate defects are in section 1.3; sections 2.4, 5 and 6 have identity checks of their own against committed files; sections 7 and 8 are copied by script with the source lines printed. The kit's number check was run on this document (`python3 -m tools.writeup_numcheck --doc docs/BENCH_BEST_ARM.md`; the record is `results/bench_best_arm/numcheck.json`): it ends with exit status 0: no number is without a source and none is unanchored. The three means of the opening paragraph (copies of `results/bench_best_arm/headline.csv` at one decimal) are anchored by `results/bench_best_arm/prose_numbers.csv`, which `pipeline/tools/bench_best_arm_s.py` writes from that file, and a test compares them with it. The numbers of the planner's verbatim text (sections 0 and 0.A1) are not edited.
