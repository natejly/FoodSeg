### held, all non-bowl objects (n=147)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 21.5 / 31.4 / 73 | +0.1 |
| oracle name only | 22.0 / 29.5 / 64 | +0.4 |
| oracle volume only (pred name) | 16.7 / 27.2 / 63 | -4.2 |
| oracle volume + oracle name = density-table error | 14.3 / 23.2 / 54 | -0.6 |
| oracle density only (pipeline volume x true density) = volume error | 4.9 / 12.9 / 32 | +3.2 |
| all three oracles | 0 | 0 |

### held, GT-density-plausible objects (0.15 <= weight/volume <= 1.6) (n=146)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 21.2 / 31.0 / 71 | +0.2 |
| oracle name only | 21.9 / 29.1 / 61 | +0.4 |
| oracle volume only (pred name) | 16.3 / 26.7 / 60 | -3.8 |
| oracle volume + oracle name = density-table error | 14.2 / 22.7 / 53 | -0.6 |
| oracle density only (pipeline volume x true density) = volume error | 4.9 / 12.7 / 31 | +3.0 |
| all three oracles | 0 | 0 |

### held: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.177 | 3 % |
| pipeline name -> density | 0.413 | 49 % |
| density table at oracle name/volume | 0.396 | 49 % |
| total | 0.512 | 100 % |

### held plausible: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.177 | 7 % |
| pipeline name -> density | 0.409 | 56 % |
| density table at oracle name/volume | 0.340 | 38 % |
| total | 0.447 | 100 % |

[all] table error: between-category share of SS 76 % (bias, fixable by an entry), within 24 % (spread); RMS table error 40 %; pooled within-category sd(ln d_true) 0.281 (n=147, k=77); floor LOO-category-mean density APE median/mean 9.8/27.3, in-sample 3.7/12.3
[plausible] table error: between-category share of SS 85 % (bias, fixable by an entry), within 15 % (spread); RMS table error 35 %; pooled within-category sd(ln d_true) 0.189 (n=146, k=77); floor LOO-category-mean density APE median/mean 9.4/18.0, in-sample 3.1/8.4

### kcal, held

| configuration | n | median / mean / p90 kcal APE % | median signed % |
|---|---|---|---|
| pipeline: predicted name, pipeline volume | 143 | 31.5 / 53.0 / 92 | -1.6 |
| oracle name, pipeline volume | 142 | 26.1 / 35.2 / 75 | -0.8 |
| oracle name, oracle mass (true weight x FNDDS(name)) = nutrient-lookup floor | 142 | 0.0 / 9.7 / 29 | +0.0 |
| oracle name, density table only (oracle volume) | 142 | 18.7 / 29.2 / 64 | -5.8 |
