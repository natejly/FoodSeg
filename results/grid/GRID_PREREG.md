# Generalization-safe grid over FoodSeg pipeline settings: pre-registration (2026-11-30, branch nov-checkpoint)

Written and committed BEFORE any grid config is scored. Purpose: produce CANDIDATES with an honest estimate of selection optimism. Overfitting control is the deliverable, not the best number. No pipeline default is changed by this work. v5 and v6 are never read (v6 is being consumed by a confirmatory test); no GPU job, no cluster access; `OMP_NUM_THREADS=4`.

Everything is a CPU replay of outputs already in the repo. Code: `pipeline/eval/grid/splits.py` (committed with this file; writes `results/grid/keys/*.csv`), `pipeline/eval/grid/run_grid.py` (written after this commit; it must implement exactly this document, any deviation is listed in GRID_RESULTS.md under "Deviations").

## 1. Stages, knobs, defaults (32 configs in total, limit 50)

| stage | knob | values (default in bold) | replay source |
|---|---|---|---|
| V1 volume carve | shell model + view stride + hidden-volume model, as 6 named combos: L0 = legacy 0.7 mm shell, stride 2, no hidden term; C-d = derived shell, stride 2, none; C-f = derived shell, stride 2, frac; AC-d = derived shell, all views, none; **AC-f = derived shell, all views, frac** (= `main.SETTINGS` carve_shell_model True, carve_view_stride 1, carve_hidden_model "frac"); AC-r = all views, "reg" | `results/error_budget/hull_excess/{mf3d,nvc,mf3dd,nvd}.csv` columns `est_*` (clean) and `est_pr_*` (drifted, pose refinement on) |
| V2 pose refine (positive control) | pose_refine: off, **on** (legacy carve both) | same csvs, `est_default` (raw) vs `est_pr_default`, drifted sets only (refinement accepts 0% of clean scans, VERIFY.md) |
| S seg post-processing | arm (prompt + merge): **C0** = generic "food" + merge name, C1 = "single food item" + merge none, C2 = "single food item" + merge name; times rule on the kept items: **none**, vf02 (drop items < 2% of dish volume), vt05 (drop items < 5% of dish volume that touch another item), mg05 (merge a small fragment into a bigger touching same-name neighbour, ratio 0.5) = 12 configs | `results/seg_upgrade/cluster_pull_2026-11-29/dev06ff8224/{runs,ov}/{C0,C1,C2}` through `eval.seg_upgrade.extras.apply_rule` and `eval.honest_metric.scene_rows` (strict). Adapter arms (C3, g01-g12) are excluded: LoRA verdict "do not adopt", dev flattered by shared assets |
| M mass | density fallback when no table row matches: **kind median**, global median; `BULK_KIND_SCALE["solid"]`: **0.87**, 1.0; envelope ratio applied to a "single" item's carved volume: **1.28**, 1.0 = 8 configs | `results/error_budget/mass/items_F.json` + MF3D gt + predicted names (`eval.mass_budget.build`), `foodscan.density_table.estimate_mass` with the three constants patched in the replay process only |
| F fusion | rename fusion rule when the user types the name: F0 (override), **F1** (generic guard, adopted), F2 (+ hypernym test), F3 (+ conflict hedge) | `eval.user_hints.e1b` simulator (`outcome(..., {"name"}, ans, rule)`), 5 seeds, profiles LOW / MED / HIGH |

Knobs deliberately not in the grid because they cannot be replayed on CPU from local data: section 8 of GRID_RESULTS.md ("deferred").

## 2. Datasets per stage and what counts as a dataset

* V1: D1 MF3D clean (290 non-bowl objects), D2 NV-3D clean (99), D3 MF3D drifted + refinement (290), D4 NV-3D drifted + refinement (99). Truth as in the sources (mesh volume if watertight, else sheet volume; NV-3D mass / assumed density). D1 and D3 are the same objects under different pose error.
* V2: D3, D4 raw vs refined.
* S: D_g = gtrain + gval scenes (105), D_v3 = v3train + v3val scenes (69); 174 dev scenes, oracle names, arkit poses.
* M: MF3D watertight (125 of the 290; mesh volume) and MF3D non-watertight (165; sheet volume, noisier GT) as the two strata. NV-3D has no mass GT; synthetic plated mass tests only the generator's own density table. Only one real dataset exists for mass, so the cross-dataset criterion here is a cross-stratum criterion and says little about generalization to other data.
* F: the three simulated-user noise profiles LOW / MED / HIGH (E1 simulator), objects = MF3D single items. Same caveat: one dataset.

## 3. Grouped TUNE / TEST split (key lists in `results/grid/keys/`, produced by `pipeline/eval/grid/splits.py`)

| data | group | rule | TUNE / TEST items (groups) |
|---|---|---|---|
| MF3D (V1, M) | category | any category containing one of the 62 keys that fitted the hidden-volume constant (dev watertight) goes to TUNE; every other category by crc32(category) % 2 (0 = TUNE) | 210 / 80 (72 / 29) |
| NV-3D (V1) | category | crc32(category) % 2 | 53 / 46 (21 / 21) |
| seg dev | connected component of scenes that share an NV-3D asset | the one giant component (82 scenes) to TUNE, others by crc32(min scene id) % 2 | 112 / 62 scenes (29 / 47 comps) |
| fusion | category | E1's existing dev / held-out category split (TUNE = dev 139 objects, TEST = held-out 151) | 139 / 151 (49 / 52) |

So TEST contains only categories / assets that never appear in TUNE. Putting the fit-set categories in TUNE favours the current default on TUNE (its constant was fitted there), which makes the default harder to beat on TUNE: a conservative choice, and the TEST half then shows whether a challenger survives on foods the default was not fitted on.

Heavy past use (column `heavy` in the key files), evaluated as a sensitivity "excl. heavy": MF3D = the 62 fit-set keys; NV-3D = the dev half (pose-refine tuning, 58 keys); seg dev = every scene (seen by the prompt choice on a 40-scene subset, the `merge none` choice, the combiner grid and the extras rules; the sensitivity cannot be run and the whole S stage is flagged "not fresh, v6 is the clean test"); fusion = every object (E1 held-out was used twice, F1 was adopted after its failure analysis; flagged, no clean subset). MF3D 5 mm-noise set (63 keys) and the 18 analytic shapes are reported as non-criterion diagnostics only (the 63 are a subset of the MF3D keys; analytic shapes include the fit set). Synthetic plated v3/v4 per-item volumes are not used (v4 not pristine, HIGH overlap per AUDIT.md section 2.2).

## 4. Endpoints (existing scorers and bootstraps reused)

* V1, V2: per-object volume APE = |est / truth - 1|, median per dataset (single items, oracle masks: strict and ordinary APE coincide, nothing is missed). Bootstrap over groups (categories), not objects, 2,000 resamples, seed 0.
* S: strict per-item APE from `eval.honest_metric.scene_rows` (missed or merged-away GT items count 100), median per dataset, bootstrap over scene-groups (components). Matching uses the stored overlap files. Sanity check before use: default C0 and C1 over all 174 scenes must reproduce DEV.md (45.04, 31.34). Secondary (sensitivity, not criterion): group-sum APE and extras per scene, because `merge none` wins strict and loses group-sum (HONEST_METRIC.md).
* M: mass APE of the pipeline-style answer (pipeline carved volume x predicted name x table) = |m / weight - 1|, median per stratum. Secondary: kcal APE with the same name's per-100 g energy. Sensitivity: oracle names; drop the 8 objects whose weight / sheet volume is physically impossible.
* F: kcal APE median of the arm "H1|rule" (user must type the name) per profile; bootstrap over categories.

## 5. Selection rule (applied once, on TUNE only, identical for every stage)

1. For each dataset d and config c compute median APE on TUNE. Rank configs per dataset (1 = lowest APE, ties averaged).
2. Cross-dataset criterion, NOT the best single dataset: R_worst(c) = max over datasets of rank, R_mean(c) = mean rank. Lower is better.
3. One-standard-error rule against the default: Delta_d(c) = median APE_d(c) - median APE_d(default) (pp, negative = better). J(c) = max_d Delta_d(c) (the worst dataset). SE(c) = standard deviation of J over 2,000 group-bootstrap replicates (groups resampled independently within each dataset, config and default paired on the same resample). A config is eligible only if J(c) < -SE(c): better than the default on EVERY dataset by more than 1 SE of the worst one.
4. Pick = the eligible config with the lowest (R_worst, R_mean, J); if none is eligible the default stays. A tie in median APE below 0.05 pp counts as no difference.
5. Then TEST is scored once for the pick, the default and all configs (a single call; the script refuses to run the TEST stage twice, it writes `results/grid/test_scored.json`). TEST is never used to choose.

Reported per stage: per-knob sensitivity (marginal change of the median over the other knobs; spread across the knob's values; a knob whose full range moves worst-dataset TUNE APE by less than 0.5 pp, or by less than its SE, is called FLAT = do not tune), pick vs default on TUNE and TEST per dataset, TUNE-minus-TEST gap of the pick and of the five best configs by (R_worst, R_mean) (selection optimism; TUNE and TEST are different foods so part of the gap is data difficulty, which is why the default's own gap is shown next to it), sensitivity excluding heavy keys, the deferred GPU knobs and "what this does NOT show".

## 6. What would count as a finding

A config that beats the default by > 1 SE on every TUNE dataset AND keeps the sign on TEST on every dataset with a paired CI that excludes 0 is a CANDIDATE for fresh-data confirmation, never an adoption. A config that wins TUNE but not TEST is reported as selection optimism. A flat knob is a result.

## 7. Known weaknesses stated in advance

* Replays reuse past runs: the V1 columns come from the code state at their run time (the default AC-f column reproduces the recorded default, 3.66 / 1.98), not re-run.
* Several knobs have already been tuned on parts of these data (AUDIT.md section 2.1); the TEST halves of MF3D / NV-3D are not new objects with respect to the whole project (keys appear in ~100 developer output dirs), only unseen categories with respect to this grid.
* All sets are simulated or single-item MF3D; nothing here speaks to real plates.
