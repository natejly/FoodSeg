# Final defaults: what changed, what it gives, what is not established

Scope: the final state of `pipeline/foodscan/` after the support fix (Part A), the view policy (Part B1) and the dish surface (Part B2), the new no-flag defaults, and the results of the final evaluation (`results/error_budget/final/`). Numbers marked "verified by agents" were supplied with the brief by the agents that ran the jobs; the tables were read from `results/error_budget/final/stats.md`, `stats.csv` and `final/real/*.json`. Line numbers refer to the worktree files at the time of writing.

## 0. Answer

1. The no-flag `run_meal` now runs pose refinement, support-local, a flat dish surface and a scan-dependent view policy. `--carve-legacy` turns refinement, support-local and the dish surface off and restores fuse stride 2 / confidence 2.
2. Real-world-like benchmarks: the target of under 5 % median APE is met on every set except MF3D non-watertight (5.51 %, open meshes, the ground truth is not a true volume) and MF3D 5 mm-corr (5.04 %, 0.04 over; the previous default is 5.90 %).
3. On drifted-pose sets the new default beats the previous default by 7.9 to 11.3 pp, with CIs excluding 0. On clean sets it is tied within 0.2 pp, CIs including 0 (NV-3D clean +0.20 [-0.04, +0.38], lower bound -0.04).
4. Synthetic scenes (v3, development set): 37.0 % median APE from 64.9 % for the previous default, against 24 % for the error-budget harness and 15.3 % for the all-oracle floor. 5 % on synth is not reached and the run_meal-versus-harness gap is not closed.
5. synth v4 (the one-shot held-out set) was run on the final code: no-flag `run_meal` median APE 44.6 % (n = 154 of 175), worse than v3 (37.0 %). See section 8.
6. The real-scan result is n = 1 meal, 4 items, and it informed one default choice (section 3.4). It is not held out for that decision.

## 1. Part A: the support fix at its cause

Data used: development data only (NV-3D drifted dev 58, MF3D dev 62 clean and drifted, analytic 18, NV-3D clean dev). Facts below verified by agents.

Diagnosis. The NV-3D drifted granola bar (-41.8 % under old support-local, -3.6 % without it) was not a thin-item problem. On un-refined drifted poses the support ring is a smear of views at different heights: per-view median ring-height SD 5.8 / 8.6 / 6.3 mm on the drifted granola / pork rib / chicken leg, against 0.04 to 0.1 mm on clean scans. The old spread limit `max(4 mm, 2 sigma)` loosened exactly there, because sigma includes pose drift.

New rules in `item_support` (`pipeline/foodscan/mask_evidence.py`):

| Rule | Value | Where |
|---|---|---|
| Ring spread limit | fixed 4 mm (no longer scales with sigma) | `mask_evidence.py:34` (`MAX_SPREAD`), used at `:135` |
| Per-view agreement: robust SD of per-view median ring height | at most 1 mm (`MAX_VIEW_SD = 0.001`) | `:38`, computed `:130-131`, applied `:137` |
| Lift below `LIFT_Z` standard errors of that scatter is not applied | `LIFT_Z = 2.0`, se = view_sd / sqrt(views) | `:38`, `:132`, `:141` |
| Views counted only with at least this many ring points | `MIN_VIEW_PTS = 30` | `:38`, `:130` |

The 1 mm value is a priori (volume needs about 1 mm lift accuracy; the measured values separate by at least 10x: 0.04 to 0.1 mm clean, 1.3 to 8.6 mm drifted un-refined). A refine-status flag was not needed: the ring-based consistency check works with refinement on, off or refused.

Development table (jobs from the A1 stage; verified by agents). Median APE %, S = support-local:

| Set | raw default | raw + S old | raw + S new | refine only | refine + S old | refine + S new |
|---|---|---|---|---|---|---|
| NV-3D drifted dev 58 | 15.43 | 19.42 | 15.43 (93 % fallback; removes 13 worse items) | 3.93 | 4.24 | 4.08 (5 % fallback = the 3 refused scans) |
| MF3D drifted dev 62 | 11.58 | 13.84 | 11.58 | 3.04 | 3.16 | 3.16 |

| Set | no S | S old | S new |
|---|---|---|---|
| NV-3D clean dev | 1.86 | 1.92 | 1.94 |
| MF3D clean dev 62 | 2.78 | 2.58 | 2.72 |
| NV-3D drifted granola (signed) | -3.6 % | -41.8 % | -3.6 % |
| Analytic 2 mm | 3.62 | 3.66 | 3.62 |
| Analytic 5c | 2.05 | 2.59 | 2.26 |

The analytic 5c cost shrinks from 2.05 to 2.59 to 2.26 but does not vanish. Cause (verified by agents): about 1 mm per-view bias of the correlated noise and a one-sided clip at 0.

## 2. Part A: new no-flag defaults

| Default | Value | Where |
|---|---|---|
| Pose refinement | on, built-in kwargs `POSE_REFINE_DEFAULT_KW` (masks, raw, stride 2, win 5, object rule) | `run_meal.py:57`, resolved `:60-64`, called `:139` |
| Support-local | on | `run_meal.py:60-64` |
| `--carve-legacy` | implies refine off, support-local off, dish surface off, fuse stride 2 / conf 2 | `run_meal.py:62-63`, `:69`, `:168-169`; flag `:571` |
| Opt-out flags | `--no-pose-refine`, `--no-support-local` (the later of on / off wins) | `run_meal.py:565`, `:585` |
| Dish surface | `flat` (off under `--carve-legacy`) | `resolve_dish_surface`, `run_meal.py:67-69`; flag `:592` |
| Fuse stride / confidence | view policy (section 3.1); explicit values override | `run_meal.py:167-169`, recorded `:227`; flags `:596-597` |

About 35 historical callers are pinned so their recorded tables stay reproducible. By category (list from `git status`, not re-audited one by one):

- Evaluation Python in `pipeline/eval/` (for example `mf3d_e2e_run.py`, `mf3d_labels_resim.py`, `mf3d_to_scan.py`, `real_defaults_synth.py`, `real_defaults_analytic.py`, `mask_evidence_real.py`, `lift_touch_eval.py`, `synthstack_sam.py`): they pass the legacy / explicit flags or forward the new ones.
- Cluster scripts: 27 `scripts/bouchet/*.sbatch` files plus `pipeline/amodal/mf3d_run.sbatch`, each with a one-line flag change (37 line pairs in total).
- Tests: `pipeline/tests/test_carve_fixes.py`, `test_mask_evidence.py`, `test_mass_step.py` adjusted; new `test_view_policy_dish.py` and `test_final_stats.py`.

## 3. Part B

### 3.1 B1 view policy (`view_policy`, `run_meal.py:84-105`)

Fuse stride 2 only if the median angular step between consecutive good frames (about the look-at point) is under `STEP_MAX_DEG = 3.0` degrees, otherwise stride 1 (`run_meal.py:81`, `:104`). The confidence gate is 2 unless that leaves under `CONF_MIN_KEEP = 0.25` of the depth returns, then the highest level that keeps 25 % (`:81`, `:103`).

Thresholds come from the step distributions of the two populations: real phone scans 0.2 to 1.5 degrees, synth / MF3D / NV-3D orbits 12 to 17 degrees. Any threshold from 1.6 to 12 degrees gives identical decisions. Real scans are bit-identical to before (verified by agents).

Consequence: MF3D and NV-3D (26 frames) change from stride 2 to stride 1. Measured (verified by agents): 30 MF3D orbit scans median 5.63 to 5.61; 27 NV-3D scans 2.52 to 2.72. The NV-3D change is slightly worse. It is not shown to be an improvement; it is accepted because the alternative is per-benchmark special-casing.

### 3.2 B2 dish surface (`pipeline/foodscan/dish_surface.py`)

`dish_surface(pts, labels, plane)` (`dish_surface.py:93`) makes a one-sided robust fit to non-food cloud points 2 to 60 mm above the table (`H_LO, H_HI`, `:25`) and 4 to 30 mm in plan from the food (`NEAR_M, INNER_M`, `:24`). Order (constant, plane, quadratic) is chosen by residual scale (`GAIN = 0.8`, `:30`). Guards: at least 50 % of band points above 2 mm (`MIN_FRAC`, `:26`), at least 500 band points (`MIN_PTS`, `:27`), residual scale at most 4 mm (`MAX_SCALE`, `:28`); otherwise it returns None and the per-item ring `item_support` is the fallback (`run_meal.py:371-373`, `:385-390`).

- Default mode `flat`: a flat per-item plane at the surface's median height under the item footprint (`run_meal.py:396-399`). It supersedes the ring when valid.
- Mode `surface` (curved prism, carve `floor=`: `volume.py:568` signature, `:580` doc, `:593-602` use; wired at `run_meal.py:394-396`, `:415`) is a wash on the median (synth v3 31.8 vs 33.0, real 3.45 vs 3.53) and stays opt-in.

### 3.3 Part B rungs on synth v3

GT masks, real `run_meal`, n = 130 of 142 items matched in all rungs, scene-clustered bootstrap (stats.md, "synth v3 / all"). Change in median APE in pp.

| Rung | median APE | median signed | < 5 / 10 / 20 % | change vs previous rung [CI] | change vs R0 [CI] |
|---|---|---|---|---|---|
| R0 previous default | 64.9 | +30.2 | 4 / 5 / 17 | | |
| R1 view policy | 47.6 | +36.4 | 9 / 17 / 32 | -17.3 [-30.0, -1.2] | -17.3 [-30.0, -1.2] |
| R1b + refine + ring support-local | 42.2 | +23.1 | 9 / 12 / 22 | -5.5 [-12.4, +9.1] | -22.8 [-29.4, -2.7] |
| R2 = final no-flag (+ dish surface) | 37.0 | +3.7 | 9 / 20 / 31 | -5.2 [-22.2, +8.1] | -28.0 [-37.8, -7.3] |
| R3 + amodal fill | 39.3 | +9.6 | 9 / 22 / 32 | +2.3 [-11.7, +9.3] (not an improvement) | -25.7 [-33.7, -11.3] |

R2 with SAM 3 masks: 34.8 against 33.8 with GT masks on 124 items (+0.97 [-6.0, +10.2]); masks are not the problem.

Subsets, median APE R0 to R2 (stats.md):

| Subset | n | R0 | R2 |
|---|---|---|---|
| plate | 79 | 55.1 | 23.4 |
| bowl | 51 | 72.9 | 62.7 |
| isolated | 67 | 72.9 | 59.0 |
| stacked | 63 | 55.0 | 28.5 |
| rigid | 40 | 44.1 | 21.1 |
| soft / pile | 68 | 62.9 | 34.9 |
| leaf | 13 | 846.6 | 865.6 |
| topping / sauce | 9 | 123.1 | 78.4 |
| size small / mid / large | 42 / 41 / 47 | 83.9 / 53.9 / 57.3 | 67.2 / 26.6 / 45.7 |

The leaf rows are the envelope-versus-solid definition problem of SYNTH_HIDDEN, not a pipeline failure of the new defaults.

Earlier prototype run (n = 128, verified by agents): previous default 62.9, B1 47.6, B1 + flat dish 33.0, + surface 31.8; plate 57.6 to 25.8, bowl 72.8 to 63.5. The bowl floor is not observable: the surface is the rim level.

Support-local fallback diagnosis (v3, 135 items, verified by agents): 58 % ok, 42 % fall back. Plates 87 to 91 % ok. Bowls 0 % ok isolated, 16 % stacked (78 % / 63 % fall back on lift over 25 mm: the ring sees wall and rim). The ring over-lifts plates by +8.7 mm median against the GT dish height, while the dish surface error is 0.0 mm on plates and +4.3 mm on bowls.

### 3.4 Setting origin (how the constants and the dish default were chosen)

The B1/B2 constants were set on synth v3 and a priori. The choice to make flat dish the default was made after seeing both synth v3 (development: dish surface -16.8 pp [-27.4, -8.5] against the previous default in an earlier prototype run) AND the two real scans (without the dish path the default would have failed scan 212836, section 4.2). The real scans therefore informed the default choice (n = 1 meal) and are NOT held out for that decision.

## 4. Real scans

Final code, local run, one meal (two scans), ground truth 90.5 mL (kiwi) and 252 mL (sweet potato), which are mass divided by a handbook density, not measured volumes. Signed error %, read from `results/error_budget/final/real/*.json`. Configs: F = no flags (final default), P = previous default, L = `--carve-legacy`, FS = F with `--dish-surface surface`.

### 4.1 Results

| Config | 212836 kiwi | 212836 sweet potato | 213105 sweet potato | 213105 kiwi | median APE |
|---|---|---|---|---|---|
| F | +11.5 | +2.9 | +1.1 | +4.1 | 3.53 |
| P | +3.1 | +12.0 | +2.0 | +3.9 | 3.50 (bit-identical to earlier recorded) |
| L | +0.1 | +10.4 | -3.4 | -4.2 | 3.78 |
| FS | +11.4 | +2.9 | +1.0 | +4.0 | 3.45 |

(Volumes mL, F: 100.9, 259.4 / 254.8, 94.2.) Medians over four items cannot separate these configurations.

Runtime per scan: real, local laptop core: F 178 / 198 s, P 26 / 16 s, L 21 / 13 s (refinement is about 155 s of the 212836 run). Cluster, 1 to 2 cores: MF3D F 62 s against P 4.3 s; NV-3D F 32 to 37 s against P 4.2 to 5 s. Refinement costs 7 to 10x the runtime.

### 4.2 Real-scan risk found (verified by agents)

With only the ring and the new view-scatter rule (a config A-like run) scan 212836 falls back to the table plane for both items: per-view scatter kiwi 2.2 mm, sweet potato 2.67 mm, spread 4.5 mm, all above the 1 mm cap. Result: kiwi +34 % and median APE 8.8 %. The dish surface path gives 3.53 %. The 1 mm cap was set on synthetic development data and is too tight for this real scan. It was not tuned on the real scan (that would be tuning on test data), and it is a risk: on real data the ring path may refuse often and the dish path carries the result.

## 5. Part A final evaluation

Jobs and the full tables are in the appendices (taken verbatim from `stats.md`). Key medians of F (verified from the tables):

| Set | n | F | P | F minus P [CI] | <5 % met |
|---|---|---|---|---|---|
| MF3D held-out | 63 | 3.37 | 3.2 | +0.2 [-0.3, +0.6] | yes |
| MF3D watertight | 125 | 3.08 | 2.9 | +0.1 [-0.2, +0.3] | yes |
| MF3D non-watertight | 165 | 5.51 | 5.7 | -0.2 [-0.4, +0.3] | no (open meshes) |
| NV-3D clean | 99 | 2.17 | 2.0 | +0.2 [-0.0, +0.4] | yes |
| NV-3D drifted | 99 | 4.21 | 14.0 | -9.8 [-14.2, -7.7] | yes |
| NV-3D drifted, test half | 41 | 4.81 | 13.4 | -8.6 [-13.6, -2.9] | yes |
| NV-3D drifted, dev half | 58 | 4.10 | 15.4 | -11.3 [-19.9, -7.7] | yes |
| MF3D held-out drifted | 63 | 4.41 | 12.3 | -7.9 [-12.3, -2.5] | yes |
| MF3D 5 mm-corr held-out | 63 | 5.04 | 5.9 | -0.9 [-1.3, +0.8] | no (0.04 over) |
| Analytic 2 mm | 18 | 3.68 | 3.6 | +0.1 [-0.9, +0.1] | yes |
| Analytic 5c | 18 | 1.93 | 2.0 | -0.1 [-0.5, +0.5] | yes |

Readings:

- Drifted sets: F beats P by 7.9 to 11.3 pp, every CI excluding 0 (the brief quoted 8.6 to 11.3 for the NV-3D halves and full set; the MF3D drifted set is -7.9 [-12.3, -2.5]).
- Clean sets: F is tied with P within 0.2 pp, all CIs include 0 (NV-3D clean +0.20 [-0.04, +0.38] only just). F is slightly worse than P on clean sets, within the CI.
- The dish surface never fires on MF3D / NV-3D (bare table; intended), and F equals A on those sets; it fires on 74 % of synth v3 items.
- Refinement acceptance: 0 % on clean sets, 96 to 100 % on drifted sets.
- Support-local fallback: 0 to 5 % on the MF3D and NV-3D sets, 40 % on MF3D 5 mm-corr, 44 % on analytic 5c.

Correction note on the analytic 5c L row: the brief said that row was shifted. I compared it with `stats.csv` and with the aggregation code (`final_stats.py:104-120`) and found the columns aligned: median APE 1.69, median signed -0.12, mean signed +0.91, mean APE 2.29, p90 4.50, 100 % under 5 %. The row looks different from F and P only because the signed errors straddle zero (the legacy shell leaves a mix of over and under estimates), so median signed (-0.1) is far from median APE (1.7). I did not change any number. If a different shift was meant (for example against an older table) it needs the older table to be named.

## 6. Held-out status and what is NOT established

### 6.1 Held-out status

| Set | Status |
|---|---|
| MF3D held-out 63 and its drifted version | held out for every fitted / tuned quantity (A fix, view policy, dish constants) |
| NV-3D drifted test half (41) | held out for the same quantities |
| NV-3D clean 99, MF3D watertight 125 | include development scans used for the A1 checks |
| Analytic shapes (18), NV-3D drifted 99 | include development scans |
| synth v3 | development for B1 and B2 |
| synth v4 | one-shot held-out, run once on the final code (section 8) |
| real scans | informed the default dish decision (n = 1 meal), not held out for it |

### 6.2 synth v4

Run on the final code; results in section 8 (`final/stats_v4.md`, `stats_v4.csv`). On v4 the final no-flag `run_meal` is 44.6 % median APE, against 24 % for the harness and 15.3 % for the all-oracle floor. 5 % on synth is not reached and the gap to the harness is not closed. Pieces not explained: bowls, stacked scenes, hull floor. A learned completion model is being developed separately by another agent in `pipeline/synth_learn`.

### 6.3 Not established

- Real data is n = 1 meal / 4 items, with mass / density ground truth, not measured volume.
- 5 % on non-watertight MF3D is not meaningful (open meshes) and cannot be achieved by the pipeline.
- The synthetic floor (15.3 %) is not reached by `run_meal` (37.0 %).
- v4 is run (section 8): 44.6 % median, not the 37.0 % seen on the v3 development set.
- The dish surface on bowls: the floor is not observable (the surface is the rim level); synth v3 bowls stay at 62.7 % median.
- Clutter within 30 mm of the food is counted as dish.
- The view-scatter cap (1 mm) is not validated on real data and fails on 212836 without the dish path.
- Refinement costs 7 to 10x the runtime.
- The default F is slightly worse than P on clean sets (within CI); NV-3D clean median 2.17 against 1.98 for P in the earlier recorded run.
- The view policy changes the MF3D / NV-3D numbers slightly (NV-3D 2.52 to 2.72).
- The dish default decision was informed by the real scans.

## 7. Final state

Tests (verified by agents): 268 passed, 22 skipped, 0 failed, run twice (273.8 s and 289.4 s).

Jobs: smoke 32964497-509. Full Part A: MF3D F/P/A/L 32965443/48/53/58, NV-3D clean 32965444/49/54/59, NV-3D drifted 32965445/50/55/60, MF3D drifted 32965446/51/56/61, MF3D 5 mm-corr 32965447/52/57/62, analytic 32965463, synth v3 GT 32965464, SAM 32965465. v4: 32968464 (GT, 10 shards) / 32968466 (SAM, 5 shards), all COMPLETED, read in section 8. Earlier dev A1 jobs 32932402, 32932728, 32932730-40. B1 dev jobs 32933151, 32933460, 32934045-46, 32934394-96, 32934450, 32934695, 32933167.

Files changed (read-only `git status --short` in the worktree; 83 entries, no commit):

- Modified code: `pipeline/foodscan/mask_evidence.py`, `run_meal.py`, `volume.py`; `pipeline/tests/test_carve_fixes.py`, `test_mask_evidence.py`, `test_mass_step.py`.
- Modified evaluation / amodal scripts: `pipeline/eval/{lift_touch_eval, mask_evidence_real, mf3d_e2e_run, mf3d_labels_resim, mf3d_to_scan, real_defaults_analytic, real_defaults_synth, synthstack_sam}.py`, `pipeline/amodal/mf3d_run.sbatch`.
- Modified cluster scripts: 27 files in `scripts/bouchet/*.sbatch` (one-line flag changes).
- New code: `pipeline/foodscan/dish_surface.py`; tests `pipeline/tests/test_view_policy_dish.py`, `test_final_stats.py`; `pipeline/eval/final_{analytic,stats,synth_run}.py`; `scripts/bouchet/final_{analytic,run,synth}.sbatch`, `final_submit.sh`.
- New, from the other workstreams (not part of this change): `pipeline/eval/s3dfuse_*.py`, `synthlearn_*.py`, `pipeline/sam3d_fuse/`, `pipeline/synth_learn/`, `scripts/bouchet/s3dfuse_*` and `synthlearn_*`, `results/sam3d_fuse/`, `results/error_budget/synth_learn/`.
- New results: `results/error_budget/final/` (stats.md, stats.csv, items.csv, real/), this file.
- Stray: `pipeline/foodscan/run_meal.py.orig` is an untracked backup copy and should not be committed.

The worktree state is final for the synth_learn agent to snapshot: code and tests are green as above.

## Appendix A. Full Part A tables (verbatim from stats.md)

Columns: refine acc = refinement acceptance rate, S fallback = support-local fallback rate, dish = dish-surface use rate, s = seconds per scan. Configs: F final default, P previous default, L `--carve-legacy`, A = F with the dish surface off (ring support only; it equals F wherever the dish surface does not fire); deltas are paired bootstrap changes in median APE in pp (negative = better).

### mf3d / MF3D non-watertight

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 165 | 5.5 | 4.9 | 19.3 | 21.1 | 41.8 | 47 | 64 | 78 | -0.2 [-0.4, +0.3] | -0.6 [-1.6, +0.4] | +0.1 [-0.5, +0.4] |  |  |  | 0.00 | 0.00 | 0.00 | 62 |
| P | 165 | 5.7 | 5.0 | 19.4 | 21.2 | 42.5 | 47 | 65 | 78 |  | -0.4 [-1.5, +0.4] | +0.3 [-0.1, +0.6] |  |  |  |  |  |  | 4 |
| A | 165 | 5.4 | 4.9 | 19.2 | 21.1 | 41.5 | 48 | 65 | 79 | -0.3 [-0.6, +0.1] | -0.7 [-1.6, +0.3] |  |  |  |  | 0.00 | 0.00 |  | 36 |
| L | 165 | 6.1 | 5.0 | 21.4 | 23.7 | 46.8 | 46 | 64 | 76 | +0.4 [-0.4, +1.5] |  | +0.7 [-0.3, +1.6] |  |  |  |  |  |  | 4 |

### mf3d / MF3D watertight 125

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 125 | 3.1 | 0.5 | 5.9 | 8.0 | 20.6 | 67 | 79 | 90 | +0.1 [-0.2, +0.3] | -1.0 [-1.7, +0.1] | +0.1 [-0.3, +0.3] |  |  |  | 0.00 | 0.00 | 0.00 | 62 |
| P | 125 | 2.9 | 0.7 | 6.0 | 8.0 | 20.6 | 68 | 79 | 90 |  | -1.1 [-1.9, +0.1] | -0.1 [-0.3, +0.1] |  |  |  |  |  |  | 4 |
| A | 125 | 3.0 | 0.6 | 5.9 | 8.0 | 20.6 | 68 | 80 | 90 | +0.1 [-0.1, +0.3] | -1.1 [-1.8, +0.1] |  |  |  |  | 0.00 | 0.03 |  | 36 |
| L | 125 | 4.1 | 0.7 | 6.5 | 9.4 | 26.5 | 58 | 80 | 86 | +1.1 [-0.1, +1.9] |  | +1.1 [-0.1, +1.8] |  |  |  |  |  |  | 4 |

### mf3d / MF3D held-out 63

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 63 | 3.4 | 0.8 | 5.6 | 7.9 | 20.9 | 63 | 75 | 89 | +0.2 [-0.3, +0.6] | -1.5 [-2.6, +0.2] | +0.0 [-0.4, +0.5] |  |  |  | 0.00 | 0.00 | 0.00 | 62 |
| P | 63 | 3.2 | 1.1 | 5.8 | 7.9 | 20.9 | 65 | 75 | 89 |  | -1.7 [-2.9, +0.1] | -0.2 [-0.6, +0.3] |  |  |  |  |  |  | 4 |
| A | 63 | 3.4 | 0.8 | 5.7 | 7.8 | 20.9 | 65 | 76 | 89 | +0.2 [-0.3, +0.6] | -1.5 [-2.7, +0.3] |  |  |  |  | 0.00 | 0.05 |  | 36 |
| L | 63 | 4.9 | 1.0 | 6.3 | 9.1 | 26.6 | 51 | 76 | 83 | +1.7 [-0.1, +2.9] |  | +1.5 [-0.3, +2.7] |  |  |  |  |  |  | 4 |

### nvc / NV-3D clean 99

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 99 | 2.2 | -1.0 | 0.4 | 4.3 | 11.0 | 78 | 89 | 98 | +0.2 [-0.0, +0.4] | -2.2 [-2.9, -1.5] | +0.2 [-0.1, +0.3] |  |  |  | 0.00 | 0.00 | 0.00 | 37 |
| P | 99 | 2.0 | -0.4 | 0.5 | 4.2 | 10.7 | 79 | 89 | 98 |  | -2.4 [-3.1, -1.6] | -0.0 [-0.2, +0.0] |  |  |  |  |  |  | 4 |
| A | 99 | 2.0 | -0.5 | 0.4 | 4.2 | 10.6 | 79 | 89 | 98 | +0.0 [+0.0, +0.2] | -2.4 [-3.1, -1.6] |  |  |  |  | 0.00 | 0.00 |  | 34 |
| L | 99 | 4.4 | -3.3 | -1.6 | 6.3 | 14.4 | 59 | 83 | 96 | +2.4 [+1.6, +3.1] |  | +2.4 [+1.6, +3.1] |  |  |  |  |  |  | 4 |

### nvd / NV-3D drifted 99

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 99 | 4.2 | -0.6 | -3.3 | 8.6 | 20.6 | 57 | 75 | 89 | -9.8 [-14.2, -7.7] | -9.0 [-13.2, -5.4] | -0.0 [-0.4, +0.6] |  |  |  | 0.96 | 0.03 | 0.00 | 32 |
| P | 99 | 14.0 | -11.4 | -17.6 | 24.1 | 65.4 | 20 | 35 | 62 |  | +0.8 [-1.7, +3.9] | +9.8 [+7.7, +14.2] |  |  |  |  |  |  | 5 |
| A | 99 | 4.2 | -0.6 | -3.1 | 8.6 | 20.4 | 58 | 77 | 89 | -9.8 [-14.2, -7.7] | -9.0 [-13.2, -5.5] |  |  |  |  | 0.96 | 0.03 |  | 30 |
| L | 99 | 13.2 | -7.9 | -14.8 | 22.6 | 61.3 | 20 | 41 | 65 | -0.8 [-3.9, +1.7] |  | +9.0 [+5.5, +13.2] |  |  |  |  |  |  | 5 |

### nvd / NV-3D drifted TEST half

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 41 | 4.8 | -0.2 | -2.0 | 7.8 | 15.2 | 51 | 68 | 95 | -8.6 [-13.6, -2.9] | -7.0 [-12.8, -2.0] | +0.4 [-0.5, +0.7] |  |  |  | 0.98 | 0.00 | 0.00 | 31 |
| P | 41 | 13.4 | -7.6 | -14.1 | 21.1 | 52.7 | 17 | 39 | 66 |  | +1.6 [-3.3, +5.7] | +9.0 [+3.2, +13.8] |  |  |  |  |  |  | 5 |
| A | 41 | 4.4 | -0.4 | -1.7 | 7.7 | 18.7 | 54 | 73 | 95 | -9.0 [-13.8, -3.2] | -7.4 [-12.9, -2.2] |  |  |  |  | 0.98 | 0.00 |  | 30 |
| L | 41 | 11.8 | -6.3 | -12.0 | 19.5 | 51.0 | 20 | 46 | 68 | -1.6 [-5.7, +3.3] |  | +7.4 [+2.2, +12.9] |  |  |  |  |  |  | 5 |

### nvd / NV-3D drifted dev half

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 58 | 4.1 | -0.9 | -4.2 | 9.2 | 29.6 | 60 | 79 | 84 | -11.3 [-19.9, -7.7] | -11.6 [-16.2, -5.7] | +0.0 [-0.7, +0.5] |  |  |  | 0.95 | 0.05 | 0.00 | 32 |
| P | 58 | 15.4 | -13.2 | -20.0 | 26.2 | 67.4 | 22 | 33 | 59 |  | -0.2 [-2.2, +5.1] | +11.4 [+7.5, +19.9] |  |  |  |  |  |  | 5 |
| A | 58 | 4.1 | -0.8 | -4.0 | 9.2 | 29.3 | 60 | 79 | 84 | -11.4 [-19.9, -7.5] | -11.6 [-16.2, -5.6] |  |  |  |  | 0.95 | 0.05 |  | 30 |
| L | 58 | 15.7 | -10.2 | -16.8 | 24.7 | 64.7 | 21 | 38 | 62 | +0.2 [-5.1, +2.2] |  | +11.6 [+5.6, +16.2] |  |  |  |  |  |  | 5 |

### mf3dd / MF3D drift held-out 63

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 63 | 4.4 | 1.0 | 7.5 | 11.1 | 21.5 | 57 | 65 | 86 | -7.9 [-12.3, -2.5] | -7.2 [-15.2, -3.0] | -0.0 [-0.8, +0.3] |  |  |  | 1.00 | 0.02 | 0.00 | 37 |
| P | 63 | 12.3 | -1.3 | -0.7 | 16.5 | 37.5 | 30 | 41 | 65 |  | +0.6 [-5.7, +3.8] | +7.9 [+2.1, +12.4] |  |  |  |  |  |  | 5 |
| A | 63 | 4.4 | 0.8 | 7.5 | 11.0 | 21.7 | 54 | 65 | 86 | -7.9 [-12.4, -2.1] | -7.2 [-14.9, -2.9] |  |  |  |  | 1.00 | 0.06 |  | 35 |
| L | 63 | 11.7 | -0.1 | 2.5 | 16.5 | 36.6 | 25 | 44 | 62 | -0.6 [-3.8, +5.7] |  | +7.2 [+2.9, +14.9] |  |  |  |  |  |  | 4 |

### mf3dn5 / MF3D 5mm-corr held-out 63

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 63 | 5.0 | 4.7 | 11.1 | 11.8 | 31.4 | 49 | 65 | 79 | -0.9 [-1.3, +0.8] | -4.4 [-6.6, -2.5] | -0.4 [-0.4, +1.7] |  |  |  | 0.00 | 0.40 | 0.00 | 49 |
| P | 63 | 5.9 | 5.1 | 11.4 | 12.1 | 30.4 | 46 | 62 | 79 |  | -3.5 [-6.7, -2.1] | +0.4 [+0.0, +2.7] |  |  |  |  |  |  | 4 |
| A | 63 | 5.5 | 4.8 | 10.9 | 11.6 | 30.4 | 48 | 63 | 81 | -0.4 [-2.7, +0.0] | -3.9 [-7.0, -2.7] |  |  |  |  | 0.00 | 0.37 |  | 43 |
| L | 63 | 9.4 | 9.4 | 16.9 | 17.0 | 44.0 | 16 | 54 | 75 | +3.5 [+2.1, +6.7] |  | +3.9 [+2.7, +7.0] |  |  |  |  |  |  | 4 |

### analytic_2 / S18

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 18 | 3.7 | -3.7 | -4.3 | 4.3 | 8.9 | 67 | 94 | 100 | +0.1 [-0.9, +0.1] | -1.9 [-3.3, -0.2] |  |  |  |  |  | 0.00 |  |  |
| P | 18 | 3.6 | -3.6 | -4.4 | 4.4 | 9.2 | 67 | 94 | 100 |  | -1.9 [-2.9, -0.2] |  |  |  |  |  |  |  |  |
| L | 18 | 5.6 | -5.6 | -5.8 | 5.8 | 11.6 | 44 | 83 | 100 | +1.9 [+0.2, +2.9] |  |  |  |  |  |  |  |  |  |

### analytic_5c / S18

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | 18 | 1.9 | -1.9 | -2.1 | 2.6 | 5.2 | 78 | 100 | 100 | -0.1 [-0.5, +0.5] | +0.2 [-1.8, +1.6] |  |  |  |  |  | 0.44 |  |  |
| P | 18 | 2.0 | -2.0 | -2.3 | 2.8 | 5.3 | 89 | 100 | 100 |  | +0.4 [-1.9, +1.5] |  |  |  |  |  |  |  |  |
| L | 18 | 1.7 | -0.1 | 0.9 | 2.3 | 4.5 | 100 | 100 | 100 | -0.4 [-1.5, +1.9] |  |  |  |  |  |  |  |  |  |

## Appendix B. Full synth v3 tables (verbatim from stats.md)

### synth v3 / all

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 130 | 64.9 | 30.2 | 124.3 | 160.3 | 400.4 | 4 | 5 | 17 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 130 | 47.6 | 36.4 | 174.5 | 187.2 | 552.1 | 9 | 17 | 32 |  |  |  | -17.3 [-30.0, -1.2] |  | -17.3 [-30.0, -1.2] |  |  |  | 3 |
| R1b | 130 | 42.2 | 23.1 | 112.2 | 138.4 | 345.8 | 9 | 12 | 22 |  |  |  | -22.8 [-29.4, -2.7] |  | -5.5 [-12.4, +9.1] | 0.96 | 0.70 |  | 35 |
| R2 | 130 | 37.0 | 3.7 | 117.7 | 150.9 | 343.7 | 9 | 20 | 31 |  |  |  | -28.0 [-37.8, -7.3] |  | -5.2 [-22.2, +8.1] | 0.96 | 1.00 | 0.74 | 35 |
| R3 | 130 | 39.3 | 9.6 | 128.9 | 153.6 | 374.0 | 9 | 22 | 32 |  |  |  | -25.7 [-33.7, -11.3] |  | +2.3 [-11.7, +9.3] | 0.96 | 1.00 | 0.74 | 36 |

### synth v3 / isolated

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 67 | 72.9 | 48.7 | 204.8 | 236.3 | 709.8 | 0 | 0 | 9 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 67 | 61.5 | 53.9 | 244.4 | 256.0 | 870.8 | 9 | 15 | 28 |  |  |  | -11.4 [-31.6, +0.8] |  | -11.4 [-31.6, +0.8] |  |  |  | 3 |
| R1b | 67 | 55.0 | 40.4 | 170.2 | 189.6 | 458.9 | 6 | 10 | 22 |  |  |  | -17.8 [-39.2, -2.3] |  | -6.4 [-23.4, +6.6] | 1.00 | 0.72 |  | 35 |
| R2 | 67 | 59.0 | 14.6 | 199.1 | 230.4 | 717.5 | 7 | 15 | 25 |  |  |  | -13.8 [-43.8, -3.3] |  | +4.0 [-13.2, +13.3] | 1.00 | 1.00 | 0.72 | 36 |
| R3 | 67 | 44.5 | 20.2 | 208.3 | 235.0 | 717.5 | 4 | 16 | 25 |  |  |  | -28.4 [-43.1, -2.9] |  | -14.6 [-16.2, +10.7] | 1.00 | 1.00 | 0.72 | 38 |

### synth v3 / stacked

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 63 | 55.0 | 14.0 | 38.7 | 79.4 | 92.3 | 8 | 11 | 25 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 63 | 35.5 | 20.9 | 100.3 | 113.9 | 124.3 | 10 | 19 | 37 |  |  |  | -19.5 [-37.4, -1.2] |  | -19.5 [-37.4, -1.2] |  |  |  | 3 |
| R1b | 63 | 39.1 | 4.4 | 50.6 | 84.0 | 123.5 | 13 | 14 | 21 |  |  |  | -15.9 [-26.9, +4.1] |  | +3.6 [-5.8, +18.8] | 0.94 | 0.71 |  | 34 |
| R2 | 63 | 28.5 | -1.2 | 31.0 | 66.3 | 89.9 | 11 | 25 | 37 |  |  |  | -26.5 [-37.3, -5.2] |  | -10.6 [-26.9, +4.0] | 0.94 | 1.00 | 0.82 | 34 |
| R3 | 63 | 32.9 | 7.9 | 44.4 | 67.0 | 85.1 | 14 | 29 | 40 |  |  |  | -22.1 [-35.3, -1.8] |  | +4.4 [-6.5, +12.2] | 0.94 | 1.00 | 0.82 | 34 |

### synth v3 / rigid

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 40 | 44.1 | -22.6 | -24.3 | 47.8 | 84.0 | 0 | 2 | 18 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 40 | 17.7 | -2.2 | 1.1 | 32.3 | 76.6 | 15 | 32 | 52 |  |  |  | -26.5 [-45.5, -0.4] |  | -26.5 [-45.5, -0.4] |  |  |  | 3 |
| R1b | 40 | 21.1 | -8.8 | -4.1 | 30.6 | 74.6 | 18 | 25 | 48 |  |  |  | -23.0 [-36.8, -9.1] |  | +3.4 [-13.3, +11.4] | 0.94 | 0.72 |  | 33 |
| R2 | 40 | 21.1 | -9.9 | -9.3 | 28.1 | 68.2 | 10 | 25 | 48 |  |  |  | -23.0 [-37.2, -9.8] |  | +0.1 [-5.7, +4.0] | 0.94 | 1.00 | 0.89 | 32 |
| R3 | 40 | 19.4 | -6.3 | -1.5 | 29.2 | 70.7 | 10 | 35 | 50 |  |  |  | -24.7 [-37.5, -7.0] |  | -1.7 [-7.6, +8.4] | 0.94 | 1.00 | 0.89 | 32 |

### synth v3 / soft/pile

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 68 | 62.9 | 40.4 | 51.0 | 76.3 | 109.9 | 7 | 9 | 21 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 68 | 47.9 | 45.2 | 67.5 | 73.3 | 112.9 | 7 | 12 | 28 |  |  |  | -14.9 [-31.9, +0.4] |  | -14.9 [-31.9, +0.4] |  |  |  | 3 |
| R1b | 68 | 49.1 | 29.8 | 44.3 | 73.2 | 103.3 | 7 | 9 | 13 |  |  |  | -13.8 [-26.7, +0.4] |  | +1.2 [-12.3, +15.9] | 1.00 | 0.72 |  | 35 |
| R2 | 68 | 34.9 | -0.8 | 16.7 | 56.9 | 96.5 | 12 | 22 | 29 |  |  |  | -28.0 [-39.0, -0.3] |  | -14.2 [-26.1, +9.6] | 1.00 | 1.00 | 0.70 | 35 |
| R3 | 68 | 39.3 | 8.7 | 30.4 | 58.2 | 98.7 | 12 | 21 | 31 |  |  |  | -23.6 [-35.4, -10.0] |  | +4.4 [-15.7, +10.0] | 1.00 | 1.00 | 0.70 | 36 |

### synth v3 / leaf

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 13 | 846.6 | 846.6 | 966.3 | 966.3 | 1955.1 | 0 | 0 | 0 |  |  |  |  |  |  |  |  |  | 3 |
| R1 | 13 | 1010.1 | 1010.1 | 1307.8 | 1307.8 | 2303.1 | 0 | 0 | 0 |  |  |  | +163.5 [-105.2, +894.1] |  | +163.5 [-105.2, +894.1] |  |  |  | 3 |
| R1b | 13 | 762.3 | 762.3 | 802.6 | 802.6 | 1733.5 | 0 | 0 | 0 |  |  |  | -84.3 [-744.5, +199.3] |  | -247.9 [-1065.5, -52.7] | 0.91 | 0.64 |  | 32 |
| R2 | 13 | 865.6 | 865.6 | 1033.8 | 1033.8 | 2117.6 | 0 | 0 | 0 |  |  |  | +19.0 [-276.3, +763.9] |  | +103.3 [-195.7, +987.0] | 0.91 |  | 1.00 | 32 |
| R3 | 13 | 865.6 | 865.6 | 1033.8 | 1033.8 | 2117.6 | 0 | 0 | 0 |  |  |  | +19.0 [-276.3, +763.9] |  | +0.0 [+0.0, +0.0] | 0.91 |  | 1.00 | 32 |

### synth v3 / topping/sauce

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 9 | 123.1 | 123.1 | 122.2 | 130.8 | 264.9 | 0 | 0 | 11 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 9 | 113.8 | 113.8 | 116.8 | 116.9 | 255.9 | 11 | 11 | 22 |  |  |  | -9.4 [-94.0, +17.7] |  | -9.4 [-94.0, +17.7] |  |  |  | 3 |
| R1b | 9 | 79.1 | 79.1 | 145.6 | 151.7 | 337.5 | 0 | 0 | 0 |  |  |  | -44.1 [-44.8, +111.2] |  | -34.7 [-59.0, +205.1] | 1.00 | 0.67 |  | 34 |
| R2 | 9 | 78.4 | 78.4 | 121.3 | 131.6 | 337.5 | 0 | 11 | 11 |  |  |  | -44.8 [-45.8, +76.2] |  | -0.7 [-156.1, +19.3] | 1.00 | 1.00 | 0.78 | 33 |
| R3 | 9 | 78.4 | 78.4 | 145.3 | 155.6 | 383.7 | 0 | 11 | 11 |  |  |  | -44.8 [-45.8, +110.3] |  | +0.0 [+0.0, +87.3] | 1.00 | 1.00 | 0.78 | 33 |

### synth v3 / bowl

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 51 | 72.9 | 53.9 | 119.6 | 145.5 | 395.2 | 2 | 4 | 12 |  |  |  |  |  |  |  |  |  | 3 |
| R1 | 51 | 69.9 | 69.5 | 125.1 | 135.5 | 420.9 | 4 | 8 | 24 |  |  |  | -2.9 [-20.4, +14.8] |  | -2.9 [-20.4, +14.8] |  |  |  | 3 |
| R1b | 51 | 63.7 | 61.5 | 127.0 | 139.3 | 388.5 | 8 | 8 | 18 |  |  |  | -9.1 [-27.8, +8.7] |  | -6.2 [-17.5, +6.2] | 0.91 | 1.00 |  | 39 |
| R2 | 51 | 62.7 | 23.6 | 73.8 | 117.4 | 343.0 | 8 | 8 | 16 |  |  |  | -10.2 [-17.8, +4.0] |  | -1.1 [-16.7, +16.2] | 0.91 | 1.00 | 0.41 | 39 |
| R3 | 51 | 58.2 | 29.5 | 89.8 | 122.2 | 370.2 | 0 | 10 | 18 |  |  |  | -14.7 [-27.5, +6.4] |  | -4.5 [-16.8, +11.9] | 0.91 | 1.00 | 0.41 | 39 |

### synth v3 / plate

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 79 | 55.1 | 14.0 | 127.3 | 169.8 | 230.1 | 5 | 6 | 20 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 79 | 35.6 | 20.9 | 206.4 | 220.5 | 882.3 | 13 | 23 | 38 |  |  |  | -19.5 [-40.8, -1.3] |  | -19.5 [-40.8, -1.3] |  |  |  | 3 |
| R1b | 79 | 36.0 | -0.4 | 102.7 | 137.9 | 202.8 | 10 | 15 | 24 |  |  |  | -19.0 [-32.7, -2.5] |  | +0.5 [-9.4, +13.2] | 1.00 | 0.46 |  | 34 |
| R2 | 79 | 23.4 | -0.4 | 146.0 | 172.6 | 347.8 | 10 | 28 | 41 |  |  |  | -31.7 [-44.0, -12.8] |  | -12.6 [-19.2, -4.2] | 1.00 |  | 1.00 | 34 |
| R3 | 79 | 29.1 | 7.9 | 154.1 | 173.8 | 347.8 | 15 | 30 | 42 |  |  |  | -25.9 [-41.6, -7.8] |  | +5.7 [-2.9, +9.6] | 1.00 |  | 1.00 | 35 |

### synth v3 / size small

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 42 | 83.9 | 83.9 | 344.4 | 363.0 | 980.2 | 5 | 7 | 19 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 42 | 119.1 | 119.1 | 465.7 | 469.2 | 1269.2 | 7 | 14 | 26 |  |  |  | +35.2 [-23.6, +219.8] |  | +35.2 [-23.6, +219.8] |  |  |  | 3 |
| R1b | 42 | 78.7 | 78.7 | 305.8 | 317.0 | 858.9 | 5 | 10 | 14 |  |  |  | -5.2 [-53.4, +111.2] |  | -40.4 [-200.3, +57.6] | 0.96 | 0.64 |  | 34 |
| R2 | 42 | 67.2 | 67.2 | 356.2 | 368.6 | 936.4 | 2 | 14 | 21 |  |  |  | -16.7 [-76.0, +112.2] |  | -11.6 [-123.0, +58.1] | 0.96 | 1.00 | 0.88 | 33 |
| R3 | 42 | 74.8 | 74.8 | 370.8 | 377.3 | 936.4 | 7 | 21 | 26 |  |  |  | -9.1 [-51.9, +118.4] |  | +7.7 [+0.0, +57.3] | 0.96 | 1.00 | 0.88 | 33 |

### synth v3 / size mid

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 41 | 53.9 | 24.7 | 25.2 | 70.5 | 93.4 | 2 | 2 | 12 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 41 | 30.8 | 20.9 | 44.6 | 56.8 | 99.2 | 10 | 22 | 39 |  |  |  | -23.1 [-44.7, -1.8] |  | -23.1 [-44.7, -1.8] |  |  |  | 3 |
| R1b | 41 | 33.0 | 10.7 | 34.2 | 57.9 | 97.6 | 15 | 20 | 29 |  |  |  | -20.9 [-33.5, +3.9] |  | +2.2 [-9.9, +16.9] | 0.96 | 0.88 |  | 34 |
| R2 | 41 | 26.6 | 0.7 | 13.2 | 48.4 | 69.4 | 12 | 27 | 41 |  |  |  | -27.3 [-40.3, -15.2] |  | -6.4 [-29.2, +3.2] | 0.96 | 1.00 | 0.79 | 34 |
| R3 | 41 | 30.4 | 7.9 | 24.8 | 48.8 | 69.1 | 10 | 22 | 39 |  |  |  | -23.6 [-39.7, -9.8] |  | +3.7 [-5.4, +12.0] | 0.96 | 1.00 | 0.79 | 35 |

### synth v3 / size large

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 47 | 57.3 | 21.0 | 14.1 | 57.5 | 99.2 | 4 | 6 | 19 |  |  |  |  |  |  |  |  |  | 2 |
| R1 | 47 | 43.7 | 22.2 | 27.7 | 48.9 | 100.8 | 11 | 15 | 32 |  |  |  | -13.6 [-31.7, +0.4] |  | -13.6 [-31.7, +0.4] |  |  |  | 3 |
| R1b | 47 | 40.4 | -4.9 | 7.4 | 49.1 | 95.5 | 9 | 9 | 21 |  |  |  | -16.9 [-31.8, -1.0] |  | -3.3 [-17.4, +11.8] | 1.00 | 0.66 |  | 37 |
| R2 | 47 | 45.7 | -9.3 | -4.4 | 45.8 | 92.9 | 13 | 19 | 30 |  |  |  | -11.6 [-37.8, +5.6] |  | +5.3 [-13.9, +16.9] | 1.00 | 1.00 | 0.66 | 37 |
| R3 | 47 | 40.3 | -7.6 | 3.5 | 45.0 | 94.8 | 11 | 23 | 32 |  |  |  | -17.0 [-38.3, -0.1] |  | -5.5 [-15.8, +9.0] | 1.00 | 1.00 | 0.66 | 39 |

### synth v3 (R2 vs SAM masks) / all

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 124 | 33.8 | -1.3 | 115.1 | 150.3 | 341.0 | 10 | 20 | 31 |  |  |  |  |  |  | 0.96 | 1.00 | 0.74 | 35 |
| R2sam | 124 | 34.8 | -1.6 | 117.6 | 155.4 | 350.5 | 13 | 20 | 36 |  |  |  |  | +1.0 [-6.0, +10.2] | +1.0 [-6.0, +10.2] | 0.94 | 1.00 | 0.80 | 32 |

### synth v3 (R2 vs SAM masks) / isolated

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 64 | 55.9 | 4.7 | 198.1 | 231.3 | 747.5 | 8 | 14 | 27 |  |  |  |  |  |  | 1.00 | 1.00 | 0.72 | 36 |
| R2sam | 64 | 57.9 | 9.2 | 199.2 | 235.0 | 801.6 | 9 | 12 | 31 |  |  |  |  | +2.0 [-4.0, +25.2] | +2.0 [-4.0, +25.2] | 0.98 | 1.00 | 0.77 | 32 |

### synth v3 (R2 vs SAM masks) / stacked

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 60 | 27.9 | -5.6 | 26.5 | 64.0 | 86.0 | 12 | 27 | 37 |  |  |  |  |  |  | 0.94 | 1.00 | 0.82 | 34 |
| R2sam | 60 | 25.4 | -4.0 | 30.5 | 70.4 | 91.3 | 17 | 28 | 42 |  |  |  |  | -2.5 [-11.4, +5.7] | -2.5 [-11.4, +5.7] | 0.91 | 1.00 | 0.88 | 30 |

### synth v3 (R2 vs SAM masks) / rigid

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 38 | 20.1 | -9.9 | -8.8 | 25.8 | 62.4 | 11 | 26 | 50 |  |  |  |  |  |  | 0.94 | 1.00 | 0.88 | 32 |
| R2sam | 38 | 16.5 | -4.0 | -4.8 | 25.9 | 72.4 | 24 | 32 | 61 |  |  |  |  | -3.6 [-7.5, +0.9] | -3.6 [-7.5, +0.9] | 0.88 | 1.00 | 0.88 | 28 |

### synth v3 (R2 vs SAM masks) / soft/pile

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 66 | 32.2 | -4.0 | 5.2 | 50.1 | 95.1 | 12 | 23 | 30 |  |  |  |  |  |  | 1.00 | 1.00 | 0.70 | 35 |
| R2sam | 66 | 37.8 | -8.3 | 1.8 | 50.7 | 95.7 | 11 | 20 | 33 |  |  |  |  | +5.5 [-7.4, +12.8] | +5.5 [-7.4, +12.8] | 0.98 | 1.00 | 0.77 | 32 |

### synth v3 (R2 vs SAM masks) / leaf

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 12 | 867.2 | 867.2 | 1097.9 | 1097.9 | 2140.9 | 0 | 0 | 0 |  |  |  |  |  |  | 0.91 |  | 1.00 | 32 |
| R2sam | 12 | 870.4 | 870.4 | 1162.3 | 1162.3 | 2150.6 | 0 | 0 | 0 |  |  |  |  | +3.2 [-10.3, +100.4] | +3.2 [-10.3, +100.4] | 0.82 |  | 1.00 | 27 |

### synth v3 (R2 vs SAM masks) / topping/sauce

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 8 | 82.7 | 82.7 | 135.6 | 147.2 | 338.2 | 0 | 0 | 0 |  |  |  |  |  |  | 1.00 | 1.00 | 0.75 | 33 |
| R2sam | 8 | 92.9 | 81.4 | 87.3 | 123.4 | 219.1 | 0 | 0 | 0 |  |  |  |  | +10.1 [-153.6, +18.1] | +10.1 [-153.6, +18.1] | 1.00 | 1.00 | 0.88 | 33 |

### synth v3 (R2 vs SAM masks) / bowl

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 47 | 60.6 | 4.1 | 68.3 | 111.7 | 338.9 | 9 | 9 | 17 |  |  |  |  |  |  | 0.91 | 1.00 | 0.41 | 39 |
| R2sam | 47 | 60.3 | 3.3 | 59.6 | 110.5 | 332.3 | 6 | 9 | 19 |  |  |  |  | -0.2 [-7.3, +11.0] | -0.2 [-7.3, +11.0] | 0.91 | 1.00 | 0.55 | 38 |

### synth v3 (R2 vs SAM masks) / plate

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 77 | 23.4 | -3.2 | 143.6 | 173.9 | 398.5 | 10 | 27 | 40 |  |  |  |  |  |  | 1.00 |  | 1.00 | 34 |
| R2sam | 77 | 22.0 | -2.3 | 153.0 | 182.7 | 675.8 | 17 | 27 | 47 |  |  |  |  | -1.4 [-5.8, +3.3] | -1.4 [-5.8, +3.3] | 0.96 |  | 1.00 | 31 |

### synth v3 (R2 vs SAM masks) / size small

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 41 | 66.2 | 59.9 | 352.4 | 370.6 | 943.9 | 2 | 12 | 20 |  |  |  |  |  |  | 0.95 | 1.00 | 0.86 | 34 |
| R2sam | 41 | 89.8 | 63.1 | 363.4 | 389.0 | 976.2 | 10 | 15 | 20 |  |  |  |  | +23.7 [-71.0, +46.1] | +23.7 [-71.0, +46.1] | 0.91 | 1.00 | 0.91 | 31 |

### synth v3 (R2 vs SAM masks) / size mid

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 37 | 23.4 | -1.4 | 2.7 | 36.9 | 64.5 | 14 | 30 | 46 |  |  |  |  |  |  | 0.95 | 1.00 | 0.82 | 34 |
| R2sam | 37 | 17.3 | -0.2 | 2.3 | 33.6 | 61.5 | 19 | 32 | 57 |  |  |  |  | -6.2 [-13.2, +0.8] | -6.2 [-13.2, +0.8] | 0.95 | 1.00 | 0.86 | 31 |

### synth v3 (R2 vs SAM masks) / size large

| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 46 | 43.1 | -11.7 | -6.1 | 45.2 | 93.1 | 13 | 20 | 30 |  |  |  |  |  |  | 1.00 | 1.00 | 0.68 | 36 |
| R2sam | 46 | 43.8 | -13.4 | -8.8 | 45.0 | 95.0 | 11 | 15 | 35 |  |  |  |  | +0.8 [-8.9, +8.3] | +0.8 [-8.9, +8.3] | 0.97 | 1.00 | 0.73 | 34 |

## 8. Synth v4 (one-shot, final code)

Source: `results/error_budget/final/stats_v4.md` / `stats_v4.csv` (same `eval.final_stats`, same code as v3, run on a root holding only `synth_v4`). Jobs 32968464 (GT, array 0-9) and 32968466 (SAM, array 0-4): all 15 tasks COMPLETED (6.9 to 11.8 min each). All six rungs (R0, R1, R1b, R2, R3, R2sam) have output for all 50 scenes, 0 error files; no shard resubmitted.

Matched: n = 154 of 175 ground-truth items (items with no pipeline estimate in any rung are dropped; for R2 vs R2sam n = 150). Paired bootstrap resamples scenes (10000, seed 0). Error is signed % of GT volume; APE its absolute value.

Rungs: R0 = previous default, R1 = +refine, R1b = +support-local, R2 = final no-flag `run_meal` (adds dish surface, scan-dependent view policy), R3 = R2 + amodal completion.

| Rung | n | median APE | median signed | mean signed | p90 | <5 % | <10 % | <20 % | d vs prev [CI] | d vs R0 [CI] |
|---|---|---|---|---|---|---|---|---|---|---|
| R0 | 154 | 54.1 | +25.0 | 170.3 | 200.2 | 2 | 7 | 18 | | |
| R1 | 154 | 48.8 | +31.4 | 181.4 | 214.6 | 6 | 11 | 20 | -5.3 [-15.0, +2.5] | -5.3 [-15.0, +2.5] |
| R1b | 154 | 46.7 | +8.1 | 118.9 | 254.7 | 8 | 12 | 24 | -2.1 [-9.4, +8.1] | -7.4 [-13.4, +1.5] |
| R2 (final no-flag) | 154 | 44.6 | +1.7 | 104.2 | 252.3 | 3 | 10 | 29 | -2.1 [-9.8, +3.2] | -9.5 [-17.1, -1.1] |
| R3 (+amodal) | 154 | 42.0 | +14.6 | 116.6 | 291.3 | 8 | 16 | 27 | -2.6 [-10.4, +2.9] | -12.0 [-22.1, -3.7] |

Mean APE: R0 205.0, R1 201.0, R1b 155.7, R2 143.1, R3 144.3. Refine accepted 98 %, support-local fallback 68 % (R1b) / 100 % (R2), dish surface fires on 76 % (R2).

Reading: only R2 and R3 against R0 exclude 0. No single step beyond R0 is distinguishable from 0 (every CI against the previous rung includes 0). The mean is dominated by a few very large overestimates (mean signed 104, p90 252 %); the medians are not representative of the tail.

### 8.1 Subsets (median APE; median signed in brackets)

| Subset | n | R0 | R1b | R2 | R2 vs R0 [CI] |
|---|---|---|---|---|---|
| isolated | 76 | 56.5 [+35.5] | 45.1 [+27.2] | 43.5 [+19.3] | -13.0 [-28.6, -3.1] |
| stacked | 78 | 49.2 [+15.2] | 47.8 [-3.5] | 45.8 [-14.3] | -3.3 [-15.1, +10.1] |
| rigid (NV-3D) | 60 | 54.1 [-14.0] | 29.9 [-4.9] | 32.4 [-8.1] | -21.6 [-35.6, -8.7] |
| soft/pile | 65 | 34.1 [+18.2] | 46.2 [-3.6] | 34.0 [-16.8] | -0.1 [-10.9, +15.0] |
| leaf | 14 | 1524.7 | 1101.9 | 1055.2 | -469.5 [-1347.1, -52.6] |
| topping/sauce | 15 | 96.4 | 136.6 | 88.8 | -7.6 [-20.7, +104.2] |
| bowl | 72 | 57.6 [+20.2] | 47.4 [+23.6] | 47.9 [+2.8] | -9.7 [-26.2, +2.0] |
| plate | 82 | 46.1 [+29.4] | 45.3 [-4.3] | 39.5 [+0.9] | -6.6 [-17.1, +1.3] |
| size small (tercile) | 49 | 96.6 | 88.8 | 88.7 | -7.9 [-54.4, +28.6] |
| size mid | 48 | 42.1 | 34.3 | 28.6 | -13.5 [-31.4, +0.2] |
| size large | 57 | 38.5 | 39.2 | 33.1 | -5.4 [-14.8, +6.4] |

R3 (amodal) helps on stacked (36.0 median, -9.9 [-19.8, +0.0] vs R2) and plates (33.4), but not on isolated items (47.0, +3.5 vs R2) or bowls (50.6).

### 8.2 R2 vs SAM masks

Same items, n = 150: R2 (ground-truth masks) median APE 43.9, R2sam 44.6; d = +0.7 [-3.6, +3.7]. Mean signed 105.7 vs 129.7; <20 % 31 vs 30. SAM masks cost nothing measurable on the median; the mean overestimate grows (isolated: mean signed 189.5 vs 241.5).

### 8.3 Against v3 (development set)

Same rung definitions and code. R0, R1b, R2, R3 on v3 (n = 130 of 142): 64.9, 42.2, 37.0, 39.3; on v4 (n = 154 of 175): 54.1, 46.7, 44.6, 42.0.

- The final default is 7.6 pp worse on v4 than on v3 (44.6 vs 37.0); the gain over R0 is smaller (-9.5 [-17.1, -1.1] vs -28.0 [-37.8, -7.3]) mostly because R0 is better on v4 (54.1 vs 64.9) and R2 is worse. The previous rung deltas are all inside their CI in both sets.
- Ordering R2 over R1b holds in both sets (not significant in either). R3 is best on v4 (42.0) but R2 is best on v3; neither difference is significant, so which one is better is not established.
- Subsets (R2 median APE, v3 to v4): stacked 28.5 to 45.8 (much worse on v4), isolated 59.0 to 43.5 (better), bowl 62.7 to 47.9 (better). Plate on v3 was not compared. The two sets differ in composition (v4 has 175 items, 14 leaf items at about 1000 % error, 15 toppings), so the shift cannot be attributed to the pipeline alone; the v3 and v4 subset tables are in `final/stats.md` and `final/stats_v4.md`.
- SAM vs GT masks: v3 +1.0 [-6.0, +10.2], v4 +0.7 [-3.6, +3.7]; same conclusion.

### 8.4 Stated plainly

The final no-flag `run_meal` on synth v4 is 44.6 % median APE (mean APE 143.1 %, median signed +1.7 %, 29 % of items under 20 %). It is 20.6 pp above the 24 % error-budget harness and 29.3 pp above the 15.3 % all-oracle floor (both figures from v3 / SYNTH_STACK.md, not recomputed on v4). The target of 5 % median is not reached (3 % of items under 5 %), the harness gap is not closed, and the held-out result is worse than the development result (37.0 %). Leaves (about 1000 % over) and small items (about 89 % median) remain the dominant failures.
