# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p4c: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p4c | 122 | 16.4 [13.0, 23.0] | -0.1 [-2.7, 4.1] | 104 | 15.3 [12.4, 23.0] | 0.6 [-1.5, 5.9] | 72.5 [30.5, 100.0] | 7.6 [-26.7, 34.6] | 40 | 12.9 [5.6, 23.4] | 2.0 [-3.6, 9.7] | 4.3 [-4.6, 12.1] | 4.8 [-2.4, 11.0] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p4c | 16.4 [13.0, 23.0] (n=122) | 17.9 [13.2, 29.2] (n=30) | 16.2 [12.1, 23.4] (n=92) | 13.3 [8.7, 19.0] (n=66) | 27.7 [15.1, 39.4] (n=56) | 15.5 [11.5, 26.2] (n=74) | 20.1 [13.3, 24.7] (n=48) | 23.8 [14.7, 35.0] (n=41) | 16.2 [12.9, 22.6] (n=40) | 13.2 [7.1, 22.3] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p4c | 15.3 [12.4, 23.0] (n=104) | 19.2 [13.2, 26.7] (n=26) | 14.7 [11.0, 22.9] (n=78) | 12.7 [8.6, 16.1] (n=59) | 25.5 [15.1, 43.3] (n=45) | 24.8 [7.1, 34.2] (n=10) | 14.9 [11.9, 22.3] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p4c | 72.5 [30.5, 100.0] (n=104) | 87.0 [13.2, 100.0] (n=26) | 62.2 [26.7, 100.0] (n=78) | 78.4 [28.9, 101.0] (n=10) | 65.2 [29.1, 100.0] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p4c | 81.2 (n=64) | 100.0 (n=9) |
