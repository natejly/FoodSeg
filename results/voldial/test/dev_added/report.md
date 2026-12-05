# DEV scenes added after the freeze (A7 item 7): the five restored DEV scenes s998044 kiwi, s998050 mango, s998053 melons, s998054 onion, s998064 strawberry; they enter no choice

Split DEV; frozen file sha256 216ba49195b112ac77617d6157141b54c3b57e0cf5dae0f27115047675976442; bootstrap B = 10000, seed 20261206, categories as clusters; score = the larger of the two sensors' median APE; every interval is a 95 % percentile interval.
Population counts of `prepare` (rows of the split / all rows / unscored or dropped): {'rows_split': 125, 'rows_all': 125, 'rows_unscored_or_dropped': 5, 'category_check': {'rows': 120, 'scenes': 5, 'categories': 5, 'rows_named_food': 8}}.

## gt masks, rung B, capture T0, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.5 [4.7, 41.6] | 5.5 [1.6, 34.7] | 8.5 [0.7, 41.6] | +4.7 / -2.0 | 29.4 / 29.9 | 13.6 / 13.0 | no | 0 |
| C2 | plane/stock | 9.1 [3.9, 35.1] | 9.1 [1.2, 29.0] | 8.4 [3.7, 35.1] | +1.2 / -3.9 | 24.8 / 25.5 | 13.0 / 12.4 | no | 0 |
| C3 | BL/w0.5 | 8.5 [8.3, 48.3] | 8.3 [1.7, 40.8] | 8.5 [0.2, 48.3] | +8.3 / -0.2 | 34.1 / 34.5 | 15.8 / 14.7 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 8.8 [4.5, 42.1] | 6.6 [1.7, 34.6] | 8.8 [0.9, 42.1] | +4.5 / -1.5 | 30.3 / 30.6 | 14.2 / 13.3 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 6.1 [3.8, 40.0] | 5.1 [3.3, 31.3] | 6.1 [0.1, 40.0] | +3.8 / -0.1 | 27.6 / 27.5 | 13.1 / 11.1 | no | 0 |
| R0 | stock/stock | 16.6 [8.7, 62.7] | 16.6 [6.3, 53.6] | 9.4 [3.3, 62.7] | +16.6 / +3.3 | 44.2 / 44.3 | 24.5 / 20.2 | no | 0 |
| R1 | carve/stock | 16.6 [8.7, 62.7] | 16.6 [6.3, 53.6] | 9.4 [3.3, 62.7] | +16.6 / +3.3 | 44.2 / 44.3 | 24.5 / 20.2 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -8.1 [-21.2, -0.2]* | -11.1 [-18.8, -0.9] / -0.9 [-21.2, -0.2] |
| C1-C2 | -0.6 [-3.6, +6.4] | -3.6 [-5.4, +5.8] / +0.1 [-3.2, +6.4] |
| C2-R0 | -7.5 [-27.6, +0.4] | -7.5 [-24.6, +2.8] / -1.0 [-27.6, +0.3] |
| C3-C1 | +0.1 [+0.1, +6.7]* | +2.8 [-3.8, +6.0] / +0.1 [-1.7, +6.7] |
| C4-C1 | +0.3 [-0.1, +2.4] | +1.1 [-0.1, +2.4] / +0.3 [-1.1, +0.8] |
| C5-C1 | -2.4 [-3.9, +0.7] | -0.3 [-3.4, +1.7] / -2.4 [-3.9, -0.6] |

## gt masks, rung B, capture T2, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 13.5 [1.2, 41.2] | 13.5 [1.2, 29.8] | 9.1 [0.2, 41.2] | +13.5 / -0.2 | 23.6 / 36.6 | 12.7 / 16.1 | no | 0 |
| RO_plane | plane/stock | 14.5 [9.0, 20.6] | 14.5 [9.0, 17.0] | 14.3 [5.9, 20.6] | -9.0 / -7.2 | 16.6 / 19.8 | 13.5 / 13.4 | no | 2 |
| RO_BL075 | BL/w0.75 | 14.4 [7.1, 22.8] | 13.5 [5.2, 18.1] | 14.4 [5.5, 22.8] | -5.2 / -6.7 | 17.4 / 22.5 | 12.0 / 14.3 | no | 0 |

## gt masks, rung B, capture T6, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 31.2 [16.2, 83.5] | 15.1 [5.7, 63.3] | 31.2 [9.5, 83.5] | -5.7 / +9.5 | 44.4 / 67.6 | 22.9 / 39.1 | no | 0 |
| RO_plane | plane/stock | 16.9 [12.4, 63.3] | 16.9 [12.4, 63.3] | 12.5 [5.0, 31.2] | -16.9 / -5.0 | 46.3 / 26.2 | 25.4 / 14.9 | no | 1 |
| RO_BL075 | BL/w0.75 | 16.5 [13.3, 63.5] | 16.5 [7.4, 63.5] | 16.5 [1.6, 32.3] | -16.5 / -1.6 | 45.0 / 27.3 | 23.6 / 17.1 | no | 1 |

## gt masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 10.5 [4.7, 41.6] | 5.1 [1.6, 34.7] | 10.5 [0.7, 41.6] | +1.5 / -4.6 | 26.0 / 32.8 | 11.6 / 15.8 | no | 0 |
| C2 | plane/stock | 9.7 [3.9, 35.1] | 8.1 [1.2, 29.0] | 9.7 [3.9, 35.1] | -2.9 / -6.2 | 23.0 / 27.9 | 11.6 / 14.6 | no | 0 |
| C3 | BL/w0.5 | 11.2 [6.2, 48.3] | 6.2 [1.7, 40.8] | 11.2 [2.5, 48.3] | +6.2 / -3.0 | 31.0 / 38.0 | 13.7 / 18.3 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 11.0 [4.5, 42.1] | 5.6 [1.7, 34.6] | 11.0 [1.5, 42.1] | +1.4 / -5.2 | 26.2 / 33.4 | 11.8 / 16.4 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 7.3 [3.8, 40.0] | 4.5 [3.3, 31.3] | 7.3 [0.1, 40.0] | +0.3 / -3.1 | 23.5 / 30.6 | 10.9 / 13.7 | no | 0 |
| R0 | stock/stock | 16.2 [8.7, 62.7] | 16.2 [6.3, 53.6] | 13.0 [8.7, 62.7] | +16.2 / +0.4 | 42.5 / 48.9 | 23.1 / 24.4 | no | 0 |
| R1 | carve/stock | 16.2 [8.7, 62.7] | 16.2 [6.3, 53.6] | 13.0 [8.7, 62.7] | +16.2 / +0.4 | 42.5 / 48.9 | 23.1 / 24.4 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -5.7 [-21.2, -0.2]* | -11.2 [-18.8, -0.9] / -2.6 [-21.2, -0.2] |
| C1-C2 | +0.8 [-1.5, +6.4] | -3.0 [-5.4, +5.8] / +0.8 [-3.2, +6.4] |
| C2-R0 | -6.5 [-27.6, +0.4] | -8.2 [-24.6, +2.8] / -3.3 [-27.6, -0.3] |
| C3-C1 | +0.7 [+0.1, +6.7]* | +1.1 [-3.8, +6.0] / +0.7 [+0.1, +6.7] |
| C4-C1 | +0.6 [-0.1, +0.8] | +0.5 [-0.1, +1.1] / +0.6 [+0.3, +0.8] |
| C5-C1 | -3.1 [-3.9, -0.6]* | -0.6 [-3.4, +1.7] / -3.1 [-3.9, -0.6] |

## gt masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 14.9 [1.2, 41.2] | 9.2 [1.2, 14.3] | 14.9 [0.2, 41.2] | +6.1 / +0.0 | 14.1 / 37.8 | 8.5 / 17.8 | no | 0 |
| RO_plane | plane/stock | 16.5 [9.0, 20.6] | 13.4 [9.0, 17.0] | 16.5 [7.2, 20.6] | -9.9 / -10.7 | 16.7 / 20.0 | 13.2 / 15.2 | no | 2 |
| RO_BL075 | BL/w0.75 | 18.2 [7.1, 22.8] | 10.3 [5.2, 16.3] | 18.2 [5.5, 22.8] | -6.2 / -9.9 | 15.4 / 22.6 | 10.5 / 16.2 | no | 0 |

## gt masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 37.5 [27.5, 83.5] | 14.5 [5.7, 63.3] | 37.5 [27.5, 83.5] | -10.4 / +8.1 | 48.8 / 71.5 | 24.5 / 46.5 | no | 0 |
| RO_plane | plane/stock | 18.9 [15.6, 63.3] | 18.9 [13.6, 63.3] | 15.6 [7.0, 31.2] | -18.9 / -2.8 | 50.5 / 27.5 | 28.6 / 17.3 | no | 1 |
| RO_BL075 | BL/w0.75 | 18.2 [16.5, 63.5] | 16.9 [7.4, 63.5] | 18.2 [15.2, 32.3] | -16.9 / -0.7 | 49.6 / 28.6 | 26.2 / 21.0 | no | 1 |

## gt masks, rung NP, capture T0, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 6.4 [0.6, 31.9] | 6.4 [0.6, 31.9] | 6.4 [0.6, 31.9] | -3.2 / -3.2 | 23.4 / 23.4 | 10.6 / 10.6 | no | 0 |
| C2 | plane/stock | 8.2 [0.0, 31.4] | 8.2 [0.0, 31.4] | 8.2 [0.0, 31.4] | -5.3 / -5.3 | 23.7 / 23.7 | 11.4 / 11.4 | no | 0 |
| C3 | BL/w0.5 | 4.5 [1.1, 32.4] | 4.5 [1.1, 32.4] | 4.5 [1.1, 32.4] | -1.1 / -1.1 | 23.0 / 23.0 | 9.7 / 9.7 | yes | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 3.5 [1.7, 32.9] | 3.5 [1.7, 32.9] | 3.5 [1.7, 32.9] | -2.4 / -2.4 | 23.7 / 23.7 | 10.1 / 10.1 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 2.9 [0.5, 32.5] | 2.9 [0.5, 32.5] | 2.9 [0.5, 32.5] | -0.5 / -0.5 | 22.3 / 22.3 | 9.1 / 9.1 | yes | 0 |
| R0 | stock/stock | 3.3 [0.7, 33.3] | 3.3 [0.7, 33.3] | 3.3 [0.7, 33.3] | +2.6 / +2.6 | 22.3 / 22.3 | 9.1 / 9.1 | no | 0 |
| R1 | carve/stock | 3.3 [0.7, 33.3] | 3.3 [0.7, 33.3] | 3.3 [0.7, 33.3] | +2.6 / +2.6 | 22.3 / 22.3 | 9.1 / 9.1 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | +3.1 [-1.9, +5.6] | +3.1 [-1.9, +5.6] / +3.1 [-1.9, +5.6] |
| C1-C2 | -1.8 [-2.1, +0.6] | -1.8 [-2.1, +0.6] / -1.8 [-2.1, +0.6] |
| C2-R0 | +4.9 [-2.6, +7.4] | +4.9 [-2.6, +7.4] / +4.9 [-2.6, +7.4] |
| C3-C1 | -1.8 [-2.1, +0.6] | -1.8 [-2.1, +0.6] / -1.8 [-2.1, +0.6] |
| C4-C1 | -2.9 [-2.9, +1.1] | -2.9 [-2.9, +1.1] / -2.9 [-2.9, +1.1] |
| C5-C1 | -3.4 [-3.6, +1.8] | -3.4 [-3.6, +1.8] / -3.4 [-3.6, +1.8] |

## gt masks, rung P, capture T0, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 17.7 [13.6, 29.7] | 9.0 [2.6, 29.7] | 17.7 [1.5, 29.2] | +2.6 / -13.6 | 26.4 / 25.1 | 13.3 / 16.2 | no | 1 |
| C2 | plane/stock | 17.4 [13.1, 23.7] | 12.6 [1.2, 23.7] | 17.4 [3.3, 23.2] | -1.2 / -13.1 | 21.5 / 22.7 | 12.5 / 15.8 | no | 1 |
| C3 | BL/w0.5 | 14.0 [13.3, 36.1] | 6.5 [1.0, 36.1] | 14.0 [0.3, 35.5] | +6.5 / -13.3 | 31.6 / 29.6 | 14.7 / 16.8 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 19.2 [13.8, 29.2] | 10.0 [2.1, 29.0] | 19.2 [1.5, 29.2] | +2.1 / -13.8 | 27.0 / 25.4 | 13.8 / 16.7 | no | 1 |
| C5 | BS/only/d2m1/w0.75 | 14.4 [10.1, 27.3] | 8.0 [1.4, 25.8] | 14.4 [1.1, 27.3] | +1.4 / -10.1 | 25.1 / 23.3 | 12.3 / 14.0 | no | 1 |
| R0 | stock/stock | 14.9 [14.8, 49.7] | 14.8 [2.6, 49.7] | 14.9 [3.7, 49.0] | +14.8 / -3.7 | 42.5 / 39.0 | 20.7 / 19.1 | no | 0 |
| R1 | carve/stock | 14.9 [14.8, 49.7] | 14.8 [2.6, 49.7] | 14.9 [3.7, 49.0] | +14.8 / -3.7 | 42.5 / 39.0 | 20.7 / 19.1 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | +2.8 [-20.0, +2.9] | -5.8 [-20.0, +6.4] / +2.8 [-19.8, +14.0] |
| C1-C2 | +0.3 [-4.2, +6.0] | -3.6 [-3.6, +6.0] / +0.3 [-4.2, +6.0] |
| C2-R0 | +2.5 [-26.0, +7.1] | -2.2 [-26.0, +10.0] / +2.5 [-25.9, +18.2] |
| C3-C1 | -3.7 [-4.4, +6.3] | -2.5 [-3.7, +6.3] / -3.7 [-4.4, +6.3] |
| C4-C1 | +1.5 [-0.5, +2.5] | +1.0 [-0.7, +2.5] / +1.5 [-0.1, +1.5] |
| C5-C1 | -3.3 [-4.7, +2.5] | -1.1 [-3.9, +2.5] / -3.3 [-4.7, -0.4] |

## gt masks, rung NP, capture T2, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 7.2 [4.0, 8.1] | 7.2 [4.0, 8.1] | 7.2 [4.0, 8.1] | -7.2 / -7.2 | 7.9 / 7.9 | 6.6 / 6.6 | no | 0 |
| RO_plane | plane/stock | 10.1 [7.4, 19.6] | 10.1 [7.4, 19.6] | 10.1 [7.4, 19.6] | -8.1 / -8.1 | 17.6 / 17.6 | 12.0 / 12.0 | no | 2 |
| RO_BL075 | BL/w0.75 | 9.6 [7.1, 12.7] | 9.6 [7.1, 12.7] | 9.6 [7.1, 12.7] | -7.1 / -7.1 | 12.5 / 12.5 | 9.7 / 9.7 | no | 0 |

## gt masks, rung P, capture T2, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 14.4 [12.8, 36.5] | 7.8 [5.7, 27.2] | 14.4 [1.3, 36.5] | -5.7 / -14.4 | 21.4 / 30.4 | 12.1 / 15.5 | no | 0 |
| RO_plane | plane/stock | 14.2 [13.4, 26.9] | 14.2 [8.2, 21.6] | 13.3 [2.0, 26.9] | -8.2 / -13.3 | 18.7 / 25.5 | 14.4 / 13.6 | no | 1 |
| RO_BL075 | BL/w0.75 | 15.3 [13.8, 26.8] | 13.8 [7.8, 18.4] | 15.3 [0.5, 26.8] | -7.8 / -15.3 | 17.7 / 25.7 | 13.8 / 13.7 | no | 1 |

## gt masks, rung NP, capture T6, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 7.8 [6.1, 8.7] | 7.8 [6.1, 8.7] | 7.8 [6.1, 8.7] | -7.8 / -7.8 | 8.4 / 8.4 | 7.6 / 7.6 | no | 0 |
| RO_plane | plane/stock | 14.3 [6.0, 22.8] | 14.3 [6.0, 22.8] | 14.3 [6.0, 22.8] | -14.3 / -14.3 | 22.6 / 22.6 | 15.4 / 15.4 | no | 4 |
| RO_BL075 | BL/w0.75 | 12.6 [6.5, 19.3] | 12.6 [6.5, 19.3] | 12.6 [6.5, 19.3] | -12.6 / -12.6 | 19.2 / 19.2 | 13.5 / 13.5 | no | 4 |

## gt masks, rung P, capture T6, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 18.8 [8.3, 30.5] | 8.6 [6.5, 19.2] | 18.8 [2.0, 30.5] | -6.5 / -2.0 | 15.3 / 26.8 | 10.3 / 16.2 | no | 0 |
| RO_plane | plane/stock | 16.9 [12.5, 23.1] | 16.9 [12.5, 23.1] | 7.5 [4.4, 12.4] | -16.9 / -7.5 | 21.5 / 10.8 | 17.3 / 7.8 | no | 3 |
| RO_BL075 | BL/w0.75 | 15.8 [11.2, 19.2] | 15.8 [11.2, 19.2] | 5.5 [0.8, 11.8] | -11.4 / -5.5 | 18.3 / 9.7 | 14.9 / 5.7 | no | 2 |

## gt masks, rung NP, capture T0, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 6.9 [0.6, 31.9] | 6.9 [0.6, 31.9] | 6.9 [0.6, 31.9] | -1.3 / -1.3 | 25.5 / 25.5 | 11.6 / 11.6 | yes | 0 |
| C2 | plane/stock | 8.8 [0.0, 31.4] | 8.8 [0.0, 31.4] | 8.8 [0.0, 31.4] | -2.6 / -2.6 | 25.7 / 25.7 | 12.2 / 12.2 | no | 0 |
| C3 | BL/w0.5 | 5.2 [1.1, 32.4] | 5.2 [1.1, 32.4] | 5.2 [1.1, 32.4] | +0.1 / +0.1 | 25.4 / 25.4 | 10.9 / 10.9 | yes | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 6.1 [1.7, 32.9] | 6.1 [1.7, 32.9] | 6.1 [1.7, 32.9] | -0.4 / -0.4 | 26.0 / 26.0 | 11.7 / 11.7 | yes | 0 |
| C5 | BS/only/d2m1/w0.75 | 4.8 [0.5, 32.5] | 4.8 [0.5, 32.5] | 4.8 [0.5, 32.5] | +1.0 / +1.0 | 24.9 / 24.9 | 10.6 / 10.6 | yes | 0 |
| R0 | stock/stock | 4.5 [2.6, 33.3] | 4.5 [2.6, 33.3] | 4.5 [2.6, 33.3] | +2.9 / +2.9 | 25.0 / 25.0 | 11.2 / 11.2 | no | 0 |
| R1 | carve/stock | 4.5 [2.6, 33.3] | 4.5 [2.6, 33.3] | 4.5 [2.6, 33.3] | +2.9 / +2.9 | 25.0 / 25.0 | 11.2 / 11.2 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | +2.4 [-1.9, +4.9] | +2.4 [-1.9, +4.9] / +2.4 [-1.9, +4.9] |
| C1-C2 | -1.8 [-2.1, +0.6] | -1.8 [-2.1, +0.6] / -1.8 [-2.1, +0.6] |
| C2-R0 | +4.3 [-2.6, +6.5] | +4.3 [-2.6, +6.5] / +4.3 [-2.6, +6.5] |
| C3-C1 | -1.8 [-2.1, +0.6] | -1.8 [-2.1, +0.6] / -1.8 [-2.1, +0.6] |
| C4-C1 | -0.9 [-0.9, +1.1] | -0.9 [-0.9, +1.1] / -0.9 [-0.9, +1.1] |
| C5-C1 | -2.2 [-3.6, +1.8] | -2.2 [-3.6, +1.8] / -2.2 [-3.6, +1.8] |

## gt masks, rung P, capture T0, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 18.4 [13.6, 29.7] | 6.4 [2.6, 29.7] | 18.4 [13.6, 29.2] | -0.6 / -15.6 | 23.5 / 26.2 | 11.3 / 19.9 | no | 1 |
| C2 | plane/stock | 19.6 [13.1, 23.7] | 9.6 [1.2, 23.7] | 19.6 [13.1, 23.2] | -3.9 / -15.2 | 20.4 / 22.8 | 11.0 / 18.9 | no | 1 |
| C3 | BL/w0.5 | 17.4 [13.3, 36.1] | 5.9 [1.0, 36.1] | 17.4 [13.3, 35.5] | +2.7 / -13.7 | 27.2 / 31.1 | 12.2 / 20.9 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 19.5 [13.8, 29.2] | 6.8 [2.1, 29.0] | 19.5 [13.8, 29.2] | -0.8 / -16.5 | 23.3 / 26.4 | 11.2 / 20.5 | no | 1 |
| C5 | BS/only/d2m1/w0.75 | 15.8 [10.1, 27.3] | 5.1 [1.4, 25.8] | 15.8 [10.1, 27.3] | -0.4 / -12.3 | 20.4 / 24.3 | 9.4 / 17.3 | no | 1 |
| R0 | stock/stock | 19.4 [9.8, 49.7] | 9.8 [2.6, 49.7] | 19.4 [3.7, 49.0] | +9.8 / -9.3 | 39.2 / 41.5 | 18.0 / 22.9 | no | 0 |
| R1 | carve/stock | 19.4 [9.8, 49.7] | 9.8 [2.6, 49.7] | 19.4 [3.7, 49.0] | +9.8 / -9.3 | 39.2 / 41.5 | 18.0 / 22.9 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -1.0 [-20.0, +7.9] | -3.4 [-20.0, +6.4] / -1.0 [-19.8, +14.0] |
| C1-C2 | -1.3 [-4.2, +6.0] | -3.2 [-3.6, +6.0] / -1.3 [-4.2, +6.0] |
| C2-R0 | +0.2 [-26.0, +9.8] | -0.3 [-26.0, +10.0] / +0.2 [-25.9, +18.2] |
| C3-C1 | -1.0 [-4.4, +6.3] | -0.5 [-3.7, +6.3] / -1.0 [-4.4, +6.3] |
| C4-C1 | +1.1 [-0.5, +1.5] | +0.4 [-0.7, +1.0] / +1.1 [+0.0, +1.5] |
| C5-C1 | -2.6 [-4.7, -0.5]* | -1.3 [-3.9, -1.1] / -2.6 [-4.7, -0.5] |

## gt masks, rung NP, capture T2, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 7.4 [6.2, 8.1] | 7.4 [6.2, 8.1] | 7.4 [6.2, 8.1] | -7.4 / -7.4 | 8.0 / 8.0 | 7.3 / 7.3 | no | 0 |
| RO_plane | plane/stock | 12.3 [7.4, 19.6] | 12.3 [7.4, 19.6] | 12.3 [7.4, 19.6] | -8.8 / -8.8 | 18.1 / 18.1 | 12.9 / 12.9 | no | 2 |
| RO_BL075 | BL/w0.75 | 10.9 [7.1, 12.7] | 10.9 [7.1, 12.7] | 10.9 [7.1, 12.7] | -8.4 / -8.4 | 12.6 / 12.6 | 10.4 / 10.4 | no | 0 |

## gt masks, rung P, capture T2, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 17.8 [9.8, 36.5] | 7.3 [5.7, 12.8] | 17.8 [3.8, 36.5] | -6.2 / -17.8 | 11.3 / 31.9 | 8.3 / 19.0 | no | 0 |
| RO_plane | plane/stock | 18.3 [14.2, 26.9] | 14.3 [8.2, 21.6] | 18.3 [2.0, 26.9] | -11.3 / -18.3 | 19.4 / 25.8 | 14.6 / 16.4 | no | 1 |
| RO_BL075 | BL/w0.75 | 19.7 [13.0, 26.8] | 13.0 [7.8, 18.4] | 19.7 [0.5, 26.8] | -10.0 / -19.7 | 17.0 / 26.0 | 13.1 / 16.7 | no | 1 |

## gt masks, rung NP, capture T6, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 7.8 [6.1, 8.7] | 7.8 [6.1, 8.7] | 7.8 [6.1, 8.7] | -7.8 / -7.8 | 8.5 / 8.5 | 7.6 / 7.6 | no | 0 |
| RO_plane | plane/stock | 18.3 [11.5, 22.8] | 18.3 [11.5, 22.8] | 18.3 [11.5, 22.8] | -18.3 / -18.3 | 22.6 / 22.6 | 17.7 / 17.7 | no | 4 |
| RO_BL075 | BL/w0.75 | 15.9 [10.1, 19.3] | 15.9 [10.1, 19.3] | 15.9 [10.1, 19.3] | -15.9 / -15.9 | 19.3 / 19.3 | 15.3 / 15.3 | no | 4 |

## gt masks, rung P, capture T6, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 20.0 [8.3, 30.5] | 8.3 [6.5, 9.6] | 20.0 [8.3, 30.5] | -7.2 / +5.3 | 9.3 / 27.7 | 8.1 / 19.7 | no | 0 |
| RO_plane | plane/stock | 18.1 [12.5, 23.1] | 18.1 [12.5, 23.1] | 8.0 [6.0, 12.4] | -18.1 / -8.0 | 21.9 / 11.2 | 17.9 / 8.6 | no | 3 |
| RO_BL075 | BL/w0.75 | 14.2 [11.2, 19.2] | 14.2 [11.2, 19.2] | 6.1 [0.8, 11.8] | -14.2 / -6.1 | 18.5 / 10.3 | 14.7 / 6.2 | no | 2 |

## sam masks, rung B, capture T0, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.6 [2.7, 41.5] | 8.0 [1.7, 33.8] | 8.6 [1.9, 41.5] | +2.7 / -2.3 | 28.9 / 28.6 | 13.6 / 12.7 | no | 0 |
| C2 | plane/stock | 12.2 [6.3, 35.0] | 12.2 [0.7, 28.0] | 9.2 [3.7, 35.0] | -0.7 / -6.3 | 24.2 / 25.8 | 13.3 / 13.2 | no | 0 |
| C3 | BL/w0.5 | 6.3 [5.1, 48.3] | 6.3 [3.7, 39.8] | 5.1 [0.0, 48.3] | +6.3 / -0.0 | 33.7 / 32.7 | 15.7 / 12.9 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 9.7 [3.4, 41.9] | 9.1 [1.9, 33.4] | 9.7 [0.9, 41.9] | +2.5 / -3.4 | 29.6 / 29.1 | 14.2 / 13.2 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 8.0 [2.7, 39.3] | 8.0 [1.3, 29.7] | 7.0 [0.6, 39.3] | +1.3 / -2.7 | 26.6 / 27.4 | 12.9 / 11.9 | no | 0 |
| R0 | stock/stock | 16.7 [9.5, 62.8] | 16.7 [5.5, 52.7] | 9.5 [2.3, 62.8] | +16.7 / +3.8 | 44.0 / 42.0 | 23.9 / 17.8 | no | 0 |
| R1 | carve/stock | 16.7 [9.5, 62.8] | 16.7 [5.5, 52.7] | 9.5 [2.3, 62.8] | +16.7 / +3.8 | 44.0 / 42.0 | 23.9 / 17.8 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -8.1 [-21.4, -0.2]* | -8.7 [-18.9, +2.5] / -0.9 [-21.4, +6.4] |
| C1-C2 | -3.6 [-4.5, +6.5] | -4.1 [-5.5, +5.8] / -0.6 [-4.0, +6.5] |
| C2-R0 | -4.6 [-27.9, +2.7] | -4.6 [-24.7, +6.6] / -0.3 [-27.9, +9.7] |
| C3-C1 | -2.3 [-3.5, +6.8] | -1.7 [-4.3, +6.0] / -3.5 [-3.5, +6.8] |
| C4-C1 | +1.1 [+0.4, +2.6]* | +1.1 [-0.4, +2.6] / +1.1 [-0.9, +1.4] |
| C5-C1 | -0.6 [-2.1, +1.0] | -0.1 [-4.2, +1.8] / -1.6 [-2.2, +1.0] |

## sam masks, rung B, capture T2, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 17.0 [12.4, 53.3] | 12.4 [5.3, 29.7] | 17.0 [4.9, 53.3] | +12.4 / +12.9 | 22.9 / 49.7 | 13.3 / 26.5 | no | 0 |
| RO_plane | plane/stock | 19.3 [13.3, 25.4] | 13.3 [11.9, 18.5] | 19.3 [0.4, 25.4] | -11.9 / -4.1 | 17.3 / 24.0 | 14.4 / 14.2 | no | 2 |
| RO_BL075 | BL/w0.75 | 17.9 [11.4, 29.9] | 12.8 [6.4, 19.0] | 17.9 [0.7, 29.9] | -6.4 / +0.7 | 17.6 / 29.8 | 13.0 / 16.2 | no | 2 |

## sam masks, rung B, capture T6, population all (all items): 5 items, 5 scenes, 5 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 31.2 [21.2, 69.2] | 15.7 [7.1, 69.2] | 31.2 [3.1, 48.3] | -7.1 / -3.1 | 50.0 / 43.0 | 24.7 / 29.5 | no | 0 |
| RO_plane | plane/stock | 16.7 [16.1, 69.2] | 16.7 [16.1, 69.2] | 8.2 [3.1, 34.9] | -16.7 / -3.1 | 50.6 / 25.2 | 28.3 / 12.0 | no | 1 |
| RO_BL075 | BL/w0.75 | 17.7 [10.1, 73.7] | 17.7 [10.1, 73.7] | 15.8 [0.9, 33.7] | -16.5 / +0.9 | 51.8 / 27.0 | 27.4 / 15.4 | no | 1 |

## sam masks, rung B, capture T0, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 8.9 [2.7, 41.5] | 5.4 [1.7, 33.8] | 8.9 [2.3, 41.5] | +0.5 / -5.4 | 26.1 / 31.8 | 11.6 / 15.4 | no | 0 |
| C2 | plane/stock | 10.6 [6.3, 35.0] | 9.7 [0.7, 28.0] | 10.6 [6.3, 35.0] | -3.9 / -7.7 | 23.3 / 28.1 | 12.0 / 15.6 | no | 0 |
| C3 | BL/w0.5 | 7.2 [5.1, 48.3] | 5.2 [3.7, 39.8] | 7.2 [1.9, 48.3] | +5.2 / -1.6 | 29.8 / 36.6 | 13.5 / 16.2 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 9.8 [3.4, 41.9] | 5.8 [1.9, 33.4] | 9.8 [3.4, 41.9] | +0.3 / -6.5 | 26.1 / 32.3 | 11.7 / 16.2 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 8.3 [2.7, 39.3] | 5.8 [1.3, 29.7] | 8.3 [2.7, 39.3] | -1.1 / -4.9 | 23.1 / 30.4 | 10.6 / 14.7 | no | 0 |
| R0 | stock/stock | 15.3 [9.5, 62.8] | 15.3 [5.5, 52.7] | 10.2 [2.3, 62.8] | +15.3 / +6.5 | 41.9 / 47.2 | 22.2 / 21.4 | no | 0 |
| R1 | carve/stock | 15.3 [9.5, 62.8] | 15.3 [5.5, 52.7] | 10.2 [2.3, 62.8] | +15.3 / +6.5 | 41.9 / 47.2 | 22.2 / 21.4 | no | 0 |

Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):

| comparison | diff [95 %] | ip / v3b median difference |
|---|---|---|
| C1-R0 (primary) | -6.3 [-21.4, -0.2]* | -9.9 [-18.9, +2.5] / -1.2 [-21.4, +6.4] |
| C1-C2 | -1.6 [-3.7, +6.5] | -4.3 [-5.5, +5.8] / -1.6 [-4.0, +6.5] |
| C2-R0 | -4.7 [-27.9, +2.7] | -5.6 [-24.7, +6.6] / +0.4 [-27.9, +9.7] |
| C3-C1 | -1.7 [-3.5, +6.8] | -0.2 [-4.3, +6.0] / -1.7 [-3.5, +6.8] |
| C4-C1 | +0.9 [+0.4, +1.4]* | +0.4 [-0.4, +1.1] / +0.9 [+0.4, +1.4] |
| C5-C1 | -0.6 [-2.2, +1.0] | +0.4 [-4.2, +1.8] / -0.6 [-2.2, +1.0] |

## sam masks, rung B, capture T2, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 30.6 [10.9, 53.3] | 9.4 [5.3, 12.7] | 30.6 [4.9, 53.3] | +3.5 / +6.1 | 12.6 / 50.6 | 9.2 / 29.9 | no | 0 |
| RO_plane | plane/stock | 20.6 [13.1, 25.4] | 13.1 [11.9, 18.5] | 20.6 [4.1, 25.4] | -12.6 / -11.7 | 17.0 / 24.3 | 14.2 / 17.7 | no | 2 |
| RO_BL075 | BL/w0.75 | 23.8 [11.4, 29.9] | 12.1 [6.4, 15.6] | 23.8 [0.7, 29.9] | -8.9 / -8.6 | 14.8 / 29.8 | 11.5 / 19.5 | no | 2 |

## sam masks, rung B, capture T6, population ge20 (true volume at least 20.0 mL): 4 items, 4 scenes, 4 categories

Dropped for a missing F7 volume: 0; imputed with the stock volume: none.

| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|
| R0 | stock/stock | 33.1 [29.8, 69.2] | 13.0 [7.1, 69.2] | 33.1 [29.8, 48.3] | -11.4 / +0.7 | 53.2 / 44.3 | 25.6 / 36.0 | no | 0 |
| RO_plane | plane/stock | 19.7 [16.1, 69.2] | 19.7 [16.1, 69.2] | 9.4 [3.1, 34.9] | -19.7 / -3.8 | 55.2 / 27.6 | 31.2 / 14.2 | no | 1 |
| RO_BL075 | BL/w0.75 | 17.7 [10.1, 73.7] | 17.7 [10.1, 73.7] | 16.5 [9.5, 33.7] | -17.7 / -3.2 | 57.3 / 28.7 | 29.8 / 19.0 | no | 1 |

## Statements (A7 item 5)

* (a) C1, gt masks (target of 0.1), population all: score 8.5, upper end 41.6, signed median +4.7 / -2.0: **not met**
* (a) C1, gt masks (target of 0.1), population ge20: score 10.5, upper end 41.6, signed median +1.5 / -4.6: **not met**
* (a) C1, sam masks (the pipeline as it runs), population all: score 8.6, upper end 41.5, signed median +2.7 / -2.3: **not met**
* (a) C1, sam masks (the pipeline as it runs), population ge20: score 8.9, upper end 41.5, signed median +0.5 / -5.4: **not met**
* (b) C1 against the shipped gate, gt masks, population all (the primary statement): C1 - R0 = -8.1 [-21.2, -0.2]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, gt masks, population ge20 (the primary statement): C1 - R0 = -5.7 [-21.2, -0.2]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population all: C1 - R0 = -8.1 [-21.4, -0.2]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population ge20: C1 - R0 = -6.3 [-21.4, -0.2]: **holds: the interval of the score difference excludes 0 on the improving side**
* (c) C1 against C2, gt masks, population all: C1 - C2 = -0.6 [-3.6, +6.4]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, gt masks, population ge20: C1 - C2 = +0.8 [-1.5, +6.4]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population all: C1 - C2 = -3.6 [-4.5, +6.5]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population ge20: C1 - C2 = -1.6 [-3.7, +6.5]: **no statement (the interval of C1 - C2 includes 0)**
