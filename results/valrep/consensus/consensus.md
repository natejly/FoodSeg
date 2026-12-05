# VAL repeat: three-capture consensus tables (docs/VAL_REPEAT.md section 8, pre-declared)

Produced by `python -m eval.valrep_consensus` (B = 10000; scene-clustered percentile bootstrap, `eval.frozen_score.boot1` / `boot2` imported unchanged: `default_rng(0)` afresh per call, scenes resampled with all their items, both columns of a contrast jointly, 2.5 / 97.5 percentiles). Development data (the 95 validation plate scenes, not sealed): nothing here is a test result. Simulated scans only (docs/VAL_REPEAT.md 1.2, 1.3: the repeats share the scene, the device and the person's scan-wide habits by design). Errors are APE in percent; a missed item or a crashed scene contributes 0 to the consensus (8.1); nothing is dropped.

Captures: 1 = the existing T2 capture (`results/frozen/val`, scored by MAIN/valdev), 2 = rep2, 3 = rep3. S3 = the scenes with three valid captures: 92 scenes, 366 scored GT items; S2 = at least two: 94 scenes, 377 items; mass population (kcal_pop plates) on S3: 211 items; per-plate kcal population on S3: 52 plates. 148 consistency checks passed (section 8).

## 1. Primary comparison (8.2, 8.3): FROZEN1, automatic order, per-item volume APE, scenes with three valid captures

366 items of 92 scenes, the same items in both columns. Statistic: median over items of the APE; contrast = consensus minus existing capture alone (negative = the consensus is better).

|  | median APE, % [95 % scene-clustered interval] |
|---|---|
| existing capture alone (capture 1) | 9.32 [8.03, 10.38] |
| three-capture consensus (median of three) | 8.55 [7.37, 9.37] |
| difference, consensus minus existing (`boot2`) | -0.77 [-1.66, +0.04], p = 0.0680 |

Median of the item differences (consensus APE minus existing APE): +0.000. Items improved 134 (36.6 %), worse 101 (27.6 %), tied 131 (35.8 %; tied = the consensus value equals the existing capture's, e.g. when the existing capture is the middle one). Median signed error: existing +0.88 %, consensus +2.32 % (consensus interval [0.45, 4.46]).

**The question (8.3): does the median per-item volume error of the frozen configuration go below 10 %?** Answer, in the declared words: **yes**: the three-capture consensus median APE (8.55 %) is below 10.0 % and the upper limit of its scene-clustered 95 % interval (9.37 %) is below 10.0 % too. The single capture is already below 10 % on these items (9.32 %), so the answer is the paired contrast: consensus minus existing -0.77 [-1.66, +0.04] percentage points, p = 0.0680.

## 2. Volume, the four rows (FROZEN1 and CAP, automatic order and masks first), the scenes with three valid captures

### 2.1 Each capture alone, and the consensus (median APE, % [95 % interval]; the same items in every column)

| row | capture 1 (existing) | capture 2 (rep2) | capture 3 (rep3) | consensus (median of three) |
|---|---|---|---|---|
| FROZEN1, automatic order | 9.32 [8.03, 10.38] | 9.52 [8.62, 11.13] | 9.46 [8.33, 10.64] | 8.55 [7.37, 9.37] |
| CAP, automatic order | 9.96 [8.74, 11.39] | 10.55 [9.29, 12.85] | 10.09 [8.92, 11.74] | 9.35 [8.33, 10.64] |
| FROZEN1, masks first (family M) | 9.57 [7.99, 10.98] | 10.58 [9.10, 12.92] | 9.15 [8.33, 10.19] | 8.56 [7.72, 9.92] |
| CAP, masks first (family M) | 10.29 [8.72, 11.58] | 11.58 [9.62, 13.86] | 10.08 [8.75, 11.69] | 9.17 [8.01, 10.77] |

Median signed per-item error, % (100 (V_hat / V_g - 1); a miss counts as -100):

| row | capture 1 | capture 2 | capture 3 | consensus | misses cap 1 | misses cap 2 | misses cap 3 | consensus = 0 |
|---|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | +0.88 | +1.23 | +2.43 | +2.32 | 0 | 0 | 0 | 0 |
| CAP, automatic order | +0.27 | -0.34 | +1.41 | +1.34 | 0 | 2 | 0 | 0 |
| FROZEN1, masks first (family M) | +0.51 | +0.73 | +1.54 | +1.19 | 0 | 0 | 1 | 0 |
| CAP, masks first (family M) | -0.43 | -0.48 | +0.35 | -0.05 | 0 | 2 | 0 | 0 |

### 2.2 The 10 % reading (8.3 words) applied to every row (only the first row is the pre-declared question; the others are the secondary rows of 8.4 d)

| row | existing alone | consensus | difference [95 % interval] | reading |
|---|---|---|---|---|
| FROZEN1, automatic order | 9.32 [8.03, 10.38] | 8.55 [7.37, 9.37] | -0.77 [-1.66, +0.04], p = 0.0680 | yes |
| CAP, automatic order | 9.96 [8.74, 11.39] | 9.35 [8.33, 10.64] | -0.61 [-1.57, +0.06], p = 0.0800 | below in the point estimate only |
| FROZEN1, masks first (family M) | 9.57 [7.99, 10.98] | 8.56 [7.72, 9.92] | -1.01 [-2.08, +0.21], p = 0.1328 | yes |
| CAP, masks first (family M) | 10.29 [8.72, 11.58] | 9.17 [8.01, 10.77] | -1.12 [-2.07, -0.05], p = 0.0384 | below in the point estimate only |

### 2.3 Volume: the secondary comparisons (8.4 a, b, d), each against the existing capture alone on the same units

per-item volume APE (%). Median over units of the APE; difference = consensus minus existing (negative = better); secondary rows, intervals are unadjusted.

| row | consensus | units / scenes | existing alone | consensus | difference [95 % interval] | p | improved / worse / tied, % | median signed, existing / consensus |
|---|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | consensus: median of three (existing, rep2, rep3) | 366 / 92 | 9.32 [8.03, 10.38] | 8.55 [7.37, 9.37] | -0.77 [-1.66, +0.04] | 0.0680 | 36.6 / 27.6 / 35.8 | +0.9 / +2.3 |
| FROZEN1, automatic order | (a) mean of three | 366 / 92 | 9.32 [8.03, 10.38] | 7.76 [6.61, 8.91] | -1.57 [-2.51, -0.52] | 0.0024 | 56.3 / 43.7 / 0.0 | +0.9 / +1.3 |
| FROZEN1, automatic order | (b) mean of two: existing + rep2 | 366 / 92 | 9.32 [8.03, 10.38] | 8.50 [7.29, 9.76] | -0.82 [-1.74, +0.24] | 0.1408 | 53.0 / 47.0 / 0.0 | +0.9 / +0.4 |
| FROZEN1, automatic order | (b) mean of two: existing + rep3 | 366 / 92 | 9.32 [8.03, 10.38] | 8.48 [7.13, 9.87] | -0.84 [-1.82, +0.24] | 0.1386 | 55.2 / 44.8 / 0.0 | +0.9 / +1.2 |
| FROZEN1, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 377 / 94 | 9.38 [8.16, 10.46] | 8.55 [7.50, 9.37] | -0.82 [-1.74, -0.02] | 0.0438 | 36.3 / 28.9 / 34.7 | +0.8 / +2.2 |
| CAP, automatic order | consensus: median of three (existing, rep2, rep3) | 366 / 92 | 9.96 [8.74, 11.39] | 9.35 [8.33, 10.64] | -0.61 [-1.57, +0.06] | 0.0800 | 35.2 / 27.6 / 37.2 | +0.3 / +1.3 |
| CAP, automatic order | (a) mean of three | 366 / 92 | 9.96 [8.74, 11.39] | 8.51 [7.49, 10.43] | -1.45 [-2.29, -0.05] | 0.0426 | 56.3 / 43.7 / 0.0 | +0.3 / -0.1 |
| CAP, automatic order | (b) mean of two: existing + rep2 | 366 / 92 | 9.96 [8.74, 11.39] | 9.39 [7.91, 11.09] | -0.56 [-1.52, +0.53] | 0.2790 | 52.2 / 47.8 / 0.0 | +0.3 / -0.5 |
| CAP, automatic order | (b) mean of two: existing + rep3 | 366 / 92 | 9.96 [8.74, 11.39] | 9.35 [7.74, 10.83] | -0.60 [-1.73, +0.38] | 0.2262 | 54.4 / 45.6 / 0.0 | +0.3 / +0.2 |
| CAP, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 377 / 94 | 10.17 [9.08, 11.47] | 9.37 [8.33, 10.67] | -0.79 [-1.71, +0.00] | 0.0522 | 35.3 / 28.6 / 36.1 | +0.1 / +1.3 |
| FROZEN1, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 366 / 92 | 9.57 [7.99, 10.98] | 8.56 [7.72, 9.92] | -1.01 [-2.08, +0.21] | 0.1328 | 37.7 / 26.8 / 35.5 | +0.5 / +1.2 |
| FROZEN1, masks first (family M) | (a) mean of three | 366 / 92 | 9.57 [7.99, 10.98] | 8.95 [7.46, 10.43] | -0.62 [-1.91, +0.71] | 0.3646 | 56.6 / 43.4 / 0.0 | +0.5 / -0.4 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep2 | 366 / 92 | 9.57 [7.99, 10.98] | 9.34 [8.24, 11.16] | -0.23 [-1.35, +1.33] | 0.9431 | 54.6 / 45.4 / 0.0 | +0.5 / -0.5 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep3 | 366 / 92 | 9.57 [7.99, 10.98] | 9.14 [7.60, 11.21] | -0.43 [-1.50, +0.96] | 0.6037 | 54.9 / 45.1 / 0.0 | +0.5 / +0.4 |
| FROZEN1, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 377 / 94 | 9.75 [8.12, 11.11] | 8.74 [7.77, 9.89] | -1.01 [-2.13, +0.09] | 0.0872 | 38.5 / 27.1 / 34.5 | +0.2 / +1.0 |
| CAP, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 366 / 92 | 10.29 [8.72, 11.58] | 9.17 [8.01, 10.77] | -1.12 [-2.07, -0.05] | 0.0384 | 36.3 / 27.3 / 36.3 | -0.4 / -0.0 |
| CAP, masks first (family M) | (a) mean of three | 366 / 92 | 10.29 [8.72, 11.58] | 9.49 [8.07, 11.69] | -0.79 [-1.80, +0.75] | 0.3258 | 54.4 / 45.6 / 0.0 | -0.4 / -1.6 |
| CAP, masks first (family M) | (b) mean of two: existing + rep2 | 366 / 92 | 10.29 [8.72, 11.58] | 10.24 [8.64, 12.10] | -0.04 [-1.39, +1.17] | 0.8417 | 54.4 / 45.6 / 0.0 | -0.4 / -1.5 |
| CAP, masks first (family M) | (b) mean of two: existing + rep3 | 366 / 92 | 10.29 [8.72, 11.58] | 10.15 [8.67, 12.29] | -0.13 [-1.38, +1.21] | 0.7539 | 54.1 / 45.9 / 0.0 | -0.4 / -0.6 |
| CAP, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 377 / 94 | 10.74 [8.96, 11.69] | 9.22 [8.26, 10.77] | -1.52 [-2.11, -0.17] | 0.0170 | 36.9 / 27.9 / 35.3 | -0.5 / -0.1 |

## 3. Per-item mass (8.4 c): scored items of kcal_pop plates, consensus mass = median of `pred_mass_g`

per-item mass APE (%), items of kcal_pop plates. Median over units of the APE; difference = consensus minus existing (negative = better); secondary rows, intervals are unadjusted.

| row | consensus | units / scenes | existing alone | consensus | difference [95 % interval] | p | improved / worse / tied, % | median signed, existing / consensus |
|---|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | consensus: median of three (existing, rep2, rep3) | 211 / 52 | 19.18 [16.06, 22.46] | 19.44 [16.75, 22.66] | +0.26 [-1.89, +2.18] | 0.8935 | 32.2 / 27.5 / 40.3 | -17.3 / -18.3 |
| FROZEN1, automatic order | (a) mean of three | 211 / 52 | 19.18 [16.06, 22.46] | 19.76 [17.36, 22.76] | +0.58 [-1.38, +2.75] | 0.4766 | 50.7 / 49.3 / 0.0 | -17.3 / -18.8 |
| FROZEN1, automatic order | (b) mean of two: existing + rep2 | 211 / 52 | 19.18 [16.06, 22.46] | 19.30 [15.28, 22.87] | +0.12 [-2.29, +2.37] | 0.8733 | 50.2 / 49.8 / 0.0 | -17.3 / -17.6 |
| FROZEN1, automatic order | (b) mean of two: existing + rep3 | 211 / 52 | 19.18 [16.06, 22.46] | 20.44 [17.65, 23.20] | +1.26 [-1.06, +3.35] | 0.3120 | 51.7 / 48.3 / 0.0 | -17.3 / -18.9 |
| FROZEN1, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 222 / 54 | 19.34 [16.27, 22.49] | 19.47 [16.90, 22.66] | +0.13 [-1.99, +1.92] | 1.0000 | 32.9 / 28.8 / 38.3 | -17.8 / -18.4 |
| CAP, automatic order | consensus: median of three (existing, rep2, rep3) | 211 / 52 | 22.71 [19.52, 28.00] | 21.29 [18.76, 26.54] | -1.41 [-4.10, +1.34] | 0.3914 | 39.3 / 29.4 / 31.3 | -7.9 / -3.6 |
| CAP, automatic order | (a) mean of three | 211 / 52 | 22.71 [19.52, 28.00] | 20.25 [16.09, 24.28] | -2.46 [-6.02, +0.59] | 0.1024 | 57.8 / 42.2 / 0.0 | -7.9 / -4.0 |
| CAP, automatic order | (b) mean of two: existing + rep2 | 211 / 52 | 22.71 [19.52, 28.00] | 18.98 [15.92, 24.97] | -3.73 [-7.10, -0.45] | 0.0274 | 54.0 / 46.0 / 0.0 | -7.9 / -4.7 |
| CAP, automatic order | (b) mean of two: existing + rep3 | 211 / 52 | 22.71 [19.52, 28.00] | 21.04 [16.94, 25.63] | -1.67 [-4.88, +1.61] | 0.3212 | 58.3 / 41.7 / 0.0 | -7.9 / -5.2 |
| CAP, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 222 / 54 | 23.32 [19.67, 28.09] | 21.70 [19.54, 26.63] | -1.63 [-4.00, +1.16] | 0.3376 | 38.7 / 31.5 / 29.7 | -8.2 / -4.3 |
| FROZEN1, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 211 / 52 | 18.79 [15.60, 22.75] | 18.68 [16.54, 22.21] | -0.12 [-3.22, +2.29] | 0.8259 | 33.2 / 29.4 / 37.4 | -17.9 / -17.9 |
| FROZEN1, masks first (family M) | (a) mean of three | 211 / 52 | 18.79 [15.60, 22.75] | 19.96 [16.95, 23.75] | +1.16 [-1.86, +3.07] | 0.6029 | 48.8 / 51.2 / 0.0 | -17.9 / -18.8 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep2 | 211 / 52 | 18.79 [15.60, 22.75] | 19.97 [15.30, 24.25] | +1.18 [-2.72, +2.83] | 0.8155 | 52.6 / 47.4 / 0.0 | -17.9 / -17.4 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep3 | 211 / 52 | 18.79 [15.60, 22.75] | 20.41 [16.94, 23.22] | +1.62 [-1.48, +2.79] | 0.5671 | 48.3 / 51.7 / 0.0 | -17.9 / -18.8 |
| FROZEN1, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 222 / 54 | 19.40 [16.09, 22.75] | 18.73 [16.55, 22.21] | -0.66 [-3.27, +1.79] | 0.6669 | 34.7 / 29.7 / 35.6 | -18.3 / -17.7 |
| CAP, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 211 / 52 | 25.38 [19.00, 30.34] | 22.41 [17.91, 25.95] | -2.96 [-6.50, +1.22] | 0.1996 | 41.2 / 27.0 / 31.8 | -8.3 / -4.4 |
| CAP, masks first (family M) | (a) mean of three | 211 / 52 | 25.38 [19.00, 30.34] | 20.81 [16.95, 24.97] | -4.56 [-7.72, -0.17] | 0.0374 | 56.4 / 43.6 / 0.0 | -8.3 / -7.4 |
| CAP, masks first (family M) | (b) mean of two: existing + rep2 | 211 / 52 | 25.38 [19.00, 30.34] | 20.22 [16.59, 27.81] | -5.15 [-7.17, +0.46] | 0.0756 | 54.5 / 45.5 / 0.0 | -8.3 / -5.8 |
| CAP, masks first (family M) | (b) mean of two: existing + rep3 | 211 / 52 | 25.38 [19.00, 30.34] | 22.84 [18.36, 27.04] | -2.54 [-5.79, +1.31] | 0.2450 | 58.8 / 41.2 / 0.0 | -8.3 / -8.1 |
| CAP, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 222 / 54 | 25.60 [19.70, 30.37] | 23.13 [18.36, 26.09] | -2.47 [-6.36, +1.14] | 0.1774 | 40.5 / 29.3 / 30.2 | -9.2 / -6.2 |

Each capture alone on the same units (median APE, % [interval]):

| row | capture 1 | capture 2 | capture 3 |
|---|---|---|---|
| FROZEN1, automatic order | 19.18 [16.06, 22.46] | 19.55 [16.70, 23.40] | 20.62 [17.98, 23.05] |
| CAP, automatic order | 22.71 [19.52, 28.00] | 22.93 [17.45, 26.95] | 22.83 [18.88, 26.43] |
| FROZEN1, masks first (family M) | 18.79 [15.60, 22.75] | 19.30 [16.61, 23.38] | 20.10 [17.60, 23.05] |
| CAP, masks first (family M) | 25.38 [19.00, 30.34] | 23.88 [18.23, 27.23] | 23.87 [19.88, 27.53] |

## 4. Per-plate kcal (8.4 c): kcal_pop plates, consensus plate total = median over the valid captures of `pred_kcal_all`

per-plate kcal APE (%), kcal_pop plates (one cluster per plate). Median over units of the APE; difference = consensus minus existing (negative = better); secondary rows, intervals are unadjusted.

| row | consensus | units / scenes | existing alone | consensus | difference [95 % interval] | p | improved / worse / tied, % | median signed, existing / consensus |
|---|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | consensus: median of three (existing, rep2, rep3) | 52 / 52 | 26.32 [21.51, 36.20] | 28.15 [22.22, 37.73] | +1.83 [-5.58, +8.87] | 0.6729 | 44.2 / 32.7 / 23.1 | -23.2 / -24.9 |
| FROZEN1, automatic order | (a) mean of three | 52 / 52 | 26.32 [21.51, 36.20] | 31.25 [16.55, 36.02] | +4.93 [-9.53, +9.57] | 0.6039 | 51.9 / 48.1 / 0.0 | -23.2 / -26.8 |
| FROZEN1, automatic order | (b) mean of two: existing + rep2 | 52 / 52 | 26.32 [21.51, 36.20] | 29.72 [20.79, 33.89] | +3.40 [-6.03, +7.04] | 0.7929 | 55.8 / 44.2 / 0.0 | -23.2 / -24.5 |
| FROZEN1, automatic order | (b) mean of two: existing + rep3 | 52 / 52 | 26.32 [21.51, 36.20] | 30.68 [19.75, 35.20] | +4.36 [-6.54, +8.06] | 0.6449 | 55.8 / 44.2 / 0.0 | -23.2 / -26.1 |
| FROZEN1, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 54 / 54 | 26.32 [22.35, 33.95] | 27.71 [22.22, 37.39] | +1.39 [-5.72, +7.21] | 0.8931 | 44.4 / 33.3 / 22.2 | -23.1 / -23.7 |
| CAP, automatic order | consensus: median of three (existing, rep2, rep3) | 52 / 52 | 52.52 [48.06, 63.29] | 51.80 [44.33, 61.22] | -0.71 [-9.57, +1.97] | 0.4092 | 34.6 / 25.0 / 40.4 | -51.8 / -50.5 |
| CAP, automatic order | (a) mean of three | 52 / 52 | 52.52 [48.06, 63.29] | 47.52 [36.76, 52.67] | -5.00 [-13.77, -0.69] | 0.0326 | 57.7 / 42.3 / 0.0 | -51.8 / -45.3 |
| CAP, automatic order | (b) mean of two: existing + rep2 | 52 / 52 | 52.52 [48.06, 63.29] | 47.48 [34.61, 58.64] | -5.03 [-15.48, +1.78] | 0.1376 | 55.8 / 44.2 / 0.0 | -51.8 / -45.8 |
| CAP, automatic order | (b) mean of two: existing + rep3 | 52 / 52 | 52.52 [48.06, 63.29] | 50.48 [42.85, 56.23] | -2.04 [-11.15, +2.37] | 0.2328 | 51.9 / 48.1 / 0.0 | -51.8 / -49.2 |
| CAP, automatic order | (b) all valid captures (median of three, mean of two), 94 scenes | 54 / 54 | 52.52 [48.06, 63.46] | 51.80 [43.71, 62.42] | -0.71 [-9.71, +2.07] | 0.4028 | 33.3 / 27.8 / 38.9 | -50.5 / -48.9 |
| FROZEN1, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 52 / 52 | 27.89 [22.37, 36.39] | 26.60 [22.11, 37.40] | -1.29 [-8.65, +6.25] | 0.6671 | 40.4 / 25.0 / 34.6 | -24.3 / -24.1 |
| FROZEN1, masks first (family M) | (a) mean of three | 52 / 52 | 27.89 [22.37, 36.39] | 29.08 [19.20, 35.80] | +1.19 [-9.06, +7.88] | 0.9547 | 55.8 / 44.2 / 0.0 | -24.3 / -24.3 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep2 | 52 / 52 | 27.89 [22.37, 36.39] | 29.94 [21.85, 34.57] | +2.05 [-5.64, +6.15] | 0.8943 | 61.5 / 38.5 / 0.0 | -24.3 / -26.7 |
| FROZEN1, masks first (family M) | (b) mean of two: existing + rep3 | 52 / 52 | 27.89 [22.37, 36.39] | 30.58 [20.79, 34.41] | +2.69 [-7.25, +6.93] | 0.9653 | 50.0 / 50.0 / 0.0 | -24.3 / -25.1 |
| FROZEN1, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 54 / 54 | 27.89 [23.08, 35.46] | 25.67 [22.11, 36.77] | -2.22 [-8.10, +4.94] | 0.4474 | 42.6 / 24.1 / 33.3 | -24.3 / -23.9 |
| CAP, masks first (family M) | consensus: median of three (existing, rep2, rep3) | 52 / 52 | 53.21 [48.09, 64.03] | 51.82 [43.27, 61.03] | -1.39 [-10.50, +1.54] | 0.3092 | 42.3 / 21.2 / 36.5 | -51.8 / -50.7 |
| CAP, masks first (family M) | (a) mean of three | 52 / 52 | 53.21 [48.09, 64.03] | 50.91 [34.36, 56.00] | -2.31 [-16.90, +0.35] | 0.0616 | 59.6 / 40.4 / 0.0 | -51.8 / -48.5 |
| CAP, masks first (family M) | (b) mean of two: existing + rep2 | 52 / 52 | 53.21 [48.09, 64.03] | 49.76 [32.98, 58.59] | -3.46 [-16.06, +2.43] | 0.2780 | 61.5 / 38.5 / 0.0 | -51.8 / -47.3 |
| CAP, masks first (family M) | (b) mean of two: existing + rep3 | 52 / 52 | 53.21 [48.09, 64.03] | 50.80 [42.52, 59.00] | -2.42 [-12.09, +1.94] | 0.1680 | 61.5 / 38.5 / 0.0 | -51.8 / -49.8 |
| CAP, masks first (family M) | (b) all valid captures (median of three, mean of two), 94 scenes | 54 / 54 | 53.21 [48.09, 64.03] | 51.82 [43.27, 62.35] | -1.39 [-10.58, +1.63] | 0.2962 | 40.7 / 24.1 / 35.2 | -50.7 / -49.3 |

Each capture alone on the same units (median APE, % [interval]):

| row | capture 1 | capture 2 | capture 3 |
|---|---|---|---|
| FROZEN1, automatic order | 26.32 [21.51, 36.20] | 28.15 [22.70, 38.34] | 30.88 [23.71, 39.46] |
| CAP, automatic order | 52.52 [48.06, 63.29] | 47.52 [35.19, 60.89] | 57.09 [41.36, 62.10] |
| FROZEN1, masks first (family M) | 27.89 [22.37, 36.39] | 27.51 [22.32, 38.38] | 30.00 [25.42, 37.21] |
| CAP, masks first (family M) | 53.21 [48.09, 64.03] | 47.56 [34.35, 60.66] | 56.61 [42.23, 62.22] |

## 5. Descriptive (8.4 e): errors and volumes across the three captures of the same item (S3)

Correlation of the signed per-item volume errors between captures (Pearson r; n items):

| row | r(1,2) | r(1,3) | r(2,3) | n |
|---|---|---|---|---|
| FROZEN1, automatic order | 0.396 | 0.446 | 0.254 | 366 |
| CAP, automatic order | 0.497 | 0.570 | 0.337 | 366 |
| FROZEN1, masks first (family M) | 0.245 | 0.306 | 0.204 | 366 |
| CAP, masks first (family M) | 0.369 | 0.466 | 0.328 | 366 |

Between-capture spread of an item's volume: the sample SD (ddof 1) of its three `V_hat`, as % of the true volume (= the SD of its signed error); median over items, pooled RMS (sqrt of the mean variance), median range (max - min) in %, and the median absolute SD in ml. A miss counts as V_hat = 0.

| row | items | SD, % of V_g: median | SD, % of V_g: pooled RMS | range, % of V_g: median | SD, ml: median |
|---|---|---|---|---|---|
| FROZEN1, automatic order | 366 | 5.31 | 15.56 | 9.75 | 1.96 |
| CAP, automatic order | 366 | 5.63 | 17.11 | 10.68 | 2.14 |
| FROZEN1, masks first (family M) | 366 | 5.96 | 19.96 | 11.25 | 2.33 |
| CAP, masks first (family M) | 366 | 6.38 | 19.86 | 11.84 | 2.41 |

## 6. Crash accounting

| root / arm / capture | scenes | scorer status | crash rows | run status (collector) | items missed |
|---|---|---|---|---|---|
| M/CAP/capture1 | 95 | ok 95 | 0 | ok 91, partial 4 | 0 of 381 |
| M/CAP/capture2 | 93 | ok 93 | 0 | ok 86, partial 7 | 2 of 371 |
| M/CAP/capture3 | 93 | ok 93 | 0 | ok 89, partial 4 | 0 of 372 |
| M/FROZEN1/capture1 | 95 | ok 95 | 0 | ok 93, partial 2 | 0 of 381 |
| M/FROZEN1/capture2 | 93 | ok 93 | 0 | ok 89, partial 4 | 0 of 371 |
| M/FROZEN1/capture3 | 93 | ok 93 | 0 | ok 89, partial 4 | 1 of 372 |
| auto/CAP/capture1 | 95 | ok 95 | 0 | ok 91, partial 4 | 0 of 381 |
| auto/CAP/capture2 | 93 | ok 93 | 0 | ok 88, partial 5 | 2 of 371 |
| auto/CAP/capture3 | 93 | ok 93 | 0 | ok 87, partial 6 | 0 of 372 |
| auto/FROZEN1/capture1 | 95 | ok 95 | 0 | ok 94, partial 1 | 0 of 381 |
| auto/FROZEN1/capture2 | 93 | ok 93 | 0 | ok 91, partial 2 | 0 of 371 |
| auto/FROZEN1/capture3 | 93 | ok 93 | 0 | ok 86, partial 7 | 0 of 372 |

A crash row would count as in 8.1 (all its items missed, V_hat = 0). 'partial' = a run with an item that has no kcal (not a crash).

## 7. Exploratory (not pre-declared)

| row | mean signed error, existing / consensus | Spearman r (1,2) / (1,3) / (2,3) | items found in all 3 | their SD %V_g: median | their SD %V_g: RMS | existing capture, all 95 scenes: median APE |
|---|---|---|---|---|---|---|
| FROZEN1, automatic order | +2.63 / +3.76 | 0.555 / 0.563 / 0.541 | 366 | 5.31 | 15.56 | 9.62 |
| CAP, automatic order | +0.03 / +1.07 | 0.590 / 0.603 / 0.563 | 364 | 5.61 | 16.60 | 10.23 |
| FROZEN1, masks first (family M) | +0.84 / +3.06 | 0.516 / 0.617 / 0.513 | 365 | 5.93 | 19.80 | 9.97 |
| CAP, masks first (family M) | -1.89 / +0.13 | 0.556 / 0.630 / 0.551 | 364 | 6.27 | 19.51 | 10.83 |

The tail of the between-capture SD of an item (% of V_g; all S3 items, a miss counts as V_hat = 0). This block was added after the first run had been read; no pre-declared number changed.

| row | p50 | p75 | p90 | p95 | max | items with SD over 10 / 20 / 30 / 50 % | share of the total variance from the top 5 % of items, % |
|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | 5.31 | 10.59 | 21.33 | 29.57 | 104.24 | 103 / 41 / 17 / 7 | 65.0 |
| CAP, automatic order | 5.63 | 11.28 | 24.23 | 35.15 | 104.24 | 110 / 51 / 22 / 10 | 64.4 |
| FROZEN1, masks first (family M) | 5.96 | 13.21 | 35.05 | 47.95 | 104.83 | 125 / 62 / 40 / 15 | 55.7 |
| CAP, masks first (family M) | 6.38 | 13.28 | 30.81 | 48.59 | 104.83 | 126 / 67 / 39 / 16 | 56.4 |

## 8. Checks that passed (asserted before any table was written)

* count 3valid: scenes / scored GT items
* count ge2valid: scenes / scored GT items
* count rep2_ok: scenes / scored GT items
* count rep3_ok: scenes / scored GT items
* count all: scenes / scored GT items
* 3valid = rep2_ok and rep3_ok
* ge2valid = rep2_ok or rep3_ok
* every list names only scenes of the existing capture
* auto/FROZEN1: the existing capture has rows for every scene and the same units in every table
* auto/FROZEN1 capture 2: rows for exactly the scenes of val_plates_rep2_ok.txt
* auto/FROZEN1 capture 2: the same scored GT items as the existing capture in those scenes
* auto/FROZEN1 capture 3: rows for exactly the scenes of val_plates_rep3_ok.txt
* auto/FROZEN1 capture 3: the same scored GT items as the existing capture in those scenes
* auto/FROZEN1 capture 1: the collector's rows cover the scorer's items and plates
* auto/FROZEN1 capture 1: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/FROZEN1 capture 1: a missed item has V_hat 0 and ape 100
* auto/FROZEN1 capture 1: the collector's volume columns equal the scorer's rows
* auto/FROZEN1 capture 1: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/FROZEN1 capture 1: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/FROZEN1 capture 1: item and plate kcal_pop flags agree
* auto/FROZEN1 capture 1: V_g equals the existing capture's per item
* auto/FROZEN1 capture 1: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/FROZEN1 capture 1: true plate kcal and kcal_pop equal the existing capture's per plate
* auto/FROZEN1 capture 2: the collector's rows cover the scorer's items and plates
* auto/FROZEN1 capture 2: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/FROZEN1 capture 2: a missed item has V_hat 0 and ape 100
* auto/FROZEN1 capture 2: the collector's volume columns equal the scorer's rows
* auto/FROZEN1 capture 2: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/FROZEN1 capture 2: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/FROZEN1 capture 2: item and plate kcal_pop flags agree
* auto/FROZEN1 capture 2: V_g equals the existing capture's per item
* auto/FROZEN1 capture 2: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/FROZEN1 capture 2: true plate kcal and kcal_pop equal the existing capture's per plate
* auto/FROZEN1 capture 3: the collector's rows cover the scorer's items and plates
* auto/FROZEN1 capture 3: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/FROZEN1 capture 3: a missed item has V_hat 0 and ape 100
* auto/FROZEN1 capture 3: the collector's volume columns equal the scorer's rows
* auto/FROZEN1 capture 3: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/FROZEN1 capture 3: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/FROZEN1 capture 3: item and plate kcal_pop flags agree
* auto/FROZEN1 capture 3: V_g equals the existing capture's per item
* auto/FROZEN1 capture 3: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/FROZEN1 capture 3: true plate kcal and kcal_pop equal the existing capture's per plate
* auto/CAP: the existing capture has rows for every scene and the same units in every table
* auto/CAP capture 2: rows for exactly the scenes of val_plates_rep2_ok.txt
* auto/CAP capture 2: the same scored GT items as the existing capture in those scenes
* auto/CAP capture 3: rows for exactly the scenes of val_plates_rep3_ok.txt
* auto/CAP capture 3: the same scored GT items as the existing capture in those scenes
* auto/CAP capture 1: the collector's rows cover the scorer's items and plates
* auto/CAP capture 1: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/CAP capture 1: a missed item has V_hat 0 and ape 100
* auto/CAP capture 1: the collector's volume columns equal the scorer's rows
* auto/CAP capture 1: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/CAP capture 1: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/CAP capture 1: item and plate kcal_pop flags agree
* auto/CAP capture 1: V_g equals the existing capture's per item
* auto/CAP capture 1: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/CAP capture 1: true plate kcal and kcal_pop equal the existing capture's per plate
* auto/CAP capture 2: the collector's rows cover the scorer's items and plates
* auto/CAP capture 2: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/CAP capture 2: a missed item has V_hat 0 and ape 100
* auto/CAP capture 2: the collector's volume columns equal the scorer's rows
* auto/CAP capture 2: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/CAP capture 2: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/CAP capture 2: item and plate kcal_pop flags agree
* auto/CAP capture 2: V_g equals the existing capture's per item
* auto/CAP capture 2: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/CAP capture 2: true plate kcal and kcal_pop equal the existing capture's per plate
* auto/CAP capture 3: the collector's rows cover the scorer's items and plates
* auto/CAP capture 3: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* auto/CAP capture 3: a missed item has V_hat 0 and ape 100
* auto/CAP capture 3: the collector's volume columns equal the scorer's rows
* auto/CAP capture 3: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* auto/CAP capture 3: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* auto/CAP capture 3: item and plate kcal_pop flags agree
* auto/CAP capture 3: V_g equals the existing capture's per item
* auto/CAP capture 3: true mass, true kcal and kcal_pop equal the existing capture's per item
* auto/CAP capture 3: true plate kcal and kcal_pop equal the existing capture's per plate
* M/FROZEN1: the existing capture has rows for every scene and the same units in every table
* M/FROZEN1 capture 2: rows for exactly the scenes of val_plates_rep2_ok.txt
* M/FROZEN1 capture 2: the same scored GT items as the existing capture in those scenes
* M/FROZEN1 capture 3: rows for exactly the scenes of val_plates_rep3_ok.txt
* M/FROZEN1 capture 3: the same scored GT items as the existing capture in those scenes
* M/FROZEN1 capture 1: the collector's rows cover the scorer's items and plates
* M/FROZEN1 capture 1: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/FROZEN1 capture 1: a missed item has V_hat 0 and ape 100
* M/FROZEN1 capture 1: the collector's volume columns equal the scorer's rows
* M/FROZEN1 capture 1: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/FROZEN1 capture 1: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/FROZEN1 capture 1: item and plate kcal_pop flags agree
* M/FROZEN1 capture 1: V_g equals the existing capture's per item
* M/FROZEN1 capture 1: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/FROZEN1 capture 1: true plate kcal and kcal_pop equal the existing capture's per plate
* M/FROZEN1 capture 2: the collector's rows cover the scorer's items and plates
* M/FROZEN1 capture 2: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/FROZEN1 capture 2: a missed item has V_hat 0 and ape 100
* M/FROZEN1 capture 2: the collector's volume columns equal the scorer's rows
* M/FROZEN1 capture 2: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/FROZEN1 capture 2: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/FROZEN1 capture 2: item and plate kcal_pop flags agree
* M/FROZEN1 capture 2: V_g equals the existing capture's per item
* M/FROZEN1 capture 2: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/FROZEN1 capture 2: true plate kcal and kcal_pop equal the existing capture's per plate
* M/FROZEN1 capture 3: the collector's rows cover the scorer's items and plates
* M/FROZEN1 capture 3: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/FROZEN1 capture 3: a missed item has V_hat 0 and ape 100
* M/FROZEN1 capture 3: the collector's volume columns equal the scorer's rows
* M/FROZEN1 capture 3: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/FROZEN1 capture 3: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/FROZEN1 capture 3: item and plate kcal_pop flags agree
* M/FROZEN1 capture 3: V_g equals the existing capture's per item
* M/FROZEN1 capture 3: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/FROZEN1 capture 3: true plate kcal and kcal_pop equal the existing capture's per plate
* M/CAP: the existing capture has rows for every scene and the same units in every table
* M/CAP capture 2: rows for exactly the scenes of val_plates_rep2_ok.txt
* M/CAP capture 2: the same scored GT items as the existing capture in those scenes
* M/CAP capture 3: rows for exactly the scenes of val_plates_rep3_ok.txt
* M/CAP capture 3: the same scored GT items as the existing capture in those scenes
* M/CAP capture 1: the collector's rows cover the scorer's items and plates
* M/CAP capture 1: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/CAP capture 1: a missed item has V_hat 0 and ape 100
* M/CAP capture 1: the collector's volume columns equal the scorer's rows
* M/CAP capture 1: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/CAP capture 1: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/CAP capture 1: item and plate kcal_pop flags agree
* M/CAP capture 1: V_g equals the existing capture's per item
* M/CAP capture 1: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/CAP capture 1: true plate kcal and kcal_pop equal the existing capture's per plate
* M/CAP capture 2: the collector's rows cover the scorer's items and plates
* M/CAP capture 2: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/CAP capture 2: a missed item has V_hat 0 and ape 100
* M/CAP capture 2: the collector's volume columns equal the scorer's rows
* M/CAP capture 2: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/CAP capture 2: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/CAP capture 2: item and plate kcal_pop flags agree
* M/CAP capture 2: V_g equals the existing capture's per item
* M/CAP capture 2: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/CAP capture 2: true plate kcal and kcal_pop equal the existing capture's per plate
* M/CAP capture 3: the collector's rows cover the scorer's items and plates
* M/CAP capture 3: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)
* M/CAP capture 3: a missed item has V_hat 0 and ape 100
* M/CAP capture 3: the collector's volume columns equal the scorer's rows
* M/CAP capture 3: the collector's mass_ape equals the recomputation on the mass population (1e-6)
* M/CAP capture 3: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)
* M/CAP capture 3: item and plate kcal_pop flags agree
* M/CAP capture 3: V_g equals the existing capture's per item
* M/CAP capture 3: true mass, true kcal and kcal_pop equal the existing capture's per item
* M/CAP capture 3: true plate kcal and kcal_pop equal the existing capture's per plate

## Reading limits (fixed in 8.4)

The repeats share the scene, the device and the person's scan-wide habits by design (1.2, 1.3), so a gain measured here is the one the modelled independent sources (pose drift, per-frame sensor noise, hand-held path, exposure) allow; it says nothing about error sources the simulator does not contain; a consensus cannot remove an error that all captures share. All secondary rows are unadjusted descriptions; only the primary comparison of section 1 answers the pre-declared question.
