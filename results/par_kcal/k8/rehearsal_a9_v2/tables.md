# PAR/kcal session read-out (rehearsal, development data, two scans of one meal)

Tool par_kcal_session v1 (stage K8); definitions: docs/KCAL_SESSION.md section 1. No verdict is attached to any line. Errors are signed, in percent of the weighed value; the unit is the item; intervals are 95 % percentile intervals of a bootstrap over plates (none with fewer than two plates). Paired lines: mean over items of |e(line)| - |e(reference)|, negative = closer to the weighed value than the reference.

**rehearsal, development data, two scans of one meal.** Development data: the reference volume is a weighed mass divided by a handbook density. Read-out D is circular here and carries no numbers.

Functions: S = shipped rule; F1 = table c1508b1539ce, F2 (exploratory) = table 352a3d3422a5; FREEZE.json sha256 0365a074d538 (the commit the tool ran from is in run.json).

F2 (exploratory) is version 2 as frozen (FREEZE_V2.json sha256 5693d4272dee; 13 files verified before the folder was read): name resolution steps a, b = (a) equality of the normalised names, (b) the aliases of the sheet (an alias reaches the row of its food name when that name has a row); every other name is priced by S.

## Counts (rehearsal, development data, two scans of one meal)

| count | value |
|---|---|
| arm_volume_missing_e1s | 6 |
| arm_volume_missing_e2s | 6 |
| arm_volume_missing_e3s | 6 |
| arm_volume_missing_e4s | 6 |
| items_in_truth_table | 4 |
| items_true_name_has_row_F1 | 4 |
| items_true_name_has_row_F2 | 4 |
| items_valid_mass | 4 |
| items_valid_volume | 4 |
| items_with_kcal_per_100g | 4 |
| plates_in_truth_table | 2 |
| rows_F2_row_by_step_a_chain | 48 |
| rows_F2_row_by_step_a_true | 48 |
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

Items whose true name has a row of F2 (exploratory): 4 of 4; every other item is priced by the shipped rule in each F2 line (so that line equals S there).

## D, the density stage alone (rehearsal, development data, two scans of one meal)

**not a result: circular** (the reference volume of these items is a weighed mass divided by a handbook density, so the density stage would be scored against itself). The items are listed in `density_items.csv` without predictions.

M = mass of each volume arm priced by S, F1 (and F2) against the weighed mass; reference line = the chain's own mass of the registered arm.

## M, mass: guided scans, stage order masks-first [primary cell] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 5.8 | +5.8 |  |  |
| gate | true | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 4.7 | +4.7 | -1.1 | -1.1 |
| gate | true | F2 (exploratory) | 2 | 1 | 4.6 | +4.6 | -1.2 | -1.2 |
| gate | chain | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 3.4 | +3.4 | -2.4 | -2.4 |
| gate | chain | F2 (exploratory) | 2 | 1 | 3.3 | +3.3 | -2.5 | -2.5 |
| e1 | true | S | 2 | 1 | 0.8 | +0.8 | -5.0 |  |
| e1 | true | F1 | 2 | 1 | 1.6 | -0.3 | -4.3 | +0.8 |
| e1 | true | F2 (exploratory) | 2 | 1 | 1.6 | -0.3 | -4.2 | +0.8 |
| e1 | chain | S | 2 | 1 | 0.8 | +0.8 | -5.0 |  |
| e1 | chain | F1 | 2 | 1 | 1.5 | -1.5 | -4.3 | +0.7 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 1.6 | -1.6 | -4.2 | +0.8 |
| e2 | true | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 4.7 | +4.7 | -1.1 | -1.1 |
| e2 | true | F2 (exploratory) | 2 | 1 | 4.6 | +4.6 | -1.2 | -1.2 |
| e2 | chain | S | 2 | 1 | 5.8 | +5.8 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 3.4 | +3.4 | -2.4 | -2.4 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 3.3 | +3.3 | -2.5 | -2.5 |
| e3 | true | S | 2 | 1 | 2.0 | +2.0 | -3.8 |  |
| e3 | true | F1 | 2 | 1 | 1.7 | +0.9 | -4.1 | -0.3 |
| e3 | true | F2 (exploratory) | 2 | 1 | 1.8 | +0.9 | -4.0 | -0.3 |
| e3 | chain | S | 2 | 1 | 2.0 | +2.0 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.4 | -0.3 | -5.4 | -1.6 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 0.5 | -0.4 | -5.3 | -1.6 |
| e4 | true | S | 2 | 1 | 3.3 | +3.3 | -2.5 |  |
| e4 | true | F1 | 2 | 1 | 2.2 | +2.2 | -3.6 | -1.1 |
| e4 | true | F2 (exploratory) | 2 | 1 | 2.1 | +2.1 | -3.7 | -1.2 |
| e4 | chain | S | 2 | 1 | 3.3 | +3.3 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 0.9 | +0.9 | -4.9 | -2.4 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 0.8 | +0.8 | -5.0 | -2.5 |

## M, mass: guided scans, stage order automatic [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 6.9 | +6.9 |  |  |
| gate | true | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 5.8 | +5.8 | -1.1 | -1.1 |
| gate | true | F2 (exploratory) | 2 | 1 | 5.7 | +5.7 | -1.2 | -1.2 |
| gate | chain | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.4 | +4.4 | -2.5 | -2.5 |
| gate | chain | F2 (exploratory) | 2 | 1 | 4.4 | +4.4 | -2.6 | -2.6 |
| e1 | true | S | 2 | 1 | 1.9 | +1.9 | -5.0 |  |
| e1 | true | F1 | 2 | 1 | 1.6 | +0.8 | -5.3 | -0.3 |
| e1 | true | F2 (exploratory) | 2 | 1 | 1.7 | +0.7 | -5.3 | -0.2 |
| e1 | chain | S | 2 | 1 | 1.9 | +1.9 | -5.0 |  |
| e1 | chain | F1 | 2 | 1 | 0.5 | -0.5 | -6.4 | -1.4 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 0.6 | -0.6 | -6.3 | -1.3 |
| e2 | true | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 5.8 | +5.8 | -1.1 | -1.1 |
| e2 | true | F2 (exploratory) | 2 | 1 | 5.7 | +5.7 | -1.2 | -1.2 |
| e2 | chain | S | 2 | 1 | 6.9 | +6.9 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.4 | +4.4 | -2.5 | -2.5 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 4.4 | +4.4 | -2.6 | -2.6 |
| e3 | true | S | 2 | 1 | 3.1 | +3.1 | -3.8 |  |
| e3 | true | F1 | 2 | 1 | 2.0 | +2.0 | -4.9 | -1.1 |
| e3 | true | F2 (exploratory) | 2 | 1 | 1.9 | +1.9 | -5.0 | -1.2 |
| e3 | chain | S | 2 | 1 | 3.1 | +3.1 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.7 | +0.7 | -6.2 | -2.4 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 0.6 | +0.6 | -6.3 | -2.5 |
| e4 | true | S | 2 | 1 | 4.4 | +4.4 | -2.6 |  |
| e4 | true | F1 | 2 | 1 | 3.2 | +3.2 | -3.7 | -1.1 |
| e4 | true | F2 (exploratory) | 2 | 1 | 3.2 | +3.2 | -3.7 | -1.2 |
| e4 | chain | S | 2 | 1 | 4.4 | +4.4 | -2.6 |  |
| e4 | chain | F1 | 2 | 1 | 1.9 | +1.9 | -5.0 | -2.4 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 1.9 | +1.9 | -5.1 | -2.5 |

## M, mass: free scans, stage order automatic [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 13.0 | -13.0 |  |  |
| gate | true | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 14.0 | -14.0 | +1.0 | +1.0 |
| gate | true | F2 (exploratory) | 2 | 1 | 14.0 | -14.0 | +1.1 | +1.1 |
| gate | chain | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 15.0 | -15.0 | +2.0 | +2.0 |
| gate | chain | F2 (exploratory) | 2 | 1 | 15.1 | -15.1 | +2.1 | +2.1 |
| e1 | true | S | 2 | 1 | 21.1 | -21.1 | +8.2 |  |
| e1 | true | F1 | 2 | 1 | 22.0 | -22.0 | +9.1 | +0.9 |
| e1 | true | F2 (exploratory) | 2 | 1 | 22.1 | -22.1 | +9.1 | +0.9 |
| e1 | chain | S | 2 | 1 | 21.1 | -21.1 | +8.2 |  |
| e1 | chain | F1 | 2 | 1 | 23.0 | -23.0 | +10.0 | +1.8 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 23.0 | -23.0 | +10.1 | +1.9 |
| e2 | true | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 14.0 | -14.0 | +1.0 | +1.0 |
| e2 | true | F2 (exploratory) | 2 | 1 | 14.0 | -14.0 | +1.1 | +1.1 |
| e2 | chain | S | 2 | 1 | 13.0 | -13.0 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 15.0 | -15.0 | +2.0 | +2.0 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 15.1 | -15.1 | +2.1 | +2.1 |
| e3 | true | S | 2 | 1 | 19.2 | -19.2 | +6.2 |  |
| e3 | true | F1 | 2 | 1 | 20.1 | -20.1 | +7.1 | +0.9 |
| e3 | true | F2 (exploratory) | 2 | 1 | 20.1 | -20.1 | +7.2 | +1.0 |
| e3 | chain | S | 2 | 1 | 19.2 | -19.2 | +6.2 |  |
| e3 | chain | F1 | 2 | 1 | 21.0 | -21.0 | +8.1 | +1.9 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 21.1 | -21.1 | +8.2 | +2.0 |
| e4 | true | S | 2 | 1 | 17.1 | -17.1 | +4.2 |  |
| e4 | true | F1 | 2 | 1 | 18.1 | -18.1 | +5.1 | +0.9 |
| e4 | true | F2 (exploratory) | 2 | 1 | 18.1 | -18.1 | +5.2 | +1.0 |
| e4 | chain | S | 2 | 1 | 17.1 | -17.1 | +4.2 |  |
| e4 | chain | F1 | 2 | 1 | 19.1 | -19.1 | +6.1 | +1.9 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 19.2 | -19.2 | +6.2 | +2.0 |

## M, mass: free scans, stage order masks-first [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 3.3 | -1.7 |  |  |
| gate | true | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| gate | true | F1 | 2 | 1 | 2.8 | -2.8 | -0.4 | -0.4 |
| gate | true | F2 (exploratory) | 2 | 1 | 2.9 | -2.9 | -0.4 | -0.4 |
| gate | chain | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.0 | -4.0 | +0.8 | +0.8 |
| gate | chain | F2 (exploratory) | 2 | 1 | 4.1 | -4.1 | +0.9 | +0.9 |
| e1 | true | S | 2 | 1 | 12.6 | -12.6 | +9.3 |  |
| e1 | true | F1 | 2 | 1 | 13.5 | -13.5 | +10.3 | +1.0 |
| e1 | true | F2 (exploratory) | 2 | 1 | 13.6 | -13.6 | +10.3 | +1.0 |
| e1 | chain | S | 2 | 1 | 12.6 | -12.6 | +9.3 |  |
| e1 | chain | F1 | 2 | 1 | 14.6 | -14.6 | +11.3 | +2.0 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 14.7 | -14.7 | +11.4 | +2.1 |
| e2 | true | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| e2 | true | F1 | 2 | 1 | 2.8 | -2.8 | -0.4 | -0.4 |
| e2 | true | F2 (exploratory) | 2 | 1 | 2.9 | -2.9 | -0.4 | -0.4 |
| e2 | chain | S | 2 | 1 | 3.3 | -1.7 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.0 | -4.0 | +0.8 | +0.8 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 4.1 | -4.1 | +0.9 | +0.9 |
| e3 | true | S | 2 | 1 | 10.0 | -10.0 | +6.7 |  |
| e3 | true | F1 | 2 | 1 | 11.0 | -11.0 | +7.7 | +1.0 |
| e3 | true | F2 (exploratory) | 2 | 1 | 11.0 | -11.0 | +7.8 | +1.1 |
| e3 | chain | S | 2 | 1 | 10.0 | -10.0 | +6.7 |  |
| e3 | chain | F1 | 2 | 1 | 12.1 | -12.1 | +8.8 | +2.1 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 12.1 | -12.1 | +8.9 | +2.2 |
| e4 | true | S | 2 | 1 | 7.3 | -7.3 | +4.1 |  |
| e4 | true | F1 | 2 | 1 | 8.3 | -8.3 | +5.1 | +1.0 |
| e4 | true | F2 (exploratory) | 2 | 1 | 8.4 | -8.4 | +5.1 | +1.1 |
| e4 | chain | S | 2 | 1 | 7.3 | -7.3 | +4.1 |  |
| e4 | chain | F1 | 2 | 1 | 9.5 | -9.5 | +6.2 | +2.2 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 9.5 | -9.5 | +6.3 | +2.2 |
| e1s | true | S | 2 | 1 | 1.5 | -0.9 | -1.8 |  |
| e1s | true | F1 | 2 | 1 | 2.0 | -2.0 | -1.3 | +0.5 |
| e1s | true | F2 (exploratory) | 2 | 1 | 2.0 | -2.0 | -1.2 | +0.6 |
| e1s | chain | S | 2 | 1 | 1.5 | -0.9 | -1.8 |  |
| e1s | chain | F1 | 2 | 1 | 3.2 | -3.2 | -0.1 | +1.7 |
| e1s | chain | F2 (exploratory) | 2 | 1 | 3.3 | -3.3 | 0.0 | +1.8 |
| e2s | true | S | 2 | 1 | 13.7 | +13.7 | +10.5 |  |
| e2s | true | F1 | 2 | 1 | 12.5 | +12.5 | +9.3 | -1.2 |
| e2s | true | F2 (exploratory) | 2 | 1 | 12.4 | +12.4 | +9.2 | -1.3 |
| e2s | chain | S | 2 | 1 | 13.7 | +13.7 | +10.5 |  |
| e2s | chain | F1 | 2 | 1 | 11.1 | +11.1 | +7.9 | -2.6 |
| e2s | chain | F2 (exploratory) | 2 | 1 | 11.0 | +11.0 | +7.8 | -2.7 |
| e3s | true | S | 2 | 1 | 2.6 | +2.6 | -0.7 |  |
| e3s | true | F1 | 2 | 1 | 1.5 | +1.5 | -1.8 | -1.1 |
| e3s | true | F2 (exploratory) | 2 | 1 | 1.4 | +1.4 | -1.8 | -1.2 |
| e3s | chain | S | 2 | 1 | 2.6 | +2.6 | -0.7 |  |
| e3s | chain | F1 | 2 | 1 | 0.8 | +0.2 | -2.5 | -1.8 |
| e3s | chain | F2 (exploratory) | 2 | 1 | 0.7 | +0.1 | -2.5 | -1.8 |
| e4s | true | S | 2 | 1 | 6.2 | +6.2 | +2.9 |  |
| e4s | true | F1 | 2 | 1 | 5.0 | +5.0 | +1.8 | -1.2 |
| e4s | true | F2 (exploratory) | 2 | 1 | 5.0 | +5.0 | +1.7 | -1.2 |
| e4s | chain | S | 2 | 1 | 6.2 | +6.2 | +2.9 |  |
| e4s | chain | F1 | 2 | 1 | 3.7 | +3.7 | +0.5 | -2.5 |
| e4s | chain | F2 (exploratory) | 2 | 1 | 3.6 | +3.6 | +0.4 | -2.5 |

K = kcal of the same lines (mass x the E0 value per 100 g of the name used) against weighed mass x the sheet's kcal per 100 g; only items that have that value. With the true name both sides read the same table when the sheet holds the E0 value of that name, so K then repeats M (a check); with the chain's name K adds the effect of a wrong name.

## K, kcal: guided scans, stage order masks-first [primary cell] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 4.9 | +4.9 |  |  |
| gate | true (check) | S | 2 | 1 | 5.8 | +5.8 | +0.9 |  |
| gate | true (check) | F1 | 2 | 1 | 4.7 | +4.7 | -0.3 | -1.1 |
| gate | true (check) | F2 (exploratory) | 2 | 1 | 4.6 | +4.6 | -0.3 | -1.2 |
| gate | chain | S | 2 | 1 | 4.9 | +4.9 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 2.5 | +2.5 | -2.4 | -2.4 |
| gate | chain | F2 (exploratory) | 2 | 1 | 2.4 | +2.4 | -2.5 | -2.5 |
| e1 | true (check) | S | 2 | 1 | 0.8 | +0.8 | -4.2 |  |
| e1 | true (check) | F1 | 2 | 1 | 1.6 | -0.3 | -3.4 | +0.8 |
| e1 | true (check) | F2 (exploratory) | 2 | 1 | 1.6 | -0.3 | -3.3 | +0.8 |
| e1 | chain | S | 2 | 1 | 1.2 | 0.0 | -3.8 |  |
| e1 | chain | F1 | 2 | 1 | 2.3 | -2.3 | -2.6 | +1.2 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 2.4 | -2.4 | -2.5 | +1.3 |
| e2 | true (check) | S | 2 | 1 | 5.8 | +5.8 | +0.9 |  |
| e2 | true (check) | F1 | 2 | 1 | 4.7 | +4.7 | -0.3 | -1.1 |
| e2 | true (check) | F2 (exploratory) | 2 | 1 | 4.6 | +4.6 | -0.3 | -1.2 |
| e2 | chain | S | 2 | 1 | 4.9 | +4.9 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 2.5 | +2.5 | -2.4 | -2.4 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 2.4 | +2.4 | -2.5 | -2.5 |
| e3 | true (check) | S | 2 | 1 | 2.0 | +2.0 | -2.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 1.7 | +0.9 | -3.3 | -0.3 |
| e3 | true (check) | F2 (exploratory) | 2 | 1 | 1.8 | +0.9 | -3.2 | -0.3 |
| e3 | chain | S | 2 | 1 | 1.2 | +1.2 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 1.2 | -1.2 | -3.8 | 0.0 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 1.2 | -1.2 | -3.7 | 0.0 |
| e4 | true (check) | S | 2 | 1 | 3.3 | +3.3 | -1.7 |  |
| e4 | true (check) | F1 | 2 | 1 | 2.2 | +2.2 | -2.8 | -1.1 |
| e4 | true (check) | F2 (exploratory) | 2 | 1 | 2.1 | +2.1 | -2.8 | -1.2 |
| e4 | chain | S | 2 | 1 | 2.4 | +2.4 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 0.3 | +0.1 | -4.7 | -2.2 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 0.2 | 0.0 | -4.7 | -2.2 |

## K, kcal: guided scans, stage order automatic [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 6.0 | +6.0 |  |  |
| gate | true (check) | S | 2 | 1 | 6.9 | +6.9 | +0.9 |  |
| gate | true (check) | F1 | 2 | 1 | 5.8 | +5.8 | -0.3 | -1.1 |
| gate | true (check) | F2 (exploratory) | 2 | 1 | 5.7 | +5.7 | -0.3 | -1.2 |
| gate | chain | S | 2 | 1 | 6.0 | +6.0 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 3.6 | +3.6 | -2.5 | -2.5 |
| gate | chain | F2 (exploratory) | 2 | 1 | 3.5 | +3.5 | -2.5 | -2.5 |
| e1 | true (check) | S | 2 | 1 | 1.9 | +1.9 | -4.2 |  |
| e1 | true (check) | F1 | 2 | 1 | 1.6 | +0.8 | -4.4 | -0.3 |
| e1 | true (check) | F2 (exploratory) | 2 | 1 | 1.7 | +0.7 | -4.4 | -0.2 |
| e1 | chain | S | 2 | 1 | 1.2 | +1.0 | -4.9 |  |
| e1 | chain | F1 | 2 | 1 | 1.3 | -1.3 | -4.7 | +0.1 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 1.4 | -1.4 | -4.6 | +0.2 |
| e2 | true (check) | S | 2 | 1 | 6.9 | +6.9 | +0.9 |  |
| e2 | true (check) | F1 | 2 | 1 | 5.8 | +5.8 | -0.3 | -1.1 |
| e2 | true (check) | F2 (exploratory) | 2 | 1 | 5.7 | +5.7 | -0.3 | -1.2 |
| e2 | chain | S | 2 | 1 | 6.0 | +6.0 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 3.6 | +3.6 | -2.5 | -2.5 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 3.5 | +3.5 | -2.5 | -2.5 |
| e3 | true (check) | S | 2 | 1 | 3.1 | +3.1 | -2.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 2.0 | +2.0 | -4.0 | -1.1 |
| e3 | true (check) | F2 (exploratory) | 2 | 1 | 1.9 | +1.9 | -4.1 | -1.2 |
| e3 | chain | S | 2 | 1 | 2.3 | +2.3 | -3.8 |  |
| e3 | chain | F1 | 2 | 1 | 0.4 | -0.1 | -5.6 | -1.9 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 0.3 | -0.2 | -5.7 | -1.9 |
| e4 | true (check) | S | 2 | 1 | 4.4 | +4.4 | -1.7 |  |
| e4 | true (check) | F1 | 2 | 1 | 3.2 | +3.2 | -2.8 | -1.1 |
| e4 | true (check) | F2 (exploratory) | 2 | 1 | 3.2 | +3.2 | -2.8 | -1.2 |
| e4 | chain | S | 2 | 1 | 3.5 | +3.5 | -2.5 |  |
| e4 | chain | F1 | 2 | 1 | 1.1 | +1.1 | -4.9 | -2.4 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 1.0 | +1.0 | -5.0 | -2.5 |

## K, kcal: free scans, stage order automatic [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 13.6 | -13.6 |  |  |
| gate | true (check) | S | 2 | 1 | 13.0 | -13.0 | -0.7 |  |
| gate | true (check) | F1 | 2 | 1 | 14.0 | -14.0 | +0.3 | +1.0 |
| gate | true (check) | F2 (exploratory) | 2 | 1 | 14.0 | -14.0 | +0.4 | +1.1 |
| gate | chain | S | 2 | 1 | 13.6 | -13.6 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 15.7 | -15.7 | +2.0 | +2.0 |
| gate | chain | F2 (exploratory) | 2 | 1 | 15.7 | -15.7 | +2.1 | +2.1 |
| e1 | true (check) | S | 2 | 1 | 21.1 | -21.1 | +7.5 |  |
| e1 | true (check) | F1 | 2 | 1 | 22.0 | -22.0 | +8.4 | +0.9 |
| e1 | true (check) | F2 (exploratory) | 2 | 1 | 22.1 | -22.1 | +8.4 | +0.9 |
| e1 | chain | S | 2 | 1 | 21.8 | -21.8 | +8.1 |  |
| e1 | chain | F1 | 2 | 1 | 23.6 | -23.6 | +9.9 | +1.8 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 23.6 | -23.6 | +10.0 | +1.9 |
| e2 | true (check) | S | 2 | 1 | 13.0 | -13.0 | -0.7 |  |
| e2 | true (check) | F1 | 2 | 1 | 14.0 | -14.0 | +0.3 | +1.0 |
| e2 | true (check) | F2 (exploratory) | 2 | 1 | 14.0 | -14.0 | +0.4 | +1.1 |
| e2 | chain | S | 2 | 1 | 13.6 | -13.6 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 15.7 | -15.7 | +2.0 | +2.0 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 15.7 | -15.7 | +2.1 | +2.1 |
| e3 | true (check) | S | 2 | 1 | 19.2 | -19.2 | +5.5 |  |
| e3 | true (check) | F1 | 2 | 1 | 20.1 | -20.1 | +6.4 | +0.9 |
| e3 | true (check) | F2 (exploratory) | 2 | 1 | 20.1 | -20.1 | +6.5 | +1.0 |
| e3 | chain | S | 2 | 1 | 19.8 | -19.8 | +6.2 |  |
| e3 | chain | F1 | 2 | 1 | 21.7 | -21.7 | +8.0 | +1.9 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 21.7 | -21.7 | +8.1 | +1.9 |
| e4 | true (check) | S | 2 | 1 | 17.1 | -17.1 | +3.5 |  |
| e4 | true (check) | F1 | 2 | 1 | 18.1 | -18.1 | +4.5 | +0.9 |
| e4 | true (check) | F2 (exploratory) | 2 | 1 | 18.1 | -18.1 | +4.5 | +1.0 |
| e4 | chain | S | 2 | 1 | 17.8 | -17.8 | +4.2 |  |
| e4 | chain | F1 | 2 | 1 | 19.7 | -19.7 | +6.1 | +1.9 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 19.8 | -19.8 | +6.2 | +2.0 |

## K, kcal: free scans, stage order masks-first [descriptive] (rehearsal, development data, two scans of one meal)

| arm | name | function | n items | n plates | median abs % [95 %] | mean signed % [95 %] | vs chain's own | vs S |
|---|---|---|---|---|---|---|---|---|
| registered arm (the chain's own value) | chain | chain | 2 | 1 | 4.0 | -2.5 |  |  |
| gate | true (check) | S | 2 | 1 | 3.3 | -1.7 | -0.8 |  |
| gate | true (check) | F1 | 2 | 1 | 2.8 | -2.8 | -1.2 | -0.4 |
| gate | true (check) | F2 (exploratory) | 2 | 1 | 2.9 | -2.9 | -1.1 | -0.4 |
| gate | chain | S | 2 | 1 | 4.0 | -2.5 | 0.0 |  |
| gate | chain | F1 | 2 | 1 | 4.8 | -4.8 | +0.8 | +0.8 |
| gate | chain | F2 (exploratory) | 2 | 1 | 4.9 | -4.9 | +0.8 | +0.8 |
| e1 | true (check) | S | 2 | 1 | 12.6 | -12.6 | +8.5 |  |
| e1 | true (check) | F1 | 2 | 1 | 13.5 | -13.5 | +9.5 | +1.0 |
| e1 | true (check) | F2 (exploratory) | 2 | 1 | 13.6 | -13.6 | +9.6 | +1.0 |
| e1 | chain | S | 2 | 1 | 13.2 | -13.2 | +9.2 |  |
| e1 | chain | F1 | 2 | 1 | 15.3 | -15.3 | +11.2 | +2.0 |
| e1 | chain | F2 (exploratory) | 2 | 1 | 15.3 | -15.3 | +11.3 | +2.1 |
| e2 | true (check) | S | 2 | 1 | 3.3 | -1.7 | -0.8 |  |
| e2 | true (check) | F1 | 2 | 1 | 2.8 | -2.8 | -1.2 | -0.4 |
| e2 | true (check) | F2 (exploratory) | 2 | 1 | 2.9 | -2.9 | -1.1 | -0.4 |
| e2 | chain | S | 2 | 1 | 4.0 | -2.5 | 0.0 |  |
| e2 | chain | F1 | 2 | 1 | 4.8 | -4.8 | +0.8 | +0.8 |
| e2 | chain | F2 (exploratory) | 2 | 1 | 4.9 | -4.9 | +0.8 | +0.8 |
| e3 | true (check) | S | 2 | 1 | 10.0 | -10.0 | +5.9 |  |
| e3 | true (check) | F1 | 2 | 1 | 11.0 | -11.0 | +7.0 | +1.0 |
| e3 | true (check) | F2 (exploratory) | 2 | 1 | 11.0 | -11.0 | +7.0 | +1.1 |
| e3 | chain | S | 2 | 1 | 10.7 | -10.7 | +6.6 |  |
| e3 | chain | F1 | 2 | 1 | 12.8 | -12.8 | +8.7 | +2.1 |
| e3 | chain | F2 (exploratory) | 2 | 1 | 12.8 | -12.8 | +8.8 | +2.2 |
| e4 | true (check) | S | 2 | 1 | 7.3 | -7.3 | +3.3 |  |
| e4 | true (check) | F1 | 2 | 1 | 8.3 | -8.3 | +4.3 | +1.0 |
| e4 | true (check) | F2 (exploratory) | 2 | 1 | 8.4 | -8.4 | +4.4 | +1.1 |
| e4 | chain | S | 2 | 1 | 8.0 | -8.0 | +4.0 |  |
| e4 | chain | F1 | 2 | 1 | 10.2 | -10.2 | +6.2 | +2.2 |
| e4 | chain | F2 (exploratory) | 2 | 1 | 10.3 | -10.3 | +6.2 | +2.2 |
| e1s | true (check) | S | 2 | 1 | 1.5 | -0.9 | -2.6 |  |
| e1s | true (check) | F1 | 2 | 1 | 2.0 | -2.0 | -2.0 | +0.5 |
| e1s | true (check) | F2 (exploratory) | 2 | 1 | 2.0 | -2.0 | -2.0 | +0.6 |
| e1s | chain | S | 2 | 1 | 2.3 | -1.7 | -1.8 |  |
| e1s | chain | F1 | 2 | 1 | 4.0 | -4.0 | 0.0 | +1.7 |
| e1s | chain | F2 (exploratory) | 2 | 1 | 4.1 | -4.1 | 0.0 | +1.8 |
| e2s | true (check) | S | 2 | 1 | 13.7 | +13.7 | +9.7 |  |
| e2s | true (check) | F1 | 2 | 1 | 12.5 | +12.5 | +8.5 | -1.2 |
| e2s | true (check) | F2 (exploratory) | 2 | 1 | 12.4 | +12.4 | +8.4 | -1.3 |
| e2s | chain | S | 2 | 1 | 12.8 | +12.8 | +8.8 |  |
| e2s | chain | F1 | 2 | 1 | 10.2 | +10.2 | +6.2 | -2.6 |
| e2s | chain | F2 (exploratory) | 2 | 1 | 10.1 | +10.1 | +6.1 | -2.7 |
| e3s | true (check) | S | 2 | 1 | 2.6 | +2.6 | -1.5 |  |
| e3s | true (check) | F1 | 2 | 1 | 1.5 | +1.5 | -2.6 | -1.1 |
| e3s | true (check) | F2 (exploratory) | 2 | 1 | 1.4 | +1.4 | -2.6 | -1.2 |
| e3s | chain | S | 2 | 1 | 2.3 | +1.7 | -1.7 |  |
| e3s | chain | F1 | 2 | 1 | 1.6 | -0.6 | -2.4 | -0.7 |
| e3s | chain | F2 (exploratory) | 2 | 1 | 1.5 | -0.7 | -2.5 | -0.8 |
| e4s | true (check) | S | 2 | 1 | 6.2 | +6.2 | +2.1 |  |
| e4s | true (check) | F1 | 2 | 1 | 5.0 | +5.0 | +1.0 | -1.2 |
| e4s | true (check) | F2 (exploratory) | 2 | 1 | 5.0 | +5.0 | +0.9 | -1.2 |
| e4s | chain | S | 2 | 1 | 5.3 | +5.3 | +1.3 |  |
| e4s | chain | F1 | 2 | 1 | 2.9 | +2.9 | -1.2 | -2.4 |
| e4s | chain | F2 (exploratory) | 2 | 1 | 2.8 | +2.8 | -1.3 | -2.5 |

## Per scan and item: signed mass error in % of the weighed mass, true name (rehearsal, development data, two scans of one meal)

| stage order | scan mode | scan | item | food | chain's name | chain's own | gate S | gate F1 | gate F2 | e1 S | e1 F1 | e1 F2 | e2 S | e2 F1 | e2 F2 | e3 S | e3 F1 | e3 F2 | e4 S | e4 F1 | e4 F2 | e1s S | e1s F1 | e1s F2 | e2s S | e2s F1 | e2s F2 | e3s S | e3s F1 | e3s F2 | e4s S | e4s F1 | e4s F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| masks-first | guided | 20261017_212836_scan | P01a | kiwi | mango | +5.9 | +5.9 | +6.8 | +6.8 | +0.4 | +1.3 | +1.3 | +5.9 | +6.8 | +6.8 | +1.8 | +2.6 | +2.7 | +3.1 | +4.0 | +4.0 |  |  |  |  |  |  |  |  |  |  |  |  |
| masks-first | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +5.7 | +5.7 | +2.6 | +2.4 | +1.1 | -1.9 | -2.0 | +5.7 | +2.6 | +2.4 | +2.3 | -0.8 | -0.9 | +3.4 | +0.3 | +0.2 |  |  |  |  |  |  |  |  |  |  |  |  |
| automatic | guided | 20261017_212836_scan | P01a | kiwi | mango | +7.0 | +7.0 | +7.9 | +7.9 | +1.5 | +2.4 | +2.4 | +7.0 | +7.9 | +7.9 | +2.9 | +3.7 | +3.7 | +4.2 | +5.1 | +5.1 |  |  |  |  |  |  |  |  |  |  |  |  |
| automatic | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +6.8 | +6.8 | +3.6 | +3.5 | +2.2 | -0.8 | -0.9 | +6.8 | +3.6 | +3.5 | +3.3 | +0.3 | +0.2 | +4.5 | +1.4 | +1.3 |  |  |  |  |  |  |  |  |  |  |  |  |
| automatic | free | 20261017_213105_scan | P02a | kiwi | mango | -17.3 | -17.3 | -16.6 | -16.6 | -23.4 | -22.7 | -22.7 | -17.3 | -16.6 | -16.6 | -21.9 | -21.2 | -21.2 | -20.4 | -19.7 | -19.7 |  |  |  |  |  |  |  |  |  |  |  |  |
| automatic | free | 20261017_213105_scan | P02b | sweet potato | sweet potato | -8.6 | -8.6 | -11.3 | -11.4 | -18.9 | -21.3 | -21.4 | -8.6 | -11.3 | -11.4 | -16.4 | -18.9 | -19.0 | -13.9 | -16.5 | -16.6 |  |  |  |  |  |  |  |  |  |  |  |  |
| masks-first | free | 20261017_213105_scan | P02a | kiwi | mango | -5.0 | -5.0 | -4.2 | -4.2 | -15.4 | -14.7 | -14.7 | -5.0 | -4.2 | -4.2 | -12.9 | -12.2 | -12.2 | -10.4 | -9.6 | -9.6 | -2.4 | -1.5 | -1.5 | +12.2 | +13.1 | +13.2 | +1.1 | +1.9 | +2.0 | +4.7 | +5.5 | +5.6 |
| masks-first | free | 20261017_213105_scan | P02b | sweet potato | sweet potato | +1.5 | +1.5 | -1.5 | -1.6 | -9.7 | -12.4 | -12.5 | +1.5 | -1.5 | -1.6 | -7.0 | -9.8 | -9.9 | -4.2 | -7.1 | -7.2 | +0.6 | -2.4 | -2.5 | +15.3 | +11.9 | +11.7 | +4.1 | +1.0 | +0.8 | +7.7 | +4.5 | +4.4 |

## R, share of weighed masses inside the 80 % range (rehearsal, development data, two scans of one meal)

| range | cell | function | n items | n plates | share inside % [95 %] | half-width |
|---|---|---|---|---|---|---|
| E3 | guided scans, stage order masks-first [primary cell] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | guided scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order masks-first [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | guided scans, stage order masks-first [primary cell] | F2 (exploratory) | 2 | 1 | 100.0 | convolved h = 0.2714 (log; blend C1, sensor ip, masks gt) |
| E3 | guided scans, stage order automatic [descriptive] | F2 (exploratory) | 2 | 1 | 100.0 | convolved h = 0.2714 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order automatic [descriptive] | F2 (exploratory) | 2 | 1 | 100.0 | convolved h = 0.2714 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order masks-first [descriptive] | F2 (exploratory) | 2 | 1 | 100.0 | convolved h = 0.2714 (log; blend C1, sensor ip, masks gt) |

## Checks (rehearsal, development data, two scans of one meal)

- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose the carve: 8 of 8; gate chose plane closing: 0 of 0, a difference is expected there: the chain prices the raw envelope).
- The sheet's displacement volume (this tool) against MAIN's `vol_truth_ml`: 8 rows, largest relative difference 0, valid-volume flag differs on 0 rows.

## Not available (rehearsal, development data, two scans of one meal)

- nothing
