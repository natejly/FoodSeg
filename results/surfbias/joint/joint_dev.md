### Frozen joint model: view (nightgen train 319 carve items, 35 scenes); far-items join rate over DEV carve rows at B / NP: 0.81

#### target T1 = hidden + far: out-of-sample error of the predicted unseen volume on DEV-40, % of V_true (median / p90 / mean abs error, signed median, Spearman)
| model | B: n: med / p90 / mean / signed / rho | P: n: med / p90 / mean / signed / rho | NP: n: med / p90 / mean / signed / rho |
|---|---|---|---|
| stock | 83: 8.9 / 40.8 / 15.6 / -8.7 / 0.77 | 122: 7.4 / 35.3 / 13.5 / -7.2 / 0.79 | 122: 4.5 / 28.3 / 10.0 / -3.7 / 0.75 |
| scale | 83: 6.3 / 33.1 / 12.0 / -2.7 / 0.77 | 122: 6.0 / 28.8 / 10.6 / -1.6 / 0.79 | 122: 5.4 / 21.7 / 9.0 / +1.6 / 0.75 |
| fp | 83: 7.3 / 34.2 / 12.2 / -3.2 / 0.76 | 122: 5.7 / 29.3 / 10.7 / -2.1 / 0.77 | 122: 5.4 / 22.8 / 9.0 / +1.6 / 0.74 |
| hc | 83: 5.4 / 31.4 / 11.0 / -1.9 / 0.80 | 122: 5.5 / 27.6 / 10.0 / -2.2 / 0.77 | 122: 5.0 / 22.4 / 8.5 / +2.6 / 0.74 |
| ov | 83: 7.1 / 32.5 / 12.3 / -3.5 / 0.75 | 122: 5.8 / 27.7 / 10.8 / -1.9 / 0.73 | 122: 6.1 / 22.1 / 9.3 / +1.9 / 0.68 |
| ext | 83: 7.5 / 33.7 / 12.3 / -3.2 / 0.74 | 122: 5.9 / 28.9 / 10.8 / -2.2 / 0.76 | 122: 5.4 / 22.4 / 9.2 / +1.5 / 0.76 |
| view (frozen) | 83: 6.7 / 29.4 / 11.8 / +0.2 / 0.62 | 122: 6.2 / 26.9 / 10.2 / -0.3 / 0.66 | 122: 5.9 / 20.1 / 9.1 / +2.2 / 0.57 |
| hull | 83: 5.9 / 28.2 / 11.8 / -3.1 / 0.72 | 122: 6.3 / 26.3 / 10.4 / -0.5 / 0.69 | 122: 7.3 / 19.6 / 9.8 / +4.2 / 0.57 |
| all | 83: 6.2 / 28.2 / 11.5 / -0.0 / 0.66 | 122: 6.2 / 26.3 / 10.0 / -0.9 / 0.69 | 122: 5.4 / 25.7 / 9.0 / +2.9 / 0.63 |
| two | 83: 6.3 / 28.2 / 11.7 / -0.7 / 0.66 | 122: 6.2 / 26.8 / 10.1 / -1.4 / 0.68 | 122: 5.5 / 27.3 / 9.2 / +2.8 / 0.63 |
paired change of the frozen model's abs error vs stock (percentage points of V_true; mean over items, scene-clustered 95 % CI): B: -3.82 [-6.09, -1.53]; P: -3.38 [-5.22, -1.56]; NP: -0.97 [-2.53, 0.54]

#### target T2 = hidden + far cavity (FARFIX): out-of-sample error of the predicted unseen volume on DEV-40, % of V_true (median / p90 / mean abs error, signed median, Spearman)
| model | B: n: med / p90 / mean / signed / rho | NP: n: med / p90 / mean / signed / rho |
|---|---|---|
| stock | 83: 7.7 / 39.9 / 14.6 / -6.9 / 0.74 | 83: 4.8 / 34.4 / 11.5 / -4.7 / 0.76 |
| scale | 83: 7.4 / 32.7 / 12.3 / -0.3 / 0.74 | 83: 5.1 / 26.0 / 9.7 / +1.1 / 0.76 |
| fp | 83: 7.7 / 32.5 / 12.3 / -0.9 / 0.73 | 83: 5.1 / 26.4 / 9.7 / +0.8 / 0.75 |
| hc | 83: 6.1 / 30.4 / 11.5 / -0.7 / 0.73 | 83: 5.0 / 23.9 / 9.2 / +2.5 / 0.77 |
| ov | 83: 7.5 / 31.7 / 12.3 / -1.1 / 0.73 | 83: 5.9 / 26.8 / 9.9 / +1.4 / 0.70 |
| ext | 83: 7.8 / 32.6 / 12.4 / -1.1 / 0.72 | 83: 4.8 / 27.8 / 10.1 / +1.1 / 0.77 |
| view (frozen) | 83: 7.5 / 27.5 / 12.1 / +1.4 / 0.63 | 83: 6.0 / 24.9 / 10.0 / +1.4 / 0.58 |
| hull | 83: 6.0 / 27.7 / 11.7 / -0.7 / 0.71 | 83: 7.2 / 26.3 / 10.7 / +4.0 / 0.59 |
| all | 83: 7.1 / 26.6 / 11.9 / +1.5 / 0.64 | 83: 5.2 / 27.2 / 10.1 / +2.9 / 0.64 |
| two | 83: 7.2 / 26.5 / 12.0 / +1.4 / 0.64 | 83: 5.5 / 29.2 / 10.6 / +2.8 / 0.64 |
paired change of the frozen model's abs error vs stock (percentage points of V_true; mean over items, scene-clustered 95 % CI): B: -2.54 [-5.15, -0.16]; NP: -1.44 [-3.31, 0.46]

#### per-item APE with the unseen-volume model replacing `frac` (carve-path items; plane items unchanged), paired vs stock, scene-clustered 95 % CI

| rung | model | per-item APE stock -> model | paired change | signed % stock -> model | per-scan APE | top-10 far items: share of far mass removed by the extra subtraction |
|---|---|---|---|---|---|---|
| B | scale | 16.6 -> 14.0 [9.4, 18.7] | -4.5 [-5.8, 0.0] | 12.0 -> 7.3 | 9.3 | 16 % of 387 mL |
| B | view | 16.6 -> 13.7 [10.1, 18.1] | -5.2 [-7.2, 0.0] | 12.0 -> 4.4 | 10.5 | 25 % of 387 mL |
| P | scale | 10.9 -> 11.0 [6.8, 14.7] | -4.9 [-5.8, -2.9] | 9.6 -> 3.6 | 7.4 | 16 % of 404 mL |
| P | view | 10.9 -> 10.9 [8.3, 14.4] | -5.6 [-7.0, -1.7] | 9.6 -> 1.5 | 8.9 | 20 % of 404 mL |
| NP | scale | 7.1 -> 8.0 [7.1, 10.0] | -0.8 [-4.6, 3.3] | 3.0 -> -3.0 | 5.6 | 16 % of 393 mL |
| NP | view | 7.1 -> 9.6 [7.7, 11.2] | 0.9 [-3.2, 2.7] | 3.0 -> -3.0 | 6.1 | 20 % of 393 mL |

compensation rule (improvement at >= 2 of 3 rungs with the CI excluding 0 and no rung significantly worse; else a compensation): scale: B ns, P better, NP ns; view: B ns, P better, NP ns
