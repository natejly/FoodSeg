# v3 (fixed physics) vs v2, val+test, 116 items passing the filter in both (75 soft/topping, 41 rigid)


## Volume, all items (n = 116)

| estimator | v3 median APE % | v3 mean APE % | v3 median signed % | v3 total bias % | n | v2 median APE | v2 median signed | d median APE | d median signed |
|---|---|---|---|---|---|---|---|---|---|
| plane envelope (A) | 36.9 | 120.9 | -8.2 | -10.7 | 116 | 43.1 | -14.3 | -6.2 | +6.1 |
| plane / 1.28 (A) | 43.5 | 103.8 | -28.3 | -30.2 | 116 | 51.7 | -33.1 | -8.2 | +4.8 |
| plane / refit 1.403 (A) | 48.5 | 99.5 | -34.6 | -36.3 | 116 | 50.6 | -31.6 | -2.1 | -3.0 |
| plane envelope (B1 fuse) | 37.2 | 120.4 | -8.0 | -11.1 | 116 | 40.5 | -13.3 | -3.3 | +5.3 |
| auto k=0.5 (B1) | 37.1 | 102.2 | -21.7 | -19.7 | 116 | 31.2 | -17.0 | +5.9 | -4.7 |
| auto k=1.0 (B1) | 30.9 | 108.0 | -13.1 | -14.4 | 116 | 27.7 | -12.6 | +3.1 | -0.5 |
| auto k=1.5 (B1) | 28.0 | 110.2 | -9.3 | -11.4 | 116 | 27.2 | -11.1 | +0.7 | +1.7 |
| SAM 3D extent-scaled (A) | 47.9 | 61.0 | -39.7 | -35.9 | 111 | 55.0 | -43.8 | -7.1 | +4.1 |
| hybrid TSDF top + SAM underside (A) | 40.7 | 65.9 | -15.7 | -19.0 | 111 | 41.5 | -25.2 | -0.8 | +9.5 |
| GT ideal height map | 12.8 | 147.1 | +0.2 | +16.7 | 116 | 12.8 | +4.9 | -0.1 | -4.7 |

### hidden-point distance, all items

| reconstruction | v3 hidden-pt median mm | v3 mean | n | v2 median | v2 mean |
|---|---|---|---|---|---|
| TSDF envelope | 3.49 | 4.80 | 116 | 3.85 | 4.76 |
| envelope + ellipsoid | 4.35 | 5.06 | 116 | 4.99 | 5.84 |
| SAM 3D (ext, ICP) | 6.57 | 7.30 | 111 | 9.45 | 10.00 |
| hybrid | 4.31 | 5.35 | 111 | 6.17 | 6.78 |


## Volume, rigid items only (underside GT valid) (n = 41)

| estimator | v3 median APE % | v3 mean APE % | v3 median signed % | v3 total bias % | n | v2 median APE | v2 median signed | d median APE | d median signed |
|---|---|---|---|---|---|---|---|---|---|
| plane envelope (A) | 47.3 | 222.4 | +12.0 | -3.5 | 41 | 57.8 | -26.7 | -10.5 | +38.7 |
| plane / 1.28 (A) | 43.8 | 174.1 | -12.5 | -24.6 | 41 | 61.6 | -42.7 | -17.8 | +30.2 |
| plane / refit 1.403 (A) | 48.7 | 160.2 | -20.2 | -31.2 | 41 | 60.7 | -41.4 | -12.0 | +21.3 |
| plane envelope (B1 fuse) | 42.6 | 220.3 | +4.8 | -4.2 | 41 | 58.2 | -27.5 | -15.6 | +32.3 |
| auto k=0.5 (B1) | 42.6 | 188.9 | -4.2 | -12.8 | 41 | 39.2 | -20.3 | +3.4 | +16.1 |
| auto k=1.0 (B1) | 39.8 | 206.2 | -3.4 | -9.5 | 41 | 37.4 | -16.8 | +2.4 | +13.5 |
| auto k=1.5 (B1) | 39.8 | 211.7 | +1.5 | -7.9 | 41 | 35.9 | -13.9 | +3.9 | +15.4 |
| SAM 3D extent-scaled (A) | 49.7 | 68.9 | -12.6 | -31.2 | 38 | 58.6 | -39.1 | -9.0 | +26.5 |
| hybrid TSDF top + SAM underside (A) | 35.0 | 98.8 | +13.4 | +14.0 | 38 | 45.5 | -13.8 | -10.5 | +27.1 |
| GT ideal height map | 76.1 | 302.8 | +76.1 | +53.1 | 41 | 59.8 | +59.8 | +16.4 | +16.4 |

### hidden-point distance, rigid items only (underside GT valid)

| reconstruction | v3 hidden-pt median mm | v3 mean | n | v2 median | v2 mean |
|---|---|---|---|---|---|
| TSDF envelope | 4.51 | 5.69 | 41 | 4.20 | 5.33 |
| envelope + ellipsoid | 5.27 | 6.24 | 41 | 5.67 | 6.59 |
| SAM 3D (ext, ICP) | 4.36 | 5.68 | 38 | 7.88 | 9.17 |
| hybrid | 3.94 | 4.70 | 38 | 5.42 | 6.92 |


## Volume, soft (MPM) + topping items only (n = 75)

| estimator | v3 median APE % | v3 mean APE % | v3 median signed % | v3 total bias % | n | v2 median APE | v2 median signed | d median APE | d median signed |
|---|---|---|---|---|---|---|---|---|---|
| plane envelope (A) | 27.4 | 65.4 | -14.1 | -13.5 | 75 | 32.1 | -9.0 | -4.7 | -5.1 |
| plane / 1.28 (A) | 43.3 | 65.3 | -32.9 | -32.4 | 75 | 46.7 | -28.9 | -3.4 | -4.0 |
| plane / refit 1.403 (A) | 48.3 | 66.3 | -38.8 | -38.3 | 75 | 45.5 | -27.3 | +2.7 | -11.5 |
| plane envelope (B1 fuse) | 28.1 | 65.8 | -15.4 | -13.8 | 75 | 32.7 | -7.9 | -4.6 | -7.6 |
| auto k=0.5 (B1) | 35.7 | 54.8 | -24.1 | -22.4 | 75 | 28.0 | -15.0 | +7.7 | -9.1 |
| auto k=1.0 (B1) | 28.6 | 54.4 | -17.6 | -16.4 | 75 | 24.2 | -10.1 | +4.4 | -7.6 |
| auto k=1.5 (B1) | 26.6 | 54.7 | -14.8 | -12.8 | 75 | 21.9 | -8.7 | +4.7 | -6.1 |
| SAM 3D extent-scaled (A) | 47.9 | 57.0 | -42.6 | -37.6 | 73 | 52.6 | -44.4 | -4.7 | +1.9 |
| hybrid TSDF top + SAM underside (A) | 42.4 | 48.8 | -33.6 | -30.9 | 73 | 40.5 | -32.3 | +1.8 | -1.3 |
| GT ideal height map | 8.6 | 62.0 | -5.0 | +2.5 | 75 | 9.7 | -3.7 | -1.1 | -1.3 |

### hidden-point distance, soft (MPM) + topping items only

| reconstruction | v3 hidden-pt median mm | v3 mean | n | v2 median | v2 mean |
|---|---|---|---|---|---|
| TSDF envelope | 2.96 | 4.31 | 75 | 3.44 | 4.44 |
| envelope + ellipsoid | 3.91 | 4.42 | 75 | 4.56 | 5.43 |
| SAM 3D (ext, ICP) | 7.96 | 8.15 | 73 | 9.82 | 10.42 |
| hybrid | 4.97 | 5.69 | 73 | 6.49 | 6.71 |


## Volume, excluding leaves / topping kinds (n = 100)

| estimator | v3 median APE % | v3 mean APE % | v3 median signed % | v3 total bias % | n | v2 median APE | v2 median signed | d median APE | d median signed |
|---|---|---|---|---|---|---|---|---|---|
| plane envelope (A) | 28.1 | 49.8 | -13.6 | -16.0 | 100 | 34.9 | -22.6 | -6.8 | +9.1 |
| plane / 1.28 (A) | 38.1 | 52.3 | -32.5 | -34.4 | 100 | 47.1 | -39.5 | -9.0 | +7.1 |
| plane / refit 1.403 (A) | 43.5 | 54.3 | -38.4 | -40.1 | 100 | 46.0 | -38.2 | -2.4 | -0.2 |
| plane envelope (B1 fuse) | 30.1 | 49.8 | -14.7 | -16.4 | 100 | 36.1 | -23.0 | -6.0 | +8.3 |
| auto k=0.5 (B1) | 33.4 | 45.0 | -24.2 | -24.2 | 100 | 28.0 | -20.4 | +5.4 | -3.8 |
| auto k=1.0 (B1) | 24.8 | 42.9 | -18.3 | -19.4 | 100 | 23.2 | -16.7 | +1.6 | -1.6 |
| auto k=1.5 (B1) | 24.6 | 42.4 | -15.4 | -16.5 | 100 | 22.5 | -15.2 | +2.1 | -0.2 |
| SAM 3D extent-scaled (A) | 47.1 | 55.0 | -42.0 | -36.9 | 97 | 52.6 | -45.3 | -5.5 | +3.4 |
| hybrid TSDF top + SAM underside (A) | 35.8 | 45.3 | -24.6 | -20.7 | 97 | 39.8 | -31.0 | -4.0 | +6.3 |
| GT ideal height map | 10.1 | 43.7 | -2.9 | +9.5 | 100 | 11.5 | -0.5 | -1.4 | -2.3 |

### hidden-point distance, excluding leaves / topping kinds

| reconstruction | v3 hidden-pt median mm | v3 mean | n | v2 median | v2 mean |
|---|---|---|---|---|---|
| TSDF envelope | 3.49 | 4.96 | 100 | 4.16 | 4.82 |
| envelope + ellipsoid | 4.44 | 5.21 | 100 | 5.09 | 5.97 |
| SAM 3D (ext, ICP) | 7.81 | 7.92 | 97 | 10.08 | 10.54 |
| hybrid | 4.85 | 5.70 | 97 | 6.72 | 7.11 |


Plane envelope / GT height map, median [p10, p90]: v2: 0.72 [0.16, 1.08]; v3: 0.74 [0.27, 1.07]

v3 auto gate: 35 % of items fell back to plane
