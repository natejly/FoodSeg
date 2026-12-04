# posereal: the dual-estimator job (amendment A2 item 3)

Scope: plates only (21 scenes), DEV, rung B (the simulator's exported poses with the shipped in-run refinement), GT masks, oracle names, learned correction off, `iphone_v2` depth.  Descriptive only: no label, no threshold (sections 4 and 5 and the labels are unchanged).  Per item three volumes of the SAME run configuration: the shipped estimator (`volume=auto`: the gate decides once per scan), the forced-carve volume and the plane-closing volume (`eval.corrfit_dual_run`, unchanged).  T0 is the committed file `results/corrfit_dual/dual_dev_items.csv` (the stock scans are the T0 scans); T2, T6s, T6 are the job's outputs on the original scans.  Statistics: strict per-item APE = 100 |V - V_gt| / V_gt, median over matched items, signed bias = median of 100 (V - V_gt) / V_gt, scene-clustered percentile bootstrap (2000 resamples, seed 0, `eval.lowring_agg` by import), paired differences on the same items.

## Gate G5 (graded like G2: A1.7, A3.1)

The dual job's stock volume against the published total of `results/lowring/dev/items.csv` per PUBLISHED item (A4 item 1): PASS = every published item present, same carve / plane path, every `total_ml` within 1e-6 mL; PASS_ENV_DRIFT = within 0.1 % of the item's volume V_final; STOP otherwise (a published item the job lacks is a STOP for that arm).  A job item the published rows do not list is listed in the note and left out of every table.  The tables use the published items only (the V_gt of the published row).

| arm | status | items | scenes | max abs diff mL | max rel diff | scenes missing | names differing | job V_gt against published, max abs mL (not graded) | note |
|---|---|---|---|---|---|---|---|---|---|
| T0 | **PASS** | 66 | 21 | 4.95e-12 | 3.76e-14 | 0 | 0 | 0.00e+00 | - |
| T2 | **PASS** | 66 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | - |
| T6s | **PASS** | 65 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | job items the published rows do not list, listed and left out of every table (A4 item 1): s902016 #3 (stock -0.118 mL, plane path) |
| T6 | **PASS** | 66 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | - |

G5: **PASS**.

## 1. Median strict APE % / median signed bias % at rung B under the three estimator policies (scene-clustered 95 % intervals)

| arm | items / scenes | shipped gate: carve / plane items (scenes) | shipped gate | always carve | always plane |
|---|---|---|---|---|---|
| T0 | 66 / 21 | 47 / 19 (15 / 6) | 13.6 [9.6, 19.2] / 10.6 [5.4, 17.2] | 18.8 [13.0, 24.7] / 18.7 [12.6, 24.7] | 9.4 [7.1, 14.0] / -4.7 [-7.9, -0.6] |
| T2 | 66 / 21 | 36 / 30 (12 / 9) | 11.3 [6.8, 16.2] / 2.0 [-4.0, 8.6] | 19.0 [11.3, 27.3] / 18.8 [8.7, 27.3] | 11.1 [8.1, 14.2] / -8.1 [-11.8, -4.0] |
| T6s | 65 / 21 | 15 / 50 (6 / 15) | 19.2 [11.7, 31.6] / -11.7 [-30.0, -5.5] | 27.1 [19.4, 40.3] / 4.0 [-34.9, 17.5] | 18.7 [14.4, 31.1] / -18.3 [-30.0, -11.9] |
| T6 | 66 / 21 | 13 / 53 (5 / 16) | 19.7 [11.5, 31.7] / -13.1 [-29.9, -4.7] | 31.7 [19.7, 51.1] / 10.0 [-41.0, 19.5] | 20.2 [12.8, 32.3] / -19.0 [-31.7, -9.6] |

## 2. Paired differences against the shipped gate on the same items (points; negative = better than the shipped gate)

| arm | policy | n | Delta APE [CI] | Delta signed [CI] | median of the paired item differences [CI] | items better / worse |
|---|---|---|---|---|---|---|
| T0 | always carve - shipped | 66 | **5.2 [0.0, 12.1]** | 8.2 [1.3, 16.2] | 0.0 [0.0, 0.0] | 0.08 / 0.21 |
| T0 | always plane - shipped | 66 | **-4.3 [-10.5, -0.0]** | -15.3 [-21.2, -10.4] | 0.0 [-10.2, 0.0] | 0.48 / 0.23 |
| T2 | always carve - shipped | 66 | **7.7 [0.0, 17.6]** | 16.7 [6.3, 26.9] | 0.0 [0.0, 0.3] | 0.12 / 0.33 |
| T2 | always plane - shipped | 66 | **-0.3 [-5.3, 4.6]** | -10.1 [-16.0, -4.3] | 0.0 [0.0, 0.0] | 0.26 / 0.29 |
| T6s | always carve - shipped | 65 | **7.9 [0.1, 18.4]** | 15.7 [-9.1, 28.8] | 2.6 [0.0, 15.6] | 0.22 / 0.55 |
| T6s | always plane - shipped | 65 | **-0.6 [-4.1, 6.6]** | -6.5 [-11.5, 0.0] | 0.0 [0.0, 0.0] | 0.11 / 0.12 |
| T6 | always carve - shipped | 66 | **11.9 [1.2, 25.9]** | 23.1 [-10.4, 31.8] | 7.6 [0.0, 16.3] | 0.20 / 0.61 |
| T6 | always plane - shipped | 66 | **0.4 [-4.4, 6.4]** | -5.9 [-12.3, 0.0] | 0.0 [0.0, 0.0] | 0.09 / 0.11 |

## 3. Contrasts between arms under each policy (paired on the items both arms share; points; Delta APE [CI] / Delta signed [CI])

| contrast | n items | shipped gate | always carve | always plane |
|---|---|---|---|---|
| T2 - T0 | 66/66/66 | **-2.3 [-9.9, 2.5]** / -8.5 [-16.4, -2.2] | **0.2 [-7.4, 8.5]** / 0.0 [-9.7, 8.5] | **1.7 [-2.2, 4.6]** / -3.4 [-6.2, -0.7] |
| T6 - T2 | 66/66/66 | **8.4 [0.7, 19.4]** / -15.1 [-34.7, -3.2] | **12.6 [-0.0, 31.7]** / -8.8 [-59.2, 2.9] | **9.1 [2.3, 20.7]** / -10.9 [-24.4, -2.7] |

The shipped-gate column is the published contrast (T2 - T0 and T6 - T2 of docs/LOW_RING.md, +8.4 [0.7, 19.4] for T6 - T2) for the arms whose coverage is complete, whenever G5 holds.

## Reading (A2 item 6, in words and not as a rule) and limits (A2 item 7)

If T6 - T2 under always carve keeps the shipped +8.4 points, the switch does not carry the loss; if it shrinks toward 0, the gate does.  Forcing carve is not a repair (on T0 plates it is worse than the shipped gate, section 1 above), and a forced carve on a scan the gate refuses is an output no user gets.  Simulated poses and `iphone_v2` depth only; the groups defined by the gate's outcome (path counts) are selected and small.

Rows of the job left out of the tables (not a single scored GT owner / no published counterpart / a volume is NaN): T6s: 0 / 1 / 0.
