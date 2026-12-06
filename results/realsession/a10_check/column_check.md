# A10 check, step 2: columns, files and keys of PAR's tool against MAIN's code

Tool read from the clean copy of commit aa1dc2fef3037a150333ec52c7df287efb10cc93 (sha256 of `par_kcal_session.py`: 5c7010b3d9aef6f4224cfa9f39f810f1b0c7b4a9c48936039b63a9d76f1d4e9d); MAIN's modules loaded from the worktree by file path.

## 1. `three_volumes.csv` (written by `eval.realsession_threevol.write_readout`, called by the driver's score step and by `realsession_threevol table`)

- the tool reads 20 columns of this file: ['carve_ml', 'e3_ml', 'e4_ml', 'food_name', 'gate_estimator', 'identity_ok', 'item_id', 'mode', 'order', 'plane_ml', 'plate_id', 'pred_item_id', 'pred_name', 'scan_folder', 'scan_valid', 'shape_class', 'status', 'stock_ml', 'valid_volume', 'vol_truth_ml']
- the proposal's point 3 lists 20: ['order', 'scan_folder', 'plate_id', 'mode', 'scan_valid', 'item_id', 'food_name', 'shape_class', 'vol_truth_ml', 'valid_volume', 'pred_name', 'pred_item_id', 'status', 'identity_ok', 'gate_estimator', 'stock_ml', 'carve_ml', 'plane_ml', 'e3_ml', 'e4_ml']
- **PASS** the proposal's 20 columns = the columns the tool reads (besides the optional e1s_ml to e4s_ml and `--arm` columns): only in proposal [], only read by tool []
- **PASS** every column the tool reads is in ROW_FIELDS of eval.realsession_threevol (what the writer writes): missing []
- **PASS** every column the tool reads is in the header of results/realsession/a8_rehearsal/three_volumes.csv: missing []
- **PASS** the writer is given exactly ROW_FIELDS (csv.DictWriter(fieldnames=ROW_FIELDS)) and the committed a8 header equals ROW_FIELDS: 50 columns
- note: the driver-written file of 2026-12-04 (`/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/three_volumes.csv`) is from before A7 and A8 and has 32 columns, without ['e3_ml', 'e4_ml']: the tool says `arm e3: column e3_ml is not in ...` and prices the arms it finds; the session's file has A8 (the current writer, see below)
- **PASS** e1_ml and e2_ml of A8 equal plane_ml and carve_ml (so the tool's arm e1 = plane_ml, e2 = carve_ml is the A8 arm)
- **PASS** `three_volumes.csv` is written next to the tables: `(out / "three_volumes.csv")` in write_readout, `out` = the score step's --out

## 2. `per_item_all.csv` (written by `eval.realsession_driver.run_scoring`: `write_csv(out / "per_item_all.csv", items)`)

- the tool reads: ['arm', 'item_id', 'kcal', 'mass_g', 'name', 'order', 'pipeline', 'scan_folder']; the driver writes (keys of the dict in scan_log, in order): ['scan_folder', 'plate_id', 'mode', 'pipeline', 'arm', 'order', 'rank_by_volume', 'item_id', 'name', 'name_source', 'kind', 'volume_ml', 'mass_g', 'kcal', 'nutrition_kind']
- **PASS** every column the tool reads is a key of the row dict that scan_log builds and write_csv writes (fieldnames = the first row's keys): missing []
- **PASS** the two driver-written examples (a3/tv_rehearsal and realready/sample_session2) have exactly the keys in that order
- **PASS** write_csv(out / "per_item_all.csv", items) is in run_scoring
- **PASS** `pipeline` column holds the family (`frozen` / `shipped`): the tool keeps `frozen`

## 3. `items.csv` (the sheet; `SESSION_DIR/items.csv`, the file `run_session.sh` validates and the owner fills)

- the tool reads: ['disp_1_g', 'disp_2_g', 'disp_3_g', 'food_name', 'holder_blank_g', 'item_id', 'kcal_per_100g', 'kind', 'mass_after_g', 'mass_before_g', 'name_aliases', 'plate_id', 'shape_class', 'water_temp_c']
- **PASS** every column the tool reads is in ITEM_COLUMNS of eval.realsession_sheet: missing []
- **PASS** the template data/real_session/sheet_template.csv has every ITEM_COLUMNS column (so the owner's sheet has them): template header ['plate_id', 'item_id', 'kind', 'food_name', 'name_aliases', 'shape_class', 'bagged', 'mass_before_g', 'mass_after_g', 'disp_1_g', 'disp_2_g', 'disp_3_g', 'holder_blank_g', 'water_temp_c', 'known_volume_ml', 'kcal_per_100g', 'notes']
- **PASS** `ITEMS=$SESSION/items.csv` in run_session.sh
- **PASS** the limits of the sheet validator (mass, reading, blank, temperature, kcal, 20 mL floor, spread, 3 % drift) equal MAIN's LIMITS
- item-by-item agreement of PAR's `read_sheet` with MAIN's `validate_items`: see `sheet_differential.txt` (real sheets and 1890 random rows, 0 mismatches)

## 4. A9's `support_items.csv` (`eval.realsession_support table`, written to `--out`, which the run sheet sets to `$S1/out/a9`)

- the tool needs the keys ['item_id', 'order', 'scan_folder'] and the columns ['e1s_ml', 'e2s_ml', 'e3s_ml', 'e4s_ml']; the committed rehearsal file has 45 columns
- **PASS** every key and arm column of the tool is in the header of the committed A9 file: missing []
- **PASS** the writer: `("support_items.csv", ITEM_FIELDS, items)` in write_tables, with ITEM_FIELDS ending in the e1s..e4s and err_e1s..err_e4s columns, ARMS_S = (e1..e4)
- **PASS** `ORDER = "masks-first"` is the only order the A9 file holds (the tool joins on (order, scan_folder, item_id) and finds the masks-first rows of three_volumes.csv)
- **PASS** the A9 `item_id` is the SHEET's item id (rec["item_id"] = r["item_id"] of the readout row, `pred_item_id` is the pipeline's)
- **PASS** the run sheet prints `--out $S1/out/a9` for `table` (A9's folder)

## 5. Folders

- **PASS** the score step of run_session.sh passes `--out "$OUT/results"` and `OUT=$SESSION/out` (so `SESSION_DIR/out/results/`)
- **PASS** three_volumes.csv exists only when the fetched folder holds `tv/` (else `THREE_VOLUMES.md` says NOT PRODUCED and the tool stops with `three_volumes.csv ... not found`)
- **PASS** the run sheet names `out/results/` for the tables, the per-scan log, `per_item_all.csv` and the three-volume files

## 6. Keys of the joins and value domains

- **PASS** ARM_OF_MODE of the tool = ARM_OF_MODE of eval.realsession_threevol = the frozen family of the driver (guided FROZEN1, free SEG): {'guided': 'FROZEN1', 'free': 'SEG'}
- **PASS** the stage orders of the tool = ORDERS of threevol = ORDERS of the driver
- **PASS** `item_id` of a three_volumes row is the SHEET's id (t["item_id"] of the truth pair) and `pred_item_id` the matched PIPELINE item's id
- **PASS** the driver gives the pipeline item's id in both places the tool joins: the matched item (`"item_id": it.get("id")` in the results reader) and the row of per_item_all.csv (`"item_id": it.get("id")` in scan_log)
- **PASS** the tool joins `pred_item_id` of three_volumes.csv to `item_id` of per_item_all.csv (key: order, arm of the mode, scan folder, item id) and the sheet's `item_id` to the sheet's truth: the key line is in build_tables
- **PASS** the tool joins A9's file on (order, scan_folder, item_id) of the three-volume row
- **PASS** `_usable` of MAIN: `scan_valid and valid_volume and status == "ok" and identity_ok`; the tool's rule is the same four conditions plus `item in the sheet's food items` (equivalence on all 120 combinations of the stored values, written with MAIN's writer and read by the tool's reader: rows_used_rule_check.txt)
- value domains in the committed rehearsal file (8 rows): {"order": ["automatic", "masks-first"], "mode": ["free", "guided"], "scan_valid": ["True"], "valid_volume": ["True"], "identity_ok": ["True"], "status": ["ok"], "gate_estimator": ["carve"]}; the tool's `truthy` reads True/true/1/yes/y/t; the writer's `status` strings that are not `ok` are listed in readout_rows: 'no result', 'runner error: ...', 'item not found', 'readout missing (no tv file)', 'readout error: ...', 'readout skipped: ...', 'readout missing (item id not in the tv file)', 'identity check failed: ...', 'readout row does not belong to the matched item (stock volume differs)'
- **PASS** `gate_estimator` is `carve` or `plane closing` (the strings the tool's check compares)

**Result: no mismatch.**
