# volseg

scenes with every arm: 40 (12 sparse pilot, 28 crowded); errors/missing per arm: P0: 0/0; p5: 0/0; reference arm = P0; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.5, 50.9.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 122 | 16.5 [13.0, 21.5] | ref | 104 | 14.7 [12.6, 19.4] | ref | 64.9 [31.6, 100.0] | ref | 40 | 10.9 [5.7, 19.5] | ref | 6.0 [-1.1, 12.6] | 7.8 [1.7, 13.4] | 0.0 |
| p5 | 122 | 42.4 [27.2, 53.5] | 26.0 [9.3, 37.2] | 104 | 31.2 [21.4, 48.1] | 16.5 [6.5, 33.5] | 100.0 [65.0, 100.0] | 35.1 [0.0, 61.5] | 40 | 18.6 [12.1, 26.5] | 7.7 [-0.7, 14.5] | -4.1 [-19.3, 6.2] | 4.5 [-0.5, 15.2] | 10.5 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 32 mL | size 32-51 | size > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 16.5 [13.0, 21.5] (n=122) | 19.5 [11.6, 29.1] (n=30) | 15.1 [12.2, 21.5] (n=92) | 13.5 [10.2, 19.4] (n=66) | 20.6 [13.9, 31.9] (n=56) | 13.8 [10.2, 20.8] (n=74) | 20.9 [15.0, 24.0] (n=48) | 23.6 [14.5, 31.9] (n=41) | 16.6 [12.4, 22.0] (n=40) | 13.0 [7.2, 19.7] (n=41) |
| p5 | 42.4 [27.2, 53.5] (n=122) | 35.9 [13.2, 63.3] (n=30) | 44.9 [27.4, 60.2] (n=92) | 29.2 [25.0, 47.8] (n=66) | 53.6 [35.9, 88.4] (n=56) | 30.1 [19.2, 58.4] (n=74) | 46.3 [31.3, 75.7] (n=48) | 51.8 [27.1, 84.6] (n=41) | 35.1 [12.6, 88.7] (n=40) | 36.1 [25.5, 54.5] (n=41) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0 | 14.7 [12.6, 19.4] (n=104) | 17.5 [10.2, 25.2] (n=26) | 13.8 [11.8, 19.4] (n=78) | 12.6 [8.3, 15.7] (n=59) | 17.8 [13.9, 34.8] (n=45) | 24.8 [7.2, 34.7] (n=10) | 14.6 [12.4, 18.5] (n=94) |
| p5 | 31.2 [21.4, 48.1] (n=104) | 26.7 [10.8, 76.0] (n=26) | 31.8 [23.8, 51.2] (n=78) | 23.8 [16.7, 38.4] (n=59) | 48.0 [27.4, 67.2] (n=45) | 37.5 [13.9, 80.4] (n=10) | 30.0 [20.6, 51.2] (n=94) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0 | 64.9 [31.6, 100.0] (n=104) | 60.9 [17.1, 100.0] (n=26) | 69.9 [25.1, 100.0] (n=78) | 62.5 [25.1, 100.0] (n=10) | 64.9 [25.4, 100.0] (n=94) |
| p5 | 100.0 [65.0, 100.0] (n=104) | 77.1 [17.3, 100.0] (n=26) | 100.0 [67.9, 100.0] (n=78) | 100.0 [32.2, 126.5] (n=10) | 100.0 [59.0, 100.0] (n=94) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0 | 95.3 (n=64) | 100.0 (n=9) |
| p5 | 95.3 (n=64) | 100.0 (n=9) |
