# ladder: oracle-substitution error budget, single-item rendered benchmarks (MF3D 125 / NV-3D clean 99 / NV-3D drifted 99)

Nothing in `pipeline/foodscan/` was touched. Harness: `pipeline/eval/errbudget_ladder.py` (stages meshes / nf / runs / hull), `errbudget_ladder_report.py`, `errbudget_ladder_diag.py`, `errbudget_ladder_bmask.py`; sbatch + helper scripts, CSVs, diagnostic sheets in `results/error_budget/ladder/` (`out/ladder.md` = generated tables, `out/rows.csv` = every per-item estimate, `out/worst15_*.csv`, `sheets/*.png`, `bmask_rows.csv`, `bmask_oracle_names_rows.csv`, `raw/` = per-run JSONs). Cluster outputs: `$PROJ/resume_diag/ladder/`.

## Headline

1. **The all-oracle floor is above 5 %.** With exact plane, exact poses, noise-free depth and an ideal (0.5 mm, exact-ray) depth-carving visual hull of the 26 views, median APE is **5.7 % (MF3D all 125; 5.7 % held-out 63), 6.0 % (NV-3D, clean and drifted-with-true-poses)**, all positive bias (+5.7 / +6.0). That excess is volume no silhouette/depth view can remove (undercuts, hollow undersides, overhangs): the hidden-volume term. No carving method without a shape prior can get under ~5.7 / 6.0 % on these 26-view orbits.
2. **The default's 4.1 / 4.4 % is below the floor only because errors cancel**: the carve erodes the hull (margin + noise + 2 mm voxels + shell 0.7 mm: median -4.9 pp MF3D, -7.6 pp NV clean relative to the ideal hull) against the +5.7/+6.0 hidden volume. Per-item default error is almost a copy of the hidden volume (Pearson r(default, VH_ideal excess) = +0.97 MF3D, +0.80 NV clean). MF3D bias +0.7 / NV bias -3.3 are the net of two opposite 5-8 pp terms.
3. **Plane, depth noise and sigma are not the problem on the clean sets**: GT plane alone -0.08 pp [-0.19, +0.21] (MF3D), -0.12 (NV); noise-free depth alone (shell 0.7) -0.28 (MF3D), -0.24 (NV), both CIs span 0. The fitted plane sits -0.02 mm from truth (median; measured at table points beside the object), NOT 0.87 mm low (that number does not reproduce with this fuser/fitter; I did not trace where it came from).
4. **View geometry, not view count, sets the floor**: 100 ideal views on the benchmark's own elevation law (30-50 deg orbit) leave the hull at +5.75 % (MF3D) / +6.4 % (NV); 100 ideal views on a hemisphere (12-90 deg) cut it to +3.0 % / +2.2 %. The 26-view orbit has 24 views at 30-50 deg and only 2 overhead; run_meal's `depth_views(stride=2)` keeps only 13 of the 26 (hull +6.3 / +6.2 vs +5.7 / +6.0 with all 26).
5. **NV-3D drifted: 9.1 pp of the 13.0 % is pose drift; sigma is nothing.** Same 99 objects: drifted poses/2.8 mm 13.0 %, TRUE poses/2.8 mm 3.95 %, TRUE poses/2.0 mm (clean benchmark) 4.38 %. Drift effect -9.06 pp [-13.57, -5.66]; sigma 2.8 -> 2.0 effect +0.44 pp [-0.10, +0.71] (i.e. the noisier set is, if anything, slightly better). Default APE grows with drift translation RMS (4-9 mm: 8.0 %, 9-15: 15.1 %, 15-21: 24.5 %; Spearman +0.39; with true poses -0.06).
6. **SAM 3 masks cost +0.75 pp [+0.09, +2.53]** median APE on MF3D (125, 2 SAM failures excluded; +1.25 [+0.17, +2.94] counting the failures as 100 % APE); 0 pp when the SAM 3 mask IoU >= 0.9 (95 scans), +5.2 pp [+1.2, +9.4] when IoU < 0.9 (28 scans). With oracle names, current code, held-out 63: A 4.86 -> B 5.79 (+0.93 [-0.46, +2.53]).

## What was run, and what each row means

* **Harness faithfulness.** `runs` calls `foodscan.run_meal.run` itself (GT masks `gt/masks`, oracle name, `poses=arkit`, `--volume auto`, pose-correct off, shell 0.7), through symlink views like `mf3d_e2e_run`. Oracles are swapped by pointing at another scan dir or by rebinding `run_meal.fit_support_plane_info` inside the harness process (GT plane = y 0 of the ARKit frame = table z 0 of the mesh frame, `mf3d_to_scan.M`).
* **Default reproduction** (vs `results/metafood3d/e2e/runs/gate_validation/raw/off`, `results/nv3d/e2e/gate_validation/raw/g_{c,d}_off`): MF3D 125/125 scans bit-identical (max rel diff 0.0); NV-3D clean 99/99 bit-identical (0.0). NV-3D drifted is NOT reproducible bit-wise (the known nondeterminism of the drifted runs, `results/nv3d/e2e/README.md`): 61/99 differ > 1e-6, 31 > 1e-3, 13 > 1 %, max 120 % (one scan), median diff 1.7e-4; the median APE reproduces (13.0 here vs 12.9 recorded). Use +-0.3 pp as run noise on the drifted rows.
* **Already oracle in the default 'A' benchmark**: GT masks, exact camera poses (MF3D and NV clean: renders at true ARKit poses), oracle category name. The ladder therefore starts from those; (b) only exists for the drifted set.
* **Scan sets.** MF3D `data/metafood3d/e2e_scans` (sigma 2.0 mm, true poses). NV clean `data/nv3d_e2e/scans` (2.0 mm, true poses). NV drifted `scans_dd` (2.8 mm, drifted poses; frames.jsonl of `scans_d` perturbed). `scans_d` = the same renders with the TRUE poses (verified: `scans` and `scans_d` frames.jsonl identical, max |dT| = 0 for all 105; `scans_dd` symlinks `scans_d` depth/masks) = the GT-pose pair for (b).
* **(a)** GT plane. For the DRIFTED set the y=0 plane is not meaningful with drifted poses (the table is no longer at one height in the drifted world): the 'a alone' row there (27.3 %) is an artefact, do not read it; the meaningful drifted rows are b, ab, abc.
* **(c)** noise-free depth: `eval.errbudget_ladder nf` re-renders only depth with `mf3d_to_scan.Renderer.depth(..., sigma=0)` at the scan's own 26 true camera poses (rgb, conf, masks, poses symlinked; `conf == 2` matches the render's valid mask in every frame; measured noise MAD of old vs new depth 2.00 mm). Equivalent to `mf3d_to_scan --depth-noise 0` without re-rendering rgb. sigma_hat then falls below the 0.3 mm auto gate, so `--volume carve` forces carving with the margin floor (1 mm, `CARVE_MARGIN_FLOOR`); reported with shell 0.7 (the shipped correction, rule `margin <= 4.5 mm`) and shell 0 both. I headline c07 (shell 0.7 = the pipeline unchanged apart from forced carving); c0 shows the raw margin shell (+7.5..8 % bias), `ac_m025` shows margin 0.25 mm + shell 0 (still 2 mm voxels, 13 depth views).
* **(d)/(e)** `vh_exact`: voxels of the Z-up box around the GT mesh (0.5 mm), a voxel is carved when it lies in front of the first GT-mesh hit (or the mesh is missed) along ITS OWN ray from a view in which it is inside the image; margin 0, 1 vote; exact rays, because carving a 256x192 depth image with `carve_survivors` at margin 0 under-counts by 3-6 % (every view erodes by slope x pixel and carving is a union; `vh_selftest.py`: sphere 113.1 mL / box 400 mL -> exact VH 114.1 / 400.0, depth-image carve 107.5 / 386). `d13` uses the 13 frames run_meal keeps, `d26` all 26 = VH_ideal. Hull rows are computed from the GT mesh (the same noise-free cameras) and are identical for NV clean and NV drifted-with-true-poses. **The (d) row and the (e) hidden-volume term are the same number**: the all-oracle pipeline error = VH_ideal vs GT; there is no further residual to attribute.
* **(f)** GT mesh plane-closing height map (2 mm cells, `mf3d_e2e_diag.gt_topmap`): +31.4 % MF3D (the known +31.6 %), +30.8 % NV. Reference only.
* Held-out = odd-indexed categories of the sorted unique categories of the 125 (the `cells.py` rule, 63 keys; `keys_mf3d_heldout.txt`). Shape class (rule of `mf3d_sam3d_report.py` / NV README, extended): piled = kind pile/topping, leafy/thin = kind `leaves` (none occurs in these sets: n = 0), flat = min/max extent < 0.3, irregular = GT box-fill < 0.45, else round; `kind` = the one the oracle name gives (recorded in the default run). **In-bowl: the 9 MF3D `X(bowl)` objects are excluded** (GT mask covers the bowl, no watertight food mesh; see `runs/integrated_v1`); NV-3D has no bowls. Size terciles = by GT mL within each set.
* CI = paired bootstrap, 10000 resamples over items (single-item scenes), of the change in median APE vs the default row of the same set; `a alone` on held-out shows +0.21 [-0.16, +0.21]: asymmetric because the point estimate and the bootstrap median differ for a median of 63 values.

## Job IDs / commands

sbatch wrapper `ladder.sbatch` (`--export=ALL,STAGE=<meshes|nf|runs|hull>,ARG=<mf3d|nv3d|nv3d_c|nv3d_d>,NSHARDS=10`, `--array=0-9`, `--settings ...`). meshes: MF3D 32864982 (first try 32864800 failed: no openpyxl, fixed with the `preview/pylib` PYTHONPATH), NV 32864801. nf: NV 32864999, MF3D 32865895. runs (default,a,[b,ab]): nv3d_c 32865000, nv3d_d 32865001, mf3d 32865905; runs (c/ac/abc settings): nv3d_c 32865072, nv3d_d 32865082, mf3d 32865949. hull: NV 32865950, MF3D 32866216. Hull self-test 32865767 (`vh_selftest.py`). Diagnostics (`diag.sbatch`): 32867800 (NV clean), 32867801 (NV drifted), 32868471 (MF3D). B with oracle names (`bsam.sbatch`, GPU, mf3d_e2e_run B --names-from): 32866269, 32867834, 32868587 (one extra duplicate, 32870275, cancelled). Tables: `python -m eval.errbudget_ladder_report raw out`; mask table: `python -m eval.errbudget_ladder_bmask out/bmask.md raw/Boracle`.

# Generated tables (out/ladder.md)

# Oracle-substitution ladder (generated by eval/errbudget_ladder_report.py)

## Reproduction of the default

```
mf3d: n=125 scans compared with the recorded gate_validation OFF run; max rel diff 0.000e+00, median 0.000e+00, scans with rel diff > 1e-6: 0, > 1e-3: 0, > 1%: 0
nv3d_c: n=99 scans compared with the recorded gate_validation OFF run; max rel diff 0.000e+00, median 0.000e+00, scans with rel diff > 1e-6: 0, > 1e-3: 0, > 1%: 0
nv3d_d: n=99 scans compared with the recorded gate_validation OFF run; max rel diff 1.198e+00, median 1.695e-04, scans with rel diff > 1e-6: 61, > 1e-3: 31, > 1%: 13
```

### Ladder: mf3d all

**mf3d all** (n=125)

| setting | n | median APE % | median signed % | mean APE % | d median APE vs default [95% CI] |
|---|---|---|---|---|---|
| DEFAULT (pose-corr off, auto carve, shell 0.7) | 125 | 4.07 | +0.66 | 9.37 | - |
| (a) GT support plane (alone) | 125 | 4.00 | +0.77 | 9.43 | -0.08 [-0.19, +0.21] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0.7 | 125 | 3.79 | +0.87 | 9.33 | -0.28 [-0.87, +0.51] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0 | 125 | 8.06 | +8.06 | 14.44 | +3.98 [+2.54, +6.04] |
| cum: a + c, shell 0.7 | 125 | 3.64 | +1.03 | 9.38 | -0.43 [-0.87, +0.49] |
| cum: a + c, shell 0 | 125 | 8.15 | +8.15 | 14.55 | +4.08 [+2.64, +6.16] |
| cum: a + c, margin 0.25 mm, shell 0 (2 mm voxels still) | 125 | 5.14 | +5.14 | 11.41 | +1.07 [-0.22, +2.90] |
| cum (d): ideal 0.5 mm carve, exact plane + noise-free depth, margin 0, the 13 views run_meal keeps (stride 2) | 125 | 6.32 | +6.32 | 12.35 | +2.25 [+0.81, +4.06] |
| cum (d)+(e): ideal 0.5 mm carve, all 26 views = VH_ideal (all-oracle pipeline error = hidden-volume term) | 125 | 5.72 | +5.72 | 11.88 | +1.65 [+0.51, +3.74] |
| (f) ref: plane-closing ideal height map of the GT mesh (2 mm cells) | 125 | 31.41 | +31.41 | 45.39 | +27.34 [+23.86, +37.13] |

### Ladder: nv3d_c all

**nv3d_c all** (n=99)

| setting | n | median APE % | median signed % | mean APE % | d median APE vs default [95% CI] |
|---|---|---|---|---|---|
| DEFAULT (pose-corr off, auto carve, shell 0.7) | 99 | 4.38 | -3.27 | 6.34 | - |
| (a) GT support plane (alone) | 99 | 4.26 | -3.12 | 6.27 | -0.12 [-0.47, +0.05] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0.7 | 99 | 4.14 | -3.08 | 6.06 | -0.24 [-0.68, +0.24] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0 | 99 | 7.92 | +7.92 | 9.24 | +3.53 [+2.06, +4.88] |
| cum: a + c, shell 0.7 | 99 | 4.02 | -3.07 | 6.04 | -0.36 [-0.75, +0.17] |
| cum: a + c, shell 0 | 99 | 7.99 | +7.99 | 9.35 | +3.60 [+2.19, +4.93] |
| cum: a + c, margin 0.25 mm, shell 0 (2 mm voxels still) | 99 | 4.51 | +3.96 | 6.35 | +0.13 [-1.02, +1.61] |
| cum (d): ideal 0.5 mm carve, exact plane + noise-free depth, margin 0, the 13 views run_meal keeps (stride 2) | 99 | 6.23 | +6.23 | 7.33 | +1.85 [+0.80, +3.30] |
| cum (d)+(e): ideal 0.5 mm carve, all 26 views = VH_ideal (all-oracle pipeline error = hidden-volume term) | 99 | 5.98 | +5.98 | 7.00 | +1.59 [+0.52, +3.08] |
| (f) ref: plane-closing ideal height map of the GT mesh (2 mm cells) | 99 | 30.79 | +30.79 | 36.28 | +26.41 [+21.97, +32.42] |

### Ladder: nv3d_d all

**nv3d_d all** (n=99)

| setting | n | median APE % | median signed % | mean APE % | d median APE vs default [95% CI] |
|---|---|---|---|---|---|
| DEFAULT (pose-corr off, auto carve, shell 0.7) | 99 | 13.01 | -7.91 | 22.52 | - |
| (a) GT support plane (alone) | 99 | 27.30 | -8.36 | 30.82 | +14.29 [+4.41, +19.70] |
| (b) GT camera poses (alone) | 99 | 3.95 | -2.39 | 6.18 | -9.06 [-13.57, -5.66] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0.7 | 99 | 13.91 | -10.77 | 23.68 | +0.90 [-2.52, +3.30] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0 | 99 | 11.61 | -6.31 | 21.77 | -1.40 [-5.18, +0.66] |
| cum: a + b | 99 | 3.93 | -2.22 | 6.13 | -9.08 [-13.66, -5.66] |
| cum: a + b + c, shell 0.7 | 99 | 4.02 | -3.07 | 6.04 | -8.99 [-13.52, -5.55] |
| cum: a + b + c, shell 0 | 99 | 7.99 | +7.99 | 9.35 | -5.02 [-10.02, -1.66] |
| cum: a + b + c, margin 0.25 mm, shell 0 (2 mm voxels still) | 99 | 4.51 | +3.96 | 6.35 | -8.50 [-13.26, -5.01] |
| cum (d): ideal 0.5 mm carve, exact plane + noise-free depth, margin 0, the 13 views run_meal keeps (stride 2) | 99 | 6.23 | +6.23 | 7.33 | -6.78 [-11.53, -3.22] |
| cum (d)+(e): ideal 0.5 mm carve, all 26 views = VH_ideal (all-oracle pipeline error = hidden-volume term) | 99 | 5.98 | +5.98 | 7.00 | -7.03 [-11.72, -3.57] |
| (f) ref: plane-closing ideal height map of the GT mesh (2 mm cells) | 99 | 30.79 | +30.79 | 36.28 | +17.78 [+11.38, +25.01] |

### Ladder: mf3d held-out

**mf3d held-out** (n=63)

| setting | n | median APE % | median signed % | mean APE % | d median APE vs default [95% CI] |
|---|---|---|---|---|---|
| DEFAULT (pose-corr off, auto carve, shell 0.7) | 63 | 4.86 | +0.96 | 9.14 | - |
| (a) GT support plane (alone) | 63 | 5.07 | +1.01 | 9.19 | +0.21 [-0.16, +0.21] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0.7 | 63 | 4.25 | +1.02 | 8.93 | -0.61 [-1.53, +0.34] |
| (c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0 | 63 | 7.51 | +7.51 | 13.90 | +2.65 [+0.82, +5.48] |
| cum: a + c, shell 0.7 | 63 | 4.46 | +1.11 | 8.98 | -0.40 [-1.48, +0.30] |
| cum: a + c, shell 0 | 63 | 7.74 | +7.74 | 14.00 | +2.87 [+0.84, +5.54] |
| cum: a + c, margin 0.25 mm, shell 0 (2 mm voxels still) | 63 | 5.07 | +5.07 | 10.84 | +0.21 [-1.97, +2.77] |
| cum (d): ideal 0.5 mm carve, exact plane + noise-free depth, margin 0, the 13 views run_meal keeps (stride 2) | 63 | 5.84 | +5.84 | 11.66 | +0.98 [-0.96, +3.94] |
| cum (d)+(e): ideal 0.5 mm carve, all 26 views = VH_ideal (all-oracle pipeline error = hidden-volume term) | 63 | 5.73 | +5.73 | 11.12 | +0.87 [-1.16, +3.74] |
| (f) ref: plane-closing ideal height map of the GT mesh (2 mm cells) | 63 | 33.82 | +33.82 | 46.05 | +28.96 [+22.71, +40.06] |

### Breakdown: mf3d all; cells = median APE % / median signed % (settings: default, a, c0, d26)


**by shape class**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| round | 31 | 2.4 / -2.4 | 2.2 / -2.2 | 4.7 / +4.7 | 3.8 / +3.8 |
| flat | 37 | 7.8 / +7.7 | 7.9 / +7.8 | 15.1 / +15.1 | 13.6 / +13.6 |
| piled | 15 | 5.3 / +5.3 | 5.4 / +5.4 | 9.6 / +9.6 | 7.6 / +7.6 |
| irregular | 42 | 3.0 / +0.7 | 3.0 / +0.9 | 7.3 / +7.3 | 5.2 / +5.2 |

**by size tercile of GT volume (<= 82 mL, <= 182 mL, larger)**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| small | 42 | 5.7 / -0.3 | 5.9 / -0.1 | 10.3 / +10.3 | 7.7 / +7.7 |
| mid | 41 | 4.3 / +2.3 | 4.2 / +2.5 | 9.0 / +9.0 | 7.2 / +7.2 |
| large | 42 | 2.2 / +0.7 | 2.2 / +0.7 | 5.5 / +5.5 | 3.8 / +3.8 |
### Breakdown: nv3d_c all; cells = median APE % / median signed % (settings: default, a, c0, d26)


**by shape class**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| round | 28 | 5.0 / -4.8 | 4.8 / -4.6 | 5.2 / +5.2 | 4.6 / +4.6 |
| flat | 12 | 5.9 / -4.3 | 5.8 / -4.1 | 5.3 / +5.3 | 4.9 / +4.9 |
| piled | 36 | 3.9 / -3.0 | 3.8 / -2.7 | 9.8 / +9.8 | 7.4 / +7.4 |
| irregular | 23 | 3.1 / -0.3 | 2.9 / -0.1 | 9.0 / +9.0 | 7.2 / +7.2 |

**by size tercile of GT volume (<= 28 mL, <= 65 mL, larger)**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| small | 33 | 5.5 / -5.5 | 5.4 / -5.3 | 7.9 / +7.9 | 6.5 / +6.5 |
| mid | 33 | 2.7 / -2.6 | 2.6 / -2.3 | 8.8 / +8.8 | 6.9 / +6.9 |
| large | 33 | 4.9 / -2.2 | 4.8 / -2.2 | 4.8 / +4.8 | 3.6 / +3.6 |
### Breakdown: nv3d_d all; cells = median APE % / median signed % (settings: default, b, abc0, d26)


**by shape class**

| group | n | default: APE / signed | b: APE / signed | abc0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| round | 28 | 10.8 / -10.1 | 4.4 / -4.2 | 5.2 / +5.2 | 4.6 / +4.6 |
| flat | 12 | 17.1 / -7.9 | 5.3 / -3.8 | 5.4 / +5.4 | 4.9 / +4.9 |
| piled | 36 | 17.4 / -5.9 | 3.7 / -1.3 | 10.2 / +10.2 | 7.4 / +7.4 |
| irregular | 23 | 11.8 / -4.9 | 2.8 / +0.4 | 9.0 / +9.0 | 7.2 / +7.2 |

**by size tercile of GT volume (<= 28 mL, <= 65 mL, larger)**

| group | n | default: APE / signed | b: APE / signed | abc0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| small | 33 | 20.1 / -17.1 | 5.4 / -4.6 | 8.0 / +8.0 | 6.5 / +6.5 |
| mid | 33 | 14.4 / -7.9 | 2.5 / -1.1 | 8.8 / +8.8 | 6.9 / +6.9 |
| large | 33 | 8.2 / -3.3 | 4.5 / -1.7 | 4.8 / +4.8 | 3.6 / +3.6 |
### Breakdown: mf3d held-out; cells = median APE % / median signed % (settings: default, a, c0, d26)


**by shape class**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| round | 15 | 1.1 / -0.5 | 1.2 / -0.5 | 5.1 / +5.1 | 4.1 / +4.1 |
| flat | 16 | 5.2 / +5.2 | 5.4 / +5.4 | 14.1 / +14.1 | 11.5 / +11.5 |
| piled | 9 | 11.3 / +11.3 | 11.4 / +11.4 | 17.4 / +17.4 | 15.0 / +15.0 |
| irregular | 23 | 6.4 / -0.3 | 6.2 / -0.2 | 6.8 / +6.8 | 3.8 / +3.8 |

**by size tercile of GT volume (<= 82 mL, <= 199 mL, larger)**

| group | n | default: APE / signed | a: APE / signed | c0: APE / signed | d26: APE / signed |
|---|---|---|---|---|---|
| small | 21 | 6.3 / -1.9 | 6.2 / -1.6 | 9.6 / +9.6 | 7.6 / +7.6 |
| mid | 21 | 5.9 / +4.9 | 5.7 / +5.1 | 13.5 / +13.5 | 12.2 / +12.2 |
| large | 21 | 2.1 / +1.0 | 2.1 / +1.0 | 5.3 / +5.3 | 3.8 / +3.8 |

### Hull excess over GT (visual hull of the views, depth carving, noise-free, exact plane), mf3d, n=125; signed % = 100(VH/GT - 1)

| hull | median signed % | median APE % | p90 signed % | min signed % | n with VH < GT-1% |
|---|---|---|---|---|---|
| 0.5 mm, 26 views (VH_ideal) | +5.72 | 5.72 | +25.94 | +0.8 | 0 |
| 0.5 mm, 13 views (run_meal stride 2) | +6.32 | 6.32 | +27.86 | +1.0 | 0 |
| 1 mm, 12 orbit views | +6.33 | 6.33 | +27.90 | +1.0 | 0 |
| 1 mm, 24 orbit views | +5.92 | 5.92 | +25.93 | +0.8 | 0 |
| 1 mm, 26 views | +5.79 | 5.79 | +25.93 | +0.8 | 0 |
| 1 mm, 26 views, silhouette only (no depth carving) | +27.90 | 27.90 | +90.50 | +1.8 | 0 |
| 1 mm, 100 ideal orbit views | +5.75 | 5.75 | +26.78 | +0.9 | 0 |
| 1 mm, 100 ideal hemisphere views | +3.02 | 3.02 | +16.45 | -0.0 | 0 |
| GT plane-closing height map (2 mm) | +31.41 | 31.41 | +83.66 | +7.1 | 0 |

VH_ideal (0.5 mm, 26 views) excess by shape class: round: n=31, median +3.8 %; flat: n=37, median +13.6 %; piled: n=15, median +7.6 %; irregular: n=42, median +5.2 %


### Hull excess over GT (visual hull of the views, depth carving, noise-free, exact plane), nv3d_c, n=99; signed % = 100(VH/GT - 1)

| hull | median signed % | median APE % | p90 signed % | min signed % | n with VH < GT-1% |
|---|---|---|---|---|---|
| 0.5 mm, 26 views (VH_ideal) | +5.98 | 5.98 | +12.52 | +0.1 | 0 |
| 0.5 mm, 13 views (run_meal stride 2) | +6.23 | 6.23 | +13.20 | +0.1 | 0 |
| 1 mm, 12 orbit views | +6.28 | 6.28 | +13.19 | +0.2 | 0 |
| 1 mm, 24 orbit views | +5.94 | 5.94 | +12.50 | +0.1 | 0 |
| 1 mm, 26 views | +5.94 | 5.94 | +12.50 | +0.1 | 0 |
| 1 mm, 26 views, silhouette only (no depth carving) | +17.53 | 17.53 | +36.75 | +2.7 | 0 |
| 1 mm, 100 ideal orbit views | +6.38 | 6.38 | +12.54 | +0.1 | 0 |
| 1 mm, 100 ideal hemisphere views | +2.24 | 2.24 | +7.01 | -0.1 | 0 |
| GT plane-closing height map (2 mm) | +30.79 | 30.79 | +55.58 | +3.4 | 0 |

VH_ideal (0.5 mm, 26 views) excess by shape class: round: n=28, median +4.6 %; flat: n=12, median +4.9 %; piled: n=36, median +7.4 %; irregular: n=23, median +7.2 %


### Default = hidden volume + carve-vs-ideal-hull (per item, signed %; median over items)

| set | n | default | VH_ideal vs GT (hidden volume, 26 views) | default vs VH_ideal (carve effect: erosion by margin/noise/2 mm voxels + shell 0.7, 13 views) | Pearson r(default, VH_ideal excess) | share of items with VH_ideal excess > 5 % | share with default APE < 5 % |
|---|---|---|---|---|---|---|---|
| mf3d all | 125 | +0.66 | +5.72 | -4.85 | +0.97 | 0.57 | 0.58 |
| nv3d_c all | 99 | -3.27 | +5.98 | -7.56 | +0.80 | 0.65 | 0.59 |
| nv3d_d all | 99 | -7.91 | +5.98 | -12.88 | +0.37 | 0.65 | 0.21 |
| mf3d held-out | 63 | +0.96 | +5.73 | -3.93 | +0.94 | 0.54 | 0.51 |

### Worst 15 at default, mf3d held-out (signed %, see worst15_mf3d.csv)


### Worst 15 at default, nv3d_c all (signed %, see worst15_nv3d_c.csv)


### Worst 15 at default, nv3d_d all (signed %, see worst15_nv3d_d.csv)


### NV-3D drifted: pose drift vs 2.8 vs 2.0 mm sigma (paired, same 99 objects)

| config | median APE % | median signed % |
|---|---|---|
| drifted poses, sigma 2.8 (benchmark default) | 13.01 | - |
| TRUE poses, sigma 2.8 (scans_d) | 3.95 | - |
| TRUE poses, sigma 2.0 (clean benchmark) | 4.38 | - |

pose drift effect (default -> true poses, sigma fixed 2.8): -9.06 pp [-13.57, -5.66]; sigma effect (2.8 -> 2.0, true poses): +0.44 pp [-0.10, +0.71]

Spearman(default APE, drift translation RMS) = +0.39; with TRUE poses (b) = -0.06. Default median APE by drift RMS tercile: 4-9 mm: 8.0 % (n=33), 9-15 mm: 15.1 % (n=33), 15-21 mm: 24.5 % (n=33)


# 15 worst items at default (signed %; a/b/c0/d26 = the same item under that oracle; sheets: `sheets/<bench>_{1,2,3}.png`, rows in table order, panels = side view GT grey vs fused cloud red with table (black) / fitted plane (blue), y=0 slice grey both / blue GT only / red carve only, top view)

Reading: every MF3D and NV-clean item with a large POSITIVE error has default ~ d26 (the hull itself is that wrong: hidden volume). Every large NEGATIVE NV-clean error is a small/thin item (<= 17 mL) whose c0 (shell 0) error is within a few %: the constant 0.7 mm shell correction removes up to 38-50 % of a 1-17 mL item. Plane offset is never the cause (|off| <= 0.03 mm).

Count by cause: MF3D held-out 15/15 hidden volume (undercut/underside/overhang). NV clean: 8 hidden volume (lobster, lasagna, rib, steak, pork-feet, whole chicken, chicken strip 15g, chicken leg), 7 shell over-subtraction on tiny/thin items (beef strip 1g, french fry, granola bar, carrot, two steak pieces, chicken strip 18g). NV drifted: 14/15 pose drift (the GT-pose run b brings them to -20..+11 %), 1 (lobster) hidden volume + drift.

NV-3D drifted attribution, whole set: pose drift -9.06 pp [-13.57, -5.66]; sigma 2.8 vs 2.0: +0.44 pp [-0.10, +0.71] (GT-pose paired runs b vs clean default). The drift also inflates sigma_hat (median 5.7 mm vs 2.0) and the plane-fit offset (median -0.5 mm, p10/p90 -5.0/+6.9 mm), so the default drifted run carves with a 5.7 mm margin (above the 4.5 mm shell cap, so no shell correction) against displaced silhouettes.

#### mf3d

| key | class | GT mL | default % | a | b | c0 | d26 (hull) | GT top-map % | plane off mm | sigma_hat mm | cause |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Carrot__carrot_3 | flat | 164.4 | 59.1 | 59.5 |  | 67.6 | 59.1 | 84.3 | -0.03 | 2.08 | wide curved slab raised off the table: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Papaya__new_pappaya_2 | irregular | 487.9 | 42.8 | 42.8 |  | 47.7 | 41.3 | 84.0 | -0.03 | 2.0 | half papaya, hollow/concave cut face hidden under the dome: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Chocolate__new_chocolate_1 | flat | 55.6 | 42.6 | 43.0 |  | 56.2 | 55.0 | 64.9 | -0.02 | 2.1 | thin 1.4 cm slab with hollow underside (GT fill 0.39): undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Nachos__new_nachos_1 | piled | 135.8 | 34.3 | 34.6 |  | 42.0 | 32.8 | 77.8 | -0.03 | 2.07 | heap of chips with a cavity beneath: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Tuna_salad__new_tuna_salad_2 | piled | 96.9 | 31.6 | 32.2 |  | 37.0 | 28.4 | 249.1 | -0.03 | 2.05 | dish-shaped pile, rim over a hollow interior: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Breaded_Fish__breaded_fish_2 | irregular | 133.6 | 29.1 | 29.4 |  | 36.0 | 25.8 | 110.0 | -0.03 | 2.02 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) (bottom lifted) |
| Breaded_Fish__breaded_fish_3 | irregular | 162.4 | 26.6 | 26.8 |  | 33.5 | 24.1 | 82.0 | -0.02 | 2.0 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) (bottom lifted) |
| Mac__new_mac_and_cheese_1 | piled | 367.3 | 26.4 | 26.6 |  | 30.4 | 23.1 | 127.9 | -0.02 | 2.0 | mushroom profile, top rim wider than base: overhang cavity is occluded by the rim |
| Peanuts__new_peanut_6 | piled | 352.1 | 22.8 | 22.9 |  | 26.3 | 16.7 | 116.7 | -0.03 | 2.01 | conical heap with flat overhanging top: overhang cavity occluded by the rim |
| Chicken_breast__breast_2 | irregular | 149.5 | 21.8 | 21.9 |  | 28.9 | 22.4 | 49.4 | -0.02 | 2.01 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Breaded_Fish__breaded_fish_1 | flat | 183.6 | 21.5 | 21.7 |  | 28.0 | 22.9 | 64.0 | -0.02 | 2.0 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Salmon_Grill__new_salmon_1 | flat | 147.9 | 11.6 | 11.8 |  | 18.9 | 15.1 | 30.7 | -0.02 | 2.01 | slab, underside gap along base + 0.7 mm shell residual |
| Mac__mac1 | piled | 215.6 | 11.3 | 11.4 |  | 17.4 | 15.0 | 29.7 | -0.03 | 2.01 | base gap under dome: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Mashed_Potato__new_mashed_potato_2 | irregular | 198.3 | 10.6 | 10.7 |  | 17.5 | 16.4 | 21.2 | -0.02 | 2.02 | thin base gap: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| Chicken_tender__tender_1 | flat | 63.3 | 10.5 | 10.7 |  | 19.4 | 14.4 | 39.1 | -0.02 | 2.0 | base gap under rounded body: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |

#### nv3d_c

| key | class | GT mL | default % | a | b | c0 | d26 (hull) | GT top-map % | plane off mm | sigma_hat mm | cause |
|---|---|---|---|---|---|---|---|---|---|---|---|
| id-98-lobster-75g | piled | 93.8 | 58.2 | 58.4 |  | 66.6 | 46.2 | 111.5 | -0.03 | 2.02 | curved body with large cavity beneath (GT fill 0.17): hidden volume, VH_ideal +46 % |
| id-13-salad-beef-strip-1g | piled | 1.2 | -33.6 | -33.6 |  | -3.4 | 4.9 | 36.8 | -0.02 | 2.01 | 1.2 mL sliver: shell 0.7 mm removes ~38 % of its volume (shell-0 run: -3 %) |
| id-97-french-fry-6g | piled | 7.5 | -21.8 | -21.5 |  | -5.6 | 0.7 | 143.5 | -0.03 | 2.01 | thin 2 cm stick, 7.5 mL: shell over-subtraction (shell 0: -6 %) |
| id-62-lasagna-390g | piled | 487.5 | 21.1 | 21.2 |  | 26.0 | 21.2 | 42.8 | -0.02 | 2.0 | 15 cm slab, base lifted along its whole width: undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-8-nature-valley-granola-bar-1g | irregular | 2.2 | -19.3 | -19.6 |  | 8.0 | 8.1 | 44.0 | -0.02 | 1.98 | 2.2 mL: shell over-subtraction (shell 0: +8 %) |
| id-59-rib-98g | flat | 122.5 | 18.6 | 18.7 |  | 25.5 | 22.4 | 58.6 | -0.03 | 2.02 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-100-steak-153g | flat | 191.2 | 17.5 | 17.6 |  | 24.1 | 20.5 | 45.8 | -0.02 | 2.01 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-85-pork-feet-116g | piled | 145.0 | 15.0 | 15.1 |  | 21.4 | 14.9 | 60.7 | -0.02 | 2.0 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-12-carrot-9g | round | 11.2 | -14.9 | -14.9 |  | -0.6 | 1.7 | 21.3 | -0.02 | 2.0 | 11 mL thin cylinder: shell over-subtraction (shell 0: -0.6 %) |
| id-102-steak-piece-13g | piled | 16.3 | -14.6 | -14.4 |  | -0.5 | 0.1 | 104.0 | -0.03 | 2.0 | 16 mL thin upright piece: shell over-subtraction (shell 0: -0.5 %) |
| id-24-near-whole-chicken-680g | irregular | 647.6 | 14.4 | 14.4 |  | 17.8 | 12.4 | 54.7 | -0.03 | 2.01 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-5-salad-chicken-strip-15g | piled | 14.3 | 12.4 | 12.6 |  | 27.1 | 24.3 | 54.1 | -0.02 | 2.03 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-103-steak-piece-14g | piled | 17.5 | -11.6 | -11.5 |  | 0.9 | 1.3 | 104.0 | -0.03 | 2.02 | 17 mL thin upright piece: shell over-subtraction (shell 0: +0.9 %) |
| id-26-chicken-leg-133g | piled | 126.7 | 10.7 | 10.8 |  | 16.0 | 8.7 | 66.5 | -0.02 | 2.0 | undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove) |
| id-6-salad-chicken-strip-18g | piled | 17.1 | -10.4 | -10.2 |  | 5.4 | 4.6 | 11.8 | -0.02 | 2.01 | 17 mL thin strip: shell over-subtraction (shell 0: +5 %) |

#### nv3d_d

| key | class | GT mL | default % | a | b | c0 | d26 (hull) | GT top-map % | plane off mm | sigma_hat mm | drift RMS mm | cause |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| id-91-chicken-wing-33g | irregular | 31.4 | -98.4 | -95.9 | 10.9 | -100.0 | 19.2 | 44.2 | -0.64 | 4.56 | 17.5 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 4.56 mm so the margin is large and carve survivors shift/erode; GT poses recover it to +11 % |
| id-97-french-fry-6g | piled | 7.5 | -81.7 | -54.5 | -19.8 | -87.9 | 0.7 | 143.5 | 10.98 | 11.07 | 16.9 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 11.07 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -20 % |
| id-72-chicken-leg-32g | piled | 30.5 | -80.8 | -77.3 | 0.6 | -83.6 | 6.0 | 44.3 | -1.17 | 9.64 | 17.6 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 9.64 mm so the margin is large and carve survivors shift/erode; GT poses recover it to +1 % |
| id-98-lobster-75g | piled | 93.8 | 80.2 | 28.7 | 60.5 | 79.8 | 46.2 | 111.5 | 9.09 | 6.88 | 11.4 | hidden volume (VH_ideal +46 %, GT poses still +60 %) plus drift |
| id-25-chicken-breast-128g | flat | 121.9 | -77.3 | -76.0 | -3.8 | -77.8 | 0.3 | 95.9 | 0.78 | 4.5 | 15.6 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 4.5 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -4 % |
| id-36-costco-salad-sushi-roll-1-30g | round | 27.3 | -70.3 | -84.2 | -4.1 | -68.0 | 6.8 | 16.8 | 5.21 | 7.77 | 17.7 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 7.77 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -4 % |
| id-4-salad-chicken-strip-12g | piled | 11.4 | -67.6 | -56.4 | -7.4 | -76.3 | 11.2 | 22.5 | -1.0 | 8.11 | 16.2 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 8.11 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -7 % |
| id-64-shrimp-salad-roll-131g | flat | 163.8 | -64.3 | -63.1 | -4.8 | -65.6 | 0.4 | 47.8 | -0.45 | 5.02 | 14.0 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 5.02 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -5 % |
| id-23-captain-crunch-granola-bar-27g | flat | 60.0 | -62.6 | -59.9 | -5.7 | -59.4 | 1.1 | 19.8 | -0.01 | 3.27 | 19.8 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 3.27 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -6 % |
| id-99-corn-60g | piled | 80.0 | -61.4 | -49.8 | -3.4 | -64.0 | 3.6 | 9.9 | -3.2 | 5.39 | 13.9 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 5.39 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -3 % |
| id-21-chicken-wing-27g | irregular | 25.7 | -61.2 | -58.8 | 0.4 | -69.6 | 8.0 | 37.7 | 0.34 | 6.32 | 17.0 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 6.32 mm so the margin is large and carve survivors shift/erode; GT poses recover it to +0 % |
| id-103-steak-piece-14g | piled | 17.5 | -58.8 | -34.4 | -10.1 | -65.4 | 1.3 | 104.0 | -9.49 | 7.49 | 17.9 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 7.49 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -10 % |
| id-94-chicken-wing-27g | irregular | 25.7 | -56.0 | -44.0 | -1.7 | -59.1 | 7.1 | 34.2 | -1.21 | 8.69 | 19.1 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 8.69 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -2 % |
| id-15-salad-beef-strip-9g | piled | 11.3 | -53.8 | -42.5 | -0.6 | -56.6 | 11.4 | 51.7 | -0.82 | 5.78 | 19.1 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 5.78 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -1 % |
| id-46-costco-salad-sushi-roll-3-29g | irregular | 26.4 | -53.2 | -34.2 | -4.5 | -52.5 | 6.1 | 18.1 | 0.76 | 12.16 | 20.8 | pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to 12.16 mm so the margin is large and carve survivors shift/erode; GT poses recover it to -4 % |

# Mask oracle (part 4)

B = SAM 3 masks (full pipeline masks -> lift -> auto carve). Existing run used: `results/metafood3d/e2e/runs/integrated_v1/auto/raw/B/orbit` (VLM names -> SAM 3, jobs 32753527/32755171). It predates the shell correction, but the shell is a pure function of the carved volume and margin, so I applied it offline; check: the same offline shell on integrated A reproduces the CURRENT default for all 125 keys with max rel diff 0.0 (so carving/lift of that tree = current code; B-side code changes after that tree, if any, are not covered). Failures (no usable item: 2 of 125) are excluded from the paired rows and counted as APE 100 % in the last column. "VLM name == oracle" is the naming-independent subset (VLM name matches the category by the synonym-aware score of integrated per_object.csv). Per-scan: `bmask_rows.csv`.

## Mask oracle: A (GT masks) vs B (SAM 3 masks), MF3D orbit, 125 watertight non-bowl keys

Check: integrated A auto + offline shell vs the current default (gate_validation OFF) over 125 keys: max rel diff 0.00e+00, median 0.00e+00.

| subset | n scans | B failures (no usable item) | A median APE / signed % (n usable) | B median APE / signed % | d median APE (B - A) [95% CI] | failures counted as APE 100 %: A -> B |
|---|---|---|---|---|---|---|
| all 125 | 125 | 2 | 4.19 / +0.69 | 4.94 / +0.25 | +0.75 [+0.09, +2.53] | 4.07 -> 5.33, d +1.25 [+0.17, +2.94] |
| held-out 63 | 63 | 0 | 4.86 / +0.96 | 5.58 / +0.63 | +0.72 [-0.68, +2.25] | 4.86 -> 5.58, d +0.72 [-0.68, +2.25] |
| VLM name == oracle (naming-independent) | 70 | 0 | 4.04 / +0.95 | 4.28 / +0.78 | +0.24 [-0.10, +1.64] | 4.04 -> 4.28, d +0.24 [-0.10, +1.64] |
| held-out and name ok | 35 | 0 | 2.99 / +0.80 | 3.90 / +0.75 | +0.90 [-1.37, +1.54] | 2.99 -> 3.90, d +0.90 [-1.37, +1.54] |
| mask IoU >= 0.9 | 95 | 0 | 4.36 / +1.09 | 4.45 / +1.09 | +0.09 [-0.13, +0.21] | 4.36 -> 4.45, d +0.09 [-0.13, +0.21] |
| mask IoU < 0.9 (usable) | 28 | 0 | 2.59 / -1.00 | 7.78 / -5.39 | +5.19 [+1.17, +9.43] | 2.59 -> 7.78, d +5.19 [+1.17, +9.43] |

Mask IoU (pooled, SAM 3 foreground vs GT): median 0.958, p10 0.530, n<0.9: 28 of 123.


### B with ORACLE category names, current code (ladder Boracle), held-out 63

| subset | n scans | B failures | A median APE / signed % | B median APE / signed % | d median APE (B - A) [95% CI] | failures as 100 %: A -> B |
|---|---|---|---|---|---|---|
| held-out 63, oracle names | 63 | 0 | 4.86 / +0.96 | 5.79 / +0.25 | +0.93 [-0.46, +2.53] | 4.86 -> 5.79, d +0.93 [-0.46, +2.53] |
| held-out, mask IoU >= 0.9 | 47 | 0 | 5.79 / +2.52 | 5.79 / +2.51 | +0.00 [-0.28, +0.24] | 5.79 -> 5.79, d +0.00 [-0.28, +0.24] |
| held-out, mask IoU < 0.9 | 16 | 0 | 2.28 / -0.20 | 5.39 / -3.89 | +3.11 [-4.84, +18.52] | 2.28 -> 5.39, d +3.11 [-4.84, +18.52] |

Mask IoU: median 0.957, p10 0.558; scans with B volume more than 10 % off A: 6
