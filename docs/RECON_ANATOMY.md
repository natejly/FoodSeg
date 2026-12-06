## 0. Declared before anything of this stage runs (planner, PAR/recon, 2026-12-06 13:27 CST by the clock read before writing; amendment A1 of `docs/RECON_EXTENT.md`; written before the planner had read any number of stage 1 of that document and before anything of this track had run on the cluster)

**0.1 What this stage is.** The anatomy of the short extents: where the scan's lift points sit relative to the true surface of the item. It measures and selects nothing. It is NOT the stage 2 of `docs/RECON_EXTENT.md` 0.8 (no scale estimator and no fusion is recomputed here) and it does not wait for the outcome of that rule.

**0.2 Why.** MAIN's rows hold one number per extent (`docs/RECON_EXTENT.md` 0.10), so the arithmetic of stage 1 cannot say whether a short height is a top that is too low, a base that is too high, or points that sit inside the surface. MAIN's reading of its own tables (its message of 2026-12-06 about 13:22 CST; those tables are committed but its stage is not closed): the item plane does not cut the object (the true shape clipped at the item plane loses 0.1 %); coverage does not explain the deficit (no better at the complete-coverage capture; the height ratio is still about 0.95 with clean depth and true poses). MAIN's optimisation fits put the shape's surface on the same points, so they inherit whatever bias the points have. Both tracks need this measurement, and MAIN asked for it.

**0.3 Cells.** The 46 DEV scenes of EASY-single; capture T0 (and T6 only after MAIN's log says "STAGE 1a DONE", because the T6 stock captures are under `$S/s3dfit`); sensors iphone_v2 and lidar_v3b; rungs B and NP; ground-truth masks, and the chain's masks at rung B as a second line. The item's lift points P, the item plane and the dish offset are loaded through MAIN's own code path, the one its extent step uses (code tree `$S/s3deasy/fit_172acd58` for the T0 cells), so that the points are exactly those behind MAIN's rows. Truth: the scene's dense true surface samples.

**0.4 Identity gate, before any anatomy number is read.** hP, LP and WP recomputed from the loaded points equal `results/s3dfit/ceil/extent_rows.csv` of MAIN's branch on every cell used (relative difference below 1e-6). A cell that fails is listed and takes no part.

**0.5 Measures per cell.** Heights are along the plane normal, above the item plane raised by the dish offset.
1. *Top and base.* The true top (the maximum of the true samples, and their 99th percentile) against the lift points' maximum, 99.9th and 99th percentile. The height deficit hM - hP is split into three terms that add up: (true top - lift maximum), (lift maximum - lift 99th percentile), and the base term (the height of the lowest true sample above the raised plane, with its sign).
2. *Depth bias of the lift points.* For every lift point, its height minus the height of the true top surface at its horizontal position (the highest true sample within 1 mm horizontally): negative = the point sits below the true surface. Reported for the points of the upper cap (true surface height in the top 20 % of the item) and for all points where the true surface is near-horizontal (the true samples within 2 mm horizontally span less than 1 mm in height). And the unsigned nearest distance of every lift point to the true samples. Median, quartiles, 10th and 90th percentile per cell.
3. *Outline.* The horizontal extents as in MAIN's rows, and the distance in mm by which the lift points' footprint falls short of the true footprint at each end of the long and of the short axis.
4. *Sampling.* The number of lift points, their median nearest-neighbour spacing, and the share of the true upper cap that has a lift point within 2 mm.
5. *Context.* Item height, volume, convexity, category, and the run's own noise estimate where the run stores one.

**0.6 Tables.** Per (capture, rung, sensor, mask source): the medians over the 46 items of every measure, in mm and in percent of the item height, with category-clustered 95 % percentile intervals (10 000 resamples, seed 20261206); the three-term split of the height deficit; rung NP against rung B on the same items (what sensing adds to each term); a per-item file.

**0.7 What it is for.** (i) A statement with numbers of where the short height and the short horizontal extents come from, sent to MAIN as a file and a log entry as soon as it exists. (ii) The repairs of a later stage: a repair of the scale step is admitted there only if this anatomy names its mechanism (for example a percentile rule, a depth bias of the lift that is constant in mm, a sampling limit), not because it happens to fit the DEV volumes.

**0.8 The planner's expectation, before any number.** At rung NP most of the deficit is (true top - lift maximum) plus the percentile step, a few mm that do not grow with the item. At rung B the lift points sit below the true surface by a further amount, larger under lidar_v3b. The base term is near zero.

**0.9 Cost and discipline.** Cluster, CPU only: one array of at most 46 tasks, at most 16 at a time, job-name prefix `par_rc_`, scratch `$S/par/rc`, `--nice=2000`, logged in `/home/nate/Thesis/COORDINATION.md` before it is submitted. MAIN's `$S/s3deasy` is read-only for this track. No GPU, no SAM 3D run, no TEST scene, nothing of `results/s3deasy/test_*`, `results/voldial/test/`, `$S/s3deasy/test` or scenes s996000 to s997999. Python never on the login node.

**A1.1 (added 2026-12-06 before 14:15 CST at MAIN's request; the planner's text, passed to the worker by message between 13:57 and 14:15 CST (the planner first gave 14:00 and then corrected it); not part of the verbatim section 0 above).** One measure is added per cell, before the planner had read any anatomy number: the SIGNED distance of every lift point to the true surface, split by region, so that a constant bias of the top can be told from a uniform inward shift. For a lift point p, q is its nearest true sample (3-D), n the outward unit normal of the true surface at q, and d = (p - q) . n (negative = inside the object). The regions are given by the angle between n and the plane normal: top-facing (below 30 degrees), side-facing (above 60 degrees), between, and all points. Per cell and region: median, quartiles, 10th and 90th percentile. The tables of 0.6 are made for it per (rung, sensor, mask source), in mm and in percent of the item height, with the chain's masks at rung B as the second line (the top deficit under the chain's masks is already part of 0.5 and 0.6; it is in the tables and in the file for MAIN). `gt/points.npz` carries no normals (its members are `xyz` and `label`), so the normals are estimated from the true samples: a plane fit over the 24 nearest true samples (the smallest eigenvector of their covariance), reliable if the surface variation l0 / (l0 + l1 + l2) is below 0.03, oriented outward by a ray test (from q along each of +n and -n, points at 2 to 300 mm in steps of 1.5 mm; a ray is blocked if a true sample lies within 1.2 mm of one of its points; the direction that is free while the other is blocked is outward; both free (a part thinner than about 1 mm) or both blocked (a concavity) = uncertain). Points with an uncertain orientation or an unreliable normal take no part in the signed statistics; their share is reported per cell and in the tables. The side-facing region as written (above 60 degrees) includes down-facing normals; their share is reported. The normal fit and the orientation test are unit-tested on a sphere and a box. At the time of writing, the first run of the array (job 35954018, code 7234b7bb, 276 cells; identity gate passed with relative difference 0) had finished and its files are kept; the worker had read the gate output and the values of the 12 cells of the two-scene smoke, no table. The array is run once more with this measure added (a new output directory, the same limits, the gate again) and the two runs are compared column by column.

## 1. What ran, and the gates

**1.1 Order of events** (clock times CST, read with `date`; commits on branch par-tracks).
* 13:29 Section 0 was committed alone (f20b7cc2) before anything of this stage ran.
* 13:30 to 13:46 The module `pipeline/eval/par_rc_anatomy.py`, its tests, the sbatch and the deploy script were committed (924fba29) before any cell ran. MAIN's `pipeline` at commit 505ec6de (`git archive`, 1085 python files, never edited) was deployed under `$S/par/rc/main_505ec6de`, MAIN's T0 cells file of that commit (sha256 180d5990...) under `$S/par/rc/inputs`, the module flat under `$S/par/rc/code_<sha8>`. MAIN's loaders are imported, not re-implemented.
* 13:46 Smoke: job 35953694, the first two scenes (s998000, s998001), 12 cells, 0 errors, 52 s. The identity gate passed on all 12 cells with relative difference 0. The worker then looked at the values of these 12 cells (two apples, both sensors) and, on that basis, added three things to the module before the full run: the outline ends in three footprints (the raw ends of the lift footprint are decided by a few stray lift points: on the smoke cells 0 to 155 of about 7000 lift points had no true sample within 1 mm horizontally), a null control of the depth bias (the same measure on the true samples themselves) and the dish offset used (`dz_used`). All three are labelled extras; no declared measure was changed. Committed as 7234b7bb before the full run.
* 13:53 Run 1: job 35954018, 46 tasks (at most 16 at a time), code 7234b7bb, 276 cells, 0 errors. The identity gate passed on all 276 cells. T6 cells were not run: the words "STAGE 1a DONE" were not in the coordination log except inside the planner's own quotation of the condition, and `$S/s3dfit` was not read.
* Between 13:57 and 14:15 A1.1 arrived (above; the module docstring R10 still carries the first, uncorrected clock reading 14:00). Run 2 (job 35955390, code 85ad5ada, submitted 14:15 CST, `$S/par/rc/out2`, 276 cells, 0 errors) repeats every measure of run 1 and adds A1.1; run 1's files are kept (`$S/par/rc/out`, `results/par_recon/r2a/cells_run1.csv`). The tables of section 2 are made from run 2. The module was committed before run 2 was submitted, and the worker had not read any table when it was.

**1.2 Readings where section 0 is silent or ambiguous.** The full text is the docstring of `pipeline/eval/par_rc_anatomy.py` (R1 to R10), committed before the run that made these numbers; a change would be a dated note here.
* Heights, plane and points are MAIN's (R1): P = the item's lift points more than 2 mm above the item plane (the pipeline plane raised by the dish offset), within 15 cm of their median; the true samples are put into the run's frame by MAIN's registration (rung B: the trimmed ICP of the run's fused cloud onto the true samples; rung NP: identity).
* The base term (R2): T3 = - (height of the lowest true sample above the raised plane), so that T1 + T2 + T3 = hM - hP. A positive T3 means the lowest true sample lies BELOW the raised plane (the plane plus dish offset sits above the true base).
* The top height of the true surface at a horizontal position is the highest true sample within 1 mm horizontally (R3). Because the true samples cover the whole surface (underside and walls), two phrases of 0.5 needed a reading: the upper cap = the lift point's nearest true sample is top-facing (within 0.5 mm of the highest true sample within 1 mm horizontally of it) and lies in the top 20 % of the item height; near-horizontal = the nearest true sample is top-facing and the true samples within 2 mm (3-D) of it span less than 1 mm in height. The literal envelope reading of the cap is kept as the extra set `capenv`, and `all` is the set of every lift point; both are contaminated by wall points on items with steep sides.
* Null control (R3, extra): the same measure applied to 8000 of the true samples themselves; bias minus null is the depth bias net of the envelope rule.
* Outline ends (R4): three footprints of the lift points, MAIN's (the interval of length LP centred on the middle of the 2nd to 98th percentile range; primary; its two ends add up to LM - LP), the trimmed one (0.5th to 99.5th percentile) and the raw one (minimum to maximum). Positive = the lift footprint falls short of the true footprint at that end.
* Sampling (R5), context (R6), and extras (R8): T1 split at the highest lift point into T1a (the true peak lies elsewhere) and T1b (the highest lift point's own depth), and hM - hP split into (hM - hP_surf) and (hP_surf - hP); h_base = dz_used - T3.
* A1.1 (R10): signed distance by region as written above; the side-facing region is "above 60 degrees" as written and includes down-facing normals.

**1.3 Gates.** (a) Identity gate (0.4): hP, LP and WP of every cell equal MAIN's `extent_rows.csv` at commit 505ec6de: 276 of 276 cells in run 1 and in run 2, relative difference 0.0 (also hM, LM, WM, r_h, r_L, r_W, s_ext, cover_2mm, n_P and n_Pall; both this module's recomputation and MAIN's own `extent_diag` on the same arrays). No cell was left out. (b) The three-term split adds up to hM - hP on every cell (largest residual 1.6e-15 mm). (c) Leak guard: MAIN's guard wrapped every cell; the 276 receipts of run 2 list only run files of the stock captures (1396 file opens), `gt.json` (276) and `gt/points.npz` (276); no violation. (d) Run 2 reproduces the 178 columns it shares with run 1 exactly (no difference in any cell) and adds 32 columns (A1.1). (e) 23 unit tests pass (box and sphere on a plane, points pushed inside, raised base, dish offset, clipped outline, normals and orientation on a sphere, a box and thin slabs, the gate arithmetic, collect). (f) Independent check (`results/par_recon/scripts/r2a_indep.py`, standard library only, recomputes the split and every median of the tables from the per-item file and the gate from the two CSV files): checks: 6987, mismatches: 0 (details in results/par_recon/r2a/indep_check.txt).

**Cluster use and the owner's rule.** The smoke (job 35953694, 12 cells), the first array (job 35954018, 276 cells) and the second array (job 35955390, 276 cells) were made on the cluster. They were CPU-only (2 CPUs, `--nice=2000`, at most 16 tasks at a time, DEV scenes, T0) and were submitted before the owner's rule of 2026-12-06, about 14:15 CST ("don't run cpu only stuff on the cluster if it can be run locally please it's going to get shut off"), which arrived just after the 14:15 log entry of the second array. Nothing was submitted after it: the fetch of the per-cell JSON files (a plain file copy), the collection, the gate, the comparison of the two runs, the tables and the independent check were all run locally.

**1.4 What was read on the cluster.** `$S/s3deasy/stock/captures/EASY_T0_*/<scene>/run1/` (`lift.npz`, `cloud.npz`, `poses.npz`, `caps.npz`, `run.json`: MAIN's loaders open these five files per cell), the file names of `$S/s3deasy/views` (for the item id), and `gt/points.npz` and `gt.json` of the 46 DEV scene folders (ip cells: `$S/mf3d/gen/scans/<scene>`, v3b cells: `$S/mf3d/var/v3b_nom/stock/<scene>`, the folders named in MAIN's cells file). MAIN's leak guard wrapped every cell and stored the receipt of every file opened. Nothing under `$S/s3dfit`, no TEST scene, no scene s996000 to s997999, no GPU, no SAM 3D run; everything written is under `$S/par/rc`.

## 2. Tables

Made from run 2 by `results/par_recon/scripts/r2a_tables.py` (files: `results/par_recon/r2a/tables.md`, `tables.json`, the per-item file `items.csv`, `gates.json`).

Cell groups (rung, sensor, mask source) of capture T0; items per group: 46 | 46 | 46 | 46 | 46 | 46.  Entries: the median over the items, with the category-clustered 95 % percentile interval (10000 resamples of 21 categories, seed 20261206).  Sensors: ip = iphone_v2, v3b = lidar_v3b.  Negative bias = the lift point lies below the true top surface.

**Table 1a. The three-term split of the height deficit hM - hP, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| item height | 39.64 [30.23, 51.80] | 39.30 [30.21, 51.89] | 38.87 [30.21, 51.76] | 38.87 [30.21, 51.76] | 39.65 [30.21, 51.81] | 39.29 [30.23, 51.88] |
| deficit hM - hP | 2.50 [1.09, 2.87] | 5.35 [3.76, 6.15] | 1.43 [0.96, 2.04] | 1.43 [0.96, 2.04] | 2.34 [1.05, 2.91] | 5.09 [3.85, 6.10] |
| T1 top: true top - lift maximum | 0.84 [-0.57, 1.05] | 2.53 [1.80, 4.76] | 0.19 [0.07, 0.30] | 0.19 [0.07, 0.30] | 0.80 [-0.61, 1.02] | 2.56 [1.79, 4.60] |
| T2 percentile: lift maximum - lift p99 | 0.78 [0.58, 0.94] | 0.47 [0.38, 0.59] | 0.86 [0.57, 1.51] | 0.86 [0.57, 1.51] | 0.75 [0.52, 1.15] | 0.48 [0.40, 0.55] |
| T3 base: - lowest true sample height | 0.79 [0.29, 1.26] | 1.21 [0.80, 1.63] | 0.12 [-0.08, 0.21] | 0.12 [-0.08, 0.21] | 0.81 [0.30, 1.26] | 1.23 [0.68, 1.64] |

**Table 1b. The same, in percent of the item height (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| deficit hM - hP | 6.18 [3.00, 8.29] | 11.79 [8.99, 17.79] | 4.71 [2.78, 5.49] | 4.71 [2.78, 5.49] | 6.01 [2.75, 7.83] | 11.46 [9.14, 17.80] |
| T1 top: true top - lift maximum | 1.87 [-1.72, 3.38] | 6.28 [4.79, 12.08] | 0.61 [0.24, 0.97] | 0.61 [0.24, 0.97] | 1.85 [-1.65, 3.38] | 6.26 [4.56, 12.30] |
| T2 percentile: lift maximum - lift p99 | 2.25 [2.08, 2.86] | 1.40 [1.21, 1.96] | 2.61 [1.97, 3.70] | 2.61 [1.97, 3.70] | 2.09 [1.94, 2.79] | 1.32 [1.16, 1.58] |
| T3 base: - lowest true sample height | 1.98 [0.83, 3.89] | 3.09 [2.02, 4.06] | 0.27 [-0.18, 0.69] | 0.27 [-0.18, 0.69] | 1.85 [0.75, 3.53] | 3.05 [1.53, 3.78] |

**Table 2a. Top and base, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| lowest true sample above the raised plane | -0.79 [-1.26, -0.29] | -1.21 [-1.63, -0.80] | -0.12 [-0.21, 0.08] | -0.12 [-0.21, 0.08] | -0.81 [-1.26, -0.30] | -1.23 [-1.64, -0.68] |
| true top max - lift max | 0.84 [-0.57, 1.05] | 2.53 [1.80, 4.76] | 0.19 [0.07, 0.30] | 0.19 [0.07, 0.30] | 0.80 [-0.61, 1.02] | 2.56 [1.79, 4.60] |
| true top max - lift p99.9 | 0.92 [-0.55, 1.31] | 2.57 [1.94, 4.85] | 0.40 [0.22, 0.70] | 0.40 [0.22, 0.70] | 0.90 [-0.55, 1.26] | 2.64 [1.98, 4.71] |
| true top max - lift p99 | 1.34 [0.39, 1.98] | 2.92 [2.28, 5.11] | 1.29 [0.79, 1.85] | 1.29 [0.79, 1.85] | 1.21 [0.32, 2.01] | 2.93 [2.30, 4.91] |
| true p99 - lift p99 | -0.24 [-1.03, 0.22] | 1.56 [0.98, 3.31] | -0.22 [-0.33, -0.14] | -0.22 [-0.33, -0.14] | -0.26 [-1.30, 0.28] | 1.57 [0.96, 3.12] |
| extra T1a: true top - top height under the highest lift point | 0.55 [0.31, 1.02] | 0.87 [0.50, 1.48] | 0.02 [0.00, 0.07] | 0.02 [0.00, 0.07] | 0.41 [0.32, 1.05] | 0.92 [0.53, 1.43] |
| extra T1b: top height under the highest lift point - lift max | -0.67 [-1.54, 0.43] | 1.51 [0.90, 2.23] | 0.08 [0.02, 0.19] | 0.08 [0.02, 0.19] | -0.59 [-1.40, 0.24] | 1.44 [0.81, 2.43] |
| extra: hM - hP_surf (where the points are) | 1.65 [1.24, 2.12] | 2.17 [1.70, 2.70] | 0.91 [0.48, 1.25] | 0.91 [0.48, 1.25] | 1.58 [1.31, 2.01] | 2.20 [1.51, 2.68] |
| extra: hP_surf - hP (how deep they sit) | 0.52 [-0.53, 0.99] | 2.39 [1.47, 4.31] | 0.35 [0.20, 0.52] | 0.35 [0.20, 0.52] | 0.49 [-0.61, 1.04] | 2.33 [1.42, 4.35] |

**Table 2b. The same, in percent of the item height (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| lowest true sample above the raised plane | -1.98 [-3.89, -0.83] | -3.09 [-4.06, -2.02] | -0.27 [-0.69, 0.18] | -0.27 [-0.69, 0.18] | -1.85 [-3.53, -0.75] | -3.05 [-3.78, -1.53] |
| true top max - lift max | 1.87 [-1.72, 3.38] | 6.28 [4.79, 12.08] | 0.61 [0.24, 0.97] | 0.61 [0.24, 0.97] | 1.85 [-1.65, 3.38] | 6.26 [4.56, 12.30] |
| true top max - lift p99.9 | 2.39 [-1.24, 3.43] | 6.90 [5.09, 12.43] | 1.27 [0.60, 2.14] | 1.27 [0.60, 2.14] | 2.15 [-1.19, 3.43] | 6.67 [5.00, 12.75] |
| true top max - lift p99 | 3.75 [0.48, 5.65] | 8.25 [6.14, 14.13] | 3.62 [2.53, 4.93] | 3.62 [2.53, 4.93] | 3.40 [0.40, 6.35] | 7.94 [6.08, 14.27] |
| true p99 - lift p99 | -0.70 [-2.34, 0.40] | 3.93 [2.58, 8.47] | -0.49 [-0.73, -0.36] | -0.49 [-0.73, -0.36] | -0.68 [-2.31, 0.54] | 3.80 [2.44, 8.41] |
| extra T1a: true top - top height under the highest lift point | 2.32 [0.73, 3.74] | 2.95 [1.52, 5.18] | 0.07 [0.00, 0.34] | 0.07 [0.00, 0.34] | 1.28 [0.66, 3.23] | 2.99 [1.74, 4.48] |
| extra T1b: top height under the highest lift point - lift max | -1.73 [-3.14, 0.82] | 3.54 [1.77, 5.42] | 0.24 [0.09, 0.59] | 0.24 [0.09, 0.59] | -1.76 [-2.95, 0.52] | 3.64 [1.76, 5.32] |
| extra: hM - hP_surf (where the points are) | 4.85 [2.86, 7.09] | 5.82 [3.84, 7.47] | 2.15 [1.36, 3.42] | 2.15 [1.36, 3.42] | 5.08 [2.77, 6.47] | 5.58 [3.65, 6.94] |
| extra: hP_surf - hP (how deep they sit) | 1.01 [-1.30, 1.99] | 5.40 [4.03, 10.09] | 1.17 [0.72, 1.84] | 1.17 [0.72, 1.84] | 1.04 [-1.45, 2.08] | 5.38 [4.02, 10.19] |

**Table 2c. The base term: the dish offset against the true height of the base, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| dish offset dz the item plane was raised by | 5.00 [5.00, 5.04] | 5.42 [5.00, 5.87] | 5.02 [5.00, 5.26] | 5.02 [5.00, 5.26] | 5.00 [5.00, 5.00] | 5.09 [5.00, 6.01] |
| h_base: lowest true sample above the run's unraised plane (= dz - T3) | 4.61 [3.79, 4.92] | 4.45 [4.12, 4.92] | 5.04 [4.80, 5.46] | 5.04 [4.80, 5.46] | 4.59 [3.74, 4.89] | 4.52 [4.15, 4.99] |
| T3 = dz - h_base | 0.79 [0.29, 1.26] | 1.21 [0.80, 1.63] | 0.12 [-0.08, 0.21] | 0.12 [-0.08, 0.21] | 0.81 [0.30, 1.26] | 1.23 [0.68, 1.64] |

**Table 3. Depth bias of the lift points, upper cap: the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias upper cap: p10 | -1.20 [-1.70, -0.88] | -2.62 [-3.46, -2.09] | -0.71 [-0.75, -0.63] | -0.71 [-0.75, -0.63] | -1.15 [-1.68, -0.86] | -2.62 [-3.32, -2.06] |
| bias upper cap: q25 | -0.49 [-0.82, -0.26] | -1.89 [-2.57, -1.47] | -0.43 [-0.49, -0.37] | -0.43 [-0.49, -0.37] | -0.53 [-0.78, -0.23] | -1.86 [-2.51, -1.48] |
| bias upper cap: med | 0.12 [-0.23, 0.37] | -1.18 [-1.84, -0.57] | -0.22 [-0.27, -0.17] | -0.22 [-0.27, -0.17] | 0.12 [-0.17, 0.49] | -1.16 [-1.72, -0.52] |
| bias upper cap: q75 | 0.67 [0.33, 1.18] | -0.55 [-1.02, 0.18] | -0.06 [-0.07, -0.04] | -0.06 [-0.07, -0.04] | 0.74 [0.33, 1.08] | -0.52 [-1.09, 0.25] |
| bias upper cap: p90 | 1.19 [0.86, 1.51] | 0.33 [-0.29, 0.89] | 0.09 [0.07, 0.10] | 0.09 [0.07, 0.10] | 1.18 [0.78, 1.44] | 0.15 [-0.33, 0.89] |
| points per item (upper cap) | 801.50 [347.00, 1262.00] | 721.50 [191.00, 1098.00] | 685.00 [402.00, 1229.00] | 685.00 [402.00, 1229.00] | 808.00 [344.00, 1258.00] | 740.50 [268.00, 1081.00] |
| null control (true samples against their own envelope): median | -0.13 [-0.15, -0.11] | -0.13 [-0.15, -0.11] | -0.13 [-0.15, -0.12] | -0.13 [-0.15, -0.12] | -0.13 [-0.15, -0.11] | -0.13 [-0.15, -0.11] |
| bias median minus null | 0.27 [-0.10, 0.52] | -1.03 [-1.67, -0.47] | -0.07 [-0.12, -0.05] | -0.07 [-0.12, -0.05] | 0.27 [-0.11, 0.68] | -1.01 [-1.58, -0.42] |

**Table 3. Depth bias of the lift points, near-horizontal true surface: the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias near-horizontal true surface: p10 | -0.78 [-0.93, -0.28] | -2.17 [-2.62, -1.74] | -0.30 [-0.34, -0.27] | -0.30 [-0.34, -0.27] | -0.76 [-0.96, -0.19] | -2.16 [-2.71, -1.52] |
| bias near-horizontal true surface: q25 | -0.30 [-0.53, 0.19] | -1.66 [-2.17, -0.97] | -0.19 [-0.20, -0.17] | -0.19 [-0.20, -0.17] | -0.24 [-0.53, 0.29] | -1.53 [-2.12, -1.00] |
| bias near-horizontal true surface: med | 0.25 [-0.09, 1.11] | -0.84 [-1.45, -0.18] | -0.08 [-0.09, -0.07] | -0.08 [-0.09, -0.07] | 0.22 [-0.13, 1.04] | -0.75 [-1.46, -0.08] |
| bias near-horizontal true surface: q75 | 0.79 [0.46, 1.37] | -0.11 [-0.72, 0.59] | 0.00 [-0.01, 0.02] | 0.00 [-0.01, 0.02] | 0.78 [0.54, 1.25] | -0.11 [-0.70, 0.58] |
| bias near-horizontal true surface: p90 | 1.29 [1.01, 1.75] | 0.97 [0.25, 1.34] | 0.11 [0.08, 0.20] | 0.11 [0.08, 0.20] | 1.30 [1.02, 1.70] | 0.99 [0.66, 1.56] |
| points per item (near-horizontal true surface) | 383.00 [240.00, 601.00] | 343.00 [186.00, 537.00] | 350.50 [228.00, 629.00] | 350.50 [228.00, 629.00] | 349.50 [204.50, 576.50] | 322.50 [174.00, 536.00] |
| null control (true samples against their own envelope): median | -0.08 [-0.08, -0.07] | -0.08 [-0.08, -0.07] | -0.08 [-0.09, -0.06] | -0.08 [-0.09, -0.06] | -0.08 [-0.08, -0.07] | -0.08 [-0.08, -0.07] |
| bias median minus null | 0.33 [-0.01, 1.22] | -0.78 [-1.37, -0.11] | -0.00 [-0.01, 0.00] | -0.00 [-0.01, 0.00] | 0.29 [-0.05, 1.14] | -0.68 [-1.33, -0.03] |

**Table 3. Depth bias of the lift points, extra: cap and near-horizontal: the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias extra: cap and near-horizontal: p10 | -0.63 [-1.00, -0.12] | -2.23 [-2.69, -1.92] | -0.29 [-0.34, -0.26] | -0.29 [-0.34, -0.26] | -0.68 [-0.99, -0.19] | -2.24 [-2.84, -1.96] |
| bias extra: cap and near-horizontal: q25 | -0.23 [-0.53, 0.43] | -1.89 [-2.33, -1.35] | -0.18 [-0.20, -0.17] | -0.18 [-0.20, -0.17] | -0.31 [-0.62, 0.50] | -1.91 [-2.56, -1.33] |
| bias extra: cap and near-horizontal: med | 0.29 [-0.08, 1.09] | -1.24 [-1.75, -0.54] | -0.09 [-0.10, -0.08] | -0.09 [-0.10, -0.08] | 0.20 [-0.09, 1.06] | -1.24 [-1.70, -0.59] |
| bias extra: cap and near-horizontal: q75 | 0.78 [0.36, 1.41] | -0.40 [-0.90, 0.15] | -0.01 [-0.02, -0.01] | -0.01 [-0.02, -0.01] | 0.73 [0.32, 1.32] | -0.44 [-1.30, 0.11] |
| bias extra: cap and near-horizontal: p90 | 1.20 [0.92, 1.76] | 0.37 [-0.28, 0.98] | 0.09 [0.06, 0.12] | 0.09 [0.06, 0.12] | 1.24 [0.90, 1.53] | 0.40 [-0.38, 1.02] |
| points per item (extra: cap and near-horizontal) | 282.50 [87.00, 399.00] | 233.50 [45.00, 325.00] | 240.50 [134.00, 386.00] | 240.50 [134.00, 386.00] | 285.50 [110.00, 405.00] | 233.00 [48.00, 338.00] |

**Table 3. Depth bias of the lift points, extra: cap by envelope height: the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias extra: cap by envelope height: p10 | -3.94 [-5.50, -2.84] | -5.30 [-6.70, -4.19] | -2.45 [-3.73, -1.94] | -2.45 [-3.73, -1.94] | -3.88 [-5.39, -2.92] | -5.21 [-6.70, -4.15] |
| bias extra: cap by envelope height: q25 | -2.16 [-3.28, -1.47] | -3.43 [-5.35, -2.91] | -1.30 [-1.75, -0.97] | -1.30 [-1.75, -0.97] | -2.07 [-3.08, -1.35] | -3.40 [-4.81, -2.83] |
| bias extra: cap by envelope height: med | -0.66 [-1.81, -0.23] | -1.96 [-3.99, -1.53] | -0.50 [-0.69, -0.40] | -0.50 [-0.69, -0.40] | -0.59 [-1.79, -0.20] | -1.96 [-3.85, -1.37] |
| bias extra: cap by envelope height: q75 | 0.14 [-0.38, 0.59] | -1.26 [-2.58, -0.70] | -0.18 [-0.25, -0.12] | -0.18 [-0.25, -0.12] | 0.18 [-0.39, 0.71] | -1.16 [-2.41, -0.66] |
| bias extra: cap by envelope height: p90 | 0.81 [0.27, 1.43] | -0.44 [-1.70, 0.20] | -0.00 [-0.05, 0.01] | -0.00 [-0.05, 0.01] | 0.89 [0.28, 1.31] | -0.45 [-1.60, 0.15] |
| points per item (extra: cap by envelope height) | 1438.50 [737.00, 2016.50] | 1281.00 [660.00, 1745.50] | 1358.00 [797.00, 1879.00] | 1358.00 [797.00, 1879.00] | 1434.50 [720.00, 2017.00] | 1334.00 [567.43, 1759.00] |

**Table 3. Depth bias of the lift points, extra: all lift points: the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias extra: all lift points: p10 | -7.76 [-8.42, -5.04] | -6.66 [-7.41, -5.79] | -6.29 [-7.21, -5.00] | -6.29 [-7.21, -5.00] | -7.59 [-8.79, -4.76] | -6.05 [-7.57, -5.11] |
| bias extra: all lift points: q25 | -4.11 [-4.59, -3.18] | -3.95 [-4.62, -3.40] | -2.55 [-3.19, -2.05] | -2.55 [-3.19, -2.05] | -3.97 [-4.63, -2.92] | -3.70 [-4.55, -3.24] |
| bias extra: all lift points: med | -1.86 [-2.25, -1.09] | -1.89 [-2.43, -1.31] | -1.04 [-1.29, -0.83] | -1.04 [-1.29, -0.83] | -1.93 [-2.33, -1.24] | -1.85 [-3.00, -1.23] |
| bias extra: all lift points: q75 | -0.07 [-0.57, 0.35] | -0.33 [-1.14, 0.28] | -0.33 [-0.44, -0.19] | -0.33 [-0.44, -0.19] | -0.08 [-0.53, 0.27] | -0.39 [-1.12, 0.15] |
| bias extra: all lift points: p90 | 0.90 [0.49, 1.23] | 0.98 [0.16, 1.41] | -0.06 [-0.09, 0.03] | -0.06 [-0.09, 0.03] | 0.84 [0.61, 1.04] | 0.99 [0.14, 1.40] |
| points per item (extra: all lift points) | 4568.00 [2540.00, 6400.00] | 3998.50 [2487.00, 6144.00] | 4617.50 [2698.00, 6501.00] | 4617.50 [2698.00, 6501.00] | 4498.00 [2419.00, 6308.00] | 4070.50 [2064.00, 6121.00] |

**Table 3x. Depth bias in percent of the item height (median of the per-item medians) (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| bias cap: median | 0.21 [-0.53, 0.84] | -2.86 [-4.62, -1.55] | -0.49 [-0.72, -0.39] | -0.49 [-0.72, -0.39] | 0.20 [-0.51, 0.83] | -2.91 [-4.49, -1.52] |
| bias flat: median | 0.54 [-0.28, 1.96] | -1.79 [-3.58, -0.45] | -0.19 [-0.29, -0.16] | -0.19 [-0.29, -0.16] | 0.52 [-0.36, 1.78] | -1.81 [-3.35, -0.30] |
| bias capflat: median | 0.56 [-0.25, 2.02] | -2.59 [-3.87, -1.76] | -0.24 [-0.36, -0.19] | -0.24 [-0.36, -0.19] | 0.36 [-0.31, 1.71] | -2.78 [-3.84, -1.62] |
| bias capenv: median | -1.50 [-4.09, -0.57] | -5.70 [-11.61, -3.23] | -1.11 [-2.89, -0.80] | -1.11 [-2.89, -0.80] | -1.25 [-4.04, -0.39] | -5.14 [-11.81, -3.26] |
| bias all: median | -3.87 [-4.76, -2.50] | -4.16 [-6.87, -2.95] | -2.50 [-4.35, -1.81] | -2.50 [-4.35, -1.81] | -3.82 [-4.88, -2.51] | -4.13 [-6.75, -2.89] |
| cap: median minus null | 0.46 [-0.23, 1.25] | -2.57 [-4.23, -0.87] | -0.14 [-0.35, -0.10] | -0.14 [-0.35, -0.10] | 0.47 [-0.24, 1.09] | -2.57 [-4.09, -0.75] |
| flat: median minus null | 0.67 [-0.03, 2.15] | -1.65 [-3.47, -0.27] | -0.00 [-0.03, 0.01] | -0.00 [-0.03, 0.01] | 0.67 [-0.12, 1.93] | -1.65 [-3.20, -0.16] |

**Table 3h. Depth bias by height of the true surface (top-facing points, bins of 20 % of the item height from the base), median per bin, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| height bin 0-20 % | 0.69 [0.08, 1.25] | 1.08 [-0.18, 1.44] | -0.29 [-1.54, 0.06] | -0.29 [-1.54, 0.06] | 0.22 [-0.34, 1.18] | 1.27 [-1.02, 2.34] |
| height bin 20-40 % | 0.10 [-1.39, 0.68] | 0.14 [-0.81, 0.99] | -0.48 [-1.02, -0.22] | -0.48 [-1.02, -0.22] | -0.39 [-1.78, 0.52] | 0.26 [-1.05, 1.01] |
| height bin 40-60 % | -0.50 [-1.73, -0.02] | -0.71 [-1.40, -0.07] | -0.57 [-0.92, -0.40] | -0.57 [-0.92, -0.40] | -1.04 [-1.72, -0.01] | -0.58 [-1.22, 0.13] |
| height bin 60-80 % | -0.52 [-0.96, 0.00] | -0.72 [-1.06, 0.17] | -0.37 [-0.53, -0.25] | -0.37 [-0.53, -0.25] | -0.52 [-1.00, 0.07] | -0.55 [-1.10, 0.20] |
| height bin 80-100 % | 0.12 [-0.23, 0.37] | -1.18 [-1.84, -0.57] | -0.22 [-0.27, -0.17] | -0.22 [-0.27, -0.17] | 0.12 [-0.17, 0.49] | -1.16 [-1.72, -0.52] |

**Table 10. A1.1 Signed distance of the lift points to the true surface, top-facing (normal within 30 degrees of the plane normal); negative = inside the object; the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| signed distance, top-facing (normal within 30 degrees of the plane normal): p10 | -0.74 [-0.88, -0.29] | -1.91 [-2.15, -1.77] | -0.12 [-0.15, -0.09] | -0.12 [-0.15, -0.09] | -0.62 [-0.92, -0.29] | -1.92 [-2.13, -1.72] |
| signed distance, top-facing (normal within 30 degrees of the plane normal): q25 | -0.23 [-0.52, 0.13] | -1.49 [-1.77, -0.92] | -0.05 [-0.07, -0.04] | -0.05 [-0.07, -0.04] | -0.24 [-0.56, 0.15] | -1.49 [-1.79, -0.88] |
| signed distance, top-facing (normal within 30 degrees of the plane normal): med | 0.17 [-0.13, 0.88] | -0.78 [-1.27, -0.14] | -0.00 [-0.01, 0.01] | -0.00 [-0.01, 0.01] | 0.20 [-0.13, 0.92] | -0.75 [-1.23, -0.16] |
| signed distance, top-facing (normal within 30 degrees of the plane normal): q75 | 0.70 [0.35, 1.27] | 0.01 [-0.78, 0.55] | 0.04 [0.03, 0.06] | 0.04 [0.03, 0.06] | 0.72 [0.34, 1.23] | -0.04 [-0.77, 0.48] |
| signed distance, top-facing (normal within 30 degrees of the plane normal): p90 | 1.07 [0.87, 1.57] | 0.66 [0.03, 1.31] | 0.09 [0.06, 0.12] | 0.09 [0.06, 0.12] | 1.12 [0.81, 1.43] | 0.65 [0.12, 1.34] |
| points per item (top) | 740.00 [522.00, 1284.00] | 632.00 [447.00, 1063.00] | 683.00 [403.00, 1221.00] | 683.00 [403.00, 1221.00] | 704.00 [501.00, 1167.00] | 612.50 [447.00, 1052.00] |

**Table 10. A1.1 Signed distance of the lift points to the true surface, side-facing (above 60 degrees); negative = inside the object; the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| signed distance, side-facing (above 60 degrees): p10 | -1.25 [-1.50, -1.08] | -1.40 [-1.81, -1.15] | -0.51 [-0.56, -0.47] | -0.51 [-0.56, -0.47] | -1.31 [-1.54, -1.17] | -1.39 [-1.74, -1.13] |
| signed distance, side-facing (above 60 degrees): q25 | -0.84 [-1.00, -0.62] | -0.69 [-0.99, -0.53] | -0.31 [-0.40, -0.21] | -0.31 [-0.40, -0.21] | -0.87 [-1.03, -0.68] | -0.80 [-1.03, -0.50] |
| signed distance, side-facing (above 60 degrees): med | -0.21 [-0.50, 0.14] | 0.06 [-0.04, 0.22] | -0.10 [-0.24, 0.05] | -0.10 [-0.24, 0.05] | -0.25 [-0.49, 0.06] | 0.07 [-0.08, 0.25] |
| signed distance, side-facing (above 60 degrees): q75 | 0.62 [0.05, 1.05] | 0.99 [0.65, 1.42] | 0.19 [-0.06, 0.58] | 0.19 [-0.06, 0.58] | 0.46 [0.04, 1.00] | 0.98 [0.68, 1.37] |
| signed distance, side-facing (above 60 degrees): p90 | 1.17 [0.77, 1.85] | 1.60 [1.24, 2.21] | 0.49 [0.22, 1.31] | 0.49 [0.22, 1.31] | 1.02 [0.70, 1.75] | 1.73 [1.41, 2.09] |
| points per item (side) | 1337.50 [917.95, 2493.00] | 1487.50 [926.50, 2529.50] | 1244.50 [830.00, 2275.00] | 1244.50 [830.00, 2275.00] | 1283.00 [858.00, 2226.00] | 1370.50 [894.00, 1865.00] |

**Table 10. A1.1 Signed distance of the lift points to the true surface, between (30 to 60 degrees); negative = inside the object; the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| signed distance, between (30 to 60 degrees): p10 | -1.23 [-1.42, -0.83] | -2.01 [-2.34, -1.54] | -0.47 [-0.52, -0.42] | -0.47 [-0.52, -0.42] | -1.18 [-1.42, -0.89] | -2.04 [-2.38, -1.48] |
| signed distance, between (30 to 60 degrees): q25 | -0.75 [-1.02, -0.43] | -1.25 [-1.73, -1.00] | -0.30 [-0.38, -0.23] | -0.30 [-0.38, -0.23] | -0.69 [-0.99, -0.40] | -1.25 [-1.70, -1.00] |
| signed distance, between (30 to 60 degrees): med | -0.18 [-0.50, 0.13] | -0.59 [-0.92, -0.15] | -0.10 [-0.20, -0.04] | -0.10 [-0.20, -0.04] | -0.16 [-0.52, 0.16] | -0.54 [-0.89, -0.16] |
| signed distance, between (30 to 60 degrees): q75 | 0.30 [0.09, 0.71] | 0.01 [-0.39, 0.81] | 0.00 [-0.07, 0.07] | 0.00 [-0.07, 0.07] | 0.38 [0.14, 0.55] | 0.12 [-0.42, 0.76] |
| signed distance, between (30 to 60 degrees): p90 | 0.84 [0.50, 1.04] | 0.59 [0.23, 1.38] | 0.08 [0.04, 0.17] | 0.08 [0.04, 0.17] | 0.91 [0.53, 1.03] | 0.61 [0.18, 1.14] |
| points per item (mid) | 770.50 [289.00, 1442.00] | 691.00 [211.00, 1272.00] | 789.00 [353.00, 1415.00] | 789.00 [353.00, 1415.00] | 773.50 [269.00, 1422.00] | 693.00 [214.50, 1260.00] |

**Table 10. A1.1 Signed distance of the lift points to the true surface, all oriented points; negative = inside the object; the per-item percentile, then the median over the items, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| signed distance, all oriented points: p10 | -1.22 [-1.40, -1.00] | -1.70 [-2.03, -1.53] | -0.43 [-0.49, -0.39] | -0.43 [-0.49, -0.39] | -1.26 [-1.44, -1.03] | -1.73 [-2.06, -1.52] |
| signed distance, all oriented points: q25 | -0.71 [-0.92, -0.59] | -1.04 [-1.24, -0.77] | -0.24 [-0.34, -0.14] | -0.24 [-0.34, -0.14] | -0.74 [-0.95, -0.57] | -1.03 [-1.22, -0.79] |
| signed distance, all oriented points: med | -0.07 [-0.35, 0.13] | -0.20 [-0.31, -0.00] | -0.05 [-0.12, 0.02] | -0.05 [-0.12, 0.02] | -0.14 [-0.36, 0.21] | -0.16 [-0.31, -0.06] |
| signed distance, all oriented points: q75 | 0.57 [0.24, 0.76] | 0.68 [0.44, 0.93] | 0.06 [-0.00, 0.15] | 0.06 [-0.00, 0.15] | 0.54 [0.21, 0.70] | 0.65 [0.59, 0.84] |
| signed distance, all oriented points: p90 | 1.17 [0.99, 1.62] | 1.59 [1.17, 1.99] | 0.22 [0.08, 0.60] | 0.22 [0.08, 0.60] | 1.08 [0.95, 1.66] | 1.55 [1.26, 1.80] |
| points per item (all) | 3906.50 [2077.00, 5250.00] | 3604.00 [1861.00, 5114.50] | 3755.50 [1935.00, 5241.00] | 3755.50 [1935.00, 5241.00] | 3861.00 [1701.00, 5178.00] | 3601.00 [1332.00, 5170.50] |

**Table 10x. The signed distance in percent of the item height (median of the per-item medians) (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| signed distance top: median | 0.44 [-0.44, 1.32] | -1.21 [-3.21, -0.43] | -0.00 [-0.02, 0.02] | -0.00 [-0.02, 0.02] | 0.50 [-0.40, 1.35] | -1.25 [-2.99, -0.52] |
| signed distance side: median | -0.59 [-0.88, 0.49] | 0.15 [-0.09, 0.69] | -0.32 [-0.46, 0.17] | -0.32 [-0.46, 0.17] | -0.68 [-0.93, 0.16] | 0.17 [-0.27, 0.40] |
| signed distance mid: median | -0.42 [-1.08, 0.19] | -1.27 [-2.25, -0.26] | -0.23 [-0.49, -0.08] | -0.23 [-0.49, -0.08] | -0.33 [-0.87, 0.33] | -1.15 [-2.22, -0.31] |
| signed distance all: median | -0.22 [-0.64, 0.47] | -0.41 [-0.72, -0.01] | -0.12 [-0.25, 0.04] | -0.12 [-0.25, 0.04] | -0.28 [-0.72, 0.42] | -0.40 [-0.78, -0.12] |

**Table 10s. Shares of the lift points: of the oriented points by region, and the points left out (uncertain orientation or unreliable normal)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| share top-facing | 0.213 [0.154, 0.327] | 0.177 [0.122, 0.330] | 0.223 [0.165, 0.318] | 0.223 [0.165, 0.318] | 0.215 [0.169, 0.330] | 0.168 [0.123, 0.340] |
| share between | 0.279 [0.234, 0.335] | 0.252 [0.209, 0.354] | 0.316 [0.282, 0.378] | 0.316 [0.282, 0.378] | 0.291 [0.244, 0.347] | 0.273 [0.206, 0.354] |
| share side-facing (above 60 degrees) | 0.453 [0.359, 0.529] | 0.471 [0.394, 0.567] | 0.421 [0.356, 0.475] | 0.421 [0.356, 0.475] | 0.452 [0.348, 0.520] | 0.473 [0.371, 0.563] |
| of which down-facing (normal below the horizontal by more than 30 degrees) | 0.007 [0.003, 0.015] | 0.006 [0.001, 0.019] | 0.007 [0.003, 0.011] | 0.007 [0.003, 0.011] | 0.007 [0.004, 0.016] | 0.003 [0.001, 0.012] |
| uncertain share (left out) | 0.124 [0.052, 0.247] | 0.122 [0.049, 0.254] | 0.168 [0.066, 0.299] | 0.168 [0.066, 0.299] | 0.120 [0.053, 0.243] | 0.123 [0.051, 0.267] |
|   of which orientation ambiguous (ray test) | 0.023 [0.017, 0.045] | 0.022 [0.015, 0.059] | 0.023 [0.015, 0.038] | 0.023 [0.015, 0.038] | 0.022 [0.017, 0.044] | 0.021 [0.013, 0.059] |
|   of which normal unreliable (surface variation >= 0.03) | 0.109 [0.040, 0.233] | 0.111 [0.033, 0.218] | 0.156 [0.052, 0.270] | 0.156 [0.052, 0.270] | 0.107 [0.041, 0.226] | 0.116 [0.030, 0.224] |

**Table 4a. Unsigned nearest distance of the lift points to the true samples, in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| nearest distance, all lift points: p10 | 0.45 [0.42, 0.50] | 0.48 [0.47, 0.51] | 0.27 [0.26, 0.28] | 0.27 [0.26, 0.28] | 0.45 [0.43, 0.50] | 0.48 [0.47, 0.50] |
| nearest distance, all lift points: q25 | 0.66 [0.63, 0.74] | 0.73 [0.70, 0.77] | 0.41 [0.40, 0.42] | 0.41 [0.40, 0.42] | 0.66 [0.64, 0.76] | 0.72 [0.71, 0.76] |
| nearest distance, all lift points: med | 0.98 [0.92, 1.14] | 1.15 [1.07, 1.21] | 0.59 [0.57, 0.60] | 0.59 [0.57, 0.60] | 0.98 [0.91, 1.11] | 1.13 [1.07, 1.20] |
| nearest distance, all lift points: q75 | 1.38 [1.26, 1.59] | 1.83 [1.57, 1.92] | 0.78 [0.76, 0.83] | 0.78 [0.76, 0.83] | 1.37 [1.26, 1.55] | 1.80 [1.59, 1.90] |
| nearest distance, all lift points: p90 | 1.81 [1.68, 2.10] | 2.54 [2.13, 2.72] | 0.99 [0.94, 1.12] | 0.99 [0.94, 1.12] | 1.80 [1.71, 2.03] | 2.42 [2.08, 2.74] |
| nearest distance, cap points: p10 | 0.48 [0.41, 0.51] | 0.60 [0.51, 0.73] | 0.22 [0.21, 0.23] | 0.22 [0.21, 0.23] | 0.48 [0.43, 0.57] | 0.59 [0.50, 0.72] |
| nearest distance, cap points: q25 | 0.73 [0.61, 0.81] | 0.94 [0.73, 1.11] | 0.34 [0.33, 0.36] | 0.34 [0.33, 0.36] | 0.72 [0.64, 0.79] | 0.92 [0.73, 1.09] |
| nearest distance, cap points: med | 1.07 [0.86, 1.20] | 1.48 [1.12, 1.57] | 0.51 [0.50, 0.52] | 0.51 [0.50, 0.52] | 1.01 [0.88, 1.20] | 1.44 [1.11, 1.65] |
| nearest distance, cap points: q75 | 1.40 [1.13, 1.71] | 1.99 [1.59, 2.16] | 0.70 [0.69, 0.72] | 0.70 [0.69, 0.72] | 1.37 [1.18, 1.58] | 1.96 [1.59, 2.35] |
| nearest distance, cap points: p90 | 1.75 [1.43, 2.01] | 2.56 [2.17, 2.97] | 0.88 [0.88, 0.89] | 0.88 [0.88, 0.89] | 1.68 [1.47, 1.98] | 2.41 [2.20, 3.00] |

**Table 4b. The same, in percent of the item height (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| all: median | 2.49 [1.93, 3.42] | 3.36 [2.29, 4.34] | 1.55 [1.11, 1.97] | 1.55 [1.11, 1.97] | 2.49 [1.91, 3.40] | 3.33 [2.37, 4.29] |
| cap: median | 2.50 [1.84, 4.02] | 3.74 [2.67, 4.89] | 1.41 [0.99, 1.64] | 1.41 [0.99, 1.64] | 2.61 [1.83, 3.99] | 3.80 [2.61, 4.80] |

**Table 5a. Outline: the horizontal extents and the shortfall of the lift footprint at the ends of the long and of the short axis (positive = the lift footprint falls short), in mm (mm)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| LP (MAIN's) | 85.43 [69.85, 113.07] | 85.94 [70.37, 111.18] | 85.81 [69.45, 115.02] | 85.81 [69.45, 115.02] | 85.78 [69.17, 112.80] | 85.58 [67.39, 110.38] |
| LM (true) | 88.49 [71.81, 118.02] | 88.59 [71.21, 119.03] | 88.51 [71.44, 118.67] | 88.51 [71.44, 118.67] | 88.54 [71.81, 118.48] | 88.52 [71.75, 119.43] |
| LM - LP | 2.61 [1.76, 3.87] | 3.13 [0.94, 4.56] | 2.78 [1.82, 3.71] | 2.78 [1.82, 3.71] | 3.08 [2.05, 3.79] | 3.62 [0.77, 5.02] |
| WP (MAIN's) | 59.09 [43.19, 71.15] | 59.50 [43.38, 71.42] | 58.87 [42.11, 71.30] | 58.87 [42.11, 71.30] | 57.47 [38.51, 69.23] | 58.73 [39.26, 71.50] |
| WM (true) | 60.29 [45.37, 71.94] | 60.55 [44.41, 72.77] | 60.19 [44.06, 72.76] | 60.19 [44.06, 72.76] | 60.27 [44.23, 71.91] | 60.41 [44.43, 72.34] |
| WM - WP | 1.55 [1.23, 2.50] | 1.13 [0.29, 2.71] | 1.61 [1.31, 2.29] | 1.61 [1.31, 2.29] | 1.71 [1.29, 2.47] | 0.84 [0.22, 3.21] |
| long axis, MAIN's footprint: end shortfall, mean of the two ends | 1.30 [0.88, 1.93] | 1.56 [0.47, 2.28] | 1.39 [0.91, 1.85] | 1.39 [0.91, 1.85] | 1.54 [1.03, 1.89] | 1.81 [0.38, 2.51] |
| long axis, MAIN's footprint: smaller end | 0.10 [-0.26, 0.55] | 0.01 [-0.44, 0.64] | 0.60 [0.13, 0.77] | 0.60 [0.13, 0.77] | 0.27 [0.01, 0.61] | 0.21 [-0.54, 0.61] |
| long axis, MAIN's footprint: larger end | 2.34 [1.38, 3.25] | 2.32 [0.96, 3.69] | 1.88 [1.22, 2.90] | 1.88 [1.22, 2.90] | 2.42 [1.63, 3.59] | 3.04 [1.21, 4.11] |
| short axis, MAIN's footprint: end shortfall, mean of the two ends | 0.78 [0.62, 1.25] | 0.57 [0.14, 1.36] | 0.80 [0.66, 1.14] | 0.80 [0.66, 1.14] | 0.85 [0.64, 1.23] | 0.42 [0.11, 1.61] |
| short axis, MAIN's footprint: smaller end | 0.32 [0.17, 0.42] | -0.21 [-0.42, 0.40] | 0.24 [0.05, 0.50] | 0.24 [0.05, 0.50] | 0.42 [0.23, 0.72] | -0.12 [-0.36, 0.28] |
| short axis, MAIN's footprint: larger end | 1.29 [1.09, 2.08] | 1.43 [0.50, 2.20] | 1.18 [0.99, 2.04] | 1.18 [0.99, 2.04] | 1.30 [1.15, 2.13] | 1.21 [0.59, 2.30] |
| long axis, extra, trimmed footprint (0.5-99.5 %): end shortfall, mean of the two ends | 1.05 [0.85, 1.36] | 0.77 [0.29, 1.38] | 1.19 [0.91, 1.52] | 1.19 [0.91, 1.52] | 1.33 [0.91, 1.55] | 1.00 [0.21, 1.67] |
| long axis, extra, trimmed footprint (0.5-99.5 %): smaller end | 0.32 [-0.07, 0.55] | 0.10 [-0.23, 0.38] | 0.89 [0.69, 1.10] | 0.89 [0.69, 1.10] | 0.41 [-0.03, 0.66] | -0.03 [-0.33, 0.48] |
| long axis, extra, trimmed footprint (0.5-99.5 %): larger end | 1.88 [1.51, 2.40] | 1.32 [0.94, 2.63] | 1.51 [1.09, 1.79] | 1.51 [1.09, 1.79] | 2.05 [1.36, 2.61] | 1.57 [0.87, 2.60] |
| short axis, extra, trimmed footprint (0.5-99.5 %): end shortfall, mean of the two ends | 0.80 [0.53, 0.98] | 0.47 [0.15, 0.74] | 0.89 [0.74, 1.02] | 0.89 [0.74, 1.02] | 0.90 [0.70, 1.20] | 0.35 [-0.02, 0.86] |
| short axis, extra, trimmed footprint (0.5-99.5 %): smaller end | 0.19 [0.05, 0.44] | -0.19 [-0.41, 0.09] | 0.60 [0.35, 0.78] | 0.60 [0.35, 0.78] | 0.54 [0.06, 0.74] | -0.21 [-0.38, 0.31] |
| short axis, extra, trimmed footprint (0.5-99.5 %): larger end | 1.18 [0.92, 1.63] | 1.01 [0.59, 1.46] | 1.10 [0.97, 1.46] | 1.10 [0.97, 1.46] | 1.31 [1.03, 1.77] | 1.01 [0.59, 1.31] |
| long axis, extra, raw footprint (min to max): end shortfall, mean of the two ends | -0.76 [-1.55, -0.29] | -0.90 [-1.02, -0.24] | 0.02 [-0.26, 0.25] | 0.02 [-0.26, 0.25] | -0.68 [-1.32, -0.08] | -0.58 [-0.97, 0.00] |
| long axis, extra, raw footprint (min to max): smaller end | -2.08 [-3.19, -1.16] | -1.45 [-1.87, -0.94] | -0.14 [-0.49, 0.06] | -0.14 [-0.49, 0.06] | -1.84 [-2.74, -1.20] | -1.26 [-1.71, -0.99] |
| long axis, extra, raw footprint (min to max): larger end | 0.14 [-0.12, 0.71] | -0.01 [-0.44, 0.71] | 0.42 [0.21, 0.56] | 0.42 [0.21, 0.56] | 0.29 [-0.09, 1.49] | 0.22 [-0.26, 0.81] |
| short axis, extra, raw footprint (min to max): end shortfall, mean of the two ends | -0.30 [-0.79, -0.06] | -0.55 [-0.93, -0.38] | 0.13 [-0.07, 0.25] | 0.13 [-0.07, 0.25] | -0.15 [-0.72, 0.05] | -0.56 [-0.70, -0.23] |
| short axis, extra, raw footprint (min to max): smaller end | -1.14 [-1.65, -0.62] | -1.32 [-1.65, -0.73] | -0.04 [-0.39, 0.08] | -0.04 [-0.39, 0.08] | -0.97 [-1.33, -0.37] | -1.34 [-1.64, -0.99] |
| short axis, extra, raw footprint (min to max): larger end | 0.39 [0.15, 0.59] | -0.03 [-0.24, 0.14] | 0.34 [0.29, 0.46] | 0.34 [0.29, 0.46] | 0.52 [0.34, 0.67] | -0.06 [-0.27, 0.14] |

**Table 5b. The same shortfalls in percent of the item height (percent of the item height)**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| LM - LP | 6.20 [3.48, 11.86] | 7.55 [3.36, 10.23] | 7.87 [3.70, 11.44] | 7.87 [3.70, 11.44] | 7.47 [3.75, 12.98] | 9.10 [2.77, 12.49] |
| WM - WP | 4.87 [2.32, 11.05] | 4.06 [1.11, 8.94] | 4.09 [2.29, 6.47] | 4.09 [2.29, 6.47] | 4.99 [3.61, 9.85] | 3.49 [0.37, 8.50] |
| long axis, MAIN's footprint: end shortfall, mean of the two ends | 3.10 [1.74, 5.93] | 3.77 [1.68, 5.12] | 3.94 [1.85, 5.72] | 3.94 [1.85, 5.72] | 3.73 [1.87, 6.49] | 4.55 [1.38, 6.24] |
| long axis, MAIN's footprint: smaller end | 0.19 [-1.03, 1.17] | 0.01 [-0.98, 1.74] | 1.10 [0.34, 2.33] | 1.10 [0.34, 2.33] | 0.63 [0.03, 1.22] | 0.56 [-1.06, 1.72] |
| long axis, MAIN's footprint: larger end | 6.58 [3.67, 9.42] | 6.11 [4.18, 7.80] | 5.57 [3.03, 7.83] | 5.57 [3.03, 7.83] | 5.71 [3.51, 10.09] | 6.49 [4.44, 11.13] |
| short axis, MAIN's footprint: end shortfall, mean of the two ends | 2.43 [1.16, 5.52] | 2.03 [0.56, 4.47] | 2.04 [1.15, 3.23] | 2.04 [1.15, 3.23] | 2.50 [1.80, 4.92] | 1.74 [0.18, 4.25] |
| short axis, MAIN's footprint: smaller end | 0.79 [0.32, 1.25] | -0.37 [-0.93, 1.19] | 0.58 [0.19, 1.28] | 0.58 [0.19, 1.28] | 0.99 [0.58, 1.62] | -0.28 [-0.67, 0.95] |
| short axis, MAIN's footprint: larger end | 4.34 [2.47, 9.13] | 3.74 [1.99, 7.16] | 3.53 [2.38, 5.81] | 3.53 [2.38, 5.81] | 4.63 [2.77, 8.30] | 4.07 [1.85, 6.67] |
| long axis, extra, trimmed footprint (0.5-99.5 %): end shortfall, mean of the two ends | 2.36 [1.70, 4.57] | 2.53 [0.83, 4.36] | 3.09 [1.81, 4.23] | 3.09 [1.81, 4.23] | 2.66 [1.87, 4.41] | 2.60 [0.63, 4.75] |
| long axis, extra, trimmed footprint (0.5-99.5 %): smaller end | 0.53 [-0.16, 1.29] | 0.17 [-0.53, 1.04] | 1.94 [1.29, 2.92] | 1.94 [1.29, 2.92] | 0.88 [-0.08, 1.55] | -0.05 [-0.81, 1.29] |
| long axis, extra, trimmed footprint (0.5-99.5 %): larger end | 4.41 [2.77, 6.62] | 4.46 [2.08, 6.20] | 3.59 [2.28, 6.15] | 3.59 [2.28, 6.15] | 4.00 [2.78, 6.98] | 4.70 [1.96, 8.13] |
| short axis, extra, trimmed footprint (0.5-99.5 %): end shortfall, mean of the two ends | 1.76 [1.30, 3.10] | 1.17 [0.21, 2.91] | 1.95 [1.61, 2.68] | 1.95 [1.61, 2.68] | 2.40 [1.63, 3.47] | 0.68 [-0.03, 3.14] |
| short axis, extra, trimmed footprint (0.5-99.5 %): smaller end | 0.67 [0.12, 0.98] | -0.31 [-1.28, 0.26] | 1.25 [0.81, 1.50] | 1.25 [0.81, 1.50] | 0.96 [0.15, 1.40] | -0.31 [-0.85, 1.34] |
| short axis, extra, trimmed footprint (0.5-99.5 %): larger end | 3.47 [2.46, 5.18] | 2.98 [1.66, 4.43] | 2.75 [1.90, 4.35] | 2.75 [1.90, 4.35] | 4.06 [2.94, 6.15] | 2.99 [1.19, 4.32] |
| long axis, extra, raw footprint (min to max): end shortfall, mean of the two ends | -2.49 [-3.76, -0.82] | -1.80 [-2.34, -0.55] | 0.06 [-0.57, 0.49] | 0.06 [-0.57, 0.49] | -2.06 [-3.47, -0.23] | -1.64 [-2.27, 0.04] |
| long axis, extra, raw footprint (min to max): smaller end | -6.36 [-8.56, -4.19] | -3.41 [-5.26, -2.62] | -0.37 [-1.98, 0.11] | -0.37 [-1.98, 0.11] | -5.63 [-7.42, -3.00] | -3.56 [-4.99, -2.24] |
| long axis, extra, raw footprint (min to max): larger end | 0.60 [-0.47, 1.84] | -0.07 [-0.84, 1.31] | 0.93 [0.30, 1.90] | 0.93 [0.30, 1.90] | 0.59 [-0.25, 4.27] | 0.40 [-0.79, 1.91] |
| short axis, extra, raw footprint (min to max): end shortfall, mean of the two ends | -0.97 [-2.15, -0.10] | -1.44 [-2.21, -0.81] | 0.22 [-0.18, 0.42] | 0.22 [-0.18, 0.42] | -0.48 [-1.87, 0.09] | -1.33 [-1.67, -0.90] |
| short axis, extra, raw footprint (min to max): smaller end | -4.48 [-5.07, -2.50] | -3.31 [-4.75, -2.27] | -0.22 [-1.09, 0.16] | -0.22 [-1.09, 0.16] | -2.84 [-4.37, -1.72] | -2.87 [-4.27, -2.51] |
| short axis, extra, raw footprint (min to max): larger end | 0.85 [0.27, 1.91] | -0.08 [-0.74, 0.59] | 0.79 [0.54, 1.11] | 0.79 [0.54, 1.11] | 1.13 [0.69, 1.70] | -0.12 [-0.70, 0.66] |

**Table 5c. Extent ratios of MAIN's rows (point extent / true extent) and s_ext**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| r_h | 0.938 [0.917, 0.970] | 0.882 [0.822, 0.910] | 0.953 [0.945, 0.972] | 0.953 [0.945, 0.972] | 0.940 [0.922, 0.973] | 0.885 [0.822, 0.909] |
| r_L | 0.971 [0.965, 0.979] | 0.968 [0.956, 0.987] | 0.973 [0.962, 0.983] | 0.973 [0.962, 0.983] | 0.971 [0.959, 0.976] | 0.964 [0.952, 0.991] |
| r_W | 0.969 [0.952, 0.978] | 0.983 [0.958, 0.991] | 0.967 [0.956, 0.977] | 0.967 [0.956, 0.977] | 0.960 [0.944, 0.975] | 0.980 [0.954, 0.996] |
| s_ext | 0.956 [0.942, 0.974] | 0.929 [0.883, 0.939] | 0.966 [0.951, 0.973] | 0.966 [0.951, 0.973] | 0.952 [0.941, 0.970] | 0.927 [0.882, 0.941] |

**Table 6. Sampling**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| lift points per item (P) | 4618.500 [2679.000, 6744.000] | 4091.500 [2519.000, 6481.000] | 4690.500 [2709.000, 6504.000] | 4690.500 [2709.000, 6504.000] | 4539.000 [2488.000, 6460.000] | 4150.000 [2180.000, 6470.000] |
| all lift points of the item | 4624.500 [2679.000, 6744.000] | 4091.500 [2520.000, 6481.000] | 4698.500 [2710.000, 6504.000] | 4698.500 [2710.000, 6504.000] | 4541.000 [2488.000, 6460.000] | 4150.000 [2191.000, 6470.000] |
| median nearest-neighbour spacing of P (mm) | 0.601 [0.591, 0.611] | 0.627 [0.608, 0.640] | 0.618 [0.612, 0.633] | 0.618 [0.612, 0.633] | 0.597 [0.592, 0.614] | 0.622 [0.613, 0.639] |
| share of the true upper cap with a lift point within 2 mm | 0.878 [0.715, 0.921] | 0.657 [0.298, 0.730] | 1.000 [0.997, 1.000] | 1.000 [0.997, 1.000] | 0.870 [0.730, 0.911] | 0.667 [0.270, 0.727] |
| share of all true samples with a lift point within 2 mm (MAIN's) | 0.549 [0.500, 0.588] | 0.422 [0.398, 0.529] | 0.618 [0.578, 0.640] | 0.618 [0.578, 0.640] | 0.538 [0.494, 0.577] | 0.425 [0.398, 0.494] |

**Table 7. Context**

| measure | B ip gt | B v3b gt | NP ip gt | NP v3b gt | B ip sam | B v3b sam |
|---|---|---|---|---|---|---|
| item height (mm) | 39.64 [30.23, 51.80] | 39.30 [30.21, 51.89] | 38.87 [30.21, 51.76] | 38.87 [30.21, 51.76] | 39.65 [30.21, 51.81] | 39.29 [30.23, 51.88] |
| convexity of the true samples (own) | 0.76 [0.66, 0.91] | 0.76 [0.66, 0.91] | 0.76 [0.66, 0.91] | 0.76 [0.66, 0.91] | 0.76 [0.66, 0.91] | 0.76 [0.66, 0.91] |
| run's carve sigma (mm) | 3.12 [2.74, 3.58] | 2.83 [2.31, 3.60] | 0.23 [0.12, 0.34] | 0.23 [0.12, 0.34] | 3.26 [2.77, 3.67] | 2.57 [2.31, 3.67] |
| run's pose-refinement sigma_hat (mm; rung B) | 5.56 [5.19, 6.33] | 6.16 [5.51, 6.53] | n/a | n/a | 5.56 [5.19, 6.33] | 6.16 [5.51, 6.53] |
| dish offset dz (mm) | 5.00 [5.00, 5.04] | 5.42 [5.00, 5.87] | 5.02 [5.00, 5.26] | 5.02 [5.00, 5.26] | 5.00 [5.00, 5.00] | 5.09 [5.00, 6.01] |

**Table 8a. Rung B minus rung NP on the same items (iphone_v2, GT masks), in mm: what sensing adds to each term, 46 items**

| measure | B minus NP |
|---|---|
| deficit | 0.50 [0.15, 0.99] |
| T1 | 0.44 [-0.71, 0.79] |
| T2 | -0.12 [-0.33, 0.04] |
| T3 | 0.65 [0.38, 1.09] |
| bias cap median | 0.32 [-0.04, 0.67] |
| bias flat median | 0.33 [-0.01, 1.21] |
| nearest distance median | 0.39 [0.34, 0.55] |
| signed distance top-facing median | 0.17 [-0.15, 0.90] |
| signed distance side-facing median | -0.10 [-0.23, 0.02] |
| signed distance all median | -0.04 [-0.24, 0.15] |
| LM - LP | -0.08 [-0.37, 0.44] |
| WM - WP | 0.07 [-0.29, 0.32] |
| long-axis end shortfall (mean) | -0.04 [-0.18, 0.22] |
| short-axis end shortfall (mean) | 0.04 [-0.15, 0.16] |

**Table 8b. The same in percent of the item height (iphone_v2, GT masks), 46 items**

| measure | B minus NP |
|---|---|
| deficit | 0.99 [0.42, 2.40] |
| T1 | 1.00 [-2.08, 1.60] |
| T2 | -0.26 [-1.13, 0.12] |
| T3 | 1.85 [0.68, 3.80] |
| bias cap median | 0.57 [-0.14, 1.59] |
| bias flat median | 0.65 [-0.03, 1.81] |
| signed distance top-facing median | 0.41 [-0.45, 1.35] |
| signed distance side-facing median | -0.27 [-0.72, 0.04] |
| signed distance all median | -0.13 [-0.39, 0.41] |
| LM - LP | -0.32 [-1.06, 0.80] |
| WM - WP | -0.02 [-0.79, 1.09] |
| long-axis end shortfall (mean) | -0.16 [-0.53, 0.40] |
| short-axis end shortfall (mean) | -0.01 [-0.40, 0.55] |
| nearest distance median | 0.97 [0.64, 1.32] |

**Table 8c. Rung B minus rung NP (iphone_v2, GT masks): sampling, 46 items**

| measure | B minus NP |
|---|---|
| lift points | -16.500 [-72.500, 192.000] |
| nn spacing (mm) | -0.018 [-0.027, -0.012] |
| upper-cap coverage | -0.108 [-0.272, -0.070] |
| coverage (MAIN's) | -0.063 [-0.087, -0.031] |

**Table 8a. Rung B minus rung NP on the same items (lidar_v3b, GT masks), in mm: what sensing adds to each term, 46 items**

| measure | B minus NP |
|---|---|
| deficit | 3.37 [2.82, 4.37] |
| T1 | 2.48 [1.67, 4.28] |
| T2 | -0.29 [-0.78, -0.17] |
| T3 | 1.26 [0.57, 1.57] |
| bias cap median | -1.02 [-1.54, -0.44] |
| bias flat median | -0.75 [-1.39, -0.12] |
| nearest distance median | 0.56 [0.48, 0.61] |
| signed distance top-facing median | -0.79 [-1.26, -0.16] |
| signed distance side-facing median | 0.25 [-0.06, 0.35] |
| signed distance all median | -0.13 [-0.18, 0.04] |
| LM - LP | -0.05 [-1.07, 0.90] |
| WM - WP | -0.58 [-1.20, 0.18] |
| long-axis end shortfall (mean) | -0.02 [-0.54, 0.45] |
| short-axis end shortfall (mean) | -0.29 [-0.60, 0.09] |

**Table 8b. The same in percent of the item height (lidar_v3b, GT masks), 46 items**

| measure | B minus NP |
|---|---|
| deficit | 9.14 [5.60, 12.55] |
| T1 | 5.59 [4.49, 11.44] |
| T2 | -1.12 [-1.91, -0.46] |
| T3 | 2.26 [1.50, 4.07] |
| bias cap median | -2.47 [-4.09, -0.83] |
| bias flat median | -1.65 [-3.43, -0.36] |
| signed distance top-facing median | -1.23 [-3.27, -0.46] |
| signed distance side-facing median | 0.45 [-0.14, 0.63] |
| signed distance all median | -0.28 [-0.46, 0.13] |
| LM - LP | -0.04 [-2.45, 2.79] |
| WM - WP | -1.53 [-2.34, 0.03] |
| long-axis end shortfall (mean) | -0.02 [-1.22, 1.39] |
| short-axis end shortfall (mean) | -0.77 [-1.17, 0.02] |
| nearest distance median | 1.51 [1.08, 2.05] |

**Table 8c. Rung B minus rung NP (lidar_v3b, GT masks): sampling, 46 items**

| measure | B minus NP |
|---|---|
| lift points | -234.000 [-350.500, -6.000] |
| nn spacing (mm) | -0.002 [-0.012, 0.014] |
| upper-cap coverage | -0.341 [-0.697, -0.249] |
| coverage (MAIN's) | -0.169 [-0.218, -0.091] |

**Table 9 (extra, point estimates without an interval). How each term scales with the item height (items of a group; Spearman rank correlation; Theil-Sen line term = a + b x height with both in mm)**

| group | term | Spearman rho | slope b | intercept a (mm) |
|---|---|---|---|---|
| B ip gt | deficit_mm | -0.08 | -0.003 | 2.59 |
| B ip gt | T1_mm | -0.09 | -0.008 | 1.08 |
| B ip gt | T2_mm | 0.56 | 0.015 | 0.24 |
| B ip gt | T3_mm | -0.20 | -0.011 | 1.25 |
| B ip gt | bias_cap_med_mm | 0.09 | 0.006 | -0.24 |
| B ip gt | bias_flat_med_mm | 0.25 | 0.016 | -0.54 |
| B ip gt | L_short_mm | -0.01 | -0.002 | 2.70 |
| B ip gt | W_short_mm | -0.00 | 0.000 | 1.52 |
| B v3b gt | deficit_mm | 0.28 | 0.037 | 3.34 |
| B v3b gt | T1_mm | 0.20 | 0.025 | 1.48 |
| B v3b gt | T2_mm | 0.54 | 0.008 | 0.19 |
| B v3b gt | T3_mm | 0.13 | 0.008 | 0.90 |
| B v3b gt | bias_cap_med_mm | -0.11 | -0.012 | -0.92 |
| B v3b gt | bias_flat_med_mm | -0.15 | -0.010 | -0.48 |
| B v3b gt | L_short_mm | -0.29 | -0.043 | 4.37 |
| B v3b gt | W_short_mm | -0.30 | -0.033 | 2.42 |
| NP ip gt | deficit_mm | 0.29 | 0.018 | 0.58 |
| NP ip gt | T1_mm | -0.11 | -0.001 | 0.20 |
| NP ip gt | T2_mm | 0.46 | 0.015 | 0.36 |
| NP ip gt | T3_mm | 0.03 | 0.000 | 0.11 |
| NP ip gt | bias_cap_med_mm | -0.32 | -0.002 | -0.14 |
| NP ip gt | bias_flat_med_mm | 0.05 | 0.000 | -0.09 |
| NP ip gt | L_short_mm | -0.03 | -0.001 | 2.81 |
| NP ip gt | W_short_mm | -0.01 | 0.001 | 1.57 |
| NP v3b gt | deficit_mm | 0.29 | 0.018 | 0.58 |
| NP v3b gt | T1_mm | -0.11 | -0.001 | 0.20 |
| NP v3b gt | T2_mm | 0.46 | 0.015 | 0.36 |
| NP v3b gt | T3_mm | 0.03 | 0.000 | 0.11 |
| NP v3b gt | bias_cap_med_mm | -0.32 | -0.002 | -0.14 |
| NP v3b gt | bias_flat_med_mm | 0.05 | 0.000 | -0.09 |
| NP v3b gt | L_short_mm | -0.03 | -0.001 | 2.81 |
| NP v3b gt | W_short_mm | -0.01 | 0.001 | 1.57 |
| B ip sam | deficit_mm | -0.04 | -0.001 | 2.39 |
| B ip sam | T1_mm | -0.07 | -0.005 | 0.96 |
| B ip sam | T2_mm | 0.52 | 0.013 | 0.19 |
| B ip sam | T3_mm | -0.18 | -0.008 | 1.21 |
| B ip sam | bias_cap_med_mm | 0.06 | 0.005 | -0.20 |
| B ip sam | bias_flat_med_mm | 0.20 | 0.014 | -0.43 |
| B ip sam | L_short_mm | -0.11 | -0.013 | 3.51 |
| B ip sam | W_short_mm | 0.05 | 0.004 | 1.49 |
| B v3b sam | deficit_mm | 0.32 | 0.043 | 3.22 |
| B v3b sam | T1_mm | 0.19 | 0.024 | 1.54 |
| B v3b sam | T2_mm | 0.52 | 0.009 | 0.16 |
| B v3b sam | T3_mm | 0.17 | 0.012 | 0.78 |
| B v3b sam | bias_cap_med_mm | -0.11 | -0.009 | -0.98 |
| B v3b sam | bias_flat_med_mm | -0.15 | -0.009 | -0.41 |
| B v3b sam | L_short_mm | -0.32 | -0.061 | 5.56 |
| B v3b sam | W_short_mm | -0.36 | -0.032 | 2.28 |

## 3. Reading

All numbers are medians over the 46 DEV items (item height: median 39 mm); intervals are in the tables of section 2.

**3.1 What the anatomy shows.**
* The height deficit hM - hP is 1.43 mm (4.7 % of the item height) at rung NP, 2.50 mm (6.2 %) at rung B with iphone_v2 and 5.35 mm (11.8 %) with lidar_v3b. The chain's masks at rung B give the same: 2.34 mm and 5.09 mm (Tables 1a and 1b).
* At rung NP the deficit is mostly the percentile step: T2 = 0.86 mm. The top term T1 is 0.19 mm and the base term T3 is 0.12 mm. The lift maximum reaches the true top; the 99th percentile of the points sits below it. T2 grows with the item (Table 9), so it is not a constant.
* At rung B the extra deficit comes from the top and from the base. T1 is 0.84 mm (iphone_v2) and 2.53 mm (lidar_v3b); T3 is 0.79 mm and 1.21 mm. The base term is the raised plane: the dish offset dz (5.0 mm) is larger than the height of the true base above the run's own plane (h_base 4.6 mm and 4.5 mm; Table 2c). T3 is not near zero at rung B.
* At rung NP the lift points sit on the true surface within a tenth of a mm: the signed distance (A1.1) has median 0.00 mm on top-facing, -0.10 mm on side-facing and -0.05 mm on all oriented points (Table 10).
* Under iphone_v2 the lift points do not sit inside the surface: the signed distance has median +0.17 mm on top-facing, -0.21 mm on side-facing and -0.07 mm on all points; the noise (inter-quartile range about 1 mm) puts the highest points above the true top, which is why T1 is small and can be negative.
* Under lidar_v3b the top-facing points sit inside the surface: median -0.78 mm (Table 10), the vertical bias of the upper cap is -1.18 mm against a null control of -0.13 mm (Table 3). The side-facing points sit on the surface (median +0.06 mm) and all oriented points at -0.20 mm. So this is a bias of the top alone, not a uniform inward shift. It is the main part of T1 (2.53 mm), together with a sampling limit: only 0.66 of the true upper cap has a lift point within 2 mm (iphone_v2: 0.88, NP: 1.00; Table 6).
* The horizontal outline is the same at NP and at B and does not depend on the sensor: along the long axis the lift footprint falls short of the true one by 2.8 mm at NP, 2.6 mm (iphone_v2) and 3.1 mm (lidar_v3b) at B; along the short axis by 1.6, 1.6 and 1.1 mm (Table 5a). On the long axis the shortfall is one-sided (the larger end about 2 mm, the smaller end below 0.6 mm): a side the cameras do not see, not a sensing effect. The raw footprint is decided by a few stray lift points and is not used.
* Constant in mm or proportional (Table 9): at rung B with iphone_v2 the deficit is a constant of about 2.6 mm (Theil-Sen slope near 0); with lidar_v3b it is an offset of about 3.3 mm with a weak growth; at rung NP it is 0.6 mm plus about 1.8 % of the height. Sensing adds 0.50 mm (iphone_v2) and 3.37 mm (lidar_v3b) to the deficit (Table 8a), of which the base term adds 0.65 and 1.26 mm and the top term 0.44 and 2.48 mm.

**3.2 The result against the planner's expectation (0.8).** The expectation was: at rung NP most of the deficit is (true top - lift maximum) plus the percentile step, a few mm that do not grow with the item; at rung B the lift points sit below the true surface by a further amount, larger under lidar_v3b; the base term is near zero. At NP it is partly right: the deficit is small (1.4 mm) and the percentile step is most of it, but the top term is small (0.19 mm) and the percentile step grows with the item. At B it is right for lidar_v3b (top-facing points 0.78 mm inside) and wrong for iphone_v2 (no inward shift). The base term is right at NP (0.12 mm) and wrong at B (0.79 mm and 1.21 mm).

**3.3 What a repair of the scale step may and may not use (0.7 (ii)).** It may name these mechanisms: the 99th-percentile rule of hP (exists without any sensing, about 1.5 % of the height plus 0.4 mm); the base term, the dish offset against the true height of the base (0.8 to 1.2 mm at B); for lidar_v3b the bias of the top-facing points and the top term (0.8 mm and 2.5 mm); the coverage limit of the upper cap (0.66 under lidar_v3b). It may not use a single constant for both sensors (iphone_v2 has no inward shift), a depth bias applied to all points (the side-facing points show none), a correction fitted at rung NP and applied at rung B (sensing adds 0.5 mm and 3.4 mm), the true top or the true base (the scan does not carry them), or the horizontal extents as the repair target (their shortfall is the same at NP and B and is a hidden side). Any constant fitted on these 46 simulated items is in-sample.

## 4. What is not verified

* DEV only, simulated, 46 items in 21 categories; no held-out set, nothing selected. The plate or bowl status of the 46 scenes was not checked one by one; no bowl split was made.
* Rung P (true poses with the sensor's depth noise) was not run: it would separate the sensing from the pose estimate. At rung B the true samples are placed by MAIN's rigid registration of the run's whole fused cloud, so an offset common to the whole cloud (a depth bias of the sensor that acts on every point) is absorbed by the registration and is invisible in the depth bias and the signed distance of rung B by construction.
* T6 cells were not run (they wait for MAIN's end entry of stage 1a).
* The normals are estimated, not given: 12 to 17 % of the lift points (orientation ambiguous about 2 %, normal unreliable 11 to 16 %: edges and thin parts) take no part in the signed-distance statistics; they are not a random subset.
* The upper cap, the near-horizontal set and the top-facing test are readings of 0.5 (1.2); the literal envelope reading and the all-points set are contaminated by wall points and are labelled extras. Truth is the 0.5 mm sample set: a slope costs a few tenths of a mm (null control -0.13 mm).
* Table 9 (how the terms scale with the item height) is an extra and gives point estimates without intervals: its bootstrap (40 ms per resample, 48 cells of the table) did not finish on the shared machine in 35 minutes and was dropped; the first full run of the tables was stopped for that reason and the tables were rerun without it. With 46 items in 21 categories the correlations and slopes are imprecise. All other intervals are the declared 10 000 category-clustered resamples.
* The per-item file `items.csv` carries each scene's category, its true volume and MAIN's convexity (MetaFood3D objects): licence check before any push (the repository is public when pushed); nothing was pushed.
* The independent check recomputes the medians, the split and the gate from the files; it does not recompute the loaders, the normals or the ray test.
* Run 1 was made before A1.1 existed; the worker looked at the 12 smoke cells before the full run (1.1); the module docstring R10 carries the uncorrected clock reading 14:00.
