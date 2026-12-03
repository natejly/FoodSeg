# Madima23 single-view volume, SAM 3 masks merged by name (secondary)

88 items, 20 meals; ENV = visible-surface envelope above the ring support, PC = plane closing with the shipped underside correction (STOCK == PC on one view). Error = (estimate - xlsx volume) / xlsx volume. Meal-clustered bootstrap (2000, seed 0).

## Estimators vs the xlsx volume

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV | 78 (10) / 19 | -24.2 [-42.1, -9.9] | -22.4 | 32.3 [25.2, 47.4] | 41.6 |
| all 20 meals | PC (= stock) | 78 (10) / 19 | -33.4 [-50.9, -21.3] | -34.4 | 37.0 [22.5, 51.1] | 42.7 |
| plastic | ENV | 49 (5) / 10 | -30.2 [-57.2, -10.2] | -32.2 | 41.0 [23.8, 57.2] | 43.9 |
| plastic | PC (= stock) | 49 (5) / 10 | -39.6 [-63.1, -22.7] | -42.7 | 39.6 [22.7, 63.1] | 45.8 |
| real food | ENV | 29 (5) / 9 | -12.7 [-28.5, +10.8] | -5.8 | 28.5 [16.0, 32.8] | 37.6 |
| real food | PC (= stock) | 29 (5) / 9 | -22.5 [-37.5, -6.6] | -20.4 | 31.9 [20.7, 38.6] | 37.5 |
| confirmation half (Meal05-09, 15-19) | ENV | 35 (5) / 9 | -30.9 [-63.7, +0.5] | -25.5 | 41.0 [27.2, 70.0] | 49.1 |
| confirmation half (Meal05-09, 15-19) | PC (= stock) | 35 (5) / 9 | -39.6 [-69.7, -15.7] | -37.0 | 40.1 [21.1, 75.2] | 50.1 |
| debug half (Meal00-04, 10-14) | ENV | 43 (5) / 10 | -13.1 [-37.5, -10.0] | -19.9 | 28.5 [21.0, 42.1] | 35.5 |
| debug half (Meal00-04, 10-14) | PC (= stock) | 43 (5) / 10 | -28.8 [-47.8, -21.9] | -32.2 | 28.8 [21.9, 47.8] | 36.7 |
| confirmation half, plastic | ENV | 23 (3) / 5 | -54.6 [-83.5, -30.9] | -50.8 | 54.6 [30.9, 83.5] | 53.8 |
| confirmation half, plastic | PC (= stock) | 23 (3) / 5 | -61.8 [-86.0, -39.6] | -57.5 | 61.8 [39.6, 86.0] | 58.5 |
| confirmation half, real food | ENV | 12 (2) / 4 | +2.7 [-24.2, +33.2] | +23.0 | 21.7 [7.1, 33.2] | 40.2 |
| confirmation half, real food | PC (= stock) | 12 (2) / 4 | -12.5 [-31.9, +6.7] | +2.4 | 20.9 [15.9, 35.8] | 33.8 |
| capture 40 cm | ENV | 42 (2) / 19 | -11.6 [-32.8, -0.6] | -14.4 | 29.4 [16.0, 42.5] | 36.9 |
| capture 40 cm | PC (= stock) | 42 (2) / 19 | -25.6 [-41.9, -14.6] | -27.3 | 28.5 [18.9, 47.2] | 36.3 |
| capture 60 cm | ENV | 36 (8) / 19 | -31.5 [-56.8, -13.1] | -31.7 | 41.9 [29.8, 57.4] | 47.1 |
| capture 60 cm | PC (= stock) | 36 (8) / 19 | -39.9 [-63.1, -23.2] | -42.7 | 40.6 [32.7, 64.3] | 50.2 |
| without the 2 ambiguous-truth items | ENV | 76 (8) / 19 | -25.8 [-43.0, -10.3] | -26.9 | 32.0 [24.2, 47.3] | 38.8 |
| without the 2 ambiguous-truth items | PC (= stock) | 76 (8) / 19 | -35.0 [-50.9, -22.5] | -37.9 | 35.0 [22.5, 50.9] | 41.2 |

## Paired: plane closing minus envelope

| stratum | n pairs / meals | median APE(PC) - APE(ENV) [95 % CI] | mean | difference of medians of APE [CI] | median signed(PC) - signed(ENV) | share where PC is closer |
|---|---|---|---|---|---|---|
| all 20 meals | 78 / 19 | +6.2 [+3.7, +7.6] | +1.1 | +4.7 [-7.8, +7.6] | -9.3 | 0.22 |
| plastic | 49 / 10 | +5.8 [+2.5, +7.0] | +1.8 | -1.4 [-9.9, +8.8] | -8.0 | 0.20 |
| real food | 29 / 9 | +7.6 [-4.2, +9.0] | -0.1 | +3.4 [-9.4, +9.0] | -10.3 | 0.24 |
| confirmation half (Meal05-09, 15-19) | 35 / 9 | +6.2 [+1.7, +7.6] | +0.9 | -0.9 [-9.2, +8.7] | -7.6 | 0.17 |
| debug half (Meal00-04, 10-14) | 43 / 10 | +6.2 [+3.4, +9.0] | +1.2 | +0.2 [-9.0, +9.1] | -11.2 | 0.26 |
| confirmation half, plastic | 23 / 5 | +5.9 [+2.3, +7.0] | +4.7 | +7.1 [+2.5, +8.7] | -6.2 | 0.04 |
| confirmation half, real food | 12 / 4 | +7.6 [-23.0, +9.8] | -6.4 | -0.8 [-17.4, +13.8] | -15.7 | 0.42 |
| capture 40 cm | 42 / 19 | +5.9 [+2.3, +7.3] | -0.6 | -0.9 [-11.2, +8.8] | -11.5 | 0.31 |
| capture 60 cm | 36 / 19 | +6.6 [+3.0, +8.1] | +3.1 | -1.3 [-8.8, +9.6] | -8.5 | 0.11 |
| without the 2 ambiguous-truth items | 76 / 19 | +6.2 [+4.0, +7.6] | +2.4 | +3.1 [-7.9, +7.9] | -9.0 | 0.20 |

## By item kind

| kind (foodscan.density_table.infer_kind of the truth name) | n items | median signed % ENV / PC | median APE % ENV / PC |
|---|---|---|---|
| liquid | 2 | -52.7 / -59.2 | 52.7 / 59.2 |
| pieces | 25 | -7.1 / -20.8 | 21.0 / 20.8 |
| pile | 22 | -27.0 / -36.7 | 38.5 / 36.7 |
| puree | 11 | -13.1 / -23.2 | 26.2 / 23.2 |
| single | 10 | -31.4 / -39.6 | 45.4 / 54.8 |
| solid | 8 | -46.7 / -53.9 | 50.1 / 53.9 |

## Oracle gain (each view's own GT-fitted gain; views passing the quality rule only; NOT deployable)

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV, oracle gain | 66 (0) / 17 | -33.8 [-45.0, -15.4] | -26.7 | 38.2 [34.8, 48.4] | 42.7 |
| all 20 meals | PC, oracle gain | 66 (0) / 17 | -42.2 [-51.6, -25.5] | -37.8 | 43.0 [29.6, 54.8] | 45.0 |
| all 20 meals | ENV, fixed gain (same items) | 66 (0) / 17 | -25.8 [-42.1, -10.5] | -24.2 | 32.3 [24.2, 47.3] | 39.4 |
| all 20 meals | PC, fixed gain (same items) | 66 (0) / 17 | -35.0 [-50.9, -21.9] | -35.7 | 37.0 [22.5, 51.1] | 41.7 |
| plastic | ENV, oracle gain | 39 (0) / 8 | -34.8 [-66.6, -18.6] | -32.2 | 45.0 [32.8, 75.1] | 46.6 |
| plastic | PC, oracle gain | 39 (0) / 8 | -43.0 [-71.8, -25.5] | -42.7 | 44.5 [35.1, 71.8] | 48.7 |
| plastic | ENV, fixed gain (same items) | 39 (0) / 8 | -30.9 [-57.2, -10.5] | -32.5 | 41.0 [21.3, 57.2] | 42.8 |
| plastic | PC, fixed gain (same items) | 39 (0) / 8 | -41.0 [-63.1, -22.5] | -42.9 | 41.0 [22.5, 63.1] | 45.4 |
| real food | ENV, oracle gain | 27 (0) / 9 | -17.8 [-41.7, +3.3] | -18.6 | 36.4 [17.8, 44.8] | 37.1 |
| real food | PC, oracle gain | 27 (0) / 9 | -32.4 [-48.4, -16.5] | -30.8 | 42.3 [23.5, 51.1] | 39.6 |
| real food | ENV, fixed gain (same items) | 27 (0) / 9 | -12.8 [-28.5, +3.7] | -12.1 | 28.5 [16.0, 32.8] | 34.6 |
| real food | PC, fixed gain (same items) | 27 (0) / 9 | -28.3 [-37.5, -14.9] | -25.3 | 31.9 [20.7, 38.6] | 36.4 |
| confirmation half (Meal05-09, 15-19) | ENV, oracle gain | 28 (0) / 8 | -37.0 [-68.7, -7.6] | -31.6 | 38.1 [20.3, 75.1] | 44.8 |
| confirmation half (Meal05-09, 15-19) | PC, oracle gain | 28 (0) / 8 | -43.8 [-73.8, -22.8] | -42.0 | 44.5 [25.5, 77.0] | 48.3 |
| confirmation half (Meal05-09, 15-19) | ENV, fixed gain (same items) | 28 (0) / 8 | -29.7 [-57.2, -3.8] | -24.1 | 33.3 [19.2, 57.2] | 42.4 |
| confirmation half (Meal05-09, 15-19) | PC, fixed gain (same items) | 28 (0) / 8 | -38.8 [-62.5, -16.8] | -35.5 | 39.7 [20.9, 62.5] | 44.7 |
| debug half (Meal00-04, 10-14) | ENV, oracle gain | 38 (0) / 9 | -29.1 [-44.9, -7.2] | -23.0 | 39.7 [32.8, 48.4] | 41.2 |
| debug half (Meal00-04, 10-14) | PC, oracle gain | 38 (0) / 9 | -40.2 [-51.6, -23.4] | -34.8 | 41.6 [27.4, 51.6] | 42.6 |
| debug half (Meal00-04, 10-14) | ENV, fixed gain (same items) | 38 (0) / 9 | -22.6 [-42.1, -10.5] | -24.2 | 30.8 [21.0, 43.5] | 37.2 |
| debug half (Meal00-04, 10-14) | PC, fixed gain (same items) | 38 (0) / 9 | -33.4 [-50.9, -22.5] | -35.9 | 33.4 [22.5, 50.9] | 39.5 |
| confirmation half, plastic | ENV, oracle gain | 18 (0) / 4 | -48.9 [-87.8, -38.2] | -49.4 | 48.9 [38.2, 87.8] | 52.4 |
| confirmation half, plastic | PC, oracle gain | 18 (0) / 4 | -55.8 [-90.1, -46.2] | -56.3 | 55.8 [46.2, 90.1] | 56.9 |
| confirmation half, plastic | ENV, fixed gain (same items) | 18 (0) / 4 | -48.0 [-77.5, -29.7] | -44.1 | 48.0 [29.7, 77.5] | 47.9 |
| confirmation half, plastic | PC, fixed gain (same items) | 18 (0) / 4 | -54.9 [-81.5, -38.8] | -51.7 | 54.9 [38.8, 81.5] | 52.9 |
| confirmation half, real food | ENV, oracle gain | 10 (0) / 4 | -11.7 [-35.9, +19.9] | +0.3 | 26.2 [15.4, 37.0] | 31.3 |
| confirmation half, real food | PC, oracle gain | 10 (0) / 4 | -23.4 [-43.1, -4.2] | -16.2 | 26.6 [19.4, 43.8] | 32.8 |
| confirmation half, real food | ENV, fixed gain (same items) | 10 (0) / 4 | -2.7 [-24.2, +33.2] | +11.9 | 21.7 [7.1, 33.2] | 32.5 |
| confirmation half, real food | PC, fixed gain (same items) | 10 (0) / 4 | -17.8 [-31.9, +6.7] | -6.5 | 20.9 [15.9, 35.8] | 29.9 |
| capture 40 cm | ENV, oracle gain | 34 (0) / 16 | -20.3 [-44.9, -3.6] | -19.2 | 35.8 [27.1, 45.0] | 39.7 |
| capture 40 cm | PC, oracle gain | 34 (0) / 16 | -31.0 [-50.9, -19.1] | -31.2 | 35.9 [24.6, 50.9] | 39.6 |
| capture 40 cm | ENV, fixed gain (same items) | 34 (0) / 16 | -14.2 [-41.0, -7.1] | -17.6 | 30.2 [16.0, 42.9] | 33.8 |
| capture 40 cm | PC, fixed gain (same items) | 34 (0) / 16 | -25.6 [-47.2, -16.8] | -29.8 | 25.6 [17.2, 47.2] | 34.4 |
| capture 60 cm | ENV, oracle gain | 32 (0) / 17 | -39.9 [-49.1, -22.9] | -34.6 | 44.8 [34.9, 49.1] | 45.9 |
| capture 60 cm | PC, oracle gain | 32 (0) / 17 | -46.5 [-56.5, -33.7] | -44.9 | 50.0 [41.0, 56.8] | 50.8 |
| capture 60 cm | ENV, fixed gain (same items) | 32 (0) / 17 | -31.5 [-56.8, -12.7] | -31.1 | 34.3 [27.5, 56.8] | 45.4 |
| capture 60 cm | PC, fixed gain (same items) | 32 (0) / 17 | -39.9 [-63.1, -22.5] | -42.0 | 40.6 [33.7, 63.1] | 49.4 |
| without the 2 ambiguous-truth items | ENV, oracle gain | 65 (0) / 17 | -34.8 [-45.0, -17.5] | -28.9 | 38.1 [33.8, 48.4] | 41.6 |
| without the 2 ambiguous-truth items | PC, oracle gain | 65 (0) / 17 | -42.3 [-52.9, -26.3] | -39.6 | 43.0 [29.6, 52.9] | 44.6 |
| without the 2 ambiguous-truth items | ENV, fixed gain (same items) | 65 (0) / 17 | -27.5 [-43.5, -10.8] | -26.9 | 32.1 [24.2, 46.1] | 37.7 |
| without the 2 ambiguous-truth items | PC, fixed gain (same items) | 65 (0) / 17 | -36.4 [-51.0, -22.5] | -37.8 | 36.4 [22.5, 51.0] | 40.8 |

## Gate statistic (shipped depth_noise_sigma on one view)

| views | n | sigma p10 / p50 / p90 (mm) | share > 12 mm | share <= 4.6 mm | stock gate opens carve | reasons |
|---|---|---|---|---|---|---|
| all | 40 | 7.1 / 12.3 / 16.4 | 0.55 | 0.05 | 0 of 40 | 1 views < 8 |
| plastic | 20 | 6.0 / 11.0 / 14.5 | 0.45 | 0.10 | 0 of 20 | 1 views < 8 |
| real food | 20 | 8.2 / 13.6 / 16.5 | 0.65 | 0.00 | 0 of 20 | 1 views < 8 |
| 40 cm | 20 | 6.0 / 13.4 / 16.4 | 0.55 | 0.10 | 0 of 20 | 1 views < 8 |
| 60 cm | 20 | 9.8 / 12.3 / 14.8 | 0.55 | 0.00 | 0 of 20 | 1 views < 8 |
