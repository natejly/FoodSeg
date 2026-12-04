# Density ceilings on the MetaFood3D objects (oracle name, ground-truth volume): median mass APE = density APE, %

N = 290 non-bowl objects in 101 categories (282 with plausible true density 0.15-1.6 g/mL; 147 in the held-out half of MASS_BUDGET). Category-clustered bootstrap CI. The pipeline row reproduces MASS_BUDGET s.2 ('table error alone' 14.6 after the changes). Sources are read with the lexical search of pipeline/tools/food_ref.py (top rows within a score margin per source); 'median over sources' uses the hand-table bulk and material values, the FNDDS cup density, AUSNUT and FAO/INFOODS rows that matched; the oracle rows choose with the truth in view and are upper bounds, not estimates.

| variant | N | median APE % [CI] | mean APE % | median, plausible GT | median, held-out half |
|---|---|---|---|---|---|
| pipeline table at the oracle name (hand table, kind rules) | 290 | 14.6 [12.0, 18.7] | 24.7 | 14.2 | 14.2 |
| LOO category mean true density (a perfect per-name row, 1-2 other objects) | 287 | 10.4 [7.8, 15.2] | 26.7 | 10.1 | 10.0 |
| oracle kind per item (best of 7 kinds, optimistic) | 290 | 8.2 [6.5, 10.0] | 16.7 | 7.4 | 7.5 |
| LOO category kind (best kind of the other objects of the category) | 287 | 12.6 [10.2, 16.4] | 23.1 | 12.3 | 11.6 |
| median over the sources' top rows (no choice made) | 290 | 21.9 [19.0, 26.7] | 32.9 | 21.0 | 20.3 |
| oracle best SOURCE per item (optimistic) | 290 | 8.9 [7.1, 10.5] | 16.2 | 8.6 | 9.2 |
| oracle best ROW among every returned row (very optimistic) | 290 | 7.4 [5.0, 9.2] | 14.2 | 7.1 | 7.5 |
| one fixed source for every item: hand_table | 290 | 23.0 [19.0, 26.6] | 31.4 | 22.3 | 22.2 |
| one fixed source for every item: hand_fao15 | 39 | 33.6 [19.8, 55.3] | 62.1 | 32.1 | 30.6 |
| one fixed source for every item: fndds_cup | 266 | 26.8 [23.6, 29.8] | 35.6 | 26.3 | 26.7 |
| one fixed source for every item: ausnut | 263 | 29.4 [24.4, 32.6] | 37.5 | 28.1 | 28.0 |
| one fixed source for every item: fao_infoods | 146 | 27.2 [21.3, 38.5] | 43.3 | 26.6 | 32.9 |
| one fixed source for every item: hand_material | 245 | 32.0 [21.7, 53.6] | 70.8 | 30.3 | 27.4 |

## The same alternatives on the development plates at oracle names (per-plate kcal; N = 16 plates whose items all have a table row)

Convention of eval.kcal_e2e_plated (m = v rho with v the reported volume, k = m c, c the table kcal per gram at the oracle name). The volume error of the run stays in; extras unchanged. Medians over this few plates move by several points with a single plate (look at the mean and the CI).

| alternative | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % |
|---|---|---|---|
| oracle names, pipeline table density and kind rules (reference) | 11.5 [5.7, 21.9] | -1.8 [-9.4, 9.1] | 15.1 |
| true density of the object (D swap: m = rho_true V_hat) | 13.2 [7.0, 16.2] | -0.6 [-7.2, 15.2] | 11.5 |
| LOO category mean true density (a perfect per-name row from 1-2 other objects) | 9.6 [7.2, 17.6] | -5.1 [-10.3, 8.1] | 15.8 |
| median over the sources' top rows (no choice made) | 14.6 [12.8, 32.6] | -11.1 [-16.1, 12.6] | 23.4 |
| oracle best SOURCE per item (optimistic) | 11.7 [7.4, 25.6] | 5.7 [-7.4, 16.2] | 16.9 |
| oracle best ROW among every returned row (very optimistic) | 12.4 [8.3, 20.7] | 5.5 [-8.3, 13.6] | 15.5 |
| oracle kind per item (best of 7 kinds, optimistic) | 10.1 [4.6, 21.6] | 1.6 [-8.4, 8.5] | 12.6 |
| LOO category kind (best kind of the other objects of the category) | 7.8 [3.8, 21.3] | -0.9 [-12.1, 4.6] | 12.3 |
| count x kcal per piece (median of the other objects of the category; true count; replaces volume x density x kcal/g) | 20.3 [7.1, 36.8] | 11.5 [-1.9, 29.2] | 27.3 |
| per-item scale reading (m = true mass, table kcal per gram) | 2.9 [1.7, 11.6] | 1.5 [-1.5, 6.7] | 5.6 |
| one total-mass reading per plate (all item masses scaled by true total / predicted total) | 6.0 [3.8, 10.9] | 3.0 [-3.8, 10.8] | 9.5 |

