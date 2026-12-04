# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p6: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p6 | 122 | 15.2 [13.1, 19.8] | -1.3 [-4.0, 1.2] | 104 | 14.6 [11.9, 17.1] | -0.1 [-3.5, 1.2] | 34.1 [17.1, 89.4] | -30.8 [-55.4, -0.5] | 40 | 8.9 [5.0, 15.9] | -2.0 [-6.8, 1.6] | 3.6 [-4.0, 11.5] | 4.8 [-1.0, 11.6] | 0.2 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p6 | 15.2 [13.1, 19.8] (n=122) | 20.3 [12.2, 26.6] (n=30) | 15.0 [11.6, 19.5] (n=92) | 14.4 [11.0, 19.0] (n=66) | 17.7 [13.1, 31.2] (n=56) | 13.9 [9.4, 19.8] (n=74) | 17.7 [15.0, 21.7] (n=48) | 24.1 [14.6, 31.5] (n=41) | 15.6 [13.1, 20.5] (n=40) | 12.0 [7.3, 15.0] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p6 | 14.6 [11.9, 17.1] (n=104) | 18.2 [12.2, 25.1] (n=26) | 14.1 [9.4, 16.1] (n=78) | 13.8 [10.5, 15.8] (n=59) | 15.0 [11.1, 27.7] (n=45) | 18.8 [4.6, 25.4] (n=10) | 14.3 [11.8, 16.1] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p6 | 34.1 [17.1, 89.4] (n=104) | 34.2 [13.0, 100.0] (n=26) | 34.1 [15.0, 88.8] (n=78) | 86.2 [4.9, 105.1] (n=10) | 29.5 [16.1, 89.4] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p6 | 95.3 (n=64) | 100.0 (n=9) |
