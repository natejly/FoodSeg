# bayesfuse C2: predicted gain by elevation (bits per mL of the item's hull; mean over 24 azimuths and items; 121 items, belief from the stock 24 frames at rung B)

| stratum | n | gain at 10 / 20 / 30 / 40 / 50 / 60 / 70 / 80 deg | argmax elevation |
|---|---|---|---|

**all-voxel gain (declared)**

| stratum | n | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | argmax |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 121 | 0.87 | 1.00 | 1.12 | 1.21 | 1.24 | 1.26 | 1.26 | 1.24 | 70 |
| plate | 66 | 0.86 | 0.97 | 1.05 | 1.12 | 1.15 | 1.16 | 1.16 | 1.14 | 70 |
| bowl | 55 | 0.88 | 1.03 | 1.19 | 1.31 | 1.35 | 1.37 | 1.37 | 1.35 | 70 |
| convex | 61 | 0.74 | 0.85 | 0.95 | 1.03 | 1.07 | 1.09 | 1.10 | 1.08 | 70 |
| concave | 60 | 1.00 | 1.15 | 1.29 | 1.39 | 1.42 | 1.43 | 1.42 | 1.39 | 60 |
| top10far | 10 | 0.65 | 0.72 | 0.79 | 0.84 | 0.84 | 0.83 | 0.79 | 0.73 | 50 |

items by their best elevation (10..80 deg): [2, 2, 8, 29, 14, 5, 8, 53]; items whose best elevation is <= 30 deg: 12 of 121

**unobserved-voxel gain (post hoc, Amendment 3)**

| stratum | n | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | argmax |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 121 | 0.06 | 0.06 | 0.06 | 0.07 | 0.06 | 0.06 | 0.05 | 0.05 | 40 |
| plate | 66 | 0.05 | 0.05 | 0.06 | 0.06 | 0.06 | 0.05 | 0.05 | 0.05 | 40 |
| bowl | 55 | 0.08 | 0.08 | 0.07 | 0.07 | 0.07 | 0.06 | 0.05 | 0.04 | 10 |
| convex | 61 | 0.07 | 0.07 | 0.07 | 0.07 | 0.06 | 0.06 | 0.05 | 0.05 | 10 |
| concave | 60 | 0.06 | 0.06 | 0.06 | 0.06 | 0.06 | 0.05 | 0.05 | 0.05 | 40 |
| top10far | 10 | 0.05 | 0.05 | 0.04 | 0.04 | 0.04 | 0.03 | 0.03 | 0.02 | 10 |

items by their best elevation (10..80 deg): [41, 20, 23, 18, 2, 1, 4, 12]; items whose best elevation is <= 30 deg: 84 of 121
median ratio of the gain at 20 deg to the gain at 50 deg: 1.16
unobserved-voxel gain: share of the azimuth-summed gain in the best 4 of 24 azimuths: median 0.24 (uniform would be 0.17)