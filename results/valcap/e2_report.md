# E2_near_plane at the level of the table objects (validation set, T2 captures)

* 107 scenes, 94 table objects (distractors): 39 tall (highest sample >= 5 cm), 55 flat; a flat object decided a failure in 0 scenes
* the 8 low camera centres of all scenes: distance from the dish axis min 0.257, p10 0.291, median 0.313, max 0.414 (n 856) m; height above the table min 0.082, p10 0.102, median 0.123, max 0.189 (n 856) m
* tall objects that decided a failure: closest approach of a low camera centre (3-D) min 0.033, p10 0.036, median 0.053, max 0.064 (n 13) m; horizontal min 0.007, p10 0.032, median 0.045, max 0.064 (n 13) m; camera height minus object top min -0.132, p10 -0.088, median 0.011, max 0.038 (n 13) m
* tall objects that did NOT decide a failure: closest approach (3-D) min 0.029, p10 0.053, median 0.072, max 0.136 (n 26) m; horizontal min 0.009, p10 0.038, median 0.064, max 0.125 (n 26) m
* scenes by number of tall objects {'0': 78, '1': 19, '2': 10} (key 2 = two or more); of the E2-failed scenes {'0': 0, '1': 8, '2': 4}

## By kind (all objects)

| kind | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| board | 4 | 0 | 1 |
| bottle | 9 | 2 | 9 |
| chopsticks | 2 | 0 | 0 |
| fork | 8 | 0 | 0 |
| glass | 11 | 5 | 11 |
| knife | 9 | 0 | 0 |
| mug | 12 | 5 | 10 |
| napkin | 10 | 0 | 0 |
| phone | 8 | 0 | 0 |
| plate2 | 4 | 0 | 0 |
| shaker | 7 | 1 | 6 |
| spoon | 10 | 0 | 0 |

## Tall objects by distance of the footprint centre from the dish axis (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.20-0.25 | 9 | 5 | 9 |
| 0.25-0.30 | 16 | 6 | 15 |
| 0.30-0.35 | 10 | 2 | 9 |
| 0.35-0.40 | 4 | 0 | 3 |

## Tall objects by closest approach of a low camera centre, 3-D (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.00-0.06 | 15 | 9 | 15 |
| 0.06-0.10 | 21 | 4 | 21 |
| 0.10-0.15 | 3 | 0 | 0 |

## Flat objects by closest approach of a low camera centre, 3-D (m)

| bin | n | decided an E2 failure | closest approach < 0.10 m |
|---|---|---|---|
| 0.06-0.10 | 1 | 0 | 1 |
| 0.10-0.15 | 44 | 0 | 0 |
| 0.15-0.25 | 10 | 0 | 0 |
