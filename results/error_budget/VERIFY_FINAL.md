# Independent verification of the "final no-flag default" claim (`FINAL_DEFAULTS.md`)

Verifier: separate agent, clean export of commit `5429157b` (`git archive pipeline scripts data/density`, nothing from the working tree), cluster dir `$PROJ/verify2/` (own copy, own outputs), laptop export `/tmp/v2/export`. Nothing tuned, nothing committed, nothing written under `data/`. Scripts: `pipeline/eval/verify2_*` (`run/synth/analytic/prep.sbatch`, `submit.sh`, `drift.py`, `noise.py`, `collect.py`, `analyze.py` = own metric and own paired bootstrap, `analytic_stats.py`, `synthcmp.py`, `truthcheck.py`, `gains.py`, `dropcount.py`, `gtvols.py`, `dirmedian.py`, `real.py`).

Metric (own code, not `final_stats.py`): APE = |est/truth - 1| x 100; estimate = sum of `volume_ml` over items with `volume_envelope_ml > 0`; CI = paired bootstrap over scans, 10 000 draws, seed 12345, percentile 2.5 / 97.5 of the change in median APE (negative = better). Config flags exactly as `scripts/bouchet/final_submit.sh`: F = no flags, P = `--no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2`, L = `--carve-legacy`. Truth is the benchmark's own: `mesh_vol` (watertight MF3D), `vol_gt` (non-watertight MF3D sheet volume, NV-3D); see section 3 for the one place the write-up uses a different truth.

## 0. Bottom line

* Every number in the claim table reproduces. All F, P and L outputs on the five MF3D / NV-3D sets are **bit-identical to the recorded outputs, scan by scan** (299/299 MF3D, 105/105 NV-3D x 2, 63/63 x 2), F is bit-identical across two runs on both drifted sets (0 scans differ, 105/105 and 63/63), the 18 analytic shapes are bit-identical, synth v3 (130 items) and v4 (154 items) are bit-identical, and the four real items reproduce to the printed digits.
* Two rows reproduce only under a different ground truth than the rest of the table (section 3): the MF3D drift and 5 mm rows use `vol_gt`, not `mesh_vol`. With the benchmark's own `mesh_vol` they read 4.41 / 11.70 / 10.92 and 4.90 / 5.46 / 9.39. This also explains two of the three "legacy" discrepancies.
* The suite gives **267 passed, 23 skipped, 0 failed** (twice, plus a third run with `-rs`), not 268 / 22 (section 1; environment cause, unproven which test).
* What does NOT hold up as stated: (a) synth v4 is called "one-shot held-out" but v4 was already used before the freeze for the gap / dish-fit / view-stride diagnostics (section 4.1); (b) "beats the previous default by 8-11 pp on drifted sets" compares against a default that has no drift handling; the same components were already verified as the opt-in config (refine + frac, 4.27-4.53, `VERIFY.md`) and the components added since (support-local, dish surface, view policy) add 0 +- 0.5 pp on every benchmark set (section 5); (c) "under 5 %" does not survive drift + realistic noise (8.0-8.5 %) and does not survive 1.5x drift on MF3D (5.9 %).
* Clean sets: F is slightly worse than P (+0.18 MF3D held-out, +0.20 NV-3D clean), not significant; the cause is the view policy (fuse stride 2 -> 1) on NV-3D; on MF3D view policy and support-local contribute equally (section 5).

## 1. Test suite (clean export, bare `python` = pyenv 3.10.9, `cd pipeline && python -m pytest tests -q`, `OMP_NUM_THREADS=1`, `data/` entries symlinked as in the worktree)

| run | result |
|---|---|
| #1 | 267 passed, 23 skipped, 0 failed, 281 s |
| #2 | 267 passed, 23 skipped, 0 failed, 273 s |
| #3 (`-rs`, while other agents loaded the machine) | 267 passed, 23 skipped, 0 failed, 605 s |

No failure and no flake (`test_deterministic`, `test_pose_refine` all green in all three runs). Claimed 268 / 22: one skip more here. All 23 skips are environment or data: `trimesh` missing (`tests/test_fill_voxels.py:8`, `tests/test_synth_surface.py:10`), `coacd` / `taichi` missing (`test_synth.py:190, :203`), `hard_v10` / `hard_v12` scans and cached features absent (`test_label_items.py`, `test_lift_synthetic.py`, `test_mass_step.py:124`, `test_seg3d_data.py:71`, `test_seg3d_merge.py:67`, `test_segment_v2.py:296`, `test_synth_mass_labels.py`, `test_synth_realism.py:112`, `test_volume_head.py:58,:79`). The project's own `pipeline/.venv` has trimesh: the two trimesh files then give 14 passed instead of 2 skipped (checked), so the claimed 268 / 22 came from a different interpreter / data set than bare `python`; which single test differs I could not establish (not reproduced, label: UNEXPLAINED BY ONE TEST). No test failure in either environment.

## 2. Reproduction (cluster, 2 cores, my own runs from the clean export)

Per-scan agreement with the recorded `resume_final` outputs (est compared as exact floats), my median APE next to the claimed one:

| set (subset, n) | claimed F / P / L | mine F / P / L | per-scan vs recorded (F / P / L) | verdict |
|---|---|---|---|---|
| MF3D held-out (63) | 3.37 / 3.18 / 4.86 | 3.37 / 3.18 / 4.86 | 299 of 299 identical each (all 299 scans) | REPRODUCED |
| MF3D watertight (125) | 3.08 / 2.93 / 4.07 | 3.08 / 2.93 / 4.07 | same | REPRODUCED |
| MF3D non-watertight (165) | 5.51 / 5.70 / 6.13 | 5.51 / 5.70 / 6.13 | same | REPRODUCED (not < 5 %, as stated) |
| NV-3D clean (99) | 2.17 / 1.98 / 4.38 | 2.17 / 1.98 / 4.38 | 105 of 105 each | REPRODUCED |
| NV-3D drifted (99) | 4.21 / 14.03 / 13.20 | 4.21 / 14.03 / 13.20 | 105 of 105 each; F rerun (F2) 105 of 105 identical to F | REPRODUCED |
| NV-3D drifted test half (41) | 4.81 / 13.39 / 11.80 | 4.81 / 13.39 / 11.80 | same | REPRODUCED (dev half 4.10 / 15.43 / 15.65 also identical) |
| MF3D held-out with drift (63) | 4.41 / 12.31 / 11.66 | **4.41 / 11.70 / 10.92** with `mesh_vol`; 4.41 / 12.31 / 11.66 with `vol_gt` | 63 of 63 each; F2 63 of 63 | REPRODUCED WITH CAVEAT (truth definition, section 3) |
| MF3D held-out 5 mm correlated noise (63) | 5.04 / 5.90 / 9.39 | **4.90 / 5.46 / 9.39** with `mesh_vol`; 5.04 / 5.90 / 9.39 with `vol_gt` | 63 of 63 each | REPRODUCED WITH CAVEAT (same; the "0.04 over 5 %" flips to under with `mesh_vol`) |
| analytic 2 mm | 3.68 / 3.62 / 5.56 | 3.68 / 3.62 / 5.56 | 18 of 18 each | REPRODUCED |
| analytic 5 mm-corr | 1.93 / 2.05 / 1.69 | 1.93 / 2.05 / 1.69 | 18 of 18 each | REPRODUCED (L is better than F here and 100 % < 5 % vs 78 %) |
| real scans (4 items) | 3.53 / 3.50 / 3.78 | 3.53 / 3.50 / 3.78 (signed F +11.5 +2.9 +1.1 +4.1; P +3.1 +12.0 +2.0 +3.9; L +0.1 +10.4 -3.4 -4.2) | to printed digits (laptop, `verify2_real.py`) | REPRODUCED (n = 4, cannot separate the configs) |
| synth v3 (dev), run_meal, 130 of 142 | 37.0 / 64.9 (F / P) | 36.97 / 64.93 on the same 130 | 130 of 130 identical (both rungs) | REPRODUCED |
| synth v4, 154 of 175 | 44.6 / 54.1 | 44.60 / 54.07 on the same 154 | 154 of 154 identical | REPRODUCED (not one-shot, not a clean number: sections 4.1, 4.5) |
| refine acceptance | 96-100 % drifted, 0 % clean | NV drifted 96 %, MF3D drift 100 %, clean sets 0 % (290 MF3D, 99 NV), 5 mm noise-only 0 % | | REPRODUCED (but 89 % with drift + noise, section 6) |
| `--carve-legacy` reproduces old numbers | yes | L == post-fix legacy runs `detfix/out/{mf3d,nvc,nvd}/r2_default` bit-for-bit: 299/299, 105/105, 105/105; == `resume_default` legacy 299 / 105 | | REPRODUCED (vs pre-fix `verify/out/*/default`: section 3) |

My own full metric table (truth = `mesh_vol` / `vol_gt` as in the benchmark; median signed, mean APE, p90, share under 5 %; CI = change of median APE, F vs the reference config):

| set | cfg | n | med APE | med signed | mean APE | p90 | < 5 % | F - P [95 % CI] | F - L [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| MF3D held-out | F / P / L | 63 | 3.37 / 3.18 / 4.86 | +0.79 / +1.08 / +0.96 | 7.86 / 7.90 / 9.14 | 20.9 / 20.9 / 26.6 | 63 / 65 / 51 | +0.18 [-0.30, +0.57] | -1.49 [-2.62, +0.16] |
| MF3D watertight | F / P / L | 125 | 3.08 / 2.93 / 4.07 | +0.55 / +0.68 / +0.66 | 8.03 / 8.04 / 9.37 | 20.6 / 20.6 / 26.5 | 67 / 68 / 58 | +0.15 [-0.22, +0.32] | -0.99 [-1.72, +0.09] |
| MF3D non-watertight | F / P / L | 165 | 5.51 / 5.70 / 6.13 | +4.89 / +4.96 / +4.99 | 21.10 / 21.16 / 23.69 | 41.8 / 42.5 / 46.8 | 47 / 47 / 46 | -0.20 [-0.45, +0.32] | -0.62 [-1.61, +0.36] |
| NV-3D clean | F / P / L | 99 | 2.17 / 1.98 / 4.38 | -0.98 / -0.44 / -3.27 | 4.25 / 4.15 / 6.34 | 11.0 / 10.7 / 14.4 | 78 / 79 / 59 | +0.20 [-0.04, +0.38] | -2.21 [-2.92, -1.48] |
| NV-3D drifted | F / P / L | 99 | 4.21 / 14.03 / 13.20 | -0.58 / -11.43 / -7.91 | 8.59 / 24.09 / 22.56 | 20.6 / 65.4 / 61.3 | 57 / 20 / 20 | -9.82 [-14.10, -7.71] | -8.99 [-13.28, -5.51] |
| NV-3D drifted test half | F / P / L | 41 | 4.81 / 13.39 / 11.80 | -0.20 / -7.61 / -6.27 | 7.75 / 21.07 / 19.51 | 15.2 / 52.7 / 51.0 | 51 / 17 / 20 | -8.58 [-13.61, -2.80] | -6.99 [-12.78, -2.06] |
| MF3D held-out drift (`mesh_vol`) | F / P / L | 63 | 4.41 / 11.70 / 10.92 | +1.02 / -1.29 / -0.06 | 10.36 / 15.88 / 15.86 | 20.0 / 37.5 / 34.7 | 57 / 33 / 25 | -7.29 [-11.63, -0.89] | -6.51 [-14.64, -2.16] |
| MF3D held-out 5 mm (`mesh_vol`) | F / P / L | 63 | 4.90 / 5.46 / 9.39 | +4.68 / +5.08 / +9.39 | 11.16 / 11.46 / 16.53 | 29.8 / 29.9 / 38.5 | 51 / 48 / 14 | -0.56 [-1.34, +0.68] | -4.49 [-7.19, -3.40] |
| analytic 2 mm | F / P / L | 18 | 3.68 / 3.62 / 5.56 | -3.68 / -3.62 / -5.56 | 4.27 / 4.45 / 5.84 | 8.9 / 9.2 / 11.6 | 67 / 67 / 44 | +0.06 [-0.92, +0.15] | -1.88 [-3.23, -0.17] |
| analytic 5 mm-corr | F / P / L | 18 | 1.93 / 2.05 / 1.69 | -1.93 / -2.05 / -0.12 | 2.61 / 2.78 / 2.29 | 5.2 / 5.3 / 4.5 | 78 / 89 / 100 | -0.12 [-0.54, +0.54] | +0.24 [-1.78, +1.51] |

Reading: the clean-set CIs for F - P include 0 (NV-3D clean has lower bound -0.04); the drifted-set CIs exclude 0 against both P and L; against L on clean MF3D the CI includes 0 (held-out [-2.62, +0.16], watertight [-1.72, +0.09]). "<5 %" per scan is 51-79 % on the sets where the median is under 5 %; mean APE 4.3-10.4 %; p90 11-31 %.

Inclusion (nothing silently dropped): MF3D 299 scans, 9 bowl objects have no truth -> 290 scored; NV-3D 105 scans, 6 with `truth_src == "ref"` -> 99 scored; MF3D drift / 5 mm 63 each (watertight held-out by construction). No scan errored in any of ~50 run directories (0 `error` rows, 0 NaN). One scan lost every item in F: `id-13-salad-beef-strip-1g` (1.25 mL) at 1.5x fresh drift (P and L return 2.41 mL); `final_stats.py` pairing (`keys = [k for k in ks if all((c, k) in data ...)]`, `final_stats.py:91`) would silently drop it; counted as 100 % error the median goes 4.68 -> 4.70 (section 6).

## 3. The "legacy differs from VERIFY.md" question, answered

| item | VERIFY.md / BEST_RESULTS | this claim | cause (checked per scan) |
|---|---|---|---|
| NV-3D drifted test half L | 11.85 | 11.80 | RANSAC plane fix (non-determinism before it). Pre-fix run `verify/out/nvd/default` vs my L: 53 of 105 scans differ (max 98 %, median 0.14 %), median on the test half 11.85 vs 11.80; the post-fix legacy run `detfix/out/nvd/r2_default` is bit-identical to my L (105 of 105) |
| MF3D drift L | 10.33 | 11.66 | two causes: (i) RANSAC fix: `verify/out/mf3dd/default` vs my L, 33 of 63 identical, 30 differ (max 2.27 %), median 10.33 vs 10.92, both with `mesh_vol`; (ii) **truth definition**: the write-up's 11.66 is computed against `vol_gt`; with `vol_gt` my L is 11.66 exactly |
| MF3D 5 mm L | 9.36 | 9.39 | RANSAC fix: `resume_hull/out/mf3dn5/default` vs my L: 47 of 63 identical, 16 differ (max 0.096 %), median 9.36 -> 9.39 (same under both truths) |

Truth-definition finding (a protocol inconsistency, not a code bug): `eval/real_defaults_stats.py:29-34` `truth_of(kind, g)` returns `mesh_vol` for watertight MF3D only when `kind == "mf3d"`; for `mf3dd` and `mf3dn5` it falls through to `g["vol_gt"]`. For the 63 held-out watertight objects the two differ by 0.67 % on average. Median APE under both (my runs):

| set | truth | F | P | L |
|---|---|---|---|---|
| MF3D held-out | `mesh_vol` (used) / `vol_gt` | 3.37 / 3.49 | 3.18 / 3.36 | 4.86 / 5.33 |
| MF3D drift held-out | `mesh_vol` / `vol_gt` (used) | 4.41 / 4.41 | 11.70 / 12.31 | 10.92 / 11.66 |
| MF3D 5 mm held-out | `mesh_vol` / `vol_gt` (used) | 4.90 / 5.04 | 5.46 / 5.90 | 9.39 / 9.39 |

It does not inflate F (F is 0.00-0.14 better under `mesh_vol`) but the write-up's rows are not on one truth, and the "5.04, 0.04 over" statement depends on it. Not recomputed: the CIs of those two rows under `vol_gt` (mine are under `mesh_vol`).

Also: P is not a strawman of the code: P (flags on the final code) is bit-identical to the genuine previous-default runs `resume_default/out/{mf3d,nvc}/new` (299, 105 of 105) and `resume_default2/out/*/r0_D` (299, 105, 105, 63, 63 of the same). So P really is the previous default.

## 4. Protocol audit (read from code and job history)

### 4.1 What was tuned on what

| rule | value, file:line | chosen on |
|---|---|---|
| support ring spread limit | 4 mm fixed, `mask_evidence.py:34` (`MAX_SPREAD`) | devA stage: NV-3D drifted dev 58, MF3D drifted dev 62-67 (keys files contain 0 held-out keys), jobs 32932402-32932740 (04:08-04:11 Nov 11, `resume_final/devA`); formerly scaled with sigma |
| per-view agreement cap | 1 mm, `mask_evidence.py:38` (`MAX_VIEW_SD`); described as a priori ("volume needs ~1 mm") with separation 0.04-0.1 mm clean vs 1.3-8.6 mm drifted measured on dev | NV drifted dev; **fails on real scan 212836** (2.2 / 2.67 mm) and was not retuned |
| lift significance | 2 standard errors, `mask_evidence.py:38` (`LIFT_Z`), 30 px per view | a priori |
| dish surface band / fit | `dish_surface.py:24-30`: 3 cm outer, 4 mm inner band (`NEAR_M, INNER_M`), 2-60 mm height (`H_LO, H_HI`), >= 50 % dish share, >= 500 points, residual <= 4 mm, one-sided 1 / 3 sigma, order gain 0.8 (the "14 cm" in the brief does not appear anywhere in the file) | synth v3 (development) and **after seeing the two real scans** for the flat default (admitted in `FINAL_DEFAULTS.md` 3.4); the `flat` vs `surface` choice is decided on v3 + real. The dish surface never fires on MF3D / NV-3D (0 % `status ok` on 290 + 99 clean scans; 1-2 % at 1.5x drift), so no benchmark set tests it |
| view policy | `run_meal.py:81` `STEP_MAX_DEG = 3.0`, `CONF_MIN_KEEP = 0.25` | step distributions of real phone scans (0.2-1.5 deg) vs orbit scans (12-17 deg); any value in 1.6-12 gives the same decisions. The devB comparison (stride 2 vs 1) used 33 MF3D keys (**5 of them held-out**) and 27 NV-3D clean keys (**8 in the drifted test half**) (`resume_final/devB/data/keys_*.txt`, jobs 32933141-32934695) |
| refine acceptance | `pose_refine.py:276-279, :320`: `min_gain_food 0.10`, `min_gain_all 0.03`, `min_gain_sil 0.0` (old depth rule `min_gain 0.30`); docstring (`pose_refine.py:283-284`): set on clean NV-3D + MF3D dev halves | my margins (F config, `verify2_gains.py`): clean sets max `gain_food` 0.008 (NV) / 0.014 (MF3D) vs threshold 0.10; drifted min accepted 0.137 (MF3D), 0.172 (NV); refused drifted scans reach `gain_food` 0.133 (NV) just above threshold. With 5 mm noise + drift accepted 89 % (accepted min 0.100, refused max 0.089) |
| refine kwargs | `run_meal.py:57` `POSE_REFINE_DEFAULT_KW` (masks, raw, stride 2, win 5, object rule) | `resume_pose` family; that round (about 40 NV-3D output dirs) was run on all 105 keys including the test half (`VERIFY.md` section 2) |

Job-history audit (output dirs per project, directories = configurations, counted by held-out key membership; excludes my own and the earlier verifier's runs):
* MF3D held-out keys appear in about 100 developer output dirs (`resume_hull` 26, `resume_default2` 36, `resume_final` 12, `resume_gate` 8, `resume_carve` 6, `resume_pose` 4, `resume_pose2` 4, `resume_default` 2, `detfix` 2, `pipeline_posecorr` 2); NV-3D test-half keys in about 97 (`resume_pose` 40, `resume_hull` 17, `resume_default2` 16, `resume_carve` 12, `resume_final` 8, others 4). Those earlier dirs belong to the carve-stack / refine / hull-excess work (the P state, previously verified in `VERIFY.md`), not to the final changes.
* After the final components existed (`mask_evidence.py` edited 04:10, `dish_surface.py` 04:36, `run_meal.py` 05:01 on Nov 11) there is **no cluster evaluation on any held-out key until the final run at 09:33** (`sacct`: devA / devB 04:08-04:28 on dev keys, then smoke 32964497-509 and the full runs 32965443+). So the F rows on MF3D held-out, NV-3D test half and MF3D drift were evaluated once with the frozen code. Exceptions: the 5 + 8 devB keys above, and the 96-100 %-style decisions inherited from the earlier refine round.
* **synth v4 was not touched only once.** Before the freeze v4 was used for: the harness-versus-run_meal gap decomposition (`resume_synthstack/out/gap_v4`, 12 variants incl. `V1_fuse`, `V6_dishfit`, `C5_dishfit_runmeal`, jobs 32917723-32920613, 02:19-02:33 Nov 11, tables in `results/error_budget/synth_stack/gap_tables.md`, v4 n = 152 and pooled v3+v4 n = 280), two dish-fit jobs `sstack_dish_v4` 32919676 and `sstack_dish2_v4` 32920031, a SAM run `sstack_sam_v4`, and an R0-state run `resume_default2/out/synth_v4` (50 scenes, 03:22). The view-stride and dish-fit ideas that became B1 / B2 were measured on v4 before they were implemented. The v4 number (44.6) is therefore not a one-shot held-out number for the decisions "stride 1" and "fit a dish surface"; the constants themselves were set on v3.
* Real scans informed the flat-dish default (own admission), so they are not held out for it.

### 4.2 Fallbacks per set (F config; refine accepted %, support-local fallback % of the largest item, support-local lift actually applied (dz > 0) %, dish `ok` %)

| set | n | refine | S fallback | S applied | dish ok |
|---|---|---|---|---|---|
| MF3D (290) | 290 | 0 | 0 | 39 | 0 |
| NV-3D clean | 99 | 0 | 0 | 28 | 0 |
| NV-3D drifted | 99 | 96 | 3 | 12 | 0 |
| MF3D drift held-out | 63 | 100 | 2 | 11 | 0 |
| MF3D 5 mm held-out | 63 | 0 | 40 | 16 | 0 |
| NV-3D 5 mm (mine) | 99 | 0 | 29 | 29 | 0 |
| NV-3D 5 mm + drift (mine) | 99 | 89 | 41 | 19 | 0 |
| MF3D 5 mm + drift (mine) | 63 | 89 | 51 | 13 | 0 |
| analytic 5 mm-corr | 18 | n/a | 44 (8 of 18) | n/a | n/a |

Results on fallback scans equal P exactly where they should: on the 176 MF3D and 71 NV-3D clean scans where refine is refused, support-local lift is 0 and the dish is not used, F equals `Pv` (P + view policy) and equals `Fr` (F without refine) bit-for-bit (max relative difference 0 %). That is the design working; but it also shows the refusals are the only path by which F equals P on clean data, and that support-local applies a lift on 28-39 % of clean scans (small dz), so F != P on those sets even before the view policy.

### 4.3 `--carve-legacy` and the historical callers
`--carve-legacy` reproduces the original legacy outputs bit-for-bit against every post-RANSAC-fix legacy run (section 3). Callers: of the 70 files that invoke `run_meal` or `mf3d_e2e_run` (textual grep, not executed), the following carry no legacy / off pin or explicit stride flag and therefore now run the new default: `eval/errbudget_real_gate.py`, `eval/mf3d_naming_exp.py`, `eval/pose_refine_diag.py`, `eval/synth_hidden_single.py`, `eval/synthlearn_run_meal.py`, `eval/underside_dump.py`, `synth/evaluate.py`, `scripts/bouchet/demo.sbatch`, `scripts/bouchet/real_meal.sbatch` (reporters such as `final_stats.py`, `mf3d_e2e_report.py`, `mf3d_adaptive_report.py` only read). 56 files contain a pin token; the claim "about 35" is an undercount of what is pinned but I did not verify one by one that each pin is complete (a file with one token may leave a second call unpinned).

### 4.4 Runtime (cluster, 2 cores on shared nodes, median s per scan; the nodes were busy, treat as +-30 %)
MF3D F 63 / P 5 / L 5 (12-13x); NV-3D clean F 62 / P 4 / L 5 (15x; the write-up says 32-37 s, mine is slower on clean NV-3D because clean scans pay the refinement attempt and the nodes were shared); drifted sets F 33-39 / P 5-6; fresh-drift sets F 38-62; with `Fr` (no refine) 8 s, `Pv` 7 s, so refinement is about 55 s of the 63. Laptop single core, real scans: F 255 / 316 s, P 48 / 47, L 36 / 33 (machine loaded by other agents' tests; claimed 178 / 198, 26 / 16).

### 4.5 Synth: how unmatched items are treated, and what that does
`final_stats.py:159` restricts every rung to items matched in ALL rungs (`keys = [k for k in keys_all if all(k in est[n] for n in names)]`): unmatched GT items are dropped from the median, not counted. v3: 142 GT items, 130 matched in all rungs; v4: 175 GT items, 154 matched. Dropping flatters the absolute level and slightly the comparison: my numbers

| set | rung | matched | median APE matched | unmatched counted as 100 % (all GT items) | share APE < 5 % (all GT items) | scene total-volume median abs error | mean signed scene total |
|---|---|---|---|---|---|---|---|
| v3 | R0 (P) | 132 of 142 | 62.9 | 67.3 | 3.5 % | 62.6 % | +47.4 % |
| v3 | R2 (F) | 135 of 142 | 36.7 | 42.4 | 8.5 % | 46.9 % | +25.2 % |
| v4 | R0 (P) | 154 of 175 | 54.1 | 58.2 | 1.7 % | 30.3 % | +64.1 % |
| v4 | R2 (F) | 162 of 175 | 45.8 | 48.8 | 2.9 % | 23.2 % | +35.1 % |

On the pairs matched in both rungs: v3 R2 vs R0 -27.5 [-37.8, -7.3] (131 items), v4 -9.5 [-17.1, -1.2] (154 items), scene-clustered bootstrap. So F is better than P on synth by a significant margin, but the absolute level (43-49 % median, 3-9 % of items under 5 %, scene totals 23-47 % off, F still over-estimating scene totals by 25-35 % on average) is far from the 5 % target; counting unmatched items costs 5-6 pp.

## 5. Attribution of the clean-set regression (one-at-a-time, paired, same scans)

Configs: `Pv` = P + view policy; `Ps` = P + support-local; `Fr` = F - refine; `Fv` = F - view policy (stride 2 / conf 2); `Fs` = F - support-local; `Fd` = F - dish surface (identical to F on every scan, the dish never fires). Median APE and change vs P [CI] (full paired table: local `/tmp/v2/analysis.md`, regenerate with `verify2_analyze.py`). Scan-for-scan checks (`verify2_pair.py`): `Fr` = F on 299 of 299 MF3D and 105 of 105 NV scans, `Fd` = F on 63 and 105 of 105, `Fv` = `Ps` and `Fs` = `Pv` on 299 of 299 and 105 of 105 (exact, so the effects are strictly separable: refine and dish do nothing on clean data, view policy and support-local act independently):

| set | P | Pv | Ps | Fr | Fv | Fs | F |
|---|---|---|---|---|---|---|---|
| MF3D held-out 63 | 3.18 | 3.43 (+0.25 [-0.25, +0.57]) | 3.36 (+0.18 [-0.28, +0.58]) | 3.37 | 3.36 | 3.43 | 3.37 (+0.18 [-0.30, +0.57]) |
| MF3D watertight 125 | 2.93 | 3.08 (+0.15 [-0.34, +0.39]) | 3.02 (+0.08 [-0.06, +0.30]) | 3.08 | 3.02 | 3.08 | 3.08 |
| MF3D non-watertight 165 | 5.70 | 5.56 | 5.41 | 5.51 | 5.41 | 5.56 | 5.51 |
| NV-3D clean 99 | 1.98 | **2.17** (+0.20 [-0.03, +0.39]) | 2.00 (+0.02 [0.00, +0.17]) | 2.17 | 2.00 | 2.17 | 2.17 (+0.20 [-0.04, +0.38]) |

* Refine is inert on clean sets: `Fr` equals F on every scan (CI [0.00, 0.00] on the paired difference); refusal 100 %.
* NV-3D clean: the +0.20 is the **view policy** (fuse stride 2 -> 1): `Pv` = 2.17 = F; `Fv` = 2.00 ~ P. Support-local adds nothing (`Ps` 2.00).
* MF3D held-out / 125: view policy (+0.25 / +0.15) and support-local (+0.18 / +0.08) contribute about equally and are not additive (F +0.18 / +0.15); both are inside the CI.
* Significance: none of the clean-set differences is significant (every CI includes 0; the NV-3D one by 0.04 at the F-vs-P test, 0.03 at `Pv`). The honest reading: the new default costs about 0.2 pp median APE on clean orbit data, plausibly real, not proven.

Also, on drifted sets A (= F with dish off and stride 2 / conf 2) equals F in the write-up (-0.0 [-0.4, +0.6]), and F's drifted numbers (4.21 / 4.81 / 4.41) are within about 0.3 pp of the earlier verified opt-in "refine + frac" configuration (NV-3D drifted 4.27 before / 4.09 after the plane fix, test half 4.41, MF3D drift 4.53; `VERIFY.md`): the 8-11 pp gain over P is the pose refinement that was already verified, the components added since contribute nothing measurable on the benchmarks (their case rests on synth v3 and two real scans).

## 6. Robustness the claim had not faced (new evaluations, reported as they came out; truth = benchmark truth, `mesh_vol` for MF3D)

Generator: `eval/verify2_drift.py`, the same `nv3d_drift.drift` (4-21 mm RMS target law, `synth.lidar.perturb_poses`), seed = `crc32(key#1)` instead of `crc32(key)` (the original realisation for NV-3D and, via `mf3d_drift_gen.sbatch`, for MF3D is seeded `crc32(key)`, `nv3d_drift.py`), and for the second pair target RMS x 1.5. Realised RMS translation drift (p10 / p50 / p90 mm): NV fresh 6.4 / 13.1 / 19.4, NV 1.5x 9.6 / 19.7 / 29.1; MF3D fresh 6.0 / 12.2 / 19.1, MF3D 1.5x 9.0 / 18.3 / 28.6. Same depth, masks, GT.

| set | cfg | n | med APE | mean APE | p90 | < 5 % | F - P [95 % CI] | F - L [95 % CI] |
|---|---|---|---|---|---|---|---|---|
| NV-3D, fresh drift draw (all 99) | F / P / L | 99 | **4.06** / 18.94 / 16.95 | 6.61 / 27.03 / 24.54 | 15.1 / 70.4 / 57.4 | 63 / 17 / 20 | -14.87 [-20.98, -8.97] | -12.89 [-16.88, -8.47] |
| NV-3D fresh, test half (41) | F | 41 | 4.44 | 5.51 | 13.6 | 63 | | |
| NV-3D, fresh draw x 1.5 (all 99; F lost 1 scan) | F / P / L | 98 | **4.68** / 28.88 / 22.35 | 10.97 / 37.13 / 34.03 | 31.3 / 92.2 / 86.4 | 53 / 11 / 10 | -24.20 [-30.12, -17.08] | -17.67 [-23.40, -12.40] |
| NV-3D 1.5x, test half (41) | F | 41 | 4.56 | 7.80 | 17.2 | 59 | | |
| MF3D held-out, fresh draw | F / P / L | 63 | **3.09** / 11.78 / 10.38 | 8.01 / 15.02 / 14.79 | 19.4 / 35.8 / 29.6 | 57 / 27 / 22 | -8.69 [-12.79, -4.53] | -7.29 [-11.48, -4.42] |
| MF3D held-out, fresh draw x 1.5 | F / P / L | 63 | **5.91** / 18.21 / 16.08 | 9.35 / 21.32 / 21.42 | 19.3 / 51.8 / 49.2 | 46 / 21 / 17 | -12.30 [-17.42, -5.38] | -10.17 [-17.87, -4.81] |

With `vol_gt` truth the MF3D rows read 3.63 and 6.04. Refine accepted: 97 % (NV fresh and 1.5x), 100 % (MF3D fresh and 1.5x); the refused NV scans are the failures (median APE 25.8 % fresh, 23.2 % at 1.5x on 3 scans each). One scan lost every item in F at 1.5x (the 1.25 mL strip); counted as 100 % the NV 1.5x median is 4.70.
Answer: "under 5 %" survives a fresh independent draw (NV 4.06, MF3D 3.09) and 1.5x drift on NV-3D (4.68; 53 % of scans under 5 %, p90 31 %) but **not 1.5x drift on MF3D (5.91)**. Caveat: the fresh draw comes from the same generator family the acceptance rule and constants were tuned on, so it is not an independent drift model.

Depth noise (F, P, L), 5 mm correlated noise. MF3D = the existing held-out `mf3d_n5` renders (80 % correlated variance); NV-3D = **my approximation**: correlated noise (3 px Gaussian-filtered, `hull_noise` model) added to the existing 2 mm depth so that the total std is 5 mm (correlated share 0.67, `verify2_noise.py`); drift = the original seeding (`crc32(key)`, identical to `scans_dd` / `mf3d_dd` law).

| set | cfg | n | med APE | mean APE | p90 | < 5 % | F - P [95 % CI] | F - L [95 % CI] |
|---|---|---|---|---|---|---|---|---|
| NV-3D 5 mm, no drift (new) | F / P / L | 99 | 4.85 / 5.13 / 10.62 | 7.16 / 7.63 / 12.26 | 16.4 / 17.3 / 22.4 | 53 / 48 / 19 | -0.27 [-0.93, +0.81] | -5.76 [-7.31, -4.25] |
| **NV-3D 5 mm + drift** | F / P / L | 99 | **8.48** / 15.10 / 10.35 | 12.47 / 23.30 / 20.44 | 26.6 / 60.7 / 54.7 | 33 / 16 / 19 | -6.62 [-9.92, -2.32] | -1.87 [-6.85, +0.26] |
| NV-3D 5 mm + drift, test half | F / P / L | 41 | 8.23 / 14.59 / 10.21 | 11.08 / 20.36 / 17.61 | 25.8 | 32 | -6.36 [-11.42, -0.99] | -1.98 [-9.82, +3.25] |
| MF3D held-out 5 mm, no drift | F / P / L | 63 | 4.90 / 5.46 / 9.39 | 11.16 / 11.46 / 16.53 | 29.8 / 29.9 / 38.5 | 51 / 48 / 14 | -0.56 [-1.34, +0.68] | -4.49 [-7.19, -3.40] |
| **MF3D held-out 5 mm + drift** | F / P / L | 63 | **8.04** / 11.66 / 9.05 | 13.47 / 16.05 / 15.28 | 30.7 / 34.4 / 35.6 | 32 / 25 / 30 | -3.61 [-9.34, +0.34] | -1.01 [-3.60, +3.17] |

Drift + realistic noise is the realistic phone case and it breaks the claim: F is 8.0-8.5 % median APE (32-33 % of scans under 5 %, p90 27-31 %), refine acceptance drops to 89 % and the support-local fallback rises to 41-51 %. F still beats P significantly on NV-3D (-6.6 [-9.9, -2.3]) and borderline on MF3D (-3.6 [-9.3, +0.3]), but is **not significantly better than the legacy default** (-1.9 [-6.9, +0.3], -1.0 [-3.6, +3.2]). Noise alone (no drift) is fine: F 4.85 / 4.90, essentially P.

## 7. Verdict per row

| row | claimed | mine | verdict |
|---|---|---|---|
| MF3D held-out 63 | 3.37 (P 3.18, L 4.86) | 3.37 (3.18, 4.86), bit-identical | REPRODUCED; F - P +0.18 [-0.30, +0.57], F - L [-2.62, +0.16] (not significant) |
| MF3D watertight 125 | 3.08 | 3.08 | REPRODUCED (62 of the 125 are the hull-fit set, in-sample) |
| MF3D non-watertight 165 | 5.51 | 5.51 | REPRODUCED (not < 5 %) |
| NV-3D clean 99 | 2.17 | 2.17 | REPRODUCED; slightly worse than P (+0.20 [-0.04, +0.38]) |
| NV-3D drifted 99 | 4.21 | 4.21 (two runs identical) | REPRODUCED |
| NV-3D drifted test half 41 | 4.81 | 4.81 | REPRODUCED |
| MF3D held-out with drift | 4.41 (P 12.31, L 11.66) | 4.41 (11.70, 10.92) on `mesh_vol`; claimed P / L need `vol_gt` | REPRODUCED WITH CAVEAT |
| MF3D 5 mm correlated noise | 5.04 (P 5.90, L 9.39) | 4.90 (5.46, 9.39) on `mesh_vol`; claimed needs `vol_gt` | REPRODUCED WITH CAVEAT |
| analytic 2 mm / 5 mm-corr | 3.68 / 1.93 | 3.68 / 1.93, 18 of 18 identical | REPRODUCED (F worse than L at 5 mm: 1.93 vs 1.69, 78 % vs 100 % under 5 %) |
| real scans (4 items) | 3.53 | 3.53 | REPRODUCED; n = 4, not evidence (F worse on the kiwi in 212836: +11.5 vs +3.1) |
| synth v3 dev | 37.0 vs 64.9 (130 of 142) | 36.97 vs 64.93 identical; 42.4 vs 67.3 with unmatched at 100 % | REPRODUCED WITH CAVEAT (matched-only; scene totals 47 % / 63 % off) |
| synth v4 | 44.6 vs 54.1 (154 of 175) | 44.60 vs 54.07 identical; 48.8 vs 58.2 with unmatched at 100 % | REPRODUCED WITH CAVEAT (v4 used in dev diagnostics, not one-shot) |
| refine acceptance | 96-100 % drifted, 0 % clean | 96 / 100 / 97 / 100 % drifted, 0 % clean | REPRODUCED (89 % with drift + noise) |
| suite 268 / 22 | 268 passed 22 skipped | 267 passed 23 skipped, 0 failed, x3 | NOT REPRODUCED (one skip; environment) |
| `--carve-legacy` reproduces old | yes | bit-identical to post-fix legacy runs; pre-fix differences explained by the plane fix and the truth definition | REPRODUCED |
| about 35 callers pinned | 35 | 56 files carry a pin; 9 invoking files carry none (section 4.3) | REPRODUCED WITH CAVEAT (not exhaustively checked) |
| runtime (7-10x) | F 62 s vs P 4.3 s | 63 vs 5 s MF3D; 62 vs 4 s NV-3D clean | REPRODUCED (12-15x) |

## 8. Protocol weaknesses, ranked by how much they could inflate the result

1. **Simulator-only evidence and four real items.** Oracle masks, simulated depth and poses on every benchmark; the real result (n = 4 items, mass-derived GT) cannot separate F, P and L (3.53 / 3.50 / 3.78) and F is worse on the 212836 kiwi (+11.5 vs +3.1). The 1 mm view-agreement cap fails on that scan and the dish path, chosen after seeing it, carries the result. Any real-world claim is unsupported.
2. **Drift + realistic noise (never run before) gives 8.0-8.5 %**, and F is not significantly better than the legacy default there; 1.5x drift gives 5.9 % on MF3D. The "under 5 % on drifted sets" statement holds only for the exact drift family, noise level (2 mm iid) and magnitude it was tuned on.
3. **The drifted headline is the old refine, against a baseline with no drift handling.** F equals the previously verified opt-in refine + frac (4.2-4.5); the support-local, dish and view-policy additions are worth 0 +- 0.5 on every benchmark, so the "-8 to -11 pp" comes from comparing against a default that skips refinement. The comparison that matters (F vs refine-only) was not presented.
4. **Synth v4 presented as one-shot held-out** although v4 supplied the gap / dish-fit / stride diagnostics that motivated B1 / B2 (jobs above). Plus matched-only medians (5-6 pp flattering) and absolute levels of 43-49 % (3-9 % of items under 5 %).
5. **Truth inconsistency** (`vol_gt` vs `mesh_vol`) across rows, 0.67 % mean difference, up to 0.6 pp in a median (the "0.04 over" row).
6. **Medians hide tails**: < 5 % per scan 51-79 %, p90 11-31 %, mean APE up to 10 %; refused-refine scans keep 23-26 % median error; one F scan lost all items.
7. **Dev / held-out leakage is small but nonzero**: 5 held-out MF3D and 8 NV test-half scans were in the view-policy comparison; the refine acceptance thresholds and constants come from a round that saw the NV test half (inherited, `VERIFY.md`); the MF3D hull constant is fit on 62 of the 125 watertight scans (in-sample for the 125 row); the NV split is by item, not category.
8. **Fresh-draw test is in-family**: same generator, tuned thresholds; not an independent drift model.
9. **Components untested on the benchmarks**: the dish surface fires on 0 % of MF3D / NV-3D scans; its only evidence is synth v3 (dev) and two real scans (informed the default).
10. Clean-set cost (+0.2 pp, view policy) and runtime (12-15x) are real but small.

## 9. What is safe to claim in a thesis, and what is not

Safe (reproduced bit-for-bit, held-out where stated, own CIs):
* "In simulation with ground-truth masks and 2 mm depth noise, the default pipeline has median APE 2.17 % on NV-3D (n = 99) and 3.37 % on MF3D held-out categories (n = 63); on clean data it is statistically indistinguishable from the previous carve-stack default (F - P +0.20 [-0.04, +0.38] and +0.18 [-0.30, +0.57]) and 0.2 pp worse in the point estimate, due to the fuse stride."
* "With simulated pose drift (4-21 mm RMS, one draw per scan), pose refinement brings median APE from 13.2-14.0 % to 4.2 % on NV-3D (n = 99, test half 4.81 % n = 41) and from 11.7 % to 4.4 % on MF3D held-out (n = 63); the improvement is significant (CIs exclude 0); it is the pose refinement that does this."
* "The result held on an independent draw of the same drift family (NV 4.06 %, MF3D 3.09 %) and at 1.5x magnitude on NV-3D (4.68 %), but not at 1.5x on MF3D (5.91 %), and not with drift plus 5 mm correlated noise (8.0-8.5 %; not significantly better than the legacy default there)."
* "`--carve-legacy` reproduces the earlier results exactly; run-to-run is deterministic (0 differing scans in two runs on the drifted sets)."
* "On synthetic multi-item plate / bowl scenes the new default halves the previous default's median item error (v3 dev 64.9 -> 37.0, v4 54.1 -> 44.6, both significant) but remains 43-49 % when unmatched items are counted, 23-47 % at scene level."

Not safe:
* Any statement about real scans (4 items, indistinguishable F / P / L, F worse on one kiwi, view-agreement cap fails on one real scan).
* "Under 5 %" as a per-scan or general claim (51-79 % of scans under 5 % on the sets where the median is), or for drift + noise, or for MF3D at 1.5x drift, or for non-watertight MF3D (5.5 %, sheet truth).
* "Held-out one-shot" for synth v4; "held out" for the MF3D 125 / NV-3D all-99 sets (include development scans).
* Credit to support-local, the dish surface or the view policy for any benchmark improvement (0 +- 0.5 pp); the dish surface is only validated on synth and two real scans.
* The 5.04 / 12.31 / 11.66 rows without stating the `vol_gt` truth; "268 passed / 22 skipped" without stating the interpreter.

## 10. Jobs, files, what was not done

Jobs (all COMPLETED, own dir `$PROJ/verify2/`, ids in `verify2/jobs.txt`): MF3D / NV / drift / 5 mm F-P-L 32978532-45, 32978597; F reruns 32978598-99; ablations 32978600-12; prep (new scan sets) 32978613; robustness F 32978614-20, P 32978621-27, L 32978628-30, 32978710-12, 32978714; synth v3 / v4 32978715-16; analytic 32978717. Local: tests in `/tmp/v2/test_run{1,2,3_rs}.log`, real scans `/tmp/v2/real_out.json`, per-scan CSV `$PROJ/verify2/csv/all.csv` (6 088 rows) and `/tmp/v2/all.csv`, full tables `/tmp/v2/analysis.md`.

Not done / not verified: SAM-mask synth row (R2sam), rungs R1 / R1b / R3 and the SAM-3 ablations; the CIs of the MF3D drift and 5 mm rows under `vol_gt`; per-scan agreement of the ablation runs (no recorded counterparts); the exact test that accounts for 268 vs 267; whether every one of the 56 pinned callers is pinned at every call site; the NV-3D 5 mm renders are an approximation (correlated share 0.67, not 0.8; not a re-render); the interaction of drift with `--carve-legacy` on the fresh sets is reported but not analysed further; refine-only on the drifted sets (the comparator in weakness 3) was taken from `VERIFY.md`, not re-run.
