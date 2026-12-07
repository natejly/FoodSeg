# Full plates: the scan's noise estimate and the two volume estimators (exploratory read-out)

Status: exploratory, post hoc, not pre-registered. Nothing in this document is a fit, a selection or a claim. It describes rows that stages 1 and 3 of `docs/FULL_PLATES.md` already scored.

## 0. Planner's note (2026-12-06 22:04 CST; written after the planner had looked at these rows with bins chosen by hand, see 0.5)

### 0.1 Why

Stage 3 ended with "no layer arm". Its tables leave three questions open, and the answers change what the thesis may say about the limits of the volume stage. (1) What are the small items that every arm over-estimates? (2) The forced carve keeps a layer; does that layer follow the scan's own noise estimate, which sets the carve margin? (3) The two weighed real scans rank the estimators differently from the simulation; is that a difference between the estimators, or something that moves both?

### 0.2 Rows

* Simulated: `results/fullplates/stage3/rows_slim3.csv.gz`, the rows outside the HOLD families only: the FIT rows (first sealed set outside HOLD, and the train development set) and the validation plates. **No HOLD row is read**, and the older development plates are left out. True masks, as stages 1 and 3.
* Real: the four real item-scan cells of stage 3 (`results/fullplates/stage3/real_cells3.csv`: kiwi and sweet potato in two scans), and the same two scans under the chain's own masks in both orders (`results/realsession/a3_tv_rehearsal/three_volumes.csv`, eight rows).

### 0.3 Quantities

sigma = the scan's noise estimate in mm (`dual_sigma_mm`, one value per plate and cell; the carve margin is max(1 mm, sigma)); h = the item's median height in mm (`height_med_mm`); r = sigma / max(h, 1 mm). Per item, with A the footprint in cm^2: d_c = 10 (Vc - Vt) / A and d_p = 10 (Vp - Vt) / A in mm (as stage 1), and **Delta = 10 (Vc - Vp) / A**, which needs no truth. Arms as stage 1: R0, CV, C2, C1.

### 0.4 Tables (bins fixed here; every table gives the number of items and of plates per line)

* **T1, who the small items are.** T2 FIT rows, bands below 10 mL and 10 to 20 mL, per sensor model and family unit: items, medians of Vt, A, h, the median APE of the four arms, the signed median of C2, d_c and d_p. Ordered by the number of items.
* **T2, by sigma.** Bins [0, 3), [3, 4.5), [4.5, 6), [6, 8), [8, 10), [10, 12), [12, inf) mm (12 mm is the gate's limit). Sets: FIT T2 `iphone_v2`, FIT T2 `lidar_v3b`, FIT T0 `iphone_v2`, FIT T0 `lidar_v3b` (train set only), validation T2, validation repeats. Per bin: share of plates on the plane path, median APE of the four arms, signed medians of CV and C2, medians of d_c, d_p, Delta, and of Vt. Before it: per cell, the quantiles 5, 25, 50, 75, 95 of sigma over plates, the share of plates at or below 4.5 mm and above 12 mm.
* **T3, by r.** Bins [0, 0.1), [0.1, 0.15), [0.15, 0.2), [0.2, 0.25), [0.25, 0.3), [0.3, 0.4), [0.4, 0.5), [0.5, 0.7), [0.7, 1), [1, inf). Same sets and columns, plus the medians of sigma and h per bin and the difference CV - C2 of the median APEs.
* **T3b, bins not chosen by the planner:** T2 and T3 again with the deciles of sigma and of r of each set as bins.
* **T4, headroom (in sample by construction).** For FIT T2 under each sensor model and for validation T2: the median APE over all items when every item takes, inside its sigma bin of T2, the arm of {CV, C2, C1} with the lowest median APE of that bin; the same with the r bins of T3 and with the deciles; next to the medians of the fixed arms. This is an upper bound of what any rule on sigma or r could gain over a fixed arm; it is not an estimator.
* **T5, slope.** Per set of T2: the slope of d_c on sigma over the items with sigma below 12 mm (Theil-Sen over items), with a scene-clustered 95 % interval (B = 2000, seed 20261207); the same for d_p and for Delta.
* **T6, the real scans.** Per real cell: sigma, h, A, Delta, and with the truth d_c and d_p. Next to each: the simulated median and quartiles of Delta, d_c and d_p over the items of 60 mL and above under `iphone_v2` (FIT and validation rows, every capture) whose sigma lies within 0.3 mm of the real scan's sigma. For the eight chain-mask rows: sigma, Delta and the three errors as the file gives them. One more line per real scan: the mean over its two items of d_c minus the simulated median of d_c, and the same for d_p (how far the scan as a whole sits above or below the simulation, in mm).

### 0.5 What the planner had seen before writing this note

On 2026-12-06 between 21:46 and 22:05 CST, with bins chosen by hand and small scripts that are not kept: the family table of T1 (75 of the 88 FIT items below 10 mL are tortilla chips; all arms 150 to 190 % there); T2 and T3 for FIT T2 under both sensor models, FIT T0 under `iphone_v2` and validation T2 (the carve's d_c grows from about 1 mm at sigma below 3 mm to about 4 mm at 8 mm and above, d_p stays flat; under `iphone_v2` at T2 the carve has the lower error only for r below about 0.15 to 0.25); a rough version of T4 (at most about half a point); the real-scan lines of T6 from the stage-3 tables and the rehearsal file (Delta about 1.3 mm at sigma 2.3 and about 3.5 mm at sigma 4.5, against about 1.7 and 2.8 simulated). The bins of 0.4 are the hand-chosen ones, which is why T3b exists. The planner also saw, in a different check, the shipped gate's error by size band on the HOLD items; no HOLD row enters this document.

### 0.6 Who writes what

The worker builds the tables with a committed tool and tests, pastes them as generated blocks, and adds one plain sentence per table that says what it shows. The planner's reading is added afterwards as its own dated section. No arm, rule or parameter is proposed by the worker.

## 1. Readings fixed before the tables

Written and committed by the worker in the commit that adds the tool (`pipeline/tools/fullplates_noise.py`) and its tests (`pipeline/tests/test_fullplates_noise.py`), before the tool was run on the real rows and before any table existed. They settle what the note leaves open. The planner may veto any of them.

<!-- blockN: readings -->
**Readings fixed before any table was produced** (the worker's; the planner may veto them; this block is generated from the constants of `pipeline/tools/fullplates_noise.py`, so the text and the code cannot differ)

1. **Rows.** The rows file `results/fullplates/stage3/rows_slim3.csv.gz` is read once. At load, before anything is computed or checked, every row whose `hold` is not 0 and every row of a set other than A, B and C (so the older development plates, set D) is dropped, and no value of a dropped row is used again; a test changes every value of such rows (but the two columns the rule reads) and compares every table and block byte for byte; only the sha256 of the input file itself differs. Of the rows that remain, the usable ones of stages 1 and 3 are used (scored, one ground-truth owner, finite stock volume, true volume above 1 mL). The tool stops unless every input of the tables is finite, footprint and sigma are positive, the gate path is 0 or 1, the key is unique, sigma and the gate path are constant inside a plate, no scene lies in the second sealed set, and no remaining row belongs to a HOLD family of `results/frozen2/hold_families.txt` (family names only are read from that file).
2. **Arms, errors, units.** R0 = `dual_v_stock`, CV = `dual_v_carve`, C2 = `dual_v_plane`, all unfloored; C1 = `eval.voldial_r2a.log_blend(Vp, Vc, 0.75)`, that is exp(0.75 ln F(Vp) + 0.25 ln F(Vc)) with F(v) = max(v, 1 mL). APE = 100 |V / Vt - 1| and signed error = 100 (V / Vt - 1), per item, in percent. The tool checks that `dual_v_stock` equals the stock volume `geom_vol_ml` that stages 1 and 3 scored as R0, on every row it uses. d_c = 10 (Vc - Vt) / A, d_p = 10 (Vp - Vt) / A, Delta = 10 (Vc - Vp) / A, in mm for volumes in mL and A = `f_footprint_cm2` in cm^2, so Delta = d_c - d_p for every item. r = sigma / max(h, 1 mm) with h = `height_med_mm`. Every median is a plain median over items; the column CV - C2 of T3 is the difference of the two bin medians of the APE.
3. **Sets.** FIT T2 iphone_v2: A_T2_ip and B_T2_ip. FIT T2 lidar_v3b: A_T2_v3b and B_T2_v3b. FIT T0 iphone_v2: B_T0_ip. FIT T0 lidar_v3b: B_T0_v3b. The note's "train set only" is read as applying to both T0 sets, so the cell A_T0_ip is in no set of T2 to T5; it is in the per-cell table before T2 and in the reference pool of T6. validation T2: C_T2_ip. validation repeats: C_R2_ip and C_R3_ip. FIT means set A outside the HOLD families, and set B.
4. **Plates.** A plate is one scan of one plate in one cell (cell and scene id), the unit that carries one sigma. The plates of a line are the distinct plates with at least one item in the line, so a plate is counted once per bin however many of its items fall in it, and a plate whose items fall in several r bins is counted in each of them. A validation plate scanned in both repeat captures is two plates; the scene-clustered bootstrap of T5 clusters by scene id, so the scans of one plate stay together. The share of plates on the plane path is the share of those plates whose `dual_path_plane` is 1.
5. **Bins and few.** Every bin is closed on the left and open on the right, and the last bin is open (sigma 12 mm and above, r 1 and above). A bin with fewer than 5 items is shown with its count and marked "few"; its statistics are those of the items it has, and nothing is merged or dropped. An empty bin is shown with 0 items and no statistics.
6. **Deciles (T3b).** Per set, over items, for sigma as for r. Sigma is one value per plate, so all items of a plate fall in one decile and a decile holds about, not exactly, a tenth of the items. The edges are the nine interior quantiles (numpy, linear interpolation) of the set's own items; an item on an edge goes to the upper decile; the first decile starts at the smallest value and the last ends at the largest.
7. **Sigma quantiles before T2.** Per cell, over plates (one sigma per plate), the quantiles 5, 25, 50, 75, 95 by numpy percentile (linear); the share at or below 4.5 mm counts sigma <= 4.5, the share above 12 mm counts sigma > 12.
8. **T1.** Bands of the TRUE volume, [0, 10) and [10, 20) mL, per sensor model and family unit (the `family` column), T2-capture rows of the FIT sets. The document block lists the families with at least 5 items in the band, then one line for the families with fewer items taken together and one line for all items of the band; the CSV holds every family. Added column: the share of the band's items.
9. **T4.** For each set the fixed arms R0, CV, C2, C1 are scored over all items. For each of four slicings (the sigma bins of T2, the r bins of T3, the deciles of sigma, the deciles of r) each item takes the arm of CV, C2, C1 whose median APE in its bin is lowest (a tie goes to the earlier of CV, C2, C1), and the headroom is the median over all items of the set of the APE under the arms taken. Gain = the lowest fixed median among CV, C2, C1 minus the headroom, in points. In sample by construction: nothing is cross-validated, bins with few items are used as they are (their number is shown), and the arms picked are listed.
10. **T5.** Theil-Sen over items with sigma below 12 mm (strict): the median of the slopes of all pairs of items whose sigma differs (items of one plate share sigma and make no pair; no cap on the number of pairs was needed). Interval: scenes drawn with replacement, 2000 replicates, seed 20261207 (numpy `default_rng`, a matrix of 2000 x K integer draws over the K scenes of the set in sorted order, the same draws for d_c, d_p and Delta, one matrix per set). A replicate's slope is the median of the pair slopes of the original items with each pair counted as many times as its two items were drawn, which is exactly the Theil-Sen slope of the resampled items (tested against an explicit resample). The 95 % interval is the 2.5th and 97.5th percentile of the replicates (linear).
11. **T6.** Reference pool: iphone_v2 rows of the sets A, B, C outside HOLD, every capture (cells A_T0_ip, A_T2_ip, B_T0_ip, B_T2_ip, C_T2_ip, C_R2_ip, C_R3_ip), true volume 60 mL and above, sigma within 0.3 mm of the real sigma (closed window, tolerance 1e-09); quartiles by numpy percentile (linear). The two items of a real scan share sigma and so share the pool. The shift line of a scan is the mean over its two items of the real quantity minus the simulated median (d_c and d_p as asked; Delta is added). The median height of the real cells is column `hmed` of `results/sizepolicy/real_cells.csv`, joined by scan and item, because `real_cells3.csv` has no height column; the tool checks that truth, Vs, Vc and Vp agree between the two files. For the eight chain-mask rows the simulated Delta (median and quartiles in the window around the row's own sigma) is added next to the file's numbers; the note does not ask for it.
12. **Display.** Percentages and points with one decimal, millimetres with two, the edges of the deciles of sigma with two decimals and those of r with three, counts as integers; the CSV files hold full precision. The sentence under each table is written by the worker after the table exists, uses only numbers printed in the blocks, and is checked by `python3 pipeline/tools/fullplates_noise.py check`.
<!-- endN: readings -->

## 2. Rows read

<!-- blockN: rows_noise -->
**Rows read by the tool (the HOLD rows and set D are dropped at the load)**

| item | value |
|---|---|
| rows in the file | 6468 |
| rows read after the row rule (hold = 0, sets A, B, C) | 4797 |
| of these not usable (dropped) | 0 |
| rows used | 4797 |
| plates (cell and scene) used | 1563 |
| scenes used | 483 |
| largest /dual_v_stock - geom_vol_ml/ over the rows used (mL) | 0 |

| cell | rows used | plates |
|---|---|---|
| A_T0_ip | 695 | 270 |
| A_T2_ip | 695 | 270 |
| A_T2_v3b | 695 | 270 |
| B_T0_ip | 397 | 118 |
| B_T2_ip | 397 | 118 |
| B_T0_v3b | 397 | 118 |
| B_T2_v3b | 397 | 118 |
| C_T2_ip | 381 | 95 |
| C_R2_ip | 371 | 93 |
| C_R3_ip | 372 | 93 |

| input | sha256 (first 16) |
|---|---|
| rows file | d8749bb7095b7bdc |
| real_cells3.csv | 11fa8b1202af2072 |
| real_cells.csv (size policy) | c5f788759c65f3d5 |
| three_volumes.csv | f08eeb99c18a6cfa |
<!-- endN: rows_noise -->

After the row rule the tool holds 4797 of the 6468 rows of the file, all of them usable, in 1563 plates (cell and scene) and 483 scenes; `dual_v_stock` equals stage 1's stock volume on every one of them (largest difference 0).

## 3. T1, who the small items are

<!-- blockN: t1 -->
**T1: the items below 20 mL of the T2 FIT rows, per sensor model, band of the true volume and family unit** (families with at least 5 items; the CSV has every family). Medians over items; Vt in mL, A in cm^2, h in mm, APE and signed error in %, d_c and d_p in mm.

| sensor | band (mL) | family unit | items | plates | share of band % | Vt | A | h | APE R0 | APE CV | APE C2 | APE C1 | signed C2 | d_c | d_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| iphone_v2 | <10 | Tortilla_Chips | 75 | 64 | 85.2 | 3.9 | 21.4 | 6.6 | 161.5 | 180.9 | 168.4 | 168.9 | +168.4 | 3.27 | 3.25 |
| iphone_v2 | <10 | Tofu | 9 | 9 | 10.2 | 8.7 | 11.6 | 9.7 | 17.2 | 17.2 | 7.4 | 9.1 | +2.0 | 1.15 | 0.13 |
| iphone_v2 | <10 | (1 families with fewer than 5 items together) | 4 (few) | 4 | 4.5 | 9.5 | 11.1 | 11.9 | 25.0 | 28.6 | 16.5 | 16.2 | +4.5 | 2.42 | 0.38 |
| iphone_v2 | <10 | (all items of the band) | 88 | 77 | 100.0 | 3.9 | 20.8 | 6.9 | 140.8 | 157.3 | 160.2 | 157.0 | +160.2 | 2.96 | 2.95 |
| iphone_v2 | 10-20 | Fried mushrooms | 87 | 69 | 26.8 | 14.1 | 10.7 | 16.7 | 20.0 | 30.8 | 14.6 | 17.1 | +12.0 | 4.22 | 1.60 |
| iphone_v2 | 10-20 | Shrimp | 68 | 58 | 20.9 | 14.6 | 18.8 | 10.4 | 24.2 | 27.3 | 16.9 | 19.2 | +15.4 | 1.94 | 1.16 |
| iphone_v2 | 10-20 | Chocolate | 39 | 29 | 12.0 | 17.6 | 25.0 | 9.5 | 18.5 | 20.9 | 14.4 | 15.7 | +8.1 | 1.23 | 0.54 |
| iphone_v2 | 10-20 | Bell Pepper | 38 | 34 | 11.7 | 13.3 | 24.6 | 9.8 | 67.6 | 73.1 | 60.6 | 62.5 | +60.6 | 3.99 | 3.15 |
| iphone_v2 | 10-20 | Gyoza | 25 | 23 | 7.7 | 18.8 | 18.5 | 14.8 | 22.0 | 38.2 | 19.5 | 23.5 | +19.5 | 3.72 | 2.06 |
| iphone_v2 | 10-20 | Cookies | 17 | 13 | 5.2 | 16.0 | 19.2 | 10.6 | 14.6 | 23.8 | 12.5 | 15.5 | +4.0 | 1.79 | 0.34 |
| iphone_v2 | 10-20 | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 16 | 16 | 4.9 | 18.7 | 16.4 | 13.5 | 16.2 | 28.9 | 14.4 | 10.5 | +3.3 | 2.61 | 0.33 |
| iphone_v2 | 10-20 | Strawberry | 16 | 16 | 4.9 | 13.4 | 10.3 | 16.3 | 19.7 | 19.7 | 8.0 | 11.8 | +5.3 | 2.41 | 0.74 |
| iphone_v2 | 10-20 | Broccoli | 6 | 6 | 1.8 | 14.2 | 13.1 | 15.8 | 29.3 | 35.1 | 23.6 | 29.7 | +23.6 | 3.84 | 2.65 |
| iphone_v2 | 10-20 | Sausages | 6 | 6 | 1.8 | 18.1 | 19.3 | 12.0 | 15.4 | 23.5 | 10.1 | 13.1 | +8.2 | 2.37 | 0.75 |
| iphone_v2 | 10-20 | Carrot | 5 | 4 | 1.5 | 19.8 | 23.5 | 11.8 | 15.3 | 22.5 | 13.0 | 13.7 | -7.8 | 1.40 | -0.79 |
| iphone_v2 | 10-20 | (1 families with fewer than 5 items together) | 2 (few) | 1 | 0.6 | 14.1 | 22.8 | 8.4 | 25.3 | 25.3 | 20.6 | 21.7 | +6.0 | 0.92 | 0.41 |
| iphone_v2 | 10-20 | (all items of the band) | 325 | 200 | 100.0 | 15.0 | 18.2 | 12.7 | 23.1 | 28.7 | 16.2 | 19.4 | +14.5 | 2.50 | 1.29 |
| lidar_v3b | <10 | Tortilla_Chips | 75 | 64 | 85.2 | 3.9 | 21.1 | 5.6 | 145.7 | 145.7 | 186.7 | 156.8 | +186.7 | 2.62 | 3.15 |
| lidar_v3b | <10 | Tofu | 9 | 9 | 10.2 | 8.7 | 12.0 | 8.8 | 24.7 | 16.6 | 8.0 | 18.2 | +0.2 | -0.49 | 0.01 |
| lidar_v3b | <10 | (1 families with fewer than 5 items together) | 4 (few) | 4 | 4.5 | 9.5 | 11.5 | 11.2 | 17.4 | 24.7 | 9.4 | 11.8 | +7.8 | 2.10 | 0.65 |
| lidar_v3b | <10 | (all items of the band) | 88 | 77 | 100.0 | 3.9 | 20.6 | 5.8 | 101.7 | 120.8 | 143.2 | 134.2 | +143.2 | 2.15 | 2.97 |
| lidar_v3b | 10-20 | Fried mushrooms | 87 | 69 | 26.8 | 14.1 | 11.5 | 16.3 | 22.1 | 29.1 | 15.1 | 18.3 | +12.5 | 3.23 | 1.58 |
| lidar_v3b | 10-20 | Shrimp | 68 | 58 | 20.9 | 14.6 | 19.4 | 10.4 | 19.2 | 21.6 | 19.2 | 20.9 | +18.2 | 1.58 | 1.35 |
| lidar_v3b | 10-20 | Chocolate | 39 | 29 | 12.0 | 17.6 | 24.6 | 9.1 | 18.7 | 29.7 | 12.4 | 16.7 | +4.3 | 1.08 | 0.32 |
| lidar_v3b | 10-20 | Bell Pepper | 38 | 34 | 11.7 | 13.3 | 24.9 | 11.5 | 64.3 | 79.8 | 79.1 | 78.6 | +79.1 | 3.76 | 4.28 |
| lidar_v3b | 10-20 | Gyoza | 25 | 23 | 7.7 | 18.8 | 18.6 | 15.4 | 30.7 | 45.7 | 29.9 | 32.3 | +29.9 | 4.47 | 2.96 |
| lidar_v3b | 10-20 | Cookies | 17 | 13 | 5.2 | 16.0 | 19.0 | 8.2 | 19.1 | 18.3 | 18.1 | 17.0 | -11.0 | -0.78 | -0.89 |
| lidar_v3b | 10-20 | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 16 | 16 | 4.9 | 18.7 | 15.9 | 13.9 | 31.9 | 36.7 | 31.9 | 35.8 | +27.4 | 2.25 | 2.50 |
| lidar_v3b | 10-20 | Strawberry | 16 | 16 | 4.9 | 13.4 | 10.6 | 15.5 | 24.0 | 24.0 | 12.1 | 13.0 | +10.5 | 2.43 | 1.34 |
| lidar_v3b | 10-20 | Broccoli | 6 | 6 | 1.8 | 14.2 | 13.5 | 13.9 | 30.5 | 33.4 | 16.1 | 20.0 | +15.1 | 1.06 | 1.54 |
| lidar_v3b | 10-20 | Sausages | 6 | 6 | 1.8 | 18.1 | 18.7 | 12.5 | 23.9 | 38.7 | 12.6 | 17.6 | +11.9 | 3.41 | 1.12 |
| lidar_v3b | 10-20 | Carrot | 5 | 4 | 1.5 | 19.8 | 20.2 | 12.0 | 47.7 | 47.7 | 5.8 | 15.0 | -2.8 | -3.67 | -0.30 |
| lidar_v3b | 10-20 | (1 families with fewer than 5 items together) | 2 (few) | 1 | 0.6 | 14.1 | 22.5 | 7.4 | 20.4 | 27.4 | 20.4 | 22.0 | -6.1 | 0.25 | -0.38 |
| lidar_v3b | 10-20 | (all items of the band) | 325 | 200 | 100.0 | 15.0 | 18.4 | 12.5 | 24.9 | 30.7 | 19.1 | 21.1 | +15.2 | 2.14 | 1.46 |
<!-- endN: t1 -->

In the T2 rows of the FIT sets 75 of the 88 items below 10 mL are Tortilla_Chips under both sensor models (85.2 %, 64 of the 77 plates); under iphone_v2 their median APE is 161.5, 180.9, 168.4 and 168.9 % for R0, CV, C2 and C1 (145.7, 145.7, 186.7 and 156.8 % under lidar_v3b), and the only other family with at least 5 items in the band, Tofu with 9 items, has 17.2, 17.2, 7.4 and 9.1 % under iphone_v2. The band of 10 to 20 mL is spread over many families (the largest, Fried mushrooms, holds 87 of the 325 items), and the Tortilla_Chips line has d_c and d_p of 3.27 and 3.25 mm under iphone_v2 and 2.62 and 3.15 mm under lidar_v3b.

## 4. T2, by sigma

<!-- blockN: t2_cells -->
**Sigma (mm) of the plates of each cell: quantiles 5, 25, 50, 75, 95 over plates, and the shares at or below 4.5 mm and above 12 mm**

| cell | T2 set | plates | items | q05 | q25 | q50 | q75 | q95 | share <= 4.5 mm % | share > 12 mm % |
|---|---|---|---|---|---|---|---|---|---|---|
| A_T0_ip | none | 270 | 695 | 2.71 | 4.01 | 5.95 | 10.66 | 14.54 | 33.3 | 17.0 |
| A_T2_ip | FIT T2 iphone_v2 | 270 | 695 | 2.69 | 4.01 | 5.77 | 11.85 | 14.62 | 32.6 | 24.1 |
| A_T2_v3b | FIT T2 lidar_v3b | 270 | 695 | 2.68 | 4.01 | 7.33 | 12.32 | 15.52 | 29.6 | 27.0 |
| B_T0_ip | FIT T0 iphone_v2 | 118 | 397 | 2.87 | 4.00 | 5.51 | 10.76 | 14.50 | 38.1 | 16.9 |
| B_T2_ip | FIT T2 iphone_v2 | 118 | 397 | 2.70 | 3.92 | 5.66 | 12.64 | 15.05 | 35.6 | 28.8 |
| B_T0_v3b | FIT T0 lidar_v3b | 118 | 397 | 2.28 | 3.64 | 6.66 | 11.19 | 15.13 | 36.4 | 22.0 |
| B_T2_v3b | FIT T2 lidar_v3b | 118 | 397 | 2.37 | 3.92 | 7.37 | 13.00 | 15.73 | 31.4 | 30.5 |
| C_T2_ip | validation T2 | 95 | 381 | 2.25 | 3.47 | 4.90 | 11.40 | 14.88 | 47.4 | 23.2 |
| C_R2_ip | validation repeats | 93 | 371 | 2.38 | 3.52 | 4.89 | 11.42 | 15.05 | 48.4 | 21.5 |
| C_R3_ip | validation repeats | 93 | 372 | 2.57 | 3.57 | 5.44 | 11.14 | 14.94 | 43.0 | 21.5 |
<!-- endN: t2_cells -->

Across the ten cells the median sigma runs from 4.89 mm (C_R2_ip) to 7.37 mm (B_T2_v3b), the share of plates at or below 4.5 mm from 29.6 % (A_T2_v3b) to 48.4 % (C_R2_ip), and the share above 12 mm from 16.9 % (B_T0_ip) to 30.5 % (B_T2_v3b).

<!-- blockN: t2 -->
**T2: by sigma, the hand-chosen bins of the note** Medians over items; APE and signed errors in %, d_c, d_p and Delta in mm, Vt in mL.

**FIT T2 iphone_v2** (cells A_T2_ip, B_T2_ip; 1092 items, 388 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 101 | 36 | 0 | 10.8 | 10.8 | 11.1 | 9.9 | +10.8 | +6.5 | 1.20 | 0.69 | 0.40 | 24.9 |
| [3, 4.5) | 263 | 94 | 0 | 12.0 | 12.0 | 9.3 | 9.7 | +11.4 | +2.7 | 1.66 | 0.41 | 1.23 | 40.8 |
| [4.5, 6) | 194 | 74 | 0 | 18.7 | 18.7 | 13.6 | 13.9 | +17.9 | +6.2 | 2.36 | 0.63 | 1.53 | 22.9 |
| [6, 8) | 127 | 41 | 0 | 28.4 | 28.4 | 16.1 | 19.7 | +28.4 | +12.9 | 3.26 | 1.45 | 1.97 | 24.1 |
| [8, 10) | 36 | 13 | 0 | 25.8 | 25.8 | 14.8 | 13.6 | +25.8 | +5.9 | 4.12 | 0.82 | 3.86 | 47.6 |
| [10, 12) | 74 | 31 | 0 | 24.2 | 24.2 | 11.4 | 9.8 | +21.4 | -2.5 | 3.85 | -0.39 | 3.85 | 38.5 |
| [12, inf) | 297 | 99 | 100 | 12.7 | 31.3 | 12.7 | 12.5 | +30.0 | +0.7 | 4.23 | 0.08 | 3.83 | 26.4 |

**FIT T2 lidar_v3b** (cells A_T2_v3b, B_T2_v3b; 1092 items, 388 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 123 | 46 | 0 | 14.0 | 14.0 | 9.4 | 9.2 | -4.9 | +4.3 | -0.93 | 0.74 | -2.00 | 33.3 |
| [3, 4.5) | 215 | 71 | 0 | 14.2 | 14.2 | 12.0 | 12.1 | +2.0 | +9.4 | 0.34 | 0.94 | -0.69 | 23.6 |
| [4.5, 6) | 130 | 48 | 0 | 15.8 | 15.8 | 11.3 | 13.0 | +11.9 | +7.6 | 1.69 | 1.14 | 0.47 | 29.4 |
| [6, 8) | 101 | 43 | 0 | 25.6 | 25.6 | 14.8 | 16.0 | +25.2 | +10.0 | 3.41 | 1.37 | 2.13 | 32.2 |
| [8, 10) | 108 | 37 | 0 | 32.5 | 32.5 | 15.5 | 18.4 | +32.5 | +11.3 | 3.95 | 1.33 | 2.55 | 21.7 |
| [10, 12) | 90 | 34 | 0 | 28.7 | 28.7 | 13.5 | 15.5 | +24.9 | +2.3 | 3.55 | 0.30 | 2.72 | 37.6 |
| [12, inf) | 325 | 109 | 100 | 14.1 | 33.8 | 14.1 | 16.9 | +31.1 | +5.5 | 4.46 | 0.57 | 3.28 | 26.1 |

**FIT T0 iphone_v2** (cells B_T0_ip; 397 items, 118 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 29 | 9 | 0 | 13.8 | 13.8 | 7.8 | 6.4 | +13.8 | +1.6 | 3.26 | 0.45 | 2.74 | 47.7 |
| [3, 4.5) | 120 | 36 | 0 | 12.3 | 12.3 | 7.9 | 6.7 | +12.1 | -2.0 | 2.28 | -0.32 | 2.72 | 49.8 |
| [4.5, 6) | 59 | 17 | 0 | 13.3 | 13.3 | 7.9 | 6.8 | +13.3 | -3.4 | 3.06 | -0.73 | 3.28 | 50.6 |
| [6, 8) | 42 | 14 | 0 | 15.8 | 15.8 | 8.7 | 5.7 | +15.8 | -3.1 | 3.00 | -0.62 | 4.02 | 47.0 |
| [8, 10) | 22 | 7 | 0 | 25.6 | 25.6 | 8.2 | 7.6 | +25.6 | +0.8 | 6.31 | 0.15 | 4.96 | 53.8 |
| [10, 12) | 53 | 15 | 0 | 18.8 | 18.8 | 9.7 | 7.3 | +18.5 | -4.6 | 3.74 | -0.72 | 4.83 | 53.5 |
| [12, inf) | 72 | 20 | 100 | 9.2 | 25.0 | 9.2 | 9.8 | +23.6 | -2.1 | 4.34 | -0.37 | 5.32 | 49.4 |

**FIT T0 lidar_v3b** (cells B_T0_v3b; 397 items, 118 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 61 | 18 | 0 | 10.3 | 10.3 | 5.8 | 6.3 | +0.5 | +0.8 | 0.05 | 0.08 | 0.12 | 56.8 |
| [3, 4.5) | 87 | 25 | 0 | 11.7 | 11.7 | 8.0 | 8.2 | +6.9 | +1.0 | 1.46 | 0.19 | 0.97 | 45.2 |
| [4.5, 6) | 46 | 15 | 0 | 15.8 | 15.8 | 9.9 | 10.0 | +14.8 | +1.5 | 2.67 | 0.12 | 1.78 | 41.5 |
| [6, 8) | 26 | 8 | 0 | 15.8 | 15.8 | 6.2 | 7.0 | +15.8 | +2.2 | 3.02 | 0.39 | 3.21 | 57.8 |
| [8, 10) | 37 | 11 | 0 | 20.6 | 20.6 | 6.3 | 7.4 | +20.6 | +1.2 | 3.95 | 0.30 | 3.85 | 47.5 |
| [10, 12) | 45 | 15 | 0 | 17.0 | 17.0 | 9.8 | 6.5 | +16.2 | -6.5 | 3.59 | -1.09 | 4.74 | 57.5 |
| [12, inf) | 95 | 26 | 100 | 9.6 | 24.0 | 9.6 | 12.1 | +20.7 | +0.9 | 4.43 | 0.17 | 3.55 | 47.1 |

**validation T2** (cells C_T2_ip; 381 items, 95 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 66 | 16 | 0 | 5.9 | 5.9 | 9.3 | 8.2 | -2.4 | -6.9 | -0.39 | -0.97 | 0.99 | 34.7 |
| [3, 4.5) | 114 | 29 | 0 | 6.3 | 6.3 | 10.0 | 8.1 | +3.5 | -6.1 | 0.63 | -1.02 | 1.56 | 34.5 |
| [4.5, 6) | 45 | 11 | 0 | 11.3 | 11.3 | 7.5 | 6.1 | +11.3 | -5.0 | 1.82 | -1.08 | 3.01 | 33.3 |
| [6, 8) | 26 | 6 | 0 | 11.2 | 11.2 | 4.5 | 5.8 | +10.2 | -2.6 | 1.64 | -0.55 | 2.22 | 34.6 |
| [8, 10) | 11 | 3 | 0 | 16.6 | 16.6 | 3.9 | 8.7 | +16.6 | -3.9 | 3.11 | -0.99 | 3.55 | 36.2 |
| [10, 12) | 27 | 8 | 0 | 15.0 | 15.0 | 12.4 | 7.9 | +14.4 | -10.0 | 3.13 | -2.70 | 5.86 | 32.7 |
| [12, inf) | 92 | 22 | 100 | 11.3 | 18.4 | 11.3 | 6.6 | +17.9 | -8.3 | 3.66 | -1.74 | 5.22 | 35.7 |

**validation repeats** (cells C_R2_ip, C_R3_ip; 743 items, 186 plates)

| sigma bin (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 3) | 103 | 25 | 0 | 6.6 | 6.6 | 11.1 | 9.7 | -3.2 | -7.6 | -0.49 | -1.66 | 0.96 | 34.7 |
| [3, 4.5) | 227 | 60 | 0 | 6.7 | 6.7 | 8.9 | 7.5 | +4.7 | -6.1 | 0.97 | -1.14 | 1.75 | 35.0 |
| [4.5, 6) | 87 | 22 | 0 | 10.2 | 10.2 | 7.1 | 6.5 | +10.2 | -2.8 | 1.81 | -0.43 | 2.40 | 35.3 |
| [6, 8) | 53 | 12 | 0 | 14.5 | 14.5 | 6.1 | 6.4 | +12.8 | -1.2 | 2.01 | -0.24 | 2.30 | 35.0 |
| [8, 10) | 32 | 8 | 0 | 14.5 | 14.5 | 13.7 | 12.9 | +11.5 | -10.3 | 2.07 | -2.27 | 4.24 | 34.4 |
| [10, 12) | 75 | 19 | 0 | 14.8 | 14.8 | 14.0 | 9.5 | +13.8 | -9.0 | 2.53 | -1.39 | 4.04 | 33.3 |
| [12, inf) | 166 | 40 | 100 | 12.0 | 17.8 | 12.0 | 7.9 | +16.2 | -9.3 | 3.22 | -1.76 | 5.49 | 34.1 |
<!-- endN: t2 -->

In each of the six sets the median d_c of the last sigma bin (3.22 to 4.46 mm) is above that of the first bin (-0.93 to 3.26 mm), the median Delta of FIT T2 iphone_v2 goes from 0.40 to 3.83 mm, and the median d_p of every bin of every set lies between -2.70 and 1.45 mm (between -0.39 and 1.45 mm in FIT T2 iphone_v2). The share of plates on the plane path is 0 % in every bin below 12 mm and 100 % in the last bin, and R0 equals CV in the six bins below 12 mm and C2 in the last bin.

## 5. T3, by r

<!-- blockN: t3 -->
**T3: by r = sigma / max(h, 1 mm), the hand-chosen bins of the note (sigma and h in mm)** Medians over items; APE and signed errors in %, d_c, d_p and Delta in mm, Vt in mL.

**FIT T2 iphone_v2** (cells A_T2_ip, B_T2_ip; 1092 items, 388 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 30 | 21 | 0 | 2.56 | 29.0 | 4.9 | 4.9 | 9.0 | 7.0 | -4.1 | -1.0 | -5.9 | -0.28 | -1.69 | 1.39 | 155.1 |
| [0.1, 0.15) | 78 | 60 | 0 | 3.26 | 24.9 | 6.5 | 6.5 | 8.4 | 7.3 | -1.9 | +4.6 | -4.3 | 1.30 | -1.16 | 1.85 | 100.1 |
| [0.15, 0.2) | 119 | 80 | 0 | 3.91 | 22.5 | 10.2 | 10.2 | 8.6 | 7.5 | +1.6 | +9.7 | +0.3 | 1.66 | 0.05 | 1.58 | 57.8 |
| [0.2, 0.25) | 104 | 85 | 0 | 3.99 | 18.0 | 13.9 | 13.9 | 10.5 | 11.4 | +3.4 | +13.9 | +7.3 | 1.97 | 1.09 | 1.20 | 32.8 |
| [0.25, 0.3) | 89 | 77 | 3 | 4.89 | 18.2 | 21.5 | 22.3 | 14.3 | 13.1 | +7.9 | +21.5 | +6.8 | 2.80 | 0.94 | 1.87 | 27.3 |
| [0.3, 0.4) | 125 | 103 | 8 | 5.71 | 16.2 | 22.2 | 25.4 | 13.4 | 14.0 | +12.0 | +23.3 | +9.7 | 3.45 | 1.25 | 1.97 | 23.9 |
| [0.4, 0.5) | 118 | 97 | 12 | 6.72 | 14.9 | 21.9 | 23.9 | 12.7 | 13.2 | +11.2 | +23.9 | +5.4 | 3.16 | 0.60 | 2.14 | 25.3 |
| [0.5, 0.7) | 168 | 111 | 43 | 12.00 | 20.2 | 17.0 | 32.1 | 14.0 | 14.0 | +18.1 | +31.4 | +0.6 | 4.27 | 0.09 | 4.26 | 36.1 |
| [0.7, 1) | 121 | 92 | 58 | 12.31 | 14.5 | 16.4 | 38.8 | 15.5 | 19.8 | +23.3 | +38.8 | +9.7 | 3.75 | 1.29 | 2.88 | 18.5 |
| [1, inf) | 140 | 79 | 78 | 13.70 | 9.7 | 19.0 | 29.3 | 17.7 | 18.5 | +11.7 | +27.6 | +8.3 | 2.24 | 0.70 | 1.21 | 14.7 |

**FIT T2 lidar_v3b** (cells A_T2_v3b, B_T2_v3b; 1092 items, 388 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 32 | 22 | 0 | 2.43 | 29.1 | 6.4 | 6.4 | 3.8 | 4.4 | +2.5 | -1.5 | +1.6 | -0.46 | 0.45 | -0.61 | 133.3 |
| [0.1, 0.15) | 77 | 56 | 0 | 3.02 | 24.6 | 8.1 | 8.1 | 6.2 | 5.8 | +1.8 | -1.5 | -0.9 | -0.38 | -0.21 | -0.15 | 94.5 |
| [0.15, 0.2) | 90 | 69 | 0 | 3.53 | 20.1 | 9.3 | 9.3 | 9.9 | 9.2 | -0.6 | +3.7 | +7.0 | 0.61 | 1.26 | -0.80 | 46.9 |
| [0.2, 0.25) | 93 | 71 | 0 | 3.97 | 17.7 | 14.6 | 14.6 | 12.2 | 12.4 | +2.4 | +3.9 | +5.2 | 0.56 | 0.73 | -0.85 | 33.3 |
| [0.25, 0.3) | 82 | 72 | 1 | 4.52 | 16.4 | 19.1 | 19.1 | 12.3 | 12.8 | +6.8 | +11.4 | +8.0 | 1.53 | 1.03 | 0.26 | 27.4 |
| [0.3, 0.4) | 127 | 107 | 9 | 6.20 | 18.4 | 20.7 | 21.1 | 11.2 | 12.3 | +9.9 | +17.6 | +6.7 | 2.60 | 0.94 | 1.65 | 31.3 |
| [0.4, 0.5) | 92 | 81 | 12 | 8.15 | 18.2 | 25.2 | 28.0 | 12.8 | 16.3 | +15.2 | +25.1 | +9.8 | 4.07 | 1.40 | 2.45 | 36.4 |
| [0.5, 0.7) | 175 | 126 | 40 | 10.96 | 18.9 | 18.4 | 29.7 | 14.1 | 16.0 | +15.6 | +28.5 | +7.6 | 3.88 | 0.92 | 3.10 | 35.1 |
| [0.7, 1) | 142 | 104 | 62 | 12.96 | 15.4 | 18.7 | 39.9 | 14.1 | 19.9 | +25.8 | +37.7 | +10.2 | 4.06 | 1.09 | 2.94 | 20.8 |
| [1, inf) | 182 | 101 | 67 | 14.09 | 9.1 | 22.0 | 37.7 | 23.4 | 25.6 | +14.3 | +30.8 | +14.3 | 2.28 | 1.01 | 1.18 | 14.6 |

**FIT T0 iphone_v2** (cells B_T0_ip; 397 items, 118 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 29 | 18 | 0 | 2.94 | 34.5 | 9.5 | 9.5 | 7.7 | 5.4 | +1.8 | +9.5 | -5.5 | 3.29 | -1.93 | 4.14 | 148.7 |
| [0.1, 0.15) | 57 | 38 | 0 | 3.81 | 28.5 | 11.0 | 11.0 | 7.7 | 5.9 | +3.3 | +11.0 | -3.9 | 2.60 | -1.25 | 3.83 | 66.1 |
| [0.15, 0.2) | 50 | 36 | 0 | 4.32 | 24.9 | 15.2 | 15.2 | 7.8 | 5.3 | +7.4 | +15.2 | -2.9 | 3.34 | -0.56 | 3.62 | 57.3 |
| [0.2, 0.25) | 38 | 33 | 3 | 4.50 | 20.7 | 14.4 | 14.4 | 8.3 | 6.5 | +6.1 | +14.4 | -2.2 | 2.82 | -0.37 | 2.45 | 48.6 |
| [0.25, 0.3) | 32 | 24 | 4 | 5.20 | 19.6 | 16.7 | 16.7 | 9.2 | 11.1 | +7.5 | +16.0 | -0.3 | 2.45 | -0.04 | 2.38 | 32.6 |
| [0.3, 0.4) | 53 | 42 | 5 | 7.33 | 22.0 | 19.4 | 19.4 | 7.8 | 6.6 | +11.7 | +19.4 | +1.5 | 4.24 | 0.17 | 3.86 | 48.7 |
| [0.4, 0.5) | 50 | 39 | 28 | 10.76 | 24.2 | 10.5 | 17.7 | 9.4 | 7.1 | +8.3 | +17.7 | -6.7 | 4.23 | -0.97 | 5.27 | 58.5 |
| [0.5, 0.7) | 41 | 32 | 41 | 12.19 | 20.7 | 16.0 | 18.3 | 9.5 | 9.3 | +8.8 | +18.3 | -1.5 | 3.50 | -0.16 | 4.18 | 48.7 |
| [0.7, 1) | 24 | 20 | 65 | 12.77 | 15.0 | 9.1 | 26.4 | 9.1 | 10.0 | +17.3 | +26.4 | +1.1 | 3.28 | 0.16 | 2.73 | 24.6 |
| [1, inf) | 23 | 14 | 71 | 12.80 | 10.3 | 13.3 | 18.9 | 14.5 | 17.1 | +4.4 | +13.0 | -2.0 | 1.08 | -0.17 | 1.01 | 17.5 |

**FIT T0 lidar_v3b** (cells B_T0_v3b; 397 items, 118 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 34 | 19 | 0 | 2.36 | 30.5 | 11.8 | 11.8 | 5.4 | 5.7 | +6.4 | +7.2 | -0.6 | 2.60 | -0.23 | 1.86 | 99.3 |
| [0.1, 0.15) | 54 | 40 | 0 | 3.44 | 27.7 | 9.2 | 9.2 | 4.8 | 4.1 | +4.4 | +6.6 | -2.0 | 1.69 | -0.52 | 1.86 | 85.3 |
| [0.15, 0.2) | 47 | 35 | 0 | 3.78 | 21.5 | 13.2 | 13.2 | 10.1 | 10.4 | +3.1 | +11.3 | +8.0 | 1.97 | 1.12 | 0.88 | 41.7 |
| [0.2, 0.25) | 28 | 24 | 0 | 4.17 | 19.7 | 19.5 | 19.5 | 11.2 | 13.7 | +8.3 | +9.0 | +1.3 | 1.56 | 0.29 | 1.09 | 47.0 |
| [0.25, 0.3) | 32 | 24 | 8 | 5.63 | 20.7 | 15.5 | 15.6 | 6.8 | 7.4 | +8.8 | +14.0 | +0.6 | 2.51 | 0.16 | 1.85 | 46.3 |
| [0.3, 0.4) | 41 | 35 | 3 | 7.60 | 22.2 | 21.3 | 21.3 | 8.3 | 7.7 | +13.0 | +20.2 | +1.4 | 3.34 | 0.30 | 3.24 | 47.8 |
| [0.4, 0.5) | 49 | 36 | 28 | 11.02 | 23.5 | 13.1 | 18.1 | 5.3 | 5.8 | +12.8 | +17.7 | -1.5 | 4.04 | -0.42 | 4.41 | 59.8 |
| [0.5, 0.7) | 55 | 42 | 48 | 12.18 | 22.0 | 12.7 | 24.0 | 10.3 | 11.4 | +13.7 | +23.4 | +3.7 | 4.67 | 0.61 | 3.58 | 44.9 |
| [0.7, 1) | 27 | 19 | 63 | 12.86 | 15.8 | 14.1 | 34.0 | 11.7 | 15.6 | +22.3 | +27.4 | +2.4 | 3.16 | 0.23 | 2.24 | 28.3 |
| [1, inf) | 30 | 19 | 79 | 13.81 | 9.9 | 18.8 | 21.4 | 19.6 | 20.3 | +1.7 | -0.8 | -6.9 | -0.09 | -0.56 | 0.67 | 18.3 |

**validation T2** (cells C_T2_ip; 381 items, 95 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 13 | 7 | 0 | 2.08 | 24.1 | 6.5 | 6.5 | 9.9 | 9.1 | -3.4 | -4.9 | -9.6 | -1.28 | -2.52 | 0.62 | 55.7 |
| [0.1, 0.15) | 48 | 27 | 0 | 2.71 | 21.9 | 5.6 | 5.6 | 9.3 | 7.9 | -3.8 | -2.3 | -8.5 | -0.44 | -2.14 | 1.66 | 39.7 |
| [0.15, 0.2) | 60 | 38 | 0 | 3.49 | 20.7 | 4.5 | 4.5 | 7.1 | 5.0 | -2.7 | +2.9 | -4.7 | 0.68 | -1.08 | 1.61 | 36.7 |
| [0.2, 0.25) | 57 | 38 | 0 | 4.10 | 18.7 | 8.0 | 8.0 | 9.2 | 8.0 | -1.2 | +7.8 | -5.2 | 1.45 | -1.08 | 2.08 | 34.0 |
| [0.25, 0.3) | 27 | 24 | 0 | 4.90 | 19.0 | 13.5 | 13.5 | 9.0 | 7.1 | +4.5 | +13.5 | -0.1 | 1.77 | -0.01 | 2.43 | 29.8 |
| [0.3, 0.4) | 31 | 26 | 4 | 5.73 | 16.3 | 13.6 | 14.6 | 8.6 | 6.9 | +6.0 | +14.6 | -2.2 | 1.97 | -0.39 | 2.18 | 30.8 |
| [0.4, 0.5) | 39 | 29 | 34 | 10.50 | 25.3 | 14.3 | 18.2 | 9.9 | 7.8 | +8.3 | +18.2 | -8.2 | 3.70 | -1.34 | 5.85 | 61.4 |
| [0.5, 0.7) | 47 | 33 | 48 | 12.87 | 20.5 | 12.4 | 19.6 | 11.1 | 5.6 | +8.5 | +19.1 | -10.0 | 3.74 | -1.89 | 5.89 | 34.4 |
| [0.7, 1) | 34 | 24 | 83 | 13.48 | 16.3 | 12.0 | 11.9 | 14.0 | 9.8 | -2.1 | +8.4 | -12.9 | 1.47 | -2.29 | 3.40 | 33.2 |
| [1, inf) | 25 | 17 | 71 | 13.69 | 11.1 | 12.3 | 19.5 | 12.3 | 13.9 | +7.3 | +15.4 | -1.2 | 1.10 | -0.10 | 1.46 | 16.9 |

**validation repeats** (cells C_R2_ip, C_R3_ip; 743 items, 186 plates)

| r bin | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [0, 0.1) | 29 | 17 | 0 | 2.14 | 25.1 | 4.5 | 4.5 | 8.3 | 7.5 | -3.8 | -4.3 | -7.1 | -0.88 | -1.96 | 1.25 | 58.5 |
| [0.1, 0.15) | 84 | 54 | 0 | 2.98 | 23.0 | 5.7 | 5.7 | 9.8 | 8.7 | -4.1 | -1.6 | -9.7 | -0.46 | -2.28 | 1.56 | 57.7 |
| [0.15, 0.2) | 128 | 82 | 0 | 3.77 | 21.0 | 6.0 | 6.0 | 7.8 | 6.2 | -1.8 | +4.6 | -6.1 | 0.98 | -1.17 | 1.98 | 36.0 |
| [0.2, 0.25) | 87 | 67 | 0 | 3.96 | 18.8 | 6.7 | 6.7 | 10.6 | 8.6 | -3.9 | +6.1 | -6.2 | 1.29 | -1.41 | 2.07 | 33.9 |
| [0.25, 0.3) | 55 | 47 | 0 | 4.78 | 17.4 | 10.2 | 10.2 | 6.5 | 5.4 | +3.6 | +10.0 | -1.2 | 1.59 | -0.15 | 1.71 | 33.3 |
| [0.3, 0.4) | 70 | 54 | 2 | 5.88 | 16.6 | 14.4 | 14.5 | 8.3 | 8.7 | +6.2 | +14.4 | -0.2 | 2.29 | -0.05 | 2.31 | 32.6 |
| [0.4, 0.5) | 66 | 51 | 35 | 10.68 | 23.3 | 14.7 | 17.6 | 10.4 | 8.6 | +7.2 | +17.6 | -8.7 | 3.23 | -1.50 | 5.67 | 65.0 |
| [0.5, 0.7) | 102 | 66 | 41 | 11.64 | 19.2 | 10.8 | 16.4 | 10.5 | 7.7 | +6.0 | +15.9 | -8.1 | 2.67 | -1.52 | 4.93 | 33.6 |
| [0.7, 1) | 81 | 46 | 70 | 14.38 | 17.5 | 13.0 | 13.2 | 13.2 | 10.9 | 0.0 | +12.7 | -9.7 | 2.58 | -1.59 | 4.04 | 32.0 |
| [1, inf) | 41 | 29 | 72 | 13.60 | 10.2 | 14.9 | 15.7 | 18.1 | 16.9 | -2.3 | +9.3 | -9.4 | 1.01 | -0.79 | 1.35 | 16.2 |
<!-- endN: t3 -->

In the iphone_v2 FIT T2 rows the median APE of CV minus that of C2 is negative in the two bins below r = 0.15 (-4.1 and -1.9 points) and positive in all eight bins above; in the validation T2 rows it is negative in the four bins below r = 0.25 (-3.4, -3.8, -2.7 and -1.2), positive in the four bins from 0.25 to 0.7 (+4.5, +6.0, +8.3 and +8.5), -2.1 in [0.7, 1) and +7.3 above 1. In the lidar_v3b FIT T2 rows it is positive in all bins but [0.15, 0.2) (-0.6), and in both T0 sets it is positive in every bin.

## 6. T3b, bins not chosen by the planner

<!-- blockN: t3b_sigma -->
**T3b: the deciles of sigma of each set as bins** Medians over items; APE and signed errors in %, d_c, d_p and Delta in mm, Vt in mL.

**FIT T2 iphone_v2** (cells A_T2_ip, B_T2_ip; 1092 items, 388 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [1.69, 3.09) | 110 | 39 | 0 | 10.6 | 10.6 | 10.7 | 9.4 | +10.6 | +5.8 | 1.18 | 0.67 | 0.43 | 25.7 |
| D2 [3.09, 3.68) | 106 | 37 | 0 | 10.2 | 10.2 | 9.1 | 9.7 | +10.1 | +1.5 | 1.44 | 0.16 | 1.36 | 41.8 |
| D3 [3.68, 4.20) | 110 | 40 | 0 | 13.5 | 13.5 | 11.2 | 11.2 | +12.9 | +5.6 | 1.90 | 0.54 | 1.10 | 23.2 |
| D4 [4.20, 4.97) | 110 | 38 | 0 | 12.4 | 12.4 | 9.7 | 9.3 | +12.4 | -0.4 | 2.13 | -0.07 | 1.75 | 44.7 |
| D5 [4.97, 5.82) | 110 | 45 | 0 | 26.4 | 26.4 | 15.6 | 18.3 | +24.3 | +14.2 | 2.51 | 1.43 | 1.24 | 18.2 |
| D6 [5.82, 7.19) | 108 | 37 | 0 | 26.6 | 26.6 | 15.9 | 17.9 | +26.3 | +11.7 | 3.22 | 1.25 | 1.97 | 24.3 |
| D7 [7.19, 11.48) | 110 | 41 | 0 | 27.1 | 27.1 | 14.1 | 14.1 | +26.7 | +4.4 | 3.76 | 0.65 | 3.41 | 40.4 |
| D8 [11.48, 13.14) | 106 | 40 | 70 | 14.2 | 28.8 | 11.4 | 9.7 | +28.8 | +0.2 | 3.78 | 0.02 | 3.70 | 23.3 |
| D9 [13.14, 14.08) | 111 | 37 | 100 | 14.2 | 31.6 | 14.2 | 13.8 | +27.9 | +2.2 | 4.06 | 0.27 | 3.95 | 26.4 |
| D10 [14.08, 19.41] | 111 | 34 | 100 | 11.9 | 31.7 | 11.9 | 12.1 | +31.3 | -0.6 | 5.06 | -0.05 | 4.17 | 29.4 |

**FIT T2 lidar_v3b** (cells A_T2_v3b, B_T2_v3b; 1092 items, 388 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [1.71, 2.98) | 109 | 41 | 0 | 14.0 | 14.0 | 8.6 | 9.2 | -5.4 | +3.5 | -1.00 | 0.71 | -2.25 | 40.0 |
| D2 [2.98, 3.57) | 109 | 34 | 0 | 13.4 | 13.4 | 10.8 | 10.7 | -4.9 | +5.6 | -0.59 | 0.59 | -1.16 | 28.4 |
| D3 [3.57, 4.27) | 110 | 38 | 0 | 14.3 | 14.3 | 14.1 | 13.9 | +5.8 | +12.3 | 0.82 | 1.40 | -0.33 | 22.6 |
| D4 [4.27, 5.53) | 109 | 40 | 0 | 13.5 | 13.5 | 12.1 | 13.3 | +10.2 | +8.7 | 1.69 | 1.18 | 0.36 | 30.6 |
| D5 [5.53, 7.66) | 107 | 46 | 0 | 24.5 | 24.5 | 13.2 | 13.5 | +22.4 | +9.8 | 3.24 | 1.16 | 2.03 | 31.3 |
| D6 [7.66, 9.40) | 110 | 37 | 0 | 29.3 | 29.3 | 15.1 | 17.0 | +29.3 | +10.1 | 3.50 | 1.25 | 2.41 | 21.1 |
| D7 [9.40, 11.89) | 109 | 40 | 0 | 29.7 | 29.7 | 13.4 | 15.6 | +27.4 | +3.8 | 3.71 | 0.56 | 2.74 | 39.6 |
| D8 [11.89, 13.73) | 108 | 42 | 93 | 12.5 | 31.2 | 12.5 | 16.2 | +23.8 | +2.8 | 3.49 | 0.36 | 3.07 | 34.3 |
| D9 [13.73, 14.85) | 109 | 35 | 100 | 11.2 | 36.7 | 11.2 | 14.9 | +26.8 | +3.6 | 4.26 | 0.42 | 3.25 | 20.9 |
| D10 [14.85, 18.34] | 112 | 35 | 100 | 16.2 | 35.7 | 16.2 | 20.1 | +35.2 | +13.0 | 5.05 | 1.38 | 3.59 | 27.0 |

**FIT T0 iphone_v2** (cells B_T0_ip; 397 items, 118 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [2.00, 3.15) | 38 | 12 | 0 | 13.8 | 13.8 | 7.8 | 6.4 | +13.8 | +1.5 | 3.06 | 0.40 | 2.73 | 46.4 |
| D2 [3.15, 3.60) | 42 | 13 | 0 | 9.4 | 9.4 | 8.0 | 6.6 | +9.4 | -3.8 | 1.62 | -0.75 | 2.48 | 49.8 |
| D3 [3.60, 4.17) | 35 | 10 | 0 | 14.0 | 14.0 | 7.9 | 7.9 | +13.4 | -0.5 | 2.60 | -0.18 | 3.18 | 61.1 |
| D4 [4.17, 4.75) | 44 | 13 | 0 | 12.3 | 12.3 | 7.8 | 8.2 | +12.3 | -1.4 | 2.66 | -0.21 | 2.77 | 40.9 |
| D5 [4.75, 5.49) | 36 | 10 | 0 | 16.1 | 16.1 | 7.8 | 6.7 | +16.1 | -2.0 | 3.34 | -0.40 | 3.28 | 48.3 |
| D6 [5.49, 7.13) | 41 | 13 | 0 | 12.4 | 12.4 | 8.5 | 6.0 | +11.9 | -6.3 | 1.86 | -1.16 | 3.33 | 50.1 |
| D7 [7.13, 10.58) | 40 | 14 | 0 | 24.6 | 24.6 | 7.8 | 8.0 | +24.6 | +0.8 | 5.50 | 0.15 | 4.93 | 61.1 |
| D8 [10.58, 11.75) | 39 | 10 | 0 | 20.5 | 20.5 | 10.2 | 7.7 | +19.4 | -4.6 | 3.95 | -0.72 | 4.94 | 47.1 |
| D9 [11.75, 13.82) | 41 | 12 | 75 | 11.1 | 18.8 | 9.2 | 8.2 | +18.0 | -3.9 | 3.38 | -0.58 | 4.49 | 54.5 |
| D10 [13.82, 17.79] | 41 | 11 | 100 | 8.5 | 25.8 | 8.5 | 6.5 | +24.7 | -2.0 | 4.98 | -0.36 | 5.74 | 54.2 |

**FIT T0 lidar_v3b** (cells B_T0_v3b; 397 items, 118 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [1.63, 2.56) | 38 | 12 | 0 | 10.4 | 10.4 | 5.7 | 6.1 | -1.1 | +0.3 | -0.19 | 0.02 | -0.19 | 57.4 |
| D2 [2.56, 3.43) | 40 | 11 | 0 | 10.1 | 10.1 | 8.2 | 8.5 | +7.6 | +4.5 | 1.24 | 0.73 | 0.15 | 49.0 |
| D3 [3.43, 3.86) | 41 | 11 | 0 | 12.9 | 12.9 | 7.6 | 8.2 | +6.5 | -2.2 | 1.83 | -0.43 | 1.27 | 45.2 |
| D4 [3.86, 4.77) | 40 | 12 | 0 | 15.5 | 15.5 | 7.9 | 8.8 | +9.9 | -0.2 | 1.55 | -0.02 | 1.50 | 41.8 |
| D5 [4.77, 6.69) | 38 | 13 | 0 | 14.5 | 14.5 | 7.7 | 7.4 | +13.0 | -0.4 | 2.64 | -0.08 | 1.50 | 57.8 |
| D6 [6.69, 9.08) | 40 | 12 | 0 | 18.0 | 18.0 | 6.9 | 7.0 | +18.0 | +2.0 | 3.33 | 0.30 | 3.59 | 46.4 |
| D7 [9.08, 10.89) | 40 | 13 | 0 | 22.9 | 22.9 | 5.6 | 6.8 | +22.9 | +1.0 | 4.79 | 0.25 | 4.07 | 59.4 |
| D8 [10.89, 12.36) | 38 | 11 | 27 | 11.8 | 15.4 | 12.4 | 10.2 | +8.8 | -7.6 | 1.79 | -1.87 | 4.30 | 53.1 |
| D9 [12.36, 14.22) | 41 | 12 | 100 | 12.2 | 23.3 | 12.2 | 14.5 | +19.7 | +2.4 | 3.47 | 0.42 | 2.87 | 38.3 |
| D10 [14.22, 18.32] | 41 | 11 | 100 | 8.3 | 28.2 | 8.3 | 11.4 | +24.3 | +2.4 | 5.13 | 0.61 | 4.47 | 48.7 |

**validation T2** (cells C_T2_ip; 381 items, 95 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [1.97, 2.70) | 36 | 9 | 0 | 5.3 | 5.3 | 7.7 | 6.4 | -2.7 | -6.9 | -0.45 | -1.03 | 0.99 | 34.2 |
| D2 [2.70, 3.32) | 38 | 9 | 0 | 7.1 | 7.1 | 10.6 | 9.1 | -0.6 | -5.0 | -0.09 | -0.90 | 1.10 | 34.8 |
| D3 [3.32, 3.66) | 39 | 10 | 0 | 4.2 | 4.2 | 10.6 | 8.2 | +0.5 | -7.1 | 0.09 | -1.12 | 1.35 | 35.1 |
| D4 [3.66, 4.10) | 35 | 10 | 0 | 7.8 | 7.8 | 5.5 | 5.2 | +7.8 | -4.0 | 1.45 | -0.75 | 1.61 | 34.7 |
| D5 [4.10, 4.90) | 40 | 9 | 0 | 6.2 | 6.2 | 10.6 | 9.0 | +4.1 | -7.8 | 0.75 | -1.28 | 2.52 | 33.0 |
| D6 [4.90, 6.08) | 37 | 9 | 0 | 11.3 | 11.3 | 7.7 | 7.1 | +11.3 | -6.3 | 1.77 | -1.31 | 3.10 | 33.3 |
| D7 [6.08, 10.52) | 40 | 10 | 0 | 13.6 | 13.6 | 4.5 | 6.4 | +12.1 | -3.2 | 2.20 | -0.55 | 2.99 | 34.9 |
| D8 [10.52, 13.17) | 39 | 11 | 36 | 14.5 | 15.4 | 14.3 | 9.5 | +15.0 | -12.4 | 3.12 | -2.70 | 5.66 | 32.7 |
| D9 [13.17, 13.80) | 34 | 8 | 100 | 11.3 | 17.7 | 11.3 | 6.5 | +16.1 | -8.6 | 3.45 | -1.85 | 4.98 | 39.5 |
| D10 [13.80, 16.55] | 43 | 10 | 100 | 11.0 | 19.4 | 11.0 | 6.0 | +19.2 | -7.6 | 3.78 | -1.70 | 5.77 | 35.0 |

**validation repeats** (cells C_R2_ip, C_R3_ip; 743 items, 186 plates)

| decile of sigma (mm) | items | plates | plane % | APE R0 | APE CV | APE C2 | APE C1 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [1.91, 2.76) | 72 | 19 | 0 | 6.5 | 6.5 | 11.0 | 9.9 | -3.6 | -7.6 | -0.56 | -1.74 | 0.89 | 32.7 |
| D2 [2.76, 3.39) | 77 | 18 | 0 | 7.2 | 7.2 | 9.3 | 8.6 | +2.3 | -5.1 | 0.38 | -0.73 | 1.13 | 36.6 |
| D3 [3.39, 3.77) | 69 | 21 | 0 | 4.7 | 4.7 | 10.8 | 8.5 | +0.4 | -7.5 | 0.05 | -1.28 | 1.62 | 35.0 |
| D4 [3.77, 4.24) | 77 | 19 | 0 | 6.5 | 6.5 | 7.6 | 6.8 | +5.2 | -6.1 | 1.01 | -1.18 | 2.09 | 34.3 |
| D5 [4.24, 5.19) | 72 | 18 | 0 | 9.5 | 9.5 | 8.1 | 7.6 | +9.2 | -3.9 | 1.66 | -0.73 | 2.34 | 35.3 |
| D6 [5.19, 6.40) | 79 | 19 | 0 | 11.1 | 11.1 | 6.2 | 5.8 | +10.2 | -2.7 | 1.74 | -0.63 | 2.52 | 35.0 |
| D7 [6.40, 10.45) | 74 | 18 | 0 | 16.0 | 16.0 | 11.1 | 11.0 | +13.8 | -5.5 | 2.31 | -1.12 | 3.37 | 34.1 |
| D8 [10.45, 12.32) | 73 | 18 | 22 | 12.6 | 13.1 | 11.6 | 8.0 | +12.2 | -9.7 | 2.20 | -1.64 | 4.42 | 33.5 |
| D9 [12.32, 14.35) | 75 | 20 | 100 | 12.3 | 16.6 | 12.3 | 7.6 | +15.5 | -8.9 | 3.12 | -1.50 | 4.74 | 35.6 |
| D10 [14.35, 15.94] | 75 | 16 | 100 | 11.6 | 18.8 | 11.6 | 8.4 | +18.7 | -9.4 | 4.03 | -1.83 | 5.82 | 32.7 |
<!-- endN: t3b_sigma -->

In the deciles of sigma the median d_c of FIT T2 iphone_v2 rises at every step from 1.18 mm (D1) to 5.06 mm (D10), against 1.20 and 4.23 mm in the first and last hand-chosen bins of T2, and its median d_p stays between -0.07 and 1.43 mm; in the three top deciles d_c is 3.78, 4.06 and 5.06 mm, a rise that the single bin from 12 mm up of T2 does not show.

<!-- blockN: t3b_r -->
**T3b: the deciles of r of each set as bins (sigma and h in mm)** Medians over items; APE and signed errors in %, d_c, d_p and Delta in mm, Vt in mL.

**FIT T2 iphone_v2** (cells A_T2_ip, B_T2_ip; 1092 items, 388 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.060, 0.151) | 110 | 73 | 0 | 3.09 | 26.4 | 5.4 | 5.4 | 8.7 | 7.1 | -3.3 | +3.0 | -5.4 | 0.76 | -1.45 | 1.80 | 112.3 |
| D2 [0.151, 0.195) | 109 | 75 | 0 | 3.91 | 22.7 | 10.2 | 10.2 | 8.5 | 7.5 | +1.7 | +9.3 | +0.3 | 1.65 | 0.05 | 1.55 | 56.8 |
| D3 [0.195, 0.247) | 109 | 87 | 0 | 3.92 | 18.0 | 13.3 | 13.3 | 10.3 | 10.9 | +3.0 | +13.3 | +6.6 | 1.87 | 1.00 | 1.19 | 33.3 |
| D4 [0.247, 0.307) | 109 | 91 | 3 | 4.92 | 18.4 | 22.3 | 22.4 | 15.0 | 15.6 | +7.5 | +22.3 | +7.6 | 3.06 | 1.19 | 1.97 | 28.3 |
| D5 [0.307, 0.401) | 109 | 94 | 7 | 5.71 | 15.9 | 22.2 | 25.4 | 13.4 | 12.6 | +12.1 | +23.3 | +7.9 | 3.44 | 1.03 | 1.71 | 23.9 |
| D6 [0.401, 0.493) | 109 | 90 | 12 | 6.72 | 15.0 | 23.4 | 25.6 | 13.8 | 13.6 | +11.9 | +25.6 | +5.7 | 3.24 | 0.63 | 2.16 | 25.8 |
| D7 [0.493, 0.616) | 109 | 81 | 41 | 11.58 | 20.5 | 15.6 | 27.4 | 11.3 | 9.6 | +16.1 | +26.8 | -1.1 | 4.31 | -0.17 | 4.31 | 35.8 |
| D8 [0.616, 0.795) | 109 | 86 | 52 | 12.24 | 17.4 | 18.3 | 35.4 | 15.5 | 19.5 | +19.9 | +34.5 | +7.8 | 4.18 | 0.65 | 3.83 | 21.7 |
| D9 [0.795, 1.114) | 109 | 83 | 69 | 12.85 | 13.2 | 13.8 | 35.5 | 12.7 | 14.5 | +22.9 | +35.5 | +5.0 | 3.45 | 0.56 | 2.81 | 19.3 |
| D10 [1.114, 4.051] | 110 | 67 | 78 | 13.72 | 8.7 | 24.5 | 30.2 | 24.3 | 24.2 | +5.9 | +29.3 | +13.5 | 2.15 | 0.99 | 1.00 | 14.2 |

**FIT T2 lidar_v3b** (cells A_T2_v3b, B_T2_v3b; 1092 items, 388 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.047, 0.150) | 110 | 70 | 0 | 2.81 | 26.0 | 7.5 | 7.5 | 5.9 | 5.3 | +1.6 | -1.4 | -0.2 | -0.32 | -0.05 | -0.29 | 104.2 |
| D2 [0.150, 0.209) | 109 | 76 | 0 | 3.55 | 19.7 | 10.7 | 10.7 | 9.9 | 9.6 | +0.9 | +3.5 | +6.0 | 0.54 | 1.01 | -0.83 | 45.2 |
| D3 [0.209, 0.268) | 109 | 86 | 0 | 4.14 | 18.0 | 15.1 | 15.1 | 12.9 | 12.5 | +2.2 | +6.7 | +6.9 | 1.22 | 0.84 | -0.31 | 30.6 |
| D4 [0.268, 0.349) | 109 | 89 | 2 | 4.75 | 16.1 | 18.1 | 18.1 | 11.1 | 12.1 | +7.0 | +12.2 | +6.9 | 1.43 | 0.94 | 0.33 | 25.3 |
| D5 [0.349, 0.446) | 109 | 92 | 12 | 7.55 | 18.5 | 24.3 | 25.4 | 13.3 | 14.9 | +12.0 | +21.7 | +9.1 | 3.83 | 1.07 | 2.59 | 37.9 |
| D6 [0.446, 0.568) | 109 | 93 | 23 | 9.49 | 19.0 | 20.5 | 27.9 | 12.4 | 15.6 | +15.5 | +25.6 | +8.0 | 3.90 | 0.95 | 2.97 | 35.8 |
| D7 [0.568, 0.691) | 109 | 87 | 49 | 12.02 | 18.6 | 19.5 | 31.1 | 14.7 | 16.8 | +16.4 | +29.7 | +8.1 | 4.32 | 1.16 | 3.15 | 34.1 |
| D8 [0.691, 0.889) | 109 | 85 | 61 | 13.25 | 16.1 | 20.0 | 39.9 | 14.1 | 20.4 | +25.8 | +38.0 | +11.7 | 4.10 | 1.16 | 3.10 | 21.7 |
| D9 [0.889, 1.286) | 109 | 88 | 68 | 13.77 | 12.8 | 17.3 | 31.3 | 17.3 | 19.1 | +14.0 | +30.6 | +6.9 | 2.88 | 0.75 | 2.38 | 18.5 |
| D10 [1.286, 5.366] | 110 | 69 | 68 | 14.15 | 7.3 | 27.4 | 42.2 | 28.9 | 30.2 | +13.3 | +31.5 | +15.3 | 1.92 | 1.05 | 0.82 | 12.2 |

**FIT T0 iphone_v2** (cells B_T0_ip; 397 items, 118 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.053, 0.114) | 40 | 25 | 0 | 2.95 | 32.7 | 8.6 | 8.6 | 7.8 | 6.1 | +0.8 | +8.6 | -5.7 | 3.17 | -1.67 | 4.02 | 147.0 |
| D2 [0.114, 0.145) | 40 | 28 | 0 | 3.60 | 28.5 | 11.4 | 11.4 | 7.8 | 6.0 | +3.6 | +11.4 | -3.9 | 2.54 | -1.30 | 3.84 | 64.6 |
| D3 [0.145, 0.184) | 39 | 30 | 0 | 4.17 | 26.7 | 15.2 | 15.2 | 7.5 | 4.3 | +7.7 | +15.2 | -2.4 | 3.60 | -0.46 | 3.67 | 57.8 |
| D4 [0.184, 0.225) | 40 | 30 | 3 | 4.64 | 23.0 | 13.2 | 13.2 | 7.8 | 5.8 | +5.4 | +13.2 | -3.1 | 2.93 | -0.49 | 2.87 | 54.5 |
| D5 [0.225, 0.281) | 39 | 27 | 4 | 5.08 | 20.0 | 17.0 | 17.0 | 10.3 | 11.4 | +6.8 | +17.0 | +4.1 | 2.65 | 0.59 | 2.40 | 31.2 |
| D6 [0.281, 0.370) | 40 | 33 | 0 | 6.19 | 18.7 | 18.4 | 18.4 | 5.1 | 5.2 | +13.3 | +18.4 | 0.0 | 3.26 | 0.00 | 3.12 | 36.2 |
| D7 [0.370, 0.434) | 40 | 27 | 11 | 10.58 | 25.6 | 18.5 | 19.4 | 10.6 | 7.8 | +8.8 | +19.4 | -2.5 | 5.21 | -0.48 | 5.79 | 54.6 |
| D8 [0.434, 0.525) | 39 | 31 | 35 | 11.71 | 24.8 | 9.2 | 17.4 | 9.7 | 7.0 | +7.7 | +17.4 | -7.1 | 4.23 | -0.98 | 5.39 | 71.2 |
| D9 [0.525, 0.767) | 40 | 33 | 45 | 12.34 | 20.5 | 14.5 | 18.1 | 7.7 | 9.1 | +10.3 | +18.1 | -0.6 | 3.56 | -0.05 | 4.40 | 43.1 |
| D10 [0.767, 2.078] | 40 | 25 | 60 | 12.61 | 11.6 | 13.1 | 22.6 | 11.4 | 15.6 | +11.2 | +16.2 | +0.8 | 1.62 | 0.08 | 1.25 | 18.3 |

**FIT T0 lidar_v3b** (cells B_T0_v3b; 397 items, 118 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.039, 0.104) | 40 | 22 | 0 | 2.36 | 30.0 | 11.2 | 11.2 | 5.2 | 5.4 | +5.9 | +6.0 | -0.8 | 2.17 | -0.28 | 1.63 | 94.9 |
| D2 [0.104, 0.142) | 40 | 32 | 0 | 3.44 | 28.0 | 10.1 | 10.1 | 4.8 | 4.1 | +5.3 | +8.6 | -1.5 | 1.96 | -0.43 | 1.95 | 70.1 |
| D3 [0.142, 0.181) | 39 | 28 | 0 | 3.77 | 24.0 | 11.7 | 11.7 | 8.2 | 9.7 | +3.4 | +10.4 | +5.2 | 1.97 | 0.57 | 1.69 | 45.2 |
| D4 [0.181, 0.241) | 40 | 33 | 0 | 4.11 | 19.7 | 16.4 | 16.4 | 10.3 | 10.1 | +6.0 | +8.7 | +1.9 | 1.37 | 0.61 | 0.89 | 46.9 |
| D5 [0.241, 0.316) | 39 | 28 | 7 | 5.67 | 21.2 | 15.6 | 15.7 | 6.3 | 7.3 | +9.4 | +14.0 | +0.8 | 2.66 | 0.20 | 1.90 | 42.6 |
| D6 [0.316, 0.413) | 40 | 33 | 6 | 7.80 | 22.3 | 21.0 | 21.2 | 8.1 | 8.0 | +13.1 | +20.4 | +2.0 | 3.35 | 0.30 | 3.26 | 49.4 |
| D7 [0.413, 0.485) | 40 | 29 | 24 | 11.07 | 23.7 | 13.7 | 16.3 | 5.1 | 4.8 | +11.2 | +16.2 | -1.9 | 3.65 | -0.43 | 4.32 | 60.8 |
| D8 [0.485, 0.582) | 39 | 33 | 39 | 11.63 | 21.0 | 12.2 | 23.4 | 8.3 | 10.1 | +15.1 | +23.3 | +4.3 | 4.89 | 0.62 | 3.76 | 46.5 |
| D9 [0.582, 0.854) | 40 | 28 | 64 | 13.67 | 19.3 | 13.5 | 25.6 | 12.5 | 15.9 | +13.1 | +22.1 | +1.2 | 3.66 | 0.22 | 3.40 | 43.4 |
| D10 [0.854, 3.175] | 40 | 25 | 76 | 13.69 | 10.8 | 18.5 | 23.8 | 19.1 | 21.2 | +4.7 | +7.2 | -3.9 | 0.63 | -0.38 | 0.80 | 18.1 |

**validation T2** (cells C_T2_ip; 381 items, 95 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.073, 0.125) | 38 | 17 | 0 | 2.27 | 23.3 | 5.1 | 5.1 | 7.7 | 6.5 | -2.6 | -2.8 | -7.3 | -0.69 | -1.67 | 1.20 | 43.1 |
| D2 [0.125, 0.160) | 38 | 28 | 0 | 3.34 | 22.2 | 4.8 | 4.8 | 10.6 | 9.3 | -5.8 | -1.0 | -10.3 | -0.33 | -2.29 | 1.66 | 40.2 |
| D3 [0.160, 0.192) | 38 | 30 | 0 | 3.49 | 20.2 | 4.7 | 4.7 | 6.9 | 4.6 | -2.2 | +3.4 | -3.9 | 0.75 | -0.90 | 1.78 | 36.7 |
| D4 [0.192, 0.224) | 38 | 27 | 0 | 4.06 | 19.2 | 8.6 | 8.6 | 8.9 | 7.4 | -0.3 | +7.6 | -4.8 | 1.60 | -0.92 | 1.80 | 34.9 |
| D5 [0.224, 0.268) | 38 | 26 | 0 | 4.38 | 18.0 | 8.5 | 8.5 | 9.3 | 8.1 | -0.9 | +8.5 | -6.7 | 1.28 | -1.26 | 2.52 | 33.1 |
| D6 [0.268, 0.370) | 38 | 29 | 3 | 5.66 | 18.0 | 13.5 | 13.6 | 7.3 | 6.2 | +6.3 | +13.6 | -2.9 | 1.83 | -0.40 | 2.26 | 30.1 |
| D7 [0.370, 0.475) | 38 | 31 | 23 | 7.34 | 17.6 | 15.1 | 17.7 | 10.2 | 8.1 | +7.5 | +17.7 | -4.4 | 3.17 | -0.66 | 2.85 | 33.1 |
| D8 [0.475, 0.634) | 38 | 28 | 50 | 12.40 | 21.9 | 12.8 | 19.8 | 10.0 | 5.4 | +9.7 | +19.4 | -8.7 | 3.97 | -2.22 | 6.30 | 61.8 |
| D9 [0.634, 0.845) | 38 | 22 | 68 | 13.49 | 18.1 | 11.8 | 17.7 | 12.5 | 7.5 | +5.2 | +16.6 | -11.4 | 3.30 | -1.81 | 5.16 | 33.8 |
| D10 [0.845, 3.292] | 39 | 21 | 71 | 13.69 | 12.5 | 12.3 | 16.9 | 15.9 | 13.9 | +1.0 | +6.5 | -5.3 | 1.10 | -0.45 | 1.74 | 26.6 |

**validation repeats** (cells C_R2_ip, C_R3_ip; 743 items, 186 plates)

| decile of r | items | plates | plane % | sigma | h | APE R0 | APE CV | APE C2 | APE C1 | CV - C2 | signed CV | signed C2 | d_c | d_p | Delta | Vt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 [0.071, 0.130) | 75 | 37 | 0 | 2.71 | 25.7 | 5.4 | 5.4 | 9.2 | 8.0 | -3.8 | -3.1 | -8.0 | -0.78 | -2.20 | 1.44 | 68.7 |
| D2 [0.130, 0.165) | 74 | 55 | 0 | 3.31 | 21.9 | 4.5 | 4.5 | 9.7 | 7.9 | -5.2 | +0.1 | -8.7 | 0.01 | -1.83 | 1.67 | 40.2 |
| D3 [0.165, 0.192) | 74 | 58 | 0 | 3.59 | 20.9 | 6.6 | 6.6 | 8.4 | 6.6 | -1.8 | +4.7 | -6.5 | 1.01 | -1.17 | 1.93 | 35.4 |
| D4 [0.192, 0.227) | 74 | 55 | 0 | 3.96 | 19.1 | 6.7 | 6.7 | 10.2 | 8.4 | -3.5 | +6.3 | -6.1 | 1.32 | -1.22 | 2.09 | 34.0 |
| D5 [0.227, 0.293) | 74 | 58 | 0 | 4.50 | 18.8 | 9.5 | 9.5 | 7.5 | 6.4 | +2.0 | +9.5 | -5.1 | 1.52 | -0.75 | 2.28 | 34.0 |
| D6 [0.293, 0.389) | 75 | 58 | 2 | 5.66 | 16.2 | 14.4 | 14.5 | 7.6 | 8.5 | +6.9 | +14.4 | +0.2 | 2.00 | 0.03 | 2.14 | 31.8 |
| D7 [0.389, 0.500) | 74 | 54 | 33 | 10.07 | 23.0 | 14.9 | 17.1 | 10.4 | 8.6 | +6.7 | +17.1 | -7.6 | 3.06 | -1.13 | 5.09 | 61.2 |
| D8 [0.500, 0.645) | 74 | 57 | 40 | 11.53 | 19.9 | 11.1 | 17.2 | 11.5 | 7.7 | +5.7 | +15.9 | -10.6 | 2.91 | -2.00 | 5.20 | 34.4 |
| D9 [0.645, 0.819) | 74 | 50 | 58 | 12.99 | 18.4 | 11.0 | 18.0 | 9.4 | 8.1 | +8.6 | +18.0 | -7.2 | 2.78 | -1.37 | 4.36 | 31.9 |
| D10 [0.819, 4.114] | 75 | 46 | 72 | 13.96 | 12.5 | 15.3 | 13.1 | 16.2 | 12.8 | -3.1 | +10.8 | -11.0 | 1.38 | -1.32 | 1.91 | 27.4 |
<!-- endN: t3b_r -->

In the deciles of r the median APE of CV minus that of C2 is -3.3 in the first decile of FIT T2 iphone_v2 (r from 0.060 to 0.151) and positive from the second decile on (+1.7 to +22.9 points); in the validation T2 rows it is negative in the first five deciles (r below 0.268) and positive from the sixth on (+1.0 to +9.7 points), and in the lidar_v3b FIT T2 rows it is positive in every decile (+0.9 to +25.8 points).

## 7. T4, headroom

<!-- blockN: t4 -->
**T4: headroom, in sample by construction.** Median APE (%) over all items of the set when each item takes, inside its bin, the arm of CV, C2, C1 with the lowest median APE of that bin, next to the median APE of the four fixed arms; gain = the lowest fixed median among CV, C2, C1 minus the median with the picks, in points. This is not an estimator.

| set | items | plates | R0 | CV | C2 | C1 | lowest of CV, C2, C1 | sigma bins of T2: median | gain | r bins of T3: median | gain | deciles of sigma: median | gain | deciles of r: median | gain | bins used (few) per slicing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FIT T2 iphone_v2 | 1092 | 388 | 15.1 | 20.7 | 12.5 | 12.2 | 12.2 (C1) | 12.3 | -0.1 | 11.8 | +0.4 | 12.2 | 0.0 | 11.4 | +0.8 | 7 (0) / 10 (0) / 10 (0) / 10 (0) |
| FIT T2 lidar_v3b | 1092 | 388 | 16.9 | 22.0 | 12.7 | 14.1 | 12.7 (C2) | 12.7 | +0.1 | 12.7 | 0.0 | 12.6 | +0.1 | 12.7 | 0.0 | 7 (0) / 10 (0) / 10 (0) / 10 (0) |
| validation T2 | 381 | 95 | 9.2 | 10.5 | 9.4 | 7.5 | 7.5 (C1) | 6.3 | +1.3 | 6.6 | +0.9 | 6.2 | +1.3 | 6.6 | +1.0 | 7 (0) / 10 (0) / 10 (0) / 10 (0) |

**Arm picked in each bin (bins in order, as in T2 and T3; deciles from the lowest)**

| set | slicing | picks |
|---|---|---|
| FIT T2 iphone_v2 | sigma bins of T2 | C1 C2 C2 C2 C1 C1 C1 |
| FIT T2 iphone_v2 | r bins of T3 | CV CV C1 C2 C1 C2 C2 C1 C2 C2 |
| FIT T2 iphone_v2 | deciles of sigma | C1 C2 C2 C1 C2 C2 C2 C1 C1 C2 |
| FIT T2 iphone_v2 | deciles of r | CV C1 C2 C2 C1 C1 C1 C2 C2 C1 |
| FIT T2 lidar_v3b | sigma bins of T2 | C1 C2 C2 C2 C2 C2 C2 |
| FIT T2 lidar_v3b | r bins of T3 | C2 C1 C1 C2 C2 C2 C2 C2 C2 C2 |
| FIT T2 lidar_v3b | deciles of sigma | C2 C1 C1 C2 C2 C2 C2 C2 C2 C2 |
| FIT T2 lidar_v3b | deciles of r | C1 C1 C1 C2 C2 C2 C2 C2 C2 C2 |
| validation T2 | sigma bins of T2 | CV CV C1 C2 C2 C1 C1 |
| validation T2 | r bins of T3 | CV CV CV CV C1 C1 C1 C1 C1 C2 |
| validation T2 | deciles of sigma | CV CV CV C1 CV C1 C2 C1 C1 C1 |
| validation T2 | deciles of r | CV CV C1 C1 C1 C1 C1 C1 C1 C1 |
<!-- endN: t4 -->

The in-sample gain of the picks over the lowest fixed arm among CV, C2 and C1 is between -0.1 and +0.8 points in FIT T2 iphone_v2 (-0.1, +0.4, 0.0 and +0.8 for the four slicings), between 0.0 and +0.1 in FIT T2 lidar_v3b and between +0.9 and +1.3 in validation T2. The lowest fixed arm is C1 in FIT T2 iphone_v2 (12.2 %) and in validation T2 (7.5 %) and C2 in FIT T2 lidar_v3b (12.7 %), against R0 at 15.1, 16.9 and 9.2 %.

## 8. T5, slope

<!-- blockN: t5 -->
**T5: Theil-Sen slope of d_c, d_p and Delta on sigma over the items with sigma below 12 mm**, interval from 2000 replicates over scene clusters, seed 20261207.

| set | quantity | items (sigma < 12 mm) | plates | scenes | pairs | slope (mm per mm) | 95 % interval (scene clusters) |
|---|---|---|---|---|---|---|---|
| FIT T2 iphone_v2 | d_c | 795 | 289 | 289 | 314692 | 0.405 | [0.304, 0.507] |
| FIT T2 iphone_v2 | d_p | 795 | 289 | 289 | 314692 | -0.007 | [-0.105, 0.103] |
| FIT T2 iphone_v2 | Delta | 795 | 289 | 289 | 314692 | 0.379 | [0.290, 0.468] |
| FIT T2 lidar_v3b | d_c | 767 | 279 | 279 | 292870 | 0.696 | [0.581, 0.807] |
| FIT T2 lidar_v3b | d_p | 767 | 279 | 279 | 292870 | 0.001 | [-0.092, 0.088] |
| FIT T2 lidar_v3b | Delta | 767 | 279 | 279 | 292870 | 0.688 | [0.611, 0.765] |
| FIT T0 iphone_v2 | d_c | 325 | 98 | 98 | 52229 | 0.231 | [0.072, 0.406] |
| FIT T0 iphone_v2 | d_p | 325 | 98 | 98 | 52229 | -0.098 | [-0.211, 0.016] |
| FIT T0 iphone_v2 | Delta | 325 | 98 | 98 | 52229 | 0.311 | [0.187, 0.432] |
| FIT T0 lidar_v3b | d_c | 302 | 92 | 92 | 45066 | 0.437 | [0.272, 0.610] |
| FIT T0 lidar_v3b | d_p | 302 | 92 | 92 | 45066 | -0.106 | [-0.210, 0.002] |
| FIT T0 lidar_v3b | Delta | 302 | 92 | 92 | 45066 | 0.525 | [0.421, 0.635] |
| validation T2 | d_c | 289 | 73 | 73 | 41153 | 0.480 | [0.361, 0.616] |
| validation T2 | d_p | 289 | 73 | 73 | 41153 | -0.070 | [-0.198, 0.062] |
| validation T2 | Delta | 289 | 73 | 73 | 41153 | 0.539 | [0.468, 0.620] |
| validation repeats | d_c | 577 | 146 | 84 | 165248 | 0.395 | [0.269, 0.536] |
| validation repeats | d_p | 577 | 146 | 84 | 165248 | -0.016 | [-0.116, 0.092] |
| validation repeats | Delta | 577 | 146 | 84 | 165248 | 0.401 | [0.322, 0.480] |
<!-- endN: t5 -->

The Theil-Sen slope of d_c on sigma is between 0.231 and 0.696 mm per mm in the six sets and the lower end of each interval is above 0 (the smallest is 0.072); the slope of d_p is between -0.106 and 0.001 and every one of its six intervals contains 0, and the slope of Delta is between 0.311 and 0.688.

## 9. T6, the real scans

<!-- blockN: t6_cells -->
**T6: the four real item-scan cells** (sigma and h in mm, A in cm^2, Delta = 10 (Vc - Vp) / A, d_c and d_p with the weighed truth, all in mm). The simulated numbers are over the iphone_v2 items of 60 mL and above (rows outside HOLD of the sets A, B, C, every capture) whose sigma lies within 0.3 mm of the scan's sigma.

| scan | item | sigma | h | A | Delta | sim Delta: median [Q1, Q3] | d_c | sim d_c: median [Q1, Q3] | d_p | sim d_p: median [Q1, Q3] | sim items | sim plates |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 2.30 | 31.6 | 33.0 | 1.05 | 1.71 [0.86, 2.49] | 2.51 | 0.25 [-0.68, 1.43] | 1.46 | -1.29 [-2.68, 0.21] | 39 | 36 |
| 20261017_212836 | sweet potato | 2.30 | 41.4 | 67.0 | 1.54 | 1.71 [0.86, 2.49] | 0.90 | 0.25 [-0.68, 1.43] | -0.65 | -1.29 [-2.68, 0.21] | 39 | 36 |
| 20261017_213105 | kiwi | 4.49 | 26.9 | 32.8 | 2.99 | 2.79 [1.77, 4.29] | -0.14 | 1.42 [-0.17, 2.64] | -3.13 | -1.37 [-3.24, -0.43] | 80 | 57 |
| 20261017_213105 | sweet potato | 4.49 | 35.6 | 67.6 | 4.07 | 2.79 [1.77, 4.29] | -0.48 | 1.42 [-0.17, 2.64] | -4.55 | -1.37 [-3.24, -0.43] | 80 | 57 |
<!-- endN: t6_cells -->

In the scan with sigma 2.30 the Delta of the two items (1.05 and 1.54 mm) lies inside the simulated quartiles [0.86, 2.49] around the median 1.71 mm, and in the scan with sigma 4.49 the Delta of the two items (2.99 and 4.07 mm) lies inside [1.77, 4.29] around 2.79 mm. The d_c and d_p of both items of the first scan (kiwi 2.51 and 1.46 mm, sweet potato 0.90 and -0.65 mm) are above the simulated medians (0.25 and -1.29 mm) and those of both items of the second scan (kiwi -0.14 and -3.13 mm, sweet potato -0.48 and -4.55 mm) are below theirs (1.42 and -1.37 mm).

<!-- blockN: t6_shift -->
**T6: how far each real scan as a whole sits above (+) or below (-) the simulation, in mm** (the mean over its two items minus the simulated median; the Delta column is an addition of the worker).

| scan | sigma | items | real mean d_c | sim median d_c | d_c shift | real mean d_p | sim median d_p | d_p shift | real mean Delta | sim median Delta | Delta shift | sim items |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | 2.30 | 2 | 1.70 | 0.25 | +1.45 | 0.41 | -1.29 | +1.70 | 1.30 | 1.71 | -0.42 | 39 |
| 20261017_213105 | 4.49 | 2 | -0.31 | 1.42 | -1.73 | -3.84 | -1.37 | -2.47 | 3.53 | 2.79 | +0.74 | 80 |
<!-- endN: t6_shift -->

As a whole the first scan sits above the simulated median by 1.45 mm in d_c and 1.70 mm in d_p and the second scan below it by 1.73 and 2.47 mm, while the Delta shift is -0.42 mm for the first scan and +0.74 mm for the second.

<!-- blockN: t6_chain -->
**T6: the same two scans under the chain's own masks, both orders** (the file's sigma, Delta from its carve and plane volumes, the three errors as the file gives them, signed, in %; the simulated Delta in the window around the row's own sigma is an addition of the worker).

| order | scan | item | sigma | h | A | Delta | sim Delta: median [Q1, Q3] | sim items | err stock % | err carve % | err plane % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| automatic | 20261017_212836 | kiwi | 2.25 | 31.6 | 33.7 | 1.55 | 1.52 [0.54, 1.98] | 33 | +12.3 | +12.3 | +6.6 |
| automatic | 20261017_212836 | sweet potato | 2.25 | 40.2 | 67.8 | 1.66 | 1.52 [0.54, 1.98] | 33 | +4.0 | +4.0 | -0.4 |
| automatic | 20261017_213105 | kiwi | 4.39 | 26.3 | 30.9 | 1.86 | 2.84 [1.77, 4.11] | 88 | -13.2 | -13.2 | -19.6 |
| automatic | 20261017_213105 | sweet potato | 4.39 | 35.5 | 63.7 | 3.96 | 2.84 [1.77, 4.11] | 88 | -11.0 | -11.0 | -21.0 |
| masks-first | 20261017_212836 | kiwi | 2.30 | 31.6 | 33.0 | 1.58 | 1.71 [0.86, 2.49] | 39 | +11.2 | +11.2 | +5.4 |
| masks-first | 20261017_212836 | sweet potato | 2.30 | 41.3 | 66.9 | 1.67 | 1.71 [0.86, 2.49] | 39 | +3.0 | +3.0 | -1.5 |
| masks-first | 20261017_213105 | kiwi | 4.50 | 27.0 | 32.8 | 3.02 | 2.78 [1.71, 4.38] | 75 | -0.3 | -0.3 | -11.2 |
| masks-first | 20261017_213105 | sweet potato | 4.50 | 35.6 | 67.8 | 4.05 | 2.78 [1.71, 4.38] | 75 | -1.1 | -1.1 | -12.0 |
<!-- endN: t6_chain -->

The Delta of the eight chain-mask rows lies between 1.55 and 4.05 mm and inside the simulated quartiles of its own window in all eight; the carve error is positive in the four rows of the first scan (+12.3, +4.0, +11.2 and +3.0 %) and negative in the four rows of the second (-13.2, -11.0, -0.3 and -1.1 %).

## 10. Reproduce

From the root of the repository, with plain `python3` (pandas, numpy and scipy are in the user site). The tool refuses to start if `pipeline/tools/fullplates_noise.py` or `pipeline/tests/test_fullplates_noise.py` has uncommitted changes, so the committed tool is the one that ran; `SOURCES.json` records the git head, the sha256 of both files and of every input and output.

```
python3 pipeline/tools/fullplates_noise.py run      # tables, SOURCES.json, NOISE_TABLES.md; pastes the blocks into this document (a few seconds)
python3 pipeline/tools/fullplates_noise.py check    # the note's bytes, the pasted blocks, the numbers of the sentences against the blocks
cd pipeline && python3 -m pytest tests/test_fullplates_noise.py tests/test_fullplates_noise_data.py -q
python3 pipeline/tools/fullplates_noise_mutants.py  # deliberate defects of the tool against the unit tests -> results/fullplates/noise/mutants.json (about 20 s)
# environment of the committed run: sliger, python 3.10.12, numpy 2.2.6, pandas 2.3.3, scipy 1.15.3
```

The unit tests use hand-made rows only, and `mutants.json` records how many deliberate defects of the tool they catch (it names the sha256 of the tool and of the tests, which are those of `SOURCES.json`); the data tests rebuild every table from the rows file with plain pandas, numpy and scipy (groupby, pd.cut, np.quantile, scipy.stats.theilslopes) and check the sentences of this document against the CSV files.

## 11. Limits

* In sample. Every number describes the rows that were read. Nothing is fitted on one set and scored on another; T4 picks the arm inside the items it scores, so it is an upper bound and its gain can be negative, as it is for the sigma bins of FIT T2 iphone_v2.
* The bins of T2 and T3 were chosen by hand by the planner after looking at these rows with other bins (0.5 of the note). T3b repeats both tables with deciles and T5 uses no bins, but the edges still decide which items share a line, and the deciles differ from set to set.
* Items of one plate share sigma, so a sigma bin holds whole plates and its items are not independent; only T5 has an interval (scene clusters), the other tables have none. Lines with fewer than 5 items are marked "few" and are read as they are.
* Two real scans (two foods each, four cells) carry T6. The sigma of the real cells is the `sigma_mm` of the files; this document assumes it is the same quantity as the `dual_sigma_mm` of the simulated rows. The simulated reference is matched on sigma alone within 0.3 mm (39 and 80 items, from 36 and 57 plates), and nothing else of the scans is matched. The truth of the real cells is a weighed volume, that of the simulated rows comes from the simulator. The chain-mask rows are the same two scans again, not new data.
* The simulated rows use the true masks, so they show the estimators alone; the chain's own masks exist only for the two real scans, and the simulated plates are simulated scans.
* Stage 1 states that three of the five thin families are HOLD families. They are not in these rows, so the band below 10 mL of T1 is the band of the FIT rows only; no HOLD row and no row of the older development plates was read.
* The plates with sigma at or above 12 mm are on the plane path, where R0 equals C2, so the carve column of those bins is the forced carve outside the gate's own domain, and T5 leaves those plates out by design.
* Medians only: the tables do not show spread (quartiles appear only in T6), means or tails, and d_c, d_p and Delta are signed.
* This document proposes no arm, rule or parameter; the planner's reading follows as its own dated section.

## 12. Planner's reading (2026-12-06 22:43 CST; written after sections 1 to 11 were committed; the worker's text above is not edited)

1. **The band below 10 mL is one food.** Of the 88 FIT items below 10 mL, 75 are tortilla chips (T1), and every arm over-estimates them by 145.7 to 186.7 % in the median. A chip is a thin curved sheet; no estimator that works from the scan can tell the air under it from food. So the "small-item problem" of stages 1 and 3 is, on the development families, a thin-sheet problem. It is taken up by stage 4 (`docs/FULL_PLATES_THIN.md`) with a thickness prior by name. The HOLD families are not in these rows; the published anatomy of the first sealed set (`docs/CONFIRM_ANATOMY.md`) names the thin families among them.

2. **The carve carries a layer that grows with the scan's own noise estimate; plane closing does not.** T2: d_c rises from 1.20 mm to 4.23 mm over the sigma bins while d_p stays between -0.39 and 1.45 mm. T5: the slope of d_c on sigma is 0.231 to 0.696 mm per mm in the six sets, every interval above 0; the slopes of d_p all include 0. T3b: with deciles the rise goes on to 5.06 mm, so the "plateau near 4 mm" of my hand-made bins was partly the open last bin. This is the behaviour the carve's margin (the larger of 1 mm and the noise estimate) must produce, and it is why the layer scaled by the noise estimate (L2) scored better than the constant layer (L1) in stage 3, and why the gate's refusal to carve above 12 mm is right.

3. **Recombining the two estimators by sigma or by r has little left to give.** T4, in sample by construction: -0.1 to +0.8 points over the lowest fixed arm on the FIT rows under `iphone_v2`, 0.0 to +0.1 under `lidar_v3b`, +0.9 to +1.3 on the validation plates. Before this read-out I had said "at most half a point" from my own bins; with deciles it is up to 0.8 and, on the validation plates, up to 1.3. No adaptive arm is declared all the same: the gain is in sample, it is absent under one of the two sensor models, and it is smaller than what stage 3 could resolve (its best layer arm against plane closing had the interval [-1.50, +1.08]). The picks say what the fixed arms say: the carve only where the item is tall against the noise (r below about 0.15 on the FIT rows and 0.25 on the validation plates, `iphone_v2` only), the blend or plane closing everywhere else.

4. **The two real scans: the gap between the estimators is as simulated; the level of each scan is not informative.** T6: Delta lies inside the simulated quartiles in both scans and in all eight chain-mask rows, while each scan as a whole is shifted in both estimators together (+1.45 and +1.70 mm in the first scan, -1.73 and -2.47 mm in the second). The second scan is the towel scan: `docs/COV_GAP.md` (sections 5 and 6) reproduced its plane-closing loss with a support surface 5.45 to 5.89 mm too high under the food and rejected the coverage explanation; it is not a plated scene, and its level says nothing about plates. The first scan is one plate with two foods. So the real scans cannot rank the estimators, in either direction. What they do support is narrower and still useful: at a given noise level the simulator's carve-minus-plane gap is the size real scans show, so the blend's weight does not rest on a gap that only the simulator has. The limit written in `docs/FULL_PLATES.md` 0.6 (the weighed real foods do not support the blend over the shipped gate) stays as written; this read-out adds that they do not speak against it either.

5. **What changes in the plan.** Nothing in stages 1 to 3. Stage 4 follows from point 1. The pre-registration of CONFIRM-2 will list points 2 to 4 among the things known beforehand.
