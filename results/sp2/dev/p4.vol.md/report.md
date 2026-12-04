# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p4: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p4 | 122 | 17.0 [13.5, 22.9] | 0.6 [-1.0, 4.2] | 104 | 15.5 [12.9, 21.7] | 0.9 [-0.7, 3.8] | 48.3 [23.9, 94.7] | -16.6 [-43.3, 0.1] | 40 | 11.0 [5.0, 20.5] | 0.1 [-5.7, 8.0] | 2.9 [-6.1, 11.2] | 4.4 [-5.2, 11.5] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p4 | 17.0 [13.5, 22.9] (n=122) | 22.3 [12.7, 30.7] (n=30) | 15.9 [12.0, 22.6] (n=92) | 13.6 [8.9, 19.3] (n=66) | 25.9 [15.6, 35.0] (n=56) | 15.4 [11.2, 24.8] (n=74) | 21.9 [14.8, 26.7] (n=48) | 23.7 [14.4, 34.4] (n=41) | 17.0 [13.5, 24.8] (n=40) | 12.7 [7.3, 19.6] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p4 | 15.5 [12.9, 21.7] (n=104) | 19.4 [12.7, 29.2] (n=26) | 15.0 [11.6, 20.5] (n=78) | 12.9 [8.1, 15.8] (n=59) | 25.3 [15.6, 40.0] (n=45) | 24.8 [7.1, 29.8] (n=10) | 15.2 [12.7, 19.6] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p4 | 48.3 [23.9, 94.7] (n=104) | 54.8 [17.0, 100.0] (n=26) | 46.0 [19.1, 94.7] (n=78) | 58.2 [28.7, 100.0] (n=10) | 46.0 [19.6, 95.8] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p4 | 89.1 (n=64) | 100.0 (n=9) |
