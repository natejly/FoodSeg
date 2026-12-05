# E2_near_plane at the level of the table objects (train set, T2 captures)

* 127 scenes, 110 table objects (distractors): 29 tall (highest sample >= 5 cm), 81 flat; a flat object decided a failure in 0 scenes
* the 8 low camera centres of all scenes: distance from the dish axis min 0.274, p10 0.297, median 0.320, max 0.443 (n 1016) m; height above the table min 0.072, p10 0.105, median 0.128, max 0.212 (n 1016) m
* tall objects that decided a failure: closest approach of a low camera centre (3-D) min 0.021, p10 0.021, median 0.060, max 0.072 (n 8) m; horizontal min 0.021, p10 0.021, median 0.056, max 0.066 (n 8) m; camera height minus object top min -0.005, p10 -0.005, median 0.011, max 0.025 (n 8) m
* tall objects that did NOT decide a failure: closest approach (3-D) min 0.047, p10 0.050, median 0.077, max 0.297 (n 21) m; horizontal min 0.000, p10 0.002, median 0.068, max 0.297 (n 21) m
* scenes by number of tall objects {'0': 103, '1': 19, '2': 5} (key 2 = two or more); of the E2-failed scenes {'0': 0, '1': 5, '2': 3}

## By kind (all objects)

| kind | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| board | 7 | 0 | 3 |
| bottle | 5 | 0 | 4 |
| chopsticks | 4 | 0 | 1 |
| fork | 14 | 0 | 0 |
| glass | 9 | 5 | 8 |
| knife | 18 | 0 | 0 |
| mug | 7 | 2 | 7 |
| napkin | 12 | 0 | 2 |
| phone | 12 | 0 | 0 |
| plate2 | 2 | 0 | 0 |
| shaker | 8 | 1 | 6 |
| spoon | 12 | 0 | 0 |

## Tall objects by distance of the footprint centre from the dish axis (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.00-0.20 | 1 | 0 | 1 |
| 0.20-0.25 | 6 | 2 | 5 |
| 0.25-0.30 | 13 | 6 | 11 |
| 0.30-0.35 | 8 | 0 | 7 |
| 0.35-0.40 | 1 | 0 | 1 |

## Tall objects by closest approach of a low camera centre, 3-D (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.00-0.06 | 10 | 5 | 10 |
| 0.06-0.10 | 15 | 3 | 15 |
| 0.10-0.15 | 3 | 0 | 0 |
| >=0.25 | 1 | 0 | 0 |

## Flat objects by closest approach of a low camera centre, 3-D (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.06-0.10 | 6 | 0 | 6 |
| 0.10-0.15 | 57 | 0 | 0 |
| 0.15-0.25 | 17 | 0 | 0 |
| >=0.25 | 1 | 0 | 0 |
