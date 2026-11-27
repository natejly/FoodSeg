# s3dfuse report: nv3d

99 rows with SAM 3D views.

## Fixed configuration: {'rule': 'best', 'tol': 1.0, 'deep': None, 'tuned_on': '62 MF3D dev watertight items', 'dev_med_ape': 5.142296865365981}

### NV-3D clean (n = 97)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 97 | 1.94 | -0.43 | +0.85 | 3.88 | 9.4 | 80 | +0.00 [+0.00, +0.00] | -3.75 [-4.92, -2.94] |
| carve+shell only | 97 | 5.69 | +5.56 | +6.59 | 7.12 | 12.9 | 43 | +3.75 [+2.94, +4.92] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 97 | 6.50 | -4.88 | -6.94 | 10.62 | 27.0 | 34 | +4.56 [+3.43, +6.34] | +0.81 [-0.81, +2.72] |
| SAM 3D alone (registered) | 97 | 12.39 | -11.73 | -16.25 | 18.30 | 47.9 | 31 | +10.45 [+7.13, +13.18] | +6.70 [+2.93, +9.56] |
| SAM 3D alone (visible-only fit) | 97 | 10.44 | -4.40 | -4.26 | 19.56 | 52.5 | 30 | +8.50 [+5.75, +12.06] | +4.75 [+1.78, +8.33] |
| no-prior harmonic closure | 97 | 4.99 | -0.25 | -0.65 | 6.21 | 11.7 | 51 | +3.05 [+1.87, +3.89] | -0.70 [-1.89, +0.27] |
| oracle fusion (GT mesh) | 97 | 3.92 | +3.68 | +3.79 | 4.36 | 8.4 | 66 | +1.98 [+1.33, +2.62] | -1.76 [-2.69, -1.24] |


### NV-3D clean: rounded (n = 31)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 31 | 1.29 | -1.00 | -1.13 | 1.99 | 4.2 | 94 | +0.00 [+0.00, +0.00] | -1.63 [-3.60, +0.09] |
| carve+shell only | 31 | 2.92 | +2.92 | +3.00 | 3.29 | 6.6 | 74 | +1.63 [-0.09, +3.60] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 31 | 5.48 | -5.18 | -6.90 | 8.16 | 17.7 | 39 | +4.19 [+2.51, +7.60] | +2.56 [+0.29, +6.13] |
| SAM 3D alone (registered) | 31 | 12.77 | -12.77 | -16.29 | 17.10 | 32.5 | 16 | +11.48 [+8.33, +15.07] | +9.85 [+5.65, +13.34] |
| SAM 3D alone (visible-only fit) | 31 | 10.44 | -9.46 | -0.49 | 25.36 | 60.0 | 19 | +9.15 [+5.97, +12.83] | +7.52 [+3.53, +10.91] |
| no-prior harmonic closure | 31 | 3.50 | +0.34 | -0.79 | 4.64 | 11.3 | 71 | +2.20 [+1.32, +2.93] | +0.58 [-1.24, +2.21] |
| oracle fusion (GT mesh) | 31 | 1.87 | +1.64 | +1.76 | 2.15 | 4.2 | 100 | +0.58 [-0.51, +2.15] | -1.05 [-2.08, -0.09] |


### NV-3D clean: flat (n = 6)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 6 | 7.48 | +7.48 | +7.29 | 8.58 | 15.8 | 33 | +0.00 [+0.00, +0.00] | -7.16 [-8.14, -4.57] |
| carve+shell only | 6 | 14.64 | +14.64 | +15.16 | 15.16 | 22.4 | 0 | +7.16 [+4.57, +8.14] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 6 | 7.21 | +7.21 | +5.95 | 7.21 | 11.0 | 33 | -0.27 [-9.12, +6.20] | -7.43 [-16.15, -0.31] |
| SAM 3D alone (registered) | 6 | 5.18 | +0.17 | -2.23 | 8.15 | 17.0 | 50 | -2.30 [-6.60, +4.11] | -9.46 [-13.17, -3.24] |
| SAM 3D alone (visible-only fit) | 6 | 16.30 | +5.81 | +11.49 | 18.81 | 39.6 | 33 | +8.82 [-5.71, +35.84] | +1.66 [-13.19, +27.71] |
| no-prior harmonic closure | 6 | 7.15 | +7.15 | +6.72 | 6.72 | 9.9 | 33 | -0.33 [-10.35, +6.17] | -7.49 [-16.92, -0.81] |
| oracle fusion (GT mesh) | 6 | 8.61 | +8.61 | +8.56 | 8.56 | 9.4 | 0 | +1.13 [-7.35, +6.45] | -6.03 [-13.92, -0.65] |


### NV-3D clean: irregular (n = 25)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 25 | 1.94 | -0.15 | +0.78 | 2.76 | 5.7 | 88 | +0.00 [+0.00, +0.00] | -3.77 [-6.53, -2.63] |
| carve+shell only | 25 | 5.71 | +5.71 | +6.44 | 6.66 | 11.0 | 36 | +3.77 [+2.63, +6.53] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 25 | 6.36 | -5.78 | -12.92 | 15.33 | 38.2 | 32 | +4.42 [+2.94, +16.69] | +0.65 [-2.61, +12.00] |
| SAM 3D alone (registered) | 25 | 15.13 | -15.13 | -24.11 | 25.29 | 66.6 | 24 | +13.19 [+6.17, +28.00] | +9.42 [+2.41, +21.80] |
| SAM 3D alone (visible-only fit) | 25 | 9.48 | -2.58 | -11.17 | 16.78 | 60.3 | 40 | +7.54 [+0.83, +14.20] | +3.77 [-4.18, +8.48] |
| no-prior harmonic closure | 25 | 4.72 | -2.97 | -4.02 | 5.70 | 13.0 | 56 | +2.78 [+0.91, +4.96] | -0.98 [-5.17, +1.22] |
| oracle fusion (GT mesh) | 25 | 4.57 | +4.57 | +3.89 | 4.15 | 6.1 | 56 | +2.63 [+1.10, +3.82] | -1.14 [-3.57, -1.09] |


### NV-3D clean: pile (n = 35)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 35 | 2.29 | -0.30 | +1.55 | 5.54 | 13.2 | 71 | +0.00 [+0.00, +0.00] | -5.21 [-6.37, -2.87] |
| carve+shell only | 35 | 7.50 | +7.35 | +8.42 | 9.47 | 15.6 | 29 | +5.21 [+2.87, +6.37] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 35 | 6.50 | -3.99 | -4.91 | 10.01 | 22.8 | 31 | +4.21 [+2.35, +6.80] | -1.00 [-2.73, +2.38] |
| SAM 3D alone (registered) | 35 | 8.96 | -4.24 | -13.00 | 16.10 | 41.4 | 46 | +6.67 [+1.39, +16.80] | +1.46 [-4.13, +10.87] |
| SAM 3D alone (visible-only fit) | 35 | 12.98 | -2.15 | -5.35 | 16.53 | 38.5 | 31 | +10.69 [+3.34, +15.49] | +5.48 [-1.28, +10.99] |
| no-prior harmonic closure | 35 | 6.46 | +1.02 | +0.63 | 7.87 | 16.0 | 31 | +4.16 [+2.03, +6.64] | -1.05 [-2.77, +1.70] |
| oracle fusion (GT mesh) | 35 | 4.83 | +4.39 | +4.71 | 5.76 | 9.1 | 54 | +2.54 [+0.52, +4.33] | -2.67 [-3.69, -1.13] |


#### per-category median APE (default / shell-only / fused / oracle), categories with >= 2 items

| category | n | default | shell-only | fused | oracle |
|---|---|---|---|---|---|
| chicken leg | 8 | 1.4 | 7.2 | 4.8 | 4.2 |
| chicken wing | 9 | 1.9 | 8.3 | 5.6 | 5.7 |
| corn | 2 | 0.4 | 2.6 | 18.6 | 0.9 |
| costco california sushi roll | 5 | 1.0 | 4.6 | 5.2 | 3.7 |
| costco salad sushi roll | 6 | 0.5 | 5.4 | 11.9 | 3.8 |
| costco shrimp sushi roll | 4 | 2.6 | 5.0 | 5.4 | 3.1 |
| crispy pork rib | 8 | 1.4 | 5.7 | 22.3 | 3.3 |
| meatloaf | 6 | 1.3 | 1.7 | 8.8 | 1.1 |
| nature valley granola bar | 2 | 5.8 | 6.5 | 6.8 | 6.3 |
| pork feet | 3 | 2.1 | 6.2 | 5.1 | 4.8 |
| rib | 3 | 8.3 | 15.2 | 7.6 | 8.5 |
| salad beef strip | 5 | 4.4 | 8.7 | 8.0 | 8.4 |
| salad chicken strip | 6 | 2.1 | 8.4 | 6.5 | 8.4 |
| shrimp salad roll | 2 | 1.9 | 0.6 | 28.0 | 0.7 |
| steak piece | 3 | 7.1 | 4.9 | 5.3 | 3.4 |

#### hidden region: SAM 3D vs the oracle

| quantity | value |
|---|---|
| items with shell-only excess > 1 % of GT | 80 of 99 |
| median shell-only signed error (% GT) | +5.56 |
| median volume removed by the ORACLE fusion (% GT) | 1.49 |
| median volume removed by SAM 3D fusion (% GT) | nan |
| on the excess > 1 % items: removed by oracle / SAM 3D as share of the excess (median) | 0.36 / nan |
| hidden-region error of SAM 3D = fused - oracle fusion (% GT): median [IQR] | +nan [+nan, +nan] |
| median |fused - oracle| (% GT) | nan |
| Pearson r (volume removed by SAM 3D, removed by oracle) | nan |
| oracle fusion median APE vs shell-only | 3.98 vs 5.71 |


## Bias decomposition (task 1)

#### (0) What each placement gives, as signed volume error (median over views per object; volume clipped above the support)

| signed error, % of GT volume: median [IQR] | all (n=97) | rounded (n=31) | flat (n=6) | irregular (n=25) | pile (n=35) |
|---|---|---|---|---|---|
| raw SAM 3D pose scale, as placed | -1.1 [-18.1, +17.1] | +1.9 [-14.3, +12.8] | +29.6 [-0.9, +53.4] | -18.3 [-33.8, -4.2] | +9.2 [-14.7, +25.2] |
| shipped extent-matching scale, no ICP (approx. of the shipped fit) | -14.0 [-27.4, -3.0] | -14.5 [-22.2, -4.7] | -17.9 [-32.0, -8.2] | -7.3 [-29.8, +1.8] | -14.7 [-28.3, -3.3] |
| visible-only similarity fit (scale, pose; plane constraint) | +0.1 [-10.0, +12.8] | -10.0 [-15.1, -2.5] | +14.0 [+9.4, +19.7] | +1.6 [-4.6, +16.9] | +7.0 [-3.2, +12.5] |
| visible + free-space-constrained fit | -16.7 [-26.4, -7.3] | -22.2 [-28.1, -14.3] | +1.1 [-2.5, +4.5] | -21.1 [-28.6, -13.5] | -11.5 [-19.6, -0.2] |
| ORACLE similarity fit to the GT surface (best possible registration) | -4.1 [-12.1, +1.2] | -8.9 [-13.6, -1.7] | +4.5 [+0.3, +9.1] | -6.2 [-19.9, -3.2] | -2.1 [-9.5, +3.8] |

#### (a) scale: fitted scale relative to the oracle scale, % (median [IQR])

| signed error, % of GT volume: median [IQR] | all (n=97) | rounded (n=31) | flat (n=6) | irregular (n=25) | pile (n=35) |
|---|---|---|---|---|---|
| raw pose scale vs oracle (1/s_orac - 1) | +1.8 [-2.9, +6.5] | +4.7 [-0.2, +6.6] | +7.8 [+1.2, +13.3] | -3.3 [-7.6, +4.0] | +3.9 [+0.1, +7.4] |
| shipped extent scale vs oracle | -3.3 [-7.1, +1.4] | -2.8 [-6.1, +1.5] | -10.9 [-12.9, -4.3] | -2.5 [-6.5, +2.1] | -4.0 [-7.8, +0.9] |
| visible-only fit vs oracle | +0.9 [-1.7, +3.5] | -2.0 [-2.6, -0.6] | +2.7 [+2.0, +5.1] | +1.0 [-0.6, +9.9] | +1.4 [+0.3, +2.5] |
| visible + free-space fit vs oracle | -3.8 [-4.9, -2.6] | -4.3 [-5.3, -3.3] | -0.7 [-1.4, -0.1] | -4.4 [-5.2, -3.3] | -3.2 [-3.9, -1.7] |

#### (b) pose: visible-only fit vs oracle pose (median [IQR])

| quantity | all | rounded | flat | irregular | pile |
|---|---|---|---|---|---|
| rotation (deg) | 6.55 [3.51, 10.53] | 6.27 [2.77, 10.21] | 3.18 [1.74, 4.11] | 8.83 [4.99, 22.07] | 6.55 [3.88, 9.23] |
| centroid shift (mm) | 2.32 [1.28, 4.06] | 2.32 [1.47, 3.19] | 3.28 [3.09, 3.56] | 3.43 [1.23, 5.98] | 1.92 [1.24, 2.77] |

#### (c) visible-region shape: signed distance of the observed surface to the visible-fit mesh surface, mm (+ = mesh surface inside the observed surface = mesh too small there)

| | all | rounded | flat | irregular | pile |
|---|---|---|---|---|---|
| median signed | +0.06 [-0.21, +0.16] | +0.13 [+0.08, +0.23] | -0.44 [-0.69, -0.34] | +0.08 [+0.03, +0.15] | -0.04 [-0.26, +0.06] |
| MAD | +1.15 [+0.91, +1.72] | +0.96 [+0.87, +1.30] | +1.66 [+1.36, +1.89] | +1.47 [+1.10, +2.03] | +1.32 [+0.84, +1.58] |

#### (d) hidden-region shape: signed distance (mm) of the GT hidden surface samples to the registered mesh (+ = GT outside the mesh)

| | all | rounded | flat | irregular | pile |
|---|---|---|---|---|---|
| visible-only fit, median signed | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] |
| oracle fit, median signed | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] | +nan [+nan, +nan] |

#### (d') volume error by carve zone, % of GT volume (mesh minus GT; outside hull + exposed hull + unobservable hull = total in grid)

| signed error, % of GT volume: median [IQR] | all (n=97) | rounded (n=31) | flat (n=6) | irregular (n=25) | pile (n=35) |
|---|---|---|---|---|---|
| vis fit: outside_hull | +13.7 [+7.9, +23.6] | +6.9 [+4.9, +12.2] | +16.3 [+13.4, +22.5] | +13.7 [+10.8, +32.2] | +18.7 [+13.6, +28.1] |
| vis fit: exposed | -5.7 [-7.5, -4.6] | -5.1 [-6.8, -3.0] | -4.4 [-5.5, -4.0] | -5.6 [-8.4, -4.7] | -6.4 [-7.5, -5.2] |
| vis fit: unobs | -9.2 [-15.2, -3.2] | -12.5 [-16.1, -7.2] | +0.5 [-0.1, +2.4] | -14.1 [-17.2, -7.5] | -5.7 [-11.9, -1.8] |
| orac fit: outside_hull | +11.3 [+9.4, +15.2] | +9.7 [+5.4, +11.3] | +12.7 [+8.0, +17.6] | +10.2 [+9.8, +14.0] | +15.0 [+11.5, +17.7] |
| orac fit: exposed | -7.0 [-9.9, -4.8] | -5.5 [-8.8, -3.0] | -4.4 [-5.4, -3.9] | -7.7 [-14.0, -6.0] | -7.9 [-9.5, -6.0] |
| orac fit: unobs | -7.8 [-11.6, -4.3] | -8.7 [-11.6, -4.8] | -1.6 [-4.1, -1.0] | -9.7 [-19.4, -7.3] | -5.9 [-9.3, -3.4] |

Unobservable share of the carved hull (median): all 0.72, rounded 0.72, flat 0.77, irregular 0.73, pile 0.69
