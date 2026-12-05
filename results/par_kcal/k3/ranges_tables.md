# K3 part B: half-widths and coverage at the TRUE volume (development objects, primary only)

Residual r = ln(predicted / true) at the true volume. Half-width h = the ceil((n + 1) x 0.8)-th smallest |r|; the range of a value v is [v exp(-h), v exp(h)]. Kcal truth is the object's own sheet kcal (the dataset's FNDDS code times the weight), so every kcal figure is agreement with that table.

## R1. Half-widths (80 % nominal)

| quantity | source | protocol | n | k | h (log scale) | range of a value v |
|---|---|---|---|---|---|---|
| mass | row | SEEN FOOD: leave-one-object-out, mode dsh | 166 | 134 | 0.154 | [0.86 v, 1.17 v] |
| mass | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 166 | 134 | 0.260 | [0.77 v, 1.30 v] |
| kcal_e0 | row | SEEN FOOD: leave-one-object-out, mode dsh | 164 | 132 | 0.273 | [0.76 v, 1.31 v] |
| kcal_e0 | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 164 | 132 | 0.395 | [0.67 v, 1.48 v] |
| kcal_e1 | row | SEEN FOOD: leave-one-object-out, mode dsh | 164 | 132 | 0.316 | [0.73 v, 1.37 v] |
| kcal_e1 | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 164 | 132 | 0.390 | [0.68 v, 1.48 v] |
| mass | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 166 | 134 | 0.169 | [0.84 v, 1.18 v] |
| kcal_e0 | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 164 | 132 | 0.271 | [0.76 v, 1.31 v] |
| kcal_e1 | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 164 | 132 | 0.320 | [0.73 v, 1.38 v] |

## R2. Coverage at the true volume, the half-width of each family taken from the OTHER families

| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] |
|---|---|---|---|---|---|---|
| mass | row | 50 % | 166 | 36 | 86 | 51.8 [39.4, 63.3] |
| mass | row | 80 % | 166 | 36 | 131 | 78.9 [68.6, 87.7] |
| mass | row | 90 % | 166 | 36 | 149 | 89.8 [83.4, 95.1] |
| mass | shipped rule | 50 % | 166 | 36 | 82 | 49.4 [37.3, 61.2] |
| mass | shipped rule | 80 % | 166 | 36 | 134 | 80.7 [71.1, 88.9] |
| mass | shipped rule | 90 % | 166 | 36 | 150 | 90.4 [82.8, 96.4] |
| kcal_e0 | row | 50 % | 164 | 36 | 82 | 50.0 [37.6, 63.0] |
| kcal_e0 | row | 80 % | 164 | 36 | 131 | 79.9 [69.4, 89.3] |
| kcal_e0 | row | 90 % | 164 | 36 | 148 | 90.2 [80.3, 97.5] |
| kcal_e0 | shipped rule | 50 % | 164 | 36 | 82 | 50.0 [37.1, 63.3] |
| kcal_e0 | shipped rule | 80 % | 164 | 36 | 129 | 78.7 [65.4, 90.7] |
| kcal_e0 | shipped rule | 90 % | 164 | 36 | 148 | 90.2 [81.1, 97.2] |
| kcal_e1 | row | 50 % | 164 | 36 | 83 | 50.6 [37.7, 63.9] |
| kcal_e1 | row | 80 % | 164 | 36 | 132 | 80.5 [67.8, 91.4] |
| kcal_e1 | row | 90 % | 164 | 36 | 147 | 89.6 [77.5, 99.4] |
| kcal_e1 | shipped rule | 50 % | 164 | 36 | 83 | 50.6 [37.9, 63.4] |
| kcal_e1 | shipped rule | 80 % | 164 | 36 | 131 | 79.9 [66.5, 91.6] |
| kcal_e1 | shipped rule | 90 % | 164 | 36 | 147 | 89.6 [78.0, 98.8] |
