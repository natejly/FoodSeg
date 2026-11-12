| statistic | real median [min, max] (n=7) | iphone_v1 (smoke, n=5) | iphone_v2 (150 held-out scenes) | v2 inside real range |
|---|---|---|---|---|
| within-frame sigma, MAD (mm) | 1.78 [1.52, 3.15] | 2.47 | 3.09 | yes |
|   smooth part (mm) | 1.75 [1.50, 3.14] | 2.45 | 3.07 | yes |
|   3 px high-pass part (mm) | 0.243 [0.187, 0.349] | 0.301 | 0.332 | yes |
| autocorr lag 1 (h+v)/2 | 0.97 [0.93, 0.99] | 0.89 | 0.96 | yes |
| autocorr lag 2 (h+v)/2 | 0.94 [0.85, 0.98] | 0.85 | 0.93 | yes |
| autocorr lag 4 (h+v)/2 | 0.87 [0.70, 0.94] | 0.78 | 0.88 | yes |
| autocorr lag 8 (h+v)/2 | 0.71 [0.48, 0.85] | 0.63 | 0.77 | yes |
| high-pass autocorr lag 1 | 0.68 [0.59, 0.77] | 0.25 | 0.48 | NO |
| high-pass autocorr lag 2 | 0.50 [0.39, 0.59] | 0.14 | 0.29 | NO |
| sigma, incidence 0-25 deg (mm) | 2.83 [1.02, 5.84] | 2.50 | 4.25 | yes |
| sigma, incidence 25-45 deg (mm) | 1.75 [1.33, 3.54] | 2.30 | 2.71 | yes |
| sigma, incidence 45-60 deg (mm) | 2.14 [1.37, 3.82] | 2.58 | 2.80 | yes |
| sigma, incidence 60-75 deg (mm) | 4.23 [3.05, 9.11] | 3.38 | 3.64 | yes |
| sigma, conf 1 (mm) | 8.40 [3.24, 15.56] | 7.57 | 8.47 | yes |
| sigma, conf 2 (mm) | 1.75 [1.42, 3.12] | 2.42 | 3.00 | yes |
| share conf 0 | 0.009 [0.001, 0.036] | 0.033 | 0.008 | yes |
| share conf 1 | 0.040 [0.004, 0.169] | 0.026 | 0.028 | yes |
| share conf 2 | 0.951 [0.795, 0.995] | 0.940 | 0.963 | yes |
| edge ramp: bridged fraction | 0.83 [0.76, 0.94] | 0.79 | 0.78 | yes |
| edge profile at -2 px | 0.06 [0.04, 0.08] | 0.18 | -0.07 | NO |
| edge profile at -1 px | 0.25 [0.20, 0.29] | 0.25 | 0.04 | NO |
| edge profile at 0 px | 0.58 [0.56, 0.61] | 0.44 | 0.36 | NO |
| edge profile at 1 px | 0.76 [0.76, 0.77] | 0.59 | 0.61 | NO |
| edge profile at 3 px | 0.91 [0.91, 0.92] | 0.85 | 0.85 | NO |
| edge bleed outside the mask (px) | 0.33 [0.25, 0.40] | 1.12 | 0.05 | NO |
| edge conf-2 share at -1 px | 1.00 [1.00, 1.00] | 0.90 | 0.92 | NO |
| sigma against a global plane (mm) | 5.14 [2.65, 6.48] | 4.71 | 8.31 | NO |
| per-frame offset SD (mm) | 3.36 [0.60, 6.22] | 3.28 | 2.52 | yes |
| per-frame tilt (deg, median) | 1.03 [0.30, 1.45] | 0.56 | 1.72 | NO |

18 of 29 rows have the iphone_v2 median inside the real min-max over scans.
