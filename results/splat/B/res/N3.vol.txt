# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; N3: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| N3 | 122 | 30.5 [26.1, 45.6] | 14.0 [8.0, 29.6] | 104 | 30.6 [26.0, 42.1] | 15.9 [10.7, 26.7] | 100.0 [93.2, 100.0] | 35.1 [0.0, 67.1] | 40 | 13.5 [10.7, 19.7] | 2.6 [-4.9, 8.3] | -17.1 [-24.4, -3.3] | 2.6 [-14.4, 9.3] | 2.1 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| N3 | 30.5 [26.1, 45.6] (n=122) | 29.1 [21.1, 45.6] (n=30) | 30.9 [22.4, 48.2] (n=92) | 23.2 [17.6, 32.2] (n=66) | 46.0 [28.1, 64.9] (n=56) | 28.0 [20.4, 52.9] (n=74) | 31.2 [26.8, 47.5] (n=48) | 45.6 [26.1, 77.9] (n=41) | 28.9 [26.0, 47.6] (n=40) | 25.1 [15.0, 41.8] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| N3 | 30.6 [26.0, 42.1] (n=104) | 33.9 [26.1, 60.0] (n=26) | 29.3 [21.0, 45.5] (n=78) | 26.0 [14.4, 34.8] (n=59) | 39.4 [29.3, 61.7] (n=45) | 33.6 [21.1, 72.7] (n=10) | 29.6 [25.4, 46.2] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| N3 | 100.0 [93.2, 100.0] (n=104) | 93.2 [42.8, 100.0] (n=26) | 100.0 [100.0, 100.0] (n=78) | 59.9 [32.6, 126.3] (n=10) | 100.0 [100.0, 100.0] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| N3 | 92.2 (n=64) | 100.0 (n=9) |
