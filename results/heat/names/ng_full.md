# Part A (frozen) on nightgen scenes

frozen: {"A1": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}, "A2": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "lam_c": 0.5, "lam_o": 0.25, "lam_s": 0.0, "lam_v": 0.0, "tau_bg": null}, "A3": {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}}


## nightgen val, recipe all: 127 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 383 | 65.5 [59.0, 72.0] | 333 | 19.6 [16.4, 23.6] | 39.7 | ref | 5.2 [2.8, 9.0] | 19.9 [16.0, 25.8] | 10.7 [8.0, 11.8] |
| H0 geometric Hungarian renaming (count stage alone) | 383 | 71.5 [65.0, 77.8] | 333 | 14.4 [12.5, 16.4] | 23.8 | -5.2 [-9.0, -2.8] | ref | 16.8 [14.6, 20.2] | 9.4 [7.2, 11.2] |
| H0 oracle identity (CEILING, uses GT) | 383 | 100.0 [100.0, 100.0] | 333 | 10.9 [8.6, 12.3] | 14.0 | -8.7 [-13.6, -5.7] | -3.5 [-5.8, -1.8] | 11.6 [10.0, 12.9] | 9.4 [7.2, 11.2] |
| A1 (heatmap evidence, frozen) | 383 | 99.5 [98.3, 100.0] | 333 | 10.9 [8.5, 12.5] | 13.9 | -8.7 [-13.4, -5.7] | -3.5 [-5.8, -1.8] | 11.6 [10.0, 13.0] | 9.4 [7.2, 11.2] |
| A2 (A1 + priors, frozen) | 383 | 96.1 [93.4, 98.4] | 333 | 11.5 [9.3, 13.0] | 15.1 | -8.1 [-12.7, -5.3] | -2.9 [-5.0, -1.4] | 12.1 [10.8, 13.4] | 9.4 [7.2, 11.2] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 65.5 [59.0, 72.0] (n=383) | 60.8 [47.1, 76.5] (n=51) | 60.8 [45.8, 77.7] (n=120) | 63.8 [54.8, 72.8] (n=149) | 82.5 [70.3, 93.5] (n=63) | 54.6 [46.5, 64.5] (n=227) | 81.4 [74.0, 88.3] (n=156) |
| H0 geometric Hungarian renaming (count stage alone) | 71.5 [65.0, 77.8] (n=383) | 68.6 [52.9, 84.3] (n=51) | 79.2 [64.4, 92.4] (n=120) | 61.1 [50.3, 73.0] (n=149) | 84.1 [71.9, 96.5] (n=63) | 65.2 [56.3, 74.9] (n=227) | 80.8 [71.8, 89.5] (n=156) |
| A1 (heatmap evidence, frozen) | 99.5 [98.3, 100.0] (n=383) | 100.0 [100.0, 100.0] (n=51) | 100.0 [100.0, 100.0] (n=120) | 98.7 [95.8, 100.0] (n=149) | 100.0 [100.0, 100.0] (n=63) | 100.0 [100.0, 100.0] (n=227) | 98.7 [95.9, 100.0] (n=156) |
| A2 (A1 + priors, frozen) | 96.1 [93.4, 98.4] (n=383) | 100.0 [100.0, 100.0] (n=51) | 95.0 [90.0, 99.2] (n=120) | 94.0 [88.2, 98.7] (n=149) | 100.0 [100.0, 100.0] (n=63) | 98.2 [96.1, 100.0] (n=227) | 92.9 [87.2, 97.5] (n=156) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=383) | 100.0 [100.0, 100.0] (n=51) | 100.0 [100.0, 100.0] (n=120) | 100.0 [100.0, 100.0] (n=149) | 100.0 [100.0, 100.0] (n=63) | 100.0 [100.0, 100.0] (n=227) | 100.0 [100.0, 100.0] (n=156) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 19.6 [16.4, 23.6] (n=333) | 25.3 [12.8, 100.0] (n=51) | 25.2 [17.2, 36.4] (n=71) | 22.6 [17.9, 48.5] (n=149) | 11.1 [7.8, 13.5] (n=62) | 20.9 [18.0, 29.6] (n=194) | 16.6 [13.0, 23.0] (n=139) |
| H0 geometric Hungarian renaming (count stage alone) | 14.4 [12.5, 16.4] (n=333) | 14.0 [5.4, 25.3] (n=51) | 16.4 [8.9, 19.1] (n=71) | 16.3 [14.3, 19.1] (n=149) | 10.9 [6.7, 12.8] (n=62) | 16.6 [13.4, 19.0] (n=194) | 12.5 [10.3, 14.8] (n=139) |
| A1 (heatmap evidence, frozen) | 10.9 [8.5, 12.5] (n=333) | 9.1 [6.0, 14.7] (n=51) | 10.1 [6.9, 14.0] (n=71) | 12.6 [9.0, 14.6] (n=149) | 8.2 [5.9, 11.1] (n=62) | 8.7 [7.3, 11.8] (n=194) | 11.8 [9.9, 14.6] (n=139) |
| A2 (A1 + priors, frozen) | 11.5 [9.3, 13.0] (n=333) | 9.1 [6.0, 14.7] (n=51) | 11.9 [8.2, 16.4] (n=71) | 12.9 [9.4, 15.3] (n=149) | 8.2 [5.8, 11.2] (n=62) | 9.1 [7.3, 12.6] (n=194) | 12.5 [10.5, 15.0] (n=139) |
| H0 oracle identity (CEILING, uses GT) | 10.9 [8.6, 12.3] (n=333) | 8.4 [5.4, 14.0] (n=51) | 10.2 [7.1, 14.0] (n=71) | 12.5 [9.0, 14.6] (n=149) | 8.2 [5.9, 11.1] (n=62) | 8.7 [7.3, 11.8] (n=194) | 11.8 [9.9, 14.4] (n=139) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -3.5 [-5.8, -1.8]; name accuracy paired delta of means (pp) 27.9 [21.3, 34.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -2.9 [-5.0, -1.4]; name accuracy paired delta of means (pp) 24.5 [18.5, 30.8]

## nightgen val, recipe v1: 83 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 249 | 68.7 [60.8, 76.7] | 215 | 18.1 [14.8, 23.0] | 38.7 | ref | 3.7 [1.6, 8.0] | 19.0 [14.6, 26.3] | 11.2 [7.7, 12.4] |
| H0 geometric Hungarian renaming (count stage alone) | 249 | 75.9 [68.9, 82.8] | 215 | 14.4 [12.4, 16.4] | 23.6 | -3.7 [-8.0, -1.6] | ref | 15.4 [13.3, 19.0] | 10.0 [6.8, 11.5] |
| H0 oracle identity (CEILING, uses GT) | 249 | 100.0 [100.0, 100.0] | 215 | 11.5 [9.0, 12.7] | 14.2 | -6.6 [-12.2, -3.6] | -2.9 [-5.1, -1.5] | 11.7 [10.0, 13.0] | 10.0 [6.8, 11.5] |
| A1 (heatmap evidence, frozen) | 249 | 99.2 [97.5, 100.0] | 215 | 11.4 [8.7, 12.8] | 14.2 | -6.8 [-12.2, -3.6] | -3.0 [-5.2, -1.5] | 11.7 [10.0, 13.0] | 10.0 [6.8, 11.5] |
| A2 (A1 + priors, frozen) | 249 | 96.8 [93.6, 99.2] | 215 | 11.7 [9.3, 13.0] | 15.2 | -6.4 [-11.6, -3.4] | -2.7 [-4.8, -1.1] | 11.9 [10.8, 13.3] | 10.0 [6.8, 11.5] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -3.0 [-5.2, -1.5]; name accuracy paired delta of means (pp) 23.3 [16.2, 30.8]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -2.7 [-4.8, -1.1]; name accuracy paired delta of means (pp) 20.9 [13.6, 28.0]

## nightgen val, recipe v2: 44 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 134 | 59.7 [46.8, 72.0] | 118 | 20.4 [16.1, 38.3] | 41.4 | ref | 5.7 [2.2, 21.2] | 20.4 [14.1, 100.0] | 9.7 [6.9, 15.6] |
| H0 geometric Hungarian renaming (count stage alone) | 134 | 63.4 [51.3, 76.2] | 118 | 14.7 [7.8, 19.6] | 24.2 | -5.7 [-21.2, -2.2] | ref | 20.3 [13.1, 46.4] | 8.8 [6.2, 11.7] |
| H0 oracle identity (CEILING, uses GT) | 134 | 100.0 [100.0, 100.0] | 118 | 8.3 [5.7, 13.6] | 13.6 | -12.2 [-27.1, -7.3] | -6.5 [-10.7, -0.7] | 11.1 [7.1, 14.1] | 8.8 [6.2, 11.7] |
| A1 (heatmap evidence, frozen) | 134 | 100.0 [100.0, 100.0] | 118 | 8.5 [6.0, 14.0] | 13.5 | -11.9 [-26.2, -7.0] | -6.2 [-10.1, -0.4] | 11.1 [7.1, 14.1] | 8.8 [6.2, 11.7] |
| A2 (A1 + priors, frozen) | 134 | 94.8 [89.6, 99.2] | 118 | 10.7 [6.7, 14.1] | 14.9 | -9.7 [-25.3, -6.5] | -4.0 [-9.7, 0.2] | 12.5 [7.7, 16.0] | 8.8 [6.2, 11.7] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -6.2 [-10.1, -0.4]; name accuracy paired delta of means (pp) 36.6 [23.8, 48.7]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -4.0 [-9.7, 0.2]; name accuracy paired delta of means (pp) 31.3 [18.2, 43.8]

## nightgen held-out, recipe all: 125 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 339 | 43.1 [38.3, 48.1] | 289 | 100.0 [100.0, 100.0] | 83.1 | ref | 72.2 [65.8, 76.6] | 100.0 [100.0, 100.0] | 24.0 [19.7, 29.2] |
| H0 geometric Hungarian renaming (count stage alone) | 339 | 67.3 [60.3, 74.3] | 289 | 27.8 [23.4, 34.2] | 36.0 | -72.2 [-76.6, -65.8] | ref | 39.8 [33.3, 48.8] | 17.6 [13.7, 19.8] |
| H0 oracle identity (CEILING, uses GT) | 339 | 100.0 [100.0, 100.0] | 289 | 20.2 [16.5, 22.0] | 23.3 | -79.8 [-83.5, -78.0] | -7.6 [-13.7, -4.1] | 20.5 [17.4, 24.1] | 17.6 [13.7, 19.8] |
| A1 (heatmap evidence, frozen) | 339 | 85.5 [80.4, 90.4] | 289 | 21.4 [19.4, 25.9] | 27.6 | -78.6 [-80.6, -74.1] | -6.3 [-11.0, -1.9] | 25.3 [20.6, 29.2] | 17.6 [13.7, 19.8] |
| A2 (A1 + priors, frozen) | 339 | 86.4 [81.4, 91.0] | 289 | 20.4 [18.4, 23.3] | 26.1 | -79.6 [-81.6, -76.7] | -7.4 [-12.8, -3.5] | 23.7 [20.2, 29.0] | 17.6 [13.7, 19.8] |

### name-to-instance accuracy % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 43.1 [38.3, 48.1] (n=339) | 44.9 [37.3, 51.4] (n=78) | 42.2 [30.4, 54.6] (n=109) | 40.2 [32.1, 47.3] (n=87) | 46.2 [37.5, 54.7] (n=65) | 43.6 [36.6, 50.5] (n=202) | 42.3 [36.2, 47.8] (n=137) |
| H0 geometric Hungarian renaming (count stage alone) | 67.3 [60.3, 74.3] (n=339) | 64.1 [48.8, 78.6] (n=78) | 76.1 [65.8, 85.7] (n=109) | 57.5 [42.0, 71.4] (n=87) | 69.2 [54.8, 84.1] (n=65) | 61.9 [52.0, 70.6] (n=202) | 75.2 [65.2, 84.2] (n=137) |
| A1 (heatmap evidence, frozen) | 85.5 [80.4, 90.4] (n=339) | 80.8 [67.5, 92.4] (n=78) | 93.6 [87.2, 99.1] (n=109) | 82.8 [71.6, 93.2] (n=87) | 81.5 [68.8, 92.8] (n=65) | 84.2 [77.1, 90.3] (n=202) | 87.6 [80.3, 94.5] (n=137) |
| A2 (A1 + priors, frozen) | 86.4 [81.4, 91.0] (n=339) | 84.6 [72.5, 94.8] (n=78) | 91.7 [84.5, 98.1] (n=109) | 97.7 [92.8, 100.0] (n=87) | 64.6 [47.7, 79.0] (n=65) | 89.1 [82.6, 94.4] (n=202) | 82.5 [73.7, 91.2] (n=137) |
| H0 oracle identity (CEILING, uses GT) | 100.0 [100.0, 100.0] (n=339) | 100.0 [100.0, 100.0] (n=78) | 100.0 [100.0, 100.0] (n=109) | 100.0 [100.0, 100.0] (n=87) | 100.0 [100.0, 100.0] (n=65) | 100.0 [100.0, 100.0] (n=202) | 100.0 [100.0, 100.0] (n=137) |

### per-name volume APE median % by stratum

| arm | all | lookalike | duplicates | mixed | sparse + pilot | plate | bowl |
|---|---|---|---|---|---|---|---|
| H0 own names | 100.0 [100.0, 100.0] (n=289) | 100.0 [100.0, 100.0] (n=78) | 100.0 [100.0, 100.0] (n=65) | 100.0 [100.0, 100.0] (n=87) | 100.0 [100.0, 100.0] (n=59) | 100.0 [100.0, 100.0] (n=168) | 100.0 [100.0, 100.0] (n=121) |
| H0 geometric Hungarian renaming (count stage alone) | 27.8 [23.4, 34.2] (n=289) | 40.8 [28.7, 51.5] (n=78) | 20.4 [14.2, 29.6] (n=65) | 25.7 [19.4, 37.6] (n=87) | 27.8 [20.3, 34.3] (n=59) | 36.8 [28.2, 41.9] (n=168) | 20.7 [16.4, 25.7] (n=121) |
| A1 (heatmap evidence, frozen) | 21.4 [19.4, 25.9] (n=289) | 24.8 [18.5, 34.4] (n=78) | 16.3 [13.1, 25.9] (n=65) | 20.3 [16.4, 24.2] (n=87) | 29.2 [21.4, 35.6] (n=59) | 23.7 [20.2, 27.1] (n=168) | 20.4 [16.4, 26.1] (n=121) |
| A2 (A1 + priors, frozen) | 20.4 [18.4, 23.3] (n=289) | 24.4 [19.3, 32.6] (n=78) | 16.9 [12.6, 23.0] (n=65) | 19.3 [14.8, 23.3] (n=87) | 25.8 [19.8, 33.1] (n=59) | 20.3 [17.2, 23.4] (n=168) | 20.4 [18.4, 25.3] (n=121) |
| H0 oracle identity (CEILING, uses GT) | 20.2 [16.5, 22.0] (n=289) | 21.4 [17.6, 31.1] (n=78) | 14.7 [10.1, 21.3] (n=65) | 19.3 [14.8, 23.3] (n=87) | 25.8 [18.9, 28.4] (n=59) | 20.3 [17.1, 24.5] (n=168) | 19.4 [15.2, 23.6] (n=121) |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -6.3 [-11.0, -1.9]; name accuracy paired delta of means (pp) 18.3 [11.5, 24.9]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -7.4 [-12.8, -3.5]; name accuracy paired delta of means (pp) 19.2 [10.8, 27.0]

## nightgen held-out, recipe v1: 82 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 223 | 45.3 [39.4, 51.1] | 188 | 100.0 [100.0, 100.0] | 82.5 | ref | 73.1 [68.3, 78.7] | 100.0 [55.1, 100.0] | 25.9 [18.9, 33.3] |
| H0 geometric Hungarian renaming (count stage alone) | 223 | 69.5 [61.0, 77.7] | 188 | 26.9 [21.3, 31.7] | 34.8 | -73.1 [-78.7, -68.3] | ref | 36.3 [27.0, 44.1] | 16.5 [13.1, 20.2] |
| H0 oracle identity (CEILING, uses GT) | 223 | 100.0 [100.0, 100.0] | 188 | 20.3 [16.8, 22.5] | 22.9 | -79.7 [-83.2, -77.5] | -6.6 [-11.2, -2.0] | 20.5 [17.7, 25.7] | 16.5 [13.1, 20.2] |
| A1 (heatmap evidence, frozen) | 223 | 88.3 [82.6, 93.5] | 188 | 22.4 [19.7, 26.7] | 27.3 | -77.6 [-80.3, -73.3] | -4.5 [-9.0, 0.6] | 23.3 [20.0, 27.8] | 16.5 [13.1, 20.2] |
| A2 (A1 + priors, frozen) | 223 | 86.5 [80.2, 92.2] | 188 | 20.5 [18.7, 23.6] | 25.8 | -79.5 [-81.3, -76.4] | -6.4 [-10.8, -1.4] | 23.3 [20.0, 28.7] | 16.5 [13.1, 20.2] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -4.5 [-9.0, 0.6]; name accuracy paired delta of means (pp) 18.8 [10.5, 27.8]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -6.4 [-10.8, -1.4]; name accuracy paired delta of means (pp) 17.0 [7.0, 26.9]

## nightgen held-out, recipe v2: 43 scenes

| arm | n items | name-to-instance accuracy % | n names | per-name APE median % [CI] | per-name APE mean % (capped 100) | d name vs H0 own names | d name vs H0 geometric Hungarian renaming (count stage alone) | per-item APE, name-conditioned % | per-scan total APE % |
|---|---|---|---|---|---|---|---|---|---|
| H0 own names | 116 | 38.8 [31.3, 47.0] | 101 | 100.0 [100.0, 100.0] | 84.1 | ref | 66.9 [61.0, 78.0] | 100.0 [100.0, 100.0] | 23.2 [17.6, 27.5] |
| H0 geometric Hungarian renaming (count stage alone) | 116 | 62.9 [51.7, 75.2] | 101 | 33.1 [22.0, 39.0] | 38.1 | -66.9 [-78.0, -61.0] | ref | 50.0 [35.9, 64.2] | 19.3 [13.3, 23.2] |
| H0 oracle identity (CEILING, uses GT) | 116 | 100.0 [100.0, 100.0] | 101 | 17.4 [14.0, 25.8] | 23.9 | -82.6 [-86.0, -74.2] | -15.6 [-22.2, -5.1] | 20.9 [14.9, 30.6] | 19.3 [13.3, 23.2] |
| A1 (heatmap evidence, frozen) | 116 | 80.2 [69.7, 89.5] | 101 | 21.2 [15.7, 27.5] | 28.3 | -78.8 [-84.3, -72.5] | -11.9 [-18.6, -2.8] | 29.9 [17.5, 38.3] | 19.3 [13.3, 23.2] |
| A2 (A1 + priors, frozen) | 116 | 86.2 [77.0, 94.6] | 101 | 19.3 [14.8, 26.4] | 26.8 | -80.7 [-85.2, -73.6] | -13.8 [-20.6, -3.6] | 24.2 [17.1, 33.7] | 19.3 [13.3, 23.2] |

- A1 (heatmap evidence, frozen) vs Hungarian renaming: per-name APE paired delta -11.9 [-18.6, -2.8]; name accuracy paired delta of means (pp) 17.2 [6.4, 28.6]

- A2 (A1 + priors, frozen) vs Hungarian renaming: per-name APE paired delta -13.8 [-20.6, -3.6]; name accuracy paired delta of means (pp) 23.3 [8.9, 37.3]
