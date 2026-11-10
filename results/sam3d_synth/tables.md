# Tables (fit on train (240 scenes), evaluated on val+test (50 scenes))

Refit (train, weighted envelope/volume from gt.json): all 1.252 (n=865), plate 1.243, bowl 1.265; per kind: piece 0.98 (n=276), single 1.44 (n=301), topping 4.93 (n=67), leaves 17.16 (n=50), pile 1.50 (n=171)

## Volume error vs true volume, n = 130 items (items with a SAM 3D result, a TSDF envelope, true volume > 1 mL, on the dish), 50 scenes

| estimator | median APE % | mean APE % | median signed % | mean signed % | n |
|---|---|---|---|---|---|
| GT ideal height map (gt envelope) | 17.3 | 190.7 | +16.3 | +184.6 | 130 |
| env raw (mesh_prism closing) | 41.5 | 126.1 | -12.8 | +79.9 | 130 |
| env / 1.28 | 46.8 | 105.7 | -31.9 | +40.6 | 130 |
| env / table ratio (by name) | 35.4 | 52.6 | -26.0 | -8.0 | 130 |
| env / refit all (1.25) | 45.6 | 107.0 | -30.4 | +43.7 | 130 |
| env / refit by kind | 38.8 | 46.9 | -26.8 | -20.6 | 130 |
| ellipsoid completion | 109.8 | 1560.7 | +109.8 | +1554.8 | 130 |
| space carving (12 views) | 103.3 | 400.5 | +103.3 | +390.0 | 130 |
| SAM 3D raw (pose scale) | 55.6 | 68.7 | -44.4 | -10.9 | 130 |
| SAM 3D extent-scaled | 49.3 | 74.9 | -36.6 | -0.5 | 130 |
| hybrid (TSDF top + SAM underside) | 40.7 | 87.2 | -21.6 | +41.1 | 130 |

Total-volume bias (sum of estimates / sum of true - 1, %):

| estimator | total bias % |
|---|---|
| GT ideal height map (gt envelope) | +17.9 |
| env raw (mesh_prism closing) | -11.1 |
| env / 1.28 | -30.6 |
| env / table ratio (by name) | -22.5 |
| env / refit all (1.25) | -29.0 |
| env / refit by kind | -20.6 |
| ellipsoid completion | +1103.2 |
| space carving (12 views) | +46.3 |
| SAM 3D raw (pose scale) | -19.7 |
| SAM 3D extent-scaled | -44.9 |
| hybrid (TSDF top + SAM underside) | -25.4 |

Target = GT volume above the container surface (what a top-surface method can see at most), n = 99: env / 1.28 median APE 88.0 %, median signed +84.8 %; SAM 3D extent-scaled median APE 76.1 %, median signed +40.9 %

## Envelope error decomposition (% of true volume; signed)

envelope - gt_envelope = what the TSDF/top surface/labels get wrong (visible side); gt_envelope - true = the closing of the hidden underside straight down (the 1.28 term).

| term | median % | mean % | n |
|---|---|---|---|
| TSDF top surface (env - gt_env) | -44.7 | -104.7 | 130 |
| underside closing (gt_env - true) | +16.3 | +184.6 | 130 |

## Geometry vs GT surface (median over items [mean]), n = 131

| reconstruction | Chamfer mm | F@3mm | hidden-pt dist mm | hidden within 3 mm | contact-pt dist mm | visible-rest dist mm |
|---|---|---|---|---|---|---|
| TSDF envelope (no completion) | 4.05 [4.64] | 0.54 [0.57] | 3.85 [4.79] | 0.44 [0.48] | 3.44 [4.27] | 2.10 [2.74] |
| envelope + ellipsoid underside completion | 10.15 [15.55] | 0.22 [0.29] | 5.23 [6.25] | 0.28 [0.33] | 4.70 [5.62] | 3.06 [3.75] |
| SAM 3D (extent-scaled, ICP-aligned) | 5.99 [6.16] | 0.37 [0.40] | 8.75 [9.50] | 0.17 [0.27] | 11.26 [11.98] | 3.61 [4.48] |
| hybrid: TSDF top + SAM 3D underside | 4.35 [4.68] | 0.53 [0.53] | 5.95 [6.74] | 0.31 [0.35] | 6.66 [7.45] | 2.14 [2.66] |

## By container

| group | n | env/1.28 APE / signed % | env/refit APE / signed % | SAM ext APE / signed % | hidden dist env mm | ellip mm | SAM mm |
|---|---|---|---|---|---|---|---|
| plate | 73 | 42 / -30 | 40 / -29 | 46 / -37 | 3.9 | 4.4 | 7.7 |
| bowl | 57 | 60 / -34 | 59 / -32 | 55 / -37 | 3.9 | 6.4 | 10.3 |


## By visible_surface_frac (terciles: <0.49, <0.63, rest)

| group | n | env/1.28 APE / signed % | env/refit APE / signed % | SAM ext APE / signed % | hidden dist env mm | ellip mm | SAM mm |
|---|---|---|---|---|---|---|---|
| low | 43 | 43 / -41 | 42 / -40 | 49 / -47 | 4.0 | 5.6 | 11.1 |
| mid | 43 | 42 / -31 | 40 / -29 | 40 / -35 | 3.5 | 4.2 | 6.7 |
| high | 44 | 62 / -6 | 61 / -4 | 64 / -32 | 4.4 | 6.4 | 7.6 |


## By item source / kind

| group | n | env/1.28 APE / signed % | env/refit APE / signed % | SAM ext APE / signed % | hidden dist env mm | ellip mm | SAM mm |
|---|---|---|---|---|---|---|---|
| nv3d | 51 | 55 / -45 | 54 / -44 | 49 / -43 | 4.7 | 7.1 | 8.9 |
| procedural_leaves | 10 | 671 / +671 | 688 / +688 | 140 / +140 | 3.6 | 5.3 | 3.0 |
| procedural_piece | 61 | 40 / -34 | 39 / -32 | 46 / -43 | 3.3 | 4.7 | 10.3 |
| procedural_topping | 8 | 147 / +147 | 153 / +153 | 43 / -16 | 4.2 | 4.9 | 3.2 |


Spearman of visible_surface_frac vs error:

| quantity | rho | p | n |
|---|---|---|---|
| env/1.28 |err| | +0.16 | 0.075 | 130 |
| SAM ext |err| | +0.16 | 0.078 | 130 |
| env hidden dist | -0.02 | 0.796 | 130 |
| SAM hidden dist | -0.31 | 0.000 | 130 |


## Envelope vs number of views (GT-labelled points, same items per row only if they survive)

| views | n | raw APE / signed % | /1.28 APE / signed % |
|---|---|---|---|
| 1 (most top-down) | 0 | nan / +nan | nan / +nan |
| 4 | 87 | 83 / -72 | 85 / -78 |
| 12 | 130 | 41 / -13 | 47 / -32 |

## Estimator comparison on the held-out items (A = HEAD foodscan, B1 = pinned adaptive-carve foodscan), n = 132 items, 50 scenes

Signed error vs true volume; last-but-one column is the error against the exact GT height map of the same item (the visible-top part of the error: an estimator that matches 0 there has the closing overshoot removed or reproduced, see the decomposition table). Total bias = sum of estimates / sum of truths.

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 41.5 | 125.1 | -13.3 | +77.8 | -11.2 | -30.0 | 132 |
| plane / 1.28 (A) | 47.0 | 105.1 | -32.3 | +38.9 | -30.6 | -45.3 | 132 |
| plane / refit 1.25 (A) | 45.8 | 106.4 | -30.7 | +42.0 | -29.1 | -44.1 | 132 |
| plane envelope (B1 fuse, half-pixel fix) | 41.5 | 130.3 | -12.0 | +84.6 | -9.5 | -28.0 | 132 |
| plane / 1.28 (B1 fuse) | 46.2 | 108.8 | -31.2 | +44.2 | -29.3 | -43.7 | 132 |
| auto k=0.5 (B1) | 27.3 | 103.6 | -10.9 | +63.4 | -11.0 | -34.9 | 132 |
| auto k=0.75 (B1) | 26.3 | 106.3 | -8.5 | +69.0 | -8.4 | -31.0 | 132 |
| auto k=1.0 (B1) | 27.4 | 107.8 | -7.1 | +72.0 | -6.8 | -30.1 | 132 |
| auto k=1.5 (B1) | 25.9 | 108.8 | -5.6 | +74.6 | -5.4 | -28.2 | 132 |
| carve fixed 1 mm (B1, min_votes 2) | 30.1 | 96.4 | -19.1 | +47.9 | -16.1 | -40.0 | 132 |
| carve fixed 2 mm (B1, min_votes 2) | 27.8 | 98.9 | -15.6 | +55.4 | -12.8 | -36.4 | 132 |
| carve fixed 3 mm (B1, min_votes 2) | 27.0 | 101.3 | -11.4 | +61.5 | -10.0 | -33.7 | 132 |
| carve fixed 4 mm (B1, min_votes 2) | 26.0 | 103.0 | -9.0 | +65.9 | -7.9 | -31.7 | 132 |
| carve fixed 6 mm (B1, min_votes 2) | 25.6 | 104.6 | -7.0 | +70.7 | -5.5 | -29.6 | 132 |
| own carving (hull + free space, 12 views) | 105.6 | 398.6 | +105.6 | +388.3 | +46.6 | +37.0 | 132 |
| SAM 3D extent-scaled (A) | 49.3 | 74.9 | -36.6 | -0.5 | -44.9 | -63.0 | 130 |
| hybrid TSDF top + SAM underside (A) | 40.7 | 87.2 | -21.6 | +41.1 | -25.4 | -39.5 | 130 |
| GT ideal height map | 17.0 | 188.0 | +15.4 | +181.8 | +17.9 | +0.0 | 132 |

### val only (n = 73)

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 38.6 | 111.0 | -13.4 | +62.0 | -11.8 | -31.9 | 73 |
| plane / 1.28 (A) | 46.7 | 96.4 | -32.4 | +26.5 | -31.1 | -46.8 | 73 |
| plane / refit 1.25 (A) | 45.5 | 97.2 | -30.9 | +29.4 | -29.5 | -45.6 | 73 |
| plane envelope (B1 fuse, half-pixel fix) | 39.5 | 115.0 | -13.0 | +67.6 | -10.1 | -30.4 | 73 |
| plane / 1.28 (B1 fuse) | 43.9 | 98.9 | -32.0 | +31.0 | -29.7 | -45.6 | 73 |
| auto k=0.5 (B1) | 21.4 | 87.3 | -12.0 | +50.7 | -11.8 | -32.6 | 73 |
| auto k=0.75 (B1) | 20.7 | 89.7 | -9.3 | +56.1 | -9.1 | -30.9 | 73 |
| auto k=1.0 (B1) | 20.4 | 90.8 | -8.7 | +59.0 | -7.3 | -30.1 | 73 |
| auto k=1.5 (B1) | 19.6 | 91.7 | -5.2 | +61.6 | -5.7 | -29.2 | 73 |
| carve fixed 1 mm (B1, min_votes 2) | 25.4 | 84.6 | -18.1 | +39.9 | -16.3 | -39.5 | 73 |
| carve fixed 2 mm (B1, min_votes 2) | 22.9 | 86.6 | -14.1 | +47.0 | -12.9 | -36.5 | 73 |
| carve fixed 3 mm (B1, min_votes 2) | 21.1 | 88.7 | -11.0 | +52.6 | -10.1 | -33.8 | 73 |
| carve fixed 4 mm (B1, min_votes 2) | 19.9 | 89.9 | -9.1 | +56.4 | -8.1 | -31.6 | 73 |
| carve fixed 6 mm (B1, min_votes 2) | 19.8 | 90.9 | -7.1 | +60.0 | -5.9 | -30.0 | 73 |
| own carving (hull + free space, 12 views) | 123.5 | 312.3 | +123.5 | +303.8 | +51.9 | +38.5 | 73 |
| SAM 3D extent-scaled (A) | 55.7 | 80.3 | -42.9 | -0.4 | -47.0 | -63.2 | 73 |
| hybrid TSDF top + SAM underside (A) | 39.2 | 89.5 | -23.7 | +41.7 | -23.3 | -39.0 | 73 |
| GT ideal height map | 17.2 | 136.2 | +12.0 | +130.0 | +18.2 | +0.0 | 73 |

### test only (n = 59)

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 43.3 | 142.5 | -11.2 | +97.5 | -10.4 | -27.7 | 59 |
| plane / 1.28 (A) | 47.4 | 115.9 | -30.6 | +54.3 | -30.0 | -43.5 | 59 |
| plane / refit 1.25 (A) | 46.3 | 117.8 | -29.1 | +57.7 | -28.4 | -42.2 | 59 |
| plane envelope (B1 fuse, half-pixel fix) | 43.2 | 149.2 | -9.4 | +105.6 | -8.8 | -27.4 | 59 |
| plane / 1.28 (B1 fuse) | 48.9 | 121.0 | -29.2 | +60.7 | -28.7 | -43.2 | 59 |
| auto k=0.5 (B1) | 41.1 | 123.7 | -8.8 | +79.2 | -10.0 | -35.5 | 59 |
| auto k=0.75 (B1) | 38.7 | 127.0 | -7.2 | +85.0 | -7.4 | -31.2 | 59 |
| auto k=1.0 (B1) | 38.6 | 128.7 | -6.7 | +88.2 | -6.0 | -28.5 | 59 |
| auto k=1.5 (B1) | 34.9 | 129.9 | -5.9 | +90.7 | -5.0 | -26.7 | 59 |
| carve fixed 1 mm (B1, min_votes 2) | 35.0 | 111.0 | -20.0 | +57.9 | -15.9 | -40.5 | 59 |
| carve fixed 2 mm (B1, min_votes 2) | 32.3 | 114.2 | -16.3 | +65.7 | -12.6 | -36.3 | 59 |
| carve fixed 3 mm (B1, min_votes 2) | 36.2 | 117.0 | -11.4 | +72.6 | -9.8 | -33.6 | 59 |
| carve fixed 4 mm (B1, min_votes 2) | 36.5 | 119.3 | -8.6 | +77.8 | -7.6 | -31.7 | 59 |
| carve fixed 6 mm (B1, min_votes 2) | 35.0 | 121.6 | -6.3 | +84.0 | -5.0 | -28.5 | 59 |
| own carving (hull + free space, 12 views) | 87.0 | 505.5 | +86.0 | +493.0 | +39.4 | +32.1 | 59 |
| SAM 3D extent-scaled (A) | 45.6 | 67.9 | -34.8 | -0.7 | -41.9 | -58.5 | 57 |
| hybrid TSDF top + SAM underside (A) | 41.5 | 84.3 | -21.4 | +40.3 | -28.2 | -43.9 | 57 |
| GT ideal height map | 16.5 | 252.1 | +16.0 | +245.8 | +17.5 | +0.0 | 59 |

### excluding the leaves and topping kinds (their envelope ratios are 15 and 3.5, so a 1.28 or refit division is meaningless there), n = 114

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 31.9 | 47.9 | -22.1 | -6.8 | -15.8 | -30.4 | 114 |
| plane / 1.28 (A) | 43.4 | 49.1 | -39.1 | -27.2 | -34.2 | -45.6 | 114 |
| plane / refit 1.25 (A) | 42.1 | 48.6 | -37.7 | -25.6 | -32.8 | -44.4 | 114 |
| plane envelope (B1 fuse, half-pixel fix) | 31.7 | 48.2 | -20.3 | -4.7 | -14.4 | -28.4 | 114 |
| plane / 1.28 (B1 fuse) | 41.7 | 48.9 | -37.7 | -25.6 | -33.1 | -44.1 | 114 |
| auto k=0.5 (B1) | 23.2 | 33.2 | -17.1 | -13.4 | -15.2 | -29.6 | 114 |
| auto k=0.75 (B1) | 22.0 | 32.9 | -15.2 | -10.3 | -12.7 | -29.0 | 114 |
| auto k=1.0 (B1) | 21.2 | 32.9 | -13.8 | -8.5 | -11.1 | -27.4 | 114 |
| auto k=1.5 (B1) | 21.6 | 32.7 | -11.4 | -6.8 | -9.8 | -26.4 | 114 |
| carve fixed 1 mm (B1, min_votes 2) | 25.5 | 35.3 | -21.5 | -19.3 | -19.7 | -37.2 | 114 |
| carve fixed 2 mm (B1, min_votes 2) | 24.0 | 33.7 | -18.6 | -15.5 | -16.5 | -33.4 | 114 |
| carve fixed 3 mm (B1, min_votes 2) | 22.3 | 32.7 | -16.7 | -12.3 | -13.9 | -30.0 | 114 |
| carve fixed 4 mm (B1, min_votes 2) | 21.2 | 32.1 | -15.2 | -9.8 | -11.9 | -28.2 | 114 |
| carve fixed 6 mm (B1, min_votes 2) | 21.5 | 31.7 | -13.8 | -6.9 | -9.7 | -26.9 | 114 |
| own carving (hull + free space, 12 views) | 71.1 | 123.6 | +59.0 | +111.7 | +31.9 | +29.1 | 114 |
| SAM 3D extent-scaled (A) | 46.6 | 48.0 | -42.7 | -36.6 | -46.7 | -57.2 | 112 |
| hybrid TSDF top + SAM underside (A) | 37.6 | 43.7 | -27.8 | -9.4 | -28.0 | -38.8 | 112 |
| GT ideal height map | 12.4 | 58.4 | +4.0 | +51.2 | +10.9 | +0.0 | 114 |

### on a plate (n = 75)

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 32.1 | 133.3 | -11.2 | +91.2 | -11.7 | -30.0 | 75 |
| plane / 1.28 (A) | 43.8 | 111.5 | -30.6 | +49.4 | -31.1 | -45.3 | 75 |
| plane / refit 1.25 (A) | 42.5 | 113.0 | -29.1 | +52.7 | -29.5 | -44.1 | 75 |
| plane envelope (B1 fuse, half-pixel fix) | 31.1 | 138.8 | -9.4 | +98.5 | -10.0 | -28.1 | 75 |
| plane / 1.28 (B1 fuse) | 43.5 | 115.3 | -29.2 | +55.1 | -29.7 | -43.9 | 75 |
| auto k=0.5 (B1) | 23.6 | 112.5 | -8.8 | +73.8 | -10.7 | -31.7 | 75 |
| auto k=0.75 (B1) | 22.1 | 116.0 | -7.2 | +79.9 | -8.3 | -30.6 | 75 |
| auto k=1.0 (B1) | 22.3 | 117.6 | -7.0 | +82.7 | -7.2 | -30.0 | 75 |
| auto k=1.5 (B1) | 21.8 | 118.5 | -6.3 | +84.8 | -6.4 | -27.4 | 75 |
| carve fixed 1 mm (B1, min_votes 2) | 25.4 | 101.3 | -20.0 | +51.0 | -17.1 | -40.4 | 75 |
| carve fixed 2 mm (B1, min_votes 2) | 25.0 | 104.6 | -17.0 | +60.1 | -13.6 | -34.6 | 75 |
| carve fixed 3 mm (B1, min_votes 2) | 24.2 | 107.6 | -15.3 | +67.5 | -10.7 | -32.7 | 75 |
| carve fixed 4 mm (B1, min_votes 2) | 22.6 | 109.7 | -12.3 | +72.9 | -8.5 | -31.6 | 75 |
| carve fixed 6 mm (B1, min_votes 2) | 21.4 | 111.7 | -9.5 | +78.8 | -6.0 | -29.1 | 75 |
| own carving (hull + free space, 12 views) | 91.1 | 387.8 | +87.0 | +377.9 | +43.3 | +39.2 | 75 |
| SAM 3D extent-scaled (A) | 45.6 | 76.6 | -36.6 | -0.2 | -45.7 | -64.1 | 73 |
| hybrid TSDF top + SAM underside (A) | 34.4 | 89.0 | -17.4 | +50.4 | -22.0 | -37.1 | 73 |
| GT ideal height map | 17.6 | 175.2 | +17.3 | +170.7 | +16.3 | +0.0 | 75 |

### on a bowl (n = 57)

| estimator | median APE % | mean APE % | median signed % | mean signed % | total bias % | median signed vs GT height map % | n |
|---|---|---|---|---|---|---|---|
| plane envelope (A, HEAD) | 50.7 | 114.3 | -14.9 | +60.2 | -10.5 | -31.6 | 57 |
| plane / 1.28 (A) | 59.8 | 96.6 | -33.5 | +25.2 | -30.1 | -46.6 | 57 |
| plane / refit 1.25 (A) | 58.9 | 97.8 | -32.0 | +28.0 | -28.5 | -45.4 | 57 |
| plane envelope (B1 fuse, half-pixel fix) | 51.1 | 119.1 | -15.1 | +66.4 | -8.9 | -24.4 | 57 |
| plane / 1.28 (B1 fuse) | 61.6 | 100.2 | -33.7 | +30.0 | -28.9 | -40.9 | 57 |
| auto k=0.5 (B1) | 31.6 | 91.9 | -12.0 | +49.8 | -11.4 | -36.7 | 57 |
| auto k=0.75 (B1) | 31.4 | 93.6 | -9.3 | +54.7 | -8.4 | -34.1 | 57 |
| auto k=1.0 (B1) | 33.3 | 94.8 | -7.1 | +58.0 | -6.2 | -32.1 | 57 |
| auto k=1.5 (B1) | 31.4 | 95.9 | -4.4 | +61.2 | -4.2 | -30.3 | 57 |
| carve fixed 1 mm (B1, min_votes 2) | 33.1 | 89.9 | -15.6 | +43.9 | -15.0 | -39.6 | 57 |
| carve fixed 2 mm (B1, min_votes 2) | 32.0 | 91.5 | -12.4 | +49.1 | -11.8 | -36.5 | 57 |
| carve fixed 3 mm (B1, min_votes 2) | 30.0 | 93.1 | -10.0 | +53.6 | -9.1 | -33.8 | 57 |
| carve fixed 4 mm (B1, min_votes 2) | 30.3 | 94.2 | -7.7 | +56.7 | -7.2 | -31.7 | 57 |
| carve fixed 6 mm (B1, min_votes 2) | 31.6 | 95.3 | -4.1 | +60.0 | -4.9 | -30.1 | 57 |
| own carving (hull + free space, 12 views) | 123.5 | 412.9 | +123.5 | +402.1 | +50.5 | +23.8 | 57 |
| SAM 3D extent-scaled (A) | 55.5 | 72.6 | -36.6 | -1.0 | -43.9 | -60.0 | 57 |
| hybrid TSDF top + SAM underside (A) | 47.7 | 85.0 | -28.9 | +29.2 | -29.4 | -46.8 | 57 |
| GT ideal height map | 16.3 | 204.8 | +12.0 | +196.3 | +19.9 | +0.0 | 57 |

### Train sanity check (all train scenes, n = 849)

| estimator | median APE % | mean APE % | median signed % | mean signed % | n |
|---|---|---|---|---|---|
| plane envelope (B1 fuse) | 40.8 | 125.2 | -17.4 | +73.7 | 849 |
| plane / 1.28 | 46.6 | 107.0 | -35.5 | +35.7 | 849 |
| plane / refit 1.25 | 45.6 | 108.2 | -34.0 | +38.8 | 849 |
| auto k=0.5 | 34.3 | 91.3 | -18.4 | +40.2 | 849 |
| auto k=0.75 | 33.1 | 93.5 | -16.2 | +45.2 | 849 |
| auto k=1.0 | 32.4 | 94.8 | -14.6 | +48.3 | 849 |
| auto k=1.5 | 32.6 | 96.2 | -12.6 | +51.4 | 849 |
| own carving | 87.8 | 350.8 | +87.1 | +343.5 | 849 |

### auto gate

items that fell back to plane: 18 % of 981; scenes where any item fell back: 14 % of 290.

sigma_hat (plane residuals, foodscan.volume.depth_noise_sigma) vs the true per-ray noise (observed - clean render, conf >= 1, MAD) over 290 scenes: median sigma_hat 5.28 mm, median true 2.62 mm, median ratio 1.99, Spearman +0.28; median depth bias +0.06 mm.


Fitted table plane vs the exact gt.json plane (offset = GT table height above the fitted plane, mm; positive = fitted plane too low):

| variant | scenes | median offset mm | mean offset mm | median |offset| mm | median tilt deg |
|---|---|---|---|---|---|
| A (HEAD fuse) | 50 | +0.72 | +0.86 | 2.14 | 0.39 |
| B1 (half-pixel fuse) | 290 | -0.31 | -0.27 | 2.03 | 0.42 |
