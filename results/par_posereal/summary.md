# posereal (track PAR): reading of the runs

Statistics of `eval.lowring_agg` (strict per-item APE, scene-clustered bootstrap, 2000 resamples, seed 0, scenes resampled jointly); Delta = a(c) - a(C0) on the matched items, negative = c lowers the error, D = -Delta.  Pre-declaration docs/POSE_REALISTIC.md, amendment A1.

## Plumbing gates (graded, A1.7)

| gate | status | per arm: status (max |diff| mL, items, scenes) |
|---|---|---|
| G2 | **PASS** | T0: PASS (0.000000, 66, 21); T2: PASS (0.000000, 66, 21); T6s: PASS (0.000000, 65, 21); T6: PASS (0.000000, 66, 21) |
| G3 | **PASS** | T0: PASS (0.000000, 66, 21); T2: PASS (0.000000, 66, 21); T6s: PASS (0.000000, 66, 21); T6: PASS (0.000000, 66, 21) |

ENV-DRIFT flag: off.  Gate STOP: no.

Information, not a gate: the published rung P re-run on the original scans: T0: PASS (max |diff| 0.000000 mL, 13 items); T6: PASS (max |diff| 0.000000 mL, 13 items)

## The four primary readings (Look 1: tier 1 conditions C0, G, RF only)

| arm | claim | label | remarks | flags | a(C0) | D_G = Gap_A [CI] | resolvable | D_RF [CI] | D_R2 [CI] (T0: = R1) | FLOOR D_G / a(C0) [CI] |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | A | **LITTLE** | arm NOT RESOLVABLE (Gap_A < 5.0 points or hi_G >= 0): the pose effect is not separable from sensing noise at this N | ABSORBED | 13.6 [9.6, 19.2] | 3.3 [-0.1, 8.8] | no | 1.1 [-3.3, 6.5] | n/a | 25 [-1, 47] % |
| T2 | A | **INCONCLUSIVE** | arm NOT RESOLVABLE (Gap_A < 5.0 points or hi_G >= 0): the pose effect is not separable from sensing noise at this N | ABSORBED | 11.3 [6.8, 16.2] | 3.7 [-1.2, 7.9] | no | 2.7 [-1.8, 7.9] | n/a | 32 [-18, 51] % |
| T6s | B | **MOST** | - | REFUSAL-DOMINATED (C0 43%) | 19.2 [11.7, 31.6] | 12.1 [4.4, 25.3] | yes | 12.3 [3.9, 25.3] | n/a | 63 [38, 81] % |
| T6 | B | **MOST** | - | REFUSAL-DOMINATED (C0 52%) | 19.7 [11.5, 31.7] | 12.4 [3.7, 24.4] | yes | 12.2 [2.6, 24.6] | n/a | 63 [33, 77] % |

Flags: ABSORBED: the shipped pipeline is insensitive to this pose model after its refinement (the poses the fusion used differ by less than 20 % between RF and C0, in translation and rotation); the label answers that, and not 'real poses would give the same volume'; REFUSAL-DOMINATED: the refinement did not accept in at least 25 % of the scenes of C0 or RF: those scenes used the injected poses as given.

## T6 against T2: the rung-B loss under each pose model (paired, scene-clustered; L = a(T6, c) - a(T2, c))

| condition | n | a(T6) | a(T2) | L [CI] | status vs L_C0 |
|---|---|---|---|---|---|
| C0 | 66 | 19.7 [11.5, 31.7] | 11.3 [6.8, 16.2] | **8.4 [0.7, 19.4]** | reference |
| G | 66 | 7.3 [5.4, 9.8] | 7.7 [5.9, 10.1] | **-0.3 [-2.2, 1.2]** | GONE |
| RF | 66 | 7.5 [4.8, 9.8] | 8.7 [5.6, 11.1] | **-1.1 [-3.1, 1.4]** | GONE |

## T0: all conditions against C0 (matched items; Delta negative = lowers the error)

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 13.6 [9.6, 19.2] (13.6 [9.6, 19.2]) | 10.6 [5.4, 17.2] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 19.7 | no | 0.00 | 5% | 1.65 / 43% | 8.3 / 2.17 / 12.8 / 3.22 | 1.2 / 0.37 / 13.9 / 2.51 |
| G | 66 / 21 | 10.3 [8.8, 16.2] (13.6 [9.6, 19.2]) | 9.3 [3.6, 13.8] | -3.3 [-8.8, 0.1] | 3.3 | -2.5 [-4.3, -0.5] | 0.67 / 0.33 | 15.4 | no | 0.29 | 100% | 0.04 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 12.5 [9.6, 20.5] (13.6 [9.6, 19.2]) | 11.4 [6.9, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.1 [-0.2, 0.5] | 0.42 / 0.58 | 17.8 | no | 0.29 | 0% | 0.87 / 5% | 5.7 / 1.66 / 9.3 / 1.18 | 1.2 / 0.36 / 8.7 / 1.01 |
| C0off | 66 / 21 | 17.1 [13.6, 23.2] (13.6 [9.6, 19.2]) | 5.0 [-9.2, 11.9] | 3.5 [-2.5, 9.3] | -3.5 | 0.0 [-1.9, 5.5] | 0.44 / 0.48 | 22.6 | no | 0.12 | - | 1.54 / 38% | 8.3 / 2.17 / 12.8 / 3.22 | 8.3 / 2.17 / 12.8 / 3.22 |
| RFoff | 66 / 21 | 13.9 [11.6, 18.0] (13.6 [9.6, 19.2]) | -0.6 [-12.2, 5.2] | 0.2 [-6.1, 4.6] | -0.2 | -2.7 [-4.8, 3.4] | 0.56 / 0.44 | 17.2 | no | 0.35 | - | 1.16 / 19% | 5.7 / 1.66 / 9.3 / 1.18 | 5.7 / 1.66 / 9.3 / 1.18 |
| RT (= RF) | 66 / 21 | 12.5 [9.6, 20.5] (13.6 [9.6, 19.2]) | 11.4 [6.9, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.1 [-0.2, 0.5] | 0.42 / 0.58 | 17.8 | no | 0.29 | 0% | 0.87 / 5% | 5.7 / 1.66 / 9.3 / 1.18 | 1.2 / 0.36 / 8.7 / 1.01 |

### T0: Ladder (C0, R1, R2, RF, RT)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 13.6 [9.6, 19.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| RF | 12.5 [9.6, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.42 |
| RT | 12.5 [9.6, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.42 |

### T0: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 10.3 [8.8, 16.2] | -3.3 [-8.8, 0.1] | 3.3 | 0.67 |
| C0 | 13.6 [9.6, 19.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

### T0: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 17.1 [13.6, 23.2] | 13.6 [9.6, 19.2] | 3.5 [-2.5, 9.3] |
| RFoff vs RF | 66 | 13.9 [11.6, 18.0] | 12.5 [9.6, 20.5] | 1.4 [-5.4, 5.1] |

Poses the fusion used, medians over scenes, rigid t mm / r deg: RF 1.23 / 0.359, C0 1.23 / 0.368 (ABSORBED when both differ by < 20 %).

### T0: per scene (median item APE on the items matched in C0, G, RF; refinement mode per scene: A accepted, R refused, N none, - not recorded)

| scene | items | C0 | G | RF | RF - C0 | R2 - C0 | G - C0 | refinement C0 / G / RF |
|---|---|---|---|---|---|---|---|---|
| s901000 | 2 | 16.1 | 17.9 | 17.7 | 1.6 | n/a | 1.8 | A / R / A |
| s901002 | 2 | 12.3 | 11.1 | 12.5 | 0.2 | n/a | -1.2 | A / R / A |
| s901004 | 3 | 20.4 | 7.1 | 5.0 | -15.4 | n/a | -13.3 | A / R / A |
| s901006 | 2 | 9.0 | 5.6 | 10.2 | 1.1 | n/a | -3.5 | A / R / A |
| s901008 | 2 | 7.0 | 8.4 | 12.2 | 5.2 | n/a | 1.4 | A / R / A |
| s901010 | 4 | 24.4 | 19.2 | 25.0 | 0.7 | n/a | -5.2 | A / R / A |
| s902000 | 5 | 7.1 | 3.9 | 9.5 | 2.4 | n/a | -3.3 | A / R / A |
| s902004 | 3 | 48.8 | 41.1 | 48.7 | -0.1 | n/a | -7.7 | A / R / A |
| s902008 | 5 | 17.2 | 16.6 | 15.0 | -2.2 | n/a | -0.6 | R / R / A |
| s902012 | 3 | 12.0 | 10.3 | 10.4 | -1.6 | n/a | -1.7 | A / R / A |
| s902016 | 5 | 44.6 | 44.1 | 44.3 | -0.3 | n/a | -0.5 | A / R / A |
| s902020 | 4 | 15.7 | 10.8 | 16.3 | 0.6 | n/a | -4.9 | A / R / A |
| s902024 | 3 | 11.1 | 13.7 | 14.0 | 2.9 | n/a | 2.6 | A / R / A |
| s902028 | 3 | 6.1 | 6.3 | 6.1 | 0.1 | n/a | 0.2 | A / R / A |
| s902032 | 3 | 11.9 | 17.0 | 10.6 | -1.4 | n/a | 5.1 | A / R / A |
| s902036 | 3 | 2.5 | 7.4 | 9.5 | 7.0 | n/a | 4.9 | A / R / A |
| s902040 | 3 | 18.8 | 9.9 | 25.8 | 7.0 | n/a | -8.9 | A / R / A |
| s902044 | 3 | 14.0 | 28.6 | 35.8 | 21.8 | n/a | 14.6 | A / R / A |
| s902048 | 3 | 24.0 | 23.3 | 24.7 | 0.6 | n/a | -0.8 | A / R / A |
| s902052 | 2 | 26.2 | 3.9 | 2.8 | -23.4 | n/a | -22.2 | A / R / A |
| s902056 | 3 | 8.6 | 8.9 | 8.8 | 0.2 | n/a | 0.2 | A / R / A |

### T0: per-scene paired difference of the median item APE, condition - C0 (points; items matched with C0 in the scene)

| scene | RF | G | C0off | RFoff |
|---|---|---|---|---|
| s901000 | 1.6 | 1.8 | -0.6 | -2.7 |
| s901002 | 0.2 | -1.2 | 8.9 | 3.5 |
| s901004 | -15.4 | -13.3 | 30.9 | 14.8 |
| s901006 | 1.1 | -3.5 | -5.3 | -6.5 |
| s901008 | 5.2 | 1.4 | 8.5 | 1.5 |
| s901010 | 0.7 | -5.2 | 6.8 | -4.8 |
| s902000 | 2.4 | -3.3 | 10.0 | -4.7 |
| s902004 | -0.1 | -7.7 | -16.6 | -18.3 |
| s902008 | -2.2 | -0.6 | 0.0 | -0.5 |
| s902012 | -1.6 | -1.7 | -1.9 | -4.6 |
| s902016 | -0.3 | -0.5 | -17.9 | -16.7 |
| s902020 | 0.6 | -4.9 | -7.2 | -5.7 |
| s902024 | 2.9 | 2.6 | 28.7 | 34.6 |
| s902028 | 0.1 | 0.2 | 22.3 | 21.3 |
| s902032 | -1.4 | 5.1 | -0.5 | -0.4 |
| s902036 | 7.0 | 4.9 | 12.3 | 3.4 |
| s902040 | 7.0 | -8.9 | -7.9 | -0.9 |
| s902044 | 21.8 | 14.6 | -4.6 | -5.5 |
| s902048 | 0.6 | -0.8 | -1.2 | -4.9 |
| s902052 | -23.4 | -22.2 | -17.6 | -21.8 |
| s902056 | 0.2 | 0.2 | 7.6 | 6.2 |

## T2: all conditions against C0 (matched items; Delta negative = lowers the error)

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 11.3 [6.8, 16.2] (11.3 [6.8, 16.2]) | 2.0 [-4.0, 8.6] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 14.5 | no | 0.00 | 5% | 2.02 / 52% | 10.5 / 2.52 / 16.6 / 3.89 | 1.5 / 0.36 / 15.7 / 2.58 |
| G | 66 / 21 | 7.7 [5.9, 10.1] (11.3 [6.8, 16.2]) | 3.5 [-1.2, 7.6] | -3.7 [-7.9, 1.2] | 3.7 | -1.2 [-4.3, 0.3] | 0.59 / 0.41 | 11.6 | no | 0.45 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 8.7 [5.6, 11.1] (11.3 [6.8, 16.2]) | 5.5 [1.8, 10.0] | -2.7 [-7.9, 1.8] | 2.7 | 0.0 [-1.5, 0.7] | 0.48 / 0.52 | 12.7 | no | 0.45 | 0% | 0.46 / 0% | 6.6 / 1.21 / 9.7 / 0.99 | 1.5 / 0.37 / 10.1 / 0.70 |
| C0off | 66 / 21 | 17.4 [13.0, 22.7] (11.3 [6.8, 16.2]) | -5.6 [-13.9, 7.4] | 6.0 [0.4, 12.6] | -6.0 | 4.3 [0.7, 8.2] | 0.30 / 0.67 | 22.1 | no | 0.20 | - | 1.64 / 43% | 10.5 / 2.52 / 16.6 / 3.89 | 10.5 / 2.52 / 16.6 / 3.89 |
| RFoff | 66 / 21 | 11.7 [9.5, 15.6] (11.3 [6.8, 16.2]) | -0.6 [-7.3, 6.0] | 0.4 [-3.9, 6.3] | -0.4 | -0.7 [-2.8, 1.9] | 0.58 / 0.42 | 14.2 | no | 0.45 | - | 0.73 / 5% | 6.6 / 1.21 / 9.7 / 0.99 | 6.6 / 1.21 / 9.7 / 0.99 |

### T2: Ladder (C0, R1, R2, RF, RT)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 11.3 [6.8, 16.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| RF | 8.7 [5.6, 11.1] | -2.7 [-7.9, 1.8] | 2.7 | 0.48 |

### T2: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.7 [5.9, 10.1] | -3.7 [-7.9, 1.2] | 3.7 | 0.59 |
| C0 | 11.3 [6.8, 16.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

### T2: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 17.4 [13.0, 22.7] | 11.3 [6.8, 16.2] | 6.0 [0.4, 12.6] |
| RFoff vs RF | 66 | 11.7 [9.5, 15.6] | 8.7 [5.6, 11.1] | 3.0 [-0.3, 8.7] |

Poses the fusion used, medians over scenes, rigid t mm / r deg: RF 1.48 / 0.369, C0 1.46 / 0.358 (ABSORBED when both differ by < 20 %).

### T2: per scene (median item APE on the items matched in C0, G, RF; refinement mode per scene: A accepted, R refused, N none, - not recorded)

| scene | items | C0 | G | RF | RF - C0 | R2 - C0 | G - C0 | refinement C0 / G / RF |
|---|---|---|---|---|---|---|---|---|
| s901000 | 2 | 15.2 | 14.9 | 15.4 | 0.2 | n/a | -0.3 | A / R / A |
| s901002 | 2 | 8.1 | 8.3 | 8.7 | 0.6 | n/a | 0.2 | A / R / A |
| s901004 | 3 | 24.3 | 9.9 | 3.4 | -20.9 | n/a | -14.4 | A / R / A |
| s901006 | 2 | 3.0 | 3.1 | 3.2 | 0.2 | n/a | 0.1 | A / R / A |
| s901008 | 2 | 6.5 | 8.1 | 7.8 | 1.3 | n/a | 1.5 | A / R / A |
| s901010 | 4 | 21.7 | 11.7 | 21.6 | -0.1 | n/a | -10.0 | A / R / A |
| s902000 | 5 | 13.0 | 6.7 | 9.9 | -3.2 | n/a | -6.3 | A / R / A |
| s902004 | 3 | 24.3 | 25.7 | 24.3 | 0.0 | n/a | 1.4 | A / R / A |
| s902008 | 5 | 12.7 | 10.5 | 8.5 | -4.2 | n/a | -2.3 | A / R / A |
| s902012 | 3 | 4.1 | 8.9 | 2.9 | -1.2 | n/a | 4.8 | A / R / A |
| s902016 | 5 | 30.7 | 29.8 | 30.7 | -0.0 | n/a | -0.9 | A / R / A |
| s902020 | 4 | 19.3 | 8.8 | 12.1 | -7.2 | n/a | -10.4 | A / R / A |
| s902024 | 3 | 9.7 | 9.6 | 17.1 | 7.4 | n/a | -0.1 | A / R / A |
| s902028 | 3 | 4.3 | 3.5 | 5.5 | 1.2 | n/a | -0.8 | A / R / A |
| s902032 | 3 | 12.3 | 12.8 | 11.1 | -1.1 | n/a | 0.6 | A / R / A |
| s902036 | 3 | 6.1 | 0.9 | 2.1 | -4.0 | n/a | -5.2 | A / R / A |
| s902040 | 3 | 1.3 | 5.2 | 10.0 | 8.7 | n/a | 3.9 | A / R / A |
| s902044 | 3 | 14.5 | 34.4 | 31.8 | 17.3 | n/a | 19.9 | A / R / A |
| s902048 | 3 | 3.7 | 7.4 | 9.8 | 6.1 | n/a | 3.7 | A / R / A |
| s902052 | 2 | 6.2 | 7.6 | 1.8 | -4.5 | n/a | 1.4 | R / R / A |
| s902056 | 3 | 27.3 | 5.7 | 4.1 | -23.2 | n/a | -21.6 | A / R / A |

### T2: per-scene paired difference of the median item APE, condition - C0 (points; items matched with C0 in the scene)

| scene | RF | G | C0off | RFoff |
|---|---|---|---|---|
| s901000 | 0.2 | -0.3 | -2.8 | -0.3 |
| s901002 | 0.6 | 0.2 | 4.1 | 10.1 |
| s901004 | -20.9 | -14.4 | 24.6 | 8.6 |
| s901006 | 0.2 | 0.1 | 6.1 | 5.5 |
| s901008 | 1.3 | 1.5 | 5.6 | 1.2 |
| s901010 | -0.1 | -10.0 | -8.8 | -2.0 |
| s902000 | -3.2 | -6.3 | 8.3 | -6.7 |
| s902004 | 0.0 | 1.4 | 1.5 | -1.9 |
| s902008 | -4.2 | -2.3 | 4.1 | 1.8 |
| s902012 | -1.2 | 4.8 | 34.2 | -2.4 |
| s902016 | -0.0 | -0.9 | -5.9 | -18.8 |
| s902020 | -7.2 | -10.4 | -10.9 | -8.3 |
| s902024 | 7.4 | -0.1 | 25.1 | 3.6 |
| s902028 | 1.2 | -0.8 | 25.3 | 21.9 |
| s902032 | -1.1 | 0.6 | -3.8 | -2.8 |
| s902036 | -4.0 | -5.2 | 11.2 | 9.8 |
| s902040 | 8.7 | 3.9 | 17.2 | 0.3 |
| s902044 | 17.3 | 19.9 | -6.9 | -2.7 |
| s902048 | 6.1 | 3.7 | 21.3 | 22.4 |
| s902052 | -4.5 | 1.4 | 0.0 | -4.6 |
| s902056 | -23.2 | -21.6 | -2.9 | -7.4 |

## T6s: all conditions against C0 (matched items; Delta negative = lowers the error)

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 65 / 21 | 19.2 [11.7, 31.6] (19.2 [11.7, 31.6]) | -11.7 [-30.0, -5.5] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 26.5 | no | 0.00 | 43% | 3.35 / 86% | 14.6 / 2.95 / 24.2 / 5.25 | 3.0 / 0.70 / 25.7 / 4.68 |
| G | 65 / 21 | 7.2 [4.9, 9.4] (19.2 [11.7, 31.6]) | 0.5 [-2.8, 4.3] | -12.1 [-25.3, -4.4] | 12.1 | -10.8 [-23.9, -6.3] | 0.78 / 0.22 | 9.5 | yes | 0.77 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 65 / 21 | 7.0 [4.7, 8.7] (19.2 [11.7, 31.6]) | 2.2 [-0.8, 5.5] | -12.3 [-25.3, -3.9] | 12.3 | -10.3 [-22.0, -4.5] | 0.75 / 0.25 | 10.1 | yes | 0.77 | 0% | 0.64 / 0% | 6.6 / 1.22 / 10.9 / 1.32 | 2.0 / 0.39 / 8.6 / 1.02 |
| C0off | 65 / 21 | 32.1 [21.6, 38.8] (19.2 [11.7, 31.6]) | -31.6 [-38.5, -12.9] | 12.8 [1.7, 20.7] | -12.8 | 0.0 [0.0, 2.7] | 0.14 / 0.38 | 34.3 | no | 0.25 | - | 3.55 / 71% | 14.6 / 2.95 / 24.2 / 5.25 | 14.6 / 2.95 / 24.2 / 5.25 |
| RFoff | 65 / 21 | 14.9 [12.3, 19.7] (19.2 [11.7, 31.6]) | -7.4 [-17.4, 1.2] | -4.3 [-16.4, 3.7] | 4.3 | -6.5 [-16.6, 0.6] | 0.62 / 0.38 | 17.4 | no | 0.63 | - | 0.60 / 10% | 6.6 / 1.22 / 10.9 / 1.32 | 6.6 / 1.22 / 10.9 / 1.32 |

### T6s: Ladder (C0, R1, R2, RF, RT)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 19.2 [11.7, 31.6] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| RF | 7.0 [4.7, 8.7] | -12.3 [-25.3, -3.9] | 12.3 | 0.75 |

### T6s: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.2 [4.9, 9.4] | -12.1 [-25.3, -4.4] | 12.1 | 0.78 |
| C0 | 19.2 [11.7, 31.6] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

### T6s: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 65 | 32.1 [21.6, 38.8] | 19.2 [11.7, 31.6] | 12.8 [1.7, 20.7] |
| RFoff vs RF | 66 | 14.9 [12.3, 19.6] | 7.2 [4.8, 8.7] | 7.7 [4.0, 13.8] |

Poses the fusion used, medians over scenes, rigid t mm / r deg: RF 2.01 / 0.388, C0 2.99 / 0.695 (ABSORBED when both differ by < 20 %).

### T6s: per scene (median item APE on the items matched in C0, G, RF; refinement mode per scene: A accepted, R refused, N none, - not recorded)

| scene | items | C0 | G | RF | RF - C0 | R2 - C0 | G - C0 | refinement C0 / G / RF |
|---|---|---|---|---|---|---|---|---|
| s901000 | 2 | 14.4 | 10.8 | 14.6 | 0.2 | n/a | -3.6 | A / R / A |
| s901002 | 2 | 24.9 | 5.4 | 6.0 | -19.0 | n/a | -19.6 | A / R / A |
| s901004 | 3 | 38.5 | 13.1 | 3.3 | -35.3 | n/a | -25.4 | R / R / A |
| s901006 | 2 | 16.3 | 2.7 | 1.9 | -14.4 | n/a | -13.6 | A / R / A |
| s901008 | 2 | 49.5 | 8.1 | 7.7 | -41.8 | n/a | -41.4 | R / R / A |
| s901010 | 4 | 4.4 | 7.7 | 13.8 | 9.4 | n/a | 3.3 | A / R / A |
| s902000 | 5 | 17.1 | 9.1 | 8.0 | -9.1 | n/a | -8.0 | R / R / A |
| s902004 | 3 | 19.2 | 11.8 | 11.2 | -8.0 | n/a | -7.5 | R / R / A |
| s902008 | 5 | 34.9 | 6.0 | 6.9 | -28.0 | n/a | -29.0 | R / R / A |
| s902012 | 3 | 8.6 | 14.6 | 9.2 | 0.6 | n/a | 6.0 | A / R / A |
| s902016 | 4 | 70.3 | 17.3 | 21.4 | -48.8 | n/a | -52.9 | R / R / A |
| s902020 | 4 | 9.1 | 7.1 | 8.8 | -0.2 | n/a | -2.0 | A / R / A |
| s902024 | 3 | 17.5 | 12.6 | 16.8 | -0.7 | n/a | -4.9 | A / R / A |
| s902028 | 3 | 11.6 | 3.0 | 4.4 | -7.2 | n/a | -8.6 | A / R / A |
| s902032 | 3 | 11.5 | 7.3 | 8.6 | -2.8 | n/a | -4.1 | A / R / A |
| s902036 | 3 | 38.3 | 0.8 | 0.4 | -38.0 | n/a | -37.6 | R / R / A |
| s902040 | 3 | 8.6 | 1.9 | 4.1 | -4.5 | n/a | -6.7 | A / R / A |
| s902044 | 3 | 29.5 | 33.3 | 33.0 | 3.6 | n/a | 3.8 | R / R / A |
| s902048 | 3 | 12.4 | 5.1 | 2.2 | -10.2 | n/a | -7.2 | A / R / A |
| s902052 | 2 | 13.1 | 7.8 | 6.9 | -6.1 | n/a | -5.2 | A / R / A |
| s902056 | 3 | 41.9 | 4.9 | 5.4 | -36.5 | n/a | -37.0 | R / R / A |

### T6s: per-scene paired difference of the median item APE, condition - C0 (points; items matched with C0 in the scene)

| scene | RF | G | C0off | RFoff |
|---|---|---|---|---|
| s901000 | 0.2 | -3.6 | -0.6 | -4.8 |
| s901002 | -19.0 | -19.6 | -14.1 | -12.1 |
| s901004 | -35.3 | -25.4 | 0.0 | -15.1 |
| s901006 | -14.4 | -13.6 | 7.0 | -2.3 |
| s901008 | -41.8 | -41.4 | 0.0 | -38.0 |
| s901010 | 9.4 | 3.3 | 41.3 | 11.7 |
| s902000 | -9.1 | -8.0 | 0.0 | 2.3 |
| s902004 | -8.0 | -7.5 | 0.0 | 7.9 |
| s902008 | -28.0 | -29.0 | 0.0 | -25.0 |
| s902012 | 0.6 | 6.0 | 2.5 | 12.8 |
| s902016 | -48.8 | -52.9 | 0.0 | -33.4 |
| s902020 | -0.2 | -2.0 | 23.6 | 1.6 |
| s902024 | -0.7 | -4.9 | 32.7 | -9.6 |
| s902028 | -7.2 | -8.6 | 9.6 | -0.6 |
| s902032 | -2.8 | -4.1 | 9.0 | 1.8 |
| s902036 | -38.0 | -37.6 | 0.0 | -23.4 |
| s902040 | -4.5 | -6.7 | 23.4 | 6.4 |
| s902044 | 3.6 | 3.8 | 0.0 | -5.5 |
| s902048 | -10.2 | -7.2 | 5.7 | 1.1 |
| s902052 | -6.1 | -5.2 | 8.9 | -10.3 |
| s902056 | -36.5 | -37.0 | 0.0 | -17.8 |

## T6: all conditions against C0 (matched items; Delta negative = lowers the error)

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 19.7 [11.5, 31.7] (19.7 [11.5, 31.7]) | -13.1 [-29.9, -4.7] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 28.7 | no | 0.00 | 52% | 3.36 / 81% | 15.0 / 2.91 / 24.5 / 5.28 | 10.2 / 2.45 / 23.9 / 4.81 |
| G | 66 / 21 | 7.3 [5.4, 9.8] (19.7 [11.5, 31.7]) | 1.5 [-3.0, 5.2] | -12.4 [-24.4, -3.7] | 12.4 | -10.8 [-24.5, -3.8] | 0.73 / 0.27 | 10.4 | yes | 0.80 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 7.5 [4.8, 9.8] (19.7 [11.5, 31.7]) | 2.8 [-0.4, 8.7] | -12.2 [-24.6, -2.6] | 12.2 | -10.0 [-27.3, -0.9] | 0.70 / 0.30 | 11.2 | yes | 0.80 | 0% | 0.60 / 0% | 6.6 / 1.21 / 11.2 / 1.33 | 1.7 / 0.36 / 8.7 / 0.91 |
| C0off | 66 / 21 | 31.1 [27.3, 43.8] (19.7 [11.5, 31.7]) | -29.1 [-41.1, -18.7] | 11.4 [2.8, 22.4] | -11.4 | 0.0 [0.0, 2.0] | 0.08 / 0.35 | 36.9 | no | 0.17 | - | 3.52 / 67% | 15.0 / 2.91 / 24.5 / 5.28 | 15.0 / 2.91 / 24.5 / 5.28 |
| RFoff | 66 / 21 | 15.8 [11.8, 20.9] (19.7 [11.5, 31.7]) | -7.8 [-16.3, -3.8] | -3.9 [-14.6, 4.8] | 3.9 | -4.7 [-12.1, 1.4] | 0.62 / 0.38 | 19.1 | no | 0.48 | - | 0.60 / 10% | 6.6 / 1.21 / 11.2 / 1.33 | 6.6 / 1.21 / 11.2 / 1.33 |

### T6: Ladder (C0, R1, R2, RF, RT)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 19.7 [11.5, 31.7] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| RF | 7.5 [4.8, 9.8] | -12.2 [-24.6, -2.6] | 12.2 | 0.70 |

### T6: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.3 [5.4, 9.8] | -12.4 [-24.4, -3.7] | 12.4 | 0.73 |
| C0 | 19.7 [11.5, 31.7] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

### T6: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 31.1 [27.3, 43.8] | 19.7 [11.5, 31.7] | 11.4 [2.8, 22.4] |
| RFoff vs RF | 66 | 15.8 [11.8, 20.9] | 7.5 [4.8, 9.8] | 8.3 [4.0, 13.8] |

Poses the fusion used, medians over scenes, rigid t mm / r deg: RF 1.74 / 0.355, C0 10.24 / 2.452 (ABSORBED when both differ by < 20 %).

### T6: per scene (median item APE on the items matched in C0, G, RF; refinement mode per scene: A accepted, R refused, N none, - not recorded)

| scene | items | C0 | G | RF | RF - C0 | R2 - C0 | G - C0 | refinement C0 / G / RF |
|---|---|---|---|---|---|---|---|---|
| s901000 | 2 | 14.1 | 15.0 | 14.5 | 0.4 | n/a | 0.9 | A / R / A |
| s901002 | 2 | 19.6 | 4.9 | 5.6 | -14.0 | n/a | -14.7 | A / R / A |
| s901004 | 3 | 23.3 | 13.1 | 4.4 | -18.9 | n/a | -10.2 | R / R / A |
| s901006 | 2 | 15.1 | 5.7 | 1.9 | -13.2 | n/a | -9.4 | A / R / A |
| s901008 | 2 | 40.6 | 8.0 | 7.6 | -33.0 | n/a | -32.5 | R / R / A |
| s901010 | 4 | 4.2 | 9.0 | 14.7 | 10.4 | n/a | 4.8 | A / R / A |
| s902000 | 5 | 8.2 | 6.4 | 8.6 | 0.4 | n/a | -1.8 | R / R / A |
| s902004 | 3 | 25.1 | 12.7 | 15.4 | -9.7 | n/a | -12.3 | R / R / A |
| s902008 | 5 | 64.5 | 7.2 | 7.4 | -57.1 | n/a | -57.3 | R / R / A |
| s902012 | 3 | 6.8 | 14.9 | 9.0 | 2.2 | n/a | 8.1 | A / R / A |
| s902016 | 5 | 74.4 | 19.2 | 25.7 | -48.6 | n/a | -55.1 | R / R / A |
| s902020 | 4 | 20.1 | 6.1 | 7.6 | -12.5 | n/a | -14.0 | R / R / A |
| s902024 | 3 | 5.0 | 16.3 | 18.0 | 13.0 | n/a | 11.3 | A / R / A |
| s902028 | 3 | 13.6 | 3.0 | 4.7 | -9.0 | n/a | -10.6 | A / R / A |
| s902032 | 3 | 12.4 | 9.1 | 12.3 | -0.1 | n/a | -3.3 | A / R / A |
| s902036 | 3 | 39.1 | 1.5 | 0.3 | -38.8 | n/a | -37.6 | R / R / A |
| s902040 | 3 | 8.3 | 4.1 | 8.7 | 0.4 | n/a | -4.2 | A / R / A |
| s902044 | 3 | 39.1 | 32.9 | 33.8 | -5.3 | n/a | -6.2 | R / R / A |
| s902048 | 3 | 11.5 | 5.2 | 3.8 | -7.7 | n/a | -6.3 | A / R / A |
| s902052 | 2 | 23.4 | 7.8 | 5.6 | -17.8 | n/a | -15.5 | R / R / A |
| s902056 | 3 | 50.7 | 4.8 | 4.8 | -45.9 | n/a | -45.9 | R / R / A |

### T6: per-scene paired difference of the median item APE, condition - C0 (points; items matched with C0 in the scene)

| scene | RF | G | C0off | RFoff |
|---|---|---|---|---|
| s901000 | 0.4 | 0.9 | 0.2 | 1.3 |
| s901002 | -14.0 | -14.7 | 11.3 | -6.1 |
| s901004 | -18.9 | -10.2 | 0.0 | 9.0 |
| s901006 | -13.2 | -9.4 | 7.3 | -0.6 |
| s901008 | -33.0 | -32.5 | 0.0 | -29.1 |
| s901010 | 10.4 | 4.8 | 34.2 | 13.0 |
| s902000 | 0.4 | -1.8 | 0.0 | -1.4 |
| s902004 | -9.7 | -12.3 | 0.0 | 8.8 |
| s902008 | -57.1 | -57.3 | 0.0 | -51.5 |
| s902012 | 2.2 | 8.1 | 5.4 | 15.1 |
| s902016 | -48.6 | -55.1 | 0.0 | -24.9 |
| s902020 | -12.5 | -14.0 | 0.0 | -11.6 |
| s902024 | 13.0 | 11.3 | 46.7 | 6.8 |
| s902028 | -9.0 | -10.6 | 10.4 | -3.8 |
| s902032 | -0.1 | -3.3 | 15.9 | 1.5 |
| s902036 | -38.8 | -37.6 | 0.0 | -22.9 |
| s902040 | 0.4 | -4.2 | 15.6 | 8.0 |
| s902044 | -5.3 | -6.2 | 0.0 | 7.7 |
| s902048 | -7.7 | -6.3 | 6.6 | 1.8 |
| s902052 | -17.8 | -15.5 | 0.0 | -21.1 |
| s902056 | -45.9 | -45.9 | 0.0 | -25.9 |

## Is any condition below the 10 % target? (descriptive, no label)

Median APE below 10.0 with its upper bound below 10.0: T6s G, T6s RF, T6 G, T6 RF.
