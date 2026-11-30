## MF3D, TUNE: 132 of 139 objects have VLM outputs (the rest: generic name -> no VLM arm)

| arm | n | top-1 % | top-5 % (candidate recall for V2+) | kcal/100 g APE med / mean | density APE med / mean | VLM fallbacks |
|---|---|---|---|---|---|---|
| V0-L0_vlm | 132 | 22.7 | 28.8 | 19.4 / 51.4 | 20.1 / 28.6 |  |
| V0-L0_oracle | 132 | 26.5 | 50.0 | 2.7 / 13.0 | 16.8 / 23.1 |  |
| V0-L1_vlm | 132 | 23.5 | 29.5 | 19.4 / 59.1 | 20.1 / 28.6 |  |
| V0-L1_oracle | 132 | 26.5 | 50.0 | 2.7 / 12.7 | 16.8 / 22.6 |  |
| V0-L1plain_vlm | 132 | 23.5 | 29.5 | 19.4 / 59.1 | 24.9 / 30.5 |  |
| V0-L1plain_oracle | 132 | 26.5 | 50.0 | 2.7 / 12.7 | 21.2 / 25.8 |  |
| V1_vlm | 132 | n/a | n/a | 18.6 / 53.7 | 42.4 / 40.6 | 0 |
| V1_oracle | 132 | n/a | n/a | 18.6 / 33.5 | 42.1 / 40.7 | 0 |
| V2_vlm | 132 | 18.2 | 29.5 | 17.5 / 57.1 | 22.6 / 29.8 | 0 |
| V2_oracle | 132 | 25.8 | 50.0 | 5.3 / 31.7 | 22.6 / 27.0 | 0 |
| V2p_vlm | 132 | 19.7 | 29.5 | 20.9 / 61.5 | 22.0 / 29.5 | 40 |
| V2p_oracle | 132 | 25.0 | 50.0 | 5.3 / 32.7 | 21.2 / 25.8 | 34 |
| V3 | 132 | 22.0 | 36.4 | 12.9 / 42.1 | 25.5 / 31.5 | 1 |
| V4 | 132 | 4.5 | 29.5 | 27.5 / 66.6 | 29.4 / 35.4 | 0 |
| V5 | 132 | 6.1 | 31.8 | 26.7 / 65.6 | 29.7 / 35.3 | 1 |

Paired difference vs V0-L1 (same name condition; cluster bootstrap by category; top-1 in points, APE as difference of medians)

| arm | top-1 | kcal/100 g APE | density APE |
|---|---|---|---|
| V1_vlm | n/a | -0.8 [-12.1, +12.8] | +22.4 [+10.3, +31.8] (vs plain V x d lookup: +17.6 [+6.6, +26.9]) |
| V1_oracle | n/a | +15.9 [+8.8, +22.5] | +25.2 [+12.7, +35.0] (vs plain V x d lookup: +20.9 [+8.5, +31.3]) |
| V2_vlm | -5.3 [-12.1, +1.4] | -1.9 [-12.3, +9.9] | +2.5 [-4.7, +9.9] (vs plain V x d lookup: -2.3 [-5.9, +1.5]) |
| V2_oracle | -0.8 [-11.2, +9.9] | +2.6 [-1.8, +9.0] | +5.7 [+1.7, +12.3] (vs plain V x d lookup: +1.4 [-0.3, +5.4]) |
| V2p_vlm | -3.8 [-9.9, +2.2] | +1.6 [-6.8, +13.6] | +2.0 [-3.4, +8.6] (vs plain V x d lookup: -2.8 [-7.7, +1.2]) |
| V2p_oracle | -1.5 [-10.9, +7.8] | +2.6 [-0.3, +10.1] | +4.3 [+0.3, +9.6] (vs plain V x d lookup: +0.0 [-4.0, +3.1]) |
| V3 | -1.5 [-10.1, +6.6] | -6.5 [-16.1, +3.2] | +5.4 [-3.4, +13.6] (vs plain V x d lookup: +0.6 [-4.1, +6.6]) |
| V4 | -18.9 [-29.7, -9.5] | +8.2 [-2.2, +21.8] | +9.4 [-1.6, +17.0] (vs plain V x d lookup: +4.5 [-5.0, +11.1]) |
| V5 | -17.4 [-28.7, -7.5] | +7.4 [-4.5, +19.2] | +9.6 [-1.4, +17.2] (vs plain V x d lookup: +4.8 [-3.8, +11.7]) |

Calibration of adjustments (V2 vlm names; adjustment = final differs from the picked candidate by > 3 %)

- kcal: 3 adjusted values; 1 (33 %, 95 % Wilson CI 6-79 %) landed further from truth than the candidate they adjusted

V5: kcal/100 g APE (median / mean, objects with a V2 result) by number of questions asked

| questions allowed | n | kcal APE med / mean | share asked >= that many |
|---|---|---|---|
| 0 | 47 | 20.8 / 85.7 | 100 % |
| 1 | 47 | 16.3 / 100.8 | 25 % |
| 2 | 47 | 16.3 / 83.6 | 23 % |

V4 called 85 of 132 MF3D items composite (components logged in the output files).

## Nutrition5k composites, text only, TUNE: 150 of 150 dishes

| method | n | dish kcal/g APE median / mean |
|---|---|---|
| C0 equal weights, lookup L0 | 150 | 19.4 / 29.7 |
| C* true masses, lookup L0 | 150 | 11.2 / 19.8 |
| C0 equal weights, lookup L1 | 150 | 19.4 / 29.7 |
| C* true masses, lookup L1 | 150 | 11.2 / 19.8 |
| V4 names | 150 | 25.3 / 37.6 |
| V4 names (VLM used) | 150 | 25.3 / 37.6 |
| V5 names | 150 | 24.0 / 35.6 |
| V4 noisy | 150 | 14.5 / 27.5 |
| V4 noisy (VLM used) | 150 | 14.5 / 27.5 |
| V5 noisy | 150 | 18.4 / 27.2 |
| V4 full | 150 | 12.0 / 23.7 |
| V4 full (VLM used) | 150 | 12.0 / 23.7 |
| V5 full | 150 | 14.0 / 23.2 |

Paired median difference vs C0 lookup L1 (bootstrap over dishes)

| method | diff [95 % CI] |
|---|---|
| C* true masses, lookup L0 | -8.2 [-11.6, -5.6] |
| C* true masses, lookup L1 | -8.2 [-11.6, -5.6] |
| V4 names | +6.0 [+0.6, +12.7] |
| V5 names | +4.7 [-1.0, +10.4] |
| V4 noisy | -4.8 [-8.2, -0.6] |
| V5 noisy | -1.0 [-5.0, +3.1] |
| V4 full | -7.4 [-10.9, -4.1] |
| V5 full | -5.4 [-9.1, -1.2] |

Homogeneous / composite call vs ingredient count (condition: names only; truth: composite for >= 2 ingredients)

| ingredients | n | called composite % |
|---|---|---|
| 3-4 | 150 | 100 |

V5: dish kcal/g APE by number of component questions asked (all three conditions pooled; objects the VLM called composite)

| questions allowed | n | APE med / mean |
|---|---|---|
| 0 | 450 | 15.6 / 29.6 |
| 1 | 450 | 17.6 / 28.3 |
| 2 | 450 | 18.4 / 28.6 |
