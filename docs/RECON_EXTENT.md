# RECON_EXTENT: can the extent step be repaired, and what does SDF fusion add? (track PAR/recon)

## 0. Declared before any number of this track is computed (planner, 2026-12-06 13:20 CST by the clock read before writing)

**0.1 The owner's sentence** (2026-12-06, in the session of track PAR, verbatim): "also keep looking into extent matching and sdf fusion for reconstruction". Reading: the two steps of the midterm's SAM 3D method that `docs/S3D_EASY.md` (track MAIN/s3deasy) scored on the EASY-single DEV set: the extent matching that gives a SAM 3D mesh its metric scale (arm S_ext; with the true shape, O_ext) and the SDF fusion of the extent-matched meshes of several views (arm S_fuse). MAIN's track s3dfit (`docs/S3D_FIT.md`) studies optimisation fits and the composition of scan and shape; it keeps the extent step as its reference E0 and has no fusion arm. This track takes the closed-form scale step and the fusion, and builds on MAIN's rows.

**0.2 What the planner had seen when writing this** (MAIN's committed files, branch `worktree-state-of-work-and-fixes` at commit 505ec6de; DEV scenes only): the result tables of `docs/S3D_EASY.md` section 3.3 and 3.6; `results/s3dfit/ceil/doc_extent.csv` (10 lines: the median ratios of the extent step by capture, mask source, rung and sensor); the lines of `results/s3dfit/ceil/q2_tables.csv` for ground-truth masks, rung B, all items; the header of `extent_rows.csv` and the first lines of `extent_corr.csv`. From them: (a) the true shape through the extent step is 12.8 % (iphone_v2) and 19.8 % (lidar_v3b) low at the standard capture, rung B; (b) the short quantity is the height ratio (medians 0.94 and 0.88), the two horizontal ratios are about 0.97; with true poses and clean depth (rung NP) the height ratio is still 0.95; the complete-coverage capture T6 is not better; (c) SAM 3D's shape under an oracle placement scores 2.5 to 7 % (plane closing 7.7); (d) on the four real item-scans of the midterm, S_ext and S_fuse show no common sign (S_fuse 4.1 % mean absolute error). No per-item row had been read.

**0.3 Questions.**
* QA (mechanism). Where does the height deficit come from, as far as MAIN's rows can tell: is hM - hP constant in mm or proportional to the height, and how does it change with sensor, rung, capture, mask source, item size, convexity, coverage? The same for the two horizontal extents.
* QB (the scale step with the true shape). How accurate can a closed-form scale from the scan's extents be when the shape is the true one: the midterm's formula, variants that use other extents, and each of them after a calibration fitted without the scored category?
* QC (the scale step with SAM 3D's shapes). What do S_ext and S_fuse become when the scan-side extents are repaired?
* QD (fusion). What does the SDF fusion add to the median over the views, before and after the scale is repaired?

**0.4 Data.** MAIN's committed DEV files at commit 505ec6de, read-only (exported by `git show`): `results/s3dfit/ceil/extent_rows.csv` (per capture, sensor, mask source, rung and scene: the extents hP, LP, WP of the item's points, the extents hM, LM, WM of the true shape, their ratios, coverage and gap measures), `results/s3deasy/item_rows.csv` (per scene, sensor, mask source, rung and arm: the volume of every arm of `docs/S3D_EASY.md`, the true volume, the baseline volumes) and, for reference lines only, `results/s3dfit/ceil/item_rows.csv` (the oracle cells). 46 DEV scenes of EASY-single in 21 categories. Stage 1 runs nothing on the cluster and fits no shape. Not read and not run by this track, in any stage: a TEST scene of EASY-single, `results/s3deasy/test_*`, `results/voldial/test/`, scenes s996000 to s997999, the train development set, bowls.

**0.5 Scale estimators** (stage 1; all closed-form; "P" = the scan's item points, "M" = the shape).
* E0: s = sqrt((hP / hM)(LP / LM)), the midterm's (the reference; with the true shape it must reproduce O_ext of MAIN's rows: a gate).
* EL: s = LP / LM. ELW: s = sqrt((LP / LM)(WP / WM)). E3: s = ((hP / hM)(LP / LM)(WP / WM))^(1/3), i.e. the volume scaled by the ratio of the two bounding boxes.
* Eh: E0 with the height repaired: hP' = (hP - a) / b, where hP = a + b hM is a robust line (Theil-Sen) fitted per sensor on the training categories; Eh_c: the same with b fixed at 1 (a constant offset in mm); Eh_r: with a fixed at 0 (a ratio).
* For each of the above, a calibrated version "cal": the volume divided by the median of (estimated / true) volume over the training categories, per sensor.
Everything fitted (a, b, the calibration constants) is fitted by leave-one-category-out: the scored category takes no part. Constants are per sensor and never pooled over rungs or captures.

**0.6 What is scored, and how.** Context of the main table: ground-truth masks, rung B, capture T0, all 46 items; the chain's masks, rung NP, capture T6 and the population of 20 mL and above as further tables. Metrics as `docs/S3D_EASY.md` 0.5: median absolute percentage error per sensor, score = the worse sensor's, signed medians, p90, category-clustered 95 % percentile intervals (10 000 resamples, seed 20261206), paired differences to plane closing and to the owner's blend.
* QB: volume = true volume x s^3 for every estimator of 0.5 (the true shape through the scale step).
* QC, by arithmetic and exact for S_ext: a scan-side repair is the same for every view of an item, so S_ext_new = S_ext x (s_new / s_E0)^3 with both scales computed from the scan-side quantities of the item (the mesh side cancels). It applies to Eh, Eh_c, Eh_r and to every "cal" version of E0. S_fuse_new = S_fuse x the same factor is an approximation (the fusion grid is not rescaled); it is labelled so until stage 2 recomputes it. Estimators that change the mesh side (EL, ELW, E3) need the extents of every SAM 3D mesh: scored for SAM shapes only if MAIN's committed rows carry them, otherwise left to stage 2 and said so.
* The blends of S_ext_new and S_fuse_new with plane closing at weight 0.75 on plane closing (MAIN's log-blend), next to the same blends of the unrepaired arms.
* QD: per item the ratio S_fuse / S_ext; the scores of both before and after the same repair; by convexity and by the number of meshes.
* Reference lines taken from MAIN's rows without change: plane closing, the owner's blend, the shipped gate, S_raw, S_ext, S_fuse, S_mid, S_hid, O_ext, and the oracle cells SAM|aligned, SAMbest|aligned, SAM8|aligned.

**0.7 Gates.** (1) E0 with the true shape reproduces MAIN's O_ext volume on every cell (relative difference below 1e-6). (2) The medians of r_h, r_L, r_W and s_ext per context reproduce `doc_extent.csv`. (3) The scores of the reference lines reproduce `docs/S3D_EASY.md` section 3.3 (the printed digits). (4) Every fitted constant of a scored item comes from the other categories (a test with a planted category effect).

**0.8 What stage 1 decides.** Nothing is selected for a test. Stage 2 (recomputing repaired extent estimators and fusion variants on the DEV scenes; cluster, CPU only; declared in a dated section before it starts) is opened if at least one of these holds on the main table: (i) a closed-form scale with the TRUE shape, with everything fitted by leave-one-category-out, scores 5.0 % or below; (ii) S_ext_new or S_fuse_new, alone or blended at 0.75, scores no more than 1.0 point above plane closing. Otherwise the closed-form scale step is written up as limited by the spread of the extents, with the numbers, and the placement question stays with MAIN's fits.

**0.9 The planner's expectation, before any number.** The height deficit is closer to a constant in mm than to a ratio, and larger under lidar_v3b. After the repair the true shape scores between 5 and 8 %, so condition (i) is not met or only just; S_ext_new lands between 8 and 12 %; the blends come out near plane closing; the fusion adds nothing that the arithmetic can show. I do not know whether the horizontal-only estimators are tighter than the midterm's formula.

**0.10 Limits known now.** All of it is in-sample development on 46 simulated items; a constant fitted on simulated renders of two sensor models says nothing certain about a real scan (the four real item-scans of the midterm show no common under-estimate); MAIN's rows hold one number per extent, so a short height cannot be split into "top too low" and "base too high" here; the arithmetic for S_fuse is an approximation.

## 1. Stage 1: arithmetic on MAIN's DEV rows (worker R1, written 2026-12-06 after section 0 was committed alone, 9a94695a)

### 1.1 What was run and the inputs

* **Nothing was run on the cluster, no shape was fitted, no run of MAIN's pipeline was repeated.** MAIN's committed rows in, tables out: local CPU, about two minutes for the full run.
* **Inputs**, exported with `git show` from commit 505ec6de7e247c18739272a5e4af80783d57dbc4 of branch `worktree-state-of-work-and-fixes` into scratch (not committed), sha256 (first 16 digits) and rows in `results/par_recon/r1/inputs.json`: `results/s3dfit/ceil/extent_rows.csv` de7eb7cb267d8a19, 460 rows; `results/s3deasy/item_rows.csv` f7dfde61c125e6d2, 5428 rows; `results/s3dfit/ceil/item_rows.csv` 6acae34c80acf510, 8648 rows; `results/s3dfit/ceil/doc_extent.csv` 59408aecf56f6eab, 10 rows; `results/s3dfit/ceil/q2_tables.csv` 41892530cafef3ca, 256 rows; `results/s3dfit/ceil/placement_rows.csv` e538271aa7605994, 4367 rows (used for QC2); `results/s3dfit/ceil/align_rows.csv` 916a922a53b473d2, 1101 rows (looked at, not used).
* **The printed table 3.3 of `docs/S3D_EASY.md`** is parsed from the planner's export (618 lines, sha256 891a7e262fa49db3), which equals lines 1 to 618 of that file at the pinned commit (checked by a diff that showed only the deletion of the later lines). The pinned file continues with a section on the second TEST event. By mistake that diff printed the first 24 lines of this section, among them two paired differences of TEST arms. They were not used for anything and the full copy was deleted; the track's definitions had been committed before.
* **Scorer conventions of MAIN**, read from `eval/voldial_stats.py` and `eval/voldial_r2a.py` at the pinned commit and re-implemented in `pipeline/eval/par_recon_extent.py` (nothing imported): category-cluster bootstrap with the draws `default_rng(20261206).integers(0, C, (B, C))`, B = 10000, C = the categories of the scored rows, the same draws for every configuration; the median of a replicate as the weighted order statistic that equals numpy's median of the resampled sample; log-blend with a 1 mL floor; score = the worse sensor's median.
* **Contexts and subsets.** A context is (capture, mask source, rung). The main table is capture T0, true masks, rung B, all 46 items. Further contexts: T0 true masks rung NP; T0 chain's masks rung B; T6 true masks rungs B and NP (T6 has no S arms and no MAIN reference rows). Subsets: all 46 items or the 37 items of 20 mL and above (18 categories); and without the six flagged scenes (read-out only, in `cells.csv`). Lengths are in mm. At rung NP (true poses, clean depth) the two sensors have the same rows: every NP row appears twice with the same numbers.
* **Constants.** Everything fitted is fitted by leave-one-category-out inside one context and one sensor: Theil-Sen line (median of the pairwise slopes, intercept the median of the residuals; pairs with equal x skipped) for Eh; for Eh_c the offset a = median(hP - hM), b = 1; for Eh_r a = 0 and b = median(hP / hM); the calibration "cal" divides the volume by the median over the training rows of (estimated / true) volume. The bootstrap intervals resample the leave-one-category-out predictions, which are made once (as MAIN's scorer does); they do not include the variance of the fitted constants.
* **Code and commits.** Module `pipeline/eval/par_recon_extent.py` and 16 tests `pipeline/tests/test_par_recon_extent.py` (e02fc156); results `results/par_recon/r1/` and the independent check `results/par_recon/scripts/r1_indep.py` (d2253437). Commands from the worktree root: `/home/nate/data/foodseg_par/kcal/run_py.sh mod par_recon_extent` (writes `results/par_recon/r1/`), `run_py.sh scripti results/par_recon/scripts/r1_indep.py` (writes `indep.txt`), `run_py.sh pytest pipeline/tests/test_par_recon_extent.py`.
* **What the files hold.** `items_long.csv` has one row per (context, sensor, scene, configuration) with the volume: it repeats volumes of MAIN's committed rows (true volumes, the S arms, the references), so a licence check is due before any push. `cells.csv` has every scored cell (808): per sensor median with interval, signed median, p90, score with interval, paired differences to plane closing, to the owner's blend and (S_fuse) to S_ext.

### 1.2 Gates (`results/par_recon/r1/gates.json`; all four passed, the run was not stopped)

* **(1)** E0 with the true shape reproduces MAIN's O_ext on all 276 T0 cells: largest relative difference 5.4e-10 (threshold 1e-6; the committed O_ext has about ten digits).
* **(2)** The medians of r_h, r_L, r_W and s_ext reproduce `doc_extent.csv` in all 10 contexts (40 comparisons): largest relative difference 2.2e-16. The other columns of that file (s_ext cubed, the three cube percentages, the coverage as a median, the azimuth gap as a median) are reproduced to 3e-15.
* **(3)** The reference lines reproduce table 3.3 of `docs/S3D_EASY.md`: 20 rows, 180 printed point values (medians, score, signed medians, p90, paired differences), 0 mismatching; the 200 printed interval values also match, 0 mismatching. Against the full-precision committed `q2_tables.csv`: 256 rows (gt masks at rungs B and NP, chain's masks at rung B, all four subsets, the oracle cells SAM|aligned, SAMbest|aligned, SAM8|aligned among them) match to 3.2e-14 in points and in intervals. So the bootstrap of this module is MAIN's.
* **(4)** No constant applied to a category depends on its own rows: 840 probes (10 context-sensor sets x 4 estimators Eh, Eh_c, Eh_r, E3 x categories; each category's rows replaced by garbage in two directions and everything refitted): 0 constants applied to the planted category changed. The planted effect reached other categories' constants in 838 of 840 probes; the two misses are the one-row category edamame in T6, true masks, rung B, v3b, for Eh_c and Eh_r (the planted row was an outlier whose changed value did not cross a median). The first version of this gate also demanded that every probe be seen; it failed on those two (0 leaks) and the requirement was restated to "seen at least once for each context, sensor and estimator", written into `gates.json` with the reason. A unit test shows that the probe does flag a fit that includes the scored category.
* **QC identity** (not a declared gate): the scan-side factor of S_ext_new equals the ratio of the true-shape cubes, s_new^3 / s_E0^3, to 8.9e-16.
* **Independent check** (`indep.txt`, standard library only, run isolated): 21097 comparisons in 9 checks, 0 mismatches. It recomputes from the item-level files every cell's medians, signed medians, p90, counts and scores; E0 against O_ext; the leave-one-category-out constants and volumes of E0, Eh_c and Eh (with calibration) from scratch; the S_ext_new / S_fuse_new volumes and the 0.75 blends for Eh_c and Eh; the QA lines and residual medians; the QD ratios; the QC2 medians. It does not recompute the bootstrap intervals (gate 3 does) or the Spearman correlations.

### 1.3 Tables (copied from `results/par_recon/r1/tables.md`; ip = iphone_v2, v3b = lidar_v3b; the score is the worse sensor's median absolute percentage error, in %)

#### QA1-h: the height: scan extent P against true-shape extent M, line P = a + b M (Theil-Sen, mm), the deficit, and three descriptions compared by leave-one-category-out

| context | n | median M (mm) | median M - P (mm) | median P / M | a (mm) [95 %] | b [95 %] | LOCO median abs residual / M, % (const / ratio / line) | lowest | const minus ratio (points) [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| T0 gt B ip | 46 | 39.6 | 2.50 | 0.938 | -2.59 [-3.70, -0.72] | 1.003 [0.956, 1.038] | 3.32 / 4.85 / 3.48 | const | -1.12 [-2.11, -0.23] |
| T0 gt B v3b | 46 | 39.3 | 5.35 | 0.882 | -3.34 [-5.90, -0.79] | 0.963 [0.873, 1.005] | 4.99 / 6.65 / 5.99 | const | -0.98 [-3.17, 0.47] |
| T0 gt NP ip | 46 | 38.9 | 1.43 | 0.953 | -0.58 [-1.70, -0.01] | 0.982 [0.949, 1.001] | 2.83 / 2.51 / 2.66 | ratio | -0.03 [-0.90, 0.85] |
| T0 gt NP v3b | 46 | 38.9 | 1.43 | 0.953 | -0.58 [-1.70, -0.01] | 0.982 [0.949, 1.001] | 2.83 / 2.51 / 2.66 | ratio | -0.03 [-0.90, 0.85] |
| T0 sam B ip | 46 | 39.7 | 2.34 | 0.940 | -2.39 [-3.59, -0.16] | 1.001 [0.941, 1.034] | 3.46 / 4.91 / 4.11 | const | 0.06 [-1.83, 1.00] |
| T0 sam B v3b | 46 | 39.3 | 5.09 | 0.885 | -3.22 [-5.44, -0.61] | 0.957 [0.874, 0.999] | 4.37 / 6.75 / 6.05 | const | -0.86 [-2.77, 0.46] |
| T6 gt B ip | 46 | 39.5 | 3.17 | 0.905 | -3.06 [-4.40, -1.22] | 0.998 [0.934, 1.030] | 3.15 / 5.47 / 3.55 | const | -0.61 [-4.03, 0.63] |
| T6 gt B v3b | 46 | 38.9 | 4.28 | 0.881 | -3.99 [-7.05, -1.63] | 0.990 [0.916, 1.057] | 6.58 / 8.40 / 6.49 | line | -1.90 [-4.79, -0.48] |
| T6 gt NP ip | 46 | 38.9 | 1.92 | 0.943 | -0.90 [-1.97, -0.10] | 0.977 [0.939, 0.995] | 3.20 / 3.05 / 2.79 | line | 0.21 [-0.92, 1.11] |
| T6 gt NP v3b | 46 | 38.9 | 1.92 | 0.943 | -0.90 [-1.97, -0.10] | 0.977 [0.939, 0.995] | 3.20 / 3.05 / 2.79 | line | 0.21 [-0.92, 1.11] |

#### QA1-L: the long extent: scan extent P against true-shape extent M, line P = a + b M (Theil-Sen, mm), the deficit, and three descriptions compared by leave-one-category-out

| context | n | median M (mm) | median M - P (mm) | median P / M | a (mm) [95 %] | b [95 %] | LOCO median abs residual / M, % (const / ratio / line) | lowest | const minus ratio (points) [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| T0 gt B ip | 46 | 88.5 | 2.61 | 0.971 | -0.88 [-3.11, 1.37] | 0.983 [0.958, 1.005] | 1.78 / 1.54 / 1.81 | ratio | 0.25 [-0.15, 0.76] |
| T0 gt B v3b | 46 | 88.6 | 3.13 | 0.968 | -0.49 [-3.71, 3.77] | 0.973 [0.939, 1.002] | 2.44 / 2.55 / 2.92 | const | 0.33 [-0.30, 0.73] |
| T0 gt NP ip | 46 | 88.5 | 2.78 | 0.973 | -0.40 [-3.62, 2.74] | 0.976 [0.946, 1.003] | 1.97 / 1.93 / 2.11 | ratio | 0.30 [-0.36, 0.77] |
| T0 gt NP v3b | 46 | 88.5 | 2.78 | 0.973 | -0.40 [-3.62, 2.74] | 0.976 [0.946, 1.003] | 1.97 / 1.93 / 2.11 | ratio | 0.30 [-0.36, 0.77] |
| T0 sam B ip | 46 | 88.5 | 3.08 | 0.971 | -0.51 [-3.28, 1.82] | 0.975 [0.952, 0.998] | 1.97 / 1.59 / 1.79 | ratio | 0.46 [-0.37, 0.78] |
| T0 sam B v3b | 46 | 88.5 | 3.62 | 0.964 | -0.06 [-3.79, 4.70] | 0.964 [0.931, 0.996] | 2.71 / 3.30 / 4.04 | const | 0.41 [-0.43, 0.95] |
| T6 gt B ip | 46 | 88.5 | 3.46 | 0.966 | -2.09 [-6.01, 2.78] | 0.987 [0.934, 1.022] | 2.69 / 2.65 / 3.09 | ratio | 0.33 [-0.55, 0.83] |
| T6 gt B v3b | 46 | 86.8 | 2.30 | 0.972 | 0.16 [-3.54, 5.03] | 0.971 [0.906, 1.011] | 3.43 / 2.91 / 2.82 | line | 0.11 [-0.40, 0.27] |
| T6 gt NP ip | 46 | 88.5 | 2.43 | 0.974 | -0.88 [-4.21, 3.03] | 0.982 [0.942, 1.014] | 1.79 / 1.72 / 1.93 | ratio | 0.18 [-0.31, 0.56] |
| T6 gt NP v3b | 46 | 88.5 | 2.43 | 0.974 | -0.88 [-4.21, 3.03] | 0.982 [0.942, 1.014] | 1.79 / 1.72 / 1.93 | ratio | 0.18 [-0.31, 0.56] |

#### QA1-W: the short extent: scan extent P against true-shape extent M, line P = a + b M (Theil-Sen, mm), the deficit, and three descriptions compared by leave-one-category-out

| context | n | median M (mm) | median M - P (mm) | median P / M | a (mm) [95 %] | b [95 %] | LOCO median abs residual / M, % (const / ratio / line) | lowest | const minus ratio (points) [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| T0 gt B ip | 46 | 60.3 | 1.55 | 0.969 | -1.00 [-2.30, 0.96] | 0.991 [0.950, 1.015] | 2.00 / 1.67 / 1.69 | ratio | -0.23 [-0.91, 0.34] |
| T0 gt B v3b | 46 | 60.5 | 1.13 | 0.983 | 0.20 [-2.46, 2.56] | 0.979 [0.937, 1.023] | 3.09 / 2.63 / 2.68 | ratio | 0.15 [-0.39, 0.54] |
| T0 gt NP ip | 46 | 60.2 | 1.61 | 0.967 | -0.86 [-2.64, 1.03] | 0.982 [0.948, 1.019] | 1.69 / 1.69 / 1.93 | ratio | -0.48 [-0.95, 0.64] |
| T0 gt NP v3b | 46 | 60.2 | 1.61 | 0.967 | -0.86 [-2.64, 1.03] | 0.982 [0.948, 1.019] | 1.69 / 1.69 / 1.93 | ratio | -0.48 [-0.95, 0.64] |
| T0 sam B ip | 46 | 60.3 | 1.71 | 0.960 | -0.79 [-2.36, 1.21] | 0.980 [0.938, 1.011] | 1.89 / 2.26 / 1.79 | line | -0.56 [-1.26, 0.32] |
| T0 sam B v3b | 46 | 60.4 | 0.84 | 0.980 | 0.05 [-2.45, 2.81] | 0.979 [0.928, 1.024] | 2.99 / 3.01 / 3.70 | const | -0.22 [-0.77, 0.42] |
| T6 gt B ip | 46 | 60.1 | 1.96 | 0.963 | -1.08 [-3.89, 1.65] | 0.984 [0.937, 1.024] | 2.10 / 2.18 / 2.47 | const | -0.45 [-0.88, 0.64] |
| T6 gt B v3b | 46 | 60.3 | 1.06 | 0.980 | -1.02 [-4.38, 2.52] | 0.999 [0.933, 1.056] | 3.55 / 3.22 / 3.66 | ratio | -0.37 [-0.59, 0.34] |
| T6 gt NP ip | 46 | 60.1 | 1.16 | 0.973 | -0.53 [-1.58, 1.19] | 0.985 [0.948, 1.010] | 1.53 / 1.79 / 1.73 | const | -0.24 [-0.51, 0.64] |
| T6 gt NP v3b | 46 | 60.1 | 1.16 | 0.973 | -0.53 [-1.58, 1.19] | 0.985 [0.948, 1.010] | 1.53 / 1.79 / 1.73 | const | -0.24 [-0.51, 0.64] |

#### QA2: rank correlation (Spearman) of the height ratio P / M (and of the deficit M - P in mm) with item covariates, interval from the category bootstrap of the fixed ranks

Outcome: ratio P / M

| context | hM_mm | true_vol_ml | convexity | cover_2mm | n_P | az_gap_deg |
|---|---|---|---|---|---|---|
| T0 gt B ip | 0.38 [0.04, 0.64] | 0.29 [-0.08, 0.58] | 0.57 [0.32, 0.74] | 0.10 [-0.28, 0.47] | 0.11 [-0.28, 0.43] | 0.27 [0.01, 0.50] |
| T0 gt B v3b | 0.35 [0.04, 0.62] | 0.48 [0.24, 0.71] | 0.50 [0.24, 0.72] | 0.30 [0.02, 0.55] | 0.37 [0.09, 0.63] | 0.35 [0.09, 0.60] |
| T0 gt NP ip | 0.31 [0.02, 0.54] | 0.23 [-0.10, 0.51] | 0.58 [0.36, 0.75] | 0.02 [-0.28, 0.31] | 0.02 [-0.31, 0.36] | 0.28 [0.03, 0.50] |
| T0 gt NP v3b | 0.31 [0.02, 0.54] | 0.23 [-0.10, 0.51] | 0.58 [0.36, 0.75] | 0.02 [-0.28, 0.31] | 0.02 [-0.31, 0.36] | 0.28 [0.03, 0.50] |
| T0 sam B ip | 0.32 [-0.02, 0.59] | 0.25 [-0.11, 0.53] | 0.55 [0.31, 0.74] | -0.10 [-0.46, 0.31] | 0.06 [-0.30, 0.38] | 0.21 [-0.06, 0.44] |
| T0 sam B v3b | 0.33 [0.02, 0.60] | 0.46 [0.21, 0.69] | 0.49 [0.23, 0.71] | 0.22 [-0.09, 0.51] | 0.38 [0.11, 0.63] | 0.36 [0.10, 0.61] |
| T6 gt B ip | 0.56 [0.19, 0.80] | 0.58 [0.24, 0.80] | 0.59 [0.30, 0.79] | 0.18 [-0.12, 0.42] | 0.57 [0.24, 0.79] | 0.13 [-0.18, 0.37] |
| T6 gt B v3b | 0.55 [0.19, 0.79] | 0.53 [0.16, 0.77] | 0.56 [0.22, 0.79] | 0.28 [-0.04, 0.53] | 0.53 [0.18, 0.77] | 0.19 [-0.13, 0.46] |
| T6 gt NP ip | 0.38 [0.08, 0.62] | 0.34 [0.02, 0.62] | 0.64 [0.42, 0.80] | 0.38 [0.05, 0.63] | 0.29 [-0.05, 0.58] | 0.17 [-0.15, 0.46] |
| T6 gt NP v3b | 0.38 [0.08, 0.62] | 0.34 [0.02, 0.62] | 0.64 [0.42, 0.80] | 0.38 [0.05, 0.63] | 0.29 [-0.05, 0.58] | 0.17 [-0.15, 0.46] |

Outcome: deficit M - P (mm)

| context | hM_mm | true_vol_ml | convexity | cover_2mm | n_P | az_gap_deg |
|---|---|---|---|---|---|---|
| T0 gt B ip | -0.08 [-0.41, 0.30] | -0.08 [-0.41, 0.28] | -0.45 [-0.69, -0.13] | -0.15 [-0.50, 0.21] | 0.11 [-0.23, 0.43] | -0.18 [-0.45, 0.08] |
| T0 gt B v3b | 0.28 [0.02, 0.50] | -0.02 [-0.30, 0.24] | -0.18 [-0.49, 0.13] | -0.24 [-0.51, 0.02] | 0.02 [-0.29, 0.31] | -0.21 [-0.49, 0.06] |
| T0 gt NP ip | 0.29 [0.00, 0.56] | 0.22 [-0.13, 0.53] | -0.25 [-0.60, 0.08] | -0.21 [-0.49, 0.12] | 0.37 [0.02, 0.65] | -0.15 [-0.39, 0.10] |
| T0 gt NP v3b | 0.29 [0.00, 0.56] | 0.22 [-0.13, 0.53] | -0.25 [-0.60, 0.08] | -0.21 [-0.49, 0.12] | 0.37 [0.02, 0.65] | -0.15 [-0.39, 0.10] |
| T0 sam B ip | -0.04 [-0.39, 0.35] | -0.06 [-0.40, 0.30] | -0.45 [-0.71, -0.13] | 0.02 [-0.32, 0.34] | 0.16 [-0.18, 0.46] | -0.13 [-0.41, 0.15] |
| T0 sam B v3b | 0.32 [0.07, 0.53] | 0.03 [-0.26, 0.29] | -0.13 [-0.46, 0.18] | -0.16 [-0.46, 0.11] | 0.06 [-0.24, 0.33] | -0.17 [-0.45, 0.09] |
| T6 gt B ip | 0.00 [-0.32, 0.37] | -0.17 [-0.46, 0.15] | -0.36 [-0.59, -0.10] | 0.09 [-0.19, 0.38] | -0.13 [-0.41, 0.19] | -0.06 [-0.34, 0.25] |
| T6 gt B v3b | 0.06 [-0.25, 0.35] | -0.10 [-0.43, 0.25] | -0.26 [-0.57, 0.07] | 0.01 [-0.32, 0.35] | -0.09 [-0.41, 0.23] | -0.21 [-0.45, 0.06] |
| T6 gt NP ip | 0.37 [0.09, 0.62] | 0.27 [-0.07, 0.57] | -0.21 [-0.57, 0.15] | -0.01 [-0.37, 0.32] | 0.33 [-0.02, 0.62] | -0.02 [-0.31, 0.27] |
| T6 gt NP v3b | 0.37 [0.09, 0.62] | 0.27 [-0.07, 0.57] | -0.21 [-0.57, 0.15] | -0.01 [-0.37, 0.32] | 0.33 [-0.02, 0.62] | -0.02 [-0.31, 0.27] |

#### QA3: thirds of the 46 items (equal counts) by hM, convexity and coverage: median deficit (mm) and ratio, capture T0, true masks, rung B

| sensor | covariate | third | n | range of covariate | median M - P (mm) | median P / M |
|---|---|---|---|---|---|---|
| ip | hM_mm | low | 16 | 9.30 to 30.29 | 2.37 | 0.913 |
| ip | hM_mm | mid | 15 | 30.54 to 49.80 | 2.85 | 0.923 |
| ip | hM_mm | high | 15 | 51.80 to 84.77 | 0.72 | 0.988 |
| ip | convexity | low | 16 | 0.25 to 0.70 | 2.72 | 0.935 |
| ip | convexity | mid | 15 | 0.70 to 0.90 | 2.65 | 0.917 |
| ip | convexity | high | 15 | 0.91 to 0.99 | 0.64 | 0.990 |
| ip | cover_2mm | low | 16 | 0.20 to 0.50 | 2.54 | 0.938 |
| ip | cover_2mm | mid | 15 | 0.50 to 0.59 | 2.65 | 0.921 |
| ip | cover_2mm | high | 15 | 0.60 to 0.67 | 0.82 | 0.973 |
| v3b | hM_mm | low | 16 | 9.47 to 30.39 | 2.97 | 0.856 |
| v3b | hM_mm | mid | 15 | 31.95 to 49.81 | 6.93 | 0.822 |
| v3b | hM_mm | high | 15 | 51.89 to 84.95 | 5.15 | 0.925 |
| v3b | convexity | low | 16 | 0.25 to 0.70 | 5.93 | 0.821 |
| v3b | convexity | mid | 15 | 0.70 to 0.90 | 4.67 | 0.876 |
| v3b | convexity | high | 15 | 0.91 to 0.99 | 4.54 | 0.925 |
| v3b | cover_2mm | low | 16 | 0.11 to 0.40 | 6.31 | 0.821 |
| v3b | cover_2mm | mid | 15 | 0.40 to 0.47 | 4.54 | 0.882 |
| v3b | cover_2mm | high | 15 | 0.51 to 0.61 | 4.02 | 0.921 |

#### QA4: paired contrasts (per item; median of the paired difference with the category interval); side a minus side b

| contrast | sides | sensor | extent | n | median deficit mm a / b | paired difference of deficit, mm [95 %] | median ratio a / b | paired difference of ratio [95 %] |
|---|---|---|---|---|---|---|---|---|
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | ip | h | 46 | 1.43 / 2.50 | -0.50 [-0.99, -0.15] | 0.953 / 0.938 | 0.010 [0.004, 0.024] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | ip | L | 46 | 2.78 / 2.61 | 0.08 [-0.44, 0.37] | 0.973 / 0.971 | -0.001 [-0.005, 0.005] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | ip | W | 46 | 1.61 / 1.55 | -0.07 [-0.32, 0.29] | 0.967 / 0.969 | 0.000 [-0.006, 0.008] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | v3b | h | 46 | 1.43 / 5.35 | -3.37 [-4.37, -2.82] | 0.953 / 0.882 | 0.091 [0.056, 0.126] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | v3b | L | 46 | 2.78 / 3.13 | 0.05 [-0.90, 1.07] | 0.973 / 0.968 | 0.000 [-0.010, 0.009] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T0", "masks": "gt"}) | v3b | W | 46 | 1.61 / 1.13 | 0.58 [-0.18, 1.20] | 0.967 / 0.983 | -0.011 [-0.018, 0.004] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | ip | h | 46 | 1.92 / 3.17 | -1.32 [-1.55, -0.80] | 0.943 / 0.905 | 0.035 [0.018, 0.050] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | ip | L | 46 | 2.43 / 3.46 | -0.75 [-1.16, -0.18] | 0.974 / 0.966 | 0.008 [0.001, 0.013] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | ip | W | 46 | 1.16 / 1.96 | -0.59 [-0.94, -0.20] | 0.973 / 0.963 | 0.008 [0.005, 0.016] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | v3b | h | 46 | 1.92 / 4.28 | -3.01 [-3.51, -2.43] | 0.943 / 0.881 | 0.082 [0.049, 0.122] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | v3b | L | 46 | 2.43 / 2.30 | -0.32 [-1.23, 0.85] | 0.974 / 0.972 | 0.003 [-0.008, 0.019] |
| NP_vs_B | {"rung": "NP"} vs {"rung": "B"} ({"capture": "T6", "masks": "gt"}) | v3b | W | 46 | 1.16 / 1.06 | 0.30 [-0.89, 1.11] | 0.973 / 0.980 | -0.006 [-0.018, 0.019] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | ip | h | 46 | 3.17 / 2.50 | 1.09 [0.66, 1.61] | 0.905 / 0.938 | -0.026 [-0.050, -0.020] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | ip | L | 46 | 3.46 / 2.61 | 0.82 [0.07, 1.66] | 0.966 / 0.971 | -0.010 [-0.018, -0.001] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | ip | W | 46 | 1.96 / 1.55 | 0.25 [-0.01, 0.78] | 0.963 / 0.969 | -0.005 [-0.014, 0.001] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | v3b | h | 46 | 4.28 / 5.35 | 0.24 [-1.12, 0.51] | 0.881 / 0.882 | -0.004 [-0.018, 0.022] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | v3b | L | 46 | 2.30 / 3.13 | 0.56 [-0.80, 1.80] | 0.972 / 0.968 | -0.008 [-0.021, 0.006] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "B"}) | v3b | W | 46 | 1.06 / 1.13 | 0.24 [-0.45, 0.86] | 0.980 / 0.983 | -0.005 [-0.013, 0.007] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | ip | h | 46 | 1.92 / 1.43 | 0.45 [0.27, 0.59] | 0.943 / 0.953 | -0.011 [-0.016, -0.009] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | ip | L | 46 | 2.43 / 2.78 | 0.06 [-0.14, 0.25] | 0.974 / 0.973 | -0.001 [-0.003, 0.002] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | ip | W | 46 | 1.16 / 1.61 | -0.54 [-0.72, 0.14] | 0.973 / 0.967 | 0.007 [-0.002, 0.014] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | v3b | h | 46 | 1.92 / 1.43 | 0.45 [0.27, 0.59] | 0.943 / 0.953 | -0.011 [-0.016, -0.009] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | v3b | L | 46 | 2.43 / 2.78 | 0.06 [-0.14, 0.25] | 0.974 / 0.973 | -0.001 [-0.003, 0.002] |
| T6_vs_T0 | {"capture": "T6"} vs {"capture": "T0"} ({"masks": "gt", "rung": "NP"}) | v3b | W | 46 | 1.16 / 1.61 | -0.54 [-0.72, 0.14] | 0.973 / 0.967 | 0.007 [-0.002, 0.014] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | ip | h | 46 | 2.34 / 2.50 | -0.01 [-0.06, 0.03] | 0.940 / 0.938 | 0.000 [0.000, 0.001] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | ip | L | 46 | 3.08 / 2.61 | 0.41 [0.13, 0.63] | 0.971 / 0.971 | -0.004 [-0.006, -0.003] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | ip | W | 46 | 1.71 / 1.55 | 0.23 [0.03, 0.44] | 0.960 / 0.969 | -0.003 [-0.009, 0.000] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | v3b | h | 46 | 5.09 / 5.35 | -0.05 [-0.14, -0.01] | 0.885 / 0.882 | 0.001 [0.000, 0.004] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | v3b | L | 46 | 3.62 / 3.13 | 0.28 [-0.15, 0.46] | 0.964 / 0.968 | -0.002 [-0.004, 0.002] |
| sam_vs_gt_masks | {"masks": "sam"} vs {"masks": "gt"} ({"capture": "T0", "rung": "B"}) | v3b | W | 46 | 0.84 / 1.13 | 0.06 [-0.07, 0.22] | 0.980 / 0.983 | -0.001 [-0.004, 0.001] |

#### QB1: the true shape through each closed-form scale, volume = true volume x s^3, all LOCO (capture T0, true masks, rung B, all 46 items)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| ref blend|w0.75 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| ref S_ext | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| ref O_ext | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| E0 = sqrt(rh rL) (midterm) raw | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| E0 = sqrt(rh rL) (midterm) cal | 8.4 [6.0, 10.2] | 13.3 [7.0, 20.0] | 13.3 [8.5, 20.0] | -0.2 / 0.4 | 23.8 / 37.6 | 5.6 [-0.2, 13.3] | 6.3 [-1.3, 13.3] |
| EL = rL raw | 8.4 [6.0, 10.1] | 9.9 [6.9, 13.1] | 9.9 [7.3, 13.1] | -8.4 / -9.2 | 20.6 / 24.1 | 2.2 [-1.7, 5.8] | 2.9 [-4.1, 5.3] |
| EL = rL cal | 4.8 [2.7, 7.5] | 7.9 [4.4, 11.6] | 7.9 [4.5, 11.6] | 0.2 / 0.4 | 14.2 / 18.5 | 0.2 [-5.6, 5.7] | 0.9 [-8.0, 5.7] |
| ELW = sqrt(rL rW) raw | 9.7 [6.9, 13.2] | 9.3 [6.1, 14.6] | 9.7 [7.0, 14.6] | -9.7 / -9.0 | 24.8 / 25.2 | 2.0 [-1.1, 6.3] | 2.7 [-2.7, 6.2] |
| ELW = sqrt(rL rW) cal | 5.4 [4.1, 7.9] | 7.3 [5.9, 13.5] | 7.3 [5.9, 13.5] | 0.3 / 0.1 | 17.7 / 21.3 | -0.4 [-4.8, 5.7] | 0.3 [-7.2, 6.3] |
| E3 = (rh rL rW)^(1/3) raw | 11.8 [7.0, 15.3] | 17.9 [12.1, 23.7] | 17.9 [12.1, 23.7] | -11.8 / -17.9 | 30.0 / 39.7 | 10.2 [4.4, 15.6] | 10.9 [4.3, 15.4] |
| E3 = (rh rL rW)^(1/3) cal | 6.9 [4.5, 8.1] | 11.4 [8.5, 14.9] | 11.4 [8.5, 14.9] | 0.0 / 1.1 | 21.1 / 27.3 | 3.7 [-2.3, 8.6] | 4.4 [-4.5, 8.7] |
| Eh (Theil-Sen line) raw | 5.1 [3.8, 10.1] | 10.3 [5.5, 17.9] | 10.3 [5.5, 17.9] | -3.2 / -3.7 | 19.3 / 30.7 | 2.7 [-2.6, 8.9] | 3.4 [-3.3, 8.7] |
| Eh (Theil-Sen line) cal | 6.8 [4.0, 8.1] | 13.1 [5.9, 17.0] | 13.1 [6.6, 17.0] | -0.6 / 0.5 | 20.3 / 27.9 | 5.4 [-1.9, 9.9] | 6.1 [-2.5, 9.3] |
| Eh_c (constant offset) raw | 5.0 [3.6, 10.0] | 9.1 [5.6, 13.4] | 9.1 [5.6, 13.4] | -3.4 / -3.7 | 18.7 / 32.1 | 1.5 [-4.0, 6.6] | 2.2 [-5.3, 6.6] |
| Eh_c (constant offset) cal | 7.0 [3.8, 8.1] | 10.1 [6.3, 13.4] | 10.1 [6.8, 13.4] | -0.1 / 0.2 | 19.3 / 29.1 | 2.4 [-3.6, 7.2] | 3.1 [-5.8, 6.9] |
| Eh_r (ratio) raw | 5.8 [4.9, 8.7] | 11.6 [6.2, 17.3] | 11.6 [6.2, 17.3] | -4.0 / -3.2 | 26.7 / 39.5 | 4.0 [-2.5, 11.1] | 4.6 [-2.8, 11.0] |
| Eh_r (ratio) cal | 8.4 [6.0, 10.2] | 13.3 [7.0, 20.0] | 13.3 [8.5, 20.0] | -0.2 / 0.4 | 23.8 / 37.6 | 5.6 [-0.2, 13.3] | 6.3 [-1.3, 13.3] |

#### QB2: the same, the 37 items of 20 mL and above

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| ref blend|w0.75 | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | 0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| ref stock|stock | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| ref S_ext | 9.4 [4.3, 19.9] | 18.1 [8.0, 27.2] | 18.1 [8.2, 27.2] | -5.9 / -18.1 | 32.9 / 41.9 | 12.2 [-0.4, 22.7] | 12.3 [-0.3, 21.9] |
| ref O_ext | 11.9 [6.3, 15.5] | 19.0 [15.4, 25.1] | 19.0 [15.4, 25.1] | -11.9 / -19.0 | 23.5 / 39.6 | 13.1 [7.8, 19.6] | 13.1 [8.0, 19.1] |
| E0 = sqrt(rh rL) (midterm) raw | 11.9 [6.3, 15.5] | 19.0 [15.4, 25.1] | 19.0 [15.4, 25.1] | -11.9 / -19.0 | 23.5 / 39.6 | 13.1 [7.8, 19.6] | 13.1 [8.0, 19.1] |
| E0 = sqrt(rh rL) (midterm) cal | 7.4 [5.6, 9.7] | 12.2 [6.8, 16.7] | 12.2 [6.8, 16.7] | 1.1 / 1.5 | 12.8 / 24.8 | 6.3 [-1.9, 9.9] | 6.3 [-2.4, 10.2] |
| EL = rL raw | 8.4 [6.1, 9.8] | 9.8 [6.3, 12.1] | 9.8 [7.3, 12.1] | -8.4 / -8.6 | 15.8 / 20.3 | 4.0 [-0.5, 6.3] | 4.0 [-0.4, 5.4] |
| EL = rL cal | 4.6 [2.0, 7.7] | 7.7 [4.1, 12.4] | 7.7 [4.4, 12.4] | 0.2 / 1.4 | 13.1 / 19.8 | 1.8 [-4.3, 6.8] | 1.9 [-4.9, 6.7] |
| ELW = sqrt(rL rW) raw | 8.2 [5.8, 11.3] | 9.0 [4.7, 12.7] | 9.0 [6.8, 12.7] | -8.2 / -6.5 | 15.8 / 15.4 | 3.1 [-1.0, 6.0] | 3.1 [-0.7, 5.1] |
| ELW = sqrt(rL rW) cal | 5.1 [3.5, 7.2] | 6.6 [5.3, 11.6] | 6.6 [5.4, 11.6] | 2.4 / 3.0 | 12.4 / 20.1 | 0.7 [-4.2, 5.3] | 0.8 [-4.6, 5.8] |
| E3 = (rh rL rW)^(1/3) raw | 10.8 [6.6, 14.2] | 16.3 [11.1, 20.5] | 16.3 [11.1, 20.5] | -10.8 / -16.3 | 23.6 / 31.3 | 10.4 [4.0, 14.6] | 10.5 [4.9, 13.7] |
| E3 = (rh rL rW)^(1/3) cal | 6.3 [3.9, 7.7] | 10.4 [7.6, 13.6] | 10.4 [7.6, 13.6] | 1.1 / 2.7 | 13.5 / 19.6 | 4.5 [-2.4, 8.6] | 4.5 [-2.8, 8.3] |
| Eh (Theil-Sen line) raw | 4.5 [3.3, 6.5] | 8.7 [4.1, 11.7] | 8.7 [4.6, 11.7] | -2.5 / -3.7 | 13.9 / 24.3 | 2.8 [-3.7, 6.5] | 2.9 [-4.1, 5.9] |
| Eh (Theil-Sen line) cal | 6.0 [3.5, 7.6] | 9.2 [4.6, 14.4] | 9.2 [4.9, 14.4] | -0.2 / 0.8 | 12.5 / 21.0 | 3.3 [-3.4, 9.4] | 3.3 [-3.7, 8.7] |
| Eh_c (constant offset) raw | 4.6 [3.3, 6.6] | 7.3 [4.8, 13.1] | 7.3 [4.8, 13.1] | -2.6 / -2.8 | 13.8 / 24.1 | 1.4 [-3.6, 6.5] | 1.4 [-3.7, 6.6] |
| Eh_c (constant offset) cal | 5.1 [3.0, 7.2] | 9.9 [5.2, 13.4] | 9.9 [5.8, 13.4] | 1.0 / 0.9 | 11.9 / 23.1 | 4.0 [-3.1, 8.4] | 4.1 [-2.7, 7.7] |
| Eh_r (ratio) raw | 5.6 [4.3, 7.9] | 9.0 [5.3, 15.2] | 9.0 [5.3, 15.2] | -3.1 / -2.2 | 16.2 / 27.1 | 3.1 [-3.3, 9.2] | 3.2 [-3.5, 9.3] |
| Eh_r (ratio) cal | 7.4 [5.6, 9.7] | 12.2 [6.8, 16.7] | 12.2 [6.8, 16.7] | 1.1 / 1.5 | 12.8 / 24.8 | 6.3 [-1.9, 9.9] | 6.3 [-2.4, 10.2] |

#### QB3: the same without the six flagged scenes (read-out)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 8.1 [3.0, 13.7] | 6.4 [4.1, 9.7] | 8.1 [4.1, 13.7] | 0.5 / -0.7 | 29.3 / 27.1 | 0.0 [0.0, 0.0] | 1.2 [-3.3, 3.4] |
| ref blend|w0.75 | 7.0 [3.6, 16.1] | 6.3 [4.4, 10.4] | 7.0 [4.5, 16.1] | 2.6 / 1.6 | 34.0 / 32.1 | -1.2 [-3.4, 3.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 16.1 [10.2, 23.5] | 12.3 [10.3, 16.1] | 16.1 [10.5, 23.5] | 11.1 / 10.4 | 41.1 / 49.3 | 8.0 [2.0, 11.8] | 9.1 [3.6, 11.3] |
| ref S_ext | 13.9 [5.9, 26.8] | 22.3 [10.0, 34.6] | 22.3 [11.9, 34.6] | -12.6 / -22.3 | 40.6 / 53.5 | 14.1 [3.0, 27.6] | 15.3 [2.1, 27.2] |
| ref O_ext | 12.8 [8.1, 17.3] | 20.8 [17.4, 31.2] | 20.8 [17.4, 31.2] | -12.8 / -20.8 | 34.8 / 51.3 | 12.7 [7.7, 23.6] | 13.8 [6.2, 24.3] |
| E0 = sqrt(rh rL) (midterm) raw | 12.8 [8.1, 17.3] | 20.8 [17.4, 31.2] | 20.8 [17.4, 31.2] | -12.8 / -20.8 | 34.8 / 51.3 | 12.7 [7.7, 23.6] | 13.8 [6.2, 24.3] |
| E0 = sqrt(rh rL) (midterm) cal | 8.4 [6.8, 10.2] | 12.2 [6.9, 20.0] | 12.2 [6.9, 20.0] | -0.2 / -1.6 | 25.5 / 39.5 | 4.0 [-2.8, 12.1] | 5.2 [-3.8, 12.8] |
| EL = rL raw | 8.2 [5.4, 9.8] | 9.9 [7.0, 14.9] | 9.9 [7.2, 14.9] | -8.2 / -9.2 | 21.2 / 25.1 | 1.7 [-2.2, 6.0] | 2.9 [-4.8, 6.4] |
| EL = rL cal | 5.6 [3.0, 8.0] | 7.9 [4.4, 11.6] | 7.9 [5.2, 11.6] | 0.4 / 0.4 | 14.4 / 19.0 | -0.3 [-6.4, 5.8] | 0.9 [-8.9, 6.0] |
| ELW = sqrt(rL rW) raw | 9.7 [6.8, 13.1] | 9.3 [6.1, 14.6] | 9.7 [6.9, 14.6] | -9.7 / -9.0 | 24.8 / 24.9 | 1.5 [-2.1, 5.8] | 2.7 [-4.1, 6.1] |
| ELW = sqrt(rL rW) cal | 5.4 [4.4, 8.1] | 7.3 [5.7, 13.1] | 7.3 [5.7, 13.1] | 0.3 / 0.1 | 17.6 / 20.9 | -0.9 [-6.0, 5.6] | 0.3 [-8.4, 6.2] |
| E3 = (rh rL rW)^(1/3) raw | 11.8 [7.0, 15.2] | 17.9 [12.1, 21.8] | 17.9 [12.1, 21.8] | -11.8 / -17.9 | 31.5 / 43.7 | 9.7 [4.0, 15.0] | 10.9 [2.8, 15.3] |
| E3 = (rh rL rW)^(1/3) cal | 6.6 [4.5, 8.0] | 10.7 [7.6, 14.7] | 10.7 [7.6, 14.7] | 0.0 / 1.1 | 22.7 / 32.0 | 2.6 [-3.9, 7.8] | 3.7 [-6.2, 8.1] |
| Eh (Theil-Sen line) raw | 5.2 [3.9, 10.2] | 9.5 [5.0, 17.9] | 9.5 [5.3, 17.9] | -3.2 / -3.9 | 22.2 / 31.8 | 1.4 [-4.0, 8.6] | 2.6 [-5.1, 8.6] |
| Eh (Theil-Sen line) cal | 7.2 [4.1, 8.6] | 10.4 [5.2, 17.7] | 10.4 [6.0, 17.7] | -0.6 / 0.1 | 20.4 / 28.9 | 2.2 [-3.6, 9.1] | 3.4 [-5.0, 9.2] |
| Eh_c (constant offset) raw | 5.1 [3.6, 10.4] | 8.6 [5.5, 13.1] | 8.6 [5.5, 13.1] | -3.4 / -4.5 | 22.3 / 33.5 | 0.5 [-4.6, 5.8] | 1.6 [-6.7, 6.2] |
| Eh_c (constant offset) cal | 7.1 [4.8, 8.7] | 8.9 [5.2, 12.5] | 8.9 [5.9, 12.5] | -0.1 / -0.4 | 19.9 / 30.3 | 0.8 [-5.0, 5.8] | 2.0 [-7.4, 5.5] |
| Eh_r (ratio) raw | 5.7 [4.7, 9.2] | 9.6 [5.3, 17.3] | 9.6 [5.4, 17.3] | -4.0 / -4.3 | 28.4 / 41.4 | 1.5 [-4.9, 10.7] | 2.6 [-5.9, 10.9] |
| Eh_r (ratio) cal | 8.4 [6.8, 10.2] | 12.2 [6.9, 20.0] | 12.2 [6.9, 20.0] | -0.2 / -1.6 | 25.5 / 39.5 | 4.0 [-2.8, 12.1] | 5.2 [-3.8, 12.8] |

#### QB4: context T0 gt NP, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 0.4 / 0.4 | 24.5 / 24.5 | 0.0 [0.0, 0.0] | 0.9 [-1.3, 2.6] |
| ref blend|w0.75 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 2.7 / 2.7 | 27.8 / 27.8 | -0.9 [-2.6, 1.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.2 / 9.2 | 35.3 / 35.3 | 3.8 [0.0, 8.6] | 4.7 [1.8, 7.9] |
| ref S_ext | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | -8.8 / -8.8 | 35.1 / 35.1 | 5.2 [-0.4, 16.4] | 6.1 [0.4, 17.4] |
| ref O_ext | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | -10.0 / -10.0 | 18.9 / 18.9 | 4.3 [1.3, 8.0] | 5.2 [1.4, 8.9] |
| E0 = sqrt(rh rL) (midterm) raw | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | -10.0 / -10.0 | 18.9 / 18.9 | 4.3 [1.3, 8.0] | 5.2 [1.4, 8.9] |
| E0 = sqrt(rh rL) (midterm) cal | 5.3 [3.4, 7.8] | 5.3 [3.4, 7.8] | 5.3 [3.4, 7.8] | -0.5 / -0.5 | 11.6 / 11.6 | -0.4 [-3.9, 2.7] | 0.5 [-4.1, 3.2] |
| EL = rL raw | 8.3 [6.1, 11.0] | 8.3 [6.1, 11.0] | 8.3 [6.1, 11.0] | -7.8 / -7.8 | 21.2 / 21.2 | 2.7 [-1.1, 5.9] | 3.6 [-0.9, 6.0] |
| EL = rL cal | 6.0 [2.6, 8.0] | 6.0 [2.6, 8.0] | 6.0 [2.6, 8.0] | 0.1 / 0.1 | 15.1 / 15.1 | 0.3 [-4.4, 3.3] | 1.2 [-3.8, 3.4] |
| ELW = sqrt(rL rW) raw | 10.1 [6.2, 13.8] | 10.1 [6.2, 13.8] | 10.1 [6.2, 13.8] | -10.1 / -10.1 | 20.6 / 20.6 | 4.4 [0.6, 8.5] | 5.3 [1.3, 9.1] |
| ELW = sqrt(rL rW) cal | 5.9 [4.6, 7.8] | 5.9 [4.6, 7.8] | 5.9 [4.6, 7.8] | 0.1 / 0.1 | 14.0 / 14.0 | 0.3 [-3.3, 3.0] | 1.2 [-4.0, 3.5] |
| E3 = (rh rL rW)^(1/3) raw | 10.6 [7.3, 15.3] | 10.6 [7.3, 15.3] | 10.6 [7.3, 15.3] | -10.6 / -10.6 | 22.6 / 22.6 | 4.9 [1.7, 8.6] | 5.8 [2.5, 9.6] |
| E3 = (rh rL rW)^(1/3) cal | 6.3 [4.3, 8.3] | 6.3 [4.3, 8.3] | 6.3 [4.3, 8.3] | 0.2 / 0.2 | 14.0 / 14.0 | 0.7 [-3.2, 3.7] | 1.6 [-3.6, 4.2] |
| Eh (Theil-Sen line) raw | 5.5 [3.0, 9.1] | 5.5 [3.0, 9.1] | 5.5 [3.0, 9.1] | -4.4 / -4.4 | 15.2 / 15.2 | -0.1 [-3.4, 2.9] | 0.8 [-3.6, 3.3] |
| Eh (Theil-Sen line) cal | 5.5 [4.0, 7.8] | 5.5 [4.0, 7.8] | 5.5 [4.0, 7.8] | 0.4 / 0.4 | 13.0 / 13.0 | -0.1 [-3.6, 3.2] | 0.8 [-4.0, 3.4] |
| Eh_c (constant offset) raw | 6.1 [3.8, 8.1] | 6.1 [3.8, 8.1] | 6.1 [3.8, 8.1] | -3.7 / -3.7 | 16.2 / 16.2 | 0.4 [-3.0, 3.3] | 1.4 [-3.1, 3.5] |
| Eh_c (constant offset) cal | 4.7 [3.4, 9.7] | 4.7 [3.4, 9.7] | 4.7 [3.4, 9.7] | 0.2 / 0.2 | 16.2 / 16.2 | -0.9 [-3.9, 4.4] | 0.0 [-3.6, 4.9] |
| Eh_r (ratio) raw | 5.1 [3.9, 8.4] | 5.1 [3.9, 8.4] | 5.1 [3.9, 8.4] | -4.1 / -4.1 | 13.7 / 13.7 | -0.6 [-3.5, 2.5] | 0.4 [-4.2, 3.1] |
| Eh_r (ratio) cal | 5.3 [3.4, 7.8] | 5.3 [3.4, 7.8] | 5.3 [3.4, 7.8] | -0.5 / -0.5 | 11.6 / 11.6 | -0.4 [-3.9, 2.7] | 0.5 [-4.1, 3.2] |

#### QB4: context T0 sam B, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | 33.1 / 30.4 | 0.0 [0.0, 0.0] | -0.2 [-3.7, 2.5] |
| ref blend|w0.75 | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | 35.0 / 34.3 | 0.2 [-2.5, 3.7] | 0.0 [0.0, 0.0] |
| ref stock|stock | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | 18.2 [11.2, 23.9] | 12.5 / 10.4 | 44.2 / 48.1 | 10.3 [3.2, 14.3] | 10.1 [4.1, 12.8] |
| ref S_ext | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 33.6 / 53.0 | 12.0 [2.1, 23.6] | 11.9 [2.5, 23.1] |
| ref O_ext | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 32.3 / 50.0 | 12.5 [6.4, 23.3] | 12.3 [5.7, 23.3] |
| E0 = sqrt(rh rL) (midterm) raw | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 32.3 / 50.0 | 12.5 [6.4, 23.3] | 12.3 [5.7, 23.3] |
| E0 = sqrt(rh rL) (midterm) cal | 9.4 [5.7, 12.1] | 14.2 [8.7, 19.8] | 14.2 [9.3, 19.8] | 0.0 / 0.8 | 21.6 / 37.4 | 6.3 [-0.4, 12.6] | 6.1 [-1.4, 12.7] |
| EL = rL raw | 8.5 [6.9, 11.7] | 11.1 [7.1, 14.2] | 11.1 [7.4, 14.2] | -8.5 / -10.5 | 21.8 / 25.9 | 3.2 [-1.7, 7.4] | 3.1 [-3.6, 6.4] |
| EL = rL cal | 4.9 [3.0, 9.1] | 10.3 [4.9, 15.2] | 10.3 [4.9, 15.2] | -0.7 / 0.3 | 14.8 / 22.6 | 2.4 [-6.0, 8.3] | 2.2 [-8.2, 8.3] |
| ELW = sqrt(rL rW) raw | 11.5 [7.5, 15.3] | 10.8 [6.5, 16.1] | 11.5 [7.8, 16.1] | -11.5 / -9.7 | 29.6 / 26.8 | 3.6 [-1.3, 7.8] | 3.4 [-2.0, 7.4] |
| ELW = sqrt(rL rW) cal | 7.5 [5.8, 9.1] | 9.5 [7.1, 14.2] | 9.5 [7.2, 14.2] | 1.3 / -0.6 | 21.3 / 22.7 | 1.6 [-3.5, 6.2] | 1.4 [-5.8, 6.9] |
| E3 = (rh rL rW)^(1/3) raw | 13.4 [9.3, 17.7] | 18.2 [13.1, 25.1] | 18.2 [13.1, 25.1] | -13.4 / -18.2 | 31.0 / 40.8 | 10.3 [3.8, 17.0] | 10.1 [3.5, 16.4] |
| E3 = (rh rL rW)^(1/3) cal | 9.0 [4.8, 10.7] | 12.6 [8.3, 15.7] | 12.6 [8.3, 15.7] | 0.7 / 0.7 | 20.5 / 28.1 | 4.7 [-2.3, 9.1] | 4.5 [-4.0, 8.6] |
| Eh (Theil-Sen line) raw | 7.4 [4.7, 11.5] | 10.8 [6.1, 15.9] | 10.8 [6.5, 15.9] | -4.5 / -2.4 | 23.7 / 32.7 | 2.9 [-2.8, 8.7] | 2.8 [-3.9, 8.1] |
| Eh (Theil-Sen line) cal | 7.3 [5.6, 10.7] | 12.8 [6.6, 16.6] | 12.8 [6.9, 16.6] | -0.7 / 0.3 | 20.9 / 29.9 | 4.9 [-2.2, 10.2] | 4.7 [-3.3, 9.5] |
| Eh_c (constant offset) raw | 7.3 [4.7, 11.2] | 8.4 [4.9, 13.1] | 8.4 [5.9, 13.1] | -4.6 / -4.1 | 23.6 / 32.1 | 0.5 [-4.3, 6.5] | 0.3 [-5.8, 6.2] |
| Eh_c (constant offset) cal | 7.2 [5.3, 10.4] | 9.4 [6.7, 13.8] | 9.4 [6.7, 13.8] | -0.8 / 0.2 | 20.8 / 31.5 | 1.5 [-4.5, 6.8] | 1.4 [-6.2, 6.3] |
| Eh_r (ratio) raw | 6.8 [5.6, 8.8] | 12.5 [5.7, 20.7] | 12.5 [5.8, 20.7] | -5.5 / -4.1 | 25.8 / 40.2 | 4.6 [-3.3, 11.7] | 4.4 [-4.0, 10.8] |
| Eh_r (ratio) cal | 9.4 [5.7, 12.1] | 14.2 [8.7, 19.8] | 14.2 [9.3, 19.8] | 0.0 / 0.8 | 21.6 / 37.4 | 6.3 [-0.4, 12.6] | 6.1 [-1.4, 12.7] |

#### QB4: context T6 gt B, all 46 items (no MAIN reference rows at capture T6: no paired differences)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| E0 = sqrt(rh rL) (midterm) raw | 19.0 [14.8, 24.7] | 23.5 [17.5, 37.9] | 23.5 [18.1, 37.9] | -19.0 / -20.9 | 37.5 / 50.5 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E0 = sqrt(rh rL) (midterm) cal | 10.3 [6.6, 15.1] | 17.8 [10.8, 23.6] | 17.8 [10.8, 23.6] | 0.6 / -1.2 | 26.2 / 43.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| EL = rL raw | 9.8 [7.1, 15.3] | 8.6 [4.6, 19.0] | 9.8 [7.2, 19.0] | -9.8 / -8.1 | 26.5 / 33.5 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| EL = rL cal | 8.4 [4.8, 12.5] | 9.2 [5.5, 14.7] | 9.2 [6.0, 14.7] | 0.0 / 0.2 | 21.5 / 28.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| ELW = sqrt(rL rW) raw | 11.0 [7.2, 19.1] | 9.7 [4.6, 19.3] | 11.0 [7.2, 19.3] | -11.0 / -8.4 | 30.3 / 35.4 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| ELW = sqrt(rL rW) cal | 7.7 [5.6, 11.7] | 11.7 [7.8, 14.7] | 11.7 [8.0, 14.8] | 0.0 / 1.2 | 23.5 / 30.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E3 = (rh rL rW)^(1/3) raw | 16.0 [11.2, 22.5] | 20.1 [12.2, 30.7] | 20.1 [13.2, 30.7] | -16.0 / -18.0 | 36.4 / 45.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E3 = (rh rL rW)^(1/3) cal | 8.5 [5.9, 11.7] | 15.9 [9.7, 20.8] | 15.9 [9.7, 20.8] | 0.1 / 1.3 | 24.6 / 35.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh (Theil-Sen line) raw | 8.1 [4.3, 11.6] | 9.3 [4.5, 15.4] | 9.3 [5.2, 15.4] | -6.5 / -2.0 | 25.2 / 36.8 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh (Theil-Sen line) cal | 7.7 [4.6, 10.9] | 9.4 [4.1, 16.5] | 9.4 [5.3, 16.5] | -0.1 / 0.0 | 21.4 / 35.4 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_c (constant offset) raw | 8.3 [4.2, 11.7] | 9.8 [3.8, 14.8] | 9.8 [5.1, 14.8] | -6.2 / -2.1 | 25.0 / 34.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_c (constant offset) cal | 7.2 [4.2, 10.8] | 9.3 [3.3, 15.2] | 9.3 [4.6, 15.2] | 0.0 / -0.2 | 21.4 / 33.3 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_r (ratio) raw | 8.5 [5.3, 17.0] | 13.4 [9.4, 26.6] | 13.4 [9.4, 26.6] | -6.0 / -4.9 | 30.2 / 42.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_r (ratio) cal | 10.3 [6.6, 15.1] | 17.8 [10.8, 23.6] | 17.8 [10.8, 23.6] | 0.6 / -1.2 | 26.2 / 43.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |

#### QB4: context T6 gt NP, all 46 items (no MAIN reference rows at capture T6: no paired differences)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| E0 = sqrt(rh rL) (midterm) raw | 12.0 [9.2, 16.1] | 12.0 [9.2, 16.1] | 12.0 [9.2, 16.1] | -12.0 / -12.0 | 22.6 / 22.6 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E0 = sqrt(rh rL) (midterm) cal | 5.7 [4.7, 7.6] | 5.7 [4.7, 7.6] | 5.7 [4.7, 7.6] | -0.3 / -0.3 | 13.1 / 13.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| EL = rL raw | 7.6 [5.2, 11.3] | 7.6 [5.2, 11.3] | 7.6 [5.2, 11.3] | -7.6 / -7.6 | 19.5 / 19.5 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| EL = rL cal | 5.4 [3.8, 8.3] | 5.4 [3.8, 8.3] | 5.4 [3.8, 8.3] | -0.5 / -0.5 | 14.9 / 14.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| ELW = sqrt(rL rW) raw | 7.8 [5.7, 12.1] | 7.8 [5.7, 12.1] | 7.8 [5.7, 12.1] | -7.6 / -7.6 | 17.6 / 17.6 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| ELW = sqrt(rL rW) cal | 5.0 [3.4, 7.1] | 5.0 [3.4, 7.1] | 5.0 [3.4, 7.1] | 0.1 / 0.1 | 15.5 / 15.5 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E3 = (rh rL rW)^(1/3) raw | 10.1 [7.5, 14.8] | 10.1 [7.5, 14.8] | 10.1 [7.5, 14.8] | -10.1 / -10.1 | 22.6 / 22.6 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| E3 = (rh rL rW)^(1/3) cal | 5.4 [4.4, 7.9] | 5.4 [4.4, 7.9] | 5.4 [4.4, 7.9] | -0.6 / -0.6 | 14.8 / 14.8 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh (Theil-Sen line) raw | 5.1 [2.8, 8.3] | 5.1 [2.8, 8.3] | 5.1 [2.8, 8.3] | -3.7 / -3.7 | 16.9 / 16.9 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh (Theil-Sen line) cal | 4.8 [3.5, 7.1] | 4.8 [3.5, 7.1] | 4.8 [3.5, 7.1] | 0.1 / 0.1 | 14.8 / 14.8 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_c (constant offset) raw | 5.6 [4.1, 10.7] | 5.6 [4.1, 10.7] | 5.6 [4.1, 10.7] | -3.9 / -3.9 | 18.2 / 18.2 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_c (constant offset) cal | 6.0 [3.1, 9.5] | 6.0 [3.1, 9.5] | 6.0 [3.1, 9.5] | 0.0 / 0.0 | 16.6 / 16.6 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_r (ratio) raw | 5.2 [3.8, 8.4] | 5.2 [3.8, 8.4] | 5.2 [3.8, 8.4] | -3.9 / -3.9 | 16.0 / 16.0 | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Eh_r (ratio) cal | 5.7 [4.7, 7.6] | 5.7 [4.7, 7.6] | 5.7 [4.7, 7.6] | -0.3 / -0.3 | 13.1 / 13.1 | n/a [n/a, n/a] | n/a [n/a, n/a] |

#### QC1-S_ext: S_ext under the scan-side repairs, alone and blended at 0.75 with plane closing (capture T0, true masks, rung B, all 46 items)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| ref blend|w0.75 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| ref S_raw | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 48.1 / 48.1 | 7.9 [1.1, 25.3] | 8.6 [-0.3, 25.2] |
| ref S_ext | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| ref S_fuse | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 14.4 [3.2, 26.7] | 15.1 [3.8, 26.5] |
| ref S_mid | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | 10.4 [8.6, 14.3] | 6.3 / 2.7 | 28.0 / 23.1 | 2.8 [-1.0, 7.5] | 3.5 [-2.3, 7.3] |
| ref S_hid | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | -0.5 [-4.4, 4.5] | 0.2 [-6.4, 4.6] |
| ref O_ext | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| ref SAM|aligned | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | 58.3 / 58.3 | -0.9 [-5.5, 4.3] | -0.2 [-8.3, 3.8] |
| ref SAMbest|aligned | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 0.1 / 0.1 | 58.6 / 58.6 | -4.9 [-8.8, -0.4] | -4.2 [-11.5, -1.0] |
| ref SAM8|aligned | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 1.2 / 1.2 | 61.3 / 61.3 | -5.2 [-9.5, -2.2] | -4.5 [-12.2, -3.0] |
| S_ext unrepaired | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| S_ext_new[E0 cal] | 13.2 [10.0, 17.2] | 19.3 [15.0, 25.1] | 19.3 [15.0, 25.1] | 3.5 / -0.7 | 34.5 / 40.4 | 11.6 [4.0, 17.8] | 12.3 [2.5, 17.9] |
| S_ext_new[Eh raw] | 8.1 [6.2, 13.9] | 14.8 [9.6, 21.7] | 14.8 [9.6, 21.7] | 1.8 / 1.4 | 26.3 / 36.9 | 7.2 [1.3, 14.0] | 7.9 [-0.3, 14.1] |
| S_ext_new[Eh cal] | 11.1 [8.4, 14.2] | 17.5 [11.6, 22.4] | 17.5 [11.6, 22.4] | 4.9 / 6.0 | 24.3 / 34.8 | 9.8 [1.9, 14.8] | 10.5 [1.4, 14.3] |
| S_ext_new[Eh_c raw] | 8.0 [6.3, 14.1] | 14.4 [10.1, 17.9] | 14.4 [10.1, 17.9] | 1.5 / 1.3 | 27.6 / 34.0 | 6.7 [1.2, 11.6] | 7.4 [-0.5, 11.2] |
| S_ext_new[Eh_c cal] | 11.3 [6.8, 13.1] | 16.7 [10.8, 18.5] | 16.7 [11.0, 18.5] | 4.7 / 5.7 | 25.9 / 31.3 | 9.0 [1.5, 13.4] | 9.7 [0.3, 12.8] |
| S_ext_new[Eh_r raw] | 12.1 [7.9, 19.5] | 16.1 [14.2, 24.5] | 16.1 [14.2, 24.5] | -0.6 / -3.8 | 36.5 / 42.2 | 8.4 [3.3, 17.2] | 9.1 [0.8, 17.6] |
| S_ext_new[Eh_r cal] | 13.2 [10.0, 17.2] | 19.3 [15.0, 25.1] | 19.3 [15.0, 25.1] | 3.5 / -0.7 | 34.5 / 40.4 | 11.6 [4.0, 17.8] | 12.3 [2.5, 17.9] |
| S_ext unrepaired / w0.75 | 9.1 [6.8, 12.3] | 9.9 [5.5, 14.6] | 9.9 [7.3, 14.6] | -4.0 / -5.4 | 23.7 / 26.3 | 2.2 [-1.3, 7.4] | 2.9 [-3.4, 7.4] |
| S_ext_new[E0 cal] / w0.75 | 7.7 [4.5, 13.5] | 8.0 [6.8, 10.7] | 8.0 [6.8, 13.6] | -0.7 / 0.2 | 26.6 / 31.0 | 0.3 [-1.8, 3.9] | 1.0 [-3.5, 3.7] |
| S_ext_new[Eh raw] / w0.75 | 9.0 [5.1, 12.4] | 7.2 [4.9, 12.4] | 9.0 [5.2, 12.6] | -1.8 / -0.1 | 23.6 / 26.5 | 1.4 [-1.4, 4.3] | 2.1 [-3.0, 4.6] |
| S_ext_new[Eh cal] / w0.75 | 9.1 [4.2, 11.8] | 7.8 [5.3, 12.0] | 9.1 [5.3, 12.4] | -1.0 / 1.1 | 23.6 / 25.9 | 1.4 [-1.7, 4.0] | 2.1 [-3.0, 4.2] |
| S_ext_new[Eh_c raw] / w0.75 | 9.0 [5.1, 12.4] | 7.9 [5.0, 11.9] | 9.0 [5.3, 12.6] | -1.8 / 0.0 | 23.9 / 23.7 | 1.4 [-1.5, 4.0] | 2.1 [-3.3, 4.1] |
| S_ext_new[Eh_c cal] / w0.75 | 8.8 [4.3, 11.6] | 8.9 [5.1, 11.1] | 8.9 [5.3, 11.7] | -1.0 / 1.0 | 24.0 / 24.4 | 1.2 [-1.8, 4.0] | 1.9 [-3.3, 4.0] |
| S_ext_new[Eh_r raw] / w0.75 | 8.2 [5.4, 12.7] | 7.9 [5.7, 11.4] | 8.2 [5.9, 12.9] | -1.7 / -0.8 | 25.6 / 30.3 | 0.5 [-2.1, 4.0] | 1.2 [-3.7, 4.3] |
| S_ext_new[Eh_r cal] / w0.75 | 7.7 [4.5, 13.5] | 8.0 [6.8, 10.7] | 8.0 [6.8, 13.6] | -0.7 / 0.2 | 26.6 / 31.0 | 0.3 [-1.8, 3.9] | 1.0 [-3.5, 3.7] |

#### QC1-S_fuse: S_fuse under the scan-side repairs, alone and blended at 0.75 with plane closing (capture T0, true masks, rung B, all 46 items); S_fuse_new is APPROXIMATE (the fusion grid is not rescaled)

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| ref blend|w0.75 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| ref S_raw | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 48.1 / 48.1 | 7.9 [1.1, 25.3] | 8.6 [-0.3, 25.2] |
| ref S_ext | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| ref S_fuse | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 14.4 [3.2, 26.7] | 15.1 [3.8, 26.5] |
| ref S_mid | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | 10.4 [8.6, 14.3] | 6.3 / 2.7 | 28.0 / 23.1 | 2.8 [-1.0, 7.5] | 3.5 [-2.3, 7.3] |
| ref S_hid | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | -0.5 [-4.4, 4.5] | 0.2 [-6.4, 4.6] |
| ref O_ext | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| ref SAM|aligned | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | 58.3 / 58.3 | -0.9 [-5.5, 4.3] | -0.2 [-8.3, 3.8] |
| ref SAMbest|aligned | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 0.1 / 0.1 | 58.6 / 58.6 | -4.9 [-8.8, -0.4] | -4.2 [-11.5, -1.0] |
| ref SAM8|aligned | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 1.2 / 1.2 | 61.3 / 61.3 | -5.2 [-9.5, -2.2] | -4.5 [-12.2, -3.0] |
| S_fuse unrepaired | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 14.4 [3.2, 26.7] | 15.1 [3.8, 26.5] |
| S_fuse_new[E0 cal] (approximate) | 19.2 [15.8, 25.2] | 19.9 [15.0, 27.1] | 19.9 [16.6, 27.1] | 1.3 / -2.8 | 44.0 / 48.1 | 12.2 [6.2, 19.9] | 12.9 [4.5, 20.3] |
| S_fuse_new[Eh raw] (approximate) | 15.2 [13.4, 20.7] | 17.1 [14.3, 21.4] | 17.1 [14.9, 23.4] | 0.4 / -2.5 | 38.7 / 45.2 | 9.5 [3.7, 15.6] | 10.1 [1.5, 15.3] |
| S_fuse_new[Eh cal] (approximate) | 17.5 [13.7, 20.8] | 17.8 [15.2, 23.3] | 17.8 [15.6, 23.8] | 3.6 / 2.0 | 43.7 / 46.7 | 10.1 [5.1, 16.2] | 10.8 [3.0, 16.2] |
| S_fuse_new[Eh_c raw] (approximate) | 15.2 [13.6, 20.7] | 16.1 [13.6, 22.0] | 16.1 [13.9, 23.7] | 0.2 / 0.2 | 37.4 / 44.6 | 8.4 [3.4, 16.5] | 9.1 [1.2, 16.2] |
| S_fuse_new[Eh_c cal] (approximate) | 17.4 [13.8, 21.2] | 18.7 [12.6, 23.8] | 18.7 [14.0, 25.1] | 3.8 / 3.6 | 41.7 / 47.6 | 11.1 [4.9, 18.7] | 11.8 [3.6, 18.2] |
| S_fuse_new[Eh_r raw] (approximate) | 16.4 [13.8, 20.7] | 19.3 [15.1, 24.6] | 19.3 [16.0, 24.7] | -2.4 / -5.6 | 46.1 / 46.8 | 11.6 [4.7, 18.4] | 12.3 [2.8, 18.4] |
| S_fuse_new[Eh_r cal] (approximate) | 19.2 [15.8, 25.2] | 19.9 [15.0, 27.1] | 19.9 [16.6, 27.1] | 1.3 / -2.8 | 44.0 / 48.1 | 12.2 [6.2, 19.9] | 12.9 [4.5, 20.3] |
| S_fuse unrepaired / w0.75 | 7.8 [4.9, 13.2] | 9.2 [5.6, 12.2] | 9.2 [5.8, 13.2] | -2.7 / -5.8 | 24.8 / 24.4 | 1.5 [-2.1, 5.6] | 2.2 [-3.7, 5.4] |
| S_fuse_new[E0 cal] (approximate) / w0.75 | 6.8 [4.0, 11.2] | 7.5 [6.3, 9.6] | 7.5 [6.8, 11.2] | 0.7 / 0.0 | 26.3 / 23.8 | -0.2 [-3.2, 3.3] | 0.5 [-5.1, 2.8] |
| S_fuse_new[Eh raw] (approximate) / w0.75 | 7.5 [4.0, 12.1] | 7.2 [5.5, 10.2] | 7.5 [6.0, 12.1] | -0.4 / 0.2 | 25.1 / 20.9 | -0.2 [-2.3, 3.1] | 0.5 [-3.5, 3.1] |
| S_fuse_new[Eh cal] (approximate) / w0.75 | 7.2 [3.3, 12.9] | 7.7 [5.7, 10.1] | 7.7 [6.1, 12.9] | 0.3 / 1.2 | 25.8 / 21.5 | 0.1 [-2.7, 3.2] | 0.8 [-4.0, 2.8] |
| S_fuse_new[Eh_c raw] (approximate) / w0.75 | 7.5 [4.1, 11.9] | 7.2 [5.4, 9.7] | 7.5 [5.7, 11.9] | -0.4 / 1.2 | 25.3 / 20.7 | -0.1 [-2.5, 3.0] | 0.6 [-3.8, 2.8] |
| S_fuse_new[Eh_c cal] (approximate) / w0.75 | 7.2 [3.4, 12.0] | 7.6 [5.5, 9.4] | 7.6 [5.5, 12.0] | 0.4 / 2.5 | 25.8 / 20.9 | 0.0 [-2.9, 3.1] | 0.7 [-4.3, 2.7] |
| S_fuse_new[Eh_r raw] (approximate) / w0.75 | 6.5 [3.8, 11.4] | 7.6 [6.2, 9.6] | 7.6 [6.2, 11.4] | -0.4 / -1.2 | 25.3 / 22.9 | 0.0 [-2.9, 3.3] | 0.7 [-5.0, 2.8] |
| S_fuse_new[Eh_r cal] (approximate) / w0.75 | 6.8 [4.0, 11.2] | 7.5 [6.3, 9.6] | 7.5 [6.8, 11.2] | 0.7 / 0.0 | 26.3 / 23.8 | -0.2 [-3.2, 3.3] | 0.5 [-5.1, 2.8] |

#### QC3: S_ext, context T0 gt NP, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 0.4 / 0.4 | 24.5 / 24.5 | 0.0 [0.0, 0.0] | 0.9 [-1.3, 2.6] |
| ref blend|w0.75 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 2.7 / 2.7 | 27.8 / 27.8 | -0.9 [-2.6, 1.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.2 / 9.2 | 35.3 / 35.3 | 3.8 [0.0, 8.6] | 4.7 [1.8, 7.9] |
| ref S_raw | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 48.1 / 48.1 | 9.9 [4.2, 26.3] | 10.8 [5.7, 26.9] |
| ref S_ext | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | -8.8 / -8.8 | 35.1 / 35.1 | 5.2 [-0.4, 16.4] | 6.1 [0.4, 17.4] |
| ref S_fuse | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | -6.6 / -6.6 | 50.2 / 50.2 | 4.8 [-0.3, 16.1] | 5.7 [1.0, 17.8] |
| ref S_mid | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 9.8 / 9.8 | 22.6 / 22.6 | 4.7 [1.1, 9.4] | 5.6 [1.5, 9.7] |
| ref S_hid | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | -0.6 / -0.6 | 19.9 / 19.9 | 0.6 [-2.6, 4.6] | 1.5 [-2.8, 4.6] |
| ref O_ext | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | -10.0 / -10.0 | 18.9 / 18.9 | 4.3 [1.3, 8.0] | 5.2 [1.4, 8.9] |
| ref SAM|aligned | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | 58.3 / 58.3 | 1.1 [-2.5, 5.8] | 2.1 [-2.5, 6.1] |
| ref SAMbest|aligned | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 0.1 / 0.1 | 58.6 / 58.6 | -2.9 [-5.7, 1.1] | -2.0 [-6.1, 1.2] |
| ref SAM8|aligned | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 1.2 / 1.2 | 61.3 / 61.3 | -3.2 [-6.1, -1.1] | -2.3 [-7.0, -0.8] |
| S_ext unrepaired | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | -8.8 / -8.8 | 35.1 / 35.1 | 5.2 [-0.4, 16.4] | 6.1 [0.4, 17.4] |
| S_ext_new[E0 cal] | 12.6 [8.3, 20.3] | 12.6 [8.3, 20.3] | 12.6 [8.3, 20.3] | 1.2 / 1.2 | 27.7 / 27.7 | 7.0 [0.9, 14.4] | 7.9 [2.1, 15.8] |
| S_ext_new[Eh raw] | 10.4 [6.0, 16.8] | 10.4 [6.0, 16.8] | 10.4 [6.0, 16.8] | -3.1 / -3.1 | 30.3 / 30.3 | 4.7 [-0.8, 11.8] | 5.6 [-0.6, 12.3] |
| S_ext_new[Eh cal] | 11.2 [7.6, 16.9] | 11.2 [7.6, 16.9] | 11.2 [7.6, 16.9] | 1.6 / 1.6 | 26.3 / 26.3 | 5.5 [0.1, 11.8] | 6.4 [1.0, 12.2] |
| S_ext_new[Eh_c raw] | 8.4 [4.8, 14.8] | 8.4 [4.8, 14.8] | 8.4 [4.8, 14.8] | -2.8 / -2.8 | 27.9 / 27.9 | 2.7 [-1.8, 10.0] | 3.6 [-1.1, 10.4] |
| S_ext_new[Eh_c cal] | 8.8 [6.3, 15.0] | 8.8 [6.3, 15.0] | 8.8 [6.3, 15.0] | 0.3 / 0.3 | 25.3 / 25.3 | 3.2 [-1.0, 10.4] | 4.1 [-0.4, 10.7] |
| S_ext_new[Eh_r raw] | 11.2 [7.1, 18.8] | 11.2 [7.1, 18.8] | 11.2 [7.1, 18.8] | -2.5 / -2.5 | 30.5 / 30.5 | 5.6 [-0.4, 14.2] | 6.5 [0.4, 14.7] |
| S_ext_new[Eh_r cal] | 12.6 [8.3, 20.3] | 12.6 [8.3, 20.3] | 12.6 [8.3, 20.3] | 1.2 / 1.2 | 27.7 / 27.7 | 7.0 [0.9, 14.4] | 7.9 [2.1, 15.8] |
| S_ext unrepaired / w0.75 | 7.6 [4.5, 9.5] | 7.6 [4.5, 9.5] | 7.6 [4.5, 9.5] | -2.0 / -2.0 | 17.7 / 17.7 | 2.0 [-1.1, 4.2] | 2.9 [-1.4, 4.4] |
| S_ext_new[E0 cal] / w0.75 | 6.1 [2.8, 11.0] | 6.1 [2.8, 11.0] | 6.1 [2.8, 11.0] | 0.6 / 0.6 | 18.6 / 18.6 | 0.4 [-2.6, 3.3] | 1.4 [-1.5, 4.4] |
| S_ext_new[Eh raw] / w0.75 | 7.1 [2.9, 10.0] | 7.1 [2.9, 10.0] | 7.1 [2.9, 10.0] | -0.7 / -0.7 | 17.4 / 17.4 | 1.5 [-1.9, 3.3] | 2.4 [-1.5, 4.2] |
| S_ext_new[Eh cal] / w0.75 | 6.0 [2.9, 11.2] | 6.0 [2.9, 11.2] | 6.0 [2.9, 11.2] | 0.5 / 0.5 | 18.1 / 18.1 | 0.3 [-2.6, 3.4] | 1.2 [-1.2, 5.1] |
| S_ext_new[Eh_c raw] / w0.75 | 6.7 [3.4, 10.6] | 6.7 [3.4, 10.6] | 6.7 [3.4, 10.6] | -0.3 / -0.3 | 16.9 / 16.9 | 1.0 [-1.7, 3.1] | 2.0 [-0.9, 4.8] |
| S_ext_new[Eh_c cal] / w0.75 | 5.8 [3.3, 11.4] | 5.8 [3.3, 11.4] | 5.8 [3.3, 11.4] | 0.7 / 0.7 | 17.6 / 17.6 | 0.2 [-2.0, 3.7] | 1.1 [-0.8, 5.5] |
| S_ext_new[Eh_r raw] / w0.75 | 6.9 [2.8, 10.3] | 6.9 [2.8, 10.3] | 6.9 [2.8, 10.3] | -0.4 / -0.4 | 18.4 / 18.4 | 1.2 [-2.0, 3.1] | 2.2 [-1.6, 4.3] |
| S_ext_new[Eh_r cal] / w0.75 | 6.1 [2.8, 11.0] | 6.1 [2.8, 11.0] | 6.1 [2.8, 11.0] | 0.6 / 0.6 | 18.6 / 18.6 | 0.4 [-2.6, 3.3] | 1.4 [-1.5, 4.4] |

#### QC3: S_fuse, context T0 gt NP, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 0.4 / 0.4 | 24.5 / 24.5 | 0.0 [0.0, 0.0] | 0.9 [-1.3, 2.6] |
| ref blend|w0.75 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 2.7 / 2.7 | 27.8 / 27.8 | -0.9 [-2.6, 1.3] | 0.0 [0.0, 0.0] |
| ref stock|stock | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.2 / 9.2 | 35.3 / 35.3 | 3.8 [0.0, 8.6] | 4.7 [1.8, 7.9] |
| ref S_raw | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 48.1 / 48.1 | 9.9 [4.2, 26.3] | 10.8 [5.7, 26.9] |
| ref S_ext | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | -8.8 / -8.8 | 35.1 / 35.1 | 5.2 [-0.4, 16.4] | 6.1 [0.4, 17.4] |
| ref S_fuse | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | -6.6 / -6.6 | 50.2 / 50.2 | 4.8 [-0.3, 16.1] | 5.7 [1.0, 17.8] |
| ref S_mid | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 9.8 / 9.8 | 22.6 / 22.6 | 4.7 [1.1, 9.4] | 5.6 [1.5, 9.7] |
| ref S_hid | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | -0.6 / -0.6 | 19.9 / 19.9 | 0.6 [-2.6, 4.6] | 1.5 [-2.8, 4.6] |
| ref O_ext | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | -10.0 / -10.0 | 18.9 / 18.9 | 4.3 [1.3, 8.0] | 5.2 [1.4, 8.9] |
| ref SAM|aligned | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | 58.3 / 58.3 | 1.1 [-2.5, 5.8] | 2.1 [-2.5, 6.1] |
| ref SAMbest|aligned | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 0.1 / 0.1 | 58.6 / 58.6 | -2.9 [-5.7, 1.1] | -2.0 [-6.1, 1.2] |
| ref SAM8|aligned | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 1.2 / 1.2 | 61.3 / 61.3 | -3.2 [-6.1, -1.1] | -2.3 [-7.0, -0.8] |
| S_fuse unrepaired | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | -6.6 / -6.6 | 50.2 / 50.2 | 4.8 [-0.3, 16.1] | 5.7 [1.0, 17.8] |
| S_fuse_new[E0 cal] (approximate) | 18.1 [14.3, 22.4] | 18.1 [14.3, 22.4] | 18.1 [14.3, 22.4] | 3.5 / 3.5 | 44.7 / 44.7 | 12.4 [7.3, 16.4] | 13.3 [7.4, 17.8] |
| S_fuse_new[Eh raw] (approximate) | 14.0 [10.3, 17.8] | 14.0 [10.3, 17.8] | 14.0 [10.3, 17.8] | -1.9 / -1.9 | 45.0 / 45.0 | 8.3 [3.2, 12.9] | 9.2 [4.1, 13.2] |
| S_fuse_new[Eh cal] (approximate) | 17.7 [14.3, 21.9] | 17.7 [14.3, 21.9] | 17.7 [14.3, 21.9] | 3.4 / 3.4 | 42.0 / 42.0 | 12.1 [6.9, 16.6] | 13.0 [7.3, 17.5] |
| S_fuse_new[Eh_c raw] (approximate) | 13.9 [10.0, 20.3] | 13.9 [10.0, 20.3] | 13.9 [10.0, 20.3] | 0.1 / 0.1 | 42.3 / 42.3 | 8.3 [3.0, 14.9] | 9.2 [3.9, 15.8] |
| S_fuse_new[Eh_c cal] (approximate) | 17.5 [12.0, 22.2] | 17.5 [12.0, 22.2] | 17.5 [12.0, 22.2] | 4.1 / 4.1 | 40.0 / 40.0 | 11.9 [5.6, 15.7] | 12.8 [6.4, 17.5] |
| S_fuse_new[Eh_r raw] (approximate) | 15.4 [11.2, 19.2] | 15.4 [11.2, 19.2] | 15.4 [11.2, 19.2] | -0.1 / -0.1 | 46.5 / 46.5 | 9.7 [4.1, 14.3] | 10.7 [5.0, 14.6] |
| S_fuse_new[Eh_r cal] (approximate) | 18.1 [14.3, 22.4] | 18.1 [14.3, 22.4] | 18.1 [14.3, 22.4] | 3.5 / 3.5 | 44.7 / 44.7 | 12.4 [7.3, 16.4] | 13.3 [7.4, 17.8] |
| S_fuse unrepaired / w0.75 | 4.4 [2.1, 9.6] | 4.4 [2.1, 9.6] | 4.4 [2.1, 9.6] | -1.5 / -1.5 | 15.2 / 15.2 | -1.2 [-3.4, 2.5] | -0.3 [-2.6, 4.0] |
| S_fuse_new[E0 cal] (approximate) / w0.75 | 4.5 [3.2, 8.7] | 4.5 [3.2, 8.7] | 4.5 [3.2, 8.7] | 1.1 / 1.1 | 15.6 / 15.6 | -1.2 [-3.2, 1.3] | -0.3 [-3.0, 2.5] |
| S_fuse_new[Eh raw] (approximate) / w0.75 | 4.4 [2.3, 9.6] | 4.4 [2.3, 9.6] | 4.4 [2.3, 9.6] | 0.0 / 0.0 | 14.9 / 14.9 | -1.2 [-4.2, 1.8] | -0.3 [-2.9, 3.0] |
| S_fuse_new[Eh cal] (approximate) / w0.75 | 4.1 [3.2, 8.7] | 4.1 [3.2, 8.7] | 4.1 [3.2, 8.7] | 1.1 / 1.1 | 14.6 / 14.6 | -1.5 [-3.3, 1.1] | -0.6 [-3.0, 1.9] |
| S_fuse_new[Eh_c raw] (approximate) / w0.75 | 4.2 [2.4, 9.3] | 4.2 [2.4, 9.3] | 4.2 [2.4, 9.3] | 0.1 / 0.1 | 14.0 / 14.0 | -1.4 [-4.1, 1.6] | -0.5 [-2.9, 2.8] |
| S_fuse_new[Eh_c cal] (approximate) / w0.75 | 3.8 [3.1, 8.8] | 3.8 [3.1, 8.8] | 3.8 [3.1, 8.8] | 0.8 / 0.8 | 14.3 / 14.3 | -1.8 [-3.6, 1.0] | -0.9 [-2.7, 2.3] |
| S_fuse_new[Eh_r raw] (approximate) / w0.75 | 3.9 [2.5, 9.2] | 3.9 [2.5, 9.2] | 3.9 [2.5, 9.2] | 0.2 / 0.2 | 15.4 / 15.4 | -1.8 [-3.6, 1.6] | -0.8 [-2.7, 3.1] |
| S_fuse_new[Eh_r cal] (approximate) / w0.75 | 4.5 [3.2, 8.7] | 4.5 [3.2, 8.7] | 4.5 [3.2, 8.7] | 1.1 / 1.1 | 15.6 / 15.6 | -1.2 [-3.2, 1.3] | -0.3 [-3.0, 2.5] |

#### QC3: S_ext, context T0 sam B, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | 33.1 / 30.4 | 0.0 [0.0, 0.0] | -0.2 [-3.7, 2.5] |
| ref blend|w0.75 | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | 35.0 / 34.3 | 0.2 [-2.5, 3.7] | 0.0 [0.0, 0.0] |
| ref stock|stock | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | 18.2 [11.2, 23.9] | 12.5 / 10.4 | 44.2 / 48.1 | 10.3 [3.2, 14.3] | 10.1 [4.1, 12.8] |
| ref S_raw | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 8.1 / 8.1 | 58.7 / 58.7 | 7.3 [-1.6, 23.6] | 7.2 [-3.0, 23.3] |
| ref S_ext | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 33.6 / 53.0 | 12.0 [2.1, 23.6] | 11.9 [2.5, 23.1] |
| ref S_fuse | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 10.1 [2.3, 21.1] | 9.9 [1.8, 20.5] |
| ref S_mid | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | 11.7 [9.5, 14.5] | 9.0 / 3.8 | 29.2 / 31.3 | 3.8 [-1.3, 7.3] | 3.7 [-3.0, 6.6] |
| ref S_hid | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | 8.7 [7.0, 12.6] | 1.3 / -5.2 | 27.0 / 32.0 | 0.8 [-4.4, 6.0] | 0.7 [-6.0, 5.5] |
| ref O_ext | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 32.3 / 50.0 | 12.5 [6.4, 23.3] | 12.3 [5.7, 23.3] |
| ref SAM|aligned | 6.0 [3.4, 8.7] | 6.0 [3.4, 8.7] | 6.0 [3.4, 8.7] | -0.6 / -0.6 | 56.5 / 56.5 | -1.8 [-7.6, 2.0] | -2.0 [-9.7, 1.5] |
| ref SAMbest|aligned | 2.9 [1.2, 5.2] | 2.9 [1.2, 5.2] | 2.9 [1.2, 5.2] | 0.2 / 0.2 | 57.7 / 57.7 | -5.0 [-10.6, -1.3] | -5.2 [-12.3, -2.1] |
| ref SAM8|aligned | 2.2 [1.1, 3.0] | 2.2 [1.1, 3.0] | 2.2 [1.1, 3.0] | 0.6 / 0.6 | 60.3 / 60.3 | -5.7 [-10.8, -2.4] | -5.8 [-12.9, -3.4] |
| S_ext unrepaired | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 33.6 / 53.0 | 12.0 [2.1, 23.6] | 11.9 [2.5, 23.1] |
| S_ext_new[E0 cal] | 13.4 [9.7, 18.2] | 18.2 [14.3, 23.8] | 18.2 [14.3, 23.8] | 4.4 / 0.1 | 33.2 / 41.1 | 10.3 [2.0, 16.9] | 10.2 [0.7, 17.4] |
| S_ext_new[Eh raw] | 8.7 [5.5, 11.6] | 16.4 [8.0, 20.8] | 16.4 [8.0, 20.8] | -0.4 / -0.3 | 26.0 / 36.6 | 8.5 [-0.6, 14.3] | 8.3 [-0.6, 13.6] |
| S_ext_new[Eh cal] | 11.1 [8.5, 14.3] | 17.1 [11.3, 23.6] | 17.1 [11.3, 23.6] | 4.2 / 3.0 | 29.0 / 36.3 | 9.2 [1.2, 16.7] | 9.0 [0.2, 16.3] |
| S_ext_new[Eh_c raw] | 8.5 [5.5, 11.9] | 16.0 [8.5, 19.3] | 16.0 [8.5, 19.3] | -0.9 / 0.1 | 26.0 / 33.7 | 8.1 [-0.8, 13.2] | 8.0 [-0.9, 12.7] |
| S_ext_new[Eh_c cal] | 11.0 [8.1, 13.8] | 17.5 [10.2, 21.3] | 17.5 [10.2, 21.3] | 3.6 / 4.5 | 28.8 / 34.4 | 9.6 [1.0, 15.8] | 9.4 [0.5, 14.8] |
| S_ext_new[Eh_r raw] | 12.3 [7.5, 16.9] | 16.7 [9.8, 22.9] | 16.7 [10.2, 22.9] | -1.2 / -4.2 | 27.3 / 43.7 | 8.8 [-0.6, 16.4] | 8.6 [-1.0, 16.3] |
| S_ext_new[Eh_r cal] | 13.4 [9.7, 18.2] | 18.2 [14.3, 23.8] | 18.2 [14.3, 23.8] | 4.4 / 0.1 | 33.2 / 41.1 | 10.3 [2.0, 16.9] | 10.2 [0.7, 17.4] |
| S_ext unrepaired / w0.75 | 8.7 [7.1, 12.4] | 9.1 [4.9, 14.6] | 9.1 [7.2, 14.7] | -4.2 / -4.9 | 27.8 / 31.4 | 1.2 [-2.9, 6.5] | 1.0 [-4.8, 6.1] |
| S_ext_new[E0 cal] / w0.75 | 8.0 [5.4, 12.6] | 8.3 [5.1, 10.6] | 8.3 [5.8, 12.6] | -0.5 / 1.2 | 28.0 / 31.1 | 0.4 [-3.2, 3.8] | 0.3 [-4.8, 3.4] |
| S_ext_new[Eh raw] / w0.75 | 8.6 [6.4, 11.7] | 7.4 [5.4, 14.3] | 8.6 [6.5, 14.8] | -1.3 / -0.1 | 25.7 / 29.4 | 0.7 [-2.2, 4.5] | 0.6 [-3.9, 4.1] |
| S_ext_new[Eh cal] / w0.75 | 8.7 [5.5, 13.0] | 7.7 [5.7, 14.3] | 8.7 [5.9, 14.5] | -0.2 / 0.6 | 26.9 / 28.8 | 0.8 [-2.2, 4.1] | 0.6 [-3.3, 3.6] |
| S_ext_new[Eh_c raw] / w0.75 | 8.7 [6.4, 11.8] | 7.2 [5.0, 13.8] | 8.7 [6.5, 13.8] | -1.2 / -1.1 | 25.8 / 28.5 | 0.8 [-2.1, 4.5] | 0.6 [-4.0, 3.8] |
| S_ext_new[Eh_c cal] / w0.75 | 8.6 [5.6, 13.0] | 7.9 [5.3, 13.6] | 8.6 [5.9, 14.3] | -0.2 / 0.0 | 26.9 / 27.8 | 0.7 [-2.2, 4.2] | 0.5 [-3.3, 3.3] |
| S_ext_new[Eh_r raw] / w0.75 | 8.3 [6.3, 11.1] | 8.1 [5.3, 11.6] | 8.3 [6.7, 11.6] | -1.9 / -0.3 | 27.2 / 31.0 | 0.4 [-3.0, 3.8] | 0.3 [-4.8, 3.4] |
| S_ext_new[Eh_r cal] / w0.75 | 8.0 [5.4, 12.6] | 8.3 [5.1, 10.6] | 8.3 [5.8, 12.6] | -0.5 / 1.2 | 28.0 / 31.1 | 0.4 [-3.2, 3.8] | 0.3 [-4.8, 3.4] |

#### QC3: S_fuse, context T0 sam B, all 46 items

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | 33.1 / 30.4 | 0.0 [0.0, 0.0] | -0.2 [-3.7, 2.5] |
| ref blend|w0.75 | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | 35.0 / 34.3 | 0.2 [-2.5, 3.7] | 0.0 [0.0, 0.0] |
| ref stock|stock | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | 18.2 [11.2, 23.9] | 12.5 / 10.4 | 44.2 / 48.1 | 10.3 [3.2, 14.3] | 10.1 [4.1, 12.8] |
| ref S_raw | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 8.1 / 8.1 | 58.7 / 58.7 | 7.3 [-1.6, 23.6] | 7.2 [-3.0, 23.3] |
| ref S_ext | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 33.6 / 53.0 | 12.0 [2.1, 23.6] | 11.9 [2.5, 23.1] |
| ref S_fuse | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 10.1 [2.3, 21.1] | 9.9 [1.8, 20.5] |
| ref S_mid | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | 11.7 [9.5, 14.5] | 9.0 / 3.8 | 29.2 / 31.3 | 3.8 [-1.3, 7.3] | 3.7 [-3.0, 6.6] |
| ref S_hid | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | 8.7 [7.0, 12.6] | 1.3 / -5.2 | 27.0 / 32.0 | 0.8 [-4.4, 6.0] | 0.7 [-6.0, 5.5] |
| ref O_ext | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 32.3 / 50.0 | 12.5 [6.4, 23.3] | 12.3 [5.7, 23.3] |
| ref SAM|aligned | 6.0 [3.4, 8.7] | 6.0 [3.4, 8.7] | 6.0 [3.4, 8.7] | -0.6 / -0.6 | 56.5 / 56.5 | -1.8 [-7.6, 2.0] | -2.0 [-9.7, 1.5] |
| ref SAMbest|aligned | 2.9 [1.2, 5.2] | 2.9 [1.2, 5.2] | 2.9 [1.2, 5.2] | 0.2 / 0.2 | 57.7 / 57.7 | -5.0 [-10.6, -1.3] | -5.2 [-12.3, -2.1] |
| ref SAM8|aligned | 2.2 [1.1, 3.0] | 2.2 [1.1, 3.0] | 2.2 [1.1, 3.0] | 0.6 / 0.6 | 60.3 / 60.3 | -5.7 [-10.8, -2.4] | -5.8 [-12.9, -3.4] |
| S_fuse unrepaired | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 10.1 [2.3, 21.1] | 9.9 [1.8, 20.5] |
| S_fuse_new[E0 cal] (approximate) | 17.7 [12.5, 23.7] | 19.6 [12.0, 27.7] | 19.6 [13.3, 27.7] | 7.6 / 3.5 | 53.1 / 48.1 | 11.7 [3.1, 21.7] | 11.5 [1.4, 21.4] |
| S_fuse_new[Eh raw] (approximate) | 13.0 [8.6, 18.5] | 18.3 [10.9, 26.1] | 18.3 [11.4, 26.1] | 2.2 / 2.5 | 43.6 / 45.8 | 10.4 [0.0, 18.0] | 10.2 [-1.7, 17.8] |
| S_fuse_new[Eh cal] (approximate) | 15.1 [11.6, 23.8] | 19.4 [11.3, 23.7] | 19.4 [13.1, 24.1] | 6.6 / 6.4 | 50.1 / 50.0 | 11.5 [1.4, 17.8] | 11.3 [-0.2, 17.5] |
| S_fuse_new[Eh_c raw] (approximate) | 12.3 [8.7, 18.5] | 16.3 [10.0, 24.7] | 16.3 [10.3, 24.7] | 2.3 / 2.1 | 43.0 / 48.4 | 8.4 [-1.2, 16.9] | 8.2 [-2.8, 17.0] |
| S_fuse_new[Eh_c cal] (approximate) | 14.2 [11.4, 23.5] | 17.7 [11.1, 24.4] | 17.7 [13.1, 24.4] | 6.6 / 6.2 | 49.2 / 51.5 | 9.8 [1.3, 17.2] | 9.6 [-0.6, 17.2] |
| S_fuse_new[Eh_r raw] (approximate) | 13.0 [9.6, 18.3] | 17.9 [12.4, 25.1] | 17.9 [12.4, 25.1] | 1.8 / -1.1 | 50.2 / 48.5 | 10.0 [0.1, 17.4] | 9.8 [-1.6, 17.3] |
| S_fuse_new[Eh_r cal] (approximate) | 17.7 [12.5, 23.7] | 19.6 [12.0, 27.7] | 19.6 [13.3, 27.7] | 7.6 / 3.5 | 53.1 / 48.1 | 11.7 [3.1, 21.7] | 11.5 [1.4, 21.4] |
| S_fuse unrepaired / w0.75 | 7.0 [5.1, 14.6] | 7.0 [4.3, 10.3] | 7.0 [5.3, 14.6] | -1.9 / -3.4 | 30.0 / 30.1 | -0.9 [-4.2, 4.7] | -1.0 [-5.5, 4.1] |
| S_fuse_new[E0 cal] (approximate) / w0.75 | 7.5 [4.6, 13.3] | 7.9 [5.3, 10.4] | 7.9 [5.4, 13.3] | 1.9 / 2.7 | 28.6 / 27.6 | 0.0 [-3.7, 3.2] | -0.2 [-5.1, 2.6] |
| S_fuse_new[Eh raw] (approximate) / w0.75 | 8.3 [5.1, 13.5] | 7.9 [5.0, 10.6] | 8.3 [5.6, 13.5] | 0.2 / 1.9 | 27.3 / 23.2 | 0.4 [-3.4, 3.3] | 0.2 [-5.5, 2.8] |
| S_fuse_new[Eh cal] (approximate) / w0.75 | 8.6 [4.7, 12.5] | 8.5 [5.0, 11.5] | 8.6 [5.5, 12.5] | 1.3 / 2.8 | 27.6 / 23.5 | 0.7 [-3.4, 3.6] | 0.5 [-5.4, 3.1] |
| S_fuse_new[Eh_c raw] (approximate) / w0.75 | 8.2 [5.3, 13.5] | 7.6 [5.5, 11.3] | 8.2 [5.9, 13.5] | 0.3 / 1.1 | 27.4 / 22.5 | 0.3 [-3.5, 3.5] | 0.2 [-5.6, 2.9] |
| S_fuse_new[Eh_c cal] (approximate) / w0.75 | 8.5 [4.8, 12.5] | 8.5 [5.0, 12.3] | 8.5 [5.3, 13.0] | 1.3 / 2.3 | 27.6 / 23.0 | 0.6 [-3.5, 3.6] | 0.4 [-5.3, 3.1] |
| S_fuse_new[Eh_r raw] (approximate) / w0.75 | 8.4 [4.6, 14.5] | 7.1 [4.5, 9.6] | 8.4 [4.8, 14.5] | 0.5 / 1.2 | 28.4 / 28.5 | 0.5 [-3.9, 3.5] | 0.3 [-5.9, 2.8] |
| S_fuse_new[Eh_r cal] (approximate) / w0.75 | 7.5 [4.6, 13.3] | 7.9 [5.3, 10.4] | 7.9 [5.4, 13.3] | 1.9 / 2.7 | 28.6 / 27.6 | 0.0 [-3.7, 3.2] | -0.2 [-5.1, 2.6] |

#### QC4: S_ext, true masks, rung B, the 37 items of 20 mL and above

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| ref blend|w0.75 | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | 0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| ref stock|stock | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| ref S_raw | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 6.5 / 6.5 | 44.9 / 44.9 | 8.8 [1.7, 25.0] | 8.9 [1.7, 23.6] |
| ref S_ext | 9.4 [4.3, 19.9] | 18.1 [8.0, 27.2] | 18.1 [8.2, 27.2] | -5.9 / -18.1 | 32.9 / 41.9 | 12.2 [-0.4, 22.7] | 12.3 [-0.3, 21.9] |
| ref S_fuse | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 14.4 [3.3, 24.2] | 14.5 [4.3, 23.2] |
| ref S_mid | 9.8 [5.6, 13.3] | 9.3 [7.4, 10.9] | 9.8 [7.7, 13.3] | 6.9 / 5.3 | 22.2 / 16.0 | 3.9 [-0.9, 8.1] | 4.0 [-0.4, 7.4] |
| ref S_hid | 6.3 [3.8, 10.8] | 6.1 [4.3, 9.8] | 6.3 [4.5, 10.8] | 0.7 / -4.3 | 21.2 / 22.9 | 0.4 [-3.8, 5.1] | 0.4 [-4.5, 4.8] |
| ref O_ext | 11.9 [6.3, 15.5] | 19.0 [15.4, 25.1] | 19.0 [15.4, 25.1] | -11.9 / -19.0 | 23.5 / 39.6 | 13.1 [7.8, 19.6] | 13.1 [8.0, 19.1] |
| ref SAM|aligned | 6.3 [4.1, 11.1] | 6.3 [4.1, 11.1] | 6.3 [4.1, 11.1] | -1.0 / -1.0 | 58.0 / 58.0 | 0.4 [-4.0, 6.4] | 0.5 [-4.1, 5.5] |
| ref SAMbest|aligned | 2.2 [1.4, 4.6] | 2.2 [1.4, 4.6] | 2.2 [1.4, 4.6] | 0.1 / 0.1 | 58.6 / 58.6 | -3.7 [-8.1, -0.5] | -3.6 [-8.0, -1.2] |
| ref SAM8|aligned | 2.1 [0.9, 3.0] | 2.1 [0.9, 3.0] | 2.1 [0.9, 3.0] | 1.1 / 1.1 | 61.2 / 61.2 | -3.8 [-8.6, -1.7] | -3.8 [-8.1, -2.7] |
| S_ext unrepaired | 9.4 [4.3, 19.9] | 18.1 [8.0, 27.2] | 18.1 [8.2, 27.2] | -5.9 / -18.1 | 32.9 / 41.9 | 12.2 [-0.4, 22.7] | 12.3 [-0.3, 21.9] |
| S_ext_new[E0 cal] | 11.7 [9.0, 15.4] | 18.4 [14.4, 21.2] | 18.4 [14.4, 21.2] | 7.0 / 1.3 | 27.5 / 32.4 | 12.5 [5.0, 16.5] | 12.5 [6.0, 15.9] |
| S_ext_new[Eh raw] | 7.4 [5.9, 13.4] | 13.0 [8.6, 15.4] | 13.0 [8.6, 15.4] | 2.0 / 3.5 | 26.1 / 31.1 | 7.1 [1.3, 10.9] | 7.2 [2.0, 10.2] |
| S_ext_new[Eh cal] | 10.1 [6.8, 11.5] | 14.4 [11.1, 18.5] | 14.4 [11.1, 18.5] | 5.0 / 7.1 | 24.1 / 28.2 | 8.5 [2.7, 13.8] | 8.5 [3.3, 13.4] |
| S_ext_new[Eh_c raw] | 7.6 [6.0, 13.4] | 14.0 [9.3, 16.9] | 14.0 [9.3, 16.9] | 1.8 / 2.3 | 26.0 / 30.3 | 8.2 [1.5, 11.8] | 8.2 [1.8, 11.4] |
| S_ext_new[Eh_c cal] | 10.1 [5.6, 12.2] | 16.0 [10.7, 18.5] | 16.0 [10.8, 18.5] | 4.9 / 7.3 | 24.2 / 28.8 | 10.1 [2.7, 13.9] | 10.1 [3.0, 13.2] |
| S_ext_new[Eh_r raw] | 10.6 [6.8, 12.9] | 15.7 [12.7, 19.6] | 15.7 [12.7, 19.6] | 3.5 / -1.2 | 26.3 / 32.8 | 9.8 [3.6, 14.4] | 9.8 [4.7, 13.8] |
| S_ext_new[Eh_r cal] | 11.7 [9.0, 15.4] | 18.4 [14.4, 21.2] | 18.4 [14.4, 21.2] | 7.0 / 1.3 | 27.5 / 32.4 | 12.5 [5.0, 16.5] | 12.5 [6.0, 15.9] |
| S_ext unrepaired / w0.75 | 7.8 [5.7, 10.7] | 7.5 [3.7, 12.0] | 7.8 [5.7, 12.2] | -2.9 / -2.8 | 19.7 / 20.4 | 1.9 [-1.2, 6.8] | 1.9 [-1.1, 6.3] |
| S_ext_new[E0 cal] / w0.75 | 7.3 [4.4, 10.7] | 7.1 [4.9, 9.3] | 7.3 [4.9, 10.7] | 0.6 / 3.1 | 23.7 / 20.2 | 1.4 [-1.8, 3.9] | 1.5 [-1.3, 3.3] |
| S_ext_new[Eh raw] / w0.75 | 6.2 [3.9, 10.5] | 6.7 [4.2, 9.7] | 6.7 [4.9, 11.3] | -1.1 / 0.6 | 21.5 / 18.0 | 0.8 [-1.4, 4.0] | 0.9 [-1.3, 3.6] |
| S_ext_new[Eh cal] / w0.75 | 5.3 [3.6, 11.2] | 6.2 [5.0, 9.5] | 6.2 [5.0, 11.2] | -0.2 / 1.5 | 22.3 / 18.1 | 0.3 [-1.8, 3.9] | 0.3 [-1.5, 3.6] |
| S_ext_new[Eh_c raw] / w0.75 | 6.3 [4.0, 10.5] | 6.6 [4.7, 10.0] | 6.6 [4.8, 11.3] | -1.1 / 1.1 | 21.7 / 17.0 | 0.7 [-1.2, 4.1] | 0.8 [-1.2, 3.7] |
| S_ext_new[Eh_c cal] / w0.75 | 5.4 [3.6, 11.2] | 5.9 [4.4, 10.0] | 5.9 [4.7, 11.2] | -0.3 / 2.3 | 22.6 / 18.4 | 0.0 [-1.9, 4.2] | 0.0 [-1.6, 3.9] |
| S_ext_new[Eh_r raw] / w0.75 | 8.1 [4.9, 10.8] | 6.3 [4.7, 9.7] | 8.1 [5.2, 11.4] | -0.5 / 2.1 | 22.5 / 20.3 | 2.2 [-1.8, 3.9] | 2.2 [-1.6, 3.4] |
| S_ext_new[Eh_r cal] / w0.75 | 7.3 [4.4, 10.7] | 7.1 [4.9, 9.3] | 7.3 [4.9, 10.7] | 0.6 / 3.1 | 23.7 / 20.2 | 1.4 [-1.8, 3.9] | 1.5 [-1.3, 3.3] |

#### QC4: S_fuse, true masks, rung B, the 37 items of 20 mL and above

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| ref plane|stock | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| ref blend|w0.75 | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | 0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| ref stock|stock | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| ref S_raw | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 6.5 / 6.5 | 44.9 / 44.9 | 8.8 [1.7, 25.0] | 8.9 [1.7, 23.6] |
| ref S_ext | 9.4 [4.3, 19.9] | 18.1 [8.0, 27.2] | 18.1 [8.2, 27.2] | -5.9 / -18.1 | 32.9 / 41.9 | 12.2 [-0.4, 22.7] | 12.3 [-0.3, 21.9] |
| ref S_fuse | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 14.4 [3.3, 24.2] | 14.5 [4.3, 23.2] |
| ref S_mid | 9.8 [5.6, 13.3] | 9.3 [7.4, 10.9] | 9.8 [7.7, 13.3] | 6.9 / 5.3 | 22.2 / 16.0 | 3.9 [-0.9, 8.1] | 4.0 [-0.4, 7.4] |
| ref S_hid | 6.3 [3.8, 10.8] | 6.1 [4.3, 9.8] | 6.3 [4.5, 10.8] | 0.7 / -4.3 | 21.2 / 22.9 | 0.4 [-3.8, 5.1] | 0.4 [-4.5, 4.8] |
| ref O_ext | 11.9 [6.3, 15.5] | 19.0 [15.4, 25.1] | 19.0 [15.4, 25.1] | -11.9 / -19.0 | 23.5 / 39.6 | 13.1 [7.8, 19.6] | 13.1 [8.0, 19.1] |
| ref SAM|aligned | 6.3 [4.1, 11.1] | 6.3 [4.1, 11.1] | 6.3 [4.1, 11.1] | -1.0 / -1.0 | 58.0 / 58.0 | 0.4 [-4.0, 6.4] | 0.5 [-4.1, 5.5] |
| ref SAMbest|aligned | 2.2 [1.4, 4.6] | 2.2 [1.4, 4.6] | 2.2 [1.4, 4.6] | 0.1 / 0.1 | 58.6 / 58.6 | -3.7 [-8.1, -0.5] | -3.6 [-8.0, -1.2] |
| ref SAM8|aligned | 2.1 [0.9, 3.0] | 2.1 [0.9, 3.0] | 2.1 [0.9, 3.0] | 1.1 / 1.1 | 61.2 / 61.2 | -3.8 [-8.6, -1.7] | -3.8 [-8.1, -2.7] |
| S_fuse unrepaired | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 14.4 [3.3, 24.2] | 14.5 [4.3, 23.2] |
| S_fuse_new[E0 cal] (approximate) | 18.4 [14.3, 22.4] | 17.0 [13.6, 25.1] | 18.4 [15.7, 25.1] | 4.6 / 1.9 | 34.3 / 40.0 | 12.5 [7.0, 19.8] | 12.5 [7.7, 19.9] |
| S_fuse_new[Eh raw] (approximate) | 15.0 [13.2, 17.0] | 16.9 [13.8, 19.0] | 16.9 [14.7, 19.0] | -0.4 / 1.6 | 32.2 / 32.8 | 11.0 [4.6, 15.5] | 11.1 [4.5, 14.5] |
| S_fuse_new[Eh cal] (approximate) | 15.5 [13.3, 19.2] | 17.5 [14.0, 20.8] | 17.5 [14.6, 20.8] | 2.5 / 5.5 | 31.8 / 35.0 | 11.6 [5.7, 16.2] | 11.6 [5.7, 15.8] |
| S_fuse_new[Eh_c raw] (approximate) | 14.9 [12.2, 17.2] | 16.1 [12.7, 22.0] | 16.1 [13.2, 22.0] | -0.4 / 0.8 | 32.1 / 33.5 | 10.2 [4.3, 17.0] | 10.2 [4.4, 16.8] |
| S_fuse_new[Eh_c cal] (approximate) | 14.4 [13.3, 19.0] | 18.0 [12.3, 23.7] | 18.0 [13.3, 23.7] | 3.3 / 4.0 | 32.1 / 34.1 | 12.1 [4.9, 19.6] | 12.1 [5.0, 18.9] |
| S_fuse_new[Eh_r raw] (approximate) | 16.0 [13.5, 19.7] | 19.0 [14.1, 22.8] | 19.0 [15.0, 22.8] | 0.1 / -2.6 | 33.9 / 37.2 | 13.1 [5.3, 17.9] | 13.2 [6.0, 17.7] |
| S_fuse_new[Eh_r cal] (approximate) | 18.4 [14.3, 22.4] | 17.0 [13.6, 25.1] | 18.4 [15.7, 25.1] | 4.6 / 1.9 | 34.3 / 40.0 | 12.5 [7.0, 19.8] | 12.5 [7.7, 19.9] |
| S_fuse unrepaired / w0.75 | 7.1 [4.8, 11.3] | 7.7 [2.9, 10.6] | 7.7 [4.9, 11.3] | -2.5 / -2.2 | 15.0 / 15.0 | 1.8 [-2.0, 5.7] | 1.9 [-2.1, 5.2] |
| S_fuse_new[E0 cal] (approximate) / w0.75 | 6.2 [3.9, 8.9] | 7.3 [5.5, 8.3] | 7.3 [5.5, 8.9] | 0.9 / 3.3 | 18.0 / 17.3 | 1.4 [-3.0, 4.1] | 1.5 [-3.3, 2.9] |
| S_fuse_new[Eh raw] (approximate) / w0.75 | 5.1 [3.8, 9.4] | 7.1 [4.7, 8.1] | 7.1 [4.7, 9.4] | -0.5 / 1.4 | 17.1 / 16.0 | 1.2 [-2.7, 3.6] | 1.2 [-2.8, 2.8] |
| S_fuse_new[Eh cal] (approximate) / w0.75 | 5.4 [3.1, 8.7] | 6.7 [4.5, 8.3] | 6.7 [4.5, 8.7] | 0.4 / 2.6 | 18.0 / 16.4 | 0.8 [-3.0, 3.5] | 0.9 [-3.0, 3.0] |
| S_fuse_new[Eh_c raw] (approximate) / w0.75 | 5.1 [3.9, 9.3] | 6.7 [4.3, 8.6] | 6.7 [4.4, 9.3] | -0.4 / 1.4 | 17.1 / 15.2 | 0.8 [-2.8, 3.4] | 0.8 [-2.8, 2.8] |
| S_fuse_new[Eh_c cal] (approximate) / w0.75 | 5.4 [3.2, 8.5] | 6.5 [4.3, 8.6] | 6.5 [4.5, 9.1] | 0.5 / 2.8 | 18.0 / 15.6 | 0.6 [-3.1, 3.3] | 0.7 [-3.1, 2.8] |
| S_fuse_new[Eh_r raw] (approximate) / w0.75 | 5.8 [3.5, 9.8] | 6.5 [6.0, 8.1] | 6.5 [6.0, 9.8] | -0.1 / 2.6 | 16.9 / 17.0 | 0.6 [-2.6, 3.4] | 0.6 [-2.8, 2.8] |
| S_fuse_new[Eh_r cal] (approximate) / w0.75 | 6.2 [3.9, 8.9] | 7.3 [5.5, 8.3] | 7.3 [5.5, 8.9] | 0.9 / 3.3 | 18.0 / 17.3 | 1.4 [-3.0, 4.1] | 1.5 [-3.3, 2.9] |

#### QC2: per SAM 3D mesh (midterm placement e0): oracle similarity scale / extent-step scale; per item against the true shape through the same step

| masks | sensor | meshes | items | mesh level p10 / p25 / p50 / p75 / p90 of s_o / s_m | cube of the median, % | item medians: s_o / s_m [95 %] | 1 / s_ext of the true shape [95 %] | q = (s_o / s_m) x s_ext_true [95 %] | q: p25 to p75 over items | mu = ext_scale_rel / s_ext_true [95 %] |
|---|---|---|---|---|---|---|---|---|---|---|
| gt | ip | 552 | 46 | 0.929 / 0.986 / 1.052 / 1.175 / 1.315 | 16.4 | 1.033 [1.009, 1.111] | 1.047 [1.027, 1.062] | 0.997 [0.960, 1.057] | 0.954 to 1.112 | 0.975 [0.914, 1.005] |
| gt | v3b | 552 | 46 | 0.955 / 1.012 / 1.098 / 1.221 / 1.430 | 32.5 | 1.107 [1.045, 1.174] | 1.076 [1.064, 1.133] | 1.000 [0.954, 1.041] | 0.951 to 1.066 | 0.975 [0.923, 1.006] |
| sam | ip | 549 | 46 | 0.930 / 0.995 / 1.055 / 1.171 / 1.352 | 17.5 | 1.030 [1.012, 1.111] | 1.051 [1.031, 1.062] | 0.997 [0.961, 1.027] | 0.950 to 1.107 | 0.982 [0.914, 1.003] |
| sam | v3b | 549 | 46 | 0.962 / 1.015 / 1.099 / 1.211 / 1.479 | 32.7 | 1.089 [1.038, 1.169] | 1.079 [1.063, 1.133] | 0.997 [0.957, 1.025] | 0.949 to 1.108 | 0.981 [0.937, 1.005] |

#### QD1: S_fuse / S_ext per item

| context | sensor | group | n | median ratio [95 %] | p10 to p90 | share of items above 1 |
|---|---|---|---|---|---|---|
| gt B | ip | all | 46 | 1.065 [0.954, 1.086] | 0.762 to 1.191 | 0.65 |
| gt B | ip | convexity_low | 16 | 0.963 [0.840, 1.070] | 0.670 to 1.092 | 0.44 |
| gt B | ip | convexity_mid | 15 | 1.032 [0.933, 1.235] | 0.778 to 1.274 | 0.60 |
| gt B | ip | convexity_high | 15 | 1.086 [1.072, 1.100] | 1.062 to 1.131 | 0.93 |
| gt B | ip | n_meshes_12 | 46 | 1.065 [0.954, 1.086] | 0.762 to 1.191 | 0.65 |
| gt B | v3b | all | 46 | 1.071 [0.996, 1.092] | 0.852 to 1.197 | 0.67 |
| gt B | v3b | convexity_low | 16 | 1.038 [0.869, 1.090] | 0.783 to 1.139 | 0.56 |
| gt B | v3b | convexity_mid | 15 | 1.039 [0.951, 1.240] | 0.868 to 1.389 | 0.60 |
| gt B | v3b | convexity_high | 15 | 1.082 [1.064, 1.093] | 1.022 to 1.109 | 0.87 |
| gt B | v3b | n_meshes_12 | 46 | 1.071 [0.996, 1.092] | 0.852 to 1.197 | 0.67 |
| gt NP | ip | all | 46 | 1.068 [0.988, 1.087] | 0.689 to 1.171 | 0.65 |
| gt NP | ip | convexity_low | 16 | 0.932 [0.596, 1.084] | 0.531 to 1.118 | 0.44 |
| gt NP | ip | convexity_mid | 15 | 1.028 [0.988, 1.203] | 0.833 to 1.311 | 0.60 |
| gt NP | ip | convexity_high | 15 | 1.078 [1.066, 1.091] | 1.062 to 1.105 | 0.93 |
| gt NP | ip | n_meshes_12 | 46 | 1.068 [0.988, 1.087] | 0.689 to 1.171 | 0.65 |
| gt NP | v3b | all | 46 | 1.068 [0.988, 1.087] | 0.689 to 1.171 | 0.65 |
| gt NP | v3b | convexity_low | 16 | 0.932 [0.596, 1.084] | 0.531 to 1.118 | 0.44 |
| gt NP | v3b | convexity_mid | 15 | 1.028 [0.988, 1.203] | 0.833 to 1.311 | 0.60 |
| gt NP | v3b | convexity_high | 15 | 1.078 [1.066, 1.091] | 1.062 to 1.105 | 0.93 |
| gt NP | v3b | n_meshes_12 | 46 | 1.068 [0.988, 1.087] | 0.689 to 1.171 | 0.65 |
| sam B | ip | all | 46 | 1.072 [1.013, 1.099] | 0.864 to 1.219 | 0.74 |
| sam B | ip | convexity_low | 16 | 0.966 [0.765, 1.084] | 0.655 to 1.147 | 0.44 |
| sam B | ip | convexity_mid | 15 | 1.077 [1.022, 1.270] | 0.924 to 1.299 | 0.80 |
| sam B | ip | convexity_high | 15 | 1.090 [1.073, 1.104] | 1.053 to 1.123 | 1.00 |
| sam B | ip | n_meshes_12 | 45 | 1.073 [1.020, 1.101] | 0.868 to 1.222 | 0.76 |
| sam B | ip | n_meshes_below_12 | 1 | 0.566 [n/a, n/a] | 0.566 to 0.566 | 0.00 |
| sam B | v3b | all | 46 | 1.076 [1.039, 1.095] | 0.882 to 1.286 | 0.76 |
| sam B | v3b | convexity_low | 16 | 0.999 [0.773, 1.088] | 0.624 to 1.169 | 0.50 |
| sam B | v3b | convexity_mid | 15 | 1.061 [1.055, 1.306] | 0.919 to 1.413 | 0.80 |
| sam B | v3b | convexity_high | 15 | 1.087 [1.061, 1.100] | 1.046 to 1.109 | 1.00 |
| sam B | v3b | n_meshes_12 | 45 | 1.079 [1.048, 1.095] | 0.903 to 1.290 | 0.78 |
| sam B | v3b | n_meshes_below_12 | 1 | 0.705 [n/a, n/a] | 0.705 to 0.705 | 0.00 |

#### QD2: scores of S_ext and S_fuse before (E0 raw) and after the same repair (capture T0, true masks, rung B; S_fuse_new approximate); S_fuse minus S_ext paired on the same draws

| repair | S_ext score [95 %] | S_fuse score [95 %] | S_fuse minus S_ext [95 %] | S_ext signed ip / v3b | S_fuse signed ip / v3b | S_ext / w0.75 [95 %] | S_fuse / w0.75 [95 %] | blend of S_fuse minus blend of S_ext [95 %] |
|---|---|---|---|---|---|---|---|---|
| E0 raw | 20.4 [10.0, 32.0] | 22.0 [11.3, 32.6] | 1.6 [-8.4, 10.4] | -9.7 / -20.4 | -10.9 / -21.8 | 9.9 [7.3, 14.6] | 9.2 [5.8, 13.2] | -0.7 [-3.9, 1.4] |
| E0 cal | 19.3 [15.0, 25.1] | 19.9 [16.6, 27.1] | 0.6 [-3.3, 6.8] | 3.5 / -0.7 | 1.3 / -2.8 | 8.0 [6.8, 13.6] | 7.5 [6.8, 11.2] | -0.5 [-3.3, 1.1] |
| Eh raw | 14.8 [9.6, 21.7] | 17.1 [14.9, 23.4] | 2.3 [-2.8, 7.5] | 1.8 / 1.4 | 0.4 / -2.5 | 9.0 [5.2, 12.6] | 7.5 [6.0, 12.1] | -1.5 [-3.1, 1.7] |
| Eh cal | 17.5 [11.6, 22.4] | 17.8 [15.6, 23.8] | 0.3 [-3.3, 7.1] | 4.9 / 6.0 | 3.6 / 2.0 | 9.1 [5.3, 12.4] | 7.7 [6.1, 12.9] | -1.3 [-3.1, 1.9] |
| Eh_c raw | 14.4 [10.1, 17.9] | 16.1 [13.9, 23.7] | 1.7 [-0.7, 7.7] | 1.5 / 1.3 | 0.2 / 0.2 | 9.0 [5.3, 12.6] | 7.5 [5.7, 11.9] | -1.5 [-2.8, 1.5] |
| Eh_c cal | 16.7 [11.0, 18.5] | 18.7 [14.0, 25.1] | 2.1 [-3.1, 8.0] | 4.7 / 5.7 | 3.8 / 3.6 | 8.9 [5.3, 11.7] | 7.6 [5.5, 12.0] | -1.2 [-3.1, 1.8] |
| Eh_r raw | 16.1 [14.2, 24.5] | 19.3 [16.0, 24.7] | 3.2 [-2.6, 7.8] | -0.6 / -3.8 | -2.4 / -5.6 | 8.2 [5.9, 12.9] | 7.6 [6.2, 11.4] | -0.6 [-3.1, 1.3] |
| Eh_r cal | 19.3 [15.0, 25.1] | 19.9 [16.6, 27.1] | 0.6 [-3.3, 6.8] | 3.5 / -0.7 | 1.3 / -2.8 | 8.0 [6.8, 13.6] | 7.5 [6.8, 11.2] | -0.5 [-3.3, 1.1] |

#### The rule of 0.8

```
{
 "plane_score": 7.667231660433233,
 "owner_blend_score": 6.97096600718951,
 "threshold_i": 5.0,
 "threshold_ii_points_above_plane": 1.0,
 "n_candidates_qb": 14,
 "n_candidates_qc": 28,
 "n_candidates_qc_alone": 14,
 "n_qc_alone_within_threshold_ii": 0,
 "unrepaired_arms": {
  "S_ext[E0|raw]": 20.395556846953,
  "S_ext[E0|raw]/w0.75": 9.854826727573112,
  "S_fuse[E0|raw]": 22.04419995784168,
  "S_fuse[E0|raw]/w0.75": 9.189479445896518
 },
 "best_qc_alone": {
  "config": "S_ext[Eh_c|raw]",
  "score": 14.350922452948943,
  "lo": 10.077102556700046,
  "hi": 17.85400791715897,
  "minus_plane": 6.68369079251571,
  "minus_plane_lo": 1.1527317239674204,
  "minus_plane_hi": 11.613154799484398
 },
 "condition_i_met": false,
 "condition_i_configs": [],
 "condition_ii_met": true,
 "condition_ii_configs": [
  [
   "S_ext[E0|cal]/w0.75",
   8.002162414247902,
   0.3349307538146693,
   -1.822922622831074,
   3.8573060000762576
  ],
  [
   "S_ext[Eh_r|raw]/w0.75",
   8.211537198214497,
   0.5443055377812644,
   -2.1375398024518333,
   3.9629768201336444
  ],
  [
   "S_ext[Eh_r|cal]/w0.75",
   8.002162414247902,
   0.3349307538146693,
   -1.8229226228311273,
   3.8573060000762576
  ],
  [
   "S_fuse[E0|cal]/w0.75",
   7.481159359169201,
   -0.18607230126403174,
   -3.1817382592037173,
   3.2573967683390217
  ],
  [
   "S_fuse[Eh|raw]/w0.75",
   7.511563133966044,
   -0.15566852646718843,
   -2.3155727494535476,
   3.091515733482562
  ],
  [
   "S_fuse[Eh|cal]/w0.75",
   7.733612424136171,
   0.06638076370293788,
   -2.734279794296608,
   3.179269574056934
  ],
  [
   "S_fuse[Eh_c|raw]/w0.75",
   7.542752610107017,
   -0.12447905032621609,
   -2.4566378469063563,
   2.997059536263728
  ],
  [
   "S_fuse[Eh_c|cal]/w0.75",
   7.623549964256508,
   -0.04368169617672457,
   -2.9381251778149085,
   3.136476596616415
  ],
  [
   "S_fuse[Eh_r|raw]/w0.75",
   7.637481357258022,
   -0.0297503031752111,
   -2.874102349369201,
   3.279753725196606
  ],
  [
   "S_fuse[Eh_r|cal]/w0.75",
   7.481159359169201,
   -0.18607230126403174,
   -3.1817382592037653,
   3.2573967683390217
  ]
 ],
 "stage2_opened": true,
 "stage2_opened_by": "ii",
 "best_qb": {
  "config": "ELW|cal",
  "score": 7.263334788510554,
  "lo": 5.928642547641905,
  "hi": 13.528276218364535
 },
 "best_qc": {
  "config": "S_fuse[E0|cal]/w0.75",
  "score": 7.481159359169201,
  "lo": 6.801005537960059,
  "hi": 11.195671824065132,
  "minus_plane": -0.18607230126403174,
  "minus_plane_lo": -3.1817382592037173,
  "minus_plane_hi": 3.2573967683390217
 },
 "qc_factor_identity_max_rel": {
  "T0|gt|B|qc_factor_identity_max_rel": 6.661338147750939e-16,
  "T0|gt|NP|qc_factor_identity_max_rel": 6.661338147750939e-16,
  "T0|sam|B|qc_factor_identity_max_rel": 8.881784197001252e-16
 }
}
```

### 1.4 Reading (what the rows can and cannot tell)

**QA, the height deficit.**
* At the standard capture (T0, true masks, rung B) the median height deficit M - P is 2.50 mm (ip) and 5.35 mm (v3b); P / M is 0.938 and 0.882 (QA1-h).
* The line P = a + b M has b = 1.003 [0.956, 1.038] (ip) and 0.963 [0.873, 1.005] (v3b), and a = -2.59 [-3.70, -0.72] mm and -3.34 [-5.90, -0.79] mm. The slope is one within its interval and the offset is not zero. This is closer to a constant offset in mm than to a ratio, for both sensors.
* Leave-one-category-out, the median absolute residual relative to M is, for constant / ratio / line: 3.32 / 4.85 / 3.48 % (ip) and 4.99 / 6.65 / 5.99 % (v3b). The constant is the lowest of the three for both. Constant minus ratio is -1.12 [-2.11, -0.23] points (ip, the interval excludes 0) and -0.98 [-3.17, 0.47] (v3b, it includes 0).
* The constant is not the whole story. The thirds of the 46 items by height (QA3) give a median deficit of 2.37, 2.85 and 0.72 mm (ip): the tallest third is nearly complete. By convexity the most convex third has 0.64 mm (ratio 0.990) against 2.72 and 2.65 mm for the other two (ip), and 5.93, 4.67 and 4.54 mm for v3b. The rank correlation of the ratio with convexity is 0.57 [0.32, 0.74] (ip) and 0.50 [0.24, 0.72] (v3b); with the height 0.38 [0.04, 0.64] and 0.35 [0.04, 0.62]; with the coverage 0.10 [-0.28, 0.47] and 0.30 [0.02, 0.55]. Height and convexity move together in these 46 items; the rows cannot separate them.
* **What sensing adds.** At rung NP (true poses, clean depth; the same rows for both sensors) the deficit is 1.43 mm (P / M 0.953), with a = -0.58 [-1.70, -0.01] mm and b = 0.982 [0.949, 1.001]; the three descriptions are not separated there (2.83 / 2.51 / 2.66 %, constant minus ratio -0.03 [-0.90, 0.85]). Rung NP minus rung B on the same items (paired): -0.50 [-0.99, -0.15] mm (ip) and -3.37 [-4.37, -2.82] mm (v3b). So about 1.4 mm of the deficit is there with perfect sensing (the definition of the extent from the 99th percentile of visible points, occlusion), and sensing adds 0.50 mm (ip) and 3.37 mm (v3b) at T0.
* **T6 is not better.** T6 minus T0, rung B, paired: +1.09 [0.66, 1.61] mm (ip, worse) and 0.24 [-1.12, 0.51] mm (v3b, no difference); at rung NP +0.45 [0.27, 0.59] mm (worse). The complete-coverage capture does not repair the height.
* **Horizontal extents** are short by less: at T0, rung B, the long extent has P / M 0.971 (ip) and 0.968 (v3b), the short one 0.969 and 0.983. No description is clearly better for them: constant minus ratio has an interval that includes 0 in every L and W row at rung B (for L, ip: 0.25 [-0.15, 0.76]).
* **Mask source.** The chain's masks against the true masks change the height deficit by -0.01 [-0.06, 0.03] mm (ip) and -0.05 [-0.14, -0.01] mm (v3b); they cost 0.41 [0.13, 0.63] mm of the long extent and 0.23 [0.03, 0.44] mm of the short one (ip).
* **Cannot tell:** the rows hold one number per extent. A short height cannot be split into "top too low" and "base too high".

**QB, the true shape through a closed-form scale (QB1; score, then ip and v3b).**
* The midterm formula E0 raw scores 19.8 [17.1, 31.2] (signed -12.8 / -19.8), identical to O_ext (gate 1). Calibrated, E0 scores 13.3 [8.5, 20.0] (8.4 and 13.3): the bias goes, the spread stays.
* The horizontal-only estimators are tighter: EL raw 9.9 [7.3, 13.1], ELW raw 9.7 [7.0, 14.6]; calibrated EL 7.9 [4.5, 11.6] (4.8 and 7.9) and ELW 7.3 [5.9, 13.5] (5.4 and 7.3). ELW cal is the best of the 14; it is not below plane closing (7.7): paired difference -0.4 [-4.8, 5.7], and against the owner's blend (7.0) 0.3 [-7.2, 6.3].
* The height repairs do less: Eh raw 10.3 [5.5, 17.9] (5.1 and 10.3), Eh_c raw 9.1 [5.6, 13.4] (5.0 and 9.1), Eh_r raw 11.6 [6.2, 17.3]; calibrated 13.1, 10.1 and 13.3. Eh_r cal is E0 cal exactly (a ratio is a constant factor that the calibration removes). The repair brings the signed medians from -12.8 / -19.8 to -3.2 / -3.7 (Eh) and -3.4 / -3.7 (Eh_c). The calibration brings them to about 0 but can raise the median error (Eh 10.3 to 13.1): the errors are skewed.
* v3b limits every height-based variant (ip 5.0 for Eh_c raw, v3b 9.1). The p90 stays large (ELW cal 17.7 / 21.3): a few items are far off.
* 20 mL and above (QB2): ELW cal 6.6 [5.4, 11.6], EL cal 7.7 [4.4, 12.4], Eh_c raw 7.3 [4.8, 13.1], Eh raw 8.7 [4.6, 11.7]; plane closing 5.9.
* **The floor.** At rung NP (QB4) the true shape through the closed form scores 5.3 [3.4, 7.8] (E0 cal), 5.9 [4.6, 7.8] (ELW cal), 5.5 [3.0, 9.1] (Eh raw), 5.1 [3.9, 8.4] (Eh_r raw) and 4.7 [3.4, 9.7] (Eh_c cal); plane closing is 5.7 there. At T6, rung NP, ELW cal 5.0 [3.4, 7.1] and Eh cal 4.8 [3.5, 7.1]. With clean sensing the floor of the closed-form scale is about 5 %: the spread of the extents of the items, not noise, sets it. At T6, rung B, the scores are worse than at T0 (ELW cal 11.7 [8.0, 14.8], Eh cal 9.4 [5.3, 16.5]). With the chain's masks, T0 rung B: ELW cal 9.5 [7.2, 14.2], Eh_c raw 8.4 [5.9, 13.1].
* Answer to the planner's open question: the horizontal-only estimators are tighter than the midterm formula (7.3 and 7.9 against 13.3 after calibration). They cannot be applied to SAM 3D shapes by this arithmetic: they need the extents of every mesh.

**QC, SAM 3D's shapes under the repaired scan side (QC1; main table).**
* Unrepaired: S_ext 20.4 [10.0, 32.0] (signed -9.7 / -20.4), S_fuse 22.0 [11.3, 32.6]; plane closing 7.7, the owner's blend 7.0, S_hid 7.2.
* **Alone, no repair brings an arm near plane closing.** The best is S_ext_new[Eh_c raw] 14.4 [10.1, 17.9] (+6.7 [1.2, 11.6] over plane closing); then S_ext_new[Eh raw] 14.8, Eh_r raw 16.1, the cal versions 16.7 to 19.3. S_fuse_new (approximate) is worse still: Eh_c raw 16.1 [13.9, 23.7] (+8.4 [3.4, 16.5] over plane closing), E0 cal 19.9. None of the 14 alone is within 1.0 point of plane closing.
* The repair does remove the bias (signed medians 1.5 / 1.3 for S_ext_new[Eh_c raw]) and the true shape through the same repair scores 9.1; the SAM 3D mesh adds about five points of spread (QC2 below).
* **Blended at 0.75 with plane closing** the repaired arms sit at plane closing: S_ext_new[E0 cal] 8.0 [6.8, 13.6], [Eh_r raw] 8.2 [5.9, 12.9], [Eh_c raw] 9.0 [5.3, 12.6]; S_fuse_new (approximate) [E0 cal] 7.5 [6.8, 11.2], [Eh raw] 7.5 [6.0, 12.1], [Eh_c raw] 7.5 [5.7, 11.9]. The unrepaired blends are 9.9 (S_ext) and 9.2 (S_fuse). The best repaired blend minus plane closing is -0.19 [-3.18, 3.26] and minus the owner's blend 0.5 [-5.1, 2.8]: no better than either, within noise.
* Other contexts (QC3, QC4): at rung NP S_ext_new[Eh_c raw] alone 8.4 [4.8, 14.8] against plane closing 5.7, S_fuse_new[Eh_c raw] 13.9 [10.0, 20.3]; the blend S_fuse_new[E0 cal] / w0.75 4.5 [3.2, 8.7] (-1.2 [-3.2, 1.3] against plane closing, -0.3 [-3.0, 2.5] against the owner's blend). With the chain's masks S_ext_new[Eh_c raw] alone is 16.0 [8.5, 19.3] and S_fuse_new[Eh_c raw] 16.3 [10.3, 24.7]. For 20 mL and above 14.0 [9.3, 16.9] and 16.1 [13.2, 22.0].

**QC2, what the mesh side does to the scale (QC2 table).**
* Per mesh, the oracle similarity scale over the extent-step scale s_o / s_m has the median 1.052 (true masks, ip) and 1.098 (v3b); the cube of these medians is 16.4 % and 32.5 %. Per item the median is 1.033 [1.009, 1.111] (ip) and 1.107 [1.045, 1.174] (v3b). The true shape through the same step would need 1 / s_ext = 1.047 [1.027, 1.062] (ip) and 1.076 [1.064, 1.133] (v3b).
* The product q = (s_o / s_m) x s_ext_true, the factor the mesh side adds, is 0.997 [0.960, 1.057] (ip) and 1.000 [0.954, 1.041] (v3b); the middle half of the items lies between 0.954 and 1.112 (ip) and between 0.951 and 1.066 (v3b). With the chain's masks q is 0.997 [0.961, 1.027] (ip) and 0.997 [0.957, 1.025] (v3b).
* Reading: the mesh side adds **no bias at the median** (q is 1.00) and **a spread from item to item** (the middle half of q runs from 0.954 to 1.112 for ip; to first order the volume error is three times the scale error). The scan-side deficit explains the low median of S_ext; the mesh side explains why the repaired S_ext_new stays at 14.4 and above. The extent step on SAM 3D's mesh gives a scale below that on the true shape: mu = 0.975 [0.914, 1.005] (ip) and 0.975 [0.923, 1.006] (v3b).
* Not available: the extents of each SAM 3D mesh. EL, ELW and E3 for SAM shapes are therefore left to stage 2, and the mesh side cannot be repaired by arithmetic.

**QD, what the fusion adds.**
* S_fuse / S_ext per item (T0, true masks, rung B): median 1.065 [0.954, 1.086] (ip) and 1.071 [0.996, 1.092] (v3b); p10 to p90 0.762 to 1.191 and 0.852 to 1.197; 0.65 and 0.67 of the items above 1.
* By convexity (thirds): the most convex third 1.086 [1.072, 1.100] (ip), p10 to p90 1.062 to 1.131, 0.93 of the items above 1; the least convex third 0.963 [0.840, 1.070], 0.44 above 1. On convex items the fusion gives a steady ratio (1.086 for ip); for the others it is erratic.
* By the number of meshes: all 46 items of the main table have 12 meshes, so there is nothing to split. With the chain's masks one item has 9 meshes (ratio 0.566 for ip and 0.705 for v3b; n = 1).
* Scores before and after the same repair (QD2): S_fuse minus S_ext alone is 1.6 [-8.4, 10.4] unrepaired and between 0.3 and 3.2 points after each repair (for Eh_c raw 1.7 [-0.7, 7.7]); in the 0.75 blends it is between -0.5 and -1.5 (for Eh_c raw -1.5 [-2.8, 1.5]). Every interval includes 0. The arithmetic shows no gain from the fusion: alone it is not better than the median over the views, and in the blends the small advantage cannot be told from zero. S_fuse_new is approximate throughout.

### 1.5 The decision by the rule of 0.8 (`results/par_recon/r1/rule08.json`)

* **Condition (i)**, a closed-form scale with the TRUE shape, everything fitted leave-one-category-out, scores 5.0 or below on the main table: **not met.** The best of the 14 is ELW cal, 7.3 [5.9, 13.5]; the Eh variants score 9.1 or more.
* **Condition (ii)**, S_ext_new or S_fuse_new, alone or blended at 0.75, no more than 1.0 point above plane closing (7.7, so 8.7 or below): **met by 10 of the 28 candidates**, all of them blends at 0.75 (S_ext_new: E0 cal 8.0, Eh_r raw 8.2, Eh_r cal 8.0; S_fuse_new: E0 cal 7.5, Eh raw 7.5, Eh cal 7.7, Eh_c raw 7.5, Eh_c cal 7.6, Eh_r raw 7.6, Eh_r cal 7.5). None of the 14 alone is: the best alone is 14.4.
* **By the letter of section 0.8, stage 2 is opened, by condition (ii) alone.**
* **What this opening does and does not say.** The blends keep three quarters of plane closing, so they cannot be far from it: even the unrepaired S_fuse blend, 9.2, is only 1.5 above it. The best blend minus plane closing is -0.19 [-3.18, 3.26], minus the owner's blend 0.5 [-5.1, 2.8]. Nothing beats the owner's blend (7.0) in a way the intervals show. The 28 candidates are in-sample and not corrected for the number tried. The opening therefore means that the repair removes the penalty the unrepaired arms put on their blends (S_ext 9.9 to 8.0), not that a repaired SAM 3D scale is usable alone. The planner decides whether a stage 2 on this ground is worth its cost.
* **The other branch of the rule, as a finding.** The closed-form scale step is limited by the spread of the extents: about 5 % at best with perfect sensing and the true shape (4.7 for Eh_c cal at T0, rung NP), 7.3 % at best with the real sensing and the true shape, 14.4 % at best with SAM 3D's shapes; the mesh side adds a spread of the scale (q, the middle half 0.954 to 1.112 for ip) that no scan-side constant can remove.

**Against the planner's expectation of 0.9.**
1. "The height deficit is closer to a constant in mm than to a ratio, and larger under lidar_v3b": **yes** at rung B (b near 1, a = -2.59 and -3.34 mm; the constant has the lowest leave-one-category-out spread); larger under v3b: 5.35 against 2.50 mm, of which sensing adds 3.37 against 0.50 mm. With the nuance of QA3 (the tallest and most convex third is nearly complete).
2. "After the repair the true shape scores between 5 and 8 %, so condition (i) is not met or only just": **partly.** The horizontal-only estimators do (ELW cal 7.3, EL cal 7.9); the height repairs do not (Eh_c raw 9.1, Eh raw 10.3, the cal versions 10.1 to 13.3). Condition (i) is not met.
3. "S_ext_new lands between 8 and 12 %": **no.** Alone it is 14.4 to 19.3.
4. "The blends come out near plane closing": **yes** (S_ext_new blends 8.0 to 9.1, S_fuse_new blends 7.5 to 7.7, plane closing 7.7).
5. "The fusion adds nothing that the arithmetic can show": **yes** (QD2: every interval of S_fuse minus S_ext includes 0).
6. "I do not know whether the horizontal-only estimators are tighter": **they are**, with the true shape (7.3 and 7.9 against 13.3 for E0 cal).

### 1.6 What is not verified

* All of it is in-sample development on 46 simulated items in 21 categories; the constants are fitted on simulated renders of two sensor models and say nothing certain about a real scan.
* The rows hold one number per extent; the height deficit cannot be split into its causes. Height and convexity are confounded in these items.
* The bootstrap intervals do not include the variance of the fitted constants (the predictions are made once). The Spearman intervals resample categories with the full-sample ranks held fixed.
* S_fuse_new is approximate: the fusion grid is not rescaled; only the S_ext factor is exact.
* EL, ELW and E3 for SAM 3D shapes need the extents of every mesh, which MAIN's rows do not hold. QC2 uses MAIN's per-mesh oracle scale and extent-step scale (placement `e0`); no alignment was recomputed.
* The 28 candidates of condition (ii) are not corrected for multiplicity.
* At rung NP the two sensors are one data set shown twice; the NP score is one number.
* The gate-4 probe could not see two of its 840 planted effects (see 1.2); the leak itself, 0 of 840, does not depend on that.
* The independent check does not recompute the bootstrap intervals or the Spearman correlations; the intervals are validated by reproducing MAIN's committed intervals (gate 3) through the same code.
* Exposure noted in 1.1: about 24 lines of the second TEST event's section of `docs/S3D_EASY.md` were printed by mistake; nothing from them entered this track.

## A2. Planner's note of 2026-12-06: stage 2 of section 0 was not opened

Decided by the planner on 2026-12-06 at 13:55 CST (logged in COORDINATION.md in the same entry as the results of stage 1) and appended here at 15:00 CST. The rule of section 0 opened a stage 2 (the closed-form repairs recomputed for SAM 3D's shapes) if (i) the true shape through a closed-form scale reached a leave-one-category-out score of 5.0 or less, or (ii) S_ext_new or S_fuse_new, alone or blended at 0.75 with plane closing, came within 1.0 point of plane closing. Condition (i) was not met (7.3 against 5.0). Condition (ii) was met only by 0.75 blends, which sit near plane closing by construction; the rule did not foresee that. The planner therefore did not open stage 2 on the letter of the rule. The line continues with the anatomy of the short extents (docs/RECON_ANATOMY.md) and with stage 3 (docs/RECON_MOMENT.md), each under its own declaration.
