n scored = 290 (dev 139, test 151), watertight 125

### volume, dev (n=139)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 139 | +3.4 | +14.1 | 5.5 | 16.6 (11.0-23.3) | 42.1 | 355 |
| SAM3D shape fit (ICP, ext, clip, fill) | 139 | +2.0 | +4.3 | 12.6 | 19.1 (15.0-24.3) | 39.0 | 278 |
| SAM3D pm/ext median (no clip) | 139 | +2.8 | +5.3 | 13.0 | 19.3 (15.3-24.4) | 38.3 | 276 |
| SAM3D ext3 | 139 | +16.2 | +20.3 | 18.6 | 26.1 (20.3-33.6) | 45.3 | 407 |

### volume, test (held out) (n=151)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 151 | +2.3 | +15.8 | 4.5 | 18.4 (10.9-27.7) | 34.3 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 151 | -0.5 | +6.4 | 13.0 | 24.0 (17.3-32.1) | 44.5 | 411 |
| SAM3D pm/ext median (no clip) | 151 | +0.7 | +9.6 | 12.7 | 26.3 (17.3-37.9) | 44.2 | 633 |
| SAM3D ext3 | 151 | +12.2 | +26.0 | 15.6 | 32.9 (21.2-48.1) | 49.6 | 865 |

### volume, all (n=290)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 290 | +2.5 | +15.0 | 4.9 | 17.5 (12.5-23.5) | 37.9 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 290 | +0.4 | +5.4 | 12.7 | 21.7 (17.6-26.5) | 39.5 | 411 |
| SAM3D pm/ext median (no clip) | 290 | +1.5 | +7.5 | 12.8 | 22.9 (17.8-29.6) | 38.9 | 633 |
| SAM3D ext3 | 290 | +14.1 | +23.3 | 17.3 | 29.6 (22.7-38.3) | 45.7 | 865 |

### shape type: rounded single, dev (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | -0.8 | -2.9 | 2.4 | 5.7 (2.3-10.8) | 9.1 | 48 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | +3.4 | -0.0 | 12.6 | 14.1 (9.7-19.2) | 27.5 | 41 |
| SAM3D pm/ext median (no clip) | 21 | +3.9 | -0.1 | 12.6 | 14.4 (10.0-19.5) | 26.5 | 43 |
| SAM3D ext3 | 21 | +4.6 | +0.5 | 14.0 | 14.7 (10.1-19.7) | 27.3 | 39 |

### shape type: rounded single, test (n=46)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 46 | -2.7 | -2.1 | 2.9 | 3.2 (2.6-3.8) | 6.2 | 8 |
| SAM3D shape fit (ICP, ext, clip, fill) | 46 | +0.8 | -2.0 | 9.1 | 11.7 (8.9-15.2) | 22.2 | 54 |
| SAM3D pm/ext median (no clip) | 46 | +2.0 | -0.9 | 9.4 | 11.3 (8.7-14.7) | 22.4 | 53 |
| SAM3D ext3 | 46 | +3.4 | +1.6 | 8.7 | 10.9 (8.3-14.1) | 20.7 | 53 |

### shape type: flat, dev (n=38)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 38 | +7.2 | +16.1 | 7.2 | 16.8 (9.8-26.6) | 39.4 | 149 |
| SAM3D shape fit (ICP, ext, clip, fill) | 38 | +0.3 | +0.7 | 10.3 | 15.5 (10.1-23.7) | 28.2 | 134 |
| SAM3D pm/ext median (no clip) | 38 | +0.4 | +2.5 | 10.2 | 15.8 (10.2-24.0) | 28.3 | 134 |
| SAM3D ext3 | 38 | +17.7 | +22.8 | 18.1 | 25.1 (16.9-37.2) | 50.0 | 190 |

### shape type: flat, test (n=37)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 37 | +8.6 | +32.1 | 8.6 | 33.7 (13.6-67.3) | 57.8 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 37 | -1.2 | +15.8 | 20.1 | 35.5 (20.4-60.1) | 67.2 | 389 |
| SAM3D pm/ext median (no clip) | 37 | +0.9 | +23.6 | 20.9 | 42.3 (20.8-80.4) | 67.6 | 633 |
| SAM3D ext3 | 37 | +14.4 | +51.5 | 15.9 | 53.9 (21.6-108.4) | 74.2 | 865 |

### shape type: pile, dev (n=30)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 30 | +8.2 | +31.0 | 8.2 | 32.2 (12.8-59.2) | 53.5 | 355 |
| SAM3D shape fit (ICP, ext, clip, fill) | 30 | +3.1 | +14.7 | 15.6 | 28.2 (14.1-48.6) | 39.6 | 278 |
| SAM3D pm/ext median (no clip) | 30 | +4.4 | +15.3 | 16.1 | 28.2 (14.7-47.9) | 41.2 | 276 |
| SAM3D ext3 | 30 | +21.0 | +42.3 | 21.0 | 43.3 (22.6-72.8) | 86.4 | 407 |

### shape type: pile, test (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | +19.3 | +46.9 | 19.3 | 47.6 (15.5-93.1) | 66.9 | 350 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -2.2 | +19.3 | 20.7 | 47.4 (17.8-94.9) | 78.7 | 411 |
| SAM3D pm/ext median (no clip) | 21 | -2.8 | +26.0 | 21.0 | 52.2 (17.2-113.3) | 80.1 | 528 |
| SAM3D ext3 | 21 | +27.6 | +58.5 | 29.4 | 70.3 (26.7-138.0) | 76.2 | 594 |

### shape type: irregular, dev (n=50)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 50 | +3.2 | +9.5 | 5.7 | 11.6 (7.6-16.3) | 28.9 | 71 |
| SAM3D shape fit (ICP, ext, clip, fill) | 50 | -0.8 | +2.7 | 14.1 | 18.6 (14.5-22.8) | 40.4 | 63 |
| SAM3D pm/ext median (no clip) | 50 | +2.1 | +3.7 | 15.5 | 18.7 (14.7-22.9) | 39.8 | 60 |
| SAM3D ext3 | 50 | +18.1 | +13.6 | 19.1 | 21.2 (17.9-24.7) | 40.9 | 49 |

### shape type: irregular, test (n=47)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 47 | +2.7 | +6.7 | 4.0 | 8.2 (5.6-11.2) | 23.4 | 43 |
| SAM3D shape fit (ICP, ext, clip, fill) | 47 | -1.0 | +1.3 | 9.7 | 16.5 (11.7-21.9) | 36.3 | 96 |
| SAM3D pm/ext median (no clip) | 47 | -0.5 | +1.6 | 10.1 | 16.7 (11.7-22.2) | 37.5 | 96 |
| SAM3D ext3 | 47 | +18.3 | +15.3 | 18.7 | 21.2 (17.6-25.4) | 35.5 | 63 |

### shape fit quality vs GT mesh (dev + test; median over objects of the per-object median over views)

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 290 | 3.35 | 0.57 | 4.44 / 3.59 | 0.38 | 0.44 |
| rounded single | 67 | 2.36 | 0.71 | 3.36 / 2.92 | 0.52 | 0.54 |
| flat | 75 | 3.38 | 0.58 | 4.26 / 3.41 | 0.41 | 0.54 |
| pile | 51 | 4.01 | 0.50 | 4.94 / 3.93 | 0.25 | 0.29 |
| irregular | 97 | 3.39 | 0.56 | 4.73 / 3.88 | 0.35 | 0.39 |

shape quality, dev:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 139 | 3.45 | 0.56 | 4.40 / 3.54 | 0.38 | 0.44 |
| rounded single | 21 | 2.58 | 0.66 | 3.84 / 3.47 | 0.51 | 0.56 |
| flat | 38 | 3.45 | 0.57 | 4.27 / 3.42 | 0.41 | 0.54 |
| pile | 30 | 3.87 | 0.52 | 4.65 / 3.76 | 0.31 | 0.38 |
| irregular | 50 | 3.40 | 0.56 | 4.55 / 3.62 | 0.36 | 0.40 |

shape quality, test:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 151 | 3.10 | 0.61 | 4.45 / 3.71 | 0.41 | 0.44 |
| rounded single | 46 | 2.28 | 0.73 | 3.30 / 2.87 | 0.53 | 0.54 |
| flat | 37 | 3.14 | 0.60 | 4.16 / 3.14 | 0.37 | 0.53 |
| pile | 21 | 4.36 | 0.47 | 5.91 / 4.01 | 0.21 | 0.26 |
| irregular | 47 | 3.25 | 0.57 | 4.99 / 4.69 | 0.35 | 0.39 |

Spearman(signed error of fit, GT box-fill) = -0.18 (n=290); Spearman(error, fitted fill - GT fill) = +0.41

### worst 10 held-out for the fit

| object | type | truth mL | auto % | fit % | ext3 % | GT fill | fit fill | hidden mm |
|---|---|---|---|---|---|---|---|---|
| Beans__baked_bean_1 | pile | 75 | +289 | +411 | +594 | 0.04 | 0.26 | 8.7 |
| Meatloaf__meatloaf_1 | flat | 51 | +533 | +389 | +865 | 0.04 | 0.40 | 7.1 |
| Hashbrown__new_hashbrown_2 | pile | 55 | +350 | +171 | +296 | 0.07 | 0.25 | 4.5 |
| Asparagus__new_asparagus_4 | flat | 99 | +136 | +100 | +237 | 0.05 | 0.25 | 5.3 |
| Breaded_Fish__breaded_fish_3 | irregular | 162 | +27 | +96 | +63 | 0.20 | 0.35 | 4.5 |
| Bacon__new_bacon_1 | flat | 37 | +56 | +83 | +134 | 0.08 | 0.24 | 4.8 |
| Breaded_Fish__breaded_fish_1 | flat | 184 | +22 | +82 | +71 | 0.20 | 0.41 | 4.4 |
| Hashbrown__new_hashbrown_1 | pile | 670 | -1 | -79 | -76 | 0.46 | 0.10 | 8.7 |
| Breaded_Fish__breaded_fish_2 | irregular | 134 | +29 | +61 | +51 | 0.16 | 0.26 | 7.1 |
| Tuna_salad__new_tuna_salad_1 | pile | 101 | +0 | -59 | -41 | 0.26 | 0.13 | 1.2 |

### views per object (pm/ext median over n evenly spaced views, unclipped): n, median APE, MAPE, median signed

- N=1: n=290, 18.7, 30.7, +3.0
- N=3: n=290, 17.2, 28.8, +1.0
- N=5: n=290, 14.3, 25.0, +1.5
- N=8: n=290, 12.8, 22.9, +1.5