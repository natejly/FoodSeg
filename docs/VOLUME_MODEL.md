# Learned, probabilistic per-item volume model: pre-declaration (2026-12-02)

Status: **DRAFT, results sections are appended below as they are produced.** Everything here is synthetic-sim only; no real-scan accuracy claim is made or supportable (4 real weighed items exist).

## Disclosure of ordering (read first)
* The M0-M3 code (`pipeline/eval/volmodel_fit.py`) carries its model declarations and fixed hyper-parameters in its docstring and was committed before any held-out score existed, but the **first asset-grouped CV of M0-M3 on the pool was run (and its numbers seen) before this document was committed**. Nothing was tuned afterwards: the hyper-parameters below are the ones in that first run.
* M4 (point networks) and M5 (Qwen semantics) are declared here before any of their numbers exist. The M4 cluster jobs were submitted before this file was committed; their configuration is in `scripts/bouchet/volmodel_m4.sbatch` and `pipeline/eval/volmodel_m4.py` (committed first), and one bug (calibration split removed most of the training scenes, fit 499 rows) was found in the first launch from the log line alone, before any M4 prediction was scored, and fixed (commit "calibration split keeps scenes").

## Pre-declared models
All predict per kept run_meal item; "geometric" = run_meal `volume_ml` (`v_pipe`). Gate = scenes with >= 2 kept items (the frozen stack's gate); every model returns the geometric volume elsewhere.

| id | model | target | inputs | uncertainty |
|---|---|---|---|---|
| M0 | geometric, uncorrected | | | none |
| M1 | frozen `stack_sam_v2.pkl` as is | log(true/geo) | 119 pipeline columns | CQR 80 % |
| M1cv | the stack's recipe refit inside every fold (`rm_model.Spec()` defaults, no 54-config grid) | log(true/geo) | pipeline columns only | CQR |
| M2 | HistGradientBoosting, depth 3, 200 iterations, lr 0.05, leaf 20, l2 1, heads q10/q50/q90 | log(true/geo) | pipeline columns + height-field columns (`eval/volmodel_pts.py`: footprint, hull ratio, solidity, height stats, perimeter contact with neighbours / dish, noise proxy, ...) | split-conformal (CQR) from inner group-OOF |
| M3 | same learner, direct | log(true) | same, with every volume-valued column removed (`volmodel_data.VOLUME_LIKE`) | CQR |
| M4 | PointNet, PointNet++-lite (+/- height embedding), DGCNN (EdgeConv, k = 12, 0.14 M params) | log(true/geo) (residual) or log(true) (direct) | per item: 256 item points + 128 neighbour-item points + 128 dish points within 25 mm, channels (x, y, h_dish, h_table, item/nbr/dish flags, abs nz) + scalars (log geo volume [residual only], item count, kind) | quantile (pinball) head, CQR on held-out calibration groups |
| M5 | M2 / M4 + Qwen3-VL-8B semantics: (a) structured shape attributes, (b) frozen name embedding (FiLM / concat, heavy dropout) | as M2 / M4 | + semantics | as M2 / M4 |
| allocation arm | predict each item's share of the scene total, keep the geometric scene total | log[(t_i/sum t)/(v_i/sum v)] | as M2 | none |

Validation: 5 folds disjoint in **group and scene** (group = NV-3D mesh asset, else `proc:<name>`; `volmodel_data.group_folds`). M5 additionally holds out by **food name** (`group_food`) so a food never appears in train and test. Metrics: strict per-item median APE (matched items + 100 % for every unmatched scored GT item of the gated scenes; close to, not identical with, `eval.honest_metric`), per-scan total APE (sum of the kept items' volumes vs the GT scored total), signed bias, scene-clustered bootstrap CIs (10 000 draws, seed 0), paired deltas on identical rows.
