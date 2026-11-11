n scored = 290 (dev 139, test 151), watertight 125

### volume, dev (n=139)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 139 | +3.4 | +14.1 | 5.5 | 16.6 (11.0-23.3) | 42.1 | 355 |
| SAM3D shape fit (ICP, ext, clip, fill) | 139 | -13.2 | -11.0 | 16.0 | 20.0 (16.9-23.5) | 41.8 | 177 |
| SAM3D pm/ext median (no clip) | 139 | -13.6 | -10.6 | 15.9 | 19.7 (16.6-23.0) | 38.4 | 170 |
| SAM3D ext3 | 139 | -0.9 | +2.0 | 10.8 | 16.7 (12.8-21.7) | 30.8 | 265 |

### volume, test (held out) (n=151)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 151 | +2.3 | +15.8 | 4.5 | 18.4 (10.9-27.7) | 34.3 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 151 | -12.8 | -10.3 | 15.4 | 23.0 (18.3-28.1) | 44.1 | 272 |
| SAM3D pm/ext median (no clip) | 151 | -12.6 | -7.8 | 15.5 | 24.6 (18.4-32.6) | 42.7 | 477 |
| SAM3D ext3 | 151 | -0.2 | +5.1 | 11.8 | 22.3 (14.5-32.7) | 36.7 | 661 |

### volume, all (n=290)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 290 | +2.5 | +15.0 | 4.9 | 17.5 (12.5-23.5) | 37.9 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 290 | -13.0 | -10.6 | 15.9 | 21.6 (18.7-24.7) | 42.5 | 272 |
| SAM3D pm/ext median (no clip) | 290 | -12.7 | -9.1 | 15.8 | 22.3 (18.7-26.5) | 42.0 | 477 |
| SAM3D ext3 | 290 | -0.5 | +3.6 | 11.0 | 19.6 (15.0-25.6) | 32.6 | 661 |

### shape type: rounded single, dev (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | -0.8 | -2.9 | 2.4 | 5.7 (2.3-10.8) | 9.1 | 48 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -6.5 | -10.7 | 8.5 | 13.4 (8.0-19.4) | 31.7 | 47 |
| SAM3D pm/ext median (no clip) | 21 | -8.0 | -10.3 | 8.9 | 13.3 (8.4-18.8) | 31.7 | 43 |
| SAM3D ext3 | 21 | -8.2 | -9.5 | 10.4 | 13.5 (8.8-18.8) | 29.5 | 44 |

### shape type: rounded single, test (n=46)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 46 | -2.7 | -2.1 | 2.9 | 3.2 (2.6-3.8) | 6.2 | 8 |
| SAM3D shape fit (ICP, ext, clip, fill) | 46 | -6.2 | -10.3 | 8.0 | 12.5 (8.8-16.8) | 27.6 | 68 |
| SAM3D pm/ext median (no clip) | 46 | -6.0 | -10.0 | 8.5 | 12.7 (9.0-17.0) | 27.7 | 68 |
| SAM3D ext3 | 46 | -5.1 | -7.8 | 7.2 | 11.3 (8.1-15.3) | 21.5 | 65 |

### shape type: flat, dev (n=38)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 38 | +7.2 | +16.1 | 7.2 | 16.8 (9.8-26.6) | 39.4 | 149 |
| SAM3D shape fit (ICP, ext, clip, fill) | 38 | -17.8 | -17.3 | 18.7 | 21.3 (17.0-26.0) | 39.4 | 68 |
| SAM3D pm/ext median (no clip) | 38 | -18.6 | -16.4 | 19.2 | 21.2 (17.0-25.9) | 38.7 | 67 |
| SAM3D ext3 | 38 | -5.5 | -0.2 | 11.3 | 15.1 (10.5-22.0) | 27.2 | 109 |

### shape type: flat, test (n=37)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 37 | +8.6 | +32.1 | 8.6 | 33.7 (13.6-67.3) | 57.8 | 533 |
| SAM3D shape fit (ICP, ext, clip, fill) | 37 | -12.9 | -7.3 | 25.5 | 29.4 (18.3-46.2) | 44.0 | 272 |
| SAM3D pm/ext median (no clip) | 37 | -12.9 | -0.6 | 24.9 | 35.3 (19.1-63.8) | 44.2 | 477 |
| SAM3D ext3 | 37 | +0.4 | +20.0 | 14.0 | 37.6 (15.8-76.4) | 48.5 | 661 |

### shape type: pile, dev (n=30)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 30 | +8.2 | +31.0 | 8.2 | 32.2 (12.8-59.2) | 53.5 | 355 |
| SAM3D shape fit (ICP, ext, clip, fill) | 30 | -12.1 | -3.5 | 15.9 | 25.2 (15.4-38.2) | 39.3 | 177 |
| SAM3D pm/ext median (no clip) | 30 | -11.1 | -3.5 | 15.1 | 24.4 (14.9-36.4) | 38.8 | 170 |
| SAM3D ext3 | 30 | +6.6 | +18.6 | 10.7 | 26.1 (12.4-45.7) | 56.5 | 265 |

### shape type: pile, test (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | +19.3 | +46.9 | 19.3 | 47.6 (15.5-93.1) | 66.9 | 350 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -20.9 | -12.0 | 30.4 | 41.6 (25.4-61.7) | 87.7 | 175 |
| SAM3D pm/ext median (no clip) | 21 | -21.5 | -7.9 | 28.2 | 43.6 (25.1-69.7) | 88.5 | 236 |
| SAM3D ext3 | 21 | +1.0 | +16.4 | 18.1 | 41.5 (15.9-77.2) | 86.4 | 260 |

### shape type: irregular, dev (n=50)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 50 | +3.2 | +9.5 | 5.7 | 11.6 (7.6-16.3) | 28.9 | 71 |
| SAM3D shape fit (ICP, ext, clip, fill) | 50 | -12.6 | -11.0 | 15.5 | 18.8 (15.1-22.6) | 46.0 | 57 |
| SAM3D pm/ext median (no clip) | 50 | -11.2 | -10.5 | 15.2 | 18.5 (14.9-22.3) | 41.0 | 54 |
| SAM3D ext3 | 50 | +1.3 | -1.6 | 10.3 | 13.5 (10.3-17.0) | 25.9 | 50 |

### shape type: irregular, test (n=47)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 47 | +2.7 | +6.7 | 4.0 | 8.2 (5.6-11.2) | 23.4 | 43 |
| SAM3D shape fit (ICP, ext, clip, fill) | 47 | -13.7 | -11.8 | 17.3 | 19.8 (16.1-23.8) | 39.1 | 63 |
| SAM3D pm/ext median (no clip) | 47 | -12.7 | -11.3 | 16.2 | 19.5 (15.7-23.5) | 39.9 | 63 |
| SAM3D ext3 | 47 | +3.2 | +0.8 | 10.2 | 12.4 (9.5-15.4) | 29.0 | 43 |

### shape fit quality vs GT mesh (dev + test; median over objects of the per-object median over views)

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 290 | 3.30 | 0.59 | 4.39 / 3.58 | 0.38 | 0.38 |
| rounded single | 67 | 2.36 | 0.72 | 3.29 / 3.13 | 0.52 | 0.50 |
| flat | 75 | 3.32 | 0.60 | 4.13 / 3.43 | 0.41 | 0.44 |
| pile | 51 | 4.07 | 0.50 | 4.95 / 4.03 | 0.25 | 0.24 |
| irregular | 97 | 3.35 | 0.57 | 4.74 / 3.98 | 0.35 | 0.35 |

shape quality, dev:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 139 | 3.41 | 0.57 | 4.42 / 3.53 | 0.38 | 0.38 |
| rounded single | 21 | 2.43 | 0.69 | 3.87 / 3.58 | 0.51 | 0.51 |
| flat | 38 | 3.38 | 0.60 | 4.10 / 3.47 | 0.41 | 0.43 |
| pile | 30 | 3.90 | 0.51 | 4.67 / 3.80 | 0.31 | 0.34 |
| irregular | 50 | 3.36 | 0.57 | 4.54 / 3.47 | 0.36 | 0.36 |

shape quality, test:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 151 | 3.02 | 0.61 | 4.36 / 3.73 | 0.41 | 0.38 |
| rounded single | 46 | 2.26 | 0.73 | 3.27 / 2.99 | 0.53 | 0.49 |
| flat | 37 | 3.19 | 0.60 | 4.19 / 3.10 | 0.37 | 0.44 |
| pile | 21 | 4.42 | 0.48 | 5.90 / 4.09 | 0.21 | 0.21 |
| irregular | 47 | 3.21 | 0.58 | 4.90 / 4.77 | 0.35 | 0.34 |

Spearman(signed error of fit, GT box-fill) = -0.04 (n=290); Spearman(error, fitted fill - GT fill) = +0.41

### worst 10 held-out for the fit

| object | type | truth mL | auto % | fit % | ext3 % | GT fill | fit fill | hidden mm |
|---|---|---|---|---|---|---|---|---|
| Meatloaf__meatloaf_1 | flat | 51 | +533 | +272 | +661 | 0.04 | 0.30 | 7.9 |
| Beans__baked_bean_1 | pile | 75 | +289 | +175 | +260 | 0.04 | 0.15 | 8.6 |
| Hashbrown__new_hashbrown_2 | pile | 55 | +350 | +124 | +226 | 0.07 | 0.19 | 4.6 |
| Hashbrown__new_hashbrown_1 | pile | 670 | -1 | -88 | -86 | 0.46 | 0.06 | 8.7 |
| Tuna_salad__new_tuna_salad_1 | pile | 101 | +0 | -76 | -64 | 0.26 | 0.08 | 1.3 |
| Tortilla__new_tortilla_4 | flat | 102 | +31 | -70 | -49 | 0.47 | 0.31 | 5.9 |
| Baked_Potato__potato_2 | rounded single | 260 | -0 | -68 | -65 | 0.52 | 0.17 | 6.4 |
| Breaded_Fish__breaded_fish_3 | irregular | 162 | +27 | +63 | +28 | 0.20 | 0.28 | 4.3 |
| Tortilla__tortilla_1 | flat | 89 | +16 | -57 | +10 | 0.37 | 0.49 | 23.4 |
| Burrito__burrito_2 | rounded single | 543 | +1 | -55 | -54 | 0.61 | 0.48 | 22.3 |

### views per object (pm/ext median over n evenly spaced views, unclipped): n, median APE, MAPE, median signed

- N=1: n=290, 17.7, 28.6, -12.3
- N=3: n=290, 18.0, 27.1, -13.3
- N=5: n=290, 16.4, 23.5, -13.2
- N=8: n=290, 15.8, 22.3, -12.7