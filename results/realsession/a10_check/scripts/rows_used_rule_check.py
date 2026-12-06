"""MAIN/realsession A10 check: the tool's "rows used" rule against MAIN's own `_usable` (eval.realsession_threevol), on every combination of the stored values.

usage (PYTHONPATH = PAR's clean copy and its pipeline folder): python rows_used_rule_check.py MAIN_WORKTREE OUT.txt

The rows are written with MAIN's writer (csv.DictWriter, fieldnames = ROW_FIELDS: True / False / empty cells as Python writes them) and read back by the tool's own reader,
then `build_tables` counts the rows it uses; MAIN's `_usable` is applied to the same rows with their Python values.
"""
import csv
import importlib.util
import itertools
import sys
import tempfile
from collections import Counter
from pathlib import Path

M, OUT = sys.argv[1:3]
spec = importlib.util.spec_from_file_location("main_threevol", f"{M}/pipeline/eval/realsession_threevol.py")
TV = importlib.util.module_from_spec(spec)
sys.modules["main_threevol"] = TV
spec.loader.exec_module(TV)
from eval import par_kcal_session as PK  # noqa: E402

STATUS = ["ok", "no result", "item not found", "runner error: x", "readout missing (no tv file)", "readout skipped: y", "readout error: z",
          "readout missing (item id not in the tv file)", "identity check failed: w", "readout row does not belong to the matched item (stock volume differs)"]
rows = []
for k, (sv, st, idok, vv) in enumerate(itertools.product((True, False), STATUS, (True, False, None), (True, False))):
    r = {f: None for f in TV.ROW_FIELDS}
    r.update(order="masks-first", scan_folder=f"S{k:03d}", plate_id="P01", mode="guided", repeat=1, scan_valid=sv, item_id="P01a", food_name="kiwi", shape_class="round", vol_truth_ml=90.5,
            valid_volume=vv, pred_name="mango", pred_item_id=1, stock_ml=100.0, carve_ml=100.0, plane_ml=95.0, e3_ml=97.0, e4_ml=98.0, gate_estimator="carve", identity_ok=idok, status=st)
    rows.append(r)
n_combo = len(rows)
for k in range(3):                                          # rows of an item that is not a food item of the sheet (a calibration object): every other field makes the row usable
    r = dict(rows[0])
    r.update(scan_folder=f"X{k}", item_id="C01a", scan_valid=True, valid_volume=True, identity_ok=True, status="ok")
    rows.append(r)
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "three_volumes.csv"
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TV.ROW_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    head, tv_rows = PK.read_csv_rows(p, ("order", "scan_folder"), "three_volumes.csv")
counts = Counter()
arms = [(a, c, t) for a, c, t in PK.DEFAULT_ARMS]
out = PK.build_tables(tv_rows, {"P01a": {"food_name": "kiwi"}}, None, arms, counts)
used_tool = sorted({r["scan"] for r in out})
used_main = sorted(r["scan_folder"] for r in TV._usable([r for r in rows if r["item_id"] == "P01a"], "masks-first"))
dropped = {k: v for k, v in counts.items() if k.startswith("tv_rows_dropped_")}
L = [f"rows built: {len(rows)} ({n_combo} combinations of scan_valid x status x identity_ok x valid_volume, 10 statuses of readout_rows, plus 3 rows of an item that is not in the sheet's food items)",
     f"tool: read {counts['tv_rows_read']}, used {counts['tv_rows_used']}, dropped {sum(dropped.values())} by reason {dict(sorted(dropped.items()))}",
     f"MAIN's _usable on the food rows: {len(used_main)} rows used",
     f"tool's used rows = MAIN's usable rows: {used_tool == used_main}",
     f"every row has exactly one fate (used + dropped = read): {counts['tv_rows_used'] + sum(dropped.values()) == counts['tv_rows_read']}",
     f"arm rows written per used row (5 arms x 2 name kinds = 10): {len(out) / max(1, counts['tv_rows_used']):.1f}"]
ok = used_tool == used_main and counts["tv_rows_used"] + sum(dropped.values()) == counts["tv_rows_read"] and len(used_main) == 1
L.append(f"RESULT: {'PASS: the tool uses exactly the rows MAIN counts as usable (' + str(len(used_main)) + ' of ' + str(n_combo) + ' combinations: scan valid, status ok, identity ok, valid volume), and counts every other row by one reason' if ok else 'FAIL'}")
Path(OUT).write_text("\n".join(L) + "\n")
print("\n".join(L))
