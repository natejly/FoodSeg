# Pilot: learned per-item volume estimator on v3 train features (PARTIAL, cluster connection lost)

Status: the select and tab stages finished (job 32969349 and 32969350). The learning-curve and kNN stage (job 32969951) and the CNN stage (job 32969351) were submitted but their results are NOT in this file: the bouchet ControlMaster expired (Duo) before they could be pulled. Output of everything is in `$PROJ/resume_synthlearn/pilot/` on the cluster (small CSV/JSON). Numbers below were read from job logs and `headline.csv` / `selection.json` before the connection dropped. Calibration, flag rule, breakdown tables, learning-curve fit, kNN floor and CNN are written to `pilot/` but not yet read; they are marked TODO.

## Setup

* Train = v3 train feature dir (240 scenes, 806 scored items: harness-ok and GT > 1 mL), val = v3 val dir (30 scenes, 82 items; val assets, a train-pool validation set, no test data touched).
* Target y = log(GT volume_ml / base), HistGradientBoosting (sklearn, no lightgbm/xgboost in env), features `feature_columns(use_class=...)`, optionally minus the amodal-derived columns (`amodal_add_*`, `v_r3`, `v_stack*`, `sauce_layer`, `a_obs`).
* CV, selection only on train: `strict` = 5 folds disjoint in scenes AND mesh assets (mesh items folded by asset, procedural items by scene; train = other folds' scenes holding no test item, ~60 % of data), `scene` = plain scene-grouped 5-fold. Val is never used for selection.
* Metric: median APE vs shipped solid GT. CI: scene-clustered bootstrap, 10000, seed 0.

## Selection (median APE %, strict CV / scene CV / val), default hyper-parameters, 56 base x column x loss variants (`pilot/selection.csv`)

Raw unlearned bases on train: v_stack 20.5 (HARNESS.md). Learned, selected rows:

| base, columns, loss | strict CV | scene CV | val |
|---|---|---|---|
| v_stack_ml, all cols, sq | 18.1 | 16.1 | 18.5 |
| v_stack_ml, all cols, abs | 17.4 | 14.8 | 14.2 |
| v_r2_ml (no amodal in base), all cols, abs | 17.6 | 15.2 | 14.0 |
| v_r2_ml, no amodal cols, abs | 18.6 | 15.9 | 14.4 |
| v_stack_noclass_ml, all cols, abs | 16.8 | 15.1 | 15.8 |
| v_stack_noclass_ml, no amodal cols, abs | 17.1 | 15.0 | 15.6 |
| carve_model_ml, all cols, abs | 17.4 | 15.3 | 17.3 |
| carve_model_ml, no amodal cols, abs | 18.0 | 15.3 | 16.5 |
| hull_convex_ml, all cols, abs | 17.9 | 14.9 | 17.4 |
| direct log GT, all cols, abs | 22.2 | 15.9 | 18.7 |
| direct log GT, no class, no amodal, abs | 27.7 | 20.3 | 18.7 |
| any base, no class (`use_class=False`) | 17.1-27.7 | 15.2-20.9 | 15.2-25.2 |

Reading: learning lifts the geometric stack by about 2-4 points of median APE in CV (20.5 -> 16-18) and the plateau is ~16-17 % strict. The strict (scene+asset disjoint) CV is 1-3 points worse than scene CV, so mesh identity helps; val (8 unseen meshes, n = 82) lands 14-19 % but one row differs from the next by 1-5 points from noise alone (CI on one val median is about +-5 points). Direct log-GT is clearly worse than a ratio to a geometric base. Squared-error loss is worse than absolute-error loss for the median-APE target. No variant gets near 5 %.

## Tuned models (hyper-parameter grid on strict CV only, `pilot/tuning_*.csv`, `selection.json`)

| model | spec | strict OOF med APE [95 % CI] | val med APE [CI] | paired vs v_stack_ml (OOF / val) |
|---|---|---|---|---|
| best | base v_stack_noclass_ml, class cols, amodal cols, abs, depth 4, 300 it | 16.0 [14.7, 17.9] | 14.9 [9.3, 21.3] | -4.3 [-5.8, -2.3] / -3.6 [-10.6, +2.9] |
| best_clean | base carve_model_ml, no amodal cols, abs, depth 6, 300 it | 16.8 [15.5, 18.6] | 13.4 [9.0, 16.8] | -3.5 [-5.1, -1.4] / -5.1 [-13.7, +1.7] |
| ref stack, all cols, sq | v_stack_ml | 18.1 [17.0, 19.9] | 18.5 [13.8, 23.8] | -2.2 / -0.0 |
| ref v_r2, no amodal, sq | v_r2_ml | 19.2 [17.3, 20.7] | 19.3 [12.8, 25.0] | -1.1 / +0.8 |
| ref direct, no amodal, sq | log GT | 25.4 [22.2, 27.8] | 19.8 [15.8, 24.4] | +5.1 / +1.3 |

The OOF numbers of best / best_clean are optimistic: the hyper-parameters and the variant were chosen on the same strict folds (about 1 point of selection bias is plausible). The val numbers are unbiased but their CIs are wide: val does not exclude "no gain" (the paired CI against v_stack_ml spans zero).

## Amodal in-sample caveat (HARNESS s.6.4)

`amodal_add_ml`, `v_r3`, `v_stack_ml` and the sauce layer were fitted on v3 train rows, so on train they are better than on any held-out set, and a learner can over-trust them. Evidence from this pilot: in CV the amodal-based variants win by 0.7-1.2 points (best 16.0 vs best_clean 16.8 strict), on held-out val the clean variant is better (13.4 vs 14.9, inside noise). Dropping the amodal columns changes the CV by 0.5-1 point and val by -1 to +1.5 points, i.e. the amodal columns do not demonstrably help out of sample. Recommendation: use an amodal-free base (`carve_model_ml` or `v_r2_ml`) and `drop_amodal=True` as the default for scoring any held-out set; keep `v_stack_noclass_ml` / amodal columns only as an ablation, and require them to win on a fresh val fold (GEN's new val-fold scenes are out-of-sample for the amodal model only if they are not v3 train) before trusting them. Class columns (kind) help with squared-error loss (2-5 points) but little with absolute-error loss on a geometric base (0.5-1 point strict CV).

## TODO (results exist on the cluster, not yet read; pull and fill in)

`pilot/calibration.json`, `flag_best*.csv` (q10-q90 coverage and the width flag rule, thresholds from OOF applied to val), `breakdown.csv` (per kind, isolated/stacked, size tercile, leaf alt-GT), `lc.csv` + `lc_fit.json` (learning curve and power-law asymptote), `nn_floor.json` + `nn_k*.csv` (kNN ambiguity floor), `cnn.json` (height-map CNN, OOF and val, blend with GBM).

## Reproduce

```
bash scripts/bouchet/synthlearn_sync.sh                                 # push code to $PROJ/resume_synthlearn/code_model
cd $PROJ/resume_synthlearn/code_model
TRAIN=$PROJ/resume_synthlearn/feats/train sbatch --export=ALL,STAGES=select synthlearn_train.sbatch
TRAIN=... sbatch --dependency=afterok:<sel> --export=ALL,STAGES=tab+lc+nn synthlearn_train.sbatch
TRAIN=... sbatch --partition=gpu_rtx6000 --gres=gpu:1 --export=ALL,STAGES=cnn synthlearn_train.sbatch
# pull
rsync -a bouchet:$PROJ/resume_synthlearn/pilot/ results/error_budget/synth_learn/pilot/
```
Final model + checkpoint and one-shot scoring (run from `pipeline/` with `PYTHONPATH=.`):
```
python -m eval.synthlearn_train fit --train $R/feats/train $R/feats/gen_* --selection $R/pilot/selection.json --which best_clean --out $R/final/model
python -m eval.synthlearn_train score --ckpt $R/final/model.pkl --feats <feature dir> --out preds.csv
```
Tests: `cd pipeline; PYTHONPATH=. python -m pytest synth_learn/tests/test_model.py -q` (13 tests, pass on cluster env).
