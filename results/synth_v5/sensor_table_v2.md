| statistic | real median [min, max] (n=7) | iphone_v1 (Blender, n=5) | iphone_v2 (Blender, n=5) | v2 inside real range |
|---|---|---|---|---|
| within-frame sigma, MAD (mm) | 1.78 [1.52, 3.15] | 2.47 | 2.42 | yes |
|   smooth part (mm) | 1.75 [1.50, 3.14] | 2.45 | 2.41 | yes |
|   3 px high-pass part (mm) | 0.243 [0.187, 0.349] | 0.301 | 0.285 | yes |
| autocorr lag 1 (h+v)/2 | 0.97 [0.93, 0.99] | 0.89 | 0.88 | NO |
| autocorr lag 2 (h+v)/2 | 0.94 [0.85, 0.98] | 0.85 | 0.84 | NO |
| autocorr lag 4 (h+v)/2 | 0.87 [0.70, 0.94] | 0.78 | 0.79 | yes |
| autocorr lag 8 (h+v)/2 | 0.71 [0.48, 0.85] | 0.63 | 0.64 | yes |
| high-pass autocorr lag 1 | 0.68 [0.59, 0.77] | 0.25 | 0.33 | NO |
| high-pass autocorr lag 2 | 0.50 [0.39, 0.59] | 0.14 | 0.17 | NO |
| sigma, incidence 0-25 deg (mm) | 2.83 [1.02, 5.84] | 2.50 | 2.41 | yes |
| sigma, incidence 25-45 deg (mm) | 1.75 [1.33, 3.54] | 2.30 | 2.35 | yes |
| sigma, incidence 45-60 deg (mm) | 2.14 [1.37, 3.82] | 2.58 | 2.59 | yes |
| sigma, incidence 60-75 deg (mm) | 4.23 [3.05, 9.11] | 3.38 | 3.89 | yes |
| sigma, conf 1 (mm) | 8.40 [3.24, 15.56] | 7.57 | 7.81 | yes |
| sigma, conf 2 (mm) | 1.75 [1.42, 3.12] | 2.42 | 2.37 | yes |
| share conf 0 | 0.009 [0.001, 0.036] | 0.033 | 0.010 | yes |
| share conf 1 | 0.040 [0.004, 0.169] | 0.026 | 0.026 | yes |
| share conf 2 | 0.951 [0.795, 0.995] | 0.940 | 0.964 | yes |
| edge ramp: bridged fraction | 0.83 [0.76, 0.94] | 0.79 | 0.81 | yes |
| edge profile at -2 px | 0.06 [0.04, 0.08] | 0.18 | 0.09 | NO |
| edge profile at -1 px | 0.25 [0.20, 0.29] | 0.25 | 0.22 | yes |
| edge profile at 0 px | 0.58 [0.56, 0.61] | 0.44 | 0.44 | NO |
| edge profile at 1 px | 0.76 [0.76, 0.77] | 0.59 | 0.61 | NO |
| edge profile at 3 px | 0.91 [0.91, 0.92] | 0.85 | 0.83 | NO |
| edge bleed outside the mask (px) | 0.33 [0.25, 0.40] | 1.12 | 0.63 | NO |
| edge conf-2 share at -1 px | 1.00 [1.00, 1.00] | 0.90 | 0.91 | NO |
| sigma against a global plane (mm) | 5.14 [2.65, 6.48] | 4.71 | 5.01 | yes |
| per-frame offset SD (mm) | 3.36 [0.60, 6.22] | 3.28 | 2.29 | yes |
| per-frame tilt (deg, median) | 1.03 [0.30, 1.45] | 0.56 | 0.84 | yes |

19 of 29 rows have the iphone_v2 median inside the real min-max over scans.

Notes. n=5 Blender scenes (s005000-s005004, re-finalized from re-rendered raw frames, seed 5); real = 7 usable iPad scans (edge rows: only the 2 scans with food masks). "inside" = the v2 median lies within the min-max over real scans.
Seed replicate (seed 7, `tune_out/v2seed7.json`): per-frame tilt median 0.90 deg, conf 0 share per scene 0.006-0.024.
Edge bleed: the row above (0.63 px) uses the original definition, summing all bins -6..-1. In plated Blender scenes bins -6..-4 sit on the dish rim / neighbouring items (clean-geometry baseline from `gt/depth_clean`, same masks: median 0.29 px, range 0-5.4), so that definition cannot reach the real 0.33. The sensor-attributable part is the near-edge sum over bins -3..-1: real 0.33 (0.017 + 0.064 + 0.246), v1 0.54, v2 0.27; and on the clean analytic plate scene (`eval.lidar_validate`) v1 0.365, v2 0.296 px (real 0.25-0.40).
The rows that are still outside the real spread (autocorrelation lag 1-2, high-pass autocorrelation, edge profile at 0, 1, 3 px, conf-2 share at -1 px) were not targeted and are unchanged from v1.
