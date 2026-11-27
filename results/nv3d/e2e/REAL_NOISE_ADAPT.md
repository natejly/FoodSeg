# Real-scan test of noise-adaptive pose refinement (2026-11-11)

Local run, no cluster, no tuning, no code edits. Question: on the two real phone scans (one meal, kiwi + sweet potato, depth noise about 5 mm), what does `pose_refine(noise_adapt=True)` do compared with the current default refinement and with raw ARKit poses?

Code state: the worktree `resume-precrash` as it was between about 20:25 and 20:52 on 2026-11-11, i.e. after the dish-surface wall guard and plate-clip gate commits (HEAD at the end of the session was `b6682718`; the tree carried other agents' uncommitted edits, including the opt-in `--partition` work, which is off). Results depend on that exact state.

## Commands

Temp copies of each scan dir (`conf depth rgb smooth_depth` symlinked, `meta.json` and `frames.jsonl` copied) under `/Users/natejly/.claude/jobs/d83f7522/tmp/realnoise/scans/`, so `lift.npz` was not written into `data/`. Outputs and logs are in `.../realnoise/out/`; driver `.../realnoise/run_all.sh`. Single-threaded env: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`; runs one at a time.

```
cd pipeline
# S = 20261017_212836_scan | 20261017_213105_scan ; M = /Users/natejly/Desktop/Thesis/results/real_meals/$S/masks
python -m foodscan.run_meal $T/scans/$S --masks $M --no-nutrition --out out/${S}_default.json
python -m foodscan.run_meal $T/scans/$S --masks $M --no-nutrition --out out/${S}_adapt.json --pose-refine-kw '{"use_masks": true, "raw": true, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object", "noise_adapt": true}'
python -m foodscan.run_meal $T/scans/$S --masks $M --no-nutrition --out out/${S}_raw.json --no-pose-refine
# determinism: the adapt command repeated on 212836 -> out/20261017_212836_scan_adapt2.json
```
The adapt kwargs are `POSE_REFINE_DEFAULT_KW` (run_meal.py line 57) plus `noise_adapt: true`.

## Results

Ground truth: kiwi 90.5 mL (95 g), sweet potato 252 mL (270 g); mass divided by handbook density, not measured volume. Volume = `volume_ml` (the headline field used in `FINAL_DEFAULTS.md`; when the carve is used it equals `volume_carved_ml`). Item ids: in 212836 id 1 = kiwi, id 2 = sweet potato; in 213105 id 1 = sweet potato, id 2 = kiwi.

| scan | item | arm | volume mL | signed error | refinement decision | sigma_hat / rho | pose move med / max mm, max rot deg | carve sigma = margin mm | support (lift mm) | runtime s |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | raw | 83.5 | -7.7 % | off | - | - | 5.44 (used) | dish surface, 5.0 | 26 |
| 212836 | kiwi | default | 100.9 | +11.5 % | accepted | 4.54 / 1.00 | 9.5 / 14.2, 3.25 | 2.31 (used) | dish surface, 6.2 | 148 |
| 212836 | kiwi | noise-adapt | 96.4 | +6.6 % | accepted | 4.54 / 1.62 | 18.4 / 26.5, 5.67 | 12.92, carve NOT used | dish surface, 8.4 | 148 |
| 212836 | sweet potato | raw | 230.7 | -8.5 % | off | - | - | 5.44 (used) | dish surface, 8.8 | 26 |
| 212836 | sweet potato | default | 259.4 | +2.9 % | accepted | 4.54 / 1.00 | 9.5 / 14.2, 3.25 | 2.31 (used) | dish surface, 5.5 | 148 |
| 212836 | sweet potato | noise-adapt | 253.0 | +0.4 % | accepted | 4.54 / 1.62 | 18.4 / 26.5, 5.67 | 12.92, carve NOT used | dish surface, 7.0 | 148 |
| 213105 | sweet potato | raw | 225.6 | -10.5 % | off | - | - | 4.39 (used) | dish surface, 5.0 | 24 |
| 213105 | sweet potato | default | 248.6 | -1.3 % | accepted | 3.31 / 1.00 | 7.8 / 11.9, 2.18 | 4.50 (used) | dish surface, 5.0 | 181 |
| 213105 | sweet potato | noise-adapt | 249.0 | -1.2 % | accepted | 3.31 / 1.18 | 10.6 / 13.6, 2.59 | 4.46 (used) | dish surface, 5.0 | 164 |
| 213105 | kiwi | raw | 82.4 | -9.0 % | off | - | - | 4.39 (used) | dish surface, 3.7 | 24 |
| 213105 | kiwi | default | 90.3 | -0.2 % | accepted | 3.31 / 1.00 | 7.8 / 11.9, 2.18 | 4.50 (used) | dish surface, 5.0 | 181 |
| 213105 | kiwi | noise-adapt | 90.1 | -0.5 % | accepted | 3.31 / 1.18 | 10.6 / 13.6, 2.59 | 4.46 (used) | dish surface, 5.0 | 164 |

Dish-surface "lift" is `support_local.dish_dz_mm` per item. The 5.0 values are the lower clamp (5 mm), not a measured number. Dish-surface fit status was "ok" in every arm. Raw-pose arms ran the same carve at the raw poses (fit table-residual sigma 5.4 and 4.4 mm).

Held-out refinement gains (food / object / all / silhouette; the acceptance rule is the food gain plus a silhouette check, thresholds divided by rho in the adapt arm):

| scan | arm | gain_food | gain_obj | gain_all | gain_sil | sil violation before -> after |
|---|---|---|---|---|---|---|
| 212836 | default | 0.539 | 0.555 | 0.531 | 0.798 | 5.2 % -> 2.3 % |
| 212836 | adapt | 0.649 | 0.668 | 0.663 | 0.874 | 2.5 % -> 0.5 % |
| 213105 | default | 0.313 | 0.337 | 0.271 | 0.465 | 1.0 % -> 0.7 % |
| 213105 | adapt | 0.317 | 0.358 | 0.266 | 0.494 | 0.6 % -> 0.4 % |

(Held-out RMS for adapt on 212836: food 6.73 -> 2.36 mm, all 6.71 -> 2.26 mm.)

Median absolute percentage error over the 4 items:

| arm | per-item APE (212836 kiwi, 212836 sweet potato, 213105 sweet potato, 213105 kiwi) | median APE |
|---|---|---|
| raw ARKit poses | 7.7, 8.5, 10.5, 9.0 | 8.7 % |
| default refinement | 11.5, 2.9, 1.3, 0.2 | 2.1 % |
| noise-adaptive refinement | 6.6, 0.4, 1.2, 0.5 | 0.8 % |

Determinism: `adapt` and `adapt2` on 212836 are identical (volumes 96.43571193692406 and 252.95941886177718 mL in both; same rho, sigma_hat, moves, gains, carve fields). Runtime of the repeat was 796 s versus 148 s, because the other local agent was loading the machine, not because of a code difference.

## What changed between default and noise-adaptive refinement

- sigma_hat from the new code: 4.54 mm (212836) and 3.31 mm (213105), giving rho 1.62 and 1.18. So the real scans are above the 2.8 mm reference, as expected, but 213105 is only mildly so (the brief assumed about 5 mm for both).
- Refinement was accepted in all four refined runs, default and adapt, on both scans. The default arm already accepted both scans, so "more accepted refinements" did not show up: there was nothing refused to rescue.
- Held-out gains are larger with adapt on 212836 (food 0.54 -> 0.65, silhouette violation 2.5 % vs 2.3 % before refinement down to 0.5 % vs 2.3 %) and about equal on 213105.
- Radial shrink: the simulation predicted the default solver shrinks the object by +1.3..1.9 mm at 5 mm noise and adapt removes that. The volume change is in that direction: where both arms used the carve (213105) the two volumes are within 0.4 % of each other (kiwi 90.3 vs 90.1, sweet potato 248.6 vs 249.0), i.e. no visible change, and rho there is only 1.18. On 212836 the volumes dropped (kiwi 100.9 -> 96.4, sweet potato 259.4 -> 253.0), which fits "less over-sized object" but see the next point; the signed errors do not show a clear shrink pattern (213105 volumes actually rose by 0.1-0.4 %).
- Pose motion was larger with adapt: median move 18.4 vs 9.5 mm on 212836 (max 26.5 vs 14.2 mm, max rotation 5.7 vs 3.3 degrees) and 10.6 vs 7.8 mm on 213105. A larger move is expected when gates are widened and the acceptance threshold lowered, but nothing here says the larger move is the more correct one.
- **Failure on 212836 under adapt:** the carve's own depth-noise estimate on the refined poses was 12.9 mm (default arm: 2.3 mm), above the carve's validity window (0.3-12 mm), so the carve switched itself off ("depth noise estimate 0.0129 outside (0.0003, 0.012)"), the table plane fit fell back to gravity (`gravity_fallback` true, tilt 3.3 degrees; raw 0.8, default 1.4), and the volumes reported for that arm come from the non-carve path (`volume_ml` 96.4 / 253.0; `volume_envelope_ml` 115.0 / 298.8, and mass in that arm is from the envelope: 90.9 g kiwi, 236.0 g sweet potato versus 95 g and 270 g). The refinement's own held-out check passed, yet the refined poses disagree with the table plane by about 13 mm of scatter. So the adapt-arm numbers on 212836 are not a like-for-like carve result, and the low error there (+6.6 %, +0.4 %) comes from a different volume route. The code did not report this as a refinement problem. On 213105 the carve stayed on (sigma 4.46 mm).

Direction versus the simulation: partly consistent (rho above 1 on both real scans, held-out and silhouette metrics improved on 212836, the object-size bias of the default arm on 212836 shrank), but it is not confirmed (no refusals to rescue, 213105 essentially unchanged, and the 212836 improvement arrives together with a carve switch-off and a plane fallback).

## What these data can and cannot show

Four items from one meal, two scans of the same plate, with ground truth that is mass divided by a handbook density (so it carries a density error of order several percent that is not in the numbers above), can show: that the code runs and is deterministic on real scans, that sigma_hat and rho are measurable there (4.5 and 3.3 mm), that refinement of any kind removes the roughly 9 % undersize of raw ARKit poses, and that adapt did not hurt on 213105 and changed the 212836 result through a failure-mode path. They cannot show: that adapt is better than default in general (the median APE of 0.8 % versus 2.1 % rests on four correlated items, two of which come from the carve being switched off, and the difference is comparable to the density error in the ground truth); that the pose moves are right (no ground-truth poses); or anything about generalisation to other foods, plates, noise levels or trajectories. The two scans are one meal and are not independent samples, so no statistical statement is supported. The simulated held-out evaluation (`scripts/bouchet/noise_final_submit.sh`) remains the only test of the acceptance and shrink claims.
