# Per-plate calorie ladder, 21 development plate scenes (66 scored items), frozen chain FROZEN-1 (T2 capture)

Truth: MetaFood3D sheet (circular with the FNDDS table, docs/KCAL_E2E_BASELINE.md). Per-plate = one value per scene; scene-clustered percentile bootstrap, B = 10000, seed 0. Signed = 100 (pred - true) / true. Last column: median APE after removing the global bias estimated on the other 20 plates (leave-one-plate-out), i.e. what one fitted multiplicative rule would leave.

## Cumulative ladder

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | signed: mean / SD / bias share of the mean square % |
|---|---|---|---|---|---|---|
| FROZEN1 (as built, T2) | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] | 20.2 | 43.3 | 20.2 | -6.5 / 25.7 / 6 |
| + oracle names and counts (ORN_T2: same masks, A1 assignment) | 9.4 [5.7, 16.7] | 0.3 [-8.0, 5.7] | 13.4 | 30.1 | 11.8 | +0.4 / 17.2 / 0 |
| + true volume (V swap on ORN_T2) | 4.5 [3.4, 10.0] | 0.3 [-4.1, 3.9] | 8.9 | 18.9 | 5.9 | +0.9 / 12.3 / 1 |
| + true kcal per mL = density x kcal/g (E swap): matched items exact, extras left | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.3 | 0.0 | 0.0 | +0.3 / 1.3 / 6 |

## Single swaps from FROZEN1

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | signed: mean / SD / bias share of the mean square % |
|---|---|---|---|---|---|---|
| single: oracle names only (= ORN_T2) | 9.4 [5.7, 16.7] | 0.3 [-8.0, 5.7] | 13.4 | 30.1 | 11.8 | +0.4 / 17.2 / 0 |
| single: true volume only (V swap on FROZEN1) | 11.3 [4.2, 21.4] | -1.3 [-16.2, 3.1] | 18.6 | 49.2 | 13.8 | -5.8 / 26.1 / 5 |
| single: true kcal per mL only (E swap on FROZEN1, predicted volume kept) | 10.1 [5.7, 15.7] | -1.4 [-7.9, 6.9] | 10.9 | 20.9 | 10.4 | +0.3 / 13.5 / 0 |

## From the oracle-names state, one stage left in

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | signed: mean / SD / bias share of the mean square % |
|---|---|---|---|---|---|---|
| oracle names, then true volume only | 4.5 [3.4, 10.0] | 0.3 [-4.1, 3.9] | 8.9 | 18.9 | 5.9 | +0.9 / 12.3 / 1 |
| oracle names, then true kcal per mL only (volume error left) | 10.1 [5.7, 13.7] | -1.4 [-7.9, 6.9] | 10.4 | 19.8 | 10.4 | -0.3 / 12.7 / 0 |

## Other arms, same plates

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | signed: mean / SD / bias share of the mean square % |
|---|---|---|---|---|---|---|
| BASE (shipped chain, stock capture) | 32.0 [18.6, 66.7] | -31.9 [-43.9, 4.9] | 39.0 | 77.1 | 55.9 | -22.9 / 42.6 / 22 |
| CAP (shipped chain, T2 capture) | 40.8 [23.3, 48.6] | -29.1 [-45.4, -8.2] | 40.3 | 72.0 | 41.1 | -23.4 / 43.7 / 22 |
| NAM8 (T2, shipped 8B namer inside the frozen chain) | 29.8 [20.4, 49.3] | -26.5 [-49.3, -7.0] | 36.6 | 72.0 | 52.6 | -29.2 / 33.8 / 43 |
| GTM_T2 (GT masks and GT names, masks-first stage order) | 9.6 [5.2, 13.7] | -0.0 [-5.1, 8.5] | 12.8 | 27.2 | 11.1 | +1.9 / 16.8 / 1 |

## Name-set misses versus name-to-item assignment errors (items, 21 plates)

| arm | items | exact right | price right | exact: true name absent from the plate's name set | exact: present but on the wrong item | price: absent | price: wrong item |
|---|---|---|---|---|---|---|---|
| FROZEN1 | 66 | 39 | 47 | 26 | 1 | 18 | 1 |
| NAM8 | 66 | 28 | 37 | 37 | 1 | 29 | 0 |
| BASE | 66 | 23 | 31 | 39 | 4 | 31 | 4 |
| SEG | 66 | 40 | 47 | 26 | 0 | 19 | 0 |

## Item-level cost of a wrong name (FROZEN1 vs ORN_T2, same instances)

19 of 66 items carry a name that is not price-equivalent to the truth; their item kcal APE has median 57.7 % against 20.1 % for the others, and is 36.0 points (median; mean 77.7) above the oracle-name run on the same instance; items with a right name cost 0.0 points. True names of the wrong items: {'falafel': 4, 'cookies': 1, 'chicken wings': 1, 'crab cake': 1, 'tomato': 1, 'gyoza': 5, 'tofu': 1, 'quickbread': 1, 'cinnamon roll': 1, 'sausages': 2, 'melons': 1}.

## Volume, density and kcal per gram from the true-name state (plates whose items all have a table row; the others are priced by the LLM fallback)

| state (true names; N = 16 plates whose items all have a table row) | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % |
|---|---|---|---|
| true names (reference) | 11.5 [5.7, 21.9] | -1.8 [-9.4, 9.1] | 15.1 |
| + true volume | 4.1 [2.9, 10.0] | 1.5 [-3.3, 3.9] | 7.3 |
| + true volume, true density | 2.9 [1.7, 11.6] | 1.5 [-1.5, 6.7] | 5.6 |
| + true volume, density and kcal per gram | 0.0 [0.0, 0.0] | 0.0 [-0.0, 0.0] | 0.0 |
| all true except volume | 9.4 [2.7, 13.7] | -1.6 [-10.1, 3.6] | 9.9 |
| all true except density | 3.3 [2.3, 11.0] | -0.8 [-3.7, 2.3] | 6.9 |
| all true except kcal per gram | 2.9 [1.7, 11.6] | 1.5 [-1.5, 6.7] | 5.6 |

## Mass, density and kcal per gram, items whose name has a table row (re-derived kcal per gram; see the module docstring)

N items: ORN_T2 59 of 66, FROZEN1 63 of 66 (the others are priced by the LLM ingredient fallback, whose cache is not in the repository). Per-item, scene-clustered CI.

| arm | quantity | N items | median APE % [CI] | median signed % [CI] |
|---|---|---|---|---|
| ORN_T2 | mass as built: m_hat vs true mass | 59 | 18.2 [11.5, 28.1] | -5.1 [-10.3, 10.6] |
| ORN_T2 | volume error alone (V_hat vs V_true) | 59 | 9.7 [5.8, 14.9] | -0.5 [-5.8, 3.4] |
| ORN_T2 | density error alone (rho_hat = m_hat / V_hat vs rho_true) | 59 | 11.0 [7.6, 16.9] | 1.7 [-7.6, 5.5] |
| ORN_T2 | kcal per gram error alone (c_hat vs c_true) | 59 | 5.1 [0.0, 8.6] | 0.0 [-2.4, 0.0] |
| FROZEN1 | mass as built: m_hat vs true mass | 63 | 26.6 [15.7, 31.6] | -9.8 [-24.0, 3.1] |
| FROZEN1 | volume error alone (V_hat vs V_true) | 63 | 9.6 [5.8, 14.0] | -0.2 [-5.6, 3.7] |
| FROZEN1 | density error alone (rho_hat = m_hat / V_hat vs rho_true) | 63 | 17.1 [11.8, 26.5] | -7.6 [-17.1, 2.1] |
| FROZEN1 | kcal per gram error alone (c_hat vs c_true) | 63 | 9.0 [7.4, 11.4] | 0.0 [-8.6, 0.0] |

Between-name share of the variance of ln(rho_hat / rho_true) at oracle names: 0.91 (in-sample, 59 items in 23 names; inflated by small groups; MASS_BUDGET s.2a: 0.62 on 290 MetaFood3D objects).

Wrong-name channels (FROZEN1, median APE %): {"name right (price level)": {"n": 46, "mass_ape_median": 20.758319175602274, "density_ape_median": 12.359701042655097, "kcal_per_g_ape_median": 8.391608391608397}, "name wrong (price level)": {"n": 17, "mass_ape_median": 29.800575609779866, "density_ape_median": 37.79109589041095, "kcal_per_g_ape_median": 52.32198142414861}}

## Per-plate mass over the scored rows (plates whose items all have a table row)

| arm | plates | per-plate mass APE median % [CI] | signed median % [CI] |
|---|---|---|---|
| ORN_T2 | 16 | 12.5 [7.5, 21.1] | -9.6 [-14.5, 2.1] |
| FROZEN1 | 19 | 16.8 [12.3, 29.4] | -15.3 [-18.5, 0.3] |

## Width of a paired comparison on a new test set (normal approximation)

SD of the paired per-plate APE difference FROZEN1 minus oracle names on these 21 plates: 17.1 points. Half-width of the 95 % interval of a mean paired difference: N = 21: 7.3, N = 50: 4.7, N = 100: 3.4, N = 150: 2.7, N = 200: 2.4. Plates needed for 80 % power (two-sided 5 %) at a true gain of 3 / 5 / 8 points: 255 / 92 / 36.

