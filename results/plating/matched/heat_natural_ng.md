# Part A (frozen) on nightgen scenes

frozen: {"A1": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}, "A2": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "lam_c": 0.5, "lam_o": 0.25, "lam_s": 0.0, "lam_v": 0.0, "tau_bg": null}, "A3": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}}


## nightgen val, recipe all: 28 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 92 | 60.9 [47.9, 73.6] | 75 | 19.5 [13.6, 43.7] | 40.2 | ref | 5.8 [0.3, 25.5] | 25.3 [16.1, 100.0] | 13.0 [7.4, 17.2] |
| H0 geometric Hungarian renaming (count stage alone) | 92 | 65.2 [50.6, 79.3] | 75 | 13.7 [10.1, 17.5] | 21.5 | -5.8 [-25.5, -0.3] | ref | 21.1 [13.8, 53.0] | 11.9 [5.7, 14.5] |
| H0 oracle identity (CEILING, uses GT) | 92 | 100.0 [100.0, 100.0] | 75 | 11.3 [8.3, 13.8] | 16.4 | -8.2 [-29.4, -1.9] | -2.4 [-4.9, 0.0] | 12.7 [9.9, 15.5] | 11.9 [5.7, 14.5] |
| A1 (heatmap evidence, frozen) | 92 | 98.9 [96.8, 100.0] | 75 | 12.4 [9.5, 14.7] | 17.0 | -7.1 [-28.6, -1.1] | -1.3 [-4.6, 1.2] | 13.3 [10.3, 15.5] | 11.9 [5.7, 14.5] |
| A2 (A1 + priors, frozen) | 92 | 95.7 [89.4, 100.0] | 75 | 13.1 [9.5, 15.1] | 17.9 | -6.4 [-27.8, -1.0] | -0.6 [-3.9, 1.3] | 13.6 [10.6, 15.9] | 11.9 [5.7, 14.5] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 60.9 [47.9, 73.6] (n=92) | n/a | n/a | n/a | n/a | 53.3 [37.7, 68.2] (n=60) | 75.0 [57.1, 91.4] (n=32) |
| H0 geometric Hungarian renaming (count stage alone) | 65.2 [50.6, 79.3] (n=92) | n/a | n/a | n/a | n/a | 60.0 [41.9, 78.2] (n=60) | 75.0 [53.3, 93.8] (n=32) |
| A1 (heatmap evidence, frozen) | 98.9 [96.8, 100.0] (n=92) | n/a | n/a | n/a | n/a | 98.3 [95.2, 100.0] (n=60) | 100.0 [100.0, 100.0] (n=32) |
| A2 (A1 + priors, frozen) | 95.7 [89.4, 100.0] (n=92) | n/a | n/a | n/a | n/a | 96.7 [90.3, 100.0] (n=60) | 93.8 [80.6, 100.0] (n=32) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=92) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=60) | 100.0 [100.0, 100.0] (n=32) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 19.5 [13.6, 43.7] (n=75) | n/a | n/a | n/a | n/a | 26.0 [13.7, 59.9] (n=49) | 15.0 [10.2, 24.9] (n=26) |
| H0 geometric Hungarian renaming (count stage alone) | 13.7 [10.1, 17.5] (n=75) | n/a | n/a | n/a | n/a | 13.6 [8.9, 17.5] (n=49) | 13.9 [10.1, 20.1] (n=26) |
| A1 (heatmap evidence, frozen) | 12.4 [9.5, 14.7] (n=75) | n/a | n/a | n/a | n/a | 10.8 [7.6, 14.7] (n=49) | 13.9 [6.2, 20.6] (n=26) |
| A2 (A1 + priors, frozen) | 13.1 [9.5, 15.1] (n=75) | n/a | n/a | n/a | n/a | 11.3 [8.3, 14.7] (n=49) | 13.9 [6.2, 24.9] (n=26) |
| H0 oracle identity (CEILING, uses GT) | 11.3 [8.3, 13.8] (n=75) | n/a | n/a | n/a | n/a | 10.6 [7.5, 13.6] (n=49) | 13.9 [6.2, 20.6] (n=26) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.3 [-4.6, 1.2]; name accuracy paired delta of means (pp) 33.7 [20.6, 47.1]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -0.6 [-3.9, 1.3]; name accuracy paired delta of means (pp) 30.4 [15.6, 44.2]

## nightgen val, recipe v1: 28 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 92 | 60.9 [47.9, 73.6] | 75 | 19.5 [13.6, 43.7] | 40.2 | ref | 5.8 [0.3, 25.5] | 25.3 [16.1, 100.0] | 13.0 [7.4, 17.2] |
| H0 geometric Hungarian renaming (count stage alone) | 92 | 65.2 [50.6, 79.3] | 75 | 13.7 [10.1, 17.5] | 21.5 | -5.8 [-25.5, -0.3] | ref | 21.1 [13.8, 53.0] | 11.9 [5.7, 14.5] |
| H0 oracle identity (CEILING, uses GT) | 92 | 100.0 [100.0, 100.0] | 75 | 11.3 [8.3, 13.8] | 16.4 | -8.2 [-29.4, -1.9] | -2.4 [-4.9, 0.0] | 12.7 [9.9, 15.5] | 11.9 [5.7, 14.5] |
| A1 (heatmap evidence, frozen) | 92 | 98.9 [96.8, 100.0] | 75 | 12.4 [9.5, 14.7] | 17.0 | -7.1 [-28.6, -1.1] | -1.3 [-4.6, 1.2] | 13.3 [10.3, 15.5] | 11.9 [5.7, 14.5] |
| A2 (A1 + priors, frozen) | 92 | 95.7 [89.4, 100.0] | 75 | 13.1 [9.5, 15.1] | 17.9 | -6.4 [-27.8, -1.0] | -0.6 [-3.9, 1.3] | 13.6 [10.6, 15.9] | 11.9 [5.7, 14.5] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.3 [-4.6, 1.2]; name accuracy paired delta of means (pp) 33.7 [20.6, 47.1]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -0.6 [-3.9, 1.3]; name accuracy paired delta of means (pp) 30.4 [15.6, 44.2]

## nightgen held-out, recipe all: 25 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 69 | 44.9 [35.9, 54.2] | 55 | 100.0 [100.0, 100.0] | 86.3 | ref | 66.7 [51.0, 82.9] | 100.0 [61.3, 100.0] | 34.3 [18.4, 44.8] |
| H0 geometric Hungarian renaming (count stage alone) | 69 | 79.7 [67.2, 90.8] | 55 | 33.3 [17.1, 49.0] | 40.0 | -66.7 [-82.9, -51.0] | ref | 41.5 [22.7, 67.0] | 29.1 [11.0, 43.2] |
| H0 oracle identity (CEILING, uses GT) | 69 | 100.0 [100.0, 100.0] | 55 | 32.8 [18.5, 47.1] | 35.8 | -67.2 [-81.5, -52.9] | -0.5 [-16.2, 13.4] | 28.6 [19.8, 46.1] | 29.1 [11.0, 43.2] |
| A1 (heatmap evidence, frozen) | 69 | 92.8 [84.8, 98.6] | 55 | 24.0 [12.8, 39.7] | 33.9 | -76.0 [-86.7, -60.3] | -9.3 [-21.3, 0.0] | 28.6 [19.8, 46.1] | 29.1 [11.0, 43.2] |
| A2 (A1 + priors, frozen) | 69 | 87.0 [76.6, 95.8] | 55 | 24.0 [13.3, 42.0] | 35.1 | -76.0 [-86.7, -58.0] | -9.3 [-21.1, 1.7] | 32.1 [19.8, 53.1] | 29.1 [11.0, 43.2] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 44.9 [35.9, 54.2] (n=69) | n/a | n/a | n/a | n/a | 41.7 [27.8, 56.2] (n=36) | 48.5 [38.7, 57.6] (n=33) |
| H0 geometric Hungarian renaming (count stage alone) | 79.7 [67.2, 90.8] (n=69) | n/a | n/a | n/a | n/a | 75.0 [54.5, 91.7] (n=36) | 84.8 [68.6, 100.0] (n=33) |
| A1 (heatmap evidence, frozen) | 92.8 [84.8, 98.6] (n=69) | n/a | n/a | n/a | n/a | 97.2 [90.9, 100.0] (n=36) | 87.9 [72.4, 100.0] (n=33) |
| A2 (A1 + priors, frozen) | 87.0 [76.6, 95.8] (n=69) | n/a | n/a | n/a | n/a | 88.9 [75.7, 100.0] (n=36) | 84.8 [68.8, 100.0] (n=33) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=69) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=36) | 100.0 [100.0, 100.0] (n=33) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 100.0 [100.0, 100.0] (n=55) | n/a | n/a | n/a | n/a | 100.0 [98.7, 100.0] (n=27) | 100.0 [100.0, 100.0] (n=28) |
| H0 geometric Hungarian renaming (count stage alone) | 33.3 [17.1, 49.0] (n=55) | n/a | n/a | n/a | n/a | 40.3 [17.1, 71.2] (n=27) | 24.2 [11.6, 48.5] (n=28) |
| A1 (heatmap evidence, frozen) | 24.0 [12.8, 39.7] (n=55) | n/a | n/a | n/a | n/a | 21.3 [12.6, 40.3] (n=27) | 24.2 [11.4, 41.5] (n=28) |
| A2 (A1 + priors, frozen) | 24.0 [13.3, 42.0] (n=55) | n/a | n/a | n/a | n/a | 21.3 [11.8, 40.3] (n=27) | 24.7 [11.6, 53.5] (n=28) |
| H0 oracle identity (CEILING, uses GT) | 32.8 [18.5, 47.1] (n=55) | n/a | n/a | n/a | n/a | 32.8 [12.6, 42.6] (n=27) | 32.5 [11.6, 53.0] (n=28) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -9.3 [-21.3, 0.0]; name accuracy paired delta of means (pp) 13.0 [0.0, 26.5]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -9.3 [-21.1, 1.7]; name accuracy paired delta of means (pp) 7.2 [-3.2, 18.5]

## nightgen held-out, recipe v1: 25 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 69 | 44.9 [35.9, 54.2] | 55 | 100.0 [100.0, 100.0] | 86.3 | ref | 66.7 [51.0, 82.9] | 100.0 [61.3, 100.0] | 34.3 [18.4, 44.8] |
| H0 geometric Hungarian renaming (count stage alone) | 69 | 79.7 [67.2, 90.8] | 55 | 33.3 [17.1, 49.0] | 40.0 | -66.7 [-82.9, -51.0] | ref | 41.5 [22.7, 67.0] | 29.1 [11.0, 43.2] |
| H0 oracle identity (CEILING, uses GT) | 69 | 100.0 [100.0, 100.0] | 55 | 32.8 [18.5, 47.1] | 35.8 | -67.2 [-81.5, -52.9] | -0.5 [-16.2, 13.4] | 28.6 [19.8, 46.1] | 29.1 [11.0, 43.2] |
| A1 (heatmap evidence, frozen) | 69 | 92.8 [84.8, 98.6] | 55 | 24.0 [12.8, 39.7] | 33.9 | -76.0 [-86.7, -60.3] | -9.3 [-21.3, 0.0] | 28.6 [19.8, 46.1] | 29.1 [11.0, 43.2] |
| A2 (A1 + priors, frozen) | 69 | 87.0 [76.6, 95.8] | 55 | 24.0 [13.3, 42.0] | 35.1 | -76.0 [-86.7, -58.0] | -9.3 [-21.1, 1.7] | 32.1 [19.8, 53.1] | 29.1 [11.0, 43.2] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -9.3 [-21.3, 0.0]; name accuracy paired delta of means (pp) 13.0 [0.0, 26.5]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -9.3 [-21.1, 1.7]; name accuracy paired delta of means (pp) 7.2 [-3.2, 18.5]
