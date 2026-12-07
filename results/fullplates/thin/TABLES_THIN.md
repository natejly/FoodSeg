# Generated tables of docs/FULL_PLATES_THIN.md (tools.thin_arm_doc; every number of sections 3 onward is in one of these blocks)

<!-- block: thin_outcome -->
**What rule `0.6` and amendment A2 returned, applied mechanically to each arm (before the HOLD step; the rule does not rank the arms)**

| arm | class | holds by 0.6 | conditions of 0.6 that fail | meets stage 2's five conditions (A2) | conditions of stage 2 that fail | may be offered as a primary arm before the HOLD step |
|---|---|---|---|---|---|---|
| T(C1) | class as first declared | no | 1, 3 | no | 1 | no |
| T(C2) | class as first declared | no | 1, 3 | no | 3, 5 | no |
| T2(C1) | class changed after the prior table was read, before any volume was computed | yes | none | yes | none | yes |
| T2(C2) | class changed after the prior table was read, before any volume was computed | yes | none | no | 3, 5 | no |

- T(C1) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 1); it may not be offered as a primary arm before the HOLD step.
- T(C2) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.
- T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step.
- T2(C2) holds by `0.6`; it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.

Stage 2's own verdicts of C1 and C2 were recomputed from this run's numbers with stage 2's functions and compared with the committed `decision2.json`: C1 reproduced: yes (37 numbers, largest difference 0.0e+00); C2 reproduced: yes (38 numbers, largest difference 0.0e+00).

**Expectations of `0.8` and A3, judged mechanically (details in the block of the expectations; (g) is judged at the HOLD step)**

- T: (c) FAILED, (d) FAILED, (e) FAILED, (f) HELD, (g) pending: judged at the HOLD step.
- T2: (c) HELD, (d) HELD, (e) HELD, (f) HELD, (g) pending: judged at the HOLD step.

(a) and (b) are judged from the table alone (docs/FULL_PLATES_THIN.md section 1.7): (a) FAILED, (b) HELD.

Limit of every report of T and T2: the benefit rests on one food family of one simulator (the chips of a few scanned meshes); the thickness is the general knowledge of two language models, not a measurement; no real scan of a thin food exists in the project; the second sealed set shares its meshes and families with the first (declaration, `0.9`).
<!-- end: thin_outcome -->

<!-- block: thin_notes -->
**Read together with the verdicts (facts of the same files; nothing here changes a verdict)**

- Stage 2's condition 1 for T(C1): difference of the scores to R0 -2.055 [-5.474, +0.188] (family clusters, as stage 2 reads it), fail, margin -0.188 points. The smallest margin of the five conditions is that of condition 1: -0.188 points.
- Stage 2's condition 1 for T(C2): difference of the scores to R0 -4.300 [-7.188, -1.530] (family clusters, as stage 2 reads it), pass, margin 1.530 points. The smallest margin of the five conditions is that of condition 5: -0.219 points.
- Stage 2's condition 1 for T2(C1): difference of the scores to R0 -4.001 [-13.075, -0.048] (family clusters, as stage 2 reads it), pass, margin 0.048 points. The smallest margin of the five conditions is that of condition 1: 0.048 points.
- Stage 2's condition 1 for T2(C2): difference of the scores to R0 -6.115 [-14.761, -1.987] (family clusters, as stage 2 reads it), pass, margin 1.987 points. The smallest margin of the five conditions is that of condition 5: -0.219 points.
- Family-clustered intervals of the difference of the medians on the affected items (they decide nothing under `0.6`, declaration `0.5`): upper end below 0 in no cell; upper end not below 0, or not defined, in T(C1) K/ip, T(C1) K/v3b, T(C2) K/ip, T(C2) K/v3b, T2(C1) K/ip, T2(C1) K/v3b, T2(C2) K/ip, T2(C2) K/v3b; reduced to a single point (lower end equal to upper end) in T2(C1) G/ip, T2(C1) G/v3b, T2(C2) G/ip, T2(C2) G/v3b; no affected item in T(C1) G/ip, T(C1) G/v3b, T(C2) G/ip, T(C2) G/v3b.
- Family units that hold at least one affected item (count per arm and cell): T(C1) K/ip 2; T(C1) K/v3b 2; T(C2) K/ip 2; T(C2) K/v3b 2; T2(C1) G/ip 1; T2(C1) G/v3b 1; T2(C1) K/ip 2; T2(C1) K/v3b 2; T2(C2) G/ip 1; T2(C2) G/v3b 1; T2(C2) K/ip 2; T2(C2) K/v3b 2.
<!-- end: thin_notes -->

<!-- block: thin_rows -->
**Cells (the four cells of `0.6` are G/ip, G/v3b, K/ip and K/v3b; items = scored ground-truth items; a missed item has volume 0 and APE 100 in every arm)**

| cell | what it is | set | role | items | found | missed | plates | family units |
|---|---|---|---|---|---|---|---|---|
| G/ip | G, FIT items, iphone_v2 | G | fit | 1092 | 1092 | 0 | 388 | 45 |
| G/v3b | G, FIT items, lidar_v3b nominal | G | fit | 1092 | 1092 | 0 | 388 | 45 |
| G/val | G, validation plates, iphone_v2 | G | val | 381 | 381 | 0 | 95 | 5 |
| G/T0_ip | G, FIT items, capture T0, iphone_v2 (read-out) | G | readout | 1092 | 1092 | 0 | 388 | 45 |
| G/T0_v3b | G, FIT items, capture T0, lidar_v3b (read-out) | G | readout | 397 | 397 | 0 | 118 | 29 |
| G/D_T0 | G, older plates, T0 (read-out) | G | readout | 65 | 65 | 0 | 21 | 21 |
| G/D_T2 | G, older plates, T2 (read-out) | G | readout | 65 | 65 | 0 | 21 | 21 |
| K/ip | K, FIT items, iphone_v2 (root main) | K | fit | 695 | 694 | 1 | 270 | 16 |
| K/v3b | K, FIT items, lidar_v3b nominal (root v3b_nom) | K | fit | 695 | 691 | 4 | 270 | 16 |
| K/val | K, validation plates (root val) | K | val | 381 | 381 | 0 | 95 | 5 |

FIT items of K: main 695 items on 270 plates, v3b_nom 695 items on 270 plates; 16 family units. Validation: 381 items on 95 plates in 5 family units. HOLD items (counted here, not loaded, not scored): main 514, v3b_nom 514; HOLD families: Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito.
Plates of K that the identity gate of stage 2 left out: val 0, main 0, v3b_nom 0. Names that are in no row of the frozen table, per cell: G/ip: 0; G/v3b: 0; G/val: 0; G/T0_ip: 0; G/T0_v3b: 0; G/D_T0: 0; G/D_T2: 0; K/ip: 0; K/v3b: 0; K/val: 0.
<!-- end: thin_rows -->

<!-- block: thin_identity -->
**Identity gate (before any number of an arm T): passed yes**

| check | passed |
|---|---|
| G score block equals stage1 core | yes |
| G arms equal independent formula | yes |
| K arms equal independent formula | yes |
| K score block equals score2 | yes |
| K core equals score2 | yes |
| wrappers add nothing | yes |
| every found item has a chain name | yes |
| S equals table | yes |
| S is the four names of A3 | yes |
| S2 is S plus tortilla chips | yes |
| no hold rows loaded | yes |
| wrappers restored | yes |

| comparison | numbers compared | largest absolute difference | keys in one record only |
|---|---|---|---|
| G: score block of the true-mask FIT rows against stage 1's `core.json` | 171 | 0.0e+00 | 0 |
| K: score block against `score2.json` | 171 | 0.0e+00 | 0 |
| K: stage 2's core numbers against `score2.json` | 393 | 0.0e+00 | 0 |
| K: core numbers with the wrappers that add no arm against the plain call | 393 | 0.0e+00 | 0 |

| base arm | G: largest difference to a plain-numpy formula | K: largest difference to a plain-numpy formula |
|---|---|---|
| R0 | 0.0 | 0.0 |
| C2 | 0.0 | 0.0 |
| C1 | 0.0 | 0.0 |

Code that ran: git head 44e7c8ed0a13, `pipeline/eval/fullplates_thin.py` sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, `pipeline/tests/test_fullplates_thin.py` sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2; code dirty: no; B = 10000.
Frozen table: sha256 2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468, 271 names. Class S: crisps, potato chips, potato crisps, taco shell. Class S2: crisps, potato chips, potato crisps, taco shell, tortilla chips. Names in the read-out classes: T_cap 4, T_one 10, T_flat 11, T_any 6.
Names: 1385 found FIT items of K, of which 0 without a chain name; FIT names not in the table: "" 5 (the empty name is the name of an item without a chain item, a missed item; K/ip and K/v3b hold 5 missed items, the same number); names of G not in the table: none.
<!-- end: thin_identity -->

<!-- block: thin_rule_T_C1 -->
**T(C1): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 0 | - | - | - | - | no | no | no | fail |
| G/v3b | 0 | - | - | - | - | no | no | no | fail |
| K/ip | 5 | 152.8 | 28.5 | -124.3 | +61.6 | no | yes | no | fail |
| K/v3b | 3 | 147.4 | 22.1 | -125.3 | +82.4 | no | yes | no | fail |

Condition 1 fail. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.17 -> 12.17 | 28.09 -> 28.09 | yes | yes | pass |
| G/v3b | 14.10 -> 14.10 | 29.71 -> 29.71 | yes | yes | pass |
| K/ip | 17.00 -> 17.00 | 38.12 -> 37.53 | yes | yes | pass |
| K/v3b | 21.26 -> 21.26 | 43.05 -> 42.71 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 7.55 -> 7.55 | +0.00 | 4.71 -> 4.71 | +0.00 | 0.25 | pass |
| K | 7.78 -> 7.78 | +0.00 | 5.26 -> 5.26 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 5 | 2 | 40.0 % | 25 % | fail |
| K/v3b | 3 | 1 | 33.3 % | 25 % | fail |

Condition 3 fail. Failing conditions of `0.6`: 1, 3. Rule `0.6` does not hold for T(C1).

**T(C1): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T(C1)) minus score(R0), family clusters, upper end below 0 | -2.055 [-5.474, +0.188] | -0.188 | fail |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | -1.840 (arm 7.782, R0 9.622) | 2.840 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +0.171 (arm 8.703, R0 8.533) | 0.829 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -1.311 (arm 7.380, R0 8.690) | 2.311 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 12.251 against 16.711 | 4.460 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 17.271 against 18.088 | 0.817 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | -0.926 (arm 5.256, R0 6.182) | 1.926 | pass |

Failing conditions of stage 2: 1.

Result: T_C1 does not hold with the chain's masks; failing: condition 1.
<!-- end: thin_rule_T_C1 -->

<!-- block: thin_rule_T_C2 -->
**T(C2): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 0 | - | - | - | - | no | no | no | fail |
| G/v3b | 0 | - | - | - | - | no | no | no | fail |
| K/ip | 5 | 154.0 | 28.5 | -125.4 | +65.6 | no | yes | no | fail |
| K/v3b | 3 | 207.7 | 22.1 | -185.6 | +77.8 | no | yes | no | fail |

Condition 1 fail. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.49 -> 12.49 | 27.27 -> 27.27 | yes | yes | pass |
| G/v3b | 12.70 -> 12.70 | 29.14 -> 29.14 | yes | yes | pass |
| K/ip | 15.08 -> 15.08 | 37.31 -> 36.70 | yes | yes | pass |
| K/v3b | 19.01 -> 19.01 | 42.38 -> 41.88 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 9.42 -> 9.42 | +0.00 | 6.91 -> 6.91 | +0.00 | 0.25 | pass |
| K | 10.24 -> 10.24 | +0.00 | 7.40 -> 7.40 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 5 | 2 | 40.0 % | 25 % | fail |
| K/v3b | 3 | 1 | 33.3 % | 25 % | fail |

Condition 3 fail. Failing conditions of `0.6`: 1, 3. Rule `0.6` does not hold for T(C2).

**T(C2): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T(C2)) minus score(R0), family clusters, upper end below 0 | -4.300 [-7.188, -1.530] | 1.530 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | +0.621 (arm 10.243, R0 9.622) | 0.379 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +1.001 (arm 9.534, R0 8.533) | -0.001 | fail |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -2.086 (arm 6.604, R0 8.690) | 3.086 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 8.629 against 16.711 | 8.082 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 15.009 against 18.088 | 3.078 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | +1.219 (arm 7.401, R0 6.182) | -0.219 | fail |

Failing conditions of stage 2: 3, 5.

Result: T_C2 does not hold with the chain's masks; failing: condition 3, condition 5.
<!-- end: thin_rule_T_C2 -->

<!-- block: thin_rule_T2_C1 -->
**T2(C1): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 73 | 166.4 | 26.3 | -140.2 | -125.6 | yes | yes | yes | pass |
| G/v3b | 72 | 154.2 | 28.0 | -126.2 | -90.2 | yes | yes | yes | pass |
| K/ip | 52 | 179.8 | 22.8 | -157.0 | -117.9 | yes | yes | yes | pass |
| K/v3b | 47 | 207.6 | 12.7 | -194.8 | -133.5 | yes | yes | yes | pass |

Condition 1 pass. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.17 -> 11.27 | 28.09 -> 17.53 | yes | yes | pass |
| G/v3b | 14.10 -> 13.25 | 29.71 -> 20.06 | yes | yes | pass |
| K/ip | 17.00 -> 15.76 | 38.12 -> 26.39 | yes | yes | pass |
| K/v3b | 21.26 -> 19.31 | 43.05 -> 29.78 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 7.55 -> 7.55 | +0.00 | 4.71 -> 4.71 | +0.00 | 0.25 | pass |
| K | 7.78 -> 7.78 | +0.00 | 5.26 -> 5.26 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 52 | 5 | 9.6 % | 25 % | pass |
| K/v3b | 47 | 3 | 6.4 % | 25 % | pass |

Condition 3 pass. Failing conditions of `0.6`: none. Rule `0.6` holds for T2(C1).

**T2(C1): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T2(C1)) minus score(R0), family clusters, upper end below 0 | -4.001 [-13.075, -0.048] | 0.048 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | -1.840 (arm 7.782, R0 9.622) | 2.840 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +0.171 (arm 8.703, R0 8.533) | 0.829 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -1.311 (arm 7.380, R0 8.690) | 2.311 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 8.672 against 16.711 | 8.039 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 13.194 against 18.088 | 4.893 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | -0.926 (arm 5.256, R0 6.182) | 1.926 | pass |

Failing conditions of stage 2: none.

Result: T2_C1 holds with the chain's masks.
<!-- end: thin_rule_T2_C1 -->

<!-- block: thin_rule_T2_C2 -->
**T2(C2): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 73 | 168.1 | 26.3 | -141.8 | -130.1 | yes | yes | yes | pass |
| G/v3b | 72 | 162.4 | 28.0 | -134.4 | -97.9 | yes | yes | yes | pass |
| K/ip | 52 | 174.8 | 22.8 | -152.1 | -121.1 | yes | yes | yes | pass |
| K/v3b | 47 | 216.6 | 12.7 | -203.9 | -155.0 | yes | yes | yes | pass |

Condition 1 pass. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.49 -> 11.55 | 27.27 -> 16.63 | yes | yes | pass |
| G/v3b | 12.70 -> 12.17 | 29.14 -> 18.74 | yes | yes | pass |
| K/ip | 15.08 -> 14.24 | 37.31 -> 25.57 | yes | yes | pass |
| K/v3b | 19.01 -> 17.20 | 42.38 -> 28.61 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 9.42 -> 9.42 | +0.00 | 6.91 -> 6.91 | +0.00 | 0.25 | pass |
| K | 10.24 -> 10.24 | +0.00 | 7.40 -> 7.40 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 52 | 5 | 9.6 % | 25 % | pass |
| K/v3b | 47 | 3 | 6.4 % | 25 % | pass |

Condition 3 pass. Failing conditions of `0.6`: none. Rule `0.6` holds for T2(C2).

**T2(C2): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T2(C2)) minus score(R0), family clusters, upper end below 0 | -6.115 [-14.761, -1.987] | 1.987 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | +0.621 (arm 10.243, R0 9.622) | 0.379 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +1.001 (arm 9.534, R0 8.533) | -0.001 | fail |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -2.086 (arm 6.604, R0 8.690) | 3.086 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 5.355 against 16.711 | 11.356 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 11.457 against 18.088 | 6.631 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | +1.219 (arm 7.401, R0 6.182) | -0.219 | fail |

Failing conditions of stage 2: 3, 5.

Result: T2_C2 does not hold with the chain's masks; failing: condition 3, condition 5.
<!-- end: thin_rule_T2_C2 -->

<!-- block: thin_affected -->
**Affected FIT items per arm and cell (an item is affected when the arm's volume differs from the base arm's; x = the base arm of the arm, t = the arm; in K the true name is the matched ground-truth item's; `-` = not defined, e.g. no affected item or a cell of G)**

| arm | cell | FIT items | affected items | share of the FIT items | affected items whose true name is in the class | affected items that are chips by truth | affected items that are not chips by truth | affected items worse by more than 10 points |
|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C1) | G/v3b | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C1) | K/ip | 695 | 5 | 0.7 % | 0 | 3 | 2 | 2 |
| T(C1) | K/v3b | 695 | 3 | 0.4 % | 0 | 2 | 1 | 1 |
| T(C2) | G/ip | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C2) | G/v3b | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C2) | K/ip | 695 | 5 | 0.7 % | 0 | 3 | 2 | 2 |
| T(C2) | K/v3b | 695 | 3 | 0.4 % | 0 | 2 | 1 | 1 |
| T2(C1) | G/ip | 1092 | 73 | 6.7 % | - | - | - | 4 |
| T2(C1) | G/v3b | 1092 | 72 | 6.6 % | - | - | - | 6 |
| T2(C1) | K/ip | 695 | 52 | 7.5 % | 50 | 50 | 2 | 5 |
| T2(C1) | K/v3b | 695 | 47 | 6.8 % | 46 | 46 | 1 | 3 |
| T2(C2) | G/ip | 1092 | 73 | 6.7 % | - | - | - | 4 |
| T2(C2) | G/v3b | 1092 | 72 | 6.6 % | - | - | - | 7 |
| T2(C2) | K/ip | 695 | 52 | 7.5 % | 50 | 50 | 2 | 5 |
| T2(C2) | K/v3b | 695 | 47 | 6.8 % | 46 | 46 | 1 | 3 |

**APE of the affected items before and after (percent; the difference is the median of the arm minus the median of x, with the 95 % interval of the scene clusters and then of the family units; the last column counts the bootstrap replicates without an affected item, scene / family, which are left out of the percentiles)**

| arm | cell | affected items | median APE x -> t | mean APE x -> t | difference of medians, scene clusters | difference of medians, family units | replicates without an affected item |
|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C1) | G/v3b | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C1) | K/ip | 5 | 152.8 -> 28.5 | 132.3 -> 50.6 | -124.3 [-236.6, +61.6] | -124.3 [-160.9, +56.8] | 68 / 1141 |
| T(C1) | K/v3b | 3 | 147.4 -> 22.1 | 121.7 -> 42.6 | -125.3 [-194.6, +82.4] | -125.3 [-159.9, +82.4] | 470 / 1203 |
| T(C2) | G/ip | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C2) | G/v3b | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C2) | K/ip | 5 | 154.0 -> 28.5 | 135.9 -> 50.6 | -125.4 [-243.7, +65.6] | -125.4 [-182.4, +62.7] | 68 / 1141 |
| T(C2) | K/v3b | 3 | 207.7 -> 22.1 | 157.9 -> 42.6 | -185.6 [-238.0, +77.8] | -185.6 [-211.8, +77.8] | 470 / 1203 |
| T2(C1) | G/ip | 73 | 166.4 -> 26.3 | 180.0 -> 22.2 | -140.2 [-182.2, -125.6] | -140.2 [-140.2, -140.2] | 0 / 3635 |
| T2(C1) | G/v3b | 72 | 154.2 -> 28.0 | 169.5 -> 23.2 | -126.2 [-174.9, -90.2] | -126.2 [-126.2, -126.2] | 0 / 3635 |
| T2(C1) | K/ip | 52 | 179.8 -> 22.8 | 180.7 -> 24.0 | -157.0 [-208.0, -117.9] | -157.0 [-161.2, +56.8] | 0 / 1141 |
| T2(C1) | K/v3b | 47 | 207.6 -> 12.7 | 215.2 -> 19.1 | -194.8 [-262.0, -133.5] | -194.8 [-197.4, +82.4] | 0 / 1203 |
| T2(C2) | G/ip | 73 | 168.1 -> 26.3 | 181.4 -> 22.2 | -141.8 [-179.6, -130.1] | -141.8 [-141.8, -141.8] | 0 / 3635 |
| T2(C2) | G/v3b | 72 | 162.4 -> 28.0 | 181.0 -> 23.2 | -134.4 [-188.2, -97.9] | -134.4 [-134.4, -134.4] | 0 / 3635 |
| T2(C2) | K/ip | 52 | 174.8 -> 22.8 | 180.8 -> 24.0 | -152.1 [-198.2, -121.1] | -152.1 [-155.2, +62.7] | 0 / 1141 |
| T2(C2) | K/v3b | 47 | 216.6 -> 12.7 | 222.8 -> 19.1 | -203.9 [-259.3, -155.0] | -203.9 [-205.1, +77.8] | 0 / 1203 |
<!-- end: thin_affected -->

<!-- block: thin_affected_family -->
**Affected FIT items by true family unit (G and K; APE in percent, x -> t)**

| arm | cell | family unit | affected items | median APE x -> t | mean APE x -> t |
|---|---|---|---|---|---|
| T(C1) | K/ip | Tortilla_Chips | 3 | 185.7 -> 24.8 | 199.0 -> 25.1 |
| T(C1) | K/ip | Gyoza | 2 | 32.2 -> 88.9 | 32.2 -> 88.9 |
| T(C1) | K/v3b | Tortilla_Chips | 2 | 180.0 -> 20.1 | 180.0 -> 20.1 |
| T(C1) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 5.2 -> 87.6 | 5.2 -> 87.6 |
| T(C2) | K/ip | Tortilla_Chips | 3 | 207.3 -> 24.8 | 209.0 -> 25.1 |
| T(C2) | K/ip | Gyoza | 2 | 26.2 -> 88.9 | 26.2 -> 88.9 |
| T(C2) | K/v3b | Tortilla_Chips | 2 | 231.9 -> 20.1 | 231.9 -> 20.1 |
| T(C2) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 9.9 -> 87.6 | 9.9 -> 87.6 |
| T2(C1) | G/ip | Tortilla_Chips | 73 | 166.4 -> 26.3 | 180.0 -> 22.2 |
| T2(C1) | G/v3b | Tortilla_Chips | 72 | 154.2 -> 28.0 | 169.5 -> 23.2 |
| T2(C1) | K/ip | Tortilla_Chips | 50 | 183.3 -> 22.1 | 186.7 -> 21.4 |
| T2(C1) | K/ip | Gyoza | 2 | 32.2 -> 88.9 | 32.2 -> 88.9 |
| T2(C1) | K/v3b | Tortilla_Chips | 46 | 210.1 -> 12.7 | 219.8 -> 17.6 |
| T2(C1) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 5.2 -> 87.6 | 5.2 -> 87.6 |
| T2(C2) | G/ip | Tortilla_Chips | 73 | 168.1 -> 26.3 | 181.4 -> 22.2 |
| T2(C2) | G/v3b | Tortilla_Chips | 72 | 162.4 -> 28.0 | 181.0 -> 23.2 |
| T2(C2) | K/ip | Tortilla_Chips | 50 | 177.3 -> 22.1 | 187.0 -> 21.4 |
| T2(C2) | K/ip | Gyoza | 2 | 26.2 -> 88.9 | 26.2 -> 88.9 |
| T2(C2) | K/v3b | Tortilla_Chips | 46 | 217.8 -> 12.7 | 227.4 -> 17.6 |
| T2(C2) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 9.9 -> 87.6 | 9.9 -> 87.6 |
<!-- end: thin_affected_family -->

<!-- block: thin_affected_names_K -->
**Affected FIT items of K by the chain's name and the matched item's true name (`true name in the class` is the literal reading of `0.7`; APE in percent, x -> t)**

| arm | cell | chain's name | true name | true name in the class | affected items | median APE x -> t |
|---|---|---|---|---|---|---|
| T(C1) | K/ip | taco shell | gyoza | no | 2 | 32.2 -> 88.9 |
| T(C1) | K/ip | crisps | tortilla chips | no | 1 | 185.7 -> 24.8 |
| T(C1) | K/ip | potato crisps | tortilla chips | no | 1 | 258.5 -> 22.0 |
| T(C1) | K/ip | taco shell | tortilla chips | no | 1 | 152.8 -> 28.5 |
| T(C1) | K/v3b | crisps | chicken nugget | no | 1 | 5.2 -> 87.6 |
| T(C1) | K/v3b | crisps | tortilla chips | no | 1 | 212.6 -> 18.1 |
| T(C1) | K/v3b | potato crisps | tortilla chips | no | 1 | 147.4 -> 22.1 |
| T(C2) | K/ip | taco shell | gyoza | no | 2 | 26.2 -> 88.9 |
| T(C2) | K/ip | crisps | tortilla chips | no | 1 | 207.3 -> 24.8 |
| T(C2) | K/ip | potato crisps | tortilla chips | no | 1 | 265.7 -> 22.0 |
| T(C2) | K/ip | taco shell | tortilla chips | no | 1 | 154.0 -> 28.5 |
| T(C2) | K/v3b | crisps | chicken nugget | no | 1 | 9.9 -> 87.6 |
| T(C2) | K/v3b | crisps | tortilla chips | no | 1 | 256.0 -> 18.1 |
| T(C2) | K/v3b | potato crisps | tortilla chips | no | 1 | 207.7 -> 22.1 |
| T2(C1) | K/ip | tortilla chips | tortilla chips | yes | 47 | 182.4 -> 21.1 |
| T2(C1) | K/ip | taco shell | gyoza | no | 2 | 32.2 -> 88.9 |
| T2(C1) | K/ip | crisps | tortilla chips | yes | 1 | 185.7 -> 24.8 |
| T2(C1) | K/ip | potato crisps | tortilla chips | yes | 1 | 258.5 -> 22.0 |
| T2(C1) | K/ip | taco shell | tortilla chips | yes | 1 | 152.8 -> 28.5 |
| T2(C1) | K/v3b | tortilla chips | tortilla chips | yes | 44 | 211.0 -> 12.2 |
| T2(C1) | K/v3b | crisps | chicken nugget | no | 1 | 5.2 -> 87.6 |
| T2(C1) | K/v3b | crisps | tortilla chips | yes | 1 | 212.6 -> 18.1 |
| T2(C1) | K/v3b | potato crisps | tortilla chips | yes | 1 | 147.4 -> 22.1 |
| T2(C2) | K/ip | tortilla chips | tortilla chips | yes | 47 | 176.1 -> 21.1 |
| T2(C2) | K/ip | taco shell | gyoza | no | 2 | 26.2 -> 88.9 |
| T2(C2) | K/ip | crisps | tortilla chips | yes | 1 | 207.3 -> 24.8 |
| T2(C2) | K/ip | potato crisps | tortilla chips | yes | 1 | 265.7 -> 22.0 |
| T2(C2) | K/ip | taco shell | tortilla chips | yes | 1 | 154.0 -> 28.5 |
| T2(C2) | K/v3b | tortilla chips | tortilla chips | yes | 44 | 217.8 -> 12.2 |
| T2(C2) | K/v3b | crisps | chicken nugget | no | 1 | 9.9 -> 87.6 |
| T2(C2) | K/v3b | crisps | tortilla chips | yes | 1 | 256.0 -> 18.1 |
| T2(C2) | K/v3b | potato crisps | tortilla chips | yes | 1 | 207.7 -> 22.1 |
<!-- end: thin_affected_names_K -->

<!-- block: thin_chips -->
**Median APE of the chips (the FIT items whose true name is `tortilla chips`) per arm and cell, percent**

| arm | G/ip | G/v3b | K/ip | K/v3b |
|---|---|---|---|---|
| chips by truth (found items) | 75 (75) | 75 (75) | 75 (74) | 75 (74) |
| R0 | 161.5 | 145.7 | 151.0 | 142.3 |
| C2 | 168.4 | 186.7 | 166.6 | 177.0 |
| C1 | 168.9 | 156.8 | 166.1 | 160.3 |
| T(C1) | 168.9 | 156.8 | 157.6 | 160.2 |
| T(C2) | 168.4 | 186.7 | 157.1 | 163.5 |
| T2(C1) | 26.4 | 29.0 | 29.9 | 29.2 |
| T2(C2) | 26.4 | 29.0 | 30.2 | 29.2 |

**K: the true chips that the chain found: how many carry the name `tortilla chips` and how many carry a name in each class**

| cell | found true chips | named `tortilla chips` | in S | in S2 | in cap | in one | in flat | in any |
|---|---|---|---|---|---|---|---|---|
| K/ip | 74 | 49 (66.2 %) | 3 (4.1 %) | 52 (70.3 %) | 3 (4.1 %) | 57 (77.0 %) | 57 (77.0 %) | 8 (10.8 %) |
| K/v3b | 74 | 46 (62.2 %) | 2 (2.7 %) | 48 (64.9 %) | 2 (2.7 %) | 53 (71.6 %) | 53 (71.6 %) | 7 (9.5 %) |

**K: the names the chain gave to the found true chips (the chips named outside the classes are the misses of the class)**

| cell | chain's name | found true chips | in S | in S2 | in cap | in one | in flat | in any |
|---|---|---|---|---|---|---|---|---|
| K/ip | tortilla chips | 49 | no | yes | no | yes | yes | no |
| K/ip | chips | 11 | no | no | no | no | no | no |
| K/ip | corn chips | 4 | no | no | no | yes | yes | yes |
| K/ip | abalone | 1 | no | no | no | no | no | no |
| K/ip | crisp | 1 | no | no | no | yes | yes | yes |
| K/ip | crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | guacamole | 1 | no | no | no | no | no | no |
| K/ip | pistachio | 1 | no | no | no | no | no | no |
| K/ip | potato crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | potstickers | 1 | no | no | no | no | no | no |
| K/ip | sugar | 1 | no | no | no | no | no | no |
| K/ip | taco shell | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | tempura | 1 | no | no | no | no | no | no |
| K/v3b | tortilla chips | 46 | no | yes | no | yes | yes | no |
| K/v3b | chips | 15 | no | no | no | no | no | no |
| K/v3b | corn chips | 3 | no | no | no | yes | yes | yes |
| K/v3b | crisp | 2 | no | no | no | yes | yes | yes |
| K/v3b | abalone | 1 | no | no | no | no | no | no |
| K/v3b | crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/v3b | dumpling | 1 | no | no | no | no | no | no |
| K/v3b | guacamole | 1 | no | no | no | no | no | no |
| K/v3b | pita chips | 1 | no | no | no | no | no | no |
| K/v3b | potato crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/v3b | potstickers | 1 | no | no | no | no | no | no |
| K/v3b | tempura | 1 | no | no | no | no | no | no |
<!-- end: thin_chips -->

<!-- block: thin_overall_G -->
**Overall tables of stage 1 (true masks, true names) with the arms T and T2 added: all items of a unit; APE in percent; intervals 95 %, B = 10000**

| unit | arm | items | median APE, scene clusters | median APE, family units | mean APE | 90th percentile | signed median | share APE up to 10 | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|---|---|---|
| G/ip | R0 | 1092 | 15.1 [13.8, 16.7] | 15.1 [11.5, 20.7] | 30.7 | 61.1 | +12.9 | 34.5 % | - | +2.58 [+1.64, +3.92] |
| G/ip | C2 | 1092 | 12.5 [11.3, 13.6] | 12.5 [9.8, 15.6] | 27.3 | 46.6 | +4.1 | 42.4 % | -2.58 [-3.92, -1.64] | - |
| G/ip | C1 | 1092 | 12.2 [10.9, 13.6] | 12.2 [9.1, 17.2] | 28.1 | 50.6 | +7.5 | 44.1 % | -2.90 [-4.12, -1.95] | -0.32 [-1.08, +0.60] |
| G/ip | T(C1) | 1092 | 12.2 [10.9, 13.6] | 12.2 [9.1, 17.2] | 28.1 | 50.6 | +7.5 | 44.1 % | -2.90 [-4.12, -1.95] | -0.32 [-1.08, +0.60] |
| G/ip | T(C2) | 1092 | 12.5 [11.3, 13.6] | 12.5 [9.8, 15.6] | 27.3 | 46.6 | +4.1 | 42.4 % | -2.58 [-3.92, -1.64] | +0.00 [+0.00, +0.00] |
| G/ip | T2(C1) | 1092 | 11.3 [10.0, 12.6] | 11.3 [8.9, 14.5] | 17.5 | 35.7 | +4.8 | 46.3 % | -3.80 [-5.04, -2.71] | -1.22 [-1.91, -0.29] |
| G/ip | T2(C2) | 1092 | 11.5 [10.6, 12.6] | 11.5 [9.7, 13.9] | 16.6 | 32.2 | +1.4 | 44.7 % | -3.52 [-4.85, -2.34] | -0.94 [-1.35, -0.33] |
| G/v3b | R0 | 1092 | 16.9 [15.6, 18.7] | 16.9 [13.1, 21.1] | 31.4 | 63.7 | +9.5 | 33.6 % | - | +4.20 [+3.01, +5.74] |
| G/v3b | C2 | 1092 | 12.7 [11.6, 14.1] | 12.7 [9.2, 17.0] | 29.1 | 53.3 | +6.9 | 42.0 % | -4.20 [-5.74, -3.01] | - |
| G/v3b | C1 | 1092 | 14.1 [12.9, 15.7] | 14.1 [10.2, 19.3] | 29.7 | 58.5 | +8.9 | 38.8 % | -2.80 [-4.30, -1.45] | +1.40 [+0.66, +2.33] |
| G/v3b | T(C1) | 1092 | 14.1 [12.9, 15.7] | 14.1 [10.2, 19.3] | 29.7 | 58.5 | +8.9 | 38.8 % | -2.80 [-4.30, -1.45] | +1.40 [+0.66, +2.33] |
| G/v3b | T(C2) | 1092 | 12.7 [11.6, 14.1] | 12.7 [9.2, 17.0] | 29.1 | 53.3 | +6.9 | 42.0 % | -4.20 [-5.74, -3.01] | +0.00 [+0.00, +0.00] |
| G/v3b | T2(C1) | 1092 | 13.2 [12.2, 14.6] | 13.2 [10.0, 16.7] | 20.1 | 41.1 | +5.6 | 40.6 % | -3.65 [-5.23, -2.38] | +0.55 [-0.29, +1.34] |
| G/v3b | T2(C2) | 1092 | 12.2 [10.8, 13.0] | 12.2 [9.1, 15.1] | 18.7 | 37.8 | +3.8 | 43.8 % | -4.73 [-6.51, -3.64] | -0.54 [-1.31, -0.22] |
| G/val | R0 | 381 | 9.2 [7.7, 10.5] | 9.2 [7.7, 9.9] | 11.8 | 24.7 | +2.4 | 53.5 % | - | -0.22 [-2.10, +1.36] |
| G/val | C2 | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | - |
| G/val | C1 | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T(C1) | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T(C2) | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | +0.00 [+0.00, +0.00] |
| G/val | T2(C1) | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T2(C2) | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | +0.00 [+0.00, +0.00] |
| G/T0_ip | R0 | 1092 | 21.1 [19.3, 23.0] | 21.1 [15.3, 28.8] | 38.1 | 70.0 | +20.2 | 25.3 % | - | +9.21 [+7.59, +10.63] |
| G/T0_ip | C2 | 1092 | 11.9 [10.9, 13.1] | 11.9 [9.3, 16.8] | 28.3 | 51.6 | +7.9 | 43.0 % | -9.21 [-10.63, -7.59] | - |
| G/T0_ip | C1 | 1092 | 13.3 [12.3, 15.1] | 13.3 [8.9, 19.3] | 30.3 | 55.6 | +11.6 | 40.8 % | -7.82 [-8.97, -6.23] | +1.40 [+0.81, +2.42] |
| G/T0_ip | T(C1) | 1092 | 13.3 [12.3, 15.1] | 13.3 [8.9, 19.3] | 30.3 | 55.6 | +11.6 | 40.8 % | -7.82 [-8.97, -6.23] | +1.40 [+0.81, +2.42] |
| G/T0_ip | T(C2) | 1092 | 11.9 [10.9, 13.1] | 11.9 [9.3, 16.8] | 28.3 | 51.6 | +7.9 | 43.0 % | -9.21 [-10.63, -7.59] | +0.00 [+0.00, +0.00] |
| G/T0_ip | T2(C1) | 1092 | 12.6 [11.3, 13.6] | 12.6 [8.7, 16.8] | 19.1 | 39.6 | +7.7 | 42.7 % | -8.54 [-9.90, -6.90] | +0.67 [-0.13, +1.40] |
| G/T0_ip | T2(C2) | 1092 | 11.2 [10.4, 12.2] | 11.2 [9.3, 14.4] | 17.5 | 35.3 | +3.6 | 45.0 % | -9.94 [-11.38, -8.14] | -0.73 [-1.20, -0.25] |
| G/T0_v3b | R0 | 397 | 13.7 [11.9, 15.2] | 13.7 [11.3, 16.2] | 17.3 | 38.2 | +9.6 | 37.5 % | - | +5.88 [+4.16, +7.42] |
| G/T0_v3b | C2 | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | - |
| G/T0_v3b | C1 | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T(C1) | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T(C2) | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | +0.00 [+0.00, +0.00] |
| G/T0_v3b | T2(C1) | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T2(C2) | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | +0.00 [+0.00, +0.00] |
| G/D_T0 | R0 | 65 | 13.6 [9.6, 19.6] | 13.6 [10.0, 19.2] | 20.0 | 41.9 | +11.1 | 35.4 % | - | +4.31 [+0.18, +11.44] |
| G/D_T0 | C2 | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | - |
| G/D_T0 | C1 | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T(C1) | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T(C2) | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | +0.00 [+0.00, +0.00] |
| G/D_T0 | T2(C1) | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T2(C2) | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | +0.00 [+0.00, +0.00] |
| G/D_T2 | R0 | 65 | 11.3 [6.9, 18.0] | 11.3 [6.5, 17.2] | 14.7 | 33.5 | +2.1 | 46.2 % | - | +0.37 [-4.50, +6.78] |
| G/D_T2 | C2 | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | - |
| G/D_T2 | C1 | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T(C1) | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T(C2) | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | +0.00 [+0.00, +0.00] |
| G/D_T2 | T2(C1) | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T2(C2) | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | +0.00 [+0.00, +0.00] |
<!-- end: thin_overall_G -->

<!-- block: thin_overall_K -->
**Overall tables of stage 2 (the chain's masks and names) with the arms T and T2 added: all scored items of a unit, missed items counted at APE 100; APE in percent**

| unit | arm | items | median APE, scene clusters | median APE, family units | mean APE | 90th percentile | signed median | share APE up to 10 | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|---|---|---|
| K/ip | R0 | 695 | 20.8 [17.9, 24.3] | 20.8 [13.8, 32.3] | 40.4 | 85.0 | +16.7 | 28.3 % | - | +5.68 [+3.35, +8.49] |
| K/ip | C2 | 695 | 15.1 [13.8, 16.3] | 15.1 [12.2, 25.2] | 37.3 | 85.6 | +9.2 | 34.4 % | -5.68 [-8.49, -3.35] | - |
| K/ip | C1 | 695 | 17.0 [15.1, 18.6] | 17.0 [11.6, 26.2] | 38.1 | 81.9 | +12.6 | 32.2 % | -3.76 [-6.16, -1.69] | +1.91 [+0.94, +2.87] |
| K/ip | T(C1) | 695 | 17.0 [15.1, 18.6] | 17.0 [11.6, 25.5] | 37.5 | 81.4 | +12.3 | 32.2 % | -3.76 [-6.16, -1.69] | +1.91 [+0.94, +2.87] |
| K/ip | T(C2) | 695 | 15.1 [13.8, 16.3] | 15.1 [12.2, 24.8] | 36.7 | 85.2 | +8.6 | 34.4 % | -5.68 [-8.49, -3.35] | +0.00 [+0.00, +0.00] |
| K/ip | T2(C1) | 695 | 15.8 [13.9, 17.3] | 15.8 [11.5, 20.8] | 26.4 | 54.2 | +8.7 | 34.5 % | -5.00 [-7.58, -2.73] | +0.68 [-0.56, +1.84] |
| K/ip | T2(C2) | 695 | 14.2 [13.3, 15.5] | 14.2 [12.1, 18.1] | 25.6 | 56.3 | +5.4 | 36.7 % | -6.51 [-9.44, -3.96] | -0.84 [-1.37, -0.21] |
| K/v3b | R0 | 695 | 23.3 [20.5, 26.4] | 23.3 [17.2, 34.2] | 43.7 | 95.2 | +18.1 | 24.9 % | - | +4.30 [+1.95, +6.95] |
| K/v3b | C2 | 695 | 19.0 [16.9, 21.4] | 19.0 [12.1, 31.6] | 42.4 | 100.0 | +15.2 | 30.4 % | -4.30 [-6.95, -1.95] | - |
| K/v3b | C1 | 695 | 21.3 [19.3, 23.4] | 21.3 [13.7, 33.3] | 43.0 | 99.8 | +17.6 | 26.9 % | -2.05 [-4.49, -0.12] | +2.25 [+0.73, +3.34] |
| K/v3b | T(C1) | 695 | 21.3 [19.3, 23.3] | 21.3 [13.7, 32.2] | 42.7 | 96.5 | +17.3 | 26.8 % | -2.05 [-4.54, -0.14] | +2.25 [+0.71, +3.35] |
| K/v3b | T(C2) | 695 | 19.0 [17.1, 21.4] | 19.0 [12.1, 30.6] | 41.9 | 99.8 | +15.0 | 30.2 % | -4.30 [-6.98, -1.95] | +0.00 [-0.28, +0.32] |
| K/v3b | T2(C1) | 695 | 19.3 [17.2, 21.2] | 19.3 [13.1, 23.9] | 29.8 | 68.0 | +13.2 | 29.5 % | -4.00 [-6.80, -1.78] | +0.30 [-1.44, +1.64] |
| K/v3b | T2(C2) | 695 | 17.2 [15.1, 19.0] | 17.2 [11.7, 22.5] | 28.6 | 70.6 | +11.5 | 32.9 % | -6.12 [-9.23, -3.63] | -1.81 [-3.27, -0.88] |
| K/val | R0 | 381 | 9.6 [8.3, 10.5] | 9.6 [8.3, 10.4] | 12.1 | 25.6 | +0.9 | 52.2 % | - | -0.62 [-2.14, +0.73] |
| K/val | C2 | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | - |
| K/val | C1 | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T(C1) | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T(C2) | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | +0.00 [+0.00, +0.00] |
| K/val | T2(C1) | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T2(C2) | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | +0.00 [+0.00, +0.00] |
<!-- end: thin_overall_K -->

<!-- block: thin_binds -->
**The size conditions (found items whose name is in the class: how often the height condition h <= H and the footprint condition A <= L^2 / 100 bind; `capped` = the cap A t / 10 is below the base volume, so the item is affected)**

| arm | cell | items in the class | fail the height condition only | fail the footprint condition only | fail both | pass both | pass both and capped | pass both, cap not below the volume |
|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | G/v3b | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | K/ip | 5 | 0 | 0 | 0 | 5 | 5 | 0 |
| T(C1) | K/v3b | 3 | 0 | 0 | 0 | 3 | 3 | 0 |
| T(C1) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/ip | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/v3b | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | K/ip | 5 | 0 | 0 | 0 | 5 | 5 | 0 |
| T(C2) | K/v3b | 3 | 0 | 0 | 0 | 3 | 3 | 0 |
| T(C2) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C1) | G/ip | 75 | 2 | 0 | 0 | 73 | 73 | 0 |
| T2(C1) | G/v3b | 75 | 3 | 0 | 0 | 72 | 72 | 0 |
| T2(C1) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C1) | K/ip | 56 | 4 | 0 | 0 | 52 | 52 | 0 |
| T2(C1) | K/v3b | 51 | 4 | 0 | 0 | 47 | 47 | 0 |
| T2(C1) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | G/ip | 75 | 2 | 0 | 0 | 73 | 73 | 0 |
| T2(C2) | G/v3b | 75 | 3 | 0 | 0 | 72 | 72 | 0 |
| T2(C2) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | K/ip | 56 | 4 | 0 | 0 | 52 | 52 | 0 |
| T2(C2) | K/v3b | 51 | 4 | 0 | 0 | 47 | 47 | 0 |
| T2(C2) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
<!-- end: thin_binds -->

<!-- block: thin_plates -->
**Per-plate totals of G over the scored items of a plate (cells G/ip, G/v3b and G/val; the carve and plane strata of stage 1 are in `plates4_G.csv`)**

| cell | arm | plates | median per-plate total APE, scene clusters | signed median | mean APE | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|
| G/ip | R0 | 388 | 13.1 [10.7, 14.9] | +10.6 | 20.6 | - | +3.43 [+1.24, +5.00] |
| G/ip | C2 | 388 | 9.7 [8.6, 11.0] | +1.8 | 16.4 | -3.43 [-5.00, -1.24] | - |
| G/ip | C1 | 388 | 9.4 [7.9, 11.2] | +5.1 | 17.1 | -3.70 [-5.23, -1.55] | -0.27 [-1.36, +1.09] |
| G/ip | T(C1) | 388 | 9.4 [7.9, 11.2] | +5.1 | 17.1 | - | - |
| G/ip | T(C2) | 388 | 9.7 [8.6, 11.0] | +1.8 | 16.4 | - | - |
| G/ip | T2(C1) | 388 | 8.4 [7.1, 9.6] | +3.1 | 12.1 | - | - |
| G/ip | T2(C2) | 388 | 8.7 [7.6, 9.8] | +0.1 | 11.5 | - | - |
| G/v3b | R0 | 388 | 12.0 [10.9, 14.1] | +9.3 | 20.7 | - | +2.84 [+1.04, +4.67] |
| G/v3b | C2 | 388 | 9.2 [7.8, 11.3] | +4.7 | 17.9 | -2.84 [-4.67, -1.04] | - |
| G/v3b | C1 | 388 | 10.4 [8.6, 12.6] | +7.3 | 18.8 | -1.66 [-3.56, +0.12] | +1.18 [-0.39, +2.44] |
| G/v3b | T(C1) | 388 | 10.4 [8.6, 12.6] | +7.3 | 18.8 | - | - |
| G/v3b | T(C2) | 388 | 9.2 [7.8, 11.3] | +4.7 | 17.9 | - | - |
| G/v3b | T2(C1) | 388 | 9.3 [7.7, 11.1] | +5.3 | 14.5 | - | - |
| G/v3b | T2(C2) | 388 | 8.4 [7.0, 9.5] | +3.6 | 13.3 | - | - |
| G/val | R0 | 95 | 6.5 [5.0, 7.9] | +2.5 | 7.7 | - | -0.40 [-2.56, +1.42] |
| G/val | C2 | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | +0.40 [-1.42, +2.56] | - |
| G/val | C1 | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | -1.79 [-3.49, +0.26] | -2.19 [-3.36, -1.20] |
| G/val | T(C1) | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | - | - |
| G/val | T(C2) | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | - | - |
| G/val | T2(C1) | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | - | - |
| G/val | T2(C2) | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | - | - |

**Per-plate totals of K on the validation plates (all kept chain items of a plate; the sealed plates are totalled at the HOLD step only)**

| arm | plates | median per-plate total APE, scene clusters | signed median | mean APE | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|
| R0 | 95 | 6.2 [4.4, 7.4] | +1.4 | 7.6 | - | -1.22 [-3.25, +0.44] |
| C2 | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | +1.22 [-0.44, +3.25] | - |
| C1 | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | -0.93 [-2.72, +1.37] | -2.14 [-3.27, -0.99] |
| T(C1) | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | - | - |
| T(C2) | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | - | - |
| T2(C1) | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | - | - |
| T2(C2) | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | - | - |

**Plates that hold at least one affected item (G; per-plate total over the scored items of the plate; APE in percent, x -> t over those plates)**

| arm | cell | plates with an affected item | median APE of the plate total x -> t | mean x -> t | plates where the APE falls | plates where the APE rises |
|---|---|---|---|---|---|---|
| T2(C1) | G/ip | 62 | 23.8 -> 11.2 | 46.0 -> 14.6 | 52 | 10 |
| T2(C1) | G/v3b | 62 | 28.1 -> 14.2 | 45.8 -> 19.1 | 51 | 11 |
| T2(C1) | G/T0_ip | 62 | 28.6 -> 14.1 | 51.7 -> 16.5 | 54 | 8 |
| T2(C2) | G/ip | 62 | 22.5 -> 10.7 | 44.1 -> 13.4 | 50 | 12 |
| T2(C2) | G/v3b | 62 | 25.3 -> 12.0 | 46.4 -> 17.4 | 51 | 11 |
| T2(C2) | G/T0_ip | 62 | 25.2 -> 11.5 | 47.9 -> 14.8 | 51 | 11 |
<!-- end: thin_plates -->

<!-- block: thin_readouts -->
**Read-out variants (no decision; x = the base arm of the arm, t = the arm; APE in percent; the variants are defined in `0.3`, A1 and section 2.1; the `true` variants exist on K only)**

| arm | cell | affected items | median APE of the affected items x -> t | median APE over all FIT items x -> t | mean APE over all FIT items x -> t | affected items worse by more than 10 points |
|---|---|---|---|---|---|---|
| T_cap(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_cap(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_cap(C1) | K/ip | 5 | 152.8 -> 47.4 | 17.00 -> 17.00 | 38.12 -> 37.57 | 2 |
| T_cap(C1) | K/v3b | 3 | 147.4 -> 58.0 | 21.26 -> 21.26 | 43.05 -> 42.78 | 1 |
| T_cap(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_cap(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_cap(C2) | K/ip | 5 | 154.0 -> 47.4 | 15.08 -> 15.08 | 37.31 -> 36.73 | 2 |
| T_cap(C2) | K/v3b | 3 | 207.7 -> 58.0 | 19.01 -> 19.04 | 42.38 -> 41.96 | 1 |
| T_one(C1) | G/ip | 75 | 168.9 -> 27.8 | 12.17 -> 11.41 | 28.09 -> 16.76 | 5 |
| T_one(C1) | G/v3b | 75 | 156.8 -> 29.3 | 14.10 -> 13.35 | 29.71 -> 18.87 | 6 |
| T_one(C1) | K/ip | 69 | 149.6 -> 27.4 | 17.00 -> 16.32 | 38.12 -> 25.02 | 14 |
| T_one(C1) | K/v3b | 63 | 162.5 -> 17.6 | 21.26 -> 19.52 | 43.05 -> 28.42 | 13 |
| T_one(C2) | G/ip | 75 | 168.4 -> 27.8 | 12.49 -> 11.63 | 27.27 -> 15.90 | 4 |
| T_one(C2) | G/v3b | 75 | 186.7 -> 29.3 | 12.70 -> 12.25 | 29.14 -> 17.58 | 7 |
| T_one(C2) | K/ip | 69 | 154.0 -> 27.4 | 15.08 -> 14.39 | 37.31 -> 24.10 | 14 |
| T_one(C2) | K/v3b | 63 | 190.0 -> 17.6 | 19.01 -> 17.35 | 42.38 -> 27.11 | 12 |
| T_flat(C1) | G/ip | 73 | 166.4 -> 26.3 | 12.17 -> 11.27 | 28.09 -> 17.53 | 4 |
| T_flat(C1) | G/v3b | 72 | 154.2 -> 28.0 | 14.10 -> 13.25 | 29.71 -> 20.06 | 6 |
| T_flat(C1) | K/ip | 64 | 151.2 -> 25.5 | 17.00 -> 15.97 | 38.12 -> 26.36 | 11 |
| T_flat(C1) | K/v3b | 57 | 169.4 -> 13.5 | 21.26 -> 19.52 | 43.05 -> 29.69 | 9 |
| T_flat(C2) | G/ip | 73 | 168.1 -> 26.3 | 12.49 -> 11.55 | 27.27 -> 16.63 | 4 |
| T_flat(C2) | G/v3b | 72 | 162.4 -> 28.0 | 12.70 -> 12.17 | 29.14 -> 18.74 | 7 |
| T_flat(C2) | K/ip | 64 | 155.5 -> 25.5 | 15.08 -> 14.31 | 37.31 -> 25.44 | 11 |
| T_flat(C2) | K/v3b | 57 | 191.4 -> 13.5 | 19.01 -> 17.32 | 42.38 -> 28.37 | 9 |
| T_any(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_any(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_any(C1) | K/ip | 16 | 61.3 -> 56.6 | 17.00 -> 17.05 | 38.12 -> 37.37 | 7 |
| T_any(C1) | K/v3b | 13 | 18.9 -> 46.3 | 21.26 -> 21.60 | 43.05 -> 42.62 | 7 |
| T_any(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_any(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_any(C2) | K/ip | 16 | 70.5 -> 56.6 | 15.08 -> 15.09 | 37.31 -> 36.43 | 7 |
| T_any(C2) | K/v3b | 13 | 28.5 -> 46.3 | 19.01 -> 19.23 | 42.38 -> 41.64 | 7 |
| T_nosize(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_nosize(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_nosize(C1) | K/ip | 5 | 152.8 -> 28.5 | 17.00 -> 17.00 | 38.12 -> 37.53 | 2 |
| T_nosize(C1) | K/v3b | 3 | 147.4 -> 22.1 | 21.26 -> 21.26 | 43.05 -> 42.71 | 1 |
| T_nosize(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_nosize(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_nosize(C2) | K/ip | 5 | 154.0 -> 28.5 | 15.08 -> 15.08 | 37.31 -> 36.70 | 2 |
| T_nosize(C2) | K/v3b | 3 | 207.7 -> 22.1 | 19.01 -> 19.01 | 42.38 -> 41.88 | 1 |
| T2_nosize(C1) | G/ip | 75 | 168.9 -> 25.2 | 12.17 -> 11.24 | 28.09 -> 16.65 | 4 |
| T2_nosize(C1) | G/v3b | 75 | 156.8 -> 26.9 | 14.10 -> 13.23 | 29.71 -> 18.75 | 6 |
| T2_nosize(C1) | K/ip | 56 | 179.8 -> 22.8 | 17.00 -> 15.76 | 38.12 -> 24.90 | 7 |
| T2_nosize(C1) | K/v3b | 51 | 207.6 -> 12.7 | 21.26 -> 19.31 | 43.05 -> 28.35 | 5 |
| T2_nosize(C2) | G/ip | 75 | 168.4 -> 25.2 | 12.49 -> 11.49 | 27.27 -> 15.78 | 4 |
| T2_nosize(C2) | G/v3b | 75 | 186.7 -> 26.9 | 12.70 -> 12.04 | 29.14 -> 17.46 | 7 |
| T2_nosize(C2) | K/ip | 56 | 174.8 -> 22.8 | 15.08 -> 14.24 | 37.31 -> 24.09 | 7 |
| T2_nosize(C2) | K/v3b | 51 | 216.6 -> 12.7 | 19.01 -> 17.20 | 42.38 -> 27.18 | 5 |
| T_true(C1) | K/ip | 0 | - -> - | 17.00 -> 17.00 | 38.12 -> 38.12 | 0 |
| T_true(C1) | K/v3b | 0 | - -> - | 21.26 -> 21.26 | 43.05 -> 43.05 | 0 |
| T_true(C2) | K/ip | 0 | - -> - | 15.08 -> 15.08 | 37.31 -> 37.31 | 0 |
| T_true(C2) | K/v3b | 0 | - -> - | 19.01 -> 19.01 | 42.38 -> 42.38 | 0 |
| T2_true(C1) | K/ip | 72 | 163.9 -> 24.9 | 17.00 -> 15.39 | 38.12 -> 22.48 | 4 |
| T2_true(C1) | K/v3b | 72 | 160.2 -> 25.9 | 21.26 -> 19.26 | 43.05 -> 26.84 | 5 |
| T2_true(C2) | K/ip | 72 | 165.3 -> 24.9 | 15.08 -> 13.94 | 37.31 -> 21.35 | 4 |
| T2_true(C2) | K/v3b | 72 | 173.6 -> 25.9 | 19.01 -> 16.78 | 42.38 -> 25.30 | 5 |

**Validation plates: affected items per arm and read-out variant**

| arm | G/val | K/val |
|---|---|---|
| T(C1) | 0 | 0 |
| T(C2) | 0 | 0 |
| T2(C1) | 0 | 0 |
| T2(C2) | 0 | 0 |
| T_cap(C1) | 0 | 0 |
| T_cap(C2) | 0 | 0 |
| T_one(C1) | 0 | 0 |
| T_one(C2) | 0 | 0 |
| T_flat(C1) | 0 | 0 |
| T_flat(C2) | 0 | 0 |
| T_any(C1) | 0 | 0 |
| T_any(C2) | 0 | 0 |
| T_nosize(C1) | 0 | 0 |
| T_nosize(C2) | 0 | 0 |
| T2_nosize(C1) | 0 | 0 |
| T2_nosize(C2) | 0 | 0 |
| T_true(C1) | - | 0 |
| T_true(C2) | - | 0 |
| T2_true(C1) | - | 0 |
| T2_true(C2) | - | 0 |
<!-- end: thin_readouts -->

<!-- block: thin_expectations -->
**(c) G: median APE of the chips under the arm on the base C2, per sensor model (percent)**

| arm | G/ip | G/v3b | range | verdict |
|---|---|---|---|---|
| T(C2) | 168.4 | 186.7 | 10 to 35 | FAILED |
| T2(C2) | 26.4 | 29.0 | 10 to 35 | HELD |

**(d) K: the found true chips and the affected items, per sensor model (for T the first part reads the share of found true chips whose chain name is in S, at least 80 %; for T2 it reads the share that carry the name `tortilla chips`, between 50 and 75 %; the second part reads the share of the affected FIT items that are not chips by truth, at most 15 %)**

| arm family | sensor | found true chips | share named in S (T) or S2 (T2) | share named `tortilla chips` | first part | affected items | share not chips by truth | second part |
|---|---|---|---|---|---|---|---|---|
| T | ip | 74 | 4.1 % | 66.2 % | FAILED | 5 | 40.0 % | FAILED |
| T | v3b | 74 | 2.7 % | 62.2 % | FAILED | 3 | 33.3 % | FAILED |
| T2 | ip | 74 | 70.3 % | 66.2 % | HELD | 52 | 3.8 % | HELD |
| T2 | v3b | 74 | 64.9 % | 62.2 % | HELD | 47 | 2.1 % | HELD |

**(e) both arms of the family hold by `0.6` and the mean and median APE over all FIT items of K fall (base minus arm, points)**

| arm family | base | sensor | the arm holds by `0.6` | fall of the mean | range | fall of the median | range | verdict |
|---|---|---|---|---|---|---|---|---|
| T | C1 | ip | no | +0.59 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C1 | v3b | no | +0.34 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C2 | ip | no | +0.61 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C2 | v3b | no | +0.50 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T2 | C1 | ip | yes | +11.73 | 4.0 to 14.0 | +1.23 | 0.3 to 2.0 | HELD |
| T2 | C1 | v3b | yes | +13.27 | 4.0 to 14.0 | +1.95 | 0.3 to 2.0 | HELD |
| T2 | C2 | ip | yes | +11.74 | 4.0 to 14.0 | +0.84 | 0.3 to 2.0 | HELD |
| T2 | C2 | v3b | yes | +13.77 | 4.0 to 14.0 | +1.81 | 0.3 to 2.0 | HELD |

**(f) validation: affected items (G and K, each base arm)**

| arm family | affected items | limit | verdict |
|---|---|---|---|
| T | C1/G 0, C1/K 0, C2/G 0, C2/K 0 | 3 | HELD |
| T2 | C1/G 0, C1/K 0, C2/G 0, C2/K 0 | 3 | HELD |

**All expectations, as judged from the record**

| arm family | (c) | (d) | (e) | (f) | (g) |
|---|---|---|---|---|---|
| T | FAILED | FAILED | FAILED | HELD | pending: judged at the HOLD step |
| T2 | HELD | HELD | HELD | HELD | pending: judged at the HOLD step |
<!-- end: thin_expectations -->

<!-- block: thin_decision -->
**The decision record `decision4.json` (first committed in f725f671bd65; `score4.json` in f725f671bd65; `identity4.json` in 9b8d272d23fd)**

The record was made from the files below (sha256 as recorded) with B = 10000 and the declared seeds (scene clusters 20261205, family units 20261204), on the planner's part of 20547 bytes.

| file of `results/fullplates/thin/` | sha256 |
|---|---|
| score4.json | e62029c07223fce6cb1ca1d0e1863adf2a8d97c3d87f8743a53f8a79e8828dba |
| identity4.json | 7663f7a6bc018947549916285e7d0915fbe9e65a92c994f5621f2a4efc31c3e3 |
| rows_thin.csv.gz | 90755883c513a24e7122fda4c46055cce8642216cac9f40d549c95c2c35bedaa |
| cells4.csv | a4df897040363fb975cbefb752ddb18cdf08edb50e9ae57cba63a6d6c456a504 |
| overall4_G.csv | 4b0d204b9cfd677147f9563870a999659548cbe11fff1baade57ad717e05871e |
| overall4_K.csv | 4eb4b544c64d1f3628e7c47794ca8fb6710837d01350a09bf83f4c42bf68e4a1 |

Code of the scoring stage: git head 9b8d272d23fd, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no. Code of the decision stage: git head 6dba3c09ad9b, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no. Code of the identity gate: git head 44e7c8ed0a13, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no.

- T(C1) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 1); it may not be offered as a primary arm before the HOLD step.
- T(C2) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.
- T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step.
- T2(C2) holds by `0.6`; it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.

The HOLD second gate and expectation (g) are not part of this record; they are judged at the HOLD step, once, after this record and this document are committed.
<!-- end: thin_decision -->

<!-- block: thin_hold_outcome -->
**HOLD, once (families not used for the design; fifth use of these rows; code git head aea35d49c312; B = 10000). The second gate and expectation (g) for the four arms**

| arm | holds by 0.6 | meets stage 2's five conditions | K/ip: mean APE of all HOLD items, base -> arm | K/v3b: mean APE, base -> arm | second gate triggered | share of the HOLD items affected, K/ip / K/v3b | (g) | offered as a primary arm: final |
|---|---|---|---|---|---|---|---|---|
| T(C1) | no | no | 28.67 -> 28.36 | 30.01 -> 29.75 | no | 0.4 % / 0.4 % | HELD | no |
| T(C2) | no | no | 28.43 -> 28.13 | 29.51 -> 29.24 | no | 0.4 % / 0.4 % | HELD | no |
| T2(C1) | yes | yes | 28.67 -> 28.36 | 30.01 -> 29.75 | no | 0.4 % / 0.4 % | HELD | yes |
| T2(C2) | yes | no | 28.43 -> 28.13 | 29.51 -> 29.24 | no | 0.4 % / 0.4 % | HELD | no |

- T(C1): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).
- T(C2): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).
- T2(C1): the second gate is not triggered; expectation (g) HELD; the arm may be offered as a primary arm (final).
- T2(C2): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).

**Every expectation of `0.8` and A3, from the decision record and the HOLD record ((g) per arm)**

- T: (c) FAILED, (d) FAILED, (e) FAILED, (f) HELD, (g) T(C1) HELD, T(C2) HELD.
- T2: (c) HELD, (d) HELD, (e) HELD, (f) HELD, (g) T2(C1) HELD, T2(C2) HELD.
- (a) and (b) are judged from the table alone (docs/FULL_PLATES_THIN.md section 1.7): (a) FAILED, (b) HELD.

The second gate is triggered when, under either sensor model, the mean APE over all HOLD items of K (found and missed) of the arm is larger than that of its base by more than 1e-9; expectation (g) is held when under both sensor models the share of affected HOLD items is below 5 % and the second gate is not triggered.

Limit of every report of T and T2: the benefit rests on one food family of one simulator (the chips of a few scanned meshes); the thickness is the general knowledge of two language models, not a measurement; no real scan of a thin food exists in the project; the second sealed set shares its meshes and families with the first (declaration, `0.9`).
<!-- end: thin_hold_outcome -->

<!-- block: thin_hold_cells -->
**HOLD items per cell (families not used for the design; fifth use of these rows)**

| cell | HOLD items | found | plates | family units |
|---|---|---|---|---|
| G/ip | 513 | 513 | 243 | 11 |
| G/v3b | 512 | 512 | 243 | 11 |
| K/ip | 514 | 513 | 243 | 11 |
| K/v3b | 514 | 512 | 243 | 11 |

**The four arms on the HOLD items: affected items, items worse by more than 10 points, medians and means before and after (APE in percent, x -> t; x = the base arm of the arm; the all-items columns include the missed items)**

| arm | cell | items | found | affected | share of the items | affected and worse by more than 10 points | share of the affected | median APE, all items x -> t | mean APE, all items x -> t | median APE, affected x -> t | mean APE, affected x -> t |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.86 -> 13.86 | 29.04 -> 29.04 | - -> - | - -> - |
| T(C1) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.74 -> 13.74 | 28.56 -> 28.56 | - -> - | - -> - |
| T(C1) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 13.87 -> 13.87 | 28.67 -> 28.36 | 149.1 -> 68.4 | 149.1 -> 68.4 |
| T(C1) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 15.29 -> 15.29 | 30.01 -> 29.75 | 135.3 -> 69.9 | 135.3 -> 69.9 |
| T(C2) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.69 -> 13.69 | 28.55 -> 28.55 | - -> - | - -> - |
| T(C2) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.13 -> 13.13 | 28.33 -> 28.33 | - -> - | - -> - |
| T(C2) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 14.08 -> 14.08 | 28.43 -> 28.13 | 145.5 -> 68.4 | 145.5 -> 68.4 |
| T(C2) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 14.82 -> 14.82 | 29.51 -> 29.24 | 138.5 -> 69.9 | 138.5 -> 69.9 |
| T2(C1) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.86 -> 13.86 | 29.04 -> 29.04 | - -> - | - -> - |
| T2(C1) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.74 -> 13.74 | 28.56 -> 28.56 | - -> - | - -> - |
| T2(C1) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 13.87 -> 13.87 | 28.67 -> 28.36 | 149.1 -> 68.4 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 15.29 -> 15.29 | 30.01 -> 29.75 | 135.3 -> 69.9 | 135.3 -> 69.9 |
| T2(C2) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.69 -> 13.69 | 28.55 -> 28.55 | - -> - | - -> - |
| T2(C2) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.13 -> 13.13 | 28.33 -> 28.33 | - -> - | - -> - |
| T2(C2) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 14.08 -> 14.08 | 28.43 -> 28.13 | 145.5 -> 68.4 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 14.82 -> 14.82 | 29.51 -> 29.24 | 138.5 -> 69.9 | 138.5 -> 69.9 |

**Read-out variants on the HOLD items: affected items (share of the items)**

| arm | G/ip | G/v3b | K/ip | K/v3b |
|---|---|---|---|---|
| T_cap(C1) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_cap(C2) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_one(C1) | 0 (0.0 %) | 0 (0.0 %) | 5 (1.0 %) | 4 (0.8 %) |
| T_one(C2) | 0 (0.0 %) | 0 (0.0 %) | 5 (1.0 %) | 4 (0.8 %) |
| T_flat(C1) | 0 (0.0 %) | 0 (0.0 %) | 15 (2.9 %) | 16 (3.1 %) |
| T_flat(C2) | 0 (0.0 %) | 0 (0.0 %) | 15 (2.9 %) | 16 (3.1 %) |
| T_any(C1) | 0 (0.0 %) | 0 (0.0 %) | 4 (0.8 %) | 3 (0.6 %) |
| T_any(C2) | 0 (0.0 %) | 0 (0.0 %) | 4 (0.8 %) | 3 (0.6 %) |
| T_nosize(C1) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_nosize(C2) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T2_nosize(C1) | 0 (0.0 %) | 0 (0.0 %) | 3 (0.6 %) | 3 (0.6 %) |
| T2_nosize(C2) | 0 (0.0 %) | 0 (0.0 %) | 3 (0.6 %) | 3 (0.6 %) |
| T_true(C1) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T_true(C2) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T2_true(C1) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T2_true(C2) | - | - | 0 (0.0 %) | 0 (0.0 %) |
<!-- end: thin_hold_cells -->

<!-- block: thin_hold_affected -->
**Affected HOLD items by true family unit (APE in percent, x -> t, median of the affected items)**

| arm | cell | family unit | affected items | median APE x -> t |
|---|---|---|---|---|
| T(C1) | K/ip | French_Fry | 2 | 149.1 -> 68.4 |
| T(C1) | K/v3b | French_Fry | 2 | 135.3 -> 69.9 |
| T(C2) | K/ip | French_Fry | 2 | 145.5 -> 68.4 |
| T(C2) | K/v3b | French_Fry | 2 | 138.5 -> 69.9 |
| T2(C1) | K/ip | French_Fry | 2 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | French_Fry | 2 | 135.3 -> 69.9 |
| T2(C2) | K/ip | French_Fry | 2 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | French_Fry | 2 | 138.5 -> 69.9 |

**Affected HOLD items of K by the chain's name and the matched item's true name**

| arm | cell | chain's name | true name | affected items | median APE x -> t |
|---|---|---|---|---|---|
| T(C1) | K/ip | potato chips | french fry | 2 | 149.1 -> 68.4 |
| T(C1) | K/v3b | potato chips | french fry | 2 | 135.3 -> 69.9 |
| T(C2) | K/ip | potato chips | french fry | 2 | 145.5 -> 68.4 |
| T(C2) | K/v3b | potato chips | french fry | 2 | 138.5 -> 69.9 |
| T2(C1) | K/ip | potato chips | french fry | 2 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | potato chips | french fry | 2 | 135.3 -> 69.9 |
| T2(C2) | K/ip | potato chips | french fry | 2 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | potato chips | french fry | 2 | 138.5 -> 69.9 |
<!-- end: thin_hold_affected -->

<!-- block: thin_hold_plates -->
**Per-plate totals of the first sealed set over ALL items of a plate (the HOLD items enter; APE in percent; K: every kept chain item, an extra capped by its own name; the table of every plate is `hold4_plates.csv`)**

| cell | arm | plates | median per-plate total APE | mean | signed median | plates with an affected item | median APE of those plates x -> t | extras | missed items |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | R0 | 285 | 15.12 | 19.19 | +14.28 | - | - -> - | - | - |
| G/ip | C2 | 285 | 8.81 | 12.97 | +4.70 | - | - -> - | - | - |
| G/ip | C1 | 285 | 9.35 | 14.45 | +7.94 | - | - -> - | - | - |
| G/ip | T(C1) | 285 | 9.35 | 14.45 | +7.94 | 0 | - -> - | - | - |
| G/ip | T(C2) | 285 | 8.81 | 12.97 | +4.70 | 0 | - -> - | - | - |
| G/ip | T2(C1) | 285 | 8.57 | 12.67 | +6.60 | 62 | 17.6 -> 9.7 | - | - |
| G/ip | T2(C2) | 285 | 7.62 | 11.39 | +3.20 | 62 | 14.7 -> 8.5 | - | - |
| G/v3b | R0 | 285 | 14.27 | 19.45 | +11.21 | - | - -> - | - | - |
| G/v3b | C2 | 285 | 10.36 | 15.35 | +8.15 | - | - -> - | - | - |
| G/v3b | C1 | 285 | 11.16 | 16.79 | +8.70 | - | - -> - | - | - |
| G/v3b | T(C1) | 285 | 11.16 | 16.79 | +8.70 | 0 | - -> - | - | - |
| G/v3b | T(C2) | 285 | 10.36 | 15.35 | +8.15 | 0 | - -> - | - | - |
| G/v3b | T2(C1) | 285 | 10.11 | 15.05 | +7.27 | 62 | 26.1 -> 17.1 | - | - |
| G/v3b | T2(C2) | 285 | 8.85 | 13.53 | +6.82 | 62 | 22.4 -> 12.4 | - | - |
| K/ip | R0 | 285 | 14.07 | 17.69 | +12.49 | - | - -> - | 113 | 2 |
| K/ip | C2 | 285 | 8.97 | 12.74 | +3.25 | - | - -> - | 113 | 2 |
| K/ip | C1 | 285 | 9.10 | 13.70 | +6.85 | - | - -> - | 113 | 2 |
| K/ip | T(C1) | 285 | 9.01 | 13.39 | +6.42 | 7 | 29.7 -> 13.0 | 113 | 2 |
| K/ip | T(C2) | 285 | 9.02 | 12.50 | +2.63 | 7 | 25.7 -> 13.7 | 113 | 2 |
| K/ip | T2(C1) | 285 | 8.24 | 12.47 | +5.08 | 47 | 12.0 -> 8.2 | 113 | 2 |
| K/ip | T2(C2) | 285 | 8.09 | 11.66 | +1.57 | 47 | 11.9 -> 7.3 | 113 | 2 |
| K/v3b | R0 | 285 | 14.82 | 20.35 | +11.88 | - | - -> - | 106 | 6 |
| K/v3b | C2 | 285 | 11.34 | 16.38 | +8.69 | - | - -> - | 106 | 6 |
| K/v3b | C1 | 285 | 11.91 | 18.04 | +9.64 | - | - -> - | 106 | 6 |
| K/v3b | T(C1) | 285 | 11.42 | 17.83 | +9.53 | 5 | 34.1 -> 9.4 | 106 | 6 |
| K/v3b | T(C2) | 285 | 10.94 | 16.19 | +8.44 | 5 | 32.7 -> 10.2 | 106 | 6 |
| K/v3b | T2(C1) | 285 | 10.67 | 16.46 | +9.26 | 44 | 27.6 -> 17.4 | 106 | 6 |
| K/v3b | T2(C2) | 285 | 10.02 | 14.74 | +6.86 | 43 | 24.9 -> 13.4 | 106 | 6 |
<!-- end: thin_hold_plates -->

<!-- block: thin_records -->
**Mutation records (one-line deliberate defects of a module; a mutant is caught when a test fails)**

| module against its tests | mutants | caught | missed | undecided | module sha256 at the run |
|---|---|---|---|---|---|
| `pipeline/eval/fullplates_thin.py` against `pipeline/tests/test_fullplates_thin.py` | 83 | 83 | none | none | f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd |
| `pipeline/tools/thin_arm_doc.py` against `pipeline/tests/test_thin_arm_doc.py` | 71 | 71 | none | none | c1e6e184802d286744a0fe1f6ae85644a35380c4345592b4823a826a4715ab6e |

Run times: scoring stage 123.1 s, HOLD stage 15.3 s.
<!-- end: thin_records -->
