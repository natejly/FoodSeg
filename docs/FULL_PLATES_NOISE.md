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
