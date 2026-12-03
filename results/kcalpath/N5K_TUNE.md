# kcal paths, test bed 3 (Nutrition5k text), split tune: 150 dishes scored of 150; 0 partial (an ingredient had no lookup)

dish kcal/g APE, median [95% CI, dish bootstrap]; delta vs EQ = paired difference of medians

| arm | n | median [CI] | mean | delta vs EQ [CI] |
|---|---|---|---|---|
| EQ | 150 | 18.9 [15.8, 20.9] | 30.3 | +0.0 [+0.0, +0.0] |
| TRUEM | 150 | 10.8 [9.1, 12.5] | 21.3 | -8.1 [-10.1, -5.1] |
| NOISY | 150 | 14.1 [10.9, 17.8] | 25.0 | -4.7 [-7.8, -1.2] |
| PRIOR | 148 | 21.0 [19.5, 27.7] | 36.2 | +1.9 [-0.2, +8.8] |
| EQ_STRICT | 148 | 37.2 [29.5, 51.1] | 58.3 | +18.1 [+11.5, +31.6] |
| WRONGBASIS | 150 | 12.0 [9.3, 15.3] | 26.9 | -6.9 [-9.7, -3.1] |
| P6 | 150 | 15.7 [14.1, 19.5] | 24.9 | -3.2 [-5.2, +1.0] |

share of resolved ingredients that are kcal-strict: mean 0.71; dishes with all ingredients strict 0.33
P6 composites available for 150 of 150 dishes
