# Part A (frozen) on nightgen scenes

frozen: {"A1": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}, "A2": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "lam_c": 0.5, "lam_o": 0.25, "lam_s": 0.0, "lam_v": 0.0, "tau_bg": null}, "A3": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}}


## nightgen val, recipe all: 28 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 92 | 64.1 [50.0, 77.8] | 75 | 18.7 [10.9, 52.1] | 41.6 | ref | 8.4 [1.2, 40.7] | 15.3 [10.6, 66.5] | 9.0 [4.8, 10.8] |
| H0 geometric Hungarian renaming (count stage alone) | 92 | 72.8 [58.3, 86.2] | 75 | 10.2 [8.0, 13.0] | 17.7 | -8.4 [-40.7, -1.2] | ref | 13.5 [9.5, 29.4] | 9.0 [4.8, 10.5] |
| H0 oracle identity (CEILING, uses GT) | 92 | 100.0 [100.0, 100.0] | 75 | 10.0 [6.3, 13.0] | 12.4 | -8.7 [-40.9, -2.0] | -0.3 [-3.1, 1.6] | 9.7 [6.3, 12.2] | 9.0 [4.8, 10.5] |
| A1 (heatmap evidence, frozen) | 92 | 100.0 [100.0, 100.0] | 75 | 9.1 [6.0, 12.3] | 11.9 | -9.5 [-41.8, -2.2] | -1.1 [-4.0, 1.1] | 9.7 [6.3, 12.2] | 9.0 [4.8, 10.5] |
| A2 (A1 + priors, frozen) | 92 | 95.7 [89.4, 100.0] | 75 | 10.0 [6.3, 13.0] | 13.7 | -8.7 [-40.8, -2.0] | -0.3 [-3.2, 1.8] | 10.1 [6.3, 13.0] | 9.0 [4.8, 10.5] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 64.1 [50.0, 77.8] (n=92) | n/a | n/a | n/a | n/a | 61.7 [42.9, 79.7] (n=60) | 68.8 [46.7, 89.7] (n=32) |
| H0 geometric Hungarian renaming (count stage alone) | 72.8 [58.3, 86.2] (n=92) | n/a | n/a | n/a | n/a | 70.0 [51.7, 86.9] (n=60) | 78.1 [54.3, 100.0] (n=32) |
| A1 (heatmap evidence, frozen) | 100.0 [100.0, 100.0] (n=92) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=60) | 100.0 [100.0, 100.0] (n=32) |
| A2 (A1 + priors, frozen) | 95.7 [89.4, 100.0] (n=92) | n/a | n/a | n/a | n/a | 96.7 [90.3, 100.0] (n=60) | 93.8 [80.6, 100.0] (n=32) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=92) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=60) | 100.0 [100.0, 100.0] (n=32) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 18.7 [10.9, 52.1] (n=75) | n/a | n/a | n/a | n/a | 23.2 [10.7, 56.1] (n=49) | 17.4 [5.7, 100.0] (n=26) |
| H0 geometric Hungarian renaming (count stage alone) | 10.2 [8.0, 13.0] (n=75) | n/a | n/a | n/a | n/a | 10.2 [8.3, 12.2] (n=49) | 10.9 [5.2, 17.7] (n=26) |
| A1 (heatmap evidence, frozen) | 9.1 [6.0, 12.3] (n=75) | n/a | n/a | n/a | n/a | 9.1 [6.0, 11.4] (n=49) | 10.0 [4.3, 17.4] (n=26) |
| A2 (A1 + priors, frozen) | 10.0 [6.3, 13.0] (n=75) | n/a | n/a | n/a | n/a | 10.0 [8.3, 13.0] (n=49) | 7.9 [4.3, 17.4] (n=26) |
| H0 oracle identity (CEILING, uses GT) | 10.0 [6.3, 13.0] (n=75) | n/a | n/a | n/a | n/a | 10.0 [7.6, 12.3] (n=49) | 10.0 [4.3, 17.4] (n=26) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.1 [-4.0, 1.1]; name accuracy paired delta of means (pp) 27.2 [13.8, 41.7]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -0.3 [-3.2, 1.8]; name accuracy paired delta of means (pp) 22.8 [9.0, 37.5]

## nightgen val, recipe v1: 28 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 92 | 64.1 [50.0, 77.8] | 75 | 18.7 [10.9, 52.1] | 41.6 | ref | 8.4 [1.2, 40.7] | 15.3 [10.6, 66.5] | 9.0 [4.8, 10.8] |
| H0 geometric Hungarian renaming (count stage alone) | 92 | 72.8 [58.3, 86.2] | 75 | 10.2 [8.0, 13.0] | 17.7 | -8.4 [-40.7, -1.2] | ref | 13.5 [9.5, 29.4] | 9.0 [4.8, 10.5] |
| H0 oracle identity (CEILING, uses GT) | 92 | 100.0 [100.0, 100.0] | 75 | 10.0 [6.3, 13.0] | 12.4 | -8.7 [-40.9, -2.0] | -0.3 [-3.1, 1.6] | 9.7 [6.3, 12.2] | 9.0 [4.8, 10.5] |
| A1 (heatmap evidence, frozen) | 92 | 100.0 [100.0, 100.0] | 75 | 9.1 [6.0, 12.3] | 11.9 | -9.5 [-41.8, -2.2] | -1.1 [-4.0, 1.1] | 9.7 [6.3, 12.2] | 9.0 [4.8, 10.5] |
| A2 (A1 + priors, frozen) | 92 | 95.7 [89.4, 100.0] | 75 | 10.0 [6.3, 13.0] | 13.7 | -8.7 [-40.8, -2.0] | -0.3 [-3.2, 1.8] | 10.1 [6.3, 13.0] | 9.0 [4.8, 10.5] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.1 [-4.0, 1.1]; name accuracy paired delta of means (pp) 27.2 [13.8, 41.7]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -0.3 [-3.2, 1.8]; name accuracy paired delta of means (pp) 22.8 [9.0, 37.5]

## nightgen held-out, recipe all: 25 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 69 | 42.0 [34.7, 50.0] | 55 | 100.0 [100.0, 100.0] | 89.5 | ref | 75.1 [62.9, 80.8] | 100.0 [99.2, 100.0] | 30.4 [17.5, 36.5] |
| H0 geometric Hungarian renaming (count stage alone) | 69 | 73.9 [60.3, 86.4] | 55 | 24.9 [19.2, 37.1] | 34.3 | -75.1 [-80.8, -62.9] | ref | 31.2 [19.2, 52.5] | 22.1 [13.3, 30.8] |
| H0 oracle identity (CEILING, uses GT) | 69 | 100.0 [100.0, 100.0] | 55 | 23.4 [18.4, 31.1] | 27.0 | -76.6 [-81.6, -68.9] | -1.5 [-12.0, 0.0] | 20.9 [16.5, 28.9] | 22.1 [13.3, 30.8] |
| A1 (heatmap evidence, frozen) | 69 | 81.2 [67.2, 92.8] | 55 | 23.8 [19.2, 34.1] | 28.4 | -76.2 [-80.8, -65.9] | -1.0 [-10.8, 2.6] | 27.0 [19.4, 44.2] | 22.1 [13.3, 30.8] |
| A2 (A1 + priors, frozen) | 69 | 84.1 [71.6, 94.7] | 55 | 22.9 [18.8, 31.1] | 31.1 | -77.1 [-81.2, -68.9] | -1.9 [-12.2, 0.8] | 21.6 [18.4, 37.5] | 22.1 [13.3, 30.8] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 42.0 [34.7, 50.0] (n=69) | n/a | n/a | n/a | n/a | 38.9 [29.3, 48.6] (n=36) | 45.5 [34.3, 55.9] (n=33) |
| H0 geometric Hungarian renaming (count stage alone) | 73.9 [60.3, 86.4] (n=69) | n/a | n/a | n/a | n/a | 75.0 [54.5, 91.7] (n=36) | 72.7 [53.6, 90.6] (n=33) |
| A1 (heatmap evidence, frozen) | 81.2 [67.2, 92.8] (n=69) | n/a | n/a | n/a | n/a | 91.7 [78.8, 100.0] (n=36) | 69.7 [48.4, 87.9] (n=33) |
| A2 (A1 + priors, frozen) | 84.1 [71.6, 94.7] (n=69) | n/a | n/a | n/a | n/a | 80.6 [61.8, 95.2] (n=36) | 87.9 [69.7, 100.0] (n=33) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=69) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=36) | 100.0 [100.0, 100.0] (n=33) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 100.0 [100.0, 100.0] (n=55) | n/a | n/a | n/a | n/a | 100.0 [100.0, 100.0] (n=27) | 100.0 [100.0, 100.0] (n=28) |
| H0 geometric Hungarian renaming (count stage alone) | 24.9 [19.2, 37.1] (n=55) | n/a | n/a | n/a | n/a | 31.7 [15.7, 57.3] (n=27) | 23.6 [17.7, 37.3] (n=28) |
| A1 (heatmap evidence, frozen) | 23.8 [19.2, 34.1] (n=55) | n/a | n/a | n/a | n/a | 24.8 [16.3, 33.0] (n=27) | 23.1 [18.8, 37.3] (n=28) |
| A2 (A1 + priors, frozen) | 22.9 [18.8, 31.1] (n=55) | n/a | n/a | n/a | n/a | 22.9 [16.3, 33.0] (n=27) | 22.7 [15.3, 36.1] (n=28) |
| H0 oracle identity (CEILING, uses GT) | 23.4 [18.4, 31.1] (n=55) | n/a | n/a | n/a | n/a | 24.8 [15.7, 33.0] (n=27) | 22.5 [16.5, 36.1] (n=28) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.0 [-10.8, 2.6]; name accuracy paired delta of means (pp) 7.2 [-7.2, 20.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -1.9 [-12.2, 0.8]; name accuracy paired delta of means (pp) 10.1 [-4.8, 26.1]

## nightgen held-out, recipe v1: 25 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 69 | 42.0 [34.7, 50.0] | 55 | 100.0 [100.0, 100.0] | 89.5 | ref | 75.1 [62.9, 80.8] | 100.0 [99.2, 100.0] | 30.4 [17.5, 36.5] |
| H0 geometric Hungarian renaming (count stage alone) | 69 | 73.9 [60.3, 86.4] | 55 | 24.9 [19.2, 37.1] | 34.3 | -75.1 [-80.8, -62.9] | ref | 31.2 [19.2, 52.5] | 22.1 [13.3, 30.8] |
| H0 oracle identity (CEILING, uses GT) | 69 | 100.0 [100.0, 100.0] | 55 | 23.4 [18.4, 31.1] | 27.0 | -76.6 [-81.6, -68.9] | -1.5 [-12.0, 0.0] | 20.9 [16.5, 28.9] | 22.1 [13.3, 30.8] |
| A1 (heatmap evidence, frozen) | 69 | 81.2 [67.2, 92.8] | 55 | 23.8 [19.2, 34.1] | 28.4 | -76.2 [-80.8, -65.9] | -1.0 [-10.8, 2.6] | 27.0 [19.4, 44.2] | 22.1 [13.3, 30.8] |
| A2 (A1 + priors, frozen) | 69 | 84.1 [71.6, 94.7] | 55 | 22.9 [18.8, 31.1] | 31.1 | -77.1 [-81.2, -68.9] | -1.9 [-12.2, 0.8] | 21.6 [18.4, 37.5] | 22.1 [13.3, 30.8] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -1.0 [-10.8, 2.6]; name accuracy paired delta of means (pp) 7.2 [-7.2, 20.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -1.9 [-12.2, 0.8]; name accuracy paired delta of means (pp) 10.1 [-4.8, 26.1]
