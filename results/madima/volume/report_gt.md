# Madima23 single-view volume, GT masks (+ twins, support diagnostic)

88 items, 20 meals; ENV = visible-surface envelope above the ring support, PC = plane closing with the shipped underside correction (STOCK == PC on one view). Error = (estimate - xlsx volume) / xlsx volume. Meal-clustered bootstrap (2000, seed 0).

## Estimators vs the xlsx volume

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV | 86 (2) / 20 | -29.0 [-44.7, -12.2] | -24.8 | 32.6 [24.7, 47.8] | 39.9 |
| all 20 meals | PC (= stock) | 86 (2) / 20 | -37.7 [-51.1, -26.9] | -36.0 | 39.0 [29.9, 53.6] | 42.8 |
| plastic | ENV | 52 (2) / 10 | -31.3 [-56.8, -13.4] | -33.5 | 36.0 [21.7, 56.8] | 41.2 |
| plastic | PC (= stock) | 52 (2) / 10 | -41.6 [-63.0, -29.9] | -43.4 | 41.6 [29.9, 63.0] | 45.1 |
| real food | ENV | 34 (0) / 10 | -23.9 [-34.8, +4.1] | -11.5 | 30.6 [21.5, 41.1] | 37.9 |
| real food | PC (= stock) | 34 (0) / 10 | -31.9 [-42.5, -11.5] | -24.5 | 34.2 [23.8, 45.0] | 39.3 |
| confirmation half (Meal05-09, 15-19) | ENV | 38 (2) / 10 | -30.4 [-57.8, -2.5] | -24.6 | 41.4 [25.4, 57.8] | 47.1 |
| confirmation half (Meal05-09, 15-19) | PC (= stock) | 38 (2) / 10 | -39.0 [-63.0, -16.0] | -35.7 | 43.6 [24.0, 63.6] | 48.5 |
| debug half (Meal00-04, 10-14) | ENV | 48 (0) / 10 | -24.9 [-42.9, -11.8] | -24.9 | 30.2 [15.8, 42.9] | 34.2 |
| debug half (Meal00-04, 10-14) | PC (= stock) | 48 (0) / 10 | -34.0 [-49.9, -27.5] | -36.2 | 34.0 [27.5, 49.9] | 38.3 |
| confirmation half, plastic | ENV | 24 (2) / 5 | -54.2 [-73.6, -31.0] | -49.6 | 54.2 [31.0, 73.6] | 52.4 |
| confirmation half, plastic | PC (= stock) | 24 (2) / 5 | -61.2 [-77.9, -39.7] | -56.4 | 61.2 [39.7, 77.9] | 57.4 |
| confirmation half, real food | ENV | 14 (0) / 5 | -0.4 [-24.1, +19.1] | +18.2 | 21.6 [3.4, 30.3] | 37.9 |
| confirmation half, real food | PC (= stock) | 14 (0) / 5 | -11.5 [-31.4, -2.7] | -0.1 | 23.8 [14.5, 32.6] | 33.1 |
| capture 40 cm | ENV | 44 (0) / 20 | -11.4 [-33.4, -7.3] | -14.3 | 29.0 [15.8, 45.0] | 34.9 |
| capture 40 cm | PC (= stock) | 44 (0) / 20 | -25.8 [-42.4, -16.5] | -26.9 | 28.7 [20.1, 47.5] | 35.4 |
| capture 60 cm | ENV | 42 (2) / 20 | -36.9 [-54.4, -24.2] | -35.7 | 38.2 [26.7, 56.8] | 45.1 |
| capture 60 cm | PC (= stock) | 42 (2) / 20 | -45.7 [-60.6, -33.4] | -45.4 | 49.2 [34.2, 63.5] | 50.6 |
| without the 2 ambiguous-truth items | ENV | 82 (2) / 19 | -29.6 [-45.2, -13.7] | -29.1 | 31.7 [23.8, 47.8] | 37.5 |
| without the 2 ambiguous-truth items | PC (= stock) | 82 (2) / 19 | -38.4 [-53.5, -28.7] | -39.4 | 38.4 [28.7, 53.5] | 41.4 |

## Paired: plane closing minus envelope

| stratum | n pairs / meals | median APE(PC) - APE(ENV) [95 % CI] | mean | difference of medians of APE [CI] | median signed(PC) - signed(ENV) | share where PC is closer |
|---|---|---|---|---|---|---|
| all 20 meals | 86 / 20 | +6.3 [+4.9, +7.5] | +2.9 | +6.4 [-0.2, +8.7] | -8.8 | 0.17 |
| plastic | 52 / 10 | +6.0 [+4.5, +7.2] | +3.9 | +5.7 [+1.8, +11.2] | -7.9 | 0.17 |
| real food | 34 / 10 | +7.2 [+3.1, +8.2] | +1.4 | +3.6 [-6.7, +8.1] | -9.3 | 0.18 |
| confirmation half (Meal05-09, 15-19) | 38 / 10 | +6.4 [+2.6, +7.3] | +1.4 | +2.2 [-8.2, +8.7] | -7.3 | 0.16 |
| debug half (Meal00-04, 10-14) | 48 / 10 | +6.3 [+5.8, +9.3] | +4.1 | +3.8 [-0.2, +12.4] | -10.4 | 0.19 |
| confirmation half, plastic | 24 / 5 | +5.8 [+3.9, +6.8] | +5.0 | +7.0 [+4.3, +8.7] | -6.4 | 0.04 |
| confirmation half, real food | 14 / 5 | +7.2 [-15.5, +8.4] | -4.8 | +2.2 [-6.5, +14.9] | -13.9 | 0.36 |
| capture 40 cm | 44 / 20 | +6.2 [+4.9, +7.8] | +0.5 | -0.3 [-9.7, +9.1] | -10.5 | 0.27 |
| capture 60 cm | 42 / 20 | +6.5 [+4.2, +8.5] | +5.4 | +11.0 [+5.2, +12.4] | -7.8 | 0.07 |
| without the 2 ambiguous-truth items | 82 / 19 | +6.3 [+4.9, +7.3] | +3.9 | +6.8 [-0.8, +9.0] | -8.5 | 0.16 |

## By item kind

| kind (foodscan.density_table.infer_kind of the truth name) | n items | median signed % ENV / PC | median APE % ENV / PC |
|---|---|---|---|
| liquid | 2 | -53.2 / -59.6 | 53.2 / 59.6 |
| pieces | 30 | -9.5 / -22.3 | 23.7 / 22.3 |
| pile | 22 | -38.7 / -45.0 | 43.0 / 45.0 |
| puree | 14 | -14.4 / -25.6 | 20.5 / 25.6 |
| single | 10 | -30.8 / -39.0 | 47.1 / 56.3 |
| solid | 8 | -48.8 / -55.6 | 48.8 / 55.6 |

## Oracle gain (each view's own GT-fitted gain; views passing the quality rule only; NOT deployable)

| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |
|---|---|---|---|---|---|---|
| all 20 meals | ENV, oracle gain | 70 (0) / 17 | -36.3 [-45.8, -20.8] | -28.9 | 39.5 [33.5, 47.2] | 41.7 |
| all 20 meals | PC, oracle gain | 70 (0) / 17 | -44.2 [-53.3, -31.7] | -39.4 | 44.3 [38.5, 53.7] | 45.4 |
| all 20 meals | ENV, fixed gain (same items) | 70 (0) / 17 | -30.2 [-44.8, -15.8] | -26.0 | 33.6 [26.7, 46.7] | 38.5 |
| all 20 meals | PC, fixed gain (same items) | 70 (0) / 17 | -38.5 [-51.3, -29.4] | -36.8 | 39.4 [32.2, 53.4] | 42.0 |
| plastic | ENV, oracle gain | 40 (0) / 8 | -38.2 [-64.5, -24.5] | -33.0 | 40.1 [32.5, 68.5] | 44.6 |
| plastic | PC, oracle gain | 40 (0) / 8 | -46.1 [-70.1, -35.8] | -43.1 | 46.1 [41.6, 70.1] | 48.2 |
| plastic | ENV, fixed gain (same items) | 40 (0) / 8 | -35.2 [-57.8, -19.5] | -32.9 | 38.5 [24.3, 57.8] | 40.5 |
| plastic | PC, fixed gain (same items) | 40 (0) / 8 | -44.8 [-63.0, -32.8] | -43.0 | 44.8 [32.8, 63.0] | 44.5 |
| real food | ENV, oracle gain | 30 (0) / 9 | -34.5 [-45.0, -10.5] | -23.4 | 39.0 [25.6, 46.5] | 37.9 |
| real food | PC, oracle gain | 30 (0) / 9 | -42.8 [-50.9, -23.1] | -34.4 | 44.3 [25.6, 55.4] | 41.7 |
| real food | ENV, fixed gain (same items) | 30 (0) / 9 | -25.1 [-36.3, -2.6] | -16.7 | 30.6 [22.6, 41.1] | 35.9 |
| real food | PC, fixed gain (same items) | 30 (0) / 9 | -33.1 [-42.5, -14.5] | -28.6 | 34.2 [23.5, 45.0] | 38.7 |
| confirmation half (Meal05-09, 15-19) | ENV, oracle gain | 28 (0) / 8 | -36.1 [-68.6, -4.7] | -29.9 | 38.2 [21.2, 75.3] | 43.5 |
| confirmation half (Meal05-09, 15-19) | PC, oracle gain | 28 (0) / 8 | -42.7 [-73.8, -18.9] | -40.1 | 44.3 [24.3, 78.6] | 47.0 |
| confirmation half (Meal05-09, 15-19) | ENV, fixed gain (same items) | 28 (0) / 8 | -27.6 [-57.3, -1.4] | -21.8 | 32.8 [19.1, 57.8] | 40.9 |
| confirmation half (Meal05-09, 15-19) | PC, fixed gain (same items) | 28 (0) / 8 | -35.8 [-63.0, -13.6] | -32.9 | 38.5 [20.2, 63.3] | 43.0 |
| debug half (Meal00-04, 10-14) | ENV, oracle gain | 42 (0) / 9 | -36.3 [-46.0, -20.7] | -28.2 | 40.6 [32.7, 47.2] | 40.5 |
| debug half (Meal00-04, 10-14) | PC, oracle gain | 42 (0) / 9 | -45.0 [-53.4, -33.7] | -39.0 | 45.0 [38.5, 53.4] | 44.4 |
| debug half (Meal00-04, 10-14) | ENV, fixed gain (same items) | 42 (0) / 9 | -31.3 [-45.0, -15.8] | -28.8 | 34.8 [23.3, 45.2] | 36.9 |
| debug half (Meal00-04, 10-14) | PC, fixed gain (same items) | 42 (0) / 9 | -41.6 [-52.5, -32.2] | -39.4 | 41.6 [32.2, 52.5] | 41.3 |
| confirmation half, plastic | ENV, oracle gain | 18 (0) / 4 | -49.1 [-75.5, -38.2] | -48.0 | 49.1 [38.2, 75.5] | 50.9 |
| confirmation half, plastic | PC, oracle gain | 18 (0) / 4 | -55.6 [-79.5, -46.1] | -55.1 | 55.6 [46.1, 79.5] | 55.6 |
| confirmation half, plastic | ENV, fixed gain (same items) | 18 (0) / 4 | -48.3 [-66.8, -29.8] | -42.0 | 48.3 [29.8, 66.8] | 45.8 |
| confirmation half, plastic | PC, fixed gain (same items) | 18 (0) / 4 | -54.9 [-71.2, -38.8] | -49.7 | 54.9 [38.8, 71.2] | 51.0 |
| confirmation half, real food | ENV, oracle gain | 10 (0) / 4 | -9.3 [-30.8, +22.1] | +2.6 | 22.7 [14.2, 34.4] | 30.3 |
| confirmation half, real food | PC, oracle gain | 10 (0) / 4 | -20.6 [-37.4, -0.8] | -13.0 | 24.3 [17.2, 40.9] | 31.4 |
| confirmation half, real food | ENV, fixed gain (same items) | 10 (0) / 4 | -0.4 [-24.1, +35.5] | +14.5 | 21.6 [3.4, 35.5] | 32.0 |
| confirmation half, real food | PC, fixed gain (same items) | 10 (0) / 4 | -11.5 [-31.4, +9.9] | -2.6 | 19.8 [14.5, 32.6] | 28.7 |
| capture 40 cm | ENV, oracle gain | 35 (0) / 16 | -22.5 [-42.0, -7.4] | -20.4 | 38.0 [25.9, 45.3] | 38.5 |
| capture 40 cm | PC, oracle gain | 35 (0) / 16 | -31.7 [-49.2, -21.6] | -31.9 | 42.3 [25.6, 49.2] | 39.5 |
| capture 40 cm | ENV, fixed gain (same items) | 35 (0) / 16 | -15.8 [-41.4, -7.8] | -18.2 | 29.4 [15.8, 45.0] | 32.6 |
| capture 40 cm | PC, fixed gain (same items) | 35 (0) / 16 | -27.5 [-47.5, -17.0] | -29.9 | 27.5 [20.1, 47.5] | 34.1 |
| capture 60 cm | ENV, oracle gain | 35 (0) / 17 | -44.4 [-48.7, -31.3] | -37.4 | 45.7 [34.2, 49.5] | 45.0 |
| capture 60 cm | PC, oracle gain | 35 (0) / 17 | -51.3 [-55.9, -41.2] | -46.9 | 51.4 [42.1, 57.1] | 51.4 |
| capture 60 cm | ENV, fixed gain (same items) | 35 (0) / 17 | -36.3 [-54.3, -26.7] | -33.8 | 37.4 [31.1, 54.3] | 44.4 |
| capture 60 cm | PC, fixed gain (same items) | 35 (0) / 17 | -42.5 [-59.5, -34.6] | -43.7 | 48.9 [38.5, 60.6] | 49.8 |
| without the 2 ambiguous-truth items | ENV, oracle gain | 69 (0) / 17 | -37.6 [-45.9, -23.5] | -31.1 | 38.9 [32.7, 47.2] | 40.6 |
| without the 2 ambiguous-truth items | PC, oracle gain | 69 (0) / 17 | -44.3 [-53.3, -33.7] | -41.1 | 44.3 [37.4, 53.3] | 45.0 |
| without the 2 ambiguous-truth items | ENV, fixed gain (same items) | 69 (0) / 17 | -31.0 [-45.0, -17.3] | -28.6 | 33.4 [26.1, 45.5] | 36.8 |
| without the 2 ambiguous-truth items | PC, fixed gain (same items) | 69 (0) / 17 | -39.1 [-52.5, -31.4] | -38.9 | 39.1 [31.4, 52.5] | 41.0 |

## Gate statistic (shipped depth_noise_sigma on one view)

| views | n | sigma p10 / p50 / p90 (mm) | share > 12 mm | share <= 4.6 mm | stock gate opens carve | reasons |
|---|---|---|---|---|---|---|
| all | 40 | 7.1 / 12.3 / 16.4 | 0.55 | 0.05 | 0 of 40 | 1 views < 8 |
| plastic | 20 | 6.0 / 11.0 / 14.5 | 0.45 | 0.10 | 0 of 20 | 1 views < 8 |
| real food | 20 | 8.2 / 13.6 / 16.5 | 0.65 | 0.00 | 0 of 20 | 1 views < 8 |
| 40 cm | 20 | 6.0 / 13.4 / 16.4 | 0.55 | 0.10 | 0 of 20 | 1 views < 8 |
| 60 cm | 20 | 9.8 / 12.3 / 14.8 | 0.55 | 0.00 | 0 of 20 | 1 views < 8 |

## Twins: the same estimators on the clean GT range and on the simulated sensors (amendment A1)

| stratum | source | estimator | n items / meals | median signed % [95 % CI] | median APE % [95 % CI] | median real-minus-source signed difference (points) [CI] |
|---|---|---|---|---|---|---|
| all 20 meals | real sensor (fixed gain) | ENV | 86 / 20 | -29.0 [-44.7, -12.2] | 32.6 [24.7, 47.8] | - |
| all 20 meals | real sensor (fixed gain) | PC | 86 / 20 | -37.7 [-51.1, -26.9] | 39.0 [29.9, 53.6] | - |
| all 20 meals | clean | ENV | 85 / 20 | -42.4 [-58.8, -30.9] | 43.6 [33.8, 58.8] | +20.0 [+12.7, +26.9] |
| all 20 meals | clean | PC | 85 / 20 | -50.9 [-63.7, -41.2] | 50.9 [41.2, 63.7] | +18.5 [+11.1, +24.1] |
| all 20 meals | iphone_v2 | ENV | 85 / 20 | -45.8 [-58.3, -37.7] | 45.8 [38.1, 58.3] | +24.5 [+17.4, +30.8] |
| all 20 meals | iphone_v2 | PC | 85 / 20 | -53.8 [-64.2, -44.1] | 53.8 [44.1, 64.2] | +22.0 [+14.6, +24.4] |
| all 20 meals | v3b_low | ENV | 84 / 20 | -55.7 [-65.9, -44.7] | 55.7 [44.7, 65.9] | +30.3 [+25.1, +37.4] |
| all 20 meals | v3b_low | PC | 84 / 20 | -62.8 [-70.3, -52.7] | 62.8 [52.7, 70.3] | +26.6 [+21.7, +32.9] |
| all 20 meals | v3b_nom | ENV | 84 / 20 | -56.0 [-66.5, -45.4] | 56.0 [45.4, 66.5] | +30.3 [+23.7, +39.5] |
| all 20 meals | v3b_nom | PC | 84 / 20 | -62.5 [-70.9, -53.2] | 62.5 [53.2, 70.9] | +26.1 [+20.0, +33.0] |
| all 20 meals | v3b_high | ENV | 86 / 20 | -58.5 [-63.7, -45.9] | 58.5 [45.9, 63.7] | +29.2 [+14.8, +38.0] |
| all 20 meals | v3b_high | PC | 86 / 20 | -65.0 [-70.0, -52.9] | 65.0 [52.9, 70.0] | +24.7 [+12.3, +32.9] |
| plastic | real sensor (fixed gain) | ENV | 52 / 10 | -31.3 [-56.8, -13.4] | 36.0 [21.7, 56.8] | - |
| plastic | real sensor (fixed gain) | PC | 52 / 10 | -41.6 [-63.0, -29.9] | 41.6 [29.9, 63.0] | - |
| plastic | clean | ENV | 51 / 10 | -41.7 [-56.1, -30.5] | 41.7 [30.5, 56.1] | +13.4 [+4.7, +22.1] |
| plastic | clean | PC | 51 / 10 | -49.4 [-63.3, -39.7] | 49.4 [39.7, 63.3] | +12.5 [+5.3, +19.4] |
| plastic | iphone_v2 | ENV | 51 / 10 | -45.4 [-57.3, -35.7] | 45.4 [35.7, 57.3] | +19.1 [+10.2, +27.6] |
| plastic | iphone_v2 | PC | 51 / 10 | -52.8 [-63.8, -44.2] | 52.8 [44.2, 63.8] | +15.3 [+8.2, +22.8] |
| plastic | v3b_low | ENV | 50 / 10 | -56.6 [-66.0, -44.7] | 56.6 [44.7, 66.0] | +26.5 [+21.5, +33.3] |
| plastic | v3b_low | PC | 50 / 10 | -63.3 [-70.8, -53.1] | 63.3 [53.1, 70.8] | +23.3 [+17.8, +28.0] |
| plastic | v3b_nom | ENV | 50 / 10 | -56.5 [-64.7, -45.4] | 56.5 [45.4, 64.7] | +26.3 [+19.9, +32.5] |
| plastic | v3b_nom | PC | 50 / 10 | -62.4 [-70.3, -53.6] | 62.4 [53.6, 70.3] | +23.1 [+16.7, +27.0] |
| plastic | v3b_high | ENV | 52 / 10 | -56.0 [-61.2, -44.2] | 56.0 [44.2, 61.2] | +18.3 [+9.4, +30.8] |
| plastic | v3b_high | PC | 52 / 10 | -63.3 [-67.2, -53.0] | 63.3 [53.0, 67.2] | +16.1 [+8.9, +25.1] |
| real food | real sensor (fixed gain) | ENV | 34 / 10 | -23.9 [-34.8, +4.1] | 30.6 [21.5, 41.1] | - |
| real food | real sensor (fixed gain) | PC | 34 / 10 | -31.9 [-42.5, -11.5] | 34.2 [23.8, 45.0] | - |
| real food | clean | ENV | 34 / 10 | -48.4 [-65.2, -27.6] | 48.9 [29.0, 65.2] | +30.9 [+22.6, +38.6] |
| real food | clean | PC | 34 / 10 | -55.9 [-70.3, -41.1] | 55.9 [41.1, 70.3] | +27.5 [+21.5, +36.6] |
| real food | iphone_v2 | ENV | 34 / 10 | -53.7 [-71.0, -29.5] | 53.7 [31.8, 71.0] | +31.0 [+23.8, +40.8] |
| real food | iphone_v2 | PC | 34 / 10 | -59.5 [-75.2, -41.3] | 59.5 [41.3, 75.2] | +27.4 [+21.8, +36.8] |
| real food | v3b_low | ENV | 34 / 10 | -55.2 [-73.5, -35.1] | 55.2 [38.5, 73.5] | +42.1 [+31.6, +45.1] |
| real food | v3b_low | PC | 34 / 10 | -62.1 [-76.9, -42.8] | 62.1 [42.8, 76.9] | +35.2 [+28.3, +40.2] |
| real food | v3b_nom | ENV | 34 / 10 | -56.0 [-73.8, -35.4] | 56.0 [39.2, 73.8] | +42.5 [+32.0, +46.2] |
| real food | v3b_nom | PC | 34 / 10 | -63.1 [-77.2, -43.7] | 63.1 [43.7, 77.2] | +37.5 [+29.2, +41.4] |
| real food | v3b_high | ENV | 34 / 10 | -60.7 [-74.9, -38.6] | 60.7 [39.9, 74.9] | +43.3 [+33.7, +49.4] |
| real food | v3b_high | PC | 34 / 10 | -65.5 [-78.1, -47.4] | 65.5 [47.4, 78.1] | +37.5 [+30.6, +44.7] |
| confirmation half | real sensor (fixed gain) | ENV | 38 / 10 | -30.4 [-57.8, -2.5] | 41.4 [25.4, 57.8] | - |
| confirmation half | real sensor (fixed gain) | PC | 38 / 10 | -39.0 [-63.0, -16.0] | 43.6 [24.0, 63.6] | - |
| confirmation half | clean | ENV | 37 / 10 | -37.1 [-56.3, -26.1] | 42.4 [29.0, 56.3] | +12.4 [-3.6, +30.3] |
| confirmation half | clean | PC | 37 / 10 | -47.5 [-63.5, -41.0] | 47.5 [41.0, 63.5] | +11.4 [-3.0, +26.9] |
| confirmation half | iphone_v2 | ENV | 37 / 10 | -40.9 [-59.5, -27.5] | 40.9 [31.8, 59.5] | +15.7 [+0.6, +35.4] |
| confirmation half | iphone_v2 | PC | 37 / 10 | -50.0 [-64.7, -41.3] | 50.0 [41.3, 64.7] | +14.4 [+1.1, +30.2] |
| confirmation half | v3b_low | ENV | 36 / 10 | -50.3 [-65.7, -33.4] | 50.3 [35.2, 65.7] | +26.5 [+9.9, +41.0] |
| confirmation half | v3b_low | PC | 36 / 10 | -58.3 [-70.2, -42.6] | 58.3 [42.6, 70.2] | +24.7 [+9.1, +33.8] |
| confirmation half | v3b_nom | ENV | 36 / 10 | -48.4 [-64.6, -34.6] | 48.4 [36.8, 64.6] | +25.2 [+9.7, +42.0] |
| confirmation half | v3b_nom | PC | 36 / 10 | -58.3 [-69.5, -43.3] | 58.3 [43.3, 69.5] | +22.8 [+8.9, +35.3] |
| confirmation half | v3b_high | ENV | 38 / 10 | -51.9 [-63.7, -36.8] | 51.9 [38.5, 63.7] | +19.9 [+4.1, +41.6] |
| confirmation half | v3b_high | PC | 38 / 10 | -59.2 [-70.0, -44.5] | 59.2 [44.5, 70.0] | +17.4 [+4.1, +37.2] |

## Support diagnostic (amendment A3, uses ground truth, NOT deployable)

| stratum | source | support | estimator | n items / meals | median signed % [95 % CI] | median APE % [95 % CI] | mean signed % |
|---|---|---|---|---|---|---|---|
| all 20 meals | real | ring | ENV | 86 / 20 | -29.0 [-44.7, -12.2] | 32.6 [24.7, 47.8] | -24.8 |
| all 20 meals | real | ring | PC | 86 / 20 | -37.7 [-51.1, -26.9] | 39.0 [29.9, 53.6] | -36.0 |
| all 20 meals | real | oracle | ENV | 88 / 20 | +12.6 [+1.0, +21.3] | 24.0 [16.1, 27.6] | +13.7 |
| all 20 meals | real | oracle | PC | 88 / 20 | -5.0 [-13.0, +2.0] | 16.8 [13.5, 21.9] | -3.8 |
| all 20 meals | clean | ring | ENV | 87 / 20 | -43.4 [-58.9, -30.9] | 45.0 [34.0, 58.9] | -42.9 |
| all 20 meals | clean | ring | PC | 87 / 20 | -52.4 [-63.9, -42.3] | 52.4 [42.3, 63.9] | -51.9 |
| all 20 meals | clean | oracle | ENV | 88 / 20 | -9.7 [-13.8, -4.1] | 14.4 [11.7, 17.5] | -6.4 |
| all 20 meals | clean | oracle | PC | 88 / 20 | -22.8 [-25.6, -19.3] | 22.9 [19.9, 25.8] | -20.6 |
| all 20 meals | iphone_v2 | ring | ENV | 87 / 20 | -46.2 [-59.5, -38.1] | 46.2 [38.5, 59.5] | -47.0 |
| all 20 meals | iphone_v2 | ring | PC | 87 / 20 | -55.3 [-64.7, -44.3] | 55.3 [44.3, 64.7] | -54.4 |
| all 20 meals | iphone_v2 | oracle | ENV | 88 / 20 | -13.7 [-17.4, -7.3] | 15.7 [12.1, 18.4] | -11.1 |
| all 20 meals | iphone_v2 | oracle | PC | 88 / 20 | -24.3 [-26.8, -20.4] | 25.0 [20.7, 27.5] | -23.5 |
| all 20 meals | v3b_low | ring | ENV | 86 / 20 | -56.9 [-67.1, -44.9] | 56.9 [44.9, 67.1] | -54.1 |
| all 20 meals | v3b_low | ring | PC | 86 / 20 | -63.3 [-71.2, -52.9] | 63.3 [52.9, 71.2] | -60.8 |
| all 20 meals | v3b_low | oracle | ENV | 88 / 20 | -21.1 [-26.5, -14.7] | 23.0 [15.1, 27.7] | -16.4 |
| all 20 meals | v3b_low | oracle | PC | 88 / 20 | -32.1 [-37.2, -26.5] | 34.1 [28.2, 38.3] | -29.6 |
| all 20 meals | v3b_nom | ring | ENV | 86 / 20 | -57.0 [-67.0, -45.5] | 57.0 [45.5, 67.0] | -53.9 |
| all 20 meals | v3b_nom | ring | PC | 86 / 20 | -63.3 [-71.7, -53.4] | 63.3 [53.4, 71.7] | -60.6 |
| all 20 meals | v3b_nom | oracle | ENV | 88 / 20 | -20.7 [-26.7, -14.6] | 22.4 [16.6, 27.9] | -16.3 |
| all 20 meals | v3b_nom | oracle | PC | 88 / 20 | -32.5 [-37.5, -26.3] | 34.1 [27.2, 37.8] | -29.5 |
| all 20 meals | v3b_high | ring | ENV | 88 / 20 | -59.0 [-65.5, -46.9] | 59.0 [46.9, 65.5] | -53.2 |
| all 20 meals | v3b_high | ring | PC | 88 / 20 | -65.1 [-70.3, -52.9] | 65.1 [52.9, 70.3] | -60.1 |
| all 20 meals | v3b_high | oracle | ENV | 88 / 20 | -19.7 [-26.5, -13.9] | 22.4 [16.7, 27.2] | -16.3 |
| all 20 meals | v3b_high | oracle | PC | 88 / 20 | -31.9 [-38.2, -27.7] | 32.9 [27.8, 38.4] | -29.4 |
| plastic | real | ring | ENV | 52 / 10 | -31.3 [-56.8, -13.4] | 36.0 [21.7, 56.8] | -33.5 |
| plastic | real | ring | PC | 52 / 10 | -41.6 [-63.0, -29.9] | 41.6 [29.9, 63.0] | -43.4 |
| plastic | real | oracle | ENV | 54 / 10 | +0.8 [-12.8, +13.6] | 21.1 [13.3, 25.3] | +1.7 |
| plastic | real | oracle | PC | 54 / 10 | -13.6 [-27.3, -5.4] | 17.2 [13.7, 28.6] | -14.4 |
| plastic | clean | ring | ENV | 53 / 10 | -42.1 [-56.3, -30.5] | 42.1 [30.5, 56.3] | -43.8 |
| plastic | clean | ring | PC | 53 / 10 | -49.6 [-63.5, -39.7] | 49.6 [39.7, 63.5] | -52.8 |
| plastic | clean | oracle | ENV | 54 / 10 | -12.0 [-14.6, -6.3] | 13.4 [11.1, 15.8] | -9.7 |
| plastic | clean | oracle | PC | 54 / 10 | -23.2 [-26.8, -20.7] | 23.2 [20.7, 26.8] | -23.8 |
| plastic | iphone_v2 | ring | ENV | 53 / 10 | -45.8 [-57.7, -37.4] | 45.8 [37.4, 57.7] | -48.4 |
| plastic | iphone_v2 | ring | PC | 53 / 10 | -53.2 [-64.2, -44.6] | 53.2 [44.6, 64.2] | -55.7 |
| plastic | iphone_v2 | oracle | ENV | 54 / 10 | -16.8 [-19.6, -7.8] | 16.8 [12.1, 19.6] | -15.2 |
| plastic | iphone_v2 | oracle | PC | 54 / 10 | -26.0 [-30.7, -21.0] | 26.0 [21.0, 30.7] | -27.3 |
| plastic | v3b_low | ring | ENV | 52 / 10 | -58.0 [-69.5, -44.7] | 58.0 [44.7, 69.5] | -56.2 |
| plastic | v3b_low | ring | PC | 52 / 10 | -64.1 [-74.1, -53.1] | 64.1 [53.1, 74.1] | -62.9 |
| plastic | v3b_low | oracle | ENV | 54 / 10 | -24.3 [-28.7, -16.7] | 24.3 [16.7, 28.7] | -21.4 |
| plastic | v3b_low | oracle | PC | 54 / 10 | -34.9 [-39.4, -29.2] | 34.9 [29.2, 39.4] | -34.1 |
| plastic | v3b_nom | ring | ENV | 52 / 10 | -57.8 [-65.8, -45.4] | 57.8 [45.4, 65.8] | -55.7 |
| plastic | v3b_nom | ring | PC | 52 / 10 | -63.3 [-71.7, -53.9] | 63.3 [53.9, 71.7] | -62.4 |
| plastic | v3b_nom | oracle | ENV | 54 / 10 | -24.0 [-29.9, -16.6] | 24.0 [16.6, 29.9] | -20.9 |
| plastic | v3b_nom | oracle | PC | 54 / 10 | -35.3 [-40.3, -29.1] | 35.3 [29.1, 40.3] | -33.5 |
| plastic | v3b_high | ring | ENV | 54 / 10 | -58.0 [-61.8, -45.5] | 58.0 [45.5, 61.8] | -54.1 |
| plastic | v3b_high | ring | PC | 54 / 10 | -64.9 [-68.3, -53.7] | 64.9 [53.7, 68.3] | -61.1 |
| plastic | v3b_high | oracle | ENV | 54 / 10 | -23.0 [-28.6, -13.7] | 23.0 [14.8, 28.6] | -19.5 |
| plastic | v3b_high | oracle | PC | 54 / 10 | -36.0 [-39.2, -25.8] | 36.0 [25.8, 39.2] | -32.4 |
| real food | real | ring | ENV | 34 / 10 | -23.9 [-34.8, +4.1] | 30.6 [21.5, 41.1] | -11.5 |
| real food | real | ring | PC | 34 / 10 | -31.9 [-42.5, -11.5] | 34.2 [23.8, 45.0] | -24.5 |
| real food | real | oracle | ENV | 34 / 10 | +25.8 [+12.1, +42.4] | 26.6 [16.1, 42.4] | +32.8 |
| real food | real | oracle | PC | 34 / 10 | +8.0 [-3.1, +18.6] | 14.3 [11.3, 19.3] | +12.9 |
| real food | clean | ring | ENV | 34 / 10 | -48.4 [-65.2, -27.6] | 48.9 [29.0, 65.2] | -41.4 |
| real food | clean | ring | PC | 34 / 10 | -55.9 [-70.3, -41.1] | 55.9 [41.1, 70.3] | -50.5 |
| real food | clean | oracle | ENV | 34 / 10 | -7.9 [-18.5, +8.7] | 16.1 [10.8, 20.0] | -1.1 |
| real food | clean | oracle | PC | 34 / 10 | -20.2 [-25.7, -9.1] | 21.0 [17.7, 27.9] | -15.4 |
| real food | iphone_v2 | ring | ENV | 34 / 10 | -53.7 [-71.0, -29.5] | 53.7 [31.8, 71.0] | -44.9 |
| real food | iphone_v2 | ring | PC | 34 / 10 | -59.5 [-75.2, -41.3] | 59.5 [41.3, 75.2] | -52.5 |
| real food | iphone_v2 | oracle | ENV | 34 / 10 | -8.6 [-17.3, +1.3] | 13.7 [8.6, 20.2] | -4.7 |
| real food | iphone_v2 | oracle | PC | 34 / 10 | -20.0 [-25.4, -13.4] | 21.8 [16.9, 27.5] | -17.5 |
| real food | v3b_low | ring | ENV | 34 / 10 | -55.2 [-73.5, -35.1] | 55.2 [38.5, 73.5] | -50.7 |
| real food | v3b_low | ring | PC | 34 / 10 | -62.1 [-76.9, -42.8] | 62.1 [42.8, 76.9] | -57.6 |
| real food | v3b_low | oracle | ENV | 34 / 10 | -15.1 [-25.0, -4.8] | 19.8 [11.9, 28.2] | -8.5 |
| real food | v3b_low | oracle | PC | 34 / 10 | -26.9 [-36.5, -18.4] | 31.1 [21.6, 38.1] | -22.5 |
| real food | v3b_nom | ring | ENV | 34 / 10 | -56.0 [-73.8, -35.4] | 56.0 [39.2, 73.8] | -51.1 |
| real food | v3b_nom | ring | PC | 34 / 10 | -63.1 [-77.2, -43.7] | 63.1 [43.7, 77.2] | -57.9 |
| real food | v3b_nom | oracle | ENV | 34 / 10 | -16.7 [-24.3, -5.9] | 20.7 [12.6, 27.2] | -9.1 |
| real food | v3b_nom | oracle | PC | 34 / 10 | -28.2 [-35.0, -19.3] | 31.5 [22.7, 37.5] | -23.1 |
| real food | v3b_high | ring | ENV | 34 / 10 | -60.7 [-74.9, -38.6] | 60.7 [39.9, 74.9] | -51.9 |
| real food | v3b_high | ring | PC | 34 / 10 | -65.5 [-78.1, -47.4] | 65.5 [47.4, 78.1] | -58.5 |
| real food | v3b_high | oracle | ENV | 34 / 10 | -17.4 [-26.5, -9.7] | 20.5 [15.3, 29.0] | -11.3 |
| real food | v3b_high | oracle | PC | 34 / 10 | -29.9 [-38.2, -24.0] | 31.6 [25.2, 40.6] | -24.8 |
| confirmation half | real | ring | ENV | 38 / 10 | -30.4 [-57.8, -2.5] | 41.4 [25.4, 57.8] | -24.6 |
| confirmation half | real | ring | PC | 38 / 10 | -39.0 [-63.0, -16.0] | 43.6 [24.0, 63.6] | -35.7 |
| confirmation half | real | oracle | ENV | 40 / 10 | +12.6 [-12.4, +32.5] | 26.3 [18.7, 41.5] | +12.7 |
| confirmation half | real | oracle | PC | 40 / 10 | -4.8 [-26.2, +14.3] | 24.0 [14.0, 30.7] | -4.4 |
| confirmation half | clean | ring | ENV | 39 / 10 | -42.1 [-56.6, -27.6] | 43.4 [30.7, 56.6] | -37.3 |
| confirmation half | clean | ring | PC | 39 / 10 | -49.0 [-63.8, -41.1] | 49.0 [41.1, 63.8] | -47.5 |
| confirmation half | clean | oracle | ENV | 40 / 10 | -8.8 [-13.8, +3.5] | 14.6 [12.2, 19.3] | -0.2 |
| confirmation half | clean | oracle | PC | 40 / 10 | -21.5 [-25.1, -14.2] | 23.0 [18.6, 27.2] | -16.1 |
| confirmation half | iphone_v2 | ring | ENV | 39 / 10 | -45.4 [-63.0, -29.6] | 45.4 [33.0, 63.0] | -42.3 |
| confirmation half | iphone_v2 | ring | PC | 39 / 10 | -50.2 [-69.3, -41.7] | 50.2 [41.7, 69.3] | -50.5 |
| confirmation half | iphone_v2 | oracle | ENV | 40 / 10 | -11.7 [-18.8, -1.7] | 16.1 [8.8, 21.3] | -6.0 |
| confirmation half | iphone_v2 | oracle | PC | 40 / 10 | -24.5 [-29.9, -14.9] | 25.2 [19.0, 33.1] | -19.8 |
| confirmation half | v3b_low | ring | ENV | 38 / 10 | -55.7 [-65.9, -35.1] | 55.7 [38.5, 65.9] | -46.7 |
| confirmation half | v3b_low | ring | PC | 38 / 10 | -63.4 [-70.6, -42.8] | 63.4 [42.8, 70.6] | -54.5 |
| confirmation half | v3b_low | oracle | ENV | 40 / 10 | -14.8 [-26.9, -5.1] | 21.4 [11.4, 29.9] | -10.1 |
| confirmation half | v3b_low | oracle | PC | 40 / 10 | -28.1 [-36.8, -19.3] | 32.2 [23.9, 40.3] | -24.3 |
| confirmation half | v3b_nom | ring | ENV | 38 / 10 | -53.2 [-67.6, -35.4] | 53.2 [39.2, 67.6] | -46.3 |
| confirmation half | v3b_nom | ring | PC | 38 / 10 | -61.2 [-71.9, -43.3] | 61.2 [43.3, 71.9] | -54.2 |
| confirmation half | v3b_nom | oracle | ENV | 40 / 10 | -14.4 [-27.9, -5.8] | 20.2 [12.5, 30.6] | -9.7 |
| confirmation half | v3b_nom | oracle | PC | 40 / 10 | -26.3 [-37.8, -19.3] | 30.1 [23.2, 41.8] | -23.9 |
| confirmation half | v3b_high | ring | ENV | 40 / 10 | -54.7 [-70.9, -37.4] | 54.7 [38.6, 70.9] | -47.2 |
| confirmation half | v3b_high | ring | PC | 40 / 10 | -61.5 [-75.0, -47.0] | 61.5 [47.0, 75.0] | -55.0 |
| confirmation half | v3b_high | oracle | ENV | 40 / 10 | -13.9 [-23.0, -2.9] | 19.7 [13.7, 27.6] | -9.6 |
| confirmation half | v3b_high | oracle | PC | 40 / 10 | -26.7 [-36.2, -20.0] | 29.9 [23.3, 38.8] | -23.9 |

Oracle support offset (GT ring height minus the item's lowest mesh point): median 5.8 mm, IQR [4.2, 8.7] over 88 items (positive = the ring plane sits above the item base).

## Secondary truth: the released mesh closed at the item's lowest point (6.4 c), oracle support

| stratum | source (oracle support) | estimator | n items / meals | median signed % vs mesh-closed volume [95 % CI] | median APE % [95 % CI] | median signed % vs xlsx |
|---|---|---|---|---|---|---|
| all 20 meals | real | ENV | 88 / 20 | +27.7 [+18.1, +34.7] | 30.8 [24.1, 35.9] | +12.6 |
| all 20 meals | real | PC | 88 / 20 | +7.9 [-0.4, +16.6] | 18.9 [13.2, 22.5] | -5.0 |
| all 20 meals | clean | ENV | 88 / 20 | +3.2 [-1.7, +5.7] | 6.6 [5.6, 8.2] | -9.7 |
| all 20 meals | clean | PC | 88 / 20 | -12.9 [-16.3, -7.8] | 13.7 [8.6, 16.7] | -22.8 |
| all 20 meals | iphone_v2 | ENV | 88 / 20 | -3.3 [-7.4, +1.2] | 8.9 [5.3, 11.2] | -13.7 |
| all 20 meals | iphone_v2 | PC | 88 / 20 | -17.8 [-20.9, -11.8] | 18.2 [12.4, 21.1] | -24.3 |
| all 20 meals | v3b_low | ENV | 88 / 20 | -7.7 [-11.2, -4.9] | 10.3 [8.0, 12.2] | -21.1 |
| all 20 meals | v3b_low | PC | 88 / 20 | -21.9 [-26.2, -20.2] | 22.1 [20.4, 26.7] | -32.1 |
| all 20 meals | v3b_nom | ENV | 88 / 20 | -7.2 [-11.6, -4.9] | 9.5 [6.8, 13.3] | -20.7 |
| all 20 meals | v3b_nom | PC | 88 / 20 | -21.5 [-25.6, -19.1] | 22.0 [20.1, 25.7] | -32.5 |
| all 20 meals | v3b_high | ENV | 88 / 20 | -7.2 [-13.7, -3.3] | 12.5 [7.6, 17.1] | -19.7 |
| all 20 meals | v3b_high | PC | 88 / 20 | -21.9 [-27.3, -17.5] | 22.7 [18.0, 28.6] | -31.9 |
| plastic | real | ENV | 54 / 10 | +17.2 [+7.1, +23.2] | 23.1 [19.3, 28.9] | +0.8 |
| plastic | real | PC | 54 / 10 | -1.3 [-7.5, +5.0] | 14.0 [11.2, 21.1] | -13.6 |
| plastic | clean | ENV | 54 / 10 | +3.2 [-2.5, +6.5] | 6.9 [5.8, 8.6] | -12.0 |
| plastic | clean | PC | 54 / 10 | -14.4 [-17.4, -8.3] | 14.4 [8.3, 17.4] | -23.2 |
| plastic | iphone_v2 | ENV | 54 / 10 | -6.2 [-8.9, +1.2] | 8.0 [4.8, 11.0] | -16.8 |
| plastic | iphone_v2 | PC | 54 / 10 | -18.9 [-21.0, -15.2] | 18.9 [15.2, 21.0] | -26.0 |
| plastic | v3b_low | ENV | 54 / 10 | -10.8 [-15.9, -7.2] | 11.7 [8.6, 16.7] | -24.3 |
| plastic | v3b_low | PC | 54 / 10 | -24.9 [-28.6, -21.6] | 24.9 [21.6, 28.6] | -34.9 |
| plastic | v3b_nom | ENV | 54 / 10 | -9.9 [-14.3, -6.3] | 11.8 [8.3, 16.1] | -24.0 |
| plastic | v3b_nom | PC | 54 / 10 | -24.2 [-28.4, -21.6] | 24.2 [21.6, 28.4] | -35.3 |
| plastic | v3b_high | ENV | 54 / 10 | -8.3 [-16.8, -1.6] | 15.5 [6.8, 18.2] | -23.0 |
| plastic | v3b_high | PC | 54 / 10 | -22.2 [-30.0, -16.8] | 22.2 [16.8, 30.0] | -36.0 |
| real food | real | ENV | 34 / 10 | +44.1 [+34.0, +48.6] | 44.1 [34.0, 48.6] | +25.8 |
| real food | real | PC | 34 / 10 | +24.2 [+15.0, +29.7] | 24.2 [19.7, 29.7] | +8.0 |
| real food | clean | ENV | 34 / 10 | +2.7 [-3.0, +6.5] | 5.7 [4.2, 8.4] | -7.9 |
| real food | clean | PC | 34 / 10 | -9.1 [-16.9, -5.7] | 10.6 [7.4, 17.7] | -20.2 |
| real food | iphone_v2 | ENV | 34 / 10 | -1.0 [-5.0, +7.3] | 10.7 [4.7, 14.3] | -8.6 |
| real food | iphone_v2 | PC | 34 / 10 | -11.8 [-22.0, -5.3] | 13.5 [8.3, 22.9] | -20.0 |
| real food | v3b_low | ENV | 34 / 10 | -4.9 [-7.3, +3.1] | 7.7 [6.3, 10.4] | -15.1 |
| real food | v3b_low | PC | 34 / 10 | -19.4 [-21.8, -13.5] | 20.4 [15.4, 24.1] | -26.9 |
| real food | v3b_nom | ENV | 34 / 10 | -5.4 [-7.9, +0.5] | 7.2 [5.8, 11.2] | -16.7 |
| real food | v3b_nom | PC | 34 / 10 | -18.9 [-21.4, -15.6] | 20.9 [17.0, 24.5] | -28.2 |
| real food | v3b_high | ENV | 34 / 10 | -6.4 [-13.8, -2.9] | 10.8 [6.9, 18.2] | -17.4 |
| real food | v3b_high | PC | 34 / 10 | -21.9 [-29.0, -16.3] | 23.4 [17.5, 30.4] | -29.9 |
| confirmation half | real | ENV | 40 / 10 | +22.5 [+6.6, +34.0] | 28.7 [20.1, 35.6] | +12.6 |
| confirmation half | real | PC | 40 / 10 | +5.7 [-6.0, +15.0] | 21.3 [17.2, 24.9] | -4.8 |
| confirmation half | clean | ENV | 40 / 10 | +4.0 [-2.0, +9.2] | 5.9 [4.4, 10.2] | -8.8 |
| confirmation half | clean | PC | 40 / 10 | -11.1 [-16.7, -6.2] | 12.7 [6.6, 17.4] | -21.5 |
| confirmation half | iphone_v2 | ENV | 40 / 10 | -0.7 [-7.5, +3.9] | 6.6 [3.7, 12.1] | -11.7 |
| confirmation half | iphone_v2 | PC | 40 / 10 | -17.7 [-21.8, -8.6] | 18.4 [10.7, 22.4] | -24.5 |
| confirmation half | v3b_low | ENV | 40 / 10 | -6.0 [-10.9, -1.6] | 10.5 [7.4, 12.8] | -14.8 |
| confirmation half | v3b_low | PC | 40 / 10 | -20.7 [-26.1, -14.3] | 22.3 [17.0, 27.3] | -28.1 |
| confirmation half | v3b_nom | ENV | 40 / 10 | -5.6 [-9.8, -0.5] | 9.2 [6.8, 14.0] | -14.4 |
| confirmation half | v3b_nom | PC | 40 / 10 | -20.8 [-25.2, -15.6] | 22.2 [17.5, 26.8] | -26.3 |
| confirmation half | v3b_high | ENV | 40 / 10 | -4.0 [-13.7, +2.1] | 14.3 [6.0, 17.1] | -13.9 |
| confirmation half | v3b_high | PC | 40 / 10 | -19.3 [-27.4, -15.6] | 20.7 [16.6, 29.1] | -26.7 |
| without the 2 ambiguous items | real | ENV | 84 / 19 | +26.0 [+17.2, +34.7] | 30.1 [23.2, 34.7] | +11.7 |
| without the 2 ambiguous items | real | PC | 84 / 19 | +7.3 [-1.3, +14.2] | 17.7 [13.1, 22.3] | -5.8 |
| without the 2 ambiguous items | clean | ENV | 84 / 19 | +3.2 [-1.3, +5.7] | 6.6 [5.7, 8.2] | -10.8 |
| without the 2 ambiguous items | clean | PC | 84 / 19 | -12.9 [-16.5, -7.9] | 12.9 [7.9, 16.5] | -22.9 |
| without the 2 ambiguous items | iphone_v2 | ENV | 84 / 19 | -3.3 [-7.1, +1.1] | 8.0 [5.0, 10.7] | -14.1 |
| without the 2 ambiguous items | iphone_v2 | PC | 84 / 19 | -17.8 [-20.7, -11.8] | 17.8 [11.8, 20.7] | -25.0 |
| without the 2 ambiguous items | v3b_low | ENV | 84 / 19 | -8.1 [-11.6, -4.9] | 10.2 [7.7, 12.2] | -21.8 |
| without the 2 ambiguous items | v3b_low | PC | 84 / 19 | -22.0 [-26.2, -20.2] | 22.0 [20.2, 26.2] | -34.1 |
| without the 2 ambiguous items | v3b_nom | ENV | 84 / 19 | -7.7 [-11.6, -5.2] | 9.2 [6.8, 13.1] | -21.9 |
| without the 2 ambiguous items | v3b_nom | PC | 84 / 19 | -21.7 [-25.7, -19.6] | 21.7 [19.6, 25.7] | -34.1 |
| without the 2 ambiguous items | v3b_high | ENV | 84 / 19 | -7.6 [-14.1, -3.5] | 11.7 [7.5, 16.7] | -21.9 |
| without the 2 ambiguous items | v3b_high | PC | 84 / 19 | -22.3 [-27.4, -17.8] | 22.3 [17.8, 27.4] | -32.9 |

xlsx volume / mesh-closed volume: median 1.15, IQR [1.00, 1.26] over 44 items (the xlsx is NOT reproducible from the released meshes).
Hidden / undercut share measured on the GT: (clean envelope with oracle support) / (mesh-closed volume) - 1: median +3.2 %, IQR [-3.5, +8.2] % over 44 items (the simulation's `hidden` term is +5 to +10 % of the true volume).
