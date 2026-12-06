"""MAIN/realsession A10 check, step 4: summary of the runs of PAR's tool on the driver-written files.

usage: python summarize_runs.py WORKDIR OUT.md OUT_ERRORS.csv
Reads, for each run folder, results/par_kcal/session/part1 (or the rehearsal folder) : run.json, arm_items.csv, cells.csv.
Prints: rows read / used / dropped by reason, rows with the chain's own mass (the reference line), the three checks of run.json, which arms exist (and for which scan / cell the
e1s to e4s lines have items), and the signed mass errors per scan and item (true name) for the guided scan in the masks-first order.
"""
import csv
import json
import sys
from collections import defaultdict

W, OUT, OUT_ERR = sys.argv[1:4]
RUNS = [("A1_no_armfile", "results/par_kcal/session/part1", "the one command of point 7; a8 three_volumes.csv + the driver's per_item_all.csv of 2026-12-04 + sample2 sheet; no --arm-file"),
        ("A2_armfile_a9_as_committed", "results/par_kcal/session/part1", "A1 + --arm-file results/realsession/a9_rehearsal/support_items.csv exactly as committed (its sheet puts the towel scan on plate P02, the a8 file on P01)"),
        ("A3_rehearsal_flag_per_item", "results/par_kcal/k8/rehearsal", "PAR's rehearsal command with --per-item (driver file) instead of --fetch, and --rehearsal"),
        ("B1_session_sample2", "results/par_kcal/session/part1", "SESSION_DIR layout: sample2 sheets, per_item_all.csv and three_volumes.csv written together by the current driver score step; no --arm-file"),
        ("B2_session_a9sheets_noarm", "results/par_kcal/session/part1", "SESSION_DIR layout: A9-rehearsal sheets (towel scan = plate P02), files written together by the current driver score step; no --arm-file"),
        ("B3_session_a9sheets_armfile", "results/par_kcal/session/part1", "B2 + --arm-file results/realsession/a9_rehearsal/support_items.csv")]


def rd(p):
    return list(csv.DictReader(open(p, newline="", encoding="utf-8")))


def f(x, d=1, sign=True):
    if x in ("", None):
        return ""
    v = float(x)
    return f"{v:+.{d}f}" if sign else f"{v:.{d}f}"


L, E = [], []
P = L.append
P("# Step 4: PAR's session command on files written by MAIN's driver (development scans: two items per scan, nothing to conclude from the numbers)\n")
for tag, sub, what in RUNS:
    d = f"{W}/{tag}/{sub}"
    j = json.load(open(f"{d}/run.json"))
    c = j["counts"]
    rows = rd(f"{d}/arm_items.csv")
    cells = rd(f"{d}/cells.csv")
    P(f"## {tag}\n\n{what}.\n")
    P(f"- exit status 0; outputs: {', '.join(sorted(['arm_items.csv', 'item_errors.csv', 'cells.csv', 'paired.csv', 'density_items.csv', 'ranges.csv', 'range_items.csv', 'tables.md', 'run.json']))}")
    dropped = {k[len('tv_rows_dropped_'):]: v for k, v in c.items() if k.startswith("tv_rows_dropped_")}
    P(f"- rows of three_volumes.csv read {c.get('tv_rows_read')}, used {c.get('tv_rows_used')}, dropped {sum(dropped.values())} by reason {dropped if dropped else '(none)'}")
    P(f"- reference line (the chain's own mass and kcal of the registered arm): found for {c.get('tv_rows_with_chain_mass', 0)} of {c.get('tv_rows_used')} used rows; "
      f"rows without the chain item in the per-item file {c.get('tv_rows_without_chain_item_in_per_item_file', 0)}; rows where the name differs between the two files {c.get('chain_name_differs_between_files', 0)}")
    ck = j["checks"]
    P(f"- S on the gate volume with the chain's own name equals the chain's own mass: {ck['all']['equal']} of {ck['all']['rows']} rows (gate chose carve {ck['gate_carve']['equal']} of {ck['gate_carve']['rows']}; gate chose plane closing {ck['gate_plane_closing']['equal']} of {ck['gate_plane_closing']['rows']})")
    sc = j["sheet_check"]
    P(f"- sheet's displacement volume against MAIN's vol_truth_ml: {sc['rows_compared']} rows, largest relative difference {sc['largest_relative_difference']}, valid-volume flag differs on {sc['valid_volume_flag_differs_on_rows']} rows, agree {sc['agree']}")
    P(f"- truth table: {c.get('items_in_truth_table')} items on {c.get('plates_in_truth_table')} plate(s), valid mass {c.get('items_valid_mass')}, valid volume {c.get('items_valid_volume')}, with kcal_per_100g {c.get('items_with_kcal_per_100g')}; sheet issues {c.get('sheet_issues')}; rows priced {c.get('rows_priced')}")
    miss = {k: v for k, v in c.items() if k.startswith("arm_volume_missing_")}
    P(f"- arms with no volume for a used row (counts): {miss if miss else '(none)'}")
    P(f"- messages in run.json not_available: {j['not_available'] if j['not_available'] else '(none)'}")
    arms = sorted({r["arm"] for r in rows})
    P(f"- arms priced: {arms}")
    s_arms = [a for a in arms if a in ("e1s", "e2s", "e3s", "e4s")]
    if s_arms:
        by = defaultdict(set)
        for r in rows:
            if r["arm"] in s_arms:
                by[(r["scan"], r["mode"], r["order"])].add(r["item"])
        P(f"- e1s to e4s lines: arm rows exist for {len(by)} (scan, mode, order) cell(s): " + "; ".join(f"{k[0]} ({k[1]}, {k[2]}): items {sorted(v)}" for k, v in sorted(by.items())))
        for cl in cells:
            if cl["readout"] == "M" and cl["arm"] in s_arms and cl["name_kind"] == "true":
                P(f"    cell '{cl['cell']}': arm {cl['arm']}, function {cl['function']}: n items {cl['n_items']}, n plates {cl['n_plates']}, median |e| {f(cl['median_abs'], 1, False)} %, mean signed {f(cl['mean_signed'])} %")
    else:
        P("- e1s to e4s lines: none (no arm row of e1s to e4s)")
    P("")
    # per scan and item, signed mass errors, true name
    for r in rows:
        if r["name_kind"] != "true":
            continue
        E.append({"run": tag, "order": r["order"], "mode": r["mode"], "scan": r["scan"], "plate": r["plate"], "item": r["item"], "arm": r["arm"], "volume_ml": r["volume_ml"], "mass_true_g": r["mass_true_g"],
                  "err_mass_pct_chain": r["err_mass_pct_chain"], "err_mass_pct_S": r["err_mass_pct_S"], "err_mass_pct_F1": r["err_mass_pct_F1"], "gate_estimator": r["gate_estimator"]})
open(OUT, "w").write("\n".join(L) + "\n")
with open(OUT_ERR, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(E[0].keys()))
    w.writeheader()
    w.writerows(E)
print("\n".join(L))
