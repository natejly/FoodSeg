# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p6p: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p6p | 122 | 15.6 [12.9, 19.4] | -0.9 [-3.2, 1.4] | 104 | 14.0 [11.3, 16.7] | -0.7 [-3.8, 0.6] | 61.2 [23.3, 97.3] | -3.7 [-28.9, 23.9] | 40 | 10.5 [5.1, 17.9] | -0.4 [-5.1, 2.1] | 3.3 [-4.5, 10.6] | 5.4 [0.8, 11.3] | 0.2 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p6p | 15.6 [12.9, 19.4] (n=122) | 19.0 [12.0, 26.2] (n=30) | 15.1 [11.6, 19.7] (n=92) | 13.4 [9.7, 19.6] (n=66) | 16.7 [13.5, 27.4] (n=56) | 13.3 [8.8, 19.9] (n=74) | 18.5 [15.1, 21.7] (n=48) | 23.6 [14.6, 31.5] (n=41) | 16.1 [12.2, 20.9] (n=40) | 11.6 [7.2, 17.1] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p6p | 14.0 [11.3, 16.7] (n=104) | 18.3 [11.8, 24.7] (n=26) | 13.1 [8.8, 16.2] (n=78) | 12.2 [8.7, 15.6] (n=59) | 15.0 [13.0, 27.4] (n=45) | 17.0 [3.1, 24.8] (n=10) | 13.6 [11.3, 16.7] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p6p | 61.2 [23.3, 97.3] (n=104) | 90.8 [22.8, 100.0] (n=26) | 56.9 [19.0, 94.7] (n=78) | 84.6 [25.0, 105.1] (n=10) | 56.9 [22.0, 96.0] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p6p | 95.3 (n=64) | 100.0 (n=9) |
