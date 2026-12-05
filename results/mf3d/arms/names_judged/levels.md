Name levels, the five automatic arms (EASY-single DEV, n = 51 scored items in 22 food categories): the share of the 51 items whose given name is right on the right item at each level, with the 95 % category-clustered percentile bootstrap interval (B = 10000, seed 0, the scorer's own `boot1`).  A missed item is wrong at every level.  The two judge columns count a name as right when it is exact or the judge's relation is same, narrower or broader; the last column needs both judges (J1 = gpt-6-luna, J2 = gpt-6.2-sol).

| arm | items | categories | exact % | price level % | judge J1 % | judge J2 % | both judges accept % |
|---|---|---|---|---|---|---|---|
| BASE | 51 | 22 | 43.1 [25.5, 61.5] | 56.9 [38.8, 73.8] | 58.8 [40.9, 75.0] | 56.9 [38.8, 73.8] | 54.9 [37.7, 71.2] |
| CAP | 51 | 22 | 51.0 [32.1, 70.6] | 68.6 [52.0, 83.6] | 62.7 [45.1, 79.2] | 62.7 [43.5, 80.8] | 60.8 [42.3, 78.3] |
| SEG | 51 | 22 | 45.1 [28.0, 63.0] | 64.7 [46.0, 82.0] | 68.6 [52.1, 83.7] | 62.7 [45.5, 79.2] | 62.7 [45.5, 79.2] |
| FROZEN1 | 51 | 22 | 49.0 [30.4, 67.4] | 64.7 [46.0, 82.2] | 68.6 [52.0, 83.7] | 62.7 [45.5, 79.2] | 62.7 [45.5, 79.2] |
| NAM8 | 51 | 22 | 51.0 [32.1, 70.6] | 70.6 [54.4, 85.2] | 64.7 [47.3, 81.0] | 64.7 [45.6, 82.6] | 62.7 [44.2, 80.0] |

Items right per level (of 51): BASE 22 / 29 / 30 / 29 / 28; CAP 26 / 35 / 32 / 32 / 31; SEG 23 / 33 / 35 / 32 / 32; FROZEN1 25 / 33 / 35 / 32 / 32; NAM8 26 / 36 / 33 / 33 / 32 (exact / price / J1 / J2 / both).

Price level against "both judges accept" (items: both right / price only / judges only / neither): BASE 28 / 1 / 0 / 22; CAP 31 / 4 / 0 / 16; SEG 31 / 2 / 1 / 17; FROZEN1 31 / 2 / 1 / 17; NAM8 32 / 4 / 0 / 15.

The four oracle rows (GTM_T0, GTM_T2, ORN_T0, ORN_T2) carry the true name: 51 of 51 items at all five levels (checked, `checks.identity`).

Where the 51 items go (22 categories; the classes add up to 51 in every row).  `both accept, not exact` splits into pairs that both judges call `same` (a synonym or a spelling variant) and pairs with a narrower or broader name for at least one judge.

| arm | exact | both accept, not exact: same | both accept, not exact: narrower or broader | accepted by one judge only | rejected by both | missed | items |
|---|---|---|---|---|---|---|---|
| BASE | 22 | 0 | 6 | 3 | 20 | 0 | 51 |
| CAP | 26 | 0 | 5 | 2 | 18 | 0 | 51 |
| SEG | 23 | 1 | 8 | 3 | 16 | 0 | 51 |
| FROZEN1 | 25 | 0 | 7 | 3 | 16 | 0 | 51 |
| NAM8 | 26 | 0 | 6 | 2 | 17 | 0 | 51 |

FROZEN1: the name pairs that both judges reject (relation group or different for J1 and for J2; 16 of the 51 items, 15 pairs; items = the number of scenes with that pair):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 2 | melons | cheese block | different | different | 0 |
| 1 | chicken thighs | fritter | different | different | 0 |
| 1 | chicken thighs | yeast | different | different | 0 |
| 1 | edamame | green bean | different | different | 0 |
| 1 | mango | egg | different | different | 0 |
| 1 | melons | cheese cube | different | different | 0 |
| 1 | onion | luncheon slice | different | different | 0 |
| 1 | peach | jelly | different | different | 0 |
| 1 | peach | mango | different | different | 0 |
| 1 | pork chop | livers | different | different | 0 |
| 1 | pork chop | pork roast | different | different | 0 |
| 1 | sweet potato | potato | different | different | 1 |
| 1 | sweet potato | ripe plantain | different | different | 0 |
| 1 | tomato slice | stuffed tomato | different | different | 1 |
| 1 | yeast bread | biscuit | different | different | 0 |

FROZEN1: the pairs the judges split (one accepts, the other rejects; 3 items, 2 pairs; wrong at the level "both judges accept"):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 2 | chicken breast | fried chicken | narrower | different | 0 |
| 1 | chicken thighs | fried chicken chunks | broader | different | 0 |

FROZEN1: the names both judges accept although they are not exact (7 items, 7 pairs; right at the level "both judges accept", wrong at the exact level):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 1 | asparagus | asparagus spears | narrower | narrower | 1 |
| 1 | chicken breast | grilled chicken | broader | narrower | 0 |
| 1 | cucumber | cucumber sliced | narrower | narrower | 1 |
| 1 | kiwi | kiwi sliced | narrower | narrower | 1 |
| 1 | pork chop | pork | broader | broader | 1 |
| 1 | yeast bread | bread | broader | broader | 1 |
| 1 | yeast bread | bread slice | narrower | broader | 1 |
