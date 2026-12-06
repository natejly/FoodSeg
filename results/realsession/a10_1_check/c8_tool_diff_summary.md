# C8: the diff of pipeline/eval/par_kcal_session.py between aa1dc2fe (the tool of A10) and 7ecf718a (the tool of A10.1), one line per change

Read in full by MAIN's worker on 2026-12-06 (`git diff aa1dc2fe 7ecf718a -- pipeline/eval/par_kcal_session.py`: 193 lines added, 35 removed, 477 lines of diff; the diff itself is PAR's code and is not copied into MAIN's branch; the command regenerates it).
Three commits made it (82f2db88 13:50, 6cc97555 14:21, 7ecf718a 15:15 CST). Nothing else in the file changed. Test file: 215 lines added, none removed (30 old tests unchanged, 7 new).

| # | what changed | with `--version2` only? |
|---|---|---|
| 1 | The module text and the usage lines document `--version2` (F2 = version 2 as frozen) next to the older `--table2 / --halfwidths2 / --resid2` (the two ways exclude each other). | text only |
| 2 | New module constant `V2_ROOT = None`: the checkout whose `results/par_kcal/v2` is read (None = this one); the unit tests point it at a scratch copy to show the refusal. | yes |
| 3 | New `_v2()`: imports `eval.par_kcal_v2` (PAR's module) lazily, only when a run asks for version 2; a run without `--version2` loads what it always loaded. | yes |
| 4 | `Fn.__init__` gets the argument `version2`; the residual file of version 2 is read by `par_kcal_v2.load_resid_v2` (its own population rule), every other function by `par_kcal_heldout.load_resid` as before. | yes |
| 5 | New `Fn.frozen_version2()`: first `par_kcal_v2.verify_v2` (every file of FREEZE_V2.json against the disk, the describing words and the steps in force against the module); any difference stops the run with a SessionError, exit status 2, and `results/par_kcal/v2` is not read; only then are `table.json` (also against `table.sha256.txt`), `halfwidths.json` and `resid_true_volume.csv` read. | yes |
| 6 | New `Fn.resolve()` and `Fn.conv_h()`: F2 uses version 2's name steps (a) equality of the normalised names, (b) the alias map, and its half-width convolution; F1 keeps `resolve_row` and `par_kcal_heldout.conv_h` of version 1. | yes (F1 path unchanged) |
| 7 | `Fn.describe()` adds a `version2` record (freeze file, its sha256, files verified, steps in force, version-1 freeze commit, clock of the freeze file) for F2. | yes |
| 8 | New `sheet_alias_map()`: builds the alias map of step (b) from the sheet (an alias in `name_aliases` of a FOOD item points to that item's `food_name`; empty, self-equal and ambiguous aliases are left out). Used only when F2 is version 2. | yes |
| 9 | `price_one()` gets `alias_map`; F2 is priced by `par_kcal_v2.price_v2` (mode dsh) and its result also carries `resolve_step` and `row_name`; the branch of S and of F1 is the old code. | yes |
| 10 | `build_tables()` gets `join`: it counts the used rows, those that find their key in the arm file, those that carry a volume, and the matched keys (not part of `counts`, so no printed table changes); the arm-file lookup is done once per row with the same key order (order, scan_folder, item_id) then (None, scan_folder, item_id). | no (arm file) |
| 11 | `price_arm_rows`, `d_items`, `arm_item_columns`, `d_columns` carry `alias_map` / `step_labels`; the columns `resolve_step_F2`, `row_name_F2` and the counts `rows_F2_row_by_step_*` exist only when F2 is version 2. | yes |
| 12 | `half_widths_E3()` calls `fn.conv_h` (F1: the same function as before). | F1 unchanged |
| 13 | `render_md()` prints one paragraph that describes version 2 as frozen (FREEZE_V2.json sha256, files verified, the steps), only when F2 is version 2. | yes |
| 14 | `git_info()` also watches `results/par_kcal/v2` in `git status --porcelain` and adds `tool_commit` and `version2_freeze_file_commit` (`git log`) to run.json; the values are null when there is no `.git` (a clean archive); `tool_sha256` is always recorded. | run.json only |
| 15 | `analyse()` builds the alias map only when version 2 is present; records the map and its notes in `info`; counts the items whose true name has a row through `f.resolve`. | yes |
| 16 | `finish()` merges `run_extra` into run.json (the arm-file record, the version-2 record). | run.json only |
| 17 | `load_functions()`: `--version2` appends F2 from `Fn.frozen_version2`; combined with `--table2 / --halfwidths2 / --resid2` it stops (SessionError). | yes |
| 18 | `run_common()` gets `run_extra`; with F2 the F2 table and FREEZE_V2.json (sha256) are listed among the inputs of run.json. | yes |
| 19 | `cmd_readout()`: the arm-file join record in run.json (`arm_file`: rows, columns priced, rows used, found their key, with a volume, `joins_on_zero_rows`) and the warning for the three cases (no key found; keys found, every volume empty; no volume column to price) on stderr, in `not_available` (printed in the "Not available" part of tables.md) and in run.json. | no (arm file) |
| 20 | `main()`: the new option `--version2`. | yes |

What did NOT change: the columns read from `three_volumes.csv`, `per_item_all.csv` and the sheet; the rows-used rule; S, F1, the statistics, the bootstrap (B and seed); the meaning of `--f2-status` (a label switch for F2 only); the tables' columns and the text of every table when no F2 option is given (C3, C4: byte-identical outputs).

Checked from the code and by re-runs (files in this folder):
- imports: `argparse contextlib csv json math subprocess sys time collections pathlib numpy` and PAR's `eval.par_kcal_e100 / par_kcal_heldout / par_kcal_price / par_kcal_truth` (and `par_kcal_v2` only with `--version2`); those import `par_kcal_est`, `par_kcal_rows` and the frozen pipeline (`foodscan`, `synth_learn.rm_features`), whose files are identical to the fork point of the two branches. No `eval.realsession_*` or other module of MAIN's branch (`c8_audit_report.txt`).
- writes: `arms_generic.csv`, `truth_generic.csv`, the seven tables, `tables.md` and `run.json`, all under `--out` (`out.mkdir`), nothing else (`c8_audit_report.txt`, audit hook).
- reads: the arguments `--three-volumes`, `--per-item` or the run files under `--fetch`, `--items`, `--arm-file`; the frozen files of F1 (and, with `--version2`, the 13 files of FREEZE_V2.json); the shipped pipeline's code and four data files for S; `git` is called four times, read-only (status --porcelain, rev-parse HEAD, log -1 twice), which fail quietly in an archive without `.git`.
- without an F2 option no F2 line is produced: `fns = [F1]` unless `load_functions` finds `--version2` (or the older `--table2`); `alias_map`, the F2 columns, the F2 counts and the F2 paragraph exist only for a function with `version2`; shown by 11 runs without F2 (`c8_no_f2_check.txt`: no F2 row, no `_F2` column, no F2 line of tables.md, no version-2 record in run.json) and by the audit (nothing of `results/par_kcal/v2` and not the module `par_kcal_v2` is opened or imported).
