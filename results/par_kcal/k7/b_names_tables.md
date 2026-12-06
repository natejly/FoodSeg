## Table N1 (version 2, after the look): where the chain's names go in the table of version 2, the five reference arms, the 51 DEV items

Each chain name is resolved against the 55 rows of the table of version 2 by step (a) alone (equality of the normalised strings) and by steps (a) + (c) (describing words, with the guard). `true row` = the row of the item's true category; `another row` = a row of a different category; `no row` = the shipped rule would price it. The last three columns are MAIN's own levels from its file `names_judged/levels.md` (items of 51, with MAIN's percentage and interval). Names only: no weight enters.

| arm | items | (a): true row | (a): another row | (a): no row | (a)+(c): true row | (a)+(c): another row | (a)+(c): no row | guard blocked | MAIN: exact | MAIN: price level | MAIN: both judges accept |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 51 | 21 (41.2 %) | 5 (9.8 %) | 25 (49.0 %) | 22 (43.1 %) | 7 (13.7 %) | 22 (43.1 %) | 0 | 22 (43.1 [25.5, 61.5]) | 29 (56.9 [38.8, 73.8]) | 28 (54.9 [37.7, 71.2]) |
| CAP | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 35 (68.6 [52.0, 83.6]) | 31 (60.8 [42.3, 78.3]) |
| SEG | 51 | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 0 | 23 (45.1 [28.0, 63.0]) | 33 (64.7 [46.0, 82.0]) | 32 (62.7 [45.5, 79.2]) |
| FROZEN1 | 51 | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 0 | 25 (49.0 [30.4, 67.4]) | 33 (64.7 [46.0, 82.2]) | 32 (62.7 [45.5, 79.2]) |
| NAM8 | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 36 (70.6 [54.4, 85.2]) | 32 (62.7 [44.2, 80.0]) |
| all five arms | 255 | 113 (44.3 %) | 23 (9.0 %) | 119 (46.7 %) | 114 (44.7 %) | 31 (12.2 %) | 110 (43.1 %) | 0 |  |  |  |

Step (c) changes the answer for 9 of 255 names (arm and item counted separately): 1 go to the row of the true category and 8 to a row of another category.

## Table N2 (version 2, after the look): every name that step (c) resolves, and every name the guard blocked

One line per distinct pair (true category, chain name); `items` = how many of the 255 items (five arms times 51) carry it, by arm in the order BASE / CAP / SEG / FROZEN1 / NAM8. `J1` and `J2` = MAIN's two judges on that pair (from `pair_verdicts.tsv`; empty = the pair is exact or was not judged).

Names resolved by step (c):

| name given | normalised | row (category) | true category | right or wrong | items | by arm | J1 | J2 |
|---|---|---|---|---|---|---|---|---|
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | chicken breast | right | 1 | 1 / 0 / 0 / 0 / 0 | narrower | narrower |
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | pork chop | wrong | 4 | 0 / 2 / 0 / 0 / 2 | different | different |
| `roasted sweet potato` | `roasted sweet potato` | Sweet Potato | pork chop | wrong | 1 | 1 / 0 / 0 / 0 / 0 | different | different |
| `grilled tomato` | `grilled tomato` | Tomato | tomato slice | wrong | 3 | 1 / 1 / 0 / 0 / 1 | different | narrower |

Names the guard blocked (step (b) or (c) found a row, but the shipped rule gives the name another kind than the row's own name):

No name was blocked by the guard.

For the reading, the names that reach a row of ANOTHER category under step (a) alone (the chain named another food that has a row):

| name given | row (category) | true category | items | by arm |
|---|---|---|---|---|
| `green bean` | Green_Bean | edamame | 5 | 1 / 1 / 1 / 1 / 1 |
| `cucumber` | Cucumber | green bean | 3 | 1 / 1 / 0 / 0 / 1 |
| `egg` | Egg | mango | 2 | 0 / 0 / 1 / 1 / 0 |
| `cake` | Cake | melons | 2 | 0 / 1 / 0 / 0 / 1 |
| `mango` | Mango | peach | 4 | 0 / 1 / 1 / 1 / 1 |
| `mango` | Mango | sweet potato | 1 | 1 / 0 / 0 / 0 / 0 |
| `tomato` | Tomato | tomato slice | 6 | 2 / 2 / 0 / 0 / 2 |

## Rule of item 2 of the freeze text (version 2, after the look): the outcome

Names that step (a) does not resolve: 119 items (54 distinct pairs). Of them step (c) sends 1 items (1 pairs) to the row of the true category and 8 items (3 pairs) to a row of another category; the guard blocked 0 items. Outcome: step (c) REMOVED: it sends more names to the row of another category than to the row of the true category. Steps in force: a, b.

