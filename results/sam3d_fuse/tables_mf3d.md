# s3dfuse report: mf3d

290 rows with SAM 3D views.

## Tuning (MF3D dev watertight, n = 62; the only set the knobs see)

| rule | tol mm | deep mm | median APE | median signed | mean APE | p90 |
|---|---|---|---|---|---|---|
| best | 1 | None | 5.14 | +0.72 | 14.33 | 43.7 |
| best | 1 | 12.0 | 5.23 | +1.60 | 12.38 | 33.8 |
| vote | 0 | 12.0 | 5.27 | -0.35 | 11.44 | 23.1 |
| median | 1 | 12.0 | 5.27 | +0.49 | 11.30 | 22.6 |
| best | 0 | 12.0 | 5.33 | -1.27 | 12.89 | 35.3 |
| oblique | 1 | 12.0 | 5.37 | -0.87 | 13.15 | 31.7 |
| best | 0 | 20.0 | 5.42 | -2.29 | 14.69 | 44.0 |
| best | 0 | None | 5.42 | -2.29 | 15.23 | 44.0 |
| median | 0 | 12.0 | 5.45 | -2.21 | 11.32 | 24.2 |
| vote | 0 | 20.0 | 5.54 | -0.96 | 11.92 | 23.0 |
| best | 1 | 20.0 | 5.59 | +0.72 | 13.81 | 43.7 |
| median | 0 | 20.0 | 5.61 | -2.47 | 11.98 | 24.8 |
| median | 0 | None | 5.61 | -2.47 | 12.18 | 26.5 |
| oblique | 2 | 12.0 | 5.95 | +1.49 | 12.60 | 26.7 |
| median | 1 | 20.0 | 5.95 | +0.45 | 11.88 | 22.6 |
| oblique | 2 | None | 5.98 | +0.20 | 14.05 | 36.6 |
| vote | 0 | None | 6.05 | -1.13 | 12.17 | 25.9 |
| oblique | 2 | 20.0 | 6.06 | +0.29 | 14.00 | 36.2 |
| vote | 1 | 12.0 | 6.07 | +2.12 | 11.62 | 25.2 |
| vote | 1 | None | 6.20 | +1.48 | 12.18 | 23.5 |
| median | 1 | None | 6.22 | +0.24 | 12.08 | 25.4 |
| vote | -1 | 12.0 | 6.29 | -4.07 | 12.04 | 24.6 |
| oblique | 1 | 20.0 | 6.30 | -2.11 | 14.69 | 47.1 |
| vote | 1 | 20.0 | 6.31 | +1.48 | 11.91 | 22.9 |
| oblique | 1 | None | 6.32 | -2.53 | 14.73 | 47.2 |
| best | -1 | 12.0 | 6.33 | -4.79 | 14.41 | 37.9 |
| vote | 4 | 12.0 | 6.37 | +5.15 | 12.06 | 26.9 |
| vote | -1 | 20.0 | 6.48 | -5.08 | 13.02 | 27.2 |
| median | 4 | 20.0 | 6.50 | +3.16 | 12.11 | 26.7 |
| vote | -1 | None | 6.60 | -5.08 | 13.27 | 28.7 |
| vote | 4 | 20.0 | 6.63 | +5.15 | 12.20 | 26.9 |
| vote | 3 | 12.0 | 6.67 | +4.64 | 12.03 | 26.8 |
| median | 4 | 12.0 | 6.68 | +3.50 | 11.96 | 26.7 |
| median | 4 | None | 6.68 | +2.87 | 12.31 | 26.7 |
| best | 4 | 12.0 | 6.68 | +4.91 | 12.45 | 26.8 |
| median | 2 | 12.0 | 6.69 | +2.47 | 11.78 | 26.0 |
| median | 3 | 12.0 | 6.72 | +3.04 | 11.88 | 26.1 |
| median | 3 | 20.0 | 6.72 | +2.71 | 12.14 | 22.8 |
| vote | 3 | 20.0 | 6.74 | +4.64 | 12.24 | 26.8 |
| vote | 4 | None | 6.76 | +5.15 | 12.39 | 26.9 |

Chosen: {'rule': 'best', 'tol': 1.0, 'deep': None}

## Fixed configuration: {'rule': 'best', 'tol': 1.0, 'deep': None}

### MF3D watertight held-out (n = 63)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 63 | 3.18 | +1.08 | +5.81 | 7.90 | 20.9 | 65 | +0.00 [+0.00, +0.00] | -1.53 [-5.13, -0.36] |
| carve+shell only | 63 | 4.71 | +4.71 | +11.70 | 11.70 | 28.4 | 52 | +1.53 [+0.36, +5.13] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 63 | 3.83 | -0.88 | -2.36 | 9.36 | 19.3 | 54 | +0.65 [-1.20, +3.41] | -0.88 [-5.27, +1.71] |
| SAM 3D alone (registered) | 63 | 8.52 | -8.38 | -12.64 | 14.01 | 26.2 | 29 | +5.34 [+2.09, +9.11] | +3.81 [-2.02, +7.88] |
| SAM 3D alone (visible-only fit) | 63 | 7.25 | -5.14 | -7.55 | 12.78 | 28.5 | 35 | +4.07 [+1.04, +7.70] | +2.54 [-3.07, +6.39] |
| no-prior harmonic closure | 63 | 8.25 | +1.03 | -0.20 | 11.47 | 23.6 | 40 | +5.06 [+0.62, +9.48] | +3.53 [-2.25, +8.37] |
| oracle fusion (GT mesh) | 63 | 3.47 | +3.47 | +5.62 | 5.64 | 12.0 | 59 | +0.28 [-0.83, +1.92] | -1.24 [-4.31, -0.78] |


### MF3D watertight held-out: rounded (n = 15)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 15 | 2.22 | -0.02 | -0.66 | 1.85 | 3.2 | 100 | +0.00 [+0.00, +0.00] | -1.30 [-3.29, +0.01] |
| carve+shell only | 15 | 3.52 | +3.52 | +3.98 | 3.98 | 7.1 | 87 | +1.30 [-0.01, +3.29] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 15 | 1.96 | -1.10 | -9.15 | 10.21 | 37.1 | 73 | -0.26 [-1.12, +2.19] | -1.56 [-2.45, +1.32] |
| SAM 3D alone (registered) | 15 | 8.08 | -8.08 | -18.40 | 18.40 | 56.6 | 27 | +5.86 [+2.78, +14.49] | +4.56 [+1.20, +13.65] |
| SAM 3D alone (visible-only fit) | 15 | 7.25 | -7.25 | -17.10 | 17.78 | 55.2 | 33 | +5.03 [+2.70, +11.12] | +3.73 [+0.78, +9.30] |
| no-prior harmonic closure | 15 | 2.59 | +1.03 | -2.23 | 5.45 | 15.6 | 73 | +0.36 [-0.60, +2.90] | -0.93 [-1.89, +0.92] |
| oracle fusion (GT mesh) | 15 | 2.60 | +2.60 | +2.77 | 2.79 | 4.7 | 87 | +0.37 [-0.35, +2.11] | -0.93 [-1.39, +0.00] |


### MF3D watertight held-out: flat (n = 17)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 17 | 4.66 | +4.30 | +8.85 | 10.12 | 26.2 | 59 | +0.00 [+0.00, +0.00] | -6.69 [-8.20, +0.08] |
| carve+shell only | 17 | 11.35 | +11.35 | +16.11 | 16.11 | 37.3 | 35 | +6.69 [-0.08, +8.20] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 17 | 2.73 | +2.30 | +4.84 | 6.92 | 14.6 | 59 | -1.92 [-5.41, +4.19] | -8.62 [-14.09, -1.01] |
| SAM 3D alone (registered) | 17 | 6.02 | -6.02 | -6.25 | 6.51 | 13.5 | 35 | +1.36 [-3.57, +3.73] | -5.33 [-10.98, +2.49] |
| SAM 3D alone (visible-only fit) | 17 | 4.02 | -3.30 | -0.91 | 6.76 | 12.1 | 59 | -0.63 [-5.75, +2.40] | -7.33 [-13.52, +0.87] |
| no-prior harmonic closure | 17 | 12.22 | +2.59 | +5.40 | 15.95 | 33.7 | 18 | +7.57 [-0.31, +12.31] | +0.88 [-7.96, +10.57] |
| oracle fusion (GT mesh) | 17 | 6.88 | +6.88 | +7.26 | 7.26 | 13.7 | 41 | +2.22 [-1.35, +3.00] | -4.47 [-7.77, -0.92] |


### MF3D watertight held-out: irregular (n = 22)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 22 | 4.60 | +0.65 | +5.56 | 8.83 | 21.6 | 55 | +0.00 [+0.00, +0.00] | +0.62 [-6.56, +2.96] |
| carve+shell only | 22 | 3.98 | +3.98 | +10.85 | 10.85 | 28.5 | 59 | -0.62 [-2.96, +6.56] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 22 | 5.45 | -3.48 | -2.43 | 8.58 | 18.6 | 45 | +0.85 [-4.19, +4.11] | +1.47 [-9.60, +4.72] |
| SAM 3D alone (registered) | 22 | 13.17 | -12.31 | -11.79 | 14.74 | 29.6 | 23 | +8.58 [+1.35, +12.19] | +9.19 [-3.42, +12.24] |
| SAM 3D alone (visible-only fit) | 22 | 10.75 | -10.12 | -6.62 | 11.21 | 24.3 | 27 | +6.16 [-1.28, +8.98] | +6.77 [-5.80, +9.09] |
| no-prior harmonic closure | 22 | 12.71 | -3.95 | -6.22 | 11.73 | 22.8 | 36 | +8.11 [-2.28, +14.19] | +8.73 [-7.20, +14.00] |
| oracle fusion (GT mesh) | 22 | 2.37 | +2.37 | +4.72 | 4.77 | 12.0 | 64 | -2.23 [-4.46, +0.08] | -1.61 [-8.38, -0.55] |


### MF3D watertight held-out: pile (n = 9)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 9 | 12.12 | +12.12 | +11.43 | 11.50 | 22.9 | 44 | +0.00 [+0.00, +0.00] | -3.87 [-15.02, -3.56] |
| carve+shell only | 9 | 16.00 | +16.00 | +18.26 | 18.26 | 34.1 | 11 | +3.87 [+3.56, +15.02] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 9 | 12.73 | +1.88 | -4.50 | 14.44 | 24.5 | 33 | +0.61 [-13.72, +13.29] | -3.26 [-21.98, +9.42] |
| SAM 3D alone (registered) | 9 | 16.90 | -16.90 | -17.17 | 19.08 | 31.6 | 33 | +4.77 [-17.27, +18.26] | +0.90 [-22.85, +14.70] |
| SAM 3D alone (visible-only fit) | 9 | 10.61 | -8.12 | -6.41 | 19.61 | 47.8 | 11 | -1.51 [-10.59, +24.47] | -5.38 [-20.74, +15.30] |
| no-prior harmonic closure | 9 | 8.29 | +6.48 | +7.36 | 12.42 | 28.8 | 33 | -3.83 [-13.91, +13.35] | -7.70 [-20.27, +8.40] |
| oracle fusion (GT mesh) | 9 | 8.41 | +8.41 | +9.47 | 9.47 | 19.0 | 33 | -3.71 [-11.01, +5.32] | -7.58 [-16.76, +0.00] |


#### per-category median APE (default / shell-only / fused / oracle), categories with >= 2 items

| category | n | default | shell-only | fused | oracle |
|---|---|---|---|---|---|
| Avocado | 2 | 2.9 | 3.6 | 3.2 | 2.2 |
| Bagel | 3 | 0.4 | 3.8 | 1.9 | 2.6 |
| Breaded_Fish | 3 | 21.8 | 28.8 | 3.3 | 11.5 |
| Brownies | 3 | 2.9 | 2.6 | 3.0 | 2.6 |
| Carrot | 3 | 4.7 | 3.6 | 1.7 | 2.7 |
| Chicken_breast | 2 | 12.1 | 18.8 | 9.1 | 9.6 |
| Chicken_tender | 2 | 7.3 | 14.8 | 10.4 | 8.8 |
| Chocolate | 2 | 19.4 | 31.5 | 13.0 | 12.5 |
| Corn_Stick | 2 | 0.6 | 3.6 | 1.7 | 2.8 |
| Crab cake | 3 | 4.0 | 10.1 | 2.4 | 5.5 |
| Grapes | 2 | 1.7 | 5.8 | 14.6 | 4.5 |
| Gyoza | 2 | 6.8 | 7.2 | 13.8 | 6.4 |
| Mac | 2 | 16.6 | 21.4 | 14.9 | 7.4 |
| Melons | 3 | 3.1 | 2.9 | 7.9 | 2.9 |
| Onion | 2 | 2.4 | 0.9 | 5.4 | 0.2 |
| Papaya | 2 | 21.2 | 23.9 | 18.3 | 4.3 |
| Pineapple | 2 | 2.8 | 4.2 | 3.9 | 2.3 |
| Salmon_Grill | 2 | 9.1 | 15.2 | 1.3 | 8.0 |
| Stew_Beef | 2 | 0.9 | 2.1 | 1.6 | 1.8 |
| Tofu | 2 | 5.6 | 12.0 | 12.6 | 5.5 |
| Tuna_salad | 2 | 8.9 | 20.5 | 1.2 | 14.5 |

#### hidden region: SAM 3D vs the oracle

| quantity | value |
|---|---|
| items with shell-only excess > 1 % of GT | 59 of 63 |
| median shell-only signed error (% GT) | +4.71 |
| median volume removed by the ORACLE fusion (% GT) | 1.67 |
| median volume removed by SAM 3D fusion (% GT) | 9.99 |
| on the excess > 1 % items: removed by oracle / SAM 3D as share of the excess (median) | 0.39 / 1.06 |
| hidden-region error of SAM 3D = fused - oracle fusion (% GT): median [IQR] | -5.44 [-9.66, -1.12] |
| median |fused - oracle| (% GT) | 5.63 |
| Pearson r (volume removed by SAM 3D, removed by oracle) | 0.39 |
| oracle fusion median APE vs shell-only | 3.47 vs 4.71 |


### MF3D watertight dev (tuned on) (n = 62)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 62 | 2.78 | +0.25 | +6.20 | 8.18 | 18.8 | 71 | +0.00 [+0.00, +0.00] | -3.84 [-5.18, -1.58] |
| carve+shell only | 62 | 6.61 | +6.61 | +12.77 | 12.88 | 28.2 | 40 | +3.84 [+1.58, +5.18] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 62 | 5.14 | +0.72 | -0.36 | 14.33 | 43.7 | 50 | +2.36 [+1.12, +6.95] | -1.47 [-2.72, +3.16] |
| SAM 3D alone (registered) | 62 | 7.53 | -5.42 | -10.26 | 17.60 | 47.7 | 34 | +4.75 [+2.88, +8.83] | +0.92 [-1.29, +5.10] |
| SAM 3D alone (visible-only fit) | 62 | 7.42 | -3.24 | +9.87 | 30.31 | 71.5 | 39 | +4.64 [+2.44, +11.17] | +0.81 [-1.38, +7.22] |
| no-prior harmonic closure | 62 | 9.73 | +0.94 | +3.02 | 14.36 | 28.1 | 34 | +6.96 [+3.77, +9.63] | +3.12 [-0.23, +7.11] |
| oracle fusion (GT mesh) | 62 | 3.80 | +3.80 | +6.81 | 6.96 | 13.0 | 58 | +1.02 [+0.16, +3.48] | -2.81 [-3.28, -0.84] |


#### hidden region: SAM 3D vs the oracle

| quantity | value |
|---|---|
| items with shell-only excess > 1 % of GT | 55 of 62 |
| median shell-only signed error (% GT) | +6.61 |
| median volume removed by the ORACLE fusion (% GT) | 1.89 |
| median volume removed by SAM 3D fusion (% GT) | 4.25 |
| on the excess > 1 % items: removed by oracle / SAM 3D as share of the excess (median) | 0.43 / 0.83 |
| hidden-region error of SAM 3D = fused - oracle fusion (% GT): median [IQR] | -2.11 [-12.33, +0.33] |
| median |fused - oracle| (% GT) | 4.59 |
| Pearson r (volume removed by SAM 3D, removed by oracle) | 0.60 |
| oracle fusion median APE vs shell-only | 3.80 vs 6.61 |


### MF3D watertight all 125 (n = 125)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 125 | 2.93 | +0.68 | +6.00 | 8.04 | 20.6 | 68 | +0.00 [+0.00, +0.00] | -3.06 [-4.51, -1.35] |
| carve+shell only | 125 | 6.00 | +6.00 | +12.23 | 12.28 | 28.6 | 46 | +3.06 [+1.35, +4.51] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 125 | 4.73 | -0.26 | -1.37 | 11.82 | 35.9 | 52 | +1.79 [+0.63, +3.85] | -1.27 [-3.16, +1.07] |
| SAM 3D alone (registered) | 125 | 8.08 | -6.56 | -11.46 | 15.79 | 35.2 | 31 | +5.15 [+3.30, +8.57] | +2.09 [-0.54, +6.03] |
| SAM 3D alone (visible-only fit) | 125 | 7.26 | -4.47 | +1.09 | 21.47 | 45.8 | 37 | +4.33 [+2.52, +7.35] | +1.27 [-1.12, +4.72] |
| no-prior harmonic closure | 125 | 8.91 | +1.03 | +1.40 | 12.90 | 26.3 | 37 | +5.98 [+3.52, +8.57] | +2.91 [-0.12, +6.66] |
| oracle fusion (GT mesh) | 125 | 3.75 | +3.75 | +6.21 | 6.30 | 12.2 | 58 | +0.81 [-0.02, +2.01] | -2.25 [-3.30, -1.10] |


#### hidden region: SAM 3D vs the oracle

| quantity | value |
|---|---|
| items with shell-only excess > 1 % of GT | 114 of 125 |
| median shell-only signed error (% GT) | +6.00 |
| median volume removed by the ORACLE fusion (% GT) | 1.67 |
| median volume removed by SAM 3D fusion (% GT) | 6.91 |
| on the excess > 1 % items: removed by oracle / SAM 3D as share of the excess (median) | 0.41 / 0.93 |
| hidden-region error of SAM 3D = fused - oracle fusion (% GT): median [IQR] | -3.69 [-9.91, -0.14] |
| median |fused - oracle| (% GT) | 5.62 |
| Pearson r (volume removed by SAM 3D, removed by oracle) | 0.52 |
| oracle fusion median APE vs shell-only | 3.75 vs 6.00 |


### MF3D non-watertight held-out part (sheet volume) (n = 43)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 43 | 5.37 | +3.89 | +12.48 | 13.99 | 29.0 | 47 | +0.00 [+0.00, +0.00] | -4.45 [-8.44, -1.58] |
| carve+shell only | 43 | 9.82 | +9.82 | +18.96 | 19.03 | 38.5 | 35 | +4.45 [+1.58, +8.44] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 43 | 7.90 | -0.18 | +1.31 | 14.18 | 34.0 | 40 | +2.53 [-1.08, +6.33] | -1.92 [-7.48, +1.86] |
| SAM 3D alone (registered) | 43 | 11.00 | -6.74 | -9.12 | 18.06 | 45.0 | 19 | +5.63 [+1.26, +12.29] | +1.18 [-5.54, +8.25] |
| SAM 3D alone (visible-only fit) | 43 | 10.59 | -4.54 | -3.01 | 18.92 | 45.4 | 33 | +5.22 [+0.01, +10.97] | +0.77 [-6.81, +7.12] |
| no-prior harmonic closure | 43 | 12.67 | +3.23 | +6.32 | 18.22 | 32.1 | 28 | +7.30 [+1.33, +13.56] | +2.85 [-3.75, +9.62] |


#### hidden region: SAM 3D vs the oracle



### MF3D non-watertight rest (sheet volume) (n = 122)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 122 | 5.89 | +4.98 | +21.80 | 23.68 | 45.1 | 48 | +0.00 [+0.00, +0.00] | -5.13 [-7.18, -3.38] |
| carve+shell only | 122 | 11.01 | +10.67 | +29.11 | 29.87 | 53.3 | 32 | +5.13 [+3.38, +7.18] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 122 | 6.34 | +0.46 | +8.81 | 24.43 | 53.5 | 42 | +0.45 [-0.96, +4.74] | -4.67 [-6.99, -0.46] |
| SAM 3D alone (registered) | 122 | 9.93 | -6.83 | -1.55 | 30.63 | 74.8 | 25 | +4.04 [+2.10, +7.61] | -1.08 [-4.03, +2.89] |
| SAM 3D alone (visible-only fit) | 122 | 10.47 | -3.86 | +24.50 | 49.93 | 82.5 | 30 | +4.58 [+1.70, +10.11] | -0.54 [-4.17, +4.75] |
| no-prior harmonic closure | 122 | 11.54 | +3.73 | +14.97 | 26.75 | 40.1 | 21 | +5.66 [+3.58, +9.93] | +0.53 [-2.31, +5.14] |


#### hidden region: SAM 3D vs the oracle



### MF3D non-watertight all 165 (n = 165)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 165 | 5.70 | +4.96 | +19.37 | 21.16 | 42.5 | 47 | +0.00 [+0.00, +0.00] | -5.19 [-6.78, -3.52] |
| carve+shell only | 165 | 10.89 | +10.46 | +26.46 | 27.05 | 50.1 | 33 | +5.19 [+3.52, +6.78] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 165 | 7.13 | +0.28 | +6.85 | 21.76 | 48.3 | 41 | +1.43 [-0.33, +4.37] | -3.76 [-6.00, -0.66] |
| SAM 3D alone (registered) | 165 | 10.45 | -6.80 | -3.52 | 27.36 | 66.7 | 24 | +4.75 [+2.53, +7.67] | -0.44 [-3.06, +2.95] |
| SAM 3D alone (visible-only fit) | 165 | 10.52 | -3.94 | +17.34 | 41.85 | 69.8 | 31 | +4.81 [+1.91, +8.51] | -0.37 [-3.66, +3.65] |
| no-prior harmonic closure | 165 | 11.65 | +3.38 | +12.71 | 24.52 | 40.1 | 23 | +5.95 [+3.84, +9.67] | +0.76 [-1.75, +5.00] |


#### hidden region: SAM 3D vs the oracle



## Bias decomposition (task 1)

#### (0) What each placement gives, as signed volume error (median over views per object; volume clipped above the support)

| signed error, % of GT volume: median [IQR] | all (n=125) | rounded (n=32) | flat (n=39) | irregular (n=39) | pile (n=15) | held-out (n=63) | dev (n=62) |
|---|---|---|---|---|---|---|---|
| shipped fit (existing: extent scale + rigid ICP + clip; rows_fix a_clip) | +2.0 [-9.2, +12.8] | +2.8 [-7.6, +9.9] | -2.9 [-16.9, +8.9] | +2.9 [-4.0, +19.0] | +5.6 [-5.0, +16.2] | +3.5 [-10.4, +14.7] | +0.4 [-8.0, +9.7] |
| raw SAM 3D pose scale, as placed | +13.1 [-7.5, +31.9] | +2.2 [-18.4, +17.4] | +30.4 [+4.8, +68.8] | +9.0 [-10.9, +19.6] | +14.2 [+0.8, +27.8] | +7.3 [-11.4, +20.2] | +16.6 [-5.7, +34.8] |
| shipped extent-matching scale, no ICP (approx. of the shipped fit) | -10.9 [-19.8, +0.8] | -5.9 [-14.8, +0.8] | -17.5 [-29.7, -6.4] | -9.8 [-15.5, +5.5] | -9.8 [-24.9, +0.0] | -11.5 [-20.7, +1.5] | -9.7 [-19.5, +0.0] |
| visible-only similarity fit (scale, pose; plane constraint) | -2.7 [-8.8, +7.0] | -7.4 [-14.5, -4.3] | +12.6 [-1.2, +28.0] | -2.7 [-9.2, +3.5] | -1.5 [-6.0, +2.7] | -4.2 [-9.8, +3.5] | -0.3 [-6.9, +17.2] |
| visible + free-space-constrained fit | -8.8 [-17.3, -2.8] | -9.6 [-19.7, -5.4] | -1.3 [-9.1, +12.3] | -10.8 [-23.7, -5.3] | -13.4 [-19.1, -8.7] | -10.8 [-18.2, -5.8] | -5.3 [-15.9, -0.5] |
| ORACLE similarity fit to the GT surface (best possible registration) | -0.7 [-5.6, +3.5] | -1.2 [-5.0, +0.8] | +4.0 [-3.3, +13.0] | -2.6 [-12.4, +1.0] | -2.9 [-5.4, -0.6] | -2.8 [-7.7, +1.3] | +0.9 [-2.1, +4.0] |

#### (a) scale: fitted scale relative to the oracle scale, % (median [IQR])

| signed error, % of GT volume: median [IQR] | all (n=125) | rounded (n=32) | flat (n=39) | irregular (n=39) | pile (n=15) | held-out (n=63) | dev (n=62) |
|---|---|---|---|---|---|---|---|
| raw pose scale vs oracle (1/s_orac - 1) | +4.4 [-0.1, +9.9] | +1.8 [-3.0, +5.3] | +7.3 [+2.8, +12.8] | +4.4 [-1.4, +9.8] | +5.5 [+3.1, +10.4] | +4.1 [-0.2, +9.3] | +4.9 [+0.6, +9.9] |
| shipped extent scale vs oracle | -3.7 [-8.1, -0.2] | -1.0 [-3.9, +0.2] | -8.8 [-12.4, -5.0] | -2.1 [-4.7, +2.6] | -3.4 [-7.2, +1.2] | -3.5 [-7.7, +0.0] | -4.0 [-8.6, -0.5] |
| visible-only fit vs oracle | -0.7 [-2.1, +2.1] | -2.1 [-2.8, -1.5] | +1.8 [-0.8, +4.5] | -0.5 [-1.6, +3.2] | -0.1 [-1.0, +0.5] | -0.9 [-2.3, +1.9] | -0.3 [-1.8, +2.1] |
| visible + free-space fit vs oracle | -2.4 [-3.8, -1.1] | -3.0 [-5.0, -2.2] | -0.7 [-2.3, +1.0] | -2.6 [-4.6, -1.3] | -2.8 [-6.2, -1.7] | -2.8 [-3.9, -1.7] | -1.9 [-3.2, -0.7] |

#### (b) pose: visible-only fit vs oracle pose (median [IQR])

| quantity | all | rounded | flat | irregular | pile | held-out | dev |
|---|---|---|---|---|---|---|---|
| rotation (deg) | 4.55 [2.14, 8.88] | 4.52 [1.79, 8.81] | 3.21 [1.92, 5.17] | 7.09 [3.78, 12.37] | 7.75 [4.12, 11.97] | 4.27 [2.18, 8.89] | 4.91 [2.20, 8.55] |
| centroid shift (mm) | 1.87 [1.06, 3.63] | 1.16 [0.85, 2.00] | 1.89 [1.03, 3.65] | 2.01 [1.25, 4.13] | 2.79 [1.86, 5.56] | 2.05 [1.21, 3.86] | 1.67 [0.92, 2.80] |

#### (c) visible-region shape: signed distance of the observed surface to the visible-fit mesh surface, mm (+ = mesh surface inside the observed surface = mesh too small there)

| | all | rounded | flat | irregular | pile | held-out | dev |
|---|---|---|---|---|---|---|---|
| median signed | -0.01 [-0.20, +0.18] | +0.07 [+0.01, +0.21] | -0.30 [-0.80, -0.10] | +0.11 [-0.05, +0.28] | +0.09 [-0.12, +0.20] | +0.01 [-0.22, +0.15] | -0.02 [-0.19, +0.20] |
| MAD | +1.29 [+1.04, +1.75] | +1.08 [+0.79, +1.28] | +1.42 [+1.09, +1.77] | +1.35 [+1.12, +1.82] | +1.78 [+1.17, +2.60] | +1.34 [+1.06, +1.88] | +1.28 [+0.91, +1.62] |

#### (d) hidden-region shape: signed distance (mm) of the GT hidden surface samples to the registered mesh (+ = GT outside the mesh)

| | all | rounded | flat | irregular | pile | held-out | dev |
|---|---|---|---|---|---|---|---|
| visible-only fit, median signed | +0.45 [-0.73, +2.82] | +1.67 [+0.25, +3.02] | -0.53 [-1.19, +0.49] | +0.89 [-0.62, +3.78] | +0.12 [-0.85, +2.51] | +0.55 [-0.73, +2.93] | +0.17 [-0.72, +2.16] |
| oracle fit, median signed | -0.17 [-0.93, +0.67] | +0.16 [-0.34, +0.68] | -0.68 [-1.31, -0.14] | +0.19 [-0.87, +2.06] | -0.21 [-0.71, +0.45] | +0.06 [-0.69, +0.68] | -0.39 [-0.94, +0.63] |

#### (d') volume error by carve zone, % of GT volume (mesh minus GT; outside hull + exposed hull + unobservable hull = total in grid)

| signed error, % of GT volume: median [IQR] | all (n=125) | rounded (n=32) | flat (n=39) | irregular (n=39) | pile (n=15) | held-out (n=63) | dev (n=62) |
|---|---|---|---|---|---|---|---|
| vis fit: outside_hull | +9.2 [+3.0, +19.2] | +1.7 [+0.2, +5.6] | +15.6 [+8.5, +26.5] | +9.9 [+4.6, +15.3] | +11.2 [+8.9, +38.2] | +7.5 [+3.1, +16.2] | +9.8 [+3.0, +20.7] |
| vis fit: exposed | -3.9 [-6.3, -2.8] | -3.2 [-4.1, -2.6] | -4.0 [-6.3, -2.7] | -4.1 [-6.9, -2.9] | -4.5 [-7.5, -3.7] | -4.1 [-6.9, -2.8] | -3.8 [-5.7, -2.8] |
| vis fit: unobs | -5.9 [-14.0, -1.1] | -6.0 [-13.3, -3.3] | -1.8 [-10.3, +3.1] | -7.5 [-19.0, -2.3] | -9.3 [-16.4, -3.4] | -6.6 [-14.9, -2.6] | -3.6 [-12.7, -0.4] |
| orac fit: outside_hull | +8.9 [+6.5, +14.7] | +5.7 [+3.8, +8.1] | +12.3 [+7.5, +20.8] | +10.3 [+7.0, +13.3] | +14.1 [+9.4, +29.9] | +8.4 [+5.7, +15.9] | +9.1 [+6.9, +13.5] |
| orac fit: exposed | -4.3 [-6.9, -2.5] | -3.1 [-5.0, -1.8] | -4.9 [-7.2, -2.4] | -4.8 [-8.1, -3.2] | -5.0 [-7.9, -3.9] | -4.7 [-7.8, -2.5] | -4.2 [-6.3, -2.8] |
| orac fit: unobs | -3.0 [-8.3, -0.5] | -2.9 [-6.2, -1.2] | -0.8 [-4.1, +3.8] | -4.9 [-13.4, -2.2] | -4.8 [-15.1, -2.3] | -4.3 [-10.4, -1.3] | -1.6 [-7.1, +0.2] |

Unobservable share of the carved hull (median): all 0.79, rounded 0.83, flat 0.74, irregular 0.80, pile 0.80, held-out 0.79, dev 0.79
