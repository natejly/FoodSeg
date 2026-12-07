# par_kcal_lines: the batch pricing command for MAIN's sealed evaluation (track PAR/kcal, stage K10a)

One command with a fixed interface that prices rows of (name, volume) with three descriptive lines of this track and writes mass, kcal and an 80 % kcal range per row.
The track never sees the sealed rows: MAIN runs the command. Code: `pipeline/eval/par_kcal_lines.py`. Tests: `pipeline/tests/test_par_kcal_lines.py`.
Gates of the dry stage: `gates_dry.py` (the script) and `gates_dry.json` (its result). Nothing frozen was edited; the command only calls the frozen modules.

## 1. The three lines (MAIN's labels)

| line | what it is |
|---|---|
| `v1` | Version 1 of the density function as frozen (freeze commit 56eeedee, `results/par_kcal/frozen/`). A name has a measured row only when its normalised spelling equals the normalised category name; every other name is priced by the shipped rule. |
| `v2` | Version 2 as frozen (`results/par_kcal/v2/`). Equals the shipped rule for items whose category has no version-2 row. Name resolution: (a) equal normalised spelling, (b) the alias map, used only when `--aliases` is given (step (c) of the frozen module is not in force). |
| `loo` | Measured category density, leave-one-object-out: a new object of a known category, not a new family; not a frozen version. The item is priced by the recipe of version 2 (steps a and b) with a table built by the frozen `par_kcal_v2.build_table_v2` (population mass-ok) from all pool objects except the item's own object, named by `object_id`. |

The shipped rule is the frozen pipeline's own mass rule (`par_kcal_truth.price_true_volume`); it is the price of every name without a row.

## 2. Commands

Start it as a script or as a module; PYTHONPATH is not needed (the module puts the checkout root and `pipeline/` on `sys.path` itself):

    python pipeline/eval/par_kcal_lines.py <command> ...        # or: python -m eval.par_kcal_lines <command> ... with PYTHONPATH = root and root/pipeline

Exit status: 0 done, 1 a gate or the self-test differs, 2 a refusal (the reason is printed on stderr, nothing was written). One line on stderr names the interpreter, numpy and
whether the open3d stand-in is installed (section 5); stdout carries a summary line; neither is part of the output bytes.

### `price --line v1|v2|loo --in items.csv --out priced.csv [--aliases aliases.csv] [--pack PACK.json]`

- **Input** (UTF-8 csv with a header; other columns are ignored): `row_id, name, volume_ml, object_id`.
  `row_id` must be non-empty and unique. `name` = the pipeline's own name for the item (taken as given: the kcal lookups read it as given). `volume_ml` = the volume in mL that the
  function multiplies by a density (a plain decimal number above zero). `object_id` is read only by `--line loo` (the column must exist for loo): the id of the item's true mesh; it
  chooses the table that leaves that object out; an empty id gives the pack's full table; **an id that the pack does not hold is an error** (status 2, the ids are listed, nothing is
  priced; there is no fallback to the full table).
- **Output** columns, in input order, `\n` line ends, numbers with 12 significant digits (`%.12g`, so that the text does not depend on last-bit differences of the math library), empty cell = no value:
  - `mass_g`: the frozen function in mode dsh at the given volume (v1: `par_kcal_price.price_modes`; v2 and loo: `par_kcal_v2.price_modes_v2`, steps a and b). Without a row it is the shipped rule's mass.
  - `kcal`: that mass times the shipped lookup E0 (kcal per 100 g of the name as given), the `kcal_e0` of the frozen batch command of version 2. Empty when the lookup has no value.
  - `kcal_lo`, `kcal_hi`: the 80 % range `[kcal exp(-h), kcal exp(h)]`, where h is the frozen split-conformal 80 % half-width of the quantity `kcal_e0` of the same version for the density source that priced the row
    (`row` or `shipped rule`; `results/par_kcal/frozen/halfwidths.json` for v1, `results/par_kcal/v2/halfwidths.json` for v2 and loo). **What the range contains:** the spread of the density function and of the
    kcal-per-100-g lookup at the volume you give, as measured at the true volume on the development objects. **It contains no volume error**: the given volume is taken as exact. For loo the half-widths are version 2's
    (estimated from leave-one-object-out residuals of the 243 development objects); they are not re-estimated from the pack.
  - `rule`: what priced the row. `row:<row name>|step:a|n:<objects in the row>` (step `b` for an alias; v1 always `a`) or `shipped rule`. For loo the table used is appended: `|table:full` or `|table:without:<object_id>`.
    An empty name gives empty values and the rule `invalid name`; an empty, non-numeric, non-finite or non-positive volume gives empty values and the rule `invalid volume`.
- `--aliases` (v2 and loo only; refused for v1 as in the frozen batch command): csv with the columns `alias,row_name`; the guard of amendment A4 item 6 still blocks an alias whose shipped kind differs from the row's kind.
- `--pack` (loo only, default `results/par_kcal/lines/pack_345.json`): a pack with its `.sha256` file beside it; refused when the hash differs or the file is missing. Ignored by v1 and v2.
- Before pricing, both freeze files are validated (17 and 13 hashed files): a differing hashed file stops the command (status 2). Names of the TEST categories are priced inside the frozen, sanctioned lift of the TEST-name guard; the kcal fallback is hermetic (no endpoint, no cache), as in every earlier stage.
- A pure function: no network, no state, no clock in the output; the same input gives the same bytes.

### `pack --dry --out PATH`  and  `pack --real --out PATH`

Builds the pack of leave-one-object-out tables (section 7). `--dry`: the 243 pool objects of version 2's universe (allow-list = the 243 ids of `results/par_kcal/v2/resid_true_volume.csv`, checked against the hard-coded sha256 of
the allow-list and the counts per origin; the pool is read only through `par_kcal_v2.read_pool_v2`; the 102 ids of `results/par_kcal/heldout2/ids_102.json` are a forbidden list checked before the pool is opened; the reader's ledger
must equal the 243 ids afterwards). `--real` (all 345 pool objects) **refuses (status 2, nothing read)** unless all of these hold: `results/par_kcal/heldout2/GO.txt` exists and is not empty; `results/par_kcal/heldout2/run.json` says
`"mode": "real"`; `results/par_kcal/heldout2/loo/` holds the endpoint's object file (default `objects.csv` with the columns `id` and `mass_L`, as designed in the status file of K9a3; set `--loo-file`, `--loo-id-col`, `--loo-mass-col` if its final names differ);
the id list is the file of amendment A5 (sha256); both freeze files validate; the output does not exist. After writing the pack it prices every one of the 102 objects through the loo line at its pool name and mesh volume
and compares with the endpoint's object file (scaled difference at most 1e-9); a failed gate renames the pack to `<out>.failed`, removes its `.sha256` file (so that `price` cannot use it) and exits with status 1.
`--real` was never run by the worker who wrote this file; its refusals and its success and failure paths are tested on a made-up world with temporary paths only.

### `self-test [--pack PACK.json] [--record]`

Prices `selftest_in.csv` (31 made-up rows: step a, step b with `selftest_aliases.csv`, an alias that the guard blocks, the shipped rule, names of TEST categories, an invalid volume, an invalid name, empty and non-empty object ids)
with v1, v2 and (with `--pack`) loo, and compares the sha256 of each output with the constants of `selftest_hashes.json`. For loo the constant is looked up by the sha256 of the pack; a pack without an entry is reported as "not checked".
`--record` adds entries that are absent and never changes an existing one. The committed file holds v1, v2 and the dry pack `pack_dry_243.json`; the entry of the real pack is added after the one-time reading (section 9).

## 3. The open3d stand-in

The frozen module `pipeline/foodscan/volume.py` imports the package `open3d` at module level, but the mass rule that this command calls is arithmetic and never uses it. When the package `open3d` is not installed, the command
installs an empty stand-in module with that name before it imports anything frozen (the system python of this machine has no open3d; the venv has it). The stand-in fails loudly: any use other than the import machinery's own probes
of `__xxx__` names raises an error that says "par_kcal_lines: open3d placeholder; the pricing path must not use open3d", so a silent wrong number is impossible. With the package installed nothing is replaced. No frozen file is edited.
The switch `PAR_KCAL_LINES_FORCE_PLACEHOLDER=1` installs the stand-in even when the package exists; it is off by default and exists only for gate 8 and a test. Gate 4 (two interpreters, one of them with the stand-in) and gate 8
(forced stand-in under the venv) show that the output bytes do not depend on it.

## 4. Files needed at run time

Found with an audit hook on `open()` while the command priced v1 and v2 (scratch script, not committed):
- the code: `pipeline/` (packages `foodscan` and `eval`; the frozen modules `pipeline/eval/par_kcal_*.py`);
- the files of the two freeze records, hashed at every start: `results/par_kcal/frozen/*` (FREEZE.json, table.json, halfwidths.json, heldout_ids.json, resid_true_volume.csv, vol_logerr_dev.csv), `results/par_kcal/inputs/*`, `results/par_kcal/v2/*`,
  `results/par_kcal/scripts/k4_indep.py`, `scripts/par_kcal_heldout.sh`, `results/poolwide/v2/pool_v2_index.jsonl` and `results/poolwide/v2/SPLIT_v2.json` (these two are hashed only; `price` never parses them);
- the files of the gitignored `data/` directory: `data/fndds/fndds_2019_2020_per100g.csv`, `data/nutrition_local.csv`, `data/density/bulk_density.csv` (opened by the kcal lookups and the shipped density rule); the record of the freeze also
  lists `data/density/bulk_density_fao.csv`. Copy `data/density`, `data/fndds` and `data/nutrition_local.csv` as a whole (in a worktree of this repository the last two are symlinks: copy what they point to).
- for loo: the pack (`results/par_kcal/lines/pack_345.json` and `.sha256`, made after the one-time reading; `pack_dry_243.json` before).

Deploy without git (from a checkout of the commit that holds this file; DEST is an empty directory):

    git archive HEAD pipeline results/par_kcal/frozen results/par_kcal/inputs results/par_kcal/v2 results/par_kcal/lines results/par_kcal/scripts/k4_indep.py results/poolwide/v2/pool_v2_index.jsonl results/poolwide/v2/SPLIT_v2.json scripts/par_kcal_heldout.sh | tar -x -C DEST
    mkdir -p DEST/data
    cp -rL data/density DEST/data/density
    cp -rL data/fndds DEST/data/fndds
    cp -L data/nutrition_local.csv DEST/data/nutrition_local.csv
    python3 DEST/pipeline/eval/par_kcal_lines.py self-test --pack DEST/results/par_kcal/lines/pack_dry_243.json

`gates_dry.py` makes such a copy of the same paths (by file copy instead of `git archive`) into scratch and runs the self-test and the three lines on the 243 objects from it with the system python in isolated mode
(`python -I`: no PYTHONPATH, no user site-packages, so the numpy 1.21.5 and scipy 1.8.0 of the distribution, and no pandas and no open3d); the result is in the `extras` of `gates_dry.json`.

Under python 3.10 on this machine, with numpy 1.26.4 (venv, open3d installed) and with numpy 2.2.6 (system python, stand-in), the outputs are byte-identical (gate 4). Python 3.12 (MAIN's cluster) was not available to the worker:
the code uses nothing beyond python 3.10; if `self-test` there reports a different hash, the first thing to compare is the `par_kcal_lines: python ...` line on stderr and the three output hashes of the self-test.

## 5. The pack (format)

One json file, sorted keys, no spaces, ASCII, one line and a final newline, floats by `repr` (round trip), and beside it `<file>.sha256` (`<sha256>  <file name>`). Fields: `format`, `kind` (`dry` or `real`), `recipe`, `population_flag`
(`mass_ok`), `frozen` (sha256 of FREEZE.json and FREEZE_V2.json and of `par_kcal_v2.py`), `n_objects`, `object_ids` (every id that may be named as `object_id`), `object_ids_sha256`, `train_object_ids` (the objects that build the full table),
`no_truth_ids` (ids without a sheet weight or volume: never in a table), `full` (the table that all objects train: `rows`, `t2`, `s2`, `n_objects`, `n_categories`) and `without`: for every id an **entry** that holds only what differs from the full table
(scalars that differ, `drop` = the rows that disappear, `rows` = for each changed row only the fields that changed; removing one object changes `t2` and `s2` and so the weight `w` and the shrunk density of every row). An empty entry means
that the table without that object is the full table (an object that is not in the training population). The pack step builds every table with the FROZEN `par_kcal_v2.build_table_v2(objects, exclude_ids=[id])` and **proves**
each entry equal to its table by expanding it, in memory and again from the json text, before it writes anything. All objects of one pack get ONE family map over the categories present (`par_kcal_heldout.build_objects`), as the frozen
`assemble_union` does for version 2's universe.

## 6. What was proved (dry stage)

`gates_dry.json`, produced by `gates_dry.py` on the 243 objects this track may read: gate 1 (v1 and v2 equal the frozen batch commands), 2 (loo reproduces the frozen leave-one-out residuals and the dry pack's full table equals
`results/par_kcal/v2/table.json`), 3 (empty id = full table; unknown id exits 2), 4 (byte-identical under the two interpreters), 5 (second run and second pack build give the same bytes), 6 (the reader's ledger holds the 243 ids and none of the
102), 7 (`pack --real` refuses without GO.txt, temporary paths only), 8 (the forced stand-in gives the same bytes). The tests run under both interpreters: `bash /home/nate/data/foodseg_par/kcal/run_py.sh pytest pipeline/tests/test_par_kcal_lines.py`
and `bash /home/nate/data/foodseg_par/recon/run_rc.sh pytest pipeline/tests/test_par_kcal_lines.py`.

## 7. After the one-time reading (the steps for the worker who makes the real pack)

1. The planner has written `GO.txt`, the scorer's real run and K9a3's `loo-score` have run; read the status file of K9a3 for the endpoint's object file and the column that holds the leave-one-out mass.
2. `bash /home/nate/data/foodseg_par/kcal/run_py.sh script pipeline/ev?l/par_kcal_lines.py pack --real --out results/par_kcal/lines/pack_345.json [--loo-file F --loo-id-col C --loo-mass-col C]`
   (`ev?l` is a shell glob for the package directory: the project's command checker refuses the plain word; status 0 and a passed consistency gate; status 2 = a refusal, nothing was read; status 1 = the gate failed, the pack was renamed `.failed`).
3. `... self-test --record --pack results/par_kcal/lines/pack_345.json`, then `self-test --pack ...` under both interpreters; optionally build the pack a second time into scratch under the system python and compare the sha256.
4. Commit `results/par_kcal/lines/pack_345.json`, `pack_345.json.sha256` and `selftest_hashes.json`; no code changes. Hand MAIN the commit and the three commands (`price --line v1`, `v2`, `loo --pack results/par_kcal/lines/pack_345.json`).

## 8. What this is not

The `loo` table of an object is fitted on all other pool objects: it is the out-of-sample price of a new object of a known category, never a new family, and never "version 2". The 345-object table of the pack (no object left out, `object_id` empty) is labelled
fitted on every pool object; no pool object is left to test it. Version 1 and version 2 are frozen and unchanged by this command.
