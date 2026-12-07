# Benchmark sheet of the best volume arm, T2(C1), next to the shipped configuration

Status: declaration only; numbers follow.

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
