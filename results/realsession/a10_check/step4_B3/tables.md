# PAR/kcal session read-out (weighed session)

Tool par_kcal_session v1 (stage K8); definitions: docs/KCAL_SESSION.md section 1. No verdict is attached to any line. Errors are signed, in percent of the weighed value; the unit is the item; intervals are 95 % percentile intervals of a bootstrap over plates (none with fewer than two plates). Paired lines: mean over items of |e(line)| - |e(reference)|, negative = closer to the weighed value than the reference.

Functions: S = shipped rule; F1 = table c1508b1539ce; FREEZE.json sha256 0365a074d538 (the commit the tool ran from is in run.json).

## Counts (weighed session)

| count | value |
|---|---|
| arm_volume_missing_e1s | 6 |
| arm_volume_missing_e2s | 6 |
| arm_volume_missing_e3s | 6 |
| arm_volume_missing_e4s | 6 |
| items_in_truth_table | 4 |
| items_true_name_has_row_F1 | 4 |
| items_valid_mass | 4 |
| items_valid_volume | 4 |
| items_with_kcal_per_100g | 4 |
| plates_in_truth_table | 2 |
| rows_kcal_lines_possible | 96 |
| rows_no_kcal_from_the_lookup | 0 |
| rows_nutrition_fndds | 24 |
| rows_nutrition_local | 72 |
| rows_priced | 96 |
| rows_truth_mass_not_valid | 0 |
| sheet_issues | 0 |
| sheet_items_not_food | 0 |
| tv_rows_read | 8 |
| tv_rows_used | 8 |
| tv_rows_with_chain_mass | 8 |

Items whose true name has a row of F1: 4 of 4; every other item is priced by the shipped rule in each F1 line (so that line equals S there).

## D, the density stage alone (weighed session)

| item | food | shape | weighed g | displ. mL | measured density | S: density (source) | F1: density (source) | S err % | F1 err % | status |
|---|---|---|---|---|---|---|---|---|---|---|
| P01a | kiwi | round | 95.0 | 90.5 | 1.050 | 1.000 (shipped single) | 1.008 (row n=4) | -4.7 | -3.9 | ok |
| P01b | sweet potato | round | 270.0 | 252.0 | 1.071 | 1.100 (shipped single) | 1.067 (row n=3) | +2.7 | -0.4 | ok |
| P02a | kiwi | round | 95.0 | 90.5 | 1.050 | 1.000 (shipped single) | 1.008 (row n=4) | -4.7 | -3.9 | ok |
| P02b | sweet potato | round | 270.0 | 252.0 | 1.071 | 1.100 (shipped single) | 1.067 (row n=3) | +2.7 | -0.4 | ok |

D summary (weighed session; piles left out):

| function | n items | n plates | median abs % | mean signed % | vs S | vs F1 |
|---|---|---|---|---|---|---|
| S | 4 | 2 | 3.7 [3.7, 3.7] | -1.0 [-1.0, -1.0] |  |  |
| F1 | 4 | 2 | 2.2 [2.2, 2.2] | -2.2 [-2.2, -2.2] | -1.5 [-1.5, -1.5] |  |

D by shape class (weighed session; descriptive, points only):

| shape class | n | median abs % S | median abs % F1 |
|---|---|---|---|
| round | 4 | 3.7 | 2.2 |

M = mass of each volume arm priced by S, F1 (and F2) against the weighed mass; reference line = the chain's own mass of the registered arm.

## M, mass: guided scans, stage order masks-first [primary cell] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 5.8 | +5.8 |  |  |
| gate | true | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 4.7 | +4.7 | -1.1 | -1.1 |
| gate | chain | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 3.4 | +3.4 | -2.4 | -2.4 |
| e1 | true | S | 2 | 1 | 0.8 | +0.8 | -5.0 |  |
| e1 | true | F1 | 2 | 1 | 1.6 | -0.3 | -4.3 | +0.8 |
| e1 | chain | S | 2 | 1 | 0.8 | +0.8 | -5.0 |  |
| e1 | chain | F1 | 2 | 1 | 1.5 | -1.5 | -4.3 | +0.7 |
| e2 | true | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 4.7 | +4.7 | -1.1 | -1.1 |
| e2 | chain | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 3.4 | +3.4 | -2.4 | -2.4 |
| e3 | true | S | 2 | 1 | 2.0 | +2.0 | -3.8 |  |
| e3 | true | F1 | 2 | 1 | 1.7 | +0.9 | -4.1 | -0.3 |
| e3 | chain | S | 2 | 1 | 2.0 | +2.0 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.4 | -0.3 | -5.4 | -1.6 |
| e4 | true | S | 2 | 1 | 3.3 | +3.3 | -2.5 |  |
| e4 | true | F1 | 2 | 1 | 2.2 | +2.2 | -3.6 | -1.1 |
| e4 | chain | S | 2 | 1 | 3.3 | +3.3 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 0.9 | +0.9 | -4.9 | -2.4 |

## M, mass: guided scans, stage order automatic [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 6.9 | +6.9 |  |  |
| gate | true | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 5.8 | +5.8 | -1.1 | -1.1 |
| gate | chain | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.4 | +4.4 | -2.5 | -2.5 |
| e1 | true | S | 2 | 1 | 1.9 | +1.9 | -5.0 |  |
| e1 | true | F1 | 2 | 1 | 1.6 | +0.8 | -5.3 | -0.3 |
| e1 | chain | S | 2 | 1 | 1.9 | +1.9 | -5.0 |  |
| e1 | chain | F1 | 2 | 1 | 0.5 | -0.5 | -6.4 | -1.4 |
| e2 | true | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 5.8 | +5.8 | -1.1 | -1.1 |
| e2 | chain | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.4 | +4.4 | -2.5 | -2.5 |
| e3 | true | S | 2 | 1 | 3.1 | +3.1 | -3.8 |  |
| e3 | true | F1 | 2 | 1 | 2.0 | +2.0 | -4.9 | -1.1 |
| e3 | chain | S | 2 | 1 | 3.1 | +3.1 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.7 | +0.7 | -6.2 | -2.4 |
| e4 | true | S | 2 | 1 | 4.4 | +4.4 | -2.6 |  |
| e4 | true | F1 | 2 | 1 | 3.2 | +3.2 | -3.7 | -1.1 |
| e4 | chain | S | 2 | 1 | 4.4 | +4.4 | -2.6 |  |
| e4 | chain | F1 | 2 | 1 | 1.9 | +1.9 | -5.0 | -2.4 |

## M, mass: free scans, stage order automatic [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 13.0 | -13.0 |  |  |
| gate | true | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 14.0 | -14.0 | +1.0 | +1.0 |
| gate | chain | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 15.0 | -15.0 | +2.0 | +2.0 |
| e1 | true | S | 2 | 1 | 21.1 | -21.1 | +8.2 |  |
| e1 | true | F1 | 2 | 1 | 22.0 | -22.0 | +9.1 | +0.9 |
| e1 | chain | S | 2 | 1 | 21.1 | -21.1 | +8.2 |  |
| e1 | chain | F1 | 2 | 1 | 23.0 | -23.0 | +10.0 | +1.8 |
| e2 | true | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 14.0 | -14.0 | +1.0 | +1.0 |
| e2 | chain | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 15.0 | -15.0 | +2.0 | +2.0 |
| e3 | true | S | 2 | 1 | 19.2 | -19.2 | +6.2 |  |
| e3 | true | F1 | 2 | 1 | 20.1 | -20.1 | +7.1 | +0.9 |
| e3 | chain | S | 2 | 1 | 19.2 | -19.2 | +6.2 |  |
| e3 | chain | F1 | 2 | 1 | 21.0 | -21.0 | +8.1 | +1.9 |
| e4 | true | S | 2 | 1 | 17.1 | -17.1 | +4.2 |  |
| e4 | true | F1 | 2 | 1 | 18.1 | -18.1 | +5.1 | +0.9 |
| e4 | chain | S | 2 | 1 | 17.1 | -17.1 | +4.2 |  |
| e4 | chain | F1 | 2 | 1 | 19.1 | -19.1 | +6.1 | +1.9 |

## M, mass: free scans, stage order masks-first [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 3.3 | -1.7 |  |  |
| gate | true | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 2.8 | -2.8 | -0.4 | -0.4 |
| gate | chain | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.0 | -4.0 | +0.8 | +0.8 |
| e1 | true | S | 2 | 1 | 12.6 | -12.6 | +9.3 |  |
| e1 | true | F1 | 2 | 1 | 13.5 | -13.5 | +10.3 | +1.0 |
| e1 | chain | S | 2 | 1 | 12.6 | -12.6 | +9.3 |  |
| e1 | chain | F1 | 2 | 1 | 14.6 | -14.6 | +11.3 | +2.0 |
| e2 | true | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 2.8 | -2.8 | -0.4 | -0.4 |
| e2 | chain | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.0 | -4.0 | +0.8 | +0.8 |
| e3 | true | S | 2 | 1 | 10.0 | -10.0 | +6.7 |  |
| e3 | true | F1 | 2 | 1 | 11.0 | -11.0 | +7.7 | +1.0 |
| e3 | chain | S | 2 | 1 | 10.0 | -10.0 | +6.7 |  |
| e3 | chain | F1 | 2 | 1 | 12.1 | -12.1 | +8.8 | +2.1 |
| e4 | true | S | 2 | 1 | 7.3 | -7.3 | +4.1 |  |
| e4 | true | F1 | 2 | 1 | 8.3 | -8.3 | +5.1 | +1.0 |
| e4 | chain | S | 2 | 1 | 7.3 | -7.3 | +4.1 |  |
| e4 | chain | F1 | 2 | 1 | 9.5 | -9.5 | +6.2 | +2.2 |
| e1s | true | S | 2 | 1 | 1.5 | -0.9 | -1.8 |  |
| e1s | true | F1 | 2 | 1 | 2.0 | -2.0 | -1.3 | +0.5 |
| e1s | chain | S | 2 | 1 | 1.5 | -0.9 | -1.8 |  |
| e1s | chain | F1 | 2 | 1 | 3.2 | -3.2 | -0.1 | +1.7 |
| e2s | true | S | 2 | 1 | 13.7 | +13.7 | +10.5 |  |
| e2s | true | F1 | 2 | 1 | 12.5 | +12.5 | +9.3 | -1.2 |
| e2s | chain | S | 2 | 1 | 13.7 | +13.7 | +10.5 |  |
| e2s | chain | F1 | 2 | 1 | 11.1 | +11.1 | +7.9 | -2.6 |
| e3s | true | S | 2 | 1 | 2.6 | +2.6 | -0.7 |  |
| e3s | true | F1 | 2 | 1 | 1.5 | +1.5 | -1.8 | -1.1 |
| e3s | chain | S | 2 | 1 | 2.6 | +2.6 | -0.7 |  |
| e3s | chain | F1 | 2 | 1 | 0.8 | +0.2 | -2.5 | -1.8 |
| e4s | true | S | 2 | 1 | 6.2 | +6.2 | +2.9 |  |
| e4s | true | F1 | 2 | 1 | 5.0 | +5.0 | +1.8 | -1.2 |
| e4s | chain | S | 2 | 1 | 6.2 | +6.2 | +2.9 |  |
| e4s | chain | F1 | 2 | 1 | 3.7 | +3.7 | +0.5 | -2.5 |

K = kcal of the same lines (mass x the E0 value per 100 g of the name used) against weighed mass x the sheet's kcal per 100 g; only items that have that value. With the true name both sides read the same table when the sheet holds the E0 value of that name, so K then repeats M (a check); with the chain's name K adds the effect of a wrong name.

## K, kcal: guided scans, stage order masks-first [primary cell] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 4.9 | +4.9 |  |  |
| gate | true (check) | S | 2 | 1 | 5.8 | +5.8 | +0.9 |  |
| gate | true (check) | F1 | 2 | 1 | 4.7 | +4.7 | -0.3 | -1.1 |
| gate | chain | S | 2 | 1 | 4.9 | +4.9 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 2.5 | +2.5 | -2.4 | -2.4 |
| e1 | true (check) | S | 2 | 1 | 0.8 | +0.8 | -4.2 |  |
| e1 | true (check) | F1 | 2 | 1 | 1.6 | -0.3 | -3.4 | +0.8 |
| e1 | chain | S | 2 | 1 | 1.2 | 0.0 | -3.8 |  |
| e1 | chain | F1 | 2 | 1 | 2.3 | -2.3 | -2.6 | +1.2 |
| e2 | true (check) | S | 2 | 1 | 5.8 | +5.8 | +0.9 |  |
| e2 | true (check) | F1 | 2 | 1 | 4.7 | +4.7 | -0.3 | -1.1 |
| e2 | chain | S | 2 | 1 | 4.9 | +4.9 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 2.5 | +2.5 | -2.4 | -2.4 |
| e3 | true (check) | S | 2 | 1 | 2.0 | +2.0 | -2.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 1.7 | +0.9 | -3.3 | -0.3 |
| e3 | chain | S | 2 | 1 | 1.2 | +1.2 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 1.2 | -1.2 | -3.8 | 0.0 |
| e4 | true (check) | S | 2 | 1 | 3.3 | +3.3 | -1.7 |  |
| e4 | true (check) | F1 | 2 | 1 | 2.2 | +2.2 | -2.8 | -1.1 |
| e4 | chain | S | 2 | 1 | 2.4 | +2.4 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 0.3 | +0.1 | -4.7 | -2.2 |

## K, kcal: guided scans, stage order automatic [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 6.0 | +6.0 |  |  |
| gate | true (check) | S | 2 | 1 | 6.9 | +6.9 | +0.9 |  |
| gate | true (check) | F1 | 2 | 1 | 5.8 | +5.8 | -0.3 | -1.1 |
| gate | chain | S | 2 | 1 | 6.0 | +6.0 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 3.6 | +3.6 | -2.5 | -2.5 |
| e1 | true (check) | S | 2 | 1 | 1.9 | +1.9 | -4.2 |  |
| e1 | true (check) | F1 | 2 | 1 | 1.6 | +0.8 | -4.4 | -0.3 |
| e1 | chain | S | 2 | 1 | 1.2 | +1.0 | -4.9 |  |
| e1 | chain | F1 | 2 | 1 | 1.3 | -1.3 | -4.7 | +0.1 |
| e2 | true (check) | S | 2 | 1 | 6.9 | +6.9 | +0.9 |  |
| e2 | true (check) | F1 | 2 | 1 | 5.8 | +5.8 | -0.3 | -1.1 |
| e2 | chain | S | 2 | 1 | 6.0 | +6.0 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 3.6 | +3.6 | -2.5 | -2.5 |
| e3 | true (check) | S | 2 | 1 | 3.1 | +3.1 | -2.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 2.0 | +2.0 | -4.0 | -1.1 |
| e3 | chain | S | 2 | 1 | 2.3 | +2.3 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.4 | -0.1 | -5.6 | -1.9 |
| e4 | true (check) | S | 2 | 1 | 4.4 | +4.4 | -1.7 |  |
| e4 | true (check) | F1 | 2 | 1 | 3.2 | +3.2 | -2.8 | -1.1 |
| e4 | chain | S | 2 | 1 | 3.5 | +3.5 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 1.1 | +1.1 | -4.9 | -2.4 |

## K, kcal: free scans, stage order automatic [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 13.6 | -13.6 |  |  |
| gate | true (check) | S | 2 | 1 | 13.0 | -13.0 | -0.7 |  |
| gate | true (check) | F1 | 2 | 1 | 14.0 | -14.0 | +0.3 | +1.0 |
| gate | chain | S | 2 | 1 | 13.6 | -13.6 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 15.7 | -15.7 | +2.0 | +2.0 |
| e1 | true (check) | S | 2 | 1 | 21.1 | -21.1 | +7.5 |  |
| e1 | true (check) | F1 | 2 | 1 | 22.0 | -22.0 | +8.4 | +0.9 |
| e1 | chain | S | 2 | 1 | 21.8 | -21.8 | +8.1 |  |
| e1 | chain | F1 | 2 | 1 | 23.6 | -23.6 | +9.9 | +1.8 |
| e2 | true (check) | S | 2 | 1 | 13.0 | -13.0 | -0.7 |  |
| e2 | true (check) | F1 | 2 | 1 | 14.0 | -14.0 | +0.3 | +1.0 |
| e2 | chain | S | 2 | 1 | 13.6 | -13.6 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 15.7 | -15.7 | +2.0 | +2.0 |
| e3 | true (check) | S | 2 | 1 | 19.2 | -19.2 | +5.5 |  |
| e3 | true (check) | F1 | 2 | 1 | 20.1 | -20.1 | +6.4 | +0.9 |
| e3 | chain | S | 2 | 1 | 19.8 | -19.8 | +6.2 |  |
| e3 | chain | F1 | 2 | 1 | 21.7 | -21.7 | +8.0 | +1.9 |
| e4 | true (check) | S | 2 | 1 | 17.1 | -17.1 | +3.5 |  |
| e4 | true (check) | F1 | 2 | 1 | 18.1 | -18.1 | +4.5 | +0.9 |
| e4 | chain | S | 2 | 1 | 17.8 | -17.8 | +4.2 |  |
| e4 | chain | F1 | 2 | 1 | 19.7 | -19.7 | +6.1 | +1.9 |

## K, kcal: free scans, stage order masks-first [descriptive] (weighed session)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 4.0 | -2.5 |  |  |
| gate | true (check) | S | 2 | 1 | 3.3 | -1.7 | -0.8 |  |
| gate | true (check) | F1 | 2 | 1 | 2.8 | -2.8 | -1.2 | -0.4 |
| gate | chain | S | 2 | 1 | 4.0 | -2.5 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.8 | -4.8 | +0.8 | +0.8 |
| e1 | true (check) | S | 2 | 1 | 12.6 | -12.6 | +8.5 |  |
| e1 | true (check) | F1 | 2 | 1 | 13.5 | -13.5 | +9.5 | +1.0 |
| e1 | chain | S | 2 | 1 | 13.2 | -13.2 | +9.2 |  |
| e1 | chain | F1 | 2 | 1 | 15.3 | -15.3 | +11.2 | +2.0 |
| e2 | true (check) | S | 2 | 1 | 3.3 | -1.7 | -0.8 |  |
| e2 | true (check) | F1 | 2 | 1 | 2.8 | -2.8 | -1.2 | -0.4 |
| e2 | chain | S | 2 | 1 | 4.0 | -2.5 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.8 | -4.8 | +0.8 | +0.8 |
| e3 | true (check) | S | 2 | 1 | 10.0 | -10.0 | +5.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 11.0 | -11.0 | +7.0 | +1.0 |
| e3 | chain | S | 2 | 1 | 10.7 | -10.7 | +6.6 |  |
| e3 | chain | F1 | 2 | 1 | 12.8 | -12.8 | +8.7 | +2.1 |
| e4 | true (check) | S | 2 | 1 | 7.3 | -7.3 | +3.3 |  |
| e4 | true (check) | F1 | 2 | 1 | 8.3 | -8.3 | +4.3 | +1.0 |
| e4 | chain | S | 2 | 1 | 8.0 | -8.0 | +4.0 |  |
| e4 | chain | F1 | 2 | 1 | 10.2 | -10.2 | +6.2 | +2.2 |
| e1s | true (check) | S | 2 | 1 | 1.5 | -0.9 | -2.6 |  |
| e1s | true (check) | F1 | 2 | 1 | 2.0 | -2.0 | -2.0 | +0.5 |
| e1s | chain | S | 2 | 1 | 2.3 | -1.7 | -1.8 |  |
| e1s | chain | F1 | 2 | 1 | 4.0 | -4.0 | 0.0 | +1.7 |
| e2s | true (check) | S | 2 | 1 | 13.7 | +13.7 | +9.7 |  |
| e2s | true (check) | F1 | 2 | 1 | 12.5 | +12.5 | +8.5 | -1.2 |
| e2s | chain | S | 2 | 1 | 12.8 | +12.8 | +8.8 |  |
| e2s | chain | F1 | 2 | 1 | 10.2 | +10.2 | +6.2 | -2.6 |
| e3s | true (check) | S | 2 | 1 | 2.6 | +2.6 | -1.5 |  |
| e3s | true (check) | F1 | 2 | 1 | 1.5 | +1.5 | -2.6 | -1.1 |
| e3s | chain | S | 2 | 1 | 2.3 | +1.7 | -1.7 |  |
| e3s | chain | F1 | 2 | 1 | 1.6 | -0.6 | -2.4 | -0.7 |
| e4s | true (check) | S | 2 | 1 | 6.2 | +6.2 | +2.1 |  |
| e4s | true (check) | F1 | 2 | 1 | 5.0 | +5.0 | +1.0 | -1.2 |
| e4s | chain | S | 2 | 1 | 5.3 | +5.3 | +1.3 |  |
| e4s | chain | F1 | 2 | 1 | 2.9 | +2.9 | -1.2 | -2.4 |

## R, share of weighed masses inside the 80 % range (weighed session)

| range | cell | function | n items | n plates | share inside % [95 %] | half-width |
|---|---|---|---|---|---|---|
| D | D: displacement volume, true name | F1 | 4 | 2 | 100.0 [100.0, 100.0] | h = 0.1543 (log scale, stage residuals only) |
| E3 | guided scans, stage order masks-first [primary cell] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | guided scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order masks-first [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |

## Checks (weighed session)

- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose the carve: 8 of 8; gate chose plane closing: 0 of 0, a difference is expected there: the chain prices the raw envelope).
- The sheet's displacement volume (this tool) against MAIN's `vol_truth_ml`: 8 rows, largest relative difference 0, valid-volume flag differs on 0 rows.

## Not available (weighed session)

- F2: not given (--table2 / --halfwidths2); no F2 line is printed
