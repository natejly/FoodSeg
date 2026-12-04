# volseg

scenes with every arm: 29 (0 sparse pilot, 29 crowded); errors/missing per arm: P0T: 0/0; caT: 0/0; reference arm = P0T; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.0, 44.2.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0T | 101 | 11.3 [7.0, 15.7] | ref | 84 | 12.9 [9.2, 17.6] | ref | 88.9 [37.6, 100.0] | ref | 29 | 9.4 [6.5, 14.0] | ref | 4.3 [0.0, 6.7] | 6.0 [1.0, 13.9] | 0.0 |
| caT | 101 | 11.7 [7.7, 16.7] | 0.4 [-1.4, 3.5] | 84 | 14.1 [9.6, 17.4] | 1.2 [-2.1, 4.6] | 16.3 [12.5, 29.7] | -72.6 [-85.1, -20.8] | 29 | 9.5 [4.2, 18.0] | 0.1 [-2.8, 6.4] | 6.2 [2.5, 13.7] | 8.2 [2.3, 15.7] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 31 mL | size 31-44 | size > 44 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0T | 11.3 [7.0, 15.7] (n=101) | n/a | 11.3 [7.0, 15.7] (n=101) | 9.4 [5.6, 16.1] (n=57) | 12.7 [8.3, 29.1] (n=44) | 12.7 [8.1, 18.0] (n=72) | 7.3 [6.2, 17.0] (n=29) | 17.7 [10.0, 35.1] (n=34) | 13.4 [6.8, 17.3] (n=33) | 5.7 [3.9, 13.9] (n=34) |
| caT | 11.7 [7.7, 16.7] (n=101) | n/a | 11.7 [7.7, 16.7] (n=101) | 11.0 [6.2, 17.0] (n=57) | 12.2 [7.5, 27.9] (n=44) | 13.8 [8.9, 17.4] (n=72) | 7.2 [6.2, 23.9] (n=29) | 17.7 [10.0, 35.0] (n=34) | 11.0 [6.4, 16.6] (n=33) | 8.0 [4.0, 16.9] (n=34) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| P0T | 12.9 [9.2, 17.6] (n=84) | n/a | 12.9 [9.2, 17.6] (n=84) | 13.3 [7.1, 16.1] (n=47) | 12.5 [7.2, 35.4] (n=37) | 6.5 [4.5, 11.5] (n=11) | 14.9 [10.0, 19.0] (n=73) |
| caT | 14.1 [9.6, 17.4] (n=84) | n/a | 14.1 [9.6, 17.4] (n=84) | 13.9 [6.8, 17.2] (n=47) | 14.4 [8.9, 29.8] (n=37) | 6.5 [4.5, 11.3] (n=11) | 15.0 [11.3, 19.5] (n=73) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| P0T | 88.9 [37.6, 100.0] (n=84) | n/a | 88.9 [37.6, 100.0] (n=84) | 53.0 [31.7, 97.4] (n=11) | 89.0 [36.3, 100.0] (n=73) |
| caT | 16.3 [12.5, 29.7] (n=84) | n/a | 16.3 [12.5, 29.7] (n=84) | 5.5 [4.4, 11.3] (n=11) | 17.4 [14.6, 31.3] (n=73) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| P0T | 100.0 (n=72) | 100.0 (n=7) |
| caT | 100.0 (n=72) | 100.0 (n=7) |
