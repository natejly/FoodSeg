## Second look (held-out already used once in E1): 151 objects x 5 seeds. Pick from dev: S2 + F1. Learned model (if used) fit on dev only.

| method | noise | questions (mean) | kcal APE median [CI] | kcal diff vs H0 [CI] | mass APE median | FNDDS top-1 % | name match % |
|---|---|---|---|---|---|---|---|
| H0 | LOW | 0.00 | 27.1 [20.5, 34.2] | - | 19.6 | 29.9 | 66.2 |
| H0 | MED | 0.00 | 27.1 [20.5, 34.2] | - | 19.6 | 29.9 | 66.2 |
| H0 | HIGH | 0.00 | 27.1 [20.5, 34.2] | - | 19.6 | 29.9 | 66.2 |
| ORACLE | LOW | 0.00 | 22.4 [19.6, 28.9] | -4.77 [-8.75, 2.12] | 17.5 | 40.8 | 100.0 |
| ORACLE | MED | 0.00 | 22.4 [19.6, 28.9] | -4.77 [-8.75, 2.12] | 17.5 | 40.8 | 100.0 |
| ORACLE | HIGH | 0.00 | 22.4 [19.6, 28.9] | -4.77 [-8.75, 2.12] | 17.5 | 40.8 | 100.0 |
| H1|F0 | LOW | 1.00 | 26.9 [22.1, 31.5] | -0.23 [-5.52, 6.57] | 20.5 | 32.9 | 85.8 |
| H1|F0 | MED | 1.00 | 32.4 [27.1, 36.8] | 5.31 [0.00, 12.80] | 23.9 | 25.0 | 72.6 |
| H1|F0 | HIGH | 1.00 | 39.6 [34.7, 45.5] | 12.46 [6.15, 21.41] | 31.0 | 14.6 | 52.7 |
| H1|F1 | LOW | 1.00 | 22.8 [19.7, 28.0] | -4.37 [-8.28, 1.24] | 19.5 | 36.7 | 86.5 |
| H1|F1 | MED | 1.00 | 26.5 [21.4, 31.0] | -0.63 [-5.37, 4.67] | 21.0 | 32.2 | 76.4 |
| H1|F1 | HIGH | 1.00 | 28.9 [22.1, 35.6] | 1.80 [-2.81, 8.36] | 23.8 | 26.1 | 64.6 |
| S0-B1|F0 | LOW | 1.00 | 23.0 [20.9, 26.4] | -4.11 [-9.21, 2.34] | 17.2 | 32.9 | 83.4 |
| S0-B1|F0 | MED | 1.00 | 26.0 [22.5, 30.9] | -1.12 [-5.92, 5.43] | 21.8 | 31.7 | 78.8 |
| S0-B1|F0 | HIGH | 1.00 | 31.5 [26.0, 36.2] | 4.35 [-0.72, 12.03] | 25.8 | 29.7 | 71.0 |
| S2-B1|F1 | LOW | 1.00 | 22.5 [19.7, 26.4] | -4.61 [-9.34, 1.61] | 15.1 | 32.0 | 75.0 |
| S2-B1|F1 | MED | 1.00 | 26.0 [22.2, 31.0] | -1.12 [-6.07, 4.57] | 19.9 | 31.4 | 72.7 |
| S2-B1|F1 | HIGH | 1.00 | 30.8 [23.5, 35.4] | 3.65 [-1.28, 9.97] | 23.8 | 29.9 | 69.0 |
| RAND-B1|F1 | LOW | 1.00 | 24.7 [21.0, 31.0] | -2.41 [-5.28, 2.09] | 19.4 | 31.7 | 71.9 |
| RAND-B1|F1 | MED | 1.00 | 28.0 [22.4, 34.4] | 0.83 [-1.64, 6.50] | 21.0 | 30.3 | 69.0 |
| RAND-B1|F1 | HIGH | 1.00 | 29.3 [22.8, 35.6] | 2.13 [0.04, 8.36] | 22.4 | 28.4 | 66.4 |
| HIND-B1|F1 | LOW | 0.65 | 12.2 [9.9, 14.9] | -14.94 [-20.44, -9.12] | 11.9 | 34.6 | 76.0 |
| HIND-B1|F1 | MED | 0.54 | 12.6 [10.7, 16.7] | -14.51 [-19.12, -8.28] | 13.9 | 32.1 | 70.6 |
| HIND-B1|F1 | HIGH | 0.48 | 15.1 [11.6, 18.5] | -12.04 [-17.14, -6.13] | 17.5 | 30.2 | 66.0 |
| Q-topk | LOW | 1.00 | 26.5 [20.3, 34.2] | -0.63 [-2.84, 0.00] | 19.6 | 29.9 | 65.8 |
| Q-topk | MED | 1.00 | 27.6 [20.5, 34.2] | 0.43 [0.00, 3.64] | 19.6 | 29.1 | 66.0 |
| Q-topk | HIGH | 1.00 | 27.6 [20.6, 34.2] | 0.43 [0.00, 3.64] | 19.6 | 28.7 | 65.8 |

### Curve (second look, MED)

| policy | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| never ask (H0) | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] | 27.1 [20.5, 34.2] |
| E1 policy S0 + F0 | 27.1 [20.5, 34.2] | 26.0 [22.5, 30.9] | 26.6 [22.8, 30.6] | 26.6 [22.8, 31.0] |
| pick S2 + F1 | 27.1 [20.5, 34.2] | 26.0 [22.2, 31.0] | 23.6 [21.9, 28.0] | 24.0 [22.0, 28.1] |
| random (F1) | 27.1 [20.5, 34.2] | 28.0 [22.4, 34.4] | 27.1 [22.8, 33.0] | 27.0 [23.5, 31.3] |
| hindsight (F1) | 27.1 [20.5, 34.2] | 12.6 [10.7, 16.7] | 12.1 [9.7, 14.2] | 12.1 [9.7, 14.2] |

### Pick vs the others, MED paired diff of medians [CI] (negative = pick better)

- S2-B1|F1 minus H0: -1.12 [-6.07, 4.57]
- S2-B1|F1 minus H1|F0: -6.43 [-11.92, -1.68]
- S2-B1|F1 minus S0-B1|F0: -0.00 [-3.49, 2.68]
- S2-B1|F1 minus RAND-B1|F1: -1.95 [-6.65, 1.29]

### Strata: H0 name correct vs wrong (MED)

| stratum | n objects | arm | kcal median [CI] | diff vs H0 [CI] |
|---|---|---|---|---|
| H0 name correct | 100 | H0 | 20.2 [15.5, 27.1] | - |
| H0 name correct | 100 | ORACLE | 21.0 [17.1, 27.6] | 0.74 [-1.23, 4.86] |
| H0 name correct | 100 | S2-B1|F1 | 22.0 [19.1, 26.0] | 1.83 [-2.20, 5.15] |
| H0 name correct | 100 | S0-B1|F0 | 23.3 [21.0, 27.4] | 3.07 [-0.43, 7.03] |
| H0 name wrong | 51 | H0 | 50.5 [34.2, 62.1] | - |
| H0 name wrong | 51 | ORACLE | 26.5 [20.9, 37.5] | -24.02 [-34.77, -2.23] |
| H0 name wrong | 51 | S2-B1|F1 | 39.4 [29.6, 50.5] | -11.13 [-20.38, 3.90] |
| H0 name wrong | 51 | S0-B1|F0 | 35.8 [25.9, 45.6] | -14.77 [-26.36, 3.16] |

### Failure cases (second look): S2-B1|F1

| object | H0 kcal APE | arm kcal APE | VLM name | GT category | arm name(s) priced |
|---|---|---|---|---|---|
| Tuna_salad__new_tuna_salad_1 | 8 | 80 | chili | Tuna_salad | [('salad', 3), ('tuna salad', 2)] |
| Crab cake__new_crab_cake_3 | 34 | 75 | fried chicken nugget | Crab cake | [('fried chicken nugget', 5)] |
| Crab cake__new_crab_cake_2 | 56 | 94 | fried chicken nugget | Crab cake | [('fried chicken nugget', 5)] |
| Quickbread__quickbread_3 | 3 | 38 | yellow candy bar | Quickbread | [('bread', 3), ('yellow candy bar', 2)] |
| Lobster__new_lobster_1 | 12 | 46 | lobster claw | Lobster | [('lobster claw', 2), ('lobster', 2)] |
| Whole_Chicken__chicken_3 | 11 | 45 | roasted chicken | Whole_Chicken | [('roasted chicken', 5)] |
| Beans__baked_bean_2 | 0 | 34 | chili | Beans | [('beans', 4), ('baked beans', 1)] |
| Guacamole__new_guacamole_1 | 64 | 96 | key lime pie | Guacamole | [('key lime pie', 5)] |
