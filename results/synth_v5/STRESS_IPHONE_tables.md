# iphone_v2 stress test
Thu Nov 12 02:39:15 PM EST 2026
snapshot: commit 56096043c9810122426856cf1d8cf6ed3b6399c6 foodscan from HEAD EXCEPT foodscan/volume.py from the working tree (gate_mode, opt-in shrink; sha256 1c881848cb93a40e); everything else from the working tree at 2026-11-12T18:33:04Z 

#### NV-3D nv_i2, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % |  |  |
| adapt | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % | +0.00 [+0.00, +0.00] |  |
| shrink | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % | -0.00 [-0.14, +0.06] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### NV-3D nv_i2, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 9.25 | -4.45 | 11.49 | 22.5 | 33 % | 2 % |  |  |
| adapt | 99 | 9.25 | -4.45 | 11.49 | 22.5 | 33 % | 2 % | +0.00 [+0.00, +0.00] |  |
| shrink | 99 | 9.25 | -4.45 | 11.48 | 22.6 | 33 % | 2 % | +0.00 [-0.36, +0.11] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### NV-3D nv_i2d, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 41 | 6.23 | -0.94 | 9.26 | 22.0 | 39 % | 100 % |  |  |
| adapt | 41 | 6.23 | -0.94 | 9.35 | 22.0 | 37 % | 100 % | +0.00 [+0.00, +0.64] |  |
| shrink | 41 | 6.30 | -0.94 | 9.27 | 22.0 | 39 % | 100 % | +0.07 [-0.36, +0.15] |  |
(paired n = 41; scans present in some config but not paired: 174)

#### NV-3D nv_i2d, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 99 | 7.82 | -1.74 | 10.50 | 21.5 | 38 % | 100 % |  |  |
| adapt | 99 | 7.91 | -1.74 | 10.47 | 21.5 | 38 % | 100 % | +0.08 [+0.00, +0.38] |  |
| shrink | 99 | 7.82 | -1.75 | 10.50 | 21.5 | 38 % | 100 % | -0.00 [-0.27, +0.33] |  |
(paired n = 99; scans present in some config but not paired: 0)

#### MF3D mf_i2, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 5.33 | -0.39 | 10.27 | 24.5 | 48 % | 8 % |  |  |
| adapt | 63 | 5.33 | -0.39 | 10.27 | 24.5 | 48 % | 8 % | +0.00 [+0.00, +0.00] |  |
| shrink | 63 | 5.12 | -0.39 | 10.26 | 24.9 | 49 % | 8 % | -0.21 [-1.09, +0.14] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### MF3D mf_i2, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 6.27 | -1.30 | 11.66 | 24.6 | 38 % | 9 % |  |  |
| adapt | 125 | 6.27 | -1.30 | 11.66 | 24.6 | 38 % | 9 % | +0.00 [+0.00, +0.00] |  |
| shrink | 125 | 6.15 | -1.32 | 11.65 | 24.9 | 38 % | 9 % | -0.11 [-0.34, +0.10] |  |
(paired n = 125; scans present in some config but not paired: 0)

#### MF3D mf_i2d, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 63 | 6.68 | +3.14 | 11.24 | 27.6 | 43 % | 98 % |  |  |
| adapt | 63 | 6.68 | +3.14 | 11.29 | 27.6 | 43 % | 100 % | +0.00 [-0.82, +0.58] |  |
| shrink | 63 | 6.39 | +1.88 | 11.04 | 27.5 | 44 % | 98 % | -0.29 [-2.13, +0.20] |  |
(paired n = 63; scans present in some config but not paired: 0)

#### MF3D mf_i2d, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] | d vs None [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| default | 125 | 7.62 | +2.38 | 12.15 | 26.7 | 38 % | 99 % |  |  |
| adapt | 125 | 7.62 | +2.38 | 12.22 | 26.7 | 38 % | 100 % | +0.00 [-0.33, +0.17] |  |
| shrink | 125 | 7.11 | +1.44 | 12.06 | 26.6 | 38 % | 99 % | -0.51 [-1.01, +0.05] |  |
(paired n = 125; scans present in some config but not paired: 0)
done
