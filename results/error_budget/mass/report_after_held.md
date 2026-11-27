### held, all non-bowl objects (n=147)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 21.5 / 30.9 / 73 | +0.1 |
| oracle name only | 21.5 / 28.4 / 57 | +2.9 |
| oracle volume only (pred name) | 15.9 / 26.7 / 63 | -4.2 |
| oracle volume + oracle name = density-table error | 14.2 / 21.8 / 52 | -0.4 |
| oracle density only (pipeline volume x true density) = volume error | 4.9 / 12.9 / 32 | +3.2 |
| all three oracles | 0 | 0 |

### held, GT-density-plausible objects (0.15 <= weight/volume <= 1.6) (n=146)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 21.2 / 30.5 / 71 | +0.2 |
| oracle name only | 21.2 / 27.9 / 56 | +3.3 |
| oracle volume only (pred name) | 15.7 / 26.2 / 60 | -3.8 |
| oracle volume + oracle name = density-table error | 14.2 / 21.3 / 50 | -0.3 |
| oracle density only (pipeline volume x true density) = volume error | 4.9 / 12.7 / 31 | +3.0 |
| all three oracles | 0 | 0 |

### held: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.177 | 3 % |
| pipeline name -> density | 0.390 | 52 % |
| density table at oracle name/volume | 0.355 | 46 % |
| total | 0.484 | 100 % |

### held plausible: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.177 | 6 % |
| pipeline name -> density | 0.391 | 61 % |
| density table at oracle name/volume | 0.289 | 33 % |
| total | 0.438 | 100 % |

[all] table error: between-category share of SS 70 % (bias, fixable by an entry), within 30 % (spread); RMS table error 36 %; pooled within-category sd(ln d_true) 0.281 (n=147, k=77); floor LOO-category-mean density APE median/mean 9.8/27.3, in-sample 3.7/12.3
[plausible] table error: between-category share of SS 80 % (bias, fixable by an entry), within 20 % (spread); RMS table error 29 %; pooled within-category sd(ln d_true) 0.189 (n=146, k=77); floor LOO-category-mean density APE median/mean 9.4/18.0, in-sample 3.1/8.4

### kcal, held

| configuration | n | median / mean / p90 kcal APE % | median signed % |
|---|---|---|---|
| pipeline: predicted name, pipeline volume | 143 | 29.3 / 52.5 / 90 | -1.6 |
| oracle name, pipeline volume | 142 | 24.1 / 34.0 / 74 | +0.2 |
| oracle name, oracle mass (true weight x FNDDS(name)) = nutrient-lookup floor | 142 | 0.0 / 9.7 / 29 | +0.0 |
| oracle name, density table only (oracle volume) | 142 | 17.5 / 27.7 / 60 | -2.6 |
