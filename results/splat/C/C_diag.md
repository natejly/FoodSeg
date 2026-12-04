# Stage C diagnostic: distance of the true surface to the aligned SAM 3D mesh (mm), per input condition, per item = median over the captured views

| rung | condition | n items | alignment residual to the observed points | visible GT samples to mesh (median) | hidden-underside samples to mesh (median) | hidden-underside samples to mesh (p90) |
|---|---|---|---|---|---|---|
| B | R | 119 | 1.57 [1.37, 1.77] | 2.15 [1.96, 2.38] | 3.76 [3.28, 4.19] | 6.95 [6.09, 8.04] |
| B | Rref | 119 | 1.52 [1.35, 1.75] | 2.08 [1.85, 2.36] | 3.68 [3.18, 3.99] | 7.04 [5.98, 7.67] |
| B | Idish | 120 | 1.52 [1.35, 1.76] | 2.20 [1.80, 2.53] | 3.30 [2.89, 3.84] | 6.74 [6.00, 7.45] |
| B | Iitem | 119 | 1.64 [1.47, 1.81] | 2.41 [2.20, 2.65] | 4.39 [3.89, 5.18] | 8.21 [7.49, 9.44] |
| B | Isam | 117 | 1.64 [1.40, 1.73] | 2.15 [1.85, 2.58] | 3.32 [3.01, 3.85] | 6.61 [5.59, 8.18] |

B: paired Idish - R, hid_med_mm: -0.21 [-0.40, 0.08] mm (n=119)
B: paired Idish - R, vis_med_mm: 0.05 [-0.04, 0.14] mm (n=119)
B: paired Iitem - R, hid_med_mm: 0.64 [0.17, 1.10] mm (n=119)
B: paired Iitem - R, vis_med_mm: 0.24 [0.12, 0.39] mm (n=119)
B: paired Idish - Iitem, hid_med_mm: -1.04 [-1.30, -0.73] mm (n=119)
B: paired Idish - Iitem, vis_med_mm: -0.25 [-0.44, -0.13] mm (n=119)
B: paired Rref - R, hid_med_mm: -0.04 [-0.10, 0.00] mm (n=119)
B: paired Rref - R, vis_med_mm: -0.01 [-0.03, 0.00] mm (n=119)

| NP | R | 119 | 1.52 [1.23, 1.72] | 1.79 [1.51, 1.99] | 3.69 [3.37, 3.93] | 6.66 [6.00, 7.45] |
| NP | Rref | 119 | 1.52 [1.29, 1.72] | 1.70 [1.46, 1.96] | 3.40 [2.93, 3.91] | 6.83 [5.89, 7.32] |
| NP | Idish | 119 | 1.53 [1.34, 1.70] | 1.73 [1.58, 1.96] | 3.14 [2.84, 3.46] | 6.56 [5.83, 7.32] |
| NP | Iitem | 119 | 1.63 [1.42, 1.81] | 2.09 [1.87, 2.30] | 4.41 [3.89, 5.29] | 8.40 [7.27, 9.39] |
| NP | Isam | 116 | 1.59 [1.40, 1.72] | 1.78 [1.59, 2.00] | 3.26 [2.96, 3.66] | 6.80 [6.12, 7.60] |

NP: paired Idish - R, hid_med_mm: -0.44 [-0.67, -0.02] mm (n=119)
NP: paired Idish - R, vis_med_mm: -0.01 [-0.09, 0.07] mm (n=119)
NP: paired Iitem - R, hid_med_mm: 0.87 [0.41, 1.31] mm (n=119)
NP: paired Iitem - R, vis_med_mm: 0.34 [0.09, 0.46] mm (n=119)
NP: paired Idish - Iitem, hid_med_mm: -1.17 [-1.50, -0.68] mm (n=119)
NP: paired Idish - Iitem, vis_med_mm: -0.23 [-0.45, -0.11] mm (n=119)
NP: paired Rref - R, hid_med_mm: -0.04 [-0.08, 0.00] mm (n=119)
NP: paired Rref - R, vis_med_mm: -0.01 [-0.01, 0.00] mm (n=119)

