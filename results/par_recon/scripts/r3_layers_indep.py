"""r3_layers_indep: the independent check of R3L, the per-item layer table of track PAR/recon stage 3 (results/par_recon/r3/layers_items.csv and layers_summary.md).

Standard library only (json, csv, os, math, re, statistics, hashlib, argparse, sys).  It does not import r3_layers.py and shares no function with it: it re-reads the cell files and MAIN's rows from the brief's
definitions and takes another arithmetic route (areas in cm^2 and volumes in mL, a layer in mm = 10 x dV[mL] / A[cm^2]; r3_layers.py works in m, m^2 and m^3).  Run it isolated:

    bash run_rc.sh scripti results/par_recon/scripts/r3_layers_indep.py [--items CSV] [--summary MD] [--cells DIR] [--rows CSV] [--cell scene:sensor:masks:rung ...]

Checks (each counted; the report is printed to stdout, exit code 0 only when every check passes; the clock is in no line):
  1. every cell used exactly once: 276 cell files, 276 distinct (scene, sensor, masks, rung) keys = scenes x 6 cell types; the table has one row for each of the 230 other cells, the v3b cells of rung NP (copies of the
     ip cells: blocks scan, oracle_true, fusion and views identical) are counted once through their ip cell; the header is the brief's list of columns in the brief's order; 46 rows per group.
  2. MAIN's rows: true_vol_ml, v_carve, v_plane, v_env (and hidden_ml, category) constant within a cell's rows, for the 276 cells.
  3. the identity dh_mm + dA_part_mm = t_scan_minus_true_a from the table's own values, largest difference.
  4. two named cells recomputed from the cell files and the rows file alone, every column equal within 1e-9 (default: s998035 v3b sam B, the cell with the smallest footprint ratio, and s998003 ip=v3b gt NP, the
     smallest rung-NP item); and, in addition, all 230 rows.
  5. the tables (a), (b), (c), (d) of the summary recomputed from the table with `statistics` and compared with the printed numbers at their printed precision; the sha256 of the inputs printed in the summary.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import statistics
import sys

TOL = 1.0e-9
HERE = os.path.dirname(os.path.abspath(__file__))
WORKTREE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_ITEMS = os.path.join(WORKTREE, "results", "par_recon", "r3", "layers_items.csv")
DEFAULT_SUMMARY = os.path.join(WORKTREE, "results", "par_recon", "r3", "layers_summary.md")
DEFAULT_CELLS = "/home/nate/data/foodseg_par/recon/r3/cells"
DEFAULT_ROWS = "/home/nate/data/foodseg_par/recon/r3/item_rows_505ec6de.csv"
DEFAULT_CELL_ARGS = ("s998035:v3b:sam:B", "s998003:ip=v3b:gt:NP")

TYPES = (("ip", "gt", "B"), ("v3b", "gt", "B"), ("ip", "gt", "NP"), ("v3b", "gt", "NP"), ("ip", "sam", "B"), ("v3b", "sam", "B"))
COLUMNS = ["scene", "category", "sensor", "rung", "masks", "true_vol_ml", "n_P",
           "A_scan_cm2", "A_true_cm2", "A_ratio", "L_scan_mm", "W_scan_mm", "h99_scan_mm", "L_true_mm", "W_true_mm", "h99_true_mm",
           "t_carve", "t_plane", "t_envmain", "t_hidden",
           "t_env_scan", "t_env_true_a", "t_env_true_b", "t_scan_minus_true_a", "t_scan_minus_true_b",
           "t_env_scan_max", "t_scan_minus_true_a_max", "t_scan_minus_true_b_max", "t_env_scan_mean", "t_scan_minus_true_a_mean", "t_scan_minus_true_b_mean",
           "dh_mm", "dA_part_mm", "t_pf0_minus_pf1"]
TEXT_COLUMNS = ("scene", "category", "sensor", "rung", "masks")
GROUPS = [("B", "ip", "gt"), ("B", "v3b", "gt"), ("NP", "ip=v3b", "gt"), ("B", "ip", "sam"), ("B", "v3b", "sam")]
BAND_EDGES = [(0.0, 10.0), (10.0, 20.0), (20.0, 40.0), (40.0, 80.0), (80.0, float("inf"))]
BAND_TEXT = ["below 10 mL", "10 to 20 mL", "20 to 40 mL", "40 to 80 mL", "80 mL and above"]
SUMMARY_VARS = [c for c in COLUMNS if c.startswith("t_")] + ["A_ratio", "dh_mm", "dA_part_mm"]
ROW_FIELDS = ("true_vol_ml", "v_carve", "v_plane", "v_env", "hidden_ml", "category")
HEX = re.compile(r"[0-9a-f]{64}")
QUAD = re.compile(r"^\s*(-?\d+\.\d+) \[(-?\d+\.\d+), (-?\d+\.\d+)\]")


# ------------------------------------------------------------------------------------------------------------------------------ the inputs, read again
def read_cell_files(cells_dir: str) -> tuple:
    """({key: [cell, ...]}, [(relative name, sha256, key)])."""
    cells, files = {}, []
    for sub in sorted(os.listdir(cells_dir)):
        full = os.path.join(cells_dir, sub)
        if sub.startswith("_") or not os.path.isdir(full):
            continue
        for name in sorted(os.listdir(full)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(full, name), "rb") as fh:
                raw = fh.read()
            cell = json.loads(raw)
            c = cell["cell"]
            key = (c["scene"], c["sensor"], c["masks"], c["rung"])
            cells.setdefault(key, []).append(cell)
            files.append((sub + "/" + name, hashlib.sha256(raw).hexdigest(), key))
    return cells, files


def read_rows_file(path: str) -> tuple:
    """({key: {"n": rows, "vals": {field: set of strings}}}, number of data rows, sha256)."""
    by, n = {}, 0
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            n += 1
            key = (r["scene"], r["sensor"], r["masks"], r["rung"])
            d = by.setdefault(key, {"n": 0, "vals": {f: set() for f in ROW_FIELDS}})
            d["n"] += 1
            for f in ROW_FIELDS:
                d["vals"][f].add(r[f])
    with open(path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    return by, n, sha


def read_table(path: str) -> tuple:
    with open(path, newline="") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        body = [dict(zip(header, line)) for line in rd]
    return header, body


# ------------------------------------------------------------------------------------------------------------------------------ the recomputation of a row (cm^2, mL, mm)
def recompute(cell: dict, row_vals: dict, sensor_label: str) -> dict:
    """The row of one cell from the brief's definitions.  Areas in cm^2, volumes in mL, a layer = 10 x mL / cm^2 (mm)."""
    def ml(v_m3):
        return v_m3 * 1.0e6

    def cm2(a_m2):
        return a_m2 * 1.0e4

    def mm(x_m):
        return x_m * 1.0e3

    def layer(dv_ml, a_cm2):
        return 10.0 * dv_ml / a_cm2

    sc, tr = cell["scan"], cell["oracle_true"]["stats"]
    A_s, A_t = cm2(sc["bmax_2"]["A"]), cm2(tr["a"]["A"])
    V_s, V_smax, V_smean = ml(sc["bmax_2"]["V_env"]), ml(sc["max_2"]["V_env"]), ml(sc["mean_2"]["V_env"])
    V_a, V_b = ml(tr["a"]["V_env"]), ml(tr["b"]["V_env"])
    true = float(row_vals["true_vol_ml"])
    out = dict(scene=cell["cell"]["scene"], category=row_vals["category"], sensor=sensor_label, rung=cell["cell"]["rung"], masks=cell["cell"]["masks"],
               true_vol_ml=true, n_P=float(cell["cell"]["n_P"]),
               A_scan_cm2=A_s, A_true_cm2=A_t, A_ratio=A_s / A_t,
               L_scan_mm=mm(sc["bmax_2"]["L"]), W_scan_mm=mm(sc["bmax_2"]["W"]), h99_scan_mm=mm(sc["bmax_2"]["h99"]),
               L_true_mm=mm(tr["a"]["L"]), W_true_mm=mm(tr["a"]["W"]), h99_true_mm=mm(tr["a"]["h99"]),
               t_carve=layer(float(row_vals["v_carve"]) - true, A_s), t_plane=layer(float(row_vals["v_plane"]) - true, A_s),
               t_envmain=layer(float(row_vals["v_env"]) - true, A_s), t_hidden=layer(float(row_vals["hidden_ml"]), A_s),
               t_env_scan=layer(V_s - true, A_s), t_env_true_a=layer(V_a - true, A_t), t_env_true_b=layer(V_b - true, A_t),
               t_scan_minus_true_a=layer(V_s - V_a, A_s), t_scan_minus_true_b=layer(V_s - V_b, A_s),
               t_env_scan_max=layer(V_smax - true, A_s), t_scan_minus_true_a_max=layer(V_smax - V_a, A_s), t_scan_minus_true_b_max=layer(V_smax - V_b, A_s),
               t_env_scan_mean=layer(V_smean - true, A_s), t_scan_minus_true_a_mean=layer(V_smean - V_a, A_s), t_scan_minus_true_b_mean=layer(V_smean - V_b, A_s),
               dh_mm=10.0 * (V_s / A_s - V_a / A_t),
               dA_part_mm=10.0 * (A_s - A_t) * (V_a / A_t) / A_s,
               t_pf0_minus_pf1=layer(float(cell["fusion"]["PF0"]["ml"]) - float(cell["fusion"]["PF1"]["v1_ml"]), A_s))
    return out


def cell_key_of_row(scene: str, sensor: str, masks: str, rung: str) -> tuple:
    return (scene, "ip" if sensor == "ip=v3b" else sensor, masks, rung)


def compare_row(csv_row: dict, mine: dict) -> tuple:
    """(largest absolute difference over the numeric columns, [text columns that differ])."""
    worst, bad = 0.0, []
    for col in COLUMNS:
        if col in TEXT_COLUMNS:
            if csv_row[col] != mine[col]:
                bad.append(col)
        else:
            worst = max(worst, abs(float(csv_row[col]) - float(mine[col])))
    return worst, bad


# ------------------------------------------------------------------------------------------------------------------------------ the statistics of the summary, again
def quartiles(xs: list) -> tuple:
    """(median, Q1, Q3): the stdlib's 'inclusive' quantiles (linear interpolation between the closest ranks)."""
    xs = sorted(x for x in xs if math.isfinite(x))
    if len(xs) == 1:
        return xs[0], xs[0], xs[0]
    q1, med, q3 = statistics.quantiles(xs, n=4, method="inclusive")
    return med, q1, q3


def avg_ranks(xs: list) -> list:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def rho_spearman(xs: list, ys: list) -> float:
    return statistics.correlation(avg_ranks(xs), avg_ranks(ys))


def printed_decimals(var: str) -> int:
    return 3 if var == "A_ratio" else 2


def table_lines(lines: list, start_prefix: str) -> list:
    """The pipe-table that follows the first line starting with start_prefix: [[cell strings], ...] including the header, without the separator row."""
    out, i = [], 0
    while i < len(lines) and not lines[i].startswith(start_prefix):
        i += 1
    if i == len(lines):
        return []
    i += 1
    while i < len(lines) and not lines[i].startswith("|"):
        i += 1
    while i < len(lines) and lines[i].startswith("|"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if not all(set(c) <= set("-") for c in cells):
            out.append(cells)
        i += 1
    return out


class Tally:
    def __init__(self):
        self.n = 0
        self.worst = 0.0
        self.problems = []

    def quad(self, label: str, printed: str, values: list, nd: int):
        """Compare "med [Q1, Q3]" with the recomputed numbers; the ratio of the deviation to half a unit of the last printed digit must stay within 1."""
        m = QUAD.match(printed)
        if m is None:
            self.problems.append(f"{label}: cannot read '{printed}'")
            return
        want = quartiles(values)
        for got, exp in zip((float(m.group(1)), float(m.group(2)), float(m.group(3))), want):
            self.n += 1
            ratio = abs(got - exp) / (0.5 * 10.0 ** (-nd))
            self.worst = max(self.worst, ratio)
            if ratio > 1.0 + 1e-6:
                self.problems.append(f"{label}: printed {got} against {exp:.6f}")

    def one(self, label: str, got: float, exp: float, nd: int):
        self.n += 1
        ratio = abs(got - exp) / (0.5 * 10.0 ** (-nd))
        self.worst = max(self.worst, ratio)
        if ratio > 1.0 + 1e-6:
            self.problems.append(f"{label}: printed {got} against {exp:.6f}")


def check_summary(summary_text: str, body: list, sha_expected: dict) -> tuple:
    """(lines of the report, number of problems)."""
    lines = summary_text.split("\n")
    num = lambda r, c: float(r[c])  # noqa: E731
    rows_by_group = {g: [r for r in body if (r["rung"], r["sensor"], r["masks"]) == g] for g in GROUPS}
    tally = Tally()
    # (a)
    t = table_lines(lines, "## (a)")
    hdr = t[0][1:]
    for lab, g in zip(hdr, GROUPS):
        if not lab.startswith("/".join(g) + f" (n={len(rows_by_group[g])})"):
            tally.problems.append(f"(a) header {lab}")
    rows_a = {r[0]: r[1:] for r in t[1:]}
    if list(rows_a) != SUMMARY_VARS:
        tally.problems.append("(a) variables or their order differ")
    for var in SUMMARY_VARS:
        for cellstr, g in zip(rows_a.get(var, []), GROUPS):
            tally.quad(f"(a) {var} {g}", cellstr, [num(r, var) for r in rows_by_group[g]], printed_decimals(var))
    n_a = tally.n
    # (b)
    for g in GROUPS:
        t = table_lines(lines, "### (b) " + "/".join(g))
        hdr = t[0][1:]
        bands = [[r for r in rows_by_group[g] if lo <= num(r, "true_vol_ml") < hi] for lo, hi in BAND_EDGES]
        for lab, bt, bl in zip(hdr, BAND_TEXT, bands):
            expect = f"{bt} (n={len(bl)}{', few' if len(bl) < 4 else ''})"
            if lab != expect:
                tally.problems.append(f"(b) {g} header '{lab}' against '{expect}'")
        rb = {r[0]: r[1:] for r in t[1:]}
        for var in SUMMARY_VARS:
            for cellstr, bl in zip(rb.get(var, []), bands):
                tally.quad(f"(b) {var} {g}", cellstr, [num(r, var) for r in bl], printed_decimals(var))
    n_b = tally.n - n_a
    # (c)
    t = table_lines(lines, "## (c)")
    b_rows = {r["scene"]: r for r in rows_by_group[GROUPS[0]]}
    np_rows = {r["scene"]: r for r in rows_by_group[GROUPS[2]]}
    scenes = sorted(set(b_rows) & set(np_rows))
    for r in t[1:]:
        var = r[0].split()[0]
        diffs = [float(b_rows[s][var]) - float(np_rows[s][var]) for s in scenes]
        tally.quad(f"(c) {var}", r[1], diffs, printed_decimals(var))
        if int(r[2]) != len(diffs):
            tally.problems.append(f"(c) {var} n {r[2]}")
    if [r[0].split()[0] for r in t[1:]] != ["t_carve", "t_plane", "t_env_scan", "A_ratio"]:
        tally.problems.append("(c) variables differ")
    n_c = tally.n - n_a - n_b
    # (d)
    t = table_lines(lines, "## (d)")
    for r in t[1:]:
        g = tuple(r[0].split("/"))
        gg = rows_by_group[g]
        x = [2.0 * (float(q["L_scan_mm"]) + float(q["W_scan_mm"])) / float(q["A_scan_cm2"]) for q in gg]
        if int(r[1]) != len(gg):
            tally.problems.append(f"(d) n {r[1]}")
        for cellstr, var in zip(r[2:], ("t_plane", "t_carve", "dA_part_mm")):
            tally.one(f"(d) {var} {g}", float(cellstr), rho_spearman([float(q[var]) for q in gg], x), 3)
    if [tuple(r[0].split("/")) for r in t[1:]] != GROUPS[:3]:
        tally.problems.append("(d) groups differ")
    n_d = tally.n - n_a - n_b - n_c
    # the sha256 printed in the summary
    found = {}
    for ln in lines:
        for label, key in (("MAIN's item rows", "rows"), ("cell files:", "cells"), ("the table `layers_items.csv`", "items")):
            if ln.startswith("- " + label):
                hexes = HEX.findall(ln)
                found[key] = hexes[-1] if hexes else None
    sha_ok = all(found.get(k) == v for k, v in sha_expected.items())
    if not sha_ok:
        tally.problems.append(f"sha256 in the summary: {found} against {sha_expected}")
    rep = [f"numbers recomputed with `statistics` from the table: (a) {n_a}, (b) {n_b}, (c) {n_c}, (d) {n_d}",
           f"largest deviation from the printed value {tally.worst:.4f} of half a unit of the last printed digit (limit 1)",
           f"sha256 of the rows file, digest of the cell files and sha256 of the table printed in the summary equal the recomputed ones: {'yes' if sha_ok else 'NO'}"]
    return rep, len(tally.problems), tally.problems


# ------------------------------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--items", default=DEFAULT_ITEMS)
    ap.add_argument("--summary", default=DEFAULT_SUMMARY)
    ap.add_argument("--cells", default=DEFAULT_CELLS)
    ap.add_argument("--rows", default=DEFAULT_ROWS)
    ap.add_argument("--cell", action="append", default=None, help="scene:sensor:masks:rung of the table (sensor `ip=v3b` at rung NP); twice by default")
    args = ap.parse_args(argv)
    named = args.cell or list(DEFAULT_CELL_ARGS)
    report, problems = [], []

    cells, files = read_cell_files(args.cells)
    rows_by, n_rows_file, rows_sha = read_rows_file(args.rows)
    header, body = read_table(args.items)

    # 1. every cell used exactly once
    scenes = sorted({k[0] for k in cells})
    expected = {(s,) + t for s in scenes for t in TYPES}
    ok1 = (len(files) == 276 and len(cells) == 276 and all(len(v) == 1 for v in cells.values()) and set(cells) == expected and len(scenes) == 46)
    used = {}
    for r in body:
        k = cell_key_of_row(r["scene"], r["sensor"], r["masks"], r["rung"])
        used[k] = used.get(k, 0) + 1
    n_copy_ok = 0
    for r in body:
        if r["sensor"] == "ip=v3b":
            twin = (r["scene"], "v3b", r["masks"], r["rung"])
            ip = cell_key_of_row(r["scene"], "ip=v3b", r["masks"], r["rung"])
            same = all(json.dumps(cells[ip][0][b], sort_keys=True) == json.dumps(cells[twin][0][b], sort_keys=True) for b in ("scan", "oracle_true", "fusion", "views"))
            n_copy_ok += 1 if same else 0
            used[twin] = used.get(twin, 0) + 1
    ok1 = ok1 and all(v == 1 for v in used.values()) and set(used) == set(cells) and len(body) == 230 and n_copy_ok == 46
    no_np_rows = not any(r["rung"] == "NP" and r["sensor"] in ("ip", "v3b") for r in body)
    per_group_ok = all(sum(1 for r in body if (r["rung"], r["sensor"], r["masks"]) == g) == 46 for g in GROUPS) and sum(1 for r in body if r["sensor"] == "ip=v3b") == 46
    ok1 = ok1 and no_np_rows and per_group_ok and header == COLUMNS
    report.append(f"1. every cell used exactly once: {'ok' if ok1 else 'FAILED'}")
    report.append(f"   {len(files)} cell files, {len(cells)} distinct (scene, sensor, masks, rung) keys = {len(scenes)} scenes x 6 cell types; {len(body)} table rows")
    report.append(f"   {n_copy_ok} v3b cells of rung NP identical to their ip cells in scan, oracle_true, fusion and views, counted once through the ip cell; no ip or v3b row at rung NP: {'yes' if no_np_rows else 'NO'}")
    report.append(f"   {len(used)} cells reached by a row or by a copy, each exactly once; header = the brief's {len(COLUMNS)} columns in its order: {'yes' if header == COLUMNS else 'NO'}; 46 rows in each of the 5 groups: {'yes' if per_group_ok else 'NO'}")
    if not ok1:
        problems.append("check 1")

    # 2. MAIN's rows constant within a cell
    nonconst, n_rows_used = [], 0
    for k in sorted(cells):
        d = rows_by[k]
        n_rows_used += d["n"]
        for f in ROW_FIELDS:
            if len(d["vals"][f]) != 1:
                nonconst.append((k, f))
            elif f != "category" and len({float(x) for x in d["vals"][f]}) != 1:
                nonconst.append((k, f))
    ok2 = not nonconst
    report.append(f"2. true_vol_ml, v_carve, v_plane, v_env, hidden_ml and category constant within a cell's rows of the rows file: {'ok' if ok2 else 'FAILED'}")
    report.append(f"   {len(cells) - len({k for k, _ in nonconst})} of {len(cells)} cells constant, {n_rows_used} rows examined")
    if not ok2:
        problems.append("check 2")

    # 3. the identity from the table's own values
    diffs = [abs(float(r["dh_mm"]) + float(r["dA_part_mm"]) - float(r["t_scan_minus_true_a"])) for r in body]
    ok3 = max(diffs) <= TOL
    report.append(f"3. dh_mm + dA_part_mm = t_scan_minus_true_a from the table's own values: {'ok' if ok3 else 'FAILED'}")
    report.append(f"   largest absolute difference over {len(body)} rows {max(diffs):.3e} mm (limit 1e-9 mm)")
    if not ok3:
        problems.append("check 3")

    # 4. recomputation
    table_by_key = {(r["scene"], r["sensor"], r["masks"], r["rung"]): r for r in body}
    named_txt, ok4 = [], True
    for spec in named:
        scene, sensor, masks, rung = spec.split(":")
        k = cell_key_of_row(scene, sensor, masks, rung)
        row_vals = {f: next(iter(rows_by[k]["vals"][f])) for f in ROW_FIELDS}
        mine = recompute(cells[k][0], row_vals, sensor)
        worst, bad = compare_row(table_by_key[(scene, sensor, masks, rung)], mine)
        ok4 = ok4 and worst <= TOL and not bad
        named_txt.append(f"{scene} {sensor} {masks} {rung}: {len(COLUMNS)} columns, largest |difference| {worst:.2e}" + (f", text columns differing {bad}" if bad else ""))
    worst_all, bad_all = 0.0, 0
    for r in body:
        k = cell_key_of_row(r["scene"], r["sensor"], r["masks"], r["rung"])
        row_vals = {f: next(iter(rows_by[k]["vals"][f])) for f in ROW_FIELDS}
        w, bad = compare_row(r, recompute(cells[k][0], row_vals, r["sensor"]))
        worst_all = max(worst_all, w)
        bad_all += len(bad)
    ok4 = ok4 and worst_all <= TOL and bad_all == 0
    report.append(f"4. recomputation from the cell files and the rows file by this script alone (standard library, cm^2 and mL route): {'ok' if ok4 else 'FAILED'}")
    report.extend("   cell " + t for t in named_txt)
    report.append(f"   in addition all {len(body)} rows: largest |difference| {worst_all:.2e}; limit 1e-9 (absolute, in the unit of the column)")
    if not ok4:
        problems.append("check 4")

    # 5. the summary
    with open(args.summary) as fh:
        text = fh.read()
    with open(args.items, "rb") as fh:
        items_sha = hashlib.sha256(fh.read()).hexdigest()
    digest = hashlib.sha256("\n".join(f"{rel} {h}" for rel, h, _ in sorted(files)).encode()).hexdigest()
    rep5, n_prob5, probs5 = check_summary(text, body, {"rows": rows_sha, "cells": digest, "items": items_sha})
    report.append(f"5. summary tables (a) to (d) and the printed sha256, recomputed from the table and the input files: {'ok' if n_prob5 == 0 else 'FAILED'}")
    report.extend("   " + ln for ln in rep5)
    for p in probs5[:10]:
        report.append("   " + p)
    if n_prob5:
        problems.append("check 5")

    report.append("RESULT: " + ("all checks passed" if not problems else "FAILED: " + ", ".join(problems)))
    print("\n".join(report))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
