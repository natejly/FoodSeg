# Madima23 single-view volume, SAM 3 masks (strict 1:1 matching; misses are failures)

88 items, 20 meals; ENV = visible-surface envelope above the ring support, PC = plane closing with the shipped underside correction (STOCK == PC on one view). Error = (estimate - xlsx volume) / xlsx volume. Meal-clustered bootstrap (2000, seed 0).

## Estimators vs the xlsx volume

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV | 77 (11) / 19 | -32.5 [-55.8, -15.8] | -34.5 | 37.0 [27.3, 55.8] | 42.9 |
| all 20 meals | PC (= stock) | 77 (11) / 19 | -41.9 [-61.1, -32.0] | -44.3 | 41.9 [32.0, 61.1] | 46.2 |
| plastic | ENV | 49 (5) / 10 | -47.4 [-77.5, -15.6] | -40.3 | 47.4 [26.2, 77.5] | 48.6 |
| plastic | PC (= stock) | 49 (5) / 10 | -53.8 [-81.5, -28.0] | -49.3 | 53.8 [28.0, 81.5] | 50.9 |
| real food | ENV | 28 (6) / 9 | -28.0 [-38.5, -7.1] | -24.5 | 32.3 [22.2, 39.9] | 33.0 |
| real food | PC (= stock) | 28 (6) / 9 | -37.0 [-45.8, -21.1] | -35.5 | 37.0 [21.1, 45.8] | 37.8 |
| confirmation half (Meal05-09, 15-19) | ENV | 34 (6) / 9 | -44.4 [-77.9, -11.6] | -42.3 | 47.6 [28.2, 77.9] | 48.4 |
| confirmation half (Meal05-09, 15-19) | PC (= stock) | 34 (6) / 9 | -50.6 [-81.8, -22.0] | -50.6 | 50.6 [22.0, 81.8] | 52.3 |
| debug half (Meal00-04, 10-14) | ENV | 43 (5) / 10 | -28.5 [-44.9, -13.1] | -28.4 | 32.8 [21.1, 44.9] | 38.6 |
| debug half (Meal00-04, 10-14) | PC (= stock) | 43 (5) / 10 | -37.5 [-51.2, -25.7] | -39.3 | 37.5 [25.7, 51.2] | 41.3 |
| confirmation half, plastic | ENV | 24 (2) / 5 | -63.7 [-90.1, -31.0] | -56.4 | 63.7 [31.0, 90.1] | 59.2 |
| confirmation half, plastic | PC (= stock) | 24 (2) / 5 | -69.7 [-91.7, -39.6] | -62.4 | 69.7 [39.6, 91.7] | 63.3 |
| confirmation half, real food | ENV | 10 (4) / 4 | -7.1 [-28.2, +10.3] | -8.5 | 20.6 [7.1, 32.1] | 22.4 |
| confirmation half, real food | PC (= stock) | 10 (4) / 4 | -20.9 [-35.9, -9.3] | -22.3 | 20.9 [15.9, 35.9] | 25.7 |
| capture 40 cm | ENV | 40 (4) / 19 | -26.3 [-51.1, -7.1] | -25.9 | 35.9 [21.3, 51.1] | 40.1 |
| capture 40 cm | PC (= stock) | 40 (4) / 19 | -35.3 [-56.9, -20.7] | -36.8 | 35.3 [20.7, 56.9] | 40.5 |
| capture 60 cm | ENV | 37 (7) / 19 | -37.0 [-64.9, -27.7] | -43.9 | 37.0 [27.7, 64.9] | 46.0 |
| capture 60 cm | PC (= stock) | 37 (7) / 19 | -47.8 [-70.4, -36.4] | -52.3 | 47.8 [36.4, 70.4] | 52.3 |
| without the 2 ambiguous-truth items | ENV | 76 (8) / 19 | -32.6 [-55.8, -16.0] | -35.2 | 37.3 [27.9, 55.8] | 43.2 |
| without the 2 ambiguous-truth items | PC (= stock) | 76 (8) / 19 | -42.8 [-61.1, -32.7] | -44.8 | 42.8 [32.7, 61.1] | 46.7 |

## Paired: plane closing minus envelope

| stratum | n pairs / meals | median APE(PC) - APE(ENV) [95 % CI] | mean | difference of medians of APE [CI] | median signed(PC) - signed(ENV) | share where PC is closer |
|---|---|---|---|---|---|---|
| all 20 meals | 77 / 19 | +5.9 [+3.9, +7.5] | +3.2 | +4.9 [-1.4, +8.7] | -7.6 | 0.16 |
| plastic | 49 / 10 | +4.0 [+1.7, +6.9] | +2.4 | +6.4 [-1.0, +12.5] | -6.8 | 0.18 |
| real food | 28 / 9 | +7.6 [+6.5, +8.7] | +4.8 | +4.7 [-7.2, +9.0] | -9.0 | 0.11 |
| confirmation half (Meal05-09, 15-19) | 34 / 9 | +6.0 [+2.1, +7.6] | +3.9 | +3.0 [-9.2, +8.6] | -6.8 | 0.09 |
| debug half (Meal00-04, 10-14) | 43 / 10 | +5.8 [+3.9, +8.4] | +2.8 | +4.7 [-3.4, +11.0] | -9.5 | 0.21 |
| confirmation half, plastic | 24 / 5 | +4.6 [+1.7, +7.0] | +4.1 | +6.1 [+1.6, +8.6] | -5.2 | 0.04 |
| confirmation half, real food | 10 / 4 | +7.7 [-3.3, +9.8] | +3.3 | +0.3 [-16.2, +13.8] | -12.7 | 0.20 |
| capture 40 cm | 40 / 19 | +5.4 [+3.4, +6.9] | +0.4 | -0.6 [-14.6, +9.0] | -7.8 | 0.25 |
| capture 60 cm | 37 / 19 | +7.0 [+3.8, +8.3] | +6.3 | +10.8 [+5.1, +12.5] | -7.6 | 0.05 |
| without the 2 ambiguous-truth items | 76 / 19 | +6.0 [+4.0, +7.5] | +3.5 | +5.5 [-0.9, +8.7] | -7.6 | 0.14 |

## By item kind

| kind (foodscan.density_table.infer_kind of the truth name) | n items | median signed % ENV / PC | median APE % ENV / PC |
|---|---|---|---|
| liquid | 2 | -52.7 / -59.2 | 52.7 / 59.2 |
| pieces | 25 | -15.6 / -22.8 | 28.4 / 22.8 |
| pile | 20 | -42.4 / -49.2 | 46.1 / 49.2 |
| puree | 14 | -13.4 / -24.6 | 21.2 / 24.6 |
| single | 9 | -36.1 / -47.8 | 36.1 / 47.8 |
| solid | 7 | -71.4 / -77.3 | 71.4 / 77.3 |

## Oracle gain (each view's own GT-fitted gain; views passing the quality rule only; NOT deployable)

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV, oracle gain | 65 (0) / 17 | -38.1 [-48.4, -19.9] | -33.8 | 38.5 [35.0, 49.0] | 43.7 |
| all 20 meals | PC, oracle gain | 65 (0) / 17 | -44.5 [-55.4, -32.4] | -43.8 | 46.8 [35.1, 55.4] | 47.5 |
| all 20 meals | ENV, fixed gain (same items) | 65 (0) / 17 | -32.1 [-47.4, -16.0] | -31.6 | 34.1 [27.5, 47.4] | 39.9 |
| all 20 meals | PC, fixed gain (same items) | 65 (0) / 17 | -39.7 [-53.8, -32.0] | -41.8 | 39.7 [32.0, 53.8] | 43.7 |
| plastic | ENV, oracle gain | 38 (0) / 8 | -38.4 [-75.1, -22.9] | -36.5 | 46.9 [34.8, 75.1] | 48.8 |
| plastic | PC, oracle gain | 38 (0) / 8 | -49.4 [-78.9, -31.6] | -46.3 | 49.4 [39.4, 78.9] | 51.5 |
| plastic | ENV, fixed gain (same items) | 38 (0) / 8 | -39.7 [-64.4, -18.5] | -37.3 | 39.7 [24.1, 64.4] | 45.3 |
| plastic | PC, fixed gain (same items) | 38 (0) / 8 | -49.1 [-69.6, -32.9] | -46.9 | 49.1 [32.9, 69.6] | 48.5 |
| real food | ENV, oracle gain | 27 (0) / 9 | -36.3 [-46.2, -15.4] | -30.1 | 36.4 [17.8, 46.2] | 36.5 |
| real food | PC, oracle gain | 27 (0) / 9 | -44.0 [-54.1, -26.3] | -40.3 | 44.0 [26.3, 54.1] | 41.9 |
| real food | ENV, fixed gain (same items) | 27 (0) / 9 | -27.5 [-37.0, -7.1] | -23.5 | 32.1 [16.9, 39.9] | 32.3 |
| real food | PC, fixed gain (same items) | 27 (0) / 9 | -36.4 [-44.5, -20.9] | -34.7 | 36.4 [20.9, 44.5] | 37.0 |
| confirmation half (Meal05-09, 15-19) | ENV, oracle gain | 27 (0) / 8 | -38.1 [-75.1, -13.4] | -38.5 | 38.1 [18.6, 75.1] | 43.3 |
| confirmation half (Meal05-09, 15-19) | PC, oracle gain | 27 (0) / 8 | -44.4 [-78.9, -23.5] | -47.3 | 44.4 [23.5, 78.9] | 48.3 |
| confirmation half (Meal05-09, 15-19) | ENV, fixed gain (same items) | 27 (0) / 8 | -31.0 [-57.2, -7.1] | -32.0 | 32.5 [16.9, 57.2] | 39.7 |
| confirmation half (Meal05-09, 15-19) | PC, fixed gain (same items) | 27 (0) / 8 | -39.6 [-62.5, -19.5] | -41.7 | 39.6 [19.5, 62.5] | 43.8 |
| debug half (Meal00-04, 10-14) | ENV, oracle gain | 38 (0) / 9 | -39.4 [-48.4, -17.8] | -30.6 | 44.9 [35.1, 49.1] | 44.0 |
| debug half (Meal00-04, 10-14) | PC, oracle gain | 38 (0) / 9 | -48.9 [-55.7, -32.4] | -41.3 | 48.9 [35.1, 55.7] | 46.9 |
| debug half (Meal00-04, 10-14) | ENV, fixed gain (same items) | 38 (0) / 9 | -32.5 [-47.4, -15.6] | -31.3 | 36.6 [22.9, 47.4] | 40.1 |
| debug half (Meal00-04, 10-14) | PC, fixed gain (same items) | 38 (0) / 9 | -42.8 [-53.8, -32.7] | -41.9 | 42.8 [32.7, 53.8] | 43.7 |
| confirmation half, plastic | ENV, oracle gain | 18 (0) / 4 | -48.9 [-87.8, -38.2] | -51.2 | 48.9 [38.2, 87.8] | 54.2 |
| confirmation half, plastic | PC, oracle gain | 18 (0) / 4 | -55.8 [-90.1, -46.2] | -57.9 | 55.8 [46.2, 90.1] | 58.5 |
| confirmation half, plastic | ENV, fixed gain (same items) | 18 (0) / 4 | -48.0 [-81.1, -29.7] | -46.1 | 48.0 [29.7, 81.1] | 49.9 |
| confirmation half, plastic | PC, fixed gain (same items) | 18 (0) / 4 | -54.9 [-84.3, -38.9] | -53.3 | 54.9 [38.9, 84.3] | 54.6 |
| confirmation half, real food | ENV, oracle gain | 9 (0) / 4 | -13.4 [-35.9, +2.2] | -12.9 | 17.5 [2.2, 36.2] | 21.5 |
| confirmation half, real food | PC, oracle gain | 9 (0) / 4 | -23.5 [-43.1, -16.1] | -26.3 | 23.5 [16.1, 43.1] | 28.1 |
| confirmation half, real food | ENV, fixed gain (same items) | 9 (0) / 4 | -7.1 [-24.2, +16.9] | -3.7 | 16.9 [7.1, 28.2] | 19.2 |
| confirmation half, real food | PC, fixed gain (same items) | 9 (0) / 4 | -20.7 [-32.0, -3.8] | -18.4 | 20.7 [3.8, 32.0] | 22.2 |
| capture 40 cm | ENV, oracle gain | 33 (0) / 16 | -22.1 [-44.9, -7.9] | -22.7 | 36.4 [24.3, 48.4] | 41.5 |
| capture 40 cm | PC, oracle gain | 33 (0) / 16 | -32.4 [-51.0, -20.1] | -34.3 | 42.2 [25.0, 51.0] | 41.5 |
| capture 40 cm | ENV, fixed gain (same items) | 33 (0) / 16 | -16.0 [-42.4, -7.1] | -21.6 | 32.8 [16.0, 44.9] | 36.3 |
| capture 40 cm | PC, fixed gain (same items) | 33 (0) / 16 | -32.0 [-49.2, -17.7] | -33.3 | 32.0 [18.8, 49.2] | 37.0 |
| capture 60 cm | ENV, oracle gain | 32 (0) / 17 | -45.6 [-49.1, -35.4] | -45.3 | 45.6 [35.4, 49.1] | 45.9 |
| capture 60 cm | PC, oracle gain | 32 (0) / 17 | -54.1 [-56.8, -43.1] | -53.7 | 54.1 [43.1, 56.8] | 53.7 |
| capture 60 cm | ENV, fixed gain (same items) | 32 (0) / 17 | -36.6 [-56.8, -31.5] | -41.8 | 36.6 [31.5, 56.8] | 43.6 |
| capture 60 cm | PC, fixed gain (same items) | 32 (0) / 17 | -46.1 [-63.1, -38.9] | -50.7 | 46.1 [38.9, 63.1] | 50.7 |
| without the 2 ambiguous-truth items | ENV, oracle gain | 64 (0) / 16 | -38.2 [-48.4, -22.9] | -34.4 | 39.4 [35.1, 49.1] | 44.3 |
| without the 2 ambiguous-truth items | PC, oracle gain | 64 (0) / 16 | -45.7 [-55.2, -33.8] | -44.3 | 46.9 [38.6, 55.2] | 48.0 |
| without the 2 ambiguous-truth items | ENV, fixed gain (same items) | 64 (0) / 16 | -32.2 [-47.4, -18.5] | -32.3 | 35.1 [28.0, 47.4] | 40.3 |
| without the 2 ambiguous-truth items | PC, fixed gain (same items) | 64 (0) / 16 | -39.9 [-53.8, -32.7] | -42.4 | 39.9 [32.7, 53.8] | 44.4 |

## Gate statistic (shipped depth_noise_sigma on one view)

| views | n | sigma p10 / p50 / p90 (mm) | share > 12 mm | share <= 4.6 mm | stock gate opens carve | reasons |
|---|---|---|---|---|---|---|
| all | 40 | 7.1 / 12.3 / 16.4 | 0.55 | 0.05 | 0 of 40 | 1 views < 8 |
| plastic | 20 | 6.0 / 11.0 / 14.5 | 0.45 | 0.10 | 0 of 20 | 1 views < 8 |
| real food | 20 | 8.2 / 13.6 / 17.0 | 0.65 | 0.00 | 0 of 20 | 1 views < 8 |
| 40 cm | 20 | 6.0 / 13.4 / 16.4 | 0.55 | 0.10 | 0 of 20 | 1 views < 8 |
| 60 cm | 20 | 9.8 / 12.3 / 14.8 | 0.55 | 0.00 | 0 of 20 | 1 views < 8 |
