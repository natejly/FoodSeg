# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p7x4: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p7x4 | 122 | 14.9 [11.8, 20.8] | -1.6 [-3.7, 0.4] | 104 | 14.4 [11.3, 20.5] | -0.3 [-2.2, 2.2] | 30.4 [18.8, 76.6] | -34.5 [-67.4, -3.6] | 40 | 11.2 [6.2, 19.9] | 0.3 [-3.3, 2.3] | 7.2 [0.6, 13.5] | 7.2 [1.1, 13.4] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p7x4 | 14.9 [11.8, 20.8] (n=122) | 18.4 [11.2, 30.0] (n=30) | 14.0 [9.2, 20.8] (n=92) | 12.8 [8.6, 19.3] (n=66) | 17.4 [11.3, 32.0] (n=56) | 13.2 [8.4, 19.6] (n=74) | 21.5 [13.4, 26.7] (n=48) | 23.5 [13.2, 31.9] (n=41) | 15.6 [11.8, 20.6] (n=40) | 10.2 [6.1, 22.0] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p7x4 | 14.4 [11.3, 20.5] (n=104) | 17.4 [10.2, 26.8] (n=26) | 13.8 [8.8, 20.6] (n=78) | 12.6 [8.2, 18.9] (n=59) | 17.0 [11.3, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 13.8 [11.0, 18.8] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p7x4 | 30.4 [18.8, 76.6] (n=104) | 29.5 [13.0, 100.0] (n=26) | 36.6 [15.8, 76.6] (n=78) | 56.6 [16.1, 100.0] (n=10) | 29.5 [15.8, 77.8] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p7x4 | 100.0 (n=64) | 100.0 (n=9) |
