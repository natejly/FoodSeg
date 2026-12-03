# kcal paths, test bed 3 (Nutrition5k text), split test: 400 dishes scored of 400; 19 partial (an ingredient had no lookup)

dish kcal/g APE, median [95% CI, dish bootstrap]; delta vs EQ = paired difference of medians

| arm | n | median [CI] | mean | delta vs EQ [CI] |
|---|---|---|---|---|
| EQ | 400 | 18.4 [16.2, 20.9] | 61.8 | +0.0 [+0.0, +0.0] |
| TRUEM | 400 | 7.3 [6.5, 8.4] | 34.9 | -11.0 [-13.3, -8.9] |
| NOISY | 400 | 11.5 [10.1, 13.6] | 41.6 | -6.8 [-9.2, -4.3] |
| PRIOR | 392 | 26.9 [23.1, 31.3] | 81.6 | +8.5 [+5.2, +12.8] |
| EQ_STRICT | 392 | 35.0 [32.1, 41.3] | 84.0 | +16.6 [+13.8, +22.2] |
| WRONGBASIS | 400 | 9.4 [8.2, 11.0] | 37.2 | -8.9 [-11.3, -6.4] |
| P6 | 400 | 15.5 [13.1, 18.3] | 53.5 | -2.9 [-5.9, +0.7] |

share of resolved ingredients that are kcal-strict: mean 0.66; dishes with all ingredients strict 0.27
P6 composites available for 400 of 400 dishes
