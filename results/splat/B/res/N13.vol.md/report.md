# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; N13: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| N13 | 122 | 37.7 [26.4, 51.4] | 21.2 [9.8, 34.6] | 104 | 44.6 [28.1, 54.0] | 29.9 [14.9, 38.9] | 100.0 [99.8, 100.0] | 35.1 [0.0, 68.2] | 40 | 13.3 [9.6, 17.8] | 2.4 [-6.4, 9.8] | -4.6 [-13.5, 5.6] | 5.0 [-5.3, 18.7] | 4.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| N13 | 37.7 [26.4, 51.4] (n=122) | 43.8 [17.6, 82.0] (n=30) | 37.3 [26.4, 50.3] (n=92) | 26.6 [15.6, 42.9] (n=66) | 53.0 [37.1, 92.3] (n=56) | 37.3 [26.3, 52.4] (n=74) | 40.5 [17.5, 58.8] (n=48) | 77.0 [48.9, 98.2] (n=41) | 26.4 [13.8, 49.6] (n=40) | 25.0 [13.4, 44.6] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| N13 | 44.6 [28.1, 54.0] (n=104) | 53.0 [28.1, 97.0] (n=26) | 40.0 [24.3, 54.0] (n=78) | 36.9 [20.9, 53.4] (n=59) | 49.2 [31.1, 85.8] (n=45) | 37.0 [12.6, 135.9] (n=10) | 46.7 [28.1, 56.3] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| N13 | 100.0 [99.8, 100.0] (n=104) | 100.0 [28.1, 100.0] (n=26) | 100.0 [100.0, 100.0] (n=78) | 100.0 [33.1, 184.6] (n=10) | 100.0 [99.6, 100.0] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| N13 | 90.6 (n=64) | 100.0 (n=9) |
