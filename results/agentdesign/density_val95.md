# Density rules and scale readings on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)

Density rules act at ORACLE names (ORN_T2 as built: the table's kcal per gram at the true name, the run's volume error stays in), as in `results/agentdesign/density_ceilings.md`: the candidate density value replaces the effective density (kcal = d x V_pred x c). Sources are read with the lexical search of `pipeline/tools/food_ref.py`; the oracle rows choose with the truth in view (upper bounds). Scale readings: per item the true mass replaces the predicted mass (kcal = m_true x c); per plate every predicted mass is multiplied by true total / predicted total (kcal of the whole plate, extras included, scaled by the same factor).

## Density rules at oracle names (pop55: 55 plates)

| density rule | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| oracle names, pipeline table density (reference = ORN_T2 as built) | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 9.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| true density of the item (D swap) | 6.2 [4.6, 9.6] | 0.5 [-3.1, 4.1] | 8.2 | -1.3 [-3.6, 2.1] | -1.4 [-3.5, 0.5] |
| leave-one-asset-out mean true density of the same name (a perfect per-name row) | 7.9 [6.0, 9.0] | 1.1 [-2.6, 5.0] | 9.0 | 0.4 [-1.7, 2.5] | -0.6 [-2.6, 1.2] |
| median over the sources' top rows (no choice made) | 19.3 [16.1, 22.5] | -19.3 [-22.5, -16.1] | 20.4 | 11.8 [7.8, 15.6] | 10.8 [7.2, 14.2] |
| oracle best SOURCE per item (optimistic) | 8.4 [6.6, 10.9] | -4.2 [-6.6, 1.8] | 11.1 | 0.9 [-1.7, 4.0] | 1.5 [-1.2, 4.1] |
| oracle best ROW among every returned row (very optimistic) | 6.9 [4.6, 10.9] | -4.4 [-7.3, -1.2] | 9.5 | -0.6 [-3.4, 3.6] | -0.2 [-2.8, 2.4] |

## Scale readings (pop55: 55 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| FROZEN1 as built | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| FROZEN1 as built + one total-mass reading per plate | 23.4 [14.2, 30.0] | -6.3 [-18.3, -2.4] | 25.4 | -2.9 [-10.0, 3.8] | -5.0 [-9.2, -0.5] |
| FROZEN1 as built + per-item scale reading (true mass, table kcal per gram as built) | 22.5 [11.6, 26.3] | -1.3 [-10.8, 3.4] | 22.1 | -3.7 [-15.9, 1.2] | -8.2 [-13.4, -2.8] |
| BASE as built | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 52.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| BASE as built + one total-mass reading per plate | 55.8 [46.5, 59.7] | -52.4 [-56.9, -41.3] | 57.8 | 2.8 [-4.2, 8.4] | 5.4 [-1.6, 13.3] |
| BASE as built + per-item scale reading (true mass, table kcal per gram as built) | 51.3 [43.0, 56.3] | -45.7 [-54.8, -39.9] | 59.8 | -1.7 [-9.4, 4.3] | 7.4 [-3.0, 20.2] |
| oracle names (ORN_T2) | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 9.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| oracle names (ORN_T2) + one total-mass reading per plate | 4.7 [3.0, 6.0] | 0.2 [-1.4, 3.5] | 6.1 | -2.8 [-5.7, -0.1] | -3.6 [-6.4, -1.0] |
| oracle names (ORN_T2) + per-item scale reading (true mass, table kcal per gram as built) | 1.3 [0.7, 1.4] | -1.3 [-1.4, -0.7] | 1.3 | -6.2 [-8.0, -4.2] | -8.3 [-10.7, -6.2] |

## Density rules at oracle names (pop95: 95 plates)

| density rule | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| oracle names, pipeline table density (reference = ORN_T2 as built) | 7.8 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| true density of the item (D swap) | 7.5 [5.1, 9.2] | 0.5 [-1.7, 3.1] | 8.6 | -0.3 [-2.4, 1.6] | -0.8 [-2.4, 0.8] |
| leave-one-asset-out mean true density of the same name (a perfect per-name row) | 8.2 [6.9, 9.0] | 0.7 [-1.5, 2.8] | 9.0 | 0.4 [-1.2, 1.8] | -0.4 [-1.9, 1.2] |
| median over the sources' top rows (no choice made) | 19.4 [17.0, 22.3] | -19.4 [-22.3, -17.0] | 20.3 | 11.6 [8.9, 14.9] | 11.0 [8.5, 13.4] |
| oracle best SOURCE per item (optimistic) | 8.9 [7.4, 11.1] | -3.1 [-6.6, 0.0] | 11.2 | 1.0 [-0.5, 3.6] | 1.9 [0.1, 3.6] |
| oracle best ROW among every returned row (very optimistic) | 7.7 [6.9, 10.7] | -4.6 [-7.6, -1.9] | 9.9 | -0.1 [-1.3, 2.8] | 0.5 [-1.3, 2.3] |

## Scale readings (pop95: 95 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| FROZEN1 as built | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| FROZEN1 as built + one total-mass reading per plate | 23.6 [21.1, 28.8] | -11.1 [-21.3, -5.0] | 26.9 | -7.5 [-12.5, -0.6] | -5.4 [-9.1, -1.2] |
| FROZEN1 as built + per-item scale reading (true mass, table kcal per gram as built) | 20.8 [15.6, 26.2] | -4.3 [-11.6, -0.6] | 24.3 | -10.3 [-16.6, -2.5] | -8.0 [-12.5, -3.1] |
| BASE as built | 54.3 [49.8, 57.8] | -51.6 [-55.8, -44.0] | 51.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| BASE as built + one total-mass reading per plate | 53.1 [47.0, 57.5] | -49.3 [-55.9, -43.9] | 54.8 | -1.2 [-6.5, 3.3] | 2.9 [-1.9, 8.3] |
| BASE as built + per-item scale reading (true mass, table kcal per gram as built) | 50.0 [43.0, 56.0] | -45.0 [-54.2, -39.3] | 53.8 | -4.3 [-11.1, 1.2] | 2.0 [-5.2, 10.3] |
| oracle names (ORN_T2) | 7.8 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| oracle names (ORN_T2) + one total-mass reading per plate | 4.2 [3.2, 5.4] | 0.6 [-1.4, 2.2] | 6.0 | -3.6 [-4.9, -1.7] | -3.4 [-5.4, -1.5] |
| oracle names (ORN_T2) + per-item scale reading (true mass, table kcal per gram as built) | 1.1 [0.9, 1.3] | -1.1 [-1.3, -0.9] | 1.5 | -6.7 [-7.6, -5.1] | -7.8 [-9.6, -6.2] |

