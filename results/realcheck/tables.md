### T1. Inventory and trajectory statistics (N = 3 scans with poses; 2 with images)

| scan | frames | rgb / depth files | dist to look-at m (min/med/max) | elevation deg (min/med/max) | azimuth arc deg | largest az gap deg | median step deg | linear speed m/s (med/p100) | duration s |
|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | 292 | 292 / 292 | 0.209 / 0.264 / 0.300 | 51 / 62 / 86 | 376 | 5 | 0.88 | 0.06 / 0.17 | 19 |
| 20261017_213105 | 207 | 207 / 207 | 0.361 / 0.404 / 0.434 | 64 / 77 / 82 | 213 | 147 | 0.43 | 0.05 / 0.39 | 14 |
| 20261002_210342 | 162 | 0 / 0 | 0.361 / 0.436 / 0.558 | 35 / 45 / 74 | 167 | 193 | 1.52 | nan / nan | 11 |

### T2. Weighed items, adopted pipeline, all frames (N = 1 run per scan x item; 4 scan-item pairs; truth volume = mass / handbook density, truth mass weighed)

| scan | item | frames | volume raw mL | err % | volume corrected mL | err % | mass raw g | err % | mass corrected g | err % | truth mL / g |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 292 | 98.8 | +9.2 | 66.9 | -26.1 | 98.8 | +4.0 | 66.9 | -29.6 | 90.5 / 95 |
| 212836 | sweet potato | 292 | 258.0 | +2.4 | 175.0 | -30.6 | 283.8 | +5.1 | 192.5 | -28.7 | 252 / 270 |
| 213105 | kiwi | 207 | 90.0 | -0.5 | 70.2 | -22.4 | 90.0 | -5.2 | 70.2 | -26.1 | 90.5 / 95 |
| 213105 | sweet potato | 207 | 248.7 | -1.3 | 199.5 | -20.8 | 273.6 | +1.3 | 219.5 | -18.7 | 252 / 270 |

Median absolute volume error over these N = 4 scan-item pairs: raw 1.8 %, corrected 24.2 % (mean 3.3 / 25.0 %).

### T3. Frame count: spread over evenly spaced subsets (base; per scan x item, N = 4 grid phases per n, N = 1 for all frames)

| scan | item | n frames | N runs | raw mean mL | raw SD mL | raw CV % | range mL | dev of mean from full-frame run % | corrected mean mL | corrected SD mL |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 12 | 4 | 103.8 | 3.1 | 3.0 | 99.1 - 105.7 | +5.1 | 86.5 | 6.5 |
| 212836 | kiwi | 24 | 4 | 102.7 | 1.9 | 1.9 | 100.5 - 104.8 | +3.9 | 79.8 | 4.5 |
| 212836 | kiwi | 48 | 4 | 100.2 | 1.4 | 1.4 | 98.1 - 101.1 | +1.4 | 74.3 | 5.1 |
| 212836 | kiwi | 96 | 4 | 100.7 | 1.4 | 1.4 | 98.7 - 101.9 | +1.9 | 75.9 | 5.8 |
| 212836 | kiwi | all | 1 | 98.8 | 0.0 | 0.0 | 98.8 - 98.8 | +0.0 | 66.9 | 0.0 |
| 212836 | sweet potato | 12 | 4 | 273.2 | 3.8 | 1.4 | 269.3 - 277.5 | +5.9 | 218.3 | 5.9 |
| 212836 | sweet potato | 24 | 4 | 269.3 | 1.6 | 0.6 | 267.7 - 270.9 | +4.4 | 186.1 | 3.6 |
| 212836 | sweet potato | 48 | 4 | 260.7 | 1.2 | 0.5 | 259.0 - 261.7 | +1.1 | 170.6 | 1.8 |
| 212836 | sweet potato | 96 | 4 | 262.9 | 3.9 | 1.5 | 259.1 - 268.2 | +1.9 | 174.8 | 1.4 |
| 212836 | sweet potato | all | 1 | 258.0 | 0.0 | 0.0 | 258.0 - 258.0 | +0.0 | 175.0 | 0.0 |
| 213105 | kiwi | 12 | 4 | 92.7 | 1.1 | 1.2 | 91.4 - 94.0 | +2.9 | 81.3 | 3.3 |
| 213105 | kiwi | 24 | 4 | 91.5 | 1.4 | 1.6 | 90.6 - 93.7 | +1.7 | 71.9 | 3.0 |
| 213105 | kiwi | 48 | 4 | 90.5 | 1.1 | 1.2 | 88.9 - 91.4 | +0.5 | 67.3 | 1.7 |
| 213105 | kiwi | 96 | 4 | 89.7 | 0.7 | 0.8 | 89.1 - 90.6 | -0.3 | 68.8 | 0.9 |
| 213105 | kiwi | all | 1 | 90.0 | 0.0 | 0.0 | 90.0 - 90.0 | +0.0 | 70.2 | 0.0 |
| 213105 | sweet potato | 12 | 4 | 253.2 | 0.4 | 0.1 | 252.7 - 253.4 | +1.8 | 216.1 | 5.2 |
| 213105 | sweet potato | 24 | 4 | 251.6 | 1.4 | 0.5 | 250.0 - 252.9 | +1.1 | 188.7 | 3.9 |
| 213105 | sweet potato | 48 | 4 | 248.8 | 1.5 | 0.6 | 246.8 - 250.0 | +0.0 | 182.9 | 1.4 |
| 213105 | sweet potato | 96 | 4 | 248.0 | 1.0 | 0.4 | 246.7 - 249.1 | -0.3 | 192.0 | 3.0 |
| 213105 | sweet potato | all | 1 | 248.7 | 0.0 | 0.0 | 248.7 - 248.7 | +0.0 | 199.5 | 0.0 |

Pooled over the 4 scan-item pairs (N = 4 CVs per n; each CV from N = 4 phases):

| n frames | median CV % | max CV % | median abs deviation of the subset mean from the full-frame run % |
|---|---|---|---|
| 12 | 1.3 | 3.0 | 4.0 |
| 24 | 1.1 | 1.9 | 2.8 |
| 48 | 0.9 | 1.4 | 0.8 |
| 96 | 1.1 | 1.5 | 1.1 |

### T4. Repeat scans of the same items (plate scan 212836 vs paper-towel scan 213105; N = 2 scans, label-free precision between scans; scans differ in support, camera height and orbit)

| item | n frames | volume scan 212836 mL | volume scan 213105 mL | difference % of mean | corrected: difference % |
|---|---|---|---|---|---|
| kiwi | 12 | 103.8 | 92.7 | +11.3 | +6.1 |
| kiwi | 24 | 102.7 | 91.5 | +11.5 | +10.4 |
| kiwi | 48 | 100.2 | 90.5 | +10.1 | +9.8 |
| kiwi | 96 | 100.7 | 89.7 | +11.5 | +9.7 |
| kiwi | all | 98.8 | 90.0 | +9.3 | -4.9 |
| sweet potato | 12 | 273.2 | 253.2 | +7.6 | +1.0 |
| sweet potato | 24 | 269.3 | 251.6 | +6.8 | -1.4 |
| sweet potato | 48 | 260.7 | 248.8 | +4.7 | -7.0 |
| sweet potato | 96 | 262.9 | 248.0 | +5.9 | -9.4 |
| sweet potato | all | 258.0 | 248.7 | +3.7 | -13.1 |

### T5. Ablations and arms on the weighed items (N = 2 runs at n = 48 phases 0-1; N = 1 run at all frames; delta vs base at the same frames, same phases)

| tag | scan | item | frames | N | raw mean mL | delta vs base mL | delta vs base % | err vs truth % |
|---|---|---|---|---|---|---|---|---|
| dish_a_p70 | 212836 | kiwi | 48 | 2 | 98.6 | -0.9 | -0.9 | +9.0 |
| dish_a_p70 | 212836 | kiwi | all | 1 | 98.1 | -0.7 | -0.7 | +8.4 |
| dish_a_p70 | 212836 | sweet potato | 48 | 2 | 258.9 | -2.6 | -1.0 | +2.7 |
| dish_a_p70 | 212836 | sweet potato | all | 1 | 256.8 | -1.2 | -0.5 | +1.9 |
| dish_a_p70 | 213105 | kiwi | 48 | 2 | 81.9 | -9.3 | -10.2 | -9.6 |
| dish_a_p70 | 213105 | kiwi | all | 1 | 83.0 | -7.0 | -7.8 | -8.3 |
| dish_a_p70 | 213105 | sweet potato | 48 | 2 | 231.4 | -17.0 | -6.8 | -8.2 |
| dish_a_p70 | 213105 | sweet potato | all | 1 | 233.0 | -15.7 | -6.3 | -7.5 |
| dish_s | 212836 | kiwi | 48 | 2 | 98.6 | -0.9 | -0.9 | +9.0 |
| dish_s | 212836 | kiwi | all | 1 | 98.1 | -0.7 | -0.7 | +8.4 |
| dish_s | 212836 | sweet potato | 48 | 2 | 258.9 | -2.6 | -1.0 | +2.7 |
| dish_s | 212836 | sweet potato | all | 1 | 256.8 | -1.2 | -0.5 | +1.9 |
| dish_s | 213105 | kiwi | 48 | 2 | 90.2 | -1.0 | -1.1 | -0.3 |
| dish_s | 213105 | kiwi | all | 1 | 90.1 | +0.0 | +0.0 | -0.5 |
| dish_s | 213105 | sweet potato | 48 | 2 | 249.1 | +0.8 | +0.3 | -1.1 |
| dish_s | 213105 | sweet potato | all | 1 | 248.5 | -0.3 | -0.1 | -1.4 |
| maskev | 212836 | kiwi | 48 | 2 | 94.6 | -4.8 | -4.9 | +4.6 |
| maskev | 212836 | kiwi | all | 1 | 93.6 | -5.2 | -5.2 | +3.5 |
| maskev | 212836 | sweet potato | 48 | 2 | 255.2 | -6.3 | -2.4 | +1.3 |
| maskev | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| maskev | 213105 | kiwi | 48 | 2 | 87.3 | -3.9 | -4.2 | -3.5 |
| maskev | 213105 | kiwi | all | 1 | 86.9 | -3.1 | -3.5 | -4.0 |
| maskev | 213105 | sweet potato | 48 | 2 | 241.4 | -7.0 | -2.8 | -4.2 |
| maskev | 213105 | sweet potato | all | 1 | 237.2 | -11.6 | -4.6 | -5.9 |
| norefine | 212836 | kiwi | 48 | 2 | 89.2 | -10.3 | -10.4 | -1.5 |
| norefine | 212836 | kiwi | all | 1 | 84.0 | -14.8 | -15.0 | -7.2 |
| norefine | 212836 | sweet potato | 48 | 2 | 231.3 | -30.2 | -11.6 | -8.2 |
| norefine | 212836 | sweet potato | all | 1 | 230.7 | -27.3 | -10.6 | -8.5 |
| norefine | 213105 | kiwi | 48 | 2 | 80.1 | -11.1 | -12.2 | -11.5 |
| norefine | 213105 | kiwi | all | 1 | 78.6 | -11.5 | -12.8 | -13.2 |
| norefine | 213105 | sweet potato | 48 | 2 | 226.9 | -21.5 | -8.7 | -10.0 |
| norefine | 213105 | sweet potato | all | 1 | 224.3 | -24.5 | -9.8 | -11.0 |
| nosl | 212836 | kiwi | 48 | 2 | 99.6 | +0.2 | +0.2 | +10.1 |
| nosl | 212836 | kiwi | all | 1 | 98.8 | +0.0 | +0.0 | +9.2 |
| nosl | 212836 | sweet potato | 48 | 2 | 261.3 | -0.2 | -0.1 | +3.7 |
| nosl | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| nosl | 213105 | kiwi | 48 | 2 | 90.1 | -1.0 | -1.1 | -0.4 |
| nosl | 213105 | kiwi | all | 1 | 90.0 | +0.0 | +0.0 | -0.5 |
| nosl | 213105 | sweet potato | 48 | 2 | 249.1 | +0.7 | +0.3 | -1.1 |
| nosl | 213105 | sweet potato | all | 1 | 248.7 | +0.0 | +0.0 | -1.3 |
| noup | 212836 | kiwi | 48 | 2 | 99.6 | +0.2 | +0.2 | +10.1 |
| noup | 212836 | kiwi | all | 1 | 98.8 | +0.0 | +0.0 | +9.2 |
| noup | 212836 | sweet potato | 48 | 2 | 261.3 | -0.2 | -0.1 | +3.7 |
| noup | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| noup | 213105 | kiwi | 48 | 2 | 90.1 | -1.0 | -1.1 | -0.4 |
| noup | 213105 | kiwi | all | 1 | 90.0 | +0.0 | +0.0 | -0.5 |
| noup | 213105 | sweet potato | 48 | 2 | 249.1 | +0.7 | +0.3 | -1.1 |
| noup | 213105 | sweet potato | all | 1 | 248.7 | +0.0 | +0.0 | -1.3 |

### T6. Up direction and table (N = 2 scans, 292 and 207 frames; per-frame fits on every frame)

| scan | poses | fused table normal vs +Y deg | gate fires (2 deg) | per-frame table normal vs +Y deg: median / p90 | trend deg per 100 frames | table height at item centre across frames: SD / range mm | g1 ring up vs +Y deg | g2 rim up vs +Y deg |
|---|---|---|---|---|---|---|---|---|
| 212836 (N frames 292) | raw | 0.79 | False | 0.81 / 1.09 | -0.23 | 6.92 / 22.5 | 1.57 | 1.19 |
| 212836 (N frames 292) | refined | 0.18 | False | 0.32 / 0.52 | +0.05 | 0.58 / 3.7 | 0.18 | 0.16 |
| 213105 (N frames 207) | raw | 0.35 | False | 0.81 / 1.46 | +0.12 | 0.82 / 3.8 | 0.37 | n/a |
| 213105 (N frames 207) | refined | 0.28 | False | 1.13 / 1.70 | +0.14 | 0.80 / 3.8 | 0.27 | 0.60 |

Support height under each item at its centre, mm above the fused ungated table plane (N = 1 item centre each):

| scan | poses | item | gravity-horizontal plane | gate-selected plane | local ring (const) | ring status | rim-normal tilt shift across the item radius | fit-vs-gravity shift across the radius |
|---|---|---|---|---|---|---|---|---|
| 212836 | raw | kiwi | -1.21 | -0.00 | 9.7 | fallback:ring spread 8.7 mm | 1.03 | 0.42 |
| 212836 | raw | sweet potato | -0.93 | -0.00 | 15.3 | fallback:ring spread 8.2 mm | 1.69 | 0.69 |
| 212836 | refined | kiwi | -0.13 | -0.00 | 8.5 | fallback:views disagree 2.2 mm | 0.13 | 0.10 |
| 212836 | refined | sweet potato | +0.07 | -0.00 | 10.2 | fallback:ring spread 4.7 mm | 0.22 | 0.16 |
| 213105 | raw | sweet potato | +0.01 | -0.00 | 4.7 | ok | n/a | 0.31 |
| 213105 | raw | kiwi | +0.52 | -0.00 | 4.0 | ok | n/a | 0.19 |
| 213105 | refined | sweet potato | +0.08 | -0.00 | 5.3 | ok | 0.43 | 0.25 |
| 213105 | refined | kiwi | +0.48 | -0.00 | 4.4 | ok | 0.26 | 0.15 |

### T7. Pose / depth arms on the real scans (N = 1 frame subset of 48 per scan, phase 0; label-free consistency of 24 of them; volume = run_meal with those poses, raw mL)

| scan | arm | ICP translation correction median mm | ICP rotation median deg | table-normal RMS deg | table-height SD mm | kiwi mL | sweet potato mL | kiwi delta vs R0 % | sweet potato delta vs R0 % |
|---|---|---|---|---|---|---|---|---|---|
| 212836 | E | 3.29 | 0.302 | 0.81 | 7.36 | 89.9 | 223.6 | -8.4 | -14.6 |
| 212836 | R0 | 1.43 | 0.105 | 0.37 | 0.42 | 98.1 | 261.7 | +0.0 | +0.0 |
| 212836 | a_icp | 1.50 | 0.078 | 0.38 | 0.53 | 96.8 | 263.1 | -1.3 | +0.6 |
| 212836 | e_dn | 0.69 | 0.058 | 0.37 | 0.44 | 100.5 | 266.0 | +2.4 | +1.6 |
| 212836 | b_pg | 0.88 | 0.122 | 0.34 | 0.38 | 102.3 | 264.2 | +4.2 | +1.0 |
| 212836 | g1 | 1.48 | 0.116 | 0.40 | 0.57 | 97.3 | 259.6 | -0.8 | -0.8 |
| 213105 | E | 2.58 | 0.155 | 0.82 | 1.07 | 79.9 | 226.9 | -12.6 | -9.2 |
| 213105 | R0 | 0.94 | 0.072 | 0.84 | 0.79 | 91.4 | 249.9 | +0.0 | +0.0 |
| 213105 | a_icp | 1.18 | 0.040 | 0.86 | 0.60 | 90.7 | 251.4 | -0.8 | +0.6 |
| 213105 | e_dn | 0.43 | 0.025 | 0.76 | 0.67 | 92.2 | 250.5 | +0.8 | +0.2 |
| 213105 | b_pg | 0.81 | 0.057 | 0.88 | 0.76 | 93.0 | 253.7 | +1.8 | +1.5 |
| 213105 | g1 | 1.05 | 0.075 | 0.83 | 0.52 | 91.3 | 250.3 | -0.1 | +0.1 |

### T8. COLMAP SfM on real food frames (N = 48 frames per scan, 1 subset per scan; CPU SIFT, exhaustive matching)

| scan / phase | arm | registered | pairs verified / possible | mean reprojection px | variant | centre residual to ARKit mm: median / p90 | rotation diff to ARKit deg: median / p90 | kiwi mL | sweet potato mL | gravity gate fired |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | centres | 3.2 / 7.4 | 3.21 / 3.78 | 107.3 | 292.1 | True |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | ls | 3.2 / 7.3 | 3.21 / 3.78 | 107.7 | 294.0 | True |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | lsl | 16.9 / 19.4 | 0.80 / 1.14 | 95.7 | 257.0 | False |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | rotations | 5.1 / 11.0 | 0.75 / 1.15 | 96.1 | 249.9 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | centres | 2.2 / 5.5 | 2.30 / 2.72 | 100.8 | 262.2 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | ls | 2.2 / 5.5 | 2.30 / 2.72 | 101.0 | 262.3 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | lsl | 11.3 / 12.8 | 1.01 / 1.36 | 99.8 | 267.4 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | rotations | 3.5 / 7.4 | 0.65 / 1.04 | 99.0 | 266.0 | False |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | centres | 3.3 / 7.1 | 3.21 / 3.83 | 109.0 | 291.5 | True |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | ls | 3.4 / 7.2 | 3.21 / 3.83 | 110.2 | 295.0 | True |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | lsl | 16.9 / 19.1 | 0.84 / 1.15 | 97.7 | 261.6 | False |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | rotations | 5.1 / 11.0 | 0.77 / 1.17 | 96.6 | 255.2 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | centres | 2.3 / 5.3 | 2.20 / 2.60 | 99.9 | 266.1 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | ls | 2.3 / 5.2 | 2.20 / 2.60 | 100.1 | 264.1 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | lsl | 9.5 / 11.1 | 1.19 / 1.61 | 100.0 | 266.6 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | rotations | 3.1 / 8.3 | 0.63 / 1.02 | 101.7 | 263.3 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | centres | 1.5 / 2.3 | 0.66 / 0.87 | 86.4 | 242.3 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | ls | 2.3 / 3.6 | 0.66 / 0.87 | 92.2 | 252.8 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | lsl | 3.7 / 5.0 | 0.42 / 1.11 | 91.9 | 252.6 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | rotations | 1.5 / 2.5 | 0.40 / 0.93 | 86.5 | 242.5 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | centres | 0.9 / 2.2 | 0.65 / 1.36 | 86.6 | 241.8 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | ls | 1.6 / 3.7 | 0.65 / 1.36 | 92.5 | 249.0 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | lsl | 13.0 / 14.9 | 1.63 / 1.90 | 92.2 | 246.7 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | rotations | 0.9 / 2.0 | 0.34 / 0.67 | 86.4 | 236.3 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | centres | 1.4 / 2.3 | 0.55 / 0.78 | 86.7 | 237.7 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | ls | 2.5 / 3.3 | 0.55 / 0.78 | 92.0 | 247.0 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | lsl | 3.0 / 3.7 | 0.43 / 0.91 | 92.2 | 250.6 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | rotations | 1.5 / 2.4 | 0.40 / 0.72 | 86.8 | 239.5 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | centres | 1.0 / 1.6 | 0.35 / 0.88 | 87.8 | 240.5 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | ls | 1.5 / 3.1 | 0.35 / 0.88 | 91.6 | 248.2 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | lsl | 6.4 / 8.0 | 0.87 / 1.08 | 91.7 | 246.8 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | rotations | 1.0 / 1.7 | 0.33 / 0.59 | 87.7 | 239.3 | False |

### T9. Name prompts on the real frames (48 evenly spaced frames per scan, N = 2 scans x 2 items; coverage = share of the item's pixels inside the union of the prompt's detections with score >= t, mean over frames)

| scan | t | item | covered by 'kiwi' | covered by 'sweet potato' | covered by 'potato' | covered by 'kiwi fruit' | frames 'kiwi' / 'sweet potato' / 'potato' prompt fired (of 48) | argmax name | optimal assignment |
|---|---|---|---|---|---|---|---|---|---|
| 212836 | 0.3 | kiwi | 0.75 | 0.00 | 0.85 | 0.29 | 36 / 45 / 46 | kiwi | kiwi |
| 212836 | 0.3 | sweet potato | 0.42 | 0.94 | 0.96 | 0.12 | 36 / 45 / 46 | sweet potato | sweet potato |
| 212836 | 0.5 | kiwi | 0.58 | 0.00 | 0.40 | 0.19 | 28 / 34 / 39 | kiwi | kiwi |
| 212836 | 0.5 | sweet potato | 0.02 | 0.71 | 0.81 | 0.02 | 28 / 34 / 39 | sweet potato | sweet potato |
| 213105 | 0.3 | kiwi | 0.83 | 0.00 | 0.96 | 0.37 | 40 / 42 / 47 | kiwi | kiwi |
| 213105 | 0.3 | sweet potato | 0.46 | 0.87 | 0.98 | 0.25 | 40 / 42 / 47 | sweet potato | sweet potato |
| 213105 | 0.5 | kiwi | 0.60 | 0.00 | 0.62 | 0.27 | 29 / 37 / 45 | kiwi | kiwi |
| 213105 | 0.5 | sweet potato | 0.15 | 0.77 | 0.94 | 0.12 | 29 / 37 / 45 | sweet potato | sweet potato |

### T10. VLM naming of the two real foods (Qwen3-VL-8B, temperature 0; items scored = kiwi and sweet potato in each of 2 scans, N = 4 unless stated)

| arm | what | N scored | right (strict exact) | accuracy % |
|---|---|---|---|---|
| N0 | adopted scan-level namer, 2 full frames, list of names (item right if its name is in the list); 2 runs | 4 | 4 | 100 |
| RM | run_meal path: crops of the 3D footprint, 3 frames, majority vote, 6 frame-set repeats x 2 scans = 12 runs | 24 | 24 | 100 |
| crops_dim:O-dim-j | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_dim:O-dim-sc | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_dim:C-dim-a10 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |
| crops_dim:C-dim-a30 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |
| crops_dim:C-dim-b | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_plain:O-plain-j | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_plain:C-plain-a30 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |

