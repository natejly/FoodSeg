# R3L: layer thicknesses per item on the EASY-single DEV items (track PAR/recon, stage 3)

What this is: a per-item table of layer thicknesses in millimetres, thickness = (volume - true volume) / footprint area, for MAIN's carve, plane-closing and envelope volumes and for stage 3's scan envelope and true-shape envelope, one row per cell (scene x sensor x rung x mask source): 230 rows of 46 DEV scenes (21 categories), written to `layers_items.csv` next to this file, and the summary of it below.

Status: descriptive, made after the scoring of stage 3 had started, feeds no arm, no fit and no choice of this track.  MAIN may cite it, not fit on it.  This file prints numbers and names columns; it does not interpret them.

Limits: DEV items only.  The plate or bowl status of the 46 scenes was not checked one by one and no split was made (the same caveat as docs/RECON_ANATOMY.md).  `layers_items.csv` carries each item's true volume (derived from MetaFood3D) and, through the layers, MAIN's volumes: a licence check is due before any push.

## Inputs (sha256)

- MAIN's item rows (read only, not copied, not committed): `/home/nate/data/foodseg_par/recon/r3/item_rows_505ec6de.csv`, 5428 data rows, sha256 f7dfde61c125e6d2a446db2081ed502a7d0bef27821ed4e6332b3b290fcb8210
- cell files: `/home/nate/data/foodseg_par/recon/r3/cells/<celltag>/<scene>.json`, 276 files (EASY_T0_ip_B_gt_stock: 46, EASY_T0_ip_B_sam_stock: 46, EASY_T0_ip_NP_gt_stock: 46, EASY_T0_v3b_B_gt_stock: 46, EASY_T0_v3b_B_sam_stock: 46, EASY_T0_v3b_NP_gt_stock: 46); digest = sha256 of the sorted lines "<celltag>/<scene>.json <sha256 of the file>": 29934ba597513ef802f900eb079d90bda0d47ef1644040e1da324f2fb6a39f83
- the table `layers_items.csv`: 230 rows, sha256 9bf2ddaf2c2ab5a25186c1cd2916a5b39cc66fd2b2f4eef13d3b75ef6af03bc7
- made by `results/par_recon/scripts/r3_layers.py`, re-derived independently (standard library only) by `results/par_recon/scripts/r3_layers_indep.py`

## Definitions of the columns

Units.  The cell files are in metres, m^2 and m^3 and MAIN's rows in mL; the table is in cm^2 (areas), mm (lengths and layers) and mL (volumes).  A layer is a volume difference divided by an area:
t[mm] = 1000 x dV[m^3] / A[m^2] = 10 x dV[mL] / A[cm^2].  "scan" = the item points P of the cell (stage 3's scan side); "true" = the true shape through the same envelope operator (the cell file's block `oracle_true`).
V_env = the volume between the item plane and the upper envelope of a point set (footprint area times mean height; plan cells of 2 mm).  Operator pairs as in docs/RECON_MOMENT.md (A3.4): the scan side `bmax_2` is the block
maximum (3 x 3 cells) envelope and belongs to pairs a and b; `max_2` is the cell maximum; `mean_2` the cell mean; on the true side pair a = all samples of the true shape, pair b = the samples visible from the capture's cameras
(both a density-matched draw, block maximum).  The footprint area A of `bmax_2`, `max_2` and `mean_2` of a cell is one number.

Identification columns
- scene; category (MAIN's rows); sensor = ip or v3b, and `ip=v3b` at rung NP (one row per scene: the v3b cell of rung NP is a copy of the ip cell); rung = B or NP; masks = gt or sam (mask source);
  true_vol_ml = the item's true volume in mL (MAIN's rows, taken once per cell); n_P = `cell.n_P`, the number of item points of the cell.

Areas, extents and their ratio
- A_scan_cm2 = scan.bmax_2.A; A_true_cm2 = oracle_true.stats.a.A; A_ratio = A_scan / A_true.
- L_scan_mm, W_scan_mm, h99_scan_mm = scan.bmax_2.L, .W, .h99; L_true_mm, W_true_mm, h99_true_mm = oracle_true.stats.a.L, .W, .h99.

MAIN's volumes as layers over the SCAN footprint (MAIN's rows: `v_carve`, `v_plane`, `v_env`, `hidden_ml`, `true_vol_ml`, repeated on every row of a cell and taken once)
- t_carve = (v_carve - true_vol_ml) / A_scan;  t_plane = (v_plane - true_vol_ml) / A_scan;  t_envmain = (v_env - true_vol_ml) / A_scan;  t_hidden = hidden_ml / A_scan.

Stage 3's envelope
- t_env_scan = (V_env(scan; bmax) - true) / A_scan, with V_env(scan; bmax) = scan.bmax_2.V_env and true = true_vol_ml.
- t_env_true_a = (V_env(true; a) - true) / A_true, with V_env(true; a) = oracle_true.stats.a.V_env; t_env_true_b = (V_env(true; b) - true) / A_true, with V_env(true; b) = oracle_true.stats.b.V_env
  (the divisor is the A_true of pair a in both).
- t_scan_minus_true_a = (V_env(scan; bmax) - V_env(true; a)) / A_scan;  t_scan_minus_true_b = (V_env(scan; bmax) - V_env(true; b)) / A_scan.
- t_env_scan_max, t_scan_minus_true_a_max, t_scan_minus_true_b_max: the same three with V_env(scan; max) = scan.max_2.V_env (the cell maximum) in the place of V_env(scan; bmax); A_scan and the true side
  (pairs a and b, block maximum) are unchanged.
- t_env_scan_mean, t_scan_minus_true_a_mean, t_scan_minus_true_b_mean: the same three with V_env(scan; mean) = scan.mean_2.V_env (the cell mean); A_scan and the true side unchanged.
- dh_mm = V_env(scan; bmax) / A_scan - V_env(true; a) / A_true (the difference of the mean envelope heights);  dA_part_mm = (A_scan - A_true) x (V_env(true; a) / A_true) / A_scan (the extra footprint times the true mean
  height).  By V = A x mean height, dh_mm + dA_part_mm = t_scan_minus_true_a.
- t_pf0_minus_pf1 = (PF0 - PF1) / A_scan, with PF0 = fusion.PF0.ml and PF1 = fusion.PF1.v1_ml (mL, the fused meshes' voxel-count volumes).

Statistics.  "med [Q1, Q3]" = the median and the quartiles of the items (numpy percentile 25, 50, 75, linear interpolation), n = the number of items.  Size bands of the true volume: below 10 mL (< 10), 10 to 20 (10 <= v < 20),
20 to 40, 40 to 80, 80 mL and above (>= 80); a band with fewer than 4 items is printed and marked "few".  Perimeter-to-area ratio of the scan footprint = 2 (L_scan_mm + W_scan_mm) / A_scan_cm2 (mm per cm^2; the Spearman
rank correlation, with average ranks for ties, does not depend on the unit).

## Checks

- every cell used exactly once: yes.  276 cell files read, 276 distinct (scene, sensor, masks, rung) keys = 46 scenes x 6 cell types; 230 rows = 276 - 46 (the v3b cells of rung NP are copies of the ip cells: blocks scan, oracle_true, fusion and views identical in 46 of 46; MAIN's repeated row columns identical in 46 of 46; each is counted once, through its ip cell)
- MAIN's repeated columns (true_vol_ml, v_carve, v_plane, v_env, and also hidden_ml, v_stock, category, celltag) constant within a cell's rows of the rows file: 276 of 276 used cells (3956 rows examined); the same true volume in every used cell of a scene: 46 of 46 scenes
- footprint area A of scan.bmax_2, scan.max_2 and scan.mean_2: largest relative difference within a cell 0; `cell.n_P` equals `scan.n_P` in every cell: yes
- identity dh_mm + dA_part_mm = t_scan_minus_true_a: largest absolute difference over the 230 rows 7.994e-15 mm (limit 1e-09 mm): ok
- all numeric columns finite in all rows: yes
- independent recomputation (standard library only, `r3_layers_indep.py`):

```
1. every cell used exactly once: ok
   276 cell files, 276 distinct (scene, sensor, masks, rung) keys = 46 scenes x 6 cell types; 230 table rows
   46 v3b cells of rung NP identical to their ip cells in scan, oracle_true, fusion and views, counted once through the ip cell; no ip or v3b row at rung NP: yes
   276 cells reached by a row or by a copy, each exactly once; header = the brief's 34 columns in its order: yes; 46 rows in each of the 5 groups: yes
2. true_vol_ml, v_carve, v_plane, v_env, hidden_ml and category constant within a cell's rows of the rows file: ok
   276 of 276 cells constant, 3956 rows examined
3. dh_mm + dA_part_mm = t_scan_minus_true_a from the table's own values: ok
   largest absolute difference over 230 rows 7.994e-15 mm (limit 1e-9 mm)
4. recomputation from the cell files and the rows file by this script alone (standard library, cm^2 and mL route): ok
   cell s998035 v3b sam B: 34 columns, largest |difference| 7.11e-15
   cell s998003 ip=v3b gt NP: 34 columns, largest |difference| 8.88e-16
   in addition all 230 rows: largest |difference| 2.62e-14; limit 1e-9 (absolute, in the unit of the column)
5. summary tables (a) to (d) and the printed sha256, recomputed from the table and the input files: ok
   numbers recomputed with `statistics` from the table: (a) 285, (b) 1425, (c) 12, (d) 9
   largest deviation from the printed value 0.9999 of half a unit of the last printed digit (limit 1)
   sha256 of the rows file, digest of the cell files and sha256 of the table printed in the summary equal the recomputed ones: yes
RESULT: all checks passed
```

## (a) By rung / sensor / masks, all items: median [Q1, Q3]

| column | B/ip/gt (n=46) | B/v3b/gt (n=46) | NP/ip=v3b/gt (n=46) | B/ip/sam (n=46) | B/v3b/sam (n=46) |
|---|---|---|---|---|---|
| t_carve | 2.83 [1.23, 5.23] | 2.48 [0.58, 4.94] | 2.02 [0.51, 3.79] | 2.82 [0.85, 5.08] | 2.50 [0.51, 4.76] |
| t_plane | 0.13 [-0.93, 1.51] | -0.01 [-0.76, 0.81] | 0.09 [-0.88, 1.42] | -0.03 [-1.32, 1.42] | 0.08 [-0.76, 1.11] |
| t_envmain | 4.64 [2.35, 6.72] | 4.41 [2.11, 6.44] | 4.48 [2.83, 7.61] | 4.32 [2.18, 6.68] | 4.25 [2.51, 6.94] |
| t_hidden | 1.13 [1.10, 1.15] | 1.15 [1.13, 1.17] | 1.04 [0.96, 1.09] | 1.13 [1.10, 1.16] | 1.15 [1.12, 1.17] |
| t_env_scan | 9.37 [5.46, 13.90] | 7.26 [4.31, 11.60] | 10.00 [6.13, 14.88] | 8.95 [5.34, 13.85] | 6.67 [4.05, 11.86] |
| t_env_true_a | 10.24 [5.90, 14.95] | 10.10 [5.87, 14.95] | 10.27 [5.92, 14.93] | 10.25 [5.89, 14.94] | 10.11 [5.87, 14.94] |
| t_env_true_b | 10.21 [5.91, 14.97] | 10.06 [5.88, 14.97] | 10.25 [5.91, 14.95] | 10.22 [5.89, 14.96] | 10.06 [5.87, 14.95] |
| t_scan_minus_true_a | -0.17 [-1.84, 0.65] | -1.10 [-2.56, -0.25] | -0.12 [-0.55, 0.27] | -0.35 [-2.34, 0.45] | -1.09 [-2.52, -0.06] |
| t_scan_minus_true_b | -0.16 [-1.81, 0.67] | -1.11 [-2.54, -0.25] | -0.12 [-0.52, 0.27] | -0.36 [-2.34, 0.47] | -1.13 [-2.50, -0.07] |
| t_env_scan_max | 6.41 [3.56, 11.00] | 5.06 [2.91, 9.06] | 7.44 [4.42, 11.83] | 5.90 [3.20, 10.89] | 4.79 [2.96, 9.15] |
| t_scan_minus_true_a_max | -2.53 [-4.05, -1.85] | -3.49 [-4.89, -2.35] | -2.25 [-3.27, -1.53] | -2.84 [-4.48, -1.82] | -3.23 [-4.94, -2.31] |
| t_scan_minus_true_b_max | -2.52 [-4.07, -1.84] | -3.48 [-4.87, -2.35] | -2.25 [-3.23, -1.53] | -2.81 [-4.49, -1.82] | -3.23 [-4.92, -2.33] |
| t_env_scan_mean | 5.47 [3.01, 9.75] | 4.54 [2.51, 8.03] | 6.05 [3.56, 10.60] | 5.05 [2.37, 9.62] | 4.29 [2.52, 8.37] |
| t_scan_minus_true_a_mean | -3.80 [-5.21, -2.54] | -4.04 [-5.87, -3.11] | -3.21 [-4.56, -2.24] | -3.98 [-5.80, -2.62] | -4.07 [-5.90, -2.94] |
| t_scan_minus_true_b_mean | -3.83 [-5.21, -2.55] | -4.03 [-5.85, -3.12] | -3.21 [-4.56, -2.24] | -4.00 [-5.82, -2.63] | -4.08 [-5.88, -2.94] |
| t_pf0_minus_pf1 | 2.18 [1.70, 2.97] | 1.96 [1.54, 2.56] | 2.29 [1.70, 3.06] | 2.17 [1.77, 2.92] | 1.97 [1.60, 2.72] |
| A_ratio | 1.023 [0.993, 1.046] | 1.036 [1.020, 1.054] | 0.997 [0.987, 1.022] | 1.015 [0.981, 1.041] | 1.040 [1.020, 1.056] |
| dh_mm | -0.81 [-1.97, -0.12] | -2.56 [-3.95, -1.36] | -0.10 [-0.35, 0.13] | -0.65 [-1.73, -0.04] | -2.34 [-3.87, -1.26] |
| dA_part_mm | 0.49 [-0.16, 1.25] | 0.97 [0.33, 1.76] | -0.08 [-0.44, 0.35] | 0.42 [-0.32, 1.19] | 0.94 [0.34, 2.15] |

Columns of the table: rung / sensor / masks (`ip=v3b`: rung NP, the v3b cell is a copy of the ip cell).  Layers and dh_mm, dA_part_mm in mm, A_ratio without unit.

## (b) The same by size band of the true volume: median [Q1, Q3]

Bands of true_vol_ml: below 10 mL, 10 to 20, 20 to 40, 40 to 80, 80 mL and above; n = items of the band; "few" = fewer than 4 items.

### (b) B/ip/gt

| column | below 10 mL (n=6) | 10 to 20 mL (n=3, few) | 20 to 40 mL (n=8) | 40 to 80 mL (n=6) | 80 mL and above (n=23) |
|---|---|---|---|---|---|
| t_carve | -0.43 [-1.34, 1.04] | 1.22 [0.67, 3.15] | 3.17 [1.72, 6.10] | 2.04 [1.27, 3.25] | 4.20 [2.14, 6.27] |
| t_plane | -0.18 [-1.11, 0.51] | -0.13 [-0.16, 1.78] | 0.86 [-0.06, 4.08] | -0.12 [-0.43, 0.17] | 0.11 [-1.63, 1.57] |
| t_envmain | 1.06 [0.19, 1.95] | 3.19 [2.62, 4.95] | 4.64 [3.06, 7.87] | 2.88 [1.95, 4.12] | 5.26 [4.64, 7.98] |
| t_hidden | 0.99 [0.92, 1.01] | 1.12 [1.11, 1.15] | 1.15 [1.14, 1.17] | 1.12 [1.09, 1.17] | 1.14 [1.11, 1.15] |
| t_env_scan | 2.70 [2.06, 3.39] | 8.94 [6.18, 10.40] | 9.61 [6.16, 13.39] | 7.01 [5.90, 9.03] | 13.07 [8.22, 15.74] |
| t_env_true_a | 4.61 [4.15, 5.06] | 10.25 [6.64, 11.13] | 10.83 [6.46, 13.26] | 7.49 [6.32, 9.27] | 14.60 [8.25, 16.35] |
| t_env_true_b | 4.61 [4.15, 5.06] | 10.23 [6.62, 11.17] | 10.76 [6.48, 13.23] | 7.49 [6.33, 9.24] | 14.57 [8.25, 16.33] |
| t_scan_minus_true_a | -2.49 [-3.08, -0.29] | 0.52 [-0.80, 0.73] | 0.06 [-1.30, 0.69] | -0.17 [-0.40, 0.26] | -0.15 [-1.35, 0.75] |
| t_scan_minus_true_b | -2.49 [-3.08, -0.29] | 0.55 [-0.78, 0.69] | 0.08 [-1.29, 0.73] | -0.18 [-0.41, 0.29] | -0.14 [-1.33, 0.75] |
| t_env_scan_max | 1.40 [0.64, 2.24] | 5.89 [4.06, 7.10] | 6.05 [4.23, 10.37] | 5.05 [3.50, 5.71] | 9.45 [6.39, 13.08] |
| t_scan_minus_true_a_max | -3.84 [-4.39, -1.82] | -2.59 [-3.89, -1.63] | -2.86 [-4.52, -2.32] | -2.32 [-2.91, -2.10] | -2.27 [-3.93, -1.57] |
| t_scan_minus_true_b_max | -3.84 [-4.39, -1.82] | -2.68 [-3.93, -1.66] | -2.82 [-4.55, -2.32] | -2.31 [-2.92, -2.11] | -2.28 [-3.93, -1.59] |
| t_env_scan_mean | 0.89 [0.14, 1.82] | 4.43 [3.14, 5.78] | 5.04 [3.30, 9.11] | 3.64 [2.48, 4.35] | 7.89 [5.47, 11.45] |
| t_scan_minus_true_a_mean | -4.37 [-4.88, -2.31] | -3.78 [-5.21, -2.42] | -4.27 [-5.91, -3.04] | -3.53 [-4.01, -2.70] | -3.59 [-5.04, -2.38] |
| t_scan_minus_true_b_mean | -4.37 [-4.88, -2.31] | -3.87 [-5.25, -2.45] | -4.23 [-5.93, -3.03] | -3.54 [-4.00, -2.71] | -3.55 [-5.03, -2.39] |
| t_pf0_minus_pf1 | 1.01 [0.81, 1.29] | 2.23 [1.97, 2.28] | 2.53 [2.12, 2.78] | 2.12 [1.72, 2.88] | 2.48 [1.85, 3.36] |
| A_ratio | 0.975 [0.940, 1.019] | 1.047 [0.986, 1.074] | 1.030 [1.008, 1.037] | 1.023 [1.014, 1.048] | 1.023 [0.995, 1.046] |
| dh_mm | -2.25 [-2.39, -0.62] | -0.25 [-0.74, -0.14] | -0.70 [-2.09, -0.47] | -0.77 [-1.39, -0.39] | -0.90 [-1.47, -0.02] |
| dA_part_mm | -0.24 [-0.64, 0.21] | 0.55 [-0.66, 1.35] | 0.73 [0.17, 1.19] | 0.49 [0.38, 1.25] | 0.90 [-0.21, 1.31] |

### (b) B/v3b/gt

| column | below 10 mL (n=6) | 10 to 20 mL (n=3, few) | 20 to 40 mL (n=8) | 40 to 80 mL (n=6) | 80 mL and above (n=23) |
|---|---|---|---|---|---|
| t_carve | -2.04 [-2.72, -0.84] | 1.41 [0.15, 2.38] | 1.36 [0.65, 2.69] | 0.63 [0.58, 2.18] | 4.89 [2.54, 6.55] |
| t_plane | -0.21 [-1.14, 0.28] | -0.63 [-1.04, 1.22] | 0.40 [-0.74, 2.27] | -0.51 [-0.86, 0.00] | 0.19 [-0.38, 1.10] |
| t_envmain | 0.88 [-0.22, 1.60] | 1.19 [1.08, 3.49] | 4.27 [2.82, 6.37] | 2.59 [1.75, 3.67] | 6.41 [4.41, 8.93] |
| t_hidden | 0.78 [0.74, 0.98] | 1.13 [1.12, 1.18] | 1.15 [1.14, 1.17] | 1.15 [1.14, 1.15] | 1.16 [1.15, 1.18] |
| t_env_scan | 1.32 [0.46, 2.20] | 4.81 [3.39, 7.23] | 8.35 [6.28, 10.86] | 5.72 [4.64, 7.85] | 11.48 [6.15, 15.30] |
| t_env_true_a | 4.50 [4.10, 4.98] | 10.08 [6.54, 10.99] | 10.74 [6.45, 13.17] | 7.44 [6.24, 9.22] | 14.59 [8.21, 16.35] |
| t_env_true_b | 4.50 [4.09, 4.98] | 10.02 [6.49, 11.03] | 10.67 [6.47, 13.12] | 7.45 [6.25, 9.17] | 14.56 [8.21, 16.32] |
| t_scan_minus_true_a | -3.46 [-3.98, -2.23] | -0.85 [-3.19, -0.82] | -1.23 [-2.63, -0.29] | -1.00 [-1.55, -0.59] | -0.97 [-2.31, 0.21] |
| t_scan_minus_true_b | -3.46 [-3.98, -2.22] | -0.92 [-3.19, -0.87] | -1.22 [-2.61, -0.24] | -1.01 [-1.56, -0.54] | -0.99 [-2.30, 0.21] |
| t_env_scan_max | 0.46 [-0.47, 1.16] | 2.42 [1.71, 4.53] | 5.61 [3.91, 7.82] | 3.83 [3.04, 4.85] | 8.85 [5.02, 12.84] |
| t_scan_minus_true_a_max | -4.46 [-5.09, -3.27] | -3.81 [-5.86, -2.82] | -3.28 [-5.54, -2.43] | -3.35 [-3.67, -2.88] | -2.51 [-4.75, -2.21] |
| t_scan_minus_true_b_max | -4.46 [-5.09, -3.27] | -3.93 [-5.89, -2.86] | -3.25 [-5.50, -2.40] | -3.34 [-3.68, -2.88] | -2.53 [-4.75, -2.22] |
| t_env_scan_mean | 0.24 [-0.70, 0.83] | 1.63 [1.20, 3.69] | 4.78 [3.22, 6.55] | 2.82 [2.55, 3.64] | 7.66 [4.54, 11.42] |
| t_scan_minus_true_a_mean | -4.76 [-5.36, -3.60] | -4.71 [-6.71, -3.38] | -3.99 [-6.63, -3.28] | -3.79 [-4.82, -3.52] | -3.59 [-6.04, -2.96] |
| t_scan_minus_true_b_mean | -4.76 [-5.36, -3.59] | -4.82 [-6.73, -3.42] | -3.97 [-6.59, -3.25] | -3.80 [-4.81, -3.52] | -3.59 [-6.02, -2.97] |
| t_pf0_minus_pf1 | 0.86 [0.77, 1.09] | 1.70 [1.64, 1.84] | 2.10 [1.92, 2.35] | 2.00 [1.46, 2.50] | 2.22 [1.78, 3.18] |
| A_ratio | 0.983 [0.969, 1.014] | 1.064 [1.020, 1.102] | 1.040 [1.020, 1.069] | 1.050 [1.025, 1.073] | 1.038 [1.026, 1.046] |
| dh_mm | -3.39 [-4.44, -1.96] | -3.68 [-4.31, -2.63] | -2.35 [-4.77, -1.20] | -2.68 [-3.09, -2.10] | -2.16 [-3.74, -1.35] |
| dA_part_mm | -0.16 [-0.30, 0.13] | 0.73 [0.07, 1.80] | 1.17 [0.35, 1.57] | 1.15 [0.45, 2.53] | 1.48 [0.93, 1.85] |

### (b) NP/ip=v3b/gt

| column | below 10 mL (n=6) | 10 to 20 mL (n=3, few) | 20 to 40 mL (n=8) | 40 to 80 mL (n=6) | 80 mL and above (n=23) |
|---|---|---|---|---|---|
| t_carve | -0.28 [-0.39, 0.04] | 0.08 [-0.09, 1.35] | 2.14 [0.80, 3.93] | 1.15 [0.14, 1.55] | 3.34 [1.75, 4.93] |
| t_plane | 0.43 [0.29, 0.95] | -0.17 [-0.20, 0.97] | 0.58 [-0.22, 2.73] | -1.10 [-1.88, -0.03] | -0.08 [-1.07, 1.21] |
| t_envmain | 2.26 [1.93, 2.74] | 2.82 [2.46, 4.03] | 4.43 [3.07, 6.69] | 3.04 [1.69, 3.75] | 6.98 [4.91, 8.69] |
| t_hidden | 0.79 [0.76, 0.82] | 0.89 [0.87, 0.91] | 0.97 [0.95, 0.99] | 1.05 [1.03, 1.05] | 1.09 [1.06, 1.12] |
| t_env_scan | 4.38 [3.81, 4.83] | 9.61 [6.71, 10.91] | 10.75 [6.90, 13.56] | 7.56 [6.32, 9.01] | 14.26 [8.29, 15.99] |
| t_env_true_a | 4.65 [4.17, 5.13] | 10.34 [6.69, 11.20] | 10.82 [6.49, 13.25] | 7.49 [6.33, 9.26] | 14.55 [8.26, 16.30] |
| t_env_true_b | 4.65 [4.18, 5.13] | 10.34 [6.69, 11.24] | 10.75 [6.49, 13.22] | 7.50 [6.34, 9.21] | 14.52 [8.26, 16.29] |
| t_scan_minus_true_a | -0.13 [-0.39, 0.17] | 0.84 [-0.18, 0.93] | 0.22 [-0.29, 0.74] | -0.12 [-0.32, 0.02] | -0.26 [-0.77, 0.25] |
| t_scan_minus_true_b | -0.13 [-0.39, 0.17] | 0.77 [-0.22, 0.90] | 0.25 [-0.24, 0.74] | -0.12 [-0.33, 0.02] | -0.27 [-0.75, 0.26] |
| t_env_scan_max | 2.93 [2.56, 3.20] | 6.58 [4.61, 7.62] | 7.44 [4.74, 10.72] | 5.66 [3.99, 6.52] | 11.60 [6.86, 13.44] |
| t_scan_minus_true_a_max | -1.66 [-1.84, -1.09] | -2.73 [-3.48, -1.45] | -2.49 [-3.44, -1.59] | -2.28 [-3.35, -1.99] | -2.74 [-3.23, -1.53] |
| t_scan_minus_true_b_max | -1.66 [-1.85, -1.09] | -2.80 [-3.51, -1.47] | -2.46 [-3.39, -1.59] | -2.29 [-3.31, -2.00] | -2.71 [-3.24, -1.55] |
| t_env_scan_mean | 2.31 [2.05, 2.62] | 4.80 [3.48, 5.88] | 6.05 [3.73, 8.76] | 3.65 [2.87, 5.31] | 9.92 [6.14, 12.11] |
| t_scan_minus_true_a_mean | -2.25 [-2.47, -1.65] | -4.43 [-5.22, -2.53] | -3.66 [-5.33, -2.58] | -2.90 [-4.92, -2.58] | -3.84 [-4.55, -2.43] |
| t_scan_minus_true_b_mean | -2.26 [-2.47, -1.65] | -4.50 [-5.26, -2.56] | -3.63 [-5.24, -2.58] | -2.92 [-4.92, -2.59] | -3.81 [-4.55, -2.44] |
| t_pf0_minus_pf1 | 1.04 [0.78, 1.30] | 2.31 [1.95, 2.32] | 2.57 [2.24, 2.89] | 2.23 [1.67, 2.91] | 2.83 [1.94, 3.45] |
| A_ratio | 1.000 [0.984, 1.020] | 1.060 [1.008, 1.074] | 1.005 [0.994, 1.023] | 1.003 [0.990, 1.011] | 0.997 [0.985, 1.016] |
| dh_mm | -0.13 [-0.27, 0.00] | -0.14 [-0.32, -0.06] | -0.05 [-0.13, 0.14] | 0.07 [-0.30, 0.21] | -0.11 [-0.44, 0.19] |
| dA_part_mm | 0.00 [-0.16, 0.19] | 0.99 [-0.03, 1.16] | 0.05 [-0.21, 0.45] | 0.07 [-0.38, 0.23] | -0.09 [-1.02, 0.38] |

### (b) B/ip/sam

| column | below 10 mL (n=6) | 10 to 20 mL (n=3, few) | 20 to 40 mL (n=8) | 40 to 80 mL (n=6) | 80 mL and above (n=23) |
|---|---|---|---|---|---|
| t_carve | -0.60 [-1.47, 0.94] | 4.27 [2.19, 4.67] | 3.15 [1.61, 6.12] | 1.30 [-8.45, 2.56] | 4.14 [2.54, 6.01] |
| t_plane | -0.08 [-0.95, 0.54] | -0.17 [-0.18, 1.72] | 0.89 [-0.20, 4.10] | -2.09 [-10.88, -0.08] | 0.04 [-1.84, 1.48] |
| t_envmain | 1.15 [0.37, 1.97] | 3.03 [2.55, 4.86] | 4.58 [2.90, 7.94] | 1.71 [-4.36, 3.47] | 5.17 [4.35, 8.04] |
| t_hidden | 0.96 [0.85, 0.99] | 1.17 [1.13, 1.18] | 1.16 [1.13, 1.16] | 1.09 [1.09, 1.11] | 1.13 [1.12, 1.15] |
| t_env_scan | 2.77 [2.21, 3.36] | 9.03 [6.17, 10.46] | 9.57 [6.24, 13.39] | 6.17 [3.85, 7.58] | 12.95 [8.02, 15.65] |
| t_env_true_a | 4.60 [4.14, 5.10] | 10.28 [6.65, 11.15] | 10.83 [6.48, 13.25] | 7.49 [6.31, 9.27] | 14.59 [8.25, 16.35] |
| t_env_true_b | 4.60 [4.15, 5.10] | 10.26 [6.63, 11.18] | 10.76 [6.48, 13.22] | 7.49 [6.33, 9.23] | 14.56 [8.26, 16.33] |
| t_scan_minus_true_a | -2.50 [-2.98, -0.32] | 0.38 [-0.83, 0.58] | -0.10 [-1.24, 0.88] | -0.40 [-10.35, -0.16] | -0.31 [-1.51, 0.77] |
| t_scan_minus_true_b | -2.50 [-2.98, -0.32] | 0.41 [-0.81, 0.55] | -0.09 [-1.26, 0.91] | -0.42 [-10.37, -0.13] | -0.32 [-1.50, 0.78] |
| t_env_scan_max | 1.42 [0.76, 2.20] | 6.04 [4.11, 7.26] | 5.97 [4.22, 10.40] | 4.01 [0.73, 5.53] | 9.37 [6.43, 13.07] |
| t_scan_minus_true_a_max | -3.97 [-4.42, -1.94] | -2.65 [-3.84, -1.70] | -2.84 [-4.56, -2.43] | -3.36 [-13.61, -2.32] | -2.40 [-4.05, -1.65] |
| t_scan_minus_true_b_max | -3.97 [-4.43, -1.94] | -2.74 [-3.87, -1.73] | -2.81 [-4.58, -2.42] | -3.34 [-13.61, -2.33] | -2.41 [-4.04, -1.67] |
| t_env_scan_mean | 0.90 [0.23, 1.77] | 4.49 [3.15, 5.84] | 5.05 [3.15, 9.08] | 2.48 [-0.66, 4.00] | 7.94 [5.48, 11.40] |
| t_scan_minus_true_a_mean | -4.51 [-4.96, -2.45] | -3.93 [-5.26, -2.52] | -4.28 [-5.87, -3.13] | -5.29 [-15.57, -3.06] | -3.61 [-5.27, -2.37] |
| t_scan_minus_true_b_mean | -4.51 [-4.96, -2.45] | -4.01 [-5.29, -2.55] | -4.25 [-5.88, -3.12] | -5.27 [-15.57, -3.07] | -3.62 [-5.28, -2.37] |
| t_pf0_minus_pf1 | 0.99 [0.65, 1.16] | 2.29 [2.04, 2.34] | 2.55 [2.13, 2.60] | 2.28 [1.82, 3.22] | 2.26 [2.02, 3.37] |
| A_ratio | 0.969 [0.941, 0.992] | 1.034 [0.981, 1.057] | 1.030 [1.003, 1.036] | 0.999 [0.772, 1.028] | 1.017 [0.992, 1.043] |
| dh_mm | -2.02 [-2.30, -0.54] | -0.24 [-0.61, -0.13] | -0.56 [-2.01, -0.43] | -0.37 [-0.75, 0.53] | -0.70 [-1.32, 0.02] |
| dA_part_mm | -0.32 [-0.59, -0.08] | 0.40 [-0.70, 1.08] | 0.72 [0.11, 1.14] | -0.04 [-12.87, 0.92] | 0.75 [-0.47, 1.27] |

### (b) B/v3b/sam

| column | below 10 mL (n=6) | 10 to 20 mL (n=3, few) | 20 to 40 mL (n=8) | 40 to 80 mL (n=6) | 80 mL and above (n=23) |
|---|---|---|---|---|---|
| t_carve | -1.45 [-2.42, -0.84] | 2.47 [0.78, 2.84] | 1.41 [0.74, 2.70] | 0.55 [-8.44, 1.09] | 4.43 [2.70, 6.94] |
| t_plane | 0.05 [-1.00, 0.52] | -0.24 [-0.40, 1.38] | 0.41 [-0.56, 2.46] | -1.71 [-10.05, 0.10] | 0.27 [-0.64, 1.20] |
| t_envmain | 1.19 [0.06, 1.90] | 2.64 [1.87, 4.18] | 4.31 [2.87, 6.39] | 1.99 [-4.07, 2.78] | 6.72 [4.58, 9.08] |
| t_hidden | 0.82 [0.80, 1.00] | 1.13 [1.12, 1.16] | 1.16 [1.13, 1.17] | 1.14 [1.08, 1.15] | 1.17 [1.14, 1.17] |
| t_env_scan | 1.46 [0.65, 2.87] | 6.14 [4.06, 7.88] | 8.29 [6.26, 10.89] | 4.94 [2.35, 6.25] | 11.41 [6.10, 15.64] |
| t_env_true_a | 4.51 [4.07, 5.05] | 10.10 [6.54, 10.99] | 10.74 [6.45, 13.15] | 7.44 [6.28, 9.23] | 14.60 [8.20, 16.36] |
| t_env_true_b | 4.51 [4.06, 5.05] | 10.04 [6.49, 11.03] | 10.67 [6.47, 13.11] | 7.45 [6.29, 9.18] | 14.57 [8.21, 16.34] |
| t_scan_minus_true_a | -2.93 [-3.94, -1.70] | -0.93 [-2.50, -0.90] | -1.18 [-2.63, -0.27] | -1.59 [-11.04, -0.87] | -0.39 [-2.15, 0.21] |
| t_scan_minus_true_b | -2.92 [-3.94, -1.70] | -1.05 [-2.53, -0.94] | -1.14 [-2.61, -0.26] | -1.56 [-11.04, -0.86] | -0.40 [-2.16, 0.22] |
| t_env_scan_max | 0.71 [-0.33, 1.72] | 3.80 [2.43, 5.26] | 5.58 [4.01, 7.74] | 3.20 [-0.27, 4.23] | 8.47 [5.03, 13.06] |
| t_scan_minus_true_a_max | -3.88 [-5.04, -2.84] | -3.85 [-5.13, -2.82] | -3.29 [-5.51, -2.47] | -4.00 [-13.83, -3.06] | -3.10 [-4.47, -1.74] |
| t_scan_minus_true_b_max | -3.88 [-5.04, -2.84] | -3.97 [-5.16, -2.86] | -3.28 [-5.47, -2.45] | -3.98 [-13.81, -3.06] | -3.06 [-4.47, -1.72] |
| t_env_scan_mean | 0.48 [-0.57, 1.40] | 2.96 [1.91, 4.42] | 4.87 [3.18, 6.51] | 2.60 [-1.39, 2.73] | 7.49 [4.70, 11.82] |
| t_scan_minus_true_a_mean | -4.18 [-5.30, -3.15] | -4.68 [-5.96, -3.34] | -3.97 [-6.54, -3.34] | -5.26 [-15.33, -3.65] | -3.58 [-5.59, -2.60] |
| t_scan_minus_true_b_mean | -4.17 [-5.30, -3.15] | -4.80 [-5.99, -3.38] | -3.95 [-6.50, -3.32] | -5.23 [-15.32, -3.66] | -3.59 [-5.61, -2.61] |
| t_pf0_minus_pf1 | 0.83 [0.64, 1.07] | 1.82 [1.74, 1.90] | 2.08 [1.93, 2.42] | 2.06 [1.54, 2.87] | 2.09 [1.90, 3.10] |
| A_ratio | 1.025 [0.965, 1.045] | 1.043 [1.017, 1.084] | 1.039 [1.018, 1.062] | 1.032 [0.823, 1.056] | 1.045 [1.024, 1.055] |
| dh_mm | -3.16 [-4.20, -1.85] | -3.54 [-3.69, -2.45] | -2.25 [-4.85, -1.22] | -1.76 [-2.88, -1.07] | -2.17 [-3.90, -1.27] |
| dA_part_mm | 0.22 [-0.35, 0.47] | 0.50 [0.14, 1.55] | 1.12 [0.31, 1.45] | 0.66 [-9.50, 1.36] | 1.29 [0.92, 2.62] |

## (c) Rung B against rung NP, paired on the same items (gt masks, ip): median [Q1, Q3] of the per-item difference B minus NP

| column (B minus NP) | median [Q1, Q3] | n items |
|---|---|---|
| t_carve | 0.85 [-0.35, 1.74] | 46 |
| t_plane | 0.20 [-0.76, 0.89] | 46 |
| t_env_scan | -0.39 [-0.97, 0.03] | 46 |
| A_ratio | 0.018 [-0.005, 0.036] | 46 |

## (d) Spearman rank correlation with the perimeter-to-area ratio of the scan footprint, 2 (L_scan + W_scan) / A_scan (gt masks)

| rung / sensor / masks | n items | rho(t_plane, perimeter-to-area) | rho(t_carve, perimeter-to-area) | rho(dA_part_mm, perimeter-to-area) |
|---|---|---|---|---|
| B/ip/gt | 46 | -0.192 | -0.428 | -0.294 |
| B/v3b/gt | 46 | -0.287 | -0.512 | -0.351 |
| NP/ip=v3b/gt | 46 | -0.012 | -0.507 | -0.185 |

