# Session read-out: pricing the volumes of the weighed session (track PAR/kcal, stage K8)

Status, 2026-12-06: the tool, its rehearsal on the two existing weighed scans, and the definitions it implements. It was written before any scan of the weighed session exists.
Section 1 is the planner's text of `coord/kcal_session_spec.md`, copied without change. It is a proposal as far as the session is concerned: the session's pre-registration is MAIN's document.
Nothing in this file carries a claim. Sections 1 to 4 describe the tool of amendment A10 (commit `aa1dc2fe`, 30 tests) and its registered rehearsal; section 5 is the material for the dated note A10.1: the tool
commit of A10.1 (`7ecf718a6a2963ec3c8a4d2814bec86fbedfa747`, 37 tests), F2 = version 2 as frozen, the A9 arms on real files, and MAIN's four points.

Files: tool `pipeline/eval/par_kcal_session.py`; tests `pipeline/tests/test_par_kcal_session.py`; independent checks `results/par_kcal/scripts/k8_indep.py` (S, F1, the chain's own value) and `results/par_kcal/scripts/k8_indep_b.py` (F2 and the arm file);
rehearsals `results/par_kcal/k8/rehearsal/` (registered), `rehearsal_v2/`, `rehearsal_a9/`, `rehearsal_a9_v2/` (section 5).
This file is built by `results/par_kcal/scripts/k8_build_doc.py`: section 1 and the tables of sections 3 and 5 are copied from files, not typed.

## 1. Definitions (planner's text, PAR/kcal, 2026-12-06 11:52 CST by the clock read before writing; written before the tool exists and before any scan of the weighed session exists)

**Status of this text.** It defines what the read-out tool of stage K8 computes. It is a PROPOSAL as far as the weighed session is concerned: the session's pre-registration (`docs/REAL_SESSION_PREREG.md`) is MAIN's document, and whether these read-outs are registered there, as a dated addendum before the first scan, is MAIN's and the owner's decision. Nothing here carries a claim; nothing here rescues or vetoes a registered verdict; no registered arm, table, exclusion, matching rule or command changes.

**Why.** (i) The pre-registration scores the mass and kcal of the chain as it runs (S2). Its added volume arms E1 to E4 (A8: plane closing, the forced carve, two blends) are volumes only. In the frozen chain the mass rule is tied to the estimator: the carve path feeds the carved volume x 1.28 to a rule that divides by 1.28 for kind `single`, the plane-closing path reports the corrected volume but prices the raw envelope (`pipeline/foodscan/density_table.py:376`, `pipeline/foodscan/volume.py:914-919`), and a blend has no mass path at all. So the owner's blend has a volume in the session but no mass and no kcal. (ii) The session is the first data with a measured volume AND a weighed mass for every item, that is, the first real density truth. On the simulated objects the density is the sheet weight over the mesh volume. (iii) On simulated single foods (`docs/KCAL_STAGE.md`, sections 1, 2, 5): at true volume the shipped density rule is at about 10 % on new foods (2 to 5.5 % for whole single pieces, a third low on the piece-type foods of the held-out set), and a measured row about halves the error of a food that has one.

**The functions.** F1 = the re-pricing function of `docs/KCAL_STAGE.md` section 4, frozen at commit 56eeedee before any held-out weight was read (36 measured rows; the shipped rule for any other name). F2 = its version 2 (amendment A4 of that document; developed after the look at 59 held-out objects; cross-validated only), once its freeze commit exists. S = the shipped rule fed with a volume through the carve convention (mode `s` of the function). Each of them maps (name, volume in mL) to a mass in g and, with the shipped kcal lookup E0, to kcal. F2 counts as a line stated in advance only if its freeze commit is in `/home/nate/Thesis/COORDINATION.md` before the first scan of the session; otherwise its lines are labelled exploratory.

**Input form.** The tool's own input is generic, so that any volume arm can be priced without a change of code: an arm table with one row per (stage order, scan, item, arm) and the columns `order, scan, item, arm, volume_ml, name_kind, name` (`name_kind` = `true` or `chain`: the name the row is priced with), and a truth table with one row per item (`item, plate, food_name, name_aliases, shape_class, mass_g, volume_ml, kcal_per_100g`, with the validity that MAIN's sheet validator gives). An adapter builds both from MAIN's session outputs (the three-volume read-out with the columns of A8, and the validated sheets). The arms E1s to E4s of MAIN's A9 (the same volumes with the base at the measured plate-floor height) are priced by the same command when their columns exist.

**Unit.** One row = one truth item in one valid scan, in one stage order, as in MAIN's three-volume read-out (`three_volumes.csv`: rows with status ok and a valid truth volume). The item error e_i of a quantity is the mean over the item's valid guided scans of the signed error in percent of the truth; free scans are a separate cell (one scan per item). The cell of the guided scans in the primary stage order (masks first, A3) is the one that is read; the other cells are printed with the same rule and labelled descriptive.

**Read-outs.**
- **D, the density stage alone.** For every item with a valid displacement volume and a valid weighed mass: the mass predicted from the DISPLACEMENT volume and the TRUE name (the sheet's `food_name`) by S, F1 and F2, against the weighed mass. Next to it, per item: the measured density (weighed mass / displacement volume), the density each function used and its source (row with n, or shipped rule with its kind). Items of shape class `pile` are listed but are not part of the summary of D: their displacement volume is the solid volume with the air pressed out, while every density of the functions is defined against the envelope that a scan sees.
- **M, the mass of a volume arm.** For each volume of the three-volume read-out (the shipped gate's volume, the forced carve = E2, plane closing = E1) and for E3 and E4: the mass by S, F1 and F2 with (n1) the true name and (n2) the chain's own name of the matched item where the files give one; error against the weighed mass. Reference line: the chain's own mass of the registered arm (S2 of the pre-registration), unchanged.
- **K, kcal.** As M, with kcal = mass x the E0 value per 100 g of the name used, against weighed mass x the sheet's `kcal_per_100g` / 100; only items that have that value. With the true name both sides read the same table, so K with the true name repeats M and is printed only as a check; with the chain's name it adds the effect of a wrong name.
- **R, the ranges.** The share of items whose weighed mass lies inside the 80 % range of F1 and of F2: at the displacement volume (the range of the density stage alone), and at E3 with the function's convolved half-width for the blend at the standard capture.

**Statistics.** Per cell and line: n items, n plates, the median of |e_i|, the mean of e_i (signed), each with a 95 % percentile interval from a bootstrap that resamples plates (10 000 resamples, seed 20261203); paired lines as the mean over items of |e_i(line)| - |e_i(reference)| with the same interval (negative = closer to the weighed mass than the reference); references: for M and K the chain's own mass (or kcal) of the registered arm, and for F1 / F2 against S on the same volume. No verdict is attached to any line. With fewer than two plates no interval is printed.

**Stated before any session scan exists (the planner's expectation).** D on round whole foods: median absolute error at or below 6 % for F1 and for S (the shipped rule is already at 2 to 5.5 % on simulated whole pieces), larger on thin and undercut items; F2 not separable from F1 on 24 items. M: with the true name on E3, F1 below the chain's own mass error in the median, the interval of the paired difference including 0 with 12 plates. R: between 65 and 90 % of the items inside the 80 % range.

**Limits.** The kcal reference is the pipeline's own table applied to the weighed mass (pre-registration A1 point 3): no line of K says anything about calories in the world. The rows of F1 and F2 were measured on simulated objects of one dataset. Piles have no density truth here. On the two existing weighed scans (the rehearsal) the reference volume is a weighed mass divided by a handbook density, so read-out D is circular there and is not printed as a result; the M lines of the rehearsal use real weighed masses but come from two scans of one meal.


## 2. The tool

### 2.1 What it reads from MAIN's session outputs

MAIN's score step (`python -m eval.realsession_driver score`, called by `scripts/real_session/run_session.sh SESSION_DIR`) writes its files to `SESSION_DIR/out/results/` (`docs/REAL_SESSION_RUN.md`, outputs).
The tool reads three files. It never reads `scans.csv` or `plates.csv`: scan validity and scan mode are columns of `three_volumes.csv`.

| file | where | columns read |
|---|---|---|
| `three_volumes.csv` | `SESSION_DIR/out/results/` (written by `eval.realsession_threevol`, amendments A3 point 6, A7 and A8) | order, scan_folder, plate_id, mode, scan_valid, item_id, food_name, shape_class, vol_truth_ml, valid_volume, pred_name, pred_item_id, status, identity_ok, gate_estimator, stock_ml, carve_ml, plane_ml, e3_ml, e4_ml; any other volume column through `--arm LABEL=COLUMN` |
| `support_items.csv` (optional, `--arm-file`) | A9's folder (`SESSION_DIR/out/a9/`, `docs/REAL_SESSION_RUN.md` section 11); MAIN's log of 2026-12-06 12:23 CST names its columns e1s_ml to e4s_ml | scan_folder, item_id, order (when the file has it), e1s_ml to e4s_ml (checked on A9's rehearsal files in section 5.3; a file that joins on no row says so, section 5.4) |
| `per_item_all.csv` | `SESSION_DIR/out/results/` (written by the same score step, one row per scan, pipeline, stage order and chain item) | scan_folder, order, pipeline (only the rows with `frozen`), arm, item_id, name, mass_g, kcal |
| `items.csv` | `SESSION_DIR/` (the filled sheet; the copy as submitted is in `out/chain/submitted_sheets/`) | plate_id, item_id, kind, food_name, name_aliases, shape_class, mass_before_g, mass_after_g, disp_1_g, disp_2_g, disp_3_g, holder_blank_g, water_temp_c, kcal_per_100g |

Rows used: the rows of `three_volumes.csv` with scan_valid True, status ok, identity_ok True and valid_volume True whose item is a food item of the sheet (`kind` = food). Every other row is counted by its reason in `run.json`.

The chain's own NAME of the matched item is `pred_name` of `three_volumes.csv`. The chain's own MASS and KCAL are not in `three_volumes.csv`: they are in `per_item_all.csv` of the same folder.
The tool joins a row of `three_volumes.csv` to it by stage order, scan folder, arm of the scan mode (guided: FROZEN1, free: SEG, as `ARM_OF_MODE` of MAIN's `realsession_threevol.py`) and `pred_item_id` = `item_id`.
Without that file, every line that needs the chain's own mass or kcal says "not available". For a folder that has the fetched run files but no `per_item_all.csv` (the rehearsal), `--fetch DIR` reads the same fields
from `root/runs/<arm>/<set>/<scan>.json` (automatic order) and `root_m/runs/...` (masks-first order): items[].id, name, mass_g, kcal.

The truth comes from the sheet with the rules of MAIN's sheet validator (`realsession_sheet.py`, re-implemented in the tool; MAIN's module is not imported). Weighed mass = mean of mass before and after, valid when both exist and differ by at most 3 %.
Displacement volume = mean over the three readings of (reading - holder blank) / density of water at the sheet's temperature; valid when the three readings and the temperature exist, every reading is above the blank,
the readings agree within max(1 mL, 2 % of the mean) and the mean is at least 20 mL. Weighed kcal = weighed mass x `kcal_per_100g` / 100. The tool compares its displacement volume with `vol_truth_ml` of `three_volumes.csv` row by row and warns when they differ.
Items of kind calibration (and anything that is not food) are left out and counted.

### 2.2 The arms

| arm | volume column of `three_volumes.csv` | density path | name used | function version by commit |
|---|---|---|---|---|
| gate | stock_ml (the shipped gate's volume) | S, F1, F2 | true (sheet `food_name`); chain (`pred_name`) | see below |
| e1 | plane_ml (plane closing, E1 of A8) | S, F1, F2 | true; chain | see below |
| e2 | carve_ml (forced carve, E2 of A8) | S, F1, F2 | true; chain | see below |
| e3 | e3_ml (blend w = 0.75, E3 of A8) | S, F1, F2 | true; chain | see below |
| e4 | e4_ml (blend w = 0.5, E4 of A8) | S, F1, F2 | true; chain | see below |
| e1s to e4s | e1s_ml to e4s_ml of A9's `support_items.csv`, joined with `--arm-file` | S, F1, F2 | true; chain | see below |
| D | the sheet's displacement volume | S, F1, F2 | true | see below |

Function versions: S = the shipped rule through the frozen pipeline (fingerprint `ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb`, checked against FREEZE.json at every run). F1 = the frozen function of `docs/KCAL_STAGE.md` section 4:
`results/par_kcal/frozen/table.json` (sha256 `c1508b1539ceffc66e1170aeea59d492fbc705e98363862e755022ede61cc8ea`), freeze commit `56eeedee718c75472399f06c924d99bd8ba6fe8d`, FREEZE.json sha256 `0365a074d53866477c0da41a70de0d8fb127a7bb9452fd7040ad9cc91e8afcf4`. F2 = version 2: at the tool of A10 it did not exist yet and was given by
`--table2`, `--halfwidths2` (and `--resid2` for its range at E3). Since the tool commit of A10.1 (section 5) `--version2` reads version 2 as frozen (`docs/KCAL_STAGE.md` section 8, freeze commit `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12`);
`--table2` still works for any other table of the same schema, the two ways exclude each other. F2 lines are labelled exploratory unless its freeze commit and the commit of the tool that reads it are logged and added to A10 by a dated note before the first scan (`--f2-status registered`).
The registered rehearsal of section 3 ran from commit `aa1dc2fe` (A10); `run.json` records the commit, the sha256 of the tool file, of FREEZE.json and of every table used.

### 2.3 Commands

From the worktree, through the wrapper `W = /home/nate/data/foodseg_par/kcal/run_py.sh`:

```
$W mod par_kcal_session readout --three-volumes SESSION_DIR/out/results/three_volumes.csv --per-item SESSION_DIR/out/results/per_item_all.csv \
    --items SESSION_DIR/items.csv --out results/par_kcal/session/part1
$W mod par_kcal_session price --arms arms.csv --truth truth.csv --out DIR          # any volume arm, generic tables (input form of section 1)
```

Options: `--version2` (from the tool commit of A10.1), `--table2 P --halfwidths2 P [--resid2 P]`, `--f2-status exploratory|registered`, `--primary-order masks-first`, `--arm LABEL=COLUMN` (repeatable), `--arm-file support_items.csv`, `--item-table`, `--rehearsal`, `--title`, `--boot 10000`, `--seed 20261203`,
`--range-sensor ip`, `--range-masks gt`, `--no-pipeline-check`. The rehearsal command, as recorded in `run.json`:

```
python -m eval.par_kcal_session readout --three-volumes /home/nate/data/foodseg_par/kcal/k8/main/results/realsession/a8_rehearsal/three_volumes.csv --items /home/nate/data/foodseg_par/kcal/k8/main/data/real_session/sample2/items.csv --fetch /home/nate/data/foodseg_par/kcal/k8/main/results/realsession/a3_tv_rehearsal/fetch --rehearsal --out results/par_kcal/k8/rehearsal
```

### 2.4 Outputs

In `--out`: `arm_items.csv` (one row per priced row, every field: volume, name, density source and row, mass, kcal and signed errors of S, F1, F2 and of the chain's own value), `item_errors.csv` (the item error e_i of every line),
`cells.csv` (n items, n plates, median of |e_i| and mean of e_i with 95 % intervals), `paired.csv` (paired lines against the chain's own value and against S), `density_items.csv` (read-out D per item),
`ranges.csv` and `range_items.csv` (read-out R), `tables.md`, `run.json`; `readout` also writes the two generic tables `arms_generic.csv` and `truth_generic.csv`, and the core reads these files back,
so `price` on them gives the same files. Everything but `run.json` is deterministic: sorted rows, 12 significant digits, the bootstrap draws are those of `numpy.random.default_rng(20261203)`
(the registered bootstrap of `realsession_score.cluster_bootstrap`: the draws depend on the number of plates only, so each cell gets the same draws as a fresh generator would give).

### 2.5 Rules of the code

- F1 is read from `results/par_kcal/frozen/` after `par_kcal_heldout.validate_freeze` has compared every file of FREEZE.json with the disk and `verify_pipeline` the frozen pipeline's fingerprint and data files. A difference stops the run.
- Names of TEST categories are priced: the one guard that refuses them (`par_kcal_e100._GUARD`) is lifted with `par_kcal_heldout.heldout_guards_lifted`, as the held-out scorer lifts it, and restored on exit, also after an exception. No existing module is edited.
- Name to row: version 1's rule is the function `resolve_row(name, table, aliases=None)` (equality of the normalised names, no alias; registered, unchanged). Version 2's rule is `par_kcal_v2.resolve_row` (steps (a) and (b)),
  reached through `Fn.resolve` and `par_kcal_v2.price_v2` for the function that `--version2` loads; nothing else prices a name.
- A name without a row is priced by the shipped rule and counted. A row without a positive volume is counted, not priced. A nutrition lookup without a table row gives the shipped generic row, flagged (`nutrition_table` = generic) and counted;
  no kcal at all is counted too. Kcal lines exist only for items with `kcal_per_100g` and a valid weighed mass.
- Piles are listed in read-out D and left out of its summary.
- With fewer than two plates no interval is printed.
- R: the half-width at the displacement volume is the entry of `halfwidths.json` for the item's density source (row or shipped rule). At E3 it is the convolved half-width: the ceil((N + 1) x 0.8)-th smallest of |l + r| over all pairs, l = the blend's (arm C1)
  volume log-errors of the frozen development file `vol_logerr_dev.csv` (sensor ip, masks gt: the freeze's primary masks), r = the function's residuals at true volume (`resid_true_volume.csv`). The unit is the item; its value is the share of its scans inside the range.

## 3. Rehearsal on the two development scans

Inputs: MAIN's `results/realsession/a8_rehearsal/three_volumes.csv`, the SAMPLE sheet `data/real_session/sample2/items.csv`, and the fetched run files of `results/realsession/a3_tv_rehearsal/fetch` (the chain's own name, mass and kcal), exported read-only from branch
`worktree-state-of-work-and-fixes`. Their sha256 are in `results/par_kcal/k8/rehearsal/run.json`: `three_volumes.csv` 5fd24a21bd9a; `items.csv` 8cf670d6df7c; 4 run files (697ff484, bb025e73, 04497691, dd54a394).
Command and outputs: `results/par_kcal/k8/rehearsal/` (commit `aa1dc2fe` ran the tool of A10; the registered output is not touched by A10.1, gate G1 of section 5.1). Tool tests at that commit: 30 passed in 33.70s. Independent check (`results/par_kcal/k8/indep_check.txt`): RESULT: 5412 checks, 0 mismatches.
Two runs are byte-identical except `run.json`. Every table below is copied from `results/par_kcal/k8/rehearsal/tables.md`.

#### Counts (rehearsal, development data, two scans of one meal)

| count | value |
|---|---|
| items_in_truth_table | 2 |
| items_true_name_has_row_F1 | 2 |
| items_valid_mass | 2 |
| items_valid_volume | 2 |
| items_with_kcal_per_100g | 2 |
| plates_in_truth_table | 1 |
| rows_kcal_lines_possible | 80 |
| rows_no_kcal_from_the_lookup | 0 |
| rows_nutrition_fndds | 20 |
| rows_nutrition_local | 60 |
| rows_priced | 80 |
| rows_truth_mass_not_valid | 0 |
| sheet_issues | 0 |
| sheet_items_not_food | 0 |
| tv_rows_read | 8 |
| tv_rows_used | 8 |
| tv_rows_with_chain_mass | 8 |

Items whose true name has a row of F1: 2 of 2; every other item is priced by the shipped rule in each F1 line (so that line equals S there).

#### D, the density stage alone (rehearsal, development data, two scans of one meal)

**not a result: circular** (the reference volume of these items is a weighed mass divided by a handbook density, so the density stage would be scored against itself). The items are listed in `density_items.csv` without predictions.

M = mass of each volume arm priced by S, F1 (and F2) against the weighed mass; reference line = the chain's own mass of the registered arm.

#### M, mass: guided scans, stage order masks-first [primary cell] (rehearsal, development data, two scans of one meal)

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

K = kcal of the same lines (mass x the E0 value per 100 g of the name used) against weighed mass x the sheet's kcal per 100 g; only items that have that value. With the true name both sides read the same table when the sheet holds the E0 value of that name, so K then repeats M (a check); with the chain's name K adds the effect of a wrong name.

#### K, kcal: guided scans, stage order masks-first [primary cell] (rehearsal, development data, two scans of one meal)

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

#### Per scan and item: signed mass error in % of the weighed mass, true name (rehearsal, development data, two scans of one meal)

| stage order | scan mode | scan | item | food | chain's name | chain's own | gate S | gate F1 | e1 S | e1 F1 | e2 S | e2 F1 | e3 S | e3 F1 | e4 S | e4 F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| masks-first | guided | 20261017_212836_scan | P01a | kiwi | mango | +5.9 | +5.9 | +6.8 | +0.4 | +1.3 | +5.9 | +6.8 | +1.8 | +2.6 | +3.1 | +4.0 |
| masks-first | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +5.7 | +5.7 | +2.6 | +1.1 | -1.9 | +5.7 | +2.6 | +2.3 | -0.8 | +3.4 | +0.3 |
| automatic | guided | 20261017_212836_scan | P01a | kiwi | mango | +7.0 | +7.0 | +7.9 | +1.5 | +2.4 | +7.0 | +7.9 | +2.9 | +3.7 | +4.2 | +5.1 |
| automatic | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +6.8 | +6.8 | +3.6 | +2.2 | -0.8 | +6.8 | +3.6 | +3.3 | +0.3 | +4.5 | +1.4 |
| automatic | free | 20261017_213105_scan | P01a | kiwi | mango | -17.3 | -17.3 | -16.6 | -23.4 | -22.7 | -17.3 | -16.6 | -21.9 | -21.2 | -20.4 | -19.7 |
| automatic | free | 20261017_213105_scan | P01b | sweet potato | sweet potato | -8.6 | -8.6 | -11.3 | -18.9 | -21.3 | -8.6 | -11.3 | -16.4 | -18.9 | -13.9 | -16.5 |
| masks-first | free | 20261017_213105_scan | P01a | kiwi | mango | -5.0 | -5.0 | -4.2 | -15.4 | -14.7 | -5.0 | -4.2 | -12.9 | -12.2 | -10.4 | -9.6 |
| masks-first | free | 20261017_213105_scan | P01b | sweet potato | sweet potato | +1.5 | +1.5 | -1.5 | -9.7 | -12.4 | +1.5 | -1.5 | -7.0 | -9.8 | -4.2 | -7.1 |

#### R, share of weighed masses inside the 80 % range (rehearsal, development data, two scans of one meal)

| range | cell | function | n items | n plates | share inside % [95 %] | half-width |
|---|---|---|---|---|---|---|
| E3 | guided scans, stage order masks-first [primary cell] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | guided scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order automatic [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |
| E3 | free scans, stage order masks-first [descriptive] | F1 | 2 | 1 | 100.0 | convolved h = 0.2722 (log; blend C1, sensor ip, masks gt) |

#### Checks (rehearsal, development data, two scans of one meal)

- S on the gate volume with the chain's own name equals the chain's own mass: 8 of 8 rows (gate chose the carve: 8 of 8; gate chose plane closing: 0 of 0, a difference is expected there: the chain prices the raw envelope).
- The sheet's displacement volume (this tool) against MAIN's `vol_truth_ml`: 8 rows, largest relative difference 0, valid-volume flag differs on 0 rows.

### 3.1 Reading

What the numbers are. The weighed masses are the SAMPLE sheet's: kiwi 95 g and sweet potato 270 g (`truth_generic.csv`). The volumes are the chain's own volumes of two real scans, the plate scan read as the guided scan and a scan on a paper towel read as the free scan.
The chain's own mass is the one the frozen chain wrote for each matched item. Each cell holds two items on one plate, so no interval exists and every paired value is one difference of two items.
The M and K lines against the weighed masses are real numbers of these two scans.

What they are not. They are not a result of the session. With two items and one plate no line separates one function from another. Read-out D carries no numbers: the reference volume of these two items is a weighed mass divided by a handbook density,
so the density stage would be scored against itself. The S and F1 rows of D, if printed, would measure the handbook density table, not the functions.

What the rehearsal shows about the tool. The join to the chain's own values works: S fed with the gate's volume and the chain's own name gives the chain's own mass on every row where the gate chose the carve (the check above).
The sheet's displacement volume agrees with MAIN's own volume column. The chain names the kiwi "mango" in every cell, so the lines with the chain's name price the kiwi as a mango and K changes with the name. The convolved half-width exists for F1 and both items lie inside the E3 range in every cell (R table).
The check "true (check)" in K repeats M, as the definition says it does when the sheet holds the E0 value of the name.

## 4. What is not verified

- The tool has never run on a real session output. The columns of `three_volumes.csv` are those of the rehearsal files of A8. `per_item_all.csv` has been read in the form MAIN's driver wrote it (the A3 rehearsal's file: gate G2 of section 5.1; the A9 rehearsal's sheets: gate G3),
  not from a session. The folder name `SESSION_DIR/out/results/` is read from `docs/REAL_SESSION_RUN.md`.
- A9 arms: `--arm-file` joins on (order when the file has that column, scan_folder, item_id). Section 5.3 joined MAIN's committed `support_items.csv` of the A9 rehearsal to the files that the driver wrote on that rehearsal's sheets: the key columns exist and the e1s to e4s lines appear
  for the towel scan only (the only scan with a measured plate floor). A real session's `support_items.csv` has not been seen. A file that joins on no row now says so (stderr, `run.json`, the Not available part of `tables.md`); a file with no new volume column says so too.
  `--arm LABEL=COLUMN` prices any other name.
- The stage order of the primary cell (masks-first) is the default and follows `docs/REAL_SESSION_DAY.md` (A3: primary pipeline FROZEN1, primary stage order masks first); `--primary-order` changes it.
- The sheet rules are a re-implementation of MAIN's validator at the state exported in this stage. If MAIN changes the validator, the cross-check against `vol_truth_ml` shows a difference; it does not catch a change of the mass rule.
- The ranges at E3 use the development volume errors of the blend at sensor ip with ground-truth masks. The session's masks are the chain's own; the planner's text does not name sensor or masks. Both are options.
- A food name that does not normalise to a key of the F1 table is priced by the shipped rule in every F1 line. `run.json` lists the items concerned (`info`).
- The independent check recomputes every mass, error, median, mean, paired point, range and printed number; it does not recompute the bootstrap interval ends (they need numpy's generator). The tool's bootstrap is tested against a loop that follows the registered one.
- The F2 path: `--version2` is tested on the real frozen files of `results/par_kcal/v2/` (every F2 line equals `par_kcal_v2.price_v2`, the ranges equal the version-2 half-widths and convolution, the refusal on a differing hash is shown on a scratch copy). `--table2` (any other table) is tested with a copy of the
  version-1 table only.
- Step (b) (the aliases of the sheet) is exercised on a synthetic sheet in the tests (an alias of the sheet reaches the row of its food name only when that name has a row; the guard of A4 item 6 can still block it). The two development scans have no alias, so in all three rehearsals of section 5 every F2 name resolved by step (a).
- The guard of step (b) compares the kind that the frozen pipeline gives a name with the kind of the row's own name. The independent check recomputes steps (a) and (b) and the alias map, and checks the guard's decision where the file holds both kinds; it does not recompute the kinds (they are the frozen pipeline's).
- The 12-plate size of the session is not rehearsed: every M and K cell of every rehearsal has one plate and two items, so no interval exists and no gate chose plane closing in these files.
- The rehearsal is two scans of one meal on one plate: no interval, no between-plate spread, no free-scan contrast.


## 5. Version 2 and the A9 arms (material for the dated note A10.1)

Status, 2026-12-06. Nothing registered moves: A10 names the tool commit `aa1dc2fe` and the lines S and F1, and the tool commit of A10.1 changes neither (gates G1 to G3 and G6, section 5.1). Every F2 line stays "exploratory" until a dated note names the freeze commit
of version 2 and the tool commit of A10.1 before the first scan (`--f2-status registered`). No number in this section is a result: the data are the two development scans (the reference volume is a weighed mass over a handbook density), read-out D stays "not a result: circular",
and every table below carries the title "rehearsal, development data".

### 5.1 The tool commit of A10.1 and the gates

- **Tool commit of A10.1: `7ecf718a6a2963ec3c8a4d2814bec86fbedfa747`**, the commit that last changed `pipeline/eval/par_kcal_session.py` (sha256 of the file `f4fa4c5a5eceb12174e911254694adc4efcb4a6a027563c6193b4eaa1270b794`). The same commit holds the tests (`pipeline/tests/test_par_kcal_session.py`: 37 passed in 2727.94s (0:45:27), `results/par_kcal/k8/pytest_k8b.txt`; the 30 tests of A10 unchanged and 7 added)
  and the independent check `results/par_kcal/scripts/k8_indep_b.py`. After this commit the tool file does not change again. Two earlier commits of this work changed the file first (`82f2db88`, `6cc97555`: the arm-file message was first written for a file that finds no key, then extended to MAIN's run A2 where keys are found and every volume is empty,
  then restricted to the priced columns); the tests, the gates, the rehearsals and the checks of this section were all re-run on the final commit. `run.json` of every run records the sha256 of the tool file and `git.tool_commit`, the commit that last changed it.
- What changed in the tool: (i) `--version2` (5.2); (ii) an `--arm-file` that joins on no row prints a message, and the fact goes to `run.json` and to the Not available part of `tables.md` (5.4, point 2); (iii) nothing in the computation of S, F1 or the chain's own lines.
  The version string that `tables.md` prints is unchanged on purpose (it is part of the registered output files).
- Gates (`results/par_kcal/k8/gates_b.json`, written by `results/par_kcal/scripts/k8b_gates.py`; every comparison is a sha256 of two files):

| gate | what is compared | files | result |
|---|---|---|---|
| G1 | the registered rehearsal command (2.3), new tool, no F2 option, scratch folder, against `results/par_kcal/k8/rehearsal/` (last commit `31ca4046`); every file but `run.json` | 10 files | PASS |
| G2 | the same command with MAIN's driver-written `per_item_all.csv` (sha256 `8e2c91dba3b09ea5`) in place of `--fetch`, against the same files | 10 files | PASS |
| G3 | the A9 join: MAIN's step-B3 command on the A9 rehearsal files (inputs equal to the sha256 of MAIN's `run.json`, 5.3), new tool, no F2 option, against MAIN's committed `step4_B3/cells.csv` and `tables.md`, byte for byte | 2 files, 4 inputs | PASS |
| G4 | clean `git archive` of the tool commit with the two data files linked in (5.4 point 1): the registered rehearsal command against `rehearsal/`, and the same with `--version2` against `rehearsal_v2/`; every file but `run.json` | 20 files | PASS |
| G5 | MAIN's run A2 (the A8 files with A9's committed `support_items.csv`: keys found, every volume empty, no e1s to e4s line): the message on stderr, in `run.json` and in the Not available part of `tables.md` (5.4 point 2) | 3 places | PASS |
| G6 | the lines of S, F1 and the chain's own value of `rehearsal_v2/` and `rehearsal_a9_v2/` (F2 added) against `rehearsal/` and `rehearsal_a9/` (no F2): cells, item errors, paired lines, `arm_items.csv` without the F2 columns, F1 ranges | 2 x 6 comparisons | PASS |

- Independent check of the new lines (`results/par_kcal/scripts/k8_indep_b.py`, standard library only, output `results/par_kcal/k8/indep_check_b.txt`): `rehearsal/`: 5412 checks, 0 mismatches; `rehearsal_v2/`: 8893 checks, 0 mismatches; `rehearsal_a9/`: 6530 checks, 0 mismatches; `rehearsal_a9_v2/`: 10715 checks, 0 mismatches.
  It reloads the check of A10 (`k8_indep.py`) for S, F1, the chain's own value, the cells, the paired lines, D, the ranges and the printed tables, and adds the F2 lines (the 13 hashes of FREEZE_V2.json, the resolution of every line by steps (a) and (b) with the normaliser and the alias map written again, the version-2 half-widths and the convolution at E3)
  and the arm-file join done again from `three_volumes.csv`, the sheet and the arm file. The unit tests change one value in a copy of each kind of output and show that the check finds it.

### 5.2 How F2 is read

```
python -m eval.par_kcal_session readout --three-volumes /home/nate/data/foodseg_par/kcal/k8/main/results/realsession/a8_rehearsal/three_volumes.csv --items /home/nate/data/foodseg_par/kcal/k8/main/data/real_session/sample2/items.csv --fetch /home/nate/data/foodseg_par/kcal/k8/main/results/realsession/a3_tv_rehearsal/fetch --rehearsal --version2 --out results/par_kcal/k8/rehearsal_v2
```

- `--version2` is F2 = version 2 as frozen: freeze commit `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12` (the commit that last touched `results/par_kcal/v2/FREEZE_V2.json`; `docs/KCAL_STAGE.md` section 8), FREEZE_V2.json sha256 `5693d4272dee67fa3f21128173d27bb1091d20822b3ae42a3139388cfdc590df`, 13 files hashed in it.
- Order of the run: (1) FREEZE.json of version 1 is validated and the pipeline fingerprint checked, as before; (2) `par_kcal_v2.verify_v2` compares every file listed in FREEZE_V2.json with the disk (the module, the six version-1 modules it calls, FREEZE.json, `vol_logerr_dev.csv`, the table, the half-widths, the residuals) and the steps in force with the module's:
  if one differs the run stops with exit status 2 and `results/par_kcal/v2/` is not read (tested on a scratch copy with one byte added to `table.json`); (3) only then `table.json` (also against `table.sha256.txt`), `halfwidths.json` and `resid_true_volume.csv` are read.
- Pricing: `par_kcal_v2.price_v2(name, volume, table, aliases=alias_map, mode="dsh")` under the steps in force, (a) equality of the normalised names and (b) the alias map. Step (c) was removed by the rule of 8.4 item 2 (`steps_in_force` of FREEZE_V2.json is a, b). Mass = the volume x the shrunk density of the row, otherwise S;
  kcal = mass x the E0 value per 100 g of the name as it was given. `arm_items.csv` has two more columns for F2: `resolve_step_F2` (a, b or empty) and `row_name_F2`; `density_items.csv` the same.
- The alias map of step (b) is built from the sheet: every alias in `name_aliases` of a food item maps to that item's `food_name`, and step (b) uses it only when that food name itself resolves to a row by step (a). Left out: an alias that two foods claim differently, an alias that normalises to its own food's name, an empty alias
  (`run.json`, `info.alias_map_notes`; the map itself is `info.alias_map_from_sheet`). So an alias reaches a row only for a name that is not already a table key, in practice the chain's own name; the sheet's own `food_name` (the true name) is resolved by step (a) alone.
  Tested on a synthetic sheet with the real frozen files: the chain calls the apple "green apple", an alias of the sheet's "apple" (a row): F2 prices it with the apple row (step b), F1 with S; an alias of a food that has no row ("yellow fruit" of "unknownfood") reaches no row;
  the guard of A4 item 6 still applies to step (b) (an alias whose kind differs from the kind of the row's own name is blocked: "granny smith", kind pile against single). The two development scans have no alias.
- Ranges: the half-widths of `results/par_kcal/v2/halfwidths.json` at the displacement volume (by the item's density source); at E3 the convolved half-width of the version-2 residuals (`resid_true_volume.csv`, the mass-ok objects) with the development volume errors of the blend (arm C1, sensor ip, ground-truth masks) of
  `results/par_kcal/frozen/vol_logerr_dev.csv`, the same file as version 1 (`docs/KCAL_STAGE.md` 8.4 item 1). On the rehearsal inputs the convolved half-widths are F2|row 0.2714 and F2|shipped rule 0.3344 (F1: 0.2722 and 0.3098), `run.json` of `rehearsal_v2/`.
- Label: every F2 line is printed "F2 (exploratory)" unless `--f2-status registered`; `run.json` has the `version2` record (freeze file, hashes, steps in force, the last commit of the freeze file by git). `--table2`, `--halfwidths2`, `--resid2` work as before and exclude `--version2`.

### 5.3 The two new rehearsals

**`rehearsal_v2/`**: the registered rehearsal inputs (section 3) with `--version2`; the S, F1 and chain's-own lines are those of `rehearsal/` (gate G6, and the unit test that these lines do not move when F2 is added).
F2 rows: 80 rows priced; with the true name 40 by step (a), 0 by step (b), 0 by S; with the chain's name 40 by step (a), 0 by step (b), 0 by S (`run.json` counts). Tables copied from `results/par_kcal/k8/rehearsal_v2/tables.md`; the D table carries no numbers ("not a result: circular").

#### M, mass: guided scans, stage order masks-first [primary cell] (rehearsal, development data, two scans of one meal)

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

#### Per scan and item: signed mass error in % of the weighed mass, true name (rehearsal, development data, two scans of one meal)

| stage order | scan mode | scan | item | food | chain's name | chain's own | gate S | gate F1 | gate F2 | e1 S | e1 F1 | e1 F2 | e2 S | e2 F1 | e2 F2 | e3 S | e3 F1 | e3 F2 | e4 S | e4 F1 | e4 F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| masks-first | guided | 20261017_212836_scan | P01a | kiwi | mango | +5.9 | +5.9 | +6.8 | +6.8 | +0.4 | +1.3 | +1.3 | +5.9 | +6.8 | +6.8 | +1.8 | +2.6 | +2.7 | +3.1 | +4.0 | +4.0 |
| masks-first | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +5.7 | +5.7 | +2.6 | +2.4 | +1.1 | -1.9 | -2.0 | +5.7 | +2.6 | +2.4 | +2.3 | -0.8 | -0.9 | +3.4 | +0.3 | +0.2 |
| automatic | guided | 20261017_212836_scan | P01a | kiwi | mango | +7.0 | +7.0 | +7.9 | +7.9 | +1.5 | +2.4 | +2.4 | +7.0 | +7.9 | +7.9 | +2.9 | +3.7 | +3.7 | +4.2 | +5.1 | +5.1 |
| automatic | guided | 20261017_212836_scan | P01b | sweet potato | sweet potato | +6.8 | +6.8 | +3.6 | +3.5 | +2.2 | -0.8 | -0.9 | +6.8 | +3.6 | +3.5 | +3.3 | +0.3 | +0.2 | +4.5 | +1.4 | +1.3 |
| automatic | free | 20261017_213105_scan | P01a | kiwi | mango | -17.3 | -17.3 | -16.6 | -16.6 | -23.4 | -22.7 | -22.7 | -17.3 | -16.6 | -16.6 | -21.9 | -21.2 | -21.2 | -20.4 | -19.7 | -19.7 |
| automatic | free | 20261017_213105_scan | P01b | sweet potato | sweet potato | -8.6 | -8.6 | -11.3 | -11.4 | -18.9 | -21.3 | -21.4 | -8.6 | -11.3 | -11.4 | -16.4 | -18.9 | -19.0 | -13.9 | -16.5 | -16.6 |
| masks-first | free | 20261017_213105_scan | P01a | kiwi | mango | -5.0 | -5.0 | -4.2 | -4.2 | -15.4 | -14.7 | -14.7 | -5.0 | -4.2 | -4.2 | -12.9 | -12.2 | -12.2 | -10.4 | -9.6 | -9.6 |
| masks-first | free | 20261017_213105_scan | P01b | sweet potato | sweet potato | +1.5 | +1.5 | -1.5 | -1.6 | -9.7 | -12.4 | -12.5 | +1.5 | -1.5 | -1.6 | -7.0 | -9.8 | -9.9 | -4.2 | -7.1 | -7.2 |

#### R, share of weighed masses inside the 80 % range (rehearsal, development data, two scans of one meal)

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

**`rehearsal_a9/` and `rehearsal_a9_v2/`**: the join of A9's `support_items.csv` (e1s_ml to e4s_ml) on real files. MAIN's step B3 (`results/realsession/a10_check/commands.txt`) ran this tool on a `three_volumes.csv` and a `per_item_all.csv` that its score step wrote for the A9 rehearsal's own sheets
(`results/realsession/a9_rehearsal/session/items.csv`: the paper-towel scan is its own plate P02, items P02a and P02b; the plate scan is P01). Those two files are in MAIN's scratch and were not read here. `results/par_kcal/scripts/k8b_make_a9_inputs.py` makes them from files this track may read:
the A8 rehearsal's `three_volumes.csv` with the plate and item ids of the towel scan changed to those of the sheet's plate P02, and the driver-written `per_item_all.csv` of the A3 rehearsal with the plate id of the towel scan changed to P02 (the two edits that MAIN's own check lists). Their sha256 equal the ones that MAIN's committed `run.json` of step B3 records for its
inputs (three_volumes.csv `765ea3e9a6bc07bf`, per_item_all.csv `795f1a55c5e166d9`, items sheet `8530d943db6ae366`, support_items.csv `f0c64953819e1f69`), so the two runs read the same bytes. Command (`rehearsal_a9_v2/` adds `--version2`; `rehearsal_a9/` has S and F1 only):

```
python -m eval.par_kcal_session readout --three-volumes /home/nate/data/foodseg_par/kcal/k8b/a9inputs/three_volumes.csv --per-item /home/nate/data/foodseg_par/kcal/k8b/a9inputs/per_item_all.csv --items /home/nate/data/foodseg_par/kcal/k8b/a9inputs/items.csv --arm-file /home/nate/data/foodseg_par/kcal/k8b/main/a9/support_items.csv --rehearsal --version2 --out results/par_kcal/k8/rehearsal_a9_v2
```

Join keys: (order, scan_folder, item_id); the file has an `order` column (masks-first only). Counts (`run.json`, `arm_file`): the file has 4 rows; 8 rows of `three_volumes.csv` are used and 4 of them find their key (the masks-first rows of the two scans);
16 arm rows come out (e1s to e4s, two items of the towel scan, true and chain name): the plate scan (P01) has no measured plate floor, its columns in the file are empty and give no line (`arm_volume_missing_e1s` etc. = 6 of 8 rows). The e1s to e4s lines appear for the towel scan only,
free scan, stage order masks first (a descriptive cell). The pair of A8 files used as such (sample2 sheet: the towel scan on plate P01, so its keys P01a and P01b do not exist in the file, which has them only for the plate scan with empty volumes) gives no e1s to e4s line, which is what the message of 5.4 point 2 now reports ("joins on 0 rows with a volume").
Gate G3: the S and F1 tables of this join equal MAIN's committed step-B3 tables byte for byte. Tables copied from `results/par_kcal/k8/rehearsal_a9_v2/tables.md`:

#### M, mass: free scans, stage order masks-first [descriptive] (rehearsal, development data, two scans of one meal)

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

#### Per scan and item: signed mass error in % of the weighed mass, true name (rehearsal, development data, two scans of one meal)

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

### 5.4 MAIN's four points (entry "MAIN/realsession A10 - REGISTERED", 13:03 CST) and what was done

1. **A bare `git archive` of the tool commit cannot run.** Confirmed (gate G4): the freeze check stops with exit status 2 ("the frozen pipeline differs from the one recorded in FREEZE.json"). `FREEZE.json` hashes four data files (`pipeline.data_sha256`); on branch par-tracks two of them are tracked and are in the archive
   (`data/density/bulk_density.csv`, `data/density/bulk_density_fao.csv`: the archive's `data/density/` holds the tracked files, six csv files and `sources.md`) and two are not: **`data/nutrition_local.csv`** (sha256 `5172b615f8b43eceffa94abd96c684d5d9ee84348ce2f8710d847ac43d0fe1d0`) and **`data/fndds/fndds_2019_2020_per100g.csv`** (sha256 `e3678051abcf02ae856ef2dd17b5581dc0ecf3b51e2ded6a97a719ad08c1fe93`).
   The tool has no option for the data location: the files must be at those relative paths in the extracted archive (a missing or different file stops the run, exit status 2). `scripts/par_kcal_heldout.sh` shows the way for the held-out scorer: it links `data/density`, `data/fndds` and `data/nutrition_local.csv` from
   `${PAR_KCAL_DATA:-/home/nate/Thesis/data}` when they are missing; for the session tool the same two links (or two copies) by hand. Done in gate G4: `ln -s /home/nate/Thesis/data/fndds data/fndds` and `ln -s /home/nate/Thesis/data/nutrition_local.csv data/nutrition_local.csv`
   in the extracted archive, then the registered rehearsal command and the same command with `--version2`: every file but `run.json` equals the committed output. MAIN's log says its branch tracks the two files since 43d19897; they are not tracked here and are not committed by this stage.
2. **An `--arm-file` that joins on no row printed nothing.** Now it does, when no used row of `three_volumes.csv` gets a volume from the file. Two cases, one message each, to stderr, to `run.json` and to the Not available part of `tables.md`. (a) No used row finds its key: "arm file support_items.csv: it joins on 0 of the N used rows of three_volumes.csv
   (key: order when the file has that column, scan_folder, item_id; the file has M rows, first key ...): the columns e1s_ml, ... give no line. The usual cause is that the scan folder or the item id differs between the two files (the item id carries the plate id, P01a against P02a)". (b) Keys are found but every volume is empty (MAIN's run A2: the A8 files with A9's committed
   `support_items.csv`; gate G5): "arm file support_items.csv: it joins on 0 rows with a volume: K of the N used rows of three_volumes.csv find their key in the file (M rows), but their columns e1s_ml, ... hold no positive volume, so no line is printed (for example a scan whose plate has no measured plate floor)". Only the columns that are priced (e1s_ml to e4s_ml, and any `--arm LABEL=COLUMN`)
   are named. A file with no volume column to price says so the same way. `run.json` (`arm_file`) records for every `--arm-file` run: the file's rows and columns, the priced columns, the used rows, the used rows that found their key, the used rows with a volume, the file rows matched and `joins_on_zero_rows`. For a file that gives lines nothing is printed and nothing is added to `tables.md`
   (so MAIN's step-B3 tables stay byte-identical, gate G3). Tests: `test_an_arm_file_that_joins_on_no_row_says_so` (cases a and b and the file without a volume column), `test_an_arm_file_that_joins_records_the_join_and_prints_nothing`.
3. **The document's test count and commit.** This document is built from the files of the new tool commit: 37 tests (`pytest_k8b.txt`), tool commit `7ecf718a6a2963ec3c8a4d2814bec86fbedfa747`. Section 3 keeps the registered rehearsal as it is and says that its 30 tests are those of the tool of A10 (`aa1dc2fe`).
4. **A row with an invalid displacement volume and a valid weighed mass is dropped from M and K.** Intended, by the registered rows-used rule (a row of `three_volumes.csv` needs `valid_volume`; M and K stand next to the volume errors of the same rows, as MAIN's own tables do). Such rows are counted in `run.json` (`counts.tv_rows_dropped_truth_volume_not_valid`),
   the item is listed in `density_items.csv` with the status "displacement volume not valid", and a weighed mass without a valid displacement volume is not part of read-out D either.

### 5.5 What stays untested

See section 4: no real session output, no real alias in a sheet (the two development scans have none), no cell with two or more plates, no case where a gate chose plane closing, no `support_items.csv` of a real session.
