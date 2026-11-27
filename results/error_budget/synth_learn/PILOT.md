# Pilot: learned per-item volume estimator on v3 train features (PARTIAL, cluster connection lost)

Status: select, tab, lc, nn finished (jobs 32969349, 32969350, 32969951); results pulled to `pilot/`. The CNN job 32969351 is still pending in the queue (section 7 to be filled). Primary model = amodal-free `best_clean` (base carve_model_ml, class columns, no amodal columns, absolute-error loss, depth 6, 300 iterations).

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

## Breakdown (median APE %, bias in %; best_clean vs the unlearned estimates; `pilot/breakdown.csv`)

Baselines: shipped default = harness R0 `v_r0_ml` (drift poses, GT dish support, GT masks, shell 0.7); geometric full stack = `v_stack_ml` (R4); `v_r2_ml` = R2 shell model.

| subset | n val | learned val | R0 val | stack val | R2 val | n OOF | learned OOF (strict) | R0 OOF | stack OOF | R2 OOF |
|---|---|---|---|---|---|---|---|---|---|---|
| all, solid GT | 82 | 13.4 (+1.2) | 20.1 (-10.9) | 18.5 (+5.1) | 20.7 (-3.0) | 806 | 16.8 (-1.3) | 24.5 (-9.5) | 20.3 (+8.1) | 22.7 (-2.7) |
| all, leafy alt GT | 82 | 13.5 (-2.5) | 19.2 | 17.8 | 20.3 | 806 | 16.9 (-4.0) | 23.5 | 19.6 | 22.0 |
| non-leaf | 75 | 13.2 | 19.1 | 15.2 | 18.4 | 767 | 16.2 | 23.1 | 18.8 | 21.4 |
| leaf, solid GT | 7 | 88.0 | 568 | 624 | 624 | 39 | 87.7 | 649 | 682 | 682 |
| leaf, envelope GT | 7 | 79.2 (-79) | 41.4 | 32.9 | 32.9 | 39 | 85.1 (-85) | 41.8 | 35.3 | 35.3 |
| isolated (no touching neighbour) | 10 | 2.2 | 4.3 | 5.0 | 5.0 | 45 | 5.3 (+1.8) | 5.1 | 6.0 | 6.0 |
| stacked | 72 | 15.4 | 25.3 | 20.2 | 23.1 | 761 | 18.1 | 25.4 | 21.5 | 24.4 |
| kind pile | 34 | 13.1 | 14.9 | 11.0 | 14.2 | 361 | 14.9 | 20.9 | 16.7 | 19.6 |
| kind liquid | 8 | 20.7 | 7.4 | 21.9 | 19.8 | 157 | 16.2 (+5.0) | 21.1 | 23.2 | 19.6 |
| kind puree | 13 | 20.7 | 37.1 | 20.2 | 37.1 | 98 | 15.7 | 26.6 | 17.7 | 24.1 |
| kind solid | 17 | 11.2 | 23.5 | 28.8 | 25.4 | 71 | 18.6 | 21.9 | 18.1 | 21.4 |
| kind pieces | 1 | 9.4 | 9.7 | 4.6 | 5.1 | 35 | 20.7 (-13.1) | 29.0 | 19.2 | 24.4 |
| kind topping | 2 | 61.0 | 29.9 | 13.1 | 50.9 | 41 | 19.9 (-13.3) | 36.0 | 22.6 | 37.3 |
| size small (GT tercile) | 34 | 27.2 (+14.5) | 45.7 | 40.4 | 45.3 | 277 | 25.6 (+10.3) | 38.6 | 31.7 | 38.6 |
| size mid | 21 | 15.2 | 24.9 | 19.1 | 21.2 | 349 | 16.5 | 22.7 | 20.1 | 21.2 |
| size large | 27 | 6.2 | 9.7 | 6.0 | 7.1 | 180 | 9.4 (-4.8) | 12.5 | 11.2 | 11.4 |

Honest reading: the gain is concentrated in stacked, small and mid items. Leafy items are not fixed (solid GT is a 0.6 mm cloth sheet; the model learns roughly "predict small" and under-predicts the envelope by 80 %). The learned model does not beat v_stack on val for kinds pile and liquid, n is 8-34 per kind so these cells are noise-limited. Isolated items are near 5 % already for every estimator (n = 10 val, 45 OOF). "Isolated" here = no touching neighbour in the 3 mm maps.

## Uncertainty and flag rule (q10 / q50 / q90 HGB quantile models + 10-member scene bag; `pilot/calibration.json`, `flag_best_clean.csv`)

* The quantile intervals are over-confident: nominal 80 % band q10-q90 covers 56.5 % of train OOF items and 58.5 % of val items (best: 59.9 % / 63.4 %). Tails: GT below q10 in 20.2 % / 19.5 % (nominal 10), GT below q90 in 76.7 % / 78.0 % (nominal 90). The bands are too narrow, mainly on the high side of the tail, so interval width is a ranking signal, not a calibrated probability. A conformal rescale of the log width would be needed before reporting intervals.
* Flag rule = drop items whose q90-q10 log width exceeds the OOF quantile threshold (thresholds from train OOF only, applied unchanged to val). Median APE among kept items (best_clean):

| kept share (OOF rule) | OOF kept, med APE, share < 10 % | val kept, med APE, share < 5 % / < 10 % |
|---|---|---|
| 100 % | 100 %, 16.8 %, 32.5 % | 100 %, 13.4 %, 23.2 % / 41.5 % |
| 80 % | 80.0 %, 14.4 %, 38.6 % | 79.3 %, 13.1 %, 29.2 % / 47.7 % |
| 60 % | 60.0 %, 14.1 %, 39.5 % | 58.5 %, 8.7 %, 35.4 % / 58.3 % |
| 50 % | 50.0 %, 13.2 %, 41.4 % | 50.0 %, 7.9 %, 36.6 % / 61.0 % |
| 30 % | 30.0 %, 9.7 %, 51.2 % | 32.9 %, 7.2 %, 40.7 % / 59.3 % |

Flagging helps (OOF 16.8 -> 9.7 % at 30 % kept; val 13.4 -> 7.2 %), but even the most confident 30 % sit at ~10 % median APE out of fold, and only about half of that subset is within 10 %. The bag-std rule (ensemble disagreement) behaves similarly (kept 50 %: OOF 12.5 %, val 7.5 %). Neither rule gives a "<5 %" subset.

## Learning curve (`pilot/lc.csv`, `lc_fit.json`; strict folds, 5 random scene subsets per N; "CV" = pooled OOF over the 806 items with the training side clipped to the fold's pool (about 161 scenes), "val" = fit on N random train scenes, scored on the fixed 82 val items)

best_clean, mean over reps (median APE %, log-MSE):

| scenes N | CV med APE | CV log-MSE | val med APE | val log-MSE |
|---|---|---|---|---|
| 10 | 23.9 | 0.517 | 20.8 | 0.756 |
| 20 | 23.6 | 0.480 | 23.1 | 0.657 |
| 40 | 21.9 | 0.452 | 19.8 | 0.598 |
| 80 | 19.4 | 0.311 | 16.0 | 0.422 |
| 160 | 17.0 | 0.198 | 13.5 | 0.265 |
| 240 (CV pool: 161) | 16.8 | 0.190 | 13.4 | 0.222 |

(best, tuned for the base v_stack_noclass: CV 19.6, 21.0, 19.5, 18.8, 16.4, 16.0 %.) The curve has not flattened: between 80 and 160 scenes the CV median APE drops 2.4 points and the log-MSE 0.11. Power-law fits a + b N^-c (scipy, a in [0, 10]) put the asymptote at the lower bound a = 0 for every curve (per-rep asymptotes 0 to 5 %), i.e. the asymptote is NOT identified: the data only say "still falling, slowly". Extrapolating the fitted curve (c = 0.08-0.16 for median APE, 0.31 for log-MSE): CV median APE at 2x the last N is 15.9 % and at 10x is 12.9 % (best_clean; 14.2 % for best); val 12.2 % and 9.4 %. The fits are unconstrained from below and the exponent is small, so a 10x extrapolation is a guess, not a bound; log-MSE would fall from 0.19 to 0.12 at 10x. Reaching 5 % median APE by data alone is not supported by this curve.

## kNN ambiguity floor (`pilot/nn_floor.json`, `nn_k*.csv`)

What it measures: for every item, the k nearest items from OTHER scenes and OTHER mesh assets (strict folds) in a standardised space of observable features (log of footprint area, max/mean height, plane-closed volume, carve volume, hull volume, R2 volume; circularity, elongation, h/sqrt(area), top-seen fraction, porosity, contact fraction, under-neighbour fraction, roughness; optionally the item kind one-hot with weight 3). The spread of log GT among those neighbours is the robust sigma (MAD) of GT given "looks the same in these features"; exp(MAD) - 1 is the APE-equivalent, i.e. the median APE of a predictor that guesses the neighbour median if the neighbour set were representative of the item. It is an upper-ish estimate of the ambiguity floor of THIS feature set, not of all information in the scan: neighbours are not identical (distance > 0), the 64x64 grids and unlisted columns are not in the space, and MAD of few samples is biased low (k = 3) while a distant neighbourhood biases it high (k = 10). It answers "how much do items that look alike in these summary features differ in true volume".

Results (APE-equivalent %, items split into 5 quintiles by neighbour distance; `nearest` = quintile of closest neighbourhoods; `d->0` = intercept of a straight-line fit of the quintile medians against distance):

| config | all items | nearest quintile | d -> 0 intercept | kNN-median predictor median APE |
|---|---|---|---|---|
| k = 5, with kind | 20.0 | 7.9 | 9.7 | 22.2 |
| k = 5, no kind | 20.7 | 12.0 | 6.0 | 35.3 |
| k = 3, with kind | 6.4 | 4.1 | 2.9 | 23.4 |
| k = 10, with kind | 27.9 | 14.3 | 13.5 | 26.6 |
| k = 10, no kind | 30.1 | 15.5 | 9.0 | 36.9 |

Same with log(GT/R2) instead of log GT, k = 5 with kind: 13.4 % overall, 7.8 % nearest, 6.5 % at d -> 0. The spread falls with distance in every configuration (k = 5 with kind: 7.9, 16.2, 20.2, 21.2, 22.1 % across quintiles), so the neighbours-too-far component is large and the extrapolation to d = 0 is the relevant number: about 3-10 %, with the k = 5 with-kind estimate (9.7 %, 7.8 % in the ratio target) the least biased of the set. Conclusion: with this summary-feature set, near-identical items already differ by roughly 8-10 % in true volume (median-APE equivalent), so a <5 % median APE is not a safe expectation from these features alone; the k = 3 number (3-4 %) is the optimistic bound and is biased low. A larger pool (GEN's 500+ scenes) is needed before this probe gets close to d = 0 (the nearest-quintile distance is still 1.07 standardised units).

## CNN (height-map grids + tabular)

Pending: job 32969351 was still queued (gpu_rtx6000) at the time of writing; results will land in `pilot/cnn.json` and be added here.

## Reproduce and final pipeline (prepared, NOT run; no held-out dir was read)

```
bash scripts/bouchet/synthlearn_sync.sh                        # push code + sbatch to $PROJ/resume_synthlearn/code_model
cd $PROJ/resume_synthlearn/code_model
sbatch synthlearn_final.sbatch                                  # merge train+gen_train / val+gen_val, select, tab, lc, nn, FREEZE -> final_run/frozen/{model.pkl,model_noclass.pkl,FROZEN.json,frozen.ok}
sbatch --partition=gpu_rtx6000 --gres=gpu:1 --export=ALL,STAGES=cnn,OUT=$PROJ/resume_synthlearn/final_run,TRAIN="$R/feats/train $R/feats/gen_train",VAL="$R/feats/val $R/feats/gen_val" synthlearn_train.sbatch   # optional CNN
# later, only when told to (each set scored once; marker final_run/heldout/looks/<name>.done, every look in looks.log; FORCE=1 = a further counted look):
sbatch synthlearn_score.sbatch                                  # test_v4, test_v3test, test_v4novel
rsync -a --max-size=5M bouchet:$PROJ/resume_synthlearn/final_run/ results/error_budget/synth_learn/final_run/
```
Finished stages leave `.done_<stage>` in the output dir and are skipped on resubmission (`--redo` to force). The sbatch refuses a TRAIN/VAL containing `test`, `novel` or `v4`. Scoring writes `heldout/<set>/{table.csv, breakdown.csv, preds.csv, summary.json}` with: n, median APE (+ scene-clustered bootstrap CI, 10000, seed 0), signed bias, mean, p90, share < 5/10/20 %, paired deltas (median and mean APE) vs the shipped default R0 `v_r0_ml` and vs the geometric full stack R4 `v_stack_ml`, leafy envelope alt GT, per kind / isolated vs stacked / size tercile, q10-q90 coverage and the flag rule with thresholds frozen from train OOF; estimators: shipped R0, geometric R2, geometric R4, learned primary (amodal-free, class-aware), learned no-class ablation, and their bagged variants.

Single-model fit and one-off scoring: `python -m eval.synthlearn_train fit --train D.. --selection <sel>.json --which best_clean --out CKPT` and `score --ckpt CKPT.pkl --feats DIR` (from `pipeline/`, `PYTHONPATH=.`). Tests: `PYTHONPATH=. python -m pytest synth_learn/tests/test_model.py synth_learn/tests/test_final.py -q` (14 pass on the cluster env, job 32973552).
