"""PAR/kcal stage K8: builds docs/KCAL_SESSION.md (standard library only; run with `run_py.sh scripti results/par_kcal/scripts/k8_build_doc.py`).

Section 1 is the planner's text of /home/nate/data/foodseg_par/coord/kcal_session_spec.md copied byte for byte.  Every table of section 3 is copied from
results/par_kcal/k8/rehearsal/tables.md; the counts, hashes and commits quoted in the prose are read from run.json, indep_check.txt and pytest_k8.txt of that folder.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = Path("/home/nate/data/foodseg_par/coord/kcal_session_spec.md")
K8 = ROOT / "results" / "par_kcal" / "k8"
OUT = ROOT / "docs" / "KCAL_SESSION.md"

HEAD = """# Session read-out: pricing the volumes of the weighed session (track PAR/kcal, stage K8)

Status, 2026-12-06: the tool, its rehearsal on the two existing weighed scans, and the definitions it implements. It was written before any scan of the weighed session exists.
Section 1 is the planner's text of `coord/kcal_session_spec.md`, copied without change. It is a proposal as far as the session is concerned: the session's pre-registration is MAIN's document.
Nothing in this file carries a claim. Sections 1 to 4 describe the tool of amendment A10 (commit `aa1dc2fe`, 30 tests) and its registered rehearsal; section 5 is the material for the dated note A10.1: the tool
commit of A10.1 (`@@TOOLCOMMIT@@`, @@NTESTS@@ tests), F2 = version 2 as frozen, the A9 arms on real files, and MAIN's four points.

Files: tool `pipeline/eval/par_kcal_session.py`; tests `pipeline/tests/test_par_kcal_session.py`; independent checks `results/par_kcal/scripts/k8_indep.py` (S, F1, the chain's own value) and `results/par_kcal/scripts/k8_indep_b.py` (F2 and the arm file);
rehearsals `results/par_kcal/k8/rehearsal/` (registered), `rehearsal_v2/`, `rehearsal_a9/`, `rehearsal_a9_v2/` (section 5).
This file is built by `results/par_kcal/scripts/k8_build_doc.py`: section 1 and the tables of sections 3 and 5 are copied from files, not typed.

"""

BODY = """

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

Function versions: S = the shipped rule through the frozen pipeline (fingerprint `@@FP@@`, checked against FREEZE.json at every run). F1 = the frozen function of `docs/KCAL_STAGE.md` section 4:
`results/par_kcal/frozen/table.json` (sha256 `@@TABLE@@`), freeze commit `@@FREEZECOMMIT@@`, FREEZE.json sha256 `@@FREEZE@@`. F2 = version 2: at the tool of A10 it did not exist yet and was given by
`--table2`, `--halfwidths2` (and `--resid2` for its range at E3). Since the tool commit of A10.1 (section 5) `--version2` reads version 2 as frozen (`docs/KCAL_STAGE.md` section 8, freeze commit `@@V2COMMIT@@`);
`--table2` still works for any other table of the same schema, the two ways exclude each other. F2 lines are labelled exploratory unless its freeze commit and the commit of the tool that reads it are logged and added to A10 by a dated note before the first scan (`--f2-status registered`).
The registered rehearsal of section 3 ran from commit `@@COMMIT@@` (A10); `run.json` records the commit, the sha256 of the tool file, of FREEZE.json and of every table used.

### 2.3 Commands

From the worktree, through the wrapper `W = /home/nate/data/foodseg_par/kcal/run_py.sh`:

```
$W mod par_kcal_session readout --three-volumes SESSION_DIR/out/results/three_volumes.csv --per-item SESSION_DIR/out/results/per_item_all.csv \\
    --items SESSION_DIR/items.csv --out results/par_kcal/session/part1
$W mod par_kcal_session price --arms arms.csv --truth truth.csv --out DIR          # any volume arm, generic tables (input form of section 1)
```

Options: `--version2` (from the tool commit of A10.1), `--table2 P --halfwidths2 P [--resid2 P]`, `--f2-status exploratory|registered`, `--primary-order masks-first`, `--arm LABEL=COLUMN` (repeatable), `--arm-file support_items.csv`, `--item-table`, `--rehearsal`, `--title`, `--boot 10000`, `--seed 20261203`,
`--range-sensor ip`, `--range-masks gt`, `--no-pipeline-check`. The rehearsal command, as recorded in `run.json`:

```
@@RUNCMD@@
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
`worktree-state-of-work-and-fixes`. Their sha256 are in `results/par_kcal/k8/rehearsal/run.json`: @@INPUTS@@.
Command and outputs: `results/par_kcal/k8/rehearsal/` (commit `@@COMMIT@@` ran the tool of A10; the registered output is not touched by A10.1, gate G1 of section 5.1). Tool tests at that commit: @@PYTEST@@. Independent check (`results/par_kcal/k8/indep_check.txt`): @@INDEP@@.
Two runs are byte-identical except `run.json`. Every table below is copied from `results/par_kcal/k8/rehearsal/tables.md`.

@@T_COUNTS@@

@@T_D@@

@@NOTE_M@@

@@T_M@@

@@NOTE_K@@

@@T_K@@

@@T_ITEMS@@

@@T_R@@

@@T_CHECKS@@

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
"""


BODY5 = """

## 5. Version 2 and the A9 arms (material for the dated note A10.1)

Status, 2026-12-06. Nothing registered moves: A10 names the tool commit `aa1dc2fe` and the lines S and F1, and the tool commit of A10.1 changes neither (gates G1 to G3 and G6, section 5.1). Every F2 line stays "exploratory" until a dated note names the freeze commit
of version 2 and the tool commit of A10.1 before the first scan (`--f2-status registered`). No number in this section is a result: the data are the two development scans (the reference volume is a weighed mass over a handbook density), read-out D stays "not a result: circular",
and every table below carries the title "rehearsal, development data".

### 5.1 The tool commit of A10.1 and the gates

- **Tool commit of A10.1: `@@TOOLCOMMIT@@`**, the commit that last changed `pipeline/eval/par_kcal_session.py` (sha256 of the file `@@TOOLSHA@@`). The same commit holds the tests (`pipeline/tests/test_par_kcal_session.py`: @@PYTEST_B@@, `results/par_kcal/k8/pytest_k8b.txt`; the 30 tests of A10 unchanged and 7 added)
  and the independent check `results/par_kcal/scripts/k8_indep_b.py`. After this commit the tool file does not change again. Two earlier commits of this work changed the file first (`82f2db88`, `6cc97555`: the arm-file message was first written for a file that finds no key, then extended to MAIN's run A2 where keys are found and every volume is empty,
  then restricted to the priced columns); the tests, the gates, the rehearsals and the checks of this section were all re-run on the final commit. `run.json` of every run records the sha256 of the tool file and `git.tool_commit`, the commit that last changed it.
- What changed in the tool: (i) `--version2` (5.2); (ii) an `--arm-file` that joins on no row prints a message, and the fact goes to `run.json` and to the Not available part of `tables.md` (5.4, point 2); (iii) nothing in the computation of S, F1 or the chain's own lines.
  The version string that `tables.md` prints is unchanged on purpose (it is part of the registered output files).
- Gates (`results/par_kcal/k8/gates_b.json`, written by `results/par_kcal/scripts/k8b_gates.py`; every comparison is a sha256 of two files):

@@T_GATES@@

- Independent check of the new lines (`results/par_kcal/scripts/k8_indep_b.py`, standard library only, output `results/par_kcal/k8/indep_check_b.txt`): @@INDEP_B@@.
  It reloads the check of A10 (`k8_indep.py`) for S, F1, the chain's own value, the cells, the paired lines, D, the ranges and the printed tables, and adds the F2 lines (the 13 hashes of FREEZE_V2.json, the resolution of every line by steps (a) and (b) with the normaliser and the alias map written again, the version-2 half-widths and the convolution at E3)
  and the arm-file join done again from `three_volumes.csv`, the sheet and the arm file. The unit tests change one value in a copy of each kind of output and show that the check finds it.

### 5.2 How F2 is read

```
@@CMD_V2@@
```

- `--version2` is F2 = version 2 as frozen: freeze commit `@@V2COMMIT@@` (the commit that last touched `results/par_kcal/v2/FREEZE_V2.json`; `docs/KCAL_STAGE.md` section 8), FREEZE_V2.json sha256 `@@V2FREEZESHA@@`, @@V2FILES@@ files hashed in it.
- Order of the run: (1) FREEZE.json of version 1 is validated and the pipeline fingerprint checked, as before; (2) `par_kcal_v2.verify_v2` compares every file listed in FREEZE_V2.json with the disk (the module, the six version-1 modules it calls, FREEZE.json, `vol_logerr_dev.csv`, the table, the half-widths, the residuals) and the steps in force with the module's:
  if one differs the run stops with exit status 2 and `results/par_kcal/v2/` is not read (tested on a scratch copy with one byte added to `table.json`); (3) only then `table.json` (also against `table.sha256.txt`), `halfwidths.json` and `resid_true_volume.csv` are read.
- Pricing: `par_kcal_v2.price_v2(name, volume, table, aliases=alias_map, mode="dsh")` under the steps in force, (a) equality of the normalised names and (b) the alias map. Step (c) was removed by the rule of 8.4 item 2 (`steps_in_force` of FREEZE_V2.json is a, b). Mass = the volume x the shrunk density of the row, otherwise S;
  kcal = mass x the E0 value per 100 g of the name as it was given. `arm_items.csv` has two more columns for F2: `resolve_step_F2` (a, b or empty) and `row_name_F2`; `density_items.csv` the same.
- The alias map of step (b) is built from the sheet: every alias in `name_aliases` of a food item maps to that item's `food_name`, and step (b) uses it only when that food name itself resolves to a row by step (a). Left out: an alias that two foods claim differently, an alias that normalises to its own food's name, an empty alias
  (`run.json`, `info.alias_map_notes`; the map itself is `info.alias_map_from_sheet`). So an alias reaches a row only for a name that is not already a table key, in practice the chain's own name; the sheet's own `food_name` (the true name) is resolved by step (a) alone.
  Tested on a synthetic sheet with the real frozen files: the chain calls the apple "green apple", an alias of the sheet's "apple" (a row): F2 prices it with the apple row (step b), F1 with S; an alias of a food that has no row ("yellow fruit" of "unknownfood") reaches no row;
  the guard of A4 item 6 still applies to step (b) (an alias whose kind differs from the kind of the row's own name is blocked: "granny smith", kind pile against single). The two development scans have no alias.
- Ranges: the half-widths of `results/par_kcal/v2/halfwidths.json` at the displacement volume (by the item's density source); at E3 the convolved half-width of the version-2 residuals (`resid_true_volume.csv`, the mass-ok objects) with the development volume errors of the blend (arm C1, sensor ip, ground-truth masks) of
  `results/par_kcal/frozen/vol_logerr_dev.csv`, the same file as version 1 (`docs/KCAL_STAGE.md` 8.4 item 1). On the rehearsal inputs the convolved half-widths are F2|row @@H2ROW@@ and F2|shipped rule @@H2SHIP@@ (F1: @@H1ROW@@ and @@H1SHIP@@), `run.json` of `rehearsal_v2/`.
- Label: every F2 line is printed "F2 (exploratory)" unless `--f2-status registered`; `run.json` has the `version2` record (freeze file, hashes, steps in force, the last commit of the freeze file by git). `--table2`, `--halfwidths2`, `--resid2` work as before and exclude `--version2`.

### 5.3 The two new rehearsals

**`rehearsal_v2/`**: the registered rehearsal inputs (section 3) with `--version2`; the S, F1 and chain's-own lines are those of `rehearsal/` (gate G6, and the unit test that these lines do not move when F2 is added).
F2 rows: @@V2ROWS@@ (`run.json` counts). Tables copied from `results/par_kcal/k8/rehearsal_v2/tables.md`; the D table carries no numbers ("not a result: circular").

@@V2_M@@

@@V2_ITEMS@@

@@V2_R@@

**`rehearsal_a9/` and `rehearsal_a9_v2/`**: the join of A9's `support_items.csv` (e1s_ml to e4s_ml) on real files. MAIN's step B3 (`results/realsession/a10_check/commands.txt`) ran this tool on a `three_volumes.csv` and a `per_item_all.csv` that its score step wrote for the A9 rehearsal's own sheets
(`results/realsession/a9_rehearsal/session/items.csv`: the paper-towel scan is its own plate P02, items P02a and P02b; the plate scan is P01). Those two files are in MAIN's scratch and were not read here. `results/par_kcal/scripts/k8b_make_a9_inputs.py` makes them from files this track may read:
the A8 rehearsal's `three_volumes.csv` with the plate and item ids of the towel scan changed to those of the sheet's plate P02, and the driver-written `per_item_all.csv` of the A3 rehearsal with the plate id of the towel scan changed to P02 (the two edits that MAIN's own check lists). Their sha256 equal the ones that MAIN's committed `run.json` of step B3 records for its
inputs (three_volumes.csv `@@SHA_TV@@`, per_item_all.csv `@@SHA_PI@@`, items sheet `@@SHA_IT@@`, support_items.csv `@@SHA_AF@@`), so the two runs read the same bytes. Command (`rehearsal_a9_v2/` adds `--version2`; `rehearsal_a9/` has S and F1 only):

```
@@CMD_A9V2@@
```

Join keys: (order, scan_folder, item_id); the file has an `order` column (masks-first only). Counts (`run.json`, `arm_file`): the file has @@A9_FILE_ROWS@@ rows; @@A9_USED@@ rows of `three_volumes.csv` are used and @@A9_JOINED@@ of them find their key (the masks-first rows of the two scans);
@@A9_ARMROWS@@ arm rows come out (e1s to e4s, two items of the towel scan, true and chain name): the plate scan (P01) has no measured plate floor, its columns in the file are empty and give no line (`arm_volume_missing_e1s` etc. = @@A9_MISS@@ of @@A9_USED@@ rows). The e1s to e4s lines appear for the towel scan only,
free scan, stage order masks first (a descriptive cell). The pair of A8 files used as such (sample2 sheet: the towel scan on plate P01, so its keys P01a and P01b do not exist in the file, which has them only for the plate scan with empty volumes) gives no e1s to e4s line, which is what the message of 5.4 point 2 now reports ("joins on 0 rows with a volume").
Gate G3: the S and F1 tables of this join equal MAIN's committed step-B3 tables byte for byte. Tables copied from `results/par_kcal/k8/rehearsal_a9_v2/tables.md`:

@@A9_M@@

@@A9_ITEMS@@

### 5.4 MAIN's four points (entry "MAIN/realsession A10 - REGISTERED", 13:03 CST) and what was done

1. **A bare `git archive` of the tool commit cannot run.** Confirmed (gate G4): the freeze check stops with exit status 2 ("the frozen pipeline differs from the one recorded in FREEZE.json"). `FREEZE.json` hashes four data files (`pipeline.data_sha256`); on branch par-tracks two of them are tracked and are in the archive
   (`data/density/bulk_density.csv`, `data/density/bulk_density_fao.csv`: the archive's `data/density/` holds the tracked files, six csv files and `sources.md`) and two are not: **`data/nutrition_local.csv`** (sha256 `@@SHA_NUTR@@`) and **`data/fndds/fndds_2019_2020_per100g.csv`** (sha256 `@@SHA_FNDDS@@`).
   The tool has no option for the data location: the files must be at those relative paths in the extracted archive (a missing or different file stops the run, exit status 2). `scripts/par_kcal_heldout.sh` shows the way for the held-out scorer: it links `data/density`, `data/fndds` and `data/nutrition_local.csv` from
   `${PAR_KCAL_DATA:-/home/nate/Thesis/data}` when they are missing; for the session tool the same two links (or two copies) by hand. Done in gate G4: `ln -s /home/nate/Thesis/data/fndds data/fndds` and `ln -s /home/nate/Thesis/data/nutrition_local.csv data/nutrition_local.csv`
   in the extracted archive, then the registered rehearsal command and the same command with `--version2`: every file but `run.json` equals the committed output. MAIN's log says its branch tracks the two files since 43d19897; they are not tracked here and are not committed by this stage.
2. **An `--arm-file` that joins on no row printed nothing.** Now it does, when no used row of `three_volumes.csv` gets a volume from the file. Two cases, one message each, to stderr, to `run.json` and to the Not available part of `tables.md`. (a) No used row finds its key: "arm file support_items.csv: it joins on 0 of the N used rows of three_volumes.csv
   (key: order when the file has that column, scan_folder, item_id; the file has M rows, first key ...): the columns e1s_ml, ... give no line. The usual cause is that the scan folder or the item id differs between the two files (the item id carries the plate id, P01a against P02a)". (b) Keys are found but every volume is empty (MAIN's run A2: the A8 files with A9's committed
   `support_items.csv`; gate G5): "arm file support_items.csv: it joins on 0 rows with a volume: K of the N used rows of three_volumes.csv find their key in the file (M rows), but their columns e1s_ml, ... hold no positive volume, so no line is printed (for example a scan whose plate has no measured plate floor)". Only the columns that are priced (e1s_ml to e4s_ml, and any `--arm LABEL=COLUMN`)
   are named. A file with no volume column to price says so the same way. `run.json` (`arm_file`) records for every `--arm-file` run: the file's rows and columns, the priced columns, the used rows, the used rows that found their key, the used rows with a volume, the file rows matched and `joins_on_zero_rows`. For a file that gives lines nothing is printed and nothing is added to `tables.md`
   (so MAIN's step-B3 tables stay byte-identical, gate G3). Tests: `test_an_arm_file_that_joins_on_no_row_says_so` (cases a and b and the file without a volume column), `test_an_arm_file_that_joins_records_the_join_and_prints_nothing`.
3. **The document's test count and commit.** This document is built from the files of the new tool commit: @@NTESTS@@ tests (`pytest_k8b.txt`), tool commit `@@TOOLCOMMIT@@`. Section 3 keeps the registered rehearsal as it is and says that its 30 tests are those of the tool of A10 (`aa1dc2fe`).
4. **A row with an invalid displacement volume and a valid weighed mass is dropped from M and K.** Intended, by the registered rows-used rule (a row of `three_volumes.csv` needs `valid_volume`; M and K stand next to the volume errors of the same rows, as MAIN's own tables do). Such rows are counted in `run.json` (`counts.tv_rows_dropped_truth_volume_not_valid`),
   the item is listed in `density_items.csv` with the status "displacement volume not valid", and a weighed mass without a valid displacement volume is not part of read-out D either.

### 5.5 What stays untested

See section 4: no real session output, no real alias in a sheet (the two development scans have none), no cell with two or more plates, no case where a gate chose plane closing, no `support_items.csv` of a real session.
"""


def block(lines, prefix, up="##"):
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                j += 1
            blk = [ln for ln in lines[i:j] if not ln.startswith(("M = ", "K = "))]          # the one-line notes of M and K are copied separately
            while blk and not blk[-1].strip():
                blk.pop()
            blk[0] = up + blk[0]
            return "\n".join(blk)
    raise SystemExit(f"no block starting with {prefix!r} in tables.md")


def note(lines, prefix):
    for ln in lines:
        if ln.startswith(prefix):
            return ln
    raise SystemExit(f"no line starting with {prefix!r} in tables.md")


def last(path, key):
    for ln in reversed(Path(path).read_text().splitlines()):
        if key in ln:
            return ln.strip()
    raise SystemExit(f"{key!r} not found in {path}")


def main():
    spec = SPEC.read_text()
    md = (K8 / "rehearsal" / "tables.md").read_text().splitlines()
    run = json.loads((K8 / "rehearsal" / "run.json").read_text())
    freeze_commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", "results/par_kcal/frozen/FREEZE.json"], cwd=str(ROOT), capture_output=True, text=True).stdout.strip()
    inputs = "; ".join(f"`{Path(v['path']).name}` {v['sha256'][:12]}" for k, v in run["inputs"].items() if not k.startswith("run file") and not k.startswith("F1"))
    runs = [v for k, v in run["inputs"].items() if k.startswith("run file")]
    inputs += f"; {len(runs)} run files (" + ", ".join(v["sha256"][:8] for v in runs) + ")"
    cmd = "python -m eval.par_kcal_session " + " ".join(run["command"])
    rep = {"@@FP@@": run["pipeline_check"]["fingerprint"], "@@TABLE@@": run["functions"][0]["table_sha256"], "@@FREEZE@@": run["freeze_json_sha256"], "@@FREEZECOMMIT@@": freeze_commit,
           "@@COMMIT@@": run["git"]["commit"][:8], "@@RUNCMD@@": cmd, "@@INPUTS@@": inputs,
           "@@PYTEST@@": last(K8 / "pytest_k8.txt", " passed"), "@@INDEP@@": last(K8 / "indep_check.txt", "RESULT:"),
           "@@T_COUNTS@@": block(md, "## Counts"), "@@T_D@@": block(md, "## D, "), "@@NOTE_M@@": note(md, "M = "), "@@NOTE_K@@": note(md, "K = "),
           "@@T_M@@": block(md, "## M, mass: guided scans, stage order masks-first [primary cell]"), "@@T_K@@": block(md, "## K, kcal: guided scans, stage order masks-first [primary cell]"),
           "@@T_ITEMS@@": block(md, "## Per scan and item"), "@@T_R@@": block(md, "## R, "), "@@T_CHECKS@@": block(md, "## Checks")}
    # ---- section 5 and the placeholders of the head and of section 2: read from the gates, the checks and the rehearsals of the tool commit of A10.1
    gates = json.loads((K8 / "gates_b.json").read_text())
    tool_commit = gates["meta"]["tool_commit"]
    ntests = last(K8 / "pytest_k8b.txt", " passed").split(" passed")[0].split()[-1]
    indep_b = {}
    cur = None
    for ln in (K8 / "indep_check_b.txt").read_text().splitlines():
        if ln.startswith("independent check B of "):
            cur = Path(ln.split(" of ", 1)[1].split(":")[0]).name
        elif ln.startswith("RESULT:") and cur:
            indep_b[cur] = ln[len("RESULT: "):].strip()
    run2 = json.loads((K8 / "rehearsal_v2" / "run.json").read_text())
    run9 = json.loads((K8 / "rehearsal_a9_v2" / "run.json").read_text())
    md2 = (K8 / "rehearsal_v2" / "tables.md").read_text().splitlines()
    md9 = (K8 / "rehearsal_a9_v2" / "tables.md").read_text().splitlines()
    fz = json.loads((ROOT / "results" / "par_kcal" / "frozen" / "FREEZE.json").read_text())["pipeline"]["data_sha256"]
    c2, af, h2 = run2["counts"], run9["arm_file"], run2["range_convolution"]["half_widths"]
    a9_arm_rows = sum(1 for ln in (K8 / "rehearsal_a9_v2" / "arm_items.csv").read_text().splitlines()[1:] if ln.split(",")[6] in ("e1s", "e2s", "e3s", "e4s"))
    g3in = gates["G3"]["inputs_equal_to_MAINs_run_json"]
    gr = lambda g: gates[g]                                                                           # noqa: E731

    def nfiles(x):
        return f"{len(x['files'])} files" if 'files' in x else f"{len(x['clean_archive_registered_rehearsal']['files']) + len(x['clean_archive_version2']['files'])} files"

    gate_rows = [
        ("G1", f"the registered rehearsal command (2.3), new tool, no F2 option, scratch folder, against `results/par_kcal/k8/rehearsal/` (last commit `{gates['meta']['registered_rehearsal_last_commit'][:8]}`); every file but `run.json`", nfiles(gr("G1")), gr("G1")["all_equal"]),
        ("G2", f"the same command with MAIN's driver-written `per_item_all.csv` (sha256 `{gr('G2')['per_item_all_sha256'][:16]}`) in place of `--fetch`, against the same files", nfiles(gr("G2")), gr("G2")["all_equal"]),
        ("G3", "the A9 join: MAIN's step-B3 command on the A9 rehearsal files (inputs equal to the sha256 of MAIN's `run.json`, 5.3), new tool, no F2 option, against MAIN's committed `step4_B3/cells.csv` and `tables.md`, byte for byte", f"{len(gr('G3')['files'])} files, {len(g3in)} inputs", gr("G3")["all_equal"]),
        ("G4", "clean `git archive` of the tool commit with the two data files linked in (5.4 point 1): the registered rehearsal command against `rehearsal/`, and the same with `--version2` against `rehearsal_v2/`; every file but `run.json`", nfiles(gr("G4")), gr("G4")["all_equal"]),
        ("G5", "MAIN's run A2 (the A8 files with A9's committed `support_items.csv`: keys found, every volume empty, no e1s to e4s line): the message on stderr, in `run.json` and in the Not available part of `tables.md` (5.4 point 2)", "3 places", gr("G5")["all_equal"]),
        ("G6", "the lines of S, F1 and the chain's own value of `rehearsal_v2/` and `rehearsal_a9_v2/` (F2 added) against `rehearsal/` and `rehearsal_a9/` (no F2): cells, item errors, paired lines, `arm_items.csv` without the F2 columns, F1 ranges", "2 x 6 comparisons", gr("G6")["all_equal"])]
    t_gates = "\n".join(["| gate | what is compared | files | result |", "|---|---|---|---|"] + [f"| {g} | {w} | {n} | {'PASS' if ok else 'FAIL'} |" for g, w, n, ok in gate_rows])
    rep.update({"@@V2COMMIT@@": gates["meta"]["version2_freeze_file_commit"]})
    rep5 = {"@@TOOLCOMMIT@@": tool_commit, "@@TOOLSHA@@": gates["meta"]["tool_sha256"], "@@PYTEST_B@@": last(K8 / "pytest_k8b.txt", " passed"), "@@T_GATES@@": t_gates,
            "@@INDEP_B@@": "; ".join(f"`{d}/`: {indep_b[d]}" for d in ("rehearsal", "rehearsal_v2", "rehearsal_a9", "rehearsal_a9_v2")),
            "@@CMD_V2@@": "python -m eval.par_kcal_session " + " ".join(run2["command"]), "@@CMD_A9V2@@": "python -m eval.par_kcal_session " + " ".join(run9["command"]),
            "@@V2COMMIT@@": gates["meta"]["version2_freeze_file_commit"], "@@V2FREEZESHA@@": run2["version2"]["freeze_file_sha256"], "@@V2FILES@@": str(run2["version2"]["files_verified"]),
            "@@H2ROW@@": f"{h2['F2|row']:.4f}", "@@H2SHIP@@": f"{h2['F2|shipped rule']:.4f}", "@@H1ROW@@": f"{h2['F1|row']:.4f}", "@@H1SHIP@@": f"{h2['F1|shipped rule']:.4f}",
            "@@V2ROWS@@": (f"{c2['rows_priced']} rows priced; with the true name {c2.get('rows_F2_row_by_step_a_true', 0)} by step (a), {c2.get('rows_F2_row_by_step_b_true', 0)} by step (b), {c2.get('rows_F2_name_without_row_priced_by_S_true', 0)} by S; "
                           f"with the chain's name {c2.get('rows_F2_row_by_step_a_chain', 0)} by step (a), {c2.get('rows_F2_row_by_step_b_chain', 0)} by step (b), {c2.get('rows_F2_name_without_row_priced_by_S_chain', 0)} by S"),
            "@@V2_M@@": block(md2, "## M, mass: guided scans, stage order masks-first [primary cell]"), "@@V2_ITEMS@@": block(md2, "## Per scan and item"), "@@V2_R@@": block(md2, "## R, "),
            "@@SHA_TV@@": g3in["three_volumes"]["sha256"][:16], "@@SHA_PI@@": g3in["per_item_all"]["sha256"][:16], "@@SHA_IT@@": g3in["items sheet"]["sha256"][:16], "@@SHA_AF@@": g3in["arm file"]["sha256"][:16],
            "@@A9_FILE_ROWS@@": str(af["file_rows"]), "@@A9_USED@@": str(af["three_volume_rows_used"]), "@@A9_JOINED@@": str(af["three_volume_rows_used_that_found_their_key"]), "@@A9_ARMROWS@@": str(a9_arm_rows),
            "@@A9_MISS@@": str(run9["counts"]["arm_volume_missing_e1s"]), "@@A9_M@@": block(md9, "## M, mass: free scans, stage order masks-first [descriptive]"), "@@A9_ITEMS@@": block(md9, "## Per scan and item"),
            "@@SHA_NUTR@@": fz["data/nutrition_local.csv"], "@@SHA_FNDDS@@": fz["data/fndds/fndds_2019_2020_per100g.csv"], "@@NTESTS@@": ntests}
    body = BODY
    for k, v in rep.items():
        body = body.replace(k, v)
    body5 = BODY5
    for k, v in rep5.items():
        body5 = body5.replace(k, v)
    head = HEAD.replace("@@TOOLCOMMIT@@", tool_commit).replace("@@NTESTS@@", ntests)
    if "@@" in body or "@@" in body5 or "@@" in head:
        raise SystemExit("an unreplaced placeholder is left")
    OUT.write_text(head + spec.rstrip("\n") + "\n" + body + body5)
    print(f"wrote {OUT} ({len((head + spec + body + body5).splitlines())} lines); section 1 = {len(spec.splitlines())} lines copied byte for byte; tool commit {tool_commit}, {ntests} tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
