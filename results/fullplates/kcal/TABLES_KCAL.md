# Generated tables of docs/FULL_PLATES_KCAL.md (eval.fullplates_kcal; every number of the document after the declaration is in one of these blocks)

<!-- block: kcal5_sources -->
Run JSON files used (the chain's final run files of arm FROZEN1; the validation files from the committed `results/frozen/val/runs_json.tar.gz`, the files of the two roots of the first sealed set copied from the university cluster, the run tree of the first sealed test, JSON files of that one level only; none of them is in git, their sha256 lists are):

| root | run files | list | sha256 of the list (first 16 characters) |
|---|---|---|---|
| validation plates (iphone_v2) | 95 | `runs_sha256_val.txt` | 0c0548444da830ba |
| first sealed set, iphone_v2 | 285 | `runs_sha256_main.txt` | 4fa5b9a3e272a19b |
| first sealed set, lidar_v3b nominal | 285 | `runs_sha256_v3b_nom.txt` | 6a75a71b3e3c7ba1 |

Derived tables (committed; the plates of order step 1; the other plates of the first sealed set are written only for order step 2):

| file | rows | sha256 (first 16 characters) |
|---|---|---|
| kept_fit.csv.gz | 731 | 27733b5b4fe5f02f |
| scored_fit.csv.gz | 679 | dedeaa6e1b873849 |
| plates_fit.csv | 179 | f8f9d09afc9f5da8 |
| kept_holdplates.csv.gz | 2289 | c4e65af1804f4b3e |
| scored_holdplates.csv.gz | 2120 | f6af396fece58537 |
| plates_holdplates.csv | 486 | 64435f3e1b9184ee |

Order step 1 population:

| root | plates | kcal_pop plates | kept items | scored items |
|---|---|---|---|---|
| val | 95 | 55 | 391 | 381 |
| main | 42 | 27 | 168 | 149 |
| v3b_nom | 42 | 27 | 172 | 149 |
<!-- end: kcal5_sources -->

<!-- block: kcal5_identity -->
Identity gate (0.3), recorded in `identity5.json`, run on the committed code (git head ad0e85d8f65c); over all plates of every root, compared only with the published numbers.  **Passed: True** (declared points: True; joins: True).

| root | point 1: JSON kcal of the row item = published pred_kcal (1e-9) | point 2: 100 (sum of kept kcal / sum of true_kcal - 1) = published tot_k_sgn and its absolute value tot_k_ape (1e-6) | point 3: median tot_k_ape over the kcal_pop plates | result |
|---|---|---|---|---|
| validation plates (iphone_v2) | 381 rows, 0 not equal, largest relative deviation 0.0e+00 | 95 plates, 0 not equal, largest relative deviation 5.0e-14 | median 26.287 over 55 plates (no printed value declared) | passed |
| first sealed set, iphone_v2 | 1207 rows, 0 not equal, largest relative deviation 0.0e+00 | 278 plates, 0 not equal, largest relative deviation 2.5e-14 | median 23.350 over 98 plates; printed 23.3: equal | passed |
| first sealed set, lidar_v3b nominal | 1203 rows, 0 not equal, largest relative deviation 0.0e+00 | 278 plates, 0 not equal, largest relative deviation 4.1e-14 | median 20.281 over 98 plates (no printed value declared) | passed |

What the points assume about the joins (checked, not part of 0.3):

| root | kept items | kept items without a partner | volume_pipeline_ml = v_stock, volume_ml = volume_pipeline_ml: failures | envelope = v_env: failures | footprint: failures | kept items per plate = published n_items: failures | items that are no row = published extras + absorbed: failures | names = stage 2's three-volume rows: failures | run status | result |
|---|---|---|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 391 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 94, "partial": 1} | passed |
| first sealed set, iphone_v2 | 1320 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 276, "partial": 9} | passed |
| first sealed set, lidar_v3b nominal | 1309 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 275, "partial": 10} | passed |

R0 reproduces the two terms of docs/CONFIRM_ANATOMY.md section 4 (this module's value / the committed value of results/confirm_anatomy; medians over the kcal_pop plates):

| root | plates | V, volume term | R, calories-per-mL term | per-plate APE with exact calories per mL (path E at R0) | result |
|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | +0.412593 / +0.412593 | -21.844886 / -21.844886 | 7.522797 / 7.522797 | reproduced |
| first sealed set, iphone_v2 | 98 | +10.152352 / +10.152352 | -7.336204 / -7.336204 | 14.605981 / 14.605981 | reproduced |
| first sealed set, lidar_v3b nominal | 98 | +7.643959 | -7.127950 | 11.445198 | no committed reference (CONFIRM_ANATOMY has no such set) |
<!-- end: kcal5_identity -->

<!-- block: kcal5_prop -->
Data checks of 0.4 over the kept items of order step 1 (validation and the plates of the first sealed set without an item of a HOLD family; recorded in `prop5.json`).  The pipeline's pricing function (`foodscan.main._price`) was run on every kept item under a guard that refuses every model call, with the root's published cache.

(1) The pricing function on the items: mass rules, reproduction of the chain's kcal at the item's own mass volume, and exact proportionality in its own volume input (kcal at half and twice the mass volume).

| root | kept items | kcal present | kcal absent | kcal present, v_stock not above 0 | mass rule of the priced items | function = chain kcal (1e-9) | function proportional in its mass volume (1e-9) | cache misses |
|---|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 391 | 388 | 3 | 0 | {"solid_material": 112, "envelope_bulk": 276} | 388 of 388 | 388 of 388 | kiwifruit |
| first sealed set, iphone_v2 | 168 | 167 | 1 | 0 | {"solid_material": 9, "envelope_bulk": 158} | 167 of 167 | 167 of 167 | none |
| first sealed set, lidar_v3b nominal | 172 | 170 | 2 | 0 | {"solid_material": 10, "envelope_bulk": 160} | 170 of 170 | 170 of 170 | none |

(2) The volume the pricing function takes (`mass_volume_ml`) over the volume the chain reports (`v_stock`), items with kcal present and v_stock above 0, by gate path:

| root | gate path | items | minimum | median | maximum | items with a factor other than 1 | distinct factors |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | carve | 286 | 1.000 | 1.000 | 1.280 | 80 | 2 |
| validation plates (iphone_v2) | plane | 102 | 1.115 | 1.198 | 2.000 | 102 | 97 |
| first sealed set, iphone_v2 | carve | 109 | 1.000 | 1.000 | 1.280 | 7 | 2 |
| first sealed set, iphone_v2 | plane | 58 | 1.122 | 1.234 | 2.000 | 58 | 56 |
| first sealed set, lidar_v3b nominal | carve | 98 | 1.000 | 1.000 | 1.280 | 8 | 2 |
| first sealed set, lidar_v3b nominal | plane | 72 | 1.107 | 1.209 | 2.000 | 72 | 70 |

(3) kcal / v_stock per name within a root (a name with two items or more; deviating = relative spread (max - min) / min above 1e-09), and the same for kcal / mass volume:

| root | names with 2 items or more | names whose kcal / v_stock deviates | largest relative spread | names whose kcal / mass volume deviates | largest relative spread |
|---|---|---|---|---|---|
| validation plates (iphone_v2) | 32 | 25 | 1.000 | 0 | 0.000 |
| first sealed set, iphone_v2 | 32 | 24 | 1.000 | 0 | 0.000 |
| first sealed set, lidar_v3b nominal | 31 | 25 | 1.000 | 0 | 0.000 |

(4) The formula kcal * V_X / v_stock against the pipeline's function at the mass volume mass_volume * V_X / v_stock (items with kcal present, v_stock and V_X above 0), per arm:

| root | arm | items | equal (1e-9) | largest relative difference |
|---|---|---|---|---|
| validation plates (iphone_v2) | CV | 388 | 388 | 4.1e-16 |
| validation plates (iphone_v2) | C2 | 388 | 388 | 3.9e-16 |
| validation plates (iphone_v2) | C1 | 388 | 388 | 4.5e-16 |
| validation plates (iphone_v2) | T2(C1) | 388 | 388 | 4.5e-16 |
| validation plates (iphone_v2) | T2(C2) | 388 | 388 | 3.9e-16 |
| first sealed set, iphone_v2 | CV | 165 | 165 | 3.1e-16 |
| first sealed set, iphone_v2 | C2 | 167 | 167 | 4.0e-16 |
| first sealed set, iphone_v2 | C1 | 167 | 167 | 4.1e-16 |
| first sealed set, iphone_v2 | T2(C1) | 167 | 167 | 4.1e-16 |
| first sealed set, iphone_v2 | T2(C2) | 167 | 167 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | CV | 169 | 169 | 4.9e-16 |
| first sealed set, lidar_v3b nominal | C2 | 170 | 170 | 4.1e-16 |
| first sealed set, lidar_v3b nominal | C1 | 170 | 170 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | T2(C1) | 170 | 170 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | T2(C2) | 170 | 170 | 4.1e-16 |

(5) The names whose kcal / v_stock deviates, largest spread first (60 of 74 shown; all of them are in `prop5_names.csv`):

| root | name | items | on carve-path plates | on plane-path plates | kcal per mL, smallest | largest | relative spread | spread of kcal / mass volume | mass volume / v_stock, smallest | largest |
|---|---|---|---|---|---|---|---|---|---|---|
| val | cookie | 42 | 32 | 10 | 2.9520 | 5.9040 | 1.000 | 3.0e-16 | 1.000 | 2.000 |
| v3b_nom | fried chicken | 6 | 3 | 3 | 1.8561 | 3.7123 | 1.000 | 2.4e-16 | 1.000 | 2.000 |
| v3b_nom | chicken piece | 6 | 3 | 3 | 2.7222 | 5.4445 | 1.000 | 1.6e-16 | 1.000 | 2.000 |
| val | fritter | 33 | 25 | 8 | 1.6367 | 3.2735 | 1.000 | 4.1e-16 | 1.000 | 2.000 |
| main | fried chicken | 5 | 2 | 3 | 1.8561 | 3.7123 | 1.000 | 1.2e-16 | 1.000 | 2.000 |
| main | taco | 4 | 2 | 2 | 1.9680 | 3.9360 | 1.000 | 1.1e-16 | 1.000 | 2.000 |
| main | fritter | 19 | 12 | 7 | 1.6367 | 3.2411 | 0.980 | 2.7e-16 | 1.000 | 1.980 |
| main | gyoza | 3 | 1 | 2 | 1.5604 | 2.8950 | 0.855 | 0.0e+00 | 1.000 | 1.855 |
| main | fried cauliflower | 2 | 1 | 1 | 1.1423 | 1.9073 | 0.670 | 0.0e+00 | 1.000 | 1.670 |
| v3b_nom | dumpling | 4 | 0 | 4 | 0.6552 | 1.0734 | 0.638 | 2.1e-16 | 1.210 | 1.983 |
| main | dumpling | 3 | 0 | 3 | 0.6665 | 1.0825 | 0.624 | 0.0e+00 | 1.231 | 2.000 |
| val | meatball | 20 | 13 | 7 | 1.2847 | 1.8336 | 0.427 | 3.5e-16 | 1.000 | 1.427 |
| v3b_nom | fritter | 18 | 11 | 7 | 1.6367 | 2.3097 | 0.411 | 2.7e-16 | 1.000 | 1.411 |
| main | pie slice | 3 | 2 | 1 | 2.3384 | 3.2242 | 0.379 | 0.0e+00 | 1.000 | 1.379 |
| v3b_nom | cake | 2 | 1 | 1 | 1.1869 | 1.6077 | 0.355 | 0.0e+00 | 1.000 | 1.355 |
| v3b_nom | fried chicken chunks | 2 | 1 | 1 | 1.8561 | 2.4985 | 0.346 | 1.2e-16 | 1.000 | 1.346 |
| main | tortilla chips | 11 | 6 | 5 | 0.5192 | 0.6958 | 0.340 | 0.0e+00 | 1.000 | 1.340 |
| main | candy | 6 | 3 | 3 | 4.8520 | 6.3392 | 0.307 | 1.8e-16 | 1.000 | 1.307 |
| v3b_nom | toast | 8 | 6 | 2 | 0.7644 | 0.9803 | 0.282 | 1.5e-16 | 1.000 | 1.282 |
| v3b_nom | tortilla chips | 11 | 7 | 4 | 0.5192 | 0.6624 | 0.276 | 0.0e+00 | 1.000 | 1.276 |
| v3b_nom | livers | 4 | 1 | 3 | 1.0597 | 1.3486 | 0.273 | 2.1e-16 | 1.000 | 1.273 |
| main | potstickers | 4 | 3 | 1 | 1.6176 | 2.0525 | 0.269 | 1.4e-16 | 1.000 | 1.269 |
| val | tomato slice | 36 | 28 | 8 | 0.1370 | 0.1736 | 0.267 | 4.1e-16 | 1.000 | 1.267 |
| v3b_nom | candy | 6 | 3 | 3 | 4.8520 | 6.1468 | 0.267 | 3.7e-16 | 1.000 | 1.267 |
| main | chicken tenders | 2 | 1 | 1 | 2.0040 | 2.5065 | 0.251 | 0.0e+00 | 1.000 | 1.251 |
| main | shrimp | 4 | 1 | 3 | 0.7899 | 0.9856 | 0.248 | 1.4e-16 | 1.000 | 1.248 |
| v3b_nom | shrimp | 4 | 1 | 3 | 0.7899 | 0.9819 | 0.243 | 1.4e-16 | 1.000 | 1.243 |
| main | livers | 2 | 1 | 1 | 1.0597 | 1.3133 | 0.239 | 2.1e-16 | 1.000 | 1.239 |
| val | kiwi sliced | 12 | 9 | 3 | 0.4642 | 0.5746 | 0.238 | 2.4e-16 | 1.000 | 1.238 |
| main | chicken piece | 4 | 3 | 1 | 2.7222 | 3.3617 | 0.235 | 1.6e-16 | 1.000 | 1.235 |
| main | turnover | 2 | 0 | 2 | 1.6216 | 2.0024 | 0.235 | 1.6e-16 | 1.185 | 1.463 |
| val | sliced tomato | 10 | 6 | 4 | 0.1370 | 0.1689 | 0.233 | 2.0e-16 | 1.000 | 1.233 |
| main | cookie bar | 4 | 1 | 3 | 2.9963 | 3.6931 | 0.233 | 1.5e-16 | 1.000 | 1.233 |
| main | chicken nugget | 6 | 5 | 1 | 2.2703 | 2.7878 | 0.228 | 0.0e+00 | 1.000 | 1.228 |
| val | potato patty | 14 | 10 | 4 | 0.5710 | 0.6995 | 0.225 | 3.9e-16 | 1.000 | 1.225 |
| val | egg foo yung | 3 | 1 | 2 | 0.9439 | 1.1510 | 0.219 | 2.4e-16 | 1.000 | 1.219 |
| val | hashbrown | 14 | 13 | 1 | 1.3324 | 1.6245 | 0.219 | 3.3e-16 | 1.000 | 1.219 |
| val | muffin | 5 | 4 | 1 | 1.5000 | 1.8282 | 0.219 | 0.0e+00 | 1.000 | 1.219 |
| v3b_nom | chicken wing | 3 | 1 | 2 | 2.1741 | 2.6481 | 0.218 | 0.0e+00 | 1.000 | 1.218 |
| v3b_nom | taco | 3 | 1 | 2 | 1.9680 | 2.3901 | 0.215 | 0.0e+00 | 1.000 | 1.215 |
| main | bread | 3 | 2 | 1 | 0.7420 | 0.9009 | 0.214 | 1.5e-16 | 1.000 | 1.214 |
| val | raisin | 10 | 9 | 1 | 1.8329 | 2.2234 | 0.213 | 2.4e-16 | 1.000 | 1.213 |
| main | cheese slice | 2 | 1 | 1 | 3.4257 | 4.1463 | 0.210 | 1.3e-16 | 1.000 | 1.210 |
| val | meatballs | 6 | 3 | 3 | 1.2847 | 1.5546 | 0.210 | 3.5e-16 | 1.000 | 1.210 |
| v3b_nom | tempura | 4 | 2 | 2 | 1.0305 | 1.2455 | 0.209 | 2.2e-16 | 1.000 | 1.209 |
| v3b_nom | gyoza | 2 | 1 | 1 | 1.5604 | 1.8804 | 0.205 | 1.4e-16 | 1.000 | 1.205 |
| v3b_nom | cookie bar | 4 | 1 | 3 | 2.9963 | 3.6036 | 0.203 | 1.5e-16 | 1.000 | 1.203 |
| val | potato bread | 2 | 1 | 1 | 0.2604 | 0.3127 | 0.201 | 2.1e-16 | 1.000 | 1.201 |
| main | bread slice | 7 | 4 | 3 | 0.7420 | 0.8908 | 0.201 | 3.0e-16 | 1.000 | 1.201 |
| val | toast | 2 | 1 | 1 | 0.7644 | 0.9175 | 0.200 | 1.5e-16 | 1.000 | 1.200 |
| v3b_nom | chicken nugget | 5 | 4 | 1 | 2.2703 | 2.7248 | 0.200 | 3.9e-16 | 1.000 | 1.200 |
| val | persimmon | 5 | 2 | 3 | 0.4263 | 0.5016 | 0.177 | 1.3e-16 | 1.000 | 1.177 |
| v3b_nom | cheese slice | 2 | 1 | 1 | 3.4257 | 4.0085 | 0.170 | 1.3e-16 | 1.000 | 1.170 |
| val | falafel | 2 | 1 | 1 | 4.1120 | 4.8065 | 0.169 | 0.0e+00 | 1.000 | 1.169 |
| val | bread slice | 10 | 9 | 1 | 0.7420 | 0.8662 | 0.167 | 3.0e-16 | 1.000 | 1.167 |
| v3b_nom | bread slice | 5 | 3 | 2 | 0.7420 | 0.8606 | 0.160 | 3.0e-16 | 1.000 | 1.160 |
| main | crisp | 3 | 2 | 1 | 0.3096 | 0.3583 | 0.157 | 1.8e-16 | 1.000 | 1.157 |
| v3b_nom | crisp | 2 | 1 | 1 | 0.3096 | 0.3579 | 0.156 | 0.0e+00 | 1.000 | 1.156 |
| v3b_nom | bread | 3 | 2 | 1 | 0.7420 | 0.8525 | 0.149 | 1.5e-16 | 1.000 | 1.149 |
| main | cabbage | 3 | 2 | 1 | 0.1585 | 0.1807 | 0.140 | 0.0e+00 | 1.000 | 1.140 |
<!-- end: kcal5_prop -->

<!-- block: step1_plates_K -->
Per-plate calorie error, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**validation plates (iphone_v2)**: 55 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 55 | 26.3 [22.7, 32.4] | -22.7 | 30.4 | 31 | - |
| CV | 55 | 28.6 [23.4, 37.3] | -19.5 | 30.2 | 33 | 2.3 [-3.8, 9.1] |
| C2 | 55 | 28.1 [22.0, 33.8] | -27.5 | 32.0 | 35 | 1.8 [-3.9, 6.7] |
| C1 | 55 | 29.3 [20.6, 33.5] | -26.4 | 31.4 | 36 | 3.0 [-4.5, 5.7] |
| T2(C1) | 55 | 29.3 [20.6, 33.5] | -26.4 | 31.4 | 36 | 3.0 [-4.5, 5.7] |
| T2(C2) | 55 | 28.1 [22.0, 33.8] | -27.5 | 32.0 | 35 | 1.8 [-3.9, 6.7] |

**first sealed set, iphone_v2**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 23.8 [20.7, 32.9] | -12.1 | 31.6 | 30 | - |
| CV | 27 | 23.3 [20.7, 33.8] | -3.3 | 34.9 | 30 | -0.4 [-5.6, 6.2] |
| C2 | 27 | 26.6 [12.2, 32.4] | -12.1 | 29.9 | 33 | 2.9 [-8.7, 7.4] |
| C1 | 27 | 25.7 [14.5, 29.1] | -8.9 | 30.1 | 33 | 2.0 [-6.7, 5.6] |
| T2(C1) | 27 | 25.7 [18.4, 28.1] | -14.5 | 30.6 | 33 | 2.0 [-6.7, 5.2] |
| T2(C2) | 27 | 27.9 [19.0, 31.5] | -12.2 | 30.3 | 33 | 4.2 [-7.6, 7.8] |

**first sealed set, lidar_v3b nominal**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 21.8 [12.0, 32.2] | -2.5 | 27.2 | 44 | - |
| CV | 27 | 24.0 [19.7, 35.8] | +6.6 | 33.5 | 33 | 2.2 [0.0, 17.5] |
| C2 | 27 | 20.6 [10.6, 32.2] | -4.4 | 26.4 | 48 | -1.2 [-8.9, 6.5] |
| C1 | 27 | 20.5 [14.0, 32.4] | +1.1 | 27.4 | 48 | -1.2 [-6.8, 7.5] |
| T2(C1) | 27 | 20.5 [14.0, 36.6] | -4.5 | 27.4 | 48 | -1.2 [-7.6, 7.5] |
| T2(C2) | 27 | 18.8 [11.5, 32.2] | -7.7 | 26.9 | 52 | -3.0 [-9.7, 6.9] |
<!-- end: step1_plates_K -->

<!-- block: step1_items_K -->
Per-item calorie error, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**validation plates (iphone_v2)**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 226 | 28.4 [23.6, 37.7] | 28.4 [15.6, 61.4] | -14.4 | - | - |
| CV | 226 | 27.9 [19.5, 37.7] | 27.9 [9.8, 60.2] | -7.4 | -0.5 [-5.1, 3.2] | -0.5 [-8.1, 1.7] |
| C2 | 226 | 30.7 [25.2, 39.4] | 30.7 [19.2, 64.6] | -19.7 | 2.3 [-0.7, 6.5] | 2.3 [-2.0, 5.9] |
| C1 | 226 | 30.6 [22.4, 38.3] | 30.6 [15.0, 63.6] | -16.0 | 2.2 [-2.5, 5.1] | 2.2 [-5.3, 4.3] |
| T2(C1) | 226 | 30.6 [22.4, 38.3] | 30.6 [15.0, 63.6] | -16.0 | 2.2 [-2.5, 5.1] | 2.2 [-5.3, 4.3] |
| T2(C2) | 226 | 30.7 [25.2, 39.4] | 30.7 [19.2, 64.6] | -19.7 | 2.3 [-0.7, 6.5] | 2.3 [-2.0, 5.9] |

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 35.3 [28.5, 46.5] | 35.3 [25.1, 48.1] | -11.5 | - | - |
| CV | 92 | 40.1 [33.1, 47.7] | 40.1 [33.5, 47.6] | -6.4 | 4.8 [0.0, 11.1] | 4.8 [-2.1, 11.6] |
| C2 | 92 | 31.2 [25.4, 46.2] | 31.2 [22.0, 49.0] | -12.7 | -4.1 [-8.8, 4.3] | -4.1 [-8.6, 8.5] |
| C1 | 92 | 30.9 [26.2, 44.4] | 30.9 [24.9, 47.3] | -10.7 | -4.4 [-8.4, 6.4] | -4.4 [-7.2, 7.5] |
| T2(C1) | 92 | 31.1 [26.2, 46.3] | 31.1 [24.9, 56.0] | -10.7 | -4.1 [-8.0, 7.9] | -4.1 [-6.9, 9.2] |
| T2(C2) | 92 | 31.3 [25.4, 48.3] | 31.3 [22.0, 55.0] | -12.7 | -4.0 [-8.5, 9.1] | -4.0 [-8.3, 10.3] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 36.2 [30.5, 41.0] | 36.2 [31.4, 45.5] | -5.7 | - | - |
| CV | 92 | 39.1 [32.5, 46.6] | 39.1 [32.5, 49.3] | -1.0 | 2.9 [-2.0, 10.8] | 2.9 [-4.1, 14.0] |
| C2 | 92 | 34.5 [25.7, 41.9] | 34.5 [25.3, 43.2] | -8.4 | -1.7 [-8.0, 3.7] | -1.7 [-7.5, 3.2] |
| C1 | 92 | 35.7 [28.2, 42.4] | 35.7 [28.2, 45.5] | -5.8 | -0.5 [-5.4, 2.8] | -0.5 [-4.6, 3.2] |
| T2(C1) | 92 | 36.0 [28.2, 49.3] | 36.0 [28.2, 52.9] | -5.8 | -0.2 [-5.3, 7.6] | -0.2 [-4.5, 12.5] |
| T2(C2) | 92 | 34.5 [25.7, 44.3] | 34.5 [25.3, 53.0] | -8.4 | -1.7 [-8.0, 4.6] | -1.7 [-7.4, 10.4] |
<!-- end: step1_items_K -->

<!-- block: step1_terms_K -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**validation plates (iphone_v2)**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 0.4 [-1.1, 4.5] | -21.8 [-30.1, -13.4] | -0.6 | +0.0 | +0.0 | -22.7 | 3.7e-14 |
| CV | 7.7 [4.5, 11.2] | -21.8 [-30.1, -13.4] | -1.5 | +0.0 | +0.0 | -19.5 | 3.0e-14 |
| C2 | -8.1 [-9.3, -4.1] | -21.8 [-30.1, -13.4] | +1.2 | +0.0 | +0.0 | -27.5 | 3.7e-14 |
| C1 | -3.8 [-4.8, -1.5] | -21.8 [-30.1, -13.4] | +0.2 | +0.0 | +0.0 | -26.4 | 3.0e-14 |
| T2(C1) | -3.8 [-4.8, -1.5] | -21.8 [-30.1, -13.4] | +0.2 | +0.0 | +0.0 | -26.4 | 3.0e-14 |
| T2(C2) | -8.1 [-9.3, -4.1] | -21.8 [-30.1, -13.4] | +1.2 | +0.0 | +0.0 | -27.5 | 3.7e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +0.8 | -19.5 | -0.7 | +0.0 | -0.0 | -19.5 |
| CV | +7.5 | -19.5 | -1.7 | +0.0 | -0.0 | -13.7 |
| C2 | -7.4 | -19.5 | +1.5 | +0.0 | +0.0 | -25.4 |
| C1 | -4.0 | -19.5 | +0.8 | +0.0 | +0.0 | -22.7 |
| T2(C1) | -4.0 | -19.5 | +0.8 | +0.0 | +0.0 | -22.7 |
| T2(C2) | -7.4 | -19.5 | +1.5 | +0.0 | +0.0 | -25.4 |

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 18.0 [8.1, 23.4] | -21.8 [-30.2, 0.2] | -3.6 | +0.0 | +0.0 | -12.1 | 3.9e-14 |
| CV | 20.0 [15.9, 33.4] | -21.8 [-30.2, 0.2] | -5.1 | +0.0 | +0.0 | -3.3 | 3.9e-14 |
| C2 | 4.9 [-0.3, 16.9] | -21.8 [-30.2, 0.2] | -1.1 | +0.0 | +0.0 | -12.1 | 2.8e-14 |
| C1 | 10.0 [4.6, 18.4] | -21.8 [-30.2, 0.2] | -2.0 | +0.0 | +0.0 | -8.9 | 2.8e-14 |
| T2(C1) | 6.1 [3.2, 10.4] | -21.8 [-30.2, 0.2] | -1.4 | +0.0 | +0.0 | -14.5 | 2.0e-14 |
| T2(C2) | 2.1 [-0.3, 5.6] | -21.8 [-30.2, 0.2] | -0.9 | +0.0 | +0.0 | -12.2 | 2.5e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +16.5 | -10.4 | -9.1 | +0.0 | +3.2 | +0.3 |
| CV | +24.6 | -10.4 | -9.3 | +0.0 | +2.5 | +7.5 |
| C2 | +9.4 | -10.4 | -8.9 | +0.0 | +3.2 | -6.7 |
| C1 | +12.8 | -10.4 | -9.0 | +0.0 | +3.0 | -3.5 |
| T2(C1) | +6.7 | -10.4 | -3.8 | +0.0 | +3.0 | -4.5 |
| T2(C2) | +3.3 | -10.4 | -3.8 | +0.0 | +3.2 | -7.6 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 19.4 [10.1, 35.2] | -17.8 [-32.4, 1.2] | -3.9 | +0.0 | +0.0 | -2.5 | 3.4e-14 |
| CV | 31.3 [20.9, 44.6] | -17.8 [-32.4, 1.2] | -6.0 | +0.0 | +0.0 | +6.6 | 3.4e-14 |
| C2 | 14.3 [6.1, 24.5] | -17.8 [-32.4, 1.2] | -3.8 | +0.0 | +0.0 | -4.4 | 3.2e-14 |
| C1 | 16.1 [10.0, 27.9] | -17.8 [-32.4, 1.2] | -4.6 | +0.0 | +0.0 | +1.1 | 2.2e-14 |
| T2(C1) | 11.9 [7.8, 21.0] | -17.8 [-32.4, 1.2] | -3.0 | +0.0 | +0.0 | -4.5 | 2.2e-14 |
| T2(C2) | 8.9 [3.5, 18.0] | -17.8 [-32.4, 1.2] | -2.4 | +0.0 | +0.0 | -7.7 | 3.2e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +21.6 | -12.2 | -9.2 | +0.0 | +2.8 | +3.0 |
| CV | +32.3 | -12.2 | -10.8 | +0.0 | +2.3 | +11.6 |
| C2 | +16.9 | -12.2 | -8.6 | +0.0 | +2.8 | -1.2 |
| C1 | +20.4 | -12.2 | -9.1 | +0.0 | +2.7 | +1.7 |
| T2(C1) | +13.2 | -12.2 | -3.0 | +0.0 | +2.7 | +0.7 |
| T2(C2) | +9.9 | -12.2 | -2.7 | +0.0 | +2.8 | -2.1 |
<!-- end: step1_terms_K -->

<!-- block: step1_plates_E -->
Per-plate calorie error, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**validation plates (iphone_v2)**: 55 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 55 | 7.5 [4.7, 9.3] | +0.4 | 8.1 | 95 | - |
| CV | 55 | 9.5 [6.5, 12.0] | +7.7 | 10.5 | 89 | 2.0 [0.1, 5.4] |
| C2 | 55 | 8.3 [5.1, 9.3] | -8.1 | 8.8 | 95 | 0.8 [-2.6, 4.2] |
| C1 | 55 | 4.7 [3.8, 6.5] | -3.8 | 6.7 | 96 | -2.9 [-4.8, 1.1] |
| T2(C1) | 55 | 4.7 [3.8, 6.5] | -3.8 | 6.7 | 96 | -2.9 [-4.8, 1.1] |
| T2(C2) | 55 | 8.3 [5.1, 9.3] | -8.1 | 8.8 | 95 | 0.8 [-2.6, 4.2] |

**first sealed set, iphone_v2**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 18.8 [9.3, 23.8] | +18.8 | 20.2 | 59 | - |
| CV | 27 | 23.8 [18.0, 33.4] | +23.8 | 27.4 | 44 | 5.0 [0.0, 15.4] |
| C2 | 27 | 8.0 [5.6, 18.0] | +6.9 | 15.2 | 70 | -10.8 [-14.3, -1.6] |
| C1 | 27 | 10.4 [6.4, 22.3] | +10.4 | 17.3 | 67 | -8.4 [-11.9, 1.1] |
| T2(C1) | 27 | 7.1 [4.6, 11.8] | +6.4 | 11.2 | 81 | -11.7 [-16.3, -3.2] |
| T2(C2) | 27 | 5.6 [2.6, 8.3] | +2.6 | 9.3 | 85 | -13.2 [-18.1, -3.9] |

**first sealed set, lidar_v3b nominal**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 20.9 [13.2, 35.4] | +20.9 | 26.5 | 48 | - |
| CV | 27 | 31.8 [24.3, 44.6] | +31.8 | 36.6 | 26 | 10.8 [0.0, 23.6] |
| C2 | 27 | 16.8 [8.9, 25.9] | +16.8 | 20.1 | 59 | -4.1 [-13.9, 0.4] |
| C1 | 27 | 20.2 [11.6, 27.9] | +20.2 | 23.7 | 48 | -0.7 [-9.4, 5.9] |
| T2(C1) | 27 | 13.0 [8.2, 21.0] | +13.0 | 16.5 | 63 | -7.9 [-17.6, 2.2] |
| T2(C2) | 27 | 10.6 [4.8, 18.0] | +10.6 | 13.1 | 78 | -10.3 [-21.4, -1.1] |
<!-- end: step1_plates_E -->

<!-- block: step1_items_E -->
Per-item calorie error, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**validation plates (iphone_v2)**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 226 | 9.1 [7.8, 10.5] | 9.1 [7.8, 10.8] | +0.9 | - | - |
| CV | 226 | 10.1 [8.1, 12.2] | 10.1 [8.1, 11.4] | +7.4 | 0.9 [-0.3, 2.6] | 0.9 [0.1, 1.3] |
| C2 | 226 | 9.3 [8.2, 10.9] | 9.3 [8.2, 10.7] | -7.0 | 0.2 [-1.6, 2.1] | 0.2 [-1.6, 1.6] |
| C1 | 226 | 6.9 [6.1, 8.1] | 6.9 [6.0, 8.3] | -3.0 | -2.2 [-3.8, -0.5] | -2.2 [-3.4, -1.2] |
| T2(C1) | 226 | 6.9 [6.1, 8.1] | 6.9 [6.0, 8.3] | -3.0 | -2.2 [-3.8, -0.5] | -2.2 [-3.4, -1.2] |
| T2(C2) | 226 | 9.3 [8.2, 10.9] | 9.3 [8.2, 10.7] | -7.0 | 0.2 [-1.6, 2.1] | 0.2 [-1.6, 1.6] |

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 21.8 [14.0, 24.9] | 21.8 [11.3, 35.2] | +17.8 | - | - |
| CV | 92 | 25.6 [22.7, 34.1] | 25.6 [18.0, 40.3] | +25.2 | 3.8 [0.6, 14.6] | 3.8 [1.4, 12.3] |
| C2 | 92 | 11.2 [8.3, 15.0] | 11.2 [7.6, 26.2] | +6.0 | -10.6 [-14.4, -1.9] | -10.6 [-14.9, 0.9] |
| C1 | 92 | 13.6 [10.1, 16.9] | 13.6 [7.9, 31.5] | +11.6 | -8.3 [-12.0, -0.2] | -8.3 [-11.9, 2.5] |
| T2(C1) | 92 | 11.8 [7.8, 15.8] | 11.8 [7.9, 16.5] | +7.2 | -10.0 [-13.9, -1.6] | -10.0 [-20.9, 0.9] |
| T2(C2) | 92 | 10.5 [7.9, 13.6] | 10.5 [7.6, 14.9] | +3.3 | -11.3 [-15.2, -3.0] | -11.3 [-22.4, -0.2] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 19.5 [16.8, 27.9] | 19.5 [12.7, 52.0] | +18.1 | - | - |
| CV | 92 | 33.9 [23.3, 45.2] | 33.9 [20.2, 59.6] | +32.0 | 14.4 [3.6, 22.1] | 14.4 [3.6, 20.1] |
| C2 | 92 | 14.7 [11.1, 18.6] | 14.7 [9.5, 40.6] | +14.2 | -4.8 [-10.3, -2.0] | -4.8 [-11.8, 0.0] |
| C1 | 92 | 18.1 [13.2, 23.2] | 18.1 [10.6, 43.9] | +17.6 | -1.4 [-6.7, 2.4] | -1.4 [-7.0, 3.6] |
| T2(C1) | 92 | 14.9 [10.6, 19.3] | 14.9 [9.7, 19.3] | +12.7 | -4.6 [-12.0, -0.3] | -4.6 [-37.3, 0.3] |
| T2(C2) | 92 | 12.3 [9.5, 14.8] | 12.3 [8.7, 15.2] | +10.2 | -7.2 [-14.7, -3.5] | -7.2 [-40.2, -2.3] |
<!-- end: step1_items_E -->

<!-- block: step1_terms_E -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**validation plates (iphone_v2)**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 0.4 [-1.1, 4.5] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +0.4 | 4.1e-14 |
| CV | 7.7 [4.5, 11.2] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +7.7 | 4.1e-14 |
| C2 | -8.1 [-9.3, -4.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -8.1 | 2.4e-14 |
| C1 | -3.8 [-4.8, -1.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -3.8 | 3.9e-14 |
| T2(C1) | -3.8 [-4.8, -1.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -3.8 | 3.9e-14 |
| T2(C2) | -8.1 [-9.3, -4.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -8.1 | 2.4e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +0.8 | +0.0 | +0.0 | +0.0 | +0.0 | +0.8 |
| CV | +7.5 | +0.0 | +0.0 | +0.0 | +0.0 | +7.5 |
| C2 | -7.4 | +0.0 | +0.0 | +0.0 | +0.0 | -7.4 |
| C1 | -4.0 | -0.0 | +0.0 | +0.0 | -0.0 | -4.0 |
| T2(C1) | -4.0 | -0.0 | +0.0 | +0.0 | -0.0 | -4.0 |
| T2(C2) | -7.4 | +0.0 | +0.0 | +0.0 | +0.0 | -7.4 |

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 18.0 [8.1, 23.4] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +18.8 | 3.6e-14 |
| CV | 20.0 [15.9, 33.4] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +23.8 | 2.8e-14 |
| C2 | 4.9 [-0.3, 16.9] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.9 | 3.6e-14 |
| C1 | 10.0 [4.6, 18.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +10.4 | 3.5e-14 |
| T2(C1) | 6.1 [3.2, 10.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.4 | 3.5e-14 |
| T2(C2) | 2.1 [-0.3, 5.6] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +2.6 | 3.6e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +16.5 | +0.0 | +0.0 | +0.0 | +3.2 | +19.7 |
| CV | +24.6 | +0.0 | +0.0 | +0.0 | +2.5 | +27.1 |
| C2 | +9.4 | +0.0 | +0.0 | +0.0 | +3.2 | +12.6 |
| C1 | +12.8 | +0.0 | +0.0 | +0.0 | +3.0 | +15.8 |
| T2(C1) | +6.7 | +0.0 | +0.0 | +0.0 | +3.0 | +9.6 |
| T2(C2) | +3.3 | +0.0 | +0.0 | +0.0 | +3.2 | +6.6 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 19.4 [10.1, 35.2] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +20.9 | 3.9e-14 |
| CV | 31.3 [20.9, 44.6] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +31.8 | 3.0e-14 |
| C2 | 14.3 [6.1, 24.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +16.8 | 3.9e-14 |
| C1 | 16.1 [10.0, 27.9] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +20.2 | 3.6e-14 |
| T2(C1) | 11.9 [7.8, 21.0] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +13.0 | 2.5e-14 |
| T2(C2) | 8.9 [3.5, 18.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +10.6 | 3.9e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +21.6 | +0.0 | +0.0 | +0.0 | +2.8 | +24.4 |
| CV | +32.3 | +0.0 | +0.0 | +0.0 | +2.3 | +34.5 |
| C2 | +16.9 | -0.0 | +0.0 | +0.0 | +2.8 | +19.7 |
| C1 | +20.4 | +0.0 | +0.0 | +0.0 | +2.7 | +23.0 |
| T2(C1) | +13.2 | +0.0 | +0.0 | +0.0 | +2.7 | +15.9 |
| T2(C2) | +9.9 | -0.0 | +0.0 | +0.0 | +2.8 | +12.7 |
<!-- end: step1_terms_E -->

<!-- block: step1_counts -->
Special cases of 0.4 and items counted; order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  `loaded` = every kept item of the loaded plates of the root (the set of the median rule), `kcal_pop` = the kept items of the kcal_pop plates.  kcal absent = the chain priced nothing (0 in every arm); the median rule = kcal present, v_stock not above 0, V_X above 0 (the item takes the median calories per mL of its name; no_name = 0 because no other item carries the name); V_X not above 0 = kcal present, the arm's volume is zero, negative or not finite (0 calories).  Path K counts; path E changes only the found rows.

**validation plates (iphone_v2)**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| C2 | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| C1 | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| T2(C1) | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | 0 |

**first sealed set, iphone_v2**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 168 | 1 | 0 | 0 | 2 | 104 | 1 | 0 | 0 | 0 | - |
| C2 | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | - |
| C1 | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | 9 |
| T2(C2) | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | 9 |

**first sealed set, lidar_v3b nominal**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 172 | 2 | 0 | 0 | 1 | 105 | 1 | 0 | 0 | 0 | - |
| C2 | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | - |
| C1 | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | 9 |
| T2(C2) | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | 9 |
<!-- end: step1_counts -->

<!-- block: step1_checks -->
Cross-checks of the arms against the committed files of stages 2 and 4 (not part of 0.3): volumes of the arms of every scored item against stage 4's rows, plate volume totals against stage 2's tables.

| check | n | result | largest relative difference |
|---|---|---|---|
| volume_val | - | passed | - |
| thin_rows_val | 381 | passed | 0.0e+00 |
| thin_rows_main | 149 | passed | 0.0e+00 |
| thin_rows_v3b_nom | 149 | passed | 0.0e+00 |
<!-- end: step1_checks -->

<!-- block: step2_plates_K -->
Per-plate calorie error, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**first sealed set, iphone_v2**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 23.3 [20.6, 28.5] | -2.6 | 30.1 | 39 | - |
| CV | 98 | 23.4 [20.7, 28.9] | +6.2 | 32.1 | 39 | 0.1 [-3.0, 3.9] |
| C2 | 98 | 23.5 [19.7, 26.6] | -10.2 | 27.8 | 42 | 0.1 [-4.7, 3.0] |
| C1 | 98 | 23.0 [18.5, 27.1] | -7.0 | 28.2 | 43 | -0.3 [-4.5, 2.2] |
| T2(C1) | 98 | 23.2 [18.5, 26.1] | -7.2 | 28.5 | 43 | -0.2 [-4.7, 2.5] |
| T2(C2) | 98 | 23.0 [19.8, 27.9] | -12.1 | 28.2 | 42 | -0.3 [-5.0, 3.1] |

**first sealed set, lidar_v3b nominal**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 20.3 [16.6, 24.6] | -3.6 | 25.7 | 49 | - |
| CV | 98 | 22.0 [17.5, 30.4] | +6.2 | 29.0 | 45 | 1.7 [-0.1, 7.4] |
| C2 | 98 | 20.5 [15.3, 24.6] | -4.3 | 24.0 | 47 | 0.3 [-3.3, 3.6] |
| C1 | 98 | 19.1 [15.2, 26.1] | -0.6 | 24.4 | 51 | -1.2 [-3.4, 3.6] |
| T2(C1) | 98 | 19.1 [15.2, 24.7] | -3.0 | 24.4 | 51 | -1.2 [-3.5, 3.1] |
| T2(C2) | 98 | 20.3 [15.3, 23.9] | -4.6 | 24.1 | 48 | 0.0 [-3.8, 3.2] |
<!-- end: step2_plates_K -->

<!-- block: step2_items_K -->
Per-item calorie error, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 37.6 [34.5, 43.2] | 37.6 [28.5, 50.4] | -3.9 | - | - |
| CV | 368 | 41.3 [36.3, 45.7] | 41.3 [32.4, 50.3] | -0.2 | 3.7 [0.0, 5.9] | 3.7 [-1.7, 5.5] |
| C2 | 368 | 35.5 [31.1, 43.9] | 35.5 [25.5, 47.9] | -11.9 | -2.1 [-5.6, 2.0] | -2.1 [-6.7, 2.2] |
| C1 | 368 | 36.7 [30.8, 44.0] | 36.7 [26.2, 49.4] | -9.4 | -1.0 [-5.1, 2.4] | -1.0 [-5.7, 2.2] |
| T2(C1) | 368 | 39.3 [31.6, 46.5] | 39.3 [26.3, 52.0] | -9.4 | 1.7 [-3.9, 5.9] | 1.7 [-5.4, 7.5] |
| T2(C2) | 368 | 38.3 [31.3, 45.9] | 38.3 [25.7, 52.4] | -11.9 | 0.7 [-4.5, 4.9] | 0.7 [-6.3, 7.0] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 37.3 [32.2, 42.4] | 37.3 [27.0, 48.8] | -10.5 | - | - |
| CV | 368 | 40.6 [35.2, 46.2] | 40.6 [32.2, 48.4] | -4.2 | 3.3 [0.7, 6.4] | 3.3 [-1.1, 8.0] |
| C2 | 368 | 36.7 [31.7, 41.9] | 36.7 [26.1, 45.3] | -9.5 | -0.6 [-3.6, 2.1] | -0.6 [-3.7, 1.6] |
| C1 | 368 | 36.1 [31.4, 41.2] | 36.1 [27.5, 45.2] | -7.4 | -1.2 [-3.3, 1.5] | -1.2 [-3.3, 1.5] |
| T2(C1) | 368 | 37.1 [31.4, 43.0] | 37.1 [27.5, 51.1] | -7.7 | -0.2 [-2.8, 2.5] | -0.2 [-3.0, 5.3] |
| T2(C2) | 368 | 36.9 [31.8, 42.8] | 36.9 [26.2, 50.0] | -9.6 | -0.4 [-3.3, 2.7] | -0.4 [-3.5, 4.3] |
<!-- end: step2_items_K -->

<!-- block: step2_terms_K -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 10.2 [6.8, 15.7] | -7.3 [-14.8, -0.9] | -1.8 | +0.0 | +0.0 | -2.6 | 4.3e-14 |
| CV | 15.6 [12.8, 19.5] | -7.3 [-14.8, -0.9] | -1.9 | +0.0 | +0.0 | +6.2 | 4.3e-14 |
| C2 | 1.0 [-1.6, 4.6] | -7.3 [-14.8, -0.9] | -1.0 | +0.0 | +0.0 | -10.2 | 4.3e-14 |
| C1 | 4.4 [1.6, 7.4] | -7.3 [-14.8, -0.9] | -0.8 | +0.0 | +0.0 | -7.0 | 4.3e-14 |
| T2(C1) | 2.9 [-0.1, 5.7] | -7.3 [-14.8, -0.9] | -0.4 | +0.0 | +0.0 | -7.2 | 4.3e-14 |
| T2(C2) | -0.3 [-2.9, 1.4] | -7.3 [-14.8, -0.9] | -0.4 | +0.0 | +0.0 | -12.1 | 4.3e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +12.0 | -0.8 | -5.1 | +0.0 | +0.9 | +7.1 |
| CV | +18.3 | -0.8 | -5.2 | +0.0 | +0.7 | +13.0 |
| C2 | +3.9 | -0.8 | -5.5 | +0.0 | +0.9 | -1.4 |
| C1 | +7.2 | -0.8 | -5.5 | +0.0 | +0.8 | +1.9 |
| T2(C1) | +3.4 | -0.8 | -2.3 | +0.0 | +0.8 | +1.3 |
| T2(C2) | +0.2 | -0.8 | -2.4 | +0.0 | +0.9 | -2.0 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 7.6 [2.5, 11.1] | -7.1 [-11.8, -0.7] | -1.7 | +0.0 | +0.0 | -3.6 | 5.7e-14 |
| CV | 14.0 [10.0, 20.0] | -7.1 [-11.8, -0.7] | -1.2 | +0.0 | +0.0 | +6.2 | 5.7e-14 |
| C2 | 3.9 [1.4, 7.0] | -7.1 [-11.8, -0.7] | -2.0 | +0.0 | +0.0 | -4.3 | 5.0e-14 |
| C1 | 5.9 [3.9, 9.1] | -7.1 [-11.8, -0.7] | -1.8 | +0.0 | +0.0 | -0.6 | 4.3e-14 |
| T2(C1) | 5.5 [3.7, 7.7] | -7.1 [-11.8, -0.7] | -0.9 | +0.0 | +0.0 | -3.0 | 4.3e-14 |
| T2(C2) | 2.9 [1.3, 5.1] | -7.1 [-11.8, -0.7] | -0.9 | +0.0 | +0.0 | -4.6 | 5.0e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +11.9 | -2.8 | -5.7 | +0.0 | +0.8 | +4.2 |
| CV | +18.6 | -2.8 | -6.2 | +0.0 | +0.6 | +10.3 |
| C2 | +8.6 | -2.8 | -5.7 | +0.0 | +0.8 | +0.9 |
| C1 | +10.8 | -2.8 | -5.8 | +0.0 | +0.7 | +2.9 |
| T2(C1) | +6.3 | -2.8 | -1.9 | +0.0 | +0.7 | +2.3 |
| T2(C2) | +4.1 | -2.8 | -1.9 | +0.0 | +0.8 | +0.2 |
<!-- end: step2_terms_K -->

<!-- block: step2_plates_E -->
Per-plate calorie error, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**first sealed set, iphone_v2**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 14.6 [9.7, 17.6] | +11.5 | 16.6 | 68 | - |
| CV | 98 | 16.2 [13.7, 19.9] | +15.8 | 20.2 | 60 | 1.6 [0.0, 6.3] |
| C2 | 98 | 7.5 [5.8, 9.9] | +1.4 | 12.1 | 83 | -7.1 [-9.7, -2.3] |
| C1 | 98 | 7.9 [6.7, 10.1] | +4.7 | 12.8 | 82 | -6.7 [-8.5, -2.1] |
| T2(C1) | 98 | 7.0 [5.8, 8.2] | +3.1 | 9.8 | 89 | -7.6 [-10.2, -3.0] |
| T2(C2) | 98 | 6.8 [5.4, 8.7] | -0.1 | 9.5 | 89 | -7.9 [-10.6, -3.1] |

**first sealed set, lidar_v3b nominal**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 11.4 [9.6, 15.0] | +8.7 | 18.3 | 68 | - |
| CV | 98 | 16.7 [12.5, 23.6] | +14.5 | 23.4 | 56 | 5.2 [1.0, 10.2] |
| C2 | 98 | 8.7 [6.3, 10.5] | +4.4 | 14.4 | 77 | -2.8 [-6.4, -1.2] |
| C1 | 98 | 9.0 [7.3, 10.9] | +6.0 | 15.7 | 73 | -2.4 [-5.4, -0.7] |
| T2(C1) | 98 | 8.3 [6.2, 9.7] | +5.6 | 11.2 | 83 | -3.2 [-6.7, -1.6] |
| T2(C2) | 98 | 6.9 [4.8, 8.8] | +3.0 | 9.9 | 88 | -4.6 [-8.4, -2.3] |
<!-- end: step2_plates_E -->

<!-- block: step2_items_E -->
Per-item calorie error, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 16.7 [14.4, 19.0] | 16.7 [11.6, 26.6] | +13.1 | - | - |
| CV | 368 | 20.7 [17.8, 24.6] | 20.7 [13.7, 31.9] | +18.5 | 4.0 [1.7, 7.5] | 4.0 [1.2, 8.4] |
| C2 | 368 | 11.6 [10.2, 13.7] | 11.6 [8.5, 18.8] | +3.6 | -5.0 [-7.2, -2.7] | -5.0 [-9.4, -0.8] |
| C1 | 368 | 11.6 [9.9, 14.1] | 11.6 [8.4, 20.8] | +7.1 | -5.1 [-6.7, -2.5] | -5.1 [-7.9, -1.6] |
| T2(C1) | 368 | 10.6 [9.2, 13.4] | 10.6 [8.3, 15.3] | +4.5 | -6.1 [-8.0, -3.7] | -6.1 [-13.0, -2.0] |
| T2(C2) | 368 | 11.0 [9.6, 12.3] | 11.0 [8.5, 14.1] | +1.5 | -5.7 [-8.1, -3.3] | -5.7 [-13.6, -1.0] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 17.5 [14.8, 20.1] | 17.5 [12.8, 23.7] | +8.7 | - | - |
| CV | 368 | 21.8 [18.5, 24.6] | 21.8 [15.9, 33.6] | +15.6 | 4.4 [2.0, 6.6] | 4.4 [2.2, 9.2] |
| C2 | 368 | 12.7 [11.0, 14.9] | 12.7 [9.2, 18.4] | +6.3 | -4.7 [-7.0, -2.8] | -4.7 [-6.9, -2.4] |
| C1 | 368 | 13.6 [11.2, 16.8] | 13.6 [9.3, 20.9] | +7.9 | -3.9 [-5.9, -1.5] | -3.9 [-5.8, -0.9] |
| T2(C1) | 368 | 11.9 [10.4, 14.2] | 11.9 [8.9, 16.8] | +5.8 | -5.6 [-7.7, -3.1] | -5.6 [-10.7, -1.9] |
| T2(C2) | 368 | 11.8 [10.2, 13.0] | 11.8 [8.9, 15.0] | +4.5 | -5.7 [-8.4, -3.7] | -5.7 [-11.2, -2.8] |
<!-- end: step2_items_E -->

<!-- block: step2_terms_E -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 10.2 [6.8, 15.7] | -0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +11.5 | 3.6e-14 |
| CV | 15.6 [12.8, 19.5] | -0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +15.8 | 3.0e-14 |
| C2 | 1.0 [-1.6, 4.6] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +1.4 | 4.3e-14 |
| C1 | 4.4 [1.6, 7.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +4.7 | 3.9e-14 |
| T2(C1) | 2.9 [-0.1, 5.7] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +3.1 | 3.5e-14 |
| T2(C2) | -0.3 [-2.9, 1.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | -0.1 | 4.3e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +12.0 | +0.0 | +0.0 | +0.0 | +0.9 | +13.0 |
| CV | +18.3 | +0.0 | +0.0 | +0.0 | +0.7 | +19.0 |
| C2 | +3.9 | +0.0 | +0.0 | +0.0 | +0.9 | +4.9 |
| C1 | +7.2 | +0.0 | +0.0 | +0.0 | +0.8 | +8.1 |
| T2(C1) | +3.4 | +0.0 | +0.0 | +0.0 | +0.8 | +4.3 |
| T2(C2) | +0.2 | +0.0 | +0.0 | +0.0 | +0.9 | +1.1 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 7.6 [2.5, 11.1] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +8.7 | 3.9e-14 |
| CV | 14.0 [10.0, 20.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +14.5 | 3.6e-14 |
| C2 | 3.9 [1.4, 7.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +4.4 | 4.4e-14 |
| C1 | 5.9 [3.9, 9.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.0 | 4.1e-14 |
| T2(C1) | 5.5 [3.7, 7.7] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +5.6 | 4.1e-14 |
| T2(C2) | 2.9 [1.3, 5.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +3.0 | 4.9e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +11.9 | +0.0 | +0.0 | +0.0 | +0.8 | +12.7 |
| CV | +18.6 | +0.0 | +0.0 | +0.0 | +0.6 | +19.2 |
| C2 | +8.6 | +0.0 | +0.0 | +0.0 | +0.8 | +9.4 |
| C1 | +10.8 | +0.0 | +0.0 | +0.0 | +0.7 | +11.5 |
| T2(C1) | +6.3 | +0.0 | +0.0 | +0.0 | +0.7 | +7.0 |
| T2(C2) | +4.1 | +0.0 | +0.0 | +0.0 | +0.8 | +4.9 |
<!-- end: step2_terms_E -->

<!-- block: step2_counts -->
Special cases of 0.4 and items counted; all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  `loaded` = every kept item of the loaded plates of the root (the set of the median rule), `kcal_pop` = the kept items of the kcal_pop plates.  kcal absent = the chain priced nothing (0 in every arm); the median rule = kcal present, v_stock not above 0, V_X above 0 (the item takes the median calories per mL of its name; no_name = 0 because no other item carries the name); V_X not above 0 = kcal present, the arm's volume is zero, negative or not finite (0 calories).  Path K counts; path E changes only the found rows.

**first sealed set, iphone_v2**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 1320 | 11 | 0 | 0 | 10 | 390 | 5 | 0 | 0 | 0 | - |
| C2 | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | - |
| C1 | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | - |
| T2(C1) | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | 22 |
| T2(C2) | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | 22 |

**first sealed set, lidar_v3b nominal**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 1309 | 10 | 0 | 0 | 3 | 384 | 1 | 0 | 0 | 0 | - |
| C2 | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | - |
| C1 | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | 21 |
| T2(C2) | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | 21 |
<!-- end: step2_counts -->

<!-- block: step2_checks -->
Cross-checks of the arms against the committed files of stages 2 and 4 (not part of 0.3): volumes of the arms of every scored item against stage 4's rows, plate volume totals against stage 2's tables.

| check | n | result | largest relative difference |
|---|---|---|---|
| volume_sealed_main | 285 | passed | 4.3e-16 |
| volume_sealed_v3b_nom | 285 | passed | 4.1e-16 |
<!-- end: step2_checks -->

<!-- block: kcal5_headline -->
Headline: the median per-plate calorie error, % [95 % CI, scenes as clusters], and the difference to R0 in points (arm minus R0, paired), per cell and path.

**order step 1, path K (the chain's prices)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 26.3 [22.7, 32.4] | 28.6 [23.4, 37.3] | 28.1 [22.0, 33.8] | 29.3 [20.6, 33.5] | 29.3 [20.6, 33.5] | 28.1 [22.0, 33.8] |
| first sealed set, iphone_v2 | 27 | 23.8 [20.7, 32.9] | 23.3 [20.7, 33.8] | 26.6 [12.2, 32.4] | 25.7 [14.5, 29.1] | 25.7 [18.4, 28.1] | 27.9 [19.0, 31.5] |
| first sealed set, lidar_v3b nominal | 27 | 21.8 [12.0, 32.2] | 24.0 [19.7, 35.8] | 20.6 [10.6, 32.2] | 20.5 [14.0, 32.4] | 20.5 [14.0, 36.6] | 18.8 [11.5, 32.2] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 2.3 [-3.8, 9.1] | 1.8 [-3.9, 6.7] | 3.0 [-4.5, 5.7] | 3.0 [-4.5, 5.7] | 1.8 [-3.9, 6.7] |
| first sealed set, iphone_v2 | 27 | -0.4 [-5.6, 6.2] | 2.9 [-8.7, 7.4] | 2.0 [-6.7, 5.6] | 2.0 [-6.7, 5.2] | 4.2 [-7.6, 7.8] |
| first sealed set, lidar_v3b nominal | 27 | 2.2 [0.0, 17.5] | -1.2 [-8.9, 6.5] | -1.2 [-6.8, 7.5] | -1.2 [-7.6, 7.5] | -3.0 [-9.7, 6.9] |

**order step 1, path E (exact calories per mL)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 7.5 [4.7, 9.3] | 9.5 [6.5, 12.0] | 8.3 [5.1, 9.3] | 4.7 [3.8, 6.5] | 4.7 [3.8, 6.5] | 8.3 [5.1, 9.3] |
| first sealed set, iphone_v2 | 27 | 18.8 [9.3, 23.8] | 23.8 [18.0, 33.4] | 8.0 [5.6, 18.0] | 10.4 [6.4, 22.3] | 7.1 [4.6, 11.8] | 5.6 [2.6, 8.3] |
| first sealed set, lidar_v3b nominal | 27 | 20.9 [13.2, 35.4] | 31.8 [24.3, 44.6] | 16.8 [8.9, 25.9] | 20.2 [11.6, 27.9] | 13.0 [8.2, 21.0] | 10.6 [4.8, 18.0] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 2.0 [0.1, 5.4] | 0.8 [-2.6, 4.2] | -2.9 [-4.8, 1.1] | -2.9 [-4.8, 1.1] | 0.8 [-2.6, 4.2] |
| first sealed set, iphone_v2 | 27 | 5.0 [0.0, 15.4] | -10.8 [-14.3, -1.6] | -8.4 [-11.9, 1.1] | -11.7 [-16.3, -3.2] | -13.2 [-18.1, -3.9] |
| first sealed set, lidar_v3b nominal | 27 | 10.8 [0.0, 23.6] | -4.1 [-13.9, 0.4] | -0.7 [-9.4, 5.9] | -7.9 [-17.6, 2.2] | -10.3 [-21.4, -1.1] |

**order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path K (the chain's prices)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 23.3 [20.6, 28.5] | 23.4 [20.7, 28.9] | 23.5 [19.7, 26.6] | 23.0 [18.5, 27.1] | 23.2 [18.5, 26.1] | 23.0 [19.8, 27.9] |
| first sealed set, lidar_v3b nominal | 98 | 20.3 [16.6, 24.6] | 22.0 [17.5, 30.4] | 20.5 [15.3, 24.6] | 19.1 [15.2, 26.1] | 19.1 [15.2, 24.7] | 20.3 [15.3, 23.9] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 0.1 [-3.0, 3.9] | 0.1 [-4.7, 3.0] | -0.3 [-4.5, 2.2] | -0.2 [-4.7, 2.5] | -0.3 [-5.0, 3.1] |
| first sealed set, lidar_v3b nominal | 98 | 1.7 [-0.1, 7.4] | 0.3 [-3.3, 3.6] | -1.2 [-3.4, 3.6] | -1.2 [-3.5, 3.1] | 0.0 [-3.8, 3.2] |

**order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path E (exact calories per mL)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 14.6 [9.7, 17.6] | 16.2 [13.7, 19.9] | 7.5 [5.8, 9.9] | 7.9 [6.7, 10.1] | 7.0 [5.8, 8.2] | 6.8 [5.4, 8.7] |
| first sealed set, lidar_v3b nominal | 98 | 11.4 [9.6, 15.0] | 16.7 [12.5, 23.6] | 8.7 [6.3, 10.5] | 9.0 [7.3, 10.9] | 8.3 [6.2, 9.7] | 6.9 [4.8, 8.8] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 1.6 [0.0, 6.3] | -7.1 [-9.7, -2.3] | -6.7 [-8.5, -2.1] | -7.6 [-10.2, -3.0] | -7.9 [-10.6, -3.1] |
| first sealed set, lidar_v3b nominal | 98 | 5.2 [1.0, 10.2] | -2.8 [-6.4, -1.2] | -2.4 [-5.4, -0.7] | -3.2 [-6.7, -1.6] | -4.6 [-8.4, -2.3] |
<!-- end: kcal5_headline -->

<!-- block: kcal5_expect -->
Expectations of 0.8, judged mechanically from the committed files by `eval.fullplates_kcal` (the numbers behind each verdict are in the last column and in `expect5.json`):

|  | expectation | verdict | numbers |
|---|---|---|---|
| (a) | the identity gate passes on all three roots | HELD | `{"per_root": {"main": true, "v3b_nom": true, "val": true}}` |
| (b) | for a fixed name the calories are exactly proportional to the volume for every kept item that has a price | FAILED | `{"deviating_names": {"main": 24, "v3b_nom": 25, "val": 25}, "largest_spread": {"main": 0.9999999999999998, "v3b_nom": 1.0000000000000004, "val": 1.0000000000000007}, "pipeline_not_proportional_in_mass_volume": {"main": 0, "v3b_nom": 0, "val": 0}}` |
| (c) | path K, all kcal_pop plates, main: C1 and T2(C1) within 2.5 points of R0; signed medians 2 to 8 points below R0's | HELD | `{"arms": {"C1": {"diff_median_ape": -0.34005751157090813, "signed_2_to_8_below": true, "signed_below_r0_by": 4.452393291082301, "within_2_5": true}, "T2_C1": {"diff_median_ape": -0.1916076462223728, "signed_2_to_8_below": true, "signed_below_r0_by": 4.6367361231800635, "within_2_5": true}}, "r0": {"median_ape": 23.349851105167332, "signed_median": -2.5857904354208037}}` |
| (d) | path E, main, all kcal_pop plates: R0 between 12 and 17; C1 at least 2.5 below R0; T2(C1) not above C1 by more than 0.3 | HELD | `{"parts": {"c1_at_least_2_5_below_r0": true, "r0_in_12_17": true, "t2c1_over_c1_at_most_0_3": true}, "values": {"C1": 7.922239535673037, "R0": 14.605980742341963, "T2_C1": 7.028412362104481, "r0_minus_c1": 6.683741206668926, "t2c1_minus_c1": -0.8938271735685559}}` |
| (e) | path K, validation plates: C1 within 2 points of R0 | FAILED | `{"diff_c1_minus_r0": 3.012819478715844, "values": {"C1": 29.299356240605157, "R0": 26.286536761889312}}` |
| (f) | per item (path K, main): the median calorie error of T2(C1) within 2 points of R0's | HELD | `{"diff_t2c1_minus_r0": 1.6548946496901777, "population": "all kcal_pop plates of main (order step 2)", "step1": {"diff_t2c1_minus_r0": -4.134323140496168, "population": "the plates of main without an item of a HOLD family (order step 1), recorded, not the judged one", "within_2": false}, "values": {"R0": 37.631684944019426, "T2_C1": 39.286579593709604}}` |
<!-- end: kcal5_expect -->
