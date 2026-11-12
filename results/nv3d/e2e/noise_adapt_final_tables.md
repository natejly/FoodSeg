# noise_adapt one-shot held-out evaluation
Wed Nov 11 22:00:25 EST 2026
default and new run from the same snapshot (HEAD b4a2be51 export; new differs only in pose_refine.py). bound = GT-pose F at the same noise.

#### FRESH NV-3D d, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.21 | +1.21 | 5.18 | 9.4 | 76 % | 100 % |  | +2.04 [+1.05, +2.70] |
| new | 41 | 4.21 | +1.21 | 5.18 | 9.4 | 76 % | 100 % | +0.00 [+0.00, +0.00] | +2.04 [+1.05, +2.70] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | -2.04 [-2.70, -1.05] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### FRESH NV-3D d, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 3.90 | +0.50 | 6.11 | 12.6 | 68 % | 97 % |  | +1.73 [+0.76, +2.42] |
| new | 99 | 3.90 | +0.50 | 6.11 | 12.6 | 68 % | 97 % | +0.00 [+0.00, +0.00] | +1.73 [+0.76, +2.42] |
| bound | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | -1.73 [-2.42, -0.76] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### FRESH MF3D d, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 4.00 | +0.28 | 8.66 | 20.6 | 54 % | 100 % |  | +0.63 [-0.97, +3.01] |
| new | 63 | 4.00 | +0.28 | 8.66 | 20.6 | 54 % | 100 % | +0.00 [+0.00, +0.00] | +0.63 [-0.97, +3.01] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | -0.63 [-3.01, +0.97] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### FRESH MF3D d, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 3.61 | +0.58 | 9.09 | 21.0 | 57 % | 100 % |  | +0.53 [-0.21, +2.05] |
| new | 125 | 3.61 | +0.58 | 9.09 | 21.0 | 57 % | 100 % | +0.00 [+0.00, +0.00] | +0.53 [-0.21, +2.05] |
| bound | 125 | 3.08 | +0.55 | 8.03 | 20.6 | 67 % | 0 % | -0.53 [-2.05, +0.21] |  |
(paired n = 125; scans present in some config but not paired: 165)

#### FRESH NV-3D d15, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.75 | -2.13 | 8.49 | 16.3 | 56 % | 95 % |  | +2.57 [+1.24, +4.79] |
| new | 41 | 4.75 | -2.13 | 8.49 | 16.3 | 56 % | 95 % | +0.00 [+0.00, +0.00] | +2.57 [+1.24, +4.79] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | -2.57 [-4.79, -1.24] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### FRESH NV-3D d15, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 4.22 | -1.52 | 9.56 | 25.8 | 57 % | 96 % |  | +2.05 [+1.03, +3.22] |
| new | 99 | 4.22 | -1.52 | 9.56 | 25.8 | 57 % | 96 % | +0.00 [+0.00, +0.00] | +2.05 [+1.03, +3.22] |
| bound | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | -2.05 [-3.22, -1.03] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### FRESH MF3D d15, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 5.00 | +0.04 | 10.21 | 28.9 | 49 % | 97 % |  | +1.64 [+0.08, +5.16] |
| new | 63 | 5.00 | +0.04 | 10.21 | 28.9 | 49 % | 97 % | +0.00 [+0.00, +0.00] | +1.64 [+0.08, +5.16] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | -1.64 [-5.16, -0.08] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### FRESH MF3D d15, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 4.51 | +0.52 | 10.37 | 25.6 | 53 % | 98 % |  | +1.43 [+0.51, +3.06] |
| new | 125 | 4.51 | +0.52 | 10.37 | 25.6 | 53 % | 98 % | +0.00 [+0.00, +0.00] | +1.43 [+0.51, +3.06] |
| bound | 125 | 3.08 | +0.55 | 8.03 | 20.6 | 67 % | 0 % | -1.43 [-3.06, -0.51] |  |
(paired n = 125; scans present in some config but not paired: 165)

#### FRESH NV-3D n5, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.23 | +4.23 | 6.15 | 13.5 | 59 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 41 | 4.23 | +4.23 | 6.15 | 13.5 | 59 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 41 | 4.23 | +4.23 | 6.15 | 13.5 | 59 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### FRESH NV-3D n5, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 4.30 | +4.16 | 6.77 | 15.8 | 56 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 99 | 4.30 | +4.16 | 6.77 | 15.8 | 56 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 99 | 4.30 | +4.16 | 6.77 | 15.8 | 56 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### FRESH MF3D n5, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 5.39 | +5.39 | 11.61 | 30.5 | 49 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 63 | 5.39 | +5.39 | 11.61 | 30.5 | 49 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 63 | 5.39 | +5.39 | 11.61 | 30.5 | 49 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### FRESH MF3D n5, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 5.20 | +5.20 | 12.01 | 30.2 | 50 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 125 | 5.20 | +5.20 | 12.01 | 30.2 | 50 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 125 | 5.20 | +5.20 | 12.01 | 30.2 | 50 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 125; scans present in some config but not paired: 0)

#### FRESH NV-3D n5d, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 9.22 | -8.16 | 10.81 | 19.4 | 32 % | 88 % |  | +5.00 [+0.89, +9.05] |
| new | 41 | 4.39 | +1.82 | 5.71 | 12.4 | 59 % | 98 % | -4.83 [-8.46, -1.14] | +0.17 [-1.96, +2.03] |
| bound | 41 | 4.23 | +4.23 | 6.15 | 13.5 | 59 % | 0 % | -5.00 [-9.05, -0.89] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### FRESH NV-3D n5d, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 8.21 | -7.33 | 11.45 | 19.8 | 26 % | 88 % |  | +3.92 [+1.55, +6.15] |
| new | 99 | 4.70 | +1.93 | 7.56 | 16.1 | 55 % | 94 % | -3.52 [-5.66, -1.41] | +0.40 [-1.03, +1.74] |
| bound | 99 | 4.30 | +4.16 | 6.77 | 15.8 | 56 % | 0 % | -3.92 [-6.15, -1.55] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### FRESH MF3D n5d, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 9.17 | -3.45 | 11.92 | 26.8 | 27 % | 98 % |  | +3.78 [-0.51, +6.11] |
| new | 63 | 5.37 | +1.78 | 10.72 | 22.9 | 48 % | 100 % | -3.80 [-6.35, +0.94] | -0.02 [-2.36, +3.34] |
| bound | 63 | 5.39 | +5.39 | 11.61 | 30.5 | 49 % | 0 % | -3.78 [-6.11, +0.51] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### FRESH MF3D n5d, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 7.78 | -3.35 | 12.18 | 26.7 | 33 % | 94 % |  | +2.59 [+0.34, +4.91] |
| new | 125 | 5.23 | +2.11 | 11.24 | 26.1 | 49 % | 99 % | -2.55 [-4.57, -0.37] | +0.03 [-1.33, +1.76] |
| bound | 125 | 5.20 | +5.20 | 12.01 | 30.2 | 50 % | 0 % | -2.59 [-4.91, -0.34] |  |
(paired n = 125; scans present in some config but not paired: 0)

#### CLEAN NV-3D, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### CLEAN NV-3D, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### CLEAN MF3D, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### CLEAN MF3D, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 3.08 | +0.55 | 8.03 | 20.6 | 67 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 125 | 3.08 | +0.55 | 8.03 | 20.6 | 67 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 125 | 3.08 | +0.55 | 8.03 | 20.6 | 67 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 125; scans present in some config but not paired: 0)

#### VERIFIER NV drift (scans_dd), test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.81 | -0.20 | 7.75 | 15.2 | 51 % | 98 % |  | +2.63 [+1.18, +5.68] |
| new | 41 | 4.68 | -0.20 | 7.75 | 15.5 | 54 % | 98 % | -0.13 [-0.47, +0.28] | +2.51 [+1.12, +5.75] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | -2.63 [-5.68, -1.18] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### VERIFIER NV drift (scans_dd), all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 4.21 | -0.58 | 8.59 | 20.6 | 57 % | 96 % |  | +2.04 [+1.26, +3.08] |
| new | 99 | 4.20 | -0.20 | 8.63 | 20.6 | 57 % | 98 % | -0.01 [-0.38, +0.55] | +2.02 [+1.32, +3.17] |
| bound | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | -2.04 [-3.08, -1.26] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### VERIFIER MF drift (mf3d_dd), held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 4.41 | +1.02 | 10.36 | 20.0 | 57 % | 100 % |  | +1.04 [-0.39, +4.05] |
| new | 63 | 4.41 | +1.02 | 10.36 | 20.0 | 57 % | 100 % | +0.00 [+0.00, +0.00] | +1.04 [-0.39, +4.05] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | -1.04 [-4.05, +0.39] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### VERIFIER NV nv_s1, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.44 | +1.97 | 5.51 | 13.6 | 63 % | 100 % |  | +2.26 [+0.90, +2.97] |
| new | 41 | 4.44 | +1.97 | 5.51 | 13.6 | 63 % | 100 % | +0.00 [+0.00, +0.00] | +2.26 [+0.90, +2.97] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | -2.26 [-2.97, -0.90] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### VERIFIER NV nv_s1, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 4.06 | +1.16 | 6.61 | 15.1 | 63 % | 97 % |  | +1.89 [+1.01, +2.69] |
| new | 99 | 3.94 | +1.16 | 6.27 | 14.2 | 64 % | 98 % | -0.13 [-0.56, +0.00] | +1.77 [+0.90, +2.65] |
| bound | 99 | 2.17 | -0.98 | 4.25 | 11.0 | 78 % | 0 % | -1.89 [-2.69, -1.01] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### VERIFIER NV nv_s1x15, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 4.56 | +0.55 | 7.80 | 17.2 | 59 % | 100 % |  | +2.39 [+0.64, +3.98] |
| new | 41 | 4.56 | +0.55 | 7.80 | 17.2 | 59 % | 100 % | +0.00 [+0.00, +0.00] | +2.39 [+0.64, +3.98] |
| bound | 41 | 2.17 | -0.40 | 3.75 | 11.9 | 78 % | 0 % | -2.39 [-3.98, -0.64] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### VERIFIER NV nv_s1x15, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 98 | 4.68 | -1.01 | 10.97 | 31.3 | 53 % | 97 % |  | +2.53 [+1.64, +4.38] |
| new | 98 | 4.68 | -1.01 | 10.97 | 31.3 | 53 % | 97 % | +0.00 [+0.00, +0.00] | +2.53 [+1.64, +4.38] |
| bound | 98 | 2.16 | -0.74 | 4.01 | 8.9 | 79 % | 0 % | -2.53 [-4.38, -1.64] |  |
(paired n = 98; scans present in some config but not paired: 3)

#### VERIFIER NV nv_n5_dd, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 8.23 | -7.02 | 11.08 | 25.8 | 32 % | 93 % |  | +3.47 [+0.86, +7.73] |
| new | 41 | 5.19 | +0.49 | 7.67 | 18.1 | 49 % | 98 % | -3.04 [-6.47, +0.30] | +0.42 [-1.31, +3.23] |
| bound | 41 | 4.76 | +4.76 | 6.43 | 15.9 | 56 % | 0 % | -3.47 [-7.73, -0.86] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### VERIFIER NV nv_n5_dd, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 8.48 | -7.40 | 12.47 | 26.6 | 33 % | 89 % |  | +3.63 [+1.34, +6.00] |
| new | 99 | 4.74 | +1.57 | 8.55 | 18.6 | 52 % | 95 % | -3.74 [-6.01, -0.93] | -0.12 [-1.07, +1.62] |
| bound | 99 | 4.85 | +4.57 | 7.16 | 16.4 | 53 % | 0 % | -3.63 [-6.00, -1.34] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### VERIFIER NV nv_n5 (5 mm, no drift), all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 4.85 | +4.57 | 7.16 | 16.4 | 53 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 99 | 4.85 | +4.57 | 7.16 | 16.4 | 53 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 99 | 4.85 | +4.57 | 7.16 | 16.4 | 53 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### VERIFIER MF mf_s1, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 3.09 | +0.17 | 8.01 | 19.4 | 57 % | 100 % |  | -0.27 [-1.38, +1.67] |
| new | 63 | 3.09 | +0.17 | 8.01 | 19.4 | 57 % | 100 % | +0.00 [+0.00, +0.00] | -0.27 [-1.38, +1.67] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | +0.27 [-1.67, +1.38] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### VERIFIER MF mf_s1x15, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 5.91 | +0.14 | 9.35 | 19.3 | 46 % | 100 % |  | +2.55 [-0.42, +5.59] |
| new | 63 | 5.91 | +0.14 | 9.35 | 19.3 | 46 % | 100 % | +0.00 [+0.00, +0.00] | +2.55 [-0.42, +5.59] |
| bound | 63 | 3.37 | +0.79 | 7.86 | 20.9 | 63 % | 0 % | -2.55 [-5.59, +0.42] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### VERIFIER MF mfn5_dd (5 mm + drift), held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 8.04 | -2.08 | 13.47 | 30.7 | 32 % | 89 % |  | +3.14 [-0.87, +7.33] |
| new | 63 | 6.53 | +3.21 | 12.93 | 30.5 | 41 % | 95 % | -1.51 [-5.37, +1.07] | +1.63 [-1.43, +3.85] |
| bound | 63 | 4.90 | +4.68 | 11.16 | 29.8 | 51 % | 0 % | -3.14 [-7.33, +0.87] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### VERIFIER MF mf3dn5 (5 mm, no drift), held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs bound [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 4.90 | +4.68 | 11.16 | 29.8 | 51 % | 0 % |  | +0.00 [+0.00, +0.00] |
| new | 63 | 4.90 | +4.68 | 11.16 | 29.8 | 51 % | 0 % | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| bound | 63 | 4.90 | +4.68 | 11.16 | 29.8 | 51 % | 0 % | +0.00 [+0.00, +0.00] |  |
(paired n = 63; scans present in some config but not paired: 0)

## pose error before -> after (fresh drifted sets; vertical, horizontal, rotation, breathing)
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| nv_f_d/base | 105 | 97 % | 3.33 / 6.82 -> 0.10 / 0.20 | 4.83 / 9.61 -> 1.45 / 2.91 | 0.82 / 1.84 -> 0.32 / 0.59 | -0.59 / -1.91 / +0.50 |
| nv_f_d/new | 105 | 97 % | 3.33 / 6.82 -> 0.10 / 0.20 | 4.83 / 9.61 -> 1.45 / 2.91 | 0.82 / 1.84 -> 0.32 / 0.59 | -0.59 / -1.91 / +0.50 |
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| nv_f_d15/base | 105 | 96 % | 5.00 / 10.29 -> 0.11 / 0.20 | 7.25 / 14.45 -> 1.67 / 4.70 | 1.25 / 2.75 -> 0.40 / 0.89 | -0.45 / -1.97 / +1.41 |
| nv_f_d15/new | 105 | 96 % | 5.00 / 10.29 -> 0.11 / 0.20 | 7.25 / 14.45 -> 1.67 / 4.70 | 1.25 / 2.75 -> 0.40 / 0.89 | -0.45 / -1.97 / +1.41 |
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| nv_f_n5d/base | 105 | 88 % | 3.33 / 6.82 -> 0.29 / 0.72 | 4.83 / 9.61 -> 2.54 / 4.80 | 0.82 / 1.84 -> 0.36 / 0.62 | +1.32 / -0.57 / +3.25 |
| nv_f_n5d/new | 105 | 94 % | 3.33 / 6.82 -> 0.24 / 0.31 | 4.83 / 9.61 -> 2.29 / 3.66 | 0.82 / 1.84 -> 0.38 / 0.63 | -0.56 / -1.75 / +1.24 |
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| mf_f_d/base | 125 | 100 % | 3.37 / 6.94 -> 0.11 / 0.18 | 4.80 / 10.07 -> 0.74 / 2.10 | 0.90 / 1.73 -> 0.31 / 0.52 | -0.19 / -1.14 / +0.61 |
| mf_f_d/new | 125 | 100 % | 3.37 / 6.94 -> 0.11 / 0.18 | 4.80 / 10.07 -> 0.74 / 2.10 | 0.90 / 1.73 -> 0.31 / 0.52 | -0.19 / -1.14 / +0.61 |
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| mf_f_d15/base | 125 | 98 % | 5.01 / 10.36 -> 0.11 / 0.19 | 7.22 / 15.11 -> 0.84 / 2.95 | 1.34 / 2.59 -> 0.40 / 0.78 | -0.18 / -1.15 / +0.77 |
| mf_f_d15/new | 125 | 98 % | 5.01 / 10.36 -> 0.11 / 0.19 | 7.22 / 15.11 -> 0.84 / 2.95 | 1.34 / 2.59 -> 0.40 / 0.78 | -0.18 / -1.15 / +0.77 |
| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |
|---|---|---|---|---|---|---|
| mf_f_n5d/base | 125 | 94 % | 3.37 / 6.94 -> 0.29 / 0.46 | 4.80 / 10.07 -> 2.57 / 3.78 | 0.90 / 1.73 -> 0.36 / 0.61 | +1.91 / +0.37 / +3.10 |
| mf_f_n5d/new | 125 | 99 % | 3.37 / 6.94 -> 0.23 / 0.29 | 4.80 / 10.07 -> 1.81 / 2.80 | 0.90 / 1.73 -> 0.39 / 0.61 | +0.24 / -1.12 / +1.37 |

## acceptance / sigma_hat / rho / refine seconds (pose instrument)
| nv_f_d/base | 105 | 97 % | 0.255 / 0.474 / 0.573 / 0.637 | 0.580 / 0.690 | 0.84 | nan | nan | 24 | nan / nan / nan / nan |
| nv_f_d/new | 105 | 97 % | 0.255 / 0.474 / 0.573 / 0.637 | 0.580 / 0.690 | 0.84 | 2.01 | 1.00 | 17 | nan / nan / nan / nan |
| nv_f_d15/base | 105 | 96 % | 0.347 / 0.514 / 0.606 / 0.662 | 0.620 / 0.700 | 0.88 | nan | nan | 21 | nan / nan / nan / nan |
| nv_f_d15/new | 105 | 96 % | 0.347 / 0.514 / 0.606 / 0.662 | 0.620 / 0.700 | 0.88 | 2.01 | 1.00 | 21 | nan / nan / nan / nan |
| nv_f_n5d/base | 105 | 88 % | 0.095 / 0.224 / 0.300 / 0.371 | 0.215 / 0.341 | 0.69 | nan | nan | 22 | nan / nan / nan / nan |
| nv_f_n5d/new | 105 | 94 % | 0.090 / 0.332 / 0.463 / 0.613 | 0.278 / 0.529 | 0.71 | 4.96 | 1.77 | 25 | nan / nan / nan / nan |
| mf_f_d/base | 125 | 100 % | 0.324 / 0.489 / 0.597 / 0.624 | 0.567 / 0.685 | 0.89 | nan | nan | 21 | nan / nan / nan / nan |
| mf_f_d/new | 125 | 100 % | 0.324 / 0.491 / 0.597 / 0.624 | 0.567 / 0.685 | 0.89 | 2.01 | 1.00 | 21 | nan / nan / nan / nan |
| mf_f_d15/base | 125 | 98 % | 0.428 / 0.537 / 0.615 / 0.648 | 0.611 / 0.699 | 0.92 | nan | nan | 21 | nan / nan / nan / nan |
| mf_f_d15/new | 125 | 98 % | 0.428 / 0.537 / 0.615 / 0.649 | 0.612 / 0.699 | 0.92 | 2.01 | 1.00 | 21 | nan / nan / nan / nan |
| mf_f_n5d/base | 125 | 94 % | 0.119 / 0.227 / 0.312 / 0.376 | 0.209 / 0.340 | 0.74 | nan | nan | 22 | nan / nan / nan / nan |
| mf_f_n5d/new | 125 | 99 % | 0.132 / 0.314 / 0.494 / 0.570 | 0.260 / 0.549 | 0.75 | 4.97 | 1.77 | 24 | nan / nan / nan / nan |
done
