n scored = 290 (dev 139, test 151), watertight 125

### volume, dev (n=139)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 139 | +5.3 | +17.5 | 12.4 | 23.5 (17.3-31.4) | 48.0 | 423 |
| SAM3D shape fit (ICP, ext, clip, fill) | 139 | +9.2 | +18.7 | 24.5 | 37.4 (28.2-51.0) | 67.5 | 732 |
| SAM3D pm/ext median (no clip) | 139 | +10.2 | +19.6 | 25.2 | 37.6 (28.4-50.8) | 65.7 | 727 |
| SAM3D ext3 | 139 | +5.2 | +13.9 | 15.4 | 31.6 (23.1-43.2) | 62.4 | 612 |

### volume, test (held out) (n=151)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 151 | +4.7 | +21.9 | 13.1 | 28.5 (20.3-38.4) | 58.1 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 151 | +9.8 | +21.6 | 21.3 | 36.0 (28.5-44.3) | 72.5 | 358 |
| SAM3D pm/ext median (no clip) | 151 | +9.8 | +24.8 | 21.6 | 39.0 (29.5-50.6) | 76.5 | 581 |
| SAM3D ext3 | 151 | -1.6 | +18.2 | 16.4 | 38.9 (26.4-55.5) | 68.6 | 821 |

### volume, all (n=290)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 290 | +4.9 | +19.8 | 12.5 | 26.1 (20.7-32.3) | 53.1 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 290 | +9.7 | +20.2 | 23.4 | 36.7 (30.4-44.0) | 72.1 | 732 |
| SAM3D pm/ext median (no clip) | 290 | +10.0 | +22.4 | 23.9 | 38.3 (30.9-46.3) | 75.4 | 727 |
| SAM3D ext3 | 290 | +2.7 | +16.2 | 16.3 | 35.4 (27.2-45.1) | 64.6 | 821 |

### shape type: rounded single, dev (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | -5.3 | -7.7 | 11.8 | 11.7 (7.8-16.6) | 22.0 | 47 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | +5.3 | +8.2 | 25.3 | 25.0 (17.2-33.0) | 44.9 | 63 |
| SAM3D pm/ext median (no clip) | 21 | +4.9 | +8.5 | 25.8 | 25.2 (17.5-33.1) | 47.0 | 62 |
| SAM3D ext3 | 21 | -12.7 | -12.8 | 14.1 | 19.2 (13.4-26.4) | 36.1 | 64 |

### shape type: rounded single, test (n=46)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 46 | -7.1 | -3.9 | 8.5 | 9.5 (7.5-11.5) | 17.5 | 38 |
| SAM3D shape fit (ICP, ext, clip, fill) | 46 | +3.4 | +9.4 | 15.3 | 20.5 (14.9-27.0) | 38.9 | 110 |
| SAM3D pm/ext median (no clip) | 46 | +3.3 | +8.9 | 16.0 | 20.2 (14.8-26.7) | 37.1 | 111 |
| SAM3D ext3 | 46 | -12.9 | -16.0 | 13.3 | 17.4 (14.0-21.1) | 33.1 | 66 |

### shape type: flat, dev (n=38)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 38 | +3.0 | +10.7 | 7.3 | 14.8 (9.3-22.3) | 31.0 | 112 |
| SAM3D shape fit (ICP, ext, clip, fill) | 38 | +11.5 | +13.6 | 22.6 | 28.4 (20.9-37.9) | 48.7 | 124 |
| SAM3D pm/ext median (no clip) | 38 | +13.9 | +14.7 | 23.4 | 28.3 (21.0-37.7) | 47.0 | 123 |
| SAM3D ext3 | 38 | +10.4 | +21.9 | 19.8 | 30.3 (20.7-42.9) | 57.6 | 182 |

### shape type: flat, test (n=37)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 37 | +0.7 | +30.0 | 7.9 | 35.4 (13.9-70.0) | 63.0 | 534 |
| SAM3D shape fit (ICP, ext, clip, fill) | 37 | +15.5 | +33.1 | 19.3 | 44.6 (27.3-67.7) | 93.2 | 358 |
| SAM3D pm/ext median (no clip) | 37 | +15.5 | +39.2 | 19.6 | 48.1 (26.5-81.0) | 93.0 | 515 |
| SAM3D ext3 | 37 | +15.5 | +48.3 | 21.4 | 57.0 (27.5-102.9) | 110.8 | 702 |

### shape type: pile, dev (n=30)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 30 | +10.8 | +40.2 | 13.5 | 42.8 (19.8-74.4) | 90.4 | 423 |
| SAM3D shape fit (ICP, ext, clip, fill) | 30 | +7.2 | +36.0 | 23.2 | 57.9 (22.0-111.0) | 62.4 | 732 |
| SAM3D pm/ext median (no clip) | 30 | +7.9 | +35.9 | 24.8 | 57.6 (22.1-109.8) | 63.2 | 727 |
| SAM3D ext3 | 30 | +3.4 | +37.8 | 18.5 | 54.8 (22.5-101.1) | 72.0 | 612 |

### shape type: pile, test (n=21)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 21 | +29.6 | +68.8 | 29.6 | 71.7 (37.8-116.2) | 139.7 | 387 |
| SAM3D shape fit (ICP, ext, clip, fill) | 21 | -1.8 | +27.4 | 14.9 | 48.2 (18.7-89.5) | 85.2 | 324 |
| SAM3D pm/ext median (no clip) | 21 | -2.1 | +41.3 | 21.1 | 63.0 (21.8-129.7) | 83.1 | 581 |
| SAM3D ext3 | 21 | +27.1 | +74.3 | 29.4 | 85.0 (28.4-179.2) | 86.0 | 821 |

### shape type: irregular, dev (n=50)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 50 | +15.5 | +19.5 | 17.4 | 23.4 (17.5-30.5) | 44.7 | 112 |
| SAM3D shape fit (ICP, ext, clip, fill) | 50 | +8.6 | +16.7 | 30.0 | 37.2 (29.0-46.0) | 81.2 | 128 |
| SAM3D pm/ext median (no clip) | 50 | +7.6 | +18.4 | 28.3 | 37.9 (28.3-49.0) | 82.4 | 194 |
| SAM3D ext3 | 50 | +4.3 | +4.8 | 14.6 | 23.8 (17.7-30.7) | 54.2 | 91 |

### shape type: irregular, test (n=47)

| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |
|---|---|---|---|---|---|---|---|
| auto (carve + shell 0.7) | 47 | +19.4 | +19.8 | 19.4 | 22.4 (18.0-27.1) | 46.8 | 61 |
| SAM3D shape fit (ICP, ext, clip, fill) | 47 | +17.8 | +22.0 | 26.4 | 39.0 (28.1-51.6) | 73.1 | 169 |
| SAM3D pm/ext median (no clip) | 47 | +17.0 | +21.8 | 26.2 | 39.3 (28.6-51.8) | 81.5 | 169 |
| SAM3D ext3 | 47 | +4.1 | +2.9 | 13.5 | 25.0 (18.5-32.6) | 61.9 | 85 |

### shape fit quality vs GT mesh (dev + test; median over objects of the per-object median over views)

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 290 | 5.03 | 0.37 | 7.03 / 6.60 | 0.38 | 0.42 |
| rounded single | 67 | 5.54 | 0.31 | 9.99 / 9.77 | 0.52 | 0.53 |
| flat | 75 | 3.71 | 0.49 | 5.28 / 4.14 | 0.41 | 0.50 |
| pile | 51 | 5.54 | 0.35 | 6.94 / 5.93 | 0.25 | 0.31 |
| irregular | 97 | 5.20 | 0.37 | 7.29 / 7.23 | 0.35 | 0.39 |

shape quality, dev:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 139 | 4.86 | 0.39 | 6.50 / 5.97 | 0.38 | 0.41 |
| rounded single | 21 | 4.01 | 0.42 | 6.71 / 7.22 | 0.51 | 0.55 |
| flat | 38 | 4.39 | 0.40 | 5.99 / 5.58 | 0.41 | 0.50 |
| pile | 30 | 6.08 | 0.33 | 6.96 / 6.80 | 0.31 | 0.35 |
| irregular | 50 | 4.74 | 0.43 | 6.01 / 5.60 | 0.36 | 0.38 |

shape quality, test:

| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|---|
| all | 151 | 5.50 | 0.35 | 7.91 / 7.90 | 0.41 | 0.43 |
| rounded single | 46 | 6.27 | 0.29 | 11.60 / 11.70 | 0.53 | 0.52 |
| flat | 37 | 3.35 | 0.54 | 3.82 / 3.23 | 0.37 | 0.47 |
| pile | 21 | 5.50 | 0.38 | 6.19 / 4.63 | 0.21 | 0.26 |
| irregular | 47 | 6.88 | 0.29 | 10.86 / 10.34 | 0.35 | 0.40 |

Spearman(signed error of fit, GT box-fill) = -0.15 (n=290); Spearman(error, fitted fill - GT fill) = +0.47

### worst 10 held-out for the fit

| object | type | truth mL | auto % | fit % | ext3 % | GT fill | fit fill | hidden mm |
|---|---|---|---|---|---|---|---|---|
| Meatloaf__meatloaf_1 | flat | 51 | +534 | +358 | +702 | 0.04 | 0.36 | 6.3 |
| Beans__baked_bean_1 | pile | 75 | +239 | +324 | +821 | 0.04 | 0.48 | 7.5 |
| Hashbrown__new_hashbrown_2 | pile | 55 | +387 | +243 | +348 | 0.07 | 0.26 | 6.2 |
| Yogurt__yogurt_2 | irregular | 152 | +44 | +169 | +24 | 0.41 | 0.50 | 21.2 |
| Breaded_Fish__breaded_fish_2 | irregular | 134 | +61 | +168 | +84 | 0.16 | 0.29 | 7.2 |
| Breaded_Fish__breaded_fish_3 | irregular | 162 | +35 | +145 | +73 | 0.20 | 0.39 | 7.9 |
| Bacon__new_bacon_1 | flat | 37 | +116 | +142 | +178 | 0.08 | 0.23 | 2.4 |
| Cinnamon_Roll__cinnamon_bun_2 | rounded single | 211 | -3 | +110 | +18 | 0.46 | 0.48 | 10.7 |
| Yogurt__new_yogurt_4 | irregular | 144 | +51 | +109 | +27 | 0.39 | 0.55 | 12.5 |
| Fried_egg__new_fried_egg_1 | flat | 58 | +70 | +100 | +95 | 0.26 | 0.45 | 3.7 |

### views per object (pm/ext median over n evenly spaced views, unclipped): n, median APE, MAPE, median signed

- N=1: n=290, 23.9, 38.3, +10.0
- N=3: n=0, nan, nan, +nan
- N=5: n=0, nan, nan, +nan
- N=8: n=0, nan, nan, +nan