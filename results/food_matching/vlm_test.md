## MF3D, TEST: 147 of 151 objects have VLM outputs (the rest: generic name -> no VLM arm)

| arm | n | top-1 % | top-5 % (candidate recall for V2+) | kcal/100 g APE med / mean | density APE med / mean | VLM fallbacks |
|---|---|---|---|---|---|---|
| V0-L0_vlm | 147 | 29.9 | 42.2 | 12.1 / 28.3 | 14.7 / 23.8 |  |
| V0-L0_oracle | 147 | 40.8 | 59.9 | 2.4 / 13.1 | 12.9 / 20.3 |  |
| V0-L1_vlm | 147 | 29.9 | 43.5 | 12.4 / 23.9 | 15.3 / 23.7 |  |
| V0-L1_oracle | 147 | 40.8 | 60.5 | 2.4 / 13.4 | 12.9 / 20.3 |  |
| V0-L1plain_vlm | 147 | 29.9 | 43.5 | 12.4 / 23.9 | 24.4 / 28.5 |  |
| V0-L1plain_oracle | 147 | 40.8 | 60.5 | 2.4 / 13.4 | 23.2 / 26.0 |  |
| V1_vlm | 147 | n/a | n/a | 29.0 / 48.1 | 39.7 / 40.9 | 2 |
| V1_oracle | 147 | n/a | n/a | 29.9 / 45.6 | 39.9 / 40.3 | 0 |
| V2_vlm | 147 | 28.6 | 43.5 | 9.3 / 23.6 | 26.1 / 29.4 | 1 |
| V2_oracle | 147 | 34.7 | 60.5 | 4.4 / 16.2 | 26.1 / 28.7 | 0 |
| V2p_vlm | 147 | 29.3 | 43.5 | 9.5 / 25.0 | 23.4 / 27.5 | 45 |
| V2p_oracle | 147 | 37.4 | 60.5 | 4.4 / 16.2 | 17.1 / 25.0 | 48 |
| V3 | 147 | 30.6 | 43.5 | 9.5 / 22.0 | 24.4 / 27.4 | 3 |
| V4 | 147 | 17.7 | 43.5 | 20.3 / 39.4 | 28.4 / 30.6 | 1 |
| V5 | 147 | 17.7 | 42.9 | 20.3 / 39.4 | 28.2 / 30.4 | 2 |

Paired difference vs V0-L1 (same name condition; cluster bootstrap by category; top-1 in points, APE as difference of medians)

| arm | top-1 | kcal/100 g APE | density APE |
|---|---|---|---|
| V1_vlm | n/a | +16.5 [+5.7, +28.3] | +24.5 [+17.0, +31.7] (vs plain V x d lookup: +15.3 [+6.3, +25.0]) |
| V1_oracle | n/a | +27.5 [+16.7, +37.6] | +27.0 [+18.4, +34.3] (vs plain V x d lookup: +16.7 [+7.6, +29.1]) |
| V2_vlm | -1.4 [-7.5, +5.0] | -3.2 [-8.5, +4.3] | +10.8 [+4.0, +17.4] (vs plain V x d lookup: +1.7 [-0.8, +5.4]) |
| V2_oracle | -6.1 [-14.7, +1.4] | +2.0 [-1.9, +5.1] | +13.1 [+3.7, +19.0] (vs plain V x d lookup: +2.9 [-1.0, +9.6]) |
| V2p_vlm | -0.7 [-6.7, +5.5] | -3.0 [-8.1, +5.1] | +8.2 [+0.7, +13.5] (vs plain V x d lookup: -1.0 [-8.1, +1.2]) |
| V2p_oracle | -3.4 [-10.6, +2.8] | +2.0 [-2.0, +4.5] | +4.2 [+0.0, +13.1] (vs plain V x d lookup: -6.1 [-10.3, +1.3]) |
| V3 | +0.7 [-6.9, +8.7] | -3.0 [-10.1, +4.4] | +9.2 [+1.5, +15.4] (vs plain V x d lookup: +0.0 [-5.8, +5.1]) |
| V4 | -12.2 [-19.2, -6.1] | +7.9 [+0.8, +16.0] | +13.2 [+7.2, +18.4] (vs plain V x d lookup: +4.0 [-1.2, +10.1]) |
| V5 | -12.2 [-19.2, -6.1] | +7.9 [+0.7, +15.9] | +12.9 [+7.1, +18.3] (vs plain V x d lookup: +3.8 [-1.5, +9.8]) |

Calibration of adjustments (V2 vlm names; adjustment = final differs from the picked candidate by > 3 %)

- kcal: 1 adjusted values; 0 (0 %, 95 % Wilson CI 0-79 %) landed further from truth than the candidate they adjusted

V5: kcal/100 g APE (median / mean, objects with a V2 result) by number of questions asked

| questions allowed | n | kcal APE med / mean | share asked >= that many |
|---|---|---|---|
| 0 | 48 | 0.0 / 15.2 | 100 % |
| 1 | 48 | 0.0 / 12.8 | 18 % |
| 2 | 48 | 0.0 / 15.0 | 18 % |

V4 called 98 of 146 MF3D items composite (components logged in the output files).

## Nutrition5k composites, text only, TEST: 400 of 400 dishes

| method | n | dish kcal/g APE median / mean |
|---|---|---|
| C0 equal weights, lookup L0 | 381 | 17.6 / 61.5 |
| C* true masses, lookup L0 | 381 | 7.6 / 33.8 |
| C0 equal weights, lookup L1 | 381 | 17.6 / 61.5 |
| C* true masses, lookup L1 | 381 | 7.6 / 33.8 |
| V4 names | 381 | 22.6 / 75.1 |
| V4 names (VLM used) | 378 | 22.5 / 72.1 |
| V5 names | 381 | 21.7 / 69.8 |
| V4 noisy | 381 | 16.9 / 53.5 |
| V4 noisy (VLM used) | 379 | 16.9 / 51.4 |
| V5 noisy | 381 | 16.6 / 47.3 |
| V4 full | 381 | 13.5 / 49.0 |
| V4 full (VLM used) | 378 | 13.3 / 45.8 |
| V5 full | 381 | 12.6 / 43.8 |

Paired median difference vs C0 lookup L1 (bootstrap over dishes)

| method | diff [95 % CI] |
|---|---|
| C* true masses, lookup L0 | -10.0 [-12.3, -7.9] |
| C* true masses, lookup L1 | -10.0 [-12.3, -7.9] |
| V4 names | +5.1 [+1.6, +9.4] |
| V5 names | +4.2 [+0.2, +9.2] |
| V4 noisy | -0.6 [-3.1, +2.0] |
| V5 noisy | -1.0 [-4.4, +2.1] |
| V4 full | -4.1 [-6.9, -1.4] |
| V5 full | -4.9 [-7.7, -2.4] |

Homogeneous / composite call vs ingredient count (condition: names only; truth: composite for >= 2 ingredients)

| ingredients | n | called composite % |
|---|---|---|
| 2 | 20 | 100 |
| 3-4 | 349 | 99 |
| 5+ | 31 | 97 |

V5: dish kcal/g APE by number of component questions asked (all three conditions pooled; objects the VLM called composite)

| questions allowed | n | APE med / mean |
|---|---|---|
| 0 | 1187 | 16.9 / 55.4 |
| 1 | 1187 | 16.6 / 51.1 |
| 2 | 1187 | 16.5 / 50.0 |
