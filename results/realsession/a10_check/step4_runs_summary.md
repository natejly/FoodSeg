# Step 4: PAR's session command on files written by MAIN's driver (development scans: two items per scan, nothing to conclude from the numbers)

## A1_no_armfile

the one command of point 7; a8 three_volumes.csv + the driver's per_item_all.csv of 2026-12-04 + sample2 sheet; no --arm-file.

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 2 items on 1 plate(s), valid mass 2, valid volume 2, with kcal_per_100g 2; sheet issues 0; rows priced 80
- arms with no volume for a used row (counts): (none)
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e2', 'e3', 'e4', 'gate']
- e1s to e4s lines: none (no arm row of e1s to e4s)

## A2_armfile_a9_as_committed

A1 + --arm-file results/realsession/a9_rehearsal/support_items.csv exactly as committed (its sheet puts the towel scan on plate P02, the a8 file on P01).

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 2 items on 1 plate(s), valid mass 2, valid volume 2, with kcal_per_100g 2; sheet issues 0; rows priced 80
- arms with no volume for a used row (counts): {'arm_volume_missing_e1s': 8, 'arm_volume_missing_e2s': 8, 'arm_volume_missing_e3s': 8, 'arm_volume_missing_e4s': 8}
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e2', 'e3', 'e4', 'gate']
- e1s to e4s lines: none (no arm row of e1s to e4s)

## A3_rehearsal_flag_per_item

PAR's rehearsal command with --per-item (driver file) instead of --fetch, and --rehearsal.

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 2 items on 1 plate(s), valid mass 2, valid volume 2, with kcal_per_100g 2; sheet issues 0; rows priced 80
- arms with no volume for a used row (counts): (none)
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e2', 'e3', 'e4', 'gate']
- e1s to e4s lines: none (no arm row of e1s to e4s)

## B1_session_sample2

SESSION_DIR layout: sample2 sheets, per_item_all.csv and three_volumes.csv written together by the current driver score step; no --arm-file.

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 2 items on 1 plate(s), valid mass 2, valid volume 2, with kcal_per_100g 2; sheet issues 0; rows priced 80
- arms with no volume for a used row (counts): (none)
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e2', 'e3', 'e4', 'gate']
- e1s to e4s lines: none (no arm row of e1s to e4s)

## B2_session_a9sheets_noarm

SESSION_DIR layout: A9-rehearsal sheets (towel scan = plate P02), files written together by the current driver score step; no --arm-file.

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 4 items on 2 plate(s), valid mass 4, valid volume 4, with kcal_per_100g 4; sheet issues 0; rows priced 80
- arms with no volume for a used row (counts): (none)
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e2', 'e3', 'e4', 'gate']
- e1s to e4s lines: none (no arm row of e1s to e4s)

## B3_session_a9sheets_armfile

B2 + --arm-file results/realsession/a9_rehearsal/support_items.csv.

- exit status 0; outputs: arm_items.csv, cells.csv, density_items.csv, item_errors.csv, paired.csv, range_items.csv, ranges.csv, run.json, tables.md
- rows of three_volumes.csv read 8, used 8, dropped 0 by reason (none)
- reference line (the chain's own mass and kcal of the registered arm): found for 8 of 8 used rows; rows without the chain item in the per-item file 0; rows where the name differs between the two files 0
- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose carve 8 of 8; gate chose plane closing 0 of 0)
- sheet's displacement volume against MAIN's vol_truth_ml: 8 rows, largest relative difference 0.0, valid-volume flag differs on 0 rows, agree True
- truth table: 4 items on 2 plate(s), valid mass 4, valid volume 4, with kcal_per_100g 4; sheet issues 0; rows priced 96
- arms with no volume for a used row (counts): {'arm_volume_missing_e1s': 6, 'arm_volume_missing_e2s': 6, 'arm_volume_missing_e3s': 6, 'arm_volume_missing_e4s': 6}
- messages in run.json not_available: ['F2: not given (--table2 / --halfwidths2); no F2 line is printed']
- arms priced: ['e1', 'e1s', 'e2', 'e2s', 'e3', 'e3s', 'e4', 'e4s', 'gate']
- e1s to e4s lines: arm rows exist for 1 (scan, mode, order) cell(s): 20261017_213105_scan (free, masks-first): items ['P02a', 'P02b']
    cell 'free scans, stage order masks-first [descriptive]': arm e1s, function S: n items 2, n plates 1, median |e| 1.5 %, mean signed -0.9 %
    cell 'free scans, stage order masks-first [descriptive]': arm e1s, function F1: n items 2, n plates 1, median |e| 2.0 %, mean signed -2.0 %
    cell 'free scans, stage order masks-first [descriptive]': arm e2s, function S: n items 2, n plates 1, median |e| 13.7 %, mean signed +13.7 %
    cell 'free scans, stage order masks-first [descriptive]': arm e2s, function F1: n items 2, n plates 1, median |e| 12.5 %, mean signed +12.5 %
    cell 'free scans, stage order masks-first [descriptive]': arm e3s, function S: n items 2, n plates 1, median |e| 2.6 %, mean signed +2.6 %
    cell 'free scans, stage order masks-first [descriptive]': arm e3s, function F1: n items 2, n plates 1, median |e| 1.5 %, mean signed +1.5 %
    cell 'free scans, stage order masks-first [descriptive]': arm e4s, function S: n items 2, n plates 1, median |e| 6.2 %, mean signed +6.2 %
    cell 'free scans, stage order masks-first [descriptive]': arm e4s, function F1: n items 2, n plates 1, median |e| 5.0 %, mean signed +5.0 %

