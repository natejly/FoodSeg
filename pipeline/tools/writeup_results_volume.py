"""writeup_results_volume: the headline tables of docs/writeup/RESULTS_VOLUME.md, written from committed result files.

    python3 pipeline/tools/writeup_results_volume.py write      # rewrite docs/writeup/tables/volume_*.csv / .tex and the generated blocks
    python3 pipeline/tools/writeup_results_volume.py check      # re-render everything and compare with the files on disk (exit 1 on a difference)
    python3 pipeline/tools/writeup_results_volume.py src PATH...  # print `path` (`commit`) pairs for the Sources lines of the document

Every number of a table is read from a committed file (the sources of each table are listed under it, with the commit of the file:
`git log -1 --format=%h -- <path>`); nothing is computed beyond picking, rounding, and formatting.  No interval is computed here: an
interval that a study did not publish for an arm is written "n/a".  `write` refuses to run when a source file has uncommitted changes.

Generated blocks of the document are marked `<!-- block: NAME -->` ... `<!-- end: NAME -->` (the convention of the repository).
Tables: T-V1 (arms on plates with the true masks), T-V2 (the same with the chain's own masks), T-V3 (by true-volume band and food
family), T-V4 (the first sealed test), T-V5 (pose ladder and error budget), T-V6 (single-food benchmark).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/writeup/RESULTS_VOLUME.md"
TABLE_DIR = ROOT / "docs/writeup/tables"
SOURCES_CSV = "docs/writeup/tables/volume_sources.csv"
SCRIPT = "pipeline/tools/writeup_results_volume.py"

S1 = "results/fullplates/stage1/"
S2 = "results/fullplates/stage2/"
NOISE = "results/fullplates/noise/"
CONF = "results/confirm/"
ANAT = "results/confirm_anatomy/"

ARMS4 = ["R0", "CV", "C2", "C1"]
ARM_NAME = {"R0": "shipped gate", "CV": "space carving", "C2": "plane closing", "C1": "the blend"}
ARM_LEGEND = ("Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], "
              "plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).")
INT_SCENE = "95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000"
INT_FAMILY = "95 % percentile bootstrap with food-family units as clusters, B = 10 000"

SET_NAME = {
    "A": "first sealed set, items outside the 11 held-out families [A]",
    "B": "train development plates [B]",
    "FIT": "A and B pooled, the cells of the decision [FIT]",
    "C": "validation plates [C]",
    "D": "older development plates [D]",
    "HOLDA": "first sealed set, the 11 held-out families [HOLD]",
}
SENSOR_NAME = {"ip": "iPhone LiDAR model", "v3b": "second sensor model, nominal"}
CAPTURE_NAME = {"T0": "standard capture [T0]", "T2": "low-ring capture [T2]"}


# --------------------------------------------------------------------------- git and files

def git(*args: str) -> str:
    out = subprocess.run(["git", "-c", "core.abbrev=8", *args], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip()


@lru_cache(maxsize=None)
def commit_of(rel: str) -> str:
    """git log -1 --format=%h -- <path> (abbreviation fixed at 8 characters so that it does not change with the size of the repository)."""
    return git("log", "-1", "--format=%h", "--", rel) or "untracked"


def dirty(rel: str) -> bool:
    return bool(git("status", "--porcelain", "--", rel))


@lru_cache(maxsize=None)
def rd(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel)


@lru_cache(maxsize=None)
def rj(rel: str):
    return json.loads((ROOT / rel).read_text())


# --------------------------------------------------------------------------- formatting

def isnum(x) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def f(x, nd: int = 1, sign: bool = False) -> str:
    if not isnum(x):
        return "n/a"
    s = f"{float(x):+.{nd}f}" if sign else f"{float(x):.{nd}f}"
    if float(s) == 0.0:
        s = s.lstrip("+-")
    return s


def ci(est, lo, hi, nd: int = 1, sign: bool = False) -> str:
    if not isnum(est):
        return "n/a"
    if not (isnum(lo) and isnum(hi)):
        return f(est, nd, sign)
    return f"{f(est, nd, sign)} [{f(lo, nd, sign)}, {f(hi, nd, sign)}]"


def iv(lo, hi, nd: int = 1, sign: bool = False) -> str:
    if not (isnum(lo) and isnum(hi)):
        return "n/a"
    return f"[{f(lo, nd, sign)}, {f(hi, nd, sign)}]"


_PLAIN = [
    (r"\bBL25\b", "the 0.25-weight blend"), (r"\bBL50\b", "the 0.5-weight blend"),
    (r"T2 FIT rows", "decision-cell items, low-ring capture"), (r"\bFIT items\b", "decision-cell items"), (r"\bFIT rows\b", "decision-cell items"),
    (r"`main`", "the iPhone model"), (r"`v3b_nom`", "the second sensor model (nominal)"), (r"`lidar_v3b`", "the second sensor model"), (r"`iphone_v2`", "the iPhone model"),
    (r"\bv3b_nom:", "second sensor model (nominal):"), (r"\bmain:", "iPhone model:"), (r"\bval:", "validation plates:"),
    (r"\bmain (\d+ of)", r"iPhone model \1"), (r"\bval (\d+ of)", r"validation \1"), (r"\bv3b_nom\b", "second sensor model (nominal)"),
    (r"\biphone_v2\b", "iPhone LiDAR model"), (r"\blidar_v3b nominal\b", "second sensor model (nominal)"), (r"\blidar_v3b\b", "second sensor model"),
    (r"\bip/", "iPhone model, "), (r"\bv3b/", "second sensor model, "), (r"\bip:", "iPhone model:"), (r"\bv3b:", "second sensor model:"),
    (r"\bC1\b", "the blend"), (r"\bC2\b", "plane closing"), (r"\bCV\b", "space carving"), (r"\bR0\b", "the shipped gate"),
    (r"\bT2\b", "low-ring capture"), (r"\bT0\b", "standard capture"),
    (r"\bthe planner expects\b", "the declaration expects"),
    (r"\bAPE\b", "error"), (r"\bG4\b", "the validation-plate guard [G4]"), (r"\bHOLD\b", "held-out"), (r"By 0\.6", "By the registered rule"),
]


def plain(text: str) -> str:
    """Quoted text of a study with the internal labels replaced by the reader's names (mechanical, ordered)."""
    for pat, rep_ in _PLAIN:
        text = re.sub(pat, rep_, text)
    return text


def pct(x, nd: int = 1) -> str:
    return f(100.0 * x, nd) if isnum(x) else "n/a"


def verdict(p) -> str:
    return "pass" if p else "fail"


@dataclass
class Tbl:
    stem: str
    caption: str
    header: list
    rows: list
    align: str
    data: pd.DataFrame
    sources: list
    note: str = ""
    shown_in_md: bool = True


def _md_cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def md_table(t: Tbl) -> str:
    head = "| " + " | ".join(_md_cell(h) for h in t.header) + " |"
    sep = "|" + "|".join("---:" if a == "r" else "---" for a in t.align) + "|"
    body = ["| " + " | ".join(_md_cell(c) for c in r) + " |" for r in t.rows]
    return "\n".join([head, sep, *body])


def _tex_cell(s) -> str:
    s = str(s)
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    s = "".join(rep.get(c, c) for c in s)
    s = s.replace(">=", r"$\geq$").replace("<=", r"$\leq$").replace("<", r"$<$").replace(">", r"$>$")
    s = re.sub(r"(?<![\w$])-(?=\d)", r"$-$", s)
    if s.startswith("["):
        s = "{" + s + "}"
    return s


def tex_table(t: Tbl) -> str:
    cols = "".join("r" if a == "r" else "l" for a in t.align)
    src = "; ".join(f"{p} ({commit_of(p)})" for p in t.sources)
    lines = [f"% generated by {SCRIPT}; do not edit", f"% sources: {src}", f"\\begin{{tabular}}{{{cols}}}", "\\toprule",
             " & ".join(_tex_cell(h) for h in t.header) + r" \\", "\\midrule"]
    lines += [" & ".join(_tex_cell(c) for c in r) + r" \\" for r in t.rows]
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


def csv_text(df: pd.DataFrame) -> str:
    return df.round(6).to_csv(index=False, lineterminator="\n")


def source_line(paths: list) -> str:
    return "Source files: " + ", ".join(f"`{p}` (commit `{commit_of(p)}`)" for p in paths) + "."


def block_text(name: str, tables: list, preface: str = "") -> str:
    out = [f"<!-- block: {name} -->"]
    if preface:
        out += [preface, ""]
    for t in tables:
        out += [f"**{t.caption}**", ""]
        if t.shown_in_md:
            out += [md_table(t), ""]
        if t.note:
            out += [t.note, ""]
        out += [source_line(t.sources), ""]
    out[-1:] = []
    out.append(f"<!-- end: {name} -->")
    return "\n".join(out)


# --------------------------------------------------------------------------- T-V1: arms on plates with the true masks

@lru_cache(maxsize=None)
def stage1_rows_block() -> dict:
    """The `rows` block of results/fullplates/stage1/TABLES.md: {cell: (collected rows, held-out-family items, usable rows, plates, families)}."""
    text = (ROOT / (S1 + "TABLES.md")).read_text()
    m = re.search(r"<!-- block: rows -->\n(.*?)<!-- end: rows -->", text, re.S)
    out = {}
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[1].isdigit():
            out[cells[0]] = tuple(int(c) for c in cells[1:])
    return out


def older_plates_note() -> str:
    """Why the older development plates show fewer items than the dataset table (read from the rows block, not typed)."""
    rb = stage1_rows_block()
    r = rb["D_T2_ip"]
    assert rb["D_T0_ip"] == r
    return (f"The older development plates hold {r[0]} collected items; {r[1]} of them is in a held-out family and is counted, not scored, so {r[2]} items are scored "
            f"(`{S1}TABLES.md`, block rows).")


def hold_items_note() -> str:
    """Why the held-out cells hold different numbers of items (read from the rows block, not typed)."""
    rb = stage1_rows_block()
    a0, a2, a2b = rb["A_T0_ip"], rb["A_T2_ip"], rb["A_T2_v3b"]
    assert a0[2] == a2[2] == a2b[2]
    return (f"The cells hold {a0[1]} items at the standard capture and {a2[1]} (iPhone model) and {a2b[1]} (second sensor model) at the low-ring capture: the source lists {a0[0]}, {a2[0]} and {a2b[0]} "
            f"collected rows for these three cells of the first sealed set and {a0[2]} usable rows outside the held-out families in each, so the cells differ only in held-out-family items; "
            f"why a collected row is missing in two cells is not recorded in the source (`{S1}TABLES.md`, block rows).")


def layer_ratio_limit() -> str:
    """The ratio limit of the stage-1 reading of 'about constant', quoted from TABLES.md (the declaration gives none)."""
    text = (ROOT / (S1 + "TABLES.md")).read_text()
    m = re.search(r"the ratio limit ([\d.]+) is the worker's reading of 'about constant'; the declaration gives no number", text)
    assert m, "the sentence about the ratio limit is not in TABLES.md any more"
    return m.group(1)


def _unit_parts(u: str) -> tuple:
    parts = u.split("_")
    return parts[0], parts[1], parts[2]


def cell_plate_table(stem: str, caption: str, cells_p: str, plates_p: str, units: list, note: str, set_key=None, capture_col: bool = False, extra_sources: tuple = ()) -> Tbl:
    """One row per (cell, arm): per-item median error with its interval, signed median, per-plate total error, from cells.csv and plates.csv.
    capture_col: add a column naming the capture of each cell (for a table whose cells are not all of one capture)."""
    cells, plates = rd(cells_p), rd(plates_p)
    plates = plates[plates["group"] == "all"]
    rows, data = [], []
    for u in units:
        st, cap, sens = _unit_parts(u)
        sk = set_key(u) if set_key else st
        for k, arm in enumerate(ARMS4):
            c = cells[(cells["unit"] == u) & (cells["arm"] == arm)].iloc[0]
            p = plates[(plates["unit"] == u) & (plates["arm"] == arm)].iloc[0]
            first = k == 0
            head = [SET_NAME[sk] if first else "", SENSOR_NAME[sens] if first else ""] + ([CAPTURE_NAME[cap] if first else ""] if capture_col else [])
            rows.append(head + [int(p["n_plates"]) if first else "", int(c["n"]) if first else "",
                                ARM_NAME[arm], ci(c["median_ape"], c["ape_scn_lo"], c["ape_scn_hi"]), f(c["median_signed"], 1, True),
                                ci(p["median_ape"], p["ape_scn_lo"], p["ape_scn_hi"]), f(p["median_signed"], 1, True)])
            data.append({"cell": u, "set": st, "capture": cap, "sensor": sens, "arm": arm, "n_plates": int(p["n_plates"]), "n_items": int(c["n"]),
                         "median_error_pct": c["median_ape"], "median_error_scene_lo": c["ape_scn_lo"], "median_error_scene_hi": c["ape_scn_hi"],
                         "median_error_family_lo": c["ape_fam_lo"], "median_error_family_hi": c["ape_fam_hi"], "signed_median_pct": c["median_signed"],
                         "mean_error_pct": c["mean_ape"], "p90_error_pct": c["p90_ape"], "share_within_10pct": c["share_ape_le_10"],
                         "plate_total_median_error_pct": p["median_ape"], "plate_total_scene_lo": p["ape_scn_lo"], "plate_total_scene_hi": p["ape_scn_hi"],
                         "plate_total_signed_median_pct": p["median_signed"]})
    header = ["set", "sensor model"] + (["capture"] if capture_col else []) + ["plates", "items", "estimator", "median error, % [95 % interval]", "signed median, %",
              "per-plate total error, % [95 % interval]", "per-plate total, signed median, %"]
    return Tbl(stem, caption, header, rows, "lll" + ("l" if capture_col else "") + "rlrrrr", pd.DataFrame(data), [cells_p, plates_p, *extra_sources], note)


def rule_stage1() -> Tbl:
    d, core = rj(S1 + "decision.json"), rj(S1 + "core.json")
    sc = core["score"]["score"]
    c1, c3, c4 = d["cond1"], d["cond3"], d["cond4"]
    rows = [
        ["1", "score of the blend minus score of the shipped gate (score = the larger of the two median errors on the decision cells, low-ring capture, both sensor models); family-clustered interval, upper end below 0",
         f"{f(sc['C1'], 2)} - {f(sc['R0'], 2)} = {ci(c1['diff'], c1['lo'], c1['hi'], 2, True)}", verdict(c1["pass"])],
        ["2", "validation plates: median error of the blend minus that of the shipped gate at most 1.0 point",
         f"{f(d['q1']['diff'], 2, True)} (blend {f(d['q1']['c1'], 2)}, gate {f(d['q1']['r0'], 2)})", verdict(d["q1"]["pass"])],
        ["3", "items of 80 mL and above, decision cells: median error of the blend minus gate at most 1.0 point, iPhone model",
         f"{f(c3['ip']['diff'], 2, True)} (blend {f(c3['ip']['c1'], 2)}, gate {f(c3['ip']['r0'], 2)})", verdict(c3["ip"]["pass"])],
        ["3", "the same, second sensor model", f"{f(c3['v3b']['diff'], 2, True)} (blend {f(c3['v3b']['c1'], 2)}, gate {f(c3['v3b']['r0'], 2)})", verdict(c3["v3b"]["pass"])],
        ["4", "bias: absolute signed median of the blend not larger than that of the gate, iPhone model",
         f"{f(c4['ip']['abs_c1'], 2)} against {f(c4['ip']['abs_r0'], 2)}", verdict(c4["ip"]["pass"])],
        ["4", "the same, second sensor model", f"{f(c4['v3b']['abs_c1'], 2)} against {f(c4['v3b']['abs_r0'], 2)}", verdict(c4["v3b"]["pass"])],
        ["all", "the rule as the document states it", plain(d["sentence"]), "carries over" if d["carries_over"] else "does not carry over"],
    ]
    data = pd.DataFrame([{"condition": r[0], "numbers": r[2], "verdict": r[3]} for r in rows])
    n = (f"Condition 1 at 100 other seeds (family clusters): the upper end is below 0 at {d['seeds_100']['family']['upper_below_0']} of {d['seeds_100']['family']['n_seeds']}. "
         f"The absolute bound of an earlier rule (signed median within +-{f(c4['abs_bound_limit'], 0)} percent) fails for the blend under both sensor models and also for the shipped gate. "
         f"Limit stated by the document with every report of the blend: {plain(d['limit_sentence'])}")
    return Tbl("volume_t1_rule", "T-V1c. The registered rule for the blend on plates with the true masks (four conditions; development rows)",
               ["condition", "what is compared", "numbers (points)", "verdict"], [[r[0], r[1], r[2], r[3]] for r in rows], "llll", data, [S1 + "decision.json", S1 + "core.json"], n)


def expectations_table(stem: str, caption: str, path: str, note: str = "", lookup=lambda d: d["expectations"], id_label="declared expectation", extra_sources: tuple = ()) -> Tbl:
    d = rj(path)
    rows = [[e["id"], plain(e["declared"]), plain(e["came_out"]), "held" if e["held"] is True else ("failed" if e["held"] is False else str(e["held"]))] for e in lookup(d)]
    data = pd.DataFrame([{"id": r[0], "declared": r[1], "came_out": r[2], "outcome": r[3]} for r in rows])
    return Tbl(stem, caption, ["id", id_label + " (written before the numbers)", "what came out", "outcome"], rows, "llll", data, [path, *extra_sources], note)


def build_t1() -> list:
    t2_units = ["A_T2_ip", "A_T2_v3b", "B_T2_ip", "B_T2_v3b", "FIT_T2_ip", "FIT_T2_v3b", "C_T2_ip", "D_T2_ip"]
    # FIT_T0_v3b (118 plates, 397 items) is the train development plates alone, because the first sealed set has no standard-capture cell under the
    # second sensor model: it repeats B_T0_v3b and is not shown under the label "A and B pooled".
    t0_units = ["A_T0_ip", "B_T0_ip", "B_T0_v3b", "FIT_T0_ip", "D_T0_ip"]
    n_int = (f"Median error = median over items of 100 |V / V_true - 1|, in percent; signed median = median of 100 (V / V_true - 1) (positive = over-estimate). "
             f"Interval = {INT_SCENE} (a study of the same arm set published no interval for space carving: n/a). Per-plate total error = 100 |sum V / sum V_true - 1| over the scored items of a plate, "
             f"median over plates. Masks are the true ones, shipped poses and shipped in-run refinement, no learned correction. {older_plates_note()} {ARM_LEGEND}")
    a = cell_plate_table("volume_t1_true_masks_T2", "T-V1a. Volume error of the four estimators on plates with the true masks, low-ring capture [T2] (development rows)",
                         S1 + "cells.csv", S1 + "plates.csv", t2_units, n_int, extra_sources=(S1 + "TABLES.md",))
    b = cell_plate_table("volume_t1_true_masks_T0", "T-V1b. The same with the standard capture [T0] (read-out)",
                         S1 + "cells.csv", S1 + "plates.csv", t0_units,
                         "Same columns and conventions as T-V1a; the first sealed set has no standard-capture cell under the second sensor model, so the decision cells have no pooled "
                         "row there: the train development plates are the only cell of that sensor model at the standard capture and are shown once. " + older_plates_note(),
                         extra_sources=(S1 + "TABLES.md",))
    rule = rule_stage1()
    exp = expectations_table("volume_t1_expectations", "T-V1d. Expectations written before the run, against what came out (stage-1 declaration)", S1 + "decision.json",
                             "The words of the study with the internal labels replaced by the reader's names. d = equivalent thickness of the error in mm (volume error divided by footprint area); "
                             "H-layer = the hypothesis that the over-estimate of small items is a layer of about constant thickness; decision-cell items = items of A and B outside the held-out families, low-ring capture. "
                             f"Row f depends on a ratio limit of {layer_ratio_limit()} (largest over smallest band median of d) that the study's worker took as the reading of 'about constant'; "
                             f"the declaration gives no number (`{S1}TABLES.md`).",
                             extra_sources=(S1 + "TABLES.md",))
    hold_units = ["A_T2_ip", "A_T2_v3b", "A_T0_ip"]
    hold = cell_plate_table("volume_t1_hold", "T-V1e. The 11 held-out families, scored once after the decision was recorded, plates with the true masks (development: families not used for the decision, on plates the first sealed test had already scored)",
                            S1 + "hold_cells.csv", S1 + "hold_plates.csv", hold_units,
                            "Committed table of the held-out stage, quoted; nothing is computed on these rows here. Per-plate total error is over the held-out items of a plate. " + hold_items_note() + " " + ARM_LEGEND,
                            set_key=lambda u: "HOLDA", capture_col=True, extra_sources=(S1 + "TABLES.md",))
    return [a, b, rule, exp, hold]


# --------------------------------------------------------------------------- T-V2: the same with the chain's own masks

SET2 = {"FIT_main": ("first sealed set, items outside the 11 held-out families", "iPhone LiDAR model"),
        "FIT_v3b_nom": ("first sealed set, items outside the 11 held-out families", "second sensor model, nominal"),
        "VAL": ("validation plates", "iPhone LiDAR model"),
        "HOLD_main": ("first sealed set, the 11 held-out families [HOLD]", "iPhone LiDAR model"),
        "HOLD_v3b_nom": ("first sealed set, the 11 held-out families [HOLD]", "second sensor model, nominal")}


def chain_cells_table(stem: str, caption: str, cells_p: str, units: list, plates_p: str | None, note: str) -> Tbl:
    cells = rd(cells_p)
    plates = rd(plates_p) if plates_p else None
    rows, data = [], []
    for u in units:
        for k, arm in enumerate(ARMS4):
            c = cells[(cells["unit"] == u) & (cells["arm"] == arm)].iloc[0]
            p = None
            if plates is not None and u == "VAL":
                p = plates[(plates["group"] == "all") & (plates["arm"] == arm)].iloc[0]
            first = k == 0
            rows.append([SET2[u][0] if first else "", SET2[u][1] if first else "", int(c["n_scenes"]) if first else "",
                         f"{int(c['n'])} ({int(c['n_found'])} found, {int(c['n_missed'])} missed)" if first else "", ARM_NAME[arm],
                         ci(c["median_ape"], c["ape_scn_lo"], c["ape_scn_hi"]), iv(c["ape_fam_lo"], c["ape_fam_hi"]),
                         f(c["median_signed"], 1, True), ci(p["median_ape"], p["ape_scn_lo"], p["ape_scn_hi"]) if p is not None else "n/a"])
            data.append({"cell": u, "arm": arm, "n_plates": int(c["n_scenes"]), "n_items": int(c["n"]), "n_found": int(c["n_found"]), "n_missed": int(c["n_missed"]),
                         "median_error_pct": c["median_ape"], "median_error_scene_lo": c["ape_scn_lo"], "median_error_scene_hi": c["ape_scn_hi"],
                         "median_error_family_lo": c["ape_fam_lo"], "median_error_family_hi": c["ape_fam_hi"], "signed_median_found_pct": c["median_signed"],
                         "mean_error_pct": c["mean_ape"], "p90_error_pct": c["p90_ape"], "share_within_10pct": c["share_ape_le_10"],
                         "plate_total_median_error_pct": p["median_ape"] if p is not None else float("nan"),
                         "plate_total_scene_lo": p["ape_scn_lo"] if p is not None else float("nan"), "plate_total_scene_hi": p["ape_scn_hi"] if p is not None else float("nan")})
    header = ["set", "sensor model", "plates", "items", "estimator", "median error, % [scene-clustered 95 % interval]", "[family-clustered 95 % interval]",
              "signed median of found items, %", "per-plate total error, % [95 % interval]"]
    return Tbl(stem, caption, header, rows, "lllrlrrrr", pd.DataFrame(data), [cells_p] + ([plates_p] if plates_p else []), note)


def rule_stage2() -> Tbl:
    d = rj(S2 + "decision2.json")
    R1, R2 = d["rules"]["C1"], d["rules"]["C2"]

    def c1txt(r):
        c = r["cond1"]
        return f"{ci(c['diff'], c['lo'], c['hi'], 2, True)}", c["pass"], c["margin"]

    def c2txt(r):
        c = r["cond2"]
        return f"{f(c['diff'], 2, True)} (arm {f(c['x'], 2)}, gate {f(c['r0'], 2)})", c["pass"], c["margin"]

    def c3txt(r, root):
        c = r["cond3"][root]
        return f"{f(c['diff'], 2, True)} (arm {f(c['x'], 2)}, gate {f(c['r0'], 2)})", c["pass"], c["margin"]

    def c4txt(r, root):
        c = r["cond4"][root]
        return f"{f(c['abs_x'], 2)} against {f(c['abs_r0'], 2)}", c["pass"], c["margin"]

    def c5txt(r):
        c = r["cond5"]
        return f"{f(c['diff'], 2, True)} (arm {f(c['x'], 2)}, gate {f(c['r0'], 2)})", c["pass"], c["margin"]

    spec = [("1", "score of the arm minus score of the shipped gate (score = larger of the two median errors on the first sealed set outside the held-out families, both sensor models); family-clustered interval, upper end below 0", c1txt),
            ("2", "validation plates: median error of the arm minus gate at most 1.0 point", c2txt),
            ("3", "items of 80 mL and above, first sealed set outside the held-out families: median error of the arm minus gate at most 1.0 point, iPhone model", lambda r: c3txt(r, "main")),
            ("3", "the same, second sensor model", lambda r: c3txt(r, "v3b_nom")),
            ("4", "bias: absolute signed median of the arm not larger than that of the gate, found items, iPhone model", lambda r: c4txt(r, "main")),
            ("4", "the same, second sensor model", lambda r: c4txt(r, "v3b_nom")),
            ("5", "validation plates: median per-plate total error over all kept items, arm minus gate at most 1.0 point", c5txt)]
    rows, data = [], []
    for cid, text, fn in spec:
        a, b = fn(R1), fn(R2)
        rows.append([cid, text, a[0], f(a[2], 3, True), verdict(a[1]), b[0], f(b[2], 3, True), verdict(b[1])])
        data.append({"condition": cid, "what": text, "blend_numbers": a[0], "blend_margin": a[2], "blend_pass": a[1], "plane_closing_numbers": b[0],
                     "plane_closing_margin": b[2], "plane_closing_pass": b[1]})
    rows.append(["all", "the rule as the document states it", plain(R1["sentence"]), "", "holds" if R1["holds"] else "does not hold", plain(R2["sentence"]), "", "holds" if R2["holds"] else "does not hold"])
    data.append({"condition": "all", "what": "verdict", "blend_numbers": plain(R1["sentence"]), "blend_margin": float("nan"), "blend_pass": R1["holds"],
                 "plane_closing_numbers": plain(R2["sentence"]), "plane_closing_margin": float("nan"), "plane_closing_pass": R2["holds"]})
    sf, ss = d["seeds_100"]["family"], d["seeds_100"]["scene"]
    n = (f"Margin = distance from the limit in the passing direction, in points (negative = failing). Condition 1 at 100 other seeds, family clusters: the upper end is below 0 at "
         f"{sf['C1']['upper_below_0']} of {sf['C1']['n_seeds']} seeds for the blend and at {sf['C2']['upper_below_0']} of {sf['C2']['n_seeds']} for plane closing; with scene clusters (read-out, decides nothing) "
         f"at {ss['C1']['upper_below_0']} and {ss['C2']['upper_below_0']} of 100. The layer-correction study (stage 3) named no layer arm, so none is scored here. "
         f"Consequence stated by the document, for each arm: {plain(R1['consequence'])} {plain(R2['consequence']).split(': ')[-1]}")
    return Tbl("volume_t2_rule", "T-V2b. The registered rule with the chain's masks (five conditions, applied to the blend and to plane closing separately; development rows)",
               ["condition", "what is compared", "blend: numbers (points)", "blend: margin", "blend: verdict", "plane closing: numbers (points)", "plane closing: margin", "plane closing: verdict"],
               rows, "llllllll", pd.DataFrame(data), [S2 + "decision2.json"], n)


def cost_table(stem: str, caption: str, path: str, roots: dict, bands_md: list, note: str) -> Tbl:
    k = rd(path)
    rows, data = [], []
    for _, r in k.iterrows():
        data.append({c: r[c] for c in k.columns})
    for root, label in roots.items():
        for band in bands_md:
            for arm in ARMS4:
                r = k[(k["root"] == root) & (k["band"] == band) & (k["arm"] == arm)]
                if r.empty:
                    continue
                r = r.iloc[0]
                rows.append([label, band if band != "all" else "all items", int(r["n"]), ARM_NAME[arm], f(r["median_ape_true"], 2), f(r["median_ape_chain"], 2),
                             ci(r["diff_of_medians"], r["diff_fam_lo"], r["diff_fam_hi"], 2, True), ci(r["diff_of_medians"], r["diff_scn_lo"], r["diff_scn_hi"], 2, True),
                             f(r["median_of_paired_diffs"], 2, True), f(r["share_chain_worse"], 2)])
    header = ["set / sensor model", "true-volume band, mL", "items", "estimator", "median error, true masks, %", "median error, chain masks, %",
              "cost (difference of medians, points) [family-clustered interval]", "[scene-clustered interval]", "median of paired differences", "share of pairs with the chain worse"]
    return Tbl(stem, caption, header, rows, "llrlrrrrrr", pd.DataFrame(data), [path], note)


def extras_table() -> Tbl:
    e = rd(S2 + "extras2_val.csv")
    e = e[e["arm"].isin(ARMS4)]
    rows = [[ARM_NAME[r["arm"]], int(r["scored_items"]), int(r["missed_items"]), f(r["missed_share_pct"], 2), int(r["extras"]), f(r["extras_per_plate"], 2),
             int(r["plates_with_an_extra"]), f(r["extra_vol_share_pooled_pct"], 2)] for _, r in e.iterrows()]
    return Tbl("volume_t2_extras", "T-V2e. Missed items and extra items (kept chain items that are no ground-truth item), validation plates, chain masks",
               ["estimator", "scored items", "missed items", "missed share, %", "extra items", "extras per plate", "plates with an extra", "share of plate volume in extras (pooled), %"],
               rows, "lrrrrrrr", e.reset_index(drop=True), [S2 + "extras2_val.csv"], "Plates: 95. " + ARM_LEGEND)


def strict_found_note() -> str:
    """Row b of the stage-2 expectations compares medians of strict error; table T-V2d compares the same found items: say so, with the found-item numbers read from cost2.csv."""
    k = rd(S2 + "cost2.csv")
    k = k[(k["root"] == "v3b_nom") & (k["band"] == "all")]
    vals = ", ".join(f(k[k["arm"] == a].iloc[0]["diff_of_medians"], 2, True) for a in ARMS4)
    return ("Row b compares medians of strict error (a missed item counts 100 %); table T-V2d compares the same found items only, so for a cell with missed items its numbers differ: "
            f"under the second sensor model the found-item differences are {vals} for the shipped gate, space carving, plane closing and the blend.")


def build_t2() -> list:
    note = (f"Chain masks = the masks of the frozen chain as it runs (SAM 3 with the improved prompts and names, low-ring capture); strict error: a missed item counts as 100 %; signed median over found items. "
            f"Scene-clustered and family-clustered intervals = {INT_SCENE} and {INT_FAMILY}; space carving has no interval in the study's tables (n/a). Per-plate total error over all kept items of the plate, "
            f"available for the validation plates only. {ARM_LEGEND}")
    a = chain_cells_table("volume_t2_chain_masks", "T-V2a. Volume error of the four estimators with the chain's own masks, low-ring capture (development rows)",
                          S2 + "cells2.csv", ["FIT_main", "FIT_v3b_nom", "VAL"], S2 + "plates2_val.csv", note)
    b = rule_stage2()
    exp = expectations_table("volume_t2_expectations", "T-V2c. Expectations written before the run, against what came out (stage-2 declaration)", S2 + "decision2.json",
                             "The words of the study with the internal labels replaced by the reader's names. " + strict_found_note(), extra_sources=(S2 + "cost2.csv",))
    c = cost_table("volume_t2_cost_of_masks", "T-V2d. Cost of the masks: median error with the chain's masks minus with the true masks, same found items",
                   S2 + "cost2.csv", {"val": "validation plates, iPhone model", "main": "first sealed set outside held-out families, iPhone model",
                                      "v3b_nom": "first sealed set outside held-out families, second sensor model"}, ["all"],
                   "All items of each root (the CSV file holds every size band). Intervals: " + INT_FAMILY + " and " + INT_SCENE + ". " + ARM_LEGEND)
    e = extras_table()
    h = chain_cells_table("volume_t2_hold", "T-V2f. The 11 held-out families with the chain's masks (development: families not used for the decision; fourth use of these rows)",
                          S2 + "hold2_cells.csv", ["HOLD_main", "HOLD_v3b_nom"], None,
                          "Committed table of the held-out stage, quoted; nothing is computed on these rows here. " + note.split(" Per-plate total")[0] + ". " + ARM_LEGEND)
    return [a, b, exp, c, e, h]


# --------------------------------------------------------------------------- T-V3: by true-volume band and by food family

BANDS = ["<10", "10-20", "20-40", "40-80", ">=80"]
BAND_UNITS = {"FIT_T2_ip": ("A and B pooled [FIT]", "iPhone LiDAR model"), "FIT_T2_v3b": ("A and B pooled [FIT]", "second sensor model, nominal"),
              "C_T2_ip": ("validation plates [C]", "iPhone LiDAR model"), "D_T2_ip": ("older development plates [D]", "iPhone LiDAR model")}


def band_table(stem: str, caption: str, path: str, units: dict, value: str, nd: int, note: str, sign: bool = False, bands=BANDS, extra_sources: tuple = ()) -> Tbl:
    s = rd(path)
    rows, data = [], []
    for u, (setn, sens) in units.items():
        labelled = False                      # the set and sensor label stands on the first row that exists for the unit (a unit may lack the smallest band)
        for b in bands:
            sub = s[(s["unit"] == u) & (s["band"] == b)]
            if sub.empty:
                continue
            first = sub[sub["arm"] == "R0"].iloc[0]
            row = [setn if not labelled else "", sens if not labelled else "", b, int(first["n"]), int(first["n_scenes"])]
            labelled = True
            rec = {"cell": u, "band_ml": b, "n_items": int(first["n"]), "n_plates": int(first["n_scenes"])}
            for arm in ARMS4:
                r = sub[sub["arm"] == arm].iloc[0]
                if value == "ape":
                    row.append(ci(r["median_ape"], r["ape_scn_lo"], r["ape_scn_hi"], nd))
                else:
                    row.append(f(r["median_signed"], nd, True))
                rec.update({f"{arm}_median_error_pct": r["median_ape"], f"{arm}_scene_lo": r["ape_scn_lo"], f"{arm}_scene_hi": r["ape_scn_hi"], f"{arm}_signed_median_pct": r["median_signed"],
                            f"{arm}_family_lo": r["ape_fam_lo"], f"{arm}_family_hi": r["ape_fam_hi"]})
            rows.append(row)
            data.append(rec)
    header = ["set", "sensor model", "true volume, mL", "items", "plates"] + [ARM_NAME[a] for a in ARMS4]
    return Tbl(stem, caption, header, rows, "lllrrrrrr", pd.DataFrame(data), [path, *extra_sources], note)


def small_family_table() -> Tbl:
    t = rd(NOISE + "t1_small_items.csv")
    rows, data = [], []
    for _, r in t.iterrows():
        # the source also lists the pool of the families with fewer than 5 items; where that pool is one family it repeats the family's own row, so it is not shown twice
        if r["kind"] == "pooled_few" and int(r["families"]) == 1:
            continue
        fam = r["family"] if r["kind"] == "family" else ("(" + r["family"] + ")" if r["kind"] == "pooled_few" else "all items of the band")
        if r["kind"] == "family" and bool(r["few"]):
            fam = fam + " (fewer than 5 items)"
        rows.append([("iPhone LiDAR model" if r["sensor"] == "iphone_v2" else "second sensor model, nominal"), r["band"], fam.replace("_", " "), int(r["items"]), int(r["plates"]),
                     f(r["vt_ml"], 1), f(r["ape_R0"], 1), f(r["ape_CV"], 1), f(r["ape_C2"], 1), f(r["ape_C1"], 1), f(r["signed_C2"], 1, True)])
        data.append({c: r[c] for c in t.columns})
    n = ("Items below 20 mL in the decision cells, low-ring capture, true masks. Median errors in percent (no intervals in the source table); signed median is that of plane closing. "
         "A family marked 'fewer than 5 items' holds fewer than 5 items in the band; the source also lists those families pooled, and that row is left out here where it repeats the one family it pools, "
         "so the rows of a band add up to the row 'all items of the band'. Label: exploratory, post hoc (read-out of the noise study, `docs/FULL_PLATES_NOISE.md` section 3).")
    return Tbl("volume_t3_small_items_by_family", "T-V3c. Who the small items are: median error of the four estimators for items below 20 mL, by food family",
               ["sensor model", "true volume, mL", "family", "items", "plates", "median true volume, mL", "shipped gate", "space carving", "plane closing", "the blend", "plane closing, signed median"],
               rows, "lllrrrrrrrr", pd.DataFrame(data), [NOISE + "t1_small_items.csv"], n)


def anatomy_size_table() -> Tbl:
    full = rd(ANAT + "q1_size_contribution.csv")
    slopes = full[full["plates"].isna()]
    s = full[full["plates"].notna()]
    rows = []
    for _, r in s.iterrows():
        rows.append([r["size bin (true volume)"], int(r["items"]), f(r["item_share"], 1), int(r["plates"]), f(r["convex_share"], 1),
                     ci(r["BASE_median_ape"], r["BASE_median_ape_lo"], r["BASE_median_ape_hi"]), ci(r["BASE_median_signed"], r["BASE_median_signed_lo"], r["BASE_median_signed_hi"], 1, True),
                     ci(r["FROZEN1_median_ape"], r["FROZEN1_median_ape_lo"], r["FROZEN1_median_ape_hi"]), ci(r["FROZEN1_median_signed"], r["FROZEN1_median_signed_lo"], r["FROZEN1_median_signed_hi"], 1, True),
                     f(r["FROZEN1_share_of_sum_ape"], 1)])
    n = ("First sealed set as published (285 plates, 1209 items, the chain's own masks, iPhone LiDAR model); BASE = shipped pipeline on the standard capture, FROZEN-1 = the frozen configuration. "
         "Intervals: 95 % percentile bootstrap with plates as clusters, B = 10 000. Label of the source table: exploratory, post hoc, not pre-registered (`docs/CONFIRM_ANATOMY.md` section 1). "
         "The first sealed set is development evidence since it was scored. "
         + " ".join(f"Slope of log absolute error (mL) on log true volume, all found items, { {'BASE': 'shipped pipeline', 'FROZEN1': 'frozen configuration'}[r['size bin (true volume)'].split(':')[0]]}: {ci(r['BASE_median_ape'], r['BASE_median_ape_lo'], r['BASE_median_ape_hi'], 2)}."
                    for _, r in slopes.iterrows()))
    return Tbl("volume_t3_confirm_by_size", "T-V3d. The first sealed set by true-volume bin: shipped pipeline and frozen configuration (exploratory, post hoc)",
               ["true volume", "items", "share of items, %", "plates", "convex items, %", "shipped pipeline: median error, % [95 % interval]", "shipped pipeline: signed median, %",
                "frozen configuration: median error, % [95 % interval]", "frozen configuration: signed median, %", "share of the frozen configuration's summed error, %"],
               rows, "lrrrrrrrrr", full.drop(columns=["label"]), [ANAT + "q1_size_contribution.csv"], n)


def anatomy_family_table() -> Tbl:
    s = rd(ANAT + "q1_family_contribution.csv")
    rows = []
    for _, r in s.iterrows():
        rows.append([r["family"], int(r["items"]), int(r["plates"]), f(r["median_true_volume_mL"], 1), f(r["convex_share"], 1),
                     ci(r["BASE_median_ape"], r["BASE_median_ape_lo"], r["BASE_median_ape_hi"]), ci(r["FROZEN1_median_ape"], r["FROZEN1_median_ape_lo"], r["FROZEN1_median_ape_hi"]),
                     f(r["FROZEN1_median_signed"], 1, True), f(r["FROZEN1_share_of_sum_ape"], 1), int(r["rank_by_FROZEN1_share_of_sum_ape"])])
    n = ("First sealed set as published, all 27 family units (this committed table includes the 11 held-out families; rows are quoted unchanged and nothing is computed on them here); chain masks; "
         "sorted by the share of the frozen configuration's summed error. Intervals: 95 % percentile bootstrap with plates as clusters, B = 10 000. Label: exploratory, post hoc, not pre-registered "
         "(`docs/CONFIRM_ANATOMY.md` section 1).")
    return Tbl("volume_t3_confirm_by_family", "T-V3e. The first sealed set by food family: shipped pipeline and frozen configuration (exploratory, post hoc)",
               ["family", "items", "plates", "median true volume, mL", "convex items, %", "shipped pipeline: median error, % [95 % interval]", "frozen configuration: median error, % [95 % interval]",
                "frozen configuration: signed median, %", "share of the frozen configuration's summed error, %", "rank"],
               rows, "lrrrrrrrrr", s.drop(columns=["label"]), [ANAT + "q1_family_contribution.csv"], n)


def build_t3() -> list:
    n_band = (f"Decision cells, true masks, low-ring capture; items per true-volume band in mL. Median error in percent with the {INT_SCENE} interval (space carving: no interval in the study's tables, n/a). "
              f"The older and validation plates hold few or no items in the smallest bands (validation plates: none below 10 mL). {older_plates_note()} {ARM_LEGEND}")
    a = band_table("volume_t3_band_true_masks", "T-V3a. Median error by true-volume band, plates with the true masks, low-ring capture (development rows)",
                   S1 + "strata_band.csv", BAND_UNITS, "ape", 1, n_band, extra_sources=(S1 + "TABLES.md",))
    b = band_table("volume_t3_band_true_masks_signed", "T-V3b. Signed median error by true-volume band (positive = over-estimate), same rows as T-V3a",
                   S1 + "strata_band.csv", BAND_UNITS, "signed", 1, "Same rows as T-V3a; signed median of the items in the band, percent.")
    c = small_family_table()
    d = anatomy_size_table()
    e = anatomy_family_table()
    chain_units = {"FIT_main": ("first sealed set outside held-out families", "iPhone LiDAR model"), "FIT_v3b_nom": ("first sealed set outside held-out families", "second sensor model, nominal"),
                   "VAL": ("validation plates", "iPhone LiDAR model")}
    g = band_table("volume_t3_band_chain_masks", "T-V3f. Median error by true-volume band with the chain's own masks, low-ring capture (development rows)",
                   S2 + "strata2_band.csv", chain_units, "ape", 1,
                   f"Strict error (a missed item counts 100 %). Interval: {INT_SCENE}; space carving: no interval (n/a). {ARM_LEGEND}")
    return [a, b, c, d, e, g]


# --------------------------------------------------------------------------- T-V4: the first sealed test

H_TEXT = {
    "H1": ("primary: the frozen configuration has a lower median per-item volume error than the shipped pipeline (all items, strict, fully automatic chain)", "points of median error", "interval upper end below 0"),
    "H2": ("capture effect with ground-truth masks: low-ring capture against standard capture", "points of median error", "adjusted p < 0.05 and estimate < 0"),
    "H3a": ("segmentation and naming package raises right-name-on-right-item (price-weighted) at the standard capture", "percentage points", "adjusted p < 0.05 and estimate > 0"),
    "H3b": ("no-harm check: the package does not worsen the median volume error by 2.0 points or more", "points of median error (upper bound)", "upper bound of the interval below +2.0"),
    "H4": ("the newly named items beat the shipped namer inside the same chain (right-name-on-right-item, price-weighted)", "percentage points", "adjusted p < 0.05 and estimate > 0"),
    "H5": ("per-plate calorie error of the frozen configuration below that of the shipped pipeline (98 plates)", "points of median calorie error", "adjusted p < 0.05 and estimate < 0"),
}


def hypotheses_table() -> Tbl:
    d = rj(CONF + "main/summary.json")["hypotheses"]
    rows, data = [], []
    for hid in ["H1", "H2", "H3a", "H3b", "H4", "H5"]:
        h = d[hid]
        txt, unit, rule = H_TEXT[hid]
        scale = 100.0 if hid in ("H3a", "H4") else 1.0
        if hid == "H3b":
            est = f"upper bound {f(h['upper'], 2, True)}"
            fam = f"upper bound {f(h['upper_family_clustered'], 2, True)}"
            padj = "not a Holm test"
            rec = {"id": hid, "estimate": float("nan"), "lo": float("nan"), "hi": h["upper"], "family_lo": float("nan"), "family_hi": h["upper_family_clustered"], "p_holm": float("nan"), "label": h["label"]}
        else:
            est = ci(h["point"] * scale, h["lo"] * scale, h["hi"] * scale, 2, True)
            fm = h.get("family_clustered")
            fam = ci(fm["point"] * scale, fm["lo"] * scale, fm["hi"] * scale, 2, True) if fm else "none defined (per-plate quantity)"
            padj = f(h["p_holm"], 4) if "p_holm" in h else "not a Holm test"
            rec = {"id": hid, "estimate": h["point"] * scale, "lo": h["lo"] * scale, "hi": h["hi"] * scale,
                   "family_lo": fm["lo"] * scale if fm else float("nan"), "family_hi": fm["hi"] * scale if fm else float("nan"), "p_holm": h.get("p_holm", float("nan")), "label": h["label"]}
        rows.append([hid, txt, unit, est, fam, padj, rule, h["label"]])
        data.append({**rec, "statement": txt, "unit": unit, "rule": rule})
    n = (f"Estimate = second arm minus first arm as registered; intervals: {INT_SCENE} (scene-clustered, the registered one) and, where defined, {INT_FAMILY} (sensitivity). Holm adjustment over H2, H3a, H4, H5. "
         f"Harm flags: frozen configuration {len(d['harm']['FROZEN1']['flags'])}, capture-only arm {len(d['harm']['CAP']['flags'])}, package-only arm {len(d['harm']['SEG']['flags'])} (none fired); what ships by the registered rule: {ARM_INFO[d['ships']][0]}. "
         f"N = {d['n_scenes']} plate scenes. H3a, H4 and H5 concern naming and calories; their detail is in the segmentation, naming and calorie results file.")
    return Tbl("volume_t4_hypotheses", "T-V4a. First sealed test: every registered hypothesis with its outcome (sealed test)",
               ["id", "what it tests", "unit", "estimate [scene-clustered 95 % interval]", "[family-clustered 95 % interval]", "adjusted p", "rule for SUPPORTED", "outcome"],
               rows, "lllrrrll", pd.DataFrame(data), [CONF + "main/summary.json"], n)


ARM_INFO = {
    "BASE": ("shipped pipeline [BASE]", "standard", "shipped segmentation and naming", "comparator"),
    "CAP": ("capture only [CAP]", "low-ring", "shipped segmentation and naming", "capture half-arm"),
    "SEG": ("package only [SEG]", "standard", "improved segmentation and naming package [P8a + A1 + A5]", "segmentation and naming half-arm"),
    "FROZEN1": ("frozen configuration 1 [FROZEN1]", "low-ring", "improved segmentation and naming package [P8a + A1 + A5]", "the configuration under test"),
    "NAM8": ("package with the shipped namer [NAM8]", "low-ring", "improved segmentation, names of the shipped 8B namer", "isolates naming (H4)"),
    "GTM_T0": ("ground-truth masks and names, standard capture [GTM_T0]", "standard", "ground-truth masks and names", "diagnostic"),
    "GTM_T2": ("ground-truth masks and names, low-ring capture [GTM_T2]", "low-ring", "ground-truth masks and names", "diagnostic"),
    "ORN_T0": ("oracle names, standard capture [ORN_T0]", "standard", "improved segmentation, oracle names", "diagnostic"),
    "ORN_T2": ("oracle names, low-ring capture [ORN_T2]", "low-ring", "improved segmentation, oracle names", "diagnostic"),
}


def arms_table() -> Tbl:
    d = rj(CONF + "main/summary.json")["absolute"]
    rows, data = [], []
    for arm, (aname, cap, seg, role) in ARM_INFO.items():
        a = d[arm]
        me, mf = a["median_ape"], a["median_ape_family_clustered"]
        sg, ps = a["median_signed_found"], a["per_scan_volume_ape"]
        rows.append([aname, cap, seg, role, ci(*me), iv(mf[1], mf[2]), ci(*sg, 1, True), pct(a["missed_share_items"], 2), pct(a["share_ape_le_10"]), ci(*ps)])
        data.append({"arm": arm, "capture": cap, "segmentation_naming": seg, "role": role, "n_items": a["n_items"], "n_scenes": a["n_scenes"],
                     "median_error_pct": me[0], "median_error_scene_lo": me[1], "median_error_scene_hi": me[2], "median_error_family_lo": mf[1], "median_error_family_hi": mf[2],
                     "signed_median_found_pct": sg[0], "signed_lo": sg[1], "signed_hi": sg[2], "missed_share_pct": 100 * a["missed_share_items"], "share_within_10pct": a["share_ape_le_10"],
                     "mean_error_cap100_pct": a["mean_ape_cap100"], "p90_error_pct": a["p90_ape"], "per_scan_volume_error_pct": ps[0], "per_scan_lo": ps[1], "per_scan_hi": ps[2],
                     "extras_per_scene": a["extras_per_scene"]})
    n = (f"285 plates, 1209 scored items, iPhone LiDAR model, strict error (a missed item counts 100 %); signed median over found items (positive = over-estimate). Intervals: {INT_SCENE}; "
         f"the family interval (27 family clusters) is a sensitivity. Per-scan volume error = error of the summed volume of a plate. Diagnostic arms use ground-truth information by construction and no decision depends on them. "
         f"Learned correction is off in every arm. Label: sealed test for the registered arms; the diagnostic arms are not decisions.")
    return Tbl("volume_t4_arms", "T-V4b. First sealed test: volume error of every arm (iPhone LiDAR model; sealed test)",
               ["arm", "capture", "segmentation and naming", "role", "median error, % [scene-clustered 95 % interval]", "[family-clustered 95 % interval]", "signed median, found items, %",
                "missed items, %", "items within 10 %, %", "per-scan volume error, % [95 % interval]"], rows, "llllrrrrrr", pd.DataFrame(data), [CONF + "main/summary.json"], n)


CONTRASTS = {
    "C1": ("frozen configuration minus shipped pipeline (the full effect; H1)", "registered"),
    "C2": ("capture only minus shipped pipeline (capture effect, shipped segmentation and naming)", "registered"),
    "C3": ("package only minus shipped pipeline (segmentation and naming, standard capture)", "registered"),
    "C4": ("frozen configuration minus capture only (package effect at the low-ring capture)", "exploratory"),
    "C5": ("frozen configuration minus package only (capture effect with the new package)", "exploratory"),
    "C6": ("ground-truth masks, low-ring minus standard capture (H2)", "registered"),
    "C7": ("frozen configuration minus the same chain with the shipped namer (H4)", "registered"),
    "C8": ("interaction: (frozen configuration - package only) - (capture only - shipped pipeline)", "exploratory"),
    "C9": ("shipped namer chain minus shipped pipeline", "exploratory"),
}


def contrasts_table(path: str = CONF + "main/summary.json", stem: str = "volume_t4_contrasts", caption: str | None = None, cluster_text: str = INT_SCENE,
                    kind_header: str = "kind", kind_note: str = "The kind column is the one the pre-registration and the results document give.") -> Tbl:
    d = rj(path)["contrasts"]
    rows, data = [], []
    for cid, (txt, kind) in CONTRASTS.items():
        m = d[cid]["median_ape"]
        rows.append([f"{cid[1:]} [{cid}]", txt, kind, ci(m["point"], m["lo"], m["hi"], 2, True), f(m.get("p"), 4) if "p" in m else "n/a",
                     pct(m["share_improved"]) if "share_improved" in m else "n/a", pct(m["share_worse"]) if "share_worse" in m else "n/a"])
        data.append({"contrast": cid, "meaning": txt, "kind": kind, "estimate_points": m["point"], "lo": m["lo"], "hi": m["hi"], "p_unadjusted": m.get("p", float("nan")),
                     "median_of_item_differences": m.get("median_of_item_diffs", float("nan")), "share_items_improved": m.get("share_improved", float("nan")),
                     "share_items_worse": m.get("share_worse", float("nan"))})
    n = (f"Paired differences of the median volume error (points; negative = better), same scenes and items, {cluster_text}. Unadjusted p-values are floored at 2 / (B + 1) = 0.0002. "
         f"Share improved / worse = share of items whose error is lower / higher in the first-named arm. {kind_note}")
    return Tbl(stem, caption or "T-V4c. First sealed test: the paired volume contrasts of the registered structure (sealed test; exploratory where marked)",
               ["contrast [registered id]", "meaning", kind_header, "difference of median errors, points [95 % interval]", "unadjusted p", "items improved, %", "items worse, %"], rows, "lllrrrr",
               pd.DataFrame(data), [path], n)


SENS_LABEL = {
    "S3_fresh_families": ("S3", "items of families with no mesh in the old pool (fresh families)"),
    "S3_seen_families": ("S3", "items of families already seen in development"),
    "S4_scenes_without_an_old_pool_mesh": ("S4", "scenes without any mesh seen in development"),
    "S5_convex": ("S5", "convex items"), "S5_concave": ("S5", "concave items"),
    "S6_recipe_v1": ("S6", "scenes with the first camera-orbit recipe"), "S6_recipe_v2": ("S6", "scenes with the second (steeper) orbit recipe"),
    "S8_volume_source_mesh_repaired_meshfix": ("S8", "scenes with a repaired-mesh item (truth volume from the repaired mesh)"),
    "S8_volume_source_mesh_weld": ("S8", "scenes with welded-mesh truth only"),
    "S11_identity_bit_exact_scenes": ("S11", "scenes whose food identity is bit-exact"),
    "S11_identity_roundoff_only_scenes": ("S11", "scenes whose food identity differs by round-off only"),
}


def sensitivity_table() -> Tbl:
    s = rj(CONF + "main/summary.json")["sensitivity"]
    v = rj(CONF + "variants/variants.json")
    rows, data = [], []

    def add(rid, label, n_items, n_scenes, base, frz, paired):
        rows.append([rid, label, n_scenes, n_items, ci(*base), ci(*frz), ci(paired["point"], paired["lo"], paired["hi"], 2, True)])
        data.append({"row": rid, "subset": label, "n_scenes": n_scenes, "n_items": n_items, "BASE_median_error": base[0], "BASE_lo": base[1], "BASE_hi": base[2],
                     "FROZEN1_median_error": frz[0], "FROZEN1_lo": frz[1], "FROZEN1_hi": frz[2], "paired_point": paired["point"], "paired_lo": paired["lo"], "paired_hi": paired["hi"]})

    for key, label in (("v3b_nom", "second sensor model, nominal (variant sensor)"), ("v3b_high", "second sensor model, high bias 4.8 mm (variant sensor)")):
        x = v[key]
        add("S1" if key == "v3b_nom" else "S2", label, x["variant"]["n_items"], x["n_scenes"], x["variant"]["BASE_median_ape"], x["variant"]["FROZEN1_median_ape"], x["variant"]["paired"])
    x = v["v3b_nom"]["iphone_v2_same_scenes"]
    add("S1/S2", "iPhone LiDAR model, the same 285 scenes (reference)", x["n_items"], v["v3b_nom"]["n_scenes"], x["BASE_median_ape"], x["FROZEN1_median_ape"], x["paired"])
    for key, (rid, label) in SENS_LABEL.items():
        x = s[key]
        add(rid, label, x["n_items"], x["paired"]["n_scenes"], x["BASE_median_ape"], x["FROZEN1_median_ape"], x["paired"])
    n = (f"Pre-registered sensitivity rows of the first sealed test; all exploratory: unadjusted intervals ({INT_SCENE}), no label, no decision depends on them. Median per-item volume error in percent "
         f"of the shipped pipeline and of the frozen configuration on the subset, and their paired difference (points; negative = the frozen configuration is better). Row S7 (calories) and S9 (selection check) "
         f"belong to other results files. The first sealed set is development evidence since it was scored.")
    return Tbl("volume_t4_sensitivity", "T-V4d. First sealed test: pre-registered sensitivity rows (exploratory)",
               ["row", "subset", "plates", "items", "shipped pipeline: median error, % [95 % interval]", "frozen configuration: median error, % [95 % interval]", "paired difference, points [95 % interval]"],
               rows, "llrrrrr", pd.DataFrame(data), [CONF + "main/summary.json", CONF + "variants/variants.json"], n)


def build_t4() -> list:
    return [hypotheses_table(), arms_table(), contrasts_table(), sensitivity_table()]


# --------------------------------------------------------------------------- T-V5: the pose ladder and the error budget

SB = "results/surfbias/dev/budget.json"
RUNGS = [("B", "shipped poses [rung B]", "the scan's exported poses with the shipped in-run pose refinement, the scan's own depth"),
         ("P", "true poses [rung P]", "ground-truth poses, pose refinement off, the scan's own depth"),
         ("NP", "true poses and clean depth [rung NP]", "ground-truth poses and noise-free depth, carve forced")]
COMPONENTS = [
    ("support", "error of the support surface height (dish or plane height)"),
    ("top", "visible, up-facing surface: carve margin, depth noise, fusion fattening"),
    ("side", "visible, sideways-facing surface: lateral extent, mask edge"),
    ("bottom_vis", "visible, down-facing surface (overhangs a low camera sees)"),
    ("hidden", "hidden underside and occluded sides left in the hull"),
    ("neighbour", "volume that belongs to a touching neighbour"),
    ("far", "pipeline volume with no true surface within 4 mm (flying pixels, mask contamination)"),
    ("deep", "carved too deep"),
    ("shell", "derived shell correction"),
    ("mesh_closing", "mesh closing"),
    ("hidden_model", "the hidden-volume subtraction the pipeline applies (negative)"),
    ("residual", "truth discretisation and clamps"),
]
GROUPS = ["surface (top+side+bottom_vis+shell)", "hidden (hidden+hidden_model)", "contamination (far+neighbour+deep)", "support", "mesh_closing+residual"]
GROUP_NAME = {"surface (top+side+bottom_vis+shell)": "surface (top, side, bottom_vis, shell)", "hidden (hidden+hidden_model)": "hidden (hidden, hidden_model)",
              "contamination (far+neighbour+deep)": "contamination (far, neighbour, deep)", "support": "support", "mesh_closing+residual": "mesh_closing and residual"}


def ladder_table() -> Tbl:
    d = rj(SB)
    rows, data = [], []
    for k, name, what in RUNGS:
        a = d[k]["all"]
        rows.append([name, what, a["n_items"], a["n_scenes"], ci(*a["ape_pct"]), ci(*a["signed_pct"], 1, True), ci(*a["total_ml"], 2, True)])
        data.append({"rung": k, "name": name, "n_items": a["n_items"], "n_scenes": a["n_scenes"], "strict_median_error_pct": a["ape_pct"][0], "error_lo": a["ape_pct"][1],
                     "error_hi": a["ape_pct"][2], "signed_median_pct": a["signed_pct"][0], "signed_lo": a["signed_pct"][1], "signed_hi": a["signed_pct"][2],
                     "signed_total_ml": a["total_ml"][0], "total_lo": a["total_ml"][1], "total_hi": a["total_ml"][2]})
    n = (f"Development scenes (40 scenes of the development set) as scanned, the standard capture [T0] (24 frames), true masks, oracle names, learned correction off; median over items with the {INT_SCENE} interval. "
         "Strict error counts a missed item as 100 %; signed total = pipeline volume minus true volume in mL, median over items. "
         f"The items include bowls ({d['B']['strata']['bowl']['n_items']} of the {d['B']['all']['n_items']} items at rung B) as well as plates ({d['B']['strata']['plate']['n_items']}).")
    return Tbl("volume_t5_pose_ladder", "T-V5a. The pose ladder at the standard capture [T0]: volume error with shipped poses, true poses, and true poses with clean depth (development)",
               ["rung", "what is true", "items", "scenes", "strict median error, % [95 % interval]", "signed median, % [95 % interval]", "signed total, mL [95 % interval]"],
               rows, "llrrrrr", pd.DataFrame(data), [SB], n)


def budget_table() -> Tbl:
    d = rj(SB)["B"]["all"]
    rows, data = [], []
    for c, what in COMPONENTS:
        x = d[c]
        rows.append([c, what, ci(*x["ml"], 2, True), ci(*x["pct"], 1, True), f(x["mean_pct"], 1, True), f(x["frac_pos"], 2)])
        data.append({"component": c, "meaning": what, "median_ml": x["ml"][0], "ml_lo": x["ml"][1], "ml_hi": x["ml"][2], "median_pct_of_true": x["pct"][0], "pct_lo": x["pct"][1],
                     "pct_hi": x["pct"][2], "mean_pct": x["mean_pct"], "share_items_positive": x["frac_pos"]})
    rows.append(["TOTAL", "pipeline volume minus true volume", ci(*d["total_ml"], 2, True), ci(*d["signed_pct"], 1, True), "n/a", "n/a"])
    data.append({"component": "TOTAL", "meaning": "pipeline volume minus true volume", "median_ml": d["total_ml"][0], "ml_lo": d["total_ml"][1], "ml_hi": d["total_ml"][2],
                 "median_pct_of_true": d["signed_pct"][0], "pct_lo": d["signed_pct"][1], "pct_hi": d["signed_pct"][2], "mean_pct": float("nan"), "share_items_positive": float("nan")})
    for g in GROUPS:
        x = d["groups"][g]
        rows.append([GROUP_NAME[g], "component group", "n/a", ci(*x, 1, True), "n/a", "n/a"])
        data.append({"component": GROUP_NAME[g], "meaning": "component group", "median_ml": float("nan"), "ml_lo": float("nan"), "ml_hi": float("nan"), "median_pct_of_true": x[0],
                     "pct_lo": x[1], "pct_hi": x[2], "mean_pct": float("nan"), "share_items_positive": float("nan")})
    n = (f"Rung B (shipped poses), standard capture [T0], {d['n_items']} items in {d['n_scenes']} development scenes, true masks, oracle names, learned correction off. The components add up exactly, per item, to the volume error "
         f"(the decomposition is exact on the pipeline's own carve grid, checked per item); the table gives the median of each component over items, so medians do not add to the median of the total. "
         f"Positive = the pipeline has volume the truth lacks. Intervals: {INT_SCENE}. At rung B the support / top / side split inherits the registration uncertainty of the pose alignment used to place the truth.")
    return Tbl("volume_t5_error_budget", "T-V5b. The error budget at rung B, standard capture [T0]: where the volume error of the shipped geometry stage comes from (development)",
               ["component", "meaning", "median, mL [95 % interval]", "median, % of true volume [95 % interval]", "mean, % of true volume", "share of items above 0"],
               rows, "llrrrr", pd.DataFrame(data), [SB], n)


def budget_change_table() -> Tbl:
    d = rj(SB)
    rows, data = [], []
    for g in GROUPS:
        bp, pn = d["B->P"]["groups"][g], d["P->NP"]["groups"][g]
        rows.append([GROUP_NAME[g], ci(*bp, 1, True), ci(*pn, 1, True)])
        data.append({"group": GROUP_NAME[g], "B_to_P_median_pct": bp[0], "B_to_P_lo": bp[1], "B_to_P_hi": bp[2], "P_to_NP_median_pct": pn[0], "P_to_NP_lo": pn[1], "P_to_NP_hi": pn[2]})
    bt, pt = d["B->P"]["total_ml"]["pct"], d["P->NP"]["total_ml"]["pct"]
    rows.append(["total (signed volume error)", ci(*bt, 1, True), ci(*pt, 1, True)])
    data.append({"group": "total (signed volume error)", "B_to_P_median_pct": bt[0], "B_to_P_lo": bt[1], "B_to_P_hi": bt[2], "P_to_NP_median_pct": pt[0], "P_to_NP_lo": pt[1], "P_to_NP_hi": pt[2]})
    n = (f"Paired change of each component group when the poses become true (rung B to P, {d['B->P']['n_items']} items) and then the depth noise-free (rung P to NP, same scenes); median over items "
         f"of the change in percent of the true volume, {INT_SCENE} interval. Negative = the group shrinks.")
    return Tbl("volume_t5_budget_change", "T-V5c. Paired change of the error budget along the pose ladder, standard capture [T0] (development)",
               ["component group", "shipped to true poses, change in % of true volume [95 % interval]", "true poses to true poses and clean depth, change [95 % interval]"],
               rows, "lrr", pd.DataFrame(data), [SB], n)


def build_t5() -> list:
    return [ladder_table(), budget_table(), budget_change_table()]


# --------------------------------------------------------------------------- T-V6: the single-food benchmark (development rows)

R2A = "results/voldial/round2a/tables/ranked_all.csv"
POP_NAME = {"all": "all items", "ge20": "20 mL and above"}
CAP_NAME = {"T0": "standard capture [T0]", "T2": "low-ring capture [T2]", "T6": "complete-coverage capture [T6]"}
SF_ARMS = [("stock|stock", "reference", "shipped gate"), ("carve|stock", "reference", "space carving"), ("plane|stock", "reference", "plane closing")]


def single_food_table() -> Tbl:
    r = rd(R2A)
    r = r[r["masks"] == "gt"]
    rows, data = [], []
    for pop in ("all", "ge20"):
        for cap in ("T0", "T2", "T6"):
            specs = list(SF_ARMS) + ([("blend|w0.75", "family best", "the blend (weight 0.75, [C1])")] if cap == "T0" else [])
            for cfg, kind, name in specs:
                sel = r[(r["context"] == cap) & (r["pop"] == pop) & (r["config"] == cfg) & ((r["kind"] == kind) | (kind == "family best"))]
                sel = sel[sel["kind"] == kind] if kind == "reference" else sel[sel["family"] == "BL"]
                if sel.empty:
                    continue
                x = sel.iloc[0]
                rows.append([POP_NAME[pop], CAP_NAME[cap], name, f"{int(x['n_items'])} / {int(x['n_cats'])}", ci(x["insample_score"], x["insample_lo"], x["insample_hi"]),
                             ci(x["loco_score"], x["loco_lo"], x["loco_hi"]), "0" if cfg == "stock|stock" else ci(x["d_gate"], x["d_gate_lo"], x["d_gate_hi"], 1, True),
                             f(x["insample_signed_ip"], 1, True) + " / " + f(x["insample_signed_v3b"], 1, True)])
                data.append({"population": pop, "capture": cap, "config": cfg, "arm": name, "n_items": int(x["n_items"]), "n_categories": int(x["n_cats"]),
                             "insample_score": x["insample_score"], "insample_lo": x["insample_lo"], "insample_hi": x["insample_hi"], "loco_score": x["loco_score"],
                             "loco_lo": x["loco_lo"], "loco_hi": x["loco_hi"], "d_gate": x["d_gate"], "d_gate_lo": x["d_gate_lo"], "d_gate_hi": x["d_gate_hi"],
                             "insample_signed_iphone": x["insample_signed_ip"], "insample_signed_second": x["insample_signed_v3b"]})
    n = (f"Single food items alone on a plate, simulated scans, development categories only (46 scenes in 21 categories; 37 scenes in 18 categories for 20 mL and above), true masks, shipped poses with the shipped in-run refinement "
         f"(rung B). Score = the larger of the two sensor models' median errors, in percent; interval = percentile interval of the per-replicate larger median, {INT_FAMILY.replace('food-family units', 'food categories')}. "
         f"In-sample = no fitting involved or the best setting of the family chosen on the same scenes; leave-one-category-out = every category predicted from a setting chosen on the other categories. "
         f"Difference to the shipped gate: paired, leave-one-category-out, points (negative = better than the gate). Signed median, iPhone model / second sensor model, in percent. "
         f"The blend is the arm the owner chose after this round (weight 0.75 from a grid of weights); the other families of the round are not shown here (they were not below plane closing outside the noise).")
    return Tbl("volume_t6_single_food_dev", "T-V6a. Single-food benchmark, development categories: shipped gate, space carving, plane closing and the blend (development)",
               ["population", "capture", "estimator", "items / categories", "score, in-sample, % [95 % interval]", "score, leave-one-category-out, % [95 % interval]",
                "difference to the shipped gate, points [95 % interval]", "signed median, iPhone / second sensor model, %"],
               rows, "lllrrrrr", pd.DataFrame(data), [R2A], n)


MF = "results/mf3d/arms/cat/summary.json"


def single_food_arms_table() -> Tbl:
    d = rj(MF)["absolute"]
    rows, data = [], []
    for arm, (aname, cap, seg, role) in ARM_INFO.items():
        a = d[arm]
        me, sg = a["median_ape"], a["median_signed_found"]
        rows.append([aname, cap, seg, f"{a['n_items']} / {a['n_scenes']}", ci(*me), ci(*sg, 1, True), pct(a["share_ape_le_10"], 0), f(a["p90_ape"], 1), f(a["extras_per_scene"], 2)])
        data.append({"arm": arm, "capture": cap, "segmentation_naming": seg, "role": role, "n_items": a["n_items"], "n_categories": a["n_scenes"], "median_error_pct": me[0],
                     "median_error_lo": me[1], "median_error_hi": me[2], "signed_median_found_pct": sg[0], "signed_lo": sg[1], "signed_hi": sg[2], "share_within_10pct": a["share_ape_le_10"],
                     "p90_error_pct": a["p90_ape"], "missed_share": a["missed_share_items"], "extras_per_scene": a["extras_per_scene"]})
    n = (f"The single-food set on the development categories: 51 scenes, one scored item each, in 22 development categories (six categories have one scene), iPhone LiDAR model, strict error. "
         f"The nine arms are those of the first sealed test (the pipeline as it runs: shipped, capture only, package only, frozen configuration 1, shipped-namer chain; diagnostic arms with true masks and names or oracle names). "
         f"Interval: {INT_FAMILY.replace('food-family units', 'food categories')}. The study calls this a benchmark report on development-exposed assets: nothing was tuned or selected on it. "
         f"The hypothesis labels the scorer prints for this set are the mechanical output of rules written for another set and are not reported here.")
    return Tbl("volume_t6_single_food_arms", "T-V6b. Single-food benchmark, development categories: the pipeline as it runs, per arm (development; benchmark report, nothing tuned or selected)",
               ["arm", "capture", "segmentation and naming", "items / categories", "median error, % [95 % interval]", "signed median, found items, % [95 % interval]", "items within 10 %, %", "90th percentile error, %", "extras per scene"],
               rows, "lllrrrrrr", pd.DataFrame(data), [MF], n)


def build_t6() -> list:
    return [single_food_table(), single_food_arms_table(),
            contrasts_table(MF, "volume_t6_single_food_contrasts", "T-V6c. Single-food benchmark, development categories: paired volume contrasts between the arms (development)",
                            INT_FAMILY.replace("food-family units", "food categories"), "kind in the first sealed test",
                            "Nothing was registered on this set: the kind column is the status the contrast has in the first sealed test; the hypothesis labels the scorer prints here are not reported.")]


# --------------------------------------------------------------------------- generation

BLOCKS = {"volume_t1": build_t1, "volume_t2": build_t2, "volume_t3": build_t3, "volume_t4": build_t4, "volume_t5": build_t5, "volume_t6": build_t6}


def generate() -> dict:
    """{'files': {relative path: text}, 'blocks': {name: text}, 'sources': [(table, path, commit)]}."""
    files, blocks, srcs = {}, {}, []
    for name, fn in BLOCKS.items():
        tables = fn()
        blocks[name] = block_text(name, tables)
        for t in tables:
            files[f"docs/writeup/tables/{t.stem}.csv"] = csv_text(t.data)
            files[f"docs/writeup/tables/{t.stem}.tex"] = tex_table(t)
            for p in t.sources:
                srcs.append((t.stem, p, commit_of(p)))
    src_df = pd.DataFrame(srcs, columns=["table", "source_file", "source_commit"])
    files[SOURCES_CSV] = src_df.to_csv(index=False, lineterminator="\n")
    return {"files": files, "blocks": blocks, "sources": srcs}


def replace_block(doc: str, name: str, text: str) -> str:
    pat = re.compile(rf"<!-- block: {re.escape(name)} -->\n.*?<!-- end: {re.escape(name)} -->", re.S)
    if len(pat.findall(doc)) != 1:
        raise SystemExit(f"block {name}: expected exactly one marked region in {DOC}")
    return pat.sub(lambda m: text, doc)


def current_block(doc: str, name: str) -> str | None:
    m = re.search(rf"<!-- block: {re.escape(name)} -->\n.*?<!-- end: {re.escape(name)} -->", doc, re.S)
    return m.group(0) if m else None


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def differences(gen: dict) -> list:
    """Names of generated files and blocks that differ from what is on disk."""
    out = []
    for rel, text in gen["files"].items():
        p = ROOT / rel
        if not p.is_file() or p.read_text() != text:
            out.append(rel)
    doc = DOC.read_text() if DOC.is_file() else ""
    for name, text in gen["blocks"].items():
        if current_block(doc, name) != text:
            out.append(f"{_rel(DOC)}: block {name}")
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["write", "check", "src"])
    ap.add_argument("paths", nargs="*", help="src mode: files whose `path` (`commit`) pairs are printed for a Sources line of the document")
    a = ap.parse_args(argv)
    if a.mode == "src":
        print("; ".join(f"`{p}` (`{commit_of(p)}`)" for p in a.paths))
        return
    gen = generate()
    if a.mode == "check":
        diff = differences(gen)
        for d in diff:
            print("differs:", d)
        print("OK" if not diff else f"{len(diff)} difference(s)")
        sys.exit(1 if diff else 0)
    bad = sorted({p for _, p, _ in gen["sources"] if dirty(p) or commit_of(p) == "untracked"})
    if bad:
        raise SystemExit("refusing to write: source files with uncommitted changes or untracked: " + ", ".join(bad))
    for rel, text in gen["files"].items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    doc = DOC.read_text()
    for name, text in gen["blocks"].items():
        doc = replace_block(doc, name, text)
    DOC.write_text(doc)
    print(f"wrote {len(gen['files'])} files and {len(gen['blocks'])} blocks")


if __name__ == "__main__":
    main()
