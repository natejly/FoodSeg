Frozen checkpoint thr=0.3 kcal=0.851695 (3 nets)

### v4 test

n = 176 items (67 soft, 109 rigid, 101 stacked >= 10%, 26 leafy). Baseline reproduction max |oracle-script base - feature auto| = 0.000 mL.

**all** (n=176)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 32.3 | 114.7 | +62.4 / -16.5 |
| p10 hull fill | 28.3 | 154.2 | +116.5 / -6.6 |
| oracle stacked restore | 21.0 | 118.5 | +99.2 / +1.7 |
| learned (model volume) | 31.1 | 112.7 | +75.8 / -4.4 |
| learned hybrid (auto + hidden columns next to neighbours) | 28.5 | 123.0 | +88.6 / -4.9 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 28.4 | 119.0 | +82.4 / -5.8 |
| ablation: hybrid without neighbour gate | 27.8 | 124.6 | +91.5 / -2.2 |

**soft** (n=67)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 26.8 | 31.2 | -30.6 / -26.8 |
| p10 hull fill | 21.7 | 25.5 | -19.9 / -16.1 |
| oracle stacked restore | 9.9 | 25.7 | +0.2 / -5.8 |
| learned (model volume) | 15.6 | 23.7 | -12.9 / -7.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 14.4 | 22.4 | -13.4 / -6.9 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 14.3 | 22.6 | -14.2 / -6.9 |
| ablation: hybrid without neighbour gate | 15.4 | 22.4 | -11.6 / -5.4 |

**rigid** (n=109)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 36.0 | 166.0 | +119.6 / -10.4 |
| p10 hull fill | 39.7 | 233.3 | +200.4 / +8.0 |
| oracle stacked restore | 29.5 | 175.5 | +160.1 / +12.7 |
| learned (model volume) | 46.7 | 167.4 | +130.4 / +3.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 38.3 | 184.8 | +151.3 / +8.2 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 39.4 | 178.3 | +141.7 / +1.2 |
| ablation: hybrid without neighbour gate | 39.4 | 187.4 | +154.8 / +8.7 |

**stacked (>= 10% footprint)** (n=101)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 37.3 | 59.2 | -14.3 / -33.6 |
| p10 hull fill | 32.2 | 68.0 | +16.7 / -16.1 |
| oracle stacked restore | 20.8 | 65.5 | +47.5 / +3.9 |
| learned (model volume) | 34.3 | 65.8 | +15.7 / -9.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 31.1 | 61.2 | +15.8 / -10.3 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 30.6 | 59.7 | +11.8 / -10.9 |
| ablation: hybrid without neighbour gate | 31.8 | 61.9 | +17.9 / -10.1 |

**not stacked (< 10%)** (n=75)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 22.1 | 189.4 | +165.7 / -2.9 |
| p10 hull fill | 23.8 | 270.3 | +250.9 / +1.8 |
| oracle stacked restore | 22.1 | 189.9 | +168.9 / -1.0 |
| learned (model volume) | 25.7 | 175.9 | +156.7 / +3.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 20.1 | 206.2 | +186.6 / -0.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 22.1 | 199.0 | +177.4 / -1.0 |
| ablation: hybrid without neighbour gate | 21.3 | 209.0 | +190.6 / +0.5 |

**all, leafy excluded** (n=150)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 28.3 | 36.7 | -19.9 / -23.7 |
| p10 hull fill | 24.7 | 40.3 | -0.1 / -10.7 |
| oracle stacked restore | 18.1 | 39.2 | +18.4 / -2.0 |
| learned (model volume) | 25.0 | 36.6 | -3.6 / -9.7 |
| learned hybrid (auto + hidden columns next to neighbours) | 20.4 | 34.9 | -1.4 / -6.9 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 22.5 | 33.5 | -5.2 / -7.3 |
| ablation: hybrid without neighbour gate | 21.8 | 35.1 | +0.0 / -5.3 |

**stacked, leafy excluded** (n=91)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 34.9 | 41.9 | -32.7 / -33.7 |
| p10 hull fill | 31.1 | 42.6 | -8.0 / -17.2 |
| oracle stacked restore | 20.2 | 45.9 | +27.9 / +2.4 |
| learned (model volume) | 30.8 | 37.8 | -12.7 / -10.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 30.1 | 36.1 | -8.1 / -10.7 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 28.8 | 36.0 | -11.0 / -13.0 |
| ablation: hybrid without neighbour gate | 30.6 | 36.5 | -6.6 / -10.1 |

**not stacked, leafy excluded** (n=59)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 14.4 | 28.6 | -0.2 / -7.4 |
| p10 hull fill | 16.0 | 36.8 | +12.1 / -5.8 |
| oracle stacked restore | 12.7 | 29.0 | +3.8 / -5.8 |
| learned (model volume) | 20.0 | 34.7 | +10.4 / -9.1 |
| learned hybrid (auto + hidden columns next to neighbours) | 15.9 | 33.0 | +9.0 / -5.8 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 13.7 | 29.7 | +3.8 / -6.2 |
| ablation: hybrid without neighbour gate | 16.2 | 32.8 | +10.2 / -3.7 |

Control (not learned): B2 auto x 1.00, the single scalar that minimises val median APE; all items: 32.3 | 114.7 | +62.4 / -16.5 (APE median | mean | signed mean / median); not stacked: 22.1 | 189.4 | +165.7 / -2.9; stacked: 37.3 | 59.2 | -14.3 / -33.6.

Mean mL added vs B2 auto: isolated (n=75): hybrid +3.82, occluded-only hybrid +2.58, ungated hybrid +5.30, model volume +0.97, p10 hull +8.66, oracle stacked restore +3.59; mean GT volume of isolated items 155 mL; stacked (n=101): hybrid +12.38, model volume +4.04, p10 hull +13.27, oracle +25.54. Isolated: items with added > 0.5 mL (hybrid): 55 of 75 (occluded-only: 38; ungated: 70).

Bootstrap 95% CI (10000 resamples) of the difference in median APE, percentage points (negative = hybrid better). Scene-cluster resampling first, item-level in brackets.

| subset | n | hybrid - p10 | hybrid - B2 auto |
|---|---|---|---|
| all | 176 | +0.2 [-7.3, +4.6] ([-6.9, +4.6]) | -3.8 [-9.7, +0.8] ([-10.5, +1.5]) |
| stacked >=10% | 101 | -1.1 [-8.8, +5.6] ([-8.7, +5.4]) | -6.2 [-13.7, -0.9] ([-14.6, +0.7]) |
| isolated | 75 | -3.7 [-9.1, +5.4] ([-8.5, +3.7]) | -2.0 [-5.3, +6.5] ([-5.4, +4.3]) |
| soft | 67 | -7.2 [-12.2, +1.3] ([-12.3, +1.3]) | -12.3 [-19.0, -1.4] ([-18.6, -2.5]) |
| rigid | 109 | -1.4 [-7.9, +9.0] ([-9.9, +9.5]) | +2.3 [-6.9, +14.9] ([-6.8, +14.8]) |
| leafy excluded | 150 | -4.3 [-7.5, +3.0] ([-7.3, +2.9]) | -7.9 [-11.7, -1.6] ([-12.1, -1.0]) |
