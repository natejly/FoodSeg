# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p3r1: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p3r1 | 122 | 15.3 [11.9, 21.5] | -1.2 [-3.2, 1.9] | 104 | 14.9 [11.2, 21.2] | 0.3 [-2.0, 3.7] | 33.9 [20.2, 88.7] | -31.0 [-61.0, -0.2] | 40 | 11.1 [5.4, 20.1] | 0.2 [-3.0, 2.3] | 7.1 [0.3, 14.2] | 7.1 [1.3, 15.0] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p3r1 | 15.3 [11.9, 21.5] (n=122) | 19.8 [11.2, 29.7] (n=30) | 14.7 [9.1, 22.3] (n=92) | 13.0 [8.7, 19.3] (n=66) | 19.8 [11.2, 33.5] (n=56) | 13.5 [8.1, 20.1] (n=74) | 21.5 [13.4, 25.8] (n=48) | 23.6 [14.0, 33.5] (n=41) | 15.8 [11.5, 20.1] (n=40) | 10.5 [6.4, 22.0] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p3r1 | 14.9 [11.2, 21.2] (n=104) | 19.1 [10.5, 27.0] (n=26) | 14.3 [8.9, 21.6] (n=78) | 12.9 [8.7, 19.0] (n=59) | 20.0 [11.2, 37.7] (n=45) | 24.8 [7.1, 35.0] (n=10) | 14.3 [11.0, 20.2] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p3r1 | 33.9 [20.2, 88.7] (n=104) | 30.1 [13.1, 100.0] (n=26) | 37.0 [19.2, 88.7] (n=78) | 81.4 [25.1, 101.1] (n=10) | 30.1 [17.7, 89.5] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p3r1 | 100.0 (n=64) | 100.0 (n=9) |
