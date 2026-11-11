n scored = 290 (dev 139, test 151), watertight 125

### volume, dev (n=139)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 139 | +5.3 | +17.5 | 12.4 | 23.5 (17.3-31.4) | 48.0 | 423 |
| SAM3D shape fit (ICP, ext, clip, fill) | 139 | -7.1 | -1.3 | 18.8 | 29.4 (23.3-37.5) | 61.5 | 449 |
| SAM3D pm/ext median (no clip) | 139 | -7.1 | -0.8 | 19.1 | 30.0 (23.7-38.5) | 61.2 | 456 |
| SAM3D ext3 | 139 | -11.4 | -5.3 | 17.3 | 27.7 (21.8-34.9) | 57.3 | 379 |

### volume, test (held out) (n=151)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 151 | +4.7 | +21.9 | 13.1 | 28.5 (20.3-38.4) | 58.1 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 151 | -6.8 | +1.6 | 19.3 | 30.5 (24.9-36.3) | 66.5 | 250 |
| SAM3D pm/ext median (no clip) | 151 | -6.6 | +5.3 | 19.6 | 33.1 (25.7-41.7) | 65.9 | 449 |
| SAM3D ext3 | 151 | -12.5 | -0.9 | 19.5 | 34.3 (24.5-46.5) | 65.0 | 642 |

### volume, all (n=290)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 290 | +4.9 | +19.8 | 12.5 | 26.1 (20.7-32.3) | 53.1 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 290 | -6.9 | +0.2 | 19.2 | 30.0 (25.5-34.6) | 63.4 | 449 |
| SAM3D pm/ext median (no clip) | 290 | -6.9 | +2.4 | 19.2 | 31.6 (26.4-37.2) | 62.7 | 456 |
| SAM3D ext3 | 290 | -11.8 | -3.0 | 19.2 | 31.1 (25.1-38.1) | 60.9 | 642 |

### shape type: rounded single, dev (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | -5.3 | -7.7 | 11.8 | 11.7 (7.8-16.6) | 22.0 | 47 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -7.1 | -5.9 | 17.4 | 20.1 (13.5-28.3) | 34.7 | 79 |
| SAM3D pm/ext median (no clip) | 21 | -7.7 | -9.1 | 19.2 | 22.0 (14.9-30.6) | 46.8 | 79 |
| SAM3D ext3 | 21 | -21.0 | -25.9 | 21.0 | 27.0 (18.9-36.1) | 57.0 | 80 |

### shape type: rounded single, test (n=46)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 46 | -7.1 | -3.9 | 8.5 | 9.5 (7.5-11.5) | 17.5 | 38 |
| SAM3D shape fit (ICP, ext, clip, fill) | 46 | -6.7 | -4.3 | 14.7 | 18.8 (14.2-24.1) | 35.2 | 86 |
| SAM3D pm/ext median (no clip) | 46 | -6.6 | -4.6 | 15.1 | 19.1 (14.2-24.9) | 35.1 | 87 |
| SAM3D ext3 | 46 | -22.8 | -26.0 | 22.8 | 26.2 (22.0-31.1) | 43.0 | 81 |

### shape type: flat, dev (n=38)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 38 | +3.0 | +10.7 | 7.3 | 14.8 (9.3-22.3) | 31.0 | 112 |
| SAM3D shape fit (ICP, ext, clip, fill) | 38 | -8.5 | -7.2 | 15.9 | 21.7 (16.5-27.3) | 45.2 | 67 |
| SAM3D pm/ext median (no clip) | 38 | -6.9 | -5.6 | 15.5 | 21.1 (15.9-26.8) | 45.7 | 68 |
| SAM3D ext3 | 38 | -7.3 | +0.6 | 14.6 | 22.7 (16.0-31.0) | 45.3 | 112 |

### shape type: flat, test (n=37)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 37 | +0.7 | +30.0 | 7.9 | 35.4 (13.9-70.0) | 63.0 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 37 | -1.8 | +8.4 | 22.3 | 34.0 (21.8-50.8) | 69.1 | 250 |
| SAM3D pm/ext median (no clip) | 37 | -1.8 | +13.7 | 22.3 | 37.3 (22.0-60.6) | 65.3 | 366 |
| SAM3D ext3 | 37 | -4.7 | +20.1 | 19.4 | 42.8 (21.9-75.3) | 73.8 | 507 |

### shape type: pile, dev (n=30)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 30 | +10.8 | +40.2 | 13.5 | 42.8 (19.8-74.4) | 90.4 | 423 |
| SAM3D shape fit (ICP, ext, clip, fill) | 30 | -6.1 | +8.5 | 15.4 | 43.0 (18.5-76.3) | 71.9 | 449 |
| SAM3D pm/ext median (no clip) | 30 | -7.1 | +7.7 | 18.6 | 44.2 (19.9-78.4) | 65.0 | 456 |
| SAM3D ext3 | 30 | -11.9 | +10.0 | 24.0 | 44.7 (23.3-73.6) | 60.9 | 379 |

### shape type: pile, test (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | +29.6 | +68.8 | 29.6 | 71.7 (37.8-116.2) | 139.7 | 387 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -22.3 | +0.2 | 28.7 | 45.4 (26.3-72.0) | 73.6 | 211 |
| SAM3D pm/ext median (no clip) | 21 | -16.6 | +13.2 | 28.3 | 57.1 (26.4-108.0) | 74.9 | 449 |
| SAM3D ext3 | 21 | +4.2 | +39.8 | 13.6 | 62.6 (17.6-136.3) | 62.6 | 642 |

### shape type: irregular, dev (n=50)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 50 | +15.5 | +19.5 | 17.4 | 23.4 (17.5-30.5) | 44.7 | 112 |
| SAM3D shape fit (ICP, ext, clip, fill) | 50 | -6.6 | -0.7 | 23.4 | 31.0 (24.4-37.5) | 65.5 | 102 |
| SAM3D pm/ext median (no clip) | 50 | -6.6 | +1.3 | 23.0 | 31.6 (24.6-39.3) | 64.5 | 132 |
| SAM3D ext3 | 50 | -9.4 | -10.3 | 14.5 | 21.5 (16.4-27.2) | 53.4 | 73 |

### shape type: irregular, test (n=47)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 47 | +19.4 | +19.8 | 19.4 | 22.4 (18.0-27.1) | 46.8 | 61 |
| SAM3D shape fit (ICP, ext, clip, fill) | 47 | +2.9 | +2.8 | 20.6 | 32.5 (24.3-42.0) | 84.1 | 121 |
| SAM3D pm/ext median (no clip) | 47 | +4.6 | +4.9 | 20.6 | 32.7 (24.3-42.0) | 84.3 | 122 |
| SAM3D ext3 | 47 | -7.1 | -11.1 | 15.8 | 22.8 (16.6-29.9) | 57.2 | 92 |

### shape fit quality vs GT mesh (dev + test; median over objects of the per-object median over views)

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 290 | 5.07 | 0.37 | 7.07 / 6.73 | 0.38 | 0.36 |
| rounded single | 67 | 5.58 | 0.32 | 10.03 / 9.90 | 0.52 | 0.48 |
| flat | 75 | 3.77 | 0.49 | 5.32 / 4.03 | 0.41 | 0.40 |
| pile | 51 | 5.62 | 0.34 | 6.98 / 5.55 | 0.25 | 0.24 |
| irregular | 97 | 5.21 | 0.38 | 7.36 / 7.24 | 0.35 | 0.33 |

shape quality, dev:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 139 | 4.79 | 0.39 | 6.57 / 5.90 | 0.38 | 0.35 |
| rounded single | 21 | 3.78 | 0.43 | 6.71 / 7.22 | 0.51 | 0.50 |
| flat | 38 | 4.28 | 0.40 | 6.29 / 5.75 | 0.41 | 0.41 |
| pile | 30 | 6.06 | 0.34 | 7.02 / 6.87 | 0.31 | 0.30 |
| irregular | 50 | 4.73 | 0.43 | 6.07 / 5.70 | 0.36 | 0.33 |

shape quality, test:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 151 | 5.51 | 0.36 | 7.99 / 7.79 | 0.41 | 0.37 |
| rounded single | 46 | 6.16 | 0.29 | 11.74 / 11.89 | 0.53 | 0.47 |
| flat | 37 | 3.40 | 0.54 | 3.66 / 3.06 | 0.37 | 0.40 |
| pile | 21 | 5.55 | 0.37 | 6.37 / 4.72 | 0.21 | 0.20 |
| irregular | 47 | 6.99 | 0.30 | 11.02 / 10.19 | 0.35 | 0.35 |

Spearman(signed error of fit, GT box-fill) = -0.10 (n=290); Spearman(error, fitted fill - GT fill) = +0.46

### worst 10 held-out for the fit

| object | type | truth mL | auto % | fit % | ext3 % | GT fill | fit fill | hidden mm |
|---|---|---|---|---|---|---|---|---|
| Meatloaf__meatloaf_1 | flat | 51 | +534 | +250 | +507 | 0.04 | 0.27 | 6.5 |
| Beans__baked_bean_1 | pile | 75 | +239 | +211 | +642 | 0.04 | 0.36 | 7.4 |
| Hashbrown__new_hashbrown_2 | pile | 55 | +387 | +185 | +276 | 0.07 | 0.20 | 6.3 |
| Yogurt__yogurt_2 | irregular | 152 | +44 | +121 | +7 | 0.41 | 0.42 | 21.3 |
| Bacon__new_bacon_1 | flat | 37 | +116 | +119 | +153 | 0.08 | 0.21 | 2.7 |
| Breaded_Fish__breaded_fish_2 | irregular | 134 | +61 | +114 | +45 | 0.16 | 0.23 | 7.3 |
| Breaded_Fish__breaded_fish_3 | irregular | 162 | +35 | +100 | +41 | 0.20 | 0.32 | 8.0 |
| Onion__new_onion_1 | irregular | 294 | +2 | -87 | -92 | 0.44 | 0.06 | 48.2 |
| Cinnamon_Roll__cinnamon_bun_2 | rounded single | 211 | -3 | +86 | +5 | 0.46 | 0.43 | 10.7 |
| Yogurt__new_yogurt_4 | irregular | 144 | +51 | +86 | +16 | 0.39 | 0.48 | 12.4 |

### views per object (pm/ext median over n evenly spaced views, unclipped): n, median APE, MAPE, median signed

- N=1: n=290, 19.2, 31.6, -6.9
- N=3: n=0, nan, nan, +nan
- N=5: n=0, nan, nan, +nan
- N=8: n=0, nan, nan, +nan