# Session read-out: pricing the volumes of the weighed session (track PAR/kcal, stage K8)

Status, 2026-12-06: the tool, its rehearsal on the two existing weighed scans, and the definitions it implements. It was written before any scan of the weighed session exists.
Section 1 is the planner's text of `coord/kcal_session_spec.md`, copied without change. It is a proposal as far as the session is concerned: the session's pre-registration is MAIN's document.
Nothing in this file carries a claim.

Files: tool `pipeline/eval/par_kcal_session.py`; tests `pipeline/tests/test_par_kcal_session.py`; independent check `results/par_kcal/scripts/k8_indep.py`; rehearsal `results/par_kcal/k8/rehearsal/`.
This file is built by `results/par_kcal/scripts/k8_build_doc.py`: section 1 and the tables of section 3 are copied from files, not typed.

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
| `support_items.csv` (optional, `--arm-file`) | A9's folder (`SESSION_DIR/out/a9/`, `docs/REAL_SESSION_RUN.md` section 11); MAIN's log of 2026-12-06 12:23 CST names its columns e1s_ml to e4s_ml | scan_folder, item_id, order (when the file has it), e1s_ml to e4s_ml; not read in this stage (section 4) |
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
`results/par_kcal/frozen/table.json` (sha256 `c1508b1539ceffc66e1170aeea59d492fbc705e98363862e755022ede61cc8ea`), freeze commit `56eeedee718c75472399f06c924d99bd8ba6fe8d`, FREEZE.json sha256 `0365a074d53866477c0da41a70de0d8fb127a7bb9452fd7040ad9cc91e8afcf4`. F2 = version 2: does not exist yet. It is given by
`--table2`, `--halfwidths2` (and `--resid2` for its range at E3); its freeze commit must be in `COORDINATION.md` before the first scan, otherwise its lines are labelled exploratory (`--f2-status`).
The tool itself ran from commit `aa1dc2fe` in the rehearsal; `run.json` records the commit, the sha256 of the tool file, of FREEZE.json and of every table used.

### 2.3 Commands

From the worktree, through the wrapper `W = /home/nate/data/foodseg_par/kcal/run_py.sh`:

```
$W mod par_kcal_session readout --three-volumes SESSION_DIR/out/results/three_volumes.csv --per-item SESSION_DIR/out/results/per_item_all.csv \
    --items SESSION_DIR/items.csv --out results/par_kcal/session/part1
$W mod par_kcal_session price --arms arms.csv --truth truth.csv --out DIR          # any volume arm, generic tables (input form of section 1)
```

Options: `--table2 P --halfwidths2 P [--resid2 P]`, `--f2-status exploratory|registered`, `--primary-order masks-first`, `--arm LABEL=COLUMN` (repeatable), `--arm-file support_items.csv`, `--item-table`, `--rehearsal`, `--title`, `--boot 10000`, `--seed 20261203`,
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
- Name to row is one function, `resolve_row(name, table, aliases=None)`: version 1's rule (equality of the normalised names, no alias). A later version changes only this function.
- A name without a row is priced by the shipped rule and counted. A row without a positive volume is counted, not priced. A nutrition lookup without a table row gives the shipped generic row, flagged (`nutrition_table` = generic) and counted;
  no kcal at all is counted too. Kcal lines exist only for items with `kcal_per_100g` and a valid weighed mass.
- Piles are listed in read-out D and left out of its summary.
- With fewer than two plates no interval is printed.
- R: the half-width at the displacement volume is the entry of `halfwidths.json` for the item's density source (row or shipped rule). At E3 it is the convolved half-width: the ceil((N + 1) x 0.8)-th smallest of |l + r| over all pairs, l = the blend's (arm C1)
  volume log-errors of the frozen development file `vol_logerr_dev.csv` (sensor ip, masks gt: the freeze's primary masks), r = the function's residuals at true volume (`resid_true_volume.csv`). The unit is the item; its value is the share of its scans inside the range.

## 3. Rehearsal on the two development scans

Inputs: MAIN's `results/realsession/a8_rehearsal/three_volumes.csv`, the SAMPLE sheet `data/real_session/sample2/items.csv`, and the fetched run files of `results/realsession/a3_tv_rehearsal/fetch` (the chain's own name, mass and kcal), exported read-only from branch
`worktree-state-of-work-and-fixes`. Their sha256 are in `results/par_kcal/k8/rehearsal/run.json`: `three_volumes.csv` 5fd24a21bd9a; `items.csv` 8cf670d6df7c; 4 run files (697ff484, bb025e73, 04497691, dd54a394).
Command and outputs: `results/par_kcal/k8/rehearsal/` (commit `aa1dc2fe` ran the tool). Tool tests: 30 passed in 33.70s. Independent check (`results/par_kcal/k8/indep_check.txt`): RESULT: 5412 checks, 0 mismatches.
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

- The tool has never run on a real session output. The columns of `three_volumes.csv` are those of the rehearsal files of A8; the columns of `per_item_all.csv` are read from the code of MAIN's driver, and no such file was available (only the run files it is built from).
  The folder name `SESSION_DIR/out/results/` is read from `docs/REAL_SESSION_RUN.md`.
- A9 arms: the column names e1s_ml to e4s_ml are from MAIN's log entry of 2026-12-06 12:23 CST, which puts them in `support_items.csv` (A9's folder), not in `three_volumes.csv`. This stage did not read `results/realsession/a9_rehearsal/`
  (the brief excluded it while it was changing). `--arm-file` joins on scan_folder, item_id and, when the file has that column, order; the key columns of that file are assumed, tested only on a synthetic file, and a file that does not fit stops the run with a message.
  `--arm LABEL=COLUMN` prices any other name.
- The stage order of the primary cell (masks-first) is the default and follows `docs/REAL_SESSION_DAY.md` (A3: primary pipeline FROZEN1, primary stage order masks first); `--primary-order` changes it.
- The sheet rules are a re-implementation of MAIN's validator at the state exported in this stage. If MAIN changes the validator, the cross-check against `vol_truth_ml` shows a difference; it does not catch a change of the mass rule.
- The ranges at E3 use the development volume errors of the blend at sensor ip with ground-truth masks. The session's masks are the chain's own; the planner's text does not name sensor or masks. Both are options.
- A food name that does not normalise to a key of the F1 table is priced by the shipped rule in every F1 line. `run.json` lists the items concerned (`info`).
- The independent check recomputes every mass, error, median, mean, paired point, range and printed number; it does not recompute the bootstrap interval ends (they need numpy's generator). The tool's bootstrap is tested against a loop that follows the registered one.
- The F2 path (second table, half-widths, residuals, label) is tested with a copy of the version-1 table only.
- The rehearsal is two scans of one meal on one plate: no interval, no between-plate spread, no free-scan contrast.
