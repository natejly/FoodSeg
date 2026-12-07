"""r3_layers: R3L of track PAR/recon, stage 3 (a descriptive side table asked for by the other session, MAIN): the per-item LAYER table on the 46 EASY-single DEV items.

Reads the 276 finished cell files of stage 3's per-cell run (`cells/<celltag>/<scene>.json`: the statistics of the scan's upper envelope and, in `oracle_true`, of the true shape through the same envelope operator)
and MAIN's item rows (the true volume and MAIN's carve, plane and envelope volumes, the only file with a truth column), and writes

    layers_items.csv     ONE row per cell: 46 scenes x (gt masks at rung B for ip and v3b, sam masks at rung B for ip and v3b, gt masks at rung NP once, sensor column `ip=v3b`) = 230 rows
    layers_summary.md    what it is, the inputs with sha256, the definitions of the columns, the checks, and the tables (a) to (d): medians with quartiles and n; no interpretation

A LAYER is a volume difference divided by an area, in millimetres: t[mm] = 1000 x dV[m^3] / A[m^2] = 10 x dV[mL] / A[cm^2] (the cell files are in m, m^2, m^3; MAIN's rows are in mL).

    python r3_layers.py [--cells DIR] [--rows CSV] [--out-csv PATH] [--out-md PATH] [--indep-report TXT]

Descriptive: it feeds no arm, no fit and no choice of the track.  The rows file is read, never copied or committed.  Deterministic (no clock, no set order, no random numbers in any output).  numpy only for the
medians, quartiles (linear interpolation, numpy's default) and the Spearman correlation (average ranks); everything else is the standard library.  `r3_layers_indep.py` (standard library only) re-derives the rows
and the table from the files without importing this module.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CELLS = "/home/nate/data/foodseg_par/recon/r3/cells"
DEFAULT_ROWS = "/home/nate/data/foodseg_par/recon/r3/item_rows_505ec6de.csv"
DEFAULT_CSV = ROOT / "results" / "par_recon" / "r3" / "layers_items.csv"
DEFAULT_MD = ROOT / "results" / "par_recon" / "r3" / "layers_summary.md"

ML_TO_M3 = 1.0e-6
M_TO_MM = 1.0e3
M2_TO_CM2 = 1.0e4
NP_SENSOR = "ip=v3b"                       # rung NP: the v3b cell is a copy of the ip cell; one row, this label
EXPECTED_CELLS = 276
EXPECTED_SCENES = 46
CELL_TYPES = (("ip", "gt", "B"), ("v3b", "gt", "B"), ("ip", "gt", "NP"), ("v3b", "gt", "NP"), ("ip", "sam", "B"), ("v3b", "sam", "B"))     # (sensor, masks, rung) of the 276 cells = 46 x 6
ROW_FIELDS = ("true_vol_ml", "v_carve", "v_plane", "v_env", "hidden_ml")                       # repeated on every row of a cell: taken once per cell
ROW_CHECKED = ROW_FIELDS + ("v_stock", "category", "celltag")                                  # all of them must be constant within a cell's rows
NP_SAME = ROW_FIELDS + ("v_stock", "category")                                                 # the ip and the v3b cell of rung NP must carry the same values of these (their celltags differ)
COPY_BLOCKS = ("scan", "oracle_true", "fusion", "views")                                       # blocks of the NP copy that must equal the ip cell's
GROUPS = (("B", "ip", "gt"), ("B", "v3b", "gt"), ("NP", NP_SENSOR, "gt"), ("B", "ip", "sam"), ("B", "v3b", "sam"))           # (rung, sensor, masks): rung x sensor x masks of table (a)
GROUP_GT = GROUPS[:3]
BANDS = ((0.0, 10.0, "below 10 mL"), (10.0, 20.0, "10 to 20 mL"), (20.0, 40.0, "20 to 40 mL"), (40.0, 80.0, "40 to 80 mL"), (80.0, math.inf, "80 mL and above"))   # lo <= true volume < hi
FEW = 4                                                                                        # a band with fewer items is marked "few"
ID_COLUMNS = ("scene", "category", "sensor", "rung", "masks")
COLUMNS = ID_COLUMNS + ("true_vol_ml", "n_P",
                        "A_scan_cm2", "A_true_cm2", "A_ratio", "L_scan_mm", "W_scan_mm", "h99_scan_mm", "L_true_mm", "W_true_mm", "h99_true_mm",
                        "t_carve", "t_plane", "t_envmain", "t_hidden",
                        "t_env_scan", "t_env_true_a", "t_env_true_b", "t_scan_minus_true_a", "t_scan_minus_true_b",
                        "t_env_scan_max", "t_scan_minus_true_a_max", "t_scan_minus_true_b_max",
                        "t_env_scan_mean", "t_scan_minus_true_a_mean", "t_scan_minus_true_b_mean",
                        "dh_mm", "dA_part_mm", "t_pf0_minus_pf1")
SUMMARY_VARS = tuple(c for c in COLUMNS if c.startswith("t_")) + ("A_ratio", "dh_mm", "dA_part_mm")
PAIRED_VARS = ("t_carve", "t_plane", "t_env_scan", "A_ratio")                                  # table (c)
SPEARMAN_VARS = ("t_plane", "t_carve", "dA_part_mm")                                           # table (d)
IDENTITY_TOL_MM = 1.0e-9


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def layer_mm(dv_m3: float, area_m2: float) -> float:
    """A layer in mm: a volume difference (m^3) over an area (m^2)."""
    return dv_m3 / area_m2 * M_TO_MM


def fnum(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


# ------------------------------------------------------------------------------------------------------------------------------ inputs
def load_cells(cells_dir) -> tuple:
    """({(scene, sensor, masks, rung): cell}, [(relative path, sha256)]); a key found twice raises.  Directories whose name starts with `_` are skipped."""
    root = Path(cells_dir)
    cells, hashes = {}, []
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_")):
        for path in sorted(sub.glob("*.json")):
            cell = json.loads(path.read_text())
            c = cell["cell"]
            key = (str(c["scene"]), str(c["sensor"]), str(c["masks"]), str(c["rung"]))
            if key in cells:
                raise ValueError(f"two cell files for {key}")
            cells[key] = cell
            hashes.append((f"{sub.name}/{path.name}", sha256_file(path)))
    return cells, hashes


def load_rows(rows_csv) -> tuple:
    """(per-cell info {(scene, sensor, masks, rung): {...}}, number of data rows).  The repeated columns of a cell's rows are taken once; the check that they are constant is kept in `info[key]["constant"]`."""
    info, n_rows = {}, 0
    with open(rows_csv, newline="") as fh:
        for r in csv.DictReader(fh):
            n_rows += 1
            key = (r["scene"], r["sensor"], r["masks"], r["rung"])
            if key not in info:
                info[key] = dict(first={f: r[f] for f in ROW_CHECKED}, n_rows=0, constant=True)
            d = info[key]
            d["n_rows"] += 1
            for f in ROW_CHECKED:
                if r[f] != d["first"][f]:
                    d["constant"] = False
    for d in info.values():
        d["values"] = {f: (fnum(d["first"][f]) if f in ROW_FIELDS or f == "v_stock" else d["first"][f]) for f in ROW_CHECKED}
    return info, n_rows


# ------------------------------------------------------------------------------------------------------------------------------ the rows of the table
def make_row(cell: dict, values: dict, sensor_label: str) -> dict:
    """One row of the table for one cell.  Internal arithmetic is in SI (m, m^2, m^3) with MAIN's mL converted; the columns are in cm^2, mm and mL."""
    c = cell["cell"]
    scan = cell["scan"]
    s_b, s_x, s_m = scan["bmax_2"], scan["max_2"], scan["mean_2"]
    ta, tb = cell["oracle_true"]["stats"]["a"], cell["oracle_true"]["stats"]["b"]
    true_ml = values["true_vol_ml"]
    true_m3 = true_ml * ML_TO_M3
    a_s, a_t = float(s_b["A"]), float(ta["A"])
    v_s, v_a, v_b = float(s_b["V_env"]), float(ta["V_env"]), float(tb["V_env"])
    pf0, pf1 = float(cell["fusion"]["PF0"]["ml"]), float(cell["fusion"]["PF1"]["v1_ml"])
    r = {"scene": str(c["scene"]), "category": values["category"], "sensor": sensor_label, "rung": str(c["rung"]), "masks": str(c["masks"]),
         "true_vol_ml": true_ml, "n_P": int(c["n_P"]),
         "A_scan_cm2": a_s * M2_TO_CM2, "A_true_cm2": a_t * M2_TO_CM2, "A_ratio": a_s / a_t,
         "L_scan_mm": float(s_b["L"]) * M_TO_MM, "W_scan_mm": float(s_b["W"]) * M_TO_MM, "h99_scan_mm": float(s_b["h99"]) * M_TO_MM,
         "L_true_mm": float(ta["L"]) * M_TO_MM, "W_true_mm": float(ta["W"]) * M_TO_MM, "h99_true_mm": float(ta["h99"]) * M_TO_MM,
         "t_carve": layer_mm((values["v_carve"] - true_ml) * ML_TO_M3, a_s),
         "t_plane": layer_mm((values["v_plane"] - true_ml) * ML_TO_M3, a_s),
         "t_envmain": layer_mm((values["v_env"] - true_ml) * ML_TO_M3, a_s),
         "t_hidden": layer_mm(values["hidden_ml"] * ML_TO_M3, a_s),
         "t_env_scan": layer_mm(v_s - true_m3, a_s),
         "t_env_true_a": layer_mm(v_a - true_m3, a_t),
         "t_env_true_b": layer_mm(v_b - true_m3, a_t),
         "t_scan_minus_true_a": layer_mm(v_s - v_a, a_s),
         "t_scan_minus_true_b": layer_mm(v_s - v_b, a_s),
         "t_env_scan_max": layer_mm(float(s_x["V_env"]) - true_m3, a_s),
         "t_scan_minus_true_a_max": layer_mm(float(s_x["V_env"]) - v_a, a_s),
         "t_scan_minus_true_b_max": layer_mm(float(s_x["V_env"]) - v_b, a_s),
         "t_env_scan_mean": layer_mm(float(s_m["V_env"]) - true_m3, a_s),
         "t_scan_minus_true_a_mean": layer_mm(float(s_m["V_env"]) - v_a, a_s),
         "t_scan_minus_true_b_mean": layer_mm(float(s_m["V_env"]) - v_b, a_s),
         "dh_mm": (v_s / a_s - v_a / a_t) * M_TO_MM,
         "dA_part_mm": (a_s - a_t) * (v_a / a_t) / a_s * M_TO_MM,
         "t_pf0_minus_pf1": layer_mm((pf0 - pf1) * ML_TO_M3, a_s)}
    return r


def build_table(cells: dict, info: dict) -> tuple:
    """(rows of the table in the order of GROUPS then scene, checks).  Every cell is used exactly once: 230 cells make a row each, the 46 v3b cells of rung NP are verified copies of the ip cells."""
    scenes = sorted({k[0] for k in cells})
    checks = dict(n_cells=len(cells), n_scenes=len(scenes))
    expected = {(sc,) + t for sc in scenes for t in CELL_TYPES}
    checks["keys_equal_expected"] = bool(set(cells) == expected)
    checks["missing_keys"] = sorted(expected - set(cells))[:5]
    checks["extra_keys"] = sorted(set(cells) - expected)[:5]
    used = {}
    rows = []
    np_copy_diffs, np_rows_diffs = [], []
    for rung, sensor, masks in GROUPS:
        for sc in scenes:
            key = (sc, "ip" if sensor == NP_SENSOR else sensor, masks, rung)
            used[key] = used.get(key, 0) + 1
            if key not in info:
                raise ValueError(f"no row of MAIN for {key}")
            rows.append(make_row(cells[key], info[key]["values"], sensor))
            if sensor == NP_SENSOR:
                twin = (sc, "v3b", masks, rung)
                used[twin] = used.get(twin, 0) + 1                         # the copy, counted once: by this row, through its verified equality to the ip cell
                for blk in COPY_BLOCKS:
                    if json.dumps(cells[key][blk], sort_keys=True) != json.dumps(cells[twin][blk], sort_keys=True):
                        np_copy_diffs.append((sc, blk))
                for f in NP_SAME:
                    if info[key]["first"][f] != info[twin]["first"][f]:
                        np_rows_diffs.append((sc, f))
    checks["n_rows"] = len(rows)
    checks["each_cell_used_once"] = bool(len(used) == len(cells) and all(v == 1 for v in used.values()) and set(used) == set(cells))
    checks["n_np_copies"] = sum(1 for k in cells if k[1] == "v3b" and k[3] == "NP")
    checks["np_copy_block_differences"] = np_copy_diffs
    checks["np_rows_differences"] = np_rows_diffs
    # MAIN's rows: constant within every used cell; the same true volume in every used cell of a scene
    n_rows_used, bad_const = 0, []
    truth_by_scene = {}
    for key in sorted(cells):
        d = info[key]
        n_rows_used += d["n_rows"]
        if not d["constant"]:
            bad_const.append(key)
        truth_by_scene.setdefault(key[0], set()).add(d["first"]["true_vol_ml"])
    checks["rows_cells_used"] = len(cells)
    checks["rows_rows_used"] = n_rows_used
    checks["rows_nonconstant_cells"] = bad_const
    checks["scenes_with_two_truths"] = sorted(sc for sc, v in truth_by_scene.items() if len(v) > 1)
    # A of the three scan statistics is one footprint
    worst_a = 0.0
    for cell in cells.values():
        a0 = float(cell["scan"]["bmax_2"]["A"])
        for blk in ("max_2", "mean_2"):
            worst_a = max(worst_a, abs(float(cell["scan"][blk]["A"]) - a0) / a0)
    checks["scan_A_max_rel_diff_between_statistics"] = worst_a
    checks["n_P_equal"] = bool(all(int(cell["cell"]["n_P"]) == int(cell["scan"]["n_P"]) for cell in cells.values()))
    # the identity V = A x mean height
    diffs = [abs(r["dh_mm"] + r["dA_part_mm"] - r["t_scan_minus_true_a"]) for r in rows]
    checks["identity_largest_mm"] = max(diffs)
    checks["identity_ok"] = bool(max(diffs) <= IDENTITY_TOL_MM)
    checks["all_finite"] = bool(all(math.isfinite(v) for r in rows for k, v in r.items() if k not in ID_COLUMNS))
    return rows, checks


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def finite(values) -> np.ndarray:
    x = np.asarray(list(values), float)
    return x[np.isfinite(x)]


def quart(values) -> tuple:
    """(median, Q1, Q3, n) of the finite values; numpy's linear interpolation."""
    x = finite(values)
    if len(x) == 0:
        return (float("nan"),) * 3 + (0,)
    q1, med, q3 = (float(v) for v in np.percentile(x, [25, 50, 75]))
    return med, q1, q3, int(len(x))


def ranks(x: np.ndarray) -> np.ndarray:
    """Average ranks (ties share the mean of their positions), 1-based."""
    order = np.argsort(x, kind="mergesort")
    sx = x[order]
    out = np.empty(len(x), float)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        out[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return out


def spearman(x, y) -> float:
    """Spearman rank correlation: the Pearson correlation of the average ranks."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3:
        return float("nan")
    rx, ry = ranks(x[ok]), ranks(y[ok])
    if rx.std() == 0.0 or ry.std() == 0.0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def perimeter_to_area(r: dict) -> float:
    """2 (L_scan + W_scan) / A_scan from the table's own columns (mm per cm^2; a rank correlation does not depend on the unit)."""
    return 2.0 * (r["L_scan_mm"] + r["W_scan_mm"]) / r["A_scan_cm2"]


def group_rows(rows: list, group: tuple) -> list:
    rung, sensor, masks = group
    return [r for r in rows if (r["rung"], r["sensor"], r["masks"]) == (rung, sensor, masks)]


def band_of(true_ml: float) -> int:
    for i, (lo, hi, _) in enumerate(BANDS):
        if lo <= true_ml < hi:
            return i
    raise ValueError(true_ml)


# ------------------------------------------------------------------------------------------------------------------------------ writers
def csv_value(v) -> str:
    if isinstance(v, float):
        return repr(v)
    return str(v)


def write_items(path, rows: list):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLUMNS)
        for r in rows:
            w.writerow([csv_value(r[c]) for c in COLUMNS])


def nd_of(var: str) -> int:
    return 3 if var == "A_ratio" else 2


def fmt(x: float, nd: int) -> str:
    if not math.isfinite(x):
        return "nan"
    s = f"{x:.{nd}f}"
    if s.startswith("-") and float(s) == 0.0:
        s = s[1:]
    return s


def fmt_q(var: str, values, with_n: bool = False, n_full: int | None = None) -> str:
    med, q1, q3, n = quart(values)
    if n == 0:
        return "no item"
    nd = nd_of(var)
    s = f"{fmt(med, nd)} [{fmt(q1, nd)}, {fmt(q3, nd)}]"
    if with_n and n_full is not None and n != n_full:
        s += f" (n={n})"
    return s


def md_table(header: list, body: list) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in body]
    return "\n".join(lines)


def group_label(g: tuple) -> str:
    return "/".join(g)


DEFINITIONS = """\
Units.  The cell files are in metres, m^2 and m^3 and MAIN's rows in mL; the table is in cm^2 (areas), mm (lengths and layers) and mL (volumes).  A layer is a volume difference divided by an area:
t[mm] = 1000 x dV[m^3] / A[m^2] = 10 x dV[mL] / A[cm^2].  "scan" = the item points P of the cell (stage 3's scan side); "true" = the true shape through the same envelope operator (the cell file's block `oracle_true`).
V_env = the volume between the item plane and the upper envelope of a point set (footprint area times mean height; plan cells of 2 mm).  Operator pairs as in docs/RECON_MOMENT.md (A3.4): the scan side `bmax_2` is the block
maximum (3 x 3 cells) envelope and belongs to pairs a and b; `max_2` is the cell maximum; `mean_2` the cell mean; on the true side pair a = all samples of the true shape, pair b = the samples visible from the capture's cameras
(both a density-matched draw, block maximum).  The footprint area A of `bmax_2`, `max_2` and `mean_2` of a cell is one number.

Identification columns
- scene; category (MAIN's rows); sensor = ip or v3b, and `ip=v3b` at rung NP (one row per scene: the v3b cell of rung NP is a copy of the ip cell); rung = B or NP; masks = gt or sam (mask source);
  true_vol_ml = the item's true volume in mL (MAIN's rows, taken once per cell); n_P = `cell.n_P`, the number of item points of the cell.

Areas, extents and their ratio
- A_scan_cm2 = scan.bmax_2.A; A_true_cm2 = oracle_true.stats.a.A; A_ratio = A_scan / A_true.
- L_scan_mm, W_scan_mm, h99_scan_mm = scan.bmax_2.L, .W, .h99; L_true_mm, W_true_mm, h99_true_mm = oracle_true.stats.a.L, .W, .h99.

MAIN's volumes as layers over the SCAN footprint (MAIN's rows: `v_carve`, `v_plane`, `v_env`, `hidden_ml`, `true_vol_ml`, repeated on every row of a cell and taken once)
- t_carve = (v_carve - true_vol_ml) / A_scan;  t_plane = (v_plane - true_vol_ml) / A_scan;  t_envmain = (v_env - true_vol_ml) / A_scan;  t_hidden = hidden_ml / A_scan.

Stage 3's envelope
- t_env_scan = (V_env(scan; bmax) - true) / A_scan, with V_env(scan; bmax) = scan.bmax_2.V_env and true = true_vol_ml.
- t_env_true_a = (V_env(true; a) - true) / A_true, with V_env(true; a) = oracle_true.stats.a.V_env; t_env_true_b = (V_env(true; b) - true) / A_true, with V_env(true; b) = oracle_true.stats.b.V_env
  (the divisor is the A_true of pair a in both).
- t_scan_minus_true_a = (V_env(scan; bmax) - V_env(true; a)) / A_scan;  t_scan_minus_true_b = (V_env(scan; bmax) - V_env(true; b)) / A_scan.
- t_env_scan_max, t_scan_minus_true_a_max, t_scan_minus_true_b_max: the same three with V_env(scan; max) = scan.max_2.V_env (the cell maximum) in the place of V_env(scan; bmax); A_scan and the true side
  (pairs a and b, block maximum) are unchanged.
- t_env_scan_mean, t_scan_minus_true_a_mean, t_scan_minus_true_b_mean: the same three with V_env(scan; mean) = scan.mean_2.V_env (the cell mean); A_scan and the true side unchanged.
- dh_mm = V_env(scan; bmax) / A_scan - V_env(true; a) / A_true (the difference of the mean envelope heights);  dA_part_mm = (A_scan - A_true) x (V_env(true; a) / A_true) / A_scan (the extra footprint times the true mean
  height).  By V = A x mean height, dh_mm + dA_part_mm = t_scan_minus_true_a.
- t_pf0_minus_pf1 = (PF0 - PF1) / A_scan, with PF0 = fusion.PF0.ml and PF1 = fusion.PF1.v1_ml (mL, the fused meshes' voxel-count volumes).

Statistics.  "med [Q1, Q3]" = the median and the quartiles of the items (numpy percentile 25, 50, 75, linear interpolation), n = the number of items.  Size bands of the true volume: below 10 mL (< 10), 10 to 20 (10 <= v < 20),
20 to 40, 40 to 80, 80 mL and above (>= 80); a band with fewer than 4 items is printed and marked "few".  Perimeter-to-area ratio of the scan footprint = 2 (L_scan_mm + W_scan_mm) / A_scan_cm2 (mm per cm^2; the Spearman
rank correlation, with average ranks for ties, does not depend on the unit).
"""


def build_summary(rows: list, checks: dict, inputs: dict, out_csv_sha: str, indep_text: str | None) -> str:
    n_items = len({r["scene"] for r in rows})
    n_categories = len({r["category"] for r in rows})
    L = []
    L.append("# R3L: layer thicknesses per item on the EASY-single DEV items (track PAR/recon, stage 3)")
    L.append("")
    L.append("What this is: a per-item table of layer thicknesses in millimetres, thickness = (volume - true volume) / footprint area, for MAIN's carve, plane-closing and envelope volumes and for stage 3's scan envelope and "
             f"true-shape envelope, one row per cell (scene x sensor x rung x mask source): {len(rows)} rows of {n_items} DEV scenes ({n_categories} categories), written to `layers_items.csv` next to this file, and the summary of it below.")
    L.append("")
    L.append("Status: descriptive, made after the scoring of stage 3 had started, feeds no arm, no fit and no choice of this track.  MAIN may cite it, not fit on it.  This file prints numbers and names columns; it does not interpret them.")
    L.append("")
    L.append("Limits: DEV items only.  The plate or bowl status of the 46 scenes was not checked one by one and no split was made (the same caveat as docs/RECON_ANATOMY.md).  `layers_items.csv` carries each item's true volume "
             "(derived from MetaFood3D) and, through the layers, MAIN's volumes: a licence check is due before any push.")
    L.append("")
    L.append("## Inputs (sha256)")
    L.append("")
    L.append(f"- MAIN's item rows (read only, not copied, not committed): `{inputs['rows_path']}`, {inputs['rows_n']} data rows, sha256 {inputs['rows_sha']}")
    L.append(f"- cell files: `{inputs['cells_path']}/<celltag>/<scene>.json`, {inputs['cells_n']} files ({inputs['cells_per_tag']}); digest = sha256 of the sorted lines \"<celltag>/<scene>.json <sha256 of the file>\": {inputs['cells_digest']}")
    L.append(f"- the table `layers_items.csv`: {len(rows)} rows, sha256 {out_csv_sha}")
    L.append("- made by `results/par_recon/scripts/r3_layers.py`, re-derived independently (standard library only) by `results/par_recon/scripts/r3_layers_indep.py`")
    L.append("")
    L.append("## Definitions of the columns")
    L.append("")
    L.append(DEFINITIONS.rstrip("\n"))
    L.append("")
    L.append("## Checks")
    L.append("")
    c = checks
    L.append(f"- every cell used exactly once: {'yes' if c['each_cell_used_once'] and c['keys_equal_expected'] else 'NO'}.  {c['n_cells']} cell files read, {c['n_cells']} distinct (scene, sensor, masks, rung) keys = {c['n_scenes']} scenes x 6 cell types; "
             f"{c['n_rows']} rows = {c['n_cells']} - {c['n_np_copies']} (the v3b cells of rung NP are copies of the ip cells: blocks scan, oracle_true, fusion and views identical in {c['n_np_copies'] - len({d[0] for d in c['np_copy_block_differences']})} of {c['n_np_copies']}; "
             f"MAIN's repeated row columns identical in {c['n_np_copies'] - len({d[0] for d in c['np_rows_differences']})} of {c['n_np_copies']}; each is counted once, through its ip cell)")
    L.append(f"- MAIN's repeated columns (true_vol_ml, v_carve, v_plane, v_env, and also hidden_ml, v_stock, category, celltag) constant within a cell's rows of the rows file: {c['rows_cells_used'] - len(c['rows_nonconstant_cells'])} of {c['rows_cells_used']} "
             f"used cells ({c['rows_rows_used']} rows examined); the same true volume in every used cell of a scene: {c['n_scenes'] - len(c['scenes_with_two_truths'])} of {c['n_scenes']} scenes")
    L.append(f"- footprint area A of scan.bmax_2, scan.max_2 and scan.mean_2: largest relative difference within a cell {c['scan_A_max_rel_diff_between_statistics']:.3g}; `cell.n_P` equals `scan.n_P` in every cell: {'yes' if c['n_P_equal'] else 'NO'}")
    L.append(f"- identity dh_mm + dA_part_mm = t_scan_minus_true_a: largest absolute difference over the {c['n_rows']} rows {c['identity_largest_mm']:.3e} mm (limit {IDENTITY_TOL_MM:.0e} mm): {'ok' if c['identity_ok'] else 'FAILED'}")
    L.append(f"- all numeric columns finite in all rows: {'yes' if c['all_finite'] else 'NO'}")
    L.append("- independent recomputation (standard library only, `r3_layers_indep.py`):")
    if indep_text:
        L.append("")
        L.append("```")
        L.extend(indep_text.rstrip("\n").split("\n"))
        L.append("```")
    else:
        L.append("  (not attached to this version of the file)")
    L.append("")
    # ---- (a)
    L.append("## (a) By rung / sensor / masks, all items: median [Q1, Q3]")
    L.append("")
    gr = {g: group_rows(rows, g) for g in GROUPS}
    header = ["column"] + [f"{group_label(g)} (n={len(gr[g])})" for g in GROUPS]
    body = [[v] + [fmt_q(v, [r[v] for r in gr[g]], True, len(gr[g])) for g in GROUPS] for v in SUMMARY_VARS]
    L.append(md_table(header, body))
    L.append("")
    L.append("Columns of the table: rung / sensor / masks (`ip=v3b`: rung NP, the v3b cell is a copy of the ip cell).  Layers and dh_mm, dA_part_mm in mm, A_ratio without unit.")
    L.append("")
    # ---- (b)
    L.append("## (b) The same by size band of the true volume: median [Q1, Q3]")
    L.append("")
    L.append("Bands of true_vol_ml: below 10 mL, 10 to 20, 20 to 40, 40 to 80, 80 mL and above; n = items of the band; \"few\" = fewer than 4 items.")
    for g in GROUPS:
        L.append("")
        L.append(f"### (b) {group_label(g)}")
        L.append("")
        per_band = [[r for r in gr[g] if band_of(r["true_vol_ml"]) == i] for i in range(len(BANDS))]
        header = ["column"] + [f"{BANDS[i][2]} (n={len(per_band[i])}{', few' if len(per_band[i]) < FEW else ''})" for i in range(len(BANDS))]
        body = [[v] + [fmt_q(v, [r[v] for r in per_band[i]], True, len(per_band[i])) for i in range(len(BANDS))] for v in SUMMARY_VARS]
        L.append(md_table(header, body))
    L.append("")
    # ---- (c)
    L.append("## (c) Rung B against rung NP, paired on the same items (gt masks, ip): median [Q1, Q3] of the per-item difference B minus NP")
    L.append("")
    b_rows = {r["scene"]: r for r in group_rows(rows, GROUPS[0])}
    np_rows = {r["scene"]: r for r in group_rows(rows, GROUPS[2])}
    scenes = sorted(set(b_rows) & set(np_rows))
    body = []
    for v in PAIRED_VARS:
        diffs = [b_rows[s][v] - np_rows[s][v] for s in scenes]
        body.append([v, fmt_q(v, diffs), str(len(finite(diffs)))])
    L.append(md_table(["column (B minus NP)", "median [Q1, Q3]", "n items"], body))
    L.append("")
    # ---- (d)
    L.append("## (d) Spearman rank correlation with the perimeter-to-area ratio of the scan footprint, 2 (L_scan + W_scan) / A_scan (gt masks)")
    L.append("")
    body = []
    for g in GROUP_GT:
        gg = gr[g]
        x = [perimeter_to_area(r) for r in gg]
        body.append([group_label(g), str(len(gg))] + [fmt(spearman([r[v] for r in gg], x), 3) for v in SPEARMAN_VARS])
    L.append(md_table(["rung / sensor / masks", "n items"] + [f"rho({v}, perimeter-to-area)" for v in SPEARMAN_VARS], body))
    L.append("")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cells", default=DEFAULT_CELLS)
    ap.add_argument("--rows", default=DEFAULT_ROWS)
    ap.add_argument("--out-csv", default=str(DEFAULT_CSV))
    ap.add_argument("--out-md", default=str(DEFAULT_MD))
    ap.add_argument("--indep-report", default=None, help="text of r3_layers_indep.py's report, attached to the checks of the summary")
    args = ap.parse_args(argv)

    cells, hashes = load_cells(args.cells)
    info, n_rows_file = load_rows(args.rows)
    rows, checks = build_table(cells, info)
    write_items(args.out_csv, rows)
    per_tag = {}
    for rel, _ in hashes:
        per_tag[rel.split("/")[0]] = per_tag.get(rel.split("/")[0], 0) + 1
    inputs = dict(rows_path=str(args.rows), rows_n=n_rows_file, rows_sha=sha256_file(args.rows), cells_path=str(args.cells), cells_n=len(hashes),
                  cells_per_tag=", ".join(f"{t}: {n}" for t, n in sorted(per_tag.items())),
                  cells_digest=sha256_text("\n".join(f"{rel} {h}" for rel, h in sorted(hashes))))
    indep = Path(args.indep_report).read_text() if args.indep_report else None
    text = build_summary(rows, checks, inputs, sha256_file(args.out_csv), indep)
    Path(args.out_md).write_text(text)
    ok = checks["each_cell_used_once"] and checks["keys_equal_expected"] and not checks["rows_nonconstant_cells"] and checks["identity_ok"] and checks["all_finite"] and checks["n_P_equal"] \
        and not checks["np_copy_block_differences"] and not checks["np_rows_differences"] and checks["n_cells"] == EXPECTED_CELLS and checks["n_scenes"] == EXPECTED_SCENES
    print(f"r3_layers: {len(cells)} cells, {len(rows)} rows, identity largest {checks['identity_largest_mm']:.3e} mm, checks {'ok' if ok else 'FAILED'}; wrote {args.out_csv} and {args.out_md}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
