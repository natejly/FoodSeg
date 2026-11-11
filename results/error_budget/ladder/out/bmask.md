## Mask oracle: A (GT masks) vs B (SAM 3 masks), MF3D orbit, 125 watertight non-bowl keys

Check: integrated A auto + offline shell vs the current default (gate_validation OFF) over 125 keys: max rel diff 0.00e+00, median 0.00e+00.

| subset | n scans | B failures (no usable item) | A median APE / signed % (n usable) | B median APE / signed % | d median APE (B - A) [95% CI] | failures counted as APE 100 %: A -> B |
|---|---|---|---|---|---|---|
| all 125 | 125 | 2 | 4.19 / +0.69 | 4.94 / +0.25 | +0.75 [+0.09, +2.53] | 4.07 -> 5.33, d +1.25 [+0.17, +2.94] |
| held-out 63 | 63 | 0 | 4.86 / +0.96 | 5.58 / +0.63 | +0.72 [-0.68, +2.25] | 4.86 -> 5.58, d +0.72 [-0.68, +2.25] |
| VLM name == oracle (naming-independent) | 70 | 0 | 4.04 / +0.95 | 4.28 / +0.78 | +0.24 [-0.10, +1.64] | 4.04 -> 4.28, d +0.24 [-0.10, +1.64] |
| held-out and name ok | 35 | 0 | 2.99 / +0.80 | 3.90 / +0.75 | +0.90 [-1.37, +1.54] | 2.99 -> 3.90, d +0.90 [-1.37, +1.54] |
| mask IoU >= 0.9 | 95 | 0 | 4.36 / +1.09 | 4.45 / +1.09 | +0.09 [-0.13, +0.21] | 4.36 -> 4.45, d +0.09 [-0.13, +0.21] |
| mask IoU < 0.9 (usable) | 28 | 0 | 2.59 / -1.00 | 7.78 / -5.39 | +5.19 [+1.17, +9.43] | 2.59 -> 7.78, d +5.19 [+1.17, +9.43] |

Mask IoU (pooled, SAM 3 foreground vs GT): median 0.958, p10 0.530, n<0.9: 28 of 123.


### B with ORACLE category names, current code (ladder Boracle), held-out 63

| subset | n scans | B failures | A median APE / signed % | B median APE / signed % | d median APE (B - A) [95% CI] | failures as 100 %: A -> B |
|---|---|---|---|---|---|---|
| held-out 63, oracle names | 63 | 0 | 4.86 / +0.96 | 5.79 / +0.25 | +0.93 [-0.46, +2.53] | 4.86 -> 5.79, d +0.93 [-0.46, +2.53] |
| held-out, mask IoU >= 0.9 | 47 | 0 | 5.79 / +2.52 | 5.79 / +2.51 | +0.00 [-0.28, +0.24] | 5.79 -> 5.79, d +0.00 [-0.28, +0.24] |
| held-out, mask IoU < 0.9 | 16 | 0 | 2.28 / -0.20 | 5.39 / -3.89 | +3.11 [-4.84, +18.52] | 2.28 -> 5.39, d +3.11 [-4.84, +18.52] |

Mask IoU: median 0.957, p10 0.558; scans with B volume more than 10 % off A: 6
