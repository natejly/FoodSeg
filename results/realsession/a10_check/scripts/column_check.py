"""MAIN/realsession A10 check, step 2: every file name and column that PAR's tool reads, against what MAIN's session-day chain writes, taken from MAIN's CODE.

usage: python column_check.py MAIN_WORKTREE PAR_COPY OUT.md
Run with the plain venv python (no PYTHONPATH needed; MAIN's modules are loaded by file path, PAR's constants are read by `ast` and by a subprocess in PAR's environment).
Checks (each prints PASS / FAIL with the lists):
  1 three_volumes.csv : columns the tool reads (AST of build_tables, sheet_cross_check, cmd_readout + the arm columns of DEFAULT_ARMS / A9_ARMS) and the proposal's list of 20 columns,
                        against ROW_FIELDS of eval.realsession_threevol (what `table` / write_readout writes) and against the header of the committed rehearsal file.
  2 per_item_all.csv  : columns of read_per_item against the keys of the dict that eval.realsession_driver.scan_log appends (what write_csv writes) and the header of the driver-written example.
  3 items.csv         : columns of read_sheet against ITEM_COLUMNS of eval.realsession_sheet and the header of data/real_session/sheet_template.csv.
  4 support_items.csv : columns of read_arm_file and the arm columns against ITEM_FIELDS of eval.realsession_support and the header of the committed A9 rehearsal file.
  5 paths             : the file names and folders, from the writer code, run_session.sh and the run sheet.
  6 keys and values   : arm of mode, stage orders, pipeline family, id semantics (sheet id vs pipeline id) in the source lines of MAIN, the value domains in the real files.
"""
import ast
import csv
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

M, CP, OUT = sys.argv[1:4]
L, FAIL = [], []


def P(s=""):
    L.append(s)


def res(name, ok, detail=""):
    P(f"- **{'PASS' if ok else 'FAIL'}** {name}" + (f": {detail}" if detail else ""))
    if not ok:
        FAIL.append(name)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def header(path):
    lines = [ln for ln in Path(path).read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    return [h.strip() for h in next(csv.reader([lines[0]]))]


def src(path):
    return Path(path).read_text()


tool_path = f"{CP}/pipeline/eval/par_kcal_session.py"
tool_src = src(tool_path)
tree = ast.parse(tool_src)
funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def required_tuple(fn, what):
    for node in ast.walk(funcs[fn]):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "read_csv_rows" and node.args and isinstance(node.args[-1], ast.Constant) and node.args[-1].value == what:
            return [e.value for e in node.args[1].elts]
    raise SystemExit(f"read_csv_rows call for {what!r} not found in {fn}")


def keys_on(fn, var):
    """Every constant key used as var["k"] or var.get("k") in the function body."""
    ks = set()
    for node in ast.walk(funcs[fn]):
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == var and isinstance(node.slice, ast.Constant):
            ks.add(node.slice.value)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" and isinstance(node.func.value, ast.Name) and node.func.value.id == var \
                and node.args and isinstance(node.args[0], ast.Constant):
            ks.add(node.args[0].value)
    return ks


# PAR's constants, evaluated in PAR's own environment (a subprocess: both trees have a package named `eval`)
code = ("import json; from eval import par_kcal_session as K; "
        "print(json.dumps({'default_arms': [list(a) for a in K.DEFAULT_ARMS], 'a9_arms': [list(a) for a in K.A9_ARMS], 'arm_of_mode': K.ARM_OF_MODE, 'orders': [list(o) for o in K.ORDERS_MAIN], 'lim': K.LIM}))")
env = {"PYTHONPATH": f"{CP}:{CP}/pipeline", "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"}
out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd="/tmp", timeout=120)
if out.returncode != 0:
    raise SystemExit("could not read PAR's constants: " + out.stderr[-500:])
par = json.loads(out.stdout.strip().splitlines()[-1])

TV = load(f"{M}/pipeline/eval/realsession_threevol.py", "main_threevol")
SH = load(f"{M}/pipeline/eval/realsession_sheet.py", "main_sheet")
drv_src = src(f"{M}/pipeline/eval/realsession_driver.py")
sup_src = src(f"{M}/pipeline/eval/realsession_support.py")
tv_src = src(f"{M}/pipeline/eval/realsession_threevol.py")
rs_src = src(f"{M}/scripts/real_session/run_session.sh")
run_doc = src(f"{M}/docs/REAL_SESSION_RUN.md")

P("# A10 check, step 2: columns, files and keys of PAR's tool against MAIN's code\n")
P(f"Tool read from the clean copy of commit aa1dc2fef3037a150333ec52c7df287efb10cc93 (sha256 of `par_kcal_session.py`: {__import__('hashlib').sha256(tool_src.encode()).hexdigest()}); MAIN's modules loaded from the worktree by file path.\n")

# ---------------------------------------------------------------- 1 three_volumes.csv
P("## 1. `three_volumes.csv` (written by `eval.realsession_threevol.write_readout`, called by the driver's score step and by `realsession_threevol table`)\n")
prop20 = ["order", "scan_folder", "plate_id", "mode", "scan_valid", "item_id", "food_name", "shape_class", "vol_truth_ml", "valid_volume", "pred_name", "pred_item_id", "status", "identity_ok",
          "gate_estimator", "stock_ml", "carve_ml", "plane_ml", "e3_ml", "e4_ml"]
req_tv = required_tuple("cmd_readout", "three_volumes.csv")
read_tv = set(req_tv) | keys_on("build_tables", "r") | keys_on("sheet_cross_check", "r") | {c for (_, c, _) in par["default_arms"]}
rf = list(TV.ROW_FIELDS)
a8_head = header(f"{M}/results/realsession/a8_rehearsal/three_volumes.csv")
a3_head = header("/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/three_volumes.csv")
P(f"- the tool reads {len(read_tv)} columns of this file: {sorted(read_tv)}")
P(f"- the proposal's point 3 lists {len(prop20)}: {prop20}")
res("the proposal's 20 columns = the columns the tool reads (besides the optional e1s_ml to e4s_ml and `--arm` columns)", set(prop20) == read_tv, f"only in proposal {sorted(set(prop20) - read_tv)}, only read by tool {sorted(read_tv - set(prop20))}")
res("every column the tool reads is in ROW_FIELDS of eval.realsession_threevol (what the writer writes)", read_tv <= set(rf), f"missing {sorted(read_tv - set(rf))}")
res("every column the tool reads is in the header of results/realsession/a8_rehearsal/three_volumes.csv", read_tv <= set(a8_head), f"missing {sorted(read_tv - set(a8_head))}")
res("the writer is given exactly ROW_FIELDS (csv.DictWriter(fieldnames=ROW_FIELDS)) and the committed a8 header equals ROW_FIELDS", a8_head == rf, f"{len(a8_head)} columns")
P(f"- note: the driver-written file of 2026-12-04 (`/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/three_volumes.csv`) is from before A7 and A8 and has {len(a3_head)} columns, without {sorted(read_tv - set(a3_head))}: the tool says `arm e3: column e3_ml is not in ...` and prices the arms it finds; the session's file has A8 (the current writer, see below)")
res("e1_ml and e2_ml of A8 equal plane_ml and carve_ml (so the tool's arm e1 = plane_ml, e2 = carve_ml is the A8 arm)", "def arm_volumes" in tv_src and '"e1": _num(plane), "e2": _num(carve)' in tv_src)
res("`three_volumes.csv` is written next to the tables: `(out / \"three_volumes.csv\")` in write_readout, `out` = the score step's --out", '(out / "three_volumes.csv").open("w"' in tv_src and "TV.write_readout(validated, fetch, out," in drv_src)

# ---------------------------------------------------------------- 2 per_item_all.csv
P("\n## 2. `per_item_all.csv` (written by `eval.realsession_driver.run_scoring`: `write_csv(out / \"per_item_all.csv\", items)`)\n")
scan_log = [n for n in ast.walk(ast.parse(drv_src)) if isinstance(n, ast.FunctionDef) and n.name == "scan_log"][0]
item_keys = None
for node in ast.walk(scan_log):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append" and isinstance(node.func.value, ast.Name) and node.func.value.id == "items":
        item_keys = [k.value for k in node.args[0].keys]
req_pi = required_tuple("read_per_item", "per_item_all.csv")
read_pi = set(req_pi)
real_pi = header("/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv")
real_pi2 = header("/home/nate/data/foodseg_main/realready/sample_session2/out/results/per_item_all.csv")
P(f"- the tool reads: {sorted(read_pi)}; the driver writes (keys of the dict in scan_log, in order): {item_keys}")
res("every column the tool reads is a key of the row dict that scan_log builds and write_csv writes (fieldnames = the first row's keys)", read_pi <= set(item_keys), f"missing {sorted(read_pi - set(item_keys))}")
res("the two driver-written examples (a3/tv_rehearsal and realready/sample_session2) have exactly the keys in that order", real_pi == item_keys and real_pi2 == item_keys)
res("write_csv(out / \"per_item_all.csv\", items) is in run_scoring", 'write_csv(out / "per_item_all.csv", items)' in drv_src)
res("`pipeline` column holds the family (`frozen` / `shipped`): the tool keeps `frozen`", '"pipeline": family' in drv_src and "FAMILIES = {\"frozen\"" in drv_src)

# ---------------------------------------------------------------- 3 items.csv
P("\n## 3. `items.csv` (the sheet; `SESSION_DIR/items.csv`, the file `run_session.sh` validates and the owner fills)\n")
req_sh = set(required_tuple("read_sheet", "items sheet")) | keys_on("read_sheet", "r")
tmpl = header(f"{M}/data/real_session/sheet_template.csv")
P(f"- the tool reads: {sorted(req_sh)}")
res("every column the tool reads is in ITEM_COLUMNS of eval.realsession_sheet", req_sh <= set(SH.ITEM_COLUMNS), f"missing {sorted(req_sh - set(SH.ITEM_COLUMNS))}")
res("the template data/real_session/sheet_template.csv has every ITEM_COLUMNS column (so the owner's sheet has them)", set(SH.ITEM_COLUMNS) <= set(tmpl), f"template header {tmpl}")
res("`ITEMS=$SESSION/items.csv` in run_session.sh", "ITEMS=$SESSION/items.csv" in rs_src)
lim_main, lim_par = SH.LIMITS, par["lim"]
same = all(tuple(lim_main[k]) == tuple(lim_par[k]) for k in ("mass_g", "holder_blank_g", "water_temp_c", "kcal_per_100g")) and tuple(lim_main["reading_g"]) == tuple(lim_par["reading_g"]) \
    and lim_main["min_volume_ml"] == lim_par["min_volume_ml"] and lim_main["spread_abs_ml"] == lim_par["spread_abs_ml"] and lim_main["spread_rel"] == lim_par["spread_rel"] and lim_main["mass_drift_pct"] == lim_par["mass_drift_pct"]
res("the limits of the sheet validator (mass, reading, blank, temperature, kcal, 20 mL floor, spread, 3 % drift) equal MAIN's LIMITS", same)
P("- item-by-item agreement of PAR's `read_sheet` with MAIN's `validate_items`: see `sheet_differential.txt` (real sheets and 1890 random rows, 0 mismatches)")

# ---------------------------------------------------------------- 4 support_items.csv
P("\n## 4. A9's `support_items.csv` (`eval.realsession_support table`, written to `--out`, which the run sheet sets to `$S1/out/a9`)\n")
req_arm = set(required_tuple("read_arm_file", "arm file")) | {"order"}
a9_cols = [c for (_, c, _) in par["a9_arms"]]
sup_head = header(f"{M}/results/realsession/a9_rehearsal/support_items.csv")
items_fields = [f for f in sup_head]                                               # the committed file is the writer's output (csv.DictWriter(fieldnames=ITEM_FIELDS))
P(f"- the tool needs the keys {sorted(req_arm)} and the columns {a9_cols}; the committed rehearsal file has {len(sup_head)} columns")
res("every key and arm column of the tool is in the header of the committed A9 file", (req_arm | set(a9_cols)) <= set(sup_head), f"missing {sorted((req_arm | set(a9_cols)) - set(sup_head))}")
res("the writer: `(\"support_items.csv\", ITEM_FIELDS, items)` in write_tables, with ITEM_FIELDS ending in the e1s..e4s and err_e1s..err_e4s columns, ARMS_S = (e1..e4)", '("support_items.csv", ITEM_FIELDS, items)' in sup_src and 'ARMS_S = ("e1", "e2", "e3", "e4")' in sup_src and "*(f\"{k}s_ml\" for k in ARMS_S)" in sup_src)
res("`ORDER = \"masks-first\"` is the only order the A9 file holds (the tool joins on (order, scan_folder, item_id) and finds the masks-first rows of three_volumes.csv)", 'ORDER = "masks-first"' in sup_src)
res("the A9 `item_id` is the SHEET's item id (rec[\"item_id\"] = r[\"item_id\"] of the readout row, `pred_item_id` is the pipeline's)", '"item_id": r["item_id"]' in sup_src and '"pred_item_id": r["pred_item_id"]' in sup_src)
res("the run sheet prints `--out $S1/out/a9` for `table` (A9's folder)", "python3 -m eval.realsession_support table $A9 --out $S1/out/a9" in run_doc)

# ---------------------------------------------------------------- 5 paths
P("\n## 5. Folders\n")
res("the score step of run_session.sh passes `--out \"$OUT/results\"` and `OUT=$SESSION/out` (so `SESSION_DIR/out/results/`)", '--out "$OUT/results"' in rs_src and "[ -n \"$OUT\" ] || OUT=$SESSION/out$CHK" in rs_src)
res("three_volumes.csv exists only when the fetched folder holds `tv/` (else `THREE_VOLUMES.md` says NOT PRODUCED and the tool stops with `three_volumes.csv ... not found`)", 'if not (Path(fetch) / "tv").is_dir():' in drv_src and "NOT PRODUCED" in drv_src)
res("the run sheet names `out/results/` for the tables, the per-scan log, `per_item_all.csv` and the three-volume files", "`results/per_item_all.csv`" in run_doc and "`THREE_VOLUMES.md` and `three_volumes.csv` next to the tables" in run_doc)

# ---------------------------------------------------------------- 6 keys and values
P("\n## 6. Keys of the joins and value domains\n")
res("ARM_OF_MODE of the tool = ARM_OF_MODE of eval.realsession_threevol = the frozen family of the driver (guided FROZEN1, free SEG)", par["arm_of_mode"] == TV.ARM_OF_MODE == {"guided": "FROZEN1", "free": "SEG"} and 'FAMILIES = {"frozen": {"guided": "FROZEN1", "free": "SEG"}' in drv_src, f"{par['arm_of_mode']}")
res("the stage orders of the tool = ORDERS of threevol = ORDERS of the driver", [o[0] for o in par["orders"]] == list(TV.ORDERS) == ["automatic", "masks-first"] and 'ORDERS = (("automatic", "root"), ("masks-first", "root_m"))' in drv_src)
res("`item_id` of a three_volumes row is the SHEET's id (t[\"item_id\"] of the truth pair) and `pred_item_id` the matched PIPELINE item's id", '"item_id": t["item_id"]' in tv_src and 'pred_item_id=p.get("item_id")' in tv_src)
res("the driver gives the pipeline item's id in both places the tool joins: the matched item (`\"item_id\": it.get(\"id\")` in the results reader) and the row of per_item_all.csv (`\"item_id\": it.get(\"id\")` in scan_log)", drv_src.count('"item_id": it.get("id")') >= 2)
res("the tool joins `pred_item_id` of three_volumes.csv to `item_id` of per_item_all.csv (key: order, arm of the mode, scan folder, item id) and the sheet's `item_id` to the sheet's truth: the key line is in build_tables",
    'per_item.get((r["order"], ARM_OF_MODE.get(r.get("mode"), "FROZEN1"), r["scan_folder"], str(r["pred_item_id"])))' in tool_src and 'truth[r["item_id"]]' in tool_src)
res("the tool joins A9's file on (order, scan_folder, item_id) of the three-volume row", '(extra_vol or {}).get((r["order"], r["scan_folder"], r["item_id"]))' in tool_src)
res("`_usable` of MAIN: `scan_valid and valid_volume and status == \"ok\" and identity_ok`; the tool's rule is the same four conditions plus `item in the sheet's food items` (equivalence on all 120 combinations of the stored values, written with MAIN's writer and read by the tool's reader: rows_used_rule_check.txt)", "r[\"scan_valid\"] and r[\"valid_volume\"] and r[\"status\"] == \"ok\" and r[\"identity_ok\"]" in tv_src)
rows8 = list(csv.DictReader(open(f"{M}/results/realsession/a8_rehearsal/three_volumes.csv", newline="")))
dom = {k: sorted({r[k] for r in rows8}) for k in ("order", "mode", "scan_valid", "valid_volume", "identity_ok", "status", "gate_estimator")}
P(f"- value domains in the committed rehearsal file (8 rows): {json.dumps(dom)}; the tool's `truthy` reads True/true/1/yes/y/t; the writer's `status` strings that are not `ok` are listed in readout_rows: 'no result', 'runner error: ...', 'item not found', 'readout missing (no tv file)', 'readout error: ...', 'readout skipped: ...', 'readout missing (item id not in the tv file)', 'identity check failed: ...', 'readout row does not belong to the matched item (stock volume differs)'")
res("`gate_estimator` is `carve` or `plane closing` (the strings the tool's check compares)", '"carve" if gs["used"] else "plane closing"' in tv_src and '"plane closing"' in tool_src)

P(f"\n**Result: {'no mismatch' if not FAIL else str(len(FAIL)) + ' check(s) FAILED: ' + '; '.join(FAIL)}.**")
Path(OUT).write_text("\n".join(L) + "\n")
print("\n".join(L))
