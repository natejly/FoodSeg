# Lookup arms on TEST (151 objects); L2+ weights {'head_in': 1.5, 'x_head': 1.0, 'nfs': 0.0, 'raw': 0.0, 'cooked': 0.0}

## all categories (n=151)

| level | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| L1 | oracle | 147 | 40.8 | 60.5 | 2.4 / 13.4 | 12.9 / 20.3 |
| L1 | vlm | 147 | 29.9 | 43.5 | 12.4 / 23.9 | 15.3 / 23.7 |
| L1d | oracle | 147 | 40.8 | 60.5 | 2.4 / 13.4 | 14.2 / 21.4 |
| L1d | vlm | 147 | 29.9 | 43.5 | 12.4 / 23.9 | 16.4 / 25.0 |

Paired difference vs L1 (cluster bootstrap by category, 95 % CI; top-1 and top-5 in points, APE as difference of medians in points; negative APE is better)

| level | names | top-1 | top-5 | kcal/100 g APE | density APE |
|---|---|---|---|---|---|
| L1d | oracle | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +1.3 [+0.0, +3.2] |
| L1d | vlm | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +1.2 [+0.0, +3.8] |

## excluding 38 alias-shaped categories (n=90)

| level | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| L1 | oracle | 87 | 44.8 | 63.2 | 2.0 / 13.8 | 13.3 / 22.2 |
| L1 | vlm | 87 | 34.5 | 50.6 | 13.7 / 27.0 | 12.5 / 23.6 |
| L1d | oracle | 87 | 44.8 | 63.2 | 2.0 / 13.8 | 14.6 / 23.8 |
| L1d | vlm | 87 | 34.5 | 50.6 | 13.7 / 27.0 | 13.6 / 25.2 |

Paired difference vs L1 (cluster bootstrap by category, 95 % CI; top-1 and top-5 in points, APE as difference of medians in points; negative APE is better)

| level | names | top-1 | top-5 | kcal/100 g APE | density APE |
|---|---|---|---|---|---|
| L1d | oracle | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +1.2 [+0.0, +9.5] |
| L1d | vlm | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +1.1 [+0.0, +8.2] |

## Downstream: MF3D mass and kcal APE, stored carved volumes, VLM names (E1 H0 conventions)

| level | n | mass APE med / mean | kcal APE med / mean | mass diff vs base | kcal diff vs base |
|---|---|---|---|---|---|
| L1 | 151 | 19.6 / 30.4 | 26.5 / 37.9 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L1d | 151 | 20.3 / 31.5 | 26.5 / 38.3 | +0.76 [+0.00, +5.71] | +0.00 [+0.00, +1.22] |
