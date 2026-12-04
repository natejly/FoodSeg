# Part A (frozen) on nightgen scenes

frozen: {"A1": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}, "A2": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "lam_c": 0.5, "lam_o": 0.25, "lam_s": 0.0, "lam_v": 0.0, "tau_bg": null}, "A3": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}}


## nightgen val, recipe all: 12 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 40 | 67.5 [54.1, 83.3] | 31 | 25.1 [11.8, 70.9] | 43.1 | ref | 10.2 [0.0, 55.9] | 16.0 [7.6, 25.8] | 5.3 [2.2, 9.9] |
| H0 geometric Hungarian renaming (count stage alone) | 40 | 75.0 [58.5, 94.1] | 31 | 14.9 [7.6, 23.6] | 23.4 | -10.2 [-55.9, 0.0] | ref | 14.4 [6.9, 19.8] | 5.3 [2.2, 8.8] |
| H0 oracle identity (CEILING, uses GT) | 40 | 100.0 [100.0, 100.0] | 31 | 7.8 [4.6, 14.2] | 13.5 | -17.3 [-61.1, -2.8] | -7.1 [-15.1, 0.0] | 8.8 [5.9, 13.9] | 5.3 [2.2, 8.8] |
| A1 (heatmap evidence, frozen) | 40 | 100.0 [100.0, 100.0] | 31 | 7.8 [3.8, 14.2] | 13.4 | -17.3 [-61.1, -2.8] | -7.1 [-16.1, 0.0] | 8.8 [5.9, 13.9] | 5.3 [2.2, 8.8] |
| A2 (A1 + priors, frozen) | 40 | 92.5 [81.2, 100.0] | 31 | 13.7 [6.3, 14.9] | 15.9 | -11.4 [-57.6, -2.1] | -1.2 [-10.5, 0.0] | 9.7 [6.5, 14.9] | 5.3 [2.2, 8.8] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 67.5 [54.1, 83.3] (n=40) | n/a | n/a | n/a | n/a | 59.3 [45.8, 73.9] (n=27) | 84.6 [53.8, 100.0] (n=13) |
| H0 geometric Hungarian renaming (count stage alone) | 75.0 [58.5, 94.1] (n=40) | n/a | n/a | n/a | n/a | 70.4 [51.7, 91.7] (n=27) | 84.6 [53.8, 100.0] (n=13) |
| A1 (heatmap evidence, frozen) | 100.0 [100.0, 100.0] (n=40) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=27) | 100.0 [100.0, 100.0] (n=13) |
| A2 (A1 + priors, frozen) | 92.5 [81.2, 100.0] (n=40) | n/a | n/a | n/a | n/a | 88.9 [72.7, 100.0] (n=27) | 100.0 [100.0, 100.0] (n=13) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=40) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=27) | 100.0 [100.0, 100.0] (n=13) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 25.1 [11.8, 70.9] (n=31) | n/a | n/a | n/a | n/a | 70.9 [19.2, 93.3] (n=21) | 11.8 [2.7, 30.6] (n=10) |
| H0 geometric Hungarian renaming (count stage alone) | 14.9 [7.6, 23.6] (n=31) | n/a | n/a | n/a | n/a | 19.2 [7.8, 36.0] (n=21) | 11.8 [2.7, 30.6] (n=10) |
| A1 (heatmap evidence, frozen) | 7.8 [3.8, 14.2] (n=31) | n/a | n/a | n/a | n/a | 7.7 [3.4, 14.7] (n=21) | 11.3 [2.7, 15.4] (n=10) |
| A2 (A1 + priors, frozen) | 13.7 [6.3, 14.9] (n=31) | n/a | n/a | n/a | n/a | 13.9 [6.8, 20.2] (n=21) | 11.3 [2.7, 15.4] (n=10) |
| H0 oracle identity (CEILING, uses GT) | 7.8 [4.6, 14.2] (n=31) | n/a | n/a | n/a | n/a | 7.7 [5.4, 14.7] (n=21) | 11.3 [2.7, 15.4] (n=10) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -7.1 [-16.1, 0.0]; name accuracy paired delta of means (pp) 25.0 [5.9, 41.5]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -1.2 [-10.5, 0.0]; name accuracy paired delta of means (pp) 17.5 [-5.4, 35.9]

## nightgen val, recipe v1: 12 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 40 | 67.5 [54.1, 83.3] | 31 | 25.1 [11.8, 70.9] | 43.1 | ref | 10.2 [0.0, 55.9] | 16.0 [7.6, 25.8] | 5.3 [2.2, 9.9] |
| H0 geometric Hungarian renaming (count stage alone) | 40 | 75.0 [58.5, 94.1] | 31 | 14.9 [7.6, 23.6] | 23.4 | -10.2 [-55.9, 0.0] | ref | 14.4 [6.9, 19.8] | 5.3 [2.2, 8.8] |
| H0 oracle identity (CEILING, uses GT) | 40 | 100.0 [100.0, 100.0] | 31 | 7.8 [4.6, 14.2] | 13.5 | -17.3 [-61.1, -2.8] | -7.1 [-15.1, 0.0] | 8.8 [5.9, 13.9] | 5.3 [2.2, 8.8] |
| A1 (heatmap evidence, frozen) | 40 | 100.0 [100.0, 100.0] | 31 | 7.8 [3.8, 14.2] | 13.4 | -17.3 [-61.1, -2.8] | -7.1 [-16.1, 0.0] | 8.8 [5.9, 13.9] | 5.3 [2.2, 8.8] |
| A2 (A1 + priors, frozen) | 40 | 92.5 [81.2, 100.0] | 31 | 13.7 [6.3, 14.9] | 15.9 | -11.4 [-57.6, -2.1] | -1.2 [-10.5, 0.0] | 9.7 [6.5, 14.9] | 5.3 [2.2, 8.8] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -7.1 [-16.1, 0.0]; name accuracy paired delta of means (pp) 25.0 [5.9, 41.5]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -1.2 [-10.5, 0.0]; name accuracy paired delta of means (pp) 17.5 [-5.4, 35.9]

## nightgen held-out, recipe all: 11 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 31 | 41.9 [28.6, 56.0] | 24 | 100.0 [100.0, 100.0] | 86.6 | ref | 78.1 [49.2, 85.8] | 100.0 [54.2, 100.0] | 31.5 [11.6, 50.0] |
| H0 geometric Hungarian renaming (count stage alone) | 31 | 67.7 [44.4, 88.2] | 24 | 21.9 [14.2, 50.8] | 35.2 | -78.1 [-85.8, -49.2] | ref | 50.8 [22.6, 100.0] | 15.8 [8.9, 50.0] |
| H0 oracle identity (CEILING, uses GT) | 31 | 100.0 [100.0, 100.0] | 24 | 27.9 [16.2, 51.6] | 34.6 | -72.1 [-83.8, -48.4] | 6.0 [-13.9, 23.6] | 27.0 [16.2, 50.8] | 15.8 [8.9, 50.0] |
| A1 (heatmap evidence, frozen) | 31 | 83.9 [71.4, 96.3] | 24 | 18.0 [16.2, 39.7] | 31.5 | -82.0 [-83.8, -60.3] | -3.9 [-21.8, 4.0] | 31.7 [16.8, 66.0] | 15.8 [9.4, 50.0] |
| A2 (A1 + priors, frozen) | 31 | 77.4 [59.3, 92.9] | 24 | 19.6 [14.2, 40.0] | 34.0 | -80.4 [-85.8, -60.0] | -2.3 [-21.5, 10.0] | 40.0 [22.6, 88.2] | 15.8 [9.4, 50.0] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 41.9 [28.6, 56.0] (n=31) | n/a | n/a | n/a | n/a | 35.3 [21.7, 53.8] (n=17) | 50.0 [30.8, 62.5] (n=14) |
| H0 geometric Hungarian renaming (count stage alone) | 67.7 [44.4, 88.2] (n=31) | n/a | n/a | n/a | n/a | 82.4 [53.3, 100.0] (n=17) | 50.0 [15.4, 80.0] (n=14) |
| A1 (heatmap evidence, frozen) | 83.9 [71.4, 96.3] (n=31) | n/a | n/a | n/a | n/a | 88.2 [78.6, 100.0] (n=17) | 78.6 [53.3, 100.0] (n=14) |
| A2 (A1 + priors, frozen) | 77.4 [59.3, 92.9] (n=31) | n/a | n/a | n/a | n/a | 76.5 [55.6, 93.3] (n=17) | 78.6 [42.9, 100.0] (n=14) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=31) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=17) | 100.0 [100.0, 100.0] (n=14) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 100.0 [100.0, 100.0] (n=24) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=12) | 100.0 [100.0, 100.0] (n=12) |
| H0 geometric Hungarian renaming (count stage alone) | 21.9 [14.2, 50.8] (n=24) | n/a | n/a | n/a | n/a | 21.9 [13.4, 72.6] (n=12) | 22.7 [14.0, 45.8] (n=12) |
| A1 (heatmap evidence, frozen) | 18.0 [16.2, 39.7] (n=24) | n/a | n/a | n/a | n/a | 17.1 [13.4, 50.8] (n=12) | 28.5 [14.4, 40.0] (n=12) |
| A2 (A1 + priors, frozen) | 19.6 [14.2, 40.0] (n=24) | n/a | n/a | n/a | n/a | 17.6 [12.8, 50.8] (n=12) | 25.1 [14.0, 40.0] (n=12) |
| H0 oracle identity (CEILING, uses GT) | 27.9 [16.2, 51.6] (n=24) | n/a | n/a | n/a | n/a | 21.9 [16.8, 60.4] (n=12) | 34.5 [16.2, 52.4] (n=12) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -3.9 [-21.8, 4.0]; name accuracy paired delta of means (pp) 16.1 [-10.8, 46.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -2.3 [-21.5, 10.0]; name accuracy paired delta of means (pp) 9.7 [-15.4, 37.1]

## nightgen held-out, recipe v1: 11 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 31 | 41.9 [28.6, 56.0] | 24 | 100.0 [100.0, 100.0] | 86.6 | ref | 78.1 [49.2, 85.8] | 100.0 [54.2, 100.0] | 31.5 [11.6, 50.0] |
| H0 geometric Hungarian renaming (count stage alone) | 31 | 67.7 [44.4, 88.2] | 24 | 21.9 [14.2, 50.8] | 35.2 | -78.1 [-85.8, -49.2] | ref | 50.8 [22.6, 100.0] | 15.8 [8.9, 50.0] |
| H0 oracle identity (CEILING, uses GT) | 31 | 100.0 [100.0, 100.0] | 24 | 27.9 [16.2, 51.6] | 34.6 | -72.1 [-83.8, -48.4] | 6.0 [-13.9, 23.6] | 27.0 [16.2, 50.8] | 15.8 [8.9, 50.0] |
| A1 (heatmap evidence, frozen) | 31 | 83.9 [71.4, 96.3] | 24 | 18.0 [16.2, 39.7] | 31.5 | -82.0 [-83.8, -60.3] | -3.9 [-21.8, 4.0] | 31.7 [16.8, 66.0] | 15.8 [9.4, 50.0] |
| A2 (A1 + priors, frozen) | 31 | 77.4 [59.3, 92.9] | 24 | 19.6 [14.2, 40.0] | 34.0 | -80.4 [-85.8, -60.0] | -2.3 [-21.5, 10.0] | 40.0 [22.6, 88.2] | 15.8 [9.4, 50.0] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -3.9 [-21.8, 4.0]; name accuracy paired delta of means (pp) 16.1 [-10.8, 46.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -2.3 [-21.5, 10.0]; name accuracy paired delta of means (pp) 9.7 [-15.4, 37.1]
