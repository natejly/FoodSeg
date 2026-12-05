# posereal: forced-carve twins of the pose conditions (amendment A2 item 4)

C0c, Gc, RFc = C0, G, RF with the estimator fixed to carve (`--kw '{"volume": "carve"}'`, never `volume=plane`), refinement ON, rung B, plates, GT masks, oracle names, learned correction off; the same scans and variants as the untwinned runs.  Descriptive only: no label, no threshold, no flag; the reading rule of section 5 reads the shipped conditions only.  A twin changes only the items whose untwinned path is plane (the gate decides once per scan).  Fixing carve is not a repair (on the T0 plates it is worse than the shipped gate), and a forced carve on a scan the gate refuses is an output no user gets.  Statistics: strict per-item APE, median over matched items, scene-clustered percentile bootstrap (2000 resamples, seed 0), paired on the same items; the groups defined by the gate's outcome are selected and small.

## Gate G4 (graded like G2: A1.7, A3.1)

Per arm and base condition: (a) on the scenes where the untwinned run chose carve the twin's `total_ml` equals it per item (same item set and path; 1e-6 mL, then 0.1 % of the item's volume); (b) every twin item has path carve; (c) sigma is unchanged (`run.carve.sigma_mm` of the twin against the untwinned run; 1e-6 mm, then 0.1 %).

| arm | condition | status | (a) totals: status, items, max abs diff mL | (b) twin items not carve | (c) sigma: status, max abs diff mm | carve / plane scenes (untwinned) | scenes missing |
|---|---|---|---|---|---|---|---|
| T0 | C0 -> C0c | **PASS** | PASS, 47, 0.00e+00 | 0 | PASS, 0.00e+00 | 15 / 6 | 0 |
| T0 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T0 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T2 | C0 -> C0c | **PASS** | PASS, 36, 0.00e+00 | 0 | PASS, 0.00e+00 | 12 / 9 | 0 |
| T2 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T2 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6s | C0 -> C0c | **PASS** | PASS, 15, 0.00e+00 | 0 | PASS, 0.00e+00 | 6 / 15 | 0 |
| T6s | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6s | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6 | C0 -> C0c | **PASS** | PASS, 13, 0.00e+00 | 0 | PASS, 0.00e+00 | 5 / 16 | 0 |
| T6 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |

G4: **PASS**.

## 1. Twin against untwinned: median strict APE % / signed bias % (twin; untwinned on the same items), paired difference twin - untwinned

| arm | condition | items / scenes (matched) | items twin / untwinned | twin: APE [CI] / signed [CI] | untwinned: APE [CI] / signed [CI] | Delta APE [CI] | Delta signed [CI] | items improved / worse | share of items on the plane path (untwinned) |
|---|---|---|---|---|---|---|---|---|---|
| T0 | C0c vs C0 | 66 / 21 | 66 / 66 | 18.8 [13.0, 24.7] / 18.7 [12.6, 24.7] | 13.6 [9.6, 19.2] / 10.6 [5.4, 17.2] | **5.2 [0.0, 12.1]** | 8.2 [1.3, 16.2] | 0.08 / 0.21 | 0.29 (19 items, 6 scenes) |
| T0 | Gc vs G | 66 / 21 | 66 / 66 | 10.3 [8.8, 16.2] / 9.3 [3.6, 13.8] | 10.3 [8.8, 16.2] / 9.3 [3.6, 13.8] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T0 | RFc vs RF | 66 / 21 | 66 / 66 | 12.5 [9.6, 20.5] / 11.4 [6.9, 20.5] | 12.5 [9.6, 20.5] / 11.4 [6.9, 20.5] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T2 | C0c vs C0 | 66 / 21 | 66 / 66 | 19.0 [11.3, 27.3] / 18.8 [8.7, 27.3] | 11.3 [6.8, 16.2] / 2.0 [-4.0, 8.6] | **7.7 [0.0, 17.6]** | 16.7 [6.3, 26.9] | 0.12 / 0.33 | 0.45 (30 items, 9 scenes) |
| T2 | Gc vs G | 66 / 21 | 66 / 66 | 7.7 [5.9, 10.1] / 3.5 [-1.2, 7.6] | 7.7 [5.9, 10.1] / 3.5 [-1.2, 7.6] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T2 | RFc vs RF | 66 / 21 | 66 / 66 | 8.7 [5.6, 11.1] / 5.5 [1.8, 10.0] | 8.7 [5.6, 11.1] / 5.5 [1.8, 10.0] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6s | C0c vs C0 | 62 / 21 | 62 / 65 | 25.9 [19.3, 39.7] / 11.3 [-26.4, 17.5] | 18.3 [11.7, 30.3] / -11.3 [-25.6, -5.4] | **7.6 [0.1, 18.3]** | 22.6 [-4.9, 28.7] | 0.23 / 0.53 | 0.76 (47 items, 15 scenes) |
| T6s | Gc vs G | 66 / 21 | 66 / 66 | 7.2 [5.0, 10.2] / 1.0 [-2.8, 4.9] | 7.2 [5.0, 10.2] / 1.0 [-2.8, 4.9] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6s | RFc vs RF | 66 / 21 | 66 / 66 | 7.2 [4.8, 8.7] / 2.3 [-0.7, 5.9] | 7.2 [4.8, 8.7] / 2.3 [-0.7, 5.9] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6 | C0c vs C0 | 62 / 21 | 62 / 66 | 29.0 [19.5, 46.7] / 10.5 [-24.8, 19.8] | 19.0 [11.0, 28.0] / -11.9 [-26.3, -1.9] | **10.0 [1.1, 23.2]** | 22.3 [1.4, 31.8] | 0.21 / 0.58 | 0.79 (49 items, 16 scenes) |
| T6 | Gc vs G | 66 / 21 | 66 / 66 | 7.3 [5.4, 9.8] / 1.5 [-3.0, 5.2] | 7.3 [5.4, 9.8] / 1.5 [-3.0, 5.2] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6 | RFc vs RF | 66 / 21 | 66 / 66 | 7.5 [4.8, 9.8] / 2.8 [-0.4, 8.7] | 7.5 [4.8, 9.8] / 2.8 [-0.4, 8.7] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |

Items only one of the two runs has (counted, never paired, not in the tables): T6s C0c vs C0: only in the twin none, only in the untwinned run [['s901004', 1], ['s902016', 2], ['s902016', 4]]; T6 C0c vs C0: only in the twin none, only in the untwinned run [['s902016', 1], ['s902016', 2], ['s902016', 3], ['s902016', 4]].

## 2. On the items whose untwinned path is plane (the only items a twin changes): per-item change of volume and of APE (median [scene-clustered CI]; twin - untwinned)

| arm | condition | items / scenes | change of volume mL | change of volume % of V_gt | change of APE (points) | items with a higher APE |
|---|---|---|---|---|---|---|
| T0 | C0c vs C0 | 19 / 6 | 11.06 [9.68, 12.27] | 28.4 [24.5, 32.1] | 14.6 [5.4, 22.5] | 0.74 |
| T2 | C0c vs C0 | 30 / 9 | 12.78 [10.47, 15.34] | 35.2 [25.5, 37.9] | 20.6 [0.3, 29.1] | 0.73 |
| T6s | C0c vs C0 | 47 / 15 | 7.51 [0.75, 13.36] | 19.1 [2.4, 31.2] | 10.3 [2.9, 21.6] | 0.70 |
| T6 | C0c vs C0 | 49 / 16 | 10.54 [-0.62, 14.31] | 21.4 [-1.9, 33.2] | 12.6 [6.6, 25.6] | 0.73 |

## 3. Contrasts between arms within each condition, untwinned next to forced carve (paired on the items both arms share; a twin on the items of its untwinned run; Delta median APE [CI], points)

| condition | T2 - T0 | T6 - T2 | T6s - T6 |
|---|---|---|---|
| C0 | **-2.3 [-9.9, 2.5]** (n 66) | **8.4 [0.7, 19.4]** (n 66) | **-0.3 [-6.3, 7.0]** (n 65) |
| G | **-2.6 [-6.2, -0.6]** (n 66) | **-0.3 [-2.2, 1.2]** (n 66) | **-0.1 [-1.8, 1.4]** (n 66) |
| RF | **-3.8 [-9.9, -0.7]** (n 66) | **-1.1 [-3.1, 1.4]** (n 66) | **-0.3 [-2.0, 1.3]** (n 66) |
| C0c | **0.2 [-7.4, 8.5]** (n 66) | **10.6 [-0.8, 27.7]** (n 62) | **-3.2 [-15.0, 8.2]** (n 61) |
| Gc | **-2.6 [-6.2, -0.6]** (n 66) | **-0.3 [-2.2, 1.2]** (n 66) | **-0.1 [-1.8, 1.4]** (n 66) |
| RFc | **-3.8 [-9.9, -0.7]** (n 66) | **-1.1 [-3.1, 1.4]** (n 66) | **-0.3 [-2.0, 1.3]** (n 66) |

Reading, in words and not as a rule (A2 item 6): if the T6 - T2 contrast of C0c keeps the sign and size of the shipped +8.4, the switch is not what carries the loss; if it shrinks toward 0, the gate is.  With ground-truth poses no scan flipped at rung P, so G and RF should differ little from Gc and RFc and the twins matter mostly at C0 (expected, not a result).
