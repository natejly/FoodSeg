# Per-plate calorie ladder on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)

Source: `results/frozen/val/kcal_inputs.csv`, `kcal_scenes.csv`; code `pipeline/tools/agentdesign_val.py`. Truth = MetaFood3D sheet (its kcal per gram is the FNDDS row the table prices from: circular, optimistic). Per-plate = one value per scene; scene-clustered percentile bootstrap, B = 10000, seed 0. Signed = 100 (pred - true) / true of the plate total. 'LOO global factor' = median APE after removing the global bias estimated on the OTHER plates; its gain is paired. Population pop55 = the 55 scenes of the kcal population (no mass-suspect item; the table's per-plate columns); pop95 = all 95 scenes (sensitivity S7, mass-suspect items included).

## Checks of the pricing tool

```
{
 "own_name_mass_reproduced|BASE": [
  381,
  381
 ],
 "own_name_mass_reproduced|CAP": [
  381,
  381
 ],
 "own_name_mass_reproduced|SEG": [
  381,
  381
 ],
 "own_name_mass_reproduced|FROZEN1": [
  381,
  381
 ],
 "own_name_mass_reproduced|NAM8": [
  381,
  381
 ],
 "own_name_mass_reproduced|GTM_T0": [
  381,
  381
 ],
 "own_name_mass_reproduced|GTM_T2": [
  381,
  381
 ],
 "own_name_mass_reproduced|ORN_T0": [
  381,
  381
 ],
 "own_name_mass_reproduced|ORN_T2": [
  381,
  381
 ],
 "FROZEN1_repriced_at_ORN_T2_names_vs_ORN_T2_kcal": {
  "items_same_instance_and_volume": 374,
  "equal_1e6": 374,
  "within_1pct": 374,
  "items_total": 381
 },
 "SEG_repriced_at_ORN_T0_names_vs_ORN_T0_kcal": {
  "items_same_instance_and_volume": 374,
  "equal_1e6": 374,
  "within_1pct": 374,
  "items_total": 381
 }
}
```

## As built, every arm (pop55: 55 plates)

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| BASE | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 52.5 | 92.4 | 36.7 | 16.3 [-1.0, 31.4] | -36.4 / 49.7 / 35 |
| CAP | 52.5 [47.7, 63.3] | -49.4 [-56.2, -36.8] | 51.5 | 82.6 | 41.5 | 11.0 [-1.9, 24.2] | -37.1 / 45.8 / 40 |
| SEG | 27.4 [20.2, 34.8] | -22.1 [-32.7, -17.6] | 30.3 | 52.3 | 24.9 | 2.4 [-7.8, 12.6] | -22.1 / 27.3 / 40 |
| FROZEN1 | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 | 55.4 | 27.6 | -1.3 [-12.0, 10.6] | -19.5 / 29.8 / 30 |
| NAM8 | 47.7 [31.0, 51.2] | -45.2 [-50.7, -29.7] | 42.4 | 71.5 | 41.1 | 6.5 [-14.7, 19.9] | -35.2 / 34.4 / 51 |
| GTM_T0 | 9.8 [5.9, 11.5] | 5.4 [-0.1, 10.8] | 11.5 | 27.8 | 8.1 | 1.7 [-2.3, 4.3] | +6.1 / 14.0 / 16 |
| GTM_T2 | 7.6 [5.7, 9.4] | 2.3 [-0.5, 5.5] | 9.8 | 21.6 | 7.2 | 0.4 [-1.6, 1.9] | +2.1 / 12.9 / 3 |
| ORN_T0 | 8.7 [5.7, 9.4] | 4.4 [0.1, 9.2] | 10.6 | 27.3 | 7.0 | 1.7 [-1.8, 3.5] | +5.1 / 13.6 / 12 |
| ORN_T2 | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 9.7 | 21.9 | 7.0 | 0.5 [-1.1, 1.1] | +1.0 / 13.0 / 1 |

## As built, every arm (pop95: 95 plates)

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| BASE | 54.3 [49.8, 57.8] | -51.6 [-55.8, -44.0] | 51.9 | 78.6 | 36.6 | 17.6 [6.8, 28.5] | -36.8 / 46.3 / 39 |
| CAP | 52.5 [49.4, 61.9] | -51.7 [-54.9, -43.2] | 51.6 | 80.0 | 41.9 | 10.6 [0.6, 22.2] | -36.6 / 47.4 / 37 |
| SEG | 30.7 [22.1, 34.8] | -26.9 [-32.7, -18.5] | 32.0 | 57.7 | 23.4 | 7.2 [-3.4, 12.1] | -20.8 / 31.5 / 30 |
| FROZEN1 | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 | 57.2 | 25.6 | 5.5 [-2.0, 13.1] | -21.7 / 30.8 / 33 |
| NAM8 | 45.2 [39.5, 51.5] | -42.0 [-48.5, -30.2] | 45.3 | 76.8 | 36.7 | 8.5 [-4.8, 18.0] | -30.2 / 44.1 / 32 |
| GTM_T0 | 8.8 [5.9, 10.6] | 5.1 [1.9, 8.7] | 10.7 | 23.7 | 7.4 | 1.4 [-1.8, 3.6] | +4.9 / 13.6 / 12 |
| GTM_T2 | 6.9 [5.7, 8.5] | 1.5 [-0.5, 4.4] | 9.3 | 19.5 | 7.0 | -0.1 [-0.9, 1.2] | +1.1 / 12.5 / 1 |
| ORN_T0 | 8.6 [5.8, 9.4] | 4.0 [0.3, 6.6] | 10.2 | 22.7 | 7.3 | 1.3 [-1.3, 2.5] | +4.1 / 13.5 / 8 |
| ORN_T2 | 7.8 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 20.4 | 7.7 | 0.1 [-0.6, 0.3] | -0.2 / 12.6 / 0 |

#### Ladder pop55: FROZEN1, 55 plates, 226 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 | 55.4 | 27.6 | -1.3 [-12.0, 10.6] | -19.5 / 29.8 / 30 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 7.5 [5.3, 9.0] | 1.2 [-2.4, 4.4] | 9.7 | 21.9 | 7.0 | 0.5 [-1.1, 1.1] | +1.0 / 13.0 / 1 |
| + true volume | 6.9 [3.5, 9.0] | -1.3 [-2.3, 0.2] | 7.0 | 13.2 | 6.9 | -0.0 [-1.4, 1.2] | +0.3 / 9.0 / 0 |
| + true density | 1.3 [0.7, 1.4] | -1.3 [-1.4, -0.7] | 1.3 | 2.6 | 0.7 | 0.6 [-0.1, 0.8] | -1.2 / 1.1 / 54 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | -0.0 / 0.0 / 3 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 7.5 [5.3, 9.0] | 1.2 [-2.4, 4.4] | 9.7 | 21.9 | 7.0 | 0.5 [-1.1, 1.1] | +1.0 / 13.0 / 1 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 | 55.4 | 27.6 | -1.3 [-12.0, 10.6] | -19.5 / 29.8 / 30 |
| true volume only | 27.8 [21.8, 35.2] | -21.8 [-30.1, -13.4] | 30.3 | 54.7 | 21.6 | 6.2 [-5.4, 13.3] | -19.5 / 29.0 / 31 |
| true density only | 18.9 [13.5, 28.5] | -4.3 [-10.6, 3.1] | 24.8 | 53.4 | 22.7 | -3.8 [-6.4, 3.3] | +0.8 / 32.2 / 0 |
| true kcal per gram only | 21.6 [19.8, 24.6] | -21.6 [-24.6, -19.8] | 23.1 | 37.4 | 10.1 | 11.5 [8.4, 17.0] | -21.4 / 14.3 / 69 |
| true density and kcal per gram only (true kcal per mL) | 7.5 [4.7, 9.3] | 0.4 [-1.1, 4.5] | 8.1 | 16.5 | 7.1 | 0.4 [-0.9, 0.4] | +0.8 / 10.8 / 0 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 7.5 [4.7, 9.3] | 0.4 [-1.1, 4.5] | 8.1 | 16.5 | 7.1 | 0.4 [-0.9, 0.4] | +0.8 / 10.8 / 0 |
| all true except density (names priced) | 7.6 [2.9, 9.6] | 0.5 [-1.0, 1.5] | 7.1 | 13.7 | 7.7 | -0.1 [-0.4, 0.5] | +1.5 / 9.5 / 3 |
| all true except kcal per gram (names priced) | 1.3 [0.7, 1.4] | -1.3 [-1.4, -0.7] | 1.3 | 2.6 | 0.7 | 0.6 [-0.1, 0.8] | -1.2 / 1.1 / 54 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 9.7 | 21.9 | 7.0 | 0.5 [-1.1, 1.1] | +1.0 / 13.0 / 1 |
| ORN_T2 + true volume | 6.9 [3.5, 9.0] | -1.3 [-2.3, 0.2] | 7.0 | 13.2 | 6.9 | -0.0 [-1.4, 1.2] | +0.3 / 9.0 / 0 |
| ORN_T2 + true volume, true density | 1.3 [0.7, 1.4] | -1.3 [-1.4, -0.7] | 1.3 | 2.6 | 0.7 | 0.6 [-0.1, 0.8] | -1.2 / 1.1 / 54 |
| ORN_T2: all true except volume | 7.5 [4.7, 9.3] | 0.4 [-1.1, 4.5] | 8.1 | 16.5 | 7.1 | 0.4 [-0.9, 0.4] | +0.8 / 10.8 / 0 |

#### Ladder pop55: BASE, 55 plates, 226 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 52.5 | 92.4 | 36.7 | 16.3 [-1.0, 31.4] | -36.4 / 49.7 / 35 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 8.9 [5.7, 9.4] | 4.4 [-0.1, 9.2] | 10.7 | 25.9 | 7.5 | 1.4 [-2.3, 3.7] | +4.7 / 13.8 / 11 |
| + true volume | 3.5 [1.8, 8.4] | -0.0 [-1.3, 1.7] | 6.5 | 14.2 | 3.5 | -0.1 [-0.1, -0.1] | +1.6 / 9.3 / 3 |
| + true density | 1.4 [1.1, 1.9] | -0.7 [-1.3, -0.2] | 2.4 | 5.7 | 1.1 | 0.2 [0.0, 0.7] | +0.5 / 3.8 / 1 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1.7 | 7.9 | 0.0 | 0.0 [0.0, 0.0] | +1.7 / 3.8 / 17 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 8.9 [5.7, 9.4] | 4.4 [-0.1, 9.2] | 10.7 | 25.9 | 7.5 | 1.4 [-2.3, 3.7] | +4.7 / 13.8 / 11 |
| true name-to-item assignment of the arm's own name set (15 wrong items fixed; the others' true names are not in the plate's names) | 52.9 [44.0, 56.2] | -50.5 [-55.0, -39.1] | 53.0 | 87.0 | 40.7 | 12.2 [-0.8, 29.6] | -37.3 / 50.1 / 36 |
| true volume only | 53.2 [43.5, 62.6] | -51.9 [-57.4, -37.7] | 49.7 | 85.0 | 34.0 | 19.2 [-6.0, 30.6] | -38.3 / 42.2 / 45 |
| true density only | 49.2 [41.1, 56.2] | -46.5 [-53.5, -35.4] | 64.9 | 92.7 | 36.1 | 13.1 [0.3, 28.1] | -22.1 / 105.8 / 4 |
| true kcal per gram only | 19.0 [15.5, 24.2] | 9.2 [-5.9, 19.0] | 28.7 | 82.8 | 16.9 | 2.2 [-2.6, 6.1] | +15.6 / 41.2 / 13 |
| true density and kcal per gram only (true kcal per mL) | 8.9 [6.5, 10.5] | 5.5 [1.8, 8.9] | 10.5 | 23.1 | 6.8 | 2.2 [-1.6, 4.1] | +4.9 / 12.3 / 14 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 8.9 [6.5, 10.5] | 5.5 [1.8, 8.9] | 10.5 | 23.1 | 6.8 | 2.2 [-1.6, 4.1] | +4.9 / 12.3 / 14 |
| all true except density (names priced) | 3.6 [2.4, 8.9] | 1.0 [0.4, 3.1] | 7.0 | 16.4 | 4.0 | -0.4 [-1.1, 1.0] | +2.9 / 9.8 / 8 |
| all true except kcal per gram (names priced) | 1.4 [1.1, 1.9] | -0.7 [-1.3, -0.2] | 2.4 | 5.7 | 1.1 | 0.2 [0.0, 0.7] | +0.5 / 3.8 / 1 |

#### Ladder pop95: FROZEN1, 95 plates, 381 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 | 57.2 | 25.6 | 5.5 [-2.0, 13.1] | -21.7 / 30.8 / 33 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 7.9 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 20.4 | 8.0 | -0.1 [-0.6, 0.3] | -0.2 / 12.7 / 0 |
| + true volume | 6.6 [4.8, 9.0] | -2.3 [-3.7, -1.2] | 7.6 | 15.5 | 6.3 | 0.3 [-1.2, 1.8] | -1.3 / 9.6 / 2 |
| + true density | 1.1 [0.9, 1.3] | -1.1 [-1.3, -0.9] | 1.5 | 3.1 | 0.7 | 0.4 [0.1, 0.7] | -1.4 / 1.7 / 39 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | +0.0 / 0.2 / 2 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 7.9 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 20.4 | 8.0 | -0.1 [-0.6, 0.3] | -0.2 / 12.7 / 0 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 | 57.2 | 25.6 | 5.5 [-2.0, 13.1] | -21.7 / 30.8 / 33 |
| true volume only | 33.8 [27.8, 38.2] | -27.8 [-34.7, -21.8] | 32.7 | 55.9 | 23.4 | 10.4 [4.1, 14.9] | -22.3 / 29.6 / 36 |
| true density only | 18.9 [15.5, 25.2] | -4.3 [-11.3, -0.0] | 26.4 | 52.3 | 20.7 | -1.8 [-5.0, 2.2] | +1.8 / 37.0 / 0 |
| true kcal per gram only | 23.5 [21.3, 26.8] | -23.5 [-26.8, -21.3] | 24.8 | 38.9 | 10.5 | 13.1 [9.7, 17.8] | -23.5 / 14.1 / 74 |
| true density and kcal per gram only (true kcal per mL) | 7.7 [5.9, 9.3] | 2.1 [-0.8, 4.0] | 8.8 | 17.7 | 7.0 | 0.6 [-0.8, 1.7] | +1.5 / 11.4 / 2 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 7.7 [5.9, 9.3] | 2.1 [-0.8, 4.0] | 8.8 | 17.7 | 7.0 | 0.6 [-0.8, 1.7] | +1.5 / 11.4 / 2 |
| all true except density (names priced) | 6.9 [4.3, 8.9] | -1.1 [-2.9, 0.5] | 7.5 | 14.8 | 7.0 | -0.1 [-1.3, 1.0] | +0.1 / 9.6 / 0 |
| all true except kcal per gram (names priced) | 1.1 [0.9, 1.3] | -1.1 [-1.3, -0.9] | 1.5 | 3.1 | 0.7 | 0.4 [0.1, 0.7] | -1.4 / 1.7 / 39 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 7.8 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | 20.4 | 7.7 | 0.1 [-0.6, 0.3] | -0.2 / 12.6 / 0 |
| ORN_T2 + true volume | 6.9 [4.8, 9.0] | -2.3 [-3.7, -1.2] | 7.7 | 15.5 | 6.3 | 0.6 [-0.8, 1.8] | -1.3 / 9.6 / 2 |
| ORN_T2 + true volume, true density | 1.1 [0.9, 1.3] | -1.1 [-1.3, -0.9] | 1.5 | 3.5 | 0.7 | 0.4 [0.1, 0.7] | -1.4 / 1.8 / 36 |
| ORN_T2: all true except volume | 7.7 [5.9, 9.3] | 2.1 [-0.8, 4.0] | 8.8 | 17.7 | 7.0 | 0.6 [-0.8, 1.7] | +1.5 / 11.3 / 2 |

#### Ladder pop95: BASE, 95 plates, 381 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 54.3 [49.8, 57.8] | -51.6 [-55.8, -44.0] | 51.9 | 78.6 | 36.6 | 17.6 [6.8, 28.5] | -36.8 / 46.3 / 39 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 8.7 [6.0, 9.4] | 3.5 [-0.1, 6.4] | 10.2 | 22.7 | 7.7 | 1.0 [-1.6, 2.0] | +3.8 / 13.5 / 7 |
| + true volume | 4.5 [3.3, 6.6] | -1.3 [-2.3, -0.0] | 6.9 | 15.6 | 4.0 | 0.4 [-0.8, 1.2] | -0.7 / 9.5 / 1 |
| + true density | 1.3 [1.1, 1.4] | -0.7 [-1.1, -0.3] | 2.5 | 6.8 | 1.0 | 0.3 [0.0, 0.6] | +0.0 / 3.9 / 0 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1.5 | 6.8 | 0.0 | 0.0 [0.0, 0.0] | +1.5 / 3.4 / 15 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 8.7 [6.0, 9.4] | 3.5 [-0.1, 6.4] | 10.2 | 22.7 | 7.7 | 1.0 [-1.6, 2.0] | +3.8 / 13.5 / 7 |
| true name-to-item assignment of the arm's own name set (29 wrong items fixed; the others' true names are not in the plate's names) | 54.3 [49.8, 57.8] | -52.9 [-55.8, -45.7] | 52.3 | 75.5 | 34.8 | 19.5 [7.1, 24.9] | -38.5 / 45.8 / 41 |
| true volume only | 56.0 [50.3, 62.3] | -53.2 [-57.4, -46.5] | 50.2 | 76.0 | 37.2 | 18.7 [6.5, 28.0] | -39.2 / 41.0 / 48 |
| true density only | 49.1 [41.1, 56.2] | -43.8 [-52.2, -35.1] | 57.0 | 77.7 | 36.3 | 12.8 [3.3, 21.8] | -25.1 / 85.2 / 8 |
| true kcal per gram only | 18.2 [15.7, 21.4] | 4.9 [-5.0, 11.3] | 27.1 | 60.5 | 19.0 | -0.7 [-2.3, 2.5] | +11.4 / 38.8 / 8 |
| true density and kcal per gram only (true kcal per mL) | 8.9 [6.6, 10.4] | 6.0 [3.5, 8.9] | 10.7 | 22.9 | 6.5 | 2.4 [-0.6, 3.8] | +6.3 / 12.3 / 21 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 8.9 [6.6, 10.4] | 6.0 [3.5, 8.9] | 10.7 | 22.9 | 6.5 | 2.4 [-0.6, 3.8] | +6.3 / 12.3 / 21 |
| all true except density (names priced) | 4.5 [3.3, 8.3] | 0.4 [-1.1, 0.8] | 7.0 | 15.6 | 4.7 | -0.2 [-0.4, 0.4] | +0.7 / 9.6 / 1 |
| all true except kcal per gram (names priced) | 1.3 [1.1, 1.4] | -0.7 [-1.1, -0.3] | 2.5 | 6.8 | 1.0 | 0.3 [0.0, 0.6] | +0.0 / 3.9 / 0 |

## Without falafel (pop55)

Scenes with at least one falafel item: 39 of 55; scenes without: 16.

#### pop55, scenes WITHOUT any falafel item: FROZEN1, 16 plates, 62 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 17.4 [12.2, 27.1] | -9.7 [-22.7, 5.4] | 21.0 | 41.6 | 18.8 | -1.4 [-14.9, 6.0] | -9.7 / 24.6 / 14 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 17.4 [12.0, 22.3] | 0.8 [-13.6, 21.2] | 16.8 | 28.3 | 18.8 | -1.5 [-1.6, -0.2] | +3.8 / 20.1 / 3 |
| + true volume | 11.6 [8.4, 12.9] | -0.1 [-9.0, 11.2] | 11.6 | 16.6 | 15.0 | -3.4 [-4.0, -2.8] | +1.2 / 13.2 / 1 |
| + true density | 1.8 [0.7, 2.7] | -1.8 [-2.7, -0.6] | 1.9 | 3.7 | 1.2 | 0.6 [-0.7, 1.6] | -1.8 / 1.5 / 58 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | -0.0 / 0.0 / 0 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 17.4 [12.0, 22.3] | 0.8 [-13.6, 21.2] | 16.8 | 28.3 | 18.8 | -1.5 [-1.6, -0.2] | +3.8 / 20.1 / 3 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 17.4 [12.2, 27.1] | -9.7 [-22.7, 5.4] | 21.0 | 41.6 | 18.8 | -1.4 [-14.9, 6.0] | -9.7 / 24.6 / 14 |
| true volume only | 12.5 [8.7, 21.9] | -11.5 [-17.4, -7.5] | 17.8 | 37.7 | 5.3 | 7.2 [-10.1, 9.9] | -12.1 / 18.6 / 30 |
| true density only | 22.6 [10.2, 53.2] | 3.2 [-10.2, 53.2] | 31.6 | 65.3 | 27.6 | -5.0 [-6.9, -2.4] | +14.3 / 40.5 / 11 |
| true kcal per gram only | 16.8 [12.4, 21.2] | -16.8 [-21.2, -12.3] | 17.3 | 24.1 | 9.4 | 7.4 [0.1, 12.5] | -15.3 / 12.4 / 60 |
| true density and kcal per gram only (true kcal per mL) | 8.6 [2.3, 13.2] | -0.8 [-3.3, 10.4] | 9.1 | 20.8 | 8.7 | -0.1 [-0.9, 0.7] | +2.0 / 12.2 / 3 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 8.6 [2.3, 13.2] | -0.8 [-3.3, 10.4] | 9.1 | 20.8 | 8.7 | -0.1 [-0.9, 0.7] | +2.0 / 12.2 / 3 |
| all true except density (names priced) | 11.0 [8.7, 12.9] | 2.9 [-8.3, 12.2] | 12.2 | 18.2 | 16.0 | -5.0 [-7.1, -3.5] | +3.2 / 13.8 / 5 |
| all true except kcal per gram (names priced) | 1.8 [0.7, 2.7] | -1.8 [-2.7, -0.6] | 1.9 | 3.7 | 1.2 | 0.6 [-0.7, 1.6] | -1.8 / 1.5 / 58 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 17.4 [12.0, 22.3] | 0.8 [-13.6, 21.2] | 16.8 | 28.3 | 18.8 | -1.5 [-1.6, -0.2] | +3.8 / 20.1 / 3 |
| ORN_T2 + true volume | 11.6 [8.4, 12.9] | -0.1 [-9.0, 11.2] | 11.6 | 16.6 | 15.0 | -3.4 [-4.0, -2.8] | +1.2 / 13.2 / 1 |
| ORN_T2 + true volume, true density | 1.8 [0.7, 2.7] | -1.8 [-2.7, -0.6] | 1.9 | 3.7 | 1.2 | 0.6 [-0.7, 1.6] | -1.8 / 1.5 / 58 |
| ORN_T2: all true except volume | 8.6 [2.3, 13.2] | -0.8 [-3.3, 10.4] | 9.1 | 20.8 | 8.7 | -0.1 [-0.9, 0.7] | +2.0 / 12.2 / 3 |

#### pop55, falafel items removed from every plate (their true and predicted kcal; extras kept): FROZEN1, 55 plates, 173 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 23.6 [14.2, 32.6] | 5.4 [-6.3, 17.1] | 33.9 | 69.6 | 26.5 | -2.9 [-4.2, 3.9] | +16.7 / 50.4 / 10 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 13.0 [8.9, 16.3] | 6.7 [1.8, 12.7] | 13.8 | 24.3 | 11.7 | 1.3 [-1.9, 5.5] | +6.2 / 15.6 / 14 |
| + true volume | 10.9 [8.1, 12.8] | 6.8 [3.3, 8.8] | 11.9 | 21.5 | 7.2 | 3.7 [0.5, 5.9] | +3.6 / 14.0 / 6 |
| + true density | 2.7 [2.3, 3.0] | -2.7 [-3.0, -1.9] | 2.8 | 3.9 | 1.1 | 1.7 [1.1, 2.1] | -2.4 / 2.6 / 47 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | -0.0 / 0.0 / 3 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 13.0 [8.9, 16.3] | 6.7 [1.8, 12.7] | 13.8 | 24.3 | 11.7 | 1.3 [-1.9, 5.5] | +6.2 / 15.6 / 14 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 23.6 [14.2, 32.6] | 5.4 [-6.3, 17.1] | 33.9 | 69.6 | 26.5 | -2.9 [-4.2, 3.9] | +16.7 / 50.4 / 10 |
| true volume only | 24.4 [14.4, 32.7] | -6.3 [-10.7, 14.4] | 34.9 | 65.5 | 23.1 | 1.3 [-7.5, 4.8] | +15.2 / 49.9 / 9 |
| true density only | 33.9 [18.6, 54.3] | 24.1 [15.9, 54.3] | 43.9 | 94.7 | 26.5 | 7.3 [-6.9, 26.2] | +36.7 / 42.9 / 42 |
| true kcal per gram only | 15.7 [12.6, 18.6] | -14.4 [-18.2, -12.1] | 17.2 | 26.6 | 7.3 | 8.5 [4.0, 11.4] | -11.5 / 19.1 / 27 |
| true density and kcal per gram only (true kcal per mL) | 6.1 [4.3, 8.7] | 2.1 [-1.0, 5.5] | 8.2 | 18.0 | 6.1 | -0.1 [-1.5, 1.3] | +2.7 / 10.9 / 6 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 6.1 [4.3, 8.7] | 2.1 [-1.0, 5.5] | 8.2 | 18.0 | 6.1 | -0.1 [-1.5, 1.3] | +2.7 / 10.9 / 6 |
| all true except density (names priced) | 11.3 [10.2, 13.8] | 9.2 [6.3, 11.2] | 13.1 | 23.2 | 7.2 | 4.1 [1.9, 7.1] | +5.9 / 14.0 / 15 |
| all true except kcal per gram (names priced) | 2.7 [2.3, 3.0] | -2.7 [-3.0, -1.9] | 2.8 | 3.9 | 1.1 | 1.7 [1.1, 2.1] | -2.4 / 2.6 / 47 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 13.0 [8.9, 16.3] | 6.7 [1.8, 12.7] | 13.8 | 24.3 | 11.7 | 1.3 [-1.9, 5.4] | +6.2 / 15.6 / 14 |
| ORN_T2 + true volume | 10.9 [8.1, 12.8] | 6.8 [3.3, 8.8] | 11.9 | 21.5 | 7.2 | 3.7 [0.5, 5.9] | +3.6 / 13.9 / 6 |
| ORN_T2 + true volume, true density | 2.7 [2.3, 3.0] | -2.7 [-3.0, -1.9] | 2.8 | 3.9 | 1.1 | 1.7 [1.1, 2.1] | -2.4 / 2.6 / 47 |
| ORN_T2: all true except volume | 6.1 [4.3, 8.7] | 2.1 [-1.0, 5.5] | 8.2 | 18.0 | 6.1 | -0.1 [-1.5, 1.3] | +2.7 / 10.9 / 6 |

#### pop55, scenes WITHOUT any falafel item: BASE, 16 plates, 62 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 29.5 [23.3, 45.5] | -23.8 [-31.4, 4.6] | 47.7 | 108.0 | 23.6 | 5.9 [-13.3, 18.8] | +6.2 / 68.7 / 1 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 15.8 [6.1, 26.5] | 5.1 [-6.1, 26.5] | 17.6 | 30.4 | 19.0 | -3.2 [-4.9, 5.5] | +9.3 / 20.4 / 17 |
| + true volume | 5.9 [1.7, 12.8] | 1.8 [-0.6, 12.7] | 9.7 | 25.5 | 7.4 | -1.4 [-1.9, 1.8] | +4.5 / 13.3 / 10 |
| + true density | 3.6 [1.9, 6.9] | 0.1 [-2.6, 5.9] | 4.7 | 10.2 | 4.1 | -0.6 [-0.6, -0.5] | +2.2 / 5.9 / 12 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 9.2] | 0.0 [0.0, 9.2] | 4.0 | 11.7 | 0.0 | 0.0 [-0.0, 0.0] | +4.0 / 5.6 / 34 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 15.8 [6.1, 26.5] | 5.1 [-6.1, 26.5] | 17.6 | 30.4 | 19.0 | -3.2 [-4.9, 5.5] | +9.3 / 20.4 / 17 |
| true name-to-item assignment of the arm's own name set (5 wrong items fixed; the others' true names are not in the plate's names) | 29.5 [23.3, 45.7] | -23.8 [-31.4, 4.6] | 47.1 | 92.9 | 23.6 | 5.9 [-13.3, 18.8] | +5.6 / 70.1 / 1 |
| true volume only | 34.5 [10.3, 49.6] | -9.0 [-37.3, 10.4] | 38.5 | 78.7 | 32.3 | 2.1 [-10.0, 5.7] | -0.4 / 50.7 / 0 |
| true density only | 40.8 [24.7, 52.7] | -26.3 [-46.5, -0.1] | 95.7 | 264.0 | 32.5 | 8.4 [-11.5, 20.6] | +44.0 / 178.2 / 6 |
| true kcal per gram only | 40.9 [19.8, 99.7] | 27.1 [2.2, 99.7] | 59.2 | 120.9 | 37.5 | 3.4 [-16.8, 39.8] | +47.0 / 61.4 / 37 |
| true density and kcal per gram only (true kcal per mL) | 11.5 [6.6, 18.5] | 9.7 [-5.5, 18.5] | 13.4 | 25.9 | 15.2 | -3.7 [-8.3, 6.1] | +8.5 / 14.1 / 27 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 11.5 [6.6, 18.5] | 9.7 [-5.5, 18.5] | 13.4 | 25.9 | 15.2 | -3.7 [-8.3, 6.1] | +8.5 / 14.1 / 27 |
| all true except density (names priced) | 8.1 [2.9, 18.1] | 3.9 [0.5, 12.2] | 11.1 | 25.8 | 7.4 | 0.8 [-3.6, 3.5] | +6.5 / 13.8 / 18 |
| all true except kcal per gram (names priced) | 3.6 [1.9, 6.9] | 0.1 [-2.6, 5.9] | 4.7 | 10.2 | 4.1 | -0.6 [-0.6, -0.5] | +2.2 / 5.9 / 12 |

#### pop55, falafel items removed from every plate (their true and predicted kcal; extras kept): BASE, 55 plates, 173 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 30.2 [24.3, 34.6] | -24.3 [-31.3, -13.5] | 35.7 | 75.0 | 23.6 | 6.6 [-0.4, 13.9] | -14.3 / 45.8 / 9 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 15.7 [10.1, 18.3] | 11.4 [4.6, 16.7] | 16.2 | 31.6 | 11.3 | 4.4 [-1.8, 7.8] | +10.2 / 16.9 / 27 |
| + true volume | 11.2 [7.9, 15.0] | 7.2 [4.5, 11.2] | 12.4 | 26.0 | 7.2 | 3.9 [0.8, 6.7] | +5.5 / 14.5 / 13 |
| + true density | 2.9 [2.7, 3.5] | -2.3 [-2.9, -0.8] | 4.3 | 10.0 | 1.8 | 1.1 [0.0, 1.8] | -0.1 / 5.7 / 0 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.3 | 10.4 | 0.0 | 0.0 [0.0, 0.0] | +2.3 / 5.1 / 17 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 15.7 [10.1, 18.3] | 11.4 [4.6, 16.7] | 16.2 | 31.6 | 11.3 | 4.4 [-1.8, 7.8] | +10.2 / 16.9 / 27 |
| true name-to-item assignment of the arm's own name set (12 wrong items fixed; the others' true names are not in the plate's names) | 30.2 [24.3, 34.3] | -25.1 [-31.0, -13.8] | 35.7 | 73.9 | 20.2 | 9.9 [0.7, 14.3] | -15.7 / 45.9 / 11 |
| true volume only | 31.6 [23.8, 37.7] | -23.8 [-31.7, -15.8] | 34.3 | 71.6 | 22.4 | 9.2 [0.8, 14.3] | -18.0 / 37.8 / 18 |
| true density only | 28.7 [25.4, 39.4] | -21.5 [-28.7, -12.2] | 54.2 | 87.7 | 28.8 | -0.1 [-7.9, 13.7] | +2.6 / 105.8 / 0 |
| true kcal per gram only | 19.2 [14.3, 22.8] | 14.7 [2.6, 22.7] | 34.4 | 102.2 | 16.0 | 3.1 [-3.3, 8.5] | +26.7 / 44.8 / 26 |
| true density and kcal per gram only (true kcal per mL) | 8.1 [6.3, 10.0] | 5.9 [1.9, 9.6] | 10.3 | 23.3 | 7.3 | 0.8 [-2.1, 3.3] | +6.8 / 11.6 / 26 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 8.1 [6.3, 10.0] | 5.9 [1.9, 9.6] | 10.3 | 23.3 | 7.3 | 0.8 [-2.1, 3.3] | +6.8 / 11.6 / 26 |
| all true except density (names priced) | 11.4 [9.7, 16.8] | 9.7 [7.2, 12.0] | 13.8 | 25.5 | 6.9 | 4.5 [2.4, 8.7] | +7.9 / 14.5 / 23 |
| all true except kcal per gram (names priced) | 2.9 [2.7, 3.5] | -2.3 [-2.9, -0.8] | 4.3 | 10.0 | 1.8 | 1.1 [0.0, 1.8] | -0.1 / 5.7 / 0 |

## Without falafel (pop95)

Scenes with at least one falafel item: 72 of 95; scenes without: 23.

#### pop95, scenes WITHOUT any falafel item: FROZEN1, 23 plates, 87 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 20.6 [12.5, 24.6] | -6.1 [-13.6, 5.4] | 24.8 | 54.3 | 20.4 | 0.2 [-8.8, 2.3] | +0.4 / 34.7 / 0 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 14.6 [10.0, 21.2] | -0.2 [-12.1, 8.9] | 16.1 | 29.1 | 15.1 | -0.4 [-0.7, -0.4] | +1.4 / 20.4 / 0 |
| + true volume | 12.7 [9.2, 16.3] | -8.4 [-12.8, 10.5] | 13.0 | 21.1 | 12.6 | 0.1 [-7.2, 7.4] | -2.5 / 14.4 / 3 |
| + true density | 1.9 [0.8, 2.9] | -1.9 [-2.9, -0.8] | 2.7 | 7.6 | 1.6 | 0.3 [-1.0, 1.4] | -2.6 / 2.8 / 48 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | +0.0 / 0.0 / 0 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 14.6 [10.0, 21.2] | -0.2 [-12.1, 8.9] | 16.1 | 29.1 | 15.1 | -0.4 [-0.7, -0.4] | +1.4 / 20.4 / 0 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 20.6 [12.5, 24.6] | -6.1 [-13.6, 5.4] | 24.8 | 54.3 | 20.4 | 0.2 [-8.8, 2.3] | +0.4 / 34.7 / 0 |
| true volume only | 13.1 [9.8, 30.4] | -9.8 [-13.1, -6.3] | 23.2 | 53.0 | 9.6 | 3.5 [-7.8, 9.0] | -2.6 / 30.9 / 1 |
| true density only | 29.4 [13.5, 53.2] | 10.3 [-2.8, 53.2] | 40.6 | 90.4 | 35.1 | -5.7 [-9.6, 13.1] | +27.4 / 52.8 / 21 |
| true kcal per gram only | 14.0 [12.3, 20.1] | -14.0 [-20.1, -11.7] | 17.3 | 32.7 | 10.3 | 3.8 [-10.8, 12.4] | -14.4 / 14.3 / 50 |
| true density and kcal per gram only (true kcal per mL) | 10.4 [3.4, 15.8] | 2.3 [-1.0, 11.2] | 10.7 | 23.2 | 9.4 | 1.1 [-4.5, 1.9] | +3.6 / 13.2 / 7 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 10.4 [3.4, 15.8] | 2.3 [-1.0, 11.2] | 10.7 | 23.2 | 9.4 | 1.1 [-4.5, 1.9] | +3.6 / 13.2 / 7 |
| all true except density (names priced) | 11.7 [10.2, 14.0] | -6.3 [-10.5, 10.7] | 12.2 | 18.3 | 8.7 | 3.0 [-6.7, 5.4] | +0.2 / 13.9 / 0 |
| all true except kcal per gram (names priced) | 1.9 [0.8, 2.9] | -1.9 [-2.9, -0.8] | 2.7 | 7.6 | 1.6 | 0.3 [-1.0, 1.4] | -2.6 / 2.8 / 48 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 14.6 [10.0, 21.2] | -0.2 [-12.1, 8.9] | 16.1 | 29.1 | 15.1 | -0.4 [-0.7, -0.4] | +1.4 / 20.4 / 0 |
| ORN_T2 + true volume | 12.7 [9.2, 16.3] | -8.4 [-12.8, 10.5] | 13.0 | 21.1 | 12.6 | 0.1 [-7.2, 7.4] | -2.5 / 14.4 / 3 |
| ORN_T2 + true volume, true density | 1.9 [0.8, 2.9] | -1.9 [-2.9, -0.8] | 2.7 | 7.6 | 1.6 | 0.3 [-1.0, 1.4] | -2.6 / 2.8 / 48 |
| ORN_T2: all true except volume | 10.4 [3.4, 15.8] | 2.3 [-1.0, 11.2] | 10.7 | 23.2 | 9.4 | 1.1 [-4.5, 1.9] | +3.6 / 13.2 / 7 |

#### pop95, falafel items removed from every plate (their true and predicted kcal; extras kept): FROZEN1, 95 plates, 286 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 22.6 [16.4, 31.6] | 2.7 [-6.0, 12.5] | 31.8 | 68.1 | 22.9 | -0.3 [-2.4, 2.4] | +14.1 / 45.5 / 9 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 12.5 [10.0, 14.6] | 6.7 [1.8, 12.4] | 13.7 | 25.9 | 10.8 | 1.6 [-0.8, 4.5] | +6.0 / 16.1 / 12 |
| + true volume | 11.3 [9.0, 12.8] | 5.5 [4.1, 7.9] | 12.5 | 22.6 | 8.8 | 2.5 [0.3, 4.9] | +2.7 / 14.6 / 3 |
| + true density | 2.8 [2.6, 3.1] | -2.8 [-3.1, -2.4] | 3.2 | 7.0 | 1.1 | 1.7 [1.2, 2.1] | -2.7 / 3.0 / 43 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.1 | 0.0 | 0.0 | 0.0 [0.0, 0.0] | +0.1 / 1.3 / 1 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 12.5 [10.0, 14.6] | 6.7 [1.8, 12.4] | 13.7 | 25.9 | 10.8 | 1.6 [-0.8, 4.5] | +6.0 / 16.1 / 12 |
| true name-to-item assignment of the arm's own name set (0 wrong items fixed; the others' true names are not in the plate's names) | 22.6 [16.4, 31.6] | 2.7 [-6.0, 12.5] | 31.8 | 68.1 | 22.9 | -0.3 [-2.4, 2.4] | +14.1 / 45.5 / 9 |
| true volume only | 24.2 [15.1, 32.6] | -5.6 [-9.4, 7.4] | 32.2 | 64.5 | 22.5 | 1.7 [-5.4, 4.0] | +11.9 / 44.9 / 7 |
| true density only | 33.8 [24.2, 47.8] | 28.4 [16.8, 47.8] | 45.9 | 101.9 | 24.8 | 9.0 [-1.9, 20.2] | +38.7 / 47.8 / 40 |
| true kcal per gram only | 17.5 [14.0, 19.8] | -15.7 [-18.9, -12.4] | 18.7 | 33.9 | 8.9 | 8.7 [4.1, 11.2] | -13.1 / 18.9 / 32 |
| true density and kcal per gram only (true kcal per mL) | 6.1 [4.8, 7.4] | 2.2 [-0.7, 5.2] | 8.8 | 21.7 | 5.9 | 0.2 [-1.0, 1.3] | +3.8 / 12.0 / 9 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 6.1 [4.8, 7.4] | 2.2 [-0.7, 5.2] | 8.8 | 21.7 | 5.9 | 0.2 [-1.0, 1.3] | +3.8 / 12.0 / 9 |
| all true except density (names priced) | 12.0 [11.0, 14.0] | 8.2 [6.8, 11.0] | 13.6 | 24.6 | 8.3 | 3.7 [1.1, 5.8] | +5.4 / 14.6 / 12 |
| all true except kcal per gram (names priced) | 2.8 [2.6, 3.1] | -2.8 [-3.1, -2.4] | 3.2 | 7.0 | 1.1 | 1.7 [1.2, 2.1] | -2.7 / 3.0 / 43 |

*oracle-names arm of the chain*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| ORN_T2 as built (oracle names and counts through the chain; A1 assigns) | 12.5 [8.6, 14.6] | 6.7 [1.8, 12.4] | 13.8 | 25.9 | 10.8 | 1.6 [-1.4, 4.5] | +6.1 / 16.5 / 12 |
| ORN_T2 + true volume | 11.3 [9.0, 12.8] | 5.5 [3.3, 7.9] | 12.6 | 25.2 | 8.8 | 2.5 [0.2, 4.9] | +2.8 / 14.8 / 3 |
| ORN_T2 + true volume, true density | 2.8 [2.6, 3.1] | -2.8 [-3.1, -2.4] | 3.4 | 7.0 | 1.1 | 1.7 [1.2, 2.1] | -2.5 / 3.8 / 31 |
| ORN_T2: all true except volume | 6.1 [4.8, 7.4] | 2.2 [-0.7, 5.2] | 8.9 | 21.7 | 5.9 | 0.2 [-0.9, 1.3] | +3.9 / 12.5 / 9 |

#### pop95, scenes WITHOUT any falafel item: BASE, 23 plates, 87 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 37.9 [24.3, 49.8] | -13.5 [-26.3, 37.9] | 47.1 | 101.9 | 35.3 | 2.6 [-17.7, 7.1] | +12.3 / 63.0 / 4 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 10.6 [7.6, 26.5] | 4.6 [-6.9, 10.6] | 17.7 | 36.4 | 13.1 | -2.4 [-4.5, 5.4] | +6.1 / 22.0 / 7 |
| + true volume | 9.2 [2.6, 16.9] | 1.5 [-1.4, 11.2] | 10.9 | 23.0 | 10.4 | -1.2 [-1.5, 0.9] | +0.9 / 14.7 / 0 |
| + true density | 4.3 [2.7, 8.5] | -0.5 [-2.7, 5.0] | 5.5 | 10.2 | 4.0 | 0.3 [-0.6, 0.3] | +1.2 / 6.9 / 3 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 6.7] | 0.0 [0.0, 6.7] | 3.8 | 12.4 | 0.0 | 0.0 [-0.0, 0.0] | +3.8 / 5.6 / 32 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 10.6 [7.6, 26.5] | 4.6 [-6.9, 10.6] | 17.7 | 36.4 | 13.1 | -2.4 [-4.5, 5.4] | +6.1 / 22.0 / 7 |
| true name-to-item assignment of the arm's own name set (7 wrong items fixed; the others' true names are not in the plate's names) | 31.4 [23.3, 49.7] | -13.5 [-26.3, 22.2] | 44.3 | 90.6 | 30.8 | 0.6 [-13.2, 7.9] | +9.0 / 63.3 / 2 |
| true volume only | 32.1 [14.8, 56.9] | -7.0 [-19.7, 27.8] | 38.5 | 84.5 | 33.6 | -1.6 [-10.1, 4.4] | +5.6 / 49.6 / 1 |
| true density only | 40.4 [24.7, 56.2] | -18.7 [-33.3, 17.2] | 81.0 | 149.1 | 40.1 | 0.3 [-16.9, 11.2] | +39.7 / 150.2 / 7 |
| true kcal per gram only | 24.9 [18.1, 65.9] | 19.8 [2.2, 65.9] | 52.0 | 121.2 | 34.3 | -9.4 [-14.0, 25.1] | +38.2 / 59.7 / 29 |
| true density and kcal per gram only (true kcal per mL) | 12.4 [8.0, 19.7] | 11.4 [1.2, 18.5] | 14.9 | 28.6 | 11.1 | 1.3 [-6.2, 8.8] | +9.0 / 15.9 / 24 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 12.4 [8.0, 19.7] | 11.4 [1.2, 18.5] | 14.9 | 28.6 | 11.1 | 1.3 [-6.2, 8.8] | +9.0 / 15.9 / 24 |
| all true except density (names priced) | 8.7 [3.5, 14.0] | 2.6 [0.5, 10.7] | 10.7 | 24.5 | 8.0 | 0.8 [-2.6, 2.7] | +3.6 / 13.9 / 6 |
| all true except kcal per gram (names priced) | 4.3 [2.7, 8.5] | -0.5 [-2.7, 5.0] | 5.5 | 10.2 | 4.0 | 0.3 [-0.6, 0.3] | +1.2 / 6.9 / 3 |

#### pop95, falafel items removed from every plate (their true and predicted kcal; extras kept): BASE, 95 plates, 286 items

*cumulative ladder*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| as built | 33.3 [27.6, 37.9] | -18.3 [-30.2, -12.1] | 36.5 | 68.9 | 29.1 | 4.1 [-2.6, 9.2] | -10.7 / 44.9 / 5 |
| + true names, counts and name-to-item assignment (every matched item re-priced under its true name) | 14.3 [10.6, 17.8] | 10.6 [6.4, 16.0] | 16.1 | 30.8 | 11.8 | 2.6 [-1.6, 6.5] | +9.0 / 17.3 / 21 |
| + true volume | 11.6 [9.2, 14.7] | 6.8 [4.5, 9.0] | 13.1 | 27.1 | 7.8 | 3.8 [1.9, 5.7] | +4.3 / 15.4 / 7 |
| + true density | 3.1 [2.9, 3.5] | -2.6 [-2.9, -1.6] | 4.6 | 10.0 | 1.7 | 1.5 [-0.3, 2.0] | -0.5 / 6.2 / 1 |
| + true kcal per gram (= the truth; extras left) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.3 | 10.3 | 0.0 | 0.0 [0.0, 0.0] | +2.3 / 5.5 / 15 |

*one swap at a time from the as-built state*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| true names only (re-priced) | 14.3 [10.6, 17.8] | 10.6 [6.4, 16.0] | 16.1 | 30.8 | 11.8 | 2.6 [-1.6, 6.5] | +9.0 / 17.3 / 21 |
| true name-to-item assignment of the arm's own name set (23 wrong items fixed; the others' true names are not in the plate's names) | 31.3 [26.3, 36.9] | -21.8 [-30.2, -14.7] | 35.7 | 71.7 | 25.7 | 5.5 [-0.7, 11.2] | -13.9 / 44.2 / 9 |
| true volume only | 31.7 [26.2, 36.9] | -18.7 [-27.5, -12.3] | 34.6 | 68.4 | 29.2 | 2.5 [-3.1, 9.1] | -14.3 / 39.1 / 12 |
| true density only | 33.9 [27.8, 40.7] | -18.7 [-25.6, -9.6] | 49.2 | 84.2 | 32.6 | 1.4 [-6.5, 7.8] | +2.6 / 86.5 / 0 |
| true kcal per gram only | 17.2 [13.9, 22.5] | 11.6 [2.6, 17.2] | 31.7 | 99.8 | 16.0 | 1.2 [-2.8, 6.3] | +22.6 / 43.9 / 21 |
| true density and kcal per gram only (true kcal per mL) | 8.6 [7.2, 10.0] | 7.2 [3.2, 9.5] | 10.5 | 21.6 | 7.0 | 1.6 [0.1, 3.6] | +7.0 / 11.9 / 26 |

*all true except one factor*

| rung | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | p90 APE % | APE after LOO global factor % | gain of one global factor (points) [CI] | signed: mean / SD / bias share of mean square % |
|---|---|---|---|---|---|---|---|
| all true except volume (V as built) | 8.6 [7.2, 10.0] | 7.2 [3.2, 9.5] | 10.5 | 21.6 | 7.0 | 1.6 [0.1, 3.6] | +7.0 / 11.9 / 26 |
| all true except density (names priced) | 12.5 [11.3, 16.4] | 9.1 [7.2, 11.8] | 14.4 | 25.1 | 8.0 | 4.5 [2.5, 6.9] | +7.0 / 15.3 / 17 |
| all true except kcal per gram (names priced) | 3.1 [2.9, 3.5] | -2.6 [-2.9, -1.6] | 4.6 | 10.0 | 1.7 | 1.5 [-0.3, 2.0] | -0.5 / 6.2 / 1 |

## Decomposition of the signed error: FROZEN1 (pop55, pooled over 55 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 126 items | -1.0 [-7.5, 5.8] |
| wrong name (not price-equivalent): density | 126 items | -18.6 [-21.9, -15.1] |
| wrong name (not price-equivalent): volume | 126 items | 0.5 [-1.3, 2.4] |
| right name (price-equivalent): kcal per gram | 100 items | -0.7 [-0.9, -0.4] |
| right name (price-equivalent): density | 100 items | -2.1 [-2.9, -1.4] |
| right name (price-equivalent): volume | 100 items | -0.3 [-1.2, 0.7] |
| predicted extras (items matching no true item; no true item is missed) |  | -0.0 [-0.0, 0.0] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -22.1 [-30.2, -13.5] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | 96 | -57.1 [-63.5, -49.0] | -30.8 [-36.7, -25.6] | -26.3 [-30.5, -20.8] | -0.1 [-2.4, 2.1] | -28.2 [-34.7, -21.1] |
| Crab cake | 50 | 20.4 | 100 | 10.8 [-8.6, 32.0] | 40.8 [19.8, 63.1] | -34.1 [-41.3, -27.2] | 4.1 [-1.6, 9.8] | 2.2 [-2.0, 6.1] |
| Kiwi | 55 | 17.4 | 4 | -6.1 [-13.0, 1.9] | 0.9 [-4.6, 9.1] | -3.2 [-4.9, -1.4] | -3.9 [-7.0, -0.1] | -1.1 [-2.5, 0.3] |
| Tomato+Tomato_slice | 49 | 3.2 | 41 | 84.5 [53.5, 122.4] | 109.5 [72.3, 155.9] | -20.9 [-28.8, -13.3] | -4.1 [-11.9, 2.8] | 2.7 [1.3, 4.5] |
| Yeast_bread | 19 | 9.8 | 16 | 23.1 [-14.6, 74.5] | 14.9 [-7.0, 41.1] | 5.0 [-16.6, 31.1] | 3.2 [-1.8, 8.7] | 2.3 [-1.4, 7.3] |

## Decomposition of the signed error: BASE (pop55, pooled over 55 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 152 items | -47.3 [-58.7, -33.7] |
| wrong name (not price-equivalent): density | 152 items | -1.3 [-7.0, 4.3] |
| wrong name (not price-equivalent): volume | 152 items | 2.6 [1.0, 4.4] |
| right name (price-equivalent): kcal per gram | 74 items | -0.7 [-1.0, -0.5] |
| right name (price-equivalent): density | 74 items | -0.6 [-1.0, -0.2] |
| right name (price-equivalent): volume | 74 items | -1.0 [-2.4, 0.2] |
| predicted extras (items matching no true item; no true item is missed) |  | 1.2 [0.5, 2.0] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -47.1 [-57.5, -35.2] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | 96 | -81.3 [-87.4, -73.0] | -77.4 [-84.1, -68.4] | -5.0 [-8.0, -1.4] | 1.0 [-1.1, 2.9] | -40.1 [-49.2, -30.6] |
| Crab cake | 50 | 20.4 | 100 | -48.9 [-59.2, -38.9] | -48.8 [-69.3, -28.0] | -5.5 [-15.5, 5.0] | 5.4 [1.7, 9.3] | -10.0 [-13.2, -7.1] |
| Kiwi | 55 | 17.4 | 25 | 4.2 [-11.6, 24.6] | 27.6 [5.1, 59.4] | -18.9 [-33.5, -8.5] | -4.5 [-10.9, 2.0] | 0.7 [-2.1, 4.0] |
| Tomato+Tomato_slice | 49 | 3.2 | 41 | 96.7 [27.6, 192.3] | 122.1 [37.4, 244.1] | -36.2 [-79.1, -9.2] | 10.7 [-0.7, 27.7] | 3.1 [0.7, 7.2] |
| Yeast_bread | 19 | 9.8 | 89 | -20.9 [-46.4, 14.5] | -88.2 [-105.6, -68.3] | 62.4 [39.8, 88.7] | 4.9 [1.1, 9.5] | -2.0 [-4.6, 1.4] |

## Decomposition of the signed error: SEG (pop55, pooled over 55 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 129 items | -3.4 [-10.6, 4.4] |
| wrong name (not price-equivalent): density | 129 items | -21.5 [-24.7, -18.1] |
| wrong name (not price-equivalent): volume | 129 items | 2.7 [0.7, 4.8] |
| right name (price-equivalent): kcal per gram | 97 items | -0.7 [-0.9, -0.4] |
| right name (price-equivalent): density | 97 items | -2.0 [-2.8, -1.3] |
| right name (price-equivalent): volume | 97 items | 1.3 [0.4, 2.4] |
| predicted extras (items matching no true item; no true item is missed) |  | 0.0 [-0.0, 0.0] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -23.5 [-31.5, -15.2] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | 98 | -61.2 [-66.5, -55.2] | -35.1 [-41.1, -30.2] | -27.9 [-31.9, -23.2] | 1.9 [-0.4, 4.0] | -30.2 [-36.1, -23.8] |
| Crab cake | 50 | 20.4 | 100 | 3.5 [-13.4, 22.4] | 33.3 [14.1, 53.7] | -38.9 [-46.6, -30.9] | 9.0 [3.8, 15.1] | 0.7 [-3.1, 4.3] |
| Kiwi | 55 | 17.4 | 5 | 14.6 [-2.9, 38.1] | 17.2 [-4.7, 47.3] | -6.3 [-13.8, -1.0] | 3.7 [-0.3, 8.6] | 2.5 [-0.5, 7.3] |
| Tomato+Tomato_slice | 49 | 3.2 | 41 | 92.5 [62.4, 131.8] | 118.3 [82.9, 165.8] | -26.7 [-36.9, -17.2] | 0.9 [-8.0, 9.7] | 3.0 [1.5, 4.7] |
| Yeast_bread | 19 | 9.8 | 21 | 4.8 [-23.3, 53.2] | -2.6 [-27.9, 25.0] | 1.8 [-17.3, 25.9] | 5.7 [1.1, 10.9] | 0.5 [-2.4, 4.9] |

## Decomposition of the signed error: NAM8 (pop55, pooled over 55 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 133 items | -39.2 [-47.4, -30.5] |
| wrong name (not price-equivalent): density | 133 items | -1.1 [-6.9, 5.3] |
| wrong name (not price-equivalent): volume | 133 items | 0.6 [-1.1, 2.2] |
| right name (price-equivalent): kcal per gram | 93 items | -0.9 [-1.2, -0.6] |
| right name (price-equivalent): density | 93 items | -0.6 [-1.1, -0.0] |
| right name (price-equivalent): volume | 93 items | -0.5 [-1.2, 0.2] |
| predicted extras (items matching no true item; no true item is missed) |  | 0.0 [-0.0, 0.0] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -41.6 [-49.7, -32.6] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | 100 | -74.7 [-80.7, -67.5] | -62.0 [-71.2, -52.2] | -12.8 [-18.2, -7.0] | 0.1 [-1.7, 1.9] | -36.8 [-44.5, -28.6] |
| Crab cake | 50 | 20.4 | 100 | -29.7 [-42.2, -14.9] | -25.7 [-45.8, -4.4] | -6.2 [-17.6, 5.0] | 2.1 [-3.1, 7.0] | -6.1 [-9.6, -2.8] |
| Kiwi | 55 | 17.4 | 4 | -13.9 [-18.9, -8.6] | -5.5 [-9.5, -3.0] | -4.8 [-8.2, -2.3] | -3.5 [-6.6, 0.2] | -2.4 [-3.9, -1.2] |
| Tomato+Tomato_slice | 49 | 3.2 | 29 | 60.8 [27.9, 96.2] | 76.4 [39.3, 114.8] | -13.4 [-22.4, -6.5] | -2.3 [-6.9, 2.7] | 1.9 [0.8, 3.4] |
| Yeast_bread | 19 | 9.8 | 74 | 17.5 [-13.6, 53.0] | -59.0 [-84.4, -34.3] | 73.2 [43.3, 103.5] | 3.3 [-1.6, 8.7] | 1.7 [-1.3, 5.3] |

## Decomposition of the signed error: FROZEN1 (pop95, pooled over 95 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 221 items | -3.7 [-8.4, 1.5] |
| wrong name (not price-equivalent): density | 221 items | -21.0 [-23.5, -18.5] |
| wrong name (not price-equivalent): volume | 221 items | 0.0 [-1.5, 1.5] |
| right name (price-equivalent): kcal per gram | 160 items | -0.5 [-0.7, -0.4] |
| right name (price-equivalent): density | 160 items | -2.0 [-2.6, -1.4] |
| right name (price-equivalent): volume | 160 items | 0.3 [-0.4, 1.0] |
| predicted extras (items matching no true item; no true item is missed) |  | 0.0 [-0.0, 0.1] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -26.8 [-32.4, -20.7] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | 98 | -58.0 [-62.4, -52.9] | -29.9 [-34.3, -25.7] | -27.4 [-30.2, -24.2] | -0.7 [-2.9, 1.4] | -31.2 [-35.7, -26.2] |
| Crab cake | 78 | 19.2 | 100 | 3.6 [-10.0, 18.3] | 34.5 [19.4, 50.2] | -34.1 [-39.5, -28.6] | 3.2 [-0.8, 7.1] | 0.7 [-2.0, 3.4] |
| Kiwi | 91 | 14.1 | 9 | -5.3 [-11.4, 1.7] | 2.1 [-4.1, 9.8] | -4.9 [-6.9, -3.2] | -2.5 [-5.4, 0.8] | -0.7 [-1.7, 0.2] |
| Tomato+Tomato_slice | 88 | 3.8 | 44 | 81.9 [63.7, 103.4] | 106.9 [85.2, 133.2] | -23.3 [-28.7, -18.2] | -1.7 [-6.8, 2.9] | 3.1 [2.0, 4.4] |
| Yeast_bread | 29 | 9.2 | 10 | 14.2 [-10.7, 49.0] | 10.2 [-3.9, 27.6] | -1.4 [-15.2, 16.1] | 5.5 [1.3, 9.9] | 1.3 [-0.9, 4.4] |

## Decomposition of the signed error: BASE (pop95, pooled over 95 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 254 items | -45.6 [-53.9, -36.5] |
| wrong name (not price-equivalent): density | 254 items | -2.1 [-6.5, 2.4] |
| wrong name (not price-equivalent): volume | 254 items | 3.0 [1.7, 4.3] |
| right name (price-equivalent): kcal per gram | 127 items | -0.6 [-0.8, -0.4] |
| right name (price-equivalent): density | 127 items | -0.9 [-1.5, -0.5] |
| right name (price-equivalent): volume | 127 items | -0.3 [-1.4, 0.8] |
| predicted extras (items matching no true item; no true item is missed) |  | 1.1 [0.6, 1.6] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -45.5 [-53.5, -37.1] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | 92 | -75.3 [-82.6, -65.9] | -70.6 [-78.5, -61.1] | -7.2 [-10.1, -4.4] | 2.6 [0.9, 4.2] | -40.4 [-46.9, -34.0] |
| Crab cake | 78 | 19.2 | 100 | -47.6 [-56.5, -38.3] | -48.2 [-63.3, -32.3] | -4.9 [-12.3, 2.2] | 5.5 [2.9, 8.2] | -9.2 [-11.8, -6.7] |
| Kiwi | 91 | 14.1 | 33 | 2.9 [-10.1, 19.0] | 27.3 [8.6, 51.9] | -20.0 [-31.3, -11.3] | -4.4 [-10.1, 1.5] | 0.4 [-1.5, 2.5] |
| Tomato+Tomato_slice | 88 | 3.8 | 41 | 81.0 [39.9, 135.4] | 100.4 [51.8, 169.3] | -27.7 [-52.0, -13.0] | 8.3 [0.5, 18.5] | 3.1 [1.3, 5.6] |
| Yeast_bread | 29 | 9.2 | 79 | -5.3 [-32.9, 26.6] | -73.1 [-90.8, -54.8] | 62.0 [39.2, 87.4] | 5.8 [2.5, 9.3] | -0.5 [-2.9, 2.5] |

## Decomposition of the signed error: SEG (pop95, pooled over 95 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 225 items | -3.7 [-9.1, 2.2] |
| wrong name (not price-equivalent): density | 225 items | -24.4 [-26.8, -21.9] |
| wrong name (not price-equivalent): volume | 225 items | 3.5 [2.0, 5.0] |
| right name (price-equivalent): kcal per gram | 156 items | -0.5 [-0.7, -0.4] |
| right name (price-equivalent): density | 156 items | -2.0 [-2.6, -1.5] |
| right name (price-equivalent): volume | 156 items | 1.3 [0.7, 2.0] |
| predicted extras (items matching no true item; no true item is missed) |  | 0.0 [-0.0, 0.1] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -25.7 [-31.5, -19.5] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | 99 | -58.5 [-62.3, -54.1] | -31.3 [-35.2, -27.3] | -30.7 [-33.3, -27.9] | 3.5 [1.7, 5.3] | -31.4 [-35.7, -26.9] |
| Crab cake | 78 | 19.2 | 100 | 4.2 [-8.9, 18.0] | 34.5 [19.9, 49.5] | -38.9 [-44.4, -33.1] | 8.6 [4.8, 12.7] | 0.8 [-1.8, 3.4] |
| Kiwi | 91 | 14.1 | 10 | 10.7 [-3.0, 30.0] | 13.0 [-3.8, 37.5] | -6.9 [-12.9, -2.9] | 4.7 [1.2, 8.6] | 1.5 [-0.4, 4.5] |
| Tomato+Tomato_slice | 88 | 3.8 | 45 | 86.5 [69.0, 109.0] | 111.7 [91.5, 138.3] | -27.1 [-33.5, -21.2] | 2.0 [-3.9, 7.9] | 3.3 [2.2, 4.6] |
| Yeast_bread | 29 | 9.2 | 14 | 0.6 [-17.6, 32.7] | -1.1 [-17.5, 16.9] | -4.6 [-16.8, 11.6] | 6.3 [2.9, 9.9] | 0.1 [-1.7, 2.8] |

## Decomposition of the signed error: NAM8 (pop95, pooled over 95 plates, in points of the true kcal; scene-clustered CI)

Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; no item is missed in any arm (381 of 381 found).

| part | items | points of the pooled true kcal [CI] |
|---|---|---|
| wrong name (not price-equivalent): kcal per gram | 225 items | -34.8 [-42.2, -27.0] |
| wrong name (not price-equivalent): density | 225 items | -0.9 [-5.7, 4.1] |
| wrong name (not price-equivalent): volume | 225 items | 0.3 [-1.2, 1.7] |
| right name (price-equivalent): kcal per gram | 156 items | -0.7 [-0.9, -0.6] |
| right name (price-equivalent): density | 156 items | -0.5 [-1.1, 0.0] |
| right name (price-equivalent): volume | 156 items | -0.0 [-0.6, 0.5] |
| predicted extras (items matching no true item; no true item is missed) |  | 0.1 [-0.0, 0.2] |
| **total = pooled signed error (sum pred / sum true - 1)** |  | -36.7 [-44.6, -28.1] |

| family | items | share of true kcal % | wrong-name items % | family pooled signed % [CI] | kcal-per-gram part (% of family kcal) [CI] | density part [CI] | volume part [CI] | contribution to the plate-total error (points) [CI] |
|---|---|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | 96 | -70.1 [-76.6, -62.4] | -57.5 [-65.8, -48.7] | -11.9 [-15.7, -8.1] | -0.7 [-2.9, 1.2] | -37.6 [-43.7, -31.7] |
| Crab cake | 78 | 19.2 | 100 | -30.6 [-40.3, -19.4] | -24.8 [-39.8, -9.1] | -7.6 [-15.5, 0.2] | 1.8 [-2.0, 5.1] | -5.9 [-8.4, -3.4] |
| Kiwi | 91 | 14.1 | 7 | -13.3 [-17.8, -8.4] | -6.4 [-10.2, -3.5] | -4.8 [-7.3, -2.9] | -2.0 [-4.9, 1.1] | -1.9 [-2.8, -1.0] |
| Tomato+Tomato_slice | 88 | 3.8 | 34 | 86.0 [48.3, 134.2] | 107.7 [64.3, 166.3] | -21.5 [-32.5, -13.4] | -0.2 [-4.4, 4.3] | 3.2 [1.6, 5.4] |
| Yeast_bread | 29 | 9.2 | 69 | 59.1 [23.4, 97.0] | -33.9 [-56.7, -9.3] | 86.3 [59.4, 113.2] | 6.7 [2.1, 11.5] | 5.4 [2.0, 9.4] |

## Ladder per food family: FROZEN1 (pop55; items pooled over plates; pooled signed % = sum pred / sum true - 1 inside the family)

| family | items | share of true kcal % | as built: pooled signed % [CI] / item median APE % | true names: pooled signed % [CI] / item median APE % | + true volume: pooled signed % [CI] / item median APE % | + true density: pooled signed % [CI] / item median APE % |
|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | -57.1 [-63.5, -49.0] / 62.9 | -5.7 [-7.9, -3.1] / 8.4 | -5.6 [-7.9, -2.6] / 9.1 | +0.0 [-0.0, +0.0] / 0.0 |
| Crab cake | 50 | 20.4 | +10.8 [-8.6, +32.0] / 41.0 | +35.1 [+25.9, +42.8] / 37.8 | +29.7 [+26.0, +33.7] / 26.6 | -1.0 [-2.0, +0.0] / 0.0 |
| Kiwi | 55 | 17.4 | -6.1 [-13.0, +1.9] / 11.5 | -11.5 [-15.5, -6.9] / 10.7 | -8.2 [-9.6, -6.7] / 7.1 | -4.7 [-4.7, -4.7] / 4.7 |
| Tomato+Tomato_slice | 49 | 3.2 | +84.5 [+53.5, +122.4] / 31.3 | -21.2 [-24.8, -17.8] / 21.5 | -20.3 [-21.9, -18.9] / 21.9 | -10.0 [-10.0, -10.0] / 10.0 |
| Yeast_bread | 19 | 9.8 | +23.1 [-14.6, +74.5] / 14.8 | -11.4 [-15.1, -7.6] / 11.9 | -13.9 [-16.8, -10.9] / 12.3 | +2.3 [+2.3, +2.3] / 2.3 |

## Ladder per food family: FROZEN1 (pop95; items pooled over plates; pooled signed % = sum pred / sum true - 1 inside the family)

| family | items | share of true kcal % | as built: pooled signed % [CI] / item median APE % | true names: pooled signed % [CI] / item median APE % | + true volume: pooled signed % [CI] / item median APE % | + true density: pooled signed % [CI] / item median APE % |
|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | -58.0 [-62.4, -52.9] / 63.1 | -7.0 [-9.1, -4.9] / 8.8 | -5.6 [-7.9, -2.9] / 9.3 | +0.0 [-0.0, +0.0] / 0.0 |
| Crab cake | 78 | 19.2 | +3.6 [-10.0, +18.3] / 38.6 | +32.5 [+26.4, +37.9] / 35.0 | +28.2 [+25.4, +31.4] / 26.6 | -1.2 [-2.1, -0.4] / 0.0 |
| Kiwi | 91 | 14.1 | -5.3 [-11.4, +1.7] / 12.5 | -10.2 [-13.5, -6.4] / 13.1 | -8.2 [-9.4, -7.1] / 7.1 | -4.7 [-4.7, -4.7] / 4.7 |
| Tomato+Tomato_slice | 88 | 3.8 | +81.9 [+63.7, +103.4] / 36.6 | -20.8 [-23.5, -18.2] / 21.2 | -20.9 [-22.0, -19.8] / 23.2 | -10.0 [-10.0, -10.0] / 10.0 |
| Yeast_bread | 29 | 9.2 | +14.2 [-10.7, +49.0] / 12.0 | -8.2 [-12.3, -3.4] / 11.9 | -13.0 [-15.3, -10.5] / 12.3 | +2.0 [+1.4, +2.3] / 2.3 |

## Ladder per food family: BASE (pop55; items pooled over plates; pooled signed % = sum pred / sum true - 1 inside the family)

| family | items | share of true kcal % | as built: pooled signed % [CI] / item median APE % | true names: pooled signed % [CI] / item median APE % | + true volume: pooled signed % [CI] / item median APE % | + true density: pooled signed % [CI] / item median APE % |
|---|---|---|---|---|---|---|
| Falafel | 53 | 49.3 | -81.3 [-87.4, -73.0] / 86.8 | -3.3 [-5.6, -0.9] / 5.7 | -5.8 [-8.1, -2.8] / 9.3 | +0.0 [-0.0, +0.0] / 0.0 |
| Crab cake | 50 | 20.4 | -48.9 [-59.2, -38.9] / 59.7 | +40.9 [+33.3, +48.2] / 43.0 | +28.7 [+25.2, +32.7] / 26.6 | -1.0 [-2.0, +0.0] / 0.0 |
| Kiwi | 55 | 17.4 | +4.2 [-11.6, +24.6] / 20.7 | -11.5 [-17.8, -5.1] / 17.5 | -6.8 [-7.7, -5.8] / 7.0 | -4.7 [-4.7, -4.7] / 4.7 |
| Tomato+Tomato_slice | 49 | 3.2 | +96.7 [+27.6, +192.3] / 29.4 | -18.9 [-22.8, -15.3] / 20.1 | -21.2 [-24.3, -18.9] / 25.2 | -10.0 [-10.0, -10.0] / 10.0 |
| Yeast_bread | 19 | 9.8 | -20.9 [-46.4, +14.5] / 37.1 | -10.1 [-13.9, -6.4] / 11.9 | -14.7 [-17.9, -11.4] / 13.1 | +2.3 [+2.3, +2.3] / 2.3 |

## Ladder per food family: BASE (pop95; items pooled over plates; pooled signed % = sum pred / sum true - 1 inside the family)

| family | items | share of true kcal % | as built: pooled signed % [CI] / item median APE % | true names: pooled signed % [CI] / item median APE % | + true volume: pooled signed % [CI] / item median APE % | + true density: pooled signed % [CI] / item median APE % |
|---|---|---|---|---|---|---|
| Falafel | 95 | 53.7 | -75.3 [-82.6, -65.9] / 85.3 | -2.8 [-4.7, -0.7] / 6.2 | -7.5 [-8.9, -5.7] / 9.3 | +0.0 [-0.0, +0.0] / 0.0 |
| Crab cake | 78 | 19.2 | -47.6 [-56.5, -38.3] / 60.6 | +38.4 [+33.1, +43.5] / 41.2 | +27.1 [+24.5, +30.2] / 26.6 | -1.2 [-2.1, -0.4] / 0.0 |
| Kiwi | 91 | 14.1 | +2.9 [-10.1, +19.0] / 23.5 | -11.3 [-16.9, -5.7] / 18.2 | -7.0 [-7.7, -6.3] / 7.1 | -4.7 [-4.7, -4.7] / 4.7 |
| Tomato+Tomato_slice | 88 | 3.8 | +81.0 [+39.9, +135.4] / 29.5 | -18.9 [-22.1, -15.8] / 20.2 | -21.3 [-23.0, -19.9] / 25.2 | -10.0 [-10.0, -10.0] / 10.0 |
| Yeast_bread | 29 | 9.2 | -5.3 [-32.9, +26.6] / 37.1 | -9.2 [-12.1, -6.4] / 9.6 | -14.5 [-16.7, -12.2] / 12.4 | +2.0 [+1.4, +2.3] / 2.3 |

## Per-item mass ladder: FROZEN1, mass population: 335 items, not mass-suspect

| FROZEN1: per-item quantity (mass population: 335 items, not mass-suspect) | items | median APE % [CI] | median signed % [CI] |
|---|---|---|---|
| mass as built | 335 | 20.0 [18.0, 22.4] | -18.4 [-20.7, -15.7] |
| true names and assignment (re-priced) | 335 | 13.9 [11.9, 16.1] | -5.0 [-6.9, -2.1] |
| + true volume | 335 | 10.6 [9.7, 13.3] | -7.2 [-8.9, -2.5] |
| volume error alone (true volume, density as built) | 335 | 20.6 [16.3, 22.3] | -19.7 [-22.3, -15.4] |
| density error alone (true density, volume as built) | 335 | 9.0 [7.6, 10.3] | 0.8 [-1.6, 2.6] |
| kcal per gram error alone (c as built against the sheet) | 335 | 16.9 [10.0, 26.5] | -4.7 [-4.7, -4.7] |

Wrong-name channels (median APE %): {"name right": {"n": 146, "mass_ape_median": 12.434998324842173, "density_ape_median": 9.74131810797309, "kcal_per_g_ape_median": 4.6875}, "name wrong": {"n": 189, "mass_ape_median": 28.642978761807893, "density_ape_median": 29.54795823666756, "kcal_per_g_ape_median": 56.542056074766364}}

## Per-item mass ladder: FROZEN1, all 381 items

| FROZEN1: per-item quantity (all 381 items) | items | median APE % [CI] | median signed % [CI] |
|---|---|---|---|
| mass as built | 381 | 20.9 [18.8, 23.1] | -19.4 [-22.4, -16.8] |
| true names and assignment (re-priced) | 381 | 14.2 [12.3, 16.7] | -5.0 [-7.2, -2.7] |
| + true volume | 381 | 10.6 [9.8, 11.7] | -8.4 [-8.9, -6.1] |
| volume error alone (true volume, density as built) | 381 | 21.6 [17.3, 24.1] | -21.5 [-23.8, -16.9] |
| density error alone (true density, volume as built) | 381 | 9.6 [8.3, 10.5] | 0.9 [-1.6, 3.0] |
| kcal per gram error alone (c as built against the sheet) | 381 | 10.0 [10.0, 26.5] | -4.7 [-4.7, -4.7] |

Wrong-name channels (median APE %): {"name right": {"n": 160, "mass_ape_median": 12.029093038759896, "density_ape_median": 10.306959530932563, "kcal_per_g_ape_median": 4.6875}, "name wrong": {"n": 221, "mass_ape_median": 30.22490547336951, "density_ape_median": 30.23242616293388, "kcal_per_g_ape_median": 56.22568093385214}}

## Per-item mass ladder: BASE, mass population: 335 items, not mass-suspect

| BASE: per-item quantity (mass population: 335 items, not mass-suspect) | items | median APE % [CI] | median signed % [CI] |
|---|---|---|---|
| mass as built | 335 | 22.7 [19.8, 25.5] | -1.1 [-7.0, 5.8] |
| true names and assignment (re-priced) | 335 | 15.6 [13.2, 16.9] | -1.5 [-4.2, 2.0] |
| + true volume | 335 | 10.6 [9.3, 13.3] | -5.8 [-8.4, -2.5] |
| volume error alone (true volume, density as built) | 335 | 14.7 [13.3, 19.7] | -2.5 [-7.1, -1.6] |
| density error alone (true density, volume as built) | 335 | 10.5 [9.3, 12.6] | 4.6 [1.6, 7.3] |
| kcal per gram error alone (c as built against the sheet) | 335 | 68.9 [38.1, 71.5] | -10.0 [-32.7, -10.0] |

Wrong-name channels (median APE %): {"name right": {"n": 113, "mass_ape_median": 14.673221750539367, "density_ape_median": 2.9916378590117643, "kcal_per_g_ape_median": 4.6875}, "name wrong": {"n": 222, "mass_ape_median": 26.818244499924088, "density_ape_median": 26.578359819340292, "kcal_per_g_ape_median": 86.81700043567749}}

## Per-item mass ladder: BASE, all 381 items

| BASE: per-item quantity (all 381 items) | items | median APE % [CI] | median signed % [CI] |
|---|---|---|---|
| mass as built | 381 | 22.8 [20.0, 25.2] | -2.9 [-8.8, 2.4] |
| true names and assignment (re-priced) | 381 | 15.3 [13.1, 16.7] | -1.5 [-4.0, 1.9] |
| + true volume | 381 | 10.8 [9.6, 11.7] | -8.4 [-9.1, -5.8] |
| volume error alone (true volume, density as built) | 381 | 14.7 [13.3, 19.7] | -4.7 [-7.5, -2.5] |
| density error alone (true density, volume as built) | 381 | 10.9 [9.9, 12.8] | 5.1 [2.2, 8.5] |
| kcal per gram error alone (c as built against the sheet) | 381 | 71.5 [44.0, 71.5] | -10.0 [-29.9, -10.0] |

Wrong-name channels (median APE %): {"name right": {"n": 127, "mass_ape_median": 15.638061427933803, "density_ape_median": 5.480939708314025, "kcal_per_g_ape_median": 4.6875}, "name wrong": {"n": 254, "mass_ape_median": 26.247740837629713, "density_ape_median": 26.578359819340292, "kcal_per_g_ape_median": 86.81700043567749}}

## Name-set misses versus name-to-item assignment errors (all 381 items)

| arm | items | exact right | price right | exact: true name absent from the plate's names | exact: present, wrong item | price: absent | price: wrong item |
|---|---|---|---|---|---|---|---|
| FROZEN1 | 381 | 111 | 160 | 269 | 1 | 221 | 0 |
| SEG | 381 | 103 | 156 | 275 | 3 | 224 | 1 |
| NAM8 | 381 | 94 | 156 | 265 | 22 | 220 | 5 |
| CAP | 381 | 85 | 131 | 274 | 22 | 224 | 26 |
| BASE | 381 | 81 | 127 | 278 | 22 | 225 | 29 |

## Item-level cost of a wrong name (FROZEN1 against ORN_T2, same instances, pop55 items)

{"n_wrong": 126, "n_right": 100, "item_kcal_ape_median_wrong": 64.32367717447222, "item_kcal_ape_median_right": 13.535604550856695, "extra_ape_vs_oracle_median_wrong": 53.48694726064116, "extra_ape_vs_oracle_mean_wrong": 48.25274651501695, "extra_ape_vs_oracle_median_right": 0.0}

