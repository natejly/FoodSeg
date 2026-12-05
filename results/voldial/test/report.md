# TEST scoring of the frozen arms of A7 (28 TEST scenes in 11 categories)

Split TEST; frozen file sha256 216ba49195b112ac77617d6157141b54c3b57e0cf5dae0f27115047675976442; bootstrap B = 10000, seed 20261206, categories as clusters; score = the larger of the two sensors' median APE; every interval is a 95 % percentile interval.
Population counts of `prepare` (rows of the split / all rows / unscored or dropped): {'rows_split': 707, 'rows_all': 707, 'rows_unscored_or_dropped': 35, 'category_check': {'rows': 672, 'scenes': 28, 'categories': 11, 'rows_named_food': 6}}.

## gt masks, rung B, capture T0, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 10.2 [6.7, 20.3] | 10.2 [5.2, 20.3] | 7.5 [6.7, 15.0] | +10.2 / +6.1 | 30.5 / 25.0 | 15.9 / 14.4 | no | 1 |
| C2 | plane/stock | 10.0 [8.1, 17.3] | 10.0 [8.1, 17.2] | 9.8 [6.9, 17.3] | +8.2 / +3.5 | 28.2 / 23.7 | 15.2 / 14.5 | no | 1 |
| C3 | BL/w0.5 | 12.0 [6.8, 23.5] | 12.0 [4.4, 23.5] | 9.6 [6.3, 14.0] | +12.0 / +5.6 | 32.9 / 24.6 | 16.9 / 14.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 11.1 [6.5, 20.6] | 11.1 [5.0, 20.6] | 7.5 [6.5, 15.2] | +11.1 / +6.0 | 31.7 / 25.8 | 16.3 / 14.7 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 10.9 [6.1, 20.7] | 10.9 [4.8, 20.3] | 9.4 [6.1, 19.7] | +10.9 / +7.1 | 30.7 / 25.8 | 16.0 / 15.5 | no | 0 |
| R0 | stock/stock | 17.1 [8.9, 30.1] | 17.1 [8.9, 30.1] | 10.0 [6.9, 18.5] | +17.1 / +8.3 | 36.1 / 29.5 | 22.0 / 16.5 | no | 0 |
| R1 | carve/stock | 17.1 [8.9, 30.1] | 17.1 [8.9, 30.1] | 10.0 [6.9, 18.5] | +17.1 / +8.3 | 36.1 / 29.5 | 22.0 / 16.5 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.8 [-10.3, +0.1] | -6.8 [-11.2, -2.8] / -2.5 [-7.6, +5.7] |
| C1-C2 | +0.2 [-3.4, +3.7] | +0.2 [-3.5, +3.8] / -2.3 [-4.1, +1.5] |
| C2-R0 | -7.1 [-13.5, +1.6] | -7.1 [-13.5, -0.3] / -0.2 [-7.4, +7.9] |
| C3-C1 | +1.8 [-2.1, +3.3] | +1.8 [-1.9, +3.7] / +2.1 [-3.2, +3.2] |
| C4-C1 | +0.9 [-0.5, +1.9] | +0.9 [-0.3, +1.7] / +0.0 [-0.5, +1.9] |
| C5-C1 | +0.7 [-1.0, +3.1] | +0.7 [-0.7, +3.1] / +1.9 [-1.4, +5.9] |

## gt masks, rung B, capture T2, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 9.7 [6.6, 17.7] | 5.9 [4.5, 8.5] | 9.7 [6.6, 17.7] | -2.0 / -7.1 | 30.6 / 30.8 | 12.5 / 15.5 | no | 0 |
| RO_plane | plane/stock | 10.1 [6.9, 13.4] | 10.1 [6.9, 13.1] | 7.9 [4.9, 11.8] | -0.1 / -2.5 | 29.0 / 19.2 | 15.1 / 12.3 | no | 1 |
| RO_BL075 | BL/w0.75 | 9.8 [6.7, 13.7] | 9.2 [5.9, 12.8] | 9.8 [6.0, 12.4] | +0.0 / -5.0 | 30.5 / 18.9 | 14.3 / 12.8 | no | 0 |

## gt masks, rung B, capture T6, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 18.5 [10.1, 37.2] | 6.1 [3.1, 10.3] | 18.5 [10.0, 37.2] | +2.0 / +1.1 | 31.5 / 44.2 | 12.1 / 24.3 | no | 0 |
| RO_plane | plane/stock | 12.9 [9.5, 18.0] | 12.9 [6.1, 18.0] | 12.8 [8.4, 16.5] | -10.0 / -5.0 | 24.4 / 49.5 | 16.3 / 18.8 | no | 2 |
| RO_BL075 | BL/w0.75 | 12.3 [8.6, 17.3] | 12.3 [6.4, 15.5] | 10.9 [7.5, 17.3] | -7.6 / -5.7 | 18.6 / 50.9 | 14.3 / 18.3 | no | 1 |

## gt masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 7.5 [6.7, 17.9] | 7.5 [4.8, 16.0] | 7.0 [6.7, 15.0] | +4.7 / +3.7 | 23.3 / 20.1 | 11.3 / 10.9 | no | 1 |
| C2 | plane/stock | 9.3 [7.8, 15.3] | 9.3 [7.5, 13.7] | 9.0 [6.2, 15.3] | +0.9 / +0.5 | 20.7 / 21.5 | 10.8 / 10.9 | yes | 1 |
| C3 | BL/w0.5 | 9.6 [6.2, 18.9] | 8.6 [3.6, 18.9] | 9.6 [5.7, 14.0] | +8.6 / +4.2 | 26.2 / 23.6 | 12.3 / 11.3 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 7.3 [6.5, 18.0] | 7.3 [4.6, 16.3] | 6.9 [6.5, 14.9] | +4.8 / +3.6 | 24.3 / 20.7 | 11.4 / 11.0 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 8.3 [6.0, 17.8] | 7.1 [4.0, 17.4] | 8.3 [6.0, 15.3] | +4.3 / +3.6 | 24.3 / 22.7 | 11.1 / 11.5 | no | 0 |
| R0 | stock/stock | 16.6 [7.4, 25.8] | 16.6 [5.8, 25.8] | 10.0 [6.9, 17.7] | +16.6 / +8.3 | 34.2 / 27.4 | 17.6 / 13.3 | no | 0 |
| R1 | carve/stock | 16.6 [7.4, 25.8] | 16.6 [5.8, 25.8] | 10.0 [6.9, 17.7] | +16.6 / +8.3 | 34.2 / 27.4 | 17.6 / 13.3 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -9.1 [-10.3, +1.0] | -9.1 [-11.4, -0.1] / -3.0 [-8.6, +4.9] |
| C1-C2 | -1.8 [-3.4, +3.2] | -1.8 [-3.4, +3.2] / -2.0 [-3.7, +1.2] |
| C2-R0 | -7.3 [-13.1, +3.2] | -7.3 [-13.5, +2.8] / -0.9 [-8.3, +5.9] |
| C3-C1 | +2.0 [-1.6, +3.3] | +1.1 [-2.3, +3.3] / +2.6 [-2.3, +3.6] |
| C4-C1 | -0.3 [-0.4, +0.3] | -0.3 [-0.3, +0.3] / -0.1 [-0.5, +0.3] |
| C5-C1 | +0.8 [-0.9, +2.8] | -0.5 [-0.8, +2.7] / +1.3 [-1.2, +3.6] |

## gt masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 8.2 [6.0, 11.3] | 6.1 [4.3, 9.1] | 8.2 [5.4, 11.3] | -2.7 / -6.0 | 22.1 / 26.6 | 11.2 / 10.6 | no | 0 |
| RO_plane | plane/stock | 8.8 [6.9, 12.3] | 8.8 [6.5, 11.8] | 6.9 [4.9, 12.3] | -4.0 / -3.4 | 22.7 / 18.1 | 11.8 / 9.5 | no | 1 |
| RO_BL075 | BL/w0.75 | 9.8 [6.7, 12.1] | 7.9 [5.9, 10.8] | 9.8 [5.3, 11.8] | -3.7 / -5.2 | 22.1 / 17.5 | 11.6 / 10.2 | no | 1 |

## gt masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 17.3 [9.3, 26.0] | 6.1 [4.0, 9.2] | 17.3 [9.3, 26.0] | +2.0 / +1.8 | 24.3 / 44.0 | 11.2 / 23.1 | no | 0 |
| RO_plane | plane/stock | 13.9 [9.7, 19.0] | 13.8 [6.1, 18.5] | 13.9 [9.3, 17.1] | -12.3 / -7.4 | 22.6 / 39.5 | 15.2 / 17.9 | no | 2 |
| RO_BL075 | BL/w0.75 | 12.8 [9.0, 19.8] | 12.3 [6.4, 15.5] | 12.8 [6.6, 19.8] | -10.3 / -5.7 | 17.6 / 38.9 | 13.0 / 17.3 | no | 1 |

## gt masks, rung NP, capture T0, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 10.2 [5.4, 19.4] | 10.2 [5.4, 19.4] | 10.2 [5.4, 19.4] | +4.8 / +4.8 | 24.8 / 24.8 | 14.3 / 14.3 | no | 0 |
| C2 | plane/stock | 11.2 [7.7, 18.2] | 11.2 [7.7, 18.2] | 11.2 [7.7, 18.2] | +2.4 / +2.4 | 25.3 / 25.3 | 14.9 / 14.9 | no | 0 |
| C3 | BL/w0.5 | 8.5 [3.1, 20.1] | 8.5 [3.1, 20.1] | 8.5 [3.1, 20.1] | +7.2 / +7.2 | 25.3 / 25.3 | 13.9 / 13.9 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 9.8 [5.0, 21.6] | 9.8 [5.0, 21.6] | 9.8 [5.0, 21.6] | +5.8 / +5.8 | 28.3 / 28.3 | 15.0 / 15.0 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 9.3 [4.1, 22.8] | 9.3 [4.1, 22.8] | 9.3 [4.1, 22.8] | +7.2 / +7.2 | 31.1 / 31.1 | 15.5 / 15.5 | no | 0 |
| R0 | stock/stock | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | +12.2 / +12.2 | 25.1 / 25.1 | 16.0 / 16.0 | no | 0 |
| R1 | carve/stock | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | +12.2 / +12.2 | 25.1 / 25.1 | 16.0 / 16.0 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -2.0 [-7.0, +4.5] | -2.0 [-7.0, +4.5] / -2.0 [-7.0, +4.5] |
| C1-C2 | -1.0 [-3.2, +1.6] | -1.0 [-3.2, +1.6] / -1.0 [-3.2, +1.6] |
| C2-R0 | -1.0 [-7.6, +6.8] | -1.0 [-7.6, +6.8] / -1.0 [-7.6, +6.8] |
| C3-C1 | -1.7 [-2.9, +3.2] | -1.7 [-2.9, +3.2] / -1.7 [-2.9, +3.2] |
| C4-C1 | -0.4 [-0.8, +1.9] | -0.4 [-0.8, +1.9] / -0.4 [-0.8, +1.9] |
| C5-C1 | -0.9 [-1.9, +4.2] | -0.9 [-1.9, +4.2] / -0.9 [-1.9, +4.2] |

## gt masks, rung P, capture T0, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 9.4 [6.2, 17.1] | 9.0 [6.2, 17.1] | 9.4 [5.0, 12.8] | +8.4 / +1.9 | 28.6 / 17.4 | 15.1 / 12.3 | no | 0 |
| C2 | plane/stock | 10.5 [8.9, 15.0] | 10.2 [8.7, 14.0] | 10.5 [6.5, 14.9] | +5.3 / -1.3 | 25.8 / 18.5 | 14.8 / 12.7 | no | 1 |
| C3 | BL/w0.5 | 10.6 [6.8, 20.2] | 10.6 [4.3, 20.2] | 8.9 [6.7, 9.9] | +10.6 / +1.9 | 31.5 / 18.9 | 16.0 / 12.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 9.3 [6.0, 18.1] | 9.2 [6.0, 18.1] | 9.3 [5.3, 14.3] | +8.7 / +2.2 | 30.0 / 17.7 | 15.5 / 12.5 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 9.6 [7.2, 18.1] | 8.9 [5.6, 18.1] | 9.6 [5.3, 15.1] | +8.6 / +3.0 | 29.4 / 19.6 | 15.3 / 13.0 | no | 0 |
| R0 | stock/stock | 16.1 [7.5, 27.0] | 16.1 [7.2, 27.0] | 9.0 [4.2, 14.6] | +16.1 / +2.2 | 37.1 / 24.6 | 20.7 / 14.5 | no | 0 |
| R1 | carve/stock | 16.1 [7.5, 27.0] | 16.1 [7.2, 27.0] | 9.0 [4.2, 14.6] | +16.1 / +2.2 | 37.1 / 24.6 | 20.7 / 14.5 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.8 [-12.8, +2.7] | -7.2 [-12.8, +0.5] / +0.4 [-5.7, +5.7] |
| C1-C2 | -1.2 [-3.1, +3.2] | -1.2 [-3.2, +3.2] / -1.2 [-3.1, +1.5] |
| C2-R0 | -5.6 [-13.9, +5.2] | -5.9 [-14.0, +2.9] / +1.5 [-6.1, +8.8] |
| C3-C1 | +1.3 [-2.6, +4.1] | +1.7 [-3.0, +4.1] / -0.4 [-3.5, +2.8] |
| C4-C1 | -0.1 [-0.4, +2.0] | +0.2 [-0.3, +2.0] / -0.1 [-0.6, +1.4] |
| C5-C1 | +0.2 [-1.2, +3.3] | -0.1 [-1.2, +3.3] / +0.2 [-1.6, +4.1] |

## gt masks, rung NP, capture T2, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 6.1 [5.1, 7.2] | 6.1 [5.1, 7.2] | 6.1 [5.1, 7.2] | -5.6 / -5.6 | 9.9 / 9.9 | 7.2 / 7.2 | no | 0 |
| RO_plane | plane/stock | 10.1 [5.9, 13.9] | 10.1 [5.9, 13.9] | 10.1 [5.9, 13.9] | -1.6 / -1.6 | 18.9 / 18.9 | 12.5 / 12.5 | yes | 4 |
| RO_BL075 | BL/w0.75 | 7.9 [5.3, 10.8] | 7.9 [5.3, 10.8] | 7.9 [5.3, 10.8] | -2.8 / -2.8 | 12.3 / 12.3 | 10.1 / 10.1 | no | 0 |

## gt masks, rung P, capture T2, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 13.9 [9.8, 23.3] | 5.4 [3.4, 9.6] | 13.9 [9.8, 23.3] | -2.6 / -11.5 | 14.7 / 30.1 | 8.7 / 17.7 | no | 0 |
| RO_plane | plane/stock | 8.7 [6.5, 15.3] | 8.7 [5.4, 12.8] | 8.4 [5.2, 15.3] | -1.0 / -4.6 | 23.7 / 17.0 | 12.2 / 12.1 | no | 1 |
| RO_BL075 | BL/w0.75 | 9.7 [8.1, 12.9] | 7.5 [4.2, 11.0] | 9.7 [8.1, 12.8] | -1.0 / -8.4 | 19.4 / 17.0 | 11.0 / 12.7 | no | 0 |

## gt masks, rung NP, capture T6, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 6.2 [4.4, 9.9] | 6.2 [4.4, 9.9] | 6.2 [4.4, 9.9] | -6.2 / -6.2 | 11.5 / 11.5 | 7.7 / 7.7 | no | 0 |
| RO_plane | plane/stock | 12.4 [7.8, 16.8] | 12.4 [7.8, 16.8] | 12.4 [7.8, 16.8] | -10.2 / -10.2 | 19.4 / 19.4 | 14.4 / 14.4 | no | 6 |
| RO_BL075 | BL/w0.75 | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | -8.6 / -8.6 | 16.3 / 16.3 | 11.8 / 11.8 | no | 2 |

## gt masks, rung P, capture T6, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 15.6 [13.3, 25.5] | 5.8 [3.8, 7.7] | 15.6 [13.3, 25.5] | -3.6 / -13.2 | 13.7 / 37.9 | 7.8 / 20.2 | no | 0 |
| RO_plane | plane/stock | 13.7 [7.0, 17.5] | 13.7 [6.2, 17.5] | 9.8 [5.7, 16.5] | -11.5 / -5.0 | 24.2 / 19.0 | 14.5 / 13.2 | no | 3 |
| RO_BL075 | BL/w0.75 | 12.1 [10.0, 15.5] | 11.2 [5.9, 14.4] | 12.1 [9.4, 15.5] | -10.1 / -9.8 | 20.0 / 23.5 | 12.2 / 14.5 | no | 1 |

## gt masks, rung NP, capture T0, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.5 [4.9, 13.0] | 8.5 [4.9, 13.0] | 8.5 [4.9, 13.0] | +0.1 / +0.1 | 20.3 / 20.3 | 10.2 / 10.2 | yes | 0 |
| C2 | plane/stock | 9.3 [7.1, 12.7] | 9.3 [7.1, 12.7] | 9.3 [7.1, 12.7] | -2.5 / -2.5 | 21.1 / 21.1 | 11.0 / 11.0 | no | 0 |
| C3 | BL/w0.5 | 7.2 [2.5, 13.6] | 7.2 [2.5, 13.6] | 7.2 [2.5, 13.6] | +3.4 / +3.4 | 21.1 / 21.1 | 9.6 / 9.6 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.7 [4.2, 14.1] | 8.7 [4.2, 14.1] | 8.7 [4.2, 14.1] | +0.6 / +0.6 | 21.8 / 21.8 | 10.4 / 10.4 | yes | 0 |
| C5 | BS/only/d2m1/w0.75 | 8.3 [3.6, 17.2] | 8.3 [3.6, 17.2] | 8.3 [3.6, 17.2] | +1.5 / +1.5 | 23.4 / 23.4 | 10.7 / 10.7 | yes | 0 |
| R0 | stock/stock | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | +10.6 / +10.6 | 23.7 / 23.7 | 11.7 / 11.7 | no | 0 |
| R1 | carve/stock | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | +10.6 / +10.6 | 23.7 / 23.7 | 11.7 / 11.7 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -2.1 [-5.9, +4.8] | -2.1 [-5.9, +4.8] / -2.1 [-5.9, +4.8] |
| C1-C2 | -0.8 [-3.3, +1.6] | -0.8 [-3.3, +1.6] / -0.8 [-3.3, +1.6] |
| C2-R0 | -1.3 [-6.4, +7.2] | -1.3 [-6.4, +7.2] / -1.3 [-6.4, +7.2] |
| C3-C1 | -1.3 [-3.0, +2.9] | -1.3 [-3.0, +2.9] / -1.3 [-3.0, +2.9] |
| C4-C1 | +0.2 [-0.8, +1.2] | +0.2 [-0.8, +1.2] / +0.2 [-0.8, +1.2] |
| C5-C1 | -0.1 [-1.8, +4.2] | -0.1 [-1.8, +4.2] / -0.1 [-1.8, +4.2] |

## gt masks, rung P, capture T0, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.6 [6.2, 13.6] | 8.3 [5.8, 13.3] | 8.6 [5.0, 12.0] | +3.2 / +0.1 | 21.6 / 16.2 | 10.7 / 8.8 | no | 0 |
| C2 | plane/stock | 9.4 [8.4, 13.7] | 9.4 [7.8, 12.3] | 9.0 [6.5, 13.3] | -0.8 / -2.6 | 18.9 / 15.1 | 10.7 / 9.2 | no | 1 |
| C3 | BL/w0.5 | 8.9 [6.8, 15.8] | 7.5 [3.7, 15.8] | 8.9 [6.7, 9.9] | +7.4 / +1.7 | 24.5 / 17.9 | 11.4 / 9.2 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.5 [6.0, 13.7] | 8.3 [5.6, 13.4] | 8.5 [5.3, 11.8] | +3.4 / +0.2 | 22.4 / 16.6 | 10.8 / 8.8 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 9.4 [5.6, 14.6] | 7.9 [5.0, 14.4] | 9.4 [3.8, 10.9] | +3.3 / +1.0 | 22.2 / 17.0 | 10.5 / 8.8 | no | 0 |
| R0 | stock/stock | 15.2 [6.6, 24.4] | 15.2 [5.6, 24.4] | 8.9 [3.6, 16.0] | +15.2 / +2.2 | 32.5 / 22.2 | 16.2 / 11.1 | no | 0 |
| R1 | carve/stock | 15.2 [6.6, 24.4] | 15.2 [5.6, 24.4] | 8.9 [3.6, 16.0] | +15.2 / +2.2 | 32.5 / 22.2 | 16.2 / 11.1 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.7 [-12.2, +4.0] | -6.9 [-12.2, +2.3] / -0.3 [-8.5, +6.0] |
| C1-C2 | -0.8 [-3.1, +2.6] | -1.1 [-3.2, +2.6] / -0.5 [-3.1, +1.5] |
| C2-R0 | -5.8 [-13.6, +6.2] | -5.8 [-14.0, +5.1] / +0.1 [-8.1, +9.0] |
| C3-C1 | +0.4 [-2.5, +3.9] | -0.8 [-3.0, +3.9] / +0.4 [-2.5, +3.1] |
| C4-C1 | -0.0 [-0.3, +0.4] | -0.0 [-0.3, +0.4] / -0.0 [-0.3, +0.5] |
| C5-C1 | +0.8 [-1.4, +2.7] | -0.5 [-1.0, +2.7] / +0.8 [-2.8, +3.8] |

## gt masks, rung NP, capture T2, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 5.6 [3.0, 6.8] | 5.6 [3.0, 6.8] | 5.6 [3.0, 6.8] | -5.4 / -5.4 | 9.2 / 9.2 | 5.1 / 5.1 | no | 0 |
| RO_plane | plane/stock | 8.9 [5.8, 11.5] | 8.9 [5.8, 11.5] | 8.9 [5.8, 11.5] | -5.5 / -5.5 | 14.3 / 14.3 | 8.9 / 8.9 | no | 2 |
| RO_BL075 | BL/w0.75 | 7.0 [4.4, 10.5] | 7.0 [4.4, 10.5] | 7.0 [4.4, 10.5] | -5.1 / -5.1 | 11.5 / 11.5 | 7.3 / 7.3 | no | 0 |

## gt masks, rung P, capture T2, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 13.3 [6.2, 18.6] | 5.4 [3.3, 7.4] | 13.3 [6.2, 18.6] | -3.3 / -8.8 | 13.9 / 27.1 | 6.5 / 13.2 | no | 0 |
| RO_plane | plane/stock | 8.4 [6.4, 15.3] | 8.4 [5.0, 11.3] | 8.3 [5.1, 15.3] | -4.4 / -6.9 | 14.9 / 16.3 | 8.8 / 9.5 | no | 2 |
| RO_BL075 | BL/w0.75 | 9.9 [9.1, 12.9] | 7.2 [3.8, 10.4] | 9.9 [9.1, 12.9] | -3.4 / -9.4 | 14.3 / 16.5 | 8.0 / 10.4 | no | 0 |

## gt masks, rung NP, capture T6, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 6.0 [4.2, 7.9] | 6.0 [4.2, 7.9] | 6.0 [4.2, 7.9] | -6.0 / -6.0 | 9.8 / 9.8 | 6.0 / 6.0 | no | 0 |
| RO_plane | plane/stock | 11.8 [7.4, 16.8] | 11.8 [7.4, 16.8] | 11.8 [7.4, 16.8] | -11.8 / -11.8 | 17.8 / 17.8 | 12.0 / 12.0 | no | 6 |
| RO_BL075 | BL/w0.75 | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | -10.2 / -10.2 | 15.8 / 15.8 | 10.3 / 10.3 | no | 2 |

## gt masks, rung P, capture T6, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 14.5 [9.7, 20.7] | 5.5 [3.7, 7.7] | 14.5 [9.7, 20.7] | -3.6 / -12.4 | 12.8 / 35.7 | 6.4 / 16.4 | no | 0 |
| RO_plane | plane/stock | 13.7 [7.1, 17.5] | 13.7 [5.9, 17.5] | 10.3 [7.0, 16.5] | -13.7 / -9.0 | 22.5 / 18.3 | 13.1 / 11.2 | no | 3 |
| RO_BL075 | BL/w0.75 | 12.1 [9.8, 15.5] | 11.2 [6.1, 15.2] | 12.1 [9.4, 15.4] | -10.9 / -9.8 | 18.6 / 19.0 | 10.9 / 12.1 | no | 1 |

## sam masks, rung B, capture T0, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 9.3 [7.1, 19.6] | 8.6 [5.8, 19.6] | 9.3 [6.9, 16.6] | +3.8 / +3.1 | 29.0 / 28.2 | 15.6 / 16.1 | no | 0 |
| C2 | plane/stock | 10.8 [9.2, 17.7] | 10.8 [9.2, 16.5] | 9.7 [7.3, 17.7] | +0.1 / +1.6 | 26.6 / 27.9 | 15.3 / 15.9 | yes | 1 |
| C3 | BL/w0.5 | 9.7 [7.2, 23.2] | 9.7 [4.1, 23.2] | 9.4 [6.7, 19.0] | +7.6 / +5.0 | 31.5 / 28.9 | 16.5 / 16.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 9.2 [7.0, 19.9] | 9.1 [5.5, 19.9] | 9.2 [6.9, 16.5] | +3.8 / +3.4 | 30.2 / 28.3 | 15.8 / 16.6 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 9.5 [6.5, 21.3] | 9.5 [4.9, 20.7] | 8.4 [6.5, 21.3] | +1.5 / +1.3 | 28.6 / 28.6 | 15.6 / 17.7 | yes | 0 |
| R0 | stock/stock | 16.0 [8.3, 30.9] | 16.0 [8.1, 30.9] | 12.9 [4.5, 23.9] | +15.6 / +5.5 | 38.1 / 36.2 | 21.2 / 18.4 | no | 0 |
| R1 | carve/stock | 16.0 [8.3, 30.9] | 16.0 [8.1, 30.9] | 12.9 [4.5, 23.9] | +15.6 / +5.5 | 38.1 / 36.2 | 21.2 / 18.4 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.7 [-10.3, -0.1]* | -7.4 [-10.3, -0.4] / -3.7 [-9.5, +4.8] |
| C1-C2 | -1.6 [-4.2, +4.2] | -2.3 [-3.5, +4.5] / -0.4 [-4.3, +2.4] |
| C2-R0 | -5.1 [-13.4, +1.7] | -5.1 [-13.7, +2.1] / -3.3 [-9.1, +7.8] |
| C3-C1 | +0.4 [-3.0, +3.8] | +1.1 [-2.5, +3.6] / +0.1 [-3.6, +3.4] |
| C4-C1 | -0.1 [-2.6, +2.0] | +0.5 [-5.1, +2.0] / -0.1 [-0.5, +2.2] |
| C5-C1 | +0.2 [-3.1, +5.5] | +0.9 [-3.2, +6.6] / -0.8 [-3.4, +5.0] |

## sam masks, rung B, capture T2, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 12.0 [8.2, 27.2] | 6.1 [5.2, 7.1] | 12.0 [8.2, 27.2] | -4.9 / -10.6 | 35.6 / 50.7 | 14.1 / 21.0 | no | 0 |
| RO_plane | plane/stock | 10.4 [8.2, 13.4] | 10.4 [7.7, 13.4] | 9.3 [6.6, 12.4] | -4.0 / -2.6 | 30.3 / 27.7 | 15.2 / 14.1 | no | 1 |
| RO_BL075 | BL/w0.75 | 9.4 [7.7, 15.7] | 9.4 [6.1, 12.1] | 9.3 [5.5, 15.7] | -3.9 / -7.1 | 31.6 / 34.3 | 15.0 / 14.6 | no | 0 |

## sam masks, rung B, capture T6, population all (all items): 28 items, 28 scenes, 11 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 21.7 [12.1, 29.5] | 6.0 [3.6, 11.8] | 21.7 [12.1, 29.5] | -0.6 / -7.4 | 42.5 / 48.6 | 15.6 / 24.2 | no | 0 |
| RO_plane | plane/stock | 12.0 [8.4, 19.3] | 12.0 [5.9, 19.3] | 10.7 [6.3, 17.8] | -9.5 / -2.6 | 36.9 / 38.9 | 19.0 / 18.2 | no | 2 |
| RO_BL075 | BL/w0.75 | 13.6 [10.4, 17.0] | 13.6 [6.9, 16.3] | 12.9 [5.7, 17.0] | -8.0 / -5.3 | 31.7 / 41.0 | 17.8 / 19.3 | no | 1 |

## sam masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.0 [7.0, 18.9] | 7.9 [5.3, 18.9] | 8.0 [6.8, 16.6] | +0.9 / -2.0 | 23.7 / 26.4 | 11.2 / 13.0 | yes | 0 |
| C2 | plane/stock | 10.5 [8.7, 16.1] | 10.5 [8.5, 16.1] | 9.3 [6.3, 15.8] | -2.8 / -3.8 | 20.1 / 27.5 | 11.0 / 12.5 | no | 1 |
| C3 | BL/w0.5 | 9.4 [6.4, 21.8] | 6.8 [3.7, 21.8] | 9.4 [6.3, 19.0] | +4.8 / +0.7 | 28.0 / 25.2 | 11.9 / 13.6 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.0 [7.0, 19.9] | 7.6 [5.3, 19.9] | 8.0 [6.7, 16.5] | +1.2 / -1.8 | 24.1 / 26.5 | 11.0 / 13.2 | yes | 0 |
| C5 | BS/only/d2m1/w0.75 | 7.7 [6.4, 19.4] | 7.7 [4.8, 19.4] | 6.9 [6.3, 18.4] | +0.4 / -3.7 | 23.7 / 27.2 | 10.7 / 14.1 | no | 0 |
| R0 | stock/stock | 15.6 [7.9, 27.7] | 15.6 [5.3, 27.7] | 12.9 [4.5, 23.9] | +13.0 / +5.5 | 34.4 / 31.9 | 16.8 / 15.6 | no | 0 |
| R1 | carve/stock | 15.6 [7.9, 27.7] | 15.6 [5.3, 27.7] | 12.9 [4.5, 23.9] | +13.0 / +5.5 | 34.4 / 31.9 | 16.8 / 15.6 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -7.6 [-10.2, +1.1] | -7.8 [-10.1, +1.4] / -4.9 [-10.8, +3.5] |
| C1-C2 | -2.4 [-3.5, +3.5] | -2.6 [-3.7, +3.6] / -1.2 [-3.4, +2.4] |
| C2-R0 | -5.2 [-12.9, +3.0] | -5.2 [-13.0, +4.4] / -3.7 [-10.3, +5.7] |
| C3-C1 | +1.3 [-2.2, +3.5] | -1.1 [-2.8, +3.3] / +1.3 [-2.6, +3.8] |
| C4-C1 | -0.0 [-2.4, +0.8] | -0.2 [-5.1, +0.8] / -0.0 [-0.5, +0.2] |
| C5-C1 | -0.4 [-2.7, +3.4] | -0.2 [-3.2, +4.6] / -1.2 [-3.2, +1.9] |

## sam masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 10.5 [7.2, 22.6] | 6.0 [4.0, 7.4] | 10.5 [7.2, 22.6] | -5.5 / -9.1 | 22.3 / 45.2 | 13.0 / 16.6 | no | 0 |
| RO_plane | plane/stock | 10.0 [8.5, 12.8] | 10.0 [7.0, 11.6] | 9.3 [5.6, 12.8] | -6.1 / -5.6 | 22.5 / 22.8 | 12.0 / 11.7 | no | 0 |
| RO_BL075 | BL/w0.75 | 9.3 [7.9, 11.6] | 9.0 [5.9, 11.2] | 9.3 [6.8, 11.6] | -5.9 / -8.9 | 20.7 / 28.9 | 12.5 / 12.5 | no | 0 |

## sam masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 24 items, 24 scenes, 10 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 19.8 [12.0, 25.4] | 5.2 [2.6, 13.0] | 19.8 [12.0, 25.4] | -1.3 / -7.4 | 37.9 / 44.8 | 15.0 / 22.3 | no | 0 |
| RO_plane | plane/stock | 12.0 [8.3, 19.6] | 12.0 [5.8, 19.6] | 11.2 [6.4, 18.4] | -10.7 / -6.3 | 23.6 / 26.8 | 18.0 / 17.1 | no | 2 |
| RO_BL075 | BL/w0.75 | 12.8 [8.5, 17.8] | 12.7 [6.9, 17.0] | 12.8 [5.7, 17.6] | -10.4 / -5.3 | 18.4 / 26.5 | 16.9 / 18.2 | no | 1 |

## Statements (A7 item 5)

* (a) C1, gt masks (target of 0.1), population all: score 10.2, upper end 20.3, signed median +10.2 / +6.1: **not met**
* (a) C1, gt masks (target of 0.1), population ge20: score 7.5, upper end 17.9, signed median +4.7 / +3.7: **not met**
* (a) C1, sam masks (the pipeline as it runs), population all: score 9.3, upper end 19.6, signed median +3.8 / +3.1: **not met**
* (a) C1, sam masks (the pipeline as it runs), population ge20: score 8.0, upper end 18.9, signed median +0.9 / -2.0: **not met**
* (b) C1 against the shipped gate, gt masks, population all (the primary statement): C1 - R0 = -6.8 [-10.3, +0.1]: **does not hold: the interval includes 0**
* (b) C1 against the shipped gate, gt masks, population ge20 (the primary statement): C1 - R0 = -9.1 [-10.3, +1.0]: **does not hold: the interval includes 0**
* (b) C1 against the shipped gate, sam masks, population all: C1 - R0 = -6.7 [-10.3, -0.1]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population ge20: C1 - R0 = -7.6 [-10.2, +1.1]: **does not hold: the interval includes 0**
* (c) C1 against C2, gt masks, population all: C1 - C2 = +0.2 [-3.4, +3.7]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, gt masks, population ge20: C1 - C2 = -1.8 [-3.4, +3.2]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population all: C1 - C2 = -1.6 [-4.2, +4.2]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population ge20: C1 - C2 = -2.4 [-3.5, +3.5]: **no statement (the interval of C1 - C2 includes 0)**
