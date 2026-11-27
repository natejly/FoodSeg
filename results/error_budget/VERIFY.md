# Independent verification of the "AC + frac (+ pose refine) < 5 % median APE" claim

Verifier: separate agent, commit `88aab05a` (worktree `resume-precrash`), nothing tuned, nothing committed. Cluster dir `$PROJ/verify/` (copy of the worktree, own outputs); scripts `pipeline/eval/verify_*`
(`verify_run.sbatch`, `verify_collect.py`, `verify_analyze.py` = own metric and own paired bootstrap, `verify_refit.py`, `verify_det.py`, `verify_o3d_seed.py`, `verify_oldcmp.py`).
Metric: APE = |est/GT - 1|; IQR is of the signed error; CI = paired bootstrap over scans (10k, seed 12345) of the change in median APE. Estimate = sum of item volumes with envelope > 0 (the benchmark's definition).

## 1. Tests (laptop, `OMP_NUM_THREADS=1`, nothing else running)

| run | result |
|---|---|
| `cd pipeline && python -m pytest tests -q` #1 | **238 passed, 22 skipped, 1 failed** (`test_pose_refine.py::test_deterministic`), 152 s |
| same, #2 | **238 passed, 22 skipped, 1 failed** (same test), 154 s |
| `.venv/bin/python -m pytest tests/test_fill_voxels.py tests/test_hull_excess.py tests/test_carve_fixes.py` | 15 passed |
| `test_deterministic` alone x10 | **3 of 10 failed** (no pytest-randomly installed, so no order variants exist) |
| `test_refine_recovers_drift` + `test_anchor_removes_injected_drift` alone x10 | 10/10 passed (and passed in both full runs) |

`test_deterministic` is a **real nondeterminism, not load**: `foodscan/volume.py:84-86` calls `o3d.utility.random.seed(seed)` then `pcd.segment_plane(...)`; Open3D 0.20 `segment_plane` still returns different planes
for identically seeded calls (`verify_o3d_seed.py`: 2 distinct coarse planes in 40 seeded calls; `verify_det.py`: identical input point pool, coarse-plane-dependent plane differs in 2 of 12 runs by ~1e-4, poses differ up to 1.6e-4 m).
So the "seeded plane fit" made the default only mostly deterministic. The two other tests named in the brief did not fail in 12 runs each here (they probably fail under load/with a bad plane draw; not reproduced).
Consequence for the numbers: clean sets were bit-identical to the recorded runs (below); on drifted sets a few scans differ between reruns (section 3), medians do not move.

## 2. Leakage / protocol audit (read from code and data)

* **Fit inputs.** `pipeline/eval/hull_fit.py:pool` takes `mf3d.csv` rows with `watertight==1 & dev==1` (62 keys) plus `analytic.csv` set F (35 procedural shapes) and nothing else; `dev` = (all 125 keys minus `keys_mf3d_heldout.txt`), `eval/hull_collect.py:87-89`.
  Features come from the hull grid and cameras only (`foodscan/hull_excess.py:171-192`), no GT, no NV-3D, no held-out key. **Recomputed fit (`verify_refit.py`, own code): delta 1.1891 on the author's grid (identical), 1.179 on a 10x finer grid (cost equal to 5 digits); C: 1.5585.** Shipped json = 1.18913 / 1.55847. Fit-set categories and held-out categories are disjoint (36 vs 36, overlap 0).
  Caveat: with MF3D dev only the constant is 1.33 (AC); the analytic F shapes pull it to 1.19 (see 4a: the result depends on that pooling).
* **Split.** Held-out = odd-index categories of the sorted unique categories of the 125 watertight objects (`eval/errbudget_ladder_report.py:95-103`); mechanical, not result-dependent, so it cannot have been picked after seeing frac results. Git cannot date the rule (it first appears in the crash-snapshot commit `168aa3d2`, 2026-11-10; the cluster key list was written before today's runs).
  Weakness already documented in `parts/history.md` B1.1: different earlier experiments used different category sets, 35/72 categories flip side between the 104-cat and 72-cat splits, and 5 categories were dev for the 0.7 mm shell / carve-margin sweep but are in this held-out 63. That contaminates the **default** baseline in the default's favour, not frac.
* **Printing the held-out clearance percentiles.** Could not have set the constant: the constant is reproduced exactly from dev+F alone; the printed held-out clearance (1.51 mm) is larger than dev (1.25) and the shipped delta (1.19) is below even the dev-only fit (1.33). Selection of the feature `fp_mm` came from looking at dev, and the author discloses that look was not blind (unverifiable).
* **Pose refine tuning vs test.** NV-3D split = `crc32(key) % 2` (by item, **not** by category: 24 of 41 test items belong to a category that also occurs in dev, 11 shared categories). Cluster job audit (key membership of every output dir):
  `resume_pose2/out/vol/{d_*,df_*,dr_*}` (all tuning of the final setting) contain **only the 61 dev keys**; final runs `F_clean, F_dd, F_mf, F_mfdd` cover all keys; `m_dd_dep/off` (MF3D drift, default and depth-only variants only) ran on the MF3D keys before the final setting.
  BUT `resume_pose/out/vol/` has ~40 earlier variants (window sizes, raw/stride, sensitivities, `v_*`, `s_*`, `d_*`, `f*`) run on **all 105 keys including the 44 test keys**, and POSE_REFINE.md reports the test half for the depth-only setting (7.91), so the test half was visible for the earlier family. Choice of raw/stride 2/win 5 came from that round (pose-only runs on dev). "Evaluated once" holds for the final setting's volume run, not for the test half in general. MF3D-drift: only default/depth-only seen before.
* **Acceptance thresholds** (`pose_refine.py:279-290`: `min_gain_food 0.10, min_gain_all 0.03, min_gain_sil 0.0`; `min_gain 0.30` for the old depth rule) were set on clean NV-3D + MF3D **dev** halves; the author printed the clean test distribution when choosing 0.30 (POSE_REFINE.md:68). My re-run (`ver_pr_default`, refine on clean data): **0 accepted of 125 MF3D watertight, 0/63 held-out, 0/99 and 0/105 NV-3D, and 0/299 MF3D-wide gain_food max 0.014** (NV clean max 0.008; test half 0.008, dev 0.006) versus threshold 0.10 and drifted min 0.114 (test) / -0.115 (dev). So clean 0 % is a 7-10x margin, not razor-edge, but it is a calibration on the same simulator (clean sets are in-sample for "0 % accepted").
  By contrast the drifted side is close: lowest accepted test-half gain 0.114 vs threshold 0.10, and 3 of 61 dev scans refused. Real scans: both accepted and 10-24 % worse (author's own result, not rerun here).
* **Inclusion rules** (`hull_collect.py:35-45`, inherited, not chosen for this claim): MF3D drops 9 bowl objects (299 -> 290); 125 watertight use mesh volume, the other 165 use sheet volume; NV-3D drops 6 scans with `truth_src == "ref"` (open meshes, hull-derived GT, 105 -> 99). Scans with errors / no item were silently skipped by the collector, but in my runs **all runs completed (status ok for 299/105/105/299 in every configuration, no NaN)**, so no silent drop affects these numbers. Full-set numbers with no exclusion are in section 3. Oracle names and GT masks are used (segmentation is not in the loop); depth is simulated (sigma 2 mm), poses synthetic: this is a simulator benchmark.
* **Default-numbers change check.** Default config on commit `a1bad820` (before deterministic cloud order, seeded plane fit, food-centred gate) re-run on the cluster vs HEAD (`verify_oldcmp.py`): **MF3D watertight 125 identical 125/125, NV-3D 99 identical 99/99** (4.073 / 4.385 both), held-out 63 4.860 both. Those changes are inert on clean sets.
* GT notes: NV-3D GT volume is mass/density-derived (meshes scaled), MF3D GT is mesh volume (watertight) or sheet volume.

## 3. Reproduction (cluster, my re-runs from the clean commit; jobs 32909359-81, 32909703-04, 32909752-53)

Per-scan agreement with the author's recorded runs: MF3D default/AC+frac 299/299 bit-identical (per-item lists too); NV-3D clean default and AC+frac 105/105 bit-identical; NV-3D drifted: default 104/105 identical (1 scan differs 5.6 %), refine-only 105/105, refine+AC+frac 103/105 (differ <= 1.1e-3); MF3D drift: default 297/299, refine-only 294/299 (max 3e-3), refine+AC+frac 299/299. Run-to-run (my two refine runs): NV refine-only 105/105 identical, NV refine+AC+frac 103/105, MF3D-drift 297-298/299, differences <= 1e-3.

| set (n) | claimed default -> claimed config | mine | IQR (signed) / <5 % / mean APE / p90 (mine, config) | CI of change (mine; claimed) | verdict |
|---|---|---|---|---|---|
| MF3D held-out (63) | 4.86 -> 3.18 | 4.86 -> 3.18 | 12.4 / 65 % / 7.90 / 20.9 | [-2.92, +0.10]; [-2.85, +0.12] | REPRODUCED WITH CAVEAT: CI includes 0; IQR 12.4 pp |
| NV-3D clean (99) | 4.38 -> 1.98 | 4.38 -> 1.98 | 3.6 / 79 % / 4.15 / 10.7 | [-3.09, -1.64]; same | REPRODUCED (cross-dataset, never fitted) |
| MF3D watertight (125) | 4.07 -> 2.93 | 4.07 -> 2.93 | 9.3 / 68 % / 8.04 / 20.6 | [-1.86, +0.05] | REPRODUCED (62 of the 125 are the fit set, in-sample) |
| MF3D non-watertight (165, sheet vol) | 6.13 -> 5.70 | 6.13 -> 5.70 | 17.4 / 47 % / 21.2 / 42.5 | [-1.51, +0.38] | REPRODUCED, not < 5 %, not significant |
| NV-3D drifted test half (41), refine | default 11.60; refine 6.45 -> 4.41 | default **11.85** (the author's own HULL_EXCESS table also says 11.85; 11.60 is an older run); 6.45 -> 4.41 | 10.2 / 51 % / 7.85 / 18.6 | vs default [-12.64, -2.64]; vs refine-only [-3.58, +0.23] | REPRODUCED WITH CAVEAT: gain over refine-only not significant; claimed default value 11.60 not reproduced (11.85) |
| MF3D held-out + drift (63), refine | default 10.33; 5.18 -> 4.53 | 10.33; 5.18 -> 4.53 | 13.6 / 54 % / 10.36 / 20.3 | vs default [-14.82, -1.71]; vs refine-only [-1.96, +1.10] | REPRODUCED WITH CAVEAT: frac adds nothing significant on top of refine; mean APE 10.4 |
| MF3D held-out 5 mm correlated noise (63) | 9.36 -> 5.46 | NOT RERUN | | | UNVERIFIED (needs the n5 render set; recorded csv only) |
| 18 stock analytic shapes | 4.99 -> 3.49 (A+C alone 0.60) | NOT RERUN | | | UNVERIFIED (author's own table shows frac is 2.9 pp WORSE than A+C here) |
| synth v4, real scans | inert; real 4.6 -> 4.3 (n = 2 scans, 4 items) | NOT RERUN | | | UNVERIFIED; real scans with refine are 10-24 % off by the author's own account |

Full sets, no exclusions (mine, default -> AC+frac): MF3D all 290 non-bowl 4.86 -> 3.66 (CI [-1.82, -0.49]; mean 17.5 -> 15.5, p90 37.9 -> 32.4); MF3D all 299 incl. bowls 4.86 -> 3.73; NV-3D all 105 4.62 -> 2.05 ([-3.18, -1.72]).
Drifted, full: NV-3D drifted 99: 13.20 -> refine 5.58 -> refine+frac 4.27 (<5 % of scans 21/45/56 %; mean 22.5/9.4/8.6; p90 61/21/21); NV-3D drifted all 105: 15.01 / 6.09 / 4.50; NV drifted dev half 58: 15.53 / 5.31 / 3.93 (dev, tuned on);
MF3D drift 125 watertight: 10.14 / 4.30 / 3.39; MF3D drift all 290: 12.40 / 4.93 / 4.57; the 165 non-watertight: 14.49 / 5.72 / 5.83 (frac does not help there).

## 4. Robustness the claim had not faced

a) **Refit / resplit of frac** (`verify_refit.py`, analysis only, shipped json untouched).
 * Swap, fit on the held-out 63 only, test on dev 62: delta 1.58, AC+frac 3.47 vs default 2.99, **worse than default**. Fit on held-out 63 + analytic F: delta 1.185, 2.77 vs 2.99 (better). So the benefit depends on the analytic shapes pulling the constant down.
 * Shipped delta on dev 62 (in-sample): 2.99 -> 2.78 only (the held-out gain is large because the held-out default is poor, 4.86 vs 2.99 on dev).
 * Five random 50/50 splits of the 125, both directions (10 test halves), refit on the half + analytic F: category-disjoint: default median APE mean 3.93 (range 2.72-5.21), AC+frac mean 3.00 (2.21-3.26), AC+frac better in 9/10; item-level: default 3.85 (2.73-4.47), AC+frac 2.95 (2.69-3.22), better in 9/10. Fitted delta 1.08-1.50.
 * Sensitivity: held-out 63 median APE vs delta: 0.8 -> 2.81, 1.19 -> 3.18, 1.33 -> 3.62, 1.5 -> 4.29, 1.6 -> 4.78, 2.0 -> 5.48 (oracle best delta 0.77); NV-3D: 1.0 -> 1.69, 1.19 -> 1.98, 1.6 -> 2.74, 2.0 -> 4.23. Gain vanishes for delta above ~1.6 on MF3D.
b) **Run-to-run** on drifted sets (two full re-runs of the claimed config): NV-3D identical medians (4.27 both), MF3D drift 4.53 both; per-scan differences <= 1e-3 (plane-fit nondeterminism). Medians stable; one NV default scan differs 5.6 % between the author's run and mine.
c) **NV-3D drifted dev (58) vs test (41)**: not balanced by size or category. Dev median GT volume 31 mL (27 of 58 under 30 mL), test 45 mL (16 of 41); 24/41 test items share a category with dev. Median APE by size (all 99; default / refine / refine+frac): <30 mL (43) 16.1 / 5.1 / 3.9; 30-100 mL (30) 15.7 / 5.0 / 5.1; >100 mL (26) 9.0 / 6.5 / 4.4. The default error gap (15.5 vs 11.85) is a size mix effect; the claimed config is better on dev (3.93) than test (4.41), not the reverse. On all 99: 4.27.

## 5. Protocol weaknesses, ranked by how much they could inflate the result

1. Simulator only: oracle masks and names, simulated depth at sigma 2 mm, synthetic poses; the author's real scans (2 scans, 4 items, mass-derived GT) go the wrong way with refinement (10-24 % off) and frac is not better than default without it. Any real-world claim is unsupported. (Biggest.)
2. The constant is a bias-cancelling fit to scanned-food undersides and depends on pooling analytic shapes (4a): fit on one MF3D half alone transfers worse than default to the other half; on exactly known flat-bottom shapes frac is worse than A+C (author's S18 0.60 -> 3.49, not rerun).
3. MF3D held-out gain is not significant (CI to +0.10; 4a spread 2.2-3.3 vs 2.7-5.2). The NV-3D gain is significant, but NV and MF3D share the same renderer/noise model (cross-mesh, not cross-sensor).
4. On drifted sets the headline <5 % comes mostly from pose refinement; frac adds -2.0 [-3.6, +0.2] (NV test), -0.64 [-2.0, +1.1] (MF3D drift), 0 on the 165 non-watertight; thresholds and variants were tuned on NV dev through ~15 variants, test half visible in an earlier 40-variant round, NV split by item not category.
5. Medians hide tails: <5 % of scans is only 51-79 %, mean APE 4.2-10.4, p90 11-21 %, max 37-120 %. "Under 5 % median" is not "under 5 % per item".
6. Baseline contamination goes the other way: the default's 0.7 mm shell was fitted on dev categories that overlap 5 held-out categories (favours the default, so frac's measured gain is if anything conservative).
7. Nondeterminism (Open3D `segment_plane` ignores the seed): up to 5.6 % per-scan change on one drifted scan; medians unchanged; one unit test flakes 30 %.
8. Inclusion filters (9 bowls, 6 open-mesh NV scans, sheet GT for 165) are inherited, fixed, and do not change conclusions (full-set numbers above).

## 6. What is safe to say in a thesis

Safe (reproduced exactly, held-out, with my CI): "In simulation with ground-truth masks, the opt-in carve configuration AC + frac has median APE 1.98 % (n = 99 NV-3D scans, cross-dataset, constant never fitted on NV-3D, 95 % CI of the improvement over the default [-3.09, -1.64]; default 4.38 %; p90 10.7 %)." And "3.18 % on MF3D held-out categories (n = 63; default 4.86; CI of improvement [-2.92, +0.10], not significant; IQR of signed error 12.4 pp)".
Safe with the caveat stated: "with simulated pose drift, pose refinement plus AC + frac reaches 4.41 % on the NV-3D test half (n = 41) and 4.53 % on MF3D held-out (n = 63); the improvement of frac over refinement alone is not significant (CIs [-3.58, +0.23], [-1.96, +1.10]); the refinement thresholds were tuned on NV-3D dev and the setting is simulation-only."
Not safe: any statement about real scans (refinement degrades them by 10-24 %, n = 2 scans); synth v4; the 5 mm-noise and stock-shape rows (not rerun; the latter shows frac worse than A+C); "< 5 % per scan"; the MF3D dev/all-125 numbers as held-out (62 of 125 are the fit set); "deterministic" for the drifted pipeline; the 11.60 NV-3D drifted default (reproduces as 11.85).

Not done: 5 mm correlated-noise, stock-18, synth v4 and real-scan rows were not rerun; refit analysis used the author's feature dumps (hull features cannot be recomputed locally), so the swap/split analysis fixes the features and the shell model and refits only the clearance constant.

## Follow-up (2026-11-11)
The `segment_plane` nondeterminism is fixed. Cause: Open3D 0.20 `segment_plane` ignores `o3d.utility.random.seed` (2 distinct planes in 40 seeded calls, also single-threaded). Fix: seeded numpy RANSAC `volume.ransac_plane`, used by `fit_support_plane_info` and `depth_odometry.py`; the numpy refinement is unchanged. Two full reruns each (cluster jobs 32913835-42): 0 scans differ on MF3D 125/299, NV-3D clean, NV-3D drifted default, and drifted AC+frac+refine (including id-67). Medians old -> new: MF3D 125 4.07 -> 4.07, held-out 63 4.86 -> 4.86, NV clean 99 4.38 -> 4.38 (all clean scans bit-identical to the old runs), NV drifted default 13.20 -> 13.20 (max per-scan APE change 3.2 pp), drifted claimed config 4.27 -> 4.09 (max 1.1 pp). `test_deterministic` passes 30/30 alone; full suite 240 passed, 22 skipped, 0 failed, twice.
