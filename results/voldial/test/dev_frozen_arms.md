# DEV table of the frozen arms of A7 (46 DEV scenes, the before of the TEST table)

Split DEV; frozen file sha256 216ba49195b112ac77617d6157141b54c3b57e0cf5dae0f27115047675976442; bootstrap B = 10000, seed 20261206, categories as clusters; score = the larger of the two sensors' median APE; every interval is a 95 % percentile interval.
Population counts of `prepare` (rows of the split / all rows / unscored or dropped): {'rows_split': 1163, 'rows_all': 1163, 'rows_unscored_or_dropped': 59}.

## gt masks, rung B, capture T0, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | +3.6 / +2.3 | 34.5 / 32.8 | 12.3 / 10.5 | no | 0 |
| C2 | plane/stock | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | +0.7 / -0.1 | 30.0 / 27.1 | 11.5 / 9.4 | yes | 1 |
| C3 | BL/w0.5 | 9.4 [5.7, 18.1] | 9.4 [5.2, 18.1] | 8.4 [5.1, 9.9] | +7.1 / +5.4 | 36.7 / 38.5 | 14.2 / 12.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 6.9 [5.1, 15.9] | 6.9 [4.3, 15.9] | 5.8 [4.1, 9.6] | +3.6 / +2.9 | 35.1 / 33.8 | 12.6 / 10.5 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 6.5 [4.3, 13.5] | 6.5 [4.1, 13.5] | 4.6 [3.0, 9.1] | +3.5 / +2.0 | 33.2 / 29.6 | 11.9 / 9.8 | no | 0 |
| R0 | stock/stock | 16.1 [10.9, 22.7] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | +12.7 / +10.5 | 43.4 / 49.5 | 19.2 / 18.0 | no | 0 |
| R1 | carve/stock | 16.5 [10.9, 23.5] | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | +12.9 / +10.7 | 43.4 / 49.5 | 19.7 / 18.4 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -9.1 [-11.3, -4.4]* | -9.1 [-11.4, -4.3] / -6.2 [-10.1, -3.8] |
| C1-C2 | -0.7 [-2.5, +3.3] | -0.7 [-2.5, +3.3] / +0.2 [-1.4, +1.8] |
| C2-R0 | -8.4 [-12.1, -3.5]* | -8.4 [-12.6, -3.4] / -6.4 [-10.4, -3.1] |
| C3-C1 | +2.5 [-0.4, +5.1] | +2.5 [-0.7, +5.1] / +2.4 [-0.2, +3.6] |
| C4-C1 | -0.0 [-0.2, +1.2] | -0.0 [-0.2, +1.2] / -0.2 [-0.8, +0.9] |
| C5-C1 | -0.5 [-2.5, +1.1] | -0.5 [-2.5, +1.1] / -1.4 [-2.6, +1.9] |

## gt masks, rung B, capture T2, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 13.2 [8.9, 21.7] | 9.4 [6.8, 17.6] | 13.2 [7.4, 21.7] | +4.5 / -3.6 | 30.9 / 56.4 | 13.7 / 20.8 | no | 0 |
| RO_plane | plane/stock | 7.7 [6.0, 12.0] | 7.7 [4.8, 12.0] | 6.8 [5.8, 9.5] | -0.6 / -3.0 | 25.8 / 22.4 | 10.6 / 9.2 | no | 1 |
| RO_BL075 | BL/w0.75 | 9.7 [6.6, 13.2] | 7.4 [5.2, 12.5] | 9.7 [5.7, 12.3] | +1.0 / -4.6 | 25.9 / 27.0 | 10.7 / 11.8 | no | 1 |

## gt masks, rung B, capture T6, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 10.7 [7.9, 16.9] | 7.0 [4.7, 11.1] | 10.7 [7.9, 16.9] | -0.1 / -1.2 | 26.8 / 47.1 | 10.3 / 19.3 | yes | 0 |
| RO_plane | plane/stock | 9.5 [7.9, 14.1] | 9.5 [5.6, 14.1] | 8.6 [7.9, 12.2] | -4.8 / -3.3 | 21.8 / 31.9 | 11.0 / 14.2 | no | 2 |
| RO_BL075 | BL/w0.75 | 9.1 [7.3, 12.6] | 9.1 [5.9, 12.1] | 8.7 [6.6, 12.4] | -2.0 / -0.3 | 20.7 / 31.8 | 10.2 / 14.4 | yes | 0 |

## gt masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 5.9 [4.4, 10.6] | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | +4.3 / +4.2 | 32.7 / 25.9 | 10.9 / 8.7 | no | 0 |
| C2 | plane/stock | 5.9 [3.1, 11.2] | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | +0.7 / +0.5 | 29.1 / 23.8 | 10.2 / 8.2 | yes | 1 |
| C3 | BL/w0.5 | 8.0 [5.1, 13.5] | 8.0 [4.1, 13.5] | 6.7 [4.8, 8.6] | +7.9 / +6.7 | 36.3 / 28.0 | 13.0 / 10.2 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 6.5 [4.3, 11.2] | 6.5 [3.9, 11.2] | 5.0 [3.0, 7.7] | +3.9 / +4.0 | 33.3 / 25.6 | 11.2 / 8.7 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 6.4 [4.1, 11.8] | 6.4 [4.0, 11.8] | 4.6 [2.9, 9.1] | +4.3 / +3.2 | 32.4 / 25.8 | 11.0 / 9.0 | no | 0 |
| R0 | stock/stock | 12.9 [10.5, 19.1] | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | +12.9 / +11.3 | 42.8 / 32.5 | 18.6 / 14.8 | no | 0 |
| R1 | carve/stock | 15.9 [10.9, 20.3] | 15.9 [10.9, 20.3] | 11.8 [8.2, 15.9] | +15.9 / +11.8 | 42.8 / 32.9 | 19.2 / 15.4 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -7.1 [-11.8, -4.6]* | -7.1 [-12.0, -4.6] / -6.3 [-10.3, -3.0] |
| C1-C2 | -0.0 [-2.3, +2.6] | -0.0 [-2.4, +2.7] / +0.3 [-1.4, +2.3] |
| C2-R0 | -7.0 [-12.8, -3.6]* | -7.0 [-13.3, -3.6] / -6.6 [-11.3, -2.9] |
| C3-C1 | +2.1 [-0.6, +5.1] | +2.1 [-1.0, +5.1] / +1.8 [+0.1, +3.7] |
| C4-C1 | +0.7 [-0.2, +1.2] | +0.7 [-0.3, +1.2] / +0.0 [-0.5, +0.9] |
| C5-C1 | +0.5 [-1.0, +1.3] | +0.5 [-1.0, +1.1] / -0.4 [-1.5, +2.1] |

## gt masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 11.3 [8.3, 13.6] | 8.7 [6.7, 13.4] | 11.3 [5.7, 13.5] | +4.7 / +2.3 | 22.9 / 24.8 | 11.1 / 13.4 | no | 0 |
| RO_plane | plane/stock | 6.9 [5.2, 12.0] | 6.9 [4.4, 12.0] | 6.0 [3.9, 7.9] | -0.6 / -2.9 | 23.3 / 22.3 | 9.4 / 8.2 | no | 1 |
| RO_BL075 | BL/w0.75 | 7.4 [5.5, 11.0] | 5.9 [4.7, 9.6] | 7.4 [5.2, 11.0] | +0.6 / -2.1 | 22.4 / 19.4 | 9.2 / 9.2 | no | 1 |

## gt masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 9.8 [5.8, 16.9] | 6.6 [3.7, 9.7] | 9.8 [4.7, 16.9] | +1.2 / +1.5 | 14.0 / 45.9 | 7.6 / 17.7 | yes | 0 |
| RO_plane | plane/stock | 8.8 [7.0, 14.6] | 8.8 [5.1, 14.6] | 8.3 [6.0, 10.8] | -6.1 / -3.4 | 20.0 / 25.1 | 10.3 / 13.1 | no | 2 |
| RO_BL075 | BL/w0.75 | 8.8 [6.8, 12.4] | 8.8 [4.4, 12.3] | 8.5 [6.6, 10.9] | -2.3 / -1.0 | 18.8 / 29.7 | 9.1 / 13.6 | no | 0 |

## gt masks, rung NP, capture T0, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | +2.7 / +2.7 | 27.8 / 27.8 | 9.3 / 9.3 | no | 0 |
| C2 | plane/stock | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | +0.4 / +0.4 | 24.5 / 24.5 | 9.5 / 9.5 | yes | 0 |
| C3 | BL/w0.5 | 5.1 [3.4, 9.1] | 5.1 [3.4, 9.1] | 5.1 [3.4, 9.1] | +4.4 / +4.4 | 30.8 / 30.8 | 9.9 / 9.9 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 4.9 [3.8, 8.5] | 4.9 [3.8, 8.5] | 4.9 [3.8, 8.5] | +4.2 / +4.2 | 28.7 / 28.7 | 10.1 / 10.1 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 5.6 [3.5, 10.5] | 5.6 [3.5, 10.5] | 5.6 [3.5, 10.5] | +5.4 / +5.4 | 29.8 / 29.8 | 11.0 / 11.0 | no | 0 |
| R0 | stock/stock | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | +9.2 / +9.2 | 35.3 / 35.3 | 13.4 / 13.4 | no | 0 |
| R1 | carve/stock | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | +9.2 / +9.2 | 35.3 / 35.3 | 13.4 / 13.4 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -4.7 [-7.9, -1.8]* | -4.7 [-7.9, -1.8] / -4.7 [-7.9, -1.8] |
| C1-C2 | -0.9 [-2.6, +1.3] | -0.9 [-2.6, +1.3] / -0.9 [-2.6, +1.3] |
| C2-R0 | -3.8 [-8.6, -0.0]* | -3.8 [-8.6, -0.0] / -3.8 [-8.6, -0.0] |
| C3-C1 | +0.3 [-1.4, +2.5] | +0.3 [-1.4, +2.5] / +0.3 [-1.4, +2.5] |
| C4-C1 | +0.1 [-0.7, +2.2] | +0.1 [-0.7, +2.2] / +0.1 [-0.7, +2.2] |
| C5-C1 | +0.9 [-1.1, +3.6] | +0.9 [-1.1, +3.6] / +0.9 [-1.1, +3.6] |

## gt masks, rung P, capture T0, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 7.4 [3.5, 11.9] | 7.4 [3.3, 11.9] | 4.0 [3.1, 6.4] | +3.3 / -1.3 | 29.1 / 25.1 | 11.1 / 8.3 | no | 0 |
| C2 | plane/stock | 7.5 [4.5, 12.0] | 7.5 [3.9, 12.0] | 5.6 [4.1, 7.8] | -0.3 / -2.3 | 26.4 / 20.3 | 10.7 / 8.1 | no | 1 |
| C3 | BL/w0.5 | 7.7 [5.7, 13.4] | 7.7 [5.7, 13.4] | 4.7 [3.2, 7.1] | +6.6 / +0.7 | 32.6 / 30.1 | 12.8 / 9.8 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 7.3 [4.4, 12.1] | 7.3 [4.4, 12.1] | 4.1 [2.8, 6.4] | +4.4 / -0.5 | 29.4 / 25.5 | 11.3 / 8.3 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 6.9 [4.1, 11.3] | 6.9 [4.0, 11.3] | 4.5 [2.6, 6.2] | +4.0 / +0.5 | 29.4 / 22.2 | 11.0 / 7.9 | no | 0 |
| R0 | stock/stock | 13.1 [9.6, 18.4] | 13.1 [9.6, 18.4] | 8.0 [6.3, 12.4] | +12.5 / +5.5 | 39.6 / 43.2 | 16.8 / 14.5 | no | 0 |
| R1 | carve/stock | 13.3 [10.0, 18.7] | 13.3 [10.0, 18.7] | 8.7 [6.6, 12.5] | +13.1 / +5.8 | 39.6 / 43.2 | 17.3 / 14.9 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -5.7 [-10.1, -1.1]* | -5.7 [-10.1, -1.1] / -4.1 [-7.5, -1.6] |
| C1-C2 | -0.1 [-2.1, +2.3] | -0.1 [-2.0, +2.3] / -1.6 [-2.7, +0.1] |
| C2-R0 | -5.6 [-10.1, -0.8]* | -5.6 [-10.6, -0.7] / -2.4 [-6.6, +0.7] |
| C3-C1 | +0.3 [-1.8, +3.4] | +0.3 [-1.8, +3.4] / +0.8 [-1.3, +1.9] |
| C4-C1 | -0.0 [-0.7, +1.0] | -0.0 [-0.7, +1.1] / +0.2 [-0.7, +0.5] |
| C5-C1 | -0.5 [-1.8, +1.0] | -0.5 [-1.8, +1.0] / +0.5 [-1.1, +1.5] |

## gt masks, rung NP, capture T2, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 6.6 [5.2, 7.9] | 6.6 [5.2, 7.9] | 6.6 [5.2, 7.9] | -2.3 / -2.3 | 19.2 / 19.2 | 8.5 / 8.5 | no | 0 |
| RO_plane | plane/stock | 6.3 [4.7, 8.7] | 6.3 [4.7, 8.7] | 6.3 [4.7, 8.7] | -0.6 / -0.6 | 21.2 / 21.2 | 9.1 / 9.1 | yes | 0 |
| RO_BL075 | BL/w0.75 | 5.8 [3.9, 8.0] | 5.8 [3.9, 8.0] | 5.8 [3.9, 8.0] | -1.4 / -1.4 | 16.1 / 16.1 | 7.5 / 7.5 | yes | 0 |

## gt masks, rung P, capture T2, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 10.7 [7.6, 15.4] | 8.9 [4.4, 11.6] | 10.7 [5.6, 15.2] | +2.9 / -4.4 | 22.7 / 59.9 | 10.7 / 18.5 | no | 0 |
| RO_plane | plane/stock | 8.7 [6.0, 11.6] | 8.7 [5.9, 11.6] | 7.0 [5.1, 9.1] | -0.9 / -4.4 | 22.0 / 16.0 | 10.5 / 8.7 | no | 0 |
| RO_BL075 | BL/w0.75 | 8.1 [5.4, 11.4] | 7.3 [4.1, 11.3] | 8.1 [5.4, 10.4] | +0.2 / -5.4 | 20.8 / 23.4 | 9.7 / 10.8 | no | 0 |

## gt masks, rung NP, capture T6, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 6.6 [5.4, 8.3] | 6.6 [5.4, 8.3] | 6.6 [5.4, 8.3] | -3.5 / -3.5 | 21.0 / 21.0 | 8.5 / 8.5 | no | 0 |
| RO_plane | plane/stock | 10.0 [4.8, 14.0] | 10.0 [4.8, 14.0] | 10.0 [4.8, 14.0] | -2.5 / -2.5 | 17.0 / 17.0 | 10.6 / 10.6 | no | 4 |
| RO_BL075 | BL/w0.75 | 8.3 [4.7, 10.9] | 8.3 [4.7, 10.9] | 8.3 [4.7, 10.9] | -3.7 / -3.7 | 14.0 / 14.0 | 8.4 / 8.4 | no | 0 |

## gt masks, rung P, capture T6, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 14.9 [9.3, 24.3] | 8.5 [6.4, 12.8] | 14.9 [9.0, 24.3] | -1.7 / -13.5 | 25.7 / 51.2 | 12.1 / 22.2 | no | 0 |
| RO_plane | plane/stock | 10.8 [8.9, 14.8] | 10.8 [6.0, 14.8] | 10.2 [7.8, 12.3] | -6.2 / -8.8 | 19.8 / 19.6 | 11.5 / 10.6 | no | 3 |
| RO_BL075 | BL/w0.75 | 10.5 [8.9, 13.7] | 10.5 [8.0, 13.6] | 9.8 [7.5, 13.1] | -7.3 / -9.7 | 21.0 / 32.3 | 11.4 / 12.6 | no | 2 |

## gt masks, rung NP, capture T0, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 4.9 [2.9, 9.5] | 4.9 [2.9, 9.5] | 4.9 [2.9, 9.5] | +2.6 / +2.6 | 27.7 / 27.7 | 8.9 / 8.9 | no | 0 |
| C2 | plane/stock | 5.1 [2.7, 8.8] | 5.1 [2.7, 8.8] | 5.1 [2.7, 8.8] | +0.1 / +0.1 | 24.2 / 24.2 | 8.5 / 8.5 | yes | 0 |
| C3 | BL/w0.5 | 5.9 [4.2, 9.3] | 5.9 [4.2, 9.3] | 5.9 [4.2, 9.3] | +4.7 / +4.7 | 30.8 / 30.8 | 10.1 / 10.1 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 4.6 [3.7, 9.7] | 4.6 [3.7, 9.7] | 4.6 [3.7, 9.7] | +3.8 / +3.8 | 28.5 / 28.5 | 9.4 / 9.4 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 5.6 [3.3, 9.1] | 5.6 [3.3, 9.1] | 5.6 [3.3, 9.1] | +4.8 / +4.8 | 29.5 / 29.5 | 9.7 / 9.7 | no | 0 |
| R0 | stock/stock | 10.9 [7.0, 18.8] | 10.9 [7.0, 18.8] | 10.9 [7.0, 18.8] | +10.9 / +10.9 | 35.8 / 35.8 | 14.1 / 14.1 | no | 0 |
| R1 | carve/stock | 10.9 [7.0, 18.8] | 10.9 [7.0, 18.8] | 10.9 [7.0, 18.8] | +10.9 / +10.9 | 35.8 / 35.8 | 14.1 / 14.1 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.0 [-12.3, -1.8]* | -6.0 [-12.3, -1.8] / -6.0 [-12.3, -1.8] |
| C1-C2 | -0.2 [-2.1, +1.9] | -0.2 [-2.1, +1.9] / -0.2 [-2.1, +1.9] |
| C2-R0 | -5.8 [-11.1, -0.7]* | -5.8 [-11.1, -0.7] / -5.8 [-11.1, -0.7] |
| C3-C1 | +0.9 [-0.9, +3.6] | +0.9 [-0.9, +3.6] / +0.9 [-0.9, +3.6] |
| C4-C1 | -0.3 [-0.9, +1.8] | -0.3 [-0.9, +1.8] / -0.3 [-0.9, +1.8] |
| C5-C1 | +0.6 [-1.6, +2.5] | +0.6 [-1.6, +2.5] / +0.6 [-1.6, +2.5] |

## gt masks, rung P, capture T0, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 6.4 [3.2, 11.9] | 6.4 [3.2, 11.9] | 3.7 [2.6, 4.9] | +2.9 / +0.2 | 28.8 / 16.3 | 10.2 / 6.8 | no | 0 |
| C2 | plane/stock | 6.3 [4.1, 11.7] | 6.3 [3.2, 11.7] | 5.8 [4.1, 7.6] | -0.5 / -3.0 | 25.6 / 15.0 | 9.6 / 7.5 | no | 1 |
| C3 | BL/w0.5 | 7.6 [5.7, 12.8] | 7.6 [5.7, 12.8] | 4.2 [2.4, 5.2] | +6.5 / +2.4 | 32.5 / 17.7 | 12.2 / 7.4 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 6.2 [3.7, 11.6] | 6.2 [3.2, 11.6] | 3.7 [2.7, 5.0] | +3.2 / +0.7 | 29.3 / 15.6 | 10.4 / 6.8 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 5.9 [3.5, 10.2] | 5.9 [3.5, 10.2] | 4.3 [2.3, 6.1] | +3.5 / +0.8 | 29.3 / 17.2 | 10.2 / 7.0 | no | 0 |
| R0 | stock/stock | 13.2 [9.3, 18.5] | 13.2 [9.3, 18.5] | 7.1 [5.7, 9.5] | +13.2 / +6.9 | 40.0 / 23.4 | 17.0 / 11.1 | no | 0 |
| R1 | carve/stock | 14.0 [10.5, 19.7] | 14.0 [10.5, 19.7] | 7.4 [5.8, 10.5] | +14.0 / +7.1 | 40.0 / 25.9 | 17.7 / 11.7 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.8 [-11.4, -2.5]* | -6.8 [-11.5, -2.5] / -3.4 [-6.5, -1.1] |
| C1-C2 | +0.1 [-2.4, +2.8] | +0.1 [-2.0, +2.8] / -2.1 [-2.9, -0.7] |
| C2-R0 | -6.9 [-11.9, -1.7]* | -6.9 [-12.0, -1.8] / -1.3 [-4.8, +1.5] |
| C3-C1 | +1.2 [-1.3, +3.9] | +1.2 [-1.3, +4.0] / +0.5 [-1.8, +1.7] |
| C4-C1 | -0.2 [-0.2, +1.1] | -0.2 [-0.3, +1.2] / +0.1 [-0.6, +0.6] |
| C5-C1 | -0.5 [-1.7, +1.0] | -0.5 [-1.7, +1.0] / +0.7 [-0.9, +1.7] |

## gt masks, rung NP, capture T2, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 5.9 [4.9, 6.8] | 5.9 [4.9, 6.8] | 5.9 [4.9, 6.8] | +0.3 / +0.3 | 14.2 / 14.2 | 6.8 / 6.8 | yes | 0 |
| RO_plane | plane/stock | 6.3 [4.6, 8.8] | 6.3 [4.6, 8.8] | 6.3 [4.6, 8.8] | -1.4 / -1.4 | 15.7 / 15.7 | 8.1 / 8.1 | yes | 0 |
| RO_BL075 | BL/w0.75 | 6.4 [3.9, 8.2] | 6.4 [3.9, 8.2] | 6.4 [3.9, 8.2] | -1.2 / -1.2 | 15.4 / 15.4 | 7.5 / 7.5 | yes | 0 |

## gt masks, rung P, capture T2, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 8.5 [5.7, 11.3] | 8.5 [4.3, 10.7] | 7.3 [4.9, 11.2] | +3.1 / -3.6 | 22.4 / 23.1 | 10.0 / 9.9 | no | 0 |
| RO_plane | plane/stock | 6.2 [5.8, 10.8] | 6.0 [5.7, 10.8] | 6.2 [4.3, 9.1] | -3.4 / -4.3 | 21.0 / 14.3 | 9.4 / 7.9 | no | 0 |
| RO_BL075 | BL/w0.75 | 6.8 [4.3, 11.4] | 5.0 [4.0, 11.4] | 6.8 [4.2, 8.6] | -0.3 / -4.2 | 20.6 / 14.5 | 9.0 / 7.9 | no | 0 |

## gt masks, rung NP, capture T6, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 5.6 [4.5, 7.1] | 5.6 [4.5, 7.1] | 5.6 [4.5, 7.1] | -0.9 / -0.9 | 12.0 / 12.0 | 6.3 / 6.3 | yes | 0 |
| RO_plane | plane/stock | 10.5 [4.8, 14.2] | 10.5 [4.8, 14.2] | 10.5 [4.8, 14.2] | -6.9 / -6.9 | 16.8 / 16.8 | 9.4 / 9.4 | no | 4 |
| RO_BL075 | BL/w0.75 | 9.5 [4.8, 11.1] | 9.5 [4.8, 11.1] | 9.5 [4.8, 11.1] | -6.3 / -6.3 | 13.8 / 13.8 | 8.5 / 8.5 | no | 0 |

## gt masks, rung P, capture T6, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 10.2 [7.2, 16.4] | 7.2 [5.2, 11.1] | 10.2 [6.8, 16.4] | -0.1 / -9.3 | 18.0 / 33.5 | 8.9 / 15.7 | no | 0 |
| RO_plane | plane/stock | 10.4 [8.3, 15.4] | 10.4 [5.3, 15.4] | 10.2 [7.7, 12.3] | -6.0 / -10.1 | 19.8 / 17.4 | 11.2 / 10.4 | no | 4 |
| RO_BL075 | BL/w0.75 | 9.8 [8.1, 14.0] | 9.5 [5.7, 13.8] | 9.8 [7.2, 12.8] | -5.3 / -9.6 | 18.2 / 18.4 | 10.2 / 11.5 | no | 3 |

## sam masks, rung B, capture T0, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.1 [5.4, 15.4] | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | +3.0 / +3.2 | 35.0 / 34.3 | 14.2 / 12.2 | no | 0 |
| C2 | plane/stock | 7.9 [3.8, 13.4] | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | -0.2 / +0.4 | 33.1 / 30.4 | 13.3 / 11.5 | yes | 0 |
| C3 | BL/w0.5 | 11.9 [7.6, 18.0] | 11.9 [5.9, 18.0] | 9.2 [6.6, 11.3] | +5.9 / +6.0 | 37.3 / 39.3 | 16.1 / 14.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.2 [5.3, 15.9] | 8.2 [5.0, 15.9] | 6.0 [4.3, 9.6] | +3.8 / +3.2 | 35.4 / 34.7 | 14.4 / 12.2 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 7.3 [4.9, 13.7] | 7.3 [4.8, 13.7] | 7.2 [3.6, 10.7] | +1.8 / +2.4 | 34.8 / 33.0 | 13.3 / 12.2 | no | 0 |
| R0 | stock/stock | 18.2 [11.2, 23.9] | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | +12.5 / +10.4 | 44.2 / 48.1 | 21.0 / 20.0 | no | 0 |
| R1 | carve/stock | 18.6 [12.4, 25.9] | 18.6 [11.2, 25.9] | 15.4 [10.5, 19.1] | +13.6 / +10.5 | 44.2 / 48.1 | 21.5 / 20.5 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -10.1 [-12.8, -4.1]* | -10.1 [-12.9, -3.8] / -7.9 [-12.6, -4.6] |
| C1-C2 | +0.2 [-2.5, +3.7] | +0.2 [-2.5, +3.7] / +0.1 [-1.7, +2.2] |
| C2-R0 | -10.3 [-14.3, -3.2]* | -10.3 [-14.5, -2.9] / -8.0 [-13.5, -4.8] |
| C3-C1 | +3.8 [-0.2, +5.8] | +3.8 [-0.8, +5.8] / +3.5 [+0.8, +4.4] |
| C4-C1 | +0.1 [-0.3, +1.1] | +0.1 [-0.3, +1.1] / +0.3 [-0.4, +0.8] |
| C5-C1 | -0.8 [-2.2, +2.2] | -0.8 [-2.3, +1.5] / +1.5 [-1.4, +3.9] |

## sam masks, rung B, capture T2, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 14.5 [10.8, 26.2] | 13.6 [8.1, 19.4] | 14.5 [7.8, 26.2] | +4.2 / -2.9 | 39.1 / 65.0 | 17.8 / 25.9 | no | 0 |
| RO_plane | plane/stock | 8.4 [7.1, 14.3] | 8.4 [6.5, 14.3] | 7.4 [5.1, 8.6] | -3.1 / -4.4 | 26.0 / 30.4 | 12.8 / 13.3 | no | 1 |
| RO_BL075 | BL/w0.75 | 10.9 [7.5, 15.2] | 10.9 [5.5, 13.6] | 8.6 [6.2, 15.2] | -1.2 / -5.5 | 27.9 / 36.1 | 13.7 / 16.3 | no | 1 |

## sam masks, rung B, capture T6, population all (all items): 46 items, 46 scenes, 21 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 20.0 [11.5, 27.4] | 9.7 [7.8, 14.2] | 20.0 [9.7, 27.4] | -3.8 / -6.9 | 59.2 / 51.2 | 19.8 / 25.7 | no | 0 |
| RO_plane | plane/stock | 13.5 [8.7, 18.3] | 13.5 [8.4, 18.3] | 9.2 [8.4, 13.5] | -10.4 / -5.6 | 59.2 / 44.3 | 20.4 / 17.1 | no | 3 |
| RO_BL075 | BL/w0.75 | 12.8 [10.6, 17.1] | 12.8 [9.0, 17.1] | 11.1 [10.2, 14.1] | -9.3 / -6.7 | 57.8 / 42.0 | 20.6 / 18.6 | no | 1 |

## sam masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 7.2 [4.9, 14.5] | 7.2 [4.3, 14.5] | 5.6 [3.2, 8.2] | +2.2 / +3.7 | 33.5 / 33.9 | 13.4 / 11.4 | no | 0 |
| C2 | plane/stock | 7.8 [3.5, 12.5] | 7.8 [3.4, 12.5] | 4.8 [2.8, 7.5] | -0.2 / +0.7 | 31.6 / 32.4 | 12.7 / 10.7 | yes | 0 |
| C3 | BL/w0.5 | 9.6 [6.2, 15.6] | 9.6 [5.3, 15.6] | 8.7 [3.9, 9.8] | +6.2 / +6.6 | 37.2 / 38.0 | 15.3 / 13.2 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.0 [5.0, 14.7] | 8.0 [4.9, 14.7] | 5.7 [3.3, 8.9] | +2.7 / +4.3 | 34.1 / 34.3 | 13.6 / 11.5 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 6.7 [4.7, 13.5] | 6.7 [4.6, 13.5] | 4.7 [2.5, 9.8] | +2.6 / +3.6 | 32.8 / 35.9 | 12.9 / 11.8 | no | 0 |
| R0 | stock/stock | 15.3 [10.6, 21.5] | 15.3 [10.6, 21.5] | 12.6 [8.5, 17.0] | +12.7 / +10.6 | 43.8 / 45.8 | 20.4 / 17.4 | no | 0 |
| R1 | carve/stock | 15.7 [10.6, 23.8] | 15.7 [10.6, 23.8] | 13.2 [9.3, 17.5] | +14.6 / +10.6 | 43.8 / 45.8 | 21.0 / 18.0 | no | 2 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -8.1 [-11.7, -3.1]* | -8.1 [-11.7, -2.9] / -7.0 [-11.3, -2.9] |
| C1-C2 | -0.6 [-2.8, +3.0] | -0.6 [-3.1, +3.1] / +0.7 [-0.9, +2.5] |
| C2-R0 | -7.5 [-12.9, -2.1]* | -7.5 [-12.8, -1.7] / -7.8 [-13.1, -3.7] |
| C3-C1 | +2.4 [-0.9, +4.8] | +2.4 [-1.5, +4.8] / +3.2 [+0.0, +3.9] |
| C4-C1 | +0.9 [-0.3, +1.0] | +0.9 [-0.3, +1.1] / +0.2 [-0.4, +0.8] |
| C5-C1 | -0.5 [-1.3, +1.5] | -0.5 [-1.3, +1.5] / -0.9 [-1.7, +2.5] |

## sam masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 11.4 [8.4, 19.5] | 10.9 [8.0, 14.0] | 11.4 [5.9, 19.5] | +4.5 / +0.9 | 30.1 / 52.9 | 15.0 / 20.9 | no | 0 |
| RO_plane | plane/stock | 7.7 [6.5, 12.3] | 7.7 [5.8, 12.3] | 6.3 [4.5, 8.4] | -3.2 / -4.2 | 23.8 / 32.6 | 12.2 / 13.1 | no | 1 |
| RO_BL075 | BL/w0.75 | 10.3 [6.3, 13.7] | 10.3 [4.7, 12.9] | 7.6 [5.3, 13.7] | -1.5 / -3.0 | 26.1 / 35.6 | 12.5 / 15.3 | no | 1 |

## sam masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 37 items, 37 scenes, 18 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 21.4 [9.7, 29.5] | 8.6 [5.9, 12.0] | 21.4 [9.0, 29.5] | -2.5 / -4.7 | 67.6 / 51.1 | 17.3 / 25.3 | no | 0 |
| RO_plane | plane/stock | 12.8 [8.4, 18.3] | 12.8 [7.8, 18.3] | 8.9 [7.4, 12.4] | -12.5 / -6.2 | 72.5 / 43.8 | 20.7 / 16.3 | no | 4 |
| RO_BL075 | BL/w0.75 | 11.6 [10.6, 16.1] | 11.6 [6.2, 14.3] | 11.0 [10.2, 15.9] | -9.7 / -8.0 | 72.5 / 41.8 | 20.1 / 18.5 | no | 1 |

## Statements (A7 item 5)

* (a) C1, gt masks (target of 0.1), population all: score 7.0, upper end 14.8, signed median +3.6 / +2.3: **not met**
* (a) C1, gt masks (target of 0.1), population ge20: score 5.9, upper end 10.6, signed median +4.3 / +4.2: **not met**
* (a) C1, sam masks (the pipeline as it runs), population all: score 8.1, upper end 15.4, signed median +3.0 / +3.2: **not met**
* (a) C1, sam masks (the pipeline as it runs), population ge20: score 7.2, upper end 14.5, signed median +2.2 / +3.7: **not met**
* (b) C1 against the shipped gate, gt masks, population all (the primary statement): C1 - R0 = -9.1 [-11.3, -4.4]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, gt masks, population ge20 (the primary statement): C1 - R0 = -7.1 [-11.8, -4.6]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population all: C1 - R0 = -10.1 [-12.8, -4.1]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population ge20: C1 - R0 = -8.1 [-11.7, -3.1]: **holds: the interval of the score difference excludes 0 on the improving side**
* (c) C1 against C2, gt masks, population all: C1 - C2 = -0.7 [-2.5, +3.3]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, gt masks, population ge20: C1 - C2 = -0.0 [-2.3, +2.6]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population all: C1 - C2 = +0.2 [-2.5, +3.7]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population ge20: C1 - C2 = -0.6 [-2.8, +3.0]: **no statement (the interval of C1 - C2 includes 0)**

<!-- category-check -->

## The category of SAM-mask rows (check of 2026-12-05, planner's question)

The scorer and every committed analysis (rounds 1, 2a, 2b) take the cluster, the populations and G2 from the row's `category`, which `eval.voldial_collect` joins from the scans table by scene (scene -> object -> category of `results/voldial/easy_split_v2.tsv`); the pipeline's item `name` is never used: in the committed rows (`round1/r1_items.csv`, `round2b/r2b_items.csv`, `round2b/r2b_sam_items.csv`) 0 rows have a category that differs from the scene's category in the split file and 0 rows have the category `food`, while 36 SAM-mask rows of round 1 (rung B, stock knob set; 34 of them scored with one ground-truth owner) carry the NAME `food` (their categories are the true ones: chicken thighs 12, melons 11, sweet potato 4, peach 3, pork chop 2 ...) and 0 ground-truth-mask rows do. The committed SAM-mask numbers above are therefore unaffected; the scorer now also refuses rows whose category is not their scene's category (`check_scene_categories`). For comparison, the counterfactual with the cluster taken from `name` on the SAM-mask rows (the largest difference of a score: 0, so the medians are the same; the largest difference of an interval end: 2.5 points):

| arm | population | score, true categories [95 %] | score, cluster = pipeline name [95 %] | categories (true / by name) |
|---|---|---|---|---|
| C1 | all | 8.1 [5.4, 15.4] | 8.1 [5.4, 15.6] | 21 / 21 |
| C2 | all | 7.9 [3.8, 13.4] | 7.9 [4.4, 12.8] | 21 / 21 |
| C3 | all | 11.9 [7.6, 18.0] | 11.9 [8.0, 18.4] | 21 / 21 |
| C4 | all | 8.2 [5.3, 15.9] | 8.2 [5.5, 17.5] | 21 / 21 |
| C5 | all | 7.3 [4.9, 13.7] | 7.3 [5.3, 13.8] | 21 / 21 |
| R0 | all | 18.2 [11.2, 23.9] | 18.2 [12.4, 25.0] | 21 / 21 |
| R1 | all | 18.6 [12.4, 25.9] | 18.6 [13.1, 26.2] | 21 / 21 |
| C1 | ge20 | 7.2 [4.9, 14.5] | 7.2 [5.1, 11.9] | 18 / 18 |
| C2 | ge20 | 7.8 [3.5, 12.5] | 7.8 [3.5, 11.6] | 18 / 18 |
| C3 | ge20 | 9.6 [6.2, 15.6] | 9.6 [6.3, 14.4] | 18 / 18 |
| C4 | ge20 | 8.0 [5.0, 14.7] | 8.0 [5.3, 13.0] | 18 / 18 |
| C5 | ge20 | 6.7 [4.7, 13.5] | 6.7 [4.8, 11.9] | 18 / 18 |
| R0 | ge20 | 15.3 [10.6, 21.5] | 15.3 [10.6, 20.1] | 18 / 18 |
| R1 | ge20 | 15.7 [10.6, 23.8] | 15.7 [10.9, 23.7] | 18 / 18 |
