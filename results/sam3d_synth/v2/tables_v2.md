# v2 (after adapter fix) vs v1, val+test, same 132 items in both (A and B1 rows present, true volume > 1 mL, on the dish)


## all items (n = 132)

### v2

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 41.4 | 148.2 | -11.1 | -11.2 | -29.8 | 132 |
| plane / 1.28 (A) | 48.7 | 125.8 | -30.5 | -30.6 | -45.2 | 132 |
| plane / refit 1.25 (A) | 48.0 | 127.4 | -29.0 | -29.1 | -44.0 | 132 |
| plane envelope (B1 fuse) | 39.8 | 146.4 | -10.0 | -11.1 | -30.9 | 132 |
| auto k=0.5 (B1) | 28.8 | 121.0 | -15.4 | -13.3 | -35.8 | 132 |
| auto k=0.75 (B1) | 27.1 | 123.5 | -12.9 | -10.7 | -35.1 | 132 |
| auto k=1.0 (B1) | 26.1 | 125.1 | -11.9 | -9.1 | -34.7 | 132 |
| auto k=1.5 (B1) | 25.8 | 126.3 | -9.6 | -7.7 | -33.1 | 132 |
| SAM 3D extent-scaled (A, per-item median over views) | 54.0 | 74.4 | -44.4 | -48.0 | -64.4 | 130 |
| hybrid TSDF top + SAM underside (A) | 40.5 | 90.3 | -25.6 | -28.4 | -43.5 | 130 |
| GT ideal height map | 17.0 | 188.0 | +15.4 | +17.9 | +0.0 | 132 |

### v1

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 41.5 | 125.1 | -13.3 | -11.2 | -30.0 | 132 |
| plane / 1.28 (A) | 47.0 | 105.1 | -32.3 | -30.6 | -45.3 | 132 |
| plane / refit 1.25 (A) | 45.8 | 106.4 | -30.7 | -29.1 | -44.1 | 132 |
| plane envelope (B1 fuse) | 41.5 | 130.3 | -12.0 | -9.5 | -28.0 | 132 |
| auto k=0.5 (B1) | 27.3 | 103.6 | -10.9 | -11.0 | -34.9 | 132 |
| auto k=0.75 (B1) | 26.3 | 106.3 | -8.5 | -8.4 | -31.0 | 132 |
| auto k=1.0 (B1) | 27.4 | 107.8 | -7.1 | -6.8 | -30.1 | 132 |
| auto k=1.5 (B1) | 25.9 | 108.8 | -5.6 | -5.4 | -28.2 | 132 |
| SAM 3D extent-scaled (A, per-item median over views) | 49.3 | 74.9 | -36.6 | -44.9 | -63.0 | 130 |
| hybrid TSDF top + SAM underside (A) | 40.7 | 87.2 | -21.6 | -25.4 | -39.5 | 130 |
| GT ideal height map | 17.0 | 188.0 | +15.4 | +17.9 | +0.0 | 132 |


## excluding leaves / topping kinds (n = 114)

### v2

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 32.7 | 50.5 | -18.4 | -16.8 | -30.9 | 114 |
| plane / 1.28 (A) | 44.4 | 53.8 | -36.2 | -35.0 | -46.0 | 114 |
| plane / refit 1.25 (A) | 43.1 | 53.3 | -34.8 | -33.5 | -44.8 | 114 |
| plane envelope (B1 fuse) | 33.3 | 50.2 | -20.0 | -16.6 | -31.2 | 114 |
| auto k=0.5 (B1) | 24.2 | 38.5 | -19.4 | -18.1 | -32.6 | 114 |
| auto k=0.75 (B1) | 20.2 | 37.7 | -17.6 | -15.6 | -31.3 | 114 |
| auto k=1.0 (B1) | 18.9 | 37.3 | -16.0 | -14.1 | -30.3 | 114 |
| auto k=1.5 (B1) | 19.1 | 37.2 | -14.2 | -12.7 | -29.9 | 114 |
| SAM 3D extent-scaled (A, per-item median over views) | 52.0 | 51.6 | -48.7 | -49.6 | -57.3 | 112 |
| hybrid TSDF top + SAM underside (A) | 36.6 | 44.6 | -31.4 | -31.3 | -40.4 | 112 |
| GT ideal height map | 12.4 | 58.4 | +4.0 | +10.9 | +0.0 | 114 |

### v1

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 31.9 | 47.9 | -22.1 | -15.8 | -30.4 | 114 |
| plane / 1.28 (A) | 43.4 | 49.1 | -39.1 | -34.2 | -45.6 | 114 |
| plane / refit 1.25 (A) | 42.1 | 48.6 | -37.7 | -32.8 | -44.4 | 114 |
| plane envelope (B1 fuse) | 31.7 | 48.2 | -20.3 | -14.4 | -28.4 | 114 |
| auto k=0.5 (B1) | 23.2 | 33.2 | -17.1 | -15.2 | -29.6 | 114 |
| auto k=0.75 (B1) | 22.0 | 32.9 | -15.2 | -12.7 | -29.0 | 114 |
| auto k=1.0 (B1) | 21.2 | 32.9 | -13.8 | -11.1 | -27.4 | 114 |
| auto k=1.5 (B1) | 21.6 | 32.7 | -11.4 | -9.8 | -26.4 | 114 |
| SAM 3D extent-scaled (A, per-item median over views) | 46.6 | 48.0 | -42.7 | -46.7 | -57.2 | 112 |
| hybrid TSDF top + SAM underside (A) | 37.6 | 43.7 | -27.8 | -28.0 | -38.8 | 112 |
| GT ideal height map | 12.4 | 58.4 | +4.0 | +10.9 | +0.0 | 114 |


## plate (n = 75)

### v2

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 32.1 | 138.8 | -11.4 | -12.7 | -29.3 | 75 |
| plane / 1.28 (A) | 43.8 | 119.3 | -30.8 | -31.8 | -44.7 | 75 |
| plane / refit 1.25 (A) | 42.5 | 120.6 | -29.3 | -30.3 | -43.5 | 75 |
| plane envelope (B1 fuse) | 32.7 | 137.5 | -12.0 | -12.6 | -30.9 | 75 |
| auto k=0.5 (B1) | 20.5 | 114.6 | -14.7 | -13.6 | -35.7 | 75 |
| auto k=0.75 (B1) | 18.7 | 117.3 | -12.6 | -11.3 | -35.2 | 75 |
| auto k=1.0 (B1) | 17.6 | 118.5 | -10.4 | -10.2 | -34.8 | 75 |
| auto k=1.5 (B1) | 16.8 | 119.4 | -7.8 | -9.3 | -34.2 | 75 |
| SAM 3D extent-scaled (A, per-item median over views) | 52.5 | 79.7 | -42.5 | -49.4 | -65.0 | 73 |
| hybrid TSDF top + SAM underside (A) | 34.9 | 98.0 | -21.9 | -24.8 | -39.1 | 73 |
| GT ideal height map | 17.6 | 175.2 | +17.3 | +16.3 | +0.0 | 75 |

### v1

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 32.1 | 133.3 | -11.2 | -11.7 | -30.0 | 75 |
| plane / 1.28 (A) | 43.8 | 111.5 | -30.6 | -31.1 | -45.3 | 75 |
| plane / refit 1.25 (A) | 42.5 | 113.0 | -29.1 | -29.5 | -44.1 | 75 |
| plane envelope (B1 fuse) | 31.1 | 138.8 | -9.4 | -10.0 | -28.1 | 75 |
| auto k=0.5 (B1) | 23.6 | 112.5 | -8.8 | -10.7 | -31.7 | 75 |
| auto k=0.75 (B1) | 22.1 | 116.0 | -7.2 | -8.3 | -30.6 | 75 |
| auto k=1.0 (B1) | 22.3 | 117.6 | -7.0 | -7.2 | -30.0 | 75 |
| auto k=1.5 (B1) | 21.8 | 118.5 | -6.3 | -6.4 | -27.4 | 75 |
| SAM 3D extent-scaled (A, per-item median over views) | 45.6 | 76.6 | -36.6 | -45.7 | -64.1 | 73 |
| hybrid TSDF top + SAM underside (A) | 34.4 | 89.0 | -17.4 | -22.0 | -37.1 | 73 |
| GT ideal height map | 17.6 | 175.2 | +17.3 | +16.3 | +0.0 | 75 |


## bowl (n = 57)

### v2

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 56.4 | 160.6 | -8.1 | -9.4 | -30.4 | 57 |
| plane / 1.28 (A) | 64.1 | 134.5 | -28.2 | -29.2 | -45.6 | 57 |
| plane / refit 1.25 (A) | 63.3 | 136.4 | -26.6 | -27.6 | -44.4 | 57 |
| plane envelope (B1 fuse) | 54.8 | 158.1 | -7.9 | -9.2 | -30.9 | 57 |
| auto k=0.5 (B1) | 34.0 | 129.4 | -18.9 | -13.1 | -35.9 | 57 |
| auto k=0.75 (B1) | 33.1 | 131.8 | -17.2 | -10.0 | -35.1 | 57 |
| auto k=1.0 (B1) | 32.7 | 133.6 | -15.9 | -7.7 | -34.7 | 57 |
| auto k=1.5 (B1) | 31.3 | 135.4 | -13.9 | -5.7 | -32.7 | 57 |
| SAM 3D extent-scaled (A, per-item median over views) | 56.9 | 67.6 | -44.6 | -46.4 | -61.5 | 57 |
| hybrid TSDF top + SAM underside (A) | 49.1 | 80.5 | -33.2 | -32.8 | -52.3 | 57 |
| GT ideal height map | 16.3 | 204.8 | +12.0 | +19.9 | +0.0 | 57 |

### v1

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 50.7 | 114.3 | -14.9 | -10.5 | -31.6 | 57 |
| plane / 1.28 (A) | 59.8 | 96.6 | -33.5 | -30.1 | -46.6 | 57 |
| plane / refit 1.25 (A) | 58.9 | 97.8 | -32.0 | -28.5 | -45.4 | 57 |
| plane envelope (B1 fuse) | 51.1 | 119.1 | -15.1 | -8.9 | -24.4 | 57 |
| auto k=0.5 (B1) | 31.6 | 91.9 | -12.0 | -11.4 | -36.7 | 57 |
| auto k=0.75 (B1) | 31.4 | 93.6 | -9.3 | -8.4 | -34.1 | 57 |
| auto k=1.0 (B1) | 33.3 | 94.8 | -7.1 | -6.2 | -32.1 | 57 |
| auto k=1.5 (B1) | 31.4 | 95.9 | -4.4 | -4.2 | -30.3 | 57 |
| SAM 3D extent-scaled (A, per-item median over views) | 55.5 | 72.6 | -36.6 | -43.9 | -60.0 | 57 |
| hybrid TSDF top + SAM underside (A) | 47.7 | 85.0 | -28.9 | -29.4 | -46.8 | 57 |
| GT ideal height map | 16.3 | 204.8 | +12.0 | +19.9 | +0.0 | 57 |


## single / pile / piece only (nv3d + procedural_piece) (n = 114)

### v2

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 32.7 | 50.5 | -18.4 | -16.8 | -30.9 | 114 |
| plane / 1.28 (A) | 44.4 | 53.8 | -36.2 | -35.0 | -46.0 | 114 |
| plane / refit 1.25 (A) | 43.1 | 53.3 | -34.8 | -33.5 | -44.8 | 114 |
| plane envelope (B1 fuse) | 33.3 | 50.2 | -20.0 | -16.6 | -31.2 | 114 |
| auto k=0.5 (B1) | 24.2 | 38.5 | -19.4 | -18.1 | -32.6 | 114 |
| auto k=0.75 (B1) | 20.2 | 37.7 | -17.6 | -15.6 | -31.3 | 114 |
| auto k=1.0 (B1) | 18.9 | 37.3 | -16.0 | -14.1 | -30.3 | 114 |
| auto k=1.5 (B1) | 19.1 | 37.2 | -14.2 | -12.7 | -29.9 | 114 |
| SAM 3D extent-scaled (A, per-item median over views) | 52.0 | 51.6 | -48.7 | -49.6 | -57.3 | 112 |
| hybrid TSDF top + SAM underside (A) | 36.6 | 44.6 | -31.4 | -31.3 | -40.4 | 112 |
| GT ideal height map | 12.4 | 58.4 | +4.0 | +10.9 | +0.0 | 114 |

### v1

| estimator | median APE % | mean APE % | median signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|
| plane envelope (A) | 31.9 | 47.9 | -22.1 | -15.8 | -30.4 | 114 |
| plane / 1.28 (A) | 43.4 | 49.1 | -39.1 | -34.2 | -45.6 | 114 |
| plane / refit 1.25 (A) | 42.1 | 48.6 | -37.7 | -32.8 | -44.4 | 114 |
| plane envelope (B1 fuse) | 31.7 | 48.2 | -20.3 | -14.4 | -28.4 | 114 |
| auto k=0.5 (B1) | 23.2 | 33.2 | -17.1 | -15.2 | -29.6 | 114 |
| auto k=0.75 (B1) | 22.0 | 32.9 | -15.2 | -12.7 | -29.0 | 114 |
| auto k=1.0 (B1) | 21.2 | 32.9 | -13.8 | -11.1 | -27.4 | 114 |
| auto k=1.5 (B1) | 21.6 | 32.7 | -11.4 | -9.8 | -26.4 | 114 |
| SAM 3D extent-scaled (A, per-item median over views) | 46.6 | 48.0 | -42.7 | -46.7 | -57.2 | 112 |
| hybrid TSDF top + SAM underside (A) | 37.6 | 43.7 | -27.8 | -28.0 | -38.8 | 112 |
| GT ideal height map | 12.4 | 58.4 | +4.0 | +10.9 | +0.0 | 114 |


Plane envelope / GT height map (median [10th, 90th percentile]): v1: 0.70 [0.22, 1.12]; v2: 0.70 [0.16, 1.08]

fused cloud to GT frame (ICP) shift, mm, median: v1: 13.1; v2: 8.6

fitted plane offset vs exact table (mm) median/median|.|: v1: +0.72 / 2.14; v2: +0.80 / 2.10

v2 auto gate: 13 % of items fell back to plane
