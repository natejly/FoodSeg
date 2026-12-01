# Lookup arms on TUNE (139 objects); L2+ weights {'head_in': 1.5, 'x_head': 1.0, 'nfs': 0.0, 'raw': 0.0, 'cooked': 0.0}

## all categories (n=139)

| level | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| L1 | oracle | 132 | 26.5 | 51.5 | 2.6 / 11.4 | 16.8 / 22.6 |
| L1 | vlm | 132 | 23.5 | 30.3 | 16.7 / 57.7 | 20.1 / 28.6 |
| L1b | oracle | 132 | 26.5 | 50.8 | 2.6 / 11.6 | 16.8 / 22.6 |
| L1b | vlm | 132 | 23.5 | 30.3 | 13.2 / 55.5 | 20.1 / 28.6 |

Paired difference vs L1 (cluster bootstrap by category, 95 % CI; top-1 and top-5 in points, APE as difference of medians in points; negative APE is better)

| level | names | top-1 | top-5 | kcal/100 g APE | density APE |
|---|---|---|---|---|---|
| L1b | oracle | +0.0 [+0.0, +0.0] | -0.8 [-6.7, +3.1] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| L1b | vlm | +0.0 [+0.0, +0.0] | +0.0 [-2.3, +2.2] | -3.5 [-10.1, +2.8] | +0.0 [+0.0, +0.0] |

## excluding 38 alias-shaped categories (n=95)

| level | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| L1 | oracle | 93 | 33.3 | 61.3 | 0.7 / 10.9 | 13.5 / 21.5 |
| L1 | vlm | 93 | 29.0 | 36.6 | 13.7 / 49.3 | 15.6 / 26.3 |
| L1b | oracle | 93 | 33.3 | 59.1 | 0.7 / 11.3 | 13.5 / 21.5 |
| L1b | vlm | 93 | 29.0 | 36.6 | 11.8 / 50.0 | 15.6 / 26.3 |

Paired difference vs L1 (cluster bootstrap by category, 95 % CI; top-1 and top-5 in points, APE as difference of medians in points; negative APE is better)

| level | names | top-1 | top-5 | kcal/100 g APE | density APE |
|---|---|---|---|---|---|
| L1b | oracle | +0.0 [+0.0, +0.0] | -2.2 [-9.6, +3.2] | +0.0 [-0.8, +0.0] | +0.0 [+0.0, +0.0] |
| L1b | vlm | +0.0 [+0.0, +0.0] | +0.0 [-3.2, +3.2] | -1.9 [-7.8, +5.3] | +0.0 [+0.0, +0.0] |

## Downstream: MF3D mass and kcal APE, stored carved volumes, VLM names (E1 H0 conventions)

| level | n | mass APE med / mean | kcal APE med / mean | mass diff vs base | kcal diff vs base |
|---|---|---|---|---|---|
| L1 | 139 | 20.7 / 35.7 | 30.3 / 61.7 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L1b | 139 | 20.7 / 35.7 | 29.8 / 65.7 | +0.00 [+0.00, +0.00] | -0.45 [-4.91, +0.00] |
