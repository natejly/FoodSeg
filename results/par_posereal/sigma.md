# posereal: the gate's noise estimate by frame subset (amendment A2 item 5)

sigma = 1.4826 x the median |observed - predicted table depth| over the table pixels of every view the gate saw (`foodscan.volume.depth_noise_sigma`, after the in-run pose refinement, ALL frames pooled); the gate refuses carving above 12 mm.  The hook of `eval.par_posereal_run --sigma-hook` (tier 1b: the forced-carve runs) records per-view histograms (200 bins of 0.1 mm over 0-20 mm), the views' TRUE camera elevations (spec GT), the plane tilt and the gravity-fallback flag; sigma of a subset is read off the pooled histogram (linear inside the bin) and sigma(all frames) is checked against the stored `run.carve.sigma_mm` (tolerance 0.05 mm).  Steep: T0 all frames; T2 frames 0-23 (the stock ring); T6 and T6s frames whose true elevation is 35 degrees or more; low: the others (T2: the 8 appended frames).  The 35-degree split is reported for every arm.  Medians over the scenes with scene-clustered 95% intervals (2000 resamples, seed 0).  Descriptive; a check of the matched model, not a tuning target.

Gate G4: **PASS**

## 1. Sigma by frame subset, forced-carve runs with the hook (mm)

| arm | condition | scenes | sigma(all) | sigma(steep) | sigma(low) | scenes above 12 mm: all frames | steep frames only | paired sigma(all) - sigma(steep) | sigma(elev >= 35) | sigma(elev < 35) | check vs run.carve.sigma_mm: max abs diff mm (0.05) | gravity fallback scenes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | C0c | 21 | 7.35 [5.51, 11.76] | 7.35 [5.51, 11.76] | n/a | 6 of 21 | 6 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 7.35 [5.51, 11.76] | 12.44 [10.40, 15.90] | 0.0074 OK | 9 |
| T0 | Gc | 21 | 3.97 [3.55, 5.59] | 3.97 [3.55, 5.59] | n/a | 0 of 21 | 0 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 3.97 [3.55, 5.59] | 2.61 [1.69, 3.90] | 0.0040 OK | 0 |
| T0 | RFc | 21 | 4.25 [3.39, 5.72] | 4.25 [3.39, 5.72] | n/a | 0 of 21 | 0 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 4.25 [3.39, 5.72] | 3.01 [1.89, 5.20] | 0.0147 OK | 1 |
| T2 | C0c | 21 | 10.08 [4.97, 13.51] | 10.05 [6.40, 13.28] | 11.18 [3.90, 12.86] | 9 of 21 | 9 of 21 | -0.00 [-0.11, 0.18] (steep lower in 10 of 21) | 10.05 [6.40, 13.28] | 10.32 [3.90, 12.86] | 0.0061 OK | 11 |
| T2 | Gc | 21 | 3.74 [3.50, 4.39] | 3.98 [3.51, 5.48] | 3.29 [2.68, 3.47] | 0 of 21 | 0 of 21 | -0.24 [-0.68, -0.05] (steep lower in 3 of 21) | 3.98 [3.51, 5.48] | 3.29 [2.68, 3.47] | 0.0037 OK | 0 |
| T2 | RFc | 21 | 3.83 [3.45, 4.77] | 4.16 [3.41, 5.53] | 3.46 [3.06, 3.69] | 0 of 21 | 0 of 21 | -0.17 [-0.55, -0.01] (steep lower in 4 of 21) | 4.16 [3.41, 5.53] | 3.46 [3.05, 3.69] | 0.0044 OK | 0 |
| T6s | C0c | 21 | 13.52 [12.38, 14.48] | 13.57 [12.64, 14.54] | 13.90 [13.64, 14.90] | 15 of 21 | 15 of 21 | 0.18 [-0.19, 0.27] (steep lower in 13 of 21) | 13.57 [12.64, 14.54] | 13.90 [13.64, 14.90] | 0.0039 OK | 18 |
| T6s | Gc | 21 | 3.80 [3.42, 4.04] | 4.18 [3.40, 5.33] | 3.32 [3.23, 3.49] | 0 of 21 | 0 of 21 | -0.42 [-1.01, -0.06] (steep lower in 4 of 21) | 4.18 [3.40, 5.33] | 3.32 [3.23, 3.49] | 0.0027 OK | 0 |
| T6s | RFc | 21 | 4.22 [3.77, 4.88] | 4.57 [3.69, 5.82] | 3.86 [3.56, 3.91] | 0 of 21 | 0 of 21 | -0.35 [-0.84, -0.07] (steep lower in 4 of 21) | 4.57 [3.69, 5.82] | 3.86 [3.56, 3.91] | 0.0044 OK | 0 |
| T6 | C0c | 21 | 13.14 [12.16, 14.26] | 13.65 [11.84, 14.35] | 13.51 [11.48, 14.21] | 16 of 21 | 14 of 21 | 0.04 [-0.29, 0.30] (steep lower in 11 of 21) | 13.65 [11.84, 14.35] | 13.51 [11.48, 14.21] | 0.0055 OK | 17 |
| T6 | Gc | 21 | 3.79 [3.40, 4.06] | 4.20 [3.37, 5.54] | 3.39 [3.24, 3.51] | 0 of 21 | 0 of 21 | -0.43 [-0.95, -0.09] (steep lower in 4 of 21) | 4.20 [3.37, 5.54] | 3.39 [3.24, 3.51] | 0.0017 OK | 0 |
| T6 | RFc | 21 | 4.14 [3.75, 4.90] | 4.51 [3.67, 5.71] | 3.89 [3.68, 4.18] | 0 of 21 | 0 of 21 | -0.17 [-0.84, -0.06] (steep lower in 5 of 21) | 4.51 [3.67, 5.71] | 3.89 [3.68, 4.18] | 0.0021 OK | 0 |

Scenes without a defined subset (fewer than 2001 table pixels, or no elevation recorded) are left out of that column's median; the counts of scenes above 12 mm are over the scenes where the sigma is defined.

## 2. The gate's own sigma (`run.carve.sigma_mm`, all frames) per arm and condition, next to the real scans

Real scans (two iPad scans of one meal, 292 and 207 views, the gate on): 20261017_212836 2.25 mm, 20261017_213105 4.39 mm (source: results/frozen/real_runs/runs/BASE/real/*.json (support.carve.sigma_mm)).  Sigma under RF is a check of the matched model, not a tuning target.

| arm | condition | scenes | sigma median [CI] mm | scenes above 12 mm | gate on (carve) |
|---|---|---|---|---|---|
| T0 | C0 | 21 | 7.35 [5.51, 11.76] | 6 of 21 | 15 |
| T0 | G | 21 | 3.97 [3.55, 5.59] | 0 of 21 | 21 |
| T0 | RF | 21 | 4.25 [3.39, 5.72] | 0 of 21 | 21 |
| T0 | C0c | 21 | 7.35 [5.51, 11.76] | 6 of 21 | 21 |
| T0 | Gc | 21 | 3.97 [3.55, 5.59] | 0 of 21 | 21 |
| T0 | RFc | 21 | 4.25 [3.39, 5.72] | 0 of 21 | 21 |
| T2 | C0 | 21 | 10.08 [4.97, 13.52] | 9 of 21 | 12 |
| T2 | G | 21 | 3.73 [3.50, 4.38] | 0 of 21 | 21 |
| T2 | RF | 21 | 3.83 [3.45, 4.77] | 0 of 21 | 21 |
| T2 | C0c | 21 | 10.08 [4.97, 13.52] | 9 of 21 | 21 |
| T2 | Gc | 21 | 3.73 [3.50, 4.38] | 0 of 21 | 21 |
| T2 | RFc | 21 | 3.83 [3.45, 4.77] | 0 of 21 | 21 |
| T6s | C0 | 21 | 13.52 [12.38, 14.48] | 15 of 21 | 6 |
| T6s | G | 21 | 3.80 [3.42, 4.04] | 0 of 21 | 21 |
| T6s | RF | 21 | 4.23 [3.77, 4.88] | 0 of 21 | 21 |
| T6s | C0c | 21 | 13.52 [12.38, 14.48] | 15 of 21 | 21 |
| T6s | Gc | 21 | 3.80 [3.42, 4.04] | 0 of 21 | 21 |
| T6s | RFc | 21 | 4.23 [3.77, 4.88] | 0 of 21 | 21 |
| T6 | C0 | 21 | 13.14 [12.16, 14.26] | 16 of 21 | 5 |
| T6 | G | 21 | 3.80 [3.40, 4.06] | 0 of 21 | 21 |
| T6 | RF | 21 | 4.15 [3.75, 4.90] | 0 of 21 | 21 |
| T6 | C0c | 21 | 13.14 [12.16, 14.26] | 16 of 21 | 21 |
| T6 | Gc | 21 | 3.80 [3.40, 4.06] | 0 of 21 | 21 |
| T6 | RFc | 21 | 4.15 [3.75, 4.90] | 0 of 21 | 21 |

Reading (A2 item 6, in words and not as a rule): if sigma(steep) is below 12 mm where sigma(all) is above it, low frames trip the gate under pose error; if both are above, the pose error does.
