# s3dfuse report: nv3d

4 rows with SAM 3D views.

## Fixed configuration: {'rule': 'best', 'tol': 1.0, 'deep': None, 'tuned_on': '62 MF3D dev watertight items', 'dev_med_ape': 5.142296865365981}

### real scans (4 item-scans) (n = 4)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 4 | 8.71 | +8.71 | +12.37 | 13.28 | 28.3 | 50 | +0.00 [+0.00, +0.00] | -3.67 [-4.34, +0.43] |
| carve+shell only | 4 | 12.38 | +12.38 | +16.09 | 16.09 | 32.3 | 25 | +3.67 [-0.43, +4.34] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 4 | 13.90 | -6.14 | -3.21 | 11.88 | 17.7 | 25 | +5.19 [-16.55, +16.09] | +1.52 [-20.89, +16.52] |
| SAM 3D alone (registered) | 4 | 16.90 | -10.45 | -7.40 | 15.62 | 22.8 | 25 | +8.19 [-17.44, +23.32] | +4.52 [-21.78, +23.75] |
| SAM 3D alone (visible-only fit) | 4 | 16.53 | -9.32 | -6.40 | 14.67 | 21.4 | 25 | +7.83 [-17.34, +21.69] | +4.16 [-21.68, +22.12] |
| no-prior harmonic closure | 4 | 35.30 | -35.30 | -34.31 | 34.31 | 45.4 | 0 | +26.59 [+10.03, +30.58] | +22.92 [+5.69, +27.49] |


### real scans (4 item-scans): rounded (n = 4)

| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| default (carve+frac) | 4 | 8.71 | +8.71 | +12.37 | 13.28 | 28.3 | 50 | +0.00 [+0.00, +0.00] | -3.67 [-4.34, +0.43] |
| carve+shell only | 4 | 12.38 | +12.38 | +16.09 | 16.09 | 32.3 | 25 | +3.67 [-0.43, +4.34] | +0.00 [+0.00, +0.00] |
| fused SAM 3D | 4 | 13.90 | -6.14 | -3.21 | 11.88 | 17.7 | 25 | +5.19 [-16.55, +16.09] | +1.52 [-20.89, +16.52] |
| SAM 3D alone (registered) | 4 | 16.90 | -10.45 | -7.40 | 15.62 | 22.8 | 25 | +8.19 [-17.44, +23.32] | +4.52 [-21.78, +23.75] |
| SAM 3D alone (visible-only fit) | 4 | 16.53 | -9.32 | -6.40 | 14.67 | 21.4 | 25 | +7.83 [-17.34, +21.69] | +4.16 [-21.68, +22.12] |
| no-prior harmonic closure | 4 | 35.30 | -35.30 | -34.31 | 34.31 | 45.4 | 0 | +26.59 [+10.03, +30.58] | +22.92 [+5.69, +27.49] |


#### per-category median APE (default / shell-only / fused / oracle), categories with >= 2 items

| category | n | default | shell-only | fused | oracle |
|---|---|---|---|---|---|
| kiwi | 2 | 17.9 | 22.2 | 13.9 | nan |
| sweet potato | 2 | 8.6 | 9.9 | 9.9 | nan |

#### hidden region: SAM 3D vs the oracle



## Bias decomposition (task 1)

(no GT items)
