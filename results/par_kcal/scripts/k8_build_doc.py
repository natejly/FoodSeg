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
Nothing in this file carries a claim.

Files: tool `pipeline/eval/par_kcal_session.py`; tests `pipeline/tests/test_par_kcal_session.py`; independent check `results/par_kcal/scripts/k8_indep.py`; rehearsal `results/par_kcal/k8/rehearsal/`.
This file is built by `results/par_kcal/scripts/k8_build_doc.py`: section 1 and the tables of section 3 are copied from files, not typed.

"""

BODY = """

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

Function versions: S = the shipped rule through the frozen pipeline (fingerprint `@@FP@@`, checked against FREEZE.json at every run). F1 = the frozen function of `docs/KCAL_STAGE.md` section 4:
`results/par_kcal/frozen/table.json` (sha256 `@@TABLE@@`), freeze commit `@@FREEZECOMMIT@@`, FREEZE.json sha256 `@@FREEZE@@`. F2 = version 2: does not exist yet. It is given by
`--table2`, `--halfwidths2` (and `--resid2` for its range at E3); its freeze commit must be in `COORDINATION.md` before the first scan, otherwise its lines are labelled exploratory (`--f2-status`).
The tool itself ran from commit `@@COMMIT@@` in the rehearsal; `run.json` records the commit, the sha256 of the tool file, of FREEZE.json and of every table used.

### 2.3 Commands

From the worktree, through the wrapper `W = /home/nate/data/foodseg_par/kcal/run_py.sh`:

```
$W mod par_kcal_session readout --three-volumes SESSION_DIR/out/results/three_volumes.csv --per-item SESSION_DIR/out/results/per_item_all.csv \\
    --items SESSION_DIR/items.csv --out results/par_kcal/session/part1
$W mod par_kcal_session price --arms arms.csv --truth truth.csv --out DIR          # any volume arm, generic tables (input form of section 1)
```

Options: `--table2 P --halfwidths2 P [--resid2 P]`, `--f2-status exploratory|registered`, `--primary-order masks-first`, `--arm LABEL=COLUMN` (repeatable), `--arm-file support_items.csv`, `--item-table`, `--rehearsal`, `--title`, `--boot 10000`, `--seed 20261203`,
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
- Name to row is one function, `resolve_row(name, table, aliases=None)`: version 1's rule (equality of the normalised names, no alias). A later version changes only this function.
- A name without a row is priced by the shipped rule and counted. A row without a positive volume is counted, not priced. A nutrition lookup without a table row gives the shipped generic row, flagged (`nutrition_table` = generic) and counted;
  no kcal at all is counted too. Kcal lines exist only for items with `kcal_per_100g` and a valid weighed mass.
- Piles are listed in read-out D and left out of its summary.
- With fewer than two plates no interval is printed.
- R: the half-width at the displacement volume is the entry of `halfwidths.json` for the item's density source (row or shipped rule). At E3 it is the convolved half-width: the ceil((N + 1) x 0.8)-th smallest of |l + r| over all pairs, l = the blend's (arm C1)
  volume log-errors of the frozen development file `vol_logerr_dev.csv` (sensor ip, masks gt: the freeze's primary masks), r = the function's residuals at true volume (`resid_true_volume.csv`). The unit is the item; its value is the share of its scans inside the range.

## 3. Rehearsal on the two development scans

Inputs: MAIN's `results/realsession/a8_rehearsal/three_volumes.csv`, the SAMPLE sheet `data/real_session/sample2/items.csv`, and the fetched run files of `results/realsession/a3_tv_rehearsal/fetch` (the chain's own name, mass and kcal), exported read-only from branch
`worktree-state-of-work-and-fixes`. Their sha256 are in `results/par_kcal/k8/rehearsal/run.json`: @@INPUTS@@.
Command and outputs: `results/par_kcal/k8/rehearsal/` (commit `@@COMMIT@@` ran the tool). Tool tests: @@PYTEST@@. Independent check (`results/par_kcal/k8/indep_check.txt`): @@INDEP@@.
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
"""


def block(lines, prefix):
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                j += 1
            blk = [ln for ln in lines[i:j] if not ln.startswith(("M = ", "K = "))]          # the one-line notes of M and K are copied separately
            while blk and not blk[-1].strip():
                blk.pop()
            blk[0] = "##" + blk[0]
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
    body = BODY
    for k, v in rep.items():
        body = body.replace(k, v)
    if "@@" in body:
        raise SystemExit("an unreplaced placeholder is left")
    OUT.write_text(HEAD + spec.rstrip("\n") + "\n" + body)
    print(f"wrote {OUT} ({len((HEAD + spec + body).splitlines())} lines); section 1 = {len(spec.splitlines())} lines copied byte for byte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
